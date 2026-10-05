"""Opt-in: two resistors and ONE live wire on the dedicated blank test drawing.

Never saves/undos/deletes or ACKs. Stops on any uncertain result; never rerun to
bypass a receipt. Requires blank live state before --execute begins.
"""
import argparse
import json
import sqlite3
import sys
import uuid
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest

sys.path.insert(0,str(Path(__file__).parent/"generated"))
import pynng
from common import envelope_pb2 as envelope
from common.commands import editor_commands_pb2 as editor
from common.types import base_types_pb2 as types


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def require_editor_lock_refusal(response, schematic):
    require(response.get("isError") is True,"open editor file write must refuse")
    body=json.loads(response["content"][0]["text"])
    error=body.get("error",{})
    require(error.get("kind")=="conflict" and "has a KiCad editor lock" in body.get("message",""),
            "unexpected file-mode failure; stop without further writes")
    require([Path(p).resolve() for p in error.get("paths",[])]==[schematic.resolve()],
            "refusal does not identify the requested test document")


def require_unused_receipts(db):
    # The store creates this table lazily on the first write. A freshly bound
    # read-only design legitimately has no table yet; do not initialize/edit it.
    present=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='live_write_receipts'").fetchone()
    if present:
        require(db.execute("SELECT COUNT(*) FROM live_write_receipts").fetchone()[0]==0,
                "test workspace already has execution receipts; no automatic resume or new IDs")


