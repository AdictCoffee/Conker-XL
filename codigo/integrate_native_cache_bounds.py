"""One-shot cache-bound variant integration; participant count stays16."""
from pathlib import Path
import re
R=Path(__file__).resolve().parent
names=('build_native_vectors.py','check_native_actor_pool.py','check_native_vectors.py','check_native_relation_branches.py','check_native_scratch_reserve.py','check_native_effects.py','check_native_render_mask.py','check_native_contact_mask.py','check_native_status_masks.py','check_native_active_mask.py','check_native_byte_tables.py','check_native_cache.py','check_native_events.py','audit_native_actor_imports.py','check_native_ray_scratch.py','check_native_ray_producer.py','check_native_ray_pipeline.py','record_native_actor_pool_progress.py')
for n in names:
    p=R/n;s=p.read_text(encoding='utf-8-sig');old=s
    assert "ACTOR_CAPACITY='--actor-capacity' in sys.argv" in s,n
    s=s.replace("ACTOR_CAPACITY='--actor-capacity' in sys.argv","CACHE_BOUNDS='--cache-bounds' in sys.argv\nACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS",1)
    s=re.sub(r"'native-capacity([^']*)' if ACTOR_CAPACITY",lambda m:"'native-cache-bounds"+m[1]+"' if CACHE_BOUNDS else 'native-capacity"+m[1]+"' if ACTOR_CAPACITY",s)
    for variable in ('BUILD','MOD','elf'):
        rows=s.splitlines(keepends=True)
        for i,row in enumerate(rows):
            if row.startswith(f'if ACTOR_CAPACITY:{variable}='):
                rows[i]=row+row.replace('if ACTOR_CAPACITY:','if CACHE_BOUNDS:').replace('participant_vectors_capacity','participant_vectors_cache_bounds')
        s=''.join(rows)
    if n=='check_native_relation_branches.py':s=s.replace("variant='capacity' if ACTOR_CAPACITY","variant='cache_bounds' if CACHE_BOUNDS else 'capacity' if ACTOR_CAPACITY")
    if n=='build_native_vectors.py':
        s=s.replace('capacity=None','bounds=None\nif CACHE_BOUNDS:import native_cache_bounds_support as bounds\ncapacity=None',1)
        s=s.replace('        if ACTOR_CAPACITY and pc in capacity.changes:', '        if CACHE_BOUNDS and pc in bounds.changes:\n            w=bounds.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if ACTOR_CAPACITY and pc in capacity.changes:',1)
        s=s.replace("if CACHE_RESERVE:c_source+='\\n'+cache.c_state()","if CACHE_RESERVE:c_source+='\\n'+(bounds.c_state(cache.c_state()) if CACHE_BOUNDS else cache.c_state())")
        s=s.replace('env=dict(os.environ);env.update(','''if CACHE_BOUNDS:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.25"','version = "0.0.26"'))
env=dict(os.environ);env.update(''',1)
        s=s.replace('if STATUS_MASK:\n    from pin_native_validated_bridge import pin',"if CACHE_BOUNDS:report.update(cache_bounds=64,cache_bound_words={hex(p):hex(w) for p,w in bounds.changes.items()},cache_bounds_runtime_verified=False)\nif STATUS_MASK:\n    from pin_native_validated_bridge import pin",1)
    if n=='check_native_cache.py':
        s=s.replace('c.get(state+16,4)==16','c.get(state+16,4)==(64 if CACHE_BOUNDS else 16)')
        s=s.replace("==cache.a.word(pc)","==((cache.a.word(pc)&0xFFFF0000)|64 if CACHE_BOUNDS else cache.a.word(pc))")
        s=s.replace('four_bounds16_retained=True','four_bounds16_retained=not CACHE_BOUNDS,cache_bound=64 if CACHE_BOUNDS else 16')
    if n=='record_native_actor_pool_progress.py':
        s=s.replace("if ACTOR_CAPACITY:VARIANT='capacity'","if ACTOR_CAPACITY:VARIANT='capacity'\nif CACHE_BOUNDS:VARIANT='cache-bounds'")
        s=s.replace("if ACTOR_CAPACITY:proofs['capacity_core_check']=read(PREFIX+'-core-check.json')","if ACTOR_CAPACITY:proofs['capacity_core_check']=read(PREFIX+'-core-check.json')\nif CACHE_BOUNDS:proofs['cache_bound_check']=read(PREFIX+'-bounds-check.json')")
        s=s.replace("snapshots=[]","""    if CACHE_BOUNDS:
        assert b['native_query_cache']['limit']==64
        for pc,w in build['cache_bound_words'].items():
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(pc,'cache bound not loaded')
snapshots=[]""",1)
        s=s.replace("labels['capacity']='core actor capacity77'","labels['capacity']='core actor capacity77'\nlabels['cache-bounds']='participant cache bounds64'")
        s=s.replace("previous_path=ROOT/","if CACHE_BOUNDS:report.update(cache_bound=64,cache_bounds_code_loaded=True)\nprevious_path=ROOT/",1)
        s=s.replace("progress_key='capacity_runtime'","progress_key='cache_bounds_runtime' if CACHE_BOUNDS else 'capacity_runtime'")
        s=s.replace("note+='<!-- native-latest-pilot-end -->","if CACHE_BOUNDS:note+='Cache bounds64:4limites de filas ampliados; consultas ACT6 de64bits ya integradas;1536bytes/64filas de24bytes. Pruebas de busqueda en indices16/31/32/63 y fallos sin coincidencia. Participantes16; inicializacion eventos16 y agregados de scripts pendientes.\\n\\n'\nnote+='<!-- native-latest-pilot-end -->",1)
    assert s!=old,n;p.write_text(s,encoding='utf-8')
p=R/'check_native_actor_capacity.py';s=p.read_text();s=s.replace('import re,json,struct,hashlib','import re,json,struct,hashlib,sys');s=s.replace("B=ROOT/", "CACHE_BOUNDS='--cache-bounds' in sys.argv\nPREFIX='native-cache-bounds' if CACHE_BOUNDS else 'native-capacity'\nB=ROOT/",1);s=s.replace("'cbfd-native-source/mods/participant_vectors_capacity/build'","('cbfd-native-source/mods/participant_vectors_cache_bounds/build' if CACHE_BOUNDS else 'cbfd-native-source/mods/participant_vectors_capacity/build')");s=s.replace("ROOT/'native-capacity-build.json'","ROOT/(PREFIX+'-build.json')");s=s.replace("ROOT/'native-capacity-core-check.json'","ROOT/(PREFIX+'-core-check.json')");p.write_text(s)
p=R/'record_native_progress.py';s=p.read_text();s=s.replace("capacity=ROOT/'native-capacity-build.json'","""bounds=ROOT/'native-cache-bounds-build.json'
if bounds.exists() and json.loads(bounds.read_text())['sha256']==installed:
    if '--cache-bounds' not in sys.argv:sys.argv.append('--cache-bounds')
    import record_native_actor_pool_progress
    raise SystemExit(0)
capacity=ROOT/'native-capacity-build.json'""",1);p.write_text(s)
print('Cache bounds variant integrated; not installed.')
