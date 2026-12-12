"""One-shot metadata/readout integration after the compiled filter pilot."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=ROOT/'record_native_actor_pool_progress.py';s=p.read_text(encoding='utf-8-sig')
s=s.replace("repair_name='native-events-entry-fix.json' if EVENTS_RESERVE","repair_name='native-ray-pipeline-entry-fix.json' if RAY_PIPELINE else 'native-events-entry-fix.json' if EVENTS_RESERVE")
s=s.replace("(RAY_PRODUCER,'producer_check','producer-check')]:","(RAY_PRODUCER,'producer_check','producer-check'),(RAY_PIPELINE,'pipeline_check','pipeline-check')]:")
s=s.replace("(EVENTS_RESERVE,'event')]:","(EVENTS_RESERVE,'event'),(RAY_PIPELINE,'ray_pipeline')]:")
s=s.replace("(RAY_PRODUCER,'native_ray_producer',['52595041','52595042'])]:","(RAY_PRODUCER,'native_ray_producer',['52595041','52595042']),(RAY_PIPELINE,'native_ray_filter',['52465041','52465042'])]:")
marker='snapshots=[]'
s=s.replace(marker,"""    if RAY_PIPELINE:
        assert b['native_ray_filter']['bad_pointers']==0 and b['native_ray_filter']['copy_errors']==0
        for pc,w in build['ray_pipeline_words'].items():
            if pc in build['ray_pipeline_sites']:continue
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(pc,hex(at))
"""+marker)
s=s.replace("    return good","    if RAY_PIPELINE:good=good and d['native_ray_filter']['bad_pointers']==0 and d['native_ray_filter']['copy_errors']==0\n    return good")
s=s.replace("labels={'ray-producer':","labels={'ray-pipeline':'typed projectile filters77','ray-producer':")
marker="if RAY_PRODUCER and (ROOT/'native-ray-filter-codec-check.json').exists():"
s=s.replace(marker,"""if RAY_PIPELINE:
    report.update(ray_filter_payloads_converted=True,raycast_filter_bits=77,
        ray_filter_calls_exercised=any(s['data']['native_ray_filter']['queries']>0 for s in snapshots),
        ray_filter_payloads_exercised=any(s['data']['native_ray_filter']['commits']>0 for s in snapshots),
        lifecycle_audit=read('native-projectile-lifecycle-audit.json'),
        pipeline_limitation='Compiled constructors and codecs tested; runtime query/producer/payload exercise tracked separately. Scans25 and participants16.')
"""+marker.replace('if RAY_PRODUCER and','if RAY_PRODUCER and not RAY_PIPELINE and'))
s=s.replace("('human_report','after_death_capture')","('human_report','after_death_capture','after_shooting_capture')")
s=s.replace("progress_key='ray_producer_runtime' if RAY_PRODUCER","progress_key='ray_pipeline_runtime' if RAY_PIPELINE else 'ray_producer_runtime' if RAY_PRODUCER")
s=s.replace("if RAY_SCRATCH:note+=","if RAY_SCRATCH and not RAY_PIPELINE:note+=")
s=s.replace("if RAY_PRODUCER:note+=","if RAY_PRODUCER and not RAY_PIPELINE:note+=")
marker="note+='<!-- native-latest-pilot-end -->\\n\\n'"
s=s.replace(marker,"""if RAY_PIPELINE:note+='Filtro PP77 integrado: constructores CC/AC con frames+16; descriptor16B dentro de la asignacion despues de todos los extras y padding0..3. Query81910 convertido; registros/HI/LO preservados. Prueba del mod:48payloads/3696queries/361referenciasSP/58constructores completos con callbacks explicitos. Ciclo de vida:12casosMIPS originales, dispatch stride52; servicios de modelos/audio simulados. Query/payload/generador tienen contadores separados RFP1/RYP1. No afirmar ejecucion gameplay cuando queries/commits/publishes=0. Actor loops25 y participantes16; antes77 corregir AND low32 productor, agregados/scripts y limites restantes.\\n\\n'
"""+marker)
assert "if RAY_PIPELINE:" in s and "'ray-pipeline':'typed" in s
p.write_text(s,encoding='utf-8')
print('Pipeline recorder integrated.')
