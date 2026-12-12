"""Checkpoint the installed actor pilot, keeping earlier variants and proofs."""
from pathlib import Path
import json,hashlib,shutil,sys,re,struct
ROOT=Path(__file__).resolve().parent
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
ACTOR_LIMIT=77 if ACTOR_CAPACITY else 25
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
RAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER
EVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH
CACHE_RESERVE='--cache-reserve' in sys.argv or EVENTS_RESERVE
BYTE_TABLES='--byte-tables' in sys.argv or CACHE_RESERVE
ACTIVE='--active-mask' in sys.argv or BYTE_TABLES
STATUS='--status-mask' in sys.argv or ACTIVE
CONTACT='--contact-mask' in sys.argv or STATUS
RENDER='--render-mask' in sys.argv or CONTACT
EFFECTS='--effects-reserve' in sys.argv or RENDER
SCRATCH='--scratch-reserve' in sys.argv or EFFECTS
VARIANT='ray-pipeline' if RAY_PIPELINE else 'ray-producer' if RAY_PRODUCER else 'ray-scratch' if RAY_SCRATCH else 'events' if EVENTS_RESERVE else 'cache' if CACHE_RESERVE else 'byte-tables' if BYTE_TABLES else 'actor-active' if ACTIVE else 'actor-status' if STATUS else 'actor-contact' if CONTACT else 'actor-render' if RENDER else 'actor-effects' if EFFECTS else 'actor-scratch' if SCRATCH else 'actor-pool'
if ACTOR_CAPACITY:VARIANT='capacity'
if CACHE_BOUNDS:VARIANT='cache-bounds'
if EVENT_INIT:VARIANT='event-init'
if CONTACT_SCAN:VARIANT='contact-scan'
PREFIX='native-'+VARIANT
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8-sig'))
def write(name,data):(ROOT/name).write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
build=read(PREFIX+'-build.json');boot=read(PREFIX+'-boot-read.json')
checks=read(PREFIX+'-code-check.json');inherited=read(PREFIX+'-inherited-code-check.json');branches=read(PREFIX+'-branch-check.json')
repair_name='native-ray-pipeline-entry-fix.json' if RAY_PIPELINE else 'native-events-entry-fix.json' if EVENTS_RESERVE else 'native-cache-entry-fix.json' if CACHE_RESERVE else 'native-byte-table-entry-fix.json' if BYTE_TABLES else 'native-active-entry-fix.json' if ACTIVE else 'native-status-entry-fix.json' if STATUS else 'native-contact-entry-fix.json' if CONTACT else 'native-effects-entry-fix.json' if EFFECTS else 'native-actor-entry-fix.json'
repair=read(repair_name)
imports=read(PREFIX+'-imports-check.json' if SCRATCH else 'native-actor-imports-check.json')
bridge_check=read('native-host-bridge-camera-check.json' if STATUS else 'native-host-bridge-pi-check.json')
proofs=dict(code_check=checks,inherited_check=inherited,branch_check=branches)
for enabled,key,suffix in [(SCRATCH,'scratch_check','routines-check'),(EFFECTS,'effects_check','literals-check'),
    (RENDER,'render_check','render-check' if CONTACT else 'mask-check'),
    (CONTACT,'contact_check','contact-check' if STATUS else 'mask-check'),
    (STATUS,'status_check','status-check' if ACTIVE else 'mask-check'),(ACTIVE,'active_check','mask-check'),
    (BYTE_TABLES,'byte_table_check','table-check'),(CACHE_RESERVE,'cache_check','cache-check'),(EVENTS_RESERVE,'event_check','event-check'),(RAY_SCRATCH,'ray_check','ray-check'),(RAY_PRODUCER,'producer_check','producer-check'),(RAY_PIPELINE,'pipeline_check','pipeline-check')]:
    if enabled:proofs[key]=read(PREFIX+'-'+suffix+'.json')
