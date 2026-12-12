"""Validate the original candidate list sites and native replacement boundaries."""
from pathlib import Path
import struct,tomllib,json,bisect
ROOT=Path(__file__).resolve().parent
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
functions={f['vram']:f for s in syms['section'] for f in s.get('functions',[])}
starts=sorted(functions);game=(ROOT/'game.bin').read_bytes()
sites={0x1508A220:0x244B05DC,0x1508A224:0x244909DC,
       0x1508B9F8:0x266805DC,0x1508B9FC:0x266A09DC,
       0x1508BF88:0x246A05DC,0x1508BF8C:0x1A600014,0x1508BF90:0x246B09DC,
       0x1508A264:0x00035100,0x1508BA84:0x000B1900,0x1508C088:0x00071100,
       0x1508BA88:0x24650010,0x1508C094:0x24450010,
       0x1508A280:0x24040040,0x1508A63C:0x29810010,
       0x1508A64C:0x24050010,0x1508A690:0x24040040}
owners={};actual={}
for pc,expected in sites.items():
    w=struct.unpack_from('>I',game,pc-0x15000000)[0]
    actual[hex(pc)]=f'{w:08x}'
    assert w==expected,(hex(pc),hex(w),hex(expected))
    owner=starts[bisect.bisect_right(starts,pc)-1]
    assert pc<owner+functions[owner]['size']
    owners[owner]=functions[owner]
risks=[]
for lo,f in sorted(owners.items()):
    hi=lo+f['size'];indirect=[];external=[]
    for pc in range(lo,hi,4):
        w=struct.unpack_from('>I',game,pc-0x15000000)[0];op=w>>26;rs=w>>21&31
        if op==0 and w&63==8 and rs!=31:indirect.append(hex(pc))
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            d=(w&65535)-(65536 if w&32768 else 0)
            if not lo<=pc+4+d*4<hi:external.append(hex(pc))
    risks.append({'function':f,'indirect_jumps':indirect,'external_branches':external})
report={'sites':actual,'functions':risks,'capacity':64,'live_count':16}
(ROOT/'native-candidates-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
