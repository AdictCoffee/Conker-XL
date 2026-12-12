"""RAPTOR FF0 kind overrides are queried with the current participant index.

Retail native initialization also seeds this32-slot object metadata table.
Keep those32 slots mirrored, preserve the EA4 object count, and reserve64
for the participant-indexed VM/native reads. Other object tables stay put.
"""
import native_actor_pool_support as a
from native_word_banks_support import control, owners as word_owners
sites={0x1508AB2C:43,0x1508DAA8:43,0x1508DD38:35}
expected={0x1508AB2C:0xAD400FF0,0x1508DAA8:0xAC600000,0x1508DD38:0x8D500000}
assert all(a.word(pc)==expected[pc] for pc in sites)
assert a.word(0x1508AB28)==0x0D4236BB
assert a.word(0x1508DD34)==0x14200003
owners={a.owner(pc) for pc in sites}
assert owners<=a.affected|word_owners
delays={pc:pc-4 for pc in sites if control(a.word(pc-4))}
assert delays=={0x1508AB2C:0x1508AB28,0x1508DD38:0x1508DD34}

def access(pc,save,restore,argument,suffix=''):
    w=a.word(pc);rs=w>>21&31;rt=w>>16&31;op=sites[pc]
    imm=(w&65535)-(65536 if w&32768 else 0)
    name=f'conker_kind_site_{pc:08X}{suffix}'
    out=[f'.global {name}',name+':']+save()+argument(4,rs)+[f'addiu $a0,$a0,{imm}']
    if op==43:out+=argument(5,rt)+['jal native_kind_store_effective','nop']+restore()
    else:out+=['jal native_kind_read_effective','nop','sw $v0,12($sp)']+restore(rt)
    return out+[f'.global {name}_end',name+'_end:']

def delayed_branch(pc,branch,lo,hi,save,restore,argument):
    assert pc==0x1508DD34
    w=a.word(pc);delay=pc+4;target=pc+4+(w&65535)*4
    taken=f'.Lkind_taken_{pc:08X}'
    out=[f'.global conker_kind_branch_{pc:08X}',f'conker_kind_branch_{pc:08X}:',branch(pc,w,lo,hi).rsplit(',',1)[0]+','+taken,'nop']
    out+=access(delay,save,restore,argument,'_fall')
    out += [f'b .L{pc+8:08X}','nop',taken+':']
    out+=access(delay,save,restore,argument,'_taken')
    return out+[f'b .L{target:08X}','nop']

def integrate_c(text):
    anchor='void vector_vm_store(u32 base,u32 index,u32 value) {'
    assert text.count(anchor)==1
    code=r'''
typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 kinds[64],after;
} ObjectKindBank;
volatile ObjectKindBank conker_native_object_kinds={0x4F4B3634,1,64,0,0,0,0,0x4F4B4131,{0},0x4F4B4132};
static volatile u32* native_kind_bank(u32 resource){
    u32 i;
    if(COUNT<=16 || COUNT>64 || native_raptor_team_limit()!=64 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_object_kinds.resource!=resource){
        conker_native_object_kinds.resource=resource;conker_native_object_kinds.initializations++;
        for(i=0;i<64;i++)conker_native_object_kinds.kinds[i]=i<32?*(volatile u32*)(resource+0xFF0+i*4):0;
    }
    return conker_native_object_kinds.kinds;
}
void native_kind_store_effective(u32 address,u32 value){
    u32 r=RESOURCE,delta=address-r-0xFF0;volatile u32* array=native_kind_bank(r);
    if(array && delta<256 && !(delta&3)){
        array[delta/4]=value;conker_native_object_kinds.stores++;
        if(delta<128)*(volatile u32*)address=value;
    }else *(volatile u32*)address=value;
}
u32 native_kind_read_effective(u32 address){
    u32 r=RESOURCE,delta=address-r-0xFF0;volatile u32* array=native_kind_bank(r);
    if(array && delta<256 && !(delta&3)){conker_native_object_kinds.reads++;return array[delta/4];}
    return *(volatile u32*)address;
}
'''
    text=text.replace(anchor,code+'\n'+anchor,1)
    old='volatile u32* array=native_script_participant_offset(offset) ?'
    assert text.count(old)==2
    text=text.replace(old,'volatile u32* array=offset==0xFF0U ? native_kind_bank(resource) : native_script_participant_offset(offset) ?')
    old='if(index<16)*(volatile u32*)(base+index*4)=value;'
    assert text.count(old)==1
    text=text.replace(old,'if(index<(offset==0xFF0U?32U:16U))*(volatile u32*)(base+index*4)=value;',1)
    old='conker_native_script_participants.resource=0;'
    assert text.count(old)==1
    text=text.replace(old,old+'\n    conker_native_object_kinds.resource=0;',1)
    old='if(native_script_participant_offset(offset))conker_native_script_participants.stores++;'
    assert text.count(old)==1
    text=text.replace(old,old+'\n        if(offset==0xFF0U)conker_native_object_kinds.stores++;',1)
    old='if(native_script_participant_offset(offset))conker_native_script_participants.reads++;'
    assert text.count(old)==1
    text=text.replace(old,old+'if(offset==0xFF0U)conker_native_object_kinds.reads++;',1)
    return text