if ACTOR_CAPACITY:proofs['capacity_core_check']=read(PREFIX+'-core-check.json')
if CACHE_BOUNDS:proofs['cache_bound_check']=read(PREFIX+'-bounds-check.json')
if EVENT_INIT:proofs['event_init_check']=read(PREFIX+'-initialization-check.json')
if CONTACT_SCAN:proofs['contact_scan_check']=read(PREFIX+'-scan-check.json')
for key,proof in proofs.items():
    assert proof['result']=='PASSED',key
    assert proof['tested_mod_sha256']==build['sha256'],key
assert imports['status']=='PASSED' and imports['mod_sha256']==build['sha256']
assert bridge_check['result']=='PASSED' and bridge_check['dll_sha256']==build['host_bridge']['sha256']
if SCRATCH:
    extra={f['name'] for f in read('native-effects-relocation-plan.json')['functions']} if EFFECTS else set()
    for enabled,field in [(CONTACT,'contact'),(STATUS,'status'),(ACTIVE,'active'),(BYTE_TABLES,'byte_tables'),(CACHE_RESERVE,'cache'),(EVENTS_RESERVE,'event'),(RAY_PIPELINE,'ray_pipeline')]:
        if enabled:extra.update(build[field+'_added_replacements'])
    assert set(build['replacements'])==set(read('native-actor-pool-build.json')['replacements'])|extra
packages={p.name:digest(p) for p in (ROOT/'native-test/mods').glob('*.nrm')}
assert packages['conker_participant_vectors.nrm']==build['sha256']
numeric=read('native-numeric-options-build.json') if BYTE_TABLES else None
if numeric:assert packages['conker_numeric_pilot.nrm']==numeric['sha256']
dll=ROOT/'native-test/mods/conker_host_hooks.dll';exe=ROOT/'native-test/ConkerRecomp.exe'
assert digest(dll)==build['host_bridge']['sha256'] and digest(exe)==repair['patched_sha256']
guards=dict(diagnostics=['4d454d31','4d454d32'],native_actor_pool=['41435431','41435432'])
for enabled,key,value in [(EFFECTS,'native_effects',['45465831','45465832']),
    (RENDER,'native_render_mask',['52454e31','52454e32']),(CONTACT,'native_contact_mask',['434f4e31','434f4e32']),
    (STATUS,'native_status_masks',['53545331','53545332']),(ACTIVE,'native_active_mask',['41435441','41435442']),
    (BYTE_TABLES,'native_byte_tables',['524f3634','54453634','4b493634','52453634','454e4436']),
    (CACHE_RESERVE,'native_query_cache',['43434231','43434232']),(EVENTS_RESERVE,'native_events',['45565431','45565432']),
    (RAY_PRODUCER,'native_ray_producer',['52595041','52595042']),(RAY_PIPELINE,'native_ray_filter',['52465041','52465042'])]:
    if enabled:guards[key]=value
b=boot['found'][0]
assert all(b[key]['canaries']==value for key,value in guards.items())
assert b['native_host_hooks']['ready']==1 and b['native_host_hooks']['refused']==0 and b['native_pi']['refused']==0
assert b['native_actor_pool']['capacity']==ACTOR_LIMIT
if SCRATCH:assert b['native_scratch_reserve']['capacity']==77 and b['native_scratch_reserve']['iteration_limit']==ACTOR_LIMIT
if EFFECTS:assert b['native_effects']['reserved_extra_records_zero']
for enabled,key in [(RENDER,'native_render_mask'),(CONTACT,'native_contact_mask'),(STATUS,'native_status_masks'),(ACTIVE,'native_active_mask')]:
    if enabled:assert b[key]['mismatch_frames']==0
