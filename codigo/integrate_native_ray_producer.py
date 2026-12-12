"""One-shot UTF8 integration of an isolated producer compatibility pilot."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent

def edit(name,mutate):
    p=ROOT/name;old=p.read_text(encoding='utf-8-sig');new=mutate(old)
    assert new!=old,name
    tmp=p.with_suffix(p.suffix+'.producer-tmp');tmp.write_text(new,encoding='utf-8');tmp.replace(p)

def common(s):
    assert "RAY_SCRATCH='--ray-scratch' in sys.argv" in s
    s=s.replace("RAY_SCRATCH='--ray-scratch' in sys.argv","RAY_PRODUCER='--ray-producer' in sys.argv\nRAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER",1)
    s=re.sub(r"'native-ray-scratch([^']*)' if RAY_SCRATCH",lambda m:"'native-ray-producer"+m[1]+"' if RAY_PRODUCER else 'native-ray-scratch"+m[1]+"' if RAY_SCRATCH",s)
    s=s.replace("'ray_scratch' if RAY_SCRATCH","'ray_producer' if RAY_PRODUCER else 'ray_scratch' if RAY_SCRATCH")
    s=s.replace("'ray-scratch' if RAY_SCRATCH","'ray-producer' if RAY_PRODUCER else 'ray-scratch' if RAY_SCRATCH")
    for variable,path in (('BUILD','build'),('MOD',''),('elf','build/mod.elf')):
        line=f"if RAY_SCRATCH:{variable}="
        lines=s.splitlines(keepends=True)
        for n,t in enumerate(lines):
            if t.startswith(line):
                lines[n]=t+t.replace('if RAY_SCRATCH:','if RAY_PRODUCER:').replace('participant_vectors_ray_scratch','participant_vectors_ray_producer')
        s=''.join(lines)
    return s

names=['build_native_vectors.py','check_native_actor_pool.py','check_native_vectors.py',
       'check_native_relation_branches.py','check_native_scratch_reserve.py','check_native_effects.py',
       'check_native_render_mask.py','check_native_contact_mask.py','check_native_status_masks.py',
       'check_native_active_mask.py','check_native_byte_tables.py','check_native_cache.py',
       'check_native_events.py','audit_native_actor_imports.py','record_native_actor_pool_progress.py']
for name in names:edit(name,common)

def builder(s):
    s=s.replace('if RAY_SCRATCH:import native_raycast_scratch_support as ray_scratch',
                'if RAY_SCRATCH:import native_raycast_scratch_support as ray_scratch\nray_producer=None\nif RAY_PRODUCER:import native_ray_producer_support as ray_producer')
    marker='        if CACHE_RESERVE and pc==0x15017AF8:'
    assert marker in s
    s=s.replace(marker,'        if RAY_PRODUCER and pc in ray_producer.changes:\n            w=ray_producer.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if RAY_PRODUCER and pc in ray_producer.sites:\n            asm+=ray_producer.assembly(pc,save,restore);continue\n'+marker)
    s=s.replace("if EVENTS_RESERVE:c_source+='\\n'+events.c_state()","if EVENTS_RESERVE:c_source+='\\n'+events.c_state()\nif RAY_PRODUCER:c_source+='\\n'+ray_producer.c_state()")
    marker='env=dict(os.environ);env.update('
    s=s.replace(marker,'if RAY_PRODUCER:\n    (MOD/\'mod.toml\').write_text((MOD/\'mod.toml\').read_text().replace(\'version = "0.0.22"\',\'version = "0.0.23"\'))\n\n'+marker)
    marker='if STATUS_MASK:\n    from pin_native_validated_bridge import pin'
    s=s.replace(marker,"if RAY_PRODUCER:report.update(ray_producer_words={hex(p):hex(w) for p,w in ray_producer.changes.items()},ray_producer_capacity=77,ray_producer_frame_bytes=168,ray_producer_iteration_limit=25,ray_public_filter_bits=32,ray_producer_runtime_verified=False)\n"+marker)
    return s
edit('build_native_vectors.py',builder)

def ray_test(s):
    s=s.replace('import ast,re,struct,json,hashlib','import ast,re,struct,json,hashlib,sys')
    s=s.replace("raw=(BUILD/'mod_binary.bin').read_bytes()","RAY_PRODUCER='--ray-producer' in sys.argv\nif RAY_PRODUCER:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build'\nraw=(BUILD/'mod_binary.bin').read_bytes()")
    s=s.replace("(ROOT/'native-ray-scratch-ray-check.json')","(ROOT/('native-ray-producer-ray-check.json' if RAY_PRODUCER else 'native-ray-scratch-ray-check.json'))")
    return s
edit('check_native_ray_scratch.py',ray_test)
print('Producer pilot integrated; not built or installed.')
