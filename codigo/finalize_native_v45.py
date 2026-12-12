"""Freeze the reviewed package and the exact checks for continuation."""
from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parent;B=R/'cbfd-native-source/mods/participant_vectors_roster64'
build=json.loads((R/'native-roster64-build.json').read_text())
run=json.loads((R/'native-roster64-run.json').read_text(encoding='utf-8-sig'))
boot=json.loads((R/'native-roster64-v45-final-boot-exception.json').read_text())
read=json.loads((R/'native-roster64-v45-final-boot-read.json').read_text(encoding='utf-8-sig'))['found'][0]
entry=json.loads((R/'native-current-entry-audit.json').read_text())
checks=[p for p in R.glob('native-roster64-*-check.json') if p.name!='native-roster64-runtime-check.json']
assert len(checks)==21
for p in checks:
    j=json.loads(p.read_text());assert j.get('result',j.get('status'))=='PASSED'
    assert build['sha256'] in [v for k,v in j.items() if 'sha256' in k]
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert digest(Path(build['mod']))==digest(R/'native-test/mods/conker_participant_vectors.nrm')==build['sha256']==run['mod_sha256']
assert boot['monitor_finished'] and boot['detach_ok'] and not boot['exceptions']
assert boot['pid']==run['pid'] and not entry['short_entries'] and entry['mod_sha256']==build['sha256']
assert read['paused_snapshot'] and read['participants']==1
assert read['native_script_links']['canaries']==['564d4131','564d4132']
roster=json.loads((R/'native-roster64-roster-check.json').read_text())
release=dict(version='0.0.45',mod_sha256=build['sha256'],executable_sha256=entry['executable_sha256'],
    compiled_proofs=21,code_reports=[p.name for p in checks],pid=run['pid'],ram_base=read['base'],
    script_byte_operands=5,native_bound_sites=['0x15093784','0x1509483c','0x15082b64'],
    new_script_bank='VM64',script_fixture=roster['script_links_fixture'],radar_fixture=roster['radar_bounds_fixture'],
    short_native_replacement_entries=0,boot_monitor_seconds=35,boot_exceptions=0,debugger_detached=True,
    gameplay64_verified=False,remaining='RAPTOR64 damage, radar, scoring, map actors, crowds and repeated matches; HEIST/WAR later')
(R/'native-roster64-v45-release-validation.json').write_text(json.dumps(release,indent=2)+'\n')
D=R/'native-prepared-roster64-v45';D.mkdir(exist_ok=True)
files=[B/'mod.toml',B/'src/vectors.c',B/'src/vectors.s']
files += [B/'build'/n for n in ('conker_participant_vectors.nrm','mod_binary.bin','mod_syms.bin','mod.elf','mod.map','mod.json')]
files += [R/n for n in ('build_native_vectors.py','native-roster64-build.json','native-current-entry-audit.json',
    'native-roster64-v45-release-validation.json','native-roster64-v45-final-proof-run.json',
    'native-script-participant-audit.json','native-onebased-actor-refs.json','native-onebased-dispatch-audit.json',
    'PARCHES-v45.md','install_native_roster64.ps1','run_roster64_proofs.py','mips_test_cpu.py',
    'read_native_ram.py','native_capture_failure.py','finalize_native_v45.py')]
files += list(R.glob('native*support.py'))+list(R.glob('check_native*.py'))+checks
for p in files:
    assert p.exists(),p
    shutil.copy2(p,D/p.name)
state=f'''## Estado vigente: v45 instalada; arranque comprobado, partida64 pendiente (2026-10-09)

Usuario está fuera del PC y autorizó aplicar arreglos seguros. No hay pregunta pendiente.
La copia propia está abierta en frontend, PID{run['pid']}, RAMbase{read['base']}.
Monitor v45-final-boot35s terminado sin excepciones, detach_ok=true; no debugger conectado.
**NO64 funcionales validados**. Reparto51/13, números/P1 y objetivo40. HEIST/WAR/128 pendientes.

Modv0.0.45 SHA{build['sha256']}; EXE SHA{entry['executable_sha256']}.
21 comprobaciones PASSED con ese paquete, run v45-final. Se añadió después al mismo
roster-check una prueba de búsqueda real de actores que también pasó, sin cambiar el paquete.
955 imports,51 dispatches/824 rutas; auditoría de entradas cortas: cero.

v44-live300s:64 registros, actores1×51/31×13, movimiento en todos; heap803 nodos sin
errores,4.78MB libres. Usuario observó grupos acumulados, todos los puntos verdes,
bebé de cinemática, score0/0 y dificultad para dañar raptors. No excepción capturada;
última lectura v44-before-upgrade ya frontendCOUNT1. WB1C es elegibilidad, no equipo:
E64 sí era0×51/2×13. No atribuir fallos al reparto sin pruebas.

v45: radar15093784/1509483C límite25→77; antes no visitaba raptors51..63. Conserva
actor328=1/red. Sentinel de asignación15082B64 pasa25→77. Tres instrucciones
comprobadas, funciones ya reemplazadas: no nuevos detours nativos.

Script10BE code49BA/data4AE0: cuatro referencias inmediatas2011/2014/2015/2016
seguían apuntando a bots tras mover los objetos map16..27 a64..75. Se ajustan a
2041/2044/2045/2046 conCOUNT64. Límite init+76 pasa16→max(16,COUNT), conserva
los12 stores originales por participante.20D0 se aísla en VM64 para no pisar2110.
Los5 operandos cambian10bytes total; se validan instrucciones/header/resource,
displacement coherente antes de escribir. Se restauran para nueva partida16.
S0 se pasa como cuarto argumento desde wrapper150ADEE4; intérprete nativo intacto,
registros/HI/LO/saltos comprobados. No mutación genérica de constantes del script.
Fixtures768 stores,12 escenarios deCOUNT, restauración64→16, rechazo transaccional,
lookup físico mapa65/68/69/70, radar índices51/63 y sentinel77; emisióngfx no simulada.

read_native_ram decodifica VM64, canarios564D4131/32 y los5 operandos; frontend
patches0/resource0 es esperado. Capturas y diagnóstico de v44 conservados. Paquete,
fuentes/mapas/supports/checks en native-prepared-roster64-v45; v44 también conservada.
Resumen PARCHES-v45.md/release-validation.json. Downloads originales intactos.

Al volver: confirmar PID/proceso; iniciar monitor --auto64 ANTES de probar RAPTOR64
para capturar0/2/8/20s automáticamente. No read --paused con monitor conectado.
Comprobar VM64patches>=1/refusals0/operandos40/2044/2045/2046/2041, extra defaults,
radar rojo, daño/bombas/muerte/respawn, score y bebé, dos partidas seguidas y luego16.
Las correcciones no prueban que el combate/puntos/grupos estén resueltos en vivo.
No parchear E1C como64: su índice es equipo0..3, no participante. Máscaras agregadas
VMresource14/18 siguen32bits y requieren adaptar semántica si las capturas lo justifican.
Mantener13F physical_id y65 owner1-based. Retirar monitor/detach antes de reiniciar.

---

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    p=R/name;old=p.read_text(encoding='utf-8-sig').replace('## Estado vigente:','## Histórico:')
    p.write_text(state+old,encoding='utf-8')
print(json.dumps({k:v for k,v in release.items() if k not in ('script_fixture','radar_fixture','code_reports')},indent=2))
