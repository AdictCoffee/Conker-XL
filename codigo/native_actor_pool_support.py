"""Native actor relocation at retail capacity25; reserve78 for later expansion."""
from pathlib import Path
import json,struct,sys,tomllib,bisect
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'cbfd-native-source'
sys.path.insert(0,str(SOURCE/'recomp'));import unpack_rom
image=unpack_rom.unpack((ROOT/'baseline.z64').read_bytes())
rewrite_count=unpack_rom.apply_rewrites(image,SOURCE/'recomp/code_rewrites.txt')
syms=tomllib.loads((SOURCE/'recomp/conker.us.syms.toml').read_text())
sections=[s for s in syms['section'] if s['size']]
functions={f['vram']:f for s in syms['section'] for f in s.get('functions',[])}
starts=sorted(functions)
def word(pc):
    s=next(s for s in sections if s['vram']<=pc<s['vram']+s['size'])
    return struct.unpack_from('>I',image,s['rom']+pc-s['vram'])[0]
def owner(pc):
    lo=starts[bisect.bisect_right(starts,pc)-1];assert pc<lo+functions[lo]['size'];return lo
plan=json.loads((ROOT/'native-actor-literal-plan.json').read_text())
assert plan['single_instruction_pairs'] and plan['group_count']==776
assert not json.loads((ROOT/'relocation-inventory.json').read_text())['embedded_actor_pointer_candidates']
assert not json.loads((ROOT/'kernel-actor-refs.json').read_text())['embedded_candidates']
relocations={};affected=set()
low_opcodes={9:'addiu',32:'lb',33:'lh',35:'lw',36:'lbu',37:'lhu',39:'lwu',40:'sb',41:'sh',43:'sw',49:'lwc1',57:'swc1',55:'ld',63:'sd'}
for group in plan['groups']:
    hi=int(group['lui_pc'],16);target=group['targets'][0];low=int(target['pc'],16)
    assert owner(hi)==owner(low)
    assert word(hi)==int(group['old_word'],16) and word(low)==int(target['old_word'],16)
    # First relocation pilot keeps sentinel25 and all retail iteration limits.
    delta=target['original_index']*812+int(target['field'],16)
    value=f'conker_native_actor_pool+{delta}'
    w=word(low);op=w>>26;rs=w>>21&31;rt=w>>16&31
    assert op in low_opcodes
    low_asm=(f'addiu ${rt},${rs},%lo({value})' if op==9 else
        f'{low_opcodes[op]} '+(f'$f{rt}' if op in (49,57) else f'${rt}')+f',%lo({value})(${rs})')
    assert hi not in relocations and low not in relocations
    relocations[hi]=f'lui ${group["register"]},%hi({value})'
    relocations[low]=low_asm;affected.add(owner(hi))
assert word(0x151BEE48)==0x3C09800D and word(0x151BEE4C)==0x25291548
relocations[0x151BEE48]='lui $t1,%hi(conker_native_actor_pool+21112)'
relocations[0x151BEE4C]='addiu $t1,$t1,%lo(conker_native_actor_pool+21112)'
affected.add(owner(0x151BEE48))
dispatch=json.loads((ROOT/'native-actor-dispatch-audit.json').read_text())
tables={int(r['pc'],16):r for r in dispatch['indirect_sites'] if r['kind']=='local jump table'}
assert len(tables)==50 and all(r['delay_word']=='00000000' and r['register']!=1 for r in tables.values())
retail_indirect_tail={int(r['pc'],16) for r in dispatch['indirect_sites'] if r['kind']=='unresolved indirect jump'}
assert retail_indirect_tail=={0x150AB404,0x150AB984}
external={int(r['pc'],16):r for r in dispatch['external_branches']}
assert len(external)==17
import native_actor_onebased_support as onebased
onebased.configure(sys.modules[__name__])
builtin_aliases={'__ll_lshift':'conker_actor_u64_left','__ull_rshift':'conker_actor_u64_right'}
builtin_aliases.update(__osPiGetAccess='conker_actor_pi_access_noop',__osPiRelAccess='conker_actor_pi_release_noop',
    osPiRawReadIo='conker_forward_pi_read_io')
def builtin_assembly():
    out=['.section .text.actor_math,"ax",@progbits']
    for kind,name in (('left','conker_actor_u64_left'),('right','conker_actor_u64_right')):
        out += ['.align 2',f'.global {name}',f'.type {name},@function',name+':',
            'addiu $sp,$sp,-16','sw $t0,0($sp)','sw $t1,4($sp)','sw $t2,8($sp)',
            'andi $t0,$a3,63','sltiu $t1,$t0,32',f'beq $t1,$zero,.Lmath_{kind}_large','nop',
            f'beq $t0,$zero,.Lmath_{kind}_zero','nop','subu $t1,$zero,$t0']
        if kind=='left':
            out += ['sllv $v0,$a0,$t0','srlv $t2,$a1,$t1','or $v0,$v0,$t2',
                f'b .Lmath_{kind}_done','sllv $v1,$a1,$t0',f'.Lmath_{kind}_large:',
                'sllv $v0,$a1,$t0',f'b .Lmath_{kind}_done','addu $v1,$zero,$zero']
        else:
            out += ['srlv $v1,$a1,$t0','sllv $t2,$a0,$t1','or $v1,$v1,$t2',
                f'b .Lmath_{kind}_done','srlv $v0,$a0,$t0',f'.Lmath_{kind}_large:',
                'srlv $v1,$a0,$t0',f'b .Lmath_{kind}_done','addu $v0,$zero,$zero']
        out += [f'.Lmath_{kind}_zero:','addu $v0,$a0,$zero','addu $v1,$a1,$zero',
            f'.Lmath_{kind}_done:','lw $t0,0($sp)','lw $t1,4($sp)','lw $t2,8($sp)',
            'addiu $sp,$sp,16','jr $ra','nop',f'.size {name},.-{name}']
    for name in ('conker_actor_pi_access_noop','conker_actor_pi_release_noop'):
        out+=['.align 2',f'.global {name}',f'.type {name},@function',name+':','jr $ra','nop',f'.size {name},.-{name}']
    return out
