"""Checkpoint the installed two-channel relationship pilot and exact proof."""
from pathlib import Path
import json,hashlib,shutil
ROOT=Path(__file__).resolve().parent
build=json.loads((ROOT/'native-relations-build.json').read_text())
checks=json.loads((ROOT/'native-relations-code-check.json').read_text())
branches=json.loads((ROOT/'native-relations-branch-check.json').read_text())
boot=json.loads((ROOT/'native-relations-boot-read.json').read_text())
assert checks['result']=='PASSED'
assert branches['result']=='PASSED' and branches['tested_mod_sha256']==build['sha256']
packages={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'native-test/mods').glob('*.nrm')}
assert packages['conker_participant_vectors.nrm']==build['sha256']
repair=json.loads((ROOT/'native-relations-ilt-fix.json').read_text())
assert hashlib.sha256((ROOT/'native-test/ConkerRecomp.exe').read_bytes()).hexdigest()==repair['patched_sha256']
snapshots=[]
for letter in ('a','b'):
    path=ROOT/f'native-relations-match-{letter}-read.json'
    if path.exists():
        capture=json.loads(path.read_text())
        if capture['pid']==boot['pid']:snapshots.append({'file':path.name,'data':capture['found'][0]})
live=[s for s in snapshots if s['data']['participants']==16]
passed=len(snapshots)>=2 and bool(live) and all(
    s['data']['paused_snapshot'] and s['data']['diagnostics']['canaries']==['4d454d31','4d454d32'] and
    len(s['data']['last_match_motion']['bots_moved'])==15 and
    all(s['data'][key]['mismatch_frames']==0 and s['data'][key]['comparison_frames']>0
        for key in ('native_vectors','native_rankings','native_float_banks','native_candidates','native_relations'))
    for s in snapshots) and all(
    s['data']['native_relations']['low16_matches'] and s['data']['native_relations']['writes']>0 and
    s['data']['native_relations']['queries']>0 and
    all(s['data']['native_candidates']['low16_matches'].values()) and s['data']['native_rankings']['low16_matches'] and
    all(s['data']['native_vectors']['low16_matches'].values()) and
    all(s['data']['native_float_banks']['low16_matches'].values()) for s in live)
report={'status':'PASSED low16 pilot' if passed else 'Runtime checks incomplete or differences detected' if snapshots else 'Boot and compiled-code fixtures passed; gameplay pending',
    'pid':boot['pid'],'rdram_base':boot['found'][0]['base'],'build':build,'code_check':checks,'boot_check':boot['found'][0],
    'snapshots':snapshots,'branch_check':branches,'packages':packages,'participants_target':16,'participants64_enabled':False,
    'question_pending':not snapshots,'executable_ilt_repair':repair}
if passed:
    saved=ROOT/'native-validated-relations64';saved.mkdir(exist_ok=True)
    for p in (ROOT/'native-test/mods').glob('*.nrm'):shutil.copy2(p,saved/p.name)
