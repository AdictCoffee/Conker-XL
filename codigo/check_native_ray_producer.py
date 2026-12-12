"""Execute original and compiled producer, nested callbacks and mask bounds."""
from pathlib import Path
import ast,json,re,struct,hashlib,sys
from mips_test_cpu import CPU
import native_actor_pool_support as a
import native_ray_producer_support as p
ROOT=Path(__file__).resolve().parent
BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build'
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
if RAY_PIPELINE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'
if ACTOR_CAPACITY:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build'
if CACHE_BOUNDS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'
if EVENT_INIT:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build'
if CONTACT_SCAN:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
if ROSTER64:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(BUILD/'mod_binary.bin').read_bytes()
symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(BUILD/'mod.map').read_text(),re.M)}
tree=ast.parse((ROOT/'check_native_render_mask.py').read_text())
node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'producer_cpu', 'exec'),ns)
SP=0x80700000;RET=0xFFFFFFFF;MASK=0x80500004;STATE=symbols['conker_native_ray_producer'];POOL=symbols['conker_native_actor_pool']
def fb(v):return int.from_bytes(struct.pack('>f',float(v)),'big')
def fv(v):return struct.unpack('>f',v.to_bytes(4,'big'))[0]
def signed(v):return v-0x100000000 if v&0x80000000 else v
class ProducerCPU(ns['RenderCPU']):
    def __init__(self,retail=False):
        super().__init__(raw);self.f=[fb(100+n) for n in range(32)];self.hi=1;self.lo=2;self.retail=retail
        self.allowed=[(0x80000000,0x81400000)]
    def word(self,pc):return a.word(pc) if self.retail else super().word(pc)
    def simple(self,w):
        op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63;imm=w&65535;imm-=65536 if imm&32768 else 0
        if op in (49,57):
            at=(self.r[rs]+imm)&0xFFFFFFFF
            if op==49:self.f[rt]=self.get(at,4)
            else:self.store(at,self.f[rt],4)
        elif op==17 and rs==4:self.f[rd]=self.r[rt]
        elif op==17 and rs==0:self.r[rt]=self.f[rd]
        elif op==17 and rs==20 and fn==32:self.f[w>>6&31]=fb(signed(self.f[rd]))
        elif op==17 and rs==16 and fn==0:self.f[w>>6&31]=fb(fv(self.f[rd])+fv(self.f[rt]))
        elif op==0 and fn==0x2A:self.r[rd]=int(signed(self.r[rs])<signed(self.r[rt]))
        else:super().simple(w)

def invoke(c,name,args):
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=SP;c.r[31]=RET
    for i,v in enumerate(args):c.r[4+i]=v
    c.run(symbols[name],RET,max_steps=3000)
    assert c.r[29]==SP
    return c.r[2]

c=ProducerCPU();boundary_cases=0
for index in list(range(77))+[77,78,0xFFFFFFFF]:
    c.put(MASK-4,0xABCDEF12,4);c.put(MASK+12,0x98765432,4)
    invoke(c,'native_ray_producer_init',[MASK]);value=invoke(c,'native_ray_producer_clear',[MASK,index])
    want=[0xFFFFFFFF,0xFFFFFFFF,0x1FFF]
    if index<77:want[index>>5]&=~(1<<(index&31))
    assert [c.get(MASK+n*4,4) for n in range(3)]==want and value==want[0]
    assert c.get(MASK-4,4)==0xABCDEF12 and c.get(MASK+12,4)==0x98765432
    boundary_cases+=1
before=c.get(STATE+28,4);invoke(c,'native_ray_producer_publish',[MASK,0]);assert c.get(STATE+28,4)==before+1

for pc,new in p.changes.items():assert ProducerCPU().word(symbols[f'.L{pc:08X}'])==new
assert ProducerCPU().word(symbols['.L151D5D20'])==(0x2981004D if ACTOR_CAPACITY else 0x29810019)

