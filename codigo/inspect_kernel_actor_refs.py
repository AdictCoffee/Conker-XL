"""Inspect uncompressed kernel instructions for literal actor pointers."""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parent
rom=(ROOT/'baseline.z64').read_bytes()
literals={}; refs=[]; groups={}; after_delay=None
for at in range(0x1000,0x2d4b0,4):
    due=after_delay; after_delay=None
    w=struct.unpack_from('>I',rom,at)[0]
    op,rs,rt,rd,fn=w>>26,(w>>21)&31,(w>>16)&31,(w>>11)&31,w&63
    imm=w&65535; signed=imm if imm<32768 else imm-65536
    if rs in literals and op in (9,13,32,33,35,36,37,39,40,41,43,49,57,55,63):
        high,lui_at=literals[rs]
        target=(high|imm) if op==13 else (high+signed)&0xffffffff
        group=groups.setdefault(lui_at,{'lui_rom_offset':hex(lui_at),'targets':[]})
        group['targets'].append({'rom_offset':hex(at),'address':hex(target),'word':f'{w:08x}'})
        if 0x800cc2d0<=target<0x800d1548:
            refs.append({'rom_offset':hex(at),'lui_rom_offset':hex(lui_at),'target':hex(target),'word':f'{w:08x}'})
    writes=[]
    if op==0 and fn not in (8,12,13,17,19,24,25,26,27,28,29,30,31): writes=[rd]
    elif op in (8,9,10,11,12,13,14,15,24,25,26,27,32,33,34,35,36,37,38,39,48,52,55): writes=[rt]
    elif op in (16,17,18) and rs in (0,1,2): writes=[rt]
    for reg in writes: literals.pop(reg,None)
    if op==15: literals[rt]=(imm<<16,at)
    if due=='call':
        for reg in list(literals):
            if reg not in (16,17,18,19,20,21,22,23,28,29,30): literals.pop(reg,None)
    elif due=='return': literals.clear()
    if op==3 or (op==0 and fn==9): after_delay='call'
    elif op==0 and fn==8 and rs==31: after_delay='return'
actor_groups=[g for g in groups.values() if any(0x800cc2d0<=int(t['address'],16)<0x800d1548 for t in g['targets'])]
report={'status':'literal candidates; verify kernel words and control flow before patching',
        'refs':refs,'groups':actor_groups,
        'embedded_candidates':[{'rom_offset':hex(at),'value':hex(struct.unpack_from('>I',rom,at)[0])}
            for at in range(0x2d4b0,0x42450,4) if 0x800cc2d0<=struct.unpack_from('>I',rom,at)[0]<0x800d1548]}
(ROOT/'kernel-actor-refs.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
