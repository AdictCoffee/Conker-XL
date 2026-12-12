"""Classify remaining VM array candidates without modifying game data."""
from pathlib import Path
import json, collections
import native_word_banks_support as w
R=Path(__file__).resolve().parent
d=json.loads((R/'native-script-participant-audit.json').read_text())
groups=collections.defaultdict(list)
for row in d['instructions']:
    if row['opcode'] in (29,30) and len(row['operands'])==3 and row['operands'][1][0]==1:
        groups[row['operands'][1][1]].append(row)
covered=set(w.OFFSETS)|set(range(0x2110,0x2350,64))|{0x1EE4,0x2518,0x2558}|set(range(0x17A8,0x1869,64))
inventory=json.loads((R/'retail-stack-resource-bank-refs.json').read_text())['accesses']
candidates=[]
for off,uses in groups.items():
    if off in covered or off>=0x1F24:continue
    entries=dict(offset=hex(off),uses=uses,native_candidates=[r for r in inventory if int(r['resource_offset'],16)==off])
    candidates.append(entries)
    print('OFFSET',hex(off),'participant4',sum(row['operands'][2]==[1,4] for row in uses))
    for row in uses:print(row['pc'],row['opcode'],row['operands'])
    print('NATIVE',[(r['pc'],r['resource_offset'],r['opcode'],r['indexed']) for r in entries['native_candidates']])
(R/'native-remaining-vm-participant-audit.json').write_text(json.dumps(candidates,indent=2)+'\n')
