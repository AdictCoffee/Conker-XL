"""Review participant arrays against prepared native code; no game writes."""
from pathlib import Path
import json,hashlib,tomllib,sys
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
specs=[('roster',0x8008FE44,0x8008FE54),('teams',0x800E0C00,0x800E0C10),
       ('kind',0x80087270,0x80087280),('results',0x800E0BB8,0x800E0BC8),
       ('events',0x800D2138,0x800D2344)]
installed=json.loads((ROOT/'native-actor-active-build.json').read_text())
current=set(installed['replacements'])
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
groups=[];owners=set();instructions={}
for name,base,end in specs:
    inventory=json.loads((ROOT/f'native-participant-{name}-refs.json').read_text())
    assert inventory['input']=='native-prepared-game.bin'
    for group in inventory['actor_lui_groups']:
        assert not group['mixed_addresses'] and len(group['targets'])==1
        hi=int(group['lui_pc'],16);target=group['targets'][0];lo=int(target['pc'],16)
        h,w=actors.word(hi),actors.word(lo);address=int(target['address'],16)
        assert h>>26==15 and w>>26 in actors.low_opcodes
        imm=w&65535;imm-=65536 if imm&32768 else 0
        assert ((h&65535)<<16)+imm==address and base<=address<end
        assert actors.owner(hi)==actors.owner(lo)
        old_tail=base+4+16*28
        delta=address-base+(48*28 if name=='events' and address>=old_tail else 0)
        group_owner=actors.owner(hi);owners.add(group_owner)
        covered=[]
        import native_active_mask_support as active
        import native_status_mask_support as status
        for mask in (active,status):
            for site,details in mask.sites.items():
                count=details[1] if mask is active else 0
                if mask is status:
                    # Status sites do not refer to these ranges; assert below.
                    continue
                if site<=lo<site+count*4:covered.append(hex(site))
        groups.append(dict(table=name,lui_pc=hex(hi),low_pc=hex(lo),old_address=hex(address),
            new_offset=delta,owner=hex(group_owner),register=h>>16&31,
            high_word=f'{h:08x}',low_word=f'{w:08x}',indexed=target['indexed'],active_wrapper=covered))
        for pc in (hi,lo):
            assert pc not in instructions
            instructions[pc]=name
functions=[]
for owner in sorted(owners):
    f=actors.functions[owner];indirect=[];external=[];calls=[]
    for pc in range(owner,owner+f['size'],4):
        w=actors.word(pc);op=w>>26;rs=w>>21&31;fn=w&63
        if op==0 and fn in (8,9) and rs!=31:indirect.append(dict(pc=hex(pc),word=f'{w:08x}',call=fn==9))
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0;target=pc+4+imm*4
            if not owner<=target<owner+f['size']:external.append(dict(pc=hex(pc),target=hex(target)))
        if op in (2,3):
            target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
            if not owner<=target<owner+f['size']:calls.append(dict(pc=hex(pc),target=hex(target),tail=op==2))
    patches={kind:[p for p in config['patches'].get(kind,[]) if p.get('func')==f['name']] for kind in ('instruction','hook')}
    functions.append(dict(name=f['name'],vram=hex(owner),size=f['size'],already_replaced=f['name'] in current,
        tables=sorted({g['table'] for g in groups if g['owner']==hex(owner)}),indirect_jumps=indirect,
        external_branches=external,external_calls=calls,native_customizations=patches))
endpoints=[(0x151E1164,0x151E1168,0x2463FE54,'roster'),(0x151E155C,0x151E1560,0x2442FE54,'roster'),
           (0x151E19A0,0x151E19A4,0x2442FE54,'roster'),(0x151DF15C,0x151DF160,0x24630C10,'teams')]
for hi,lo,expected,name in endpoints:assert actors.word(lo)==expected and actors.word(hi)>>26==15
assert actors.word(0x151DF114)==0xA0250A96 and actors.word(0x151DF118)==0x3C01800E
computed=[dict(pc=hex(pc),word=f'{actors.word(pc):08x}') for pc in (0x150A2CFC,0x150A2D5C,0x15017358,0x150174AC)]
report=dict(status='Prepared literal provenance reviewed; expansion not installed or runtime-tested',
    prepared_image_sha256=hashlib.sha256(actors.image).hexdigest(),prepared_rewrites=actors.rewrite_count,
    groups=groups,functions=functions,literal_sites=len(instructions),
    new_replacements=sum(not f['already_replaced'] for f in functions),
    byte_table_new_replacements=[f['name'] for f in functions if not f['already_replaced'] and any(t!='events' for t in f['tables'])],
    endpoints=[dict(high=hex(h),low=hex(l),table=n) for h,l,_,n in endpoints],
    special_roster_endpoint=dict(pc='0x151df114',note='V1 aliased menu setting must remain original before this clear loop'),
    computed_event_sites=computed,original_participants=16,proposed_reserved=64,
    remaining=['Initialization before first table access without a return hook on infinite main loop',
        'Preserve native callbacks and prepared rewrites in every new owner',
        'Translate new local jump tables and external branches',
        'Move runtime-computed event tail offsets together with event block',
        'Audit kernel/data/computed aliases and clear endpoints',
        'Compile and exercise exact relocated instructions before deployment'])
(ROOT/'native-participant-table-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('groups','functions')},indent=2))
print(json.dumps([f for f in functions if not f['already_replaced']],indent=2))
