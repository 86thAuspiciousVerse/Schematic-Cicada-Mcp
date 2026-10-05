"""Read actual native selection without changing selection, schematic or ACK.

Run after the user selects objects. Optional --expect references validates that
specific live state. This is a direct MCP smoke, not a desktop hook event.
"""
import argparse
import json
import os
from pathlib import Path
import sqlite3
from context_mcp_smoke import start
from topology_mcp_smoke import digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expect", nargs="*")
    parser.add_argument("--expect-net-count", type=int)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    settings = json.loads((root / ".codex/cicada-sync.json").read_text(encoding="utf-8"))
    workspace = (root / settings["workspace"]).resolve()
    session = os.environ["CODEX_THREAD_ID"]
    with sqlite3.connect((workspace / ".konnect/cicada/sync.sqlite3").as_uri() + "?mode=ro", uri=True) as conn:
        source = Path(conn.execute("SELECT path FROM binding WHERE design_id=?", (settings["design_id"],)).fetchone()[0])
        before_hash = digest(source)
        ack_before = conn.execute("SELECT ack_seq FROM sessions WHERE session_id=?", (session,)).fetchone()
        client = start(root)
        try:
            context_args = {"workspace": str(workspace), "design_id": settings["design_id"],
                            "session_id": session, "source": "live"}
            result = client.tool("get_schematic_context", context_args)
            detailed = client.tool("get_schematic_context", dict(context_args, include_selection_objects=True))
        finally:
            client.close()
        selection = result["selection"]
        assert selection["status"] in ("empty", "present"), selection
        assert selection["snapshot_id"] == result["view"]["snapshot_id"]
        assert selection["selection_fingerprint"] == detailed["selection"]["selection_fingerprint"], "selection changed during test"
        assert selection["snapshot_id"] == detailed["view"]["snapshot_id"], "source changed during test"
        assert "objects" not in selection and selection["raw_objects_omitted"]
        assert len(detailed["selection"]["objects"]) == selection["raw_object_count"]
        references = sorted(c["reference"] for c in result["view"]["components"] if c["uuid"] in selection["selected_component_ids"])
        if args.expect is not None:
            assert references == sorted(args.expect), (references, args.expect)
        if args.expect_net_count is not None:
            assert len(selection["selected_net_ids"]) == args.expect_net_count, selection
        assert conn.execute("SELECT ack_seq FROM sessions WHERE session_id=?", (session,)).fetchone() == ack_before
        assert digest(source) == before_hash
        print(json.dumps({"invocation": "manual MCP not desktop hook", "references": references,
            "selection": selection, "topology_revision": result["view"]["topology_revision"],
            "selected_network_pin_groups": [n["pins"] for n in result["view"]["nets"] if n["id"] in selection["selected_net_ids"]],
            "metadata_revision": result["view"]["metadata_revision"],
            "source_unchanged": True, "ack_unchanged": ack_before}, ensure_ascii=True))


if __name__ == "__main__":
    main()
