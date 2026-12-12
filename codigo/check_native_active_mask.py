"""Compiled activation helpers, retail wrapper equivalence and local dispatch."""
from pathlib import Path
import json,re,struct,hashlib,ast,sys
from mips_test_cpu import CPU
import native_active_mask_support as active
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
BUILD=ROOT/('cbfd-native-source/mods/participant_vectors_byte_tables/build' if BYTE_TABLES else 'cbfd-native-source/mods/participant_vectors_actor_active/build')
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
symbols={n:int(a,16) for a,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(BUILD/'mod.map').read_text(),re.M)}
tree=ast.parse((ROOT/'check_native_render_mask.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'active_cpu','exec'),ns)
class ActiveCPU(ns['RenderCPU']):pass
class RetailCPU(ActiveCPU):
    def word(self,pc):return active.actors.word(pc)
c=ActiveCPU(raw);c.hi=0x13572468;c.lo=0x24681357
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80700400)]
state=symbols['conker_native_active_mask'];words=state+40;legacy=0x800D2340
def canaries():assert c.get(state+36,4)==0x41435441 and c.get(state+48,4)==0x41435442
def registers():
    c.r=[0]+[0x80500000+i*64 for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
def value():return c.get(words,4)|(c.get(words+4,4)<<32)
def seed(bits):c.put(words,bits&0xFFFFFFFF,4);c.put(words+4,bits>>32,4);c.put(legacy,bits&65535,2)
def invoke(name,args=()):
    registers()
    for i,v in enumerate(args):c.r[4+i]=v
    c.run(symbols[name],0xFFFFFFFF,max_steps=4000);canaries();return c.r[2]
initializations=0;queries=0
for count in (0,1,16,17,24,31,32,63,64,65,255):
    for selection in (0,0xFFFF,0xA5A55A5A):
        seed(0xFFFFFFFFFFFFFFFF);c.put(0x8008FD8C,count,1)
        before_legacy=c.get(legacy,2);invoke('native_active_initialize',(selection,))
        expected=selection&65535
        for index in range(16,min(count,64)):expected|=1<<index
        assert value()==expected and c.get(legacy,2)==before_legacy
        for index in list(range(64))+[64,77,0xFFFFFFFF]:
            want=1<<(index&31) if index<64 and expected&(1<<index) else 0
            assert invoke('native_active_query',(index,))==want
            queries+=1
        initializations+=1
invoke('native_active_clear');assert value()==0
def setup(pc,index,bits):
    seed(bits);registers();c.hi=0x13572468;c.lo=0x24681357
    kind,count,q=active.sites[pc]
    if kind=='init':c.r[5]=bits&65535;c.put(0x8008FD8C,index,1)
    elif kind=='query':
        c.r[q['index_register']]=index
        if q['resume'] is None:pass
        elif count==2:
            shift=active.actors.word(pc);out=shift>>11&31;last=active.actors.word(pc+4)
            maskreg=last>>21&31 if last>>21&31!=out else last>>16&31
            c.r[maskreg]=bits&65535;c.r[shift>>16&31]=1
        else:
            first=active.actors.word(pc);rs=first>>21&31;delta=first&65535;delta-=65536 if delta&32768 else 0
            c.put((c.r[rs]+delta)&0xFFFFFFFF,bits&65535,2)
            if EVENTS_RESERVE:
                compiled=c.word(symbols[f'conker_active_site_{pc:08X}'])
                assert compiled&0xFFFF0000==first&0xFFFF0000
                new_delta=compiled&65535;new_delta-=65536 if new_delta&32768 else 0
                c.put((c.r[rs]+new_delta)&0xFFFFFFFF,bits&65535,2)
    return kind,count,q
low_cases=0;high_cases=0
for pc,(kind,count,q) in active.sites.items():
    if kind!='query':continue
    for index in range(16):
        for bits in (0,0xFFFF,0x55AA):
            setup(pc,index,bits)
            old=RetailCPU(b'');old.mem=c.mem.copy();old.r=c.r[:];old.hi=c.hi;old.lo=c.lo;old.allowed=c.allowed[:]
            old.run(pc,pc+count*4,max_steps=20)
            beforehi,beforelo=c.hi,c.lo
            c.run(symbols[f'conker_active_site_{pc:08X}'],symbols[f'conker_active_end_{pc:08X}'],max_steps=3000)
            assert c.r==old.r,(hex(pc),index,[(r,c.r[r],old.r[r]) for r in range(32) if c.r[r]!=old.r[r]])
            assert (c.hi,c.lo)==(beforehi,beforelo)
            if q['resume'] is None:
                c.run(symbols[f'conker_active_end_{pc:08X}'],0xFFFFFFFF,max_steps=2)
                old.run(pc+count*4,0xFFFFFFFF,max_steps=2);assert c.r==old.r
            canaries();low_cases+=1
    for index in (16,24,31,32,63,64,77,0xFFFFFFFF):
        bits=0xA5A55A5A55AA00FF;setup(pc,index,bits);before=c.r[:];hi,lo=c.hi,c.lo
        c.run(symbols[f'conker_active_site_{pc:08X}'],symbols[f'conker_active_end_{pc:08X}'],max_steps=3000)
        if q['resume'] is None:c.run(symbols[f'conker_active_end_{pc:08X}'],0xFFFFFFFF,max_steps=2)
        want=1<<(index&31) if index<64 and bits&(1<<index) else 0
        assert c.r[q['result_register']]==want,(q['name'],index,hex(c.r[q['result_register']]),hex(want))
        assert (c.hi,c.lo)==(hi,lo) and c.r[29]==before[29] and c.r[31]==before[31]
        canaries();high_cases+=1
reset_cases=0
for count in (0,16,32,64,255):
    setup(0x15017300,count,0x55AA);before=c.r[:];hi,lo=c.hi,c.lo
    c.run(symbols['conker_active_site_15017300'],symbols['conker_active_end_15017300'],max_steps=4000)
    expected=0x55AA
    for i in range(16,min(count,64)):expected|=1<<i
    assert value()==expected and c.r==before and (c.hi,c.lo)==(hi,lo)
    setup(0x150174B0,0,0xFFFFFFFFFFFFFFFF);before=c.r[:];hi,lo=c.hi,c.lo
    c.run(symbols['conker_active_site_150174B0'],symbols['conker_active_end_150174B0'],max_steps=4000)
    assert value()==0 and c.r==before and (c.hi,c.lo)==(hi,lo);reset_cases+=2
routes=0
for pc,r in active.tables.items():
    for t in r['unique_targets']:
        registers();c.r[r['register']]=int(t,16);before=c.r[:]
        c.run(symbols[f'conker_active_dispatch_{pc:08X}'],symbols[f'conker_active_target_{int(t,16):08X}'],max_steps=200)
        assert c.r==before;routes+=1
    registers();c.r[r['register']]=0xDEADBEEF
    try:c.run(symbols[f'conker_active_dispatch_{pc:08X}'],0xFFFFFFFF,max_steps=200)
    except AssertionError as e:assert 'Unsupported instruction0000000d' in str(e)
    else:raise AssertionError('Invalid active dispatch route accepted')
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),initialization_cases=initializations,query_cases=queries,retail_low16_wrapper_cases=low_cases,high_and_invalid_wrapper_cases=high_cases,reset_wrapper_cases=reset_cases,dispatch_routes=routes,active_bits=64,event_iteration_limit=16,participants=16,high_count_gameplay_tested=False,limitations=['Event arrays and constructor remain16','Aggregate APIs and projectile filters still pending'])
(ROOT/('native-roster64-mask-check.json' if ROSTER64 else 'native-contact-scan-mask-check.json' if CONTACT_SCAN else 'native-event-init-mask-check.json' if EVENT_INIT else 'native-cache-bounds-mask-check.json' if CACHE_BOUNDS else 'native-capacity-mask-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-mask-check.json' if RAY_PIPELINE else 'native-ray-producer-mask-check.json' if RAY_PRODUCER else 'native-ray-scratch-mask-check.json' if RAY_SCRATCH else 'native-events-mask-check.json' if EVENTS_RESERVE else 'native-cache-mask-check.json' if CACHE_RESERVE else 'native-byte-tables-mask-check.json' if BYTE_TABLES else 'native-actor-active-mask-check.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
