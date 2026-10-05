"""One-shot guarded write check on the isolated power/junction fixture.

Default mode reads only. --execute sends exactly one operation, never saves,
retries, ACKs or changes the bound source; a failed write must be inspected.
"""
import argparse
import json
import os
from pathlib import Path

from context_mcp_smoke import start
from topology_mcp_smoke import digest


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ipc-address", required=True)
    parser.add_argument("--phase", choices=("power-first", "power-second", "power-flag", "junction"), required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--inspect-final", action="store_true")
    args = parser.parse_args()
    check(not (args.execute and args.inspect_final), "inspect-final is read-only")
    check(args.ipc_address.startswith("ipc://"), "explicit IPC address required")
    root = Path(__file__).resolve().parent.parent
    schematic = root / "validation/live-power-junction-smoke/live-power-junction-smoke.kicad_sch"
    disk_before = digest(schematic)
    symbol_dir = Path("C:/Program Files/KiCad/10.99/share/kicad/symbols")
    check((symbol_dir / "power.kicad_sym").is_file(), "installed power library missing")
    client = start(root, env=dict(os.environ, KICAD_API_SOCKET=args.ipc_address,
                                  KICAD10_SYMBOL_DIR=str(symbol_dir)))
    try:
        names = {tool["name"] for tool in client.call("tools/list", {})["tools"]}
        check({"cicada_add_junction", "cicada_add_power_symbol"} <= names,
              "new MCP binary not loaded")
        observed = client.tool("cicada_observe_live", {})
        view = observed["view"]
        check(Path(view["path"]).samefile(schematic), "wrong open drawing")
        check(view["complete"] and not view["limitations"], "incomplete live view")
        check({c["reference"] for c in view["components"]} ==
              {"C1", "C2", "C3", "C4", "C5", "C6"}, "unexpected component set")
        refs = {c["reference"]: c["uuid"] for c in view["components"]}
        net_of = lambda ref, pin: next(n for n in view["nets"] if any(
            p["symbol_uuid"] == refs[ref] and p["number"] == pin for p in n["pins"]))
        if args.inspect_final:
            named = [n for n in view["nets"] if n["signal_name"] == "+3V3"]
            check(len(named) == 1 and
                  {(p["symbol_uuid"], p["number"]) for p in named[0]["pins"]} ==
                  {(refs["C5"], "1"), (refs["C6"], "1")},
                  "final +3V3 network mismatch")
            crossing = net_of("C1", "1")
            check({(p["symbol_uuid"], p["number"]) for p in crossing["pins"]} ==
                  {(refs["C1"], "1"), (refs["C2"], "1"),
                   (refs["C3"], "2"), (refs["C4"], "1")},
                  "final junction network mismatch")
            check(digest(schematic) == disk_before, "saved file changed")
            print(json.dumps({"mode": "inspect-final", "snapshot": view["snapshot_id"],
                              "power_pin_count": 2, "junction_pin_count": 4,
                              "write_gate": observed["write_gate"], "disk_unchanged": True}))
            return
        if args.phase == "junction":
            a, b = net_of("C1", "1"), net_of("C3", "2")
            check(a["id"] != b["id"] and len(a["pins"]) == len(b["pins"]) == 2,
                  "crossing wires are not two distinct two-pin networks")
            tool = "cicada_add_junction"
            call = {"context_token": observed["context_token"],
                    "a": {"reference": "C1", "pin": "1"},
                    "b": {"reference": "C3", "pin": "2"}}
        else:
            ref = "C5" if args.phase in ("power-first", "power-flag") else "C6"
            target = net_of(ref, "1")
            check(target["signal_name"] is None and len(target["pins"]) == 1,
                  "target pin was not isolated and unnamed")
            tool = "cicada_add_power_symbol"
            call = {"context_token": observed["context_token"],
                    "reference": ref, "pin": "1",
                    "lib_id": "power:PWR_FLAG" if args.phase == "power-flag" else "power:+3V3"}
        check(observed["write_gate"]["state"] == "no_known_blocker", "write gate blocked")
        if not args.execute:
            print(json.dumps({"mode": "read-only", "phase": args.phase,
                              "snapshot": view["snapshot_id"], "target": call,
                              "disk_unchanged": digest(schematic) == disk_before}))
            return
        result = client.call("tools/call", {"name": tool, "arguments": call})
        payload = json.loads(result["content"][0]["text"])
        compact = {key: payload.get(key) for key in (
            "status", "reason", "operation_id", "change",
            "requires_reconciliation", "dispatch_completed", "replayed_receipt")}
        print(json.dumps({"mode": "write-attempt", "phase": args.phase,
                          "tool_error": result.get("isError", False), "result": compact},
                         ensure_ascii=False))
        if args.phase == "power-flag":
            check(payload.get("status") == "refused" and
                  payload.get("write_attempted") is False and
                  "PWR_FLAG needs an electrically connected target network" in payload.get("reason", ""),
                  "PWR_FLAG on an isolated pin was not refused before dispatch; inspect state")
            after = client.tool("cicada_observe_live", {})["view"]
            check(after["snapshot_id"] == view["snapshot_id"],
                  "PWR_FLAG refusal changed the editor state")
            print(json.dumps({"mode": "verified-refusal", "phase": args.phase,
                              "unchanged_snapshot": after["snapshot_id"]}))
            return
        check(payload.get("status") == "applied_verified" and not result.get("isError"),
              "write not verified: do not retry; inspect state and receipt")
        after = client.tool("cicada_observe_live", {})["view"]
        check(after["snapshot_id"] == payload["after_snapshot_id"],
              "live state changed after verified write")
        check(after["metadata_revision"] == view["metadata_revision"],
              "ordinary component metadata changed")
        if args.phase == "junction":
            joined = next(n for n in after["nets"] if any(
                p["symbol_uuid"] == refs["C1"] and p["number"] == "1" for p in n["pins"]))
            check({(p["symbol_uuid"], p["number"]) for p in joined["pins"]} == {
                (refs["C1"], "1"), (refs["C2"], "1"),
                (refs["C3"], "2"), (refs["C4"], "1")},
                "junction did not join exactly the four expected pins")
        else:
            joined = [n for n in after["nets"] if n["signal_name"] == "+3V3"]
            expected = {(refs["C5"], "1")}
            if args.phase == "power-second":
                expected.add((refs["C6"], "1"))
            check(len(joined) == 1 and
                  {(p["symbol_uuid"], p["number"]) for p in joined[0]["pins"]} == expected,
                  "power net has unexpected membership")
        check(digest(schematic) == disk_before, "saved file changed during live operation")
        print(json.dumps({"mode": "verified", "phase": args.phase,
                          "operation_id": payload["operation_id"],
                          "created_uuid": payload["change"]["created_uuid"],
                          "snapshot": after["snapshot_id"], "disk_unchanged": True}))
    finally:
        client.close()
        check(digest(schematic) == disk_before, "saved file changed")


if __name__ == "__main__":
    main()
