"""Run compiled contact helpers, all fourteen wrappers and original branches."""
from pathlib import Path
import json,re,struct,hashlib,ast,sys
from mips_test_cpu import CPU
import native_contact_mask_support as contact
ROOT=Path(__file__).resolve().parent;ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
RAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER
EVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH
CACHE_RESERVE='--cache-reserve' in sys.argv or EVENTS_RESERVE
BYTE_TABLES='--byte-tables' in sys.argv or CACHE_RESERVE
ACTIVE_MASK='--active-mask' in sys.argv or BYTE_TABLES
STATUS='--status-mask' in sys.argv or ACTIVE_MASK
BUILD=ROOT/('cbfd-native-source/mods/participant_vectors_actor_status/build' if STATUS else 'cbfd-native-source/mods/participant_vectors_actor_contact/build')
if ACTIVE_MASK:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_active/build'
if BYTE_TABLES:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_byte_tables/build'
if CACHE_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache/build'
if EVENTS_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_events/build'
if RAY_SCRATCH:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_scratch/build'
if RAY_PRODUCER:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build'
if RAY_PIPELINE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'
if ACTOR_CAPACITY:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build'
if CACHE_BOUNDS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'
if EVENT_INIT:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build'
if CONTACT_SCAN:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
if ROSTER64:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(BUILD/'mod_binary.bin').read_bytes()
symbols={name:int(address,16) for address,name in re.findall(
    r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(BUILD/'mod.map').read_text(),re.M)}
# Use the existing integer runner with the additional HI/LO instructions.
tree=ast.parse((ROOT/'check_native_render_mask.py').read_text())
node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'contact_cpu','exec'),ns)
class ContactCPU(ns['RenderCPU']):
    def simple(self,w):
        if w>>26==0 and w&63==7:
            rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;value=self.r[rt]
            self.r[rd]=((value-0x100000000 if value&0x80000000 else value)>>(self.r[rs]&31))&0xFFFFFFFF
        else:super().simple(w)
c=ContactCPU(raw);c.hi=0x12345678;c.lo=0x89ABCDEF
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80700100),
    (0x800CC268,0x800CC26C),(0x80300000,0x80302000)]
for i,v in enumerate(raw):c.put(0x81000000+i,v,1)
state=symbols['conker_native_contact_mask'];mask=state+52;legacy=0x800CC268;status=0x800D18A0
status_words=symbols['conker_native_status_masks']+44 if STATUS else None
def seed_status(value):
    c.put(status,value,2)
    if STATUS:c.put(status_words,value,4);c.put(status_words+4,0,4)
