"""Disassemble an explicit native PE range for local crash diagnosis."""
from pathlib import Path
import struct,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24
count=struct.unpack_from('<H',raw,pe+6)[0];opt_size=struct.unpack_from('<H',raw,pe+20)[0]
sections=[]
for i in range(count):
    at=opt+opt_size+i*40
    virtual,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    sections.append((rva,size,start))
def offset(rva):return next(start+rva-base for base,size,start in sections if base<=rva<base+size)
start=int(sys.argv[1],16);end=int(sys.argv[2],16)
assert 0<end-start<=2048
md=Cs(CS_ARCH_X86,CS_MODE_64)
for ins in md.disasm(raw[offset(start):offset(start)+(end-start)],start):
    print(f'{ins.address:08X} {ins.mnemonic:9} {ins.op_str}')
