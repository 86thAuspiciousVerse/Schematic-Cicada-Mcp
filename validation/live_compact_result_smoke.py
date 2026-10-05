"""Check compact facade responses, chaining and retained receipts on a named test drawing.

Read-only by default. --execute temporarily changes one Value and restores it
using the returned next token. Never saves, switches sources, ACKs or retries
an uncertain write. A failure leaves evidence for explicit reconciliation.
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
    parser.add_argument("--schematic", type=Path, required=True)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--ipc-address", required=True)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    schematic = args.schematic.resolve()
    check(schematic.is_relative_to(root / "validation"), "test drawings only")
    check(args.ipc_address.startswith("ipc://"), "explicit IPC endpoint required")
    disk_before = digest(schematic)
    client = start(root, env=dict(os.environ, KICAD_API_SOCKET=args.ipc_address))
    try:
        observed = client.tool("cicada_observe_live", {})
        before = observed["view"]
        check(Path(before["path"]).samefile(schematic), "wrong open drawing")
        check(before["complete"] and not before["limitations"], "incomplete view")
        check(observed["write_gate"]["state"] == "no_known_blocker", "write gate blocked")
        components = [c for c in before["components"] if c["reference"] == args.reference]
        check(len(components) == 1, "ambiguous component")
        original = components[0]["value"]
        if not args.execute:
            print(json.dumps({"mode": "read-only", "value": original, "snapshot": before["snapshot_id"]}))
            return
        semantic = {"reference": args.reference, "value": original + "_compact_smoke"}
        request = dict(semantic, context_token=observed["context_token"])
        result = client.tool("cicada_set_fields", request)
        check(result["status"] == "applied_verified" and not result["requires_reconciliation"],
              "write uncertain; inspect receipt, do not retry")
        check("after_view" not in result and "diff" not in result, "full view leaked")
        check(result["change"]["metadata_changed"] and not result["change"]["topology_changed"],
              "incorrect summary")
        receipt = client.tool("cicada_find_receipt", {
            "workspace": observed["workspace"], "context_token": observed["context_token"],
            "operation": "set_fields", "arguments": semantic})["receipt"]["result"]
        check(receipt["after_view"]["snapshot_id"] == result["after_snapshot_id"],
              "full durable receipt missing")
        compact_bytes = len(json.dumps(result).encode())
        full_bytes = len(json.dumps(receipt).encode())
        check(compact_bytes < full_bytes, "success response not reduced")
        restored = client.tool("cicada_set_fields", {
            "context_token": result["next_context_token"], "reference": args.reference, "value": original})
        check(restored["status"] == "applied_verified", "restore uncertain; inspect receipt")
        replay = client.tool("cicada_set_fields", request)
        check(replay["replayed_receipt"] and "next_context_token" not in replay
              and replay["next_action"] == "observe_live", "historical replay granted authority")
        after = client.tool("cicada_observe_live", {})["view"]
        check(after["snapshot_id"] == restored["after_snapshot_id"], "restore token/readback mismatch")
        check(after["topology_revision"] == before["topology_revision"]
              and after["metadata_revision"] == before["metadata_revision"], "original state not restored")
        print(json.dumps({"result": "passed", "compact_bytes": compact_bytes, "full_receipt_bytes": full_bytes,
                          "token_chaining": True, "replay_without_authority": True,
                          "original_semantics_restored": True, "saved_file_unchanged": digest(schematic) == disk_before}))
    finally:
        client.close()
        check(digest(schematic) == disk_before, "saved file changed")


if __name__ == "__main__":
    main()
