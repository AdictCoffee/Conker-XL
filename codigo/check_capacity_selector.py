"""Execute proposed77-entry random actor selector with real relocated code.

Random-number generator is stubbed; stack writes and selected indices are checked.
This applies only the selector draft in memory and does not build a ROM.
"""
from pathlib import Path
import struct, json, sys
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
name=sys.argv[1] if len(sys.argv)>1 else 'raptor16-capacity77-v1'
code=bytearray(b''.join(unpack((ROOT/(name+'.z64')).read_bytes())[0]))
draft=json.loads((ROOT/'capacity-scratch-draft.json').read_text())
for item in draft['patches']:
    at=int(item['offset'],16)
    if 0x7a2f8<=at<0x7a3b4:
        assert code[at:at+4].hex() in (item['old'],item['new'])
        code[at:at+4]=bytes.fromhex(item['new'])
POOL=0x80418000; SP=0x80700000; RETURN=0xfeed0000; CURRENT=0x80440000
class Selector:
    def __init__(self, random):
        self.r=[0]*32; self.r[29]=SP; self.r[31]=RETURN
        self.mem={}; self.random=random; self.hi=0; self.writes=[]
    def put(self,at,value,size):
        for n in range(size): self.mem[at+n]=(value>>(8*(size-n-1)))&255
    def read(self,at,size):
        return int.from_bytes(bytes(self.mem.get(at+n,0) for n in range(size)),'big')
    def store(self,at,value,size):
        assert (SP-0x70<=at and at+size<=SP) or (at in (CURRENT+0xa8,CURRENT+0x222) and size==1),hex(at)
        self.put(at,value,size); self.writes.append((at,size))
    def word(self,pc): return struct.unpack_from('>I',code,pc-0x15000000)[0]
    def simple(self,w):
        op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31; rd=(w>>11)&31; fn=w&63
        a,b=self.r[rs],self.r[rt]; imm=w&65535; si=imm-65536 if imm&32768 else imm
        if not w:return
        if op==15:self.r[rt]=imm<<16
        elif op==9:self.r[rt]=(a+si)&0xffffffff
        elif op==10:self.r[rt]=int((a-0x100000000 if a&0x80000000 else a)<si)
        elif op in (35,36):self.r[rt]=self.read((a+si)&0xffffffff,4 if op==35 else 1)
        elif op in (40,43):self.store((a+si)&0xffffffff,b,1 if op==40 else 4)
        elif op==0 and fn==0x25:self.r[rd]=a|b
        elif op==0 and fn==0x21:self.r[rd]=(a+b)&0xffffffff
        elif op==0 and fn==0x1b:
            assert b; self.hi=a%b
        elif op==0 and fn==0x10:self.r[rd]=self.hi
        else:raise AssertionError(f'Unhandled {w:08x}')
        self.r[0]=0
    def run(self):
        pc=0x1507a2f8
        for steps in range(20000):
            if pc==RETURN:return steps
            w=self.word(pc); op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31
            if op in (4,5,20,21):
                taken=(self.r[rs]==self.r[rt]) if op in (4,20) else (self.r[rs]!=self.r[rt])
                si=w&65535; si=si-65536 if si&32768 else si
                if taken or op<20:self.simple(self.word(pc+4))
                pc=pc+4+si*4 if taken else pc+8
            elif op==3:
                assert ((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)==0x150ada20
                self.r[31]=pc+8;self.simple(self.word(pc+4))
                for reg in list(range(1,16))+[24,25]:self.r[reg]=0xdeadbeef
                self.r[2]=self.random;pc+=8
            elif op==0 and w&63==8:
                dest=self.r[rs];self.simple(self.word(pc+4));pc=dest
            else:self.simple(w);pc+=4
        raise AssertionError('Selector did not terminate')
cases=[]
for matches in ([],[76],[25,32,63,64,76],list(range(77))):
    for random in (0,76,0xffffffff):
        m=Selector(random);m.put(0x800d1890,7,1);m.put(0x800d154c,CURRENT,4)
        m.put(CURRENT+0x222,0xab,1);m.put(CURRENT+0xa8,0xcd,1)
        for index in range(77):
            m.put(POOL+index*0x32c,1,4)
            m.put(POOL+index*0x32c+4,7 if index in matches else 8,1)
        steps=m.run()
        assert m.r[29]==SP and m.r[31]==RETURN
        expected=matches[random%len(matches)] if matches else 0xab
        assert m.read(CURRENT+0x222,1)==expected
        assert m.read(CURRENT+0xa8,1)==(0xab if matches else 0xcd)
        candidate_writes=[at for at,size in m.writes if SP-0x70+0x1c<=at<SP-0x70+0x69 and size==1]
        assert len(candidate_writes)==len(matches)
        cases.append({'matching_actors':len(matches),'random':random,'selected_index':expected,'instructions':steps})
report={'status':'passed','rom':name,'draft_applied_in_memory':name.endswith('-v1'),
        'cases':cases,'stack_restored':True,'candidate_buffer_in_bounds':True,
        'limitation':'Instruction execution with a simulated random-number generator; gameplay validation pending.'}
(ROOT/'capacity-selector-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
