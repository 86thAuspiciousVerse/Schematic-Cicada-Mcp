"""Explicit native local-label rotation test; no save/ACK/rebind/retry/undo."""
import argparse
import json
import os
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--expected-snapshot')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--roundtrip', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    schematic = root/'validation/stm32-e2e-20261004/stm32-minimum.kicad_sch'
    disk = digest(schematic)
    client = start(root, binary=args.binary, env=dict(os.environ,
        KICAD10_SYMBOL_DIR='C:/Program Files/KiCad/10.99/share/kicad/symbols',
        KONNECT_KICAD_CONFIG_DIR='C:/Users/深蓝/AppData/Roaming/kicad/10.99'))
    try:
        before = client.tool('cicada_observe_live', {})
        assert Path(before['view']['path']).samefile(schematic)
        assert before['view']['complete'] and len(before['view']['components']) == 21
        assert before['write_gate']['state'] == 'no_known_blocker'
        token = before['context_token']
        labels = client.tool('cicada_list_drawing_items', {'context_token': token, 'kind': 'label'})['items']
        print(json.dumps({'snapshot_id':before['view']['snapshot_id'],'labels':labels},ensure_ascii=False))
        if not args.apply:
            return
        assert args.expected_snapshot and before['view']['snapshot_id'] == args.expected_snapshot, 'unexpected test state'
        names = ['SWDIO'] if args.roundtrip else ['SWDIO','SWCLK']
        for name in names:
            # Explicit inspected fixture UUIDs, not all same-named labels.
            targets = {'SWDIO':'e1ecdbee-e21b-4661-a4a6-bd23df14540b',
                       'SWCLK':'540c8676-73db-44bf-aa63-6a4455c82f29'}
            matches = [l for l in labels if l['item_uuid']==targets[name] and l['name']==name]
            assert len(matches)==1 and not matches[0]['locked'], 'ambiguous MCU-side label'
            label = matches[0]
            initial=label['rotation_degrees']
            assert args.roundtrip or initial==0, 'polish already applied; do not repeat'
            rotations=([r for r in [90,270,180,0] if r!=initial]+[initial]) if args.roundtrip else [180]
            for rotation in rotations:
                result=client.tool('cicada_rotate_label', {'context_token':token,
                    'item_uuid':label['item_uuid'],'rotation_degrees':rotation})
                print(json.dumps({'name':name,'result':result,'saved_file_unchanged':digest(schematic)==disk},ensure_ascii=False))
                if result['status']!='applied_verified' or result['requires_reconciliation']:
                    raise RuntimeError('STOP: inspect receipt/current state; never retry/save/undo')
                token=result['next_context_token']
        final=client.tool('cicada_observe_live',{})
        assert final['view']['topology_revision']==before['view']['topology_revision']
        assert final['view']['metadata_revision']==before['view']['metadata_revision']
        assert final['write_gate']['state']=='no_known_blocker'
        if args.roundtrip:
            assert final['view']['snapshot_id']==before['view']['snapshot_id']
        assert digest(schematic)==disk
        print(json.dumps({'final_snapshot_id':final['view']['snapshot_id'],'topology_unchanged':True,'saved_file_unchanged':True}))
    finally:
        client.close()


if __name__=='__main__':
    main()
