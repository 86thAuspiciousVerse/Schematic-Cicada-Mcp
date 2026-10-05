"""Read a real historical test receipt through new MCP tools; NEVER unlock it.

Positive acceptance is tested on disposable stores in Rust. This smoke checks
tool registration, state honesty and refusal of a successful historical receipt.
"""
import json
import sqlite3
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest


def main():
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-write-smoke"
    db = workspace / ".konnect/cicada/sync.sqlite3"
    operation = "cd61323b-c69c-4b90-9e21-8213dbd2170f"
    with sqlite3.connect(db.as_uri() + "?mode=ro", uri=True) as conn:
        design, schematic = conn.execute("SELECT design_id,path FROM binding").fetchone()
        def state():
            return (conn.execute("SELECT * FROM live_write_receipts ORDER BY operation_id").fetchall(),
                    conn.execute("SELECT * FROM sessions ORDER BY session_id").fetchall(),
                    conn.execute("SELECT COUNT(*) FROM observations").fetchone())
        before = state()
        saved_hash = digest(Path(schematic))
        client = start(root)
        try:
            names = {tool["name"] for tool in client.call("tools/list", {})["tools"]}
            assert {"get_schematic_write_status", "reconcile_schematic_operation"} <= names
            args = {"workspace": str(workspace), "design_id": design, "operation_id": operation}
            result = client.tool("get_schematic_write_status", args)
            assert result["receipt"]["result"]["status"] == "applied_verified"
            assert result["receipt"]["can_accept_current_state"] is False
            assert result["status"] in ("inspected", "live_state_unavailable")
            if result["status"] == "live_state_unavailable":
                assert result["current_view"] is None and result["can_reconcile_now"] is False
            client.tool("reconcile_schematic_operation", dict(args,
                expected_receipt_revision=result["receipt"]["receipt_revision"],
                expected_snapshot_id="0" * 64, user_reviewed_current_state=False,
                reason="smoke refusal only; no user acceptance"), expect_error=True)
            assert state() == before and digest(Path(schematic)) == saved_hash
            print(json.dumps({"result": "passed", "live_status": result["status"],
                "historical_status": result["receipt"]["result"]["status"],
                "source_receipts_ack_observations_unchanged": True,
                "positive_reconciliation": "not attempted on real state"}))
        finally:
            client.close()


if __name__ == "__main__":
    main()
