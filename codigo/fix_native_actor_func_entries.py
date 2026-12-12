"""Retarget attributed actor FuncEntry pointers; never patch native code here."""
from pathlib import Path
import json,hashlib,struct,shutil,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
exe=ROOT/'native-test/ConkerRecomp.exe';raw=exe.read_bytes();modified=bytearray(raw)
audit=json.loads((ROOT/'native-actor-func-tables.json').read_text())
assert hashlib.sha256(raw).hexdigest()==audit['executable_sha256']=='fd100916f26a421315e9345a68232997052c32c639b086835389b64ee8ee1d54'
assert audit['required_actor_functions']==audit['attributed_actor_functions']==418 and not audit['unresolved']
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0]
sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);flags=struct.unpack_from('<I',raw,at+36)[0]
    sections.append((rva,vs,size,start,flags))
def offset(rva):return next(start+rva-lo for lo,_,size,start,_ in sections if lo<=rva<lo+size)
def executable(rva):return any(lo<=rva<lo+vs and flags&0x20000000 for lo,vs,_,_,flags in sections)
md=Cs(CS_ARCH_X86,CS_MODE_64);rows=[]
bodies=[int(r['resolved_body_rva'],16) for r in audit['functions']]
assert len(set(bodies))==418,'Shared original native bodies need separate attribution'
for r in audit['functions']:
    if not r['short_thunk']:continue
    assert r['neighbor_sequence_verified'] and len(r['jump_chain'])==1
    at=int(r['table_file_offset'],16);entry=int(r['entry_rva'],16);body=int(r['resolved_body_rva'],16)
    assert struct.unpack_from('<Q',raw,at)[0]==base+entry
    assert raw[offset(entry)]==0xE9 and entry+5+struct.unpack_from('<i',raw,offset(entry)+1)[0]==body
    assert executable(body) and raw[offset(body):offset(body)+24].hex()==r['body_prefix']
    assert not any(body<x<body+12 for x in bodies)
    instructions=[];covered=0
    for i in md.disasm(raw[offset(body):offset(body)+64],body):
        assert i.address==body+covered
        assert i.mnemonic not in ('ret','int3','ud2'),'Native entry too short for12B patch'
        instructions.append({'rva':hex(i.address),'size':i.size,'assembly':i.mnemonic+' '+i.op_str})
        covered+=i.size
        if covered>=12:break
    assert covered>=12
    struct.pack_into('<Q',modified,at,base+body)
    rows.append({**r,'old_pointer':hex(base+entry),'new_pointer':hex(base+body),'entry_instructions':instructions})
assert len(rows)==404
changed=[i for i,(a,b) in enumerate(zip(raw,modified)) if a!=b]
assert all(any(int(r['table_file_offset'],16)<=i<int(r['table_file_offset'],16)+8 for r in rows) for i in changed)
apply='--apply' in sys.argv;backup=ROOT/'native-backups/ConkerRecomp-before-actor-entry-fix.exe'
if apply:
    for name in ('native-actor-pool-code-check.json','native-actor-pool-inherited-code-check.json','native-actor-pool-branch-check.json'):
        proof=json.loads((ROOT/name).read_text());assert proof['result']=='PASSED'
    if backup.exists():assert backup.read_bytes()==raw
    else:shutil.copy2(exe,backup)
    exe.write_bytes(modified)
report={'status':'Applied' if apply else 'Inspected; not applied','original_sha256':hashlib.sha256(raw).hexdigest(),
    'patched_sha256':hashlib.sha256(modified).hexdigest(),'table_provenance':'native-actor-func-tables.json',
    'repairs':rows,'changed_bytes':len(changed),'changed_byte_offsets':[hex(i) for i in changed],
    'executable_code_bytes_unchanged':True,'backup':str(backup),'original_downloads_untouched':True}
(ROOT/('native-actor-entry-fix.json' if apply else 'native-actor-entry-plan.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('repairs','changed_byte_offsets')},indent=2))
