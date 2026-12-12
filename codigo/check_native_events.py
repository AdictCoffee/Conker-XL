"""Compiled event literals, real setters, initialization and local switch."""
from pathlib import Path
import json,re,struct,ast,hashlib,sys
from mips_test_cpu import CPU
import native_event_support as e
ROOT=Path(__file__).resolve().parent;BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_events/build'
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
RAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER
if RAY_SCRATCH:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_scratch/build'
if RAY_PRODUCER:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build'
if RAY_PIPELINE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'
if ACTOR_CAPACITY:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build'
if CACHE_BOUNDS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'
if EVENT_INIT:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build'
if CONTACT_SCAN:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
if ROSTER64:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(BUILD/'mod_binary.bin').read_bytes()
symbols={n:int(a,16) for a,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(BUILD/'mod.map').read_text(),re.M)}
tree=ast.parse((ROOT/'check_native_render_mask.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'event_cpu','exec'),ns)
class RetailCPU(ns['RenderCPU']):
    def word(self,pc):return e.a.word(pc)
c=ns['RenderCPU'](raw);c.hi=0x13572468;c.lo=0x24681357
state=symbols['conker_native_event_state'];pool=symbols['conker_native_event_block']
assert pool==state+32 and c.get(state,4)==0x45563634 and c.get(state+8,4)==64 and c.get(state+12,4)==28
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80700100),(0x800D2456,0x800D2458),(0x800D2132,0x800D2134)]
def canaries():assert c.get(state+24,4)==0x45565431 and c.get(pool+1868,4)==0x45565432
def registers(machine):
    machine.r=[0]+[0x12340000+i*64 for i in range(1,32)];machine.r[29]=0x80700000;machine.r[31]=0xFFFFFFFF
def block(machine,at):return bytes(machine.get(at+i,1) for i in range(1868))
accesses=0;pairs=0
for g in e.groups:
    hi,lo=int(g['high'],16),int(g['low'],16)
    if hi in e.helper_covered:continue
    hc=symbols[f'conker_event_literal_{hi:08X}'];lc=symbols[f'conker_event_literal_{lo:08X}']
    h,w=c.word(hc),c.word(lc);op=w>>26;rs=w>>21&31;rt=w>>16&31
    assert h&0xFFFF0000==e.a.word(hi)&0xFFFF0000 and w&0xFFFF0000==e.a.word(lo)&0xFFFF0000
    assert symbols[f'conker_event_literal_end_{hi:08X}']-hc==symbols[f'conker_event_literal_end_{lo:08X}']-lc==4
    delta=w&65535;delta-=65536 if delta&32768 else 0
    assert ((h&65535)<<16)+delta==pool+g['offset'];pairs+=1
    for row in ((0,) if g['offset']>=4+64*28 or g['offset']==0 and op==43 else (0,15,16,63)):
        registers(c);c.r[rs]=((h&65535)<<16)+row*28;addr=pool+g['offset']+row*28
        size=4 if op in (35,43) else 2 if op in (33,37,41) else 1
        if op in (32,33,35,36,37):c.put(addr,0x73,size)
        elif op in (40,41,43) and rt not in (0,rs):c.r[rt]=0x73
        before=c.r[:];c.simple(w)
        if op==9:assert c.r[rt]==addr
        elif op in (32,33,35,36,37):assert c.r[rt]==0x73
        elif op in (40,41,43):assert c.get(addr,size)==before[rt]&((1<<(8*size))-1)
        else:raise AssertionError(op)
        canaries();accesses+=1
assert pairs==33
for pc,w in e.word_changes.items():assert c.word(symbols[f'.L{pc:08X}'])==w
if not EVENT_INIT:assert c.word(symbols['.L15017440'])==0x24010010
for machine in (c,):
    for row,t in enumerate(e.tables[0x15085748]['entries']):machine.put(0x8009D970+row*4,int(t,16),4)
setter_cases=0
for index in (0,15,16,31,32,63):
    for kind in range(12):
        for flag in (0,1):
            old=RetailCPU(b'');old.hi=0x13572468;old.lo=0x24681357
            old.allowed=[(e.OLD,e.OLD+1868),(0x806FE000,0x80700100)]
            for row,t in enumerate(e.tables[0x15085748]['entries']):old.put(0x8009D970+row*4,int(t,16),4)
            for machine,at in ((c,pool),(old,e.OLD)):
                for i in range(1868):machine.put(at+i,0x0A,1)
                machine.put(0x8008FDBC,flag,2);machine.put(0x800BE616,0,1)
                registers(machine);machine.r[4:7]=[index,kind,7]
            c.run(symbols['func_15085710'],0xFFFFFFFF,max_steps=500)
            old.run(0x15085710,0xFFFFFFFF,max_steps=200)
            assert block(c,pool)==block(old,e.OLD),(index,kind,flag)
            assert c.r[29]==0x80700000 and c.r[31]==0xFFFFFFFF
            assert all(c.r[i]==old.r[i] for i in range(16,24))
            assert (c.hi,c.lo)==(0x13572468,0x24681357)
            canaries();setter_cases+=1
