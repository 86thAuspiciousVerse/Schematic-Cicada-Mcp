"""One-shot guarded global-label checks on the isolated two-capacitor diagram.

Default is read-only. --execute dispatches exactly one operation. The script
never saves, retries, undoes, ACKs, rebinds, or silently changes source mode.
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
    parser.add_argument("--phase", choices=("first", "merge", "third", "fourth"), required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--inspect-after", action="store_true")
    args = parser.parse_args()
    check(not (args.execute and args.inspect_after), "execute and inspect-after are exclusive")
    check(args.ipc_address.startswith("ipc://"), "explicit IPC endpoint required")
    root = Path(__file__).resolve().parent.parent
    schematic = root / "validation/live-global-label-smoke/live-global-label-smoke.kicad_sch"
    saved_digest = digest(schematic)
    client = start(root, env=dict(os.environ, KICAD_API_SOCKET=args.ipc_address))
    try:
        names = {tool["name"] for tool in client.call("tools/list", {})["tools"]}
        check("cicada_add_global_label" in names, "global-label binary not loaded")
        observed = client.tool("cicada_observe_live", {})
        view = observed["view"]
        check(Path(view["path"]).samefile(schematic), "wrong open drawing")
        check(view["complete"] and not view["limitations"], "incomplete live view")
        parts = {component["reference"]: component["uuid"] for component in view["components"]}
        check(set(parts) == {"C1", "C2"}, "unexpected component set")
        named = [net for net in view["nets"] if net["signal_name"] == "SIG_A"]
        expected_count = 1 if args.phase != "first" or args.inspect_after else 0
        check(len(named) == expected_count, "unexpected named network count")
        if args.inspect_after:
            expected_pins = {"first": 1, "merge": 2, "third": 3, "fourth": 4}[args.phase]
            check(len(named[0]["pins"]) == expected_pins, "unexpected named network membership")
            check(digest(schematic) == saved_digest, "saved drawing changed during inspection")
            print(json.dumps({"mode": "inspect-after", "phase": args.phase,
                              "snapshot": view["snapshot_id"], "named_pins": named[0]["pins"],
                              "write_gate": observed["write_gate"]}))
            return
        check(observed["write_gate"]["state"] == "no_known_blocker", "write gate is blocked")
        reference, pin_number = {
            "first": ("C1", "1"), "merge": ("C2", "1"),
            "third": ("C1", "2"), "fourth": ("C2", "2"),
        }[args.phase]
        target = next(pin for pin in view["pins"] if pin["id"]["symbol_uuid"] == parts[reference]
                      and pin["id"]["number"] == pin_number)
        check(target["state"] == "unconnected", "target pin not initially isolated")
        if named:
            check(len(named[0]["pins"]) == {"merge": 1, "third": 2, "fourth": 3}[args.phase],
                  "named network has unexpected pre-write members")
        if not args.execute:
            print(json.dumps({"mode": "read-only", "phase": args.phase,
                              "snapshot": view["snapshot_id"], "target": target,
                              "named_nets": named, "write_gate": observed["write_gate"]}))
            return
        result = client.tool("cicada_add_global_label", {
            "context_token": observed["context_token"], "reference": reference,
            "pin": pin_number, "name": "SIG_A",
        })
        check(result["status"] == "applied_verified" and not result["replayed_receipt"],
              f"write not verified; do not retry, inspect receipt: {result}")
        after = client.tool("cicada_observe_live", {})["view"]
        check(after["snapshot_id"] == result["after_snapshot_id"], "state changed after verified write")
        check(after["metadata_revision"] == view["metadata_revision"], "component metadata changed")
        after_nets = [net for net in after["nets"] if net["signal_name"] == "SIG_A"]
        check(len(after_nets) == 1, "expected exactly one named network")
        check(len(after_nets[0]["pins"]) == {"first": 1, "merge": 2, "third": 3, "fourth": 4}[args.phase],
              "unexpected named network membership")
        check(digest(schematic) == saved_digest, "MCP changed saved drawing")
        print(json.dumps({"mode": "executed", "phase": args.phase,
                          "operation_id": result["operation_id"],
                          "created_uuid": result["change"]["created_uuid"],
                          "snapshot": after["snapshot_id"],
                          "named_pins": after_nets[0]["pins"], "disk_unchanged": True}))
    finally:
        client.close()
        check(digest(schematic) == saved_digest, "saved drawing changed")


if __name__ == "__main__":
    main()
