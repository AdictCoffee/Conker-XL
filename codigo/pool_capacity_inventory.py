"""Inventory possible actor-capacity immediates; never patch by proximity."""
from pathlib import Path
import json, struct, bisect
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes()
info=json.loads((ROOT/'rom_inventory.json').read_text())
cfg=json.loads((ROOT/'cfg-actor-refs.json').read_text())
pcs=sorted(int(t['pc'],16) for g in cfg['actor_lui_groups'] for t in g['targets'])
lines=(ROOT/'game.disasm.txt').read_text().splitlines()
candidates=[]
for at in range(0,info['code_size'],4):
    w=struct.unpack_from('>I',game,at)[0]
    op=w>>26
    if w&65535 not in (24,25,26) or op not in (9,10,11,13): continue
    pc=0x15000000+at; i=bisect.bisect_left(pcs,pc)
    near=min(abs(p-pc) for p in pcs[max(0,i-1):i+1])
    if near>0x300: continue
    candidates.append({'pc':hex(pc),'word':f'{w:08x}','nearest_actor_reference_bytes':near,
        'context':lines[max(0,at//4-4):at//4+5]})
(ROOT/'pool-capacity-candidates.json').write_text(json.dumps({'status':'Unreviewed candidates, not all actor counts','candidates':candidates},indent=2)+'\n')
print('\n'.join(f"{c['pc']} {c['word']} near={c['nearest_actor_reference_bytes']}" for c in candidates))
