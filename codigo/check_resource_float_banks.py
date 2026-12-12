"""Execute all52 bank hooks at all64 indices, with register/canary checks.

Only raw FP loads/stores and preceding single-precision additions are modeled.
The two random-number calls execute a return stub, testing their control flow.
"""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent;NAME='raptor16-floats64-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
code=b''.join(unpack(rom,511)[0]);parent=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
RESOURCE=0x80180000;SP=0x80700000
def stub(raw):
    out=bytearray(raw);struct.pack_into('>II',out,0xada68,0x03e00008,0)
    return bytes(out)
test_code,test_parent=stub(code),stub(parent)
class FloatCPU(CPU):
    def __init__(self,raw):super().__init__(raw);self.f=[struct.unpack('>I',struct.pack('>f',n/8+1))[0] for n in range(32)]
    def simple(self,w):
        op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;si=(w&65535)-(65536 if w&32768 else 0)
        if op==49:self.f[rt]=self.get((self.r[rs]+si)&0xffffffff,4)
        elif op==57:self.store((self.r[rs]+si)&0xffffffff,self.f[rt],4)
        elif op==17 and rs==4:self.f[(w>>11)&31]=self.r[rt]
        elif op==17 and rs==16 and w&63==0:
            fs,ft,fd=(w>>11)&31,(w>>16)&31,(w>>6)&31
            value=struct.unpack('>f',struct.pack('>I',self.f[fs]))[0]+struct.unpack('>f',struct.pack('>I',self.f[ft]))[0]
            self.f[fd]=struct.unpack('>I',struct.pack('>f',value))[0]
        else:super().simple(w)
def make(raw,item,idx):
    c=FloatCPU(raw);c.r=[0 if n==0 else 0x60100000+n*0x10101 for n in range(32)]
    c.r[29]=SP;c.r[31]=0x15012340;c.put(0x800d23b0,RESOURCE,4)
    c.allowed=[(RESOURCE,RESOURCE+0x2200),(0x80433ffc,0x80434404),(SP-16,SP+0x100)]
    for at in range(RESOURCE,RESOURCE+0x2200,4):c.put(at,0x7eed1234,4)
    for at in range(0x80433ffc,0x80434404,4):c.put(at,0x7eed5678,4)
    pc=int(item['memory_pc'],16);w=struct.unpack_from('>I',parent,pc-0x15000000)[0]
    bank=int(item['bank'],16);newbank=int(item['new_bank'],16);rs=(w>>21)&31;imm=w&65535
    desired=(RESOURCE+bank+idx*4-imm)&0xffffffff;c.r[rs]=desired
    prev=struct.unpack_from('>I',parent,pc-0x15000004)[0];op=prev>>26
    prs,prt,prd=(prev>>21)&31,(prev>>16)&31,(prev>>11)&31
    if op==0 and prev&63==33 and prd==rs:
        assert prs!=prt and prs and prt
        c.r[prs]=RESOURCE;c.r[prt]=(desired-RESOURCE)&0xffffffff
    elif op in (32,33,35,36,37):
        imm2=(prev&65535)-(65536 if prev&32768 else 0);at=(c.r[prs]+imm2)&0xffffffff
        c.put(at,desired if prt==rs else 0x1234,4 if op==35 else 2 if op in (33,37) else 1)
    value=0x40200000+(idx&63)*0x1000
    c.put((RESOURCE+bank+idx*4)&0xffffffff,value,4)
    if 0<=idx<64:c.put(newbank+idx*4,value,4)
    # Verify the fixture actually produces the requested address.
    saved_r,saved_f=c.r[:],c.f[:]
    if op!=3:c.simple(prev)
    assert (c.r[rs]+imm)&0xffffffff==(RESOURCE+bank+idx*4)&0xffffffff,(hex(pc),idx)
    c.r,c.f=saved_r,saved_f;c.writes=[];c.reads=[]
    return c
