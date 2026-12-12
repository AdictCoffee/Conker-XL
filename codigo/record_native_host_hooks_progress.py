"""Record exact native bridge boot/gameplay evidence without claiming 64 actors."""
from pathlib import Path
import json,hashlib,shutil,sys
ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/name).read_text())
build=read('native-host-hooks-build.json')
checks=read('native-host-hooks-code-check.json')
branches=read('native-host-hooks-branch-check.json')
bridge=read('native-host-bridge-check.json')
repair=read('native-host-hooks-ilt-fix.json')
current_repair_path=ROOT/'native-current-ilt-fix.json'
current_repair=read(current_repair_path.name) if current_repair_path.exists() else None
expected_exe_sha=current_repair['patched_sha256'] if current_repair else repair['patched_sha256']
boot=read('native-host-hooks-boot-read.json')
assert checks['result']==branches['result']==bridge['result']=='PASSED'
assert branches['tested_mod_sha256']==build['sha256']
packages={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'native-test/mods').glob('*.nrm')}
assert packages['conker_participant_vectors.nrm']==build['sha256']
dll=ROOT/'native-test/mods/conker_host_hooks.dll'
assert hashlib.sha256(dll.read_bytes()).hexdigest()==bridge['dll_sha256']
assert hashlib.sha256((ROOT/'native-test/ConkerRecomp.exe').read_bytes()).hexdigest()==expected_exe_sha
boot_state=boot['found'][0]
assert boot_state['native_host_hooks']['ready']==1 and boot_state['native_host_hooks']['refused']==0
snapshots=[]
for letter in ('a','b'):
    path=ROOT/f'native-host-hooks-match-{letter}-read.json'
    if path.exists():
        capture=read(path.name)
        if capture['pid']==boot['pid']:snapshots.append({'file':path.name,'data':capture['found'][0]})
live=[s for s in snapshots if s['data']['participants']==16]
banks=('native_vectors','native_rankings','native_float_banks','native_candidates','native_relations')
passed=len(snapshots)>=2 and bool(live) and all(
    s['data']['paused_snapshot'] and s['data']['diagnostics']['canaries']==['4d454d31','4d454d32'] and
    len(s['data']['last_match_motion']['bots_moved'])==15 and
    s['data']['native_host_hooks']['ready']==1 and s['data']['native_host_hooks']['refused']==0 and
    all(s['data']['native_host_hooks'][key]>0 for key in ('object_begin','object_end','shadow_begin','shadow_end')) and
    all(s['data'][key]['mismatch_frames']==0 and s['data'][key]['comparison_frames']>0 for key in banks)
    for s in snapshots) and all(
    s['data']['native_relations']['low16_matches'] and s['data']['native_relations']['writes']>0 and
    s['data']['native_relations']['queries']>0 and
    s['data']['native_rankings']['low16_matches'] and
    all(s['data'][key]['low16_matches'].values()) for s in live
    for key in ('native_vectors','native_float_banks','native_candidates'))
aim_exercised=any(s['data']['native_host_hooks']['aim']>0 for s in snapshots)
status='PASSED low16 render bridge pilot' if passed else 'Runtime checks incomplete or differences detected' if snapshots else 'Boot passed; gameplay pending'
report={'status':status,'pid':boot['pid'],'rdram_base':boot_state['base'],'build':build,'code_check':checks,
    'branch_check':branches,'bridge_check':bridge,'boot_check':boot_state,'snapshots':snapshots,
    'packages':packages,'dll_sha256':bridge['dll_sha256'],'executable_ilt_repair':repair,'current_entry_repair':current_repair,
    'participants_target':16,'participants64_enabled':False,'aim_runtime_exercised':aim_exercised,
    'question_pending':not snapshots and '--no-question' not in sys.argv}
if passed:
    saved=ROOT/'native-validated-host-hooks';saved.mkdir(exist_ok=True)
    for p in (ROOT/'native-test/mods').glob('*.nrm'):shutil.copy2(p,saved/p.name)
    shutil.copy2(dll,saved/dll.name)
    shutil.copy2(ROOT/'native-test/ConkerRecomp.exe',saved/'ConkerRecomp.exe')
