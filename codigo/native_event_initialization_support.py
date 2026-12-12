"""Prepared event initialization for COUNT16..64; not integrated or installed.

ACT6 initialization already precedes this function's original prologue.
Its query selects each high participant without shifts that wrap at32.
The legacy halfword selection stays a low16 compatibility copy.
"""
import native_actor_pool_support as a
sites={0x1501739C:('selection',8),0x15017440:('limit',1)}
assert a.word(0x1501739C)==0x03334024
assert a.word(0x15017440)==0x24010010
assert all(a.owner(p)==0x15017300 for p in sites)
def c_state():return r'''
u32 native_event_initialization_limit(void){u32 count=COUNT;if(count<16)count=16;if(count>64)count=64;return count;}
'''
def assembly(pc,save,restore,argument):
    kind,result=sites[pc]
    out=[f'.global conker_event_init_site_{pc:08X}',f'conker_event_init_site_{pc:08X}:']+save()
    if kind=='selection':out+=argument(4,17)+['jal native_active_query','nop']
    else:out+=['jal native_event_initialization_limit','nop']
    return out+['sw $v0,12($sp)']+restore(result)+[f'.global conker_event_init_end_{pc:08X}',f'conker_event_init_end_{pc:08X}:']
