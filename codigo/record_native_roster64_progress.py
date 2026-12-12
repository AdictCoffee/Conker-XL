"""Evidence recorder for the experimental64 variant, separate from low16 pilots."""
from pathlib import Path
import json,re,struct,hashlib
R=Path(__file__).resolve().parent
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
build=read(R/'native-roster64-build.json');run=read(R/'native-roster64-run.json')
installed=R/'native-test/mods/conker_participant_vectors.nrm'
assert hashlib.sha256(installed.read_bytes()).hexdigest()==build['sha256']==run['mod_sha256']
proofs=[p for p in R.glob('native-roster64-*-check.json') if p.name!='native-roster64-runtime-check.json']
assert len(proofs)==21
for p in proofs:
    d=read(p)
    assert d.get('result',d.get('status'))=='PASSED' and build['sha256'] in [v for k,v in d.items() if 'sha256' in k],p
B=R/'cbfd-native-source/mods/participant_vectors_roster64/build';compiled=(B/'mod_binary.bin').read_bytes()
symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
boot=read(R/'native-roster64-boot-read.json')['found'][0]
snapshots=[]
for label in ('boot','match-a','match-b','match-c'):
    p=R/f'native-roster64-{label}-read.json'
    if not p.exists():continue
    d=read(p)
    if d['pid']!=run['pid']:continue # Preserved evidence from an earlier run.
    assert len(d['found'])==1
    s=d['found'][0];assert s['paused_snapshot']
    pool=s['native_actor_pool'];assert pool['capacity']==77 and pool['allocated']==78
    assert s['raptor_cap']==64 and s['native_byte_tables']['capacity']==64
    for key,v in boot.items():
        if isinstance(v,dict) and 'canaries' in v:
            # Matrix buffer guards are created only on the first expanded frame.
            if key=='native_matrix_pool':
                assert s[key]['canaries'][0]==v['canaries'][0],(label,key)
            else:assert s[key]['canaries']==v['canaries'],(label,key)
    loaded=Path(s['mod_output']).read_bytes();bias=int(pool['pool_address'],16)-symbols['conker_native_actor_pool']
    for pc,w in build['roster64_words'].items():
        at=symbols[f'.L{int(pc,16):08X}']+bias-0x81000000
        assert struct.unpack_from('>I',loaded,at)[0]==int(w,16),(label,pc)
    for pc in build['roster64_sites']:
        address=symbols[f'conker_roster64_site_{int(pc,16):08X}']
        at=address+bias-0x81000000
        assert loaded[at:at+16]==compiled[address-0x81000000:address-0x81000000+16]
    mismatches={k:v['mismatch_frames'] for k,v in s.items() if isinstance(v,dict) and 'mismatch_frames' in v}
    assert not any(mismatches.values()),(label,mismatches)
    word_banks=s.get('native_word_banks')
    assert word_banks and word_banks['mismatches']==0,(label,word_banks)
    if s['participants']>=2 and word_banks['resource']:
        assert all(word_banks['low16_matches'].values()),(label,'word bank drift')
    assert word_banks['canaries']==['57424131','57424132']
    inputs=s.get('native_input_banks')
    assert inputs and inputs['mismatches']==0,(label,inputs)
    assert inputs['canaries']==['494e4131','494e4132']
    if s['participants']>=2 and inputs['resource']:
        assert all(inputs['low16_matches'].values()),(label,'input axis drift')
    matrices=s.get('native_matrix_pool')
    assert matrices and matrices['failures']==0,(label,matrices)
    assert matrices['canaries'][0]=='4d584831'
    if matrices['reserved0']:
        assert matrices['canaries']==['4d584831','4d584131','4d584132','4d584231','4d584232']
    if matrices['active']:
        assert matrices['global_capacity']==4096 and matrices['global_buffers']==matrices['buffers']
    tables=s['native_byte_tables'];n=s['participants']
    if n==64:
        roster=tables['roster'];teams=tables['teams']
        assert roster.count(254)==63 and len([v for v in roster if v<128])==s['humans']==1
        assert teams.count(0)==51 and teams.count(1)==13
    motion=s['native_motion64']
    snapshots.append(dict(label=label,participants=n,humans=s['humans'],frames=pool['frames'],active_actors=pool['active'],nonzero_actor_records=pool['nonzero_usable_records'],roster=s['native_roster64'],spawn_table=s.get('native_spawn_table64'),motion=motion,guards_intact=True,mismatches=mismatches,code_loaded=True))
live=[s for s in snapshots if s['participants']==64 and s['motion']['active']==1]
observed=bool(live)
movement=any(len(s['motion']['bots_moved'])==63 and s['motion']['distinct_last_states']==64 for s in live)
report=dict(result='EXPERIMENTAL64 observed' if observed else 'BOOT PASSED; awaiting64 gameplay',pid=run['pid'],mod_sha256=build['sha256'],numeric_sha256=run['numeric_sha256'],compiled_proofs=21,requested_participants=64,actual64_observed=observed,all63_bots_movement_observed=movement,gameplay_stability_verified=False,snapshots=snapshots,remaining_limitations=['Aggregate script relationship/status APIs not fully widened','Remaining general actor25 paths need review','HEIST/WAR not tested','High-count gameplay damage/death and repeated matches not verified'])
(R/'native-roster64-runtime-check.json').write_text(json.dumps(report,indent=2)+'\n')
progress=read(R/'native-port-progress.json');progress['current_pilot']=dict(variant='roster64',pid=run['pid'],mod_sha256=build['sha256'],status=report['result'],requested_participants=64,actual64_observed=observed)
progress['roster64_runtime']=report
(R/'native-port-progress.json').write_text(json.dumps(progress,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='snapshots'},indent=2))
