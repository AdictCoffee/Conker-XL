"""Three-word actor render-dependency mask with the original low32 mirror."""
import native_actor_pool_support as actors
sites={0x1502BF18:('clear',2),0x1502BF3C:('set',5),0x1502E010:('query',5)}
skipped={pc+i*4 for pc,(_,count) in sites.items() for i in range(1,count)}
for pc,(kind,count) in sites.items():
    prior=actors.word(pc-4)
    assert prior>>26 not in (1,2,3,4,5,6,7,20,21,22,23) and not(prior>>26==0 and prior&63 in (8,9))
    owner=actors.owner(pc);f=actors.functions[owner]
    for at in range(owner,owner+f['size'],4):
        w=actors.word(at);op=w>>26;rs=w>>21&31
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0
            assert at+4+imm*4 not in skipped,'Incoming branch into replaced operation'
def assembly(pc,save,restore,argument):
    kind,count=sites[pc]
    out=[f'.global conker_render_site_{pc:08X}',f'conker_render_site_{pc:08X}:']+save()
    if kind=='clear':
        out+=['jal native_render_clear','nop']+restore()
        out+=[f'.word 0x{actors.word(pc):08X}',f'.word 0x{actors.word(pc+4):08X}']
    elif kind=='set':
        out+=argument(4,15)+['addiu $a0,$a0,-32','jal native_render_set','nop','sw $v0,12($sp)']+restore(10)
        # Original t6/t8/t9 side effects remain. t2 receives the new low32
        # mirror instead of aliasing high actor indices into that mirror.
        out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in (0,1,2,4)]
    else:
        out+=argument(4,24)+['jal native_render_word','nop','sw $v0,12($sp)']+restore(15)
        out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in (2,3,4)]
    return out+[f'.global conker_render_end_{pc:08X}',f'conker_render_end_{pc:08X}:']
def c_state():return r'''
typedef struct {u32 magic,version,capacity,frames,clears,writes,reads,comparison_frames,mismatch_frames,before;u32 words[3],after;} RenderMask;
volatile RenderMask conker_native_render_mask={0x52444D31,1,77,0,0,0,0,0,0,0x52454E31,{0,0,0},0x52454E32};
void native_render_clear(void){u32 i;for(i=0;i<3;i++)conker_native_render_mask.words[i]=0;conker_native_render_mask.clears++;}
u32 native_render_set(u32 index){if(index<77){conker_native_render_mask.words[index>>5]|=1U<<(index&31);conker_native_render_mask.writes++;}return conker_native_render_mask.words[0];}
u32 native_render_word(u32 index){conker_native_render_mask.reads++;return index<77?conker_native_render_mask.words[index>>5]:0;}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_render_mask(void){
    volatile RenderMask* m=&conker_native_render_mask;m->frames++;
    if(m->clears){m->comparison_frames++;if(m->words[0]!=*(volatile u32*)0x800C3E74)m->mismatch_frames++;}
}
'''
