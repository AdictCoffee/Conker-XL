"""One-shot integration of an explicitly experimental RAPTOR64 variant."""
from pathlib import Path
import re
R=Path(__file__).resolve().parent
names=('build_native_vectors.py','check_native_actor_pool.py','check_native_vectors.py','check_native_relation_branches.py','check_native_scratch_reserve.py','check_native_effects.py','check_native_render_mask.py','check_native_contact_mask.py','check_native_status_masks.py','check_native_active_mask.py','check_native_byte_tables.py','check_native_cache.py','check_native_events.py','audit_native_actor_imports.py','check_native_ray_scratch.py','check_native_ray_producer.py','check_native_ray_pipeline.py','record_native_actor_pool_progress.py','check_native_actor_capacity.py','check_native_cache_bounds.py','check_native_event_initialization.py')
for name in names:
    p=R/name;s=p.read_text(encoding='utf-8-sig')
    assert "ROSTER64='--roster64'" not in s,name
    s=s.replace("CONTACT_SCAN='--contact-scan' in sys.argv","ROSTER64='--roster64' in sys.argv\nCONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64",1)
    s=re.sub(r"'native-contact-scan([^']*)' if CONTACT_SCAN",lambda m:"'native-roster64"+m[1]+"' if ROSTER64 else 'native-contact-scan"+m[1]+"' if CONTACT_SCAN",s)
    s=s.replace("'cbfd-native-source/mods/participant_vectors_contact_scan/build' if CONTACT_SCAN","'cbfd-native-source/mods/participant_vectors_roster64/build' if ROSTER64 else 'cbfd-native-source/mods/participant_vectors_contact_scan/build' if CONTACT_SCAN")
    rows=s.splitlines(keepends=True)
    for i,row in enumerate(rows):
        if re.match(r'if CONTACT_SCAN:(BUILD|MOD|elf)=',row):
            rows[i]=row+row.replace('if CONTACT_SCAN:','if ROSTER64:').replace('participant_vectors_contact_scan','participant_vectors_roster64')
    s=''.join(rows)
    if name=='check_native_relation_branches.py':s=s.replace("variant='contact_scan' if CONTACT_SCAN","variant='roster64' if ROSTER64 else 'contact_scan' if CONTACT_SCAN")
    if name=='build_native_vectors.py':
        s=s.replace('contact_scan=None','roster64=None\nif ROSTER64:import native_roster64_support as roster64\ncontact_scan=None',1)
        s=s.replace('        if CONTACT_SCAN and pc in contact_scan.sites:',
            '        if ROSTER64 and pc in roster64.sites:\n            asm+=roster64.assembly(pc,save,restore,argument);continue\n        if ROSTER64 and pc in roster64.changes:\n            w=roster64.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31\n        if CONTACT_SCAN and pc in contact_scan.sites:',1)
        s=s.replace("if CONTACT_SCAN:c_source+=","if ROSTER64:c_source+='\\n'+roster64.c_state()\nif CONTACT_SCAN:c_source+=",1)
        s=s.replace('env=dict(os.environ);env.update(','''if ROSTER64:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.28"','version = "0.0.29"'))

env=dict(os.environ);env.update(''',1)
        s=s.replace('if STATUS_MASK:\n    from pin_native_validated_bridge import pin',"if ROSTER64:report.update(experimental_roster64=True,requested_participants=64,roster64_words={hex(p):hex(w) for p,w in roster64.changes.items()},roster64_sites=list(map(hex,roster64.sites)),runtime_verified=False)\nif STATUS_MASK:\n    from pin_native_validated_bridge import pin",1)
    p.write_text(s,encoding='utf-8')
p=R/'check_native_contact_scan.py';s=p.read_text().replace('import re,json,struct,hashlib,ast','import re,json,struct,hashlib,ast,sys')
s=s.replace("B=R/'cbfd-native-source/mods/participant_vectors_contact_scan/build'","PREFIX='native-roster64' if '--roster64' in sys.argv else 'native-contact-scan';B=R/('cbfd-native-source/mods/participant_vectors_roster64/build' if '--roster64' in sys.argv else 'cbfd-native-source/mods/participant_vectors_contact_scan/build')")
s=s.replace("R/'native-contact-scan-scan-check.json'","R/(PREFIX+'-scan-check.json')");p.write_text(s)
p=R/'build_native_numeric_options.py';s=p.read_text().replace('subprocess,os,json,hashlib','subprocess,os,json,hashlib,sys')
s=s.replace("MOD=SOURCE/'mods/numeric_options'","ROSTER64='--roster64' in sys.argv\nMOD=SOURCE/('mods/numeric_options64' if ROSTER64 else 'mods/numeric_options')")
s=s.replace("config=(ORIGINAL/'src/config.c').read_bytes();","config=(ORIGINAL/'src/config.c').read_bytes()\nif ROSTER64:config=config.replace(b'cap[2]=16;cap[7]=0;',b'cap[2]=64;cap[7]=0;')\n")
s=s.replace("(MOD/'mod.toml').write_text(manifest)","if ROSTER64:manifest=manifest.replace('version = \"0.0.3\"','version = \"0.0.4\"')\n(MOD/'mod.toml').write_text(manifest)")
s=s.replace('participants=16,','participants=64 if ROSTER64 else 16,')
s=s.replace("ROOT/'native-numeric-options-build.json'","ROOT/('native-numeric-options64-build.json' if ROSTER64 else 'native-numeric-options-build.json')");p.write_text(s)
print('Experimental roster64 integrated. Not installed or runtime verified.')
