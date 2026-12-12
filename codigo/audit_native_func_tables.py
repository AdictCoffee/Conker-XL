"""Attribute FuncEntry arrays by consecutive ordered original section entries.

Single offset/size matches are insufficient: overlays can share them. This
read-only audit requires at least8 neighbors in the same section's sequence.
"""
from pathlib import Path
import json,struct,tomllib,hashlib
ROOT=Path(__file__).resolve().parent
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24;base=struct.unpack_from('<Q',raw,opt+24)[0]
sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    sections.append((rva,vs,size,start,struct.unpack_from('<I',raw,at+36)[0]))
def code_pointer(ptr):return any(base+rva<=ptr<base+rva+vs and flags&0x20000000 for rva,vs,_,_,flags in sections)
def offset(rva):return next(start+rva-lo for lo,_,size,start,_ in sections if lo<=rva<lo+size)
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
actors={int(f['vram'],16) for f in json.loads((ROOT/'native-actor-pool-audit.json').read_text())['functions']}
runs=[];selected=[];unresolved=[]
for reference in syms['section']:
    if reference['name'] not in ('.init','.game'):continue
    vram=reference['vram'];functions={f['vram']-vram:f for f in reference['functions']}
    candidates={}
    for _,_,size,start,flags in sections:
        if flags&0x20000000:continue
        for at in range(start,start+size-15,8):
            ptr,delta,length=struct.unpack_from('<QII',raw,at)
            if delta in functions and length==functions[delta]['size'] and code_pointer(ptr):
                candidates[at]=(ptr,delta,length)
    chains=[]
    for at in sorted(candidates):
        prev=candidates.get(at-16)
        if prev and prev[1]<candidates[at][1]:continue
        chain=[at];cursor=at
        while cursor+16 in candidates and candidates[cursor][1]<candidates[cursor+16][1]:
            cursor+=16;chain.append(cursor)
        if len(chain)>=8:
            chains.append(chain);runs.append({'section':reference['name'],'file_start':hex(at),
                'file_end':hex(chain[-1]+16),'entries':len(chain),'first_guest':hex(vram+candidates[at][1]),
                'last_guest':hex(vram+candidates[chain[-1]][1])})
    trusted={at for chain in chains for at in chain}
    for pc in sorted(actors):
        if pc-vram not in functions:continue
        matches=[at for at in trusted if vram+candidates[at][1]==pc]
        if len(matches)!=1:unresolved.append({'guest_pc':hex(pc),'section':reference['name'],'matches':list(map(hex,matches))});continue
        at=matches[0];ptr,delta,length=candidates[at];entry=ptr-base;body=entry;hops=[]
        for _ in range(8):
            o=offset(body)
            if raw[o]!=0xE9:break
            target=body+5+struct.unpack_from('<i',raw,o+1)[0];hops.append([hex(body),hex(target)]);body=target
        assert code_pointer(base+body)
        selected.append({'guest_pc':hex(pc),'section':reference['name'],'table_file_offset':hex(at),
            'entry_rva':hex(entry),'resolved_body_rva':hex(body),'guest_size':length,
            'body_prefix':raw[offset(body):offset(body)+24].hex(),'short_thunk':bool(hops),'jump_chain':hops,
            'neighbor_sequence_verified':True})
report={'status':'Read-only section table provenance audit','executable_sha256':hashlib.sha256(raw).hexdigest(),
    'required_actor_functions':len(actors),'attributed_actor_functions':len(selected),'runs':runs,
    'unresolved':unresolved,'functions':selected}
(ROOT/'native-actor-func-tables.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='functions'},indent=2))
