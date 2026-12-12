"""One-shot UTF8 integration of the typed projectile-filter pilot."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent
def edit(name,mutate):
    p=ROOT/name;old=p.read_text(encoding='utf-8-sig');new=mutate(old)
    assert new!=old,name
    tmp=p.with_suffix(p.suffix+'.pipeline-tmp');tmp.write_text(new,encoding='utf-8');tmp.replace(p)
def common(s):
    assert "RAY_PRODUCER='--ray-producer' in sys.argv" in s
    s=s.replace("RAY_PRODUCER='--ray-producer' in sys.argv","RAY_PIPELINE='--ray-pipeline' in sys.argv\nRAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE",1)
    s=re.sub(r"'native-ray-producer([^']*)' if RAY_PRODUCER",lambda m:"'native-ray-pipeline"+m[1]+"' if RAY_PIPELINE else 'native-ray-producer"+m[1]+"' if RAY_PRODUCER",s)
    s=s.replace("'ray_producer' if RAY_PRODUCER","'ray_pipeline' if RAY_PIPELINE else 'ray_producer' if RAY_PRODUCER")
    s=s.replace("'ray-producer' if RAY_PRODUCER","'ray-pipeline' if RAY_PIPELINE else 'ray-producer' if RAY_PRODUCER")
    for variable in ('BUILD','MOD','elf'):
        lines=s.splitlines(keepends=True)
        for n,t in enumerate(lines):
            if t.startswith(f'if RAY_PRODUCER:{variable}='):
                lines[n]=t+t.replace('if RAY_PRODUCER:','if RAY_PIPELINE:').replace('participant_vectors_ray_producer','participant_vectors_ray_pipeline')
        s=''.join(lines)
    return s
names=['build_native_vectors.py','check_native_actor_pool.py','check_native_vectors.py',
       'check_native_relation_branches.py','check_native_scratch_reserve.py','check_native_effects.py',
       'check_native_render_mask.py','check_native_contact_mask.py','check_native_status_masks.py',
       'check_native_active_mask.py','check_native_byte_tables.py','check_native_cache.py',
       'check_native_events.py','audit_native_actor_imports.py','record_native_actor_pool_progress.py',
       'check_native_ray_scratch.py']
for name in names:edit(name,common)
def builder(s):
    marker='if RAY_PRODUCER:import native_ray_producer_support as ray_producer'
    assert marker in s
    s=s.replace(marker,marker+'\nray_pipeline=None\nif RAY_PIPELINE:\n    import native_ray_pipeline_assembly as ray_pipeline\n    starts=tuple(dict.fromkeys((*starts,*sorted(ray_pipeline.owners))))')
    marker='        if RAY_PRODUCER and pc in ray_producer.sites:'
    s=s.replace(marker,'        if RAY_PIPELINE and pc in ray_pipeline.changes:\n            w=ray_pipeline.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if RAY_PIPELINE and pc in ray_pipeline.sites:\n            asm+=ray_pipeline.assembly(pc,save,restore,argument);continue\n'+marker)
    marker="if RAY_PRODUCER:c_source+='\\n'+ray_producer.c_state()"
    assert marker in s
    s=s.replace(marker,marker+"\nif RAY_PIPELINE:c_source+='\\n'+ray_pipeline.c_state()")
    marker='env=dict(os.environ);env.update('
    s=s.replace(marker,'if RAY_PIPELINE:\n    (MOD/\'mod.toml\').write_text((MOD/\'mod.toml\').read_text().replace(\'version = "0.0.23"\',\'version = "0.0.24"\'))\n\n'+marker)
    marker='if STATUS_MASK:\n    from pin_native_validated_bridge import pin'
    s=s.replace(marker,"if RAY_PIPELINE:report.update(ray_pipeline_words={hex(p):hex(w) for p,w in ray_pipeline.changes.items()},ray_pipeline_sites=[hex(p) for p in sorted(ray_pipeline.sites)],raycast_filter_bits=77,ray_public_filter_bits=77,ray_pipeline_descriptor_bytes=16,ray_pipeline_added_replacements=[functions[p]['name'] for p in sorted(ray_pipeline.owners)],ray_pipeline_runtime_verified=False)\n"+marker)
    return s
edit('build_native_vectors.py',builder)
def producer_test(s):
    s=s.replace('import ast,re,struct,json,hashlib','import ast,re,struct,json,hashlib,sys')
    marker="raw=(BUILD/'mod_binary.bin').read_bytes()"
    s=s.replace(marker,"RAY_PIPELINE='--ray-pipeline' in sys.argv\nif RAY_PIPELINE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'\n"+marker)
    s=s.replace("(ROOT/'native-ray-producer-producer-check.json')","(ROOT/('native-ray-pipeline-producer-check.json' if RAY_PIPELINE else 'native-ray-producer-producer-check.json'))")
    return s
edit('check_native_ray_producer.py',producer_test)
print('Typed filter pilot integrated; not built or installed.')
