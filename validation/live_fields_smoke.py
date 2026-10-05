"""Opt-in ONE-SHOT Value/Footprint test on the saved four-resistor test diagram.

Never runs creation/recovery, saves, undoes, ACKs or changes bindings. Any uncertain
response stops execution. The exact starting snapshot and receipt count prohibit
rerunning this harness after any write. Default mode reads only.
"""
import argparse
import copy
import json
import sqlite3
import tomllib
import uuid
from contextlib import ExitStack
from pathlib import Path

from context_mcp_smoke import start
from live_connection_followup import DESIGN, DOCUMENT, partition
from live_connection_native_check import require_lower_coalescing
from live_connection_smoke import pinned_environment
from live_wiring_smoke import require
from topology_mcp_smoke import digest

INITIAL = "7ee3eedbb9a1d56a7ed619daebf12117734478cd77a67edba2127b996021cc6d"
RECOVERED_INITIAL = "e5cff0e44c0cf234f37457e37ab8a334be47d09e3439b52b8022e0d53fe33d70"
SAVED_HASH = "e1839ebc050a9d0a2017f4c205c8e698007608fd01a36fa4939970aacf03bfe0"
SYMBOL = "18700b4e-f522-4a03-8f6a-81b9a5db39fc"
FOOTPRINT = "Resistor_SMD:R_0603_1608Metric"
FAILED_OPERATION = "257e4f62-f509-4b04-b77b-8e1bfffdba7e"


def require_start(view, count, expected_count=10, expected_snapshot=INITIAL):
    require(count == expected_count, "workspace used after reviewed baseline; never rerun execution")
    require(view["complete"] and view["schematic_uuid"] == DOCUMENT and view["snapshot_id"] == expected_snapshot,
            "starting document/snapshot changed")
    target = [c for c in view["components"] if c["uuid"] == SYMBOL]
    require(len(target) == 1 and target[0]["reference"] == "R1"
            and target[0]["value"] == "R" and target[0]["footprint"] == "", "wrong initial R1")


def require_recovery_receipt(recovery, view):
    receipt = recovery["receipt"]
    audit = receipt["reconciliation"]
    require(recovery["current_view"]["snapshot_id"] == view["snapshot_id"],
            "recovery state changed since current read")
    require(receipt["operation_id"] == FAILED_OPERATION and receipt["blocked"] is False
            and receipt["result"]["status"] == "needs_reconciliation"
            and isinstance(audit, dict)
            and audit.get("operation_id") == FAILED_OPERATION
            and audit.get("user_reviewed_current_state") is True
            and audit.get("reviewed_snapshot_id") == view["snapshot_id"],
            "failed operation not explicitly reconciled against this reviewed state")


