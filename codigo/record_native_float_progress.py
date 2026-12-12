"""Checkpoint the latest float-bank pilot, distinguishing boot from gameplay."""
from pathlib import Path
import hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parent
FULL_INIT='--float-init' in sys.argv
prefix='native-float-init' if FULL_INIT else 'native-float-banks'
build=json.loads((ROOT/(prefix+'-build.json')).read_text())
checks=json.loads((ROOT/(prefix+'-code-check.json')).read_text())
boot=json.loads((ROOT/'native-float-banks-boot-read.json').read_text())
assert checks['result']=='PASSED'
packages={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'native-test/mods').glob('*.nrm')}
assert packages['conker_participant_vectors.nrm']==build['sha256']
snapshots=[]
for name in ('native-float-banks-match-a-read.json','native-float-banks-match-b-read.json'):
    path=ROOT/name
    if path.exists():
        capture=json.loads(path.read_text())
        if capture['pid']==boot['pid']:snapshots.append({'file':name,'data':capture['found'][0]})
passed=False
if snapshots:
    live=[s for s in snapshots if s['data']['participants']==16]
    passed=bool(live) and len(snapshots)>=2 and all(s['data']['paused_snapshot'] and
        s['data']['native_vectors']['mismatch_frames']==0 and
        s['data']['native_rankings']['mismatch_frames']==0 and
        s['data']['native_float_banks']['mismatch_frames']==0 and
        s['data']['native_float_banks']['comparison_frames']>0 and
        s['data']['diagnostics']['canaries']==['4d454d31','4d454d32'] and
        len(s['data']['last_match_motion']['bots_moved'])==15 for s in snapshots) and all(
        len(s['data']['native_float_banks'].get('low16_matches',{}))==4 and
        all(s['data']['native_float_banks']['low16_matches'].values()) and
        all(s['data']['native_vectors']['low16_matches'].values()) and
        s['data']['native_rankings']['low16_matches'] and
        s['data']['native_float_banks']['direct_stores']>0 and
        s['data']['native_float_banks']['direct_reads']>0 for s in live)
if passed:
    saved=ROOT/'native-validated-floats64';saved.mkdir(exist_ok=True)
    for source in (ROOT/'native-test/mods').glob('*.nrm'):shutil.copy2(source,saved/source.name)
report={'status':'PASSED low16 pilot' if passed else 'Gameplay pending or incomplete; boot and compiled-code fixtures passed',
    'pid':boot['pid'],'rdram_base':boot['found'][0]['base'],'build':build,'code_check':checks,
    'boot_check':boot['found'][0],'snapshots':snapshots,'packages':packages,
    'participants_target':16,'participants64_enabled':False,
    'question_pending':False,
    'remaining':['Actor pool and other tables, masks, relations and projectile filters.',
        'Early float-bank initialization and other participant tables require audit before64.' if FULL_INIT else 'Inner float initializer remains16-slot retail and needs replacement before enabling64.',
        'No HEIST or WAR native gameplay tests.']}
