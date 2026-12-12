"""Native 64-slot flag/target banks, retaining 16 actors and legacy mirrors.

Replaces five bounded retail functions plus two interpreter array operations.
The interpreter's setjmp/longjmp entry and dispatch bodies remain original.
"""
from pathlib import Path
import struct,tomllib,json,subprocess,os,hashlib,sys,bisect
from native_package import make_opt_in
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'cbfd-native-source'
CANDIDATE_INIT_ONLY='--candidate-init-only' in sys.argv
CANDIDATE_SKIP_UPDATE='--candidate-skip-update' in sys.argv
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
RAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER
EVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH
CACHE_RESERVE='--cache-reserve' in sys.argv or EVENTS_RESERVE
BYTE_TABLES='--byte-tables' in sys.argv or CACHE_RESERVE
ACTIVE_MASK='--active-mask' in sys.argv or BYTE_TABLES
STATUS_MASK='--status-mask' in sys.argv or ACTIVE_MASK
CONTACT_MASK='--contact-mask' in sys.argv or STATUS_MASK
RENDER_MASK='--render-mask' in sys.argv or CONTACT_MASK
EFFECTS_RESERVE='--effects-reserve' in sys.argv or RENDER_MASK
SCRATCH_RESERVE='--scratch-reserve' in sys.argv or EFFECTS_RESERVE
ACTOR_POOL='--actor-pool' in sys.argv or SCRATCH_RESERVE
HOST_HOOKS='--host-hooks' in sys.argv or ACTOR_POOL
RELATIONS='--relations' in sys.argv or HOST_HOOKS
CANDIDATES='--candidates' in sys.argv or CANDIDATE_INIT_ONLY or CANDIDATE_SKIP_UPDATE or RELATIONS
FLOAT_INIT='--float-init' in sys.argv or CANDIDATES
FLOATS='--floats' in sys.argv or FLOAT_INIT
RANKING='--ranking' in sys.argv or FLOATS
MOD=SOURCE/('mods/participant_vectors_candidate_skip_update' if CANDIDATE_SKIP_UPDATE else 'mods/participant_vectors_candidate_init_only' if CANDIDATE_INIT_ONLY else 'mods/participant_vectors_candidates' if CANDIDATES else 'mods/participant_vectors_float_init' if FLOAT_INIT else 'mods/participant_vectors_floats' if FLOATS else 'mods/participant_vectors_ranking' if RANKING else 'mods/participant_vectors');TOOLS=ROOT/'native-tools'
if RELATIONS:MOD=SOURCE/'mods/participant_vectors_relations'
if HOST_HOOKS:MOD=SOURCE/'mods/participant_vectors_host_hooks'
if ACTOR_POOL:MOD=SOURCE/'mods/participant_vectors_actor_pool'
if SCRATCH_RESERVE:MOD=SOURCE/'mods/participant_vectors_actor_scratch'
if EFFECTS_RESERVE:MOD=SOURCE/'mods/participant_vectors_actor_effects'
if RENDER_MASK:MOD=SOURCE/'mods/participant_vectors_actor_render'
if CONTACT_MASK:MOD=SOURCE/'mods/participant_vectors_actor_contact'
if STATUS_MASK:MOD=SOURCE/'mods/participant_vectors_actor_status'
if ACTIVE_MASK:MOD=SOURCE/'mods/participant_vectors_actor_active'
if BYTE_TABLES:MOD=SOURCE/'mods/participant_vectors_byte_tables'
if CACHE_RESERVE:MOD=SOURCE/'mods/participant_vectors_cache'
if EVENTS_RESERVE:MOD=SOURCE/'mods/participant_vectors_events'
if RAY_SCRATCH:MOD=SOURCE/'mods/participant_vectors_ray_scratch'
if RAY_PRODUCER:MOD=SOURCE/'mods/participant_vectors_ray_producer'
if RAY_PIPELINE:MOD=SOURCE/'mods/participant_vectors_ray_pipeline'
if ACTOR_CAPACITY:MOD=SOURCE/'mods/participant_vectors_capacity'
if CACHE_BOUNDS:MOD=SOURCE/'mods/participant_vectors_cache_bounds'
if EVENT_INIT:MOD=SOURCE/'mods/participant_vectors_event_init'
if CONTACT_SCAN:MOD=SOURCE/'mods/participant_vectors_contact_scan'
if ROSTER64:MOD=SOURCE/'mods/participant_vectors_roster64'
LLVM=TOOLS/'llvm-mingw-20261006-ucrt-x86_64/bin'
host_hooks={};bridge=None
if HOST_HOOKS:
    from native_host_hook_support import bindings,build_bridge,NAMES,imports_and_state
    host_spec=bindings()
    bridge=build_bridge(pi_read_io=ACTOR_POOL,status_camera=STATUS_MASK)
    host_hooks={int(c['before_guest_pc'],16):name for c,name in zip(host_spec['callbacks'],NAMES)}
for p in (MOD,MOD/'src',MOD/'build'):p.mkdir(exist_ok=True)
syms=tomllib.loads((SOURCE/'mods/syms/conker.us.syms.toml').read_text())
functions={f['vram']:f for s in syms['section'] for f in s.get('functions',[])}
game=(ROOT/'game.bin').read_bytes()
sites={0x1508AAA4:(0x5C,43),0x1508AAB0:(0x11C,43),0x1508B8CC:(0x5C,43),
       0x1508E594:(0x5C,43),0x1508BB20:(0x11C,35),0x1508D884:(0x11C,35),0x1508D8A0:(0x11C,35)}
word_banks=None
if ROSTER64:
    import native_word_banks_support as word_banks
    import native_input_banks_support as input_banks
    sites=dict(word_banks.sites)
starts=(0x1508A6FC,0x1508B3F8,0x1508B9BC,0x1508D850,0x1508DC24)
if RANKING:starts += (0x1508BC20,0x1508BF14)
candidate_audit=None
candidate_words={}
if CANDIDATES:
    candidate_audit=json.loads((ROOT/'native-candidates-audit.json').read_text())
    if not CANDIDATE_INIT_ONLY:
        candidate_words={int(pc,16):int(w,16) for pc,w in candidate_audit['sites'].items()}
        if not CANDIDATE_SKIP_UPDATE:starts += (0x1508A1BC,)
    assert all(not f['indirect_jumps'] and not f['external_branches'] for f in candidate_audit['functions'])
relation_sites={}
if RELATIONS:
    relation_audit=json.loads((ROOT/'native-relations-audit.json').read_text())
    assert all(not f['indirect_jumps'] and not f['external_branches'] for f in relation_audit['functions'])
    starts=tuple(dict.fromkeys((*starts,*(f['function']['vram'] for f in relation_audit['functions']))))
    for item in relation_audit['sites']:
        pc=int(item['pc'],16)+(4 if item['kind']=='row_copy' else 0)
        relation_sites[pc]=item
if HOST_HOOKS:starts=tuple(dict.fromkeys((*starts,0x1502CCFC,0x15126378,0x15186794)))
actors=None
if ACTOR_POOL:
    import native_actor_pool_support as actors
    starts=tuple(dict.fromkeys((*starts,*sorted(actors.affected))))
effects=None
if EFFECTS_RESERVE:
    import native_effects_support as effects
    starts=tuple(dict.fromkeys((*starts,*sorted(effects.owners))))
render_mask=None
if RENDER_MASK:import native_render_mask_support as render_mask
contact_mask=None
if CONTACT_MASK:
    import native_contact_mask_support as contact_mask
    starts=tuple(dict.fromkeys((*starts,*sorted(contact_mask.owners))))
status_mask=None
if STATUS_MASK:
    import native_status_mask_support as status_mask
    starts=tuple(dict.fromkeys((*starts,*sorted(status_mask.owners))))
    host_hooks.update(status_mask.camera_hooks)
active_mask=None
if ACTIVE_MASK:
    import native_active_mask_support as active_mask
    starts=tuple(dict.fromkeys((*starts,*sorted(active_mask.owners))))
byte_tables=None
if BYTE_TABLES:
    import native_byte_table_support as byte_tables
    starts=tuple(dict.fromkeys((*starts,*sorted(byte_tables.owners))))
cache=None
if CACHE_RESERVE:
    import native_cache_support as cache
    starts=tuple(dict.fromkeys((*starts,*sorted(cache.owners))))
events=None
if EVENTS_RESERVE:
    import native_event_support as events
    starts=tuple(dict.fromkeys((*starts,*sorted(events.owners))))
ray_scratch=None
if RAY_SCRATCH:import native_raycast_scratch_support as ray_scratch
ray_producer=None
if RAY_PRODUCER:import native_ray_producer_support as ray_producer
ray_pipeline=None
if RAY_PIPELINE:
    import native_ray_pipeline_assembly as ray_pipeline
    starts=tuple(dict.fromkeys((*starts,*sorted(ray_pipeline.owners))))
roster64=None
if ROSTER64:import native_roster64_support as roster64
contact_scan=None
if CONTACT_SCAN:import native_contact_scan_support as contact_scan
event_init=None
if EVENT_INIT:import native_event_initialization_support as event_init
bounds=None
if CACHE_BOUNDS:import native_cache_bounds_support as bounds
capacity=None
if ACTOR_CAPACITY:
    import native_actor_capacity_support as capacity
    capacity.configure(actors,effects)