def require_empty_live_objects(schematic, root_uuid, *, address="ipc://C:/Tmp/kicad/api.sock"):
    # Diagnostic read only, not a second write path. Empty IR alone cannot prove
    # an empty canvas because wire-only nets and drawing objects are omitted.
    with pynng.Req0(dial=address,send_timeout=3000,recv_timeout=3000) as socket:
        token=""
        def read(request, response_type):
            nonlocal token
            if request.DESCRIPTOR.full_name not in {"kiapi.common.commands.GetOpenDocuments","kiapi.common.commands.GetItems"}:
                raise RuntimeError("only read commands allowed")
            packet=envelope.ApiRequest()
            packet.header.client_name="cicada-empty-canvas-check"
            packet.header.kicad_token=token
            packet.message.Pack(request)
            socket.send(packet.SerializeToString())
            reply=envelope.ApiResponse.FromString(socket.recv())
            require(reply.status.status==envelope.AS_OK,"read API failure")
            token=reply.header.kicad_token
            result=response_type()
            require(reply.message.Unpack(result),"read reply type mismatch")
            return result
        request=editor.GetOpenDocuments(type=types.DOCTYPE_SCHEMATIC)
        docs=read(request,editor.GetOpenDocumentsResponse)
        require(len(docs.documents)==1,"single explicit editor required")
        doc=docs.documents[0]
        require(doc.project.name==schematic.stem and Path(doc.project.path).resolve()==schematic.parent.resolve()
                and [v.value for v in doc.sheet_path.path]==[root_uuid],"raw read target mismatch")
        result=read(editor.GetItems(header=types.ItemHeader(document=doc)),editor.GetItemsResponse)
        require(result.status==types.IRS_OK,"raw read request rejected")
        if result.HasField("header") and result.header.HasField("document"):
            require(result.header.document==doc,"raw read response target mismatch")
        require(len(result.items)==0,"test canvas contains raw objects; no placement permitted")
        require(read(request,editor.GetOpenDocumentsResponse)==docs,"editor changed during empty check")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--workspace",type=Path,
                        help="Explicit already-bound disposable workspace under validation; required for execution")
    args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent
    require(not args.execute or args.workspace is not None,"--execute requires an explicit --workspace; never reuse an uncertain run")
    workspace=(args.workspace or root/"validation/live-write-smoke").resolve()
    require(workspace.parent==(root/"validation").resolve(),"test workspace must be an immediate child of validation")
    require(not args.execute or workspace.name!="live-write-smoke","retired uncertain test workspace is read-only")
    schematic=workspace/(workspace.name+".kicad_sch")
    original=root/"validation/ipc-smoke.kicad_sch"
    protected=[schematic,original,root/"validation/live-write-smoke/live-write-smoke.kicad_sch",root/".codex/cicada-sync.json"]
    source_hashes=tuple(digest(p) for p in protected)
    with sqlite3.connect((workspace/".konnect/cicada/sync.sqlite3").as_uri()+"?mode=ro",uri=True) as db:
        design=db.execute("SELECT design_id FROM binding").fetchone()[0]
        baseline=db.execute("SELECT * FROM sessions ORDER BY session_id").fetchall()
        identity=db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchall()
        if args.execute:
            require_unused_receipts(db)
        context={"workspace":str(workspace),"design_id":design,"session_id":"01a0b431-dbe8-7a32-acfa-d2940e11fa2a","source":"live"}
        common={k:context[k] for k in ("workspace","design_id","source")}
        common["schematic"]=str(schematic)
        client=start(root)
        success=None
        def call_write(name,request):
            print(json.dumps({"phase":"dispatch","tool":name,"request":request}),flush=True)
            response=client.call("tools/call",{"name":name,"arguments":request})
            print(json.dumps({"phase":"receipt","response":response}),flush=True)
            require(not response.get("isError"),"Stop: inspect receipt; do not repeat with a new ID")
            value=json.loads(response["content"][0]["text"])
            require(value["status"]=="applied_verified","operation did not verify")
            return value
        try:
            tools=client.call("tools/list",{})["tools"]
            schema=next(t["inputSchema"] for t in tools if t["name"]=="add_wire")
            require("source" in schema["properties"],"new live wire schema unavailable")
            current=client.tool("get_schematic_context",context)
            print(json.dumps({"phase":"before","view":current["view"]}),flush=True)
            if not args.execute:
                return
            require(current["view"]["complete"] and current["view"]["components"]==[],"dedicated drawing must start empty; no automatic resume")
            require_empty_live_objects(schematic,current["view"]["schematic_uuid"])
            confirmed=client.tool("get_schematic_context",context)
            require(confirmed["view"]["snapshot_id"]==current["view"]["snapshot_id"],"state changed during empty-canvas check")
            for reference,x in [("R1",101.6),("R2",127.0)]:
                request=dict(common,lib_id="Device:R",reference=reference,x=x,y=76.2,
                             expected_snapshot_id=current["view"]["snapshot_id"],operation_id=str(uuid.uuid4()))
                call_write("add_schematic_component",request)
                current=client.tool("get_schematic_context",context)
            require(len(current["view"]["components"])==2 and len(current["view"]["nets"])==4,"two isolated resistors required")
            wire=dict(common,x1=101.6,y1=72.39,x2=127.0,y2=72.39,
                      expected_snapshot_id=current["view"]["snapshot_id"],operation_id=str(uuid.uuid4()))
            stale=client.tool("add_wire",dict(wire,expected_snapshot_id="0"*64,operation_id=str(uuid.uuid4())),expect_error=True)
            require(json.loads(stale["content"][0]["text"])["write_attempted"] is False,"stale snapshot must not dispatch")
            refusal=client.call("tools/call",{"name":"add_wire","arguments":{"schematic":str(schematic),"x1":101.6,"y1":72.39,"x2":127.0,"y2":72.39}})
            require_editor_lock_refusal(refusal,schematic)
            require(tuple(digest(p) for p in protected)==source_hashes,"file-mode refusal changed a protected file")
            unchanged=client.tool("get_schematic_context",context)
            require(unchanged["view"]["snapshot_id"]==current["view"]["snapshot_id"],"refusal probe changed live state; stop")
            result=call_write("add_wire",wire)
            require(result.get("response_document_present") is False,"installed KiCad should return a validated headerless reply")
            after=client.tool("get_schematic_context",context)
            components={c["uuid"]:c["reference"] for c in after["view"]["components"]}
            joined=[{(components[p["symbol_uuid"]],p["number"]) for p in n["pins"]} for n in after["view"]["nets"] if len(n["pins"])>1]
            require(joined==[{("R1","1"),("R2","1")}],f"unexpected connectivity: {joined}")
            require(len(after["view"]["nets"])==3,"expected exactly three networks")
            client.close()
            client=start(root)
            replay=client.tool("add_wire",wire)
            require(replay["replayed_receipt"] and not replay["receipt_is_current_state"],"must replay history only")
            stable=client.tool("get_schematic_context",context)
            require(stable["view"]["snapshot_id"]==after["view"]["snapshot_id"],"duplicate request changed live source")
            require(db.execute("SELECT * FROM sessions ORDER BY session_id").fetchall()==baseline,"ACK/session changed")
            require(db.execute("SELECT design_id,schematic_uuid,path FROM binding").fetchall()==identity,"binding changed")
            success={"result":"passed","created_wire_uuid":result["created_uuid"],"operation_id":wire["operation_id"],
                "components":2,"networks":3,"joined":["R1.1","R2.1"],"duplicate_dispatch":False,
                "stale_snapshot_refused":True,"open_file_write_refused":True,"saved_sources_and_ack_unchanged":True,
                "response_document_present":result["response_document_present"],"workspace":str(workspace),"design_id":design,
                "editor_state":"UNSAVED; keep editor open or save explicitly"}
        finally:
            client.close()
            require(tuple(digest(p) for p in protected)==source_hashes,"saved source or hook changed")
        if success is not None:
            print(json.dumps(success),flush=True)


if __name__=="__main__":
    main()
