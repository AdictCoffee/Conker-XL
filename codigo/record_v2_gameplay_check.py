"""Combine runtime evidence without claiming exhaustive stability or coverage."""
from pathlib import Path
import json,struct,hashlib
ROOT=Path(__file__).resolve().parent
movement=json.loads((ROOT/'relocated-capacity77-v2-match-runtime-check.json').read_text())
monitor=json.loads((ROOT/'capacity77-v2-runtime-monitor.json').read_text())
ram=(ROOT/'capacity77-v2-monitor-first-ram.bin').read_bytes()
rom=(ROOT/'raptor16-capacity77-v2.z64').read_bytes()
assert hashlib.sha256(rom).hexdigest()=='3e0c1c39690975a8880951c264c5753ed40a7a470aee14a4a8d16e4af01f5e95'
assert movement['bots_with_position_changes']==15
assert all(not s['errors'] and not s['bad_pages'] and s['guest_fault']=='0x0' for s in monitor['samples'])
loaded=[]
for pc,expected in ((0x1507a2f8,0x27bdff90),(0x1507a348,0x2841004d),
                    (0x1507a360,0xafa4006c),(0x1507a364,0x8fa4006c),
                    (0x1507a3a8,0x27bd0070)):
    virtual=pc-0x15000000;page=virtual>>12
    physical=struct.unpack_from('>I',ram,0x43b40+page*8)[0]
    if physical:
        actual=struct.unpack_from('>I',ram,physical+(virtual&4095))[0]
        assert actual==expected,(hex(pc),hex(actual),hex(expected))
        loaded.append({'pc':hex(pc),'physical':hex(physical+(virtual&4095)),'word':f'{actual:08x}'})
report={'rom':'raptor16-capacity77-v2.z64','rom_sha256':hashlib.sha256(rom).hexdigest(),
    'participants':16,'humans':1,'bots':15,'internal_actor_capacity':77,
    'bots_moved_between_samples':15,'distinct_participant_state_pointers':16,
    'guest_page_pointers_valid_in_samples':True,'guest_faults_detected_in_samples':False,
    'graphics_task_entry_intact_in_samples':True,'old_actor_pool_zero_in_samples':True,
    'selector_instructions_verified_if_resident':loaded,
    'observed_match_results':{'source':'Direct observation of Project64 results screen',
        'text':'STATS / YOU LOSE','dinosaur_score':20,'caveman_score':5},
    'subsequent_video_setting_trial':{'Direct3D Clear Mode':'Always','verified_in_gameplay':False},
    'remaining':['64 participants and RAPTOR51/13 balancing are not implemented',
        'HEIST, WAR and other maps are not verified',
        'Visual artifacts were observed; video settings are being compared',
        'Samples and one completed match do not prove long-term stability or selector function coverage']}
(ROOT/'capacity77-v2-gameplay-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