float_sites={};skipped_float_initializer=[]
if FLOATS:
    starts += (0x1508CAD8,)
    if FLOAT_INIT:starts += (0x15089BC0,)
    ordered=sorted(functions)
    for item in json.loads((ROOT/'resource-float-bank-plan.json').read_text())['bank_candidates']:
        pc=int(item['pc'],16);owner=ordered[bisect.bisect_right(ordered,pc)-1]
        if owner==0x15089BC0 and not FLOAT_INIT:
            skipped_float_initializer.append(hex(pc));continue
        assert owner in starts and int(item['op']) in (49,57)
        assert not item['previous_is_delay_slot'] and not item['memory_is_direct_target']
        float_sites[pc]=item
def word(pc):return byte_tables.word(pc) if BYTE_TABLES else actors.word(pc) if ACTOR_POOL else struct.unpack_from('>I',game,pc-0x15000000)[0]
scratch_words={}
if SCRATCH_RESERVE:
    for file in ('capacity-layout-draft.json','capacity-scratch-draft.json'):
        for item in json.loads((ROOT/file).read_text())['patches']:
            pc=0x15000000+int(item['offset'],16)
            if pc not in (0x1502BEE4,0x1502C1A0,0x1502C038,0x1502C0DC,
                          0x1507A2F8,0x1507A360,0x1507A364,0x1507A3A8):continue
            assert word(pc)==int(item['old'],16)
            scratch_words[pc]=int(item['new'],16)
    assert len(scratch_words)==8
saved=(1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25,31)
def save():
    return ['addiu $sp,$sp,-96']+[f'sw ${r},{16+i*4}($sp)' for i,r in enumerate(saved)]+[
        'mfhi $t8','sw $t8,88($sp)','mflo $t8','sw $t8,92($sp)']
def restore(result_reg=None):
    lines=['lw $t8,88($sp)','mthi $t8','lw $t8,92($sp)','mtlo $t8']
    lines += [f'lw ${r},{16+i*4}($sp)' for i,r in enumerate(saved)]
    if result_reg is not None:lines.append(f'lw ${result_reg},12($sp)')
    return lines+['addiu $sp,$sp,96']
def stored(r):return 16+saved.index(r)*4

def argument(dest,reg):
    return [f'lw ${dest},{stored(reg)}($sp)'] if reg in saved else [f'addu ${dest},${reg},$zero']

def relation_access(pc):
    item=relation_sites[pc];kind=item['kind'];w=word(pc)
    assert w==(int(item['word'],16) if kind!='row_copy' else 0xAD7916C0),hex(pc)
    lines=[f'.global conker_relation_site_{pc:08X}',f'conker_relation_site_{pc:08X}:']+save()
    if kind=='writer':
        lines+=argument(4,item['row_register'])+argument(5,item['column_register'])
        lines += [f'addiu $a2,$zero,{item["channels"]}',
                  f'addiu $a3,$zero,{int(item["operation"]=="set")}',
                  'jal native_relation_write','nop']+restore()
    elif kind=='query':
        source,reg=item['row_source']
        if source=='stack':lines+=[f'lw $a0,{reg+96}($sp)']
        else:
            lines+=argument(4,reg)
            if source=='pointer':lines+=['lui $t8,0x800D','lw $t8,0x23B0($t8)','subu $a0,$a0,$t8']
            if source in ('offset','pointer'):lines+=['srl $a0,$a0,2']
        lines+=argument(5,item['column_register'])
        lines += [f'addiu $a2,$zero,{item["channels"]}','jal native_relation_query','nop',
                  'sw $v0,12($sp)']+restore(item['result_register'])
    else:
        lines+=argument(4,6)+argument(5,3)+['srl $a0,$a0,2','srl $a1,$a1,2',
                  'jal native_relation_copy','nop']+restore()
    return lines+[f'.global conker_relation_end_{pc:08X}',f'conker_relation_end_{pc:08X}:']
def start(name):return ['.align 2',f'.global {name}',f'.type {name},@function',name+':']
asm=['.set noreorder','.set noat','.set nomacro','.set mips3','.section .recomp_patch,"ax",@progbits']
emitted=set();calls=[]
actor_emitted=set()
actor_targets=set() if not ACTOR_POOL else {int(t,16) for r in actors.tables.values() for t in r['unique_targets']}
def branch(pc,w,lo,hi):
    op=w>>26;rs=w>>21&31;rt=w>>16&31;imm=(w&65535)-(65536 if w&32768 else 0)
    target=pc+4+imm*4
    if lo<=target<hi:label=f'.L{target:08X}'
    else:
        assert ACTOR_POOL and pc in actors.external,(hex(pc),hex(target),'External branch in bounded retail body')
        label=actors.external_label(pc)
    if op==1:
        kinds={0:'bltz',1:'bgez',2:'bltzl',3:'bgezl',16:'bltzal',17:'bgezal',18:'bltzall',19:'bgezall'}
        return f'{kinds[rt]} ${rs},{label}'
    if op==17:
        assert rs==8
        return f'{("bc1f","bc1t","bc1fl","bc1tl")[rt&3]} {label}'
    kinds={4:'beq',5:'bne',6:'blez',7:'bgtz',20:'beql',21:'bnel',22:'blezl',23:'bgtzl'}
    return f'{kinds[op]} ${rs},'+(f'${rt},' if op in (4,5,20,21) else '')+label
def float_access(pc):
    w=word(pc);item=float_sites[pc];op=w>>26;rs=w>>21&31;ft=w>>16&31
    assert w==int(item['word'],16) and rs in saved and rs not in (29,31),(hex(pc),rs)
    imm=(w&65535)-(65536 if w&32768 else 0);bank=int(item['bank'],16)
    lines=save()+[f'lw $a0,{stored(rs)}($sp)',f'addiu $a0,$a0,{imm}']
    if op==57:
        lines += [f'mfc1 $a1,$f{ft}',f'addiu $a2,$zero,{bank}','jal native_float_store','nop']+restore()
    else:
        lines += [f'addiu $a1,$zero,{bank}','jal native_float_read','nop',f'mtc1 $v0,$f{ft}']+restore()
    return lines
skip_float_delays=set()
skip_relation_delays=set()
initializer_dispatch=None
if FLOAT_INIT:
    initializer_dispatch=json.loads((ROOT/'native-float-initializer-audit.json').read_text())
    assert not initializer_dispatch['existing_stack_zero_accesses']
    assert len(initializer_dispatch['jump_table_targets'])==8
starts=tuple(dict.fromkeys(starts))
if ROSTER64:
    starts=tuple(dict.fromkeys((*starts,*sorted(word_banks.owners))))
    import native_object_kind_support as object_kinds
    assert not object_kinds.sites.keys() & word_banks.sites.keys()
    # These owners are already subject to the actor-import/dispatch audit.
    assert word_banks.owners<=actors.affected|{0x1508A1BC,0x1508BF14,0x1508B3F8,0x1508B9BC,0x1508A6FC,0x1508D850,0x1508DC24,0x1508DA1C}
