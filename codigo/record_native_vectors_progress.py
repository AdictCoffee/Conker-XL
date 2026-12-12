"""Preserve the verified native vectors pilot without replacing older evidence."""
from pathlib import Path
import hashlib, json, shutil

ROOT = Path(__file__).resolve().parent
capture = json.loads((ROOT / 'native-vectors-paused-d-read.json').read_text())['found'][0]
vectors = capture['native_vectors']
assert capture['paused_snapshot'] and vectors['capacity'] == 64
assert vectors['participants'] == 16 and vectors['mismatch_frames'] == 0
assert all(vectors['low16_matches'].values())
match = json.loads((ROOT / 'native-match-inspection.json').read_text())
assert len(match['bots_moved']) == 15 and match['distinct_state_pointers'] == 16
saved = ROOT / 'native-validated-vectors64'
saved.mkdir(exist_ok=True)
packages = {}
for source in saved.glob('*.nrm'):
    packages[source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
assert len(packages) == 3
assert packages['conker_participant_vectors.nrm'] == json.loads((ROOT / 'native-vectors-build.json').read_text())['sha256']
runtime = {
    'status': 'Passed low16 native runtime pilot; not64 participants',
    'capture': 'native-vectors-paused-d-read.json',
    'snapshot_pid': 34172, 'snapshot_rdram_base': capture['base'],
    'active_process_now': None,
    'process_status': 'PID34172 was stopped explicitly to load the next trial; no new crash log or stderr. Sandboxed process enumeration was incomplete.',
    'participants': 16, 'humans': 1, 'bots': 15,
    'bots_moved': match['bots_moved'], 'distinct_state_pointers': 16,
    'vectors': vectors, 'paused_snapshot': True,
    'frames': capture['diagnostics']['frames'],
    'canaries': capture['diagnostics']['canaries'],
    'goal40': capture['score_option18'],
    'packages': packages,
    'limitations': ['High slots tested only in compiled MIPS fixtures, not real gameplay.',
                    'Actor pool, masks, relations and projectile filters still need expansion.',
                    'HEIST and WAR have not been tested in the native port.']
}
(ROOT / 'native-vectors-runtime-check.json').write_text(json.dumps(runtime, indent=2) + '\n')
path = ROOT / 'native-port-progress.json'
report = json.loads(path.read_text())
boot = json.loads((ROOT / 'native-rankings-boot-read.json').read_text())
report['active_test'] = {'pid': boot['pid'], 'profile': 'vectors64-ranking64-low16',
    'boot_check': boot['found'][0], 'build': json.loads((ROOT / 'native-rankings-build.json').read_text()),
    'gameplay_status': 'Awaiting user RAPTOR start; not verified yet'}
report['vectors_runtime'] = runtime
report['latest_checkpoint'] = '2026-10-08'
report['participants'] = 16
report['limitations'] = runtime['limitations']
path.write_text(json.dumps(report, indent=2) + '\n')
block = '''## ESTADO VIGENTE NATIVO - bancos de IA de64 comprobados con16 actores (2026-10-08)

Este bloque sustituye los estados historicos inferiores. Objetivo RAPTOR/HEIST/WAR:64, luego evaluar128/256/512/1024. SIGUEN16 participantes reales:1 humano/15 bots,8/8 equipos. NO64 habilitados. Balance previsto~51 cavernicolas/13 dinosaurios incluyendo P1. Ignorar artefactos graficos. Usuario autorizo autonomia y terminar partidas. No subagentes ni automatizaciones. No pregunta pendiente.

Port sciaschi/CBFD-Recompiled V0.1.5 commit5ea55d149eef2ff1ea36718013025c5e67619db9. Downloads y ROM USA originales intactos. Solo copia portable native-test/ConkerRecomp.exe. Ultimo piloto34172/base206B6240000 detenido explicitamente al cargar siguiente ensayo. Enumeracion Get-Process sandbox NO fiable: parecia cerrado, pero escalation encontro instancia activa. No inferir salida/crash por ausencia en sandbox. stderr vacio y crash.log historico3266B/2026-10-07 12:53:45 sin cambios. Arranque CLI --seconds7200 probado. Verificar procesos con require_escalated y no reutilizarPID sin comprobar.

ACTIVO nuevo ensayo PID20364/base280448E0000: matriz64x64 y scratch64 adicionales en el mod participant_vectors version0.0.2, SHA8a880d3054dd50a42b2cd12d07fcf82586fa573459c3a79ed57a83bc850d9caa. Mismos diagnostics/numeric40. native-rankings-boot-read.json comprobo frame265/canarios y marcadoresVEC6/RN64 cargados; N1 durante arranque, gameplay TODAVIA NO VALIDADO. Pregunta async PENDIENTE: iniciarRAPTOR max16/goal40 y avisar. Al responder tomar lectura --paused inmediatamente, guardarA/B, comprobar ranking/vector mismatches, movimiento y canarios. RN64 incluye capacity64,resource,N,init,mirrors,comparisons,mismatches,4096byte cells; lector ya parsea. Mod replacementsBC20/BF14 adicionales aB9BC/vectores, hooksdiagnostico compatibles en arranque. check_native_vectors.py --ranking paso29 bancos/12 preservacionVM/36cells/6 calculos reales de filas +canario/deteccionmismatch. Compilacion NO prueba gameplay. Copia original vector68AB preservada para rollback; nunca sobrescribir native-validated-vectors64 con ensayo nuevo. Al copiar paquetes detener proceso ANTES deCopy-Item (archivoNRM lock); usar ErrorActionPreferenceStop.

PILOTO VALIDADO: tres mods conservados native-validated-vectors64: diagnostics integer11 SHA20401d0345b06b81b75b69c9eda03b3363707bf826c1631957113ab71fd87ef3; numeric40 SHA04bc9f2cbcde615168fee53ac69288e303cc910705c8b3a0470b8617be1dc8c8; participant_vectors SHA68ab2f56e96ed603e5015f5c8e71badd861b284ea84c60e5b06e8fee57c5191c. build_native_vectors.py compila MIPS2 real y conserva16 actores; check_native_vectors.py paso29 casos de bancos y12 de preservacion de registros VM. No juego simulado completo en esos fixtures.

Capturas A/B:3328->3716frames,15 bots movidos,16 estados distintos, recurso8017EC80 estable. Comparaciones internas0 errores. Comparacion externa entre RAM/mod leidos por separado puede ser incoherente mientras corre: NO asumir escrituras perdidas por eso. Captura PAUSADA D coherente: frame7119,4521 comparaciones/0 fallos, ambas copias bajas16 coinciden;70789 escrituras VM,171197 lecturas VM,122 escrituras directas. Capacidad64, N16. MEM1/MEM2 intactos. native-vectors-runtime-check.json y native-vectors-paused-d-read.json son las pruebas. Captura C NO validada: primer detach falloERROR5; D usa pausa corregida y detach correcto. No depurador conectado actualmente.

ESCRITOR REAL IDENTIFICADO: native-vm-store-watch-first.json/native-vm-writer-findings.json prueban24 watchpoints (20 flag/4 target), misma instruccion VM SW en150ADEF0, funcion150ADEE4. Lectura150ADED8/func150ADED0. Cabecera recurso2001, no siempre200F: antiguo diagnostico exige200F y solo observaultimo bot, explica por que no identificaba cambios phase1. Nuevo mod valida(high&F000)==2000 +count correcto. Reemplaza5 funciones directas A6FC/B3F8/B9BC/D850/DC24 y2 opcodes VM. No hook al interprete setjmp/longjmp original. Loader rechaza import tail J externo; correccion usaJAL func150ADBC4 seguidoJRRA (continuacion restaura frame/RA originales). Probar stress futuro; no64 afirmados.

RAPTOR40 y menu numerico/P1 funcionan y usuario confirmo victoria40. IA header+0C=20 no modificado. Historial de primer piloto: golpes/muerte/reaparicion sin caidas. No prueba especifica de muerte/reaparicion prolongada del nuevo mod por usuario. MOV1 cuenta segmentos validos, no partidas.

SIGUIENTE: ampliar actor pool y demas estructuras nativas con ensayos16 primero; luego constructor64/balance51:13, mascaras y filtros proyectiles. audit_native_actor_pool.py/native-actor-pool-audit.json:774 grupos de literales en418 funciones,48 con saltosindirectos(inclJALR),4 conbranches externos,3 conhooksnativos:1502CCFC/15126378/15186794. CFG actor inventory/kernel y antiguos pilotos N64 disponibles. Native host interpolation.cpp usa object indexr5&FFFF, no literal800CC2D0; mouse_camera.cpp usa puntero camera800DBFF0, tampoco literalpool. Esto NO prueba compatibilidad completa: conservar hooks/instruction patches de conker.toml al reemplazar funciones. Recomp code_rewrites.txt debe aplicarse (retornos noestandar convertidos), host overlays.cpp tambien lo hace. No reutilizar direcciones804x de N64 para BSS nativo sin reservar. Actor base actual800CC2D0/stride32C,25 espacios generales.

read_native_ram.py por defecto solo query/read; --paused usa attach temporal hasta breakpoint inicial, snapshot coherente y detach. native_watch_writes.py watches hardware temporales con restauracion, sin escribir RAM/codigo guest. Leer/escribir registros debugger no es control UI. Herramientas requieren require_escalated, auto-review ya acepto; ninguna accion rechazada. Guardar/copiar snapshots solo si LASTEXITCODE0. native_host_symbols.py resuelveILT y5518 funciones guest,4593 unwindexactos.

Compilador Zig0.15.2 -mcpu=mips2/ld.lld/RecompModTool disponibles. NoVS/host reconstruido. --headless falla tambien baseline, no usar como validacion. UI input automatizado no funciona; pedir solo inicio deRAPTOR tras comprobar arranque. Contexto computer-use skill aplica si se controla UI; no SendKeys/Win32 UI. No procesos ajenos cerrar.

Historia N64 debajo intacta: ranking64-v1 ultima low16 coherente. vectors64-v1 N64 NO validado (faltaba VM writer); version nativa nueva SI coincidelow16. No trasladar parches N64 blindamente ni confundir tablas64 con64 bots.

<!-- native-current-end -->

'''
for name in ('ACTUAL.md', 'SIGUIENTE-64.md'):
    path = ROOT / name
    history = path.read_text(encoding='utf-8-sig')
    if '<!-- native-current-end -->' in history:
        history = history.split('<!-- native-current-end -->', 1)[1].lstrip()
    path.write_text(block + history, encoding='utf-8')
print(json.dumps({'saved_packages': packages, 'comparison_frames': vectors['comparison_frames'],
                  'mismatch_frames': vectors['mismatch_frames'], 'participants': 16}, indent=2))
