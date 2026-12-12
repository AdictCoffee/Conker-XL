"""Inspect exact game FuncEntry rows for the current experimental replacements."""
from pathlib import Path
import struct,json,hashlib,tomllib
R=Path(__file__).resolve().parent;raw=(R/'native-test/ConkerRecomp.exe').read_bytes()
pe=struct.unpack_from('<I',raw,60)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0]
sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+40*i
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    sections.append((rva,vs,size,start))
def offset(rv):return next(start+rv-lo for lo,vs,size,start in sections if lo<=rv<lo+size)
syms=tomllib.loads((R/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
functions={f['name']:f for s in syms['section'] for f in s.get('functions',[])}
build=json.loads((R/'native-roster64-build.json').read_text())
rows=[]
for name in build['replacements']:
    f=functions[name];pc=f['vram']
    if not 0x15000000<=pc<0x15200000:continue
    matches=[]
    for at in range(0x1F373A0,0x1F4CD20,16):
        ptr,delta,size=struct.unpack_from('<QII',raw,at)
        if delta==pc-0x15000000 and size in (0,f['size']):matches.append((at,ptr,size))
    assert len(matches)==1,(name,matches)
    at,ptr,size=matches[0];rv=ptr-base;body=rv;chain=[]
    for _ in range(8):
        loc=offset(body)
        if raw[loc]!=0xE9:break
        next_body=body+5+struct.unpack_from('<i',raw,loc+1)[0];chain.append([hex(body),hex(next_body)]);body=next_body
    rows.append(dict(name=name,pc=hex(pc),table_offset=hex(at),entry_rva=hex(rv),body_rva=hex(body),
        chain=chain,body_prefix=raw[offset(body):offset(body)+24].hex(),guest_size=size))
report=dict(executable_sha256=hashlib.sha256(raw).hexdigest(),mod_sha256=build['sha256'],functions=rows,
            short_entries=[r for r in rows if r['chain']])
(R/'native-current-entry-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report['short_entries'],indent=2))