import native_raptor128_support as experimental128
experimental128.configure(globals())
skip_word_delays=set()
skip_input_delays=set()
skip_kind_delays=set()
emitted_inputs=set()
for lo in starts:
    name=functions[lo]['name'];hi=lo+functions[lo]['size'];asm+=start(name)
    for pc in range(lo,hi,4):
        w=word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31
        asm.append(f'.L{pc:08X}:')
        if ACTOR_POOL and pc in actors.onebased_labels:
            asm += [f'.global conker_actor_owner_ins_{pc:08X}',f'conker_actor_owner_ins_{pc:08X}:']
        if ROSTER64 and pc in (0x1508DD3C,0x1508DD44):
            asm += [f'.global conker_kind_continuation_{pc:08X}',f'conker_kind_continuation_{pc:08X}:']
        if RAY_SCRATCH and pc in ray_scratch.changes:
            assert pc not in actors.relocations
            w=ray_scratch.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if RAY_PRODUCER and pc in ray_producer.changes:
            w=ray_producer.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if RAY_PIPELINE and pc in ray_pipeline.changes:
            w=ray_pipeline.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if RAY_PIPELINE and pc in ray_pipeline.sites:
            asm+=ray_pipeline.assembly(pc,save,restore,argument);continue
        if ROSTER64 and pc in roster64.sites:
            asm+=roster64.assembly(pc,save,restore,argument);continue
        if ROSTER64 and pc in roster64.changes:
            w=roster64.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if CONTACT_SCAN and pc in contact_scan.sites:
            asm+=contact_scan.assembly(pc,save,restore,argument);continue
        if CONTACT_SCAN and pc in contact_scan.counts:
            w=contact_scan.counts[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if EVENT_INIT and pc in event_init.sites:
            asm+=event_init.assembly(pc,save,restore,argument);continue
        if CACHE_BOUNDS and pc in bounds.changes:
            w=bounds.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if ACTOR_CAPACITY and pc in capacity.changes:
            w=capacity.changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if ACTOR_CAPACITY and pc==0x151D5D14:
            asm+=capacity.producer_and(pc,save,restore,argument);continue
        if RAY_PRODUCER and pc in ray_producer.sites:
            asm+=ray_producer.assembly(pc,save,restore);continue
        if CACHE_RESERVE and pc==0x15017AF8:
            asm+=['addiu $a1,$zero,1536'];continue
        if CACHE_RESERVE and pc==0x151E2F1C:
            assert word(pc)==0x24050010
            asm+=['addiu $a1,$zero,77'];continue
        if CACHE_RESERVE and pc in cache.relocations:
            asm += [f'.global conker_cache_literal_{pc:08X}',f'conker_cache_literal_{pc:08X}:',
                cache.relocations[pc],f'.global conker_cache_literal_end_{pc:08X}',f'conker_cache_literal_end_{pc:08X}:']
            continue
        if BYTE_TABLES and pc in (0x151DF148,0x151DF158,0x151DF168,0x151DF180,0x151E1174,0x151E1184,0x151E1568,0x151E1580,0x151E19AC,0x151E19BC):
            asm += [f'.global conker_byte_clear_{pc:08X}',f'conker_byte_clear_{pc:08X}:']
        if BYTE_TABLES and any(hex(pc) in r['unique_targets'] for r in byte_tables.tables.values()):
            asm += [f'.global conker_byte_target_{pc:08X}',f'conker_byte_target_{pc:08X}:']
        if BYTE_TABLES and pc==byte_tables.special+4:continue
        if BYTE_TABLES and pc==byte_tables.special:
            asm += ['.global conker_byte_special_endpoint','conker_byte_special_endpoint:',
                f'.word 0x{word(pc):08X}',f'.word 0x{word(pc+4):08X}',
                'lui $v1,%hi(conker_native_roster+64)','addiu $v1,$v1,%lo(conker_native_roster+64)',
                '.global conker_byte_special_endpoint_end','conker_byte_special_endpoint_end:']
            continue
        if EVENTS_RESERVE and any(hex(pc) in r['unique_targets'] for r in events.tables.values()):
            asm += [f'.global conker_event_target_{pc:08X}',f'conker_event_target_{pc:08X}:']
        if ACTIVE_MASK and any(hex(pc) in r['unique_targets'] for r in active_mask.tables.values()):
            asm += [f'.global conker_active_target_{pc:08X}',f'conker_active_target_{pc:08X}:']
        if STATUS_MASK and any(hex(pc) in r['unique_targets'] for r in status_mask.tables.values()):
            asm += [f'.global conker_status_target_{pc:08X}',f'conker_status_target_{pc:08X}:']
        if CONTACT_MASK and pc==contact_mask.reset_pc:
            asm+=contact_mask.reset_assembly(save,restore)
            if STATUS_MASK:asm+=['.global conker_status_reset_site','conker_status_reset_site:']+save()+['jal native_status_reset','nop']+restore()+['.global conker_status_reset_end','conker_status_reset_end:']
        if ACTIVE_MASK and pc in active_mask.skipped:continue
        if ACTIVE_MASK and pc in active_mask.sites:
            asm+=active_mask.assembly(pc,save,restore,argument,events.emit if EVENTS_RESERVE else None)
            if active_mask.sites[pc][1]:continue
        if STATUS_MASK and pc in status_mask.skipped:continue
        if STATUS_MASK and pc in status_mask.sites:
            asm+=status_mask.assembly(pc,save,restore,argument);continue
        if CONTACT_MASK and pc in contact_mask.skipped:continue
        if CONTACT_MASK and pc in contact_mask.sites:
            asm+=contact_mask.assembly(pc,save,restore,argument);continue
        if RENDER_MASK and pc in render_mask.skipped:continue
        if RENDER_MASK and pc in render_mask.sites:
            asm+=render_mask.assembly(pc,save,restore,argument);continue
        if EVENTS_RESERVE and pc in events.relocations:
            assert pc not in events.helper_covered
            asm+=events.emit(pc);continue
        if EVENTS_RESERVE and pc in events.word_changes:
            w=events.word_changes[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if SCRATCH_RESERVE and lo in (0x1502BEE4,0x1507A2F8):
            asm += [f'.global conker_scratch_ins_{pc:08X}',f'conker_scratch_ins_{pc:08X}:']
        if pc in scratch_words:w=scratch_words[pc];op=w>>26;rs=w>>21&31;rt=w>>16&31
        if BYTE_TABLES and pc in byte_tables.relocations:
            asm += [f'.global conker_byte_literal_{pc:08X}',f'conker_byte_literal_{pc:08X}:',
                byte_tables.relocations[pc],f'.global conker_byte_literal_end_{pc:08X}',f'conker_byte_literal_end_{pc:08X}:']
            continue
        if EFFECTS_RESERVE and pc in effects.relocations:
            asm += [f'.global conker_effect_literal_{pc:08X}',f'conker_effect_literal_{pc:08X}:',
                effects.relocations[pc],f'.global conker_effect_literal_end_{pc:08X}',f'conker_effect_literal_end_{pc:08X}:']
            continue
        if ACTOR_POOL and pc in actor_targets:
            asm += [f'.global conker_actor_target_{pc:08X}',f'conker_actor_target_{pc:08X}:']
        if pc in host_hooks:
            prior=word(pc-4);assert prior>>26 not in (1,2,3,4,5,6,7,20,21,22,23)
            asm += [f'.global conker_host_hook_site_{pc:08X}',f'conker_host_hook_site_{pc:08X}:',
                'addiu $sp,$sp,-16','sw $ra,0($sp)','jal '+host_hooks[pc],'nop',
                'lw $ra,0($sp)','addiu $sp,$sp,16',
                f'.global conker_host_hook_end_{pc:08X}',f'conker_host_hook_end_{pc:08X}:']
        if CANDIDATES and not CANDIDATE_INIT_ONLY and pc in (0x1508A1BC,0x1508B9BC,0x1508BF14):
            asm += save()+['jal prepare_native_candidates','nop']+restore()
        if CANDIDATES and pc in (0x15089F70,0x1508A6D0):
            asm += save()+['jal '+('finalize_native_ai_banks' if pc==0x15089F70 else 'mirror_native_candidate_row'),'nop']+restore()
            if RELATIONS and pc==0x15089F70:
                asm+=save()+['jal reset_native_relations','nop']+restore()
        if CANDIDATES and pc in candidate_words:
            assert w==candidate_words[pc],hex(pc)
            pointers={0x1508A220:(11,40),0x1508A224:(9,40+16384),
                      0x1508B9F8:(8,40),0x1508B9FC:(10,40+16384),
                      0x1508BF88:(10,40),0x1508BF90:(11,40+16384)}
            if pc in pointers:
                reg,offset=pointers[pc]
                if pc==0x1508BF88:
                    # The weight pointer is a branch delay slot: prepare both
                    # pointers here, then leave its original delay as a NOP.
                    asm += ['lui $t2,%hi(conker_native_candidates+40)',
                            'addiu $t2,$t2,%lo(conker_native_candidates+40)',
                            'lui $t3,%hi(conker_native_candidates+16424)',
                            'addiu $t3,$t3,%lo(conker_native_candidates+16424)']
                elif pc==0x1508BF90:asm += ['nop']
                else:asm += [f'lui ${reg},%hi(conker_native_candidates+{offset})',
                             f'addiu ${reg},${reg},%lo(conker_native_candidates+{offset})']
                continue
            changes={0x1508A264:0x00035180,0x1508BA84:0x000B1980,0x1508C088:0x00071180,
                     0x1508BA88:0x24650040,0x1508C094:0x24450040,
                     0x1508A280:0x24040100,0x1508A63C:0x29810040,
                     0x1508A64C:0x24050040,0x1508A690:0x24040100}
            if pc in changes:w=changes[pc]
        if ACTOR_POOL and pc in actors.relocations:
            assert pc not in sites and pc not in float_sites and pc not in relation_sites
            asm += [f'.global conker_actor_literal_{pc:08X}',f'conker_actor_literal_{pc:08X}:',
                actors.relocations[pc],f'.global conker_actor_literal_end_{pc:08X}',f'conker_actor_literal_end_{pc:08X}:']
            actor_emitted.add(pc);continue
        if ACTOR_POOL and pc in actors.tables:
            asm += actors.dispatch_assembly(pc);continue
        if STATUS_MASK and pc in status_mask.tables:
            asm+=status_mask.dispatch_assembly(pc);continue
        if ACTIVE_MASK and pc in active_mask.tables:
            asm+=active_mask.dispatch_assembly(pc);continue
        if EVENTS_RESERVE and pc in events.tables:
            asm+=events.dispatch_assembly(pc);continue
        if BYTE_TABLES and pc in byte_tables.tables:
            asm+=byte_tables.dispatch_assembly(pc);continue
        if FLOAT_INIT and pc==0x15089C04:
            assert w==0x01C00008 and word(pc+4)==0
            # Preserve AT in the unused o32 argument-spill area. Convert the
            # constant eight-entry jump table to local branches, so the mod
            # loader does not need to infer a table in original game rodata.
            asm += ['sw $at,0($sp)']
            for target_text in initializer_dispatch['jump_table_targets']:
                target=int(target_text,16);assert lo<=target<hi
                asm += [f'lui $at,{target>>16}',f'ori $at,$at,{target&65535}',
                        f'beq $t6,$at,.L{target:08X}','lw $at,0($sp)']
            asm += ['b .L15089C60','nop']
            continue
        if pc in skip_float_delays:continue
        if pc in skip_relation_delays:continue
        if RELATIONS and op==3 and pc+4 in relation_sites:
            assert relation_sites[pc+4]['delayed_call']
            target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
            asm+=relation_access(pc+4)+['jal '+functions[target]['name'],'nop']
            skip_relation_delays.add(pc+4);calls.append(hex(target));continue
        if pc in relation_sites:
            assert word(pc-4)>>26 not in (1,2,3,4,5,6,7,20,21,22,23)
            asm+=relation_access(pc);continue
        if FLOATS and op==3 and pc+4 in float_sites:
            # The float transfer in the original call delay slot happens
            # before the callee runs. Keep that order with the helper call.
            assert float_sites[pc+4]['in_delay_slot']
            target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
            asm += float_access(pc+4)+['jal '+functions[target]['name'],'nop']
            skip_float_delays.add(pc+4);calls.append(hex(target));continue
        if pc in float_sites:
            assert not float_sites[pc]['in_delay_slot']
            asm += float_access(pc);continue
        if RANKING and pc in (0x1508BC20,0x1508BEE4):
            asm += save()+['jal '+('begin_native_ranking' if pc==0x1508BC20 else 'mirror_native_ranking'),'nop']+restore()
        if RANKING and lo in (0x1508BC20,0x1508BF14):
            threshold=0x60 if lo==0x1508BC20 else 0x8C
            if rs==29 and op in (9,32,33,35,36,37,40,41,43,49,53,57,61) and threshold<=(w&65535)<0x8000:
                w=(w&0xFFFF0000)|((w&65535)+48)
            if pc==lo:
                assert word(pc)==(0x27BDFF78 if lo==0x1508BC20 else 0x27BDFF50)
                w=(w&0xFFFF0000)|((w-48)&65535)
        if RANKING and pc in (0x1508BA30,0x1508BA38,0x1508BA44,0x1508BC58,0x1508BC6C,0x1508BEE0):
            expected={0x1508BA30:0x00097900,0x1508BA38:0x026F8821,0x1508BA44:0x263115B4,
                      0x1508BC58:0x8EB523B0,0x1508BC6C:0x26B515B4,0x1508BEE0:0x26B50010}
            assert word(pc)==expected[pc],hex(pc)
            asm += {
                0x1508BA30:['sll $t7,$t1,6'],
                0x1508BA38:['lui $s1,%hi(conker_native_rankings+40)','addiu $s1,$s1,%lo(conker_native_rankings+40)','addu $s1,$s1,$t7'],
                0x1508BA44:['nop'],
                0x1508BC58:['lui $s5,%hi(conker_native_rankings+40)'],
                0x1508BC6C:['addiu $s5,$s5,%lo(conker_native_rankings+40)'],
                0x1508BEE0:['addiu $s5,$s5,64']
            }[pc]
            continue
        if ROSTER64 and pc in skip_input_delays:continue
        if ROSTER64 and pc+4 in input_banks.delays:
            if op==3:
                target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
                # The retail delay stores zero and does not read RA. Complete
                # it before calling the original callee, preserving its effects.
                assert input_banks.a.word(pc+4)>>16&31==0
                asm+=input_banks.access(pc+4,save,restore,argument)
                asm += ['jal '+functions[target]['name'],'nop']
                calls.append(hex(target))
            else:asm+=input_banks.delayed_branch(pc,branch,lo,hi,save,restore,argument)
            skip_input_delays.add(pc+4);emitted_inputs.add(pc+4);continue
        if ROSTER64 and pc in input_banks.sites:
            asm+=input_banks.access(pc,save,restore,argument);emitted_inputs.add(pc);continue
        if ROSTER64 and pc in skip_kind_delays:continue
        if ROSTER64 and pc+4 in object_kinds.delays:
            if op==3:
                target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
                assert word(pc+4)>>16&31==0
                asm+=object_kinds.access(pc+4,save,restore,argument)
                asm += ['jal '+functions[target]['name'],'nop']
                calls.append(hex(target))
            else:asm+=object_kinds.delayed_branch(pc,branch,lo,hi,save,restore,argument)
            skip_kind_delays.add(pc+4);continue
        if ROSTER64 and pc in object_kinds.sites:
            asm+=object_kinds.access(pc,save,restore,argument);continue
        if ROSTER64 and pc in skip_word_delays:continue
        if ROSTER64 and pc+4 in word_banks.delays:
            asm+=word_banks.delayed_branch(pc,branch,lo,hi,save,restore,argument)
            skip_word_delays.add(pc+4);emitted.add(pc+4);continue
        if ROSTER64 and pc in sites:
            asm+=word_banks.access(pc,save,restore,argument);emitted.add(pc);continue
        if pc in sites:
            bank,expected_op=sites[pc];assert op==expected_op and rs!=29 and rt not in (1,24,29)
            prior=word(pc-4);assert prior>>26 not in (1,2,3,4,5,6,7,20,21,22,23)
            assert not(prior>>26==0 and prior&63 in (8,9))
            emitted.add(pc);imm=(w&65535)-(65536 if w&32768 else 0)
            asm+=save()
            # Capture effective address and value before changing argument GPRs.
            asm += [f'lw $a0,{stored(rs)}($sp)',f'addiu $a0,$a0,{imm}']
            if op==43:
                asm += [f'lw $a1,{stored(rt)}($sp)',f'addiu $a2,$zero,{bank}',
                    'jal vector_store_effective','nop']+restore()
            else:
                asm += [f'addiu $a1,$zero,{bank}','jal vector_read_effective','nop','sw $v0,12($sp)']+restore(rt)
        elif op in (2,3):
            target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
            if ACTOR_POOL and op==2 and not lo<=target<hi:
                assert target in functions,(hex(pc),hex(target),'Unknown external tail')
                delay=actors.relocations.get(pc+4,f'.word 0x{word(pc+4):08X}') if pc+4<hi else 'nop'
                asm += ['jal '+functions[target]['name'],delay,'jr $ra','nop']
                calls.append(hex(target));continue
            label=f'.L{target:08X}' if lo<=target<hi else functions[target]['name']
            if ACTOR_POOL:label=actors.builtin_aliases.get(label,label)
            asm.append(('j ' if op==2 else 'jal ')+label);calls.append(hex(target))
        elif op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            asm.append(branch(pc,w,lo,hi))
        else:
            assert not(op==0 and w&63==8 and rs!=31) or ACTOR_POOL and pc in actors.retail_indirect_tail,'Indirect retail jump needs table relocation'
            asm.append(f'.word 0x{w:08X}')
    if ACTOR_POOL:asm+=actors.tail_stubs(lo)
    asm.append(f'.size {name},.-{name}')
assert emitted==set(sites)
if ACTOR_POOL:assert actor_emitted==set(actors.relocations)
# Capture base/index before the original interpreter changes a3/t4. Preserve
# all other registers, including HI/LO and caller arguments. Tail-dispatch uses
# the same continuation as the retail external unconditional branch.
for pc,write in ((0x150ADED0,False),(0x150ADEE4,True)):
    name=functions[pc]['name'];asm+=start(name)+save()
    asm += [f'lw $a0,{stored(7)}($sp)',f'lw $a1,{stored(12)}($sp)']
    if write:
        asm += [f'lw $a2,{stored(10)}($sp)']
        if ROSTER64:asm += ['addu $a3,$s0,$zero']
        asm += ['jal vector_vm_store','nop']+restore()
    else:
        if ROSTER64:
            asm += ['addiu $sp,$sp,-16','sw $gp,0($sp)','jal vector_vm_read','nop','lw $gp,0($sp)','addiu $sp,$sp,16','sw $v0,12($sp)']+restore(10)
        else:
            asm += ['jal vector_vm_read','nop','sw $v0,12($sp)']+restore(10)
    # The mod loader resolves imported JALs but rejects imported tail Jumps.
    # The original interpreter continuation restores its own VM frame and RA
    # on exit; do not create another guest stack frame around this call.
    asm += ['sll $t4,$t4,2','addu $a3,$a3,$t4','jal func_150ADBC4',
        'nop' if write else 'sw $t2,0($a2)','jr $ra','nop',f'.size {name},.-{name}']
if ROSTER64:
    import native_script_relations_support as script_relations
    asm+=script_relations.assembly(functions,start,save,restore,stored)
if ACTOR_POOL:asm+=actors.builtin_assembly()
asm=experimental128.assembly(asm,actors)
(MOD/'src/vectors.s').write_text('\n'.join(asm)+'\n')
c_source=r'''
#include "recomputils.h"
#define RESOURCE (*(volatile u32*)0x800D23B0)
#define COUNT (*(volatile u8*)0x8008FD8C)
typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 vm_stores,vm_reads,direct_stores,direct_reads,comparison_frames,mismatch_frames;
    u32 flags[64],targets[64];
} VectorState;
volatile VectorState conker_native_vectors={0x56454336,1,64};
static int valid_resource(u32 resource) {
    u32 n=COUNT;
    return resource>=0x80000000U && resource<=0x807FD800U && n>=2 && n<=64 &&
        (*(volatile u32*)resource&0xF000U)==0x2000U && *(volatile u32*)(resource+0x10)==n;
}
static void initialize(u32 resource) {
    u32 i,n=COUNT;
    volatile VectorState* v=&conker_native_vectors;
    v->resource=resource;v->participants=n;v->initializations++;
    for(i=0;i<64;i++){v->flags[i]=0;v->targets[i]=0xFFFFFFFFU;}
    // The pilot still has legacy16-slot arrays. Never copy beyond those slots.
    for(i=0;i<n && i<16;i++){
        v->flags[i]=*(volatile u32*)(resource+0x5C+i*4);
        v->targets[i]=*(volatile u32*)(resource+0x11C+i*4);
    }
}
static volatile u32* bank(u32 resource,u32 offset) {
    if(!valid_resource(resource))return (void*)0;
    if(conker_native_vectors.resource!=resource)initialize(resource);
    return offset==0x5C ? conker_native_vectors.flags : conker_native_vectors.targets;
}
void vector_store_effective(u32 address,u32 value,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=bank(resource,offset);
    if(array && delta<256 && !(delta&3)){
        array[delta/4]=value;conker_native_vectors.direct_stores++;
        if(delta<64)*(volatile u32*)address=value;
    } else *(volatile u32*)address=value;
}
u32 vector_read_effective(u32 address,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=bank(resource,offset);
    if(array && delta<256 && !(delta&3)){
        conker_native_vectors.direct_reads++;return array[delta/4];
    }
    return *(volatile u32*)address;
}
void vector_vm_store(u32 base,u32 index,u32 value) {
    u32 resource=RESOURCE,offset=base-resource;
    volatile u32* array=(offset==0x5C || offset==0x11C) ? bank(resource,offset) : (void*)0;
    if(array && index<64){
        array[index]=value;conker_native_vectors.vm_stores++;
        if(index<16)*(volatile u32*)(base+index*4)=value;
    } else *(volatile u32*)(base+index*4)=value;
}
u32 vector_vm_read(u32 base,u32 index) {
    u32 resource=RESOURCE,offset=base-resource;
    volatile u32* array=(offset==0x5C || offset==0x11C) ? bank(resource,offset) : (void*)0;
    if(array && index<64){conker_native_vectors.vm_reads++;return array[index];}
    return *(volatile u32*)(base+index*4);
}
RECOMP_HOOK_RETURN("func_1508BC20") void reset_native_vectors(void) {
    u32 resource=RESOURCE;
    if(valid_resource(resource))initialize(resource);
}
RECOMP_HOOK_RETURN("func_1501BBB8") void compare_native_vectors(void) {
    u32 resource=RESOURCE,i,bad=0,n=COUNT;
    if(!valid_resource(resource) || conker_native_vectors.resource!=resource)return;
    for(i=0;i<n && i<16;i++)if(
        conker_native_vectors.flags[i]!=*(volatile u32*)(resource+0x5C+i*4) ||
        conker_native_vectors.targets[i]!=*(volatile u32*)(resource+0x11C+i*4))bad=1;
    conker_native_vectors.comparison_frames++;
    if(bad)conker_native_vectors.mismatch_frames++;
}
'''
if RANKING:
    # Keep the 64x64 matrix separate from immutable resource data, retaining a
    # 16x16 mirror for aliases that have not yet been widened.
    c_source=c_source.replace('typedef struct {\n    u32 magic,version,capacity,resource,participants,initializations;',
        'void compare_native_ranking(void);\n'+'typedef struct {\n    u32 magic,version,capacity,resource,participants,initializations;',1)
    c_source=c_source.replace('void compare_native_vectors(void) {','void compare_native_vectors(void) {\n    compare_native_ranking();',1)
    c_source += r'''
typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 mirrors,comparison_frames,mismatch_frames,reserved;
    u8 cells[64*64];
} RankingState;
volatile RankingState conker_native_rankings={0x524E3634,1,64};
void begin_native_ranking(void) {
    u32 i;
    conker_native_rankings.resource=RESOURCE;
    conker_native_rankings.participants=COUNT;
    conker_native_rankings.initializations++;
    for(i=0;i<64*64;i++)conker_native_rankings.cells[i]=0;
}
void mirror_native_ranking(void) {
    u32 r,c,resource=RESOURCE,n=COUNT;
    // This runs while the original initializer is still constructing the
    // script resource. Its final type/count guard is not valid at that point.
    // The original initializer itself used this resource and its matrix;
    // retain range/count bounds without requiring the later script state.
    if(resource<0x80000000U || resource>0x807FE900U || n<1 || n>64)return;
    conker_native_rankings.reserved=*(volatile u32*)resource;
    for(r=0;r<n && r<16;r++)for(c=0;c<n && c<16;c++)
        *(volatile u8*)(resource+0x15B4+r*16+c)=conker_native_rankings.cells[r*64+c];
    conker_native_rankings.mirrors++;
}
void compare_native_ranking(void) {
    u32 r,c,resource=RESOURCE,n=COUNT,bad=0;
    if(!valid_resource(resource) || conker_native_rankings.resource!=resource)return;
    for(r=0;r<n && r<16;r++)for(c=0;c<n && c<16;c++)
        bad |= *(volatile u8*)(resource+0x15B4+r*16+c)!=conker_native_rankings.cells[r*64+c];
    conker_native_rankings.comparison_frames++;
    if(bad)conker_native_rankings.mismatch_frames++;
}
'''
if FLOATS:
    c_source=c_source.replace('void compare_native_ranking(void);',
        'void compare_native_ranking(void);\nvoid compare_native_float_banks(void);\nvoid reset_native_float_banks(void);\nstatic volatile u32* native_float_bank(u32 resource,u32 offset);',1)
    c_source=c_source.replace('void reset_native_vectors(void) {',
        'void reset_native_vectors(void) {\n    reset_native_float_banks();',1)
    c_source=c_source.replace('compare_native_ranking();','compare_native_ranking();\n    compare_native_float_banks();',1)
    c_source=c_source.replace('(offset==0x5C || offset==0x11C) ? bank(resource,offset) : (void*)0;',
        '(offset==0x5C || offset==0x11C) ? bank(resource,offset) : native_float_bank(resource,offset);')
    c_source += r'''
typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 direct_stores,direct_reads,comparison_frames,mismatch_frames;
    u32 banks[4][64];
} FloatState;
volatile FloatState conker_native_float_banks={0x464C4F34,1,64};
static volatile u32* native_float_bank(u32 resource,u32 offset) {
    u32 ordinal=(offset-0x17A8U)/64U;
    if(offset<0x17A8U || offset>0x1868U || (offset&63)!=0x28 || ordinal>=4 ||
       conker_native_float_banks.resource!=resource || !conker_native_float_banks.initializations)return (void*)0;
    return conker_native_float_banks.banks[ordinal];
}
void native_float_store(u32 address,u32 value,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=native_float_bank(resource,offset);
    if(array && delta<256 && !(delta&3)) {
        array[delta/4]=value;conker_native_float_banks.direct_stores++;
        if(delta<64)*(volatile u32*)address=value;
    } else *(volatile u32*)address=value;
}
u32 native_float_read(u32 address,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=native_float_bank(resource,offset);
    if(array && delta<256 && !(delta&3)) {
        conker_native_float_banks.direct_reads++;return array[delta/4];
    }
    return *(volatile u32*)address;
}
// Called after the known ranking/resource preparation routine. The earlier
// outer-initializer hook did not seed the banks in RAPTOR. The inner float
// initializer is a jump-table function, so do not hook its original body.
void reset_native_float_banks(void) {
    u32 resource=RESOURCE,n=COUNT,i,b;
    if(resource<0x80000000U || resource>0x807FE600U || n<1 || n>64)return;
    conker_native_float_banks.resource=resource;conker_native_float_banks.participants=n;
    conker_native_float_banks.initializations++;
    for(b=0;b<4;b++) {
        u32 value=*(volatile u32*)(resource+0x17A8+b*64);
        for(i=0;i<64;i++)conker_native_float_banks.banks[b][i]=
            i<16 ? *(volatile u32*)(resource+0x17A8+b*64+i*4) : value;
    }
}
void compare_native_float_banks(void) {
    u32 resource=RESOURCE,n=COUNT,i,b,bad=0;
    if(!valid_resource(resource) || conker_native_float_banks.resource!=resource)return;
    for(b=0;b<4;b++)for(i=0;i<n && i<16;i++)
        bad |= conker_native_float_banks.banks[b][i]!=*(volatile u32*)(resource+0x17A8+b*64+i*4);
    conker_native_float_banks.comparison_frames++;
    if(bad)conker_native_float_banks.mismatch_frames++;
}
'''
if CANDIDATES:
    c_source=c_source.replace('void compare_native_float_banks(void);',
        'void compare_native_float_banks(void);\nvoid compare_native_candidates(void);',1)
    c_source=c_source.replace('compare_native_float_banks();','compare_native_float_banks();\n    compare_native_candidates();',1)
    c_source += r'''
typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 mirrors,comparison_frames,mismatch_frames,float_finalizations;
    u32 ids[64][64],weights[64][64];
} CandidateState;
volatile CandidateState conker_native_candidates={0x43414E36,1,64};
typedef struct {u32 magic,version,capacity,count,records[32][9];} CandidateLog;
volatile CandidateLog conker_native_candidate_log={0x434C4736,1,32};
typedef struct {u32 magic,version,resource,participants,preparations,legacy_first_id,new_first_id,frame;} CandidateReady;
volatile CandidateReady conker_native_candidate_ready={0x43524436,1};
void prepare_native_candidates(void) {
    u32 resource=RESOURCE,r,c;
    // The first retail AI consumer runs before the resource type/count
    // header is published. Its lists already exist at this point. Require
    // the constructor's recorded allocation, not the later frame header.
    if(resource<0x80000000U || resource>0x807FE600U || COUNT<2 || COUNT>64 ||
       !conker_native_candidates.initializations ||
       conker_native_candidate_ready.resource==resource ||
       conker_native_candidates.resource!=resource)return;
    conker_native_candidate_ready.legacy_first_id=*(volatile u32*)(resource+0x5DC);
    conker_native_candidate_ready.new_first_id=conker_native_candidates.ids[0][0];
    // The constructor sees preliminary asset data. Copy its finalized low16
    // once on first AI use, before any converted list consumer runs.
    // Do not repeat this copy during comparisons or later AI updates.
    for(r=0;r<16;r++)for(c=0;c<16;c++) {
        conker_native_candidates.ids[r][c]=*(volatile u32*)(resource+0x5DC+(r*16+c)*4);
        conker_native_candidates.weights[r][c]=*(volatile u32*)(resource+0x9DC+(r*16+c)*4);
    }
    conker_native_candidate_ready.resource=resource;
    conker_native_candidate_ready.participants=COUNT;
    conker_native_candidate_ready.preparations++;
    conker_native_candidate_ready.frame=*(volatile u32*)0x800BE9AC;
}
void finalize_native_ai_banks(void) {
    u32 resource=RESOURCE,n=COUNT,r,c,b;
    if(resource<0x80000000U || resource>0x807FE600U || n<1 || n>64)return;
    // This point is after every original float initialization write. Seed
    // extra slots from the final mode-specific defaults, not stale asset data.
    if(conker_native_float_banks.resource==resource) {
        for(b=0;b<4;b++)for(c=16;c<64;c++)
            conker_native_float_banks.banks[b][c]=conker_native_float_banks.banks[b][0];
        conker_native_candidates.float_finalizations++;
    }
    conker_native_candidates.resource=resource;conker_native_candidates.participants=n;
    conker_native_candidate_ready.resource=0;
    conker_native_candidates.initializations++;
    for(r=0;r<64;r++)for(c=0;c<64;c++) {
        conker_native_candidates.ids[r][c]=r<16 && c<16 ?
            *(volatile u32*)(resource+0x5DC+(r*16+c)*4) : 0xFFFFFFFFU;
        conker_native_candidates.weights[r][c]=r<16 && c<16 ?
            *(volatile u32*)(resource+0x9DC+(r*16+c)*4) : 0;
    }
}
void mirror_native_candidate_row(void) {
    u32 resource=RESOURCE,r,c;
    if(resource<0x80000000U || resource>0x807FE600U ||
       conker_native_candidates.resource!=resource || !conker_native_candidates.initializations)return;
    r=*(volatile u8*)(resource+0x1704);
    if(r>=16)return;
    for(c=0;c<16;c++) {
        *(volatile u32*)(resource+0x5DC+(r*16+c)*4)=conker_native_candidates.ids[r][c];
        *(volatile u32*)(resource+0x9DC+(r*16+c)*4)=conker_native_candidates.weights[r][c];
    }
    conker_native_candidates.mirrors++;
}
void compare_native_candidates(void) {
    u32 resource=RESOURCE,r,c,n=COUNT,bad=0,b;
    if(!valid_resource(resource) || conker_native_candidates.resource!=resource)return;
    for(r=0;r<n && r<16;r++)for(c=0;c<16;c++) {
        for(b=0;b<2;b++) {
            u32 value=b ? conker_native_candidates.weights[r][c] : conker_native_candidates.ids[r][c];
            u32 old=*(volatile u32*)(resource+(b ? 0x9DC : 0x5DC)+(r*16+c)*4);
            if(value!=old) {
                if(!bad && conker_native_candidate_log.count<32) {
                    volatile u32* rec=conker_native_candidate_log.records[conker_native_candidate_log.count++];
                    rec[0]=*(volatile u32*)0x800BE9AC;rec[1]=resource;
                    rec[2]=n;rec[3]=conker_native_candidates.participants;
                    rec[4]=b;rec[5]=r*64+c;rec[6]=value;rec[7]=old;
                    rec[8]=conker_native_candidates.mirrors;
                }
                bad=1;
            }
        }
    }
    conker_native_candidates.comparison_frames++;
    if(bad)conker_native_candidates.mismatch_frames++;
}
'''
if RELATIONS:
    c_source=c_source.replace('void compare_native_candidates(void);',
        'void compare_native_candidates(void);\nvoid compare_native_relations(void);',1)
    c_source=c_source.replace('    compare_native_candidates();',
        '    compare_native_candidates();\n    compare_native_relations();',1)
    c_source += r'''
typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 writes,queries,comparison_frames,mismatch_frames,copies,reserved;
    u32 rows[64][4];
} RelationState;
volatile RelationState conker_native_relations={0x52454C36,1,64};
void reset_native_relations(void) {
    u32 resource=RESOURCE,n=COUNT,r,c,packed;
    if(resource<0x80000000U || resource>0x807FE600U || n<1 || n>64)return;
    conker_native_relations.resource=resource;conker_native_relations.participants=n;
    conker_native_relations.initializations++;
    for(r=0;r<64;r++) {
        packed=r<16 ? *(volatile u32*)(resource+0x16C0+r*4) : 0;
        for(c=0;c<4;c++)conker_native_relations.rows[r][c]=
            c==0 ? packed&0xFFFF : c==2 ? packed>>16 : 0;
    }
}
static int relation_ready(u32 row,u32 col) {
    return row<64 && col<64 && conker_native_relations.initializations &&
           conker_native_relations.resource==RESOURCE &&
           RESOURCE>=0x80000000U && RESOURCE<=0x807FE600U;
}
static void mirror_native_relation(u32 row) {
    if(row<16) *(volatile u32*)(RESOURCE+0x16C0+row*4)=
        (conker_native_relations.rows[row][0]&0xFFFF)|
        ((conker_native_relations.rows[row][2]&0xFFFF)<<16);
}
void native_relation_write(u32 row,u32 col,u32 channels,u32 set) {
    u32 bit,index,b;
    if(!relation_ready(row,col))return;
    bit=1U<<(col&31);index=col>>5;
    for(b=0;b<2;b++)if(channels&(1U<<b)) {
        if(set)conker_native_relations.rows[row][b*2+index]|=bit;
        else conker_native_relations.rows[row][b*2+index]&=~bit;
    }
    mirror_native_relation(row);conker_native_relations.writes++;
}
u32 native_relation_query(u32 row,u32 col,u32 channels) {
    u32 bit,index,b,flags=0;
    if(!relation_ready(row,col))return 0;
    bit=1U<<(col&31);index=col>>5;
    for(b=0;b<2;b++)if((channels&(1U<<b)) &&
        (conker_native_relations.rows[row][b*2+index]&bit)) flags|=1U<<b;
    conker_native_relations.queries++;
    // Retail callers branch on zero/nonzero. Preserve the exact packed
    // scalar for low16; high columns use explicit channel flags.
    return col<16 ? ((flags&1)<<col)|((flags&2)<<(15+col)) : flags;
}
void native_relation_copy(u32 from,u32 to) {
    u32 c;
    if(!relation_ready(from,to))return;
    for(c=0;c<4;c++)conker_native_relations.rows[to][c]=conker_native_relations.rows[from][c];
    mirror_native_relation(to);conker_native_relations.copies++;
}
void compare_native_relations(void) {
    u32 resource=RESOURCE,n=COUNT,r,packed,bad=0;
    if(!valid_resource(resource) || conker_native_relations.resource!=resource)return;
    for(r=0;r<n && r<16;r++) {
        packed=(conker_native_relations.rows[r][0]&0xFFFF)|
               ((conker_native_relations.rows[r][2]&0xFFFF)<<16);
        if(packed!=*(volatile u32*)(resource+0x16C0+r*4))bad=1;
    }
    conker_native_relations.comparison_frames++;
    if(bad)conker_native_relations.mismatch_frames++;
}
'''
if HOST_HOOKS:c_source+='\n'+imports_and_state()
if ACTOR_POOL:c_source+='\n'+(capacity.actor_state(actors.c_state()) if ACTOR_CAPACITY else actors.c_state())
if SCRATCH_RESERVE:
    c_source+='\nvolatile u32 conker_native_scratch_reserve[4]={0x53435231,1,77,25};\nRECOMP_HOOK_RETURN("func_1501BBB8") void retain_scratch_marker(void){conker_native_scratch_reserve[1]=1;}\n'
if EFFECTS_RESERVE:c_source+='\n'+(capacity.effect_state(effects.c_state()) if ACTOR_CAPACITY else effects.c_state())
if RENDER_MASK:c_source+='\n'+render_mask.c_state()
if CONTACT_MASK:c_source+='\n'+contact_mask.c_state()
if STATUS_MASK:
    c_source+='\n'+status_mask.c_state()
    c_source=c_source.replace('typedef struct {u32 magic,version,capacity,frames,boots', 'u32 native_status_word(u32 bank,u32 index);\ntypedef struct {u32 magic,version,capacity,frames,boots')
    c_source=c_source.replace('if(filtered && index<32)word&=~(u32)*(volatile u16*)0x800D18A0;', 'if(filtered && index<64)word&=~native_status_word(0,index);')
    c_source=c_source.replace('if(filtered)word&=~(u32)*(volatile u16*)0x800D18A0;', 'if(filtered)word&=~native_status_word(0,0);')
    c_source=c_source.replace('return word|m->words[1]|m->words[2];', 'return word|(m->words[1] & (filtered?~native_status_word(0,32):0xFFFFFFFFU))|m->words[2];')
if ACTIVE_MASK:c_source+='\n'+active_mask.c_state(relocated_events=EVENTS_RESERVE)
if BYTE_TABLES:c_source+='\n'+byte_tables.c_state(reserve_actor_results=CACHE_RESERVE)
if ROSTER64:c_source+='\n'+roster64.c_state()
if CONTACT_SCAN:c_source+='\n'+contact_scan.c_state()
if EVENT_INIT:c_source+='\n'+event_init.c_state()
if CACHE_RESERVE:c_source+='\n'+(bounds.c_state(cache.c_state()) if CACHE_BOUNDS else cache.c_state())
if EVENTS_RESERVE:c_source+='\n'+events.c_state()
if RAY_PRODUCER:c_source+='\n'+ray_producer.c_state()
if RAY_PIPELINE:c_source+='\n'+ray_pipeline.c_state()
if ROSTER64:
    assert emitted_inputs==set(input_banks.sites)
    c_source=input_banks.integrate_c(word_banks.integrate_c(c_source))
    import native_script_roles_support as script_roles
    c_source=script_roles.integrate_c(c_source)
    import native_script_timers_support as script_timers
    c_source=script_timers.integrate_c(c_source)
    import native_script_participant_support as script_participants
    c_source=script_participants.integrate_c(c_source)
    c_source=object_kinds.integrate_c(c_source)
    import native_script_links_support as script_links
    c_source=script_links.integrate_c(c_source)
    import native_spawn_points_support as spawn_points
    c_source=spawn_points.integrate_c(c_source)
    c_source+=script_relations.c_state()
    import native_matrix_pool_support as matrix_pool
    c_source+='\n'+matrix_pool.c_state()
if ROSTER64:
    import native_weapon_navigation_support as weapon_navigation
    c_source=weapon_navigation.integrate_c(c_source)
c_source=experimental128.source(c_source)
(MOD/'src/vectors.c').write_text(c_source)
(MOD/'mod.toml').write_text('''[manifest]
id = "conker_participant_vectors"
version = "0.0.1"
display_name = "64-slot AI Vectors (16-actor pilot)"
description = "Expands flag and target storage, including script array accesses. Keeps16 real actors and legacy low16 mirrors. Experimental."
short_description = "AI vector storage pilot; not64 participants yet."
authors = ["AdictCoffee"]
game_id = "conker"
minimum_recomp_version = "0.1.5"
dependencies = []
optional_dependencies = []
native_libraries = []
[inputs]
elf_path = "build/mod.elf"
mod_filename = "conker_participant_vectors"
func_reference_syms_file = "../syms/conker.us.syms.toml"
data_reference_syms_files = ["../syms/conker.us.datasyms.toml"]
additional_files = []
''')
if RANKING:
    manifest=(MOD/'mod.toml').read_text().replace('version = "0.0.1"','version = "0.0.2"').replace(
        '64-slot AI Vectors (16-actor pilot)','64-slot AI Vectors and Ranking Matrix (16-actor pilot)').replace(
        'Expands flag and target storage, including script array accesses.',
        'Expands flag and target storage, script array accesses and the64x64 ranking matrix.').replace(
        'AI vector storage pilot; not64 participants yet.','AI vectors and ranking storage pilot; not64 participants yet.')
    (MOD/'mod.toml').write_text(manifest)
if FLOATS:
    manifest=(MOD/'mod.toml').read_text().replace('version = "0.0.2"','version = "0.0.3"').replace(
        '64-slot AI Vectors and Ranking Matrix (16-actor pilot)','64-slot AI Banks (16-actor pilot)').replace(
        'and the64x64 ranking matrix.','the64x64 ranking matrix and four64-slot float banks.').replace(
        'AI vectors and ranking storage pilot; not64 participants yet.','AI storage pilot; not64 participants yet.')
    (MOD/'mod.toml').write_text(manifest)
if FLOAT_INIT:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.3"','version = "0.0.4"'))
if CANDIDATES:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.4"','version = "0.0.8"').replace(
        'and four64-slot float banks.','four64-slot float banks and64x64 candidate lists.'))
