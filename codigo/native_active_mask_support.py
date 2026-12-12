"""Two-word native participant activation; live count and event arrays stay16."""
from pathlib import Path
import json,tomllib
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'raptor16-tables64-v2.json').read_text())
queries={int(q['pc'],16):q for q in manifest['queries']}
sites={pc:('query',4 if q['resume'] is None else (int(q['resume'],16)-pc)//4,q) for pc,q in queries.items()}
sites[0x15017300]=('init',0,{})
sites[0x150174B0]=('clear',0,{}) # after retail bzero of the event block
skipped={pc+i*4 for pc,(_,count,_) in sites.items() for i in range(1,count)}
owners={actors.owner(pc) for pc in sites}
base=set(json.loads((ROOT/'native-actor-status-build.json').read_text())['replacements'])
new_owners={o for o in owners if actors.functions[o]['name'] not in base}
dispatch=json.loads((ROOT/'native-active-dispatch-audit.json').read_text())
tables={int(r['pc'],16):r for r in dispatch['indirect_sites'] if actors.owner(int(r['pc'],16)) in new_owners}
assert set(tables)=={0x150859F0} and all(r['kind']=='local jump table' and r['delay_word']=='00000000' for r in tables.values())
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
for owner in owners:
    f=actors.functions[owner]
    if owner in new_owners:assert not any(p.get('func')==f['name'] for kind in ('instruction','hook') for p in config['patches'].get(kind,[]))
    for pc in range(owner,owner+f['size'],4):
        w=actors.word(pc);op=w>>26;rs=w>>21&31
        if owner in new_owners and op==0 and w&63==8 and rs!=31:assert pc in tables
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            d=w&65535;d-=65536 if d&32768 else 0;target=pc+4+d*4
            assert target not in skipped
            if owner in new_owners:assert owner<=target<owner+f['size']
for pc in sites:
    prior=actors.word(pc-4)
    assert prior>>26 not in (1,2,3,4,5,6,7,20,21,22,23) and not(prior>>26==0 and prior&63 in (8,9)),hex(pc)

def assembly(pc,save,restore,argument,emit_word=None):
    if emit_word is None:emit_word=lambda at:[f'.word 0x{actors.word(at):08X}']
    kind,count,q=sites[pc]
    out=[f'.global conker_active_site_{pc:08X}',f'conker_active_site_{pc:08X}:']
    if kind=='init':out+=save()+argument(4,5)+['jal native_active_initialize','nop']+restore()
    elif kind=='clear':out+=save()+['jal native_active_clear','nop']+restore()
    elif q['resume'] is None:
        out+=save()+argument(4,q['index_register'])+['jal native_active_word','nop','sw $v0,12($sp)']+restore(9)
        for i in (2,3):out+=emit_word(pc+i*4)
        # Original JR RA and its AND delay remain after this wrapper.
    else:
        for i in range(count-1):out+=emit_word(pc+i*4)
        out+=save()+argument(4,q['index_register'])+['jal native_active_query','nop','sw $v0,12($sp)']+restore(q['result_register'])
    return out+[f'.global conker_active_end_{pc:08X}',f'conker_active_end_{pc:08X}:']

def dispatch_assembly(pc):
    r=tables[pc];out=[f'.global conker_active_dispatch_{pc:08X}',f'conker_active_dispatch_{pc:08X}:','addiu $sp,$sp,-16','sw $at,0($sp)']
    for t in r['unique_targets']:
        target=int(t,16);out+=[f'lui $at,{target>>16}',f'ori $at,$at,{target&65535}',f'beq ${r["register"]},$at,.Lactive_route_{pc:08X}_{target:08X}','nop']
    out+=['break 0','nop']
    for t in r['unique_targets']:
        target=int(t,16);out+=[f'.Lactive_route_{pc:08X}_{target:08X}:','lw $at,0($sp)','addiu $sp,$sp,16',f'b .L{target:08X}','nop']
    return out

def c_state(relocated_events=False):
    text=r'''
typedef struct {u32 magic,version,capacity,frames,initializations,clears,queries,comparison_frames,mismatch_frames,before;u32 words[2],after;} ActiveMask;
volatile ActiveMask conker_native_active_mask={0x41435436,1,64,0,0,0,0,0,0,0x41435441,{0,0},0x41435442};
void native_active_initialize(u32 selection){u32 index,count=COUNT;volatile ActiveMask* m=&conker_native_active_mask;m->words[0]=selection&65535U;m->words[1]=0;if(count>64)count=64;for(index=16;index<count;index++)m->words[index>>5]|=1U<<(index&31);m->initializations++;}
void native_active_clear(void){conker_native_active_mask.words[0]=0;conker_native_active_mask.words[1]=0;conker_native_active_mask.clears++;}
u32 native_active_word(u32 index){conker_native_active_mask.queries++;if(index>=64)return 0;return conker_native_active_mask.words[index>>5];}
u32 native_active_query(u32 index){if(index>=64){conker_native_active_mask.queries++;return 0;}return native_active_word(index)&(1U<<(index&31));}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_active_mask(void){volatile ActiveMask* m=&conker_native_active_mask;m->frames++;if(!m->initializations && !m->clears)return;m->comparison_frames++;if((m->words[0]&65535U)!=*(volatile u16*)0x800D2340)m->mismatch_frames++;}
'''
    if relocated_events:text='extern volatile u8 conker_native_event_block[];\n'+text.replace('(volatile u16*)0x800D2340','(volatile u16*)(conker_native_event_block+1864)')
    return text
