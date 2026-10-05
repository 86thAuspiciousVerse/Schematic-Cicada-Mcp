"""Persistent-context tests over real stdio MCP processes, disposable source only.

Edits only a temporary copied fixture through existing MCP tools. Never opens,
edits or saves the user's live KiCad document. Reuses the normal project binary.
"""
import argparse
import concurrent.futures
from contextlib import closing
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from topology_mcp_smoke import Client, digest


def start(root, *, env=None, binary=None):
    client = Client(root, env=env, binary=binary)
    try:
        client.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                  "clientInfo": {"name": "cicada-context-smoke", "version": "1"}})
        names = {tool["name"] for tool in client.call("tools/list", {})["tools"]}
        assert {"bind_schematic_context", "get_schematic_context", "acknowledge_schematic_context"} <= names
        return client
    except BaseException:
        client.close()
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path)
    options = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    fixture = root / "community/Konnect/crates/konnect-core/tests/fixtures/no_connect_carry_kicad10.kicad_sch"
    original_digest = digest(fixture)
    with tempfile.TemporaryDirectory(prefix="cicada-context-") as tmp:
        workspace = Path(tmp)
        schematic = workspace / "circuit.kicad_sch"
        shutil.copyfile(fixture, schematic)
        baseline_digest = digest(schematic)
        args = {"workspace": str(workspace), "schematic": str(schematic), "source": "file"}
        first = start(root, binary=options.binary)
        try:
            binding = first.tool("bind_schematic_context", args)
            design = binding["binding"]["design_id"]
            context_args = {"workspace": str(workspace), "design_id": design,
                            "session_id": "smoke-main", "source": "file"}
            ack_args = {k: context_args[k] for k in ("workspace", "design_id", "session_id")}
            tools = first.call("tools/list", {})["tools"]
            schema = next(t["inputSchema"] for t in tools if t["name"] == "get_schematic_context")
            assert schema["properties"]["allow_source_transition"]["type"] == "boolean"
            initial = first.tool("get_schematic_context", dict(context_args, allow_source_transition=True))
            assert initial["status"] == "initial_baseline" and initial["diff"] is None
            assert initial["source_transition"] is None
            assert initial["baseline_advanced"] is False
            first.tool("acknowledge_schematic_context", dict(ack_args, delivery_id=initial["delivery_id"]))
            assert digest(schematic) == baseline_digest
        finally:
            first.close()

        second = start(root, binary=options.binary)
        try:
            assert second.tool("bind_schematic_context", args)["binding"]["design_id"] == design
            resumed = second.tool("get_schematic_context", context_args)
            assert resumed["acknowledged_sequence"] == initial["observation_sequence"]
            assert not resumed["diff"]["topology_changed"] and not resumed["diff"]["metadata_changed"]
            second.tool("edit_schematic_component", {"schematic": str(schematic), "reference": "R2", "value": "22k"})
            changed = second.tool("get_schematic_context", context_args)
            assert changed["diff"]["metadata_changed"] and not changed["diff"]["topology_changed"]
            # Simulate a message/context that was collected but never acknowledged.
        finally:
            second.close()

        third, fourth = start(root, binary=options.binary), None
        try:
            pending = third.tool("get_schematic_context", context_args)
            assert pending["diff"] == changed["diff"]
            assert pending["acknowledged_sequence"] == initial["observation_sequence"]
            other_session = dict(context_args, session_id="smoke-other")
            assert third.tool("get_schematic_context", other_session)["diff"] is None
            third.tool("acknowledge_schematic_context", dict(ack_args, session_id="smoke-other",
                       delivery_id=pending["delivery_id"]), expect_error=True)
            fourth = start(root, binary=options.binary)
            # Two actual MCP processes concurrently ACK the same durable delivery.
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                futures = [executor.submit(client.tool, "acknowledge_schematic_context",
                                           dict(ack_args, delivery_id=pending["delivery_id"]))
                           for client in (third, fourth)]
                replies = [f.result() for f in futures]
            assert sum(reply["baseline_advanced"] for reply in replies) == 1
            third.tool("acknowledge_schematic_context", dict(ack_args, delivery_id=changed["delivery_id"]), expect_error=True)
            now = third.tool("get_schematic_context", context_args)
            assert not now["diff"]["topology_changed"] and not now["diff"]["metadata_changed"]
            # Saved file is closed; wrong mode fails without falling back or consuming state.
            third.tool("get_schematic_context", dict(context_args, source="live"), expect_error=True)
            def stored_state():
                with closing(sqlite3.connect(f"file:{(workspace / '.konnect/cicada/sync.sqlite3').as_posix()}?mode=ro", uri=True)) as db:
                    return (
                        db.execute("SELECT mode,ack_seq FROM sessions WHERE session_id='smoke-main'").fetchone(),
                        db.execute("SELECT head FROM binding").fetchone(),
                        db.execute("SELECT COUNT(*) FROM observations").fetchone(),
                        db.execute("SELECT COUNT(*) FROM deliveries").fetchone(),
                    )
            before = stored_state()
            # Explicit permission cannot turn a failed live capture into a file fallback.
            failed_live = third.tool("get_schematic_context", dict(context_args, source="live", allow_source_transition=True), expect_error=True)
            live_error = " ".join(c.get("text", "") for c in failed_live["content"])
            assert any(marker in live_error for marker in (
                "live IPC endpoint unavailable", "open editor is not the explicit root schematic target",
                "exactly one addressable schematic document is required",
            )), live_error
            assert stored_state() == before
            invalid = third.tool("get_schematic_context", dict(context_args, allow_source_transition="true"), expect_error=True)
            invalid_detail = json.loads(invalid["content"][0]["text"])
            assert invalid_detail["error"]["kind"] == "invalid_argument", invalid_detail
            assert invalid_detail["error"]["field"] == "allow_source_transition", invalid_detail
            assert "boolean" in invalid_detail["error"]["reason"], invalid_detail
            assert stored_state() == before
            saved = schematic.read_bytes()
            try:
                schematic.write_text("(wrong_document)", encoding="utf-8")
                failed_file = third.tool("get_schematic_context", dict(context_args, allow_source_transition=True), expect_error=True)
                assert "expected kicad_sch document" in str(failed_file), failed_file
                assert stored_state() == before
            finally:
                schematic.write_bytes(saved)
            assert third.tool("get_schematic_context", context_args)["acknowledged_sequence"] == pending["observation_sequence"]
            print(json.dumps({"result": "passed", "fresh_mcp_processes": 4,
                              "no_explicit_toolset_load": True, "persisted_design_id": design,
                              "restart_restores_baseline": True, "unacknowledged_delta_survives_restart": True,
                              "cross_session_and_stale_ack": "refused", "cross_process_ack": "one advance, one idempotent",
                              "metadata_change_without_rewire": True, "source_mode_failure_retains_baseline": True,
                              "explicit_source_capture_failure_publishes_nothing": True,
                              "invalid_transition_argument_and_file_failure_preserve_state": True,
                              "edited_only_disposable_copy": True}))
        finally:
            third.close()
            if fourth:
                fourth.close()
    assert digest(fixture) == original_digest


if __name__ == "__main__":
    main()
