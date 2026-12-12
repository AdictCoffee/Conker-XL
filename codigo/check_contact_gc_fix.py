"""Execute actual resource-release routine for live shared-model owners.

Low-level freeing calls are recorded, not an allocator implementation. Actor
private cleanup8434C is stubbed; the shared-model ownership scan is real code.
"""
from pathlib import Path
import json,struct,hashlib
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent;NAME='raptor16-contact77-v2'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
code=b''.join(unpack(rom,511)[0]);parent=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
POOL=0x80418000;STRIDE=0x32c;DYING=17;MODEL=22;MODEL_PTR=0x80240010
class ReleaseCPU(CPU):
    def __init__(self,raw):super().__init__(raw);self.lo=0
    def simple(self,w):
        if w>>26==0 and w&63==0x1a:
            a=self.r[(w>>21)&31];b=self.r[(w>>16)&31]
            a=a-0x100000000 if a&0x80000000 else a;b=b-0x100000000 if b&0x80000000 else b
            assert b;self.lo=(abs(a)//abs(b)*(-1 if (a<0)!=(b<0) else 1))&0xffffffff
        elif w>>26==0 and w&63==0x12:self.r[(w>>11)&31]=self.lo
        else:super().simple(w)
def run(raw,owner,owner_class=2,variant='same'):
    c=ReleaseCPU(raw);c.r[4]=POOL+DYING*STRIDE;c.r[31]=0x15012340
    c.allowed=[(POOL,POOL+78*STRIDE),(0x800d1588,0x800d2340),(0x800c5c08,0x800c6650),
               (0x80270000,0x80270100),(0x806fff00,0x80700000)]
    # Dying actor's resource list references a shared secondary model.
    at=POOL+DYING*STRIDE;c.put(at,2,4);c.put(at+4,171,1)
    c.put(at+0x2c4,0x80270000,4);c.put(at+0x2c9,1,1);c.put(0x80270000,MODEL,1)
    c.put(0x800d19a0+171*4,0x80260038,4)
    c.put(0x800d1c90+MODEL*4,MODEL_PTR,4)
    if owner is not None:
        a=POOL+owner*STRIDE;c.put(a,owner_class,4);c.put(a+4,MODEL,1)
        c.put(a+5,0 if variant!='excluded_class' else 2,1)
        c.put(a+0x2c4,0x80270040,4);c.put(a+0x2c9,1,1)
        dep=MODEL if variant!='different' else MODEL+1;c.put(0x80270040,dep,1)
        if variant=='alias':c.put(0x800d1c90+(MODEL+1)*4,MODEL_PTR,4);c.put(0x80270040,MODEL+1,1)
    c.callbacks[0x1508434c]=lambda _:None
    frees=[]
    c.callbacks[0x100043b4]=lambda cpu:frees.append(cpu.r[4])
    c.callbacks[0x10004074]=lambda cpu:frees.append(cpu.r[4])
    saved=c.r.copy();c.run(0x15084558,0x15012340)
    assert all(c.r[n]==saved[n] for n in range(16,24)) and c.r[29]==saved[29]
    assert all(a<POOL+77*STRIDE for a,size in c.reads if POOL<=a<POOL+78*STRIDE),'Sentinel read'
    return {'pointer':c.get(0x800d1c90+MODEL*4,4),'frees':frees,'scan_reads':len(c.reads)}
cases=[]
for owner in (None,0,15,24,25,31,32,63,64,76):
    for variant in ('same','alias','different','excluded_class'):
        a=run(parent,owner,variant=variant);b=run(code,owner,variant=variant)
        retain=owner is not None and variant in ('same','alias')
        assert b['pointer']==(MODEL_PTR if retain else 0),(owner,variant,b)
        assert (MODEL_PTR-16 in b['frees'])==(not retain),(owner,variant,b)
        if owner is None or owner<25:assert a['pointer']==b['pointer'] and a['frees']==b['frees']
        elif retain:assert a['pointer']==0 and MODEL_PTR-16 in a['frees'],'Reproduce old premature release'
        cases.append({'owner':owner,'variant':variant,'parent':a,'fixed':b})
for g in GUARDS:
    actual=reduce_words(code[g['start']:g['end']],g['operation']);hi,lo=struct.unpack_from('>II',code,g['constant'])
    assert actual==(((hi&65535)<<16)|(lo&65535))
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
assert hashlib.sha256(rom).hexdigest()==meta['output_sha256']
report={'passed':True,'ownership_cases':len(cases),'cases':cases,
        'original_25_slot_scan_releases_live_high_slot_model':True,'fixed_scan_preserves_live_high_slot_model':True,
        'guards_and_cic_valid':True,'limitations':['Private cleanup and freeing calls modeled','Not proof of actual crash causal chain or runtime stability']}
(ROOT/'contact77-gc-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
