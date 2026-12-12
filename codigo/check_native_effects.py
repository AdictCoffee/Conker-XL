"""Check compiled effect literals, storage bounds and the real clearing loop."""
from pathlib import Path
import json,struct,re,ast,hashlib,sys
import native_effects_support as effects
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
BUILD=ROOT/('cbfd-native-source/mods/participant_vectors_actor_contact/build' if CONTACT else 'cbfd-native-source/mods/participant_vectors_actor_render/build' if RENDER else 'cbfd-native-source/mods/participant_vectors_actor_effects/build')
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
pool=symbols['conker_native_effect_pool'];state=symbols['conker_native_effects']
assert pool==state+32 and pool%16==0
CAP=77 if ACTOR_CAPACITY else 25
assert [word(state+i*4) for i in range(4)]==[0x45464631,1,77,CAP]
assert word(state+24)==0x45465831 and word(pool+77*16)==0x45465832
assert not any(raw[pool-0x81000000:pool-0x81000000+77*16])
for group in effects.plan['groups']+[dict(lui_pc='0x15004e20',low_pc='0x15004e24',byte_offset=CAP*16)]:
    values=[]
    for pc in (int(group['lui_pc'],16),int(group['low_pc'],16)):
        at=symbols[f'conker_effect_literal_{pc:08X}']
        assert symbols[f'conker_effect_literal_end_{pc:08X}']-at==4
        assert word(at)&0xFFFF0000==effects.actors.word(pc)&0xFFFF0000
        values.append(word(at)&65535)
    assert (values[0]<<16)+(values[1]-65536 if values[1]&32768 else values[1])==pool+group['byte_offset']
# Reuse only the existing bounded instruction model, without its ROM tests.
tree=ast.parse((ROOT/'check_capacity_stack.py').read_text())
nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ('signed','Machine')]
ns=dict(struct=struct,SP=0x80700000,RETURN=0xFEED0000,AUX=pool,CAP=CAP,POOL=0)
exec(compile(ast.Module(body=nodes,type_ignores=[]),'effect_fixture','exec'),ns)
Machine=ns['Machine'];Machine.word=lambda self,pc:word(pc)
m=Machine()
for i in range(77*16):m.put(pool+i,0xA5,1)
m.put(pool-1,0x3C,1);m.put(pool+77*16,0xC3,1)
steps=m.run(symbols['func_15004E00'])
for i in range(77):
    for field in range(16):
        expected=0 if i<CAP and (field<12 or field==15) else 0xA5
        assert m.read(pool+i*16+field,1)==expected,(i,field)
assert len(m.writes)==CAP*4 and m.read(pool-1,1)==0x3C and m.read(pool+77*16,1)==0xC3
assert m.r[29]==ns['SP'] and m.r[31]==ns['RETURN']
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    literal_pairs=23,literal_sites=46,single_instruction_pairs=True,allocated_records=77,cleared_records=CAP,
    clear_instructions=steps,clear_field_padding_and_extra_records_preserved=True,canaries=True,
    participants=16,high_count_tested=False,limitation='Compiled effect clear loop and literal fixtures; runtime still required.')
(ROOT/('native-roster64-literals-check.json' if ROSTER64 else 'native-contact-scan-literals-check.json' if CONTACT_SCAN else 'native-event-init-literals-check.json' if EVENT_INIT else 'native-cache-bounds-literals-check.json' if CACHE_BOUNDS else 'native-capacity-literals-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-literals-check.json' if RAY_PIPELINE else 'native-ray-producer-literals-check.json' if RAY_PRODUCER else 'native-ray-scratch-literals-check.json' if RAY_SCRATCH else 'native-events-literals-check.json' if EVENTS_RESERVE else 'native-cache-literals-check.json' if CACHE_RESERVE else 'native-byte-tables-literals-check.json' if BYTE_TABLES else 'native-actor-active-literals-check.json' if ACTIVE_MASK else 'native-actor-status-literals-check.json' if STATUS else 'native-actor-contact-literals-check.json' if CONTACT else 'native-actor-render-literals-check.json' if RENDER else 'native-actor-effects-literals-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
