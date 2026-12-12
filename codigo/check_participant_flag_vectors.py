"""Execute flag/target hooks and their real bounds; never access a process."""
from pathlib import Path
import json,struct,hashlib
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent;NAME='raptor16-vectors64-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
code=b''.join(unpack(rom,511)[0]);parent=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
RESOURCE=0x80180000;SP=0x80700000;MODEL=0x80200000;BEGIN=0x8043e200;END=0x8043e400
def snapshot(c,lo,hi):return bytes(c.mem.get(at,0) for at in range(lo,hi))
def make(raw,h,index):
    c=CPU(raw);c.r=[0 if n==0 else 0x60100000+n*0x10101 for n in range(32)]
    c.r[29]=SP;c.r[31]=0x15012340;c.put(0x800d23b0,RESOURCE,4)
    c.allowed=[(SP-16,SP),(RESOURCE,RESOURCE+0x2200),(BEGIN,END),(MODEL+0x129,MODEL+0x12a)]
    for at in range(RESOURCE,RESOURCE+0x2200,4):c.put(at,0x7eed1234,4)
    for at in range(BEGIN-4,END+4,4):c.put(at,0x7eed5678,4)
    pc=int(h['memory_pc'],16);old=struct.unpack_from('>I',parent,pc-0x15000000)[0]
    prev=struct.unpack_from('>I',parent,pc-0x15000004)[0]
    rs,imm=(old>>21)&31,old&65535;bank=int(h['bank'],16);dest=int(h['new_bank'],16)
    address=(RESOURCE+bank+index*4-imm)&0xffffffff;c.r[rs]=address
    prs,prt,prd=(prev>>21)&31,(prev>>16)&31,(prev>>11)&31
    if prev>>26==0 and prev&63==33:
        assert prd==rs and prs!=prt and prs and prt
        c.r[prs]=RESOURCE+bank if imm==0 else RESOURCE
        c.r[prt]=(address-c.r[prs])&0xffffffff
    elif prev>>26==40:
        assert pc==0x1508d8a0;c.r[prs]=MODEL
    else:raise AssertionError((hex(pc),hex(prev)))
    value=0x56780000+(index&63);c.put((RESOURCE+bank+index*4)&0xffffffff,value,4)
    if 0<=index<64:c.put(dest+index*4,value,4)
    saved=c.r[:];c.simple(prev)
    assert (c.r[rs]+imm)&0xffffffff==(RESOURCE+bank+index*4)&0xffffffff
    c.r=saved;c.writes=[];c.reads=[];return c
cases=retail=invalid=0
for h in meta['participant_vector_helpers']:
    if h['kind']!='word_access':continue
    hook=int(h['hook'],16);resume=int(h['resume'],16);bank=int(h['bank'],16);dest=int(h['new_bank'],16)
    rt=h['target_register'];pc=int(h['memory_pc'],16);prev=struct.unpack_from('>I',parent,pc-0x15000004)[0]
    for index in range(64):
        a,b=make(parent,h,index),make(code,h,index)
        legacy=snapshot(b,RESOURCE,RESOURCE+0x2200);new=snapshot(b,BEGIN,END)
        expected=b.r[:];b.simple(prev);expected=b.r[:];b.r=a.r[:];b.writes=[]
        if h['operation']==35:expected[rt]=0x56780000+index
        b.run(hook,resume);assert b.r==expected,(hex(pc),index,'GPR')
        old_expected=bytearray(legacy);new_expected=bytearray(new)
        if h['operation']==43:
            value=expected[rt].to_bytes(4,'big');at=dest-BEGIN+index*4
            new_expected[at:at+4]=value
            if index<16:old_expected[bank+index*4:bank+index*4+4]=value
        assert snapshot(b,RESOURCE,RESOURCE+0x2200)==old_expected,(hex(pc),index,'asset')
        assert snapshot(b,BEGIN,END)==new_expected,(hex(pc),index,'expanded')
        assert b.get(BEGIN-4,4)==b.get(END,4)==0x7eed5678
        if index<16:
            a.run(hook,resume);assert a.r==b.r
            assert snapshot(a,RESOURCE,RESOURCE+0x2200)==snapshot(b,RESOURCE,RESOURCE+0x2200)
            retail+=1
        cases+=1
    for index in (-1,64,77,127,255):
        c=make(code,h,index);legacy=snapshot(c,RESOURCE,RESOURCE+0x2200);new=snapshot(c,BEGIN,END)
        c.simple(prev);expected=c.r[:]
        if h['operation']==35:expected[rt]=0xffffffff
        c=make(code,h,index);c.run(hook,resume)
        assert c.r==expected and snapshot(c,RESOURCE,RESOURCE+0x2200)==legacy and snapshot(c,BEGIN,END)==new
        invalid+=1
