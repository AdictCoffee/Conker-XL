"""Validate actual contact-mask helpers and candidate-search instructions.

No geometry is executed. MFLO prefix gets an explicit LO; candidate-search
uses no geometry or call stubs. This is not77 active actors in gameplay.
"""
from pathlib import Path
import json,struct,hashlib
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent;NAME='raptor16-contact77-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
code=b''.join(unpack(rom,511)[0]);parent=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
BANK=0x80433020;STATUS=0x80433000;LEGACY=0x800cc268
class ContactCPU(CPU):
    def __init__(self,raw):super().__init__(raw);self.lo=0
    def simple(self,w):
        if w>>26==0 and w&63==0x12:self.r[(w>>11)&31]=self.lo
        else:super().simple(w)
def make(mask,status=0,raw=code):
    c=ContactCPU(raw)
    c.r=[0 if n==0 else (0x61200000+n*0x10101)&0xffffffff for n in range(32)]
    c.r[29]=0x80700000;c.r[31]=0x15012340
    for n in range(3):c.put(BANK+n*4,(mask>>(32*n))&0xffffffff,4)
    for n in range(2):c.put(STATUS+n*4,(status>>(32*n))&0xffffffff,4)
    c.put(LEGACY,mask&0xffffffff,4)
    c.allowed=[(BANK,BANK+12),(LEGACY,LEGACY+4),(0x806ffff8,0x80700000)]
    c.put(BANK-4,0x13579bdf,4);c.put(BANK+12,0xfdb97531,4)
    c.put(LEGACY+4,0x71e1cafe,4)
    return c
masks=[0,1,2,1<<31,1<<32,1<<63,1<<64,1<<76,(1<<77)-1,0x1100220044008800]
statuses=[0,1,1<<31,1<<32,1<<63,(1<<64)-1]
indices=list(range(77))+[77,95,127,-1]
query_cases=0
for q in meta['queries']:
    for mask in masks:
        for status in statuses if q['filtered'] else [0]:
            for idx in indices:
                c=make(mask,status);c.r[q['index']]=idx&0xffffffff;c.lo=idx&0xffffffff
                saved=c.r.copy();c.run(int(q['pc'],16),int(q['resume'],16))
                effective=mask&~status if q['filtered'] else mask
                expected=(1<<(idx&31)) if 0<=idx<77 and (effective>>idx)&1 else 0
                assert c.r[q['result']]==expected,(q['name'],idx,hex(mask),hex(status))
                changed={1,q['mask'],q['bit'],q['result']}
                if q['mflo_prefix']:changed.add(q['index'])
                assert all(a==b for n,(a,b) in enumerate(zip(saved,c.r)) if n not in changed),(q['name'],idx,'register')
                assert not c.writes
                query_cases+=1

write_cases=0
for mask in masks:
    for idx in indices:
        c=make(mask);c.r[4]=idx&0xffffffff;c.r[6]=LEGACY
        c.run(0x1505d480,0x1505d490)
        expected=mask|(1<<idx) if 0<=idx<77 else mask
        actual=sum(c.get(BANK+n*4,4)<<(32*n) for n in range(3))
        assert actual==expected,(idx,hex(mask),hex(actual))
        assert c.get(LEGACY,4)==expected&0xffffffff
        assert c.get(BANK-4,4)==0x13579bdf and c.get(BANK+12,4)==0xfdb97531
        assert c.get(LEGACY+4,4)==0x71e1cafe
        write_cases+=1
    for w in meta['writers']:
        if w['operation']!='clear':continue
        c=make(mask);c.run(int(w['pc'],16),int(w['resume'],16))
        assert not any(c.get(BANK+n*4,4) for n in range(3)) and c.get(LEGACY,4)==0
        assert c.r[1]==0x800d0000,'Replay original AT for unchanged following instructions'
        assert c.get(LEGACY+4,4)==0x71e1cafe
        write_cases+=1

