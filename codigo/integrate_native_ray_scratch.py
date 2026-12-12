"""Add the raycast layout variant; write source atomically in UTF8."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent
def edit(name,changes):
    p=ROOT/name;s=p.read_text(encoding='utf-8')
    for old,new in changes:assert old in s,(name,old);s=s.replace(old,new)
    tmp=p.with_suffix('.edit.tmp');tmp.write_text(s,encoding='utf-8');tmp.replace(p)
edit('build_native_vectors.py',[
 ("EVENTS_RESERVE='--events-reserve' in sys.argv","RAY_SCRATCH='--ray-scratch' in sys.argv\nEVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH"),
 ("if EVENTS_RESERVE:MOD=SOURCE/'mods/participant_vectors_events'","if EVENTS_RESERVE:MOD=SOURCE/'mods/participant_vectors_events'\nif RAY_SCRATCH:MOD=SOURCE/'mods/participant_vectors_ray_scratch'"),
 ('float_sites={};skipped_float_initializer=[]',"ray_scratch=None\nif RAY_SCRATCH:import native_raycast_scratch_support as ray_scratch\nfloat_sites={};skipped_float_initializer=[]"),
 ('        if CACHE_RESERVE and pc==0x15017AF8:',"        if RAY_SCRATCH and pc in ray_scratch.changes:\n            assert pc not in actors.relocations\n            w=ray_scratch.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if CACHE_RESERVE and pc==0x15017AF8:"),
 ('env=dict(os.environ);',"if RAY_SCRATCH:\n    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = \"0.0.21\"','version = \"0.0.22\"'))\n\nenv=dict(os.environ);"),
 ("(ROOT/('native-events-build.json' if EVENTS_RESERVE", "if RAY_SCRATCH:report.update(ray_scratch_words={hex(p):hex(w) for p,w in ray_scratch.changes.items()},raycast_parent_capacity=77,raycast_frame_bytes=360,raycast_iteration_limit=25,raycast_filter_bits=32,raycast_runtime_verified=False)\nif STATUS_MASK:\n    from pin_native_validated_bridge import pin\n    report,_bridge_selection=pin(report)\n(ROOT/('native-ray-scratch-build.json' if RAY_SCRATCH else 'native-events-build.json' if EVENTS_RESERVE")])
for name in ['check_native_actor_pool.py','check_native_vectors.py','check_native_relation_branches.py',
    'check_native_scratch_reserve.py','check_native_effects.py','check_native_render_mask.py',
    'check_native_contact_mask.py','check_native_status_masks.py','check_native_active_mask.py',
    'check_native_byte_tables.py','audit_native_actor_imports.py','check_native_cache.py']:
    p=ROOT/name;s=p.read_text(encoding='utf-8')
    s=s.replace("EVENTS_RESERVE='--events-reserve' in sys.argv","RAY_SCRATCH='--ray-scratch' in sys.argv\nEVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH")
    for line in s.splitlines():
        if line.startswith('if EVENTS_RESERVE:') and ('BUILD=' in line or 'elf=' in line):
            s=s.replace(line,line+'\n'+line.replace('if EVENTS_RESERVE:','if RAY_SCRATCH:').replace('participant_vectors_events','participant_vectors_ray_scratch'))
    s=re.sub(r"'native-events([^']*)' if EVENTS_RESERVE",lambda m:"'native-ray-scratch"+m[1]+"' if RAY_SCRATCH else 'native-events"+m[1]+"' if EVENTS_RESERVE",s)
    if name=='check_native_relation_branches.py':s=s.replace("variant='events'", "variant='ray_scratch' if RAY_SCRATCH else 'events'")
    tmp=p.with_suffix('.edit.tmp');tmp.write_text(s,encoding='utf-8');tmp.replace(p)
edit('check_native_events.py',[
 ('import json,re,struct,ast,hashlib','import json,re,struct,ast,hashlib,sys'),
 ("raw=(BUILD/'mod_binary.bin').read_bytes()", "RAY_SCRATCH='--ray-scratch' in sys.argv\nif RAY_SCRATCH:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_scratch/build'\nraw=(BUILD/'mod_binary.bin').read_bytes()"),
 ("(ROOT/'native-events-event-check.json')","(ROOT/('native-ray-scratch-event-check.json' if RAY_SCRATCH else 'native-events-event-check.json'))")])
