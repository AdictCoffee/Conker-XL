from pathlib import Path
import json,collections
R=Path(__file__).resolve().parent
d=json.loads((R/'retail-stack-resource-bank-refs.json').read_text())['accesses']
lines={int(l.split()[0],16):l for l in (R/'game.disasm.txt').read_text().splitlines() if l.startswith('15')}
groups=collections.defaultdict(list)
for r in d:
    o=int(r['resource_offset'],16)
    if 0xdDC<=o<0x17a8:groups[o].append(r)
for o,rs in sorted(groups.items()):
    print(hex(o),len(rs),'indexed',sum(bool(r['indexed']) for r in rs))
    for r in rs[:14]:print(' ',lines.get(int(r['pc'],16)),r.get('indexed'))
s=json.loads((R/'native-roster64-v35-match-a-read.json').read_text())['found'][0]
print('rank',s['native_rankings'])
print('vectors',s['native_vectors'])
