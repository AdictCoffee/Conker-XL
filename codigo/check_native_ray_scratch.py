"""Execute the compiled raycast frame/parent/selection loops at25 actors."""
from pathlib import Path
import ast,re,struct,json,hashlib,sys
from mips_test_cpu import CPU
import native_actor_pool_support as a
import native_raycast_scratch_support as layout
ROOT=Path(__file__).resolve().parent;BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_scratch/build'
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
if RAY_PRODUCER:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build'
if RAY_PIPELINE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'
if ACTOR_CAPACITY:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build'
if CACHE_BOUNDS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'
if EVENT_INIT:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build'
if CONTACT_SCAN:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
if ROSTER64:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(BUILD/'mod_binary.bin').read_bytes()
symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(BUILD/'mod.map').read_text(),re.M)}
tree=ast.parse((ROOT/'check_raycast_capacity.py').read_text())
nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ('fb','fv','RayCPU','clobber','base','run')]
BASE=symbols['conker_native_actor_pool'];SP=0x80700000;FRAME=0x168;RET=0xFFFFFFFF;RESULT=0x80600000
CAP=77 if ACTOR_CAPACITY else 25
ns=dict(CPU=CPU,struct=struct,code=raw,BASE=BASE,SP=SP,FRAME=FRAME,RET=RET,RESULT=RESULT)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'ray_fixture','exec'),ns)
class CompiledRayCPU(ns['RayCPU']):
    def word(self,pc):return struct.unpack_from('>I',self.code,pc-0x81000000)[0]
    def __init__(self):super().__init__();self.hi=0;self.lo=0
    def get(self,at,size):
        if 0x81000000<=at and at+size<=0x81000000+len(self.code) and not any(at+i in self.mem for i in range(size)):
            return int.from_bytes(self.code[at-0x81000000:at-0x81000000+size],'big')
        return super().get(at,size)
    def simple(self,w):
        if w>>26==0 and w&63==0x2A:
            x=self.r[w>>21&31];y=self.r[w>>16&31]
            self.r[w>>11&31]=int((x-0x100000000 if x&0x80000000 else x)<(y-0x100000000 if y&0x80000000 else y));self.r[0]=0
        elif w>>26==0 and w&63 in (16,17,18,19):
            fn=w&63;reg=w>>11&31;rs=w>>21&31
            if fn==16:self.r[reg]=self.hi
            elif fn==18:self.r[reg]=self.lo
            elif fn==17:self.hi=self.r[rs]
            else:self.lo=self.r[rs]
        else:super().simple(w)
ns['RayCPU']=CompiledRayCPU
for pc,new in layout.changes.items():assert CompiledRayCPU().word(symbols[f'.L{pc:08X}'])==new
for r in layout.plan['six_scan_and_clear_limits_retained25']:
    assert CompiledRayCPU().word(symbols[f'.L{int(r["pc"],16):08X}'])==(int(r['old'],16)&0xFFFF0000)|CAP
def prepare(count,alternate=False,mask=0):
    original_mask=mask
    if RAY_PIPELINE and mask not in (0,0xFFFFFFFF):mask=0x80500000
    c,seen=ns['base'](count,alternate,mask)
    if RAY_PIPELINE:
        c.allowed += [(SP-FRAME-0x80,SP-FRAME),(symbols['conker_native_ray_filter'],symbols['conker_native_ray_filter']+40)]
        if mask==0x80500000:
            for i,v in enumerate((0x50503737,original_mask,0,0)):c.put(mask+4*i,v,4)
    old_callbacks=c.callbacks.copy();c.callbacks.clear();routes={};targets=set()
    for pc in range(0x15081690,0x15081C20,4):
        w=a.word(pc)
        if w>>26!=3:continue
        original=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
        assert original in old_callbacks,(hex(pc),hex(original))
        at=symbols[f'.L{pc:08X}'];new=c.word(at);target=((at+4)&0xF0000000)|((new&0x3FFFFFF)<<2)
        routes[at+8]=original;targets.add(target)
    def imported(m):
        original=routes[m.r[31]]
        if original==0x100226F0:
            ptr,size=m.r[4:6];assert ptr==SP-FRAME+0xD0 and size==CAP
            for i in range(size):m.store(ptr+i,0,1)
            ns['clobber'](m)
        else:old_callbacks[original](m)
    for target in targets:c.callbacks[target]=imported
    return c,seen,old_callbacks,routes
def run(c,seen):
    regs=c.r[:];floats=c.f[:];steps=c.run(symbols['func_15081690'],RET,max_steps=20000)
    assert c.r[29]==SP and c.r[31]==RET and c.r[16:24]==regs[16:24] and c.r[30]==regs[30]
    assert c.f[20:24]==floats[20:24]
    assert bytes(c.mem.get(at,0) for at in range(SP-FRAME+0x11D,SP-FRAME+0x130))==b'\xA5'*19
    assert all(not (SP-FRAME+0x11D<=at<SP-FRAME+0x130) for at,size in c.writes)
    return steps
cases=[]
for count in sorted({0,1,16,25,CAP}):
    for alternate in (False,True):
        for mask in (0,1,0x80000000,0xFFFFFFFF):
            c,seen,_,_=prepare(count,alternate,mask);steps=run(c,seen)
            eligible=[] if mask==0xFFFFFFFF else [i for i in range(count) if not mask&(1<<i)]
            assert [i for i,_ in seen]==eligible and all(s==alternate for _,s in seen)
            assert c.get(RESULT,4)==(BASE+eligible[-1]*812 if eligible else 0)
            assert bytes(c.mem.get(SP-FRAME+0xD0+i,0) for i in range(CAP))==bytes([i+1 if i<count else 0 for i in range(CAP)])
            cases.append(dict(count=count,alternate=alternate,mask=hex(mask),visited=len(seen),instructions=steps))
# Source actor self exclusion and fallback remain retail at25.
c,seen,_,_=prepare(25);c.r[4]=BASE+24*812;c.put(BASE+24*812+0x124,0,1);run(c,seen)
assert [i for i,_ in seen]==list(range(24))
c,seen,callbacks,routes=prepare(25);callbacks[0x1508114C]=lambda m:m.r.__setitem__(2,0xFFFFFFFF)
run(c,seen);assert [i for i,_ in seen]==list(range(25)) and all(s for _,s in seen)
# The enlarged upper parent space is reserved but not accessed by25 loops.
c,seen,_,_=prepare(25)
for i in range(25,77):c.put(SP-FRAME+0xD0+i,0x5B,1)
run(c,seen);assert all(c.get(SP-FRAME+0xD0+i,1)==(0 if ACTOR_CAPACITY else 0x5B) for i in range(25,77))
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    layout_changes=55,frame_bytes=360,parent_capacity=77,iteration_limit=CAP,filter_bits=77 if RAY_PIPELINE else 32,
    cases=cases,self_exclusion=True,fallback_path=True,upper_reserved_parent_bytes_untouched=True,
    gap_canary=True,stack_and_saved_registers_preserved=True,
    limitations='Real compiled frame and loops; kernel clear and environment/body geometry callbacks; no64-player or77-actor gameplay proof')
(ROOT/('native-roster64-ray-check.json' if ROSTER64 else 'native-contact-scan-ray-check.json' if CONTACT_SCAN else 'native-event-init-ray-check.json' if EVENT_INIT else 'native-cache-bounds-ray-check.json' if CACHE_BOUNDS else 'native-capacity-ray-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-ray-check.json' if RAY_PIPELINE else 'native-ray-producer-ray-check.json' if RAY_PRODUCER else 'native-ray-scratch-ray-check.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
