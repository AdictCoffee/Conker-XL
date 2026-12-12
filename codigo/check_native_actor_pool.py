"""Check every compiled actor address pair and local dispatch route."""
from pathlib import Path
import json,re,struct,hashlib,sys
import native_actor_pool_support as actors
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent
BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_pool/build'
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
status='--status-mask' in sys.argv or ACTIVE_MASK
contact='--contact-mask' in sys.argv or status
render='--render-mask' in sys.argv or contact
effects='--effects-reserve' in sys.argv or render
scratch='--scratch-reserve' in sys.argv or effects
if scratch:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_scratch/build'
if effects:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_effects/build'
if render:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_render/build'
if contact:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_contact/build'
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
raw=(BUILD/'mod_binary.bin').read_bytes();mapping=(BUILD/'mod.map').read_text()
symbols={name:int(address,16) for address,name in re.findall(
    r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',mapping,re.M)}
def symbol(name):
    assert name in symbols,name
    return symbols[name]
def word(at):return struct.unpack_from('>I',raw,at-0x81000000)[0]
def signed(n):return n-65536 if n&32768 else n
pool=symbol('conker_native_actor_pool');state=symbol('conker_native_actor_state')
assert pool==state+32 and pool%16==0
assert [word(state+i*4) for i in range(4)]==[0x41503235,1,77 if ACTOR_CAPACITY else 25,78]
assert word(state+28)==0x41435431 and word(pool+63336)==0x41435432
assert not any(raw[pool-0x81000000:pool-0x81000000+63336])
pair_cases=0
for group in actors.plan['groups']:
    hi=int(group['lui_pc'],16);target=group['targets'][0];low=int(target['pc'],16)
    hc=word(symbol(f'conker_actor_literal_{hi:08X}'));lc=word(symbol(f'conker_actor_literal_{low:08X}'))
    assert symbol(f'conker_actor_literal_end_{hi:08X}')-symbol(f'conker_actor_literal_{hi:08X}')==4
    assert symbol(f'conker_actor_literal_end_{low:08X}')-symbol(f'conker_actor_literal_{low:08X}')==4
    assert hc&0xFFFF0000==actors.word(hi)&0xFFFF0000
    assert lc&0xFFFF0000==actors.word(low)&0xFFFF0000
    index=77 if ACTOR_CAPACITY and target['original_index']==25 else target['original_index']
    expected=pool+index*812+int(target['field'],16)
    assert ((hc&65535)<<16)+signed(lc&65535)==expected,(hex(hi),hex(low))
    pair_cases+=1
hi=word(symbol('conker_actor_literal_151BEE48'));low=word(symbol('conker_actor_literal_151BEE4C'))
assert ((hi&65535)<<16)+signed(low&65535)==pool+(78 if ACTOR_CAPACITY else 26)*812
for hi_pc,lo_pc,field,*_ in actors.onebased_cases:
    hc=word(symbol(f'conker_actor_literal_{hi_pc:08X}'));lc=word(symbol(f'conker_actor_literal_{lo_pc:08X}'))
    assert hc&0xFFFF0000==actors.word(hi_pc)&0xFFFF0000
    assert lc&0xFFFF0000==actors.word(lo_pc)&0xFFFF0000
    assert ((hc&65535)<<16)+signed(lc&65535)==pool-812+field
class ActorCPU(CPU):
    def word(self,pc):return word(pc)
    def simple(self,w):
        if w>>26==0 and w&63==6:
            self.r[w>>11&31]=self.r[w>>16&31]>>(self.r[w>>21&31]&31)
        else:super().simple(w)
c=ActorCPU(raw);c.allowed=[(0x806FFF00,0x80700100)]
routes=0;invalid=0
for pc,r in actors.tables.items():
    for target in r['unique_targets']:
        original=int(target,16)
        c.r=[0]+[0x12340000+i for i in range(1,32)]
        c.r[29]=0x80700000;c.r[r['register']]=original
        before=c.r[:];c.run(symbol(f'conker_actor_dispatch_{pc:08X}'),symbol(f'conker_actor_target_{original:08X}'),max_steps=2000)
        assert c.r==before,(hex(pc),target,'GPR or SP changed')
        routes+=1
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[r['register']]=0xDEADC0DE
    try:c.run(symbol(f'conker_actor_dispatch_{pc:08X}'),0xFFFFFFFF,max_steps=2000)
    except AssertionError as error:assert str(error)=='Unsupported instruction0000000d',str(error)
    else:raise AssertionError('Unknown jump target silently accepted')
    invalid+=1
# Keep the two original stack-return tail instructions and JALR ABI. They
# are not missing switch cases: upstream treats them as indirect calls.
for pc in actors.retail_indirect_tail:
    assert actors.word(pc)>>26==0 and actors.word(pc)&63==8
math_cases=0
for name in ('conker_actor_u64_left','conker_actor_u64_right'):
    for value in (0,1,0x80000000,0x8000000000000000,0x0123456789ABCDEF,0xFEDCBA9876543210,0xFFFFFFFFFFFFFFFF):
        for shift in range(64):
            c.r=[0]+[0x12340000+i for i in range(1,32)]
            c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
            c.r[4]=value>>32;c.r[5]=value&0xFFFFFFFF;c.r[6]=0;c.r[7]=shift
            before=c.r[:];c.run(symbol(name),0xFFFFFFFF,max_steps=100)
            want=(value<<shift)&0xFFFFFFFFFFFFFFFF if name.endswith('left') else value>>shift
            before[2]=want>>32;before[3]=want&0xFFFFFFFF
            assert c.r==before,(name,hex(value),shift)
            math_cases+=1
for name in ('conker_actor_pi_access_noop','conker_actor_pi_release_noop'):
    c.r=[0]+[0x12340000+i for i in range(1,32)]
    c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF;before=c.r[:]
    c.run(symbol(name),0xFFFFFFFF,max_steps=10)
    assert c.r==before,name
report={'result':'PASSED','tested_mod_sha256':hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    'literal_pairs':pair_cases+len(actors.onebased_cases),'original_literal_pairs':pair_cases,
    'one_based_literal_pairs':len(actors.onebased_cases),'literal_sites':len(actors.relocations),'single_instruction_pairs_preserved':True,
    'retail_sentinel25_and_terminal26_preserved':not ACTOR_CAPACITY,'reserved_actor_records':78,'usable_actor_records':77 if ACTOR_CAPACITY else 25,
    'sentinel':77 if ACTOR_CAPACITY else 25,'terminal':78 if ACTOR_CAPACITY else 26,
    'local_jump_dispatches':len(actors.tables),'unique_local_routes_executed':routes,'invalid_routes_trap':invalid,
    'dispatch_preserves_gprs_and_sp':True,'pool_canaries_and_zero_storage_checked':True,
    'u64_shift_fixture_cases':math_cases,'u64_helpers_preserve_other_gprs_and_sp':True,
    'pi_access_noops_preserve_gprs':True,
    'live_participants':16,'high_count_gameplay_tested':False,
    'limitation':'Relocation and dispatch fixtures; original function bodies, tail continuations and gameplay still require runtime validation.'}
(ROOT/('native-roster64-code-check.json' if ROSTER64 else 'native-contact-scan-code-check.json' if CONTACT_SCAN else 'native-event-init-code-check.json' if EVENT_INIT else 'native-cache-bounds-code-check.json' if CACHE_BOUNDS else 'native-capacity-code-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-code-check.json' if RAY_PIPELINE else 'native-ray-producer-code-check.json' if RAY_PRODUCER else 'native-ray-scratch-code-check.json' if RAY_SCRATCH else 'native-events-code-check.json' if EVENTS_RESERVE else 'native-cache-code-check.json' if CACHE_RESERVE else 'native-byte-tables-code-check.json' if BYTE_TABLES else 'native-actor-active-code-check.json' if ACTIVE_MASK else 'native-actor-status-code-check.json' if status else 'native-actor-contact-code-check.json' if contact else 'native-actor-render-code-check.json' if render else 'native-actor-effects-code-check.json' if effects else 'native-actor-scratch-code-check.json' if scratch else 'native-actor-pool-code-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
