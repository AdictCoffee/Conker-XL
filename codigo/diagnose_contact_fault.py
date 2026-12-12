"""Read-only fault evidence; no process access."""
from pathlib import Path
import struct,json,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
from rom_tool import unpack
ram=(ROOT/'contact77-v1-hit-fault-ram.bin').read_bytes()
code=b''.join(unpack((ROOT/'raptor16-contact77-v1.z64').read_bytes(),511)[0])
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
u32=lambda x:struct.unpack_from('>I',ram,x)[0]
def dis(a,b):
    print('\nSPAN',hex(a),hex(b))
    for ins in md.disasm(code[a-0x15000000:b-0x15000000],a):print(f'{ins.address:08x} {ins.bytes.hex()} {ins.mnemonic} {ins.op_str}')
for a,b in [(0x1502db84,0x1502dc90),(0x1502dcd8,0x1502dd24),(0x1505d72c,0x1505d830),(0x150bdd34,0x150bddf8),(0x1502fd70,0x1502fe60)]:dis(a,b)
actors=[]
for n in range(78):
    at=0x418000+n*0x32c
    if u32(at) or any(ram[at:at+8]):
        actors.append({'slot':n,'head':ram[at:at+16].hex(),'flags':hex(u32(at+0xf8)),
            'model_type':ram[at+4],'state':hex(u32(at+0x31c)),'render':hex(u32(at+0x1d4)),
            'model_asset':hex(u32(0xd19a0+ram[at+4]*4)),
            'model_secondary':hex(u32(0xd1c90+ram[at+4]*4))})
print(json.dumps({'actors':actors,'contact':[hex(u32(0x433020+n*4)) for n in range(3)],
    'stack':[{ 'offset':hex(n),'word':hex(u32(0x31188+n))} for n in range(0,0x80,4)],
    'code_page_fault':hex(u32(0x43b40+0x2d*8))},indent=2))
(ROOT/'contact77-v1-fault-actors.json').write_text(json.dumps(actors,indent=2)+'\n')
