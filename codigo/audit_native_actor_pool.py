"""Map the proven emulator literal inventory to native replacement boundaries.

This is an audit only: no game or process modifications.
"""
from pathlib import Path
import bisect, collections, json, struct, tomllib

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'cbfd-native-source'
syms = tomllib.loads((SOURCE / 'mods/syms/conker.us.syms.toml').read_text())
funcs = {f['vram']: f for section in syms['section'] for f in section.get('functions', [])}
starts = sorted(funcs)
config = tomllib.loads((SOURCE / 'conker.toml').read_text())['patches']
hooks = collections.defaultdict(list)
for kind in ('hook', 'instruction'):
    for item in config.get(kind, []):
        hooks[item.get('func', '')].append({'kind': kind, **item})
game = (ROOT / 'game.bin').read_bytes()
rom = (ROOT / 'baseline.z64').read_bytes()

def owner(pc):
    start = starts[bisect.bisect_right(starts, pc) - 1]
    f = funcs[start]
    assert start <= pc < start + f['size'], (hex(pc), f)
    return start

groups = json.loads((ROOT / 'cfg-actor-refs.json').read_text())['actor_lui_groups']
by_func = collections.defaultdict(list)
for group in groups:
    assert not group['mixed_addresses']
    for pc in [int(group['lui_pc'], 16)] + [int(t['pc'], 16) for t in group['targets']]:
        by_func[owner(pc)].append(pc)
kernel = json.loads((ROOT / 'kernel-actor-refs.json').read_text())['groups']
for group in kernel:
    for pc in [int(group['lui_rom_offset'], 16)] + [int(t['rom_offset'], 16) for t in group['targets']]:
        by_func[owner(0x10000000 + pc)].append(0x10000000 + pc)
# Add the terminal pointer whose old address aliases a separate scalar counter.
by_func[owner(0x151BEE48)].extend((0x151BEE48, 0x151BEE4C))
reports = []
for start, sites in sorted(by_func.items()):
    f = funcs[start]
    hi = start + f['size']
    source = rom if start < 0x15000000 else game
    bias = 0x10000000 if source is rom else 0x15000000
    external = []
    indirect = []
    delay = []
    for pc in range(start, hi, 4):
        w = struct.unpack_from('>I', source, pc - bias)[0]
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        if op == 0 and w & 63 in (8, 9) and rs != 31:
            indirect.append({'pc': hex(pc), 'word': f'{w:08x}', 'register': rs})
        if op in (1, 4, 5, 6, 7, 20, 21, 22, 23) or op == 17 and rs == 8:
            offset = (w & 65535) - (65536 if w & 32768 else 0)
            target = pc + 4 + offset * 4
            if not start <= target < hi:
                external.append({'pc': hex(pc), 'target': hex(target), 'known_function': funcs.get(target, {}).get('name')})
        if pc + 4 in sites and (op in (1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23)
                                  or op == 17 and rs == 8 or op == 0 and w & 63 in (8, 9)):
            delay.append(hex(pc + 4))
    reports.append({'function': f['name'], 'vram': hex(start), 'size': f['size'],
                    'literal_sites': sorted(set(map(hex, sites))),
                    'indirect_jumps': indirect, 'external_branches': external,
                    'sites_in_delay_slots': delay, 'native_patches': hooks[f['name']]})
report = {'status': 'Audit only; not a complete computed-pointer proof.',
          'actor_capacity': 25, 'participants': 16, 'group_count': len(groups),
          'replacement_function_count': len(reports),
          'functions_with_indirect_jumps': sum(bool(r['indirect_jumps']) for r in reports),
          'functions_with_external_branches': sum(bool(r['external_branches']) for r in reports),
          'functions_with_native_patches': sum(bool(r['native_patches']) for r in reports),
          'functions': reports}
(ROOT / 'native-actor-pool-audit.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({k: v for k, v in report.items() if k != 'functions'}, indent=2))
for r in reports:
    if r['native_patches'] or r['indirect_jumps'] or r['external_branches']:
        print(r['function'], 'indirect', len(r['indirect_jumps']), 'external', len(r['external_branches']),
              'native', r['native_patches'])
