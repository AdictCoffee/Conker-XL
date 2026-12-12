"""Add the event reserve variant without changing earlier build artifacts."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
def edit(name,changes):
    p=ROOT/name;s=p.read_text()
    for old,new in changes:
        assert old in s,(name,old)
        s=s.replace(old,new)
    p.write_text(s)

human=dict(pid=19292,damage_and_death_completed=True,respawn_explicitly_confirmed=False,
    user_message='Ya, dañé enemigos y morí',source='User report after cache v0.0.20 test')
p=ROOT/'native-cache-runtime-check.json';r=json.loads(p.read_text());r['human_report']=human;p.write_text(json.dumps(r,indent=2)+'\n')
p=ROOT/'native-port-progress.json';r=json.loads(p.read_text())
for key in ('active_test','cache_runtime'):
    if r.get(key,{}).get('pid')==19292:r[key]['human_report']=human
p.write_text(json.dumps(r,indent=2)+'\n')

edit('native_active_mask_support.py',[
 ('def assembly(pc,save,restore,argument):','def assembly(pc,save,restore,argument,emit_word=None):\n    if emit_word is None:emit_word=lambda at:[f\'.word 0x{actors.word(at):08X}\']'),
 ("out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in (2,3)]","for i in (2,3):out+=emit_word(pc+i*4)"),
 ("out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in range(count-1)]","for i in range(count-1):out+=emit_word(pc+i*4)"),
 ("def c_state():return r'''","def c_state(relocated_events=False):\n    text=r'''"),
 ("m->mismatch_frames++;}\n'''","m->mismatch_frames++;}\n'''\n    if relocated_events:text='extern volatile u8 conker_native_event_block[];\\n'+text.replace('(volatile u16*)0x800D2340','(volatile u16*)(conker_native_event_block+1864)')\n    return text")])

edit('build_native_vectors.py',[
 ("CACHE_RESERVE='--cache-reserve' in sys.argv","EVENTS_RESERVE='--events-reserve' in sys.argv\nCACHE_RESERVE='--cache-reserve' in sys.argv or EVENTS_RESERVE"),
 ("if CACHE_RESERVE:MOD=SOURCE/'mods/participant_vectors_cache'","if CACHE_RESERVE:MOD=SOURCE/'mods/participant_vectors_cache'\nif EVENTS_RESERVE:MOD=SOURCE/'mods/participant_vectors_events'"),
 ('float_sites={};skipped_float_initializer=[]',"events=None\nif EVENTS_RESERVE:\n    import native_event_support as events\n    starts=tuple(dict.fromkeys((*starts,*sorted(events.owners))))\nfloat_sites={};skipped_float_initializer=[]"),
 ("        if ACTIVE_MASK and any(hex(pc) in r['unique_targets'] for r in active_mask.tables.values()):","        if EVENTS_RESERVE and any(hex(pc) in r['unique_targets'] for r in events.tables.values()):\n            asm += [f'.global conker_event_target_{pc:08X}',f'conker_event_target_{pc:08X}:']\n        if ACTIVE_MASK and any(hex(pc) in r['unique_targets'] for r in active_mask.tables.values()):"),
 ('active_mask.assembly(pc,save,restore,argument)','active_mask.assembly(pc,save,restore,argument,events.emit if EVENTS_RESERVE else None)'),
 ('        if SCRATCH_RESERVE and lo in (0x1502BEE4,0x1507A2F8):',"        if EVENTS_RESERVE and pc in events.relocations:\n            assert pc not in events.helper_covered\n            asm+=events.emit(pc);continue\n        if EVENTS_RESERVE and pc in events.word_changes:\n            w=events.word_changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if SCRATCH_RESERVE and lo in (0x1502BEE4,0x1507A2F8):"),
 ('        if BYTE_TABLES and pc in byte_tables.tables:', '        if EVENTS_RESERVE and pc in events.tables:\n            asm+=events.dispatch_assembly(pc);continue\n        if BYTE_TABLES and pc in byte_tables.tables:'),
 ('active_mask.c_state()','active_mask.c_state(relocated_events=EVENTS_RESERVE)'),
 ("if CACHE_RESERVE:c_source+='\\n'+cache.c_state()","if CACHE_RESERVE:c_source+='\\n'+cache.c_state()\nif EVENTS_RESERVE:c_source+='\\n'+events.c_state()"),
 ('env=dict(os.environ);',"if EVENTS_RESERVE:\n    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = \"0.0.20\"','version = \"0.0.21\"'))\n\nenv=dict(os.environ);"),
 ("(ROOT/('native-cache-build.json' if CACHE_RESERVE", "if EVENTS_RESERVE:report.update(event_arrays_relocated=True,event_records_reserved=64,event_block_bytes=1868,event_mask_offset=1864,event_added_replacements=[functions[p]['name'] for p in sorted(events.new_owners)],event_literal_sites=len(events.relocations),event_runtime_verified=False)\n(ROOT/('native-events-build.json' if EVENTS_RESERVE else 'native-cache-build.json' if CACHE_RESERVE")])

tests=['check_native_actor_pool.py','check_native_vectors.py','check_native_relation_branches.py',
    'check_native_scratch_reserve.py','check_native_effects.py','check_native_render_mask.py',
    'check_native_contact_mask.py','check_native_status_masks.py','check_native_active_mask.py',
    'check_native_byte_tables.py','audit_native_actor_imports.py']
for name in tests:
    p=ROOT/name;s=p.read_text()
    if "CACHE_RESERVE='--cache-reserve' in sys.argv" in s:
        s=s.replace("CACHE_RESERVE='--cache-reserve' in sys.argv","EVENTS_RESERVE='--events-reserve' in sys.argv\nCACHE_RESERVE='--cache-reserve' in sys.argv or EVENTS_RESERVE")
    else:
        assert name=='check_native_relation_branches.py'
        s=s.replace("ROOT=Path(__file__).resolve().parent", "EVENTS_RESERVE='--events-reserve' in sys.argv\nROOT=Path(__file__).resolve().parent")
    for line in s.splitlines():
        if line.startswith('if CACHE_RESERVE:') and ('BUILD=' in line or 'elf=' in line):
            s=s.replace(line,line+'\n'+line.replace('if CACHE_RESERVE:','if EVENTS_RESERVE:').replace('participant_vectors_cache','participant_vectors_events'))
    import re
    s=re.sub(r"'native-cache([^']*)' if CACHE_RESERVE",lambda m:"'native-events"+m[1]+"' if EVENTS_RESERVE else 'native-cache"+m[1]+"' if CACHE_RESERVE",s)
    p.write_text(s)
edit('check_native_cache.py',[
 ('import json,re,struct,ast,hashlib','import json,re,struct,ast,hashlib,sys'),
 ("raw=(BUILD/'mod_binary.bin').read_bytes()","EVENTS_RESERVE='--events-reserve' in sys.argv\nif EVENTS_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_events/build'\nraw=(BUILD/'mod_binary.bin').read_bytes()"),
 ("(ROOT/'native-cache-cache-check.json')","(ROOT/('native-events-cache-check.json' if EVENTS_RESERVE else 'native-cache-cache-check.json'))")])

edit('read_native_ram.py',[
 ("                    active_at=mod_data.find", "                    event_at=mod_data.find(b'EV64\\0\\0\\0\\1\\0\\0\\0@')\n                    if event_at>=0 and event_at+1904<=len(mod_data):\n                        event=dict(zip(('magic','version','capacity','stride','frames','used','before','reserved'),struct.unpack_from('>8I',mod_data,event_at)))\n                        event['address']=hex(0x81000000+event_at)\n                        event['pool_address']=hex(0x81000000+event_at+32)\n                        event['canaries']=[mod_data[event_at+24:event_at+28].hex(),mod_data[event_at+1900:event_at+1904].hex()]\n                        event['extra_records_zero']=not any(mod_data[event_at+32+4+16*28:event_at+32+4+64*28])\n                        event['nonzero_low16_records']=[row for row in range(16) if any(mod_data[event_at+36+row*28:event_at+36+(row+1)*28])]\n                        event['mask16']=int.from_bytes(mod_data[event_at+32+1864:event_at+32+1866],'big')\n                        result['native_events']=event\n                    active_at=mod_data.find"),
 ("int.from_bytes(data[0xD2340:0xD2342],'big')","(result['native_events']['mask16'] if 'native_events' in result else int.from_bytes(data[0xD2340:0xD2342],'big'))")])

edit('check_native_active_mask.py',[
 ("c.put((c.r[rs]+delta)&0xFFFFFFFF,bits&65535,2)","c.put((c.r[rs]+delta)&0xFFFFFFFF,bits&65535,2)\n            if EVENTS_RESERVE:\n                compiled=c.word(symbols[f'conker_active_site_{pc:08X}'])\n                assert compiled&0xFFFF0000==first&0xFFFF0000\n                new_delta=compiled&65535;new_delta-=65536 if new_delta&32768 else 0\n                c.put((c.r[rs]+new_delta)&0xFFFFFFFF,bits&65535,2)")])
