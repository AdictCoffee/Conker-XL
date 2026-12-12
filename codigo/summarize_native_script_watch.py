from pathlib import Path
import sys,json,struct,bisect
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'python-libs'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
md=Cs(CS_ARCH_X86,CS_MODE_64)
d=json.loads((R/'native-roster64-v39-writer-exception.json').read_text())
print('WRITES',len(d['writes']),'DETACH',d['detach_ok'],'RESTORED',d['debug_registers_restored'])
last=None
for i,w in enumerate(d['writes']):
    rec=bytes.fromhex(w['actor']);state=(rec[0x232],struct.unpack_from('>I',rec,0x218)[0],struct.unpack_from('>H',rec,0x21c)[0])
    if state==last:continue
    last=state
    print('CHANGE',i,'rip',w['rip'],'bits',w['watch_bits'],'type/ptr/timer',state,'current',w['current_actor'],'registers',w['registers'])
    code=bytes.fromhex(w['code_bytes']);rip=int(w['rip'],16)
    print('CODE',code.hex())
    for x in md.disasm(code,rip-48):
        if x.address>=rip-20:print(hex(x.address),x.mnemonic,x.op_str)
e=d['exceptions'][0];data=bytes.fromhex(e['contexts']['rbx'])
if len(data)>=256:
    for i,v in enumerate(struct.unpack_from('<32Q',data)):print('FAULT r'+str(i),hex(v))
print('FAULTCTX STACK',e['registers']['rsp'],len(bytes.fromhex(e['stack'])))
