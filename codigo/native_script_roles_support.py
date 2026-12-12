"""RAPTOR script array1EE4: sixteen role words immediately before action tables.

The v39 hardware watch captured VM stores at indices22/23 destroying the
actions4/29 at1F3C. Only this participant array is relocated; the two-entry
action tables retain their retail addresses and semantics.
"""
def integrate_c(text):
    anchor='void vector_vm_store(u32 base,u32 index,u32 value) {'
    assert text.count(anchor)==1
    code=r'''
u32 native_raptor_team_limit(void);
typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 roles[64],after;
} ScriptRoles;
volatile ScriptRoles conker_native_script_roles={0x53523634,1,64,0,0,0,0,0x53524131,{0},0x53524132};
static volatile u32* native_script_role_bank(u32 resource,u32 offset){
    u32 i;
    if(offset!=0x1EE4U || COUNT<=16 || COUNT>64 || native_raptor_team_limit()!=64 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_script_roles.resource!=resource){
        conker_native_script_roles.resource=resource;
        conker_native_script_roles.initializations++;
        for(i=0;i<64;i++)conker_native_script_roles.roles[i]=i<16?*(volatile u32*)(resource+0x1EE4+i*4):0;
    }
    return conker_native_script_roles.roles;
}
'''
    text=text.replace(anchor,code+'\n'+anchor,1)
    old='volatile u32* array=word_offset(offset) ? bank(resource,offset) : native_float_bank(resource,offset);'
    assert text.count(old)==2
    text=text.replace(old,'volatile u32* array=offset==0x1EE4U ? native_script_role_bank(resource,offset) : word_offset(offset) ? bank(resource,offset) : native_float_bank(resource,offset);')
    # The constructor runs before the new scene's script initializes its roles.
    # Invalidate even when the guest allocator reuses the previous address.
    old='u32 native_spawn_table_expand(u32 total){'
    assert text.count(old)==1
    text=text.replace(old,old+'\n    conker_native_script_roles.resource=0;',1)
    text=text.replace('array[index]=value;conker_native_vectors.vm_stores++;',
        'array[index]=value;conker_native_vectors.vm_stores++;\n        if(offset==0x1EE4U)conker_native_script_roles.stores++;',1)
    old='if(array && index<64){conker_native_vectors.vm_reads++;return array[index];}'
    assert text.count(old)==1
    text=text.replace(old,'if(array && index<64){conker_native_vectors.vm_reads++;if(offset==0x1EE4U)conker_native_script_roles.reads++;return array[index];}',1)
    return text
