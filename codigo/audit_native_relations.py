"""Check retail boundaries for the two relationship channels; no ROM edits."""
from pathlib import Path
import json,struct,tomllib,bisect
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes()
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
functions={f['vram']:f for s in syms['section'] for f in s.get('functions',[])}
starts=sorted(functions)
old=json.loads((ROOT/'raptor16-relations64-v1.json').read_text())
sites=[];owners={}
for h in old['relation_helpers']:
    if h['kind'] not in ('writer','query','row_copy'):continue
    pc=int(h.get('store_pc',h['hook']),16)
    owner=starts[bisect.bisect_right(starts,pc)-1]
    assert pc<owner+functions[owner]['size']
    w=struct.unpack_from('>I',game,pc-0x15000000)[0]
    assert (w>>26==43 if h['kind']=='writer' else w>>26==0 and w&63==0x24 if h['kind']=='query' else True)
    item={k:v for k,v in h.items() if k not in ('new','offset')}
    item.update(pc=hex(pc),word=f'{w:08x}',owner=hex(owner),
                previous_word=f'{struct.unpack_from(">I",game,pc-0x15000000-4)[0]:08x}')
    sites.append(item);owners[owner]=functions[owner]
risks=[];branch_targets=set()
for lo,f in sorted(owners.items()):
    hi=lo+f['size'];indirect=[];external=[]
    for pc in range(lo,hi,4):
        w=struct.unpack_from('>I',game,pc-0x15000000)[0];op=w>>26;rs=w>>21&31
        if op==0 and w&63==8 and rs!=31:indirect.append(hex(pc))
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            d=(w&65535)-(65536 if w&32768 else 0)
            branch_targets.add(pc+4+d*4)
            if not lo<=pc+4+d*4<hi:external.append(hex(pc))
    risks.append({'function':f,'indirect_jumps':indirect,'external_branches':external})
assert all(int(s['pc'],16) not in branch_targets for s in sites if s.get('delayed_call'))
report={'sites':sites,'functions':risks,'capacity':64,'live_count':16,
        'lifted_call_delays_are_not_branch_targets':True,
        'limitations':['Script scalar row aggregation and unused legacy high-row loads still need conversion']}
(ROOT/'native-relations-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
