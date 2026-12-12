"""Execute render-dependency producer/reader; preserve live loop AT flag."""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent;NAME='raptor16-render77-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
code=b''.join(unpack(rom,511)[0]);parent=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
BANK=0x8043302c;LEGACY=0x800c3e74
def make(mask,raw=code):
    c=CPU(raw);c.r=[0 if n==0 else 0x61100000+n*0x10101 for n in range(32)]
    c.r[29]=0x80700000;c.r[3]=LEGACY
    for n in range(3):c.put(BANK+n*4,(mask>>(n*32))&0xffffffff,4)
    c.put(LEGACY,mask&0xffffffff,4);c.put(BANK-4,0xfacade17,4);c.put(BANK+12,0xca11ffee,4)
    c.put(LEGACY+4,0x12345678,4)
    c.allowed=[(BANK,BANK+12),(LEGACY,LEGACY+4),(0x806ffff8,0x80700000)]
    return c
masks=[0,1,1<<24,1<<31,1<<32,1<<63,1<<64,1<<76,(1<<77)-1]
cases=0
for mask in masks:
    c=make(mask);saved=c.r.copy();c.run(0x1502bf18,0x1502bf20)
    assert all(c.get(BANK+n*4,4)==0 for n in range(3)) and c.get(LEGACY,4)==0
    assert all(a==b for n,(a,b) in enumerate(zip(saved,c.r)) if n!=7)
    for idx in list(range(77))+[-1,77,95,127,255]:
        c=make(mask);c.r[15]=(idx+32)&0xffffffff;c.r[1]=idx&1;saved=c.r.copy()
        c.run(0x1502bf3c,0x1502bf50)
        expected=mask|(1<<idx) if 0<=idx<77 else mask
        actual=sum(c.get(BANK+n*4,4)<<(n*32) for n in range(3))
        assert actual==expected and c.get(LEGACY,4)==expected&0xffffffff
        assert all(a==b for n,(a,b) in enumerate(zip(saved,c.r)) if n not in (10,14,24,25))
        assert c.get(BANK-4,4)==0xfacade17 and c.get(BANK+12,4)==0xca11ffee and c.get(LEGACY+4,4)==0x12345678
        q=make(expected);q.r[24]=idx&0xffffffff;saved=q.r.copy();q.run(0x1502e010,0x1502e024)
        assert bool(q.r[25])==bool(0<=idx<77 and (expected>>idx)&1)
        assert all(a==b for n,(a,b) in enumerate(zip(saved,q.r)) if n not in (14,15,25))
        cases+=1
retail=0
for idx in range(25):
    for mask in (0,1,0x123456,0x1ffffff):
        a=make(mask,parent);b=make(mask)
        for c in (a,b):c.r[15]=idx+32;c.r[1]=idx&1;c.run(0x1502bf3c,0x1502bf50)
        assert a.get(LEGACY,4)==b.get(LEGACY,4) and a.r[1]==b.r[1] and a.r[29]==b.r[29]
        # Query preserves exact lower-word mask value for the retail range.
        a=make(mask,parent);b=make(mask)
        for c in (a,b):c.r[24]=idx;c.run(0x1502e010,0x1502e024)
        assert a.r==b.r
        retail+=1
for g in GUARDS:
    actual=reduce_words(code[g['start']:g['end']],g['operation']);hi,lo=struct.unpack_from('>II',code,g['constant'])
    assert actual==(((hi&65535)<<16)|(lo&65535))
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
assert hashlib.sha256(rom).hexdigest()==meta['output_sha256']
report={'passed':True,'set_query_cases':cases,'retail_comparisons':retail,'live_at_loop_flag_preserved':True,
        'canaries_intact':True,'guards_and_cic_valid':True,'limitations':['No rendering geometry or77 live actors','Runtime verification pending']}
(ROOT/'render77-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
