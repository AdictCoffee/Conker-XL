"""Classify exact floating bank operations and hook constraints; no ROM edit."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
from rom_tool import unpack
name='raptor16-render77-v1';parts,_,data,*_=unpack((ROOT/(name+'.z64')).read_bytes(),511)
code=b''.join(parts);md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
words=struct.unpack('>'+str(len(code)//4)+'I',code)
def control(w):
    op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31
    return op in (1,2,3,4,5,6,7,20,21,22,23) or op==0 and w&63 in (8,9) or op==17 and rs==8
targets=set()
for n,w in enumerate(words):
    op=w>>26;rs=(w>>21)&31
    if op in (2,3):targets.add(((0x15000000+n*4+4)&0xf0000000)|((w&0x3ffffff)<<2))
    elif op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
        si=(w&65535)-(65536 if w&32768 else 0)
        targets.add(0x15000000+n*4+4+si*4)
banks=(0x17a8,0x17e8,0x1828,0x1868)
refs=json.loads((ROOT/'computed-resource-bank-refs.json').read_text())['accesses']
selected={}
for ref in refs:
    offset=int(ref['resource_offset'],16)
    if not 0x17a8<=offset<0x18a8:continue
    pc=int(ref['pc'],16);n=(pc-0x15000000)//4;w=words[n]
    bank=max(b for b in banks if b<=offset)
    item=selected.setdefault(pc,{'pc':hex(pc),'bank':hex(bank),'source_offsets':[],
        'word':f'{w:08x}','op':w>>26,'base_register':(w>>21)&31,'target_register':(w>>16)&31,
        'in_delay_slot':control(words[n-1]),'next_control':control(words[n+1]),
        'next_is_direct_target':pc+4 in targets,
        'previous_is_delay_slot':control(words[n-2]),'memory_is_direct_target':pc in targets,
        'context':[f'{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}' for i in md.disasm(code[(n-2)*4:(n+4)*4],pc-8)]})
    item['source_offsets'].append(ref['resource_offset'])
report={'rom':name,'candidate_count':len(selected),'bank_candidates':list(selected.values()),
        'limitations':['Bounded resource provenance may miss stack spills, aliases or calls','No layout or ROM modification','Shared initialization loop also writes relationship rows; its count cannot be widened alone']}
(ROOT/'resource-float-bank-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'candidate_count':len(selected),'by_bank':{hex(b):sum(r['bank']==hex(b) for r in selected.values()) for b in banks},
      'constrained_hooks':[{k:r[k] for k in ('pc','op','in_delay_slot','next_control','next_is_direct_target')} for r in selected.values() if r['in_delay_slot'] or r['next_control'] or r['next_is_direct_target']],
      'previous_hook_constraints':[{k:r[k] for k in ('pc','previous_is_delay_slot','memory_is_direct_target')} for r in selected.values() if r['previous_is_delay_slot'] or r['memory_is_direct_target']],
      'opcodes':sorted({r['op'] for r in selected.values()})},indent=2))
