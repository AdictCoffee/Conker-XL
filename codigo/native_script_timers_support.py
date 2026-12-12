"""Isolate the RAPTOR per-participant timers at2518 and2558.

The2558[23/24] stores were captured overwriting the following heap header.
Both timer loops use the participant count; neighbouring object tables stay put.
"""
def integrate_c(text):
    anchor='void vector_vm_store(u32 base,u32 index,u32 value) {'
    assert text.count(anchor)==1
    code=r'''
typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 timers[2][64],after;
} ScriptTimers;
volatile ScriptTimers conker_native_script_timers={0x53433634,1,64,0,0,0,0,0x53434131,{{0}},0x53434132};
static int native_script_timer_offset(u32 offset){return offset==0x2518U || offset==0x2558U;}
static volatile u32* native_script_timer_bank(u32 resource,u32 offset){
    u32 i,b;
    if(!native_script_timer_offset(offset) || COUNT<=16 || COUNT>64 || native_raptor_team_limit()!=64 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_script_timers.resource!=resource){
        conker_native_script_timers.resource=resource;
        conker_native_script_timers.initializations++;
        for(b=0;b<2;b++)for(i=0;i<64;i++)
            conker_native_script_timers.timers[b][i]=i<16?*(volatile u32*)(resource+0x2518+b*64+i*4):0;
    }
    return conker_native_script_timers.timers[(offset-0x2518)/64];
}
'''
    text=text.replace(anchor,code+'\n'+anchor,1)
    old='volatile u32* array=offset==0x1EE4U ? native_script_role_bank(resource,offset) : word_offset(offset) ? bank(resource,offset) : native_float_bank(resource,offset);'
    assert text.count(old)==2
    text=text.replace(old,'volatile u32* array=native_script_timer_offset(offset) ? native_script_timer_bank(resource,offset) : offset==0x1EE4U ? native_script_role_bank(resource,offset) : word_offset(offset) ? bank(resource,offset) : native_float_bank(resource,offset);')
    old='conker_native_script_roles.resource=0;'
    assert text.count(old)==1
    text=text.replace(old,old+'\n    conker_native_script_timers.resource=0;',1)
    old='if(offset==0x1EE4U)conker_native_script_roles.stores++;'
    assert text.count(old)==1
    text=text.replace(old,old+'\n        if(native_script_timer_offset(offset))conker_native_script_timers.stores++;',1)
    old='if(offset==0x1EE4U)conker_native_script_roles.reads++;'
    assert text.count(old)==1
    text=text.replace(old,old+'if(native_script_timer_offset(offset))conker_native_script_timers.reads++;',1)
    return text
