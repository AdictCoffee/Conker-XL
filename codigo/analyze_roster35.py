from pathlib import Path
import json,struct,bisect,sys
R=Path(__file__).resolve().parent
from native_host_symbols import native_symbols
_,syms=native_symbols();starts=sorted(syms)
out=[]
for rip in (0x7ff62918073e,0x7ff6291888da,0x7ff6291b219a,0x7ff6290da05e,0x7ff6290d9ae0,0x7ff6297ae0e4,0x7ff629896cfe):
    rva=rip-0x7ff628d30000;i=bisect.bisect_right(starts,rva)-1
    out.append(dict(rip=hex(rip),rva=hex(rva),nearest=syms[starts[i]],distance=hex(rva-starts[i]),within_unwind=rva<syms[starts[i]].get('native_end_rva',0)))
print(json.dumps(out,indent=2))
(R/'native-roster64-v35-crash-symbols.json').write_text(json.dumps(out,indent=2)+'\n')
raw=(R/'native-test/ConkerRecomp.exe').read_bytes();pe=struct.unpack_from('<I',raw,0x3c)[0];opt_size=struct.unpack_from('<H',raw,pe+20)[0];sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=pe+24+opt_size+i*40
    _,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
sys.path.insert(0,str(R/'python-libs'));from capstone import Cs,CS_ARCH_X86,CS_MODE_64
cs=Cs(CS_ARCH_X86,CS_MODE_64)
for hit in out[:3]:
    rva=int(hit['rva'],16);start=next(s+rva-v for v,n,s in sections if v<=rva<v+n)
    print(hit['rip'])
    for ins in cs.disasm(raw[start-40:start+70],rva-40):print(hex(ins.address),ins.mnemonic,ins.op_str)
d=json.loads((R/'native-roster64-v35-match-a-analysis.json').read_text())
print('Actor links',[(a['index'],a['bytes']['0x65'],round(a['pos'][1],2)) for a in d['actors']])