def dispatch_assembly(pc):
    r=tables[pc];reg=r['register'];targets=r['unique_targets']
    out=[f'.global conker_actor_dispatch_{pc:08X}',f'conker_actor_dispatch_{pc:08X}:',
        'addiu $sp,$sp,-16','sw $at,0($sp)']
    for text in targets:
        target=int(text,16)
        out += [f'lui $at,{target>>16}',f'ori $at,$at,{target&65535}',
            f'beq ${reg},$at,.Lactor_route_{pc:08X}_{target:08X}','nop']
    # Retail bounds make this unreachable; preserve a visible failure for an
    # unrecognized target instead of silently routing to a different case.
    out += ['break 0','nop']
    for text in targets:
        target=int(text,16)
        out += [f'.Lactor_route_{pc:08X}_{target:08X}:','lw $at,0($sp)','addiu $sp,$sp,16',
            f'b .L{target:08X}','nop']
    return out
def external_label(pc):return '.Lactor_tail_'+external[pc]['target'][2:].upper()
def tail_stubs(lo):
    targets=sorted({int(r['target'],16) for r in external.values() if r['function']==functions[lo]['name']})
    out=[]
    for target in targets:
        assert target in functions
        # LiveRecomp translates this to the same native call+return used by
        # upstream external tail branches. It does not write guestRA onJAL.
        out += [f'.Lactor_tail_{target:08X}:','jal '+functions[target]['name'],'nop','jr $ra','nop']
    return out
def c_state():return r'''
RECOMP_IMPORT(".", void conker_forward_pi_read_io(void));
RECOMP_IMPORT(".", void conker_bridge_pi_status(void* destination));
typedef struct {u32 magic,version,calls,refused;} PiState;
volatile PiState conker_native_pi={0x50494331,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_pi(void){conker_bridge_pi_status((void*)&conker_native_pi);}
typedef struct {
    u32 magic,version,capacity,allocated,frames,active,seen_mask,before;
    u8 pool[78*812];u32 after;
} ActorPoolState;
volatile ActorPoolState conker_native_actor_state __attribute__((aligned(16))) =
    {0x41503235,1,25,78,0,0,0,0x41435431,{0},0x41435432};
__asm__(".global conker_native_actor_pool\n.set conker_native_actor_pool,conker_native_actor_state+32");
typedef struct {
    u32 magic,version,matches,active,resource,participants,humans,samples,moved_mask,first_frame,last_frame;
    u32 first_state[16],last_state[16],first_position[48],last_position[48];
} ActorMotionState;
volatile ActorMotionState conker_native_actor_motion={0x414D4F31,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_actor_pool(void) {
    volatile ActorPoolState* a=&conker_native_actor_state;
    volatile ActorMotionState* m=&conker_native_actor_motion;
    u32 resource=RESOURCE,n=COUNT,i,j,first;
    a->frames++;a->active=0;a->seen_mask=0;
    for(i=0;i<25;i++)if(*(volatile u32*)&a->pool[i*812]){a->active++;a->seen_mask|=1U<<i;}
    if(n<2 || n>16 || resource<0x80000000U || resource>0x807FD800U ||
        (*(volatile u32*)resource&0xF000)!=0x2000 || *(volatile u32*)(resource+0x10)!=n){m->active=0;return;}
    for(i=0;i<n;i++) {
        volatile u32* actor=(volatile u32*)&a->pool[i*812];u32 state=actor[0x31C/4];
        if(!actor[0] || state<0x80000000U || state>=0x80800000U){m->active=0;return;}
    }
    first=!m->active || m->resource!=resource || m->participants!=n;
    if(first){m->matches++;m->active=1;m->resource=resource;m->participants=n;
        m->humans=*(volatile u8*)0x8008FD90;m->samples=0;m->moved_mask=0;m->first_frame=a->frames;}
    for(i=0;i<n;i++){
        volatile u32* actor=(volatile u32*)&a->pool[i*812];m->last_state[i]=actor[0x31C/4];
        if(first)m->first_state[i]=m->last_state[i];
        for(j=0;j<3;j++){
            u32 at=i*3+j,position=actor[0x14/4+j];
            if(first)m->first_position[at]=position;
            else if(m->last_position[at]!=position)m->moved_mask|=1U<<i;
            m->last_position[at]=position;
        }
    }
    m->samples++;m->last_frame=a->frames;
}
'''
