"""Inspect completed follow-up + replay its known successful receipt, no new write.

Never runs the one-shot creation harness. All statuses must be successful before
replay, and all database/file hashes and native geometry must remain unchanged.
"""
import argparse
import json
import tomllib
from pathlib import Path

from context_mcp_smoke import start
from live_connection_followup import DESIGN, DOCUMENT, REVIEWED_OP, partition
from live_connection_native_check import require_lower_coalescing
from live_connection_smoke import pinned_environment
from live_wiring_smoke import require
from topology_mcp_smoke import digest

OPERATIONS = ["223ee03f-12aa-4a30-bbcf-48772af8a8ee", "2e6b9f2b-b4c7-4299-ad12-a5006b164545",
              "c78ffbe6-0494-437a-93bd-db025f890f4e"]
SNAPSHOT = "ab69b64b34f18e70e2d2f730625772610d3f74aac8c323a10e08f421bb6bcb4d"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ipc-address", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-connection-smoke"
    schematic = workspace / "live-connection-smoke.kicad_sch"
    config_path = root / ".codex/konnect.toml"
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    env = pinned_environment(config.get("ipc_address", ""), args.ipc_address)
    directories = [root / "validation" / n for n in ("", "live-write-smoke", "live-wire-compat-smoke", "live-connection-smoke")]
    protected = [config_path, root / ".codex/cicada-sync.json"]
    for directory in directories:
        protected += [directory / ".konnect/cicada/sync.sqlite3",
                      directory / ((directory.name if directory.name != "validation" else "ipc-smoke") + ".kicad_sch")]
    def protected_hashes():
        paths = set(protected)
        for directory in directories:
            paths.update((directory / ".konnect/cicada").glob("sync.sqlite3-*"))
        return {str(p): digest(p) for p in paths}
    hashes = protected_hashes()
    client = start(root, env=env)
    def call(name, fields):
        response = client.call("tools/call", dict(name=name, arguments=fields))
        require(not response.get("isError"), json.dumps(response))
        return json.loads(response["content"][0]["text"])
    def status(operation):
        return call("get_schematic_write_status", dict(workspace=str(workspace), design_id=DESIGN,
                                                       operation_id=operation))
    try:
        old = status(REVIEWED_OP)["receipt"]
        require(old["blocked"] is False and old["result"]["status"] == "needs_reconciliation"
                and old["reconciliation"]["user_reviewed_current_state"] is True, "historical audit missing")
        for operation in OPERATIONS:
            checked = status(operation)
            require(checked["receipt"]["result"]["status"] == "applied_verified"
                    and checked["receipt"]["blocked"] is False, "operation not verified; no replay")
            require(checked["current_view"]["snapshot_id"] == SNAPSHOT, "current state changed")
        current = checked["current_view"]
        require(partition(current) == [["R1.1", "R2.1", "R3.1", "R4.1"],
                                       ["R1.2", "R2.2", "R3.2", "R4.2"]], "wrong partition")
        wires = require_lower_coalescing(schematic, DOCUMENT, args.ipc_address)
        request = dict(workspace=str(workspace), design_id=DESIGN, source="live", schematic=str(schematic),
                       operation_id=OPERATIONS[-1], expected_snapshot_id=checked["receipt"]["result"]["before_snapshot_id"],
                       x1=101.6, y1=80.01, x2=127, y2=105.41, route_order="vertical_first")
        replay = call("add_schematic_connection", request)
        require(replay["replayed_receipt"] is True and replay["receipt_is_current_state"] is False,
                "known-success replay must return history only")
        require(status(OPERATIONS[-1])["current_view"]["snapshot_id"] == SNAPSHOT, "replay changed view")
        require(require_lower_coalescing(schematic, DOCUMENT, args.ipc_address) == wires, "native geometry changed")
        require(status(REVIEWED_OP)["receipt"] == old, "historical audit/result changed")
    finally:
        client.close()
        require(protected_hashes() == hashes, "protected database/source/config or sidecar set changed")
    print(json.dumps(dict(result="passed", operations=OPERATIONS, snapshot=SNAPSHOT, partition=partition(current),
                          native_wires=wires, cross_process_integer_replay=True, protected_hashes_unchanged=True)))


if __name__ == "__main__":
    main()
