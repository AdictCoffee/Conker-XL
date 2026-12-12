from pathlib import Path
import sys,struct
import native_actor_pool_support as a
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
for pc,f in a.functions.items():
    if not 0x15000000<=pc<0x15200000:continue
    for site in range(pc,pc+f['size'],4):
        w=a.word(site)
        if (w>>26,w&65535) not in ((40,0x232),(43,0x218)):continue
        print('SITE',hex(site),'OWNER',f['name'])
        lo=max(pc,site-40);hi=min(pc+f['size'],site+32)
        for x in md.disasm(b''.join(struct.pack('>I',a.word(i)) for i in range(lo,hi,4)),lo):print(hex(x.address),x.mnemonic,x.op_str)
