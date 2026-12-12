"""Display one explicit current-ROM code range; never writes the ROM."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
from rom_tool import unpack
name=sys.argv[1];start=int(sys.argv[2],16);end=int(sys.argv[3],16)
assert 0x15000000<=start<end<=0x151fe000
code=b''.join(unpack((ROOT/(name+'.z64')).read_bytes(),511)[0])
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
for i in md.disasm(code[start-0x15000000:end-0x15000000],start):
    print(f'{i.address:08X} {i.bytes.hex().upper()} {i.mnemonic:9} {i.op_str}')