if RELATIONS:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.8"','version = "0.0.9"'))
if HOST_HOOKS:
    exports_text=', '.join('"'+name+'"' for name in bridge['exports'])
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.9"','version = "0.0.10"').replace(
        'native_libraries = []','native_libraries = [{name = "conker_host_hooks", funcs = ['+exports_text+']}]'))
if ACTOR_POOL:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.10"','version = "0.0.11"').replace(
        '64-slot AI Banks (16-actor pilot)','Relocated Actors and64-slot AI (16-actor pilot)'))
if SCRATCH_RESERVE:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.11"','version = "0.0.12"'))
if EFFECTS_RESERVE:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.12"','version = "0.0.13"'))
if RENDER_MASK:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.13"','version = "0.0.14"'))
if CONTACT_MASK:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.14"','version = "0.0.15"'))
if STATUS_MASK:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.15"','version = "0.0.16"'))
if ACTIVE_MASK:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.16"','version = "0.0.17"'))
if BYTE_TABLES:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.17"','version = "0.0.18"'))
if CACHE_RESERVE:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.18"','version = "0.0.20"'))
if EVENTS_RESERVE:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.20"','version = "0.0.21"'))

if RAY_SCRATCH:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.21"','version = "0.0.22"'))

if RAY_PRODUCER:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.22"','version = "0.0.23"'))

