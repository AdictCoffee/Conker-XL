"""Retarget two audited VM FuncEntry pointers to their existing native bodies."""
from pathlib import Path
import sys,json,struct,hashlib,shutil,ast
R=Path(sys.argv[1]).resolve();exe=R/'native-test/ConkerRecomp.exe';raw=exe.read_bytes()
old_hash='511fe30f244e9afb41caeacd3f197b85aa5be50e34a923f4320a25a7ad0b335d'
audit=json.loads((R/'native-current-entry-audit.json').read_text())
assert hashlib.sha256(raw).hexdigest()==audit['executable_sha256']==old_hash
expected={0x150ADE94:(0x1F3FB70,0x2BFA3,0x2EFE30),0x150ADF68:(0x1F3FC60,0x61248,0x2F01C0)}
pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0];sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+40*i
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rv):return next(start+rv-lo for lo,size,start in sections if lo<=rv<lo+size)
ur,us=struct.unpack_from('<II',raw,opt+112+3*8)
unwind=[struct.unpack_from('<III',raw,offset(ur)+i) for i in range(0,us,12)]
image=bytearray(raw);rows=audit['short_entries'];assert {int(x['pc'],16) for x in rows}==set(expected)
for row in rows:
    at,entry,body=expected[int(row['pc'],16)]
    assert (int(row['table_offset'],16),int(row['entry_rva'],16),int(row['body_rva'],16))==(at,entry,body)
    assert len(row['chain'])==1 and raw[offset(entry)]==0xE9
    assert entry+5+struct.unpack_from('<i',raw,offset(entry)+1)[0]==body
    assert raw[offset(body):offset(body)+24].hex()==row['body_prefix']
    # These VM handlers are leaf functions ending in a tail jump, so MSVC
    # omits unwind records. Verify their entire body extent and tail target.
    leaf_end={0x2EFE30:0x2EFE52,0x2F01C0:0x2F01F6}[body]
    assert not any(start<=body<end for start,end,_ in unwind)
    assert raw[offset(leaf_end)]==0xCC and raw[offset(leaf_end-5)]==0xE9
    assert leaf_end+struct.unpack_from('<i',raw,offset(leaf_end-4))[0]==0x664A0
    assert leaf_end-body>12
    row['leaf_end']=hex(leaf_end);row['native_dispatch_tail']='0x664a0'
    assert not any(body<int(other['body_rva'],16)<body+12 for other in audit['functions'])
    assert struct.unpack_from('<Q',raw,at)[0]==base+entry
    struct.pack_into('<Q',image,at,base+body)
changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b]
assert changed and all(any(at<=i<at+8 for at,_,_ in expected.values()) for i in changed)
backup=R/'native-backups/ConkerRecomp-v48-before-script-relations.exe'
if backup.exists():assert backup.read_bytes()==raw
else:shutil.copy2(exe,backup)
exe.write_bytes(image);new_hash=hashlib.sha256(image).hexdigest()
installer=R/'install_native_roster64.ps1';shutil.copy2(installer,R/'native-backups/v48-before-script-relations'/installer.name)
text=installer.read_text();assert text.count(old_hash)==1;installer.write_text(text.replace(old_hash,new_hash,1))
report=dict(original_sha256=old_hash,patched_sha256=new_hash,repairs=rows,changed_offsets=list(map(hex,changed)),
            changed_bytes=len(changed),code_bytes_unchanged=True,leaf_body_extents_verified=True,backup=str(backup))
(R/'native-v49-entry-fix.json').write_text(json.dumps(report,indent=2))
shutil.copy2(Path(__file__),R/'native-v49-entry-fix.py')
# Preserve the checkpoint whose first write failed decoding the old UTF8 notes.
tree=ast.parse((Path(__file__).parent/'apply_v49.py').read_text())
note=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='note' for t in n.targets))
note=note.replace('PID7696 ya no activo.','PID7696 detenido para actualizar; solo visible al consultar con elevacion.')
p=R/'ACTUAL.md';p.write_text(note+p.read_text(encoding='utf8'),encoding='utf8')
print(json.dumps({k:v for k,v in report.items() if k!='repairs'},indent=2))
