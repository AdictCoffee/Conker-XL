"""Disassemble retail MIPS. Usage: START END (hex vram; cwd = version folder)"""
import sys,struct,tomllib
from pathlib import Path
ROOT=Path.cwd();SOURCE=ROOT/'cbfd-native-source'
sys.path.insert(0,str(SOURCE/'recomp'));import unpack_rom
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS64,CS_MODE_BIG_ENDIAN
image=unpack_rom.unpack((ROOT/'baseline.z64').read_bytes())
unpack_rom.apply_rewrites(image,SOURCE/'recomp/code_rewrites.txt')
syms=tomllib.loads((SOURCE/'recomp/conker.us.syms.toml').read_text())
names={}
for s in syms['section']:
    for f in s.get('functions',[]):names[f['vram']]=f['name']
secs=[s for s in syms['section'] if s.get('size')]
lo,hi=int(sys.argv[1],16),int(sys.argv[2],16)
s=next(s for s in secs if s['vram']<=lo<s['vram']+s['size'])
r=s['rom']+lo-s['vram']
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS64|CS_MODE_BIG_ENDIAN)
for i in md.disasm(bytes(image[r:r+hi-lo]),lo):
    extra=''
    if i.mnemonic=='jal':
        t=int(i.op_str,16);extra='  ; '+names.get(t,'?')
    print(f'{i.address:08x} {i.mnemonic} {i.op_str}{extra}')