if STATUS:assert all(b['native_status_masks']['low16_matches']) and b['native_camera']['ready']==1 and b['native_camera']['refused']==0
if ACTIVE:assert b['native_active_mask']['low16_matches']
if CACHE_RESERVE:assert b['native_query_cache']['extra_rows_zero']
if EVENTS_RESERVE:assert b['native_events']['extra_records_zero']
if RAY_SCRATCH:
    mapping=Path(build['mod']).with_name('mod.map').read_text()
    symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',mapping,re.M)}
    loaded=Path(b['mod_output']).read_bytes()
    module_bias=int(b['native_actor_pool']['pool_address'],16)-symbols['conker_native_actor_pool']
    for pc,w in build['ray_scratch_words'].items():
        at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
        assert struct.unpack_from('>I',loaded,at)[0]==int(build.get('capacity_words',{}).get(pc,w),16),(pc,hex(at))
    if RAY_PRODUCER:
        assert b['native_ray_producer']['mismatches']==0 and b['native_ray_producer']['invalid']==0
        for pc,w in build['ray_producer_words'].items():
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(build.get('capacity_words',{}).get(pc,w),16),(pc,hex(at))
    if RAY_PIPELINE:
        assert b['native_ray_filter']['bad_pointers']==0 and b['native_ray_filter']['copy_errors']==0
        for pc,w in build['ray_pipeline_words'].items():
            if pc in build['ray_pipeline_sites']:continue
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(build.get('capacity_words',{}).get(pc,w),16),(pc,hex(at))
    if ACTOR_CAPACITY:
        for pc,w in build['capacity_words'].items():
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(pc,'capacity code not loaded')
    if CACHE_BOUNDS:
        assert b['native_query_cache']['limit']==64
        for pc,w in build['cache_bound_words'].items():
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(pc,'cache bound not loaded')
    if EVENT_INIT:
        compiled=Path(build['mod']).with_name('mod_binary.bin').read_bytes()
        for pc in build['event_init_sites']:
            symbol=symbols['conker_event_init_site_'+f'{int(pc,16):08X}']
            at=symbol+module_bias-0x81000000
            assert loaded[at:at+16]==compiled[symbol-0x81000000:symbol-0x81000000+16],(pc,'event wrapper not loaded')
    if CONTACT_SCAN:
        for pc,w in build['contact_scan_words'].items():
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(pc,'contact scan limit not loaded')
        for pc in build['contact_scan_sites']:
            symbol=symbols['conker_contact_scan_site_'+f'{int(pc,16):08X}']
            at=symbol+module_bias-0x81000000
            assert loaded[at:at+16]==compiled[symbol-0x81000000:symbol-0x81000000+16],(pc,'contact scan wrapper not loaded')
snapshots=[]
for letter in ('a','b'):
    path=ROOT/f'{PREFIX}-match-{letter}-read.json'
    if path.exists():
        capture=read(path.name)
        if capture['pid']==boot['pid']:snapshots.append(dict(file=path.name,data=capture['found'][0]))
live=[s for s in snapshots if s['data']['participants']==16]
banks=('native_vectors','native_rankings','native_float_banks','native_candidates','native_relations')
def valid(d):
    good=d['paused_snapshot'] and all(d[key]['canaries']==value for key,value in guards.items())
    good=good and d['native_actor_pool']['reserved_extra_records_zero'] and len(d['native_actor_motion']['bots_moved'])==15 and d['native_actor_motion']['distinct_last_states']==16
    good=good and d['native_host_hooks']['ready']==1 and d['native_host_hooks']['refused']==0 and d['native_pi']['refused']==0
    good=good and all(d[k]['mismatch_frames']==0 and d[k]['comparison_frames']>0 for k in banks)
    if EFFECTS:good=good and d['native_effects']['reserved_extra_records_zero']
    for enabled,k,match in [(RENDER,'native_render_mask','low32_matches'),(CONTACT,'native_contact_mask','low32_matches'),(ACTIVE,'native_active_mask','low16_matches')]:
        if enabled:good=good and d[k]['mismatch_frames']==0 and d[k]['comparison_frames']>0 and d[k][match]
    if CONTACT:good=good and (d['native_contact_mask']['words'][2]&~0x1FFF==0 if ACTOR_CAPACITY else d['native_contact_mask']['words'][1:]==[0,0])
    if STATUS:good=good and d['native_status_masks']['mismatch_frames']==0 and d['native_status_masks']['comparison_frames']>0 and all(d['native_status_masks']['low16_matches']) and d['native_camera']['ready']==1 and d['native_camera']['refused']==0
    if ACTIVE:good=good and d['native_active_mask']['words'][1]==0
    if BYTE_TABLES:good=good and (d['native_byte_tables']['kind_above_participants_zero'] and d['native_byte_tables']['results_above_actor_capacity_zero'] if CACHE_RESERVE else d['native_byte_tables']['extra_kind_results_zero'])
    if CACHE_RESERVE:good=good and d['native_query_cache']['extra_rows_zero']
    if EVENTS_RESERVE:good=good and d['native_events']['extra_records_zero']
    if RAY_PRODUCER:
        m=d['native_ray_producer'];good=good and m['mismatches']==0 and m['invalid']==0
        if m['publishes']:good=good and (m['words'][2]&~0x1FFF==0 if ACTOR_CAPACITY else m['words'][1:]==[0xFFFFFFFF,0x1FFF])
    if RAY_PIPELINE:good=good and d['native_ray_filter']['bad_pointers']==0 and d['native_ray_filter']['copy_errors']==0
    return good