if RAY_PIPELINE:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.23"','version = "0.0.24"'))

if ACTOR_CAPACITY:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.24"','version = "0.0.25"'))

if CACHE_BOUNDS:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.25"','version = "0.0.26"'))
if EVENT_INIT:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.26"','version = "0.0.27"'))
if CONTACT_SCAN:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.27"','version = "0.0.28"'))
if ROSTER64:
    (MOD/'mod.toml').write_text((MOD/'mod.toml').read_text().replace('version = "0.0.28"','version = "0.0.55"').replace(
        'Relocated Actors and64-slot AI (16-actor pilot)','Experimental RAPTOR 64 participants').replace(
        'Keeps16 real actors and legacy low16 mirrors. Experimental.','Enables RAPTOR roster64 with a 51/13 balance. Experimental gameplay, with remaining script aggregate limitations.').replace(
        'AI storage pilot; not64 participants yet.','Experimental RAPTOR64; gameplay validation pending.'))

manifest_text=(MOD/'mod.toml').read_text().replace('version = \"0.0.55\"','version = \"0.1.9\"').replace('Experimental RAPTOR 64 participants','Experimental RAPTOR 224 participants').replace('51/13','179/45').replace('RAPTOR roster64','RAPTOR roster224').replace('RAPTOR64;','RAPTOR224;')
(MOD/'mod.toml').write_text(manifest_text)
env=dict(os.environ);env.update({'ZIG_LIB_DIR':str(TOOLS/'zig-x86_64-windows-0.15.2/lib'),
 'ZIG_GLOBAL_CACHE_DIR':str(TOOLS/'zig-cache'),
 'PSModulePath':r'C:\Windows\System32\WindowsPowerShell\v1.0\Modules;C:\Program Files\WindowsPowerShell\Modules'})
