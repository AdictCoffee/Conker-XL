"""Run the two compiled scratch routines using existing bounded fixture models.

Game callbacks and RNG are stubs. No gameplay or high-count validation.
"""
from pathlib import Path
import ast,struct,re,json,hashlib,sys
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
ROSTER64='--roster64' in sys.argv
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
RENDER='--render-mask' in sys.argv or CONTACT
PREFIX='native-roster64' if ROSTER64 else 'native-contact-scan' if CONTACT_SCAN else 'native-event-init' if EVENT_INIT else 'native-cache-bounds' if CACHE_BOUNDS else 'native-capacity' if ACTOR_CAPACITY else 'native-ray-pipeline' if RAY_PIPELINE else 'native-ray-producer' if RAY_PRODUCER else 'native-ray-scratch' if RAY_SCRATCH else 'native-events' if EVENTS_RESERVE else 'native-cache' if CACHE_RESERVE else 'native-byte-tables' if BYTE_TABLES else 'native-actor-active' if ACTIVE_MASK else 'native-actor-status' if STATUS else 'native-actor-contact' if CONTACT else 'native-actor-render' if RENDER else 'native-actor-effects' if '--effects-reserve' in sys.argv or RENDER else 'native-actor-scratch'
BUILD=ROOT/('cbfd-native-source/mods/participant_vectors_actor_contact/build' if CONTACT else 'cbfd-native-source/mods/participant_vectors_actor_render/build' if RENDER else 'cbfd-native-source/mods/participant_vectors_actor_effects/build' if '--effects-reserve' in sys.argv or RENDER else 'cbfd-native-source/mods/participant_vectors_actor_scratch/build')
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
def word(pc):return struct.unpack_from('>I',raw,pc-0x81000000)[0]
POOL=symbols['conker_native_actor_pool'];SP=0x80700000;RETURN=0xFEED0000
call_targets={}
for name,address in symbols.items():
    if not name.startswith('conker_scratch_ins_'):continue
    pc=int(name.rsplit('_',1)[1],16);old=actors.word(pc)
    if old>>26==3:call_targets[address]=((pc+4)&0xF0000000)|((old&0x3FFFFFF)<<2)
build=json.loads((ROOT/(PREFIX+'-build.json')).read_text())
for pc,w in build['scratch_words'].items():
    assert word(symbols['conker_scratch_ins_'+f'{int(pc,16):08X}'])==int(w,16)
# Only reviewed capacity instructions change; byte-field offsets remain intact.
loops=0
CAP=77 if ACTOR_CAPACITY else 25
for name,address in symbols.items():
    if name.startswith('conker_scratch_ins_'):
        pc=int(name.rsplit('_',1)[1],16);old=actors.word(pc)
        if old&65535==25:
            expected=int(build.get('capacity_words',{}).get(hex(pc),hex(old)),16)
            assert word(address)==expected,(hex(pc),'Unexpected iteration limit');loops+=1

def fixture_class(file,name,replacements={}):
    tree=ast.parse((ROOT/file).read_text())
    nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in (name,'signed')]
    class Constants(ast.NodeTransformer):
        def visit_Constant(self,node):
            if isinstance(node.value,int) and node.value in replacements:
                return ast.copy_location(ast.Constant(replacements[node.value]),node)
            return node
    module=ast.fix_missing_locations(Constants().visit(ast.Module(body=nodes,type_ignores=[])))
    namespace=dict(struct=struct,POOL=POOL,SP=SP,RETURN=RETURN,CAP=CAP,AUX=0x80428000,CURRENT=0x80440000)
    exec(compile(module,str(ROOT/file),'exec'),namespace)
    result=namespace[name];result.word=lambda self,pc:word(pc)
    return result

