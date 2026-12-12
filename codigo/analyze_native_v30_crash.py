import struct,tomllib,json
from pathlib import Path
from native_host_symbols import native_symbols
_,syms=native_symbols()
raw=Path('native-test/ConkerRecomp.exe').read_bytes()
pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24
sec=opt+struct.unpack_from('<H',raw,pe+20)[0]
sects=[struct.unpack_from('<8s6I',raw,sec+i*40) for i in range(struct.unpack_from('<H',raw,pe+6)[0])]
allf=tomllib.loads(Path('cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())['section']
def fileoff(rv):return next((t[4]+rv-t[2] for t in sects if t[2]<=rv<t[2]+t[3]),None)
for s in sects:
 if s[0].startswith(b'.text'):continue
 for at in range(s[4],s[4]+s[3]-15,8):
  ptr,delta,size=struct.unpack_from('<QII',raw,at);rv=ptr-0x140000000
  if not 0<=rv<0x1000000:continue
  for z in range(8):
   loc=fileoff(rv)
   if loc is None or raw[loc]!=233:break
   rv+=5+struct.unpack_from('<i',raw,loc+1)[0]
  if rv not in (0x47dc51,0x415210):continue
  print('ENTRY',hex(rv),hex(delta),hex(size))
  for section in allf:
   hits=[f for f in section.get('functions',[]) if f['vram']-section['vram']==delta and f['size']==size]
   if hits:print(section['name'],hits)
stack=Path('native-halt-thread-43852-stack.bin').read_bytes();ip=0x7ff6291adcd6;pos=0
offsets=[('rax',0x78),('rcx',0x80),('rdx',0x88),('rbx',0x90),('rsp',0x98),('rbp',0xa0),('rsi',0xa8),('rdi',0xb0),('r8',0xb8),('r9',0xc0),('r10',0xc8),('r11',0xd0),('r12',0xd8),('r13',0xe0),('r14',0xe8),('r15',0xf0)]
while True:
 pos=stack.find(struct.pack('<Q',ip),pos)
 if pos<0:break
 start=pos-0xf8
 if start>=0:
  flags=struct.unpack_from('<I',stack,start+0x30)[0]
  regs={n:hex(struct.unpack_from('<Q',stack,start+off)[0]) for n,off in offsets}
  print('POSSIBLE CONTEXT',hex(start),hex(flags),regs)
 pos+=8
