"""One-shot live NC smoke on the bound disposable capacitor drawing only.

Default is read-only. --execute makes exactly one guarded MCP write, never
saves, retries, undoes, ACKs or changes an existing project's binding.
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


def pinned_environment(address):
    check(address.startswith("ipc://") and len(address) > 6, "explicit IPC address required")
    return dict(os.environ, KICAD_API_SOCKET=address)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ipc-address", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--inspect-after", action="store_true")
    args = parser.parse_args()
    check(not (args.execute and args.inspect_after), "execute and inspect-after are exclusive")
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-wire-compat-smoke"
    schematic = workspace / "live-wire-compat-smoke.kicad_sch"
    original = digest(schematic)
    client = start(root, env=pinned_environment(args.ipc_address))
    try:
        names = {tool["name"] for tool in client.call("tools/list", {})["tools"]}
        check("cicada_mark_no_connect" in names, "new MCP binary not loaded")
        context = client.tool("cicada_observe_live", {})
        view = context["view"]
        check(Path(view["path"]).samefile(schematic), "wrong open diagram")
        if not args.inspect_after:
            check(context["write_gate"]["state"] == "no_known_blocker", "project write gate is not clear")
        check(view["complete"] and not view["limitations"], "incomplete topology")
        refs = {component["reference"] for component in view["components"]}
        check(refs == {"C1", "C2"}, "unexpected component set")
        c1 = next(component for component in view["components"] if component["reference"] == "C1")
        pin = next(pin for pin in view["pins"]
                   if pin["id"]["symbol_uuid"] == c1["uuid"] and pin["id"]["number"] == "2")
        if args.inspect_after:
            check(pin["state"] == "no_connect", "C1.2 is not marked NC")
            check(digest(schematic) == original, "saved schematic changed during inspection")
            print(json.dumps({"mode": "inspect-after", "snapshot": view["snapshot_id"],
                              "write_gate": context["write_gate"], "pin": pin,
                              "disk_unchanged_during_inspection": True}))
            return
        check(pin["state"] == "unconnected", "C1.2 must be initially unconnected")
        if not args.execute:
            print(json.dumps({"mode": "read-only", "snapshot": view["snapshot_id"],
                              "write_gate": context["write_gate"], "pin": pin}))
            return
        before = view["snapshot_id"]
        result = client.tool("cicada_mark_no_connect", {"context_token": context["context_token"],
                                                        "reference": "C1", "pin": "2"})
        check(result["status"] == "applied_verified" and not result["replayed_receipt"],
              "write not verified; STOP and inspect durable receipt; do not retry")
        after = client.tool("cicada_observe_live", {})["view"]
        check(after["snapshot_id"] == result["after_snapshot_id"],
              "live state changed after write")
        changed = next(candidate for candidate in after["pins"] if candidate["id"] == pin["id"])
        check(changed["state"] == "no_connect", "NC not in derived topology")
        check(after["metadata_revision"] == view["metadata_revision"], "metadata changed")
        check(after["topology_revision"] != view["topology_revision"], "topology unchanged")
        check(digest(schematic) == original, "MCP saved/changed on-disk schematic")
        print(json.dumps({"mode": "executed", "operation_id": result["operation_id"],
                          "created_uuid": result["change"]["created_uuid"], "before": before,
                          "after": after["snapshot_id"], "disk_unchanged": True}))
    finally:
        client.close()
        check(digest(schematic) == original, "on-disk schematic changed")


if __name__ == "__main__":
    main()
