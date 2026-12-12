"""Preserve the prepared build, exact checks and current continuation state."""
from pathlib import Path
import json,hashlib,shutil
R=Path(__file__).resolve().parent;B=R/'cbfd-native-source/mods/participant_vectors_roster64'
build=json.loads((R/'native-roster64-build.json').read_text())
run=json.loads((R/'native-roster64-run.json').read_text(encoding='utf-8-sig'))
entry=json.loads((R/'native-current-entry-audit.json').read_text())
fix=json.loads((R/'native-owner-entry-fix.json').read_text())
boot=json.loads((R/'native-roster64-v44-fixed-boot-exception.json').read_text())
proofs=[p for p in R.glob('native-roster64-*-check.json') if p.name!='native-roster64-runtime-check.json']
assert len(proofs)==21 and run['pid']==0 and not run['gameplay_verified']
assert not entry['short_entries'] and not boot['exceptions'] and boot['detach_ok'] and boot['monitor_finished']
for path in proofs:
    report=json.loads(path.read_text())
    assert report.get('result',report.get('status'))=='PASSED'
    assert build['sha256'] in [v for k,v in report.items() if 'sha256' in k]
first=json.loads((R/'native-roster64-v44-fixed-boot-read.json').read_text(encoding='utf-8-sig'))['found'][0]
later=json.loads((R/'native-roster64-v44-fixed-boot-later-read.json').read_text(encoding='utf-8-sig'))['found'][0]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
exe_hash=digest(R/'native-test/ConkerRecomp.exe')
assert exe_hash==fix['patched_sha256']==entry['executable_sha256']
assert digest(Path(build['mod']))==digest(R/'native-test/mods/conker_participant_vectors.nrm')==build['sha256']
bank_keys=('native_script_roles','native_script_timers','native_script_participants','native_object_kinds')
for data in (first,later):
    assert data['paused_snapshot'] and data['participants']==1
    for key in bank_keys:
        assert data[key]['capacity']==64 and all(int(v,16)!=0 for v in data[key]['canaries'])
release=dict(version='0.0.44',mod_sha256=build['sha256'],executable_sha256=exe_hash,
    compiled_proofs=21,code_reports=[p.name for p in proofs],short_native_replacement_entries=0,
    boot_monitor_seconds=45,boot_exceptions=0,monitor_detached=True,
    new_banks_loaded=list(bank_keys),game_closed=True,gameplay64_verified=False,
    variants={'v42':digest(R/'native-prepared-roster64-v42/conker_participant_vectors.nrm'),
              'v43':digest(R/'native-prepared-roster64-v43/conker_participant_vectors.nrm')},
    remaining='RAPTOR64 live gameplay, both teams, weapons, damage/death/respawn, consecutive matches; HEIST/WAR later')
(R/'native-roster64-v44-release-validation.json').write_text(json.dumps(release,indent=2)+'\n')
D=R/'native-prepared-roster64-v44';D.mkdir(exist_ok=True)
files=[B/'mod.toml',B/'src/vectors.c',B/'src/vectors.s']
files += [B/'build'/n for n in ('conker_participant_vectors.nrm','mod_binary.bin','mod_syms.bin','mod.elf','mod.map','mod.json')]
files += [R/n for n in ('build_native_vectors.py','native-roster64-build.json','native-roster64-v44-release-validation.json',
 'native-owner-entry-fix.json','native-current-entry-audit.json','native-roster64-v44-host-fixed-proof-run.json',
 'native-onebased-actor-refs.json','native-onebased-dispatch-audit.json','native-script-participant-audit.json',
 'PARCHES-v44.md','install_native_roster64.ps1')]
files += list(R.glob('native*support.py'))+list(R.glob('check_native*.py'))+proofs
for p in files:
    if p.exists():shutil.copy2(p,D/p.name)
