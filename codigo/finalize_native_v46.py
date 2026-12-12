"""Freeze v46 and its exact code proofs without claiming live combat success."""
from pathlib import Path
import hashlib,json,shutil

R=Path(__file__).resolve().parent
B=R/'cbfd-native-source/mods/participant_vectors_roster64'
def read(name):return json.loads((R/name).read_text(encoding='utf-8-sig'))
build=read('native-roster64-build.json');run=read('native-roster64-run.json')
boot=read('native-roster64-v46-boot-exception.json')
snapshot=read('native-roster64-v46-boot-read.json')['found'][0]
entry=read('native-current-entry-audit.json')
checks=[p for p in R.glob('native-roster64-*-check.json') if p.name!='native-roster64-runtime-check.json']
assert len(checks)==21
for p in checks:
    data=json.loads(p.read_text())
    assert data.get('result',data.get('status'))=='PASSED',p
    assert build['sha256'] in [v for k,v in data.items() if 'sha256' in k],p
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(Path(build['mod']))==digest(R/'native-test/mods/conker_participant_vectors.nrm')==build['sha256']==run['mod_sha256']
assert boot['monitor_finished'] and boot['detach_ok'] and not boot['exceptions']
assert boot['pid']==run['pid'] and entry['mod_sha256']==build['sha256'] and not entry['short_entries']
assert snapshot['paused_snapshot'] and snapshot['participants']==1
assert snapshot['native_script_links']['canaries']==['564d4131','564d4132']
from native_roster64_support import combat_bounds
fixture=read('native-roster64-roster-check.json')['combat_bounds_fixture']
release=dict(version='0.0.46',mod_sha256=build['sha256'],executable_sha256=entry['executable_sha256'],
    compiled_proofs=21,code_reports=[p.name for p in checks],pid=run['pid'],ram_base=snapshot['base'],
    combat_bound_sites=[hex(p) for p in combat_bounds],combat_bounds_fixture=fixture,
    short_native_replacement_entries=0,boot_monitor_seconds=40,boot_exceptions=0,debugger_detached=True,
    v45_user_confirmed_red_raptor_radar=True,gameplay64_verified=False,
    remaining='Live v46 RAPTOR64 damage, reactions, AI crowds, score, map actors and repeated matches; HEIST/WAR later')
(R/'native-roster64-v46-release-validation.json').write_text(json.dumps(release,indent=2)+'\n')
notes='''# v46: recorridos de contactos y golpes

El usuario confirmó el radar rojo de los dinosaurios en v45, pero sigue sin poder
dañar muchos actores y ambos equipos se acumulan sin luchar. No está validada una
partida funcional de 64. La muestra v45 tenía 51 actores tipo1 y13 tipo31, canarios
VM64 intactos, prioridades/objetivos diversos y heap sin errores; ese registro no
demuestra que P1 pudiera dañar a todos los bots.

v46 cambia13 límites auditados de25 a77: selección de contacto150380C0 (6 sitios),
generación1505D6F0, candidatos1505DADC, despacho de reacciones150636F0, guardia de
índice1506C500, búsquedas1509EE58/150A06D0 y selección de impactos150E165C.
Todos son recorridos/validación de actores ya reemplazados, sin nuevos detours.
Se conserva el reparto51/13, objetivo40, etiquetas/P1 y las correcciones de v45.

21 informes de código PASSED para el mismo paquete. El nuevo fixture ejecuta la
geometría compilada de contactos con objetivos1/24/25/31/32/51/63/64/76; verifica
las reacciones pendientes de actores altos, búsquedas, selección de impactos y
el índice límite77. Usa callbacks explícitos para servicios externos; no simula
el daño final ni sustituye una partida real. Arranque40s sin excepciones y
debugger retirado. EXE sin cambios; originales Downloads intactos.

Pendiente: prueba real RAPTOR64, armas/bombas, daño, muerte/respawn, puntos,
acumulaciones, segunda partida y retorno a16. Se identificaron máscaras agregadas
de32 bits en el script y dos listas de8 entradas usadas por un setter de estado;
su semántica sigue en auditoría. No se modifican sin clasificar su propósito.
'''
(R/'PARCHES-v46.md').write_text(notes,encoding='utf-8')
D=R/'native-prepared-roster64-v46';D.mkdir(exist_ok=True)
files=[B/'mod.toml',B/'src/vectors.c',B/'src/vectors.s']
files += [B/'build'/n for n in ('conker_participant_vectors.nrm','mod_binary.bin','mod_syms.bin','mod.elf','mod.map','mod.json')]
files += [R/n for n in ('build_native_vectors.py','native-roster64-build.json','native-current-entry-audit.json',
    'native-roster64-v46-release-validation.json','native-roster64-v46-proof-run.json',
    'native-roster64-v46-boot-read.json','native-roster64-v46-boot-exception.json',
    'native-script-participant-audit.json','native-onebased-actor-refs.json','native-onebased-dispatch-audit.json',
    'native-roster64-v45-visible-capture-analysis.json','native-roster64-v45-visible-exception.json',
    'PARCHES-v46.md','install_native_roster64.ps1','run_roster64_proofs.py','mips_test_cpu.py',
    'read_native_ram.py','native_capture_failure.py','finalize_native_v46.py','analyze_roster64_capture.py')]
