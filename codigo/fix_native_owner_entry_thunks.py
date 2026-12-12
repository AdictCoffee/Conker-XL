"""Retarget seven verified short FuncEntry jumps in the owned test executable.

Runtime detours write12 bytes, while MSVC ILT slots are five bytes. Direct
the FuncEntry at the same function body so installing a replacement cannot
overwrite neighboring entry jumps. All executable code remains unchanged.
"""
from pathlib import Path
import hashlib,json,struct,shutil,sys
R=Path(__file__).resolve().parent;exe=R/'native-test/ConkerRecomp.exe'
raw=exe.read_bytes();audit=json.loads((R/'native-current-entry-audit.json').read_text())
old_hash='c689e2447bab19903b3b03a5e337ad826deb21a77c4ad65c250140fb62c635cb'
assert hashlib.sha256(raw).hexdigest()==audit['executable_sha256']==old_hash
expected={0x150229E4:(0x1F39010,0x52C89,0x6D5C80),0x15051558:(0x1F3AA50,0x186B0,0x83D1A0),
 0x1505F298:(0x1F3B040,0x517CB,0x88A6A0),0x1506045C:(0x1F3B050,0x2B517,0x88E980),
 0x15084044:(0x1F3DC00,0x73DD,0xA1C5E0),0x151C9BA0:(0x1F4B430,0x1A974,0x3D4E50),
 0x1508DA1C:(0x1F3E0E0,0x2520C,0xA58370)}
pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0]
sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+40*i
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rv):return next(start+rv-lo for lo,size,start in sections if lo<=rv<lo+size)
unwind_rva,unwind_size=struct.unpack_from('<II',raw,opt+112+3*8)
unwind=[struct.unpack_from('<III',raw,offset(unwind_rva)+i) for i in range(0,unwind_size,12)]
image=bytearray(raw);rows=audit['short_entries']
assert {int(row['pc'],16) for row in rows}==set(expected)
for row in rows:
    pc=int(row['pc'],16);at,entry,body=expected[pc]
    assert (int(row['table_offset'],16),int(row['entry_rva'],16),int(row['body_rva'],16))==(at,entry,body)
    assert len(row['chain'])==1 and row['guest_size']>0
    assert raw[offset(entry)]==0xE9 and entry+5+struct.unpack_from('<i',raw,offset(entry)+1)[0]==body
    assert raw[offset(body):offset(body)+24].hex()==row['body_prefix']
    assert any(start==body and end>body+12 for start,end,_ in unwind)
    assert not any(body<int(other['body_rva'],16)<body+12 for other in audit['functions'])
    assert struct.unpack_from('<Q',raw,at)[0]==base+entry
    struct.pack_into('<Q',image,at,base+body)
    row['original_ilt_bytes']=raw[offset(entry):offset(entry)+15].hex()
changed=[i for i,(old,new) in enumerate(zip(raw,image)) if old!=new]
assert changed and all(any(at<=i<at+8 for at,_,_ in expected.values()) for i in changed)
backup=R/'native-backups/ConkerRecomp-before-owner-entry-fix.exe'
apply='--apply' in sys.argv
if apply:
    if backup.exists():assert backup.read_bytes()==raw
    else:shutil.copy2(exe,backup)
    exe.write_bytes(image)
report=dict(status='Applied' if apply else 'Inspected',original_sha256=old_hash,patched_sha256=hashlib.sha256(image).hexdigest(),
    repairs=rows,changed_bytes=len(changed),changed_offsets=list(map(hex,changed)),backup=str(backup),
    code_bytes_unchanged=True,exact_unwind_function_entries_verified=True,original_downloads_untouched=True)
(R/('native-owner-entry-fix.json' if apply else 'native-owner-entry-plan.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('repairs','changed_offsets')},indent=2))
