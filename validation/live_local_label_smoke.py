"""One-shot guarded local-label smoke on a disposable bound KiCad drawing.

Each --phase is independent and opt-in. Default is read-only; --execute makes
one write only. No save, undo, ACK, retry, fallback, or binding changes.
"""
import argparse
import json
import os
from pathlib import Path

from context_mcp_smoke import start
from topology_mcp_smoke import digest


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ipc-address", required=True)
    parser.add_argument("--phase", choices=("first", "merge"), required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    check(args.ipc_address.startswith("ipc://"), "explicit IPC endpoint required")
    root = Path(__file__).resolve().parent.parent
    schematic = root / "validation/live-wire-compat-smoke/live-wire-compat-smoke.kicad_sch"
    original = digest(schematic)
    client = start(root, env=dict(os.environ, KICAD_API_SOCKET=args.ipc_address))
    try:
        names = {tool["name"] for tool in client.call("tools/list", {})["tools"]}
        check("cicada_add_local_label" in names, "local-label binary not loaded")
        observed = client.tool("cicada_observe_live", {})
        view = observed["view"]
        check(Path(view["path"]).samefile(schematic), "wrong open drawing")
        check(observed["write_gate"]["state"] == "no_known_blocker", "project write gate blocked")
        check(view["complete"] and not view["limitations"], "incomplete live view")
        parts = {component["reference"]: component["uuid"] for component in view["components"]}
        check(set(parts) == {"C1", "C2"}, "unexpected component set")
        nc = next(p for p in view["pins"] if p["id"]["symbol_uuid"] == parts["C1"]
                  and p["id"]["number"] == "2")
        check(nc["state"] == "no_connect", "prior NC state changed")
        target = ("C2", "2") if args.phase == "first" else ("C1", "1")
        pin = next(p for p in view["pins"] if p["id"]["symbol_uuid"] == parts[target[0]]
                   and p["id"]["number"] == target[1])
        check(pin["state"] in {"unconnected", "connected"}, "target pin unavailable")
        named = [net for net in view["nets"] if net["signal_name"] == "/DATA_1"]
        check(len(named) == (0 if args.phase == "first" else 1), "wrong prerequisite label count")
        if not args.execute:
            print(json.dumps({"mode": "read-only", "phase": args.phase,
                              "snapshot": view["snapshot_id"], "target_pin": pin,
                              "named_nets": named, "write_gate": observed["write_gate"]}))
            return
        result = client.tool("cicada_add_local_label", {"context_token": observed["context_token"],
                                                       "reference": target[0], "pin": target[1],
                                                       "name": "DATA_1"})
        check(result["status"] == "applied_verified" and not result["replayed_receipt"],
              "write not verified; stop and inspect receipt, never retry")
        after = client.tool("cicada_observe_live", {})["view"]
        check(after["snapshot_id"] == result["after_snapshot_id"], "state changed after verified write")
        check(after["metadata_revision"] == view["metadata_revision"], "component metadata changed")
        after_nets = [net for net in after["nets"] if net["signal_name"] == "/DATA_1"]
        check(len(after_nets) == 1, "expected exactly one named network")
        wanted = 1 if args.phase == "first" else 3
        check(len(after_nets[0]["pins"]) == wanted, "unexpected named-network pin membership")
        check(digest(schematic) == original, "MCP saved/changed source file")
        print(json.dumps({"mode": "executed", "phase": args.phase,
                          "operation_id": result["operation_id"],
                          "created_uuid": result["change"]["created_uuid"],
                          "snapshot": after["snapshot_id"],
                          "named_network_pins": after_nets[0]["pins"],
                          "disk_unchanged": True}))
    finally:
        client.close()
        check(digest(schematic) == original, "on-disk drawing changed")


if __name__ == "__main__":
    main()
