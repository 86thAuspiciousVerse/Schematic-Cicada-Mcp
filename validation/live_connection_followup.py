"""One-shot lower-pin test on the explicitly reviewed four-resistor drawing.

Not a resume/retry harness: the upper connection is never dispatched again.
Default is read-only. Refuses execution after any additional receipt is present.
"""
import argparse
import json
import sqlite3
import tomllib
import uuid
from contextlib import ExitStack
from pathlib import Path

from context_mcp_smoke import start
from live_connection_smoke import pinned_environment
from live_wiring_smoke import require
from topology_mcp_smoke import digest
from live_connection_native_check import require_lower_coalescing

DESIGN = "4692e8db-064a-423f-89c1-c83f56c148cd"
DOCUMENT = "e6750783-cc3b-474a-965f-ef317fd4c251"
REVIEWED_OP = "49a32d98-1df8-4148-8d88-7af80e366a6e"
REVIEWED_SNAPSHOT = "a71e939548fe5c95d2a29a9d06f1e3b020377ad3a28b876b740287c22a2cab9e"


def partition(view):
    refs = {c["uuid"]: c["reference"] for c in view["components"]}
    return sorted(sorted(refs[p["symbol_uuid"]] + "." + p["number"]
                         for p in n["pins"]) for n in view["nets"])


