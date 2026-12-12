"""Retarget only the experimental copy's12 exact FuncEntry pointer rows."""
from pathlib import Path
import json,struct,hashlib,shutil,sys
R=Path(__file__).resolve().parent;exe=R/'native-test/ConkerRecomp.exe';raw=exe.read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
audit=json.loads((R/'native-current-entry-audit.json').read_text());assert sha(raw)==audit['executable_sha256']=='f2cdbe98c7ce03704d24a9afa7f7aa1d50b5f132cf5ccc6c6443b4822967b005'
rows=audit['short_entries'];assert len(rows)==12
expected={f['function']for f in json.loads((R/'raptor128-dispatch-input.json').read_text())['functions']};assert {r['name']for r in rows}==expected
pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0];sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
 at=opt+struct.unpack_from('<H',raw,pe+20)[0]+40*i;vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rv):return next(start+rv-lo for lo,size,start in sections if lo<=rv<lo+size)
ur,us=struct.unpack_from('<II',raw,opt+112+3*8);unwind=[struct.unpack_from('<III',raw,offset(ur)+i)for i in range(0,us,12)]
sys.path.insert(0,str(R/'python-libs'));from capstone import Cs,CS_ARCH_X86,CS_MODE_64
md=Cs(CS_ARCH_X86,CS_MODE_64);image=bytearray(raw)
for row in rows:
 at=int(row['table_offset'],16);entry=int(row['entry_rva'],16);body=int(row['body_rva'],16)
 assert len(row['chain'])==1 and raw[offset(entry)]==0xE9
 assert entry+5+struct.unpack_from('<i',raw,offset(entry)+1)[0]==body
 assert raw[offset(body):offset(body)+24].hex()==row['body_prefix']
 decoded=list(md.disasm(raw[offset(body):offset(body)+64],body));span=0
 for ins in decoded:
  assert ins.mnemonic not in('ret','jmp','int3'),(row['name'],ins.mnemonic,span)
  span+=ins.size
  if span>=12:break
 assert span>=12
 records=[(a,b)for a,b,u in unwind if a<=body<b]
 if records:assert records[0][0]==body and records[0][1]>=body+span
 row['verified_prologue_bytes']=span;row['unwind_extent']=[hex(x)for x in records[0]]if records else'leaf: decoded instruction span'
 assert not any(body<int(o['body_rva'],16)<body+12 for o in audit['functions'])
 assert struct.unpack_from('<Q',raw,at)[0]==base+entry
 struct.pack_into('<Q',image,at,base+body)
changed=[i for i,(a,b)in enumerate(zip(raw,image))if a!=b];assert changed
assert all(any(int(r['table_offset'],16)<=i<int(r['table_offset'],16)+8 for r in rows)for i in changed)
backup=R/'ConkerRecomp-base64-before128.exe';assert not backup.exists();shutil.copy2(exe,backup);exe.write_bytes(image)
report=dict(result='PASSED',original_sha256=sha(raw),patched_sha256=sha(image),repairs=rows,changed_bytes=len(changed),code_bytes_unchanged=True,scope='Only experimental copy; original64 executable untouched')
(R/'raptor128-entry-repairs.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps({k:v for k,v in report.items()if k!='repairs'}))
