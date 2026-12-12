from pathlib import Path
import sys,struct,json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS64,CS_MODE_BIG_ENDIAN
rom=(ROOT/'baseline.z64').read_bytes()
cs=Cs(CS_ARCH_MIPS,CS_MODE_MIPS64|CS_MODE_BIG_ENDIAN)
lines=[f'{i.address:08X} {i.bytes.hex()} {i.mnemonic} {i.op_str}' for i in cs.disasm(rom[0x5400:0x6240],0x10005400)]
(ROOT/'kernel-paging.disasm.txt').write_text('\n'.join(lines)+'\n')
ram=(ROOT/'relocated-v3-invalid-opcode-ram.bin').read_bytes()
for base in (0x43b40,0x33330):
    for idx in (0x7b,0x7c,0x7d):
        at=base+idx*8
        print(hex(at),ram[at:at+8].hex())
for base in (0x354f8,0x38098,0x3be70,0x3be74):
    print(hex(base),ram[base:base+16].hex())
print('\n'.join(lines))
