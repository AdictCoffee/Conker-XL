"""Execute compiled77-bit helpers and the three actual retail-site wrappers."""
from pathlib import Path
import json,re,struct,hashlib,sys
from mips_test_cpu import CPU
import native_render_mask_support as render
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
CONTACT='--contact-mask' in sys.argv or STATUS
BUILD=ROOT/('cbfd-native-source/mods/participant_vectors_actor_contact/build' if CONTACT else 'cbfd-native-source/mods/participant_vectors_actor_render/build')
if '--status-mask' in sys.argv:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_status/build'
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
class RenderCPU(CPU):
    def get(self,at,size):
        # Compiled mod constants are read-only unless a fixture writes an
        # overlay. This avoids cloning the entire instruction image when
        # comparing each wrapper with a retail RAM fixture.
        if 0x81000000<=at and at+size<=0x81000000+len(self.code):
            self.reads.append((at,size))
            return int.from_bytes(bytes(self.mem.get(at+n,self.code[at+n-0x81000000]) for n in range(size)),'big')
        return super().get(at,size)
    def word(self,pc):return struct.unpack_from('>I',self.code,pc-0x81000000)[0]
    def simple(self,w):
        rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63
        if w>>26==0 and fn in (0x10,0x11,0x12,0x13,6):
            if fn==0x10:self.r[rd]=self.hi
            elif fn==0x11:self.hi=self.r[rs]
            elif fn==0x12:self.r[rd]=self.lo
            elif fn==0x13:self.lo=self.r[rs]
            else:self.r[rd]=self.r[rt]>>(self.r[rs]&31)
        else:super().simple(w)
c=RenderCPU(raw);c.hi=0x01234567;c.lo=0x89ABCDEF
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80700000),(0x800C3E74,0x800C3E78)]
for i,v in enumerate(raw):c.put(0x81000000+i,v,1)
state=symbols['conker_native_render_mask'];mask=state+40;legacy=0x800C3E74
assert c.get(state,4)==0x52444D31 and c.get(state+8,4)==77
assert c.get(state+36,4)==0x52454E31 and c.get(state+52,4)==0x52454E32
def invoke(name,args=()):
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
    for i,a in enumerate(args):c.r[4+i]=a
    c.run(symbols[name],0xFFFFFFFF,max_steps=500)
    assert c.r[29]==0x80700000
    return c.r[2]
cases=0
for index in range(77):
    invoke('native_render_clear');low=invoke('native_render_set',(index,))
    for word in range(3):assert c.get(mask+word*4,4)==(1<<(index&31) if word==index>>5 else 0)
    assert low==(1<<index if index<32 else 0)
    assert invoke('native_render_word',(index,))==1<<(index&31);cases+=1
for index in (77,0xFFFFFFFF):
    invoke('native_render_clear');assert invoke('native_render_set',(index,))==0
    assert invoke('native_render_word',(index,))==0 and not any(c.get(mask+i*4,4) for i in range(3));cases+=1
wrapper_cases=0
for pc,(kind,count) in render.sites.items():
    for index in (0,15,24,31,32,63,64,76,77,0xFFFFFFFF):
        old=[0x55AA00FF,0xAA550F0F,0x1505]
        for i,v in enumerate(old):c.put(mask+i*4,v,4)
        c.put(legacy,old[0],4)
        c.r=[0]+[0x12340000+i for i in range(1,32)]
        c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF;c.r[3]=legacy
        if kind=='set':c.r[15]=(index+32)&0xFFFFFFFF
        if kind=='query':c.r[24]=index
        before=c.r[:];expected=before[:];hi,lo=c.hi,c.lo
        c.run(symbols[f'conker_render_site_{pc:08X}'],symbols[f'conker_render_end_{pc:08X}'],max_steps=1000)
        if kind=='clear':
            expected[7]=0;old=[0,0,0]
        elif kind=='set':
            expected[14]=old[0];expected[24]=1;expected[25]=1<<(index&31)
            if index<77:old[index>>5]|=1<<(index&31)
            expected[10]=old[0]
        else:
            selected=old[index>>5] if index<77 else 0
            expected[15]=selected;expected[14]=1<<(index&31);expected[25]=selected&expected[14]
        assert c.r==expected,(kind,index,[(i,c.r[i],expected[i]) for i in range(32) if c.r[i]!=expected[i]])
        assert (c.hi,c.lo)==(hi,lo)
        assert [c.get(mask+i*4,4) for i in range(3)]==old
        assert c.get(legacy,4)==old[0]
        assert c.get(state+36,4)==0x52454E31 and c.get(state+52,4)==0x52454E32
        wrapper_cases+=1
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    single_bit_cases=cases,actual_wrapper_cases=wrapper_cases,capacity=77,
    boundaries_checked=[31,32,63,64,76,77],original_temporaries_and_hi_lo_preserved=True,
    low32_mirror_and_canaries_checked=True,participants=16,high_count_gameplay_tested=False)
(ROOT/('native-roster64-render-check.json' if ROSTER64 else 'native-contact-scan-render-check.json' if CONTACT_SCAN else 'native-event-init-render-check.json' if EVENT_INIT else 'native-cache-bounds-render-check.json' if CACHE_BOUNDS else 'native-capacity-render-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-render-check.json' if RAY_PIPELINE else 'native-ray-producer-render-check.json' if RAY_PRODUCER else 'native-ray-scratch-render-check.json' if RAY_SCRATCH else 'native-events-render-check.json' if EVENTS_RESERVE else 'native-cache-render-check.json' if CACHE_RESERVE else 'native-byte-tables-render-check.json' if BYTE_TABLES else 'native-actor-active-render-check.json' if ACTIVE_MASK else 'native-actor-status-render-check.json' if STATUS else 'native-actor-contact-render-check.json' if CONTACT else 'native-actor-render-mask-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
