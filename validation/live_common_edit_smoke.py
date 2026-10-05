"""Single execution on explicit disposable fixture. No save, ACK, undo or retries."""
import json
import argparse
import os
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest

def check(ok, message):
    if not ok:
        raise RuntimeError(message)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--continue-after-connect',action='store_true',help='Read and validate the specific completed first phase; never replay it.')
    args=parser.parse_args()
    root=Path(__file__).resolve().parent.parent
    schematic=root/'validation/live-common-edit-smoke/live-common-edit-smoke.kicad_sch'
    disk=digest(schematic)
    client=start(root,env=dict(os.environ,KICAD_API_SOCKET='ipc://C:/Tmp/kicad/api.sock'))
    operations=[]
    try:
        obs=client.tool('cicada_observe_live',{})
        check(Path(obs['view']['path']).samefile(schematic),'wrong editor')
        check({c['reference'] for c in obs['view']['components']}=={'R1','R2'},'requires two-component fixture')
        if args.continue_after_connect:
            check(sorted(len(n['pins']) for n in obs['view']['nets'])==[1,1,2],'continuation requires one completed connection')
        else:
            check(all(p['state']=='unconnected' for p in obs['view']['pins']),'requires pristine fixture; never rerun')
        token=obs['context_token']
        old_token=token
        def write(name,args):
            nonlocal token
            r=client.tool(name,dict(args,context_token=token))
            check(r['status']=='applied_verified' and not r['requires_reconciliation'],'uncertain result, stop; no retry')
            token=r['next_context_token']
            operations.append({'tool':name,'receipt':r})
            return r
        stale=None
        if not args.continue_after_connect:
            r=write('cicada_add_text',{'text':'电源分区 / POWER','x':76.2,'y':50.8})
            text=r['change']['created_uuid']
            check(not r['change']['topology_changed'] and not r['change']['metadata_changed'],'annotation changed topology')
            stale=client.tool('cicada_delete_component',{'context_token':old_token,'reference':'R2'},expect_error=True)
            check('snapshot' in json.dumps(stale),'stale context not refused')
            listing=client.tool('cicada_list_drawing_items',{'context_token':token})
            check(any(i['item_uuid']==text and i['text']=='电源分区 / POWER' for i in listing['items']),'native annotation listing wrong')
            write('cicada_delete_text',{'item_uuid':text})
            write('cicada_connect_pins',{'from':{'reference':'R1','pin':'1'},'to':{'reference':'R2','pin':'1'}})
        else:
            listing=client.tool('cicada_list_drawing_items',{'context_token':token})
            check(not any(i['kind']=='text' for i in listing['items']),'continuation requires completed text deletion')
        wires=client.tool('cicada_list_drawing_items',{'context_token':token,'kind':'wire'})['items']
        check(len(wires)==1,'expected one native wire')
        wire=wires[0]['item_uuid']
        split=write('cicada_delete_wire',{'item_uuid':wire})
        check(split['change']['topology_changed'],'wire deletion did not split net')
        write('cicada_connect_pins',{'from':{'reference':'R1','pin':'1'},'to':{'reference':'R2','pin':'1'}})
        wire_before=client.tool('cicada_list_drawing_items',{'context_token':token,'kind':'wire'})['items']
        write('cicada_delete_component',{'reference':'R1'})
        wire_after=client.tool('cicada_list_drawing_items',{'context_token':token,'kind':'wire'})['items']
        check(wire_before==wire_after,'component deletion cascaded to wires')
        final=client.tool('cicada_observe_live',{})
        check([c['reference'] for c in final['view']['components']]==['R2'],'wrong component removed')
        check(all(p['state']=='unconnected' for p in final['view']['pins']),'remaining pins wrong')
        check(final['write_gate']['state']=='no_known_blocker','gate blocked')
        # Persist test evidence only, never the schematic. Refuse overwriting an earlier run.
        output=root/'validation/LIVE-COMMON-EDIT-RECEIPTS.json'
        check(not output.exists(),'evidence already exists; do not overwrite')
        output.write_text(json.dumps({'operations':operations,'stale_refused':stale,'final':final,'disk_hash':disk},ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'result':'passed','operations':len(operations),'continuation':args.continue_after_connect,'stale_refused_this_phase':stale is not None,'connected_component_deleted_wires_retained':True,
                          'saved_file_unchanged':digest(schematic)==disk,'evidence':str(output)}))
    finally:
        client.close()
        check(digest(schematic)==disk,'saved schematic changed')

if __name__=='__main__':
    main()
