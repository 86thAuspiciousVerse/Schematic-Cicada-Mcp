"""Opt-in fresh-workspace live connection smoke; never rerun after any writes.

Uses existing MCP placement/wire/connection tools, never saves, undoes or ACKs.
Four resistors -> two pairs -> one L-shaped connection merging the two nets.
"""
import argparse
import json
import os
import sqlite3
import tomllib
import uuid
from contextlib import ExitStack
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest
from live_wiring_smoke import require, require_empty_live_objects, require_unused_receipts


def pinned_environment(configured, requested):
    require(isinstance(requested, str) and requested.startswith("ipc://") and len(requested)>6,
            "explicit local IPC endpoint required")
    require(not configured or configured == requested, "configured IPC endpoint conflicts with test target")
    return dict(os.environ, KICAD_API_SOCKET=requested)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--ipc-address", required=True, help="Pin raw precheck and both MCP processes to this one local endpoint")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    config_path = root / ".codex/konnect.toml"
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    environment = pinned_environment(config.get("ipc_address", ""), args.ipc_address)
    workspace = args.workspace.resolve()
    require(workspace.parent == root / "validation" and workspace.name.startswith("live-connection-"),
            "explicit disposable connection workspace under validation required")
    schematic = workspace / (workspace.name + ".kicad_sch")
    protected = [config_path, schematic, root / "validation/ipc-smoke.kicad_sch", root / ".codex/cicada-sync.json",
                 root / "validation/live-write-smoke/live-write-smoke.kicad_sch",
                 root / "validation/live-wire-compat-smoke/live-wire-compat-smoke.kicad_sch"]
    hashes = [digest(p) for p in protected]
    with ExitStack() as stack:
        def open_db(directory):
            db = sqlite3.connect((directory / ".konnect/cicada/sync.sqlite3").as_uri() + "?mode=ro", uri=True)
            stack.callback(db.close)
            return db
        old_dbs = [open_db(root / "validation" / name) for name in ("", "live-write-smoke", "live-wire-compat-smoke")]
        def old_state():
            result = []
            for db in old_dbs:
                tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
                result.append([(name, db.execute('SELECT * FROM "' + name.replace('"', '""') + '" ORDER BY rowid').fetchall()) for name in tables])
            return result
        old_rows = old_state()
        db = open_db(workspace)
        identity = db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone()
        require(identity is not None and Path(identity[2]).samefile(schematic), "wrong bound target")
        design, root_uuid, _ = identity
        if args.execute:
            require_unused_receipts(db)
        ack_before = db.execute("SELECT session_id,mode,ack_seq FROM sessions ORDER BY session_id").fetchall()
        common = {"workspace": str(workspace), "design_id": design, "schematic": str(schematic), "source": "live"}
        context = {k: common[k] for k in ("workspace", "design_id", "source")}
        context["session_id"] = "connection-smoke"
        expected_sessions = list(ack_before)
        if not any(row[0] == context["session_id"] for row in expected_sessions):
            expected_sessions.append((context["session_id"], "live", None))
        expected_sessions.sort()
        client = start(root, env=environment)
        operations = []
        def read():
            return client.tool("get_schematic_context", context)["view"]
        def write(name, current, **fields):
            request = dict(common, expected_snapshot_id=current["snapshot_id"], operation_id=str(uuid.uuid4()), **fields)
            print(json.dumps({"phase": "dispatch", "tool": name, "request": request}), flush=True)
            response = client.call("tools/call", {"name": name, "arguments": request})
            print(json.dumps({"phase": "receipt", "response": response}), flush=True)
            require(not response.get("isError"), "STOP: inspect history/live state; never retry with another ID")
            result = json.loads(response["content"][0]["text"])
            require(result["status"] == "applied_verified" and result["replayed_receipt"] is False, "new write did not verify")
            operations.append(request["operation_id"])
            after = read()
            require(after["snapshot_id"] == result["after_view"]["snapshot_id"], "state changed after verified write")
            return after, request, result
        try:
            schema = next(t["inputSchema"] for t in client.call("tools/list", {})["tools"] if t["name"] == "add_schematic_connection")
            require("route_order" in schema["properties"], "new connection binary required")
            current = read()
            if not args.execute:
                print(json.dumps({"mode": "read-only", "view": current}))
                return
            require(current["complete"] and not current["components"], "fresh blank live drawing required")
            require_empty_live_objects(schematic, root_uuid, address=args.ipc_address)
            require(read()["snapshot_id"] == current["snapshot_id"], "canvas changed before test")
            for ref, x, y in [("R1",76.2,76.2),("R2",101.6,76.2),("R3",127.0,101.6),("R4",152.4,101.6)]:
                current, _, _ = write("add_schematic_component", current, lib_id="Device:R", reference=ref, x=x, y=y)
            for x1, y, x2 in [(76.2,72.39,101.6),(127.0,97.79,152.4)]:
                current, _, _ = write("add_wire", current, x1=x1, y1=y, x2=x2, y2=y)
            require(sorted(len(n["pins"]) for n in current["nets"]) == [1,1,1,1,2,2], "two pre-existing two-pin nets required")
            before = current
            current, request, result = write("add_schematic_connection", current,
                x1=101.6,y1=72.39,x2=127.0,y2=97.79,route_order="horizontal_first")
            require(len(result["creation_reply_uuids"]) == 2, "expected two returned creation items")
            require(1 <= len(result["created_uuids"]) <= 2, "invalid surviving created-object set")
            refs = {c["uuid"]:c["reference"] for c in current["components"]}
            joined = [sorted(refs[p["symbol_uuid"]] + "." + p["number"] for p in n["pins"]) for n in current["nets"] if len(n["pins"])>1]
            require(joined == [["R1.1","R2.1","R3.1","R4.1"]] and len(current["nets"]) == 5, "wrong complete network union")
            require(current["metadata_revision"] == before["metadata_revision"], "metadata changed")
            client.close()
            client = start(root, env=environment)
            replay = client.tool("add_schematic_connection", dict(request, x2=127))
            require(replay["replayed_receipt"] is True and replay["receipt_is_current_state"] is False, "historical replay required")
            require(read()["snapshot_id"] == current["snapshot_id"], "duplicate changed live state")
            require(db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchone() == identity, "binding identity changed")
            ack_after = db.execute("SELECT session_id,mode,ack_seq FROM sessions ORDER BY session_id").fetchall()
            require(ack_after == expected_sessions, "ACK baseline or session mode changed")
            summary = {"result": "passed", "workspace": str(workspace), "design_id": design,
                       "operation_ids": operations, "connection_operation": request["operation_id"],
                       "created_uuids": result["created_uuids"], "creation_reply_uuids": result["creation_reply_uuids"],
                       "snapshot": current["snapshot_id"], "joined": joined,
                       "components":4, "networks":5, "cross_process_integer_replay_without_dispatch":True,
                       "editor_state":"UNSAVED; no save/undo/ACK performed"}
        finally:
            client.close()
            require(old_state() == old_rows, "old test database changed")
            require([digest(p) for p in protected] == hashes, "protected source/config changed")
        print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
