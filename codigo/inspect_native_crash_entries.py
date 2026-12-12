"""Resolve exact FuncEntry destinations for a saved native crash stack."""
import struct,tomllib,json,bisect
from pathlib import Path
R=Path(__file__).resolve().parent
raw=(R/'native-test/ConkerRecomp.exe').read_bytes();pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24
sec=opt+struct.unpack_from('<H',raw,pe+20)[0]
sects=[struct.unpack_from('<8s6I',raw,sec+i*40) for i in range(struct.unpack_from('<H',raw,pe+6)[0])]
allf=tomllib.loads((R/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())['section']
index={}
for s in allf:
    for f in s.get('functions',[]):index.setdefault((f['vram']-s['vram'],f['size']),[]).append(dict(section=s['name'],**f))
def fileoff(rv):return next((t[4]+rv-t[2] for t in sects if t[2]<=rv<t[2]+t[3]),None)
found={}
for s in sects:
    if s[0].startswith(b'.text'):continue
    for at in range(s[4],s[4]+s[3]-15,8):
        ptr,delta,size=struct.unpack_from('<QII',raw,at);rv=ptr-0x140000000
        if not 0<=rv<0x1000000 or (delta,size) not in index:continue
        for z in range(8):
            loc=fileoff(rv)
            if loc is None or raw[loc]!=233:break
            rv+=5+struct.unpack_from('<i',raw,loc+1)[0]
        found[rv]=index[(delta,size)]
starts=sorted(found);out=[]
for rv in (0x45073e,0x4588da,0x48219a,0x3aa05e,0x3a9ae0,0xa7e0e4):
    lo=starts[bisect.bisect_right(starts,rv)-1]
    out.append(dict(rva=hex(rv),entry=hex(lo),distance=rv-lo,possible_functions=found[lo]))
(R/'native-roster64-v35-crash-exact-entries.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
d=json.loads((R/'native-roster64-v35-match-a-read.json').read_text())['found'][0]
w=d['native_word_banks']
for o,b in zip(w['offsets'],w['banks']):
    print(o, [hex(i) for i in b[:18]], 'high', [hex(i) for i in b[32:36]], [hex(i) for i in b[51:55]])
