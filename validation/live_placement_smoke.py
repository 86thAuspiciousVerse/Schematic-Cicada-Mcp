"""Explicit opt-in: place ONE resistor only in the dedicated initially empty live test diagram.

Never saves, undoes, deletes, modifies the original selection diagram, or ACKs.
All source writes use the existing add_schematic_component MCP tool.
"""
import argparse
import json
import uuid
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    workspace = root / "validation/live-write-smoke"
    schematic = workspace / "live-write-smoke.kicad_sch"
    original = root / "validation/ipc-smoke.kicad_sch"
    saved_hash, original_hash = digest(schematic), digest(original)
    client = start(root)
    try:
        tools = client.call("tools/list", {})["tools"]
        placement = next(t for t in tools if t["name"] == "add_schematic_component")
        assert "expected_snapshot_id" in placement["inputSchema"]["properties"]
        binding = client.tool("bind_schematic_context", {
            "workspace": str(workspace), "schematic": str(schematic), "source": "live"})
        context = {"workspace": str(workspace), "design_id": binding["binding"]["design_id"],
                   "session_id": "live-placement-smoke", "source": "live"}
        before = client.tool("get_schematic_context", context)
        print(json.dumps({"phase": "before", "view": before["view"]}), flush=True)
        if not args.execute:
            return
        assert before["view"]["components"] == [], "Only run placement on an empty test diagram; no automatic retry"
        place = {"schematic": str(schematic), "source": "live", "workspace": str(workspace),
                 "design_id": context["design_id"], "lib_id": "Device:R", "reference": "R1",
                 "x": 101.6, "y": 76.2, "expected_snapshot_id": before["view"]["snapshot_id"],
                 "operation_id": str(uuid.uuid4())}
        refused = client.call("tools/call", {"name": "add_schematic_component",
            "arguments": dict(place, expected_snapshot_id="0" * 64, operation_id=str(uuid.uuid4()))})
        assert refused.get("isError"), refused
        refused_data = json.loads(refused["content"][0]["text"])
        assert refused_data["status"] == "refused" and refused_data["write_attempted"] is False
        # Existing file path must still reject an editor-open diagram.
        client.tool("add_schematic_component", {"schematic": str(schematic), "lib_id": "Device:R",
                    "reference": "R99", "x": 50, "y": 50}, expect_error=True)
        guarded = client.tool("get_schematic_context", context)
        assert guarded["view"]["snapshot_id"] == before["view"]["snapshot_id"]
        print(json.dumps({"phase": "dispatch", "operation_id": place["operation_id"]}), flush=True)
        response = client.call("tools/call", {"name": "add_schematic_component", "arguments": place})
        print(json.dumps({"phase": "result", "response": response}), flush=True)
        assert not response.get("isError"), "Stop: reconcile printed response; NEVER blindly rerun with a new operation ID"
        result = json.loads(response["content"][0]["text"])
        assert result["status"] == "applied_verified"
        after = client.tool("get_schematic_context", context)
        assert len(after["view"]["components"]) == 1
        assert after["view"]["components"][0]["uuid"] == result["created_uuid"]
        assert after["acknowledged_sequence"] == before["acknowledged_sequence"]
        # A new MCP process must return the receipt, not perform another write.
        client.close()
        client = start(root)
        replay = client.tool("add_schematic_component", place)
        assert replay["replayed_receipt"] and not replay["receipt_is_current_state"]
        stable = client.tool("get_schematic_context", context)
        assert stable["view"]["snapshot_id"] == after["view"]["snapshot_id"]
        assert digest(schematic) == saved_hash and digest(original) == original_hash
        print(json.dumps({"result": "passed", "created_uuid": result["created_uuid"],
            "refused_stale_snapshot": True, "refused_open_file_path": True,
            "cross_process_retry_did_not_duplicate": True, "saved_sources_unchanged": True,
            "ack_unchanged": True}), flush=True)
    finally:
        client.close()
        assert digest(original) == original_hash, "original diagram changed"


if __name__ == "__main__":
    main()
