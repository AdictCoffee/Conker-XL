"""One-shot readout/checkpoint integration for the core capacity pilot."""
from pathlib import Path
R=Path(__file__).resolve().parent
def edit(name,pairs):
    p=R/name;s=p.read_text(encoding='utf-8-sig')
    for old,new in pairs:
        assert old in s,(name,old);s=s.replace(old,new)
    p.write_text(s,encoding='utf-8')
edit('read_native_ram.py',[
    ("b'EFF1\\0\\0\\0\\1\\0\\0\\0M\\0\\0\\0\\x19'","b'EFF1\\0\\0\\0\\1\\0\\0\\0M'"),
    ("effect_at+32+400:effect_at+1264","effect_at+32+eff['limit']*16:effect_at+1264"),
    ("                        result['native_effects']=eff","                        assert eff['limit'] in (25,77)\n                        eff['nonzero_usable_records']=[i for i in range(eff['limit']) if any(mod_data[effect_at+32+i*16:effect_at+32+(i+1)*16])]\n                        result['native_effects']=eff"),
    ("b'AP25\\0\\0\\0\\1\\0\\0\\0\\x19\\0\\0\\0N'","b'AP25\\0\\0\\0\\1'"),
    ("actor_at+32+26*812:actor_at+32+78*812","actor_at+32+(actor['capacity']+1)*812:actor_at+32+78*812"),
    ("                        result['native_actor_pool']=actor","""                        assert actor['capacity'] in (25,77) and actor['allocated']==78
                        actor['nonzero_usable_records']=[i for i in range(actor['capacity']) if any(mod_data[actor_at+32+i*812:actor_at+32+(i+1)*812])]
                        result['native_actor_pool']=actor
                        if 'native_scratch_reserve' in result:result['native_scratch_reserve']['iteration_limit']=actor['capacity']
                        if 'native_byte_tables' in result:
                            tables=result['native_byte_tables']
                            tables['results_above_actor_capacity_zero']=not any(tables['results'][actor['capacity']:])
                            tables['nonparticipant_actor_results']={str(i):v for i,v in enumerate(tables['results']) if 16<=i<actor['capacity'] and v}""")])
edit('record_native_progress.py',[("pipeline=ROOT/'native-ray-pipeline-build.json'","""capacity=ROOT/'native-capacity-build.json'
if capacity.exists() and json.loads(capacity.read_text())['sha256']==installed:
    if '--actor-capacity' not in sys.argv:sys.argv.append('--actor-capacity')
    import record_native_actor_pool_progress
    raise SystemExit(0)
pipeline=ROOT/'native-ray-pipeline-build.json'""")])
edit('record_native_actor_pool_progress.py',[
    ("RAY_PIPELINE='--ray-pipeline' in sys.argv","ACTOR_CAPACITY='--actor-capacity' in sys.argv\nACTOR_LIMIT=77 if ACTOR_CAPACITY else 25\nRAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY"),
    ("PREFIX='native-'+VARIANT","if ACTOR_CAPACITY:VARIANT='capacity'\nPREFIX='native-'+VARIANT"),
    ("for key,proof in proofs.items():","if ACTOR_CAPACITY:proofs['capacity_core_check']=read(PREFIX+'-core-check.json')\nfor key,proof in proofs.items():"),
    ("if SCRATCH:assert b['native_scratch_reserve']['capacity']==77 and b['native_scratch_reserve']['iteration_limit']==25","assert b['native_actor_pool']['capacity']==ACTOR_LIMIT\nif SCRATCH:assert b['native_scratch_reserve']['capacity']==77 and b['native_scratch_reserve']['iteration_limit']==ACTOR_LIMIT"),
    ("int(w,16),(pc,hex(at))","int(build.get('capacity_words',{}).get(pc,w),16),(pc,hex(at))"),
    ("snapshots=[]","""    if ACTOR_CAPACITY:
        for pc,w in build['capacity_words'].items():
            at=symbols['.L'+f'{int(pc,16):08X}']+module_bias-0x81000000
            assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(pc,'capacity code not loaded')
snapshots=[]"""),
    ("d['native_contact_mask']['words'][1:]==[0,0]","(d['native_contact_mask']['words'][2]&~0x1FFF==0 if ACTOR_CAPACITY else d['native_contact_mask']['words'][1:]==[0,0])"),
    ("['results_above_actor_limit25_zero']","['results_above_actor_capacity_zero']"),
    ("m['words'][1:]==[0xFFFFFFFF,0x1FFF]","(m['words'][2]&~0x1FFF==0 if ACTOR_CAPACITY else m['words'][1:]==[0xFFFFFFFF,0x1FFF])"),
    ("status='PASSED '","labels['capacity']='core actor capacity77'\nstatus='PASSED '"),
    ("if passed:\n    saved=","report['actor_capacity']=ACTOR_LIMIT\nif passed:\n    saved="),
    ("['nonzero_low25_records']","['nonzero_usable_records']"),
    ("previous_path=ROOT/","""if ACTOR_CAPACITY:
    report.update(actor_sentinel=77,actor_terminal=78,capacity_code_loaded=True,raycast_iteration_limit=77,ray_producer_iteration_limit=77,
        contact_limitation='Core scans77; aggregate script APIs and remaining capacity candidates still pending.',
        pipeline_limitation='Compiled scans77 and typed filters tested; runtime producer/payload exercise tracked separately. Participants16.',
        nonparticipant_results_allowed_reason='Victim actor indices16..76 can refer to auxiliary actors; participant count remains16.')
previous_path=ROOT/"""),
    ("progress_key='ray_pipeline_runtime'","progress_key='capacity_runtime' if ACTOR_CAPACITY else 'ray_pipeline_runtime'"),
    ("Actores25/sentinela25;","Actores{ACTOR_LIMIT}/sentinela{ACTOR_LIMIT};"),
    ("if RAY_PIPELINE:note+=","if RAY_PIPELINE and not ACTOR_CAPACITY:note+="),
    ("note+='<!-- native-latest-pilot-end -->", "if ACTOR_CAPACITY:note+='Core77:36instrucciones revisadas;44pares del centinela25→77;terminal26→78;reset62.524bytes;efectos77;raycast/generador77 con AND low32 protegido para indices>=32. Reset/scan libre0..76 y fallo77, actualizacion/selector77 y generador con indices32/64/76 PASSED en fixtures. Participantes16. Pendientes APIs/scripts agregados, candidatos25 restantes, cache/eventos16→64 y construccion/reparto64.\\n\\n'\nnote+='<!-- native-latest-pilot-end -->")])
print('Capacity readout and recorder integrated.')
