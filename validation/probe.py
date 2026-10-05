"""Live IPC probe using official protos pinned to KiCad build 11152c1ff1."""
import sys, json, uuid, hashlib, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / 'generated'))
import pynng
from google.protobuf.json_format import MessageToDict
from common import envelope_pb2 as env
from common.commands import base_commands_pb2 as base, editor_commands_pb2 as ed, library_commands_pb2 as lib
from common.types import base_types_pb2 as typ, enums_pb2 as enums
from schematic import schematic_commands_pb2 as sch, schematic_types_pb2 as st

sock = pynng.Req0(dial='ipc://C:/Tmp/kicad/api.sock', send_timeout=5000, recv_timeout=5000)
token = ''
def call(request, response_type):
    global token
    packet = env.ApiRequest()
    packet.header.client_name = 'cicada-ipc-validation'
    packet.header.kicad_token = token
    packet.message.Pack(request)
    sock.send(packet.SerializeToString())
    reply = env.ApiResponse.FromString(sock.recv())
    if reply.status.status != env.AS_OK:
        raise RuntimeError(str(reply.status))
    token = reply.header.kicad_token
    response = response_type()
    if not reply.message.Unpack(response):
        raise RuntimeError('Unexpected response: ' + reply.message.type_url)
    return response

docs = call(ed.GetOpenDocuments(type=typ.DOCTYPE_SCHEMATIC), ed.GetOpenDocumentsResponse)
if len(sys.argv) > 1 and sys.argv[1] == 'documents':
    print(json.dumps(MessageToDict(docs), ensure_ascii=False, indent=2))
    raise SystemExit(0)
test_name = os.environ.get('CICADA_TEST_SCHEMATIC', 'ipc-smoke')
doc = next(d for d in docs.documents if d.project.name == test_name)
header = typ.ItemHeader(document=doc)
def objects():
    return call(ed.GetItems(header=header), ed.GetItemsResponse)
def symbol_list():
    result=[]
    for item in objects().items:
        if item.Is(st.SchematicSymbolInstance.DESCRIPTOR):
            symbol=st.SchematicSymbolInstance(); item.Unpack(symbol); result.append(symbol)
    return result
def snapshot():
    syms = symbol_list()
    selection = call(ed.GetSelection(header=header), ed.SelectionResponse)
    selected=[]
    for item in selection.items:
        if item.Is(st.SchematicSymbolInstance.DESCRIPTOR):
            s=st.SchematicSymbolInstance(); item.Unpack(s)
            selected.append({'ref':s.reference_field.text.text,'id':s.id.value})
        else: selected.append({'type':item.type_url})
    result={
      'version':MessageToDict(call(base.GetVersion(),base.GetVersionResponse)),
      'symbols':[{'ref':s.reference_field.text.text,'value':s.value_field.text.text,'id':s.id.value,'position':MessageToDict(s.position)} for s in syms],
      'selection':selected,
      'nets':MessageToDict(call(sch.GetSchematicNetlist(document=doc),sch.SchematicNetlistResponse)),
      'modified':MessageToDict(call(ed.GetDocumentModifiedState(document=doc),ed.GetDocumentModifiedStateResponse)),
      'disk_sha256':hashlib.sha256(Path(__file__).with_name(test_name + '.kicad_sch').read_bytes()).hexdigest()
    }
    print(json.dumps(result,ensure_ascii=False,indent=2))

mode = sys.argv[1] if len(sys.argv)>1 else 'inspect'
if mode == 'seed':
    assert not symbol_list(), 'Test schematic must be empty'
    commit=call(ed.BeginCommit(header=header),ed.BeginCommitResponse)
    try:
        for ref,x in [('R1',101600000),('R2',127000000)]:
            request=sch.PlaceSymbolFromLibrary(header=header,lib_id=typ.LibraryIdentifier(library_nickname='Device',entry_name='R'),position=typ.Vector2(x_nm=x,y_nm=76200000),reference=ref)
            reply=call(request,lib.PlaceFromLibraryResponse)
            print('PLACED',ref,reply.item.type_url)
        call(ed.EndCommit(header=header,id=commit.id,action=ed.CMA_COMMIT,message='Cicada IPC: place two test resistors'),ed.EndCommitResponse)
    except Exception:
        call(ed.EndCommit(header=header,id=commit.id,action=ed.CMA_DROP),ed.EndCommitResponse)
        raise
elif mode == 'select':
    syms=symbol_list()
    call(ed.AddToSelection(header=header,items=[s.id for s in syms]),ed.SelectionResponse)
elif mode == 'place-one':
    assert all(s.reference_field.text.text != 'R3' for s in symbol_list())
    request=sch.PlaceSymbolFromLibrary(header=header,lib_id=typ.LibraryIdentifier(library_nickname='Device',entry_name='R'),position=typ.Vector2(x_nm=152400000,y_nm=76200000),reference='R3')
    call(request,lib.PlaceFromLibraryResponse)
elif mode == 'wire':
    line=st.SchematicLine(id=typ.KIID(value=str(uuid.uuid4())),start=typ.Vector2(x_nm=101600000,y_nm=72390000),end=typ.Vector2(x_nm=127000000,y_nm=72390000),type=st.SLT_WIRE)
    request=ed.CreateItems(header=header);request.items.add().Pack(line)
    print(call(request,ed.CreateItemsResponse))
elif mode == 'dump':
    for s in symbol_list(): print(s)
snapshot()
