"""One protected field-placement call on the explicitly bound STM32 test graph.
No save, ACK, rebinding, retry, undo, or electrical changes.
"""
import argparse
import json
import os
from pathlib import Path
from context_mcp_smoke import start
from topology_mcp_smoke import digest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--roundtrip', action='store_true', help='Explicit follow-up: rotate/hide then restore C2 Value; never repeat placement phase')
    parser.add_argument('--polish-r3', action='store_true', help='Separate final-binary check: reposition R3 Value horizontally')
    parser.add_argument('--visual-r3', action='store_true', help='Test drawing-axis rotation conversion, preserving existing position')
    parser.add_argument('--visual-roundtrip', action='store_true', help='After the correction only: toggle R3 visual axis and restore')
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
        assert sum([args.roundtrip,args.polish_r3,args.visual_r3,args.visual_roundtrip]) <= 1
        reference = 'R3' if args.polish_r3 or args.visual_r3 or args.visual_roundtrip else 'C2'
        if args.visual_roundtrip:
            assert before['view']['snapshot_id'] == '41b0eb75708ade9904e4383f5f574072c93e27d6a64ea836fe0b75fba9c4612c', 'unexpected final-binary test state'
            placements = [{'rotation':90},{'rotation':0}]
        elif args.visual_r3:
            assert before['view']['snapshot_id'] == 'b62154a7e6a5e70bdd7459cffea5c6033c2de50e1c3f53d2affcbf859a8d351c', 'unexpected drawing-axis test state'
            placements = [{'rotation':0}]
        elif args.polish_r3:
            assert before['view']['snapshot_id'] == '443a35c24d4247ab661cc505e08bbf4610cf5613d542db19246d64e621933bf9', 'unexpected polish state'
            placements = [{'x':97.79,'y':165.1,'rotation':0,'hide':False}]
        elif args.roundtrip:
            assert before['view']['snapshot_id'] == '443a35c24d4247ab661cc505e08bbf4610cf5613d542db19246d64e621933bf9', 'unexpected follow-up state'
            placements = [{'rotation':90,'hide':True}, {'rotation':0,'hide':False}]
        else:
            placements = [{'x':91.44,'y':57.15,'rotation':0,'hide':False}]
        token = before['context_token']
        for placement in placements:
            result = client.tool('cicada_set_fields', {'context_token':token,
                'reference':reference,'field_placements':{'Value':placement}})
            print(json.dumps({'result':result,'saved_file_unchanged':digest(schematic)==disk},ensure_ascii=False))
            if result['status'] != 'applied_verified' or result['requires_reconciliation']:
                raise RuntimeError('STOP: not verified; do not retry, save or undo')
            token = result['next_context_token']
        final = client.tool('cicada_observe_live', {})
        assert final['view']['topology_revision'] == before['view']['topology_revision']
        assert final['view']['metadata_revision'] == before['view']['metadata_revision']
        assert final['write_gate']['state'] == 'no_known_blocker'
        if args.roundtrip or args.visual_roundtrip:
            assert final['view']['snapshot_id'] == before['view']['snapshot_id']
        assert digest(schematic) == disk
    finally:
        client.close()


if __name__ == '__main__':
    main()
