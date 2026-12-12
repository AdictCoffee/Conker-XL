"""One-shot core capacity pilot integration. Does not enable64 participants."""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parent
def edit(name,mutate):
    p=ROOT/name;old=p.read_text(encoding='utf-8-sig');new=mutate(old);assert old!=new,name
    p.write_text(new,encoding='utf-8')
def common(s):
    assert "RAY_PIPELINE='--ray-pipeline' in sys.argv" in s
    s=s.replace("RAY_PIPELINE='--ray-pipeline' in sys.argv","ACTOR_CAPACITY='--actor-capacity' in sys.argv\nRAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY",1)
    s=re.sub(r"'native-ray-pipeline([^']*)' if RAY_PIPELINE",lambda m:"'native-capacity"+m[1]+"' if ACTOR_CAPACITY else 'native-ray-pipeline"+m[1]+"' if RAY_PIPELINE",s)
    for var in ('BUILD','MOD','elf'):
        rows=s.splitlines(keepends=True)
        for n,row in enumerate(rows):
            if row.startswith(f'if RAY_PIPELINE:{var}='):
                rows[n]=row+row.replace('if RAY_PIPELINE:','if ACTOR_CAPACITY:').replace('participant_vectors_ray_pipeline','participant_vectors_capacity')
        s=''.join(rows)
    return s
for name in ('build_native_vectors.py','check_native_actor_pool.py','check_native_vectors.py',
    'check_native_relation_branches.py','check_native_scratch_reserve.py','check_native_effects.py','check_native_render_mask.py',
    'check_native_contact_mask.py','check_native_status_masks.py','check_native_active_mask.py','check_native_byte_tables.py',
    'check_native_cache.py','check_native_events.py','audit_native_actor_imports.py','check_native_ray_scratch.py','check_native_ray_producer.py'):
    edit(name,common)
def builder(s):
    marker='float_sites={};skipped_float_initializer=[]'
    s=s.replace(marker,'capacity=None\nif ACTOR_CAPACITY:\n    import native_actor_capacity_support as capacity\n    capacity.configure(actors,effects)\n'+marker)
    marker='        if RAY_PRODUCER and pc in ray_producer.sites:'
    s=s.replace(marker,'        if ACTOR_CAPACITY and pc in capacity.changes:\n            w=capacity.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if ACTOR_CAPACITY and pc==0x151D5D14:\n            asm+=capacity.producer_and(pc,save,restore,argument);continue\n'+marker)
    s=s.replace("if ACTOR_POOL:c_source+='\\n'+actors.c_state()","if ACTOR_POOL:c_source+='\\n'+(capacity.actor_state(actors.c_state()) if ACTOR_CAPACITY else actors.c_state())")
    s=s.replace("if EFFECTS_RESERVE:c_source+='\\n'+effects.c_state()","if EFFECTS_RESERVE:c_source+='\\n'+(capacity.effect_state(effects.c_state()) if ACTOR_CAPACITY else effects.c_state())")
    marker='env=dict(os.environ);env.update('
    s=s.replace(marker,'if ACTOR_CAPACITY:\n    (MOD/\'mod.toml\').write_text((MOD/\'mod.toml\').read_text().replace(\'version = "0.0.24"\',\'version = "0.0.25"\'))\n\n'+marker)
    marker='if STATUS_MASK:\n    from pin_native_validated_bridge import pin'
    s=s.replace(marker,"if ACTOR_CAPACITY:report.update(actor_capacity=77,actor_sentinel=77,actor_terminal=78,capacity_words={hex(p):hex(w) for p,w in capacity.changes.items()},scratch_iteration_limit=77,effect_iteration_limit=77,raycast_iteration_limit=77,ray_producer_iteration_limit=77,capacity_runtime_verified=False,capacity_limitation='Reviewed core loops and44sentinel references; remaining numeric25 candidates need semantic review. Participants16.')\n"+marker)
    return s
edit('build_native_vectors.py',builder)
print('Core capacity variant integrated; not built or installed.')
