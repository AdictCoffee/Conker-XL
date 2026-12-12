"""Retarget current mods' short ILT entries after an exact neighbor-call crash."""
from pathlib import Path
import json,hashlib,struct,shutil,sys
ROOT=Path(__file__).resolve().parent;exe=ROOT/'native-test/ConkerRecomp.exe'
raw=exe.read_bytes();image=bytearray(raw)
inventory=json.loads((ROOT/'native-mod-ilt-audit.json').read_text())
assert hashlib.sha256(raw).hexdigest()==inventory['executable_sha256']=='b3d894a71b6374d5573cf8ef7f7b5f5d48913f3ca6f76d4833874ba679a49c64'
crash=json.loads((ROOT/'native-host-hooks-boot-exception.json').read_text())
fault=crash['exceptions'][0]
assert fault['access_kind']==8 and fault['fault_address']=='0x0'
return_rva=struct.unpack_from('<Q',bytes.fromhex(fault['stack']))[0]-int(crash['main_base'],16)
assert return_rva==0xAAF815
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0]
sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rva):return next(start+rva-lo for lo,size,start in sections if lo<=rva<lo+size)
call=return_rva-5
assert raw[offset(call)]==0xE8
assert call+5+struct.unpack_from('<i',raw,offset(call)+1)[0]==0x23C0E
rows=[]
for r in inventory['functions']:
    if not(r['current_mod_or_hook'] and r['short_thunk']):continue
    assert not r['ambiguous_table_provenance']
    at=int(r['table_file_offset'],16);entry=int(r['entry_rva'],16);body=int(r['resolved_body_rva'],16)
    assert len(r['jump_chain'])==1
    assert raw[offset(entry)]==0xE9
    assert entry+5+struct.unpack_from('<i',raw,offset(entry)+1)[0]==body
    assert raw[offset(body):offset(body)+24].hex()==r['body_prefix']
    assert struct.unpack_from('<Q',raw,at)[0]==base+entry
    # No other guest body in this audited inventory starts in the patched12B.
    assert not any(body<int(other['resolved_body_rva'],16)<body+12 for other in inventory['functions'])
    struct.pack_into('<Q',image,at,base+body)
    rows.append({'guest_pc':r['guest_pc'],'table_file_offset':hex(at),'old_pointer':hex(base+entry),
        'new_pointer':hex(base+body),'body_prefix':r['body_prefix'],
        'short_thunk_neighbors':r['neighbor_slots_overwritten_by_12_byte_patch']})
assert len(rows)==23
culprit=next(r for r in rows if r['guest_pc']=='0x1508dc24')
assert int(culprit['old_pointer'],16)-base+10==0x23C0E
changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b]
assert all(any(int(r['table_file_offset'],16)<=i<int(r['table_file_offset'],16)+8 for r in rows) for i in changed)
apply='--apply' in sys.argv;backup=ROOT/'native-backups/ConkerRecomp-before-current-ilt-fix.exe'
if apply:
    if backup.exists():assert backup.read_bytes()==raw
    else:shutil.copy2(exe,backup)
    exe.write_bytes(image)
report={'status':'Applied' if apply else 'Inspected; not applied','original_sha256':hashlib.sha256(raw).hexdigest(),
    'patched_sha256':hashlib.sha256(image).hexdigest(),'repairs':rows,'changed_bytes':len(changed),
    'changed_byte_offsets':[hex(i) for i in changed],'executable_code_bytes_unchanged':True,
    'crash_proof':{'file':'native-host-hooks-boot-exception.json','access_kind':8,'return_rva':hex(return_rva),
        'direct_call_rva':hex(call),'target_thunk_rva':'0x23c0e','overwriting_guest':'0x1508dc24'},
    'backup':str(backup),'original_downloads_untouched':True}
(ROOT/('native-current-ilt-fix.json' if apply else 'native-current-ilt-plan.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('repairs','changed_byte_offsets')},indent=2))