(ROOT/'native-relations-runtime-check.json').write_text(json.dumps(report,indent=2)+'\n')
progress_path=ROOT/'native-port-progress.json';progress=json.loads(progress_path.read_text())
progress['active_test']=report;progress['relations_runtime']=report
progress_path.write_text(json.dumps(progress,indent=2)+'\n')
note=f'''## Ensayo vigente: dos canales de relaciones de64 (2026-10-08)

Estado: {report['status']}. PID {report['pid']}, RAM {report['rdram_base']}. Mod v0.0.9 SHA{build['sha256']}. Siguen16 participantes reales:1 humano y15bots. NO64 habilitados. RAPTOR objetivo40; balance futuro aproximadamente51cavernicolas/13dinosaurios. HEIST/WAR pendientes. Solicitud de partida: {'pendiente' if report['question_pending'] else 'respondida'}.

build_native_vectors.py --relations conserva los bancos previamente validados y añade REL6:48B cabecera+64filas×4u32=1072B. Cada fila tiene dos canales64bits. Ocho escrituras, cinco consultas y una copia de fila convertidas; cuatro funciones adicionales:89F9C/C1A4/C5B8/E89C. La escrituraC7DC del delay de JAL se ejecuta antes de la llamada preservando su orden y registros. Consultas conservan el valorpacked original para0..15 y flags por canal para columnas altas; las ramas originales y sus delays siguen en el codigo. Inicializador despues de las escrituras de89BC0 copia las16filas originales y limpia las48extras. Comparador porframe detecta diferencias sin recopia.

Fixtures de codigo compilado: {checks['relation_coordinate_write_cases']} operaciones de escritura y {checks['relation_coordinate_query_cases']} consultas sobre64×64; {checks['relation_assembled_wrapper_cases']} wrappers reales,64copias de fila, canario y escritura omitida detectable. Pruebas heredadas pasaron. No equivalen a una partida con64actores. Script-facing scalar aggregate C994 y cargas legacy de filas altas todavia pendientes.

Antes de instalar se corrigieron exclusivamente cuatro punteros FuncEntry que apuntaban a ILT de5B, donde el cargador escribe12B. Exe propio SHA{repair['patched_sha256']}; codigo ejecutable intacto,12bytes diferentes dentro de cuatro punteros64bits. native-relations-ilt-fix.json y native-backups/ConkerRecomp-before-relations-ilt-fix.exe conservan prueba y respaldo. El parcheA1BC anterior sigue. No restaurar exe original mientras se usa esteNRM. Original Downloads yROM intactos. Las23entradas actuales antiguas tambien tienen ILT: auditarlas antes de futuras ampliaciones; no mutarlas a ciegas. Audit read-only native-mod-ilt-audit.json conserva dos offsets ambiguos de otras tablas, sin escogerlos arbitrariamente.

Respaldo previo native-validated-candidates64: mod v0.0.8 SHAacc603c3b88ed5f9470d8483a1daa750b754284c80ea23b36b646ba77d7369c5. PID21616 A/B ambos live16,1159→1682 comparaciones y CERO diferencias VEC6/RN64/FLO4/CAN6;15bots movidos,16estados, MEM1/MEM2 intactos,stderr vacio. Preparacion one-time permitida antes de cabecera final corrigio la ultima diferencia. Report native-candidates-runtime-check.json. V0.0.7 fallido guardado native-candidates-v3-* (4350comparaciones/1diferencia), no validado.

Al responder el usuario tomar INMEDIATAMENTE A/B con read_native_ram.py {report['pid']} --paused, guardar archivos native-relations-match-a/b-read/ram/mod y ejecutar este recorder. Comprobar REL6 writes/queries>0, low16_matches, cero diferencias en todos los cinco bancos y movimiento/canarios. Si Bmenu, distinguir de live y usar contadores retenidos. MOV1 matches son segmentos, no partidas. Debug attach temporal se retira automaticamente; no escribir RAM. Enumerar/detener solo exe exacto native-test con require_escalated. Usuario autorizo terminar partidas. No pregunta aparte de iniciar piloto; no subagentes/automatizaciones.

Antes de64 reales faltan actorpool (774grupos/418funciones, tres hooks del port que conservar), tablas de participantes, mascaras, contactos y filtros de proyectiles, protocolo aggregate relaciones. Actorpool original25slots stride32C/base800CC2D0. No activar contador64 aisladamente. native-integration-call-audit.json es incompleto y no prueba punteros de callbacks.

<!-- native-latest-pilot-end -->

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    path=ROOT/name;text=path.read_text(encoding='utf-8-sig')
    if '<!-- native-latest-pilot-end -->' in text:text=text.split('<!-- native-latest-pilot-end -->',1)[1].lstrip()
    path.write_text(note+text,encoding='utf-8')
print(json.dumps({'pid':report['pid'],'status':report['status'],'sha256':build['sha256']},indent=2))
