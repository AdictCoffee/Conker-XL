"""Reserve77 effect records; retain retail25-record clearing and iteration."""
from pathlib import Path
import json,tomllib
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
plan=json.loads((ROOT/'native-effects-relocation-plan.json').read_text())
owners={int(f['vram'],16) for f in plan['functions']}
new_names={f['name'] for f in plan['functions'] if not f['already_replaced']}
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
assert not any(p.get('func') in new_names for group in config['patches'].values() if isinstance(group,list) for p in group if isinstance(p,dict)), 'New function has native customization requiring preservation'
assert all(not f['indirect'] and not f['external_branches'] for f in plan['functions'] if not f['already_replaced'])
relocations={}
for group in plan['groups']:
    hi=int(group['lui_pc'],16);low=int(group['low_pc'],16)
    w=actors.word(low);op=w>>26;rs=w>>21&31;rt=w>>16&31
    value='conker_native_effect_pool+'+str(group['byte_offset'])
    relocations[hi]=f'lui ${group["register"]},%hi({value})'
    relocations[low]=(f'addiu ${rt},${rs},%lo({value})' if op==9 else
        actors.low_opcodes[op]+' '+(f'$f{rt}' if op in (49,57) else f'${rt}')+f',%lo({value})(${rs})')
relocations[0x15004E20]='lui $v0,%hi(conker_native_effect_pool+400)'
relocations[0x15004E24]='addiu $v0,$v0,%lo(conker_native_effect_pool+400)'
assert len(relocations)==46 and not set(relocations)&set(actors.relocations)
def c_state():return r'''
typedef struct {u32 magic,version,allocated,limit,frames,used,before,reserved;u8 pool[77*16];u32 after;} EffectState;
volatile EffectState conker_native_effects __attribute__((aligned(16)))={0x45464631,1,77,25,0,0,0x45465831,0,{0},0x45465832};
__asm__(".global conker_native_effect_pool\n.set conker_native_effect_pool,conker_native_effects+32");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_effects(void) {
    u32 i;conker_native_effects.frames++;conker_native_effects.used=0;
    for(i=0;i<25;i++)if(conker_native_effects.pool[i*16+15])conker_native_effects.used++;
}
'''
