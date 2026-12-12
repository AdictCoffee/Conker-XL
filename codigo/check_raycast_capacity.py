"""Execute enlarged raycast's real frame, parent loop and hit-selection loop.

FP support is limited to raw register transfers and finite EQ/LT comparisons.
Environment/body geometry and bzero are explicit callbacks, not a game model.
"""
from pathlib import Path
import json,struct
from mips_test_cpu import CPU
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent;NAME='raptor16-raycast77-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();parts,_,data,_,_,_=unpack(rom);code=b''.join(parts)
BASE=0x80418000;SP=0x80700000;FRAME=0x168;RET=0x15012340;RESULT=0x80600000
def fb(v):return int.from_bytes(struct.pack('>f',float(v)),'big')
def fv(v):return struct.unpack('>f',v.to_bytes(4,'big'))[0]
class RayCPU(CPU):
    def __init__(self):super().__init__(code);self.f=[fb(500+n) for n in range(32)];self.fp_condition=False
    def simple(self,w):
        op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;fn=w&63
        si=w&65535;si=si-65536 if si&32768 else si
        if op in (49,53):
            self.f[rt]=self.get((self.r[rs]+si)&0xffffffff,4)
            if op==53:self.f[rt+1]=self.get((self.r[rs]+si+4)&0xffffffff,4)
        elif op in (57,61):
            self.store((self.r[rs]+si)&0xffffffff,self.f[rt],4)
            if op==61:self.store((self.r[rs]+si+4)&0xffffffff,self.f[rt+1],4)
        elif op==17 and rs==4:self.f[rd]=self.r[rt]
        elif op==17 and rs==16 and fn in (50,60):
            self.fp_condition=(fv(self.f[rd])==fv(self.f[rt])) if fn==50 else (fv(self.f[rd])<fv(self.f[rt]))
        else:super().simple(w)
def clobber(cpu):
    for r in list(range(1,16))+[24,25]:cpu.r[r]=0xdeac0000+r
def base(count,alternate=False,mask=0):
    cpu=RayCPU();cpu.r[29]=SP;cpu.r[31]=RET
    cpu.allowed=[(SP-FRAME,SP+0x40),(RESULT,RESULT+0x80)]
    for at in range(SP-FRAME+0x11d,SP-FRAME+0x130):cpu.mem[at]=0xa5
    cpu.r[4]=0;cpu.r[5]=fb(1);cpu.r[6]=fb(2);cpu.r[7]=fb(3)
    for offset,value in [(0x10,fb(4)),(0x14,fb(5)),(0x18,fb(6)),(0x1c,RESULT),
        (0x20,fb(10000)),(0x24,1),(0x28,0),(0x2c,int(alternate)),(0x30,0xffffffff),(0x34,0),(0x38,mask)]:
        cpu.put(SP+offset,value,4)
    for i in range(count):cpu.put(BASE+i*812,1,4);cpu.put(BASE+i*812+0xf8,0x40,4);cpu.put(BASE+i*812+0x65,i+1,1)
    def clear(c):
        a,n=c.r[4:6];assert a==SP-FRAME+0xd0 and n==77
        for i in range(n):c.store(a+i,0,1)
        clobber(c)
    cpu.callbacks[0x100226f0]=clear
    cpu.callbacks[0x150ac9c0]=lambda c:c.r.__setitem__(2,0)
    seen=[]
    def geometry(c,sphere=False):
        actor=c.r[6] if sphere else c.r[4];i=(actor-BASE)//812
        assert actor==BASE+i*812 and 0<=i<77
        seen.append((i,sphere));stack=c.r[29]
        distance=c.get(stack+(0x14 if sphere else 0x18),4)
        c.store(distance,fb(1000-i),4)
        for ptr in (c.r[7],c.get(stack+0x10,4)):
            for n in range(3):c.store(ptr+n*4,fb(i+n),4)
        if not sphere:
            for offset in (0x1c,0x20,0x24,0x28):c.store(c.get(stack+offset,4),0,4)
        clobber(c);c.r[2]=1
    cpu.callbacks[0x1508114c]=geometry
    cpu.callbacks[0x15081c20]=lambda c:geometry(c,True)
    return cpu,seen
def run(cpu,seen):
    regs=cpu.r[:];floats=cpu.f[:];steps=cpu.run(0x15081690,RET)
    assert cpu.r[29]==SP and cpu.r[31]==RET
    assert cpu.r[16:24]==regs[16:24] and cpu.r[30]==regs[30]
    assert cpu.f[20:24]==floats[20:24]
    assert bytes(cpu.mem.get(at,0) for at in range(SP-FRAME+0x11d,SP-FRAME+0x130))==bytes([0xa5])*19
    assert all(not (SP-FRAME+0x11d<=at<SP-FRAME+0x130) for at,size in cpu.writes)
    return steps
cases=[]
for count in (0,1,16,64,77):
    for alternate in (False,True):
        for mask in (0,1,0x80000000,0xffffffff):
            cpu,seen=base(count,alternate,mask);steps=run(cpu,seen)
            eligible=[i for i in range(count) if i>=32 or not mask&(1<<i)]
            assert [i for i,sphere in seen]==eligible,(count,alternate,hex(mask),seen)
            assert all(sphere==alternate for i,sphere in seen)
            expected=BASE+eligible[-1]*812 if eligible else 0
            assert cpu.get(RESULT,4)==expected
            assert bytes(cpu.mem.get(SP-FRAME+0xd0+i,0) for i in range(77))==bytes([i+1 if i<count else 0 for i in range(77)])
            cases.append({'count':count,'alternate_geometry':alternate,'legacy_mask':hex(mask),'visited':len(seen),'closest_index':eligible[-1] if eligible else None,'instructions':steps})

# Source actor skips itself even when its index is above31 and cannot fit mask.
cpu,seen=base(64);cpu.r[4]=BASE+63*812;cpu.put(BASE+63*812+0x124,0,1);run(cpu,seen)
assert [i for i,_ in seen]==list(range(63)) and cpu.get(RESULT,4)==BASE+62*812

# Parent map entry63 assigned by actor0 must not overwrite moved stack locals.
cpu,seen=base(0)
for i in (0,63):cpu.put(BASE+i*812,1,4);cpu.put(BASE+i*812+0xf8,0x40,4)
cpu.put(BASE+0x65,64,1);run(cpu,seen)
assert cpu.get(SP-FRAME+0xd0+63,1)==1
assert cpu.get(RESULT,4)==BASE,'Child of already-hit actor must not replace its parent'

# Branch-likely path returning-1 from body geometry must still reach sphere77.
cpu,seen=base(77)
cpu.callbacks[0x1508114c]=lambda c:c.r.__setitem__(2,0xffffffff)
run(cpu,seen);assert [i for i,_ in seen]==list(range(77));assert cpu.get(RESULT,4)==BASE+76*812

for guard in GUARDS:
    value=reduce_words(code[guard['start']:guard['end']],guard['operation'])
    hi,lo=struct.unpack_from('>II',code,guard['constant'])
    assert value==((hi&65535)<<16)|(lo&65535)
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
report={'rom':NAME,'cases':cases,'source_actor63_skipped':True,'parent_map_index63_disjoint':True,
    'fallback_branch_likely_reaches77':True,'stack_and_saved_registers_preserved':True,
    'legacy_bit31_does_not_exclude63':True,'guards_and_crc_passed':True,
    'actual_participant_limit':16,
    'limitations':'Real frame/loops with synthetic geometry callbacks; legacy filter only represents0..31. Does not verify64-player gameplay.'}
(ROOT/'raycast77-capacity-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
