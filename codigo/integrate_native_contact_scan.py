"""One-shot eligible actor77 scan variant, with participants still16."""
from pathlib import Path
import re
R=Path(__file__).resolve().parent
names=('build_native_vectors.py','check_native_actor_pool.py','check_native_vectors.py','check_native_relation_branches.py','check_native_scratch_reserve.py','check_native_effects.py','check_native_render_mask.py','check_native_contact_mask.py','check_native_status_masks.py','check_native_active_mask.py','check_native_byte_tables.py','check_native_cache.py','check_native_events.py','audit_native_actor_imports.py','check_native_ray_scratch.py','check_native_ray_producer.py','check_native_ray_pipeline.py','record_native_actor_pool_progress.py')
for n in names:
    p=R/n;s=p.read_text(encoding='utf-8-sig');old=s
    assert "EVENT_INIT='--event-init' in sys.argv" in s,n
    s=s.replace("EVENT_INIT='--event-init' in sys.argv","CONTACT_SCAN='--contact-scan' in sys.argv\nEVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN",1)
    s=re.sub(r"'native-event-init([^']*)' if EVENT_INIT",lambda m:"'native-contact-scan"+m[1]+"' if CONTACT_SCAN else 'native-event-init"+m[1]+"' if EVENT_INIT",s)
    for variable in ('BUILD','MOD','elf'):
        rows=s.splitlines(keepends=True)
        for i,row in enumerate(rows):
            if row.startswith(f'if EVENT_INIT:{variable}='):
                rows[i]=row+row.replace('if EVENT_INIT:','if CONTACT_SCAN:').replace('participant_vectors_event_init','participant_vectors_contact_scan')
        s=''.join(rows)
    if n=='check_native_relation_branches.py':s=s.replace("variant='event_init' if EVENT_INIT","variant='contact_scan' if CONTACT_SCAN else 'event_init' if EVENT_INIT")
    if n=='build_native_vectors.py':
        s=s.replace('event_init=None','contact_scan=None\nif CONTACT_SCAN:import native_contact_scan_support as contact_scan\nevent_init=None',1)
        s=s.replace('        if EVENT_INIT and pc in event_init.sites:', '        if CONTACT_SCAN and pc in contact_scan.sites:\n            asm+=contact_scan.assembly(pc,save,restore,argument);continue\n        if CONTACT_SCAN and pc in contact_scan.counts:\n            w=contact_scan.counts[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if EVENT_INIT and pc in event_init.sites:',1)
        s=s.replace("if EVENT_INIT:c_source+=", "if CONTACT_SCAN:c_source+='\\n'+contact_scan.c_state()\nif EVENT_INIT:c_source+=",1)
        s=s.replace('env=dict(os.environ);env.update(','''if CONTACT_SCAN:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.27"','version = "0.0.28"'))
env=dict(os.environ);env.update(''',1)
        s=s.replace('if STATUS_MASK:\n    from pin_native_validated_bridge import pin',"if CONTACT_SCAN:report.update(contact_scan_count=77,contact_scan_words={hex(p):hex(w) for p,w in contact_scan.counts.items()},contact_scan_sites=list(map(hex,contact_scan.sites)),contact_scan_runtime_verified=False)\nif STATUS_MASK:\n    from pin_native_validated_bridge import pin",1)
    if n=='record_native_actor_pool_progress.py':
        s=s.replace("if EVENT_INIT:VARIANT='event-init'","if EVENT_INIT:VARIANT='event-init'\nif CONTACT_SCAN:VARIANT='contact-scan'")
        s=s.replace("if EVENT_INIT:proofs['event_init_check']=read(PREFIX+'-initialization-check.json')","if EVENT_INIT:proofs['event_init_check']=read(PREFIX+'-initialization-check.json')\nif CONTACT_SCAN:proofs['contact_scan_check']=read(PREFIX+'-scan-check.json')")
        s=s.replace("labels['event-init']='adaptive event initialization64'","labels['event-init']='adaptive event initialization64'\nlabels['contact-scan']='eligible contact scan77'")
        s=s.replace("snapshots=[]","""    if CONTACT_SCAN:
        for pc,w in build['contact_scan_words'].items():
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(pc,'contact scan limit not loaded')
        for pc in build['contact_scan_sites']:
            symbol=symbols['conker_contact_scan_site_'+f'{int(pc,16):08X}']
            at=symbol+module_bias-0x81000000
            assert loaded[at:at+16]==compiled[symbol-0x81000000:symbol-0x81000000+16],(pc,'contact scan wrapper not loaded')
snapshots=[]""",1)
        s=s.replace("previous_path=ROOT/","if CONTACT_SCAN:report.update(contact_scan_count=77,contact_scan_code_loaded=True)\nprevious_path=ROOT/",1)
        s=s.replace("progress_key='event_init_runtime'","progress_key='contact_scan_runtime' if CONTACT_SCAN else 'event_init_runtime'")
        s=s.replace("note+='<!-- native-latest-pilot-end -->","if CONTACT_SCAN:note+='Contacto elegible BDB70:2queries por indice con filtrado STM1 y5limites77;ANDs escalares deBDD98/BDDB8 reemplazados. Fold agregado solo para boolean. Participantes16, NO64; restantes candidatos25 y API scripts pendientes.\\n\\n'\nnote+='<!-- native-latest-pilot-end -->",1)
    assert s!=old,n;p.write_text(s,encoding='utf-8')
for n in ('check_native_actor_capacity.py','check_native_cache_bounds.py','check_native_event_initialization.py'):
    p=R/n;s=p.read_text()
    if n=='check_native_event_initialization.py':
        s=s.replace("sys.argv.append('--event-init')","CONTACT_SCAN='--contact-scan' in sys.argv\nPREFIX='native-contact-scan' if CONTACT_SCAN else 'native-event-init'\nsys.argv.append('--event-init')")
        s=s.replace("R/'native-event-init-initialization-check.json'","R/(PREFIX+'-initialization-check.json')")
    else:
        s=s.replace("EVENT_INIT='--event-init' in sys.argv","CONTACT_SCAN='--contact-scan' in sys.argv\nEVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN",1)
        s=s.replace("PREFIX='native-event-init'","PREFIX='native-contact-scan' if CONTACT_SCAN else 'native-event-init'",1)
        s=s.replace("('cbfd-native-source/mods/participant_vectors_event_init/build'", "('cbfd-native-source/mods/participant_vectors_contact_scan/build' if CONTACT_SCAN else 'cbfd-native-source/mods/participant_vectors_event_init/build'",1)
    p.write_text(s)
p=R/'record_native_progress.py';s=p.read_text();s=s.replace("event_init=ROOT/'native-event-init-build.json'","""scan=ROOT/'native-contact-scan-build.json'
if scan.exists() and json.loads(scan.read_text())['sha256']==installed:
    if '--contact-scan' not in sys.argv:sys.argv.append('--contact-scan')
    import record_native_actor_pool_progress
    raise SystemExit(0)
event_init=ROOT/'native-event-init-build.json'""",1);p.write_text(s)
print('Contact scan variant integrated; not installed.')
