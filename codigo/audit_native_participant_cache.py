"""Inspect cache relocation and native function requirements without writes."""
from pathlib import Path
import json,tomllib
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
inventory=json.loads((ROOT/'native-participant-cache-refs.json').read_text())
assert inventory['input']=='native-prepared-game.bin'
base=set(json.loads((ROOT/'native-byte-tables-build.json').read_text())['replacements'])
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
groups=[];owners=set()
for g in inventory['actor_lui_groups']:
    assert not g['mixed_addresses'] and len(g['targets'])==1
    hi=int(g['lui_pc'],16);t=g['targets'][0];lo=int(t['pc'],16);h,w=a.word(hi),a.word(lo)
    address=int(t['address'],16);imm=w&65535;imm-=65536 if imm&32768 else 0
    assert h>>26==15 and w>>26 in a.low_opcodes and ((h&65535)<<16)+imm==address
    assert 0x800D30F0<=address<0x800D3270 and a.owner(hi)==a.owner(lo)
    owners.add(a.owner(hi));groups.append(dict(high=hex(hi),low=hex(lo),offset=address-0x800D30F0))
functions=[]
for o in sorted(owners):
    f=a.functions[o];indirect=[];external=[]
    for pc in range(o,o+f['size'],4):
        w=a.word(pc);op=w>>26;rs=w>>21&31
        if op==0 and w&63 in (8,9) and rs!=31:indirect.append(hex(pc))
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0;target=pc+4+4*imm
            if not o<=target<o+f['size']:external.append(dict(pc=hex(pc),target=hex(target)))
    custom={k:[p for p in config['patches'].get(k,[]) if p.get('func')==f['name']] for k in ('instruction','hook')}
    functions.append(dict(name=f['name'],vram=hex(o),size=f['size'],already_replaced=f['name'] in base,indirect=indirect,external_branches=external,native_customizations=custom))
assert all(not f['indirect'] and not f['external_branches'] and not any(f['native_customizations'].values()) for f in functions if not f['already_replaced'])
assert a.word(0x150A28D0)==0x3C12800D and a.word(0x150A28D4)==0x26523270
assert a.word(0x15017AF8)==0x24050180
report=dict(status='Prepared cache provenance reviewed; not installed',groups=groups,functions=functions,
    stride=24,retail_rows=16,reserved_rows=64,clearing_endpoint='0x150a28d0/0x150a28d4',allocation_pointer_alias_kept='0x800d3270',
    init_clear_size_site='0x15017af8',bounds16_retained=['0x150a1608','0x150a2a00','0x150a2b20','0x150a2cf8'])
(ROOT/'native-participant-cache-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
