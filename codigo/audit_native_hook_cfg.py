"""Disassemble reachable native instructions from true FuncEntry bodies.

The old linear dump began in instruction middles and .pdata fragments do not
bound whole functions. This audit follows direct CFG edges from known entries,
reports unresolved edges, and never treats candidates as verified callbacks.
"""
from pathlib import Path
import json,struct,sys,hashlib,collections
from native_host_symbols import native_symbols
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64,CS_GRP_JUMP,CS_GRP_RET
from capstone.x86 import X86_OP_IMM
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24
count=struct.unpack_from('<H',raw,pe+6)[0];optsize=struct.unpack_from('<H',raw,pe+20)[0]
sections=[]
for i in range(count):
    at=opt+optsize+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    sections.append((rva,size,start,struct.unpack_from('<I',raw,at+36)[0]))
def offset(rva):return next(start+rva-lo for lo,size,start,_ in sections if lo<=rva<lo+size)
def executable(rva):return any(lo<=rva<lo+size and flags&0x20000000 for lo,size,_,flags in sections)
base,mapped=native_symbols();ordered=sorted(mapped)
md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
def resolve(address):
    for _ in range(8):
        at=offset(address)
        if raw[at]!=0xE9:return address
        address+=5+struct.unpack_from('<i',raw,at+1)[0]
    raise AssertionError('Too many entry jumps')
results=[]
pi_mode='--pi' in sys.argv
camera_mode='--status-camera' in sys.argv
if camera_mode:guests=('0x15019464','0x1510b9d0')
elif pi_mode:
    import native_actor_pool_support as actor_pool
    guests=(hex(actor_pool.owner(0x150A1B70)),)
else:guests=('0x1502ccfc','0x15126378','0x15186794')
for guest in guests:
    lo=next(rva for rva,f in mapped.items() if f['guest_pc']==guest)
    upper=next((rva for rva in ordered if rva>lo),lo+0x40000)
    queue=collections.deque([lo]);seen={};calls=[];unresolved=[];outside=[];native_switches=[]
    while queue:
        pc=queue.popleft()
        if pc in seen:continue
        if not lo<=pc<upper:
            outside.append(hex(pc));continue
        at=offset(pc)
        ins=next(md.disasm(raw[at:at+15],pc,count=1),None)
        assert ins,(guest,hex(pc))
        seen[pc]=f'{ins.mnemonic} {ins.op_str}'
        next_pc=pc+ins.size
        if ins.mnemonic=='call':
            if ins.operands and ins.operands[0].type==X86_OP_IMM:
                target=ins.operands[0].imm;body=resolve(target) if executable(target) else target
                f=mapped.get(body)
                calls.append({'call_rva':hex(pc),'target_rva':hex(target),'resolved_target_rva':hex(body),
                    'known_guest':f['guest_pc'] if f else None,
                    'callee_prefix':raw[offset(body):offset(body)+32].hex() if executable(body) else None})
            else:unresolved.append({'rva':hex(pc),'instruction':seen[pc],'kind':'indirect call'})
            queue.append(next_pc)
        elif ins.group(CS_GRP_RET):pass
        elif ins.group(CS_GRP_JUMP):
            if ins.operands and ins.operands[0].type==X86_OP_IMM:queue.append(ins.operands[0].imm)
            elif camera_mode and pc==0x69E6B8:
                assert seen.get(0x69E697)=='cmp rdx, 0x22'
                assert seen.get(0x69E6A4)=='movzx eax, byte ptr [r9 + rdx + 0x69f15c]'
                assert seen.get(0x69E6AD)=='mov ecx, dword ptr [r9 + rax*4 + 0x69f144]'
                assert seen.get(0x69E69D)=='lea r9, [rip - 0x69e6a4]'
                indices=raw[offset(0x69F15C):offset(0x69F15C)+35]
                assert max(indices)<6
                targets=list(struct.unpack_from('<6I',raw,offset(0x69F144)))
                assert all(lo<=target<upper for target in targets)
                queue.extend(targets[i] for i in indices)
                native_switches.append({'jump_rva':hex(pc),'index_table_rva':'0x69f15c','target_table_rva':'0x69f144','bounds':35,'indices':list(indices),'image_relative_targets':list(map(hex,targets))})
            elif pi_mode and pc==0x213D60:
                assert seen.get(0x213D1C)=='cmp edx, 0x1a'
                assert seen.get(0x213D51)=='mov eax, dword ptr [r8 + rdx*4 + 0x214e54]'
                assert seen.get(0x213D3E)=='lea r8, [rip - 0x213d45]'
                targets=list(struct.unpack_from('<26I',raw,offset(0x214E54)))
                assert all(lo<=target<upper for target in targets)
                queue.extend(targets)
                native_switches.append({'jump_rva':hex(pc),'table_rva':'0x214e54','bounds':26,
                    'image_relative_targets':list(map(hex,targets))})
            else:unresolved.append({'rva':hex(pc),'instruction':seen[pc],'kind':'indirect jump'})
            if ins.mnemonic!='jmp':queue.append(next_pc)
        else:queue.append(next_pc)
    # No instruction can be reached at an address inside another decoded
    # instruction. Reject that instead of presenting phantom call targets.
    instruction_addresses=sorted(seen)
    for edge in unresolved:
        edge['previous_reachable_instructions']=[{'rva':hex(pc),'instruction':seen[pc]} for pc in instruction_addresses
            if int(edge['rva'],16)-72<=pc<int(edge['rva'],16)]
    for a,b in zip(instruction_addresses,instruction_addresses[1:]):
        ins=next(md.disasm(raw[offset(a):offset(a)+15],a,count=1))
        assert a+ins.size<=b,(guest,hex(a),hex(b),'Overlapping instruction paths')
    results.append({'guest':guest,'true_body_rva':hex(lo),'next_guest_body_rva':hex(upper),
        'first_unwind_fragment_end':hex(mapped[lo].get('native_end_rva',lo)),
        'decoded_reachable_instructions':len(seen),'calls':sorted(calls,key=lambda r:int(r['call_rva'],16)),
        'unknown_native_call_candidates':[c for c in calls if c['known_guest'] is None],
        'unresolved_indirect_edges':unresolved,'outside_direct_edges':sorted(set(outside)),
        'native_switches':native_switches,
        'status':'Read-only call candidates; source/ABI attribution still required',
        'entry_instructions':[{ 'rva':hex(pc),'instruction':text} for pc,text in sorted(seen.items())[:28]]})
report={'executable_sha256':hashlib.sha256(raw).hexdigest(),'changed_bytes':False,'functions':results}
(ROOT/('native-status-hook-cfg-audit.json' if camera_mode else 'native-pi-cfg-audit.json' if pi_mode else 'native-hook-cfg-audit.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps([{k:v for k,v in r.items() if k not in ('calls','entry_instructions','unknown_native_call_candidates')}|{'unknown_calls':len(r['unknown_native_call_candidates'])} for r in results],indent=2))
