"""Execute table literals, boundary accesses, clearing loops and switch routes."""
from pathlib import Path
import json,re,struct,ast,hashlib,sys
from mips_test_cpu import CPU
import native_byte_table_support as b
ROOT=Path(__file__).resolve().parent;BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_byte_tables/build'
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
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'byte_cpu','exec'),ns)
c=ns['RenderCPU'](raw);c.allowed=[(0x81000000,0x81400000),(0x806FFF00,0x80700100),(0x800E0A96,0x800E0A97)]
state=symbols['conker_native_byte_tables']
def canaries():assert [c.get(state+at,4) for at in (16,84,152,220,304 if CACHE_RESERVE else 288)]==[0x524F3634,0x54453634,0x4B493634,0x52453634,0x454E4436]
assert [c.get(state+i*4,4) for i in range(3)]==[0x42543634,2 if CACHE_RESERVE else 1,64]
assert bytes(c.get(symbols['conker_native_roster']+i,1) for i in range(64))==bytes([0]+[255]*15+[254]*48)
assert not any(c.get(symbols['conker_native_'+n]+i,1) for n in ('teams','kind','results') for i in range(64))
def registers():c.r=[0]+[0x12340000+i*64 for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
pair_count=access_count=0
for g in b.groups:
    hi,lo=int(g['lui_pc'],16),int(g['low_pc'],16);hc=symbols[f'conker_byte_literal_{hi:08X}'];lc=symbols[f'conker_byte_literal_{lo:08X}']
    assert symbols[f'conker_byte_literal_end_{hi:08X}']-hc==symbols[f'conker_byte_literal_end_{lo:08X}']-lc==4
    h,w=c.word(hc),c.word(lc);assert h&0xFFFF0000==b.word(hi)&0xFFFF0000 and w&0xFFFF0000==b.word(lo)&0xFFFF0000
    immediate=w&65535;immediate-=65536 if immediate&32768 else 0
    target=symbols['conker_native_'+g['table']]+g['offset']
    assert ((h&65535)<<16)+immediate==target
    registers();c.simple(h);assert c.r[h>>16&31]==(h&65535)<<16
    max_index=(76 if CACHE_RESERVE and g['table']=='results' else 63)-g['offset']
    for index in ((0,) if g.get('endpoint') else tuple(sorted({0,min(15,max_index),min(16,max_index),max_index}))):
        registers();rs=w>>21&31;rt=w>>16&31;op=w>>26;c.r[rs]=((h&65535)<<16)+index
        if op==40 and rt not in (0,rs):c.r[rt]=0xA5A500E7
        elif op==32:c.put(target+index,0xE7,1)
        before=c.r[:];c.simple(w)
        if op==9:assert c.r[rt]==target+index
        elif op==32:assert c.r[rt]==0xFFFFFFE7
        elif op==40:assert c.get(target+index,1)==before[rt]&255 and c.r==before,(g,index,rs,rt)
        else:raise AssertionError(op)
        access_count+=1;canaries()
    pair_count+=1
# The original side effects at the special clear case are retained; V1 changes only here.
registers();c.r[1]=0x800E0000;c.r[5]=0x5A;before=c.r[:]
c.run(symbols['conker_byte_special_endpoint'],symbols['conker_byte_special_endpoint_end'],max_steps=10)
assert c.get(0x800E0A96,1)==0x5A and c.r[1]==0x800E0000 and c.r[3]==symbols['conker_native_roster']+64
for i in range(32):
    if i not in (1,3):assert c.r[i]==before[i]
clears=0
for start,end,table,pointer,endreg,fillreg,start_index,stride in [
    (0x151DF148,0x151DF158,'roster',2,3,5,1,1),
    (0x151DF168,0x151DF180,'teams',2,3,0,0,4),
    (0x151E1174,0x151E1184,'roster',2,3,4,0,1),
    (0x151E1568,0x151E1580,'roster',16,2,17,4,4),
    (0x151E19AC,0x151E19BC,'roster',9,2,16,0,1)]:
    registers();pool=symbols['conker_native_'+table]
    for i in range(64):c.put(pool+i,0xA5,1)
    c.r[pointer]=pool+start_index;c.r[endreg]=pool+64
    if fillreg:c.r[fillreg]=0xFFFFFFFF
    c.run(symbols[f'conker_byte_clear_{start:08X}'],symbols[f'conker_byte_clear_{end:08X}'],max_steps=1000)
    expected=0 if fillreg==0 else 255
    assert all(c.get(pool+i,1)==(0xA5 if i<start_index else expected) for i in range(64))
    canaries();clears+=1
routes=0
for pc,row in b.tables.items():
    for t in row['unique_targets']:
        registers();c.r[row['register']]=int(t,16);before=c.r[:]
        c.run(symbols[f'conker_byte_dispatch_{pc:08X}'],symbols[f'conker_byte_target_{int(t,16):08X}'],max_steps=200)
        assert c.r==before;routes+=1
    registers();c.r[row['register']]=0xDEADBEEF
    try:c.run(symbols[f'conker_byte_dispatch_{pc:08X}'],0xFFFFFFFF,max_steps=200)
    except (RuntimeError,AssertionError) as e:assert 'instruction0000000d' in str(e),str(e)
    else:raise AssertionError('Invalid switch route accepted')
# Execute the integrated numeric menu with deliberately stale legacy arrays.
# Printing is the only mocked external call; counts and P1 positions come from
# the real compiled loop and the new participant tables.
numeric_cases=0
for humans,team_counts,assignments in ((1,(8,8),(0,)),(1,(51,13),(1,)),(4,(8,8),(0,1,1,0))):
    registers();c.r[16]=sum(team_counts);printed=[]
    c.put(0x800E0BB0,2,1);c.put(c.r[29]+0x5A,humans,2)
    for i,(count,x) in enumerate(zip(team_counts,(20,200))):
        c.put(c.r[29]+0x8C+i*2,x,2);c.put(c.r[29]+0xA0+i,count,1)
    for i,team in enumerate(assignments):
        c.put(symbols['conker_native_teams']+i,team,1);c.put(symbols['conker_native_roster']+i,i,1)
        c.put(0x800E0C00+i,1-team,1);c.put(0x8008FE44+i,9,1)
    for pc in (0x151E20C8,0x151E213C,0x151E2168):
        ins=c.word(symbols[f'.L{pc:08X}']);assert ins>>26==3
        target=((symbols[f'.L{pc:08X}']+4)&0xF0000000)|((ins&0x3FFFFFF)<<2)
        c.callbacks[target]=lambda machine:printed.append((machine.r[4],machine.r[5],machine.r[7],machine.get(machine.r[29]+16,4)))
    c.run(symbols['.L151E2090'],symbols['.L151E21C0'],max_steps=1000)
    expected=[(20,110,0x800AB880,team_counts[0]),(200,110,0x800AB880,team_counts[1])]
    expected += [(20 if team==0 else 200,130+i*16,0x800AB883,i+1) for i,team in enumerate(assignments)]
    expected += [(148,150,0x800AB887,sum(team_counts))]
    assert printed==expected,(printed,expected)
    canaries();numeric_cases+=1
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    literal_pairs=pair_count,literal_sites=len(b.relocations),executed_boundary_accesses=access_count,
    cleared_loops=clears,dispatch_routes=routes,canaries=True,retail_initial_roster_preserved=True,
    aliased_settings_addresses_preserved=True,numeric_menu_cases=numeric_cases,numeric_counts_and_p1_from_new_tables=True,result_records_reserved=77 if CACHE_RESERVE else 64,
    participants=16,capacity=64,runtime_tested=False)
(ROOT/('native-roster64-table-check.json' if ROSTER64 else 'native-contact-scan-table-check.json' if CONTACT_SCAN else 'native-event-init-table-check.json' if EVENT_INIT else 'native-cache-bounds-table-check.json' if CACHE_BOUNDS else 'native-capacity-table-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-table-check.json' if RAY_PIPELINE else 'native-ray-producer-table-check.json' if RAY_PRODUCER else 'native-ray-scratch-table-check.json' if RAY_SCRATCH else 'native-events-table-check.json' if EVENTS_RESERVE else 'native-cache-table-check.json' if CACHE_RESERVE else 'native-byte-tables-table-check.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
