"""Read actual kernel words and list reviewed paging/audio boundaries."""
from pathlib import Path
import struct, sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
import capstone
raw=(ROOT/'raptor16-status64-v1.z64').read_bytes()
md=capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS64|capstone.CS_MODE_BIG_ENDIAN)
for lo,hi in [(0x1300,0x1444),(0x8180,0x8230)]:
    for ins in md.disasm(raw[lo:hi],0x10000000+lo):
        print(f'{ins.address:08X} {ins.bytes.hex()} {ins.mnemonic} {ins.op_str}')
print('Boundary immediate candidates in entire uncompressed kernel:')
for ins in md.disasm(raw[0x1000:0x2aad0],0x10001000):
    w=int.from_bytes(ins.bytes,'big')
    if w&65535 in (0x4b20,0x3b40,0x0fe0,0x0fd8,0x01fc,0x151f,0xa130):
        print(f'{ins.address:08X} {ins.bytes.hex()} {ins.mnemonic} {ins.op_str}')