def run(args,cwd=SOURCE):subprocess.run([str(a) for a in args],cwd=cwd,env=env,check=True)
flags=['-target','mips-linux-musl','-mcpu=mips2','-mabi=32','-O2','-G0','-mno-abicalls',
 '-mno-odd-spreg','-mno-check-zero-division','-fomit-frame-pointer','-fno-builtin',
 '-funsigned-char','-ffunction-sections','-nostdinc','-D_LANGUAGE_C','-DMIPS',
 '-I','mods/include','-I','conker/conker/include/2.0L','-I','conker/conker/include/2.0L/PR']
objects=[]
for name in ('vectors.s','vectors.c'):
    out=MOD/'build'/(name.split('.')[0]+('.asm.o' if name.endswith('.s') else '.c.o'));objects.append(out)
    run([TOOLS/'zig-x86_64-windows-0.15.2/zig.exe','cc',*flags,'-c',MOD/'src'/name,'-o',out])
exports=[functions[p]['name'] for p in (*starts,0x150ADED0,0x150ADEE4,*((0x150ADE94,0x150ADF68) if ROSTER64 else ()))]
run([LLVM/'ld.lld.exe',*objects,'-nostdlib','-T','mods/mod.ld','-Map',MOD/'build/mod.map',
 '--unresolved-symbols=ignore-all','--emit-relocs','-e','0','--gc-sections',
 *['--undefined='+name for name in exports],'--no-nmagic','-o',MOD/'build/mod.elf'])
