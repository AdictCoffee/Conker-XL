"""Typed filter constructor and raycast sites, preserving the 25 actor limit."""
import native_actor_pool_support as a
from native_ray_filter_pipeline_support import c_state as codec_state
owners={0x151C0698,0x151C229C}
changes={}
sites={0x151C069C,0x151C09A4,0x151C0A10,0x151C0CC8,
       0x151C2440,0x151C245C,0x151C24D4,0x151C2624,0x151C26A0,0x15081910}
for owner,frame,threshold in ((0x151C0698,0x308,0x40),(0x151C229C,0x1A0,0x4C)):
    for pc in range(owner,owner+a.functions[owner]['size'],4):
        w=a.word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;imm=w&65535
        if op==9 and rs==29 and rt==29:
            assert imm in ((-frame)&65535,frame)
            changes[pc]=(w&0xFFFF0000)|((-(frame+16) if imm&32768 else frame+16)&65535)
        elif rs==29 and op in (9,32,33,35,36,37,40,41,43,49,53,57,61):
            if imm>=threshold:
                assert imm<0x8000
                changes[pc]=(w&0xFFFF0000)|(imm+16)
        elif rs==29:raise AssertionError(('Unreviewed SP-derived instruction',hex(pc),hex(w)))
changes[0x151C0C88]=0x240700E0
assert a.word(0x151C2624)==0x25AA00B0
for pc in sites:
    prev=a.word(pc-4)
    assert prev>>26 not in (1,2,3,4,5,6,7,20,21,22,23) and not(prev>>26==0 and prev&63 in (8,9)),hex(pc)
assert not set(changes)&set(a.relocations)
assert a.word(0x15081910)==0x01EEC024

def assembly(pc,save,restore,argument):
    out=[f'.global conker_ray_pipeline_site_{pc:08X}',f'conker_ray_pipeline_site_{pc:08X}:']
    replay=f'.word 0x{changes.get(pc,a.word(pc)):08X}'
    if pc in (0x151C069C,0x151C2440):
        local=0x40 if pc==0x151C069C else 0x4C
        out+=save()+[f'addiu $a0,$sp,{96+local}',f'addiu $a1,$zero,{int(pc==0x151C2440)}',
                      'jal native_ray_filter_default','nop']+restore()+[replay]
    elif pc in (0x151C09A4,0x151C245C):
        local=0x44 if pc==0x151C09A4 else 0x50
        reg=3 if pc==0x151C09A4 else 2
        out+=[replay]+save()+[f'addiu $a0,$sp,{96+local}',
            'lui $a1,%hi(conker_native_ray_producer+40)',
            'addiu $a1,$a1,%lo(conker_native_ray_producer+40)']+argument(6,reg)+[
            'jal native_ray_filter_capture','nop']+restore()
    elif pc in (0x151C0A10,0x151C24D4):
        local,slot=(0x40,0x28) if pc==0x151C0A10 else (0x4C,0x40)
        out+=save()+[f'addiu $t8,$sp,{96+local}',f'sw $t8,{96+slot}($sp)']+restore()
    elif pc==0x151C2624:
        # Preserve every caller extra byte and align only the appended words.
        out+=['addiu $t2,$t5,3','srl $t2,$t2,2','sll $t2,$t2,2','addiu $t2,$t2,192']
    elif pc in (0x151C0CC8,0x151C26A0):
        local,data,field=(0x44,0x58,0xCC) if pc==0x151C0CC8 else (0x50,0x60,0xAC)
        out+=save()+[f'lw $a0,{96+data}($sp)',f'addiu $a1,$sp,{96+local}']
        if pc==0x151C0CC8:out+=['addiu $a2,$zero,208']
        else:out+=['lw $a2,624($sp)','addiu $a2,$a2,176'] # newSP210 + save96
        out += [f'addiu $a3,$zero,{field}','jal native_ray_filter_commit','nop']+restore()+[replay]
    else:
        assert pc==0x15081910
        out+=save()+argument(4,14)+argument(5,17)+['jal native_ray_filter_query','nop','sw $v0,12($sp)']+restore(24)
    return out+[f'.global conker_ray_pipeline_end_{pc:08X}',f'conker_ray_pipeline_end_{pc:08X}:']

def c_state():return codec_state()+r'''
void native_ray_filter_default(volatile u32* descriptor,u32 all){
    descriptor[0]=0x50503737U;descriptor[1]=all?0xFFFFFFFFU:0;
    descriptor[2]=all?0xFFFFFFFFU:0;descriptor[3]=all?0x1FFFU:0;
}
'''
