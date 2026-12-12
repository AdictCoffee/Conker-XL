"""Audit and adapt five RAPTOR bytecode operands after spawn rows move.

Only the reviewed script is touched. The first VM array store carries its
original S0 script pointer; the interpreter body and its jump machinery stay
native. Code offsets and instruction lengths never change.
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parent
PATCHES = ((0x70, '0212ffd8fffc0010', 6, 16),
           (0x43C, '861e201424c40000', 2, 0x2014),
           (0x444, '861e201524c40001', 2, 0x2015),
           (0x44C, '861e201624c40002', 2, 0x2016),
           (0x494, '80182011', 2, 0x2011))

def audit():
    data = json.loads((R/'native-script-participant-audit.json').read_text())
    base = int(data['script_base'], 16)
    rows = {int(x['pc'], 16)-base: x for x in data['instructions']}
    for off, expected, operand, value in PATCHES:
        assert rows[off]['bytes'] == expected
        assert bytes.fromhex(expected)[operand:operand+2] == value.to_bytes(2, 'big')
    # The extra scratch bank is required only because the audited init loop
    # now visits all participants. No map-indexed arrays are widened.
    uses = data['arrays']['0x20d0']
    assert len(uses) == 1 and uses[0]['opcode'] == 30
    assert uses[0]['operands'] == [[4,-1],[1,0x20D0],[0,-4]]
    return dict(script_size=data['script_size'], patch_sites=[hex(x[0]) for x in PATCHES],
                scratch_offset='0x20d0', map_refs=[hex(x[3]) for x in PATCHES[1:]])

def integrate_c(text):
    audit()
    anchor='void vector_vm_store(u32 base,u32 index,u32 value) {'
    assert text.count(anchor)==1
    code=r'''
typedef struct {
    u32 magic,version,capacity,script,resource,participants,patches,refusals,before;
    u32 scratch[64],after;
} ScriptLinks64;
volatile ScriptLinks64 conker_native_script_links={0x564D3634,1,64,0,0,0,0,0,0x564D4131,{0},0x564D4132};
u32 native_prepare_raptor_script(u32 script){
    u32 resource=RESOURCE,n=COUNT,delta,previous,i;
    volatile ScriptLinks64* s=&conker_native_script_links;
    if(n<2 || n>64 || native_raptor_team_limit()!=64 || script<0x80000000U || script>0x807F9000U)return 0;
    volatile u16* h=(volatile u16*)script;
    if(h[0]!=0x10BE || h[4]!=0x49BA || h[5]!=0x4AE0 || script+h[5]!=resource)return 0;
    /* Validate every immutable halfword before any store. Four map IDs must
     * share one old displacement; accept our own previous patch on reuse. */
    if(*(volatile u32*)(script+0x20)!=0x801B0000U ||
       *(volatile u16*)(script+0x24)!=0x001C ||
       *(volatile u32*)(script+0x70)!=0x0212FFD8U || *(volatile u16*)(script+0x74)!=0xFFFC ||
       *(volatile u16*)(script+0x43C)!=0x861E || *(volatile u32*)(script+0x440)!=0x24C40000U ||
       *(volatile u16*)(script+0x444)!=0x861E || *(volatile u32*)(script+0x448)!=0x24C40001U ||
       *(volatile u16*)(script+0x44C)!=0x861E || *(volatile u32*)(script+0x450)!=0x24C40002U ||
       *(volatile u16*)(script+0x494)!=0x8018){s->refusals++;return 0;}
    previous=*(volatile u16*)(script+0x43E)-0x2014U;
    if(previous>48 || *(volatile u16*)(script+0x446)!=0x2015U+previous ||
       *(volatile u16*)(script+0x44E)!=0x2016U+previous ||
       *(volatile u16*)(script+0x496)!=0x2011U+previous ||
       *(volatile u16*)(script+0x76)!=16U+previous){s->refusals++;return 0;}
    /* A cached script can survive a new match with fewer bots. Restore its
     * retail operands in that case instead of retaining a64-row init loop. */
    delta=n>16?n-16:0;
    if(s->resource!=resource || s->script!=script || s->participants!=n){
        for(i=0;i<64;i++)s->scratch[i]=i<16?*(volatile u32*)(resource+0x20D0+i*4):0xFFFFFFFFU;
        s->resource=resource;s->script=script;s->participants=n;
    }
    if(previous!=delta){
        *(volatile u16*)(script+0x76)=16+delta;
        *(volatile u16*)(script+0x43E)=0x2014U+delta;
        *(volatile u16*)(script+0x446)=0x2015U+delta;
        *(volatile u16*)(script+0x44E)=0x2016U+delta;
        *(volatile u16*)(script+0x496)=0x2011U+delta;
        s->patches++;
    }
    return 1;
}
static volatile u32* native_script_init_bank(u32 resource,u32 offset){
    if(offset!=0x20D0U || COUNT<=16 || COUNT>64 || native_raptor_team_limit()!=64 ||
       conker_native_script_links.resource!=resource || conker_native_script_links.participants!=COUNT)return (void*)0;
    return conker_native_script_links.scratch;
}
'''
    text=text.replace(anchor,code+'\nvoid vector_vm_store(u32 base,u32 index,u32 value,u32 script) {\n    native_prepare_raptor_script(script);',1)
    old='volatile u32* array='
    # Limit routing edits to the two VM entry points.
    start=text.index('void vector_vm_store(')
    end=text.index('RECOMP_HOOK_RETURN("func_1508BC20")',start)
    tail=text[start:end]
    assert tail.count(old)==2
    tail=tail.replace(old,old+'offset==0x20D0U ? native_script_init_bank(resource,offset) :',2)
    text=text[:start]+tail+text[end:]
    old='u32 native_spawn_table_expand(u32 total){'
    # State declaration precedes the VM entry points, while this constructor
    # is later in the translation unit.
    assert text.count(old)==1
    text=text.replace(old,old+'\n    conker_native_script_links.resource=0;',1)
    return text
