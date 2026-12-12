"""Record proof for the installed candidate-list pilot without changing prior backups."""
from pathlib import Path
import json,hashlib,shutil
ROOT=Path(__file__).resolve().parent
build=json.loads((ROOT/'native-candidates-build.json').read_text())
checks=json.loads((ROOT/'native-candidates-code-check.json').read_text())
boot=json.loads((ROOT/'native-candidates-boot-read.json').read_text())
assert checks['result']=='PASSED'
packages={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'native-test/mods').glob('*.nrm')}
assert packages['conker_participant_vectors.nrm']==build['sha256']
snapshots=[]
for letter in ('a','b'):
    path=ROOT/f'native-candidates-match-{letter}-read.json'
    if path.exists():
        capture=json.loads(path.read_text())
        if capture['pid']==boot['pid']:snapshots.append({'file':path.name,'data':capture['found'][0]})
live=[s for s in snapshots if s['data']['participants']==16]
passed=len(snapshots)>=2 and bool(live) and all(
    s['data']['paused_snapshot'] and s['data']['diagnostics']['canaries']==['4d454d31','4d454d32'] and
    len(s['data']['last_match_motion']['bots_moved'])==15 and
    all(s['data'][key]['mismatch_frames']==0 and s['data'][key]['comparison_frames']>0
        for key in ('native_vectors','native_rankings','native_float_banks','native_candidates'))
    for s in snapshots) and all(
    len(s['data']['native_candidates'].get('low16_matches',{}))==2 and
    all(s['data']['native_candidates']['low16_matches'].values()) and
    s['data']['native_candidates']['mirrors']>0 and s['data']['native_candidates']['float_finalizations']>0 and
    s['data'].get('native_candidate_ready',{}).get('preparations',0)>0 and
    s['data']['native_rankings']['low16_matches'] and
    all(s['data']['native_vectors']['low16_matches'].values()) and
    all(s['data']['native_float_banks']['low16_matches'].values()) for s in live)
report={'status':'PASSED low16 pilot' if passed else 'Runtime differences detected; investigate before validation' if snapshots else 'Boot and compiled-code fixtures passed; gameplay pending',
    'pid':boot['pid'],'rdram_base':boot['found'][0]['base'],'build':build,'code_check':checks,
    'boot_check':boot['found'][0],'snapshots':snapshots,'packages':packages,
    'participants_target':16,'participants64_enabled':False,'question_pending':not snapshots}
report['executable_ilt_repair']=json.loads((ROOT/'native-candidate-ilt-fix.json').read_text())
assert hashlib.sha256((ROOT/'native-test/ConkerRecomp.exe').read_bytes()).hexdigest()==report['executable_ilt_repair']['patched_sha256']
if passed:
    saved=ROOT/'native-validated-candidates64';saved.mkdir(exist_ok=True)
    for p in (ROOT/'native-test/mods').glob('*.nrm'):shutil.copy2(p,saved/p.name)
