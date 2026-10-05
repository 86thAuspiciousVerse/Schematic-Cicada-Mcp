"""One-shot protected text add/delete on the explicitly saved STM32 test graph.

Never bind, save, ACK, undo, retry, or modify electrical objects. Stop on any
uncertain result. Uses a fresh MCP process, not the desktop's resident binary.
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
    parser.add_argument('--evidence', type=Path, required=True)
    options = parser.parse_args()
    if options.evidence.exists():
        raise RuntimeError('Evidence already exists; do not replay this test')
    root = Path(__file__).resolve().parent.parent
    schematic = root / 'validation/stm32-e2e-20261004/stm32-minimum.kicad_sch'
    disk = digest(schematic)
    client = start(root, binary=options.binary, env=dict(
        os.environ,
        KICAD10_SYMBOL_DIR='C:/Program Files/KiCad/10.99/share/kicad/symbols',
        KONNECT_KICAD_CONFIG_DIR='C:/Users/深蓝/AppData/Roaming/kicad/10.99',
    ))
    evidence = {'binary': str(options.binary), 'operations': [], 'saved_file_sha256': disk}
    try:
        before = client.tool('cicada_observe_live', {})
        assert Path(before['view']['path']).samefile(schematic), 'wrong active document'
        assert before['view']['complete'] and len(before['view']['components']) == 21
        assert before['write_gate']['state'] == 'no_known_blocker', 'blocked graph'
        initial = client.tool('cicada_list_drawing_items', {'context_token': before['context_token']})
        wires = [i for i in initial['items'] if i['kind'] == 'wire']
        def touching(a, b):
            s, e, t, z = a['start_mm'], a['end_mm'], b['start_mm'], b['end_mm']
            for fixed, axis in [('x', 'y'), ('y', 'x')]:
                if s[fixed] == e[fixed] == t[fixed] == z[fixed]:
                    if max(min(s[axis], e[axis]), min(t[axis], z[axis])) <= min(max(s[axis], e[axis]), max(t[axis], z[axis])):
                        return True
            return False
        assert any(touching(a, b) for n, a in enumerate(wires) for b in wires[n+1:]), 'requires collinear touching wires'
        token = before['context_token']
        def write(name, args):
            nonlocal token
            result = client.tool(name, dict(args, context_token=token))
            evidence['operations'].append({'tool': name, 'result': result})
            if result['status'] != 'applied_verified' or result['requires_reconciliation']:
                raise RuntimeError('Stop: write not verified; never retry or undo')
            token = result['next_context_token']
            assert not result['change']['topology_changed'] and not result['change']['metadata_changed']
            return result
        added = write('cicada_add_text', {'text': 'TEXT-ONLY CLEANUP SCOPE TEST', 'x': 160.02, 'y': 10.16})
        uuid = added['change']['created_uuid']
        listing = client.tool('cicada_list_drawing_items', {'context_token': token})
        assert any(i['item_uuid'] == uuid and i['text'] == 'TEXT-ONLY CLEANUP SCOPE TEST' for i in listing['items'])
        assert [i for i in listing['items'] if i['kind'] == 'wire'] == wires
        write('cicada_delete_text', {'item_uuid': uuid})
        final = client.tool('cicada_observe_live', {})
        final_items = client.tool('cicada_list_drawing_items', {'context_token': final['context_token']})
        assert final_items == initial, 'drawing objects not restored'
        assert final['view']['snapshot_id'] == before['view']['snapshot_id'], 'source not restored'
        assert final['write_gate']['state'] == 'no_known_blocker'
        assert digest(schematic) == disk, 'saved file changed'
        evidence.update(result='passed', wires_unchanged=True, saved_file_unchanged=True,
                        final_snapshot_id=final['view']['snapshot_id'])
        print(json.dumps(evidence, ensure_ascii=False))
    except BaseException as error:
        # Preserve completed receipts even if a subsequent assertion/read fails.
        # The caller persists stdout; never hide evidence or replay a partial run.
        evidence.update(result='stopped', error=str(error))
        print(json.dumps(evidence, ensure_ascii=False))
        raise
    finally:
        client.close()


if __name__ == '__main__':
    main()
