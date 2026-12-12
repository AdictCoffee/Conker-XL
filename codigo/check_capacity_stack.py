"""Execute real77-record update/sort and effects-clear instructions offline.

Game callbacks are recorded stubs: this tests index/pointer/stack boundaries,
ordering, register preservation and clear coverage, not game AI or rendering.
"""
from pathlib import Path
import json,struct
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
parts,*_=unpack((ROOT/'raptor16-capacity77-v1.z64').read_bytes())
CODE=b''.join(parts)
POOL=0x80418000; AUX=0x80428000; CAP=77; SP=0x80700000; RETURN=0xfeed0000
def signed(value): return value-0x100000000 if value&0x80000000 else value
class Machine:
    def __init__(self):
        self.r=[0]*32; self.r[29]=SP; self.r[31]=RETURN
        self.memory={}; self.writes=[]; self.updates=[]; self.finalizers=[]; self.lo=0
    def put(self,at,value,size):
        for n in range(size): self.memory[at+n]=(value>>(8*(size-n-1)))&255
    def read(self,at,size):
        return int.from_bytes(bytes(self.memory.get(at+n,0) for n in range(size)),'big')
    def store(self,at,value,size):
        assert (SP-0xe0<=at and at+size<=SP) or (AUX<=at and at+size<=AUX+CAP*16) or 0x800c3e00<=at<0x800c3f00,hex(at)
        self.put(at,value,size); self.writes.append((at,size))
    def word(self,pc): return struct.unpack_from('>I',CODE,pc-0x15000000)[0]
    def simple(self,w):
        op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31; rd=(w>>11)&31; fn=w&63
        imm=w&65535; si=imm-65536 if imm&32768 else imm; a=self.r[rs]; b=self.r[rt]
        if not w: return
        if op==15: self.r[rt]=imm<<16
        elif op==9: self.r[rt]=(a+si)&0xffffffff
        elif op==13: self.r[rt]=a|imm
        elif op==10: self.r[rt]=int(signed(a)<si)
        elif op in (35,36): self.r[rt]=self.read((a+si)&0xffffffff,4 if op==35 else 1)
        elif op in (40,43): self.store((a+si)&0xffffffff,b,1 if op==40 else 4)
        elif op==0:
            if fn==0: self.r[rd]=(b<<((w>>6)&31))&0xffffffff
            elif fn==4: self.r[rd]=(b<<(a&31))&0xffffffff
            elif fn==0x21: self.r[rd]=(a+b)&0xffffffff
            elif fn==0x23: self.r[rd]=(a-b)&0xffffffff
            elif fn==0x25: self.r[rd]=a|b
            elif fn==0x2a: self.r[rd]=int(signed(a)<signed(b))
            elif fn==0x2b: self.r[rd]=int(a<b)
            elif fn==0x19: self.lo=(a*b)&0xffffffff
            elif fn==0x12: self.r[rd]=self.lo
            else: raise AssertionError(f'Unimplemented simple {w:08x}')
        else: raise AssertionError(f'Unimplemented simple {w:08x}')
        self.r[0]=0
    def callback(self,dest):
        if dest==0x100226f0:
            for n in range(self.r[5]): self.store(self.r[4]+n,0,1)
        elif dest==0x1502bd84:
            index=self.r[5]; assert 0<=index<CAP
            assert self.r[4]==POOL+index*0x32c
            self.updates.append(index)
        elif dest==0x1502f948:
            index,field=divmod(self.r[4]-POOL,0x32c)
            assert field==0 and 0<=index<CAP
            self.finalizers.append(index)
        else: assert dest in (0x1503f964,0x1502f3c8,0x15030468,0x1507c22c),hex(dest)
        # O32 caller-saved registers deliberately clobbered to exercise saves.
        for reg in (1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25): self.r[reg]=0xdeadbeef
    def run(self,pc):
        for steps in range(300000):
            if pc==RETURN: return steps
            w=self.word(pc); op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31; fn=w&63
            if op in (4,5,6,7,20,21,22,23):
                branchop=op-16 if op>=20 else op
                if branchop==4: taken=self.r[rs]==self.r[rt]
                elif branchop==5: taken=self.r[rs]!=self.r[rt]
                elif branchop==6: taken=signed(self.r[rs])<=0
                else: taken=signed(self.r[rs])>0
                imm=w&65535; si=imm-65536 if imm&32768 else imm
                if taken or op<20: self.simple(self.word(pc+4))
                pc=pc+4+si*4 if taken else pc+8
            elif op==3:
                dest=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
                self.r[31]=pc+8; self.simple(self.word(pc+4)); self.callback(dest); pc+=8
            elif op==0 and fn==8:
                dest=self.r[rs]; self.simple(self.word(pc+4)); pc=dest
            else: self.simple(w); pc+=4
        raise AssertionError('Instructions did not terminate')

cases=[]
for active,reverse in ((0,False),(16,False),(64,False),(77,False),(77,True)):
    m=Machine()
    saved={r:0x12340000+r for r in (16,17,18)}
    for r,value in saved.items(): m.r[r]=value
    for index in range(active):
        at=POOL+index*0x32c; m.put(at,1,4)
        parent=(index+2 if index<active-1 else 0) if reverse else index
        m.put(at+0x65,parent,1)
    steps=m.run(0x1502bee4)
    expected=list(range(active-1,-1,-1)) if reverse else list(range(active))
    assert m.updates==expected,(active,reverse,m.updates)
    assert m.finalizers==list(range(active))
    assert m.r[29]==SP and m.r[31]==RETURN
    assert all(m.r[r]==value for r,value in saved.items())
    assert m.read(POOL+CAP*0x32c,4)==0
    cases.append({'active_actors':active,'reverse_dependencies':reverse,'updates':len(m.updates),
        'finalizers':len(m.finalizers),'instructions':steps,'stack_and_saved_registers_preserved':True})
m=Machine()
for n in range(CAP*16): m.put(AUX+n,0xa5,1)
steps=m.run(0x15004e00)
for index in range(CAP):
    for field in range(16):
        assert m.read(AUX+index*16+field,1)==(0 if field<12 or field==15 else 0xa5)
assert len(m.writes)==CAP*4
report={'rom':'raptor16-capacity77-v1.z64','update_cases':cases,'effects_clear_records':CAP,
    'effects_instructions':steps,'effects_padding_preserved':True,
    'limits':'Offline execution with recorded game callbacks; not runtime gameplay or64 participants'}
(ROOT/'capacity77-stack-clear-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
