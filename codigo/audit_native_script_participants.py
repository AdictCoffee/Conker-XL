"""Decode RAPTOR array indices and retain exact bytecode for the remaining banks."""
from pathlib import Path
import json, struct, hashlib
R=Path(__file__).resolve().parent
path=R/'native-roster64-v40-heap-writer-exception-ram.bin'
ram=path.read_bytes();base=0x8014E5F0
def get(p,n):return ram[p-0x80000000:p-0x80000000+n]
def half(p):return struct.unpack('>H',get(p,2))[0]
classes=get(0x80087358,64);pc=base+32;end=base+half(base+8);rows=[]
while pc<end:
    start=pc;op=half(pc);pc+=2;cls=classes[op&63];assert 1<=cls<=4
    wide=bool(op&64);operands=[]
    for t in (op>>13&7,op>>10&7,op>>7&7)[:cls-1]:
        size=4 if wide and t in (3,4,6) else 2
        value=int.from_bytes(get(pc,size),'big',signed=t!=2)
        operands.append([t,value]);pc+=size
        if size==4:wide=False
    rows.append(dict(pc=hex(start),end=hex(pc),opcode=op&63,word=hex(op),operands=operands,bytes=get(start,pc-start).hex()))
assert pc==end
offsets=tuple(range(0x20D0,0x2350,64))
arrays={hex(off):[row for row in rows if row['opcode'] in (29,30) and len(row['operands'])==3 and row['operands'][1]==[1,off]] for off in offsets}
assert all(arrays.values()) and len(arrays)==10
report=dict(source=str(path),source_sha256=hashlib.sha256(ram).hexdigest(),script_base=hex(base),
    script_size=end-base,offsets=list(map(hex,offsets)),arrays=arrays,instructions=rows,
    excluded_fixed_size_offsets=['0x2090','0x2350','0x23a0','0x2430','0x2450'],
    status='Bytecode index audit; runtime behavior remains to be tested')
(R/'native-script-participant-audit.json').write_text(json.dumps(report,indent=2)+'\n')
lines=[]
for lo,hi in ((base+0x20,base+0xE0),(base+0x3330,base+0x3460),(base+0x3140,base+0x31D0)):
    for row in rows:
        if lo<=int(row['pc'],16)<hi:lines.append(f"{row['pc']} op{row['opcode']:02d} {row['operands']}")
(R/'native-script-participant-loop-review.log').write_text('\n'.join(lines)+'\n')
print('\n'.join(lines))
print('Arrays',[(k,len(v)) for k,v in arrays.items()])
