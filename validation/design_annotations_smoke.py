"""Isolated annotation smoke through real stdio MCP, never desktop automation.

--prepare makes a NEW workspace through file tools before its editor is opened.
--live only edits that exact disposable bound document, leaves it unsaved.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

from topology_mcp_smoke import Client

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / "validation/live-design-annotations-20261002"
SCHEMATIC = WORKSPACE / "design-annotations.kicad_sch"


def start(binary):
    client = Client(ROOT, binary=binary, env=dict(os.environ,
        KICAD10_SYMBOL_DIR="C:/Program Files/KiCad/10.99/share/kicad/symbols"))
    client.call("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                              "clientInfo": {"name": "annotation-smoke", "version": "1"}})
    return client


def prepare(client):
    if WORKSPACE.exists():
        raise RuntimeError("refusing existing test workspace; no overwrite")
    WORKSPACE.mkdir()
    client.tool("create_schematic", {"path": str(SCHEMATIC)})
    for reference, x in (("R1", 100.33), ("R2", 140.97), ("R3", 181.61)):
        client.tool("add_schematic_component", {"schematic": str(SCHEMATIC),
            "lib_id": "Device:R", "reference": reference, "x": x, "y": 80.01})
    bound = client.tool("bind_schematic_context", {"workspace": str(WORKSPACE),
        "schematic": str(SCHEMATIC), "source": "file"})
    print(json.dumps({"prepared": str(SCHEMATIC), "binding": bound["binding"]}, ensure_ascii=False))


def live(client):
    before_file = hashlib.sha256(SCHEMATIC.read_bytes()).hexdigest()
    observed = client.tool("cicada_observe_live", {})
    assert Path(observed["view"]["path"]).samefile(SCHEMATIC), "wrong live document"
    assert len(observed["view"]["components"]) == 3 and observed["annotations"]["total"] == 0, "fixture not pristine"
    design = observed["design_id"]
    context_args = {"workspace": str(WORKSPACE), "design_id": design,
                    "session_id": "annotation-live-test", "source": "live"}
    # Required collaboration boundary, separately from a write token.
    baseline = client.tool("get_schematic_context", context_args)
    assert baseline["status"] == "initial_baseline"
    def ack(delivery):
        client.tool("acknowledge_schematic_context", {
            **{key: value for key, value in context_args.items() if key != "source"},
            "delivery_id": delivery["delivery_id"]})
    ack(baseline)
    token = observed["context_token"]
    def write(name, args):
        nonlocal token
        result = client.tool(name, {"context_token": token, **args})
        assert result["status"] == "applied_verified" and not result["requires_reconciliation"], result
        token = result["next_context_token"]
        return result
    def annotate(args):
        return client.tool("cicada_edit_design_annotation", {"context_token": token, **args})
    write("cicada_set_fields", {"reference": "R1", "value": "10k"})
    write("cicada_set_fields", {"reference": "R2", "value": "10k"})
    write("cicada_connect_pins", {"from": {"reference": "R1", "pin": "1"},
                                  "to": {"reference": "R2", "pin": "1"}})
    drawing_baseline = client.tool("get_schematic_context", context_args)
    ack(drawing_baseline)
    prior_snapshot = drawing_baseline["view"]["snapshot_id"]
    record = {"action": "put", "id": "test-value", "title": "测试电阻取值",
        "reason": "仅用于协作测试：本次把 R1 初始值设为 10k；不是实际电路设计结论。",
        "targets": [{"reference": "R1"}], "dependencies": [
            {"kind": "component_field", "target": {"reference": "R1"}, "field": "value"}],
        "conditions": ["仅供测试，不入器件知识库"]}
    assert annotate(record)["projection"]["status"] == "matched"
    assert annotate(record)["changed"] is False
    annotate({"action": "put", "id": "test-shared-net", "title": "两电阻上端相连",
        "reason": "测试同一操作后的连接解释，共用对象不意味着共用清理寿命。",
        "targets": [{"reference": "R1", "pin": "1"}, {"reference": "R2", "pin": "1"}],
        "dependencies": [{"kind": "connected", "from": {"reference": "R1", "pin": "1"},
                          "to": {"reference": "R2", "pin": "1"}}]})
    annotated = client.tool("get_schematic_context", context_args)
    assert annotated["view"]["snapshot_id"] == prior_snapshot
    assert annotated["annotation_diff"]["changed"] is True
    assert annotated["diff"]["topology_changed"] is False and annotated["diff"]["metadata_changed"] is False
    assert all("reason" not in e for e in annotated["annotations"]["index"])
    ack(annotated)
    write("cicada_set_fields", {"reference": "R1", "value": "22k"})
    detail = client.tool("cicada_read_design_annotation", {"context_token": token, "id": "test-value"})
    assert detail["projection"]["status"] == "needs_review"
    annotate({"action": "put", "id": "test-value", "reason": "测试说明更新，但仍以 10k 为原依赖；当前 22k 尚未确认。"})
    detail = client.tool("cicada_read_design_annotation", {"context_token": token, "id": "test-value"})
    assert detail["projection"]["status"] == "needs_review"
    assert client.tool("cicada_read_design_annotation", {"context_token": token, "id": "test-shared-net"})["projection"]["status"] == "matched"
    annotate({"action": "put", "id": "test-delete", "title": "删除恢复测试", "reason": "独立测试对象，删除后应暂存。",
              "targets": [{"reference": "R3"}], "dependencies": []})
    write("cicada_delete_component", {"reference": "R3"})
    assert client.tool("cicada_read_design_annotation", {"context_token": token, "id": "test-delete"})["projection"]["status"] == "dormant"
    annotate({"action": "remove", "id": "test-delete"})
    # Leave two reasons for the user to test selection and a real manual edit.
    final = client.tool("get_schematic_context", context_args)
    ack(final)
    assert final["annotations"]["total"] == 2 and final["annotations"]["review_count"] == 1
    assert hashlib.sha256(SCHEMATIC.read_bytes()).hexdigest() == before_file, "test unexpectedly saved"
    print(json.dumps({"live_test": "passed", "schematic": str(SCHEMATIC), "saved": False,
        "annotation_only_change": True, "content_edit_preserves_baseline": True,
        "shared_targets": True, "delete_dormancy": True, "remaining_index": final["annotations"]["index"]}, ensure_ascii=False))


def inspect(client):
    observed = client.tool("cicada_observe_live", {})
    assert Path(observed["view"]["path"]).samefile(SCHEMATIC), "wrong document"
    session = os.environ.get("CODEX_THREAD_ID")
    if not session:
        raise RuntimeError("host session unavailable; do not invent an ACK baseline")
    args = {"workspace": str(WORKSPACE), "design_id": observed["design_id"],
            "session_id": session, "source": "live"}
    context = client.tool("get_schematic_context", args)
    details = [client.tool("cicada_read_design_annotation", {
        "context_token": observed["context_token"], "id": entry["id"]})
        for entry in context["annotations"]["index"]]
    print(json.dumps({"read_only": True, "context": context, "annotation_details": details}, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--binary", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--inspect", action="store_true")
    args = parser.parse_args()
    client = start(args.binary)
    try:
        if args.prepare:
            prepare(client)
        elif args.live:
            live(client)
        else:
            inspect(client)
    finally:
        client.close()
