"""Known historical receipt replay ONLY; never creates a new operation.

Requires the original disposable design and successful lower-wire receipt.
Checks numeric spelling compatibility without assuming historic geometry is still
on screen. No save, ACK, rebind, recovery or direct DB write.
"""
import json
import sqlite3
from contextlib import ExitStack
from pathlib import Path

from context_mcp_smoke import start
from live_wire_result_smoke import require
from topology_mcp_smoke import digest


def main():
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-wire-compat-smoke"
    schematic = workspace / "live-wire-compat-smoke.kicad_sch"
    design = "27dcb0cd-0a58-4fcf-ac74-5cc6c964bbf5"
    operation = "3042b31e-71e4-403f-b446-bf02e555fbab"
    legacy_hash = "f4b646795e7e84b9575d89c9128a5c7d75443dfee20c4bacb7ac2af895d1b68f"
    protected = [schematic, root / "validation/ipc-smoke.kicad_sch",
                 root / "validation/live-write-smoke/live-write-smoke.kicad_sch",
                 root / ".codex/cicada-sync.json"]
    hashes = [digest(p) for p in protected]
    with ExitStack() as stack:
        databases = []
        for directory in [workspace, root / "validation", root / "validation/live-write-smoke"]:
            db = sqlite3.connect((directory / ".konnect/cicada/sync.sqlite3").as_uri() + "?mode=ro", uri=True)
            stack.callback(db.close)
            databases.append(db)

        def state():
            snapshots = []
            for db in databases:
                tables = [row[0] for row in db.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
                snapshots.append([(name, db.execute('SELECT * FROM "' + name.replace('"', '""')
                                                   + '" ORDER BY rowid').fetchall()) for name in tables])
            return snapshots

        db = databases[0]
        identity = db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone()
        require(identity[:2] == (design, "c620b511-ab2e-472e-906a-08aa445c584b")
                and Path(identity[2]).samefile(schematic), "not the original disposable design")
        row = db.execute("SELECT intent,result_json,blocked FROM live_write_receipts WHERE operation_id=?",
                         (operation,)).fetchone()
        require(row is not None and row[0] == legacy_hash and row[2] == 0,
                "known successful legacy receipt required; no new operation allowed")
        historical = json.loads(row[1])
        require(historical["status"] == "applied_verified" and historical["dispatch_completed"] is True,
                "not the known completed operation")
        initial = state()
        client = start(root)
        try:
            base = {"workspace": str(workspace), "design_id": design, "operation_id": operation}
            before = client.tool("get_schematic_write_status", base)["current_view"]
            require(before is not None and before["complete"], "current live state must be readable")
            args = dict(base, schematic=str(schematic), source="live",
                        expected_snapshot_id="86dbc446b4f0f50b258b55f7e7d06e5c84a0a2e8241923a4c9cad81372d9e58c",
                        x1=101.6, y1=80.01, x2=127, y2=80.01)
            for value in (127, 127.0):
                result = client.tool("add_wire", dict(args, x2=value))
                require(result["replayed_receipt"] is True and result["receipt_is_current_state"] is False,
                        "must replay historical receipt, never dispatch")
                result.pop("replayed_receipt")
                result.pop("receipt_is_current_state")
                original = dict(historical)
                original.pop("replayed_receipt", None)
                original.pop("receipt_is_current_state", None)
                require(result == original, "history changed")
            refused = client.tool("add_wire", dict(args, x2=128), expect_error=True)
            require("operation_id reused with different arguments" in json.dumps(refused),
                    "different coordinate must be refused by identity check")
            after = client.tool("get_schematic_write_status", base)["current_view"]
            require(after["snapshot_id"] == before["snapshot_id"], "live state changed during replay")
            summary = {"result": "passed", "legacy_integer_and_float_replay": True,
                       "actual_coordinate_change": "refused", "current_components": len(after["components"]),
                       "current_snapshot": after["snapshot_id"],
                       "historical_snapshot": historical["after_view"]["snapshot_id"],
                       "live_state_and_all_three_stores_and_protected_files_unchanged": True}
        finally:
            client.close()
            require(state() == initial, "database state changed")
            require([digest(p) for p in protected] == hashes, "protected source/config changed")
        print(json.dumps(summary))


if __name__ == "__main__":
    main()
