"""Reviewed core actor capacity77; participant count stays16 for this pilot."""
from pathlib import Path
import json
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
legacy=json.loads((ROOT/'raptor16-capacity77-v2.json').read_text())
changes={}
for r in legacy['patches']:
    if len(r.get('old',''))!=8 or r.get('target','game')!='game':continue
    reason=r.get('reason','').lower()
    if 'relocat' in reason or 'integrity' in reason or 'terminal pointer' in reason:continue
    pc=0x15000000+int(r['offset'],16)
    assert a.word(pc)==int(r['old'],16)
    changes[pc]=int(r['new'],16)
assert len(changes)==28
# Already relocated parent scratch77 and contact/render masks77 are required.
for pc in (0x15081758,0x150817F0,0x15081B5C,0x15081B84,0x15081B94,0x15081BDC,0x151D5D20,0x150847D0):
    assert a.word(pc)&65535==25
    changes[pc]=(a.word(pc)&0xFFFF0000)|77
assert not set(changes)&set(a.relocations)
owners={a.owner(pc) for pc in changes}
assert owners<=a.affected # no newly replaced native functions

def configure(actors,effects):
    for g in actors.plan['groups']:
        t=g['targets'][0]
        if t['original_index']!=25:continue
        old=25*812+int(t['field'],16);new=77*812+int(t['field'],16)
        for pc in (int(g['lui_pc'],16),int(t['pc'],16)):
            assert f'conker_native_actor_pool+{old}' in actors.relocations[pc]
            actors.relocations[pc]=actors.relocations[pc].replace(f'conker_native_actor_pool+{old}',f'conker_native_actor_pool+{new}')
    for pc in (0x151BEE48,0x151BEE4C):actors.relocations[pc]=actors.relocations[pc].replace('+21112','+63336')
    for pc in (0x15004E20,0x15004E24):effects.relocations[pc]=effects.relocations[pc].replace('+400','+1232')

def actor_state(source):
    return source.replace('{0x41503235,1,25,78,','{0x41503235,1,77,78,').replace('for(i=0;i<25;i++)if(*(volatile u32*)&a->pool[i*812]){a->active++;a->seen_mask|=1U<<i;}',
        'for(i=0;i<77;i++)if(*(volatile u32*)&a->pool[i*812]){a->active++;if(i<32)a->seen_mask|=1U<<i;}')
def effect_state(source):return source.replace('1,77,25,0,0,','1,77,77,0,0,').replace('for(i=0;i<25;i++)','for(i=0;i<77;i++)')

def producer_and(pc,save,restore,argument):
    assert pc==0x151D5D14
    return [f'.global conker_ray_producer_site_{pc:08X}',f'conker_ray_producer_site_{pc:08X}:']+save()+[
        'sltiu $a0,$s1,32','beq $a0,$zero,.Lcapacity_producer_high','nop']+argument(24,11)+[
        'and $s4,$s4,$t8','.Lcapacity_producer_high:',
        'addiu $a0,$sp,136','addu $a1,$s1,$zero','jal native_ray_producer_clear','nop']+restore()+[
        f'.global conker_ray_producer_end_{pc:08X}',f'conker_ray_producer_end_{pc:08X}:']
