"""Decode captured packed-VM operands; only classify instructions, do not execute."""
import json,struct,sys
from pathlib import Path
R=Path(__file__).resolve().parent
if len(sys.argv)>1:
    ram=Path(sys.argv[1]).read_bytes()
    base=int(sys.argv[2],16)
else:
    d=json.loads((R/'native-roster64-v39-script-exception.json').read_text())
    ram=Path(d['exceptions'][0]['snapshot']['ram']).read_bytes()
    base=0x8014e580
def get(p,n):return ram[p-0x80000000:p-0x80000000+n]
def half(p):return struct.unpack('>H',get(p,2))[0]
classes=get(0x80087358,64)
pc=base+0x20;end=base+half(base+8)
found=[]
while pc<end:
    start=pc;op=half(pc);pc+=2;cls=classes[op&63]
    if not 1<=cls<=4:
        raise AssertionError(('unknown class',hex(start),hex(op),cls))
    wide=bool(op&64);operands=[]
    for t in ((op>>13&7,op>>10&7,op>>7&7)[:cls-1]):
        size=4 if wide and t in (3,4,6) else 2
        v=int.from_bytes(get(pc,size),'big',signed=t!=2)
        operands.append((t,v));pc+=size
        if size==4:wide=False
    if op&63 in (29,30):found.append((start,op,operands))
print('decoded',hex(base+0x20),hex(pc),'end',hex(end),'arrays',len(found))
for start,op,operands in found:
    print(f'{start:08X}',f'{op:04X}', 'READ' if op&63==29 else 'WRITE',operands)
from collections import defaultdict
groups=defaultdict(list)
for start,op,operands in found:
    if len(operands)==3 and operands[1][0]==1:
        groups[operands[1][1]].append((start,op,operands))
print('UNIQUE ARRAY BASES')
for off,rows in sorted(groups.items()):
    print(f'{off:04X}',len(rows),'reads',sum(op&63==29 for _,op,_ in rows),'writes',sum(op&63==30 for _,op,_ in rows))
    if 0x1d00<=off<=0x1f40 or off>=0x2090:
        for start,op,operands in rows:print('  ',hex(start),hex(op),operands)
