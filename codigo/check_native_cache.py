"""Compiled cache addresses,64-row clearing and real asset-bit removal."""
from pathlib import Path
import json,re,struct,ast,hashlib,sys
from mips_test_cpu import CPU
import native_cache_support as cache
ROOT=Path(__file__).resolve().parent;BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache/build'
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
RAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER
EVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH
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
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'cache_cpu','exec'),ns)
c=ns['RenderCPU'](raw);c.allowed=[(0x81000000,0x81400000),(0x806FFF00,0x80700100)]
state=symbols['conker_native_query_cache_state'];pool=symbols['conker_native_query_cache']
assert pool==state+32 and c.get(state,4)==0x43434836 and c.get(state+8,4)==64 and c.get(state+16,4)==(64 if CACHE_BOUNDS else 16)
def canaries():assert c.get(state+24,4)==0x43434231 and c.get(pool+1536,4)==0x43434232
assert not any(c.get(pool+i,1) for i in range(1536));canaries()
def registers():c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
accesses=0
for g in cache.plan['groups']+[dict(high='0x150a28d0',low='0x150a28d4',offset=1536)]:
    hi,lo=int(g['high'],16),int(g['low'],16);hc=symbols[f'conker_cache_literal_{hi:08X}'];lc=symbols[f'conker_cache_literal_{lo:08X}']
    h,w=c.word(hc),c.word(lc);imm=w&65535;imm-=65536 if imm&32768 else 0
    assert symbols[f'conker_cache_literal_end_{hi:08X}']-hc==symbols[f'conker_cache_literal_end_{lo:08X}']-lc==4
    assert h&0xFFFF0000==cache.a.word(hi)&0xFFFF0000 and w&0xFFFF0000==cache.a.word(lo)&0xFFFF0000
    assert ((h&65535)<<16)+imm==pool+g['offset']
    for row in ((0,) if g['offset']==1536 else (0,15,16,63)):
        registers();rs=w>>21&31;rt=w>>16&31;c.r[rs]=((h&65535)<<16)+row*24
        addr=pool+g['offset']+row*24
        if w>>26==35:c.put(addr,0xB16B00B5,4)
        c.simple(w);assert c.r[rt]==(0xB16B00B5 if w>>26==35 else addr);accesses+=1;canaries()
for pc in (0x150A1608,0x150A2A00,0x150A2B20,0x150A2CF8):assert c.word(symbols[f'.L{pc:08X}'])==((cache.a.word(pc)&0xFFFF0000)|64 if CACHE_BOUNDS else cache.a.word(pc))
clears=[]
for asset in (0,31,32,63,64,127,128,191):
    for i in range(1536):c.put(pool+i,255,1)
    registers();c.r[4]=asset;c.r[5]=1;c.put(0x800D3094,0,4);before=c.r[:]
    c.run(symbols['func_150A2864'],0xFFFFFFFF,max_steps=10000)
    for row in range(64):
        for bank in range(3):
            wanted=(0xFFFFFFFFFFFFFFFF^(1<<(asset&63))) if bank==asset>>6 else 0xFFFFFFFFFFFFFFFF
            assert c.get(pool+row*24+bank*8,8)==wanted,(asset,row,bank)
    assert c.r[29]==before[29] and c.r[31]==before[31] and all(c.r[i]==before[i] for i in (16,17,18))
    canaries();clears.append(asset)
registers();calls=[]
ins=c.word(symbols['.L15017AF4']);assert ins>>26==3
target=((symbols['.L15017AF4']+4)&0xF0000000)|((ins&0x3FFFFFF)<<2)
def bzero(machine):
    addr,size=machine.r[4],machine.r[5];assert (addr,size)==(pool,1536)
    calls.append((addr,size))
    for i in range(size):machine.store(addr+i,0,1)
c.callbacks[target]=bzero
c.run(symbols['.L15017AEC'],symbols['.L15017AFC'],max_steps=20)
assert len(calls)==1 and not any(c.get(pool+i,1) for i in range(1536));canaries()
results=symbols['conker_native_results'];byte_state=symbols['conker_native_byte_tables']
assert c.get(byte_state+4,4)==2 and c.get(byte_state+304,4)==0x454E4436
victims=(0,15,16,22,24,25,63,64,76)
for index in victims:
    for i in range(77):c.put(results+i,0,1)
    registers();c.lo=index;c.r[14]=0x84
    c.run(symbols['.L151E60F0'],symbols['.L151E6100'],max_steps=20)
    assert all(c.get(results+i,1)==(132 if i==index else 0) for i in range(77))
    assert c.get(byte_state+304,4)==0x454E4436
registers();ins=c.word(symbols['.L151E2F04']);c.r[4]=(ins&65535)<<16;c.r[1]=0x800C0000
c.allowed.append((0x800BE618,0x800BE619));clear_calls=[]
ins=c.word(symbols['.L151E2F20']);target=((symbols['.L151E2F20']+4)&0xF0000000)|((ins&0x3FFFFFF)<<2)
def result_bzero(machine):
    addr,size=machine.r[4],machine.r[5];assert (addr,size)==(results,77)
    clear_calls.append(size)
    for i in range(size):machine.store(addr+i,0,1)
c.callbacks[target]=result_bzero
c.run(symbols['.L151E2F18'],symbols['.L151E2F28'],max_steps=20)
assert clear_calls==[77] and not any(c.get(results+i,1) for i in range(77))
assert c.get(byte_state+304,4)==0x454E4436
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    literal_pairs=8,literal_sites=16,boundary_address_cases=accesses,asset_bits=clears,asset_clear_rows=64,
    real_u64_helper_and_clear_loop_executed=True,kernel_bzero_only_mocked=True,full_init_bytes=1536,
    four_bounds16_retained=not CACHE_BOUNDS,cache_bound=64 if CACHE_BOUNDS else 16,result_victim_indices_executed=victims,result_clear_size=77,
    result_guard_preserved=True,canaries=True,participants=16,runtime_tested=False)
(ROOT/('native-roster64-cache-check.json' if ROSTER64 else 'native-contact-scan-cache-check.json' if CONTACT_SCAN else 'native-event-init-cache-check.json' if EVENT_INIT else 'native-cache-bounds-cache-check.json' if CACHE_BOUNDS else 'native-capacity-cache-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-cache-check.json' if RAY_PIPELINE else 'native-ray-producer-cache-check.json' if RAY_PRODUCER else 'native-ray-scratch-cache-check.json' if RAY_SCRATCH else 'native-events-cache-check.json' if EVENTS_RESERVE else 'native-cache-cache-check.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