run([TOOLS/'RecompModTool.exe','mod.toml','build'],MOD)
out=MOD/'build/conker_participant_vectors.nrm';make_opt_in(out)
report={'mod':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'compiler_cpu':'mips2',
 'replacements':exports,'direct_memory_sites':[hex(p) for p in sites],
 'interpreter_store_pc':'0x150ADEF0','interpreter_load_pc':'0x150ADED8',
 'capacity':64,'participants':16,'ranking_capacity':64 if RANKING else None,'runtime_verified':False,
 'limitations':['Only flag/target banks expanded','Legacy low16 mirrors retained','Actor capacity and other tables unchanged']}
if RANKING:report['limitations'][0]='Flags, targets and64x64 ranking matrix expanded; other banks unchanged'
if FLOATS:
    report['float_memory_sites']=[hex(pc) for pc in sorted(float_sites)]
    report['float_initializer_legacy_sites']=skipped_float_initializer
    report['limitations'][0]='Flags, targets, ranking matrix and four float banks expanded'
    report['limitations'].append('Other participant arrays and early bank initialization must be audited before raising the count')
    if not FLOAT_INIT:report['limitations'].append('Float initializer remains16-slot retail code; must replace it before raising participant count')
    report['float_initializer_converted']=FLOAT_INIT
