"""Find functions that read X (+0x14) and Z (+0x1C) floats from two different base registers and call/compute a sqrt: actor-actor separation candidates."""
import sys,struct,tomllib,re
from pathlib import Path
ROOT=Path.cwd();SOURCE=ROOT/'cbfd-native-source'
sys.path.insert(0,str(SOURCE/'recomp'));import unpack_rom
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS64,CS_MODE_BIG_ENDIAN
image=unpack_rom.unpack((ROOT/'baseline.z64').read_bytes())
unpack_rom.apply_rewrites(image,SOURCE/'recomp/code_rewrites.txt')
syms=tomllib.loads((SOURCE/'recomp/conker.us.syms.toml').read_text())
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS64|CS_MODE_BIG_ENDIAN)
out=[]
for s in syms['section']:
    for f in s.get('functions',[]):
        v=f['vram'];size=f.get('size',0)
        if not size or not (0x15000000<=v<0x15300000):continue
        r=s['rom']+v-s['vram']
        xs=set();zs=set();sq=0;c32c=0;subs=0;wx=set()
        for i in md.disasm(bytes(image[r:r+size]),v):
            if i.mnemonic=='lwc1':
                m=re.match(r'\$f\d+, (0x14|0x1c)\(\$(\w+)\)',i.op_str)
                if m:(xs if m.group(1)=='0x14' else zs).add(m.group(2))
            if i.mnemonic=='swc1':
                m=re.match(r'\$f\d+, (0x14|0x1c)\(\$(\w+)\)',i.op_str)
                if m:wx.add(m.group(1)+m.group(2))
            if i.mnemonic=='sqrt.s':sq+=1
            if i.mnemonic=='sub.s':subs+=1
            if '0x32c' in i.op_str:c32c+=1
        if len(xs)>=2 and len(zs)>=2 and sq and subs>=2 and any(w.startswith('0x14') for w in wx) and any(w.startswith('0x1c') for w in wx):
            out.append((c32c,f['name'],hex(size),sorted(xs),sorted(zs),sq,sorted(wx)))
for o in sorted(out,reverse=True)[:40]:print(o)

