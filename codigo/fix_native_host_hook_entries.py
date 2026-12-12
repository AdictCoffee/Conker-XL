"""Retarget only the three attributed guest functions' FuncEntry pointers."""
from pathlib import Path
import json,hashlib,struct,shutil,sys
ROOT=Path(__file__).resolve().parent;exe=ROOT/'native-test/ConkerRecomp.exe'
raw=exe.read_bytes();image=bytearray(raw)
inventory=json.loads((ROOT/'native-mod-ilt-audit.json').read_text())
bindings=json.loads((ROOT/'native-hook-bindings.json').read_text())
assert hashlib.sha256(raw).hexdigest()==inventory['executable_sha256']==bindings['executable_sha256']
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0]
sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rva):return next(start+rva-lo for lo,size,start in sections if lo<=rva<lo+size)
cfg=json.loads((ROOT/'native-hook-cfg-audit.json').read_text())
rows=[]
for guest in sorted({c['guest_function'] for c in bindings['callbacks']}):
    matches=[r for r in inventory['functions'] if r['guest_pc']==guest]
    assert len(matches)==1 and not matches[0]['ambiguous_table_provenance']
    r=matches[0];at=int(r['table_file_offset'],16);entry=int(r['entry_rva'],16);body=int(r['resolved_body_rva'],16)
    original=next(f for f in cfg['functions'] if f['guest']==guest)
    assert body==int(original['true_body_rva'],16) and r['short_thunk']
    assert raw[offset(body):offset(body)+24].hex()==r['body_prefix']
    assert struct.unpack_from('<Q',raw,at)[0]==base+entry
    struct.pack_into('<Q',image,at,base+body)
    rows.append({'guest_pc':guest,'table_file_offset':hex(at),'old_pointer':hex(base+entry),'new_pointer':hex(base+body),
        'body_prefix':r['body_prefix'],'binding_proof':'native-hook-bindings.json'})
changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b]
assert changed and all(any(int(r['table_file_offset'],16)<=i<int(r['table_file_offset'],16)+8 for r in rows) for i in changed)
apply='--apply' in sys.argv;backup=ROOT/'native-backups/ConkerRecomp-before-host-hooks-ilt-fix.exe'
if apply:
    if backup.exists():assert backup.read_bytes()==raw
    else:shutil.copy2(exe,backup)
    exe.write_bytes(image)
report={'status':'Applied' if apply else 'Inspected; not applied','original_sha256':hashlib.sha256(raw).hexdigest(),
    'patched_sha256':hashlib.sha256(image).hexdigest(),'repairs':rows,'changed_byte_offsets':[hex(i) for i in changed],
    'executable_code_bytes_unchanged':True,'original_downloads_untouched':True,'backup':str(backup)}
(ROOT/('native-host-hooks-ilt-fix.json' if apply else 'native-host-hooks-ilt-plan.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