passed=len(snapshots)>=2 and bool(live) and all(valid(s['data']) for s in snapshots)
for s in live:
    d=s['data'];passed=passed and d['native_actor_pool']['seen_mask']&65535==65535 and d['native_relations']['low16_matches'] and d['native_rankings']['low16_matches'] and all(all(d[k]['low16_matches'].values()) for k in ('native_vectors','native_float_banks','native_candidates'))
    if BYTE_TABLES:passed=passed and len(d['native_byte_tables']['human_slots'])==d['humans'] and d['native_byte_tables']['team_counts']=={'0':8,'1':8}
labels={'ray-pipeline':'typed projectile filters77','ray-producer':'raycast producer77','ray-scratch':'raycast scratch77','events':'events64','cache':'query cache64','byte-tables':'participant byte tables64','actor-active':'active64','actor-status':'status64','actor-contact':'contact77 and render77','actor-render':'render mask77','actor-effects':'relocated effects','actor-scratch':'relocated actors','actor-pool':'relocated actors'}
labels['capacity']='core actor capacity77'
labels['cache-bounds']='participant cache bounds64'
labels['event-init']='adaptive event initialization64'
labels['contact-scan']='eligible contact scan77'
status='PASSED '+labels[VARIANT]+' low16 pilot' if passed else 'Runtime checks incomplete or differences detected' if snapshots else 'Boot passed; '+labels[VARIANT]+' gameplay pending'
report=dict(status=status,pid=boot['pid'],rdram_base=b['base'],build=build,boot_check=b,snapshots=snapshots,packages=packages,dll_sha256=build['host_bridge']['sha256'],executable_entry_repair=repair,imports_check=imports,bridge_check=bridge_check,participants_target=16,participants64_enabled=False,actor_capacity=25,actor_records_reserved=78,question_pending=not snapshots and '--no-question' not in sys.argv,**proofs)
report['actor_capacity']=ACTOR_LIMIT
if passed:
    saved=ROOT/('native-validated-'+VARIANT);saved.mkdir(exist_ok=True)
    for p in (ROOT/'native-test/mods').glob('*.nrm'):shutil.copy2(p,saved/p.name)
    shutil.copy2(dll,saved/dll.name);shutil.copy2(exe,saved/exe.name)
if EFFECTS:
    report['nonzero_effect_records_observed']=any(s['data']['native_effects']['nonzero_usable_records'] for s in snapshots)
    report['effects_limitation']='Compatibility and boundaries checked; active effects not exercised if records remain zero.'
if RENDER:report['render_set_exercised']=any(s['data']['native_render_mask']['writes']>0 for s in snapshots)
if CONTACT:
    report['contact_set_exercised']=any(s['data']['native_contact_mask']['writes']>0 for s in snapshots)
    report['contact_actor_reset_exercised']=b['native_contact_mask']['boots']>0
    report['contact_limitation']='Actor scans25; aggregate script API and other-destination32 operations still pending.'
if STATUS:
    report['camera_calls_exercised']=[any(s['data']['native_camera'][k]>0 for s in snapshots) for k in ('pass_calls','depth_calls')]
    report['status_write_exercised']=any(s['data']['native_status_masks']['writes']>0 for s in snapshots)
