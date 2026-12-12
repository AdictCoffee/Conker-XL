"""Plan actor77 relocation using one unique HI16/LO16 pair per address.

Runtime loads sections at16-byte boundaries and does not preserve ELF64KB
alignment. Every audited LUI has exactly one signed low-half consumer, so
symbol relocations can preserve both instructions and their delay timing.
No build, ROM, executable or process changes are made here.
"""
from pathlib import Path
import struct,json,tomllib,bisect
ROOT=Path(__file__).resolve().parent
OLD,END=0x800CC2D0,0x800D1548
CAPACITY=77;STRIDE=0x32C;MIDPOINT=0x8000
game=(ROOT/'game.bin').read_bytes();rom=(ROOT/'baseline.z64').read_bytes()
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
funcs={f['vram']:f for s in syms['section'] for f in s.get('functions',[])};starts=sorted(funcs)
def word(pc):return struct.unpack_from('>I',rom if pc<0x15000000 else game,pc-(0x10000000 if pc<0x15000000 else 0x15000000))[0]
def owner(pc):
    lo=starts[bisect.bisect_right(starts,pc)-1];assert pc<lo+funcs[lo]['size'];return lo
groups=json.loads((ROOT/'cfg-actor-refs.json').read_text())['actor_lui_groups']
groups+= [{'lui_pc':hex(0x10000000+int(g['lui_rom_offset'],16)),
           'mixed_addresses':False,'targets':[{'pc':hex(0x10000000+int(t['rom_offset'],16)),
                'address':t['address']} for t in g['targets']]} for g in json.loads((ROOT/'kernel-actor-refs.json').read_text())['groups']]
rows=[];owners=set();low_sites=set()
for g in groups:
    assert not g['mixed_addresses']
    pc=int(g['lui_pc'],16);w=word(pc);assert w>>26==15
    highs=w&65535;rt=w>>16&31;items=[]
    for t in g['targets']:
        site=int(t['pc'],16);address=int(t['address'],16);original=word(site);op=original>>26
        assert OLD<=address<END and op in (9,13,32,33,35,36,37,39,40,41,43,49,57,55,63)
        low=original&65535;signed=low-65536 if low&32768 else low
        assert ((highs<<16)|(low) if op==13 else (highs<<16)+signed)==address,(hex(pc),hex(site))
        index,field=divmod(address-OLD,STRIDE)
        translated=(CAPACITY if index==25 else index)*STRIDE+field
        new_imm=translated-MIDPOINT;assert -32768<=new_imm<32768
        new_word=(original&0xFFFF0000)|(new_imm&65535)
        if op==13:new_word=(new_word&0x03FFFFFF)|(9<<26)
        assert op!=13,'Unsigned ORI needs an individually verified conversion'
        items.append({'pc':hex(site),'old_word':f'{original:08x}',
            'original_index':index,'new_index':CAPACITY if index==25 else index,'field':hex(field),
            'relocation_expression':f'%lo(conker_native_actor_pool+{translated})',
            'single_instruction_low_half_preserved':True})
        low_sites.add(site);owners.add(owner(site))
    prior=word(pc-4);op=prior>>26;rs=prior>>21&31
    delayed=op in (1,2,3,4,5,6,7,20,21,22,23) or op==17 and rs==8 or op==0 and prior&63 in (8,9)
    assert len(items)==1,'Multiple consumers require a different address strategy'
    rows.append({'lui_pc':hex(pc),'old_word':f'{w:08x}','register':rt,
        'replacement_lui':f'lui ${rt},%hi(conker_native_actor_pool+{translated})',
        'single_instruction_lui_preserved':True,
        'in_delay_slot':delayed,'delay_owner_word':f'{prior:08x}' if delayed else None,
        'branch_reads_relocated_register':delayed and rt in (rs,prior>>16&31),
        'targets':items})
report={'status':'Read-only native HI16/LO16 relocation plan; every audited LUI has exactly one signed low-half target',
    'participants':16,'actor_capacity_target':CAPACITY,'allocated_actor_records':CAPACITY+1,
    'actor_record_bytes':STRIDE,'actor_storage_bytes':(CAPACITY+1)*STRIDE,
    'loader_alignment_bytes':16,'fixed64KB_alignment_assumed':False,
    'single_instruction_pairs':True,'groups':rows,'group_count':len(rows),'low_site_count':len(low_sites),
    'original_slot25_is_sentinel_relocated_to_slot77':True,
    'affected_functions':[funcs[lo] for lo in sorted(owners)],
    'delay_expansion_sites':sum(r['in_delay_slot'] for r in rows),
    'delay_branch_register_dependencies':sum(r['branch_reads_relocated_register'] for r in rows),
    'pending':['Emit native HI16/LO16 relocations per unique target; preserve37delay sites without instruction expansion',
        'Apply original native code_rewrites and preserve five host hooks',
        'Relocate effects, endpoint, capacities and stack/selection scratch arrays',
        'Resolve48indirect-jump and4external-branch function cases',
        'Verify FuncEntry provenance, real bodies and replacements before installation']}
(ROOT/'native-actor-literal-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('groups','affected_functions')},indent=2))
