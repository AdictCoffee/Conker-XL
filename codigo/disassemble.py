from pathlib import Path
import sys, json, struct, re
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'python-libs'))
import capstone
game=(ROOT/'game.bin').read_bytes()
info=json.loads((ROOT/'rom_inventory.json').read_text())
md=capstone.Cs(capstone.CS_ARCH_MIPS,capstone.CS_MODE_MIPS64|capstone.CS_MODE_BIG_ENDIAN)
md.skipdata=True
addresses={0x8008FD8C:'participant_count',0x8008FD90:'human_count',0x800CC2D0:'actor_array',0x800E0BCC:'participant_mask_16',0x800D18A0:'actor_mask_16',0x8008FDD4:'multiplayer_data'}
lines=[]
last_lui={}
refs=[]
for ins in md.disasm(game[:info['code_size']],0x15000000):
    word=int.from_bytes(ins.bytes,'big')
    op=word>>26; rs=(word>>21)&31; rt=(word>>16)&31
    imm=word&0xffff; signed=imm if imm<0x8000 else imm-0x10000
    note=''
    if op==15:
        last_lui[rt]=(imm<<16,ins.address)
    elif op in (9,13,32,33,35,36,37,40,41,43,49,57):
        high=last_lui.get(rs)
        if high and ins.address-high[1]<64:
            addr=(high[0]+signed)&0xffffffff if op!=13 else high[0]|imm
            if addr in addresses or 0x800CC2D0<=addr<0x800D1548:
                note=f' ; reference {addr:08X} {addresses.get(addr,"actor_array_field")}'
                refs.append({'pc':hex(ins.address),'instruction':f'{ins.mnemonic} {ins.op_str}','target':hex(addr),'lui_pc':hex(high[1])})
    lines.append(f'{ins.address:08X} {word:08X} {ins.mnemonic:9} {ins.op_str}{note}')
(ROOT/'game.disasm.txt').write_text('\n'.join(lines)+'\n')
(ROOT/'static_refs.json').write_text(json.dumps(refs,indent=2)+'\n')
print(f'Disassembled {len(lines)} instructions; {len(refs)} candidate references')
for ref in refs:
    if int(ref['target'],16) in addresses:
        print(ref)