files += list(R.glob('native*support.py'))+list(R.glob('check_native*.py'))+checks
for p in files:
    assert p.exists(),p
    shutil.copy2(p,D/p.name)
state=f'''## Estado vigente: v46 abierta; combate64 pendiente (2026-10-09)

Usuario está fuera del PC y autorizó seguir corrigiendo. No hay pregunta pendiente.
Prueba v45: confirmó dinosaurios rojos en radar; siguen grupos acumulados sin
luchar y muchos actores no reciben daño de P1. No64 funcionales validados.

v46 instalada/visible en copia propia: PID{run['pid']}, RAMbase{snapshot['base']}.
FrontendCOUNT1. Monitor boot40s terminado sin excepciones, detach_ok=true;
no debugger conectado. Modv0.0.46 SHA{build['sha256']}.
EXE SHA{entry['executable_sha256']}, sin nuevos cambios.
21 informes PASSED con el mismo paquete; auditoría sin entradas cortas.

13 instrucciones adicionales25→77: seis caminos selección150380C0; contacto
1505D754; candidato1505DD58; reacción pendiente15063994; guardia1506C500;
búsquedas1509EE58/150A06D0; impacto150E165C. No son IDs de armas/acciones.
Fixture compilado de geometría visita objetivos altos incluidos51/63/76,
procesa reacciones, búsquedas y guardia77. Servicios externos mediante callbacks
explícitos: NO daño real validado. Ver check_native_combat_bounds.py.

v45-visible300s sin excepciones/detachtrue; capturas0/2/8/20s conservadas,
64 participantes1×51/31×13, radar328 byte3/1; no ausencia de actores demostrada.
VM64patches1/refusals0, canarios intactos, operandos40/2044/2045/2046/2041.
Heap20s sin errores,4.61MB libres. Salud cambió en algunos raptors, pero no
contradice que P1 no pudiera golpearlos. Prioridades/objetivos variados.

Pendiente auditoría: agregadoresource14 es máscara de participantes32bits;
resourceE60 es máscara de EQUIPOS, no expandir. resource208C empaqueta relaciones
en dos mitades16bits. Arrays2430/2450 tienen8 entradas y se indexan con conteos
51/13; setter prop31→150986C4→15085410 guarda state11B byte. Propósito aún sin
clasificar: NO reciclarlos ni tratarlos como IDs de modelo/control sin evidencia.
Auditoría legible native-raptor-script-readable.txt.

Al regresar: comprobar PID actual/RAMbase; preparar monitor --auto64 ANTES de
solicitar RAPTOR TOTAL64 (51/13), observar armas, daño a actores altos, muerte,
respawn, puntos y grupos. Capturas automáticas0/2/8/20s. NO read --paused con
monitor conectado. Retirar debugger antes de reiniciar. Dos partidas y control16.
Archivo native-prepared-roster64-v46, PARCHES-v46.md/release-validation.json.
Originales Downloads intactos. HEIST/WAR/128 pendientes; no saltar a128.

---

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    p=R/name;old=p.read_text(encoding='utf-8-sig').replace('## Estado vigente:','## Histórico:')
    p.write_text(state+old,encoding='utf-8')
print(json.dumps({k:v for k,v in release.items() if k not in ('combat_bounds_fixture','code_reports')},indent=2))