state=f'''## Estado vigente: v44 instalada, juego cerrado; prueba64 pendiente (2026-10-09)

Usuario pidió aplicar arreglos seguros mientras duerme y probar al volver. No hay preguntaasync pendiente, proceso activo ni debugger conectado. native-roster64-run.json PID0/state Installed; game closed for later testing. **NO64 funcionales validados**. RAPTOR51/13, menúTOTAL64/P1, objetivo40. OriginalesDownloads/ROM intactos. HEIST/WAR/128 pendientes.

Modv0.0.44 SHA{build['sha256']}. EXE nuevo SHA{exe_hash}; bridge sigue604fd69de072120260ea75c4a9f8f5b0e65d5fbc0763c87431808426b6f10110, numeric64 SHA9c855cfe035d0bd0c8889743c871574c8c60eaf68d38a47f47271cf1814ef66c. Las21proofs PASSED con el mismo mod (run v44-host-fixed). 955 imports resueltos. native-current-entry-audit.json: cero entradas cortas entre los replacements. Resumen y checks en native-roster64-v44-release-validation.json y PARCHES-v44.md.

v41: usuario vio dinosaurios/conducta extraña y crasheo. Heap físico1422 nodos, errores[], libres4594992/largest4262964; timers aislados habían corregido la ruptura anterior. Captura v41-live revela AV en15084044/LBU150840C8, descriptor1: actor71(kind38/projectil), owner byte65=45 (1-based), acceso viejo800CC0E8+45*812=800D4FA4. Destino correcto pool+(45-1)*812+144; poolv41=810D0F50. Ocho bases pre-array faltaban; NO mover los349globals escalares próximos.

v42 corrige esos ocho pares HI/LO (-812+field) y agrega seis cuerpos de funciones, más switch151C9C30 (51 switches/824 rutas en total). native_actor_onebased_support.py/check_native_actor_onebased.py:64 recorridos propietarios1/16/24/25/32/45/64/77; owner0 conserva modelo propio. Branch-delays siguen de una instrucción. native-onebased-actor-refs.json y dispatcher audit preservados.

v43 aísla9 bancos de scripts2110..2310 (SP64v1,64/banco); los índices participant resource+4 o loopCOUNT alcanzan64 y2310[16] invade2350 payload. Valores extra2110/2190/2250=-1; otros0. Mirrorlow16, invalida al crear partida incluso si el recurso reutiliza dirección. Fixture576 casos y reproducción retail2310->2350, vecinos/código preservados. native_script_participant_support.py/check_native_script_participants.py. EXCLUIDOS2090/map,20D0 initialization fijo16 sin otro acceso,2350 payload y tablas de armas.

v44 amplía FF0 a64 para consultas participantindex; conserva32 entradas originales y EA4/objectcount. native_object_kind_support.py/check_native_object_kinds.py redirige3 sitios nativosAB2C/DAA8/DD38 +VM. AB2C storezero delayJAL se completa antes del callee; DD38 branch prueba condición antes de helper. 64 casos entreVM/nativo,20 wrappers/GPR/SP/HI/LO,ambas rutascondicionales y fallback16/otrosmodos probados.

Primer bootv44 con EXE anterior registró ejecución inválida anónima; captura posterior sinAV no prueba causaexacta. Audit independiente detectó7 FuncEntry en ILT5-byte (seis nuevos owners +1508DA1C), vulnerables a detour12-byte que usa mods.cpp558..577. fix_native_owner_entry_thunks.py verifica exactSHA/rows/E9/prologues/unwind y cambia sólo21 bytes en7 punteros de tabla. Código EXE intacto; backup native-backups/ConkerRecomp-before-owner-entry-fix.exe (SHAc689...). native-owner-entry-fix.json y plan preservados. NO afirmar stack raíz del primer boot demostrado. Con EXE corregido, PID15732/RAM273fc8d0000: dos lecturas pausadas frontend COUNT1, SC/SR/SP/OK64 guardas cargadas. Monitor v44-fixed-boot45s sinexcepciones/detachtrue. Cerrado luego con installer-InstallOnly.

Archivos: native-failed-roster64-v41 (incluye NRM correcta build/, fuentes, mapas y21checks). native-prepared-roster64-v42/v43 guardan respectivosNRM/bin/maps/sourcescompiladas/checks; v44 guarda paquete/fuentes/supports/21checks. No confundir snapshots pre64 con proofgameplay. v40 archive NO teníaNRM, pero fuentes/binary/map conservados. Rollback16 native-validated-contact-scan.

Al volver usuario: instalar/abrir .\\install_native_roster64.ps1 (verifica nuevos hashes). Leer boot/RAMbase actual, iniciar monitorANTES de solicitar RAPTOR64; no reutilizar15732. Capturar escenario enseguida, luego daño/bombas/muerte/respawn y segunda partida. Monitor native_capture_failure.py acepta duración/fase ycapture.request; no --paused mientrasmonitor activo. Al finalizar comprobardetach/DRrestore. read_native_ram.py decodifica SP64/OK64 conlow16/low32mirrors. Cambiosprecisos a E1C o máscaras locales VM aún requierenclasificarsemántica; noexpandir indiscriminadamente. Revisar FF0 originalobjectlogic en vivo. Mantener13F physicalindex original,65 owner1-based; nointercambiar.

---

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    p=R/name;old=p.read_text(encoding='utf-8-sig').replace('## Estado vigente:','## Histórico:')
    p.write_text(state+old,encoding='utf-8')
print(json.dumps(release,indent=2))