# Execute both branch outcomes around relocated S2 formation. Calls occur
# after the stop and are not simulated in this bounded base-formation check.
base_cases=0
for outcome in (0,1):
    c=CPU(code);c.r[1]=outcome;c.r[5]=1;c.r[19]=RESOURCE
    c.run(0x1508ba00,0x1508ba0c);assert c.r[18]==0x80440000 and c.r[5]==(1 if outcome else 4)
    base_cases+=1
for index in range(64):
    c=CPU(code);c.r[18]=0x80440000;c.r[25]=index*4;c.simple(c.word(0x1508bb04))
    c.put(0x8043e300+index*4,0x40000000+index,4)
    c.run(0x1508bb20,0x1508bb24)
    assert c.r[15]==0x40000000+index;base_cases+=1
init_cases=0
stop=0x10000000|((struct.unpack_from('>I',parent,0x89f94)[0]&0x3ffffff)<<2)
for active in (False,True):
    c=CPU(code);c.r=[0 if n==0 else n*0x1234567 for n in range(32)];c.r[29]=SP
    saved=c.r[:];c.put(0x800d23b0,RESOURCE if active else 0,4)
    c.allowed=[(SP-24,SP),(BEGIN,END+4)]
    for at in range(BEGIN-4,END+8,4):c.put(at,0x7eed5678,4)
    for bank in (0x5c,0x11c):
        for index in range(16):c.put(RESOURCE+bank+index*4,0x10000000+bank+index,4)
    c.run(0x15089f94,stop)
    assert c.r==saved
    for old,dest in meta['participant_vector_banks'].items():
        bank=int(old,16);base=int(dest,16)
        for index in range(64):
            expected=0x7eed5678 if not active else 0x10000000+bank+index if index<16 else (0 if bank==0x5c else 0xffffffff)
            assert c.get(base+index*4,4)==expected
    assert c.get(BEGIN-4,4)==c.get(END+4,4)==0x7eed5678
    assert c.get(END,4)==(0x56454332 if active else 0x7eed5678);init_cases+=1
for g in GUARDS:
    actual=reduce_words(code[g['start']:g['end']],g['operation']);hi,lo=struct.unpack_from('>II',code,g['constant'])
    assert actual==(((hi&65535)<<16)|(lo&65535))
# Preserve every byte except the exact declared patches and new helpers.
expected=bytearray(parent)
for p in meta['patches']:struct.pack_into('>I',expected,int(p['offset'],16),int(p['new'],16))
for h in meta['participant_vector_helpers']:
    at=int(h['offset'],16);blob=bytes.fromhex(h['new']);expected[at:at+len(blob)]=blob
assert code==expected
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
assert hashlib.sha256(rom).hexdigest()==meta['output_sha256']
report={'passed':True,'hook_cases':cases,'retail_comparisons':retail,'invalid_indices':invalid,
        'stable_base_cases':base_cases,'initializations':init_cases,'guards_and_cic_valid':True,
        'limitations':['No64 participants','Stable-base check stops before AI calls','Other resource vectors and indirect aliases pending']}
(ROOT/'vectors64-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
