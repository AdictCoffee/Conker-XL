"""Inspect or retarget the new status functions and camera hook entries."""
from pathlib import Path
import json,struct,hashlib,sys,shutil
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
exe=ROOT/'native-test/ConkerRecomp.exe';raw=exe.read_bytes();changed=bytearray(raw)
assert hashlib.sha256(raw).hexdigest()=='e69b1c7752be2c3dc4e77cfd4d86fcd381e13bd54f6baf892b5f9a243114da8d'
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0];sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);flags=struct.unpack_from('<I',raw,at+36)[0]
    sections.append((rva,vs,size,start,flags))
def offset(rva):return next(start+rva-lo for lo,_,size,start,_ in sections if lo<=rva<lo+size)
md=Cs(CS_ARCH_X86,CS_MODE_64);repairs=[]
import native_status_mask_support as statuses
for pc in sorted(statuses.new_owners):
    f=actors.functions[pc];matches=[]
    for at in range(0x1F373A0,0x1F4CD20,16):
        ptr,delta,size=struct.unpack_from('<QII',raw,at)
        if delta==pc-0x15000000 and size==f['size']:matches.append((at,ptr-base))
    assert len(matches)==1,(f['name'],matches)
    at,rva=matches[0];assert raw[offset(rva)]==0xE9
    body=rva+5+struct.unpack_from('<i',raw,offset(rva)+1)[0]
    assert any(lo<=body<lo+vs and flags&0x20000000 for lo,vs,_,_,flags in sections)
    covered=0;instructions=[]
    for ins in md.disasm(raw[offset(body):offset(body)+64],body):
        assert ins.address==body+covered and ins.mnemonic not in ('ret','int3','ud2')
        covered+=ins.size;instructions.append(ins.mnemonic+' '+ins.op_str)
        if covered>=12:break
    assert covered>=12
    struct.pack_into('<Q',changed,at,base+body)
    repairs.append(dict(name=f['name'],vram=hex(pc),size=f['size'],table_file_offset=hex(at),
        entry_rva=hex(rva),body_rva=hex(body),body_prefix=raw[offset(body):offset(body)+32].hex(),instructions=instructions,
        purpose='status replacement; native camera callbacks preserved'))
changes=[i for i,(a,b) in enumerate(zip(raw,changed)) if a!=b]
assert all(any(int(r['table_file_offset'],16)<=i<int(r['table_file_offset'],16)+8 for r in repairs) for i in changes)
apply='--apply' in sys.argv;backup=ROOT/'native-backups/ConkerRecomp-before-status-entry-fix.exe'
if apply:
    build=json.loads((ROOT/'native-actor-status-build.json').read_text())
    for suffix in ('code-check','branch-check','mask-check','render-check','contact-check','literals-check','routines-check','inherited-code-check'):
        proof=json.loads((ROOT/f'native-actor-status-{suffix}.json').read_text())
        assert proof['result']=='PASSED' and proof['tested_mod_sha256']==build['sha256']
    assert json.loads((ROOT/'native-actor-status-imports-check.json').read_text())['status']=='PASSED'
    if backup.exists():assert backup.read_bytes()==raw
    else:shutil.copy2(exe,backup)
    exe.write_bytes(changed)
report=dict(status='Applied' if apply else 'Inspected; not applied',original_sha256=hashlib.sha256(raw).hexdigest(),
    patched_sha256=hashlib.sha256(changed).hexdigest(),repairs=repairs,changed_bytes=len(changes),
    executable_code_bytes_unchanged=True,backup=str(backup),original_downloads_untouched=True)
(ROOT/('native-status-entry-fix.json' if apply else 'native-status-entry-inspection.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='repairs'},indent=2))
