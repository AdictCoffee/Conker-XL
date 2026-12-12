"""Prepared actor77 eligible-contact scan; not integrated or installed.

The two original per-index ANDs must query the correct word. Widening only
the five loop constants would alias actor32 to0 and actor64 to0.
"""
import native_actor_pool_support as a
counts={}
for pc in (0x150BDDA0,0x150BDDA8,0x150BDDC0,0x150BDDCC,0x150BDE6C):
    assert a.word(pc)&65535==25
    counts[pc]=(a.word(pc)&0xFFFF0000)|77
sites={0x150BDD98:12,0x150BDDB8:15}
assert a.word(0x150BDD98)==0x01636024 and a.word(0x150BDDB8)==0x01C37824
assert all(a.owner(pc)==0x150BDB70 for pc in (*counts,*sites))
def c_state():return r'''
u32 native_contact_scan_query(u32 index){if(index>=77)return 0;return native_contact_word(index,1)&(1U<<(index&31));}
'''
def assembly(pc,save,restore,argument):
    return [f'.global conker_contact_scan_site_{pc:08X}',f'conker_contact_scan_site_{pc:08X}:']+save()+argument(4,2)+[
        'jal native_contact_scan_query','nop','sw $v0,12($sp)']+restore(sites[pc])+[
        f'.global conker_contact_scan_end_{pc:08X}',f'conker_contact_scan_end_{pc:08X}:']