def whole(retail,hits,condition,source,nested=False,count=25):
    m=ProducerCPU(retail);pool=0x800CC2D0 if retail else POOL;frame=0x98 if retail else 0xA8
    m.r=[0]+[0x13570000+i for i in range(1,32)];m.r[29]=SP;m.r[31]=RET
    m.r[4:8]=[0x80400000,0x80400020,pool+source*812 if source is not None else 0,condition&0xFFFFFFFF]
    m.put(SP+0x10,0,4)
    for i in range(count):
        at=pool+i*812;m.put(at,1,4);m.put(at+0xF8,0x40,4)
        m.put(at+0xD2,10,2);m.put(at+0xD4,20,2);m.put(at+0xD6,3,2)
        for j in range(3):m.put(at+0x14+j*4,fb(i+j),4)
    # Valid but ineligible actors must remain excluded in both accumulators.
    m.put(pool+3*812+5,3,1);m.put(pool+7*812+0xF8,0,4)
    calls=[];predicates=[]
    def geometry(cpu):
        index=(cpu.r[6]-(SP-frame+0x80+(0 if retail else 16))) # geometry a2 is local center, not actor
        actor_index=cpu.r[17];calls.append(actor_index)
        # A nested mask generation can publish globally without changing the
        # outer caller-owned local mask that has already been partially cleared.
        if nested and not retail:
            regs=cpu.r[:];hi,lo=cpu.hi,cpu.lo
            local=0x80510000
            invoke(cpu,'native_ray_producer_init',[local]);invoke(cpu,'native_ray_producer_clear',[local,63]);invoke(cpu,'native_ray_producer_publish',[local,0xFFFFFFFF])
            cpu.r=regs;cpu.hi=hi;cpu.lo=lo
        for r in list(range(1,16))+[24,25]:cpu.r[r]=0xDEAC0000+r
        cpu.r[2]=int(actor_index in hits)
    def predicate(cpu):
        i=(cpu.r[4]-pool)//812;predicates.append(i);cpu.r[2]=int(i%2==0)
    m.put(0x80086C90,0x80610000,4);m.callbacks[0x80610000]=predicate
    if retail:m.callbacks[0x151452C4]=geometry
    else:
        at=symbols['.L151D5CFC'];w=m.word(at);target=((at+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
        m.callbacks[target]=geometry
    regs=m.r[:];floats=m.f[:]
    steps=m.run(0x151D5B6C if retail else symbols['func_151D5B6C'],RET,max_steps=30000)
    assert m.r[29]==SP and m.r[31]==RET and m.r[16:24]==regs[16:24] and m.r[30]==regs[30]
    assert m.f[20:32]==floats[20:32]
    if not retail:
        assert m.get(STATE+28,4)==0 and m.get(STATE+32,4)==0
        expected=(1<<77)-1
        for i in calls:
            if i in hits:expected&=~(1<<i)
        assert [m.get(STATE+40+i*4,4) for i in range(3)]==[expected&0xFFFFFFFF,expected>>32&0xFFFFFFFF,expected>>64]
        assert m.get(STATE+36,4)==0x52595041 and m.get(STATE+52,4)==0x52595042
        assert all(not(SP-frame+0x34<=at<SP-frame+0x38) for at,size in m.writes)
    return dict(low=m.r[2],geometry=calls,predicates=predicates,steps=steps)

whole_cases=[]
for hits in (set(),set(range(25)),{0,1,15,24},{2,4,6,8,10,12,14,16,18,20,22,24}):
    for condition in (-1,0):
        for source in (None,24):
            original=whole(True,hits,condition,source);compiled=whole(False,hits,condition,source,True)
            for key in ('low','geometry','predicates'):assert original[key]==compiled[key],(key,original,compiled)
            expected=0xFFFFFFFF
            for i in original['geometry']:
                if i in hits:expected&=~(1<<i)
            assert compiled['low']==expected
            whole_cases.append(dict(hits=sorted(hits),condition=condition,source=source,low=hex(expected),visited=compiled['geometry'],instructions=compiled['steps']))
high_cases=[]
if ACTOR_CAPACITY:
    for hits in ({31,32,63,64,76},set(range(77)),{32,64},set()):
        for condition in (-1,0):
            for source in (None,76):
                compiled=whole(False,hits,condition,source,True,count=77)
                expected=0xFFFFFFFF
                for i in compiled['geometry']:
                    if i<32 and i in hits:expected&=~(1<<i)
                assert compiled['low']==expected
                high_cases.append(dict(hits=sorted(hits),condition=condition,source=source,low=hex(expected),visited=compiled['geometry']))
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    boundary_cases=boundary_cases,whole_original_comparisons=whole_cases,frame_changes=len(p.changes),frame_bytes=168,
    independent_retail_accumulator=True,nested_publication_does_not_overwrite_local_mask=True,
    invalid_indices_no_alias=True,mismatch_detector_exercised=True,canaries_and_saved_registers=True,high_actor_cases=high_cases,
    limitations='Real compiled producer25 loop and helpers77; geometry and predicate callbacks are explicit mocks; scalar public API remains32; no64 gameplay')
(ROOT/('native-roster64-producer-check.json' if ROSTER64 else 'native-contact-scan-producer-check.json' if CONTACT_SCAN else 'native-event-init-producer-check.json' if EVENT_INIT else 'native-cache-bounds-producer-check.json' if CACHE_BOUNDS else 'native-capacity-producer-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-producer-check.json' if RAY_PIPELINE else 'native-ray-producer-producer-check.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='whole_original_comparisons'},indent=2))