if ACTIVE:report.update(event_iteration_limit=16,event_arrays_relocated=EVENTS_RESERVE)
if BYTE_TABLES:report.update(numeric_companion=numeric,table_runtime_limitation='Live roster, assignments and motion checked; legacy copies are not healed.')
if CACHE_RESERVE:
    report.update(cache_rows_used_observed=any(s['data']['native_query_cache']['nonzero_low16_rows'] for s in snapshots),result_records_reserved=77,nonparticipant_results_allowed_reason='Victim actor index in151E5FF4 is not constrained by participant count; results16..24 allowed in this25-actor pilot.')
if EVENTS_RESERVE:report.update(event_records_reserved=64,event_records_used_observed=any(s['data']['native_events']['nonzero_low16_records'] for s in snapshots))
if RAY_SCRATCH:report.update(ray_scratch_code_loaded=True,raycast_parent_capacity=77,raycast_frame_bytes=360,raycast_iteration_limit=25,raycast_filter_bits=32,raycast_call_exercised_in_gameplay=False)
if RAY_PRODUCER:report.update(ray_producer_code_loaded=True,ray_producer_capacity=77,ray_producer_frame_bytes=168,ray_producer_iteration_limit=25,ray_producer_calls_exercised=any(s['data']['native_ray_producer']['publishes']>0 for s in snapshots),ray_producer_independent_low32_comparison=True,ray_filter_payloads_converted=False)
if RAY_PIPELINE:
    report.update(ray_filter_payloads_converted=True,raycast_filter_bits=77,
        ray_filter_calls_exercised=any(s['data']['native_ray_filter']['queries']>0 for s in snapshots),
        ray_filter_payloads_exercised=any(s['data']['native_ray_filter']['commits']>0 for s in snapshots),
        lifecycle_audit=read('native-projectile-lifecycle-audit.json'),
        pipeline_limitation='Compiled constructors and codecs tested; runtime query/producer/payload exercise tracked separately. Scans25 and participants16.')
if RAY_PRODUCER and not RAY_PIPELINE and (ROOT/'native-ray-filter-codec-check.json').exists():
    report['prepared_filter_codec']=read('native-ray-filter-codec-check.json')
    report['prepared_filter_pipeline']=read('native-ray-filter-pipeline-plan.json')
    report['bounded_payload_allocation_proof']=read('native-projectile-payload-audit.json')
if ACTOR_CAPACITY:
    report.update(actor_sentinel=77,actor_terminal=78,capacity_code_loaded=True,raycast_iteration_limit=77,ray_producer_iteration_limit=77,
        contact_limitation='Core scans77; aggregate script APIs and remaining capacity candidates still pending.',
        pipeline_limitation='Compiled scans77 and typed filters tested; runtime producer/payload exercise tracked separately. Participants16.',
        nonparticipant_results_allowed_reason='Victim actor indices16..76 can refer to auxiliary actors; participant count remains16.')
if CACHE_BOUNDS:report.update(cache_bound=64,cache_bounds_code_loaded=True)
if EVENT_INIT:report.update(event_initialization='min(64,max(16,COUNT))',event_init_code_loaded=True)
if CONTACT_SCAN:report.update(contact_scan_count=77,contact_scan_code_loaded=True)
previous_path=ROOT/(PREFIX+'-runtime-check.json')
if previous_path.exists():
    previous=read(previous_path.name)
    if previous.get('pid')==report['pid'] and previous.get('build',{}).get('sha256')==build['sha256']:
        for key in ('human_report','after_death_capture','after_shooting_capture','contact_scan_specific_gameplay_execution','next_prepared_actor_cycle'):
            if key in previous:report[key]=previous[key]
