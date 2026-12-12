"""Native per-index status64 pilot; aggregate script API remains pending."""
from pathlib import Path
import json,tomllib
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
manifest=json.loads((ROOT/'raptor16-status64-v1.json').read_text())
banks={'eliminated':0,'transition':1,'hud':2}
queries={int(q['pc'],16):q for q in manifest['queries']}
sites={pc:('query',(int(q['resume'],16)-pc)//4,q) for pc,q in queries.items()}
# Keep the freeze branch and its SH delay, and the transition JAL untouched.
for pc,count,bank,index,operation,replay,result in (
    (0x1507D6B8,5,0,12,1,4,15),
    (0x15055D98,5,0,12,1,4,15),
    (0x1507DCD8,1,1,17,0,0,10),
    (0x1508E908,1,0,7,0,0,15),
    (0x1508E910,1,1,7,1,0,25),
    (0x1508E914,1,0,13,1,0,24),
    (0x151E8B10,5,2,5,1,4,13),
    (0x151E8C30,3,2,None,1,2,13)):
    sites[pc]=('write',count,dict(bank=bank,index=index,operation=operation,replay=replay,result=result))
for pc,bank in ((0x15018700,0),(0x15018708,1),(0x151E8AAC,2),(0x151E8C78,2)):
    sites[pc]=('clear',1,dict(bank=bank))
skipped={pc+i*4 for pc,(_,count,_) in sites.items() for i in range(1,count)}
owners={actors.owner(pc) for pc in sites}
base=set(json.loads((ROOT/'native-actor-contact-build.json').read_text())['replacements'])
new_owners={o for o in owners if actors.functions[o]['name'] not in base}
dispatch=json.loads((ROOT/'native-status-dispatch-audit.json').read_text())
tables={int(r['pc'],16):r for r in dispatch['indirect_sites'] if actors.owner(int(r['pc'],16)) in new_owners}
assert set(tables)=={0x1510BB44}
assert all(r['kind']=='local jump table' and r['delay_word']=='00000000' for r in tables.values())
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
camera=json.loads((ROOT/'native-camera-bindings.json').read_text())
camera_hooks={int(c['before_guest_pc'],16):n for c,n in zip(camera['callbacks'],('conker_forward_camera_pass','conker_forward_depth_camera'))}
for o in owners:
    f=actors.functions[o]
    if o in new_owners:
        assert not any(p.get('func')==f['name'] for p in config['patches'].get('instruction',[]))
        for h in config['patches'].get('hook',[]):
            if h.get('func')==f['name']:assert h['before_vram'] in camera_hooks
    for pc in range(o,o+f['size'],4):
        w=actors.word(pc);op=w>>26;rs=w>>21&31
        if o in new_owners and op==0 and w&63==8 and rs!=31:assert pc in tables
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            delta=w&65535;delta-=65536 if delta&32768 else 0
            target=pc+4+delta*4
            assert target not in skipped,(hex(pc),'Branch into replaced status operation')
            if o in new_owners:assert o<=target<o+f['size']
for pc in sites:
    prior=actors.word(pc-4)
    assert prior>>26 not in (1,2,3,4,5,6,7,20,21,22,23) and not(prior>>26==0 and prior&63 in (8,9)),hex(pc)

def call(save,restore,argument,bank,index,helper,result=None,operation=None):
    out=save()+[f'addiu $a0,$zero,{bank}']
    if index is None:out+=['lw $a1,424($sp)'] # original SP+0x148 plus96
    else:out+=argument(5,index)
    if operation is not None:out+=[f'addiu $a2,$zero,{operation}']
    out+=['jal '+helper,'nop']
    if result is not None:out+=['sw $v0,12($sp)']
    return out+restore(result)

def assembly(pc,save,restore,argument):
    kind,count,q=sites[pc]
    out=[f'.global conker_status_site_{pc:08X}',f'conker_status_site_{pc:08X}:']
    if kind=='query' and q.get('indices'):
        # Original masks for both indices were precombined in T0; the query
        # now computes each bit from its own word, including mixed low/high.
        out+=[f'.word 0x{actors.word(pc):08X}']
        out+=save()+argument(4,19)+argument(5,5)+['jal native_status_pair','nop','sw $v0,12($sp)']+restore(q['result'])
    elif kind=='query':
        if q.get('prefix_mflo'):out+=[f'.word 0x{actors.word(pc+4):08X}']
        first=actors.word(pc)
        mask_reg=first>>16&31 if first>>26 in (33,37) else actors.word(pc+(count-1)*4)>>21&31
        out+=call(save,restore,argument,banks[q['bank']],q['index'],'native_status_word',mask_reg)
        out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in (range(1,count) if first>>26 in (33,37) else range(count))]
    elif kind=='clear':
        out+=save()+[f'addiu $a0,$zero,{q["bank"]}','jal native_status_clear','nop']+restore()
        out+=[f'.word 0x{actors.word(pc):08X}']
    else:
        out+=[f'.word 0x{actors.word(pc+i*4):08X}' for i in range(q['replay'])]
        out+=call(save,restore,argument,q['bank'],q['index'],'native_status_update',q['result'],q['operation'])
        if pc==0x15055D98:
            out+=save()+['addiu $a0,$zero,0','jal native_status_any','nop','sw $v0,12($sp)']+restore(24)
        else:out+=[f'.word 0x{actors.word(pc+(count-1)*4):08X}']
    return out+[f'.global conker_status_end_{pc:08X}',f'conker_status_end_{pc:08X}:']

def dispatch_assembly(pc):
    r=tables[pc];reg=r['register'];out=[f'.global conker_status_dispatch_{pc:08X}',f'conker_status_dispatch_{pc:08X}:','addiu $sp,$sp,-16','sw $at,0($sp)']
    for t in r['unique_targets']:
        target=int(t,16);out+=[f'lui $at,{target>>16}',f'ori $at,$at,{target&65535}',f'beq ${reg},$at,.Lstatus_route_{pc:08X}_{target:08X}','nop']
    out+=['break 0','nop']
    for t in r['unique_targets']:
        target=int(t,16);out+=[f'.Lstatus_route_{pc:08X}_{target:08X}:','lw $at,0($sp)','addiu $sp,$sp,16',f'b .L{target:08X}','nop']
    return out

def c_state():return r'''
RECOMP_IMPORT(".", void conker_forward_camera_pass(void));
RECOMP_IMPORT(".", void conker_forward_depth_camera(void));
RECOMP_IMPORT(".", void conker_bridge_camera_status(void* destination));
typedef struct {u32 magic,version,frames,ready,pass_calls,depth_calls,refused;} CameraState;
volatile CameraState conker_native_camera={0x53434D31,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_camera(void){conker_native_camera.frames++;conker_bridge_camera_status((void*)&conker_native_camera);}
typedef struct {u32 magic,version,capacity,frames,resets,clears,writes,reads,comparison_frames,mismatch_frames,before;u32 words[3][2],after;} StatusMasks;
volatile StatusMasks conker_native_status_masks={0x53544D31,1,64,0,0,0,0,0,0,0,0x53545331,{{0,0},{0,0},{0,0}},0x53545332};
static volatile u16* native_status_legacy(u32 bank){return (volatile u16*)(bank==0?0x800D18A0:bank==1?0x800D18A2:0x800E0BCC);}
void native_status_clear(u32 bank){if(bank>=3)return;conker_native_status_masks.words[bank][0]=0;conker_native_status_masks.words[bank][1]=0;*native_status_legacy(bank)=0;conker_native_status_masks.clears++;}
void native_status_reset(void){u32 bank;for(bank=0;bank<3;bank++){conker_native_status_masks.words[bank][0]=*native_status_legacy(bank);conker_native_status_masks.words[bank][1]=0;}conker_native_status_masks.resets++;}
u32 native_status_word(u32 bank,u32 index){conker_native_status_masks.reads++;if(bank>=3 || index>=64)return 0;return conker_native_status_masks.words[bank][index>>5];}
u32 native_status_pair(u32 a,u32 b){u32 first=0,second=0;if(a<64)first=native_status_word(0,a)&(1U<<(a&31));if(b<64)second=native_status_word(0,b)&(1U<<(b&31));return first|second;}
u32 native_status_update(u32 bank,u32 index,u32 set){u32 bit;volatile StatusMasks* m=&conker_native_status_masks;if(bank>=3)return 0;if(index<64){bit=1U<<(index&31);if(set)m->words[bank][index>>5]|=bit;else m->words[bank][index>>5]&=~bit;m->writes++;}*native_status_legacy(bank)=(u16)m->words[bank][0];return m->words[bank][0]&65535U;}
u32 native_status_any(u32 bank){if(bank>=3)return 0;return conker_native_status_masks.words[bank][0]|conker_native_status_masks.words[bank][1];}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_status_masks(void){u32 bank;volatile StatusMasks* m=&conker_native_status_masks;m->frames++;if(!m->resets)return;m->comparison_frames++;for(bank=0;bank<3;bank++)if((m->words[bank][0]&65535U)!=*native_status_legacy(bank)){m->mismatch_frames++;break;}}
'''