assert [c.get(state+i*4,4) for i in range(3)]==[0x43544D31,1,77]
def canaries():assert c.get(state+48,4)==0x434F4E31 and c.get(state+64,4)==0x434F4E32
canaries()
def invoke(name,args=()):
    c.r=[0]+[0x80300000+i*64 for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
    for i,a in enumerate(args):c.r[4+i]=a
    c.run(symbols[name],0xFFFFFFFF,max_steps=1000)
    assert c.r[29]==0x80700000;canaries();return c.r[2]
single_cases=0
for index in list(range(77))+[77,0xFFFFFFFF]:
    invoke('native_contact_clear');low=invoke('native_contact_set',(index,legacy,0))
    expected=[0,0,0]
    if index<77:expected[index>>5]=1<<(index&31)
    assert [c.get(mask+i*4,4) for i in range(3)]==expected and low==expected[0]
    seed_status(0xFFFF)
    for filtered in (0,1):
        word=expected[index>>5] if index<77 else 0
        if filtered and index<32:word&=~0xFFFF
        assert invoke('native_contact_word',(index,filtered))==word
    single_cases+=1
aggregate_cases=0
for low in (0,1,0xFFFFFFFF,0x80000000,0x80000001):
    for upper in (0,1,0x80000000):
        for third in (0,0x1000):
            for filtered in (0,1):
                for exclude in (0,1):
                    for i,v in enumerate((low,upper,third)):c.put(mask+i*4,v,4)
                    first=low&~0xFFFF if filtered else low
                    if exclude:first=((first-0x100000000 if first&0x80000000 else first)>>1)&0xFFFFFFFF
                    assert invoke('native_contact_aggregate',(exclude,filtered))==first|upper|third
                    aggregate_cases+=1
# Unknown destination must retain the original32-bit operation.
for index in (0,31,32,76):
    before=[c.get(mask+i*4,4) for i in range(3)]
    assert invoke('native_contact_set',(index,0x80300100,0x55AA00FF))==0x55AA00FF|(1<<(index&31))
    assert [c.get(mask+i*4,4) for i in range(3)]==before
wrapper_cases=0;branch_cases=0
for pc,(kind,count,item) in contact.sites.items():
    for index in (0,15,24,31,32,63,64,76,77,0xFFFFFFFF):
        old=[0x55AA00FF,0xAA550F0F,0x1505]
        for i,v in enumerate(old):c.put(mask+i*4,v,4)
        c.put(legacy,old[0],4);seed_status(0xFF)
        c.r=[0]+[0x80300000+i*64 for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        for reg in range(1,29):c.put(c.r[reg]+0x7A,0xBEEF,2);c.put(c.r[reg]+0xB0,0x5A,1)
        c.put(c.r[29]+0x34,0xABCDEF00,4);c.put(c.r[29]+0x3C,0xABCDEF10,4)
        if kind=='query':
            c.r[item['index']]=index
            if item['mflo_prefix']:c.lo=index
            if count==2:
                shift=contact.actors.word(pc);c.r[shift>>16&31]=1
        elif kind=='aggregate' and item.get('filtered'):c.r[12]=0x800D0000
        elif kind=='aggregate' and item.get('exclude_zero'):c.r[10]=0x800D0000
        elif kind=='writer' and item['operation']=='set':c.r[4]=index;c.r[6]=legacy;c.r[14]=old[0]
        before=c.r[:];expected=before[:];hi,lo=c.hi,c.lo
        c.run(symbols[f'conker_contact_site_{pc:08X}'],symbols[f'conker_contact_end_{pc:08X}'],max_steps=2000)
        actual=c.r[:]
        if kind=='query':
            selected=old[index>>5] if index<77 else 0
            if item['filtered'] and index<32:selected&=~0xFF
            expected[item['mask']]=selected
            if item['mflo_prefix']:expected[24]=index
            for i in range(1,count) if count>2 else range(count):
                c.r=expected[:];c.simple(contact.actors.word(pc+i*4));expected=c.r[:]
        elif kind=='aggregate':
            first=old[0]&~0xFF if item.get('filtered') else old[0]
            if item.get('exclude_zero'):
                expected[10]=old[0];first=((first-0x100000000 if first&0x80000000 else first)>>1)&0xFFFFFFFF
            if item.get('filtered'):expected[12]=0xFF;expected[14]=old[0];expected[13]=0xFFFFFF00;expected[4]=before[16]
            expected[item['result']]=first|old[1]|old[2]
        elif item['operation']=='clear':expected[1]=0x800D0000;old=[0,0,0]
        else:
            expected[15]=1;expected[24]=1<<(index&31)
            if index<77:old[index>>5]|=1<<(index&31)
            expected[25]=old[0]
        c.r=actual[:]
        assert c.r==expected,(hex(pc),index,[(i,c.r[i],expected[i]) for i in range(32) if c.r[i]!=expected[i]])
        assert (c.hi,c.lo)==(hi,lo)
        assert [c.get(mask+i*4,4) for i in range(3)]==old
        assert c.get(legacy,4)==old[0];canaries();wrapper_cases+=1
        end=symbols[f'conker_contact_end_{pc:08X}'];branch=c.word(end);op=branch>>26
        if op in (4,5,20,21):
            rs=branch>>21&31;rt=branch>>16&31
            taken=(c.r[rs]==c.r[rt]) if op in (4,20) else c.r[rs]!=c.r[rt]
            before_branch=c.r[:];expected=c.r[:]
            if taken or op<20:c.simple(c.word(end+4));expected=c.r[:]
            c.r=before_branch[:]
            delta=branch&65535;delta-=65536 if delta&32768 else 0
            stop=end+4+delta*4 if taken else end+8
            c.run(end,stop,max_steps=2);assert c.r==expected;branch_cases+=1
reset_cases=0
for seed in (0,1,0xFFFFFFFF,0x80000000):
    for i in range(3):c.put(mask+i*4,0xFFFFFFFF,4)
    c.put(legacy,seed,4)
    c.r=[0]+[0x80300000+i*64 for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
    before=c.r[:];hi,lo=c.hi,c.lo;resets=c.get(state+16,4)
    c.run(symbols['conker_contact_reset_site'],symbols['conker_contact_reset_end'],max_steps=2000)
    assert c.r==before and (c.hi,c.lo)==(hi,lo)
    assert [c.get(mask+i*4,4) for i in range(3)]==[seed,0,0]
    assert c.get(legacy,4)==seed and c.get(state+16,4)==resets+1
    canaries();reset_cases+=1
filtered64_cases=0
if STATUS:
    for index in range(64):
        invoke('native_contact_clear');invoke('native_contact_set',(index,legacy,0))
        c.put(status_words,1<<index if index<32 else 0,4);c.put(status_words+4,1<<(index&31) if index>=32 else 0,4)
        assert invoke('native_contact_word',(index,1))==0
        assert invoke('native_contact_word',(index,0))==1<<(index&31)
        assert invoke('native_contact_aggregate',(0,1))==0
        canaries();filtered64_cases+=1
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    single_bit_cases=single_cases,aggregate_cases=aggregate_cases,wrapper_cases=wrapper_cases,
    filtered64_cases=filtered64_cases,branch_delay_cases=branch_cases,actor_initialization_reset_cases=reset_cases,low32_mirror_and_canaries_checked=True,other_dest_preserves_original32_operation=True,
    capacity=77,participants=16,high_count_gameplay_tested=False,status_filter='Native eliminated64' if STATUS else 'Legacy low16; status64 pending')
(ROOT/('native-roster64-contact-check.json' if ROSTER64 else 'native-contact-scan-contact-check.json' if CONTACT_SCAN else 'native-event-init-contact-check.json' if EVENT_INIT else 'native-cache-bounds-contact-check.json' if CACHE_BOUNDS else 'native-capacity-contact-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-contact-check.json' if RAY_PIPELINE else 'native-ray-producer-contact-check.json' if RAY_PRODUCER else 'native-ray-scratch-contact-check.json' if RAY_SCRATCH else 'native-events-contact-check.json' if EVENTS_RESERVE else 'native-cache-contact-check.json' if CACHE_RESERVE else 'native-byte-tables-contact-check.json' if BYTE_TABLES else 'native-actor-active-contact-check.json' if ACTIVE_MASK else 'native-actor-status-contact-check.json' if STATUS else 'native-actor-contact-mask-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