(ROOT/(prefix+'-runtime-check.json')).write_text(json.dumps(report,indent=2)+'\n')
path=ROOT/'native-port-progress.json';progress=json.loads(path.read_text())
progress['active_test']=report;progress['float_banks_runtime']=report
path.write_text(json.dumps(progress,indent=2)+'\n')
note=f'''## ULTIMO ENSAYO NATIVO - cuatro bancos64, aun16 participantes (2026-10-08)

Constructor flotante completo convertido: {FULL_INIT}. SiTrue, las32escrituras delinit89BC0tambienconvertidas(52sites total), ocho rutas jumptable8009DA24 se sustituyenporbrancheslocales conATpreservado enSP+0 (sinaccesosoriginalesahi). check--float-init paso8rutas y34patternsFP completos. V2anteriorSHA873632... teniaFLOinits2y2796writes pero mismatches1787/1787solo1868: legacy0.125 vsnuevo0 en14slots; native-float-banks-v2-mismatches.json yv2-match-a-read preservanfallo. Constructorcompleto esnuevoensayo, no afirmarvalidadoantescapturas. Notas de32sites legacy debajo soloaplican versionanterior. Alta64 requieretodaviaauditar timing inicial yevitarqueBC20reset recopie16 y sobrescriba altos48.

ACTIVO ultima instancia observada PID{boot['pid']}/base{boot['found'][0]['base']}. native-test/ConkerRecomp.exe, --seconds7200. Tres mods: diagnostics integer11 SHA20401d..., numeric40 SHA04bc9..., participant_vectors v{'0.0.4' if FULL_INIT else '0.0.3'} SHA{build['sha256']}. NO64 actores habilitados, objetivo~51/13. Estado: {report['status']}. Pregunta pendiente: {report['question_pending']} (iniciarRAPTOR max16 y avisar). Antes de nueva copia validar exactPath y detener solo instancia propia conrequire_escalated; sandboxGetProcess no fiable.

build_native_vectors.py --floats conserva ranking64 probado y añade4x64 u32 raw floatbits (offsets17A8/17E8/1828/1868). ReemplazoCAD8 adicional aA6FC,20 accesosFLOAT convertidos con asm que preserva FPR/GPR/HI/LO. Accesos en delayJAL se ejecutan antes de llamada original, con nops en nueva delay. Scriptsarrayopcodes150ADED0/ADEE4 tambien despachan esas4bases; contadoresVM deVEC6 ahora agreganfloat+flags+targets. FLO4 struct10u32header/40B +4x64words/1024B; lector parseaheader/comparaciones/mirrors porbanco. V1SHA0b8299...hookreturn150896EC NO inicializo enRAPTOR (init0/direct0/compare0), captura native-float-banks-v1-match-a-read.json. Correccion llama reset_native_float_banks desde hookreturnBC20/reset_native_vectors que ya se comprobado que se ejecuta; copia16 iniciales ysiembraextra48 deprimerentry, antesdelguard2000. NOhook89BC0, tienejump-table y regenerator no soportado. 32 escrituras del init89BC0 quedanoriginal16 y requierenconversionantesde64. No asumir portpermiteconteomasalto sinese paso.

check_native_vectors.py --floats PASSED:29bancos flags/12preservacionVM/36rankingcells/6filas/24floatbank cases/18patterns completos de wrappers ejecutados, registrosFP restantes intactos y deteccion dewrite perdido; slot63 no corrompe siguiente banco legacy. NO emula juego completo nihostVMcontinuation. native-float-banks-boot-read.json comprobo VEC6/RN64/FLO4 cargados ycanarios iniciales; gameplay no afirmado hasta capturas. Leer --paused al usuario responder y guardarA/B-ram/mod; si vuelvemenu conservarcontadores yMOV1. ComparacionporframeNOrepara memoria para ocultarfallos.

Ranking anterior V2 SHA3ce50d... paso4325comparaciones/0errores y15botsmovidos; paquetesexactos native-validated-ranking64, informe native-rankings-runtime-check.json. Vectoranteriorsolo SHA68AB... paso4521frames coherentes; native-validated-vectors64. Conservarrollback. RankingV1mirrorguard fallaba porque resourceheader0 duranteconstructor; fixedrangebound en V2. Datos anteriores debajo sonhistoria: susPID/preguntas quedan sustituidospor este bloque.

Actor audit native-actor-pool-audit.json:774grupos/418funcs; conservar3hostinlinehooks(2CCFC/126378/186794), aplicarrecomp/code_rewrites, resolver48indirects/4branchesexternos. native-integration-call-audit.json NO mappingcallbacks verificado (.pdata puede tenerfragmentos y disasm a mitad crea llamadasfantasma). No usarpara DLLfuncptr todavia. No subagentes/automatizaciones. Userautorizoautonomia/terminar partidas, ignoraartefactosgraficos. OriginalDownloads/ROMintactos. read_native_ram --paused usa debugger temporal/restaurado, sinWriteProcessMemory. No debuggerpendiente.

<!-- native-latest-pilot-end -->

'''
for name in ('ACTUAL.md','SIGUIENTE-64.md'):
    path=ROOT/name;text=path.read_text(encoding='utf-8-sig')
    if '<!-- native-latest-pilot-end -->' in text:text=text.split('<!-- native-latest-pilot-end -->',1)[1].lstrip()
    path.write_text(note+text,encoding='utf-8')
print(json.dumps({'pid':report['pid'],'status':report['status'],'sha256':build['sha256']},indent=2))
