"""Read-only acceptance of the user-reviewed recovery and successful lower wire.

Never creates/replays a wire, reconciles, saves, or ACKs. Targets only the known
disposable live-wire-compat-smoke design and its two historical operations.
"""
import json
import sqlite3
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-wire-compat-smoke"
    schematic = workspace / "live-wire-compat-smoke.kicad_sch"
    design = "27dcb0cd-0a58-4fcf-ac74-5cc6c964bbf5"
    previous = "a987ab9b-add2-4881-b617-c10e95345199"
    operation = "3042b31e-71e4-403f-b446-bf02e555fbab"
    protected = [schematic, root / "validation/ipc-smoke.kicad_sch",
                 root / "validation/live-write-smoke/live-write-smoke.kicad_sch",
                 root / ".codex/cicada-sync.json"]
    hashes = [digest(path) for path in protected]
    with sqlite3.connect((workspace / ".konnect/cicada/sync.sqlite3").as_uri() + "?mode=ro", uri=True) as db:
        def state():
            return tuple(db.execute("SELECT * FROM " + table + " ORDER BY rowid").fetchall()
                         for table in ("meta", "binding", "sessions", "observations", "deliveries",
                                       "live_write_receipts", "live_write_reconciliations"))
        initial = state()
        client = start(root)
        try:
            base = {"workspace": str(workspace), "design_id": design}
            old = client.tool("get_schematic_write_status", dict(base, operation_id=previous))
            new = client.tool("get_schematic_write_status", dict(base, operation_id=operation))
            require(old["receipt"]["result"]["status"] == "needs_reconciliation"
                    and old["receipt"]["blocked"] is False, "historical result must be preserved")
            audit = old["receipt"]["reconciliation"]
            require(audit["resolution"] == "accept_current_state"
                    and audit["user_reviewed_current_state"] is True, "missing user-reviewed audit")
            receipt = new["receipt"]["result"]
            require(receipt["status"] == "applied_verified" and new["receipt"]["blocked"] is False
                    and receipt["dispatch_completed"] is True
                    and receipt["response_document_present"] is False, "successful wire evidence missing")
            view = new["current_view"]
            require(view["complete"] and view["snapshot_id"] == receipt["after_view"]["snapshot_id"],
                    "live state changed since this test; do not infer current success from a receipt")
            require(old["current_view"]["snapshot_id"] == view["snapshot_id"], "live state changed during inspection")
            refs = {c["uuid"]: c["reference"] for c in view["components"]}
            nets = sorted(sorted(refs[p["symbol_uuid"]] + "." + p["number"] for p in n["pins"])
                          for n in view["nets"])
            require(len(refs) == 2 and nets == [["R1.1", "R2.1"], ["R1.2", "R2.2"]], "wrong final topology")
            identity = db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone()
            require(identity[:2] == (design, "c620b511-ab2e-472e-906a-08aa445c584b")
                    and Path(identity[2]).samefile(schematic), "bound identity changed")
            # binding.head is a published observation sequence, NOT identity.
            # A session row exists before ACK; null ack_seq means unacknowledged.
            require(db.execute("SELECT session_id,mode,ack_seq FROM sessions").fetchall()
                    == [("01a0b431-dbe8-7a32-acfa-d2940e11fa2a", "live", None)], "ACK baseline changed")
            summary = {"result": "passed", "operation_id": operation,
                       "created_uuid": receipt["created_uuid"], "snapshot_id": view["snapshot_id"],
                       "nets": nets, "historical_result_preserved": True,
                       "checked_database_rows_and_protected_files_unchanged": True}
        finally:
            client.close()
            require(state() == initial, "read-only inspection changed store state")
            require([digest(path) for path in protected] == hashes, "protected file changed")
        print(json.dumps(summary))


if __name__ == "__main__":
    main()