write(PREFIX+'-runtime-check.json',report)
progress=read('native-port-progress.json');progress['active_test']=report
progress_key='contact_scan_runtime' if CONTACT_SCAN else 'event_init_runtime' if EVENT_INIT else 'cache_bounds_runtime' if CACHE_BOUNDS else 'capacity_runtime' if ACTOR_CAPACITY else 'ray_pipeline_runtime' if RAY_PIPELINE else 'ray_producer_runtime' if RAY_PRODUCER else 'ray_scratch_runtime' if RAY_SCRATCH else 'events_runtime' if EVENTS_RESERVE else 'cache_runtime' if CACHE_RESERVE else 'byte_tables_runtime' if BYTE_TABLES else VARIANT.replace('-','_')+'_runtime'
progress[progress_key]=report;write('native-port-progress.json',progress)
note=f'''## Ensayo vigente: {VARIANT} (2026-10-09)

Estado: {status}. PID {boot['pid']}; mod SHA {build['sha256']}; EXE SHA {repair['patched_sha256']}. Solo16 participantes reales,1 humano/15bots. NO64. Actores{ACTOR_LIMIT}/sentinela{ACTOR_LIMIT};78registros reservados. RAPTOR40; HEIST/WAR pendientes. Solicitud de inicio {'pendiente' if report['question_pending'] else 'no pendiente'}.

Lecturas: read_native_ram.py {boot['pid']} --paused; preservar {PREFIX}-match-a/b-read/ram/mod y ejecutar record_native_progress.py. Todas las pruebas compiladas deben coincidir con el SHA del mod instalado. Debug attach temporal retirado despues de leer.

Pendiente antes de64: eventos/recorridos, raycast y proyectiles, agregados de scripts, capacidad25→77, cuatro limites de cache16→64, constructor/contador64 y reparto51/13. Usuario autorizo terminar partidas de prueba; originales de Downloads y ROM intactos.

'''
if EVENTS_RESERVE:note+='EV64:64 registros×28,header4 ytail72=1868bytes;mascara low16offset1864,guardsEVT1/EVT2. 33pares66instrucciones+2referencias cubiertas porACT6;4funciones y12rutas nuevas. 108accesos,144setters y4inicializaciones retail-equivalentes PASSED. Inicializacion real16. Cache v0.0.20 validada tras dano/muerte en native-validated-cache.\n\n'
if RAY_SCRATCH and not RAY_PIPELINE:note+='Raycast scratch:55 cambios de frame/offset,360bytes,77 espacios deparent;6limites clear/scan siguen25,filter32 original. Sin nuevas funciones ni cambios adicionales alEXE50d59. Fixtures32casos+3extrascon kernel/geometrycallbacks PASSED; no afirmar raycast ejercitado en gameplay sin contador/observacion adicional.\n\n'
if RAY_PRODUCER and not RAY_PIPELINE:note+='Generador de filtro RYP1: 32 cambios de frame/offset, frame 168 bytes y tres puntos instrumentados. Mascara local de 77 bits independiente del acumulador original low32; scan conserva 25. 80 casos de indices y 16 comparaciones completas con callbacks explicitos PASSED. Sin nuevas funciones sustituidas ni cambios del EXE. Consumidores y payloads CC/AC siguen32: NO filtro77 completo ni64 reales. Comprobar publishes/clears/mismatches/invalid y guards RYPA/RYPB en partida.\n\n'
if RAY_PRODUCER and 'prepared_filter_codec' in report:note+='Preparado sin instalar: native_ray_filter_pipeline_support.py y native-ray-filter-pipeline-plan.json. Descriptor PP77 de 16 bytes despues de TODO el payload; AC conserva los extras de arg24 (LW151C2614 SP+200). Codec compilado: 24 payloads y 1848 consultas PASSED. Allocation ABI: 24 casos; heap real allocate/free: 12 casos PASSED. Falta integrar constructores/wrappers/stack y query81910, revisar copias/aliases y retiro/GC. Estos fixtures no prueban el filtro completo en gameplay.\n\n'
if RAY_PIPELINE and not ACTOR_CAPACITY:note+='Filtro PP77 integrado: constructores CC/AC con frames+16; descriptor16B dentro de la asignacion despues de todos los extras y padding0..3. Query81910 convertido; registros/HI/LO preservados. Prueba del mod:48payloads/3696queries/361referenciasSP/58constructores completos con callbacks explicitos. Ciclo de vida:12casosMIPS originales, dispatch stride52; servicios de modelos/audio simulados. Query/payload/generador tienen contadores separados RFP1/RYP1. No afirmar ejecucion gameplay cuando queries/commits/publishes=0. Actor loops25 y participantes16; antes77 corregir AND low32 productor, agregados/scripts y limites restantes.\n\n'
if ACTOR_CAPACITY:note+='Core77:36instrucciones revisadas;44pares del centinela25→77;terminal26→78;reset62.524bytes;efectos77;raycast/generador77 con AND low32 protegido para indices>=32. Reset/scan libre0..76 y fallo77, actualizacion/selector77 y generador con indices32/64/76 PASSED en fixtures. Participantes16. Pendientes APIs/scripts agregados, candidatos25 restantes, cache/eventos16→64 y construccion/reparto64.\n\n'
if CACHE_BOUNDS:note+='Cache bounds64:4limites de filas ampliados; consultas ACT6 de64bits ya integradas;1536bytes/64filas de24bytes. Pruebas de busqueda en indices16/31/32/63 y fallos sin coincidencia. Participantes16; inicializacion eventos16 y agregados de scripts pendientes.\n\n'
if EVENT_INIT:note+='Eventos:seleccion por ACT6;recorrido min64/max16 de COUNT. Participantes16 en este ensayo; compilado hasta64 con setters originales de referencia. No conservar aqui la nota de inicializacion16 como limite pendiente: ahora es el minimo compatible. Falta habilitar COUNT64, agregados/scripts y restantes limites/sentinelas de actores.\n\n'
if CACHE_BOUNDS:
    note=note.replace('Pendientes APIs/scripts agregados, candidatos25 restantes, cache/eventos16→64 y construccion/reparto64.','Pendientes APIs/scripts agregados, candidatos25 restantes y construccion/reparto64.')
    if EVENT_INIT:note=note.replace('Participantes16; inicializacion eventos16 y agregados de scripts pendientes.','Participantes16; inicializacion de eventos adaptativa integrada; agregados de scripts pendientes.')
    note=note.replace('Pendiente antes de64: eventos/recorridos, raycast y proyectiles, agregados de scripts, capacidad25→77, cuatro limites de cache16→64, constructor/contador64 y reparto51/13.',
        'Pendiente antes de64: agregados de scripts, restantes recorridos/sentinelas25 de actores, constructor/contador64 y reparto51/13; inicializacion de eventos adaptativa '+('integrada en este ensayo.' if EVENT_INIT else 'preparada para el siguiente ensayo.'))
