"""Explicit power-symbol presentation smoke. Never save, ACK, rebind or retry."""
import argparse
import json
import os
import sys
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest

sys.path.insert(0,str(Path(__file__).parent/'generated'))
import pynng
from common import envelope_pb2 as envelope
from common.commands import editor_commands_pb2 as editor
from common.types import base_types_pb2 as types
from schematic import schematic_types_pb2 as schematic_types


def native_power(schematic):
    with pynng.Req0(dial='ipc://C:/Tmp/kicad/api.sock',send_timeout=3000,recv_timeout=3000) as socket:
        token=''
        def read(request,response_type):
            nonlocal token
            assert request.DESCRIPTOR.full_name in {'kiapi.common.commands.GetOpenDocuments','kiapi.common.commands.GetItems'}
            packet=envelope.ApiRequest();packet.header.client_name='cicada-power-read-validation'
            packet.header.kicad_token=token;packet.message.Pack(request);socket.send(packet.SerializeToString())
            reply=envelope.ApiResponse.FromString(socket.recv());assert reply.status.status==envelope.AS_OK
            token=reply.header.kicad_token
            result=response_type();assert reply.message.Unpack(result);return result
        docs=read(editor.GetOpenDocuments(type=types.DOCTYPE_SCHEMATIC),editor.GetOpenDocumentsResponse)
        assert len(docs.documents)==1
        doc=docs.documents[0]
        assert doc.project.name==schematic.stem and Path(doc.project.path).resolve()==schematic.parent.resolve()
        items=read(editor.GetItems(header=types.ItemHeader(document=doc)),editor.GetItemsResponse)
        assert items.status==types.IRS_OK
        if items.HasField('header') and items.header.HasField('document'):
            assert items.header.document==doc
        out=[]
        for raw in items.items:
            if not raw.Is(schematic_types.SchematicSymbolInstance.DESCRIPTOR):continue
            symbol=schematic_types.SchematicSymbolInstance();raw.Unpack(symbol)
            if not symbol.reference_field.text.text.startswith('#'):continue
            def field(f):
                return {'x':f.text.position.x_nm/1e6,'y':f.text.position.y_nm/1e6,
                        'native_angle':f.text.attributes.angle.value_degrees,'visible':f.visible}
            out.append({'reference':symbol.reference_field.text.text,'uuid':symbol.id.value,
                'value':symbol.value_field.text.text,'position_mm':{'x':symbol.position.x_nm/1e6,'y':symbol.position.y_nm/1e6},
                'orientation':symbol.transform.orientation,'fields':{'Reference':field(symbol.reference_field),'Value':field(symbol.value_field)}})
        assert read(editor.GetOpenDocuments(type=types.DOCTYPE_SCHEMATIC),editor.GetOpenDocumentsResponse)==docs
        return out


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--binary',type=Path,required=True)
    parser.add_argument('--reference',default='#FLG02');parser.add_argument('--expected-snapshot')
    parser.add_argument('--roundtrip',action='store_true');parser.add_argument('--polish',action='store_true')
    args=parser.parse_args();assert not(args.roundtrip and args.polish)
    root=Path(__file__).resolve().parent.parent
    schematic=root/'validation/stm32-e2e-20261004/stm32-minimum.kicad_sch';disk=digest(schematic)
    client=start(root,binary=args.binary,env=dict(os.environ,KICAD10_SYMBOL_DIR='C:/Program Files/KiCad/10.99/share/kicad/symbols',
        KONNECT_KICAD_CONFIG_DIR='C:/Users/深蓝/AppData/Roaming/kicad/10.99'))
    try:
        before=client.tool('cicada_observe_live',{});assert Path(before['view']['path']).samefile(schematic)
        assert before['view']['complete'] and before['write_gate']['state']=='no_known_blocker'
        native=native_power(schematic)
        print(json.dumps({'snapshot_id':before['view']['snapshot_id'],'power':native if not(args.roundtrip or args.polish) else [p for p in native if p['reference']==args.reference]},ensure_ascii=False))
        if not(args.roundtrip or args.polish):return
        assert args.expected_snapshot and before['view']['snapshot_id']==args.expected_snapshot
        matches=[p for p in native if p['reference']==args.reference];assert len(matches)==1
        target=matches[0];initial=(target['orientation']-1)*90
        token=before['context_token']
        if args.roundtrip:
            operations=[{'rotation_degrees':r} for r in [90,180,270,0] if r!=initial]+[{'rotation_degrees':initial}]
        else:
            assert args.reference=='#FLG02' and initial==0
            # Inspected ground flag under C4: keep its anchor, put body/text below.
            p=target['position_mm']
            operations=[{'rotation_degrees':180,'field_placements':{'Value':{'x':p['x']+5.08,'y':p['y']+5.08,'rotation':0,'hide':False}}}]
        for operation in operations:
            result=client.tool('cicada_adjust_power_symbol',dict(operation,context_token=token,reference=args.reference))
            print(json.dumps({'result':result,'saved_file_unchanged':digest(schematic)==disk},ensure_ascii=False))
            if result['status']!='applied_verified' or result['requires_reconciliation']:
                raise RuntimeError('STOP: inspect current state/receipt; no retry/save/undo')
            token=result['next_context_token']
        final=client.tool('cicada_observe_live',{})
        assert final['view']['topology_revision']==before['view']['topology_revision']
        assert final['view']['metadata_revision']==before['view']['metadata_revision']
        assert final['view']['power_symbols']==before['view']['power_symbols']
        assert final['write_gate']['state']=='no_known_blocker' and digest(schematic)==disk
        if args.roundtrip:assert final['view']['snapshot_id']==before['view']['snapshot_id']
        print(json.dumps({'final_snapshot_id':final['view']['snapshot_id'],'exact_roundtrip':args.roundtrip,'topology_unchanged':True}))
    finally:client.close()


if __name__=='__main__':main()
