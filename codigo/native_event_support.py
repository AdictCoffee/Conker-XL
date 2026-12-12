"""Draft relocation of the event block; live initialization remains16."""
from pathlib import Path
import json
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
inventory=json.loads((ROOT/'native-participant-events-refs.json').read_text())
assert inventory['input']=='native-prepared-game.bin'
base=set(json.loads((ROOT/'native-cache-build.json').read_text())['replacements'])
OLD=0x800D2138;OLD_RECORD_END=OLD+4+16*28;NEW_BYTES=1868;NEW_MASK_OFFSET=1864
relocations={};groups=[];owners=set()
for g in inventory['actor_lui_groups']:
    assert not g['mixed_addresses'] and len(g['targets'])==1
    hi=int(g['lui_pc'],16);t=g['targets'][0];lo=int(t['pc'],16);address=int(t['address'],16)
    h,w=a.word(hi),a.word(lo);op=w>>26;rs=w>>21&31;rt=w>>16&31
    assert h>>26==15 and op in a.low_opcodes
    imm=w&65535;imm-=65536 if imm&32768 else 0
    assert ((h&65535)<<16)+imm==address and OLD<=address<OLD+524
    offset=address-OLD+(48*28 if address>=OLD_RECORD_END else 0)
    symbol=f'conker_native_event_block+{offset}'
    relocations[hi]=f'lui ${h>>16&31},%hi({symbol})'
    relocations[lo]=(f'addiu ${rt},${rs},%lo({symbol})' if op==9 else
        a.low_opcodes[op]+' '+(f'$f{rt}' if op in (49,57) else f'${rt}')+f',%lo({symbol})(${rs})')
    assert a.owner(hi)==a.owner(lo);owners.add(a.owner(hi))
    groups.append(dict(high=hex(hi),low=hex(lo),old_address=hex(address),offset=offset))
new_owners={o for o in owners if a.functions[o]['name'] not in base}
assert new_owners=={0x15007A70,0x15018DFC,0x15085710,0x15175958}
dispatch=json.loads((ROOT/'native-event-dispatch-audit.json').read_text())
tables={int(r['pc'],16):r for r in dispatch['indirect_sites']}
assert set(tables)=={0x15085748} and all(r['kind']=='local jump table' and r['delay_word']=='00000000' for r in tables.values())
# The getter's original address load is already replaced by a64-bit helper.
# Its two literal references are covered by that helper rather than emitted.
helper_covered={0x150859F8,0x150859FC}
assert helper_covered<=set(relocations)
assert not set(relocations)&set(a.relocations)
word_changes={0x150A2CFC:0x96580748,0x150A2D5C:0x96580748,
    0x15017358:0x2405074C,0x150174AC:0x2405074C}
for pc in (0x150A2CFC,0x150A2D5C):assert a.word(pc)==0x96580208
for pc in (0x15017358,0x150174AC):assert a.word(pc)==0x2405020C
assert a.word(0x15017440)==0x24010010 # live initialization is still16
def emit(pc):
    if pc in relocations:
        return [f'.global conker_event_literal_{pc:08X}',f'conker_event_literal_{pc:08X}:',
            relocations[pc],f'.global conker_event_literal_end_{pc:08X}',f'conker_event_literal_end_{pc:08X}:']
    return [f'.word 0x{word_changes.get(pc,a.word(pc)):08X}']
def dispatch_assembly(pc):
    row=tables[pc];out=[f'.global conker_event_dispatch_{pc:08X}',f'conker_event_dispatch_{pc:08X}:','addiu $sp,$sp,-16','sw $at,0($sp)']
    for t in row['unique_targets']:
        target=int(t,16);out+=[f'lui $at,{target>>16}',f'ori $at,$at,{target&65535}',f'beq ${row["register"]},$at,.Levent_route_{pc:08X}_{target:08X}','nop']
    out+=['break 0','nop']
    for t in row['unique_targets']:
        target=int(t,16);out+=[f'.Levent_route_{pc:08X}_{target:08X}:','lw $at,0($sp)','addiu $sp,$sp,16',f'b .L{target:08X}','nop']
    return out
def c_state():return r'''
typedef struct {u32 magic,version,capacity,stride,frames,used,before,reserved;u8 block[1868];u32 after;} EventState;
volatile EventState conker_native_event_state __attribute__((aligned(16)))={0x45563634,1,64,28,0,0,0x45565431,0,{0},0x45565432};
__asm__(".global conker_native_event_block\n.set conker_native_event_block,conker_native_event_state+32");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_events(void){u32 row,i;volatile EventState* e=&conker_native_event_state;e->frames++;e->used=0;for(row=0;row<16;row++)for(i=0;i<28;i++)if(e->block[4+row*28+i]){e->used++;break;}}
'''
def draft_report():
    return dict(status='Draft event relocation; not built or installed',groups=groups,literal_sites=len(relocations),
        helper_covered=list(map(hex,sorted(helper_covered))),new_functions=[a.functions[o]['name'] for o in sorted(new_owners)],
        block_bytes=NEW_BYTES,record_stride=28,records_reserved=64,initialization_count=16,
        mask_offset=NEW_MASK_OFFSET,computed_offset_changes={hex(p):hex(w) for p,w in word_changes.items()},
        local_switch_routes=len(tables[0x15085748]['unique_targets']),
        required_integration=['Replay relocated literals inside active-query wrappers','Read active comparison from the relocated mask',
            'Parser must use the relocated mask for its comparison','Execute real event setters and initialization before installation'])
if __name__=='__main__':
    report=draft_report();(ROOT/'native-event-relocation-draft.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='groups'},indent=2))
