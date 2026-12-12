"""Verify undefined guest calls against actual native FuncEntry tables."""
from pathlib import Path
import json,struct,tomllib,subprocess,hashlib,sys
ROOT=Path(__file__).resolve().parent
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
functions={f['name']:(s,f) for s in syms['section'] for f in s.get('functions',[])}
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0]
code=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    if struct.unpack_from('<I',raw,at+36)[0]&0x20000000:code.append((base+rva,base+rva+vs))
tables={'.init':(0x1F35470,0x1F373A0),'.game':(0x1F373A0,0x1F4CD20)}
elf=ROOT/'cbfd-native-source/mods/participant_vectors_actor_pool/build/mod.elf'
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
if scratch:elf=ROOT/'cbfd-native-source/mods/participant_vectors_actor_scratch/build/mod.elf'
if effects:elf=ROOT/'cbfd-native-source/mods/participant_vectors_actor_effects/build/mod.elf'
if render:elf=ROOT/'cbfd-native-source/mods/participant_vectors_actor_render/build/mod.elf'
if contact:elf=ROOT/'cbfd-native-source/mods/participant_vectors_actor_contact/build/mod.elf'
if status:elf=ROOT/'cbfd-native-source/mods/participant_vectors_actor_status/build/mod.elf'
if ACTIVE_MASK:elf=ROOT/'cbfd-native-source/mods/participant_vectors_actor_active/build/mod.elf'
if BYTE_TABLES:elf=ROOT/'cbfd-native-source/mods/participant_vectors_byte_tables/build/mod.elf'
if CACHE_RESERVE:elf=ROOT/'cbfd-native-source/mods/participant_vectors_cache/build/mod.elf'
if EVENTS_RESERVE:elf=ROOT/'cbfd-native-source/mods/participant_vectors_events/build/mod.elf'
if RAY_SCRATCH:elf=ROOT/'cbfd-native-source/mods/participant_vectors_ray_scratch/build/mod.elf'
if RAY_PRODUCER:elf=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build/mod.elf'
if RAY_PIPELINE:elf=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build/mod.elf'
if ACTOR_CAPACITY:elf=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build/mod.elf'
if CACHE_BOUNDS:elf=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build/mod.elf'
if EVENT_INIT:elf=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build/mod.elf'
if CONTACT_SCAN:elf=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build/mod.elf'
if ROSTER64:elf=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build/mod.elf'
nm=subprocess.check_output([str(ROOT/'native-tools/llvm-mingw-20261006-ucrt-x86_64/bin/llvm-nm.exe'),'-u',str(elf)],text=True)
found=[];missing=[]
for line in nm.splitlines():
    name=line.split()[-1];section,f=functions[name];delta=f['vram']-section['vram']
    start,end=tables[section['name']];matches=[]
    for at in range(start,end,16):
        ptr,offset,size=struct.unpack_from('<QII',raw,at)
        if offset==delta and size in (0,f['size']) and any(lo<=ptr<hi for lo,hi in code):matches.append(at)
    entry={'name':name,'guest_pc':hex(f['vram']),'section':section['name'],'offset':hex(delta),'entries':list(map(hex,matches))}
    duplicate_ok=name in ('random_u32','random_float') and len(matches)==2 and all(struct.unpack_from('<I',raw,at+12)[0]==f['size'] for at in matches)
    if duplicate_ok:
        entry['canonical_first_entry']=hex(min(matches))
        entry['duplicate_same_offset_and_size_native_alias']=True
        entry['selection_proof']='N64ModernRuntime/librecomp/src/overlays.cpp: get_func_entry_by_section_index_function_offset returns first match'
    (found if len(matches)==1 or duplicate_ok else missing).append(entry)
report={'status':'PASSED' if not missing else 'Missing or ambiguous native references',
    'mod_sha256':hashlib.sha256(elf.with_name('conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    'executable_sha256':hashlib.sha256(raw).hexdigest(),'resolved_imports':found,'missing':missing,
    'reimplemented_zero_rom_size_entries_accepted':True}
(ROOT/('native-roster64-imports-check.json' if ROSTER64 else 'native-contact-scan-imports-check.json' if CONTACT_SCAN else 'native-event-init-imports-check.json' if EVENT_INIT else 'native-cache-bounds-imports-check.json' if CACHE_BOUNDS else 'native-capacity-imports-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-imports-check.json' if RAY_PIPELINE else 'native-ray-producer-imports-check.json' if RAY_PRODUCER else 'native-ray-scratch-imports-check.json' if RAY_SCRATCH else 'native-events-imports-check.json' if EVENTS_RESERVE else 'native-cache-imports-check.json' if CACHE_RESERVE else 'native-byte-tables-imports-check.json' if BYTE_TABLES else 'native-actor-active-imports-check.json' if ACTIVE_MASK else 'native-actor-status-imports-check.json' if status else 'native-actor-contact-imports-check.json' if contact else 'native-actor-render-imports-check.json' if render else 'native-actor-effects-imports-check.json' if effects else 'native-actor-scratch-imports-check.json' if scratch else 'native-actor-imports-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'resolved_imports':len(found),'missing':missing},indent=2))
assert not missing
