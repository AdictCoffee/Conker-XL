"""Checkpoint the corrected ranking pilot and retain its exact packages."""
from pathlib import Path
import hashlib,json,shutil
ROOT=Path(__file__).resolve().parent
a=json.loads((ROOT/'native-rankings-v2-match-a-read.json').read_text())['found'][0]
b=json.loads((ROOT/'native-rankings-v2-match-b-read.json').read_text())['found'][0]
assert a['paused_snapshot'] and b['paused_snapshot']
assert a['participants']==16 and a['native_rankings']['low16_matches']
for s in (a,b):
    assert s['native_rankings']['mismatch_frames']==0
    assert s['native_vectors']['mismatch_frames']==0
    assert s['diagnostics']['canaries']==['4d454d31','4d454d32']
    assert len(s['last_match_motion']['bots_moved'])==15
    assert s['last_match_motion']['distinct_last_states']==16
assert b['native_rankings']['comparison_frames']>a['native_rankings']['comparison_frames']
build=json.loads((ROOT/'native-rankings-build.json').read_text())
saved=ROOT/'native-validated-ranking64';saved.mkdir(exist_ok=True)
if not any(saved.glob('*.nrm')):
    for source in (ROOT/'native-test/mods').glob('*.nrm'):
        shutil.copy2(source,saved/source.name)
packages={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in saved.glob('*.nrm')}
assert packages['conker_participant_vectors.nrm']==build['sha256']
report={'status':'PASSED low16 runtime pilot, not64 participants',
    'build':build,'packages':packages,'active_pid':21600,'rdram_base':b['base'],
    'participants':16,'humans':1,'bots':15,'bots_moved':b['last_match_motion']['bots_moved'],
    'distinct_state_pointers':16,'ranking_comparisons':b['native_rankings']['comparison_frames'],
    'ranking_mismatches':0,'vector_mismatches':0,'paused_live_mirror_check':True,
    'live_snapshot':'native-rankings-v2-match-a-read.json',
    'post_match_snapshot':'native-rankings-v2-match-b-read.json',
    'post_match_current_participants':b['participants'],
    'post_match_movement_retained':True,'goal40':b['score_option18'],
    'construction_header_observed':hex(a['native_rankings']['reserved']),
    'initial_v1_failure':{'capture':'native-rankings-match-a/b-read.json',
        'reason':'Guard required finalized script header during initialization; mirror never ran.'},
    'limitations':['One coherent live snapshot, plus retained frame/motion data after match.',
        'High64 slots tested only in compiled MIPS fixtures; not64-person gameplay.',
        'Actor capacity, other banks, masks and projectile filters not yet widened.',
        'No HEIST/WAR native gameplay tests.']}
(ROOT/'native-rankings-runtime-check.json').write_text(json.dumps(report,indent=2)+'\n')
path=ROOT/'native-port-progress.json';progress=json.loads(path.read_text())
progress['active_test']=report;progress['ranking_runtime']=report
path.write_text(json.dumps(progress,indent=2)+'\n')
note='''## ULTIMO AVANCE - ranking64 nativo validado con16 (2026-10-08)

ACTIVO PID21600/base1A5D7B30000; misma copia portable native-test. participant_vectors v0.0.2 SHA3ce50d9e29e2de3984b8a4eb2dcb8830cb05ce215ea3b9e74e5c18789440101b + diagnostics integer11 SHA20401d... y numeric40 SHA04bc9... Tres paquetes exactos preservados native-validated-ranking64. native-rankings-runtime-check.json es prueba vigente. Usuario inicioRAPTOR; SIN pregunta pendiente.

RANKING64x64 y scratch ampliados: reemplazosBC20/BF14/B9BC; acumulados4325 frames comparados/0 diferencias. SnapshotA pausado frame4182,16/1/15,15bots movidos/16estados, matrizlow16x16coincide y flag/targets tambien. SnapshotB pausado frame8106 YA DESPUES de partida(N1), guarda4325 comparaciones sinfallos yMOV1 15bots/16estados. NO llamarlo dos snapshots live, ni afirmarmuerte/reaparicion observada. Matrizse reinicializoconrecurso801835B0 enmenu; contadorespersisten. Canarios MEM1/MEM2 intactos, goal40, crash.log historico3266B sin cambios y stderr vacio. Recursoscript partida801530C0. Copia de matriz se hizo3veces; cabecera durante inicializacion0, por eso guard2000/countfinal fallaba y ensayo v1(8a880d...) acumulaba966/2924 mismatches. V2 rangeguard la permite; no reparar matrices durante comparacion para ocultarfallos.

code_check --ranking PASSED:29 bancos/12 preservacionVM/36cells/6 direcciones de fila ejecutadas/canario y deteccionmismatch. Alta63 solo fixtures. Sigue16 reales, NO64 habilitados. Objetivo51/13; HEIST/WAR pendientes. Ultima version solo vectores(68AB...) tambien preservada native-validated-vectors64. ACTUAL historial inferior incluye notas stale PID20364/pregunta pendiente: sustituidaspor esta seccion.

Proximo: estructuras adicionales de IA y actorpool. Actor relocation audit774grupos/418 funciones;48indirect(inclJALR),4branchesexternos,3nativeinlinehooks. No desplegarrelocacionparcial. Recomp code_rewrites y nativohooksdebenconservarse. native-integration-call-audit.json es SOLO inspeccion incompleta, NO mapping callbacks probado: .pdata primerosrangos pueden serfragmentos delmismofunc; disasm desde mitad deinstruccion produce llamadasfalsas. No usarRVAs deesauditpara llamarfuncioneshasta verificar. Enumerar/leerprocesos conrequire_escalated; sandboxGetProcess puedeocultarlos. Detener instancia propiaANTESdecopiarNRM y usarErrorActionPreferenceStop. read_native_ram.py --paused detach correcto/resume probado. No debugger pendiente.

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    path=ROOT/name;text=path.read_text(encoding='utf-8-sig')
    if text.startswith('## ULTIMO AVANCE - ranking64'):
        text=text.split('## ESTADO VIGENTE NATIVO',1)[1]
        text='## ESTADO VIGENTE NATIVO'+text
    path.write_text(note+text,encoding='utf-8')
print(json.dumps({'participants':16,'ranking_comparisons':report['ranking_comparisons'],
    'mismatches':0,'packages':packages},indent=2))
