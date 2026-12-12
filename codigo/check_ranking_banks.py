"""Run real ranking initialization with modeled random calls; check64 scratch.

This does not enable64 players or validate unconverted resource vectors.
"""
from pathlib import Path
import json,struct,math
from rom_tool import unpack,crc6105
from mips_test_cpu import CPU
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent;NAME='raptor16-ranking64-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
code=b''.join(unpack(rom,511)[0]);parent=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
BANK=0x8043d100;RESOURCE=0x80180000;SP=0x80700000
def signed(v):return v-0x100000000 if v&0x80000000 else v
def f32(v):return struct.unpack('>I',struct.pack('>f',v))[0]
def floating(v):return struct.unpack('>f',struct.pack('>I',v))[0]
class RankingCPU(CPU):
    def __init__(self,raw):super().__init__(raw);self.f=[f32(n/8) for n in range(32)];self.lo=0;self.fp_condition=False
    def simple(self,w):
        op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;fn=w&63
        si=(w&65535)-(65536 if w&32768 else 0)
        if op==0 and fn==0x2a:self.r[rd]=int(signed(self.r[rs])<signed(self.r[rt]))
        elif op==0 and fn==0x1a:self.lo=math.trunc(signed(self.r[rs])/signed(self.r[rt]))&0xffffffff
        elif op==0 and fn==0x12:self.r[rd]=self.lo
        elif op==49:self.f[rt]=self.get((self.r[rs]+si)&0xffffffff,4)
        elif op==57:self.store((self.r[rs]+si)&0xffffffff,self.f[rt],4)
        elif op==17:
            fs,ft,fd=(w>>11)&31,(w>>16)&31,(w>>6)&31
            if rs==4:self.f[fs]=self.r[rt]
            elif rs==0:self.r[rt]=self.f[fs]
            elif rs==20 and fn==0x20:self.f[fd]=f32(signed(self.f[fs]))
            elif rs==16 and fn in (0,2):
                a,b=floating(self.f[fs]),floating(self.f[ft]);self.f[fd]=f32(a+b if fn==0 else a*b)
            elif rs==16 and fn==0x0d:self.f[fd]=math.trunc(floating(self.f[fs]))&0xffffffff
            elif rs==16 and fn==0x3c:self.fp_condition=floating(self.f[fs])<floating(self.f[ft])
            else:raise AssertionError(f'Unsupported FP {w:08x}')
        else:super().simple(w)
def make(raw,count,random,wide=True):
    c=RankingCPU(raw);c.r=[0 if n==0 else 0x60100000+n*0x10101 for n in range(32)]
    c.r[29]=SP;c.r[31]=0x15012340;c.put(0x800d23b0,RESOURCE,4);c.put(0x8008fd8c,count,1)
    c.allowed=[(SP-0xd0,SP),(BANK,BANK+4096),(RESOURCE+0x15b4,RESOURCE+0x16b4)]
    for at in (SP-0xb9,SP, BANK-4,BANK+4096):c.put(at,0x7eedfeed,4)
    def rng(m):
        m.f[0]=f32(random)
        for reg in (2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25):m.r[reg]=0xdeadbeef
    c.callbacks[0x150ada68]=rng
    return c
rankings=retail=0
for count in (1,2,3,4,7,8,15,16,17,31,32,63,64):
    for random in (0.,0.125,0.499,0.501,0.999):
        c=make(code,count,random);initial=c.r[:];c.run(0x1508bc20,c.r[31],500000)
        assert c.r[29]==SP and c.r[31]==initial[31]
        assert c.r[16:24]==initial[16:24] and c.r[30]==initial[30]
        assert c.get(SP-0xb9,4)==0x7eedfeed and c.get(SP,4)==0x7eedfeed
        assert c.get(BANK-4,4)==0x7eedfeed and c.get(BANK+4096,4)==0x7eedfeed
        matrix=bytes(c.mem.get(BANK+n,0) for n in range(4096))
        for row in range(64):
            active=matrix[row*64:row*64+count]
            assert (active.count(85)==1 and all(v>=85 for v in active)) if row<count else not any(active)
            assert not any(matrix[row*64+count:(row+1)*64])
        if count<=16:
            p=make(parent,count,random,False);p.allowed=[(SP-0x88,SP),(RESOURCE+0x15b4,RESOURCE+0x16b4)]
            p.run(0x1508bc20,p.r[31],500000)
            for row in range(16):
                for col in range(16):
                    expected=p.get(RESOURCE+0x15b4+row*16+col,1)
                    assert c.get(BANK+row*64+col,1)==expected,(count,random,row,col,'retail ranking')
                    assert c.get(RESOURCE+0x15b4+row*16+col,1)==expected
            retail+=1
        rankings+=1
# Execute actual decision-selector clearing at64 entries, including odd tails.
scratch=0
for count in range(1,65):
    c=RankingCPU(code);c.r[29]=SP;c.r[19]=count
    c.allowed=[(SP+0x7c,SP+0xbc)]
    c.put(SP+0x7b,0xab,1);c.put(SP+0xbc,0xcd,1)
    for n in range(64):c.put(SP+0x7c+n,0xee,1)
    c.run(0x1508bf94,0x1508bfe0)
    assert [c.get(SP+0x7c+n,1) for n in range(64)]==[0]*count+[0xee]*(64-count)
    assert c.get(SP+0x7b,1)==0xab and c.get(SP+0xbc,1)==0xcd
    scratch+=1
row_consumers=0
for row in range(64):
    c=RankingCPU(code);c.r=[0 if n==0 else 0x60100000+n*0x10101 for n in range(32)]
    c.r[29]=SP;c.r[9]=row;c.put(SP+0x2c,0x80435000,4);c.put(SP+0x28,0x80439000,4)
    expected=c.r[:];expected[15]=row*64;expected[13]=0x980000;expected[17]=BANK+row*64
    expected[8]=0x80435000;expected[10]=0x80439000
    c.run(0x1508ba30,0x1508ba48);assert c.r==expected and not c.writes
    row_consumers+=1
# Frame mapping independently verifies all SP-local references and bothreturns.
frame_refs=0
for lo,hi,threshold in ((0x1508bc20,0x1508bf14,0x60),(0x1508bf14,0x1508c194,0x8c)):
    for pc in range(lo,hi,4):
        w=struct.unpack_from('>I',parent,pc-0x15000000)[0];new=struct.unpack_from('>I',code,pc-0x15000000)[0]
        op=w>>26;rs=(w>>21)&31;imm=w&65535
        if rs==29 and op in (9,32,33,35,36,37,40,41,43,49,53,57,61) and threshold<=imm<0x8000:
            assert (new&0xffff0000)==(w&0xffff0000) and new&65535==imm+48
            frame_refs+=1
assert struct.unpack_from('>I',code,0x8bf14)[0]==0x27bdff20
assert struct.unpack_from('>I',code,0x8c190)[0]==0x27bd00e0
for g in GUARDS:
    value=reduce_words(code[g['start']:g['end']],g['operation']);hi,lo=struct.unpack_from('>II',code,g['constant'])
    assert value==((hi&65535)<<16)|(lo&65535)
assert struct.unpack_from('>II',rom,0x10)==crc6105(rom)
report={'rom':NAME,'result':'PASSED','full_ranking_initializations':rankings,'retail_ranking_comparisons':retail,
        'actual_scratch_clear_cases':scratch,'row_consumers':row_consumers,'frame_references':frame_refs,'guards_cic_valid':True,
        'limitations':['Random generator uses explicit modeled values','Full decision selector and remaining resource vectors not validated','Still16 actual participants']}
(ROOT/'ranking64-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