if CANDIDATES:
    report.update({'candidate_rows':64,'candidate_columns':64,'candidate_retail_sites':[hex(pc) for pc in candidate_words],
                   'float_extra_slots_seeded_after_final_constructor_writes':True})
    report['limitations'][0]='Flags, targets, ranking, float banks and candidate lists expanded'
    report['limitations'][-1]='Other participant arrays, actors, masks and relationships still require conversion before raising the count'
if RELATIONS:
    report.update(relationship_rows=64,relationship_bits_per_channel=64,
        relationship_retail_sites=[hex(pc) for pc in relation_sites],
        relationship_added_replacements=[functions[p]['name'] for p in starts if p not in (0x1508A6FC,0x1508B3F8,0x1508B9BC,0x1508D850,0x1508DC24,0x1508BC20,0x1508BF14,0x1508A1BC,0x1508CAD8,0x15089BC0)])
    report['limitations'].append('Script-facing packed relationship aggregate and unused high-row retail loads remain')
if HOST_HOOKS:report.update(host_bridge=bridge,host_hook_pcs=[hex(pc) for pc in host_hooks])
if ACTOR_POOL:
    report.update(actor_capacity=25,actor_records_reserved=78,actor_storage_bytes=63336,
        actor_relocation_sites=len(actor_emitted),actor_table_dispatches=len(actors.tables),
        actor_external_branch_sites=len(actors.external),actor_original_indirect_tails_preserved=2,
        prepared_code_rewrites=actors.rewrite_count,actor_runtime_verified=False)
    report['local_u64_helpers']=actors.builtin_aliases
    report['limitations'][2]='Actors relocated at retail25-slot capacity; expansion to77 not enabled yet'
if SCRATCH_RESERVE:report.update(scratch_buffer_capacity=77,scratch_iteration_limit=25,scratch_words={hex(pc):hex(w) for pc,w in scratch_words.items()},scratch_runtime_verified=False)
if EFFECTS_RESERVE:report.update(effect_records_reserved=77,effect_iteration_limit=25,effect_relocation_sites=46,effect_runtime_verified=False)
if RENDER_MASK:report.update(render_dependency_bits=77,render_mask_sites=[hex(pc) for pc in render_mask.sites],render_mask_runtime_verified=False)
if CONTACT_MASK:report.update(contact_bits=77,contact_sites=[hex(pc) for pc in contact_mask.sites],contact_added_replacements=[functions[p]['name'] for p in sorted(contact_mask.new_owners)],contact_reset_pc=hex(contact_mask.reset_pc),contact_boot_hook=None,contact_status_filter='Legacy low16 only; status64 still pending',contact_runtime_verified=False)
if STATUS_MASK:report.update(status_bits=64,status_sites=[hex(pc) for pc in status_mask.sites],status_added_replacements=[functions[p]['name'] for p in sorted(status_mask.new_owners)],contact_status_filter='Native eliminated64',status_aggregate_api_pending='0x1509fe8c',status_runtime_verified=False)
if ACTIVE_MASK:report.update(active_bits=64,active_sites=[hex(pc) for pc in active_mask.sites],active_added_replacements=[functions[p]['name'] for p in sorted(active_mask.new_owners)],active_runtime_verified=False,event_iteration_limit=16,event_arrays_relocated=False)
if BYTE_TABLES:report.update(byte_tables_capacity=64,byte_tables_added_replacements=[functions[p]['name'] for p in sorted(byte_tables.new_owners)],byte_table_literal_sites=len(byte_tables.relocations),byte_table_runtime_verified=False,numeric_menu_integrated=True,numeric_companion_required='config-only; no duplicate151E1744 replacement')
if CACHE_RESERVE:report.update(cache_rows=64,cache_stride=24,cache_bounds=16,cache_added_replacements=[functions[p]['name'] for p in sorted(cache.new_owners)],cache_runtime_verified=False,result_records_reserved=77,result_clear_records=77,result_victim_writer='0x151e60f0/0x151e60fc')
if EVENTS_RESERVE:report.update(event_arrays_relocated=True,event_records_reserved=64,event_block_bytes=1868,event_mask_offset=1864,event_added_replacements=[functions[p]['name'] for p in sorted(events.new_owners)],event_literal_sites=len(events.relocations),event_runtime_verified=False)
if RAY_SCRATCH:report.update(ray_scratch_words={hex(p):hex(w) for p,w in ray_scratch.changes.items()},raycast_parent_capacity=77,raycast_frame_bytes=360,raycast_iteration_limit=25,raycast_filter_bits=32,raycast_runtime_verified=False)
if RAY_PRODUCER:report.update(ray_producer_words={hex(p):hex(w) for p,w in ray_producer.changes.items()},ray_producer_capacity=77,ray_producer_frame_bytes=168,ray_producer_iteration_limit=25,ray_public_filter_bits=32,ray_producer_runtime_verified=False)
if RAY_PIPELINE:report.update(ray_pipeline_words={hex(p):hex(w) for p,w in ray_pipeline.changes.items()},ray_pipeline_sites=[hex(p) for p in sorted(ray_pipeline.sites)],raycast_filter_bits=77,ray_public_filter_bits=77,ray_pipeline_descriptor_bytes=16,ray_pipeline_added_replacements=[functions[p]['name'] for p in sorted(ray_pipeline.owners)],ray_pipeline_runtime_verified=False)
if ACTOR_CAPACITY:report.update(actor_capacity=77,actor_sentinel=77,actor_terminal=78,capacity_words={hex(p):hex(w) for p,w in capacity.changes.items()},scratch_iteration_limit=77,effect_iteration_limit=77,raycast_iteration_limit=77,ray_producer_iteration_limit=77,capacity_runtime_verified=False,capacity_limitation='Reviewed core loops and44sentinel references; remaining numeric25 candidates need semantic review. Participants16.')
if CACHE_BOUNDS:report.update(cache_bounds=64,cache_bound_words={hex(p):hex(w) for p,w in bounds.changes.items()},cache_bounds_runtime_verified=False)
if EVENT_INIT:report.update(event_initialization='min(64,max(16,COUNT))',event_selection='ACT6 query64',event_init_sites=list(map(hex,event_init.sites)),event_init_runtime_verified=False)
if CONTACT_SCAN:report.update(contact_scan_count=77,contact_scan_words={hex(p):hex(w) for p,w in contact_scan.counts.items()},contact_scan_sites=list(map(hex,contact_scan.sites)),contact_scan_runtime_verified=False)
if ROSTER64:report.update(experimental_roster64=True,requested_participants=64,roster64_words={hex(p):hex(w) for p,w in roster64.changes.items()},roster64_sites=list(map(hex,roster64.sites)),runtime_verified=False)
if STATUS_MASK:
    from pin_native_validated_bridge import pin
    report,_bridge_selection=pin(report)
report.update(experimental_roster128=True,experimental_roster224=True,requested_participants=224,capacity=224,participants=224,actor_capacity=253,actor_sentinel=253,actor_terminal=254,actor_records_reserved=254,actor_storage_bytes=254*812,ranking_capacity=224,candidate_rows=224,candidate_columns=224,relationship_rows=224,relationship_bits_per_channel=256,byte_tables_capacity=224,active_bits=224,status_bits=224,contact_bits=253,render_dependency_bits=253,cache_rows=224,cache_bounds=224,event_records_reserved=224,event_block_bytes=1868+160*28,event_mask_offset=1864+160*28,raycast_filter_bits=253,ray_public_filter_bits=253,ray_pipeline_descriptor_bytes=36,matrix_capacity=8064,roster=[179,45],runtime_verified=False,limitations=['Experimental224 compiled integration; actual gameplay not yet verified','Byte identities remain valid only below255; 256 needs wider participant/identity fields','Inherited64 proof files are not validation of this build'])
(ROOT/('native-roster64-build.json' if ROSTER64 else 'native-contact-scan-build.json' if CONTACT_SCAN else 'native-event-init-build.json' if EVENT_INIT else 'native-cache-bounds-build.json' if CACHE_BOUNDS else 'native-capacity-build.json' if ACTOR_CAPACITY else 'native-ray-pipeline-build.json' if RAY_PIPELINE else 'native-ray-producer-build.json' if RAY_PRODUCER else 'native-ray-scratch-build.json' if RAY_SCRATCH else 'native-events-build.json' if EVENTS_RESERVE else 'native-cache-build.json' if CACHE_RESERVE else 'native-byte-tables-build.json' if BYTE_TABLES else 'native-actor-active-build.json' if ACTIVE_MASK else 'native-actor-status-build.json' if STATUS_MASK else 'native-actor-contact-build.json' if CONTACT_MASK else 'native-actor-render-build.json' if RENDER_MASK else 'native-actor-effects-build.json' if EFFECTS_RESERVE else 'native-actor-scratch-build.json' if SCRATCH_RESERVE else 'native-actor-pool-build.json' if ACTOR_POOL else 'native-host-hooks-build.json' if HOST_HOOKS else 'native-relations-build.json' if RELATIONS else 'native-candidate-skip-update-build.json' if CANDIDATE_SKIP_UPDATE else 'native-candidate-init-only-build.json' if CANDIDATE_INIT_ONLY else 'native-candidates-build.json' if CANDIDATES else 'native-float-init-build.json' if FLOAT_INIT else 'native-float-banks-build.json' if FLOATS else 'native-rankings-build.json' if RANKING else 'native-vectors-build.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