def require_start(view, receipt_count, receipt):
    require(receipt_count == 7, "used follow-up workspace; never rerun execution")
    require(view["complete"] and view["snapshot_id"] == REVIEWED_SNAPSHOT,
            "live drawing differs from the explicitly reviewed starting state")
    require(view["schematic_uuid"] == DOCUMENT, "wrong live document")
    require(partition(view) == sorted([["R1.1", "R2.1", "R3.1", "R4.1"],
                                      ["R1.2"], ["R2.2"], ["R3.2"], ["R4.2"]]),
            "wrong starting network partition")
    audit = receipt.get("reconciliation") or {}
    require(receipt["blocked"] is False and receipt["result"]["status"] == "needs_reconciliation"
            and audit.get("user_reviewed_current_state") is True
            and audit.get("reviewed_snapshot_id") == REVIEWED_SNAPSHOT,
            "explicit reviewed recovery required; script never performs recovery")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--ipc-address", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-connection-smoke"
    schematic = workspace / "live-connection-smoke.kicad_sch"
    config_path = root / ".codex/konnect.toml"
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    env = pinned_environment(config.get("ipc_address", ""), args.ipc_address)
    protected = [config_path, root / ".codex/cicada-sync.json", schematic,
                 root / "validation/ipc-smoke.kicad_sch",
                 root / "validation/live-write-smoke/live-write-smoke.kicad_sch",
                 root / "validation/live-wire-compat-smoke/live-wire-compat-smoke.kicad_sch"]
    hashes = [digest(p) for p in protected]
    with ExitStack() as stack:
        def database(directory):
            db = sqlite3.connect((directory / ".konnect/cicada/sync.sqlite3").as_uri() + "?mode=ro", uri=True)
            stack.callback(db.close)
            return db
        old_dbs = [database(root / "validation" / name)
                   for name in ("", "live-write-smoke", "live-wire-compat-smoke")]
        def old_state():
            return [[(name, db.execute('SELECT * FROM "' + name.replace('"', '""') + '" ORDER BY rowid').fetchall())
                     for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
                    for db in old_dbs]
        old_rows = old_state()
        db = database(workspace)
        identity = db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone()
        require(identity[:2] == (DESIGN, DOCUMENT) and Path(identity[2]).samefile(schematic), "wrong binding")
        def acknowledgements():
            return db.execute("SELECT session_id,mode,ack_seq FROM sessions ORDER BY session_id").fetchall()
        ack_before = acknowledgements()
        common = dict(workspace=str(workspace), design_id=DESIGN, source="live", schematic=str(schematic))
        context = dict(workspace=str(workspace), design_id=DESIGN, source="live", session_id="connection-smoke")
        status_args = dict(workspace=str(workspace), design_id=DESIGN, operation_id=REVIEWED_OP)
        client = start(root, env=env)
        def call(name, fields):
            response = client.call("tools/call", dict(name=name, arguments=fields))
            require(not response.get("isError"), json.dumps(response))
            return json.loads(response["content"][0]["text"])
        def read():
            return call("get_schematic_context", context)["view"]
        try:
            current = read()
            reviewed = call("get_schematic_write_status", status_args)["receipt"]
            if not args.execute:
                print(json.dumps(dict(mode="read-only", snapshot=current["snapshot_id"],
                                      partition=partition(current), blocked=reviewed["blocked"])))
                return
            count = db.execute("SELECT COUNT(*) FROM live_write_receipts").fetchone()[0]
            require_start(current, count, reviewed)
            schema = next(t["inputSchema"] for t in client.call("tools/list", {})["tools"]
                          if t["name"] == "add_schematic_connection")
            require("route_order" in schema["properties"], "updated connection binary required")
            metadata = current["metadata_revision"]
            top = ["R1.1", "R2.1", "R3.1", "R4.1"]
            steps = [
                (dict(x1=76.2, y1=80.01, x2=101.6, y2=80.01), [top, ["R1.2", "R2.2"], ["R3.2"], ["R4.2"]]),
                (dict(x1=127.0, y1=105.41, x2=152.4, y2=105.41), [top, ["R1.2", "R2.2"], ["R3.2", "R4.2"]]),
                (dict(x1=101.6, y1=80.01, x2=127.0, y2=105.41, route_order="vertical_first"),
                 [top, ["R1.2", "R2.2", "R3.2", "R4.2"]]),
            ]
            operations = []
            for geometry, expected in steps:
                request = dict(common, expected_snapshot_id=current["snapshot_id"],
                               operation_id=str(uuid.uuid4()), **geometry)
                print(json.dumps(dict(phase="dispatch", request=request)), flush=True)
                result = call("add_schematic_connection", request)
                print(json.dumps(dict(phase="receipt", result=result)), flush=True)
                require(result["status"] == "applied_verified" and result["replayed_receipt"] is False,
                        "STOP: uncertain write; no retry or new ID")
                current = read()
                require(current["snapshot_id"] == result["after_view"]["snapshot_id"], "changed after write")
                require(partition(current) == sorted(expected), "wrong full network partition")
                require(current["metadata_revision"] == metadata, "metadata changed")
                operations.append(request["operation_id"])
            require(len(result["creation_reply_uuids"]) == 2 and 1 <= len(result["created_uuids"]) <= 2,
                    "invalid returned/surviving new-ID sets")
            # KiCad may retain the old OR the new horizontal UUID. Prove actual
            # whole-span coalescing by raw geometry, not by survivor count.
            require_lower_coalescing(schematic, DOCUMENT, args.ipc_address)
            client.close()
            client = start(root, env=env)
            replay = call("add_schematic_connection", dict(request, x2=127))
            require(replay["replayed_receipt"] is True and replay["receipt_is_current_state"] is False,
                    "cross-process replay not historical")
            require(read()["snapshot_id"] == current["snapshot_id"], "replay changed live state")
            require(call("get_schematic_write_status", status_args)["receipt"] == reviewed,
                    "reviewed historical receipt or audit changed")
            summary = dict(result="passed", operations=operations, snapshot=current["snapshot_id"],
                           partition=partition(current), creation_reply_uuids=result["creation_reply_uuids"],
                           created_uuids=result["created_uuids"], cross_process_replay=True,
                           editor_state="UNSAVED; no save/undo/ACK")
        finally:
            client.close()
            require(db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone() == identity, "binding changed")
            require(acknowledgements() == ack_before, "session/ACK changed")
            require(old_state() == old_rows, "protected old database changed")
            require([digest(p) for p in protected] == hashes, "protected sources/config changed")
        print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