cases=retail=invalid=0
for item in meta['float_bank_helpers']:
    hook=int(item['hook'],16);resume=int(item['resume'],16);bank=int(item['bank'],16);newbank=int(item['new_bank'],16)
    for idx in range(64):
        a,b=make(test_parent,item,idx),make(test_code,item,idx)
        old=bytes(b.mem.get(RESOURCE+n,0) for n in range(0x2200))
        new=bytes(b.mem.get(0x80434000+n,0) for n in range(1024))
        a.run(hook,resume);b.run(hook,resume)
        assert a.r==b.r and a.f==b.f,(item['memory_pc'],idx,'register mismatch')
        expected_old=bytearray(old);expected_new=bytearray(new)
        if item['operation']==57:
            value=a.f[item['fpr']].to_bytes(4,'big')
            rel=newbank-0x80434000+idx*4;expected_new[rel:rel+4]=value
            if idx<16:expected_old[bank+idx*4:bank+idx*4+4]=value
        assert bytes(b.mem.get(RESOURCE+n,0) for n in range(0x2200))==expected_old,(item['memory_pc'],idx,'legacy alias')
        assert bytes(b.mem.get(0x80434000+n,0) for n in range(1024))==expected_new,(item['memory_pc'],idx,'new bank alias')
        assert b.get(0x80433ffc,4)==0x7eed5678 and b.get(0x80434400,4)==0x7eed5678
        assert all(at in (SP-16,SP-12,SP-8) or (0x80434000<=at<0x80434400) or idx<16 and at==RESOURCE+bank+idx*4 for at,size in b.writes)
        cases+=1;retail+=idx<16
    for idx in (-1,64,77,127,255):
        b=make(test_code,item,idx)
        old={at:v for at,v in b.mem.items() if not SP-16<=at<SP}
        before=b.f[:];b.run(hook,resume)
        assert {at:v for at,v in b.mem.items() if not SP-16<=at<SP}==old,(item['memory_pc'],idx,'invalid store')
        if item['operation']==49:assert b.f[item['fpr']]==0
        assert b.r[29]==SP
        invalid+=1
init_cases=0
for active in (False,True):
    c=FloatCPU(code);c.r=[n*0x1234567 for n in range(32)];c.r[29]=SP
    c.put(0x800d23b0,RESOURCE if active else 0,4);c.put(SP+0x14,0x15012340,4)
    c.allowed=[(SP-16,SP),(0x80434000,0x80434404)]
    for n,dest in enumerate(meta['float_banks'].values()):
        base=int(dest,16)
        for idx in range(64):c.put(base+idx*4,0x12340000+n*256+idx,4)
    saved=c.r[:];f=c.f[:];c.run(0x15089f8c,0x15089f94)
    for n,dest in enumerate(meta['float_banks'].values()):
        base=int(dest,16)
        for idx in range(64):assert c.get(base+idx*4,4)==0x12340000+n*256+(idx if idx<16 or not active else 0)
    assert c.r[29]==SP+0x28 and c.r[31]==0x15012340 and c.f==f
    assert all(a==b for n,(a,b) in enumerate(zip(saved,c.r)) if n not in (29,31))
    assert c.get(0x80434400,4)==(0x464c5434 if active else 0)
    init_cases+=1
for g in GUARDS:
    actual=reduce_words(code[g['start']:g['end']],g['operation']);hi,lo=struct.unpack_from('>II',code,g['constant'])
    assert actual==(((hi&65535)<<16)|(lo&65535))
for probe in meta['probes']:
    start=int(probe['pc'],16)-0x15000000;expected=bytes.fromhex(probe['new']);assert code[start:start+len(expected)]==expected
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
assert hashlib.sha256(rom).hexdigest()==meta['output_sha256']
report={'passed':True,'hooks':52,'all64_index_cases':cases,'retail_comparisons':retail,'invalid_index_cases':invalid,
        'initialization_cases':init_cases,'registers_stack_fpr_and_canaries_preserved':True,'guards_cic_probes_valid':True,
        'limitations':['Single-precision preceding additions modeled; random calls use return stub','Not full geometry, interprocedural alias coverage or64-person gameplay','Runtime verification pending']}
(ROOT/'floats64-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