# Only kernel bzero and the exact three-instruction unexported parameter
# spill stub are supplied as callbacks. Event setters and activation run real.
init_cases=0;clear_sizes=[]
for selection in (0,1,0x55AA,0xFFFF):
    old=RetailCPU(b'');old.hi=0x13572468;old.lo=0x24681357
    old.allowed=[(e.OLD,e.OLD+524),(0x806FE000,0x80700100),(0x800D2456,0x800D2458),(0x800D2132,0x800D2134)]
    for row,t in enumerate(e.tables[0x15085748]['entries']):old.put(0x8009D970+row*4,int(t,16),4)
    for machine,at,size in ((c,pool,1868),(old,e.OLD,524)):
        for i in range(size):machine.put(at+i,0xAA,1)
        for i in range(16):machine.put(0x80087270+i,i+1,1)
        if machine is c:
            for i in range(16):machine.put(symbols['conker_native_kind']+i,i+1,1)
        for addr,v in ((0x80087260,90),(0x80087264,8),(0x8008726C,3),(0x800BE616,0),(0x8008FD8C,16)):machine.put(addr,v,1)
        machine.put(0x8008FDBC,0,2);registers(machine);machine.r[4:6]=[7,selection]
        def bzero(m,expected=at,count=size):
            assert (m.r[4],m.r[5])==(expected,count)
            for i in range(count):m.store(expected+i,0,1)
            clear_sizes.append(count)
        if machine is c:
            ins=c.word(symbols['.L15017354']);target=((symbols['.L15017354']+4)&0xF0000000)|((ins&0x3FFFFFF)<<2)
            assert [e.a.word(p) for p in (0x1501748C,0x15017490,0x15017494)]==[0xAFA40000,0x03E00008,0]
            ins=c.word(symbols['.L15017434']);stub=((symbols['.L15017434']+4)&0xF0000000)|((ins&0x3FFFFFF)<<2)
            # Unresolved NRM imports share a placeholder JAL destination in
            # mod_binary.bin. Distinguish the two calls by the compiled RA.
            def imported(m):
                if m.r[31]==symbols['.L15017354']+8:bzero(m)
                else:
                    assert m.r[31]==symbols['.L15017434']+8
                    m.store(m.r[29],m.r[4],4)
            machine.callbacks[target]=imported;machine.callbacks[stub]=imported
        else:machine.callbacks[0x100226F0]=bzero
        machine.calls=[];machine.reads=[]
        machine.run(symbols['func_15017300'] if machine is c else 0x15017300,0xFFFFFFFF,max_steps=10000)
    assert bytes(c.get(pool+i,1) for i in range(452))==bytes(old.get(e.OLD+i,1) for i in range(452)),(selection,[(i,c.get(pool+i,1),old.get(e.OLD+i,1)) for i in range(452) if c.get(pool+i,1)!=old.get(e.OLD+i,1)])
    assert bytes(c.get(pool+1796+i,1) for i in range(72))==bytes(old.get(e.OLD+452+i,1) for i in range(72))
    assert not any(c.get(pool+i,1) for i in range(452,1796))
    assert c.get(pool+1864,2)==selection
    assert c.get(symbols['conker_native_active_mask']+40,4)==selection
    assert c.r[29]==old.r[29]==0x80700000 and c.r[31]==old.r[31]==0xFFFFFFFF
    canaries();init_cases+=1
# Whole clear function must clear both the event block and activation words.
ins=c.word(symbols['.L150174A8']);target=((symbols['.L150174A8']+4)&0xF0000000)|((ins&0x3FFFFFF)<<2)
def clear(m):
    assert (m.r[4],m.r[5])==(pool,1868)
    for i in range(1868):m.store(pool+i,0,1)
c.callbacks[target]=clear;registers(c);c.run(symbols['func_15017498'],0xFFFFFFFF,max_steps=3000)
assert not any(block(c,pool)) and c.get(symbols['conker_native_active_mask']+40,8)==0;canaries()
routes=0
for t in e.tables[0x15085748]['unique_targets']:
    registers(c);c.r[8]=int(t,16);before=c.r[:]
    c.run(symbols['conker_event_dispatch_15085748'],symbols[f'conker_event_target_{int(t,16):08X}'],max_steps=200)
    assert c.r==before;routes+=1
registers(c);c.r[8]=0xDEADBEEF
try:c.run(symbols['conker_event_dispatch_15085748'],0xFFFFFFFF,max_steps=200)
except AssertionError as ex:assert 'Unsupported instruction0000000d' in str(ex)
else:raise AssertionError('Invalid event route accepted')
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    relocated_literal_pairs=pairs,relocated_literal_sites=66,helper_covered_sites=2,boundary_accesses=accesses,
    setter_cases=setter_cases,setter_indices=[0,15,16,31,32,63],event_types=list(range(12)),
    retail_memory_equivalence=True,initialization_cases=init_cases,initialization_count=16,block_bytes=1868,
    high_records_cleared=True,mask_offset=1864,clear_and_activation_checked=True,dispatch_routes=routes,
    kernel_bzero_and_exact_parameter_stub_callbacks=True,participants=16,high_count_gameplay_tested=False)
(ROOT/('native-roster64-event-check.json' if ROSTER64 else 'native-contact-scan-event-check.json' if CONTACT_SCAN else 'native-event-init-event-check.json' if EVENT_INIT else 'native-cache-bounds-event-check.json' if CACHE_BOUNDS else 'native-capacity-event-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-event-check.json' if RAY_PIPELINE else 'native-ray-producer-event-check.json' if RAY_PRODUCER else 'native-ray-scratch-event-check.json' if RAY_SCRATCH else 'native-events-event-check.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
