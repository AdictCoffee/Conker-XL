"""Inventory direct callers and their mask argument stores; read-only audit."""
from pathlib import Path
import json, struct
ROOT=Path(__file__).resolve().parent
data=(ROOT/'game.bin').read_bytes()
lines=(ROOT/'game.disasm.txt').read_text().splitlines()
by_pc={int(line[:8],16):line for line in lines if len(line)>17}
calls=[]
for at in range(0,len(data)-4,4):
    word=struct.unpack_from('>I',data,at)[0]
    if word!=0x0d4205a4: continue
    pc=0x15000000+at
    stores=[]
    for pos in range(max(0,at-320),at+8,4):
        w=struct.unpack_from('>I',data,pos)[0]
        if w>>26==43 and (w>>21)&31==29 and w&65535==0x38:
            stores.append(by_pc.get(0x15000000+pos,hex(w)))
    calls.append({'call':hex(pc),'possible_mask_stores':stores,
        'context':[by_pc.get(p,'') for p in range(max(0x15000000,pc-112),pc+8,4)]})
(ROOT/'raycast-call-audit.json').write_text(json.dumps(calls,indent=2)+'\n')
print(json.dumps([{k:v for k,v in item.items() if k!='context'} for item in calls],indent=2))
