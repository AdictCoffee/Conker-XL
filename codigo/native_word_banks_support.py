"""Route legacy participant word vectors without overlapping neighbours.

Inventory follows resource aliases including stack spills. The normalized
offsets are reviewed against retail instructions; scalar and later structured
fields are deliberately excluded. Construction retains the finalized 16 asset
defaults and repeats those defaults for extra entries before scripts run.
"""
from pathlib import Path
import json
import native_actor_pool_support as a

ROOT=Path(__file__).resolve().parent
OFFSETS=(*range(0x1C,0x59D,64),0x1574,0xDDC,0xE64,0xEB0)
sites={}
for row in json.loads((ROOT/'retail-stack-resource-bank-refs.json').read_text())['accesses']:
    off=int(row['resource_offset'],16);pc=int(row['pc'],16)
    if off not in OFFSETS:continue
    value=(off,row['opcode'])
    assert row['opcode'] in (35,43)
    assert pc not in sites or sites[pc]==value,(hex(pc),sites.get(pc),value)
    sites[pc]=value
assert sites[0x1508A7E4]==(0x1C,43) and sites[0x1508AA14]==(0x9C,43)
assert all(sites[p][0]==0x1574 for p in (0x1508A960,0x1508A970,0x1508A974))
owners={a.owner(pc) for pc in sites}

def control(w):
    op=w>>26;rs=w>>21&31
    return op in (1,2,3,4,5,6,7,20,21,22,23) or op==0 and w&63 in (8,9) or op==17 and rs==8

delays={pc:pc-4 for pc in sites if control(a.word(pc-4))}
assert all(a.word(p)>>26 in (1,4,5,6,7,20,21,22,23) for p in delays.values())
# A direct jump to a delay instruction would need a separate entry path.
for owner in owners:
    for pc in range(owner,owner+a.functions[owner]['size'],4):
        w=a.word(pc);op=w>>26;rs=w>>21&31
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            imm=w&65535;imm-=65536 if imm&32768 else 0
            assert pc+4+imm*4 not in delays

def access(pc,save,restore,argument,suffix=''):
    off,op=sites[pc];w=a.word(pc);rs=w>>21&31;rt=w>>16&31
    assert w>>26==op and rs!=29
    imm=w&65535;imm-=65536 if imm&32768 else 0
    name=f'conker_word_site_{pc:08X}{suffix}'
    out=[f'.global {name}',name+':']+save()+argument(4,rs)+[f'addiu $a0,$a0,{imm}']
    if op==43:
        out+=argument(5,rt)+[f'addiu $a2,$zero,{off}','jal vector_store_effective','nop']+restore()
    else:
        out+=[f'addiu $a1,$zero,{off}','jal vector_read_effective','nop','sw $v0,12($sp)']+restore(rt)
    return out+[f'.global {name}_end',name+'_end:']

def delayed_branch(pc,branch,lo,hi,save,restore,argument):
    w=a.word(pc);delay=pc+4
    assert delays[delay]==pc
    imm=w&65535;imm-=65536 if imm&32768 else 0
    target=pc+4+imm*4
    assert lo<=target<hi
    taken=f'.Lword_taken_{pc:08X}'
    # Test the retail condition BEFORE any delay-load changes its operands.
    first=branch(pc,w,lo,hi).rsplit(',',1)[0]+','+taken
    out=[first,'nop']
    if w>>26<20:out+=access(delay,save,restore,argument,'_fall')
    out += [f'b .L{pc+8:08X}','nop',taken+':']
    out += access(delay,save,restore,argument,'_taken')
    return out+[f'b .L{target:08X}','nop']

def c_state():return r'''
typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,frames,mismatches,before;
    u32 banks[27][64],after;
} WordBanks;
volatile WordBanks conker_native_word_banks={0x57423634,3,64,0,0,0,0,0,0,0x57424131,{{0}},0x57424132};
static u32 word_ordinal(u32 offset){return offset==0x1574U?23:offset==0xDDCU?24:offset==0xE64U?25:offset==0xEB0U?26:(offset-0x1C)/64;}
static u32 word_offset_at(u32 bank){return bank==23?0x1574:bank==24?0xDDC:bank==25?0xE64:bank==26?0xEB0:0x1C+bank*64;}
static int word_offset(u32 offset){return offset==0x1574U || offset==0xDDCU || offset==0xE64U || offset==0xEB0U || (offset>=0x1CU && offset<=0x59CU && ((offset-0x1CU)&63U)==0);}
__attribute__((noinline)) void reset_native_word_banks(void){
    u32 resource=RESOURCE,b,i;
    if(resource<0x80000000U || resource>0x807FE600U || COUNT<2 || COUNT>64)return;
    conker_native_word_banks.resource=resource;conker_native_word_banks.initializations++;
    for(b=0;b<27;b++)for(i=0;i<64;i++)
        conker_native_word_banks.banks[b][i]=*(volatile u32*)(resource+word_offset_at(b)+(i&15)*4);
}
static volatile u32* native_word_bank(u32 resource,u32 offset){
    if(!word_offset(offset) || resource<0x80000000U || resource>0x807FE600U || COUNT<2 || COUNT>64)return (void*)0;
    if(conker_native_word_banks.resource!=resource){
        if(!valid_resource(resource))return (void*)0;
        reset_native_word_banks();
    }
    return conker_native_word_banks.banks[word_ordinal(offset)];
}
void compare_native_word_banks(void){
    u32 resource=RESOURCE,b,i,bad=0,n=COUNT;
    if(!valid_resource(resource) || conker_native_word_banks.resource!=resource)return;
    for(b=0;b<27;b++){
        if(b==1 || b==4)continue; /* Existing flags/targets keep their ABI. */
        for(i=0;i<n && i<16;i++)
            bad|=conker_native_word_banks.banks[b][i]!=*(volatile u32*)(resource+word_offset_at(b)+i*4);
    }
    conker_native_word_banks.frames++;if(bad)conker_native_word_banks.mismatches++;
}
'''

def integrate_c(text):
    anchor='static volatile u32* bank(u32 resource,u32 offset) {'
    assert text.count(anchor)==1
    text=text.replace(anchor,c_state()+'\n'+anchor,1)
    text=text.replace('    return offset==0x5C ? conker_native_vectors.flags : conker_native_vectors.targets;',
        '    if(offset==0x5C)return conker_native_vectors.flags;\n'
        '    if(offset==0x11C)return conker_native_vectors.targets;\n'
        '    return native_word_bank(resource,offset);',1)
    # The constructor has published its allocation but not its final type/count
    # when it first calls AI. Use its initialized-bank identity at that stage.
    text=text.replace(anchor+'\n    if(!valid_resource(resource))return (void*)0;',
        anchor+'\n    if(!valid_resource(resource) && conker_native_word_banks.resource!=resource)return (void*)0;',1)
    old='(offset==0x5C || offset==0x11C) ? bank(resource,offset) : native_float_bank(resource,offset);'
    assert text.count(old)==2
    text=text.replace(old,'word_offset(offset) ? bank(resource,offset) : native_float_bank(resource,offset);')
    text=text.replace('void finalize_native_ai_banks(void) {','void finalize_native_ai_banks(void) {\n    reset_native_word_banks();',1)
    text=text.replace('    compare_native_relations();','    compare_native_relations();\n    compare_native_word_banks();',1)
    return text
