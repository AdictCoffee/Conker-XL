"""Reserve four native participant byte tables and preserve the numeric menu."""
from pathlib import Path
import json,struct
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
specs=[('roster',0x8008FE44,0x8008FE54),('teams',0x800E0C00,0x800E0C10),
       ('kind',0x80087270,0x80087280),('results',0x800E0BB8,0x800E0BC8)]
numeric=json.loads((ROOT/'numeric-menu-p1-assembly.json').read_text())
numeric_start=int(numeric['start'],16);numeric_end=int(numeric['end'],16)
numeric_words=[int(w,16) for w in numeric['words']]
def word(pc):
    return numeric_words[(pc-numeric_start)//4] if numeric_start<=pc<numeric_end else actors.word(pc)
groups=[];relocations={};owners=set()
for name,base,end in specs:
    filename=f'native-numeric-{name}-refs.json' if name in ('roster','teams') else f'native-participant-{name}-refs.json'
    inventory=json.loads((ROOT/filename).read_text())
    for group in inventory['actor_lui_groups']:
        assert not group['mixed_addresses'] and len(group['targets'])==1
        hi=int(group['lui_pc'],16);t=group['targets'][0];lo=int(t['pc'],16)
        h,w=word(hi),word(lo);address=int(t['address'],16);op=w>>26;rs=w>>21&31;rt=w>>16&31
        assert h>>26==15 and op in actors.low_opcodes and base<=address<end
        imm=w&65535;imm-=65536 if imm&32768 else 0
        assert ((h&65535)<<16)+imm==address
        value=f'conker_native_{name}+{address-base}'
        relocations[hi]=f'lui ${h>>16&31},%hi({value})'
        relocations[lo]=(f'addiu ${rt},${rs},%lo({value})' if op==9 else
            actors.low_opcodes[op]+' '+(f'$f{rt}' if op in (49,57) else f'${rt}')+f',%lo({value})(${rs})')
        owners.add(actors.owner(hi));assert actors.owner(hi)==actors.owner(lo)
        groups.append(dict(table=name,lui_pc=hex(hi),low_pc=hex(lo),offset=address-base))
for hi,lo,expected,name in [(0x151E1164,0x151E1168,0x2463FE54,'roster'),
    (0x151E155C,0x151E1560,0x2442FE54,'roster'),(0x151E19A0,0x151E19A4,0x2442FE54,'roster'),
    (0x151DF15C,0x151DF160,0x24630C10,'teams')]:
    h,w=word(hi),word(lo);assert h>>26==15 and w==expected
    value=f'conker_native_{name}+64';rs=w>>21&31;rt=w>>16&31
    assert hi not in relocations and lo not in relocations
    relocations[hi]=f'lui ${h>>16&31},%hi({value})'
    relocations[lo]=f'addiu ${rt},${rs},%lo({value})'
    groups.append(dict(table=name,lui_pc=hex(hi),low_pc=hex(lo),offset=64,endpoint=True))
special=0x151DF114
assert word(special)==0xA0250A96 and word(special+4)==0x3C01800E
assert not set(relocations)&set(actors.relocations)
base=set(json.loads((ROOT/'native-actor-active-build.json').read_text())['replacements'])
new_owners={o for o in owners if actors.functions[o]['name'] not in base}
assert len(new_owners)==14
plan=json.loads((ROOT/'native-participant-table-plan.json').read_text())
assert all(not any(f['native_customizations'].values()) and not f['external_branches'] for f in plan['functions'] if int(f['vram'],16) in new_owners)
dispatch=json.loads((ROOT/'native-byte-table-dispatch-audit.json').read_text())
tables={int(r['pc'],16):r for r in dispatch['indirect_sites']}
assert len(tables)==3 and all(r['kind']=='local jump table' and r['delay_word']=='00000000' for r in tables.values())
def dispatch_assembly(pc):
    row=tables[pc];out=[f'.global conker_byte_dispatch_{pc:08X}',f'conker_byte_dispatch_{pc:08X}:','addiu $sp,$sp,-16','sw $at,0($sp)']
    for t in row['unique_targets']:
        target=int(t,16);out += [f'lui $at,{target>>16}',f'ori $at,$at,{target&65535}',f'beq ${row["register"]},$at,.Lbyte_route_{pc:08X}_{target:08X}','nop']
    out+=['break 0','nop']
    for t in row['unique_targets']:
        target=int(t,16);out += [f'.Lbyte_route_{pc:08X}_{target:08X}:','lw $at,0($sp)','addiu $sp,$sp,16',f'b .L{target:08X}','nop']
    return out
def c_state(reserve_actor_results=False):
    # Same initial retail data. No lazy initializer or copied live-menu state.
    roster=[0]+[255]*15+[254]*48
    code=r'''
typedef struct {u32 magic,version,capacity,frames,before;u8 roster[64];u32 team_guard;u8 teams[64];u32 kind_guard;u8 kind[64];u32 result_guard;u8 results[64];u32 after;} ByteTables;
volatile ByteTables conker_native_byte_tables __attribute__((aligned(16)))={0x42543634,1,64,0,0x524F3634,{'''+','.join(map(str,roster))+r'''},0x54453634,{0},0x4B493634,{0},0x52453634,{0},0x454E4436};
__asm__(".global conker_native_roster\n.set conker_native_roster,conker_native_byte_tables+20\n.global conker_native_teams\n.set conker_native_teams,conker_native_byte_tables+88\n.global conker_native_kind\n.set conker_native_kind,conker_native_byte_tables+156\n.global conker_native_results\n.set conker_native_results,conker_native_byte_tables+224");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_byte_tables(void){conker_native_byte_tables.frames++;}
'''
    if reserve_actor_results:
        code=code.replace('u8 results[64]','u8 results[77]').replace('={0x42543634,1,64','={0x42543634,2,64')
    return code