Machine=fixture_class('check_capacity_stack.py','Machine')
original_callback=Machine.callback
if RENDER:
    original_simple=Machine.simple
    def simple(self,w):
        rs=w>>21&31;rd=w>>11&31;fn=w&63
        if w>>26==0 and fn in (0x10,0x11,0x12,0x13):
            if fn==0x10:self.r[rd]=self.hi
            elif fn==0x11:self.hi=self.r[rs]
            elif fn==0x12:self.r[rd]=self.lo
            else:self.lo=self.r[rs]
        else:original_simple(self,w)
    Machine.simple=simple
    def store(self,at,value,size):
        assert SP-0xE0-96<=at and at+size<=SP or 0x800C3E00<=at<0x800C3F00,(hex(at),size)
        self.put(at,value,size);self.writes.append((at,size))
    Machine.store=store
def callback(self,dest):
    if RENDER and dest in (symbols['native_render_clear'],symbols['native_render_set'],symbols['native_render_word']):
        if dest==symbols['native_render_clear']:self.render_words=[0,0,0]
        elif dest==symbols['native_render_set']:
            index=self.r[4]
            if index<77:self.render_words[index>>5]|=1<<(index&31)
            self.r[2]=self.render_words[0]
        else:self.r[2]=self.render_words[self.r[4]>>5] if self.r[4]<77 else 0
        return
    pc=self.r[31]-8
    assert pc in call_targets,(hex(pc),hex(dest))
    original_callback(self,call_targets[pc])
Machine.callback=callback
updates=[]
for active,reverse in ((0,False),(16,False),(25,False),(CAP,False),(CAP,True)):
    m=Machine();m.hi=0x13579BDF;m.render_words=[0,0,0];saved={r:0x12340000+r for r in (16,17,18)}
    for r,v in saved.items():m.r[r]=v
    for i in range(active):
        m.put(POOL+i*812,1,4)
        m.put(POOL+i*812+0x65,i+2 if reverse and i<active-1 else 0 if reverse else i,1)
    steps=m.run(symbols['func_1502BEE4'])
    assert m.updates==(list(range(active-1,-1,-1)) if reverse else list(range(active)))
    assert m.finalizers==list(range(active))
    assert m.r[29]==SP and m.r[31]==RETURN
    assert all(m.r[r]==v for r,v in saved.items())
    assert all(SP-0xE0-(96 if RENDER else 0)<=at and at+size<=SP or 0x800C3E00<=at<0x800C3F00 for at,size in m.writes)
    updates.append(dict(active=active,reverse=reverse,instructions=steps))

rng_site=next(pc for pc,target in call_targets.items() if target==0x150ADA20)
rng_word=word(rng_site);rng_target=((rng_site+4)&0xF0000000)|((rng_word&0x3FFFFFF)<<2)
Selector=fixture_class('check_capacity_selector.py','Selector',
    {0x1507A2F8:symbols['func_1507A2F8'],0x150ADA20:rng_target})
cases=0
for matches in ([],[CAP-1],sorted(set([0,15,16,24,CAP-1])),list(range(CAP))):
    for random in (0,24,0xFFFFFFFF):
        m=Selector(random);current=0x80440000
        m.put(0x800D1890,7,1);m.put(0x800D154C,current,4)
        m.put(current+0x222,0xAB,1);m.put(current+0xA8,0xCD,1)
        for i in range(CAP):
            m.put(POOL+i*812,1,4);m.put(POOL+i*812+4,7 if i in matches else 8,1)
        m.run()
        assert m.r[29]==SP and m.r[31]==RETURN
        assert m.read(current+0x222,1)==(matches[random%len(matches)] if matches else 0xAB)
        assert m.read(current+0xA8,1)==(0xAB if matches else 0xCD)
        assert all(SP-0x70<=at and at+size<=SP or at in (current+0xA8,current+0x222) for at,size in m.writes)
        cases+=1
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    update_cases=updates,selector_cases=cases,changed_words=8,retained_loop25_literals=loops,
    stack_regions_disjoint=True,saved_registers_and_stack_preserved=True,
    allocated_buffer_capacity=77,iteration_limit=CAP,participants=16,high_count_tested=False,
    limitation='Compiled routines with stubbed game callbacks and RNG; no high-count gameplay.')
(ROOT/(PREFIX+'-routines-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
