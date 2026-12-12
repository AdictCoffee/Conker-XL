"""One-shot event initialization variant; real participants remain16."""
from pathlib import Path
import re
R=Path(__file__).resolve().parent
names=('build_native_vectors.py','check_native_actor_pool.py','check_native_vectors.py','check_native_relation_branches.py','check_native_scratch_reserve.py','check_native_effects.py','check_native_render_mask.py','check_native_contact_mask.py','check_native_status_masks.py','check_native_active_mask.py','check_native_byte_tables.py','check_native_cache.py','check_native_events.py','audit_native_actor_imports.py','check_native_ray_scratch.py','check_native_ray_producer.py','check_native_ray_pipeline.py','record_native_actor_pool_progress.py')
for n in names:
    p=R/n;s=p.read_text(encoding='utf-8-sig');old=s
    assert "CACHE_BOUNDS='--cache-bounds' in sys.argv" in s,n
    s=s.replace("CACHE_BOUNDS='--cache-bounds' in sys.argv","EVENT_INIT='--event-init' in sys.argv\nCACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT",1)
    s=re.sub(r"'native-cache-bounds([^']*)' if CACHE_BOUNDS",lambda m:"'native-event-init"+m[1]+"' if EVENT_INIT else 'native-cache-bounds"+m[1]+"' if CACHE_BOUNDS",s)
    for variable in ('BUILD','MOD','elf'):
        rows=s.splitlines(keepends=True)
        for i,row in enumerate(rows):
            if row.startswith(f'if CACHE_BOUNDS:{variable}='):
                rows[i]=row+row.replace('if CACHE_BOUNDS:','if EVENT_INIT:').replace('participant_vectors_cache_bounds','participant_vectors_event_init')
        s=''.join(rows)
    if n=='check_native_relation_branches.py':s=s.replace("variant='cache_bounds' if CACHE_BOUNDS","variant='event_init' if EVENT_INIT else 'cache_bounds' if CACHE_BOUNDS")
    if n=='build_native_vectors.py':
        s=s.replace('bounds=None','event_init=None\nif EVENT_INIT:import native_event_initialization_support as event_init\nbounds=None',1)
        s=s.replace('        if CACHE_BOUNDS and pc in bounds.changes:', '        if EVENT_INIT and pc in event_init.sites:\n            asm+=event_init.assembly(pc,save,restore,argument);continue\n        if CACHE_BOUNDS and pc in bounds.changes:',1)
        s=s.replace("if CACHE_RESERVE:c_source+=", "if EVENT_INIT:c_source+='\\n'+event_init.c_state()\nif CACHE_RESERVE:c_source+=",1)
        s=s.replace('env=dict(os.environ);env.update(','''if EVENT_INIT:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.26"','version = "0.0.27"'))
env=dict(os.environ);env.update(''',1)
        s=s.replace('if STATUS_MASK:\n    from pin_native_validated_bridge import pin',"if EVENT_INIT:report.update(event_initialization='min(64,max(16,COUNT))',event_selection='ACT6 query64',event_init_sites=list(map(hex,event_init.sites)),event_init_runtime_verified=False)\nif STATUS_MASK:\n    from pin_native_validated_bridge import pin",1)
    if n=='check_native_events.py':
        s=s.replace("assert c.word(symbols['.L15017440'])==0x24010010","if not EVENT_INIT:assert c.word(symbols['.L15017440'])==0x24010010")
    if n=='record_native_actor_pool_progress.py':
        s=s.replace("if CACHE_BOUNDS:VARIANT='cache-bounds'","if CACHE_BOUNDS:VARIANT='cache-bounds'\nif EVENT_INIT:VARIANT='event-init'")
        s=s.replace("if CACHE_BOUNDS:proofs['cache_bound_check']=read(PREFIX+'-bounds-check.json')","if CACHE_BOUNDS:proofs['cache_bound_check']=read(PREFIX+'-bounds-check.json')\nif EVENT_INIT:proofs['event_init_check']=read(PREFIX+'-initialization-check.json')")
        s=s.replace("labels['cache-bounds']='participant cache bounds64'","labels['cache-bounds']='participant cache bounds64'\nlabels['event-init']='adaptive event initialization64'")
        s=s.replace("previous_path=ROOT/","if EVENT_INIT:report.update(event_initialization='min(64,max(16,COUNT))',event_init_code_loaded=True)\nprevious_path=ROOT/",1)
        s=s.replace("progress_key='cache_bounds_runtime'","progress_key='event_init_runtime' if EVENT_INIT else 'cache_bounds_runtime'")
        s=s.replace("note+='<!-- native-latest-pilot-end -->","if EVENT_INIT:note+='Eventos:seleccion por ACT6;recorrido min64/max16 de COUNT. Participantes16 en este ensayo; compilado hasta64 con setters originales de referencia. No conservar aqui la nota de inicializacion16 como limite pendiente: ahora es el minimo compatible. Falta habilitar COUNT64, agregados/scripts y restantes limites/sentinelas de actores.\\n\\n'\nnote+='<!-- native-latest-pilot-end -->",1)
    assert s!=old,n;p.write_text(s,encoding='utf-8')
for n in ('check_native_actor_capacity.py','check_native_cache_bounds.py'):
    p=R/n;s=p.read_text()
    if n=='check_native_actor_capacity.py':
        s=s.replace("CACHE_BOUNDS='--cache-bounds' in sys.argv","EVENT_INIT='--event-init' in sys.argv\nCACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT",1)
        s=s.replace("PREFIX='native-cache-bounds'","PREFIX='native-event-init' if EVENT_INIT else 'native-cache-bounds'",1)
        s=s.replace("('cbfd-native-source/mods/participant_vectors_cache_bounds/build'", "('cbfd-native-source/mods/participant_vectors_event_init/build' if EVENT_INIT else 'cbfd-native-source/mods/participant_vectors_cache_bounds/build'",1)
    else:
        s=s.replace('import json,re,struct,hashlib,ast','import json,re,struct,hashlib,ast,sys')
        s=s.replace("R=Path(__file__).resolve().parent;B=R/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'","R=Path(__file__).resolve().parent\nEVENT_INIT='--event-init' in sys.argv\nPREFIX='native-event-init' if EVENT_INIT else 'native-cache-bounds'\nB=R/('cbfd-native-source/mods/participant_vectors_event_init/build' if EVENT_INIT else 'cbfd-native-source/mods/participant_vectors_cache_bounds/build')")
        s=s.replace("R/'native-cache-bounds-bounds-check.json'","R/(PREFIX+'-bounds-check.json')")
    p.write_text(s)
p=R/'record_native_progress.py';s=p.read_text();s=s.replace("bounds=ROOT/'native-cache-bounds-build.json'","""event_init=ROOT/'native-event-init-build.json'
if event_init.exists() and json.loads(event_init.read_text())['sha256']==installed:
    if '--event-init' not in sys.argv:sys.argv.append('--event-init')
    import record_native_actor_pool_progress
    raise SystemExit(0)
bounds=ROOT/'native-cache-bounds-build.json'""",1);p.write_text(s)
print('Event initialization variant integrated; not installed.')
