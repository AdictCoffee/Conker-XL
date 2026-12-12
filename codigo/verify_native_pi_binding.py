"""Attribute the existing ROM-read callback from its reachable native call."""
from pathlib import Path
import json,struct,hashlib,sys
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
audit=json.loads((ROOT/'native-pi-cfg-audit.json').read_text())
assert audit['executable_sha256']==hashlib.sha256(raw).hexdigest()
f=audit['functions'][0];assert f['guest']=='0x150a11c4' and f['native_switches']
candidate=next(r for r in f['calls'] if r['call_rva']=='0x214647')
assert candidate['resolved_target_rva']=='0x108130'
near=[r for r in f['calls'] if r['call_rva'] in ('0x214612','0x214652')]
assert len(near)==2 and all(r['callee_prefix'].startswith('c20000') for r in near)
source=(ROOT/'cbfd-native-source/host/src/ultra_extras.cpp').read_text()
assert 'ctx->r2 = read_rom_word(rdram, (uint32_t)ctx->r4, ctx->r5);' in source
pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24;sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rva):return next(start+rva-lo for lo,size,start in sections if lo<=rva<lo+size)
body=0x108130;prefix=raw[offset(body):offset(body)+32]
assert prefix.hex()==candidate['callee_prefix']
md=Cs(CS_ARCH_X86,CS_MODE_64)
instructions=[]
for ins in md.disasm(raw[offset(body):offset(body)+80],body):
    instructions.append(ins.mnemonic+' '+ins.op_str)
    if ins.mnemonic=='ret':break
assert 'mov r8, qword ptr [rdx + 0x28]' in instructions
assert 'mov edx, dword ptr [rdx + 0x20]' in instructions
assert 'mov qword ptr [rbx + 0x10], rcx' in instructions
assert 'call 0x107d40' in instructions
report={'status':'Verified original ROM-read ABI and reachable caller','executable_sha256':hashlib.sha256(raw).hexdigest(),
    'guest_call_pc':'0x150a1b70','native_call_rva':'0x214647','host_body_rva':hex(body),
    'body_prefix':prefix.hex(),'instructions':instructions,'source':'host/src/ultra_extras.cpp',
    'guest_stack_adjustment':0,'surrounding_pi_access_callbacks_verified_empty':True,
    'other_unresolved_caller_edges':f['unresolved_indirect_edges'],'runtime_forwarding_tested':False}
(ROOT/'native-pi-binding.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
