"""Four signed-byte AI axis arrays; preserve byte stores and LB sign extension."""
import json
import native_word_banks_support as words
a=words.a
OFFSETS=(0x1705,0x1715,0x1725,0x1735)
sites={int(r['pc'],16):(int(r['resource_offset'],16),r['opcode'])
       for r in json.loads((words.ROOT/'retail-stack-resource-bank-refs.json').read_text())['accesses']
       if int(r['resource_offset'],16) in OFFSETS}
assert len(sites)==14 and all(op in (32,40) for off,op in sites.values())
owners={a.owner(pc) for pc in sites}
assert owners<=a.affected
delays={pc:pc-4 for pc in sites if words.control(a.word(pc-4))}
assert all(a.word(pc)>>26 in (3,4) for pc in delays.values())
for owner in owners:
    for pc in range(owner,owner+a.functions[owner]['size'],4):
        w=a.word(pc)
        if w>>26 in (1,4,5,6,7,20,21,22,23):
            imm=w&65535;imm-=65536 if imm&32768 else 0
            assert pc+4+imm*4 not in delays

def access(pc,save,restore,argument,suffix=''):
    off,op=sites[pc];w=a.word(pc);rs=w>>21&31;rt=w>>16&31
    assert w>>26==op and rs!=29
    imm=w&65535;imm-=65536 if imm&32768 else 0
    name=f'conker_input_site_{pc:08X}{suffix}'
    out=[f'.global {name}',name+':']+save()+argument(4,rs)+[f'addiu $a0,$a0,{imm}']
    if op==40:
        out+=argument(5,rt)+[f'addiu $a2,$zero,{off}','jal input_store_effective','nop']+restore()
    else:
        out+=[f'addiu $a1,$zero,{off}','jal input_read_effective','nop','sw $v0,12($sp)']+restore(rt)
    return out+[f'.global {name}_end',name+'_end:']

def delayed_branch(pc,branch,lo,hi,save,restore,argument):
    w=a.word(pc);assert w>>26==4 and (w>>21&31)==(w>>16&31)==0
    imm=w&65535;imm-=65536 if imm&32768 else 0
    target=pc+4+imm*4;assert lo<=target<hi
    return access(pc+4,save,restore,argument)+[f'b .L{target:08X}','nop']

def integrate_c(text):
    anchor='static volatile u32* bank(u32 resource,u32 offset) {'
    assert text.count(anchor)==1
    code=r'''
typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,frames,mismatches,before;
    unsigned char banks[4][64];u32 after;
} InputBanks;
volatile InputBanks conker_native_input_banks={0x494E3634,1,64,0,0,0,0,0,0,0x494E4131,{{0}},0x494E4132};
static int input_offset(u32 o){return o>=0x1705U && o<=0x1735U && ((o-0x1705U)&15U)==0;}
__attribute__((noinline)) void reset_native_input_banks(void){
    u32 r=RESOURCE,b,i;
    if(r<0x80000000U || r>0x807FE600U || COUNT<2 || COUNT>64)return;
    conker_native_input_banks.resource=r;conker_native_input_banks.initializations++;
    for(b=0;b<4;b++)for(i=0;i<64;i++)
        conker_native_input_banks.banks[b][i]=*(volatile unsigned char*)(r+0x1705+b*16+(i&15));
}
static volatile unsigned char* input_bank(u32 offset){
    u32 r=RESOURCE;
    if(!input_offset(offset) || r<0x80000000U || r>0x807FE600U || COUNT<2 || COUNT>64)return (void*)0;
    if(conker_native_input_banks.resource!=r){
        if(!valid_resource(r) && conker_native_word_banks.resource!=r)return (void*)0;
        reset_native_input_banks();
    }
    return conker_native_input_banks.banks[(offset-0x1705)/16];
}
void input_store_effective(u32 effective,u32 value,u32 offset){
    volatile unsigned char* p=input_bank(offset);u32 i=effective-RESOURCE-offset;
    if(!p || i>=COUNT || i>=64){*(volatile unsigned char*)effective=value;return;}
    p[i]=value;conker_native_input_banks.stores++;
    if(i<16)*(volatile unsigned char*)effective=value;
}
u32 input_read_effective(u32 effective,u32 offset){
    volatile unsigned char* p=input_bank(offset);u32 i=effective-RESOURCE-offset;
    if(!p || i>=COUNT || i>=64)return (u32)(int)*(volatile signed char*)effective;
    conker_native_input_banks.reads++;return (u32)(int)(signed char)p[i];
}
void compare_native_input_banks(void){
    u32 r=RESOURCE,b,i,bad=0;
    if(!valid_resource(r) || conker_native_input_banks.resource!=r)return;
    for(b=0;b<4;b++)for(i=0;i<COUNT && i<16;i++)
        bad|=conker_native_input_banks.banks[b][i]!=*(volatile unsigned char*)(r+0x1705+b*16+i);
    conker_native_input_banks.frames++;if(bad)conker_native_input_banks.mismatches++;
}
'''
    text=text.replace(anchor,code+'\n'+anchor,1)
    # Finalize only; lazy word-bank reset must not reference later C definitions.
    anchor2='void finalize_native_ai_banks(void) {\n    reset_native_word_banks();'
    assert text.count(anchor2)==1
    text=text.replace(anchor2,anchor2+'\n    reset_native_input_banks();',1)
    text=text.replace('    compare_native_word_banks();','    compare_native_word_banks();\n    compare_native_input_banks();',1)
    return text
