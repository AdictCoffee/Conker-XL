"""Wire event checkpointing and derive the isolated entry repair utility."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def edit(name,changes):
    p=ROOT/name;s=p.read_text()
    for old,new in changes:assert old in s,(name,old);s=s.replace(old,new)
    p.write_text(s)
edit('record_native_progress.py',[("cache=ROOT/'native-cache-build.json'","events=ROOT/'native-events-build.json'\nif events.exists() and json.loads(events.read_text())['sha256']==installed:\n    if '--events-reserve' not in sys.argv:sys.argv.append('--events-reserve')\n    import record_native_actor_pool_progress\n    raise SystemExit(0)\ncache=ROOT/'native-cache-build.json'")])
edit('record_native_actor_pool_progress.py',[
 ("CACHE_RESERVE='--cache-reserve' in sys.argv","EVENTS_RESERVE='--events-reserve' in sys.argv\nCACHE_RESERVE='--cache-reserve' in sys.argv or EVENTS_RESERVE"),
 ("PREFIX='native-cache' if CACHE_RESERVE","PREFIX='native-events' if EVENTS_RESERVE else 'native-cache' if CACHE_RESERVE"),
 ("repair=read('native-cache-entry-fix.json' if CACHE_RESERVE","repair=read('native-events-entry-fix.json' if EVENTS_RESERVE else 'native-cache-entry-fix.json' if CACHE_RESERVE"),
 ("    if CACHE_RESERVE:extra.update(build['cache_added_replacements'])","    if CACHE_RESERVE:extra.update(build['cache_added_replacements'])\n    if EVENTS_RESERVE:extra.update(build['event_added_replacements'])"),
 ("assert checks['result']==inherited['result']==branches['result']=='PASSED'","if EVENTS_RESERVE:\n    event_check=read(PREFIX+'-event-check.json')\n    assert event_check['result']=='PASSED' and event_check['tested_mod_sha256']==build['sha256']\nassert checks['result']==inherited['result']==branches['result']=='PASSED'"),
 ("snapshots=[]","if EVENTS_RESERVE:assert b['native_events']['canaries']==['45565431','45565432'] and b['native_events']['extra_records_zero']\nsnapshots=[]"),
 ("report={'status':status", "if EVENTS_RESERVE:\n    passed=passed and all(s['data']['native_events']['canaries']==['45565431','45565432'] and s['data']['native_events']['extra_records_zero'] for s in snapshots)\n    status='PASSED events64 low16 pilot' if passed else 'Runtime checks incomplete or differences detected' if snapshots else 'Boot passed; event gameplay pending'\nreport={'status':status"),
 ("saved=ROOT/('native-validated-cache' if CACHE_RESERVE","saved=ROOT/('native-validated-events' if EVENTS_RESERVE else 'native-validated-cache' if CACHE_RESERVE"),
 ("previous_path=ROOT/(PREFIX+'-runtime-check.json')","if EVENTS_RESERVE:\n    report['event_check']=event_check\n    report['event_arrays_relocated']=True\n    report['event_records_reserved']=64\n    report['event_records_used_observed']=any(s['data']['native_events']['nonzero_low16_records'] for s in snapshots)\nprevious_path=ROOT/(PREFIX+'-runtime-check.json')"),
 ("progress['cache_runtime' if CACHE_RESERVE","progress['events_runtime' if EVENTS_RESERVE else 'cache_runtime' if CACHE_RESERVE"),
 ("    path.write_text(note+text,encoding='utf-8')","    if EVENTS_RESERVE:\n        note=note.replace('v0.0.20','v0.0.21').replace('native-cache-match-a/b','native-events-match-a/b')\n        note='## Eventos:64 registros reservados, inicializacion16\\n\\nEV64:header4+64x28+tail72=1868bytes,mascara low16 offset1864; guardEVT1/EVT2. 33pares66instrucciones y2 referencias cubiertas por helperACT6,cuatro funciones agregadas,12rutas locales. Dos LHcomputados208→748 y dos bzero524→1868. ACT6 compara la mascara trasladada; low16legacy queda fuera de uso en este banco. Fixtures108direcciones,144setters(12tipos,indices0/15/16/31/32/63),4 inicializaciones completas comparadas conretail y clear real PASSED. Solo kernelbzero y stubexacto1748C usados como callbacks. Estado: '+status+'. Inicializacion real16,NO64 participantes. Cache3602... validada tras dano y muerte guardada en native-validated-cache. Faltan raycast/proyectiles/agregados y limites25→77 antes64.\\n\\n'+note\n    path.write_text(note+text,encoding='utf-8')")])
s=(ROOT/'prepare_native_cache_entries.py').read_text()
s=s.replace('two new query-cache functions','four new event functions').replace('47058a338e24a3a023bfd73b183725f2d235493781fc356371ac2c58d863d857','666a3ce49220ecbabc45c8da9e6a800cad7f82f2b9a1c78c40060ff16a9f38c3')
s=s.replace('native_cache_support','native_event_support').replace('native-cache','native-events').replace('before-cache','before-events').replace('cache replacement','event replacement')
s=s.replace("'table-check','cache-check'):","'table-check','cache-check','event-check'):")
(ROOT/'prepare_native_events_entries.py').write_text(s)
