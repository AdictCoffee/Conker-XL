"""Owned local77-bit exclusion masks; public return remains retail low32."""
from pathlib import Path
import json
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
owner=0x151D5B6C
assert a.functions[owner]['name'] in json.loads((ROOT/'native-ray-scratch-build.json').read_text())['replacements']
changes={};sites={0x151D5BB8,0x151D5D14,0x151D5D2C}
for pc in range(owner,owner+a.functions[owner]['size'],4):
    w=a.word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;imm=w&65535
    if op==9 and rs==29 and rt==29:
        assert imm in (0xFF68,0x98)
        changes[pc]=(w&0xFFFF0000)|(0xFF58 if imm==0xFF68 else 0xA8)
    elif rs==29 and op in (9,32,33,35,36,37,40,41,43,49,53,57,61):
        if imm>=0x28:
            assert imm<0x8000
            changes[pc]=(w&0xFFFF0000)|(imm+16)
    elif rs==29:raise AssertionError(('Unreviewed SP-derived instruction',hex(pc),hex(w)))
for pc in sites:
    prev=a.word(pc-4)
    assert prev>>26 not in (1,2,3,4,5,6,7,20,21,22,23) and not(prev>>26==0 and prev&63 in (8,9))
assert a.word(0x151D5BB8)==0x2414FFFF and a.word(0x151D5D14)==0x028BA024 and a.word(0x151D5D2C)==0x02801025
assert not set(changes)&set(a.relocations)

def assembly(pc,save,restore):
    out=[f'.global conker_ray_producer_site_{pc:08X}',f'conker_ray_producer_site_{pc:08X}:']
    if pc==0x151D5BB8:
        out+=[f'.word 0x{a.word(pc):08X}']+save()+['addiu $a0,$sp,136','jal native_ray_producer_init','nop']+restore()
    elif pc==0x151D5D14:
        # Keep the actual retail accumulator independent for the25-actor
        # comparison. The wide helper never wraps a high index into low32.
        # Raising the scan requires replacing this retail AND first.
        out+=[f'.word 0x{a.word(pc):08X}']+save()+['addiu $a0,$sp,136','addu $a1,$s1,$zero',
                     'jal native_ray_producer_clear','nop']+restore()
    else:
        out+=save()+['addiu $a0,$sp,136','addu $a1,$s4,$zero','jal native_ray_producer_publish','nop']+restore()+[f'.word 0x{a.word(pc):08X}']
    return out+[f'.global conker_ray_producer_end_{pc:08X}',f'conker_ray_producer_end_{pc:08X}:']

def c_state():return r'''
typedef struct {u32 magic,version,capacity,frames,initializations,clears,publishes,mismatches,invalid,before,words[3],after;} RayProducerState;
volatile RayProducerState conker_native_ray_producer={0x52595031,1,77,0,0,0,0,0,0,0x52595041,{0,0,0},0x52595042};
void native_ray_producer_init(volatile u32* words){
    words[0]=0xFFFFFFFFU;words[1]=0xFFFFFFFFU;words[2]=0x1FFFU;
    conker_native_ray_producer.initializations++;
}
u32 native_ray_producer_clear(volatile u32* words,u32 index){
    if(index<77){words[index>>5]&=~(1U<<(index&31));conker_native_ray_producer.clears++;}
    else conker_native_ray_producer.invalid++;
    return words[0];
}
void native_ray_producer_publish(volatile u32* words,u32 retail_low){
    volatile RayProducerState* m=&conker_native_ray_producer;
    if(words[0]!=retail_low)m->mismatches++;
    m->words[0]=words[0];m->words[1]=words[1];m->words[2]=words[2];m->publishes++;
}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_ray_producer(void){conker_native_ray_producer.frames++;}
'''