aggregate_cases=0
for q in meta['aggregates']:
    for mask in masks:
        for status in statuses if q.get('filtered') else [0]:
            c=make(mask,status);saved=c.r.copy()
            effective=mask&~status if q.get('filtered') else mask&~1 if q.get('exclude_zero') else mask
            stop=int(q['taken'] if not effective else q['fall'],16) if 'taken' in q else int(q['resume'],16)
            # Check replayed likely-delay memory operands at ORIGINAL SP.
            c.put(0x80700034,0x150abc00,4)
            c.put((c.r[16]+0x7a)&0xffffffff,0x7351,2)
            c.put((c.r[16]+0xb0)&0xffffffff,0xfd,1)
            c.run(int(q['pc'],16),stop)
            assert bool(c.r[q['result']])==bool(effective),(q['name'],hex(mask),hex(status))
            assert c.r[29]==saved[29] and c.r[8]==saved[8]
            if 'taken' in q and not effective:
                if q['name']=='any_contact_a':assert c.r[15]==0x7351
                if q['name']=='any_contact_b':assert c.r[2]==0xfffffffd
                if q['name']=='any_contact_c':assert c.r[31]==0x150abc00
            aggregate_cases+=1

# Run the original candidate-search loop, now patched to query every index.
# Cases exercise both word boundaries, the top actor slot, status exclusion,
# a fully empty set, and all-status-filtered sets without a modulo32 alias.
search_cases=0
for wanted in (None,0,15,16,31,32,47,63,64,76):
    for status in statuses:
        mask=0 if wanted is None else 1<<wanted
        c=make(mask,status);c.run(0x150bdd70,0x150bddcc)
        expected=wanted if wanted is not None and not ((status>>wanted)&1) else 77
        assert c.r[2]==expected,(wanted,hex(status),c.r[2])
        search_cases+=1

# Compare branch choices to parent for all sampled retail25-bit masks; three
# modified branches preserve the exact likely-delay behavior on zero/nonzero.
retail_cases=0
for q in meta['aggregates']:
    if 'taken' not in q:continue
    for mask in [0,1,2,3,0xffff,1<<24,0x123456]:
        expected_stop=int(q['taken'] if mask==0 else q['fall'],16)
        a=make(mask,raw=parent);b=make(mask)
        if q['name'] in ('any_contact_a','any_contact_b'):a.r[11]=0x800d0000
        else:a.r[14]=0x800d0000
        for c in (a,b):
            c.put(0x80700034,0x150abc00,4);c.put((c.r[16]+0x7a)&0xffffffff,0x7351,2);c.put((c.r[16]+0xb0)&0xffffffff,0xfd,1)
            c.run(int(q['pc'],16),expected_stop)
        assert all(x==y for n,(x,y) in enumerate(zip(a.r,b.r)) if n not in (1,q['result'])),q['name']
        retail_cases+=1

boot=make((1<<77)-1);saved_sp=boot.r[29];saved_t0=boot.r[8]
status=json.loads((ROOT/'raptor16-status64-v1.json').read_text())
boot.allowed.append((0x80433018,0x8043301c))
boot.run(0x15007830,int(status['extension']['labels']['boot_status'],16))
assert all(boot.get(BANK+n*4,4)==0 for n in range(3))
assert boot.get(0x80433018,4)==0x50414733 and boot.r[29]==saved_sp and boot.r[8]==saved_t0
for g in GUARDS:
    actual=reduce_words(code[g['start']:g['end']],g['operation']);hi,lo=struct.unpack_from('>II',code,g['constant'])
    assert actual==(((hi&65535)<<16)|(lo&65535))
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
assert hashlib.sha256(rom).hexdigest()==meta['output_sha256']
report={'passed':True,'query_cases':query_cases,'writer_reset_cases':write_cases,'aggregate_cases':aggregate_cases,
    'actual_candidate_search_cases':search_cases,'retail_branch_comparisons':retail_cases,
    'boot_clears_contact_mask_and_preserves_probe_chain':True,'four_guards_and_cic6105_valid':True,
    'limitations':['No geometry or77 live actors','LO for selected-actor query explicitly supplied','Runtime verification pending']}
(ROOT/'contact77-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
