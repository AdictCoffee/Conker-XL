"""Contact77 with low32 compatibility; status filtering is still legacy low16."""
from pathlib import Path
import json,tomllib
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'raptor16-contact77-v2.json').read_text())
queries={int(q['pc'],16):q for q in manifest['queries']}
aggregates={int(q['pc'],16):q for q in manifest['aggregates']}
# Keep the LUI at BDD34 in the preceding branch delay slot. Instrument the
# first fall-through instruction after that delay instead.
eligible=aggregates.pop(0x150BDD34);aggregates[0x150BDD38]=eligible
writers={int(q['pc'],16):q for q in manifest['writers']}
sites={}
for pc,q in queries.items():sites[pc]=('query',(int(q['resume'],16)-pc)//4,q)
for pc,q in aggregates.items():
    count=6 if q.get('filtered') else 2 if q.get('exclude_zero') else 1
    sites[pc]=('aggregate',count,q)
for pc,q in writers.items():sites[pc]=('writer',(int(q['resume'],16)-pc)//4,q)
skipped={pc+i*4 for pc,(_,count,_) in sites.items() for i in range(1,count)}
owners={actors.owner(pc) for pc in sites}
base_names=set(json.loads((ROOT/'native-actor-render-build.json').read_text())['replacements'])
new_owners={owner for owner in owners if actors.functions[owner]['name'] not in base_names}
assert new_owners=={0x15059140,0x1505D408}
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
reset_pc=0x150162C8 # Immediately after the actor-pool bzero returns.
assert actors.owner(reset_pc) in actors.affected
assert actors.word(reset_pc)==0x3C02800D
for owner in new_owners:
    f=actors.functions[owner]
    assert not any(p.get('func')==f['name'] for kind in ('instruction','hook') for p in config['patches'].get(kind,[]))
    for at in range(owner,owner+f['size'],4):
        w=actors.word(at);op=w>>26;rs=w>>21&31
        assert not(op==0 and w&63==8 and rs!=31)
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0
            assert owner<=at+4+imm*4<owner+f['size']
for owner in owners:
    f=actors.functions[owner]
    for at in range(owner,owner+f['size'],4):
        w=actors.word(at);op=w>>26;rs=w>>21&31
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0
            assert at+4+imm*4 not in skipped,(hex(at),'Incoming branch into contact operation')
for pc in sites:
    prior=actors.word(pc-4)
    assert prior>>26 not in (1,2,3,4,5,6,7,20,21,22,23) and not(prior>>26==0 and prior&63 in (8,9)),hex(pc)
def assembly(pc,save,restore,argument):
    kind,count,item=sites[pc]
    out=[f'.global conker_contact_site_{pc:08X}',f'conker_contact_site_{pc:08X}:']
    if kind=='query':
        if item['mflo_prefix']:out.append(f'.word 0x{actors.word(pc+4):08X}')
        out+=save()+argument(4,item['index'])+[f'addiu $a1,$zero,{int(item["filtered"])}',
            'jal native_contact_word','nop','sw $v0,12($sp)']+restore(item['mask'])
        replay=range(1,count) if count>2 else range(count)
        out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in replay]
    elif kind=='aggregate':
        if item.get('filtered'):out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in range(count-1)]
        if item.get('exclude_zero'):out.append(f'.word 0x{actors.word(pc):08X}')
        out+=save()+[f'addiu $a0,$zero,{int(item.get("exclude_zero",False))}',
            f'addiu $a1,$zero,{int(item.get("filtered",False))}','jal native_contact_aggregate','nop',
            'sw $v0,12($sp)']+restore(item['result'])
    elif item['operation']=='clear':
        out+=save()+['jal native_contact_clear','nop']+restore()
        out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in range(count)]
    else:
        out+=save()+argument(4,4)+argument(5,6)+argument(6,14)+['jal native_contact_set','nop','sw $v0,12($sp)']+restore(25)
        out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in (0,1,3)]
    return out+[f'.global conker_contact_end_{pc:08X}',f'conker_contact_end_{pc:08X}:']

def reset_assembly(save,restore):
    return ['.global conker_contact_reset_site','conker_contact_reset_site:']+save()+[
        'jal reset_native_contact_at_actor_init','nop']+restore()+[
        '.global conker_contact_reset_end','conker_contact_reset_end:']
def c_state():return r'''
typedef struct {u32 magic,version,capacity,frames,boots,clears,writes,reads,aggregates,comparison_frames,mismatch_frames,other_dest,before;u32 words[3],after;} ContactMask;
volatile ContactMask conker_native_contact_mask={0x43544D31,1,77,0,0,0,0,0,0,0,0,0,0x434F4E31,{0,0,0},0x434F4E32};
void native_contact_clear(void){u32 i;for(i=0;i<3;i++)conker_native_contact_mask.words[i]=0;conker_native_contact_mask.clears++;}
u32 native_contact_set(u32 index,u32 destination,u32 old_value){
    volatile ContactMask* m=&conker_native_contact_mask;
    if(destination!=0x800CC268U){m->other_dest++;return old_value|(1U<<(index&31));}
    if(index<77){m->words[index>>5]|=1U<<(index&31);m->writes++;}return m->words[0];
}
u32 native_contact_word(u32 index,u32 filtered){
    u32 word;conker_native_contact_mask.reads++;if(index>=77)return 0;
    word=conker_native_contact_mask.words[index>>5];
    /* Until status64 is ported, only the original low16 eliminated flags exist. */
    if(filtered && index<32)word&=~(u32)*(volatile u16*)0x800D18A0;return word;
}
u32 native_contact_aggregate(u32 exclude_zero,u32 filtered){
    volatile ContactMask* m=&conker_native_contact_mask;u32 word=m->words[0];m->aggregates++;
    if(filtered)word&=~(u32)*(volatile u16*)0x800D18A0;
    if(exclude_zero)word=(u32)((int)word>>1);
    return word|m->words[1]|m->words[2];
}
void reset_native_contact_at_actor_init(void){
    volatile ContactMask* m=&conker_native_contact_mask;native_contact_clear();
    m->words[0]=*(volatile u32*)0x800CC268;m->boots++;
}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_contact_mask(void){
    volatile ContactMask* m=&conker_native_contact_mask;m->frames++;
    if(m->clears){m->comparison_frames++;if(m->words[0]!=*(volatile u32*)0x800CC268)m->mismatch_frames++;}
}
'''
