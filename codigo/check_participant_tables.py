"""Execute actual table-helper and clear-loop words with bounded writes.

Tests initialization, relocated endpoints, delay slots and preservation of
adjacent settings. This does not run AI or emulate64 participants.
"""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
NAME='raptor16-tables64-v1';rom=(ROOT/(NAME+'.z64')).read_bytes()
manifest=json.loads((ROOT/(NAME+'.json')).read_text())
assert hashlib.sha256(rom).hexdigest()==manifest['output_sha256']
parts,_,data,_,_,_=unpack(rom);code=b''.join(parts)
assert len(parts)==507 and len(parts[-1])==4096 and len(code)==0x1fb000
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
for guard in GUARDS:
    v=reduce_words(code[guard['start']:guard['end']],guard['operation'])
    assert struct.unpack_from('>II',code,guard['constant'])==(0x3c010000|(v>>16),0x34210000|(v&65535))

class CPU:
    def __init__(self):
        self.r=[0]*32;self.mem={};self.writes=[];self.allowed=[]
        self.r[29]=0x80700000;self.r[31]=0x15012340
        for n,v in enumerate(data):self.mem[0x80082b20+n]=v
    def get(self,at,size):return int.from_bytes(bytes(self.mem.get(at+n,0) for n in range(size)),'big')
    def put(self,at,value,size):
        for n in range(size):self.mem[at+n]=(value>>(8*(size-n-1)))&255
    def store(self,at,value,size):
        assert any(a<=at and at+size<=b for a,b in self.allowed),('Out of range write',hex(at),size)
        self.put(at,value,size);self.writes.append((at,size))
    def word(self,pc):return struct.unpack_from('>I',code,pc-0x15000000)[0]
    def simple(self,w):
        if not w:return
        op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;fn=w&63;imm=w&65535;si=imm-65536 if imm&32768 else imm;a,b=self.r[rs],self.r[rt]
        if op==15:self.r[rt]=imm<<16
        elif op==13:self.r[rt]=a|imm
        elif op==9:self.r[rt]=(a+si)&0xffffffff
        elif op==10:self.r[rt]=int((a-0x100000000 if a&0x80000000 else a)<si)
        elif op in (35,36):self.r[rt]=self.get((a+si)&0xffffffff,4 if op==35 else 1)
        elif op in (40,43):self.store((a+si)&0xffffffff,b,1 if op==40 else 4)
        elif op==0 and fn==0x21:self.r[rd]=(a+b)&0xffffffff
        elif op==0 and fn==0x2b:self.r[rd]=int(a<b)
        else:raise AssertionError(f'Unsupported instruction{w:08x}')
        self.r[0]=0
    def run(self,pc,stop):
        for steps in range(20000):
            if pc==stop:return steps
            w=self.word(pc);op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31
            if op==2:
                dest=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2);self.simple(self.word(pc+4));pc=dest
            elif op in (4,5,20,21):
                taken=(self.r[rs]==self.r[rt]) if op in (4,20) else (self.r[rs]!=self.r[rt])
                si=w&65535;si=si-65536 if si&32768 else si
                if taken or op<20:self.simple(self.word(pc+4))
                pc=pc+4+si*4 if taken else pc+8
            else:self.simple(w);pc+=4
        raise AssertionError('Loop did not terminate')

cases=[];m=CPU();sp=m.r[29];ra=m.r[31];saved={n:0x76540000+n for n in range(16,24)}
for n,v in saved.items():m.r[n]=v
m.allowed=[(0x80430000,0x80430100),(0x80431000,0x8043174c),(0x80431750,0x80431754),(sp-0x38,sp)]
for a,b in m.allowed:
    for at in range(a,b):m.mem[at]=0xa5
initial={old:bytes(m.mem[old+n] for n in range(16)) for old in (0x8008fe44,0x80087270)}
steps=m.run(0x15007830,0x15007838)
assert m.r[29]==sp-0x38 and m.get(sp-4,4)==ra and m.r[31]==ra
assert all(m.r[n]==v for n,v in saved.items())
assert bytes(m.mem[0x80430000+n] for n in range(16))==initial[0x8008fe44]
assert bytes(m.mem[0x80430080+n] for n in range(16))==initial[0x80087270]
assert all(m.mem[0x80430000+n]==254 for n in range(16,64))
assert all(m.mem[at]==0 for a,b in [(0x80430040,0x80430080),(0x80430090,0x80430100),(0x80431000,0x8043174c)] for at in range(a,b))
assert m.get(0x80431750,4)==0x54424c40
cases.append({'case':'Boot initializes all64 slots and replays original prologue','instructions':steps})

# Single-menu reset has an endpoint shared with a menu setting. Verify the
# helper retargets only the clearing case and leaves retail setting bytes alone.
m=CPU();m.allowed=[(0x800e0a95,0x800e0a97),(0x8008fe2c,0x8008fe2d),(0x8008fe40,0x8008fe41),(0x80430000,0x80430080)]
m.r[1]=0x800e0000;m.r[2]=0x80430000;m.r[3]=0x8008fe54;m.r[4]=0x800e8000;m.r[5]=0xffffffff;m.r[8]=1;m.r[10]=0x8008fdd4
m.put(0x8008fdd4,0x800e8000,4);m.allowed.extend([(0x800e803f,0x800e8040),(0x800e8041,0x800e8042)])
for at in range(0x80430000,0x80430080):m.mem[at]=0xa5
m.put(0x8008fe54,0x11223344,4)
steps=m.run(0x151df114,0x151df180)
assert all(m.mem[at]==255 for at in range(0x80430001,0x80430040))
assert m.mem[0x80430000]==0 and all(m.mem[at]==0 for at in range(0x80430040,0x80430080))
assert m.get(0x8008fe54,4)==0x11223344
cases.append({'case':'Menu reset clears64 roster/team slots, preserves endpoint-aliased settings','instructions':steps})

for start,stop,idxreg,pointerreg in [(0x151e1164,0x151e1184,8,24),(0x151e19a0,0x151e19bc,18,15)]:
    for prefix in (0,1,4):
        m=CPU();m.allowed=[(0x80430000,0x80430040)]
        m.r[idxreg]=prefix;m.r[pointerreg]=0x80430000;m.r[16]=0xffffffff
        for at in range(0x80430000,0x80430040):m.mem[at]=0xa5
        steps=m.run(start,stop)
        assert all(m.mem[at]==0xa5 for at in range(0x80430000,0x80430000+prefix))
        assert all(m.mem[at]==255 for at in range(0x80430000+prefix,0x80430040))
        cases.append({'case':hex(start),'retained_humans':prefix,'instructions':steps})
for prefix in (0,4,16):
    m=CPU();m.allowed=[(0x80430000,0x80430040)];m.r[18]=prefix;m.r[17]=0xffffffff
    for at in range(0x80430000,0x80430040):m.mem[at]=0xa5
    steps=m.run(0x151e1554,0x151e1580)
    assert all(m.mem[at]==255 for at in range(0x80430000+prefix,0x80430040))
    assert all(m.mem[at]==0xa5 for at in range(0x80430000,0x80430000+prefix))
    cases.append({'case':'Unrolled roster clear','retained_prefix':prefix,'instructions':steps})
report={'status':'passed','rom':NAME,'cases':cases,'code_pages':507,'table_entries':508,'final_page_bytes':4096,
    'four_integrity_guards':True,'cic6105':True,'bounded_helper_writes':True,
    'limitations':'Synthetic RAM and real instructions; final-page paging and table relocation require real emulator verification. Live participant limit remains16.'}
(ROOT/'participant64-tables-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