def require_step(initial, current, fields, actual_count, expected_count):
    require(actual_count == expected_count, "unexpected receipt count; stop before next operation")
    require(current["complete"] and current["schematic_uuid"] == initial["schematic_uuid"], "target changed")
    expected = copy.deepcopy(initial["components"])
    for component in expected:
        if component["uuid"] == SYMBOL:
            component.update(fields)
    require(current["components"] == expected, "unexpected component metadata changes")
    require(current["topology_revision"] == initial["topology_revision"]
            and current["pins"] == initial["pins"] and current["nets"] == initial["nets"], "topology/pins changed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--after-recovery", action="store_true",
                        help="Require reviewed reconciliation of the one failed edit; never retry it")
    parser.add_argument("--ipc-address", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-connection-smoke"
    schematic = workspace / "live-connection-smoke.kicad_sch"
    config_path = root / ".codex/konnect.toml"
    env = pinned_environment(tomllib.loads(config_path.read_text(encoding="utf-8")).get("ipc_address", ""), args.ipc_address)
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
        old_dbs = [database(root / "validation" / name) for name in ("", "live-write-smoke", "live-wire-compat-smoke")]
        def rows(db):
            return [(name, db.execute('SELECT * FROM "' + name.replace('"', '""') + '" ORDER BY rowid').fetchall())
                    for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        old_rows = [rows(db) for db in old_dbs]
        db = database(workspace)
        identity = db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone()
        require(identity[:2] == (DESIGN, DOCUMENT) and Path(identity[2]).samefile(schematic), "wrong binding")
        def acks():
            return db.execute("SELECT session_id,mode,ack_seq FROM sessions ORDER BY session_id").fetchall()
        ack_before = acks()
        old_receipts = db.execute("SELECT * FROM live_write_receipts ORDER BY rowid").fetchall()
        def audits():
            present = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='live_write_reconciliations'").fetchone()
            return (db.execute("SELECT * FROM live_write_reconciliations ORDER BY rowid").fetchall()
                    if present else None)
        old_audits = audits()
        def check_protected():
            require(db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone() == identity, "binding changed")
            require(acks() == ack_before, "session/ACK changed")
            require(db.execute("SELECT * FROM live_write_receipts ORDER BY rowid LIMIT ?", (len(old_receipts),)).fetchall() == old_receipts, "old receipts changed")
            require(audits() == old_audits, "historical reconciliation audit changed")
            require([rows(db) for db in old_dbs] == old_rows, "old database changed")
            require([digest(p) for p in protected] == hashes, "protected sources/config changed")
        def count():
            return db.execute("SELECT COUNT(*) FROM live_write_receipts").fetchone()[0]
        client = start(root, env=env)
        def call(name, fields, error=False):
            raw = client.call("tools/call", dict(name=name, arguments=fields))
            require(bool(raw.get("isError")) == error, json.dumps(raw))
            return json.loads(raw["content"][0]["text"])
        def read():
            return call("get_schematic_context", dict(workspace=str(workspace), design_id=DESIGN,
                       source="live", session_id="connection-smoke"))["view"]
        def request(view, **fields):
            return dict(workspace=str(workspace), design_id=DESIGN, schematic=str(schematic), source="live",
                        expected_snapshot_id=view["snapshot_id"], operation_id=str(uuid.uuid4()),
                        symbol_uuid=SYMBOL, reference="R1", **fields)
        try:
            current = read()
            schema = next(t["inputSchema"] for t in client.call("tools/list", {})["tools"] if t["name"] == "edit_schematic_component")
            require("symbol_uuid" in schema["properties"], "updated edit schema required")
            if not args.execute:
                print(json.dumps(dict(mode="read-only", snapshot=current["snapshot_id"], components=current["components"])))
                return
            initial_receipt_count = 11 if args.after_recovery else 10
            require_start(current, len(old_receipts), initial_receipt_count,
                          RECOVERED_INITIAL if args.after_recovery else INITIAL)
            require(digest(schematic) == SAVED_HASH, "saved file differs from reviewed version")
            if args.after_recovery:
                recovery = call("get_schematic_write_status", dict(workspace=str(workspace),
                                design_id=DESIGN, operation_id=FAILED_OPERATION))
                require_recovery_receipt(recovery, current)
            wires = require_lower_coalescing(schematic, DOCUMENT, args.ipc_address)
            initial = current
            operations = []
            expected_fields = {}
            check_protected()
            for fields in (dict(value="10k"), dict(footprint=FOOTPRINT)):
                require(count() == initial_receipt_count + len(operations),
                        "receipt count changed before dispatch")
                req = request(current, **fields)
                print(json.dumps(dict(phase="dispatch", request=req)), flush=True)
                result = call("edit_schematic_component", req)
                print(json.dumps(dict(phase="receipt", result=result)), flush=True)
                require(result["status"] == "applied_verified" and result["replayed_receipt"] is False, "STOP: unverified edit, no retry")
                current = read()
                require(current["snapshot_id"] == result["after_view"]["snapshot_id"], "changed after write")
                require(current["topology_revision"] == initial["topology_revision"] and partition(current) == partition(initial), "topology changed")
                require(result["diff"]["metadata_changed"] is True and result["diff"]["topology_changed"] is False, "wrong semantic diff")
                operations.append(req["operation_id"])
                expected_fields.update(fields)
                require_step(initial, current, expected_fields, count(), initial_receipt_count + len(operations))
                check_protected()
            stale = request(initial, value="22k")
            stale_result = call("edit_schematic_component", stale, error=True)
            require(stale_result["status"] == "refused" and stale_result["write_attempted"] is False
                    and "snapshot changed" in stale_result["reason"], "stale-snapshot probe not proven safe")
            require(read()["snapshot_id"] == current["snapshot_id"], "stale probe changed view")
            require_step(initial, current, expected_fields, count(), initial_receipt_count + 3)
            check_protected()
            noop = call("edit_schematic_component", request(current, value="10k"), error=True)
            require(noop["status"] == "refused" and noop["write_attempted"] is False
                    and "already match" in noop["reason"], "no-op not refused before dispatch")
            require(read()["snapshot_id"] == current["snapshot_id"], "no-op probe changed view")
            require_step(initial, current, expected_fields, count(), initial_receipt_count + 4)
            check_protected()
            client.close()
            client = start(root, env=env)
            replay = call("edit_schematic_component", req)
            require(replay["replayed_receipt"] is True and replay["receipt_is_current_state"] is False, "not historical replay")
            require(read()["snapshot_id"] == current["snapshot_id"], "probes/replay changed view")
            require_step(initial, current, expected_fields, count(), initial_receipt_count + 4)
            check_protected()
            require(require_lower_coalescing(schematic, DOCUMENT, args.ipc_address) == wires, "wire geometry changed")
            target = next(c for c in current["components"] if c["uuid"] == SYMBOL)
            require(target["value"] == "10k" and target["footprint"] == FOOTPRINT, "wrong final fields")
            summary = dict(result="passed", operations=operations, snapshot=current["snapshot_id"], target=target,
                           topology_unchanged=True, stale_refused=True, noop_refused=True, cross_process_replay=True,
                           editor_state="UNSAVED; no save/undo/ACK")
        finally:
            client.close()
            check_protected()
        print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
