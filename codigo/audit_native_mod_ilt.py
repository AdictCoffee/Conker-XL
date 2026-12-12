"""Inventory short native entry thunks; never change the executable."""
from pathlib import Path
import struct,json,tomllib,hashlib
ROOT=Path(__file__).resolve().parent
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24
base=struct.unpack_from('<Q',raw,opt+24)[0]
count=struct.unpack_from('<H',raw,pe+6)[0];optsize=struct.unpack_from('<H',raw,pe+20)[0]
sections=[]
for i in range(count):
    at=opt+optsize+i*40
    vsize,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    flags=struct.unpack_from('<I',raw,at+36)[0];sections.append((rva,vsize,size,start,flags))
def offset(rva):return next(start+rva-lo for lo,_,size,start,_ in sections if lo<=rva<lo+size)
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
guest={f['vram']:f for s in syms['section'] for f in s.get('functions',[]) if 0x15000000<=f['vram']<0x15200000}
entries={}
for lo,vsize,size,start,flags in sections:
    if flags&0x20000000:continue
    for at in range(start,start+size-15,8):
        ptr,delta,length=struct.unpack_from('<QII',raw,at);pc=0x15000000+delta
        if pc not in guest or length!=guest[pc]['size']:continue
        rva=ptr-base
        if not any(lo<=rva<lo+vs for lo,vs,_,_,fl in sections if fl&0x20000000):continue
        entries.setdefault(pc,[]).append({'table_file_offset':at,'entry_rva':rva})
# Different overlay tables can have the same section-relative offset/size.
# Keep every candidate; this raw scan cannot prove its section provenance.
reverse={}
for pc,candidates in entries.items():
    for item in candidates:reverse.setdefault(item['entry_rva'],[]).append(hex(pc))
installed=hashlib.sha256((ROOT/'native-test/mods/conker_participant_vectors.nrm').read_bytes()).hexdigest()
builds=[json.loads(p.read_text()) for name in ('native-candidates-build.json','native-relations-build.json','native-host-hooks-build.json') if (p:=ROOT/name).exists()]
build=next(b for b in builds if b['sha256']==installed)
current={int(name.split('_')[1],16) for name in build['replacements']}
current.update(int(pc,16) for pc in json.loads((ROOT/'native-integer-build.json').read_text())['hook_functions'])
current.update((0x1501BBB8,0x151E1744))
actors={int(item['vram'],16) for item in json.loads((ROOT/'native-actor-pool-audit.json').read_text())['functions']}
rows=[];missing=[]
for pc in sorted(current|actors):
    if pc not in entries:missing.append(hex(pc));continue
    for candidate in entries[pc]:
        entry=candidate['entry_rva'];body=entry;hops=[]
        for _ in range(8):
            at=offset(body)
            if raw[at]!=0xE9:break
            nxt=body+5+struct.unpack_from('<i',raw,at+1)[0]
            hops.append([hex(body),hex(nxt)]);body=nxt
        rows.append({'guest_pc':hex(pc),'current_mod_or_hook':pc in current,'future_actor_replacement':pc in actors,
            'table_file_offset':hex(candidate['table_file_offset']),'entry_rva':hex(entry),'resolved_body_rva':hex(body),
            'ambiguous_table_provenance':len(entries[pc])>1,
            'short_thunk':bool(hops),'jump_chain':hops,
            'neighbor_slots_overwritten_by_12_byte_patch':[{'rva':hex(entry+d),'possible_known_guests':reverse.get(entry+d,[]),
                'original_opcode':hex(raw[offset(entry+d)])} for d in (5,10)] if hops else [],
            'body_prefix':raw[offset(body):offset(body)+24].hex()})
report={'status':'Read-only risk inventory; bodies and integration hooks require individual validation before repair',
    'executable_sha256':hashlib.sha256(raw).hexdigest(),'mapped_guest_offsets':len(entries),
    'ambiguous_guest_offsets':[hex(pc) for pc,items in entries.items() if len(items)>1],
    'current_mod_functions':len(current),'current_short_thunk_candidates':sum(r['current_mod_or_hook'] and r['short_thunk'] for r in rows),
    'future_actor_functions':len(actors),'unmapped_init_or_other_functions':missing,
    'changed_executable_bytes':False,'functions':rows}
(ROOT/'native-mod-ilt-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='functions'},indent=2))