(ROOT/'native-candidates-runtime-check.json').write_text(json.dumps(report,indent=2)+'\n')
progress_path=ROOT/'native-port-progress.json';progress=json.loads(progress_path.read_text())
progress['active_test']=report;progress['candidates_runtime']=report
progress_path.write_text(json.dumps(progress,indent=2)+'\n')
note=f'''## Ensayo vigente: listas de candidatos de 64×64 (2026-10-08)

Estado: {report['status']}. PID observado {report['pid']}, RAM {report['rdram_base']}. Tres paquetes en native-test; participant_vectors SHA {build['sha256']}. Siguen 16 participantes reales, 1 humano y 15 bots; 64 todavía NO habilitados. Objetivo de balance futuro: aproximadamente 51 cavernícolas y 13 dinosaurios. HEIST y WAR pendientes.

build_native_vectors.py --candidates añade func_1508A1BC y amplía las listas 5DC/9DC a dos matrices 64×64 de u32, en CAN6 (40B cabecera +32768B). Tres pares de punteros y nueve instrucciones de límites/stride convertidos. BF88 prepara ambos punteros antes de BLEZ, conserva la rama y sustituye su delay BF90 por NOP. Mirror de la fila actual en A6D0 conserva low16×16. Constructor en 89F70 inicializa las matrices y siembra los 192 floats adicionales desde los valores definitivos del modo, después de las 52 escrituras/lecturas convertidas. BC20 se ejecuta antes de esas escrituras: no afirmar que se observó una sobrescritura posterior. Su copia temprana no se usa como valor definitivo de slots extra.

check_native_vectors.py --candidates pasó las verificaciones heredadas, 8192 celdas inicializadas, 64 ejecuciones del camino real que limpia una fila de un participante inactivo, canarios de filas vecinas y registros preservados; 192 valores finales extra comprobados. Son fixtures del código compilado, no una partida con 64 actores. read_native_ram.py ahora lee CAN6 y compara ambas matrices. Las comparaciones por frame detectan diferencias sin reparar los datos.

native-candidates-boot-read.json y native-candidates-runtime-check.json son las pruebas de este ensayo. Al responder el usuario, capturar inmediatamente A/B con --paused; guardar RAM y mod; ejecutar record_native_candidates_progress.py. Estado de la solicitud RAPTOR: {'pendiente' if report['question_pending'] else 'respondida'}. Nunca interpretar dos capturas como dos partidas; MOV1 matches cuenta segmentos. Si B ya está en el menú, usar contadores persistentes y distinguirlo de captura live.

Ensayo completo v1 E072 con exe reparado sí jugó: PID31344, A/B ambos LIVE16, resource80153030, 15 bots movidos y16estados. CAN6 comparisons961→1711 y mirrors962→1712; mismatch_frames15→15, ambas matrices coincidían en ambas capturas pausadas. VEC6/RN64/FLO4 sin diferencias. NO VALIDAR este v1 por sus15 diferencias iniciales aunque después de961 se mantuvo coherente. Datos preservados en native-candidates-v1-runtime-check.json, v1-match-a/b-read/ram/mod y native-candidates-v1.nrm. V0.0.6 AAEB... añadió CLG6 (magic/version/cap32/count +32 registros×9u32) con primera celda distinta de cada frame malo: frame,resource,N,Nalinit,bank0ID/1weight,cell=row×64+col,new,legacy,mirrors. Su lectura PID29968 LIVE16 mostró3143comparaciones/15errores y15 registros: todos cell0/ID, nuevo0/legacyFFFFFFFF, mirrors1..15. La copia del constructor recogió datos preliminares; después de recorrer16filas coinciden. v2-match-a-read/ram/mod y v2-runtime-check/nrm guardan el caso. No atribuir esa escritura a una instrucción exacta sin watchpoint.

ENSAYO ACTUAL V0.0.8 conserva CLG6 y CRD6 (32B: magic/version/resource/N/preparations/legacyFirst/newFirst/frame). prepare_native_candidates se ejecuta antes de los tres consumidores A1BC/B9BC/BF14; solo al primer uso con la asignacion registrada por el constructor, rango valido y COUNT2..64, copia low16×16 y marca ready. No exige la cabecera final: la primera llamada de IA ocurre antes de publicarla. finalize resetea ready.resource=0 para cada creacion, incluso reutilizando el puntero. No recopia en frames posteriores ni durante comparacion. CRD6 deja evidencia previa. Fixtures comprobaron que N1, puntero distinto y asignacion no inicializada impiden la copia; header0 con asignacion creada permite la primera copia; escrituras posteriores siguen detectables. V0.0.7 PID31876 tuvo4350comparaciones/1diferencia: frame4663,new0/legacyFFFFFFFF,mirrors1; preparacion recien4665. No validado; pruebas guardadas en native-candidates-v3-*. Esta V0.0.8 solo pasa a validada si las lecturas actuales dan cero diferencias, dos capturas coherentes y15bots movidos. Siguen16 actores.

Respaldo anterior: native-validated-floats64, SHA11b0dc7a...; 4834 comparaciones sin diferencias en VEC6/RN64/FLO4. A fue live16 y B posterior a la partida; 15 bots movidos y canarios intactos. El crash.log histórico no cambió y stderr estaba vacío. Recorders viejos conservados solo como historia; record_native_progress.py despacha según SHA del mod instalado.

Pendientes antes de 64 reales: otras tablas de participantes, máscaras, relaciones, filtros de proyectiles y actor pool. Auditoría actor pool: 774 grupos en 418 funciones; conservar tres hooks del port y resolver saltos indirectos y ramas externas. native-integration-call-audit.json NO prueba punteros nativos: .pdata puede terminar en un fragmento interno. No habilitar 64 mediante solo el contador del menú. No subagentes ni automatizaciones. Original Downloads/ROM intactos. Usuario autorizó terminar partidas y pidió ignorar artefactos gráficos. Lectura con --paused adjunta un debugger temporal y lo retira; sin WriteProcessMemory. Get-Process sandbox puede ocultar la instancia: usar require_escalated, comprobar exactPath y detener solo native-test antes de copiar NRM (archivo bloqueado).

HALLAZGO CRITICO DEL CARGADOR: el exe V0.1.5 tiene FuncEntry que apunta a ILT de MSVC, entradas E9 de 5 bytes. Runtime mods.cpp patch_func escribe 12 bytes (48B8 + puntero64 + FFE0), por lo que pisa dos ILT vecinas. Al reemplazar A1BC en ILT RVA42B8B, altera 42B90/42B95; el cargador llama42B95 desde RVA B3A45A y salta a heap no ejecutable. capture_native_boot_exception.py confirmó access_kind8, RIP==fault_address, Protect4, debugger retirado. No era una escritura a RAM N64: el crash logger llama «writing» a todo access_kind no cero, incluida ejecución8. Los ensayos init-only y skip-update arrancaron; el completo falló antes del heap hasta reparar este enlace.

fix_native_ilt_entries.py 1508A1BC cambió SOLO el puntero FuncEntry del exe portable en fileoffset1F3DFD0, 140042B8B→140A4A290, real prologue verificado; tres bytes distintos dentro de un campo64. Código ejecutable intacto. SHA original58b5348a...; reparado47fdda239e0be6aa22c8ce0b76730dc24b6c354bef084ca4b7423df563e8aef2. Backup exacto native-backups/ConkerRecomp-before-candidate-ilt-fix.exe y detalle native-candidate-ilt-fix.json. El NRM completo e072040ef39f96f2db3621f7cd010d2a6961221fcd265e8397a0cc6b99c547e0 ahora ARRANCA con esta reparación. No afirmar gameplay hasta capturas. Otras FuncEntry siguen apuntando a ILT: auditarlas antes de ampliar más reemplazos; no parchear todos los punteros a ciegas ni restaurar exe original manteniendo este NRM. Siempre detener el proceso propio antes de tocar su exe. Los dos fallos agregaron entradas a crash.log: ya no afirmar que sigue histórico sin cambios. stderr de candidates-ilt-fixed-launch-err.log vacío al arranque.

<!-- native-latest-pilot-end -->

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    path=ROOT/name;text=path.read_text(encoding='utf-8-sig')
    if '<!-- native-latest-pilot-end -->' in text:text=text.split('<!-- native-latest-pilot-end -->',1)[1].lstrip()
    path.write_text(note+text,encoding='utf-8')
print(json.dumps({'pid':report['pid'],'status':report['status'],'sha256':build['sha256']},indent=2))
