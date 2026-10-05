"""Explicit final-fixture regression: title create/delete and historical replay.
Does not replay any uncertain operation, save, ACK, close editor or alter disk.
"""
import json
import os
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest

def main():
    root=Path(__file__).resolve().parent.parent
    schematic=root/'validation/live-common-edit-smoke/live-common-edit-smoke.kicad_sch'
    disk=digest(schematic)
    client=start(root,env=dict(os.environ,KICAD_API_SOCKET='ipc://C:/Tmp/kicad/api.sock'))
    try:
        obs=client.tool('cicada_observe_live',{})
        assert Path(obs['view']['path']).samefile(schematic)
        assert [c['reference'] for c in obs['view']['components']]==['R2']
        original=client.tool('cicada_list_drawing_items',{'context_token':obs['context_token']})
        assert len(original['items'])==1 and original['items'][0]['kind']=='wire'
        args={'context_token':obs['context_token'],'text':'测试完成\nPOWER BLOCK','x':76.2,'y':50.8}
        created=client.tool('cicada_add_text',args)
        assert created['status']=='applied_verified'
        listing=client.tool('cicada_list_drawing_items',{'context_token':created['next_context_token']})
        assert any(i.get('text')==args['text'] for i in listing['items'])
        stale=client.tool('cicada_delete_component',{'context_token':obs['context_token'],'reference':'R2'},expect_error=True)
        assert 'snapshot' in json.dumps(stale)
        deleted=client.tool('cicada_delete_text',{'context_token':created['next_context_token'],'item_uuid':created['change']['created_uuid']})
        assert deleted['status']=='applied_verified'
        final=client.tool('cicada_list_drawing_items',{'context_token':deleted['next_context_token']})
        assert final==original
        # Same token and exact args: durable completed receipt only, never another dispatch.
        replay=client.tool('cicada_add_text',args)
        assert replay['replayed_receipt'] is True and 'next_context_token' not in replay
        current=client.tool('cicada_observe_live',{})
        assert current['view']['snapshot_id']==deleted['after_snapshot_id']
        assert client.tool('cicada_list_drawing_items',{'context_token':current['context_token']})==original
        output=root/'validation/LIVE-COMMON-EDIT-FINAL-CHECK.json'
        assert not output.exists()
        output.write_text(json.dumps({'created':created,'deleted':deleted,'stale':stale,'historical_replay':replay,
                                     'final_snapshot':current['view']['snapshot_id'],'disk_hash':disk},ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'result':'passed','multiline_text':True,'stale_refused':True,'historical_replay_no_dispatch':True,'disk_unchanged':digest(schematic)==disk}))
    finally:
        client.close()
        assert digest(schematic)==disk

if __name__=='__main__':
    main()