(ROOT/'native-host-hooks-runtime-check.json').write_text(json.dumps(report,indent=2)+'\n')
progress=read('native-port-progress.json');progress['active_test']=report;progress['host_hooks_runtime']=report
(ROOT/'native-port-progress.json').write_text(json.dumps(progress,indent=2)+'\n')
note=f'''## Ensayo vigente: compatibilidad de hooks nativos (2026-10-08)

Estado: {status}. PID {boot['pid']}, RAM {boot_state['base']}. Mod v0.0.10 SHA {build['sha256']}; DLL SHA {bridge['dll_sha256']}; exe SHA {expected_exe_sha}. Solo copia propia native-test; Downloads/ROM intactos. Todavia16 participantes reales, NO64. RAPTOR40. Solicitud de inicio {'pendiente' if report['question_pending'] else 'no pendiente'}.

Tres funciones guest reemplazadas:1502CCFC/15126378/15186794. Cinco callbacks originales del port conservados mediante DLL local vinculada a V0.1.5: objetos begin/end, sombras begin/end y aim. Guardas de imagen/prefijos, RA/SP conservados, SP original temporal durante callback. CBH1 almacena ready, cinco contadores y refused. Aim observado en gameplay: {aim_exercised}; si contador0, no afirmar validacion runtime de aim. Reparacion exclusiva de tres punteros FuncEntry/9bytes evita ILT5B frente a parche12B; codigo ejecutable intacto. No restaurar exe anterior con este NRM.

Escape fallo dos veces antes de la reparacion general: native-host-hooks-boot-exception.json prueba EXECUTE0, retornoAAF815, CALLAAF810→ILT23C0E=vecino+10de1508DC24. No fue fallo de escritura guest. native-current-ilt-fix.json reubica las23entradas cortas actuales restantes, exclusivamente campos de punteros; respaldo previoSHA B3D. Primeras llamadas de objetos/sombras9758/2239 si se consulta native-host-hooks-failed-read.json no constituyen piloto gameplay aprobado.

Fixtures heredados y cinco wrappers reales PASSED;80 consultas con ramas/delays PASSED. DLL rechazo host distinto antes de llamadas. Esto NO equivale a64 actores. Validacion previa relations v0.0.9 conservada native-validated-relations64, native-relations-runtime-check.json: dos snapshots live16,1212→1695 comparaciones sin diferencias,15bots movidos,canarios intactos.

Al responder iniciar RAPTOR, leer inmediatamente read_native_ram.py {boot['pid']} --paused y guardar native-host-hooks-match-a/b-read.json y -ram/-mod.bin. Ejecutar record_native_progress.py; comprobar ready1/refused0, cuatro callbacks de dibujo>0, cinco bancos sin diferencias/mirrors low16,15bots y canarios. Snapshots con PID distinto descartados. MOV1 matches son segmentos. Debugger temporal retirado. Usuario autorizo terminar partida actual. No subagentes ni automatizaciones.

Proximo: traslado actorpool. native-actor-literal-plan.json prueba776 pares LUI+low de una instruccion cada uno; ninguna expansion ni dependencia de alineacion64KB. Pool original26registros stride812, slot25sentinela→77; reservar78. Quedan saltos indirectos/tablas, cuatro continuaciones externas, dos funciones kernel, scratch/capacidad y todas las otras mascaras/filtros/protocolo antes de subir contador64. HEIST/WAR sin validacion nativa.

<!-- native-latest-pilot-end -->

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    path=ROOT/name;text=path.read_text(encoding='utf-8-sig')
    if '<!-- native-latest-pilot-end -->' in text:text=text.split('<!-- native-latest-pilot-end -->',1)[1].lstrip()
    path.write_text(note+text,encoding='utf-8')
print(json.dumps({'pid':boot['pid'],'status':status,'aim_runtime_exercised':aim_exercised},indent=2))
