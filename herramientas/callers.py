import sys,struct,tomllib
from pathlib import Path
ROOT=Path.cwd();SOURCE=ROOT/'cbfd-native-source'
sys.path.insert(0,str(SOURCE/'recomp'));import unpack_rom
image=unpack_rom.unpack((ROOT/'baseline.z64').read_bytes())
unpack_rom.apply_rewrites(image,SOURCE/'recomp/code_rewrites.txt')
syms=tomllib.loads((SOURCE/'recomp/conker.us.syms.toml').read_text())
tg=set(int(x,16) for x in sys.argv[1:])
for s in syms['section']:
    if not s.get('size'):continue
    for f in s.get('functions',[]):
        r=s['rom']+f['vram']-s['vram']
        if not 0<=r<len(image):continue
        for o in range(0,min(f['size'],len(image)-r),4):
            w=struct.unpack_from('>I',image,r+o)[0]
            if w>>26==3 and ((f['vram']&0xF0000000)|((w&0x3FFFFFF)<<2)) in tg:print(f['name'],hex(f['vram']+o),'->',hex((f['vram']&0xF0000000)|((w&0x3FFFFFF)<<2)))