if CONTACT_SCAN:note+='Contacto elegible BDB70:2queries por indice con filtrado STM1 y5limites77;ANDs escalares deBDD98/BDDB8 reemplazados. Fold agregado solo para boolean. Participantes16, NO64; restantes candidatos25 y API scripts pendientes.\n\n'
if CONTACT_SCAN and 'human_report' in report:note+='Usuario confirmo dano/muerte/disparos en esta copia. Snapshots A/B posteriores liveN16,15bots/16estados,2271samples alB;0diferencias yguards intactos. Es compatibilidad; no contador separado de ejecucion del scan BDB70 ni gameplay64.\n\n'
if CONTACT_SCAN and (ROOT/'native-prepared-actor-cycle-check.json').exists():note+='Siguiente preparado sin instalar: native_actor_index_bounds_support.py,8limites de indice de actor. Iterador ciclico3F964 probado con2palabras modificadas SOLO en buffer privado,72casos0/24/25/31/32/63/64/76,wrap77,sin leercentinela. Faltan integrar variante separada y probar6guards restantes (5457C,8E18C,156088/156134/15614C,1896C8). No modificar paquete instalado al preparar.\n\n'
note+='<!-- native-latest-pilot-end -->\n\n'
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    p=ROOT/name;text=p.read_text(encoding='utf-8-sig')
    if '<!-- native-latest-pilot-end -->' in text:text=text.split('<!-- native-latest-pilot-end -->',1)[1].lstrip()
    p.write_text(note+text,encoding='utf-8')
print(json.dumps(dict(pid=boot['pid'],status=status,pool=b['native_actor_pool']['pool_address']),indent=2))
