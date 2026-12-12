"""Execute compiled vector code and interpreter wrappers on bounded fixtures."""
from pathlib import Path
import re,struct,json,sys,hashlib
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent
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
CANDIDATES='--candidates' in sys.argv or RELATIONS
FLOAT_INIT='--float-init' in sys.argv or CANDIDATES
FLOATS='--floats' in sys.argv or FLOAT_INIT
RANKING='--ranking' in sys.argv or FLOATS
BUILD=ROOT/('cbfd-native-source/mods/participant_vectors_candidates/build' if CANDIDATES else 'cbfd-native-source/mods/participant_vectors_float_init/build' if FLOAT_INIT else 'cbfd-native-source/mods/participant_vectors_floats/build' if FLOATS else 'cbfd-native-source/mods/participant_vectors_ranking/build' if RANKING else 'cbfd-native-source/mods/participant_vectors/build')
if RELATIONS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_relations/build'
if HOST_HOOKS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_host_hooks/build'
if ACTOR_POOL:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_pool/build'
if SCRATCH_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_scratch/build'
if EFFECTS_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_effects/build'
if RENDER_MASK:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_render/build'
if CONTACT_MASK:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_contact/build'
if STATUS_MASK:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_status/build'
if ACTIVE_MASK:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_active/build'
if BYTE_TABLES:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_byte_tables/build'
if CACHE_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache/build'
if EVENTS_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_events/build'
if RAY_SCRATCH:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_scratch/build'
if RAY_PRODUCER:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build'
if RAY_PIPELINE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'
if ACTOR_CAPACITY:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build'
if CACHE_BOUNDS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'
if EVENT_INIT:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build'
if CONTACT_SCAN:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
if ROSTER64:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build'
mapping=(BUILD/'mod.map').read_text()
raw=(BUILD/'mod_binary.bin').read_bytes()
symbols={name:int(address,16) for address,name in re.findall(
    r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',mapping,re.M)}
def symbol(name):
    assert name in symbols,name
    return symbols[name]
class NativeCPU(CPU):
    def word(self,pc):return struct.unpack_from('>I',self.code,pc-0x81000000)[0]
    def simple(self,w):
        op=w>>26;fn=w&63;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31
        if op==17 and rs in (0,4):
            if rs==0:self.r[rt]=self.f[rd]
            else:self.f[rd]=self.r[rt]&0xFFFFFFFF
        elif op==0 and fn==0x10:self.r[rd]=self.hi
        elif op==0 and fn==0x12:self.r[rd]=self.lo
        elif op==0 and fn==0x11:self.hi=self.r[rs]
        elif op==0 and fn==0x13:self.lo=self.r[rs]
        elif op==0 and fn==0x26:self.r[rd]=self.r[rs]^self.r[rt]
        elif op==0 and fn==6:self.r[rd]=self.r[rt]>>(self.r[rs]&31)
        elif op==14:self.r[rt]=self.r[rs]^(w&65535)
        elif op==0 and fn==0x2A:
            a,b=self.r[rs],self.r[rt]
            self.r[rd]=int((a-0x100000000 if a&0x80000000 else a)<(b-0x100000000 if b&0x80000000 else b))
        else:super().simple(w)
RESOURCE=0x80180000;STATE=symbol('conker_native_vectors')
c=NativeCPU(raw);c.hi=0x12345678;c.lo=0x89ABCDEF;c.f=[0]*32
for i,value in enumerate(raw):c.put(0x81000000+i,value,1)
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80702000),
    (RESOURCE+0x5C,RESOURCE+0x9C),(RESOURCE+0x11C,RESOURCE+0x15C),(0x80300000,0x80301000)]
c.put(0x800D23B0,RESOURCE,4);c.put(0x8008FD8C,16,1);c.put(RESOURCE,0x2001,4);c.put(RESOURCE+0x10,16,4)
for i in range(16):c.put(RESOURCE+0x5C+i*4,i&1,4);c.put(RESOURCE+0x11C+i*4,0xFFFFFFFF,4)
def invoke(name,args):
    c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
    for i,value in enumerate(args):c.r[4+i]=value
    c.run(symbol(name),0xFFFFFFFF,max_steps=100000)
    return c.r[2]
invoke('reset_native_vectors',())
assert c.get(STATE+12,4)==RESOURCE and c.get(STATE+20,4)==1
cases=0
for offset,at in ((0x5C,STATE+48),(0x11C,STATE+304)):
    for index in (0,1,15,16,31,32,63):
        value=0xABC00000+index
        invoke('vector_vm_store',(RESOURCE+offset,index,value))
        assert c.get(at+index*4,4)==value
        if index<16:assert c.get(RESOURCE+offset+index*4,4)==value
        assert invoke('vector_vm_read',(RESOURCE+offset,index))==value
        cases+=1
        value=0xDEF00000+index
        invoke('vector_store_effective',(RESOURCE+offset+index*4,value,offset))
        assert c.get(at+index*4,4)==value
        assert invoke('vector_read_effective',(RESOURCE+offset+index*4,offset))==value
        cases+=1
# An unrelated script array continues to use its own destination and contents.
invoke('vector_vm_store',(0x80300000,3,0x1234ABCD))
assert c.get(0x8030000C,4)==0x1234ABCD
assert invoke('vector_vm_read',(0x80300000,3))==0x1234ABCD
cases+=1
wrapper_cases=0
for index in (1,16,63):
    for offset in (0x5C,0x11C):
        for write in (False,True):
            c.r=[0]+[0x11110000+i for i in range(1,32)]
            c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
            c.r[7]=RESOURCE+offset;c.r[12]=index;c.r[10]=0xCAFE0000+index;c.r[6]=0x80300040
            before=c.r[:];hi,lo=c.hi,c.lo
            expected=before[:];expected[7]+=index*4;expected[12]=index*4
            at=STATE+(48 if offset==0x5C else 304)+index*4
            if not write:expected[10]=c.get(at,4)
            # The host resolves this imported call. In the raw ELF its target
            # is zero. Model only the continuation's documented RA restoration,
            # without claiming to execute its VM dispatch or callbacks.
            c.callbacks[0x80000000]=lambda cpu:cpu.r.__setitem__(31,before[31])
            c.run(symbol('func_150ADEE4' if write else 'func_150ADED0'),0xFFFFFFFF,max_steps=100000)
            assert c.r==expected,[(i,hex(a),hex(b)) for i,(a,b) in enumerate(zip(c.r,expected)) if a!=b]
            assert (c.hi,c.lo)==(hi,lo)
            if write:assert c.get(at,4)==before[10]
            else:assert c.get(before[6],4)==expected[10]
            wrapper_cases+=1
invoke('compare_native_vectors',())
assert c.get(STATE+40,4)==1 and c.get(STATE+44,4)==0
# Detect a missed retail writer rather than silently repair its mirror.
c.put(RESOURCE+0x60,0x31415926,4);invoke('compare_native_vectors',())
assert c.get(STATE+44,4)==1
report={'result':'PASSED','tested_mod_sha256':hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),'bank_access_cases':cases,'interpreter_register_preservation_cases':wrapper_cases,
 'comparison_detects_unmirrored_write':True,'capacity':64,'live_participants_unchanged':16,
 'limitation':'Integer fixtures execute compiled code; no gameplay or host tail-dispatch emulation.'}
if RANKING:
    rank=symbol('conker_native_rankings')
    c.allowed.append((RESOURCE+0x15B4,RESOURCE+0x16B4))
    # Clear the complete reserved bank and guard its end against overruns.
    c.put(rank+40+4096,0x52454E44,4)
    for i in range(4096):c.put(rank+40+i,0xA5,1)
    invoke('begin_native_ranking',())
    assert all(c.get(rank+40+i,1)==0 for i in range(4096))
    assert c.get(rank+40+4096,4)==0x52454E44
    ranking_cases=0
    for row in (0,1,15,16,31,63):
        for col in (0,1,15,16,31,63):
            c.put(rank+40+row*64+col,(row*17+col)&255,1)
            ranking_cases+=1
    invoke('mirror_native_ranking',())
    for row in range(16):
        for col in range(16):
            assert c.get(RESOURCE+0x15B4+row*16+col,1)==c.get(rank+40+row*64+col,1)
    invoke('compare_native_ranking',())
    assert c.get(rank+32,4)==0
    c.put(RESOURCE+0x15B4+15*16+15,0xE7,1)
    invoke('compare_native_ranking',())
    assert c.get(rank+32,4)==1
    # Construction has not yet finalized the script type/count. The matrix
    # mirror still needs to be written, as in the original initializer.
    old_mirrors=c.get(rank+24,4)
    c.put(RESOURCE,0x600F,4);c.put(RESOURCE+0x10,0,4)
    invoke('mirror_native_ranking',())
    assert c.get(rank+24,4)==old_mirrors+1
    assert c.get(rank+36,4)==0x600F
    c.put(RESOURCE,0x2001,4);c.put(RESOURCE+0x10,16,4)
    # Execute the assembled row-address instructions used by the actual
    # retail consumer, including HI16/LO16 linker relocation into mod BSS.
    needle=struct.pack('>II',0x00097980,0x3C0D0098)
    row_pc=0x81000000+raw.index(needle)
    for row in (0,1,15,16,31,63):
        c.r[9]=row;c.r[19]=RESOURCE
        c.run(row_pc,row_pc+20,max_steps=20)
        assert c.r[17]==rank+40+row*64,(row,hex(c.r[17]))
    report.update({'ranking_cell_cases':ranking_cases,'ranking_row_instruction_cases':6,
                   'ranking_clear_and_mirror_canaries':True,'ranking_mismatch_detected':True,
                   'ranking_capacity':64})
if FLOATS:
    floats=symbol('conker_native_float_banks')
    c.allowed.append((RESOURCE+0x17A8,RESOURCE+0x18A8))
    for b in range(4):
        for i in range(16):c.put(RESOURCE+0x17A8+b*64+i*4,0x3F800000+b*256+i,4)
    previous_initializations=c.get(floats+20,4)
    invoke('reset_native_float_banks',())
    assert c.get(floats+20,4)==previous_initializations+1
    for b in range(4):
        assert c.get(floats+40+(b*64+63)*4,4)==0x3F800000+b*256
    float_cases=0
    for b in range(4):
        offset=0x17A8+b*64
        for i in (0,1,15,16,31,63):
            value=0x41200000+b*256+i
            invoke('native_float_store',(RESOURCE+offset+i*4,value,offset))
            assert invoke('native_float_read',(RESOURCE+offset+i*4,offset))==value
            assert c.get(floats+40+(b*64+i)*4,4)==value
            invoke('vector_vm_store',(RESOURCE+offset,i,value+1))
            assert invoke('vector_vm_read',(RESOURCE+offset,i))==value+1
            if i<16:assert c.get(RESOURCE+offset+i*4,4)==value+1
            float_cases+=1
    # The legacy arrays overlap when indexed beyond15. High-slot stores
    # must not spill into the next bank or its original resource data.
    before=c.get(RESOURCE+0x17E8,4)
    invoke('native_float_store',(RESOURCE+0x17A8+16*4,0x7FAABCDE,0x17A8))
    assert c.get(RESOURCE+0x17E8,4)==before
    invoke('compare_native_float_banks',())
    assert c.get(floats+36,4)==0
    c.put(RESOURCE+0x1868+15*4,0xDEADBEEF,4)
    invoke('compare_native_float_banks',())
    assert c.get(floats+36,4)==1
    report.update({'float_bank_cases':float_cases,'float_high_slot_does_not_corrupt_next_legacy_bank':True,
                   'float_mismatch_detected':True,'float_extra_slots_seeded_from_first_entry':True})
    # Execute the emitted memory-transfer wrappers themselves. All FPRs and
    # GPRs must survive except the single FPR an original LWC1 writes.
    saved=(1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25,31)
    prefix=[0x27BDFFA0]+[(43<<26)|(29<<21)|(r<<16)|(16+i*4) for i,r in enumerate(saved)]
    prefix += [(24<<11)|0x10,(43<<26)|(29<<21)|(24<<16)|88,
               (24<<11)|0x12,(43<<26)|(29<<21)|(24<<16)|92]
    inventory=json.loads((ROOT/'resource-float-bank-plan.json').read_text())['bank_candidates']
    converted=set(json.loads((ROOT/('native-candidates-build.json' if CANDIDATES else 'native-float-init-build.json' if FLOAT_INIT else 'native-float-banks-build.json')).read_text())['float_memory_sites'])
    signatures=set()
    for item in inventory:
        if item['pc'] not in converted:continue
        w=int(item['word'],16);rs=w>>21&31;ft=w>>16&31;op=w>>26;offset=int(item['bank'],16)
        sig=prefix+[(35<<26)|(29<<21)|(4<<16)|(16+saved.index(rs)*4),
                    (9<<26)|(4<<21)|(4<<16)|(w&65535)]
        sig += [((17<<26)|(5<<16)|(ft<<11)) if op==57 else (9<<26)|(5<<16)|offset]
        if op==49:
            sig += [(3<<26)|((symbol('native_float_read')>>2)&0x3FFFFFF),0,
                    (17<<26)|(4<<21)|(2<<16)|(ft<<11)]
        needle=struct.pack('>'+'I'*len(sig),*sig)
        signatures.add(needle)
        entry=0x81000000+raw.index(needle)
        c.r=[0]+[0x11220000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        imm=(w&65535)-(65536 if w&32768 else 0)
        c.r[rs]=RESOURCE+offset+63*4-imm
        c.f=[0x33440000+i for i in range(32)]
        before=c.r[:];before_f=c.f[:];before_hi,before_lo=c.hi,c.lo
        destination=floats+40+((offset-0x17A8)//64*64+63)*4
        c.put(destination,0xFFC12345,4)
        c.run(entry,entry+208,max_steps=10000)
        assert c.r==before and (c.hi,c.lo)==(before_hi,before_lo)
        if op==49:before_f[ft]=0xFFC12345
        else:assert c.get(destination,4)==before_f[ft]
        assert c.f==before_f,(item['pc'],op,ft,[(i,hex(v),hex(before_f[i])) for i,v in enumerate(c.f) if v!=before_f[i]])
    report['float_transfer_wrapper_patterns']=len(signatures)
    report['float_wrappers_preserve_other_fprs_gprs_hi_lo']=True
if FLOAT_INIT:
    table=json.loads((ROOT/'native-float-initializer-audit.json').read_text())['jump_table_targets']
    dispatch=0x81000000+raw.index(struct.pack('>III',0xAFA10000,0x3C011508,0x34219C3C))
    for i,original in enumerate(table):
        branch_pc=dispatch+4+i*16+8
        w=struct.unpack_from('>I',raw,branch_pc-0x81000000)[0]
        delta=(w&65535)-(65536 if w&32768 else 0)
        target=branch_pc+4+delta*4
        original_word=struct.unpack_from('>I',(ROOT/'game.bin').read_bytes(),int(original,16)-0x15000000)[0]
        assert struct.unpack_from('>I',raw,target-0x81000000)[0]==original_word
        c.r=[0]+[0x12340000+n for n in range(1,32)];c.r[29]=0x80700000;c.r[14]=int(original,16)
        before=c.r[:];before_f=c.f[:];hi,lo=c.hi,c.lo
        c.run(dispatch,target,max_steps=100)
        assert c.r==before and c.f==before_f and (c.hi,c.lo)==(hi,lo)
    report['initializer_jump_table_routes_executed']=8
    report['initializer_dispatch_preserves_registers']=True
if CANDIDATES:
    candidate=symbol('conker_native_candidates');ids=candidate+40;weights=ids+16384
    def address_words(reg,address):
        return [(15<<26)|(reg<<16)|((address+0x8000)>>16),
                (9<<26)|(reg<<21)|(reg<<16)|(address&65535)]
    pointer_cases=0
    for regid,regweight in ((11,9),(8,10),(10,11)):
        signature=struct.pack('>4I',*(address_words(regid,ids)+address_words(regweight,weights)))
        entry=0x81000000+raw.index(signature)
        for branch_value in ((-1,0,1) if regid==10 else (1,)):
            c.r=[0]+[0x22330000+i for i in range(1,32)];c.r[19]=branch_value&0xFFFFFFFF
            before=c.r[:];stop=entry+16
            if regid==10:
                w=struct.unpack_from('>I',raw,entry+16-0x81000000)[0]
                assert w>>26==6 and w>>21&31==19
                delta=(w&65535)-(65536 if w&32768 else 0)
                stop=entry+20+delta*4 if branch_value<=0 else entry+24
            c.run(entry,stop,max_steps=30)
            before[regid]=ids;before[regweight]=weights
            assert c.r==before
            pointer_cases+=1
    c.allowed.extend([(RESOURCE+0x5DC,RESOURCE+0xDDC),(RESOURCE+0x1704,RESOURCE+0x1705)])
    for r in range(16):
        for col in range(16):
            c.put(RESOURCE+0x5DC+(r*16+col)*4,r*16+col,4)
            c.put(RESOURCE+0x9DC+(r*16+col)*4,0x3F000000+r*16+col,4)
    # Final mode defaults differ from the value present during early setup.
    for b in range(4):c.put(floats+40+b*256,0x3E000000+b*256,4)
    c.put(candidate+40+32768,0x43454E44,4)
    invoke('finalize_native_ai_banks',())
    assert c.get(candidate+20,4)==1 and c.get(candidate+36,4)==1
    for r in range(64):
        for col in range(64):
            assert c.get(ids+(r*64+col)*4,4)==(r*16+col if r<16 and col<16 else 0xFFFFFFFF)
            assert c.get(weights+(r*64+col)*4,4)==(0x3F000000+r*16+col if r<16 and col<16 else 0)
    assert c.get(candidate+40+32768,4)==0x43454E44
    for b in range(4):
        for i in range(16,64):assert c.get(floats+40+(b*64+i)*4,4)==0x3E000000+b*256
    invoke('compare_native_candidates',());assert c.get(candidate+32,4)==0
    c.put(RESOURCE+0x5DC+(15*16+15)*4,0xD00D1234,4)
    invoke('compare_native_candidates',());assert c.get(candidate+32,4)==1
    log=symbol('conker_native_candidate_log')
    assert c.get(log+12,4)==1
    assert [c.get(log+16+i*4,4) for i in (2,3,4,5,6,7)]==[16,16,0,15*64+15,255,0xD00D1234]
    c.put(log+1168,0x4C454E44,4)
    for _ in range(35):invoke('compare_native_candidates',())
    assert c.get(log+12,4)==32 and c.get(log+1168,4)==0x4C454E44
    c.put(RESOURCE+0x1704,15,1);invoke('mirror_native_candidate_row',())
    assert c.get(RESOURCE+0x5DC+(15*16+15)*4,4)==c.get(ids+(15*64+15)*4,4)
    ready=symbol('conker_native_candidate_ready')
    c.put(RESOURCE,0,4);c.put(RESOURCE+0x5DC,0xFFFFFFFF,4)
    c.put(0x8008FD8C,1,1)
    invoke('prepare_native_candidates',());assert c.get(ready+16,4)==0
    c.put(0x8008FD8C,16,1)
    c.put(candidate+12,RESOURCE+0x100,4)
    invoke('prepare_native_candidates',());assert c.get(ready+16,4)==0
    c.put(candidate+12,RESOURCE,4)
    c.put(candidate+20,0,4)
    invoke('prepare_native_candidates',());assert c.get(ready+16,4)==0
    c.put(candidate+20,1,4)
    # The first consumer sees a constructed allocation before its final
    # resource header is published. Preparation must happen here.
    invoke('prepare_native_candidates',())
    assert c.get(ready+16,4)==1 and c.get(ready+20,4)==0xFFFFFFFF and c.get(ready+24,4)==0
    assert c.get(ids,4)==0xFFFFFFFF
    c.put(RESOURCE,0x2001,4)
    c.put(RESOURCE+0x5DC,0xABCD1234,4)
    invoke('prepare_native_candidates',())
    assert c.get(ready+16,4)==1 and c.get(ids,4)==0xFFFFFFFF,'Later differences must not be silently repaired'
    # Execute the complete assembled inactive-participant path for all64
    # rows, not a reimplementation of its loop. It must clear64 IDs in the
    # selected row and preserve both neighboring rows and all weight values.
    # v13g repeats the refresh ceil(COUNT/16) times; COUNT16 keeps the single-row path.
    c.put(0x8008FD8C,16,1);c.put(RESOURCE+0x10,64,4);c.put(RESOURCE+0x14,0,4)
    for row in range(64):
        c.put(RESOURCE+0x1704,(row-1)&255,1)
        for col in range(64):c.put(ids+(row*64+col)*4,0xCA000000+col,4)
        guards={}
        for adjacent in (row-1,row+1):
            if 0<=adjacent<64:
                at=ids+(adjacent*64+7)*4;c.put(at,0xAABBCCDD,4);guards[at]=0xAABBCCDD
        before_weights=[c.get(weights+(row*64+col)*4,4) for col in range(64)]
        c.r=[0]+[0x11220000+i for i in range(1,32)]
        c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF;before=c.r[:]
        try:body=symbol('native_candidate_row_body')   # v13g: retail body behind the row wrapper
        except Exception:body=symbol('func_1508A1BC')
        c.run(body,0xFFFFFFFF,max_steps=100000)
        assert all(c.get(ids+(row*64+col)*4,4)==0xFFFFFFFF for col in range(64)),row
        assert all(c.get(at,4)==value for at,value in guards.items()),row
        assert before_weights==[c.get(weights+(row*64+col)*4,4) for col in range(64)]
        assert all(c.r[i]==before[i] for i in (*range(16,24),29,30,31)),row
    report.update({'candidate_initializer_cells_checked':8192,'candidate_actual_clear_paths':64,
                   'candidate_actual_pointer_and_branch_paths':pointer_cases,
                   'candidate_clear_preserves_neighbor_rows_weights_and_callee_registers':True,
                   'candidate_missed_write_detected':True,'final_float_defaults_checked':192,
                   'candidate_first_difference_log_values_and_bounds_checked':True,
                   'candidate_preparation_requires_constructed_allocation_and_runs_once':True,
                   'candidate_high_count_gameplay_tested':False})
if RELATIONS:
    relation=symbol('conker_native_relations');rows=relation+48
    c.allowed.append((RESOURCE+0x16C0,RESOURCE+0x1700))
    for i in range(16):c.put(RESOURCE+0x16C0+i*4,0xA500005A+i,4)
    c.put(relation+1072,0x52454E44,4)
    invoke('reset_native_relations',())
    for r in range(64):
        expected=[(0xA500005A+r)&65535,0,(0xA500005A+r)>>16,0] if r<16 else [0]*4
        assert [c.get(rows+r*16+i*4,4) for i in range(4)]==expected
    assert c.get(relation+1072,4)==0x52454E44
    writes=queries=0
    for row in range(64):
        for col in range(64):
            for channels in (1,2,3):
                for set_bit in (1,0):
                    before=[c.get(rows+row*16+i*4,4) for i in range(4)]
                    expected=before[:];index=col>>5;bit=1<<(col&31)
                    for b in range(2):
                        if channels&(1<<b):
                            at=b*2+index;expected[at]=expected[at]|bit if set_bit else expected[at]&~bit
                    invoke('native_relation_write',(row,col,channels,set_bit));writes+=1
                    assert [c.get(rows+row*16+i*4,4) for i in range(4)]==expected
                    flags=sum(1<<b for b in range(2) if channels&(1<<b) and expected[b*2+index]&bit)
                    want=((flags&1)<<col)|((flags&2)<<(15+col)) if col<16 else flags
                    assert invoke('native_relation_query',(row,col,channels))==want;queries+=1
                    if row<16:assert c.get(RESOURCE+0x16C0+row*4,4)==(expected[0]&65535)|((expected[2]&65535)<<16)
    for row in range(64):
        invoke('native_relation_write',(row,row,3,1))
        invoke('native_relation_copy',(row,(row+1)&63))
        assert [c.get(rows+row*16+i*4,4) for i in range(4)]==[c.get(rows+((row+1)&63)*16+i*4,4) for i in range(4)]
    assert c.get(relation+1072,4)==0x52454E44
    # Execute each assembled register-preserving wrapper, including the
    # store lifted from a JAL delay and query with a stack-sourced row.
    audit=json.loads((ROOT/'native-relations-audit.json').read_text());wrapper_cases=0
    for item in audit['sites']:
        pc=int(item['pc'],16)+(4 if item['kind']=='row_copy' else 0)
        for row,col in ((0,0),(15,15),(16,31),(31,32),(63,63)):
            c.r=[0]+[0x11220000+i for i in range(1,32)]
            c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
            output=None
            if item['kind']=='writer':
                c.r[item['row_register']]=row;c.r[item['column_register']]=col
            elif item['kind']=='query':
                source,reg=item['row_source']
                if source=='stack':c.put(c.r[29]+reg,row,4)
                else:c.r[reg]=row if source=='direct' else row*4+(RESOURCE if source=='pointer' else 0)
                c.r[item['column_register']]=col
                invoke('native_relation_write',(row,col,3,1))
                output=item['result_register'];flags=item['channels']
                want=((flags&1)<<col)|((flags&2)<<(15+col)) if col<16 else flags
            else:c.r[6]=row*4;c.r[3]=col*4
            # Helper fixture invocation may change caller registers; reset
            # the inputs after seeding query data.
            c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
            if item['kind']=='query':
                source,reg=item['row_source']
                if source!='stack':c.r[reg]=row if source=='direct' else row*4+(RESOURCE if source=='pointer' else 0)
                c.r[item['column_register']]=col
            before=c.r[:];hi,lo=c.hi,c.lo;fp=c.f[:]
            c.run(symbol(f'conker_relation_site_{pc:08X}'),symbol(f'conker_relation_end_{pc:08X}'),max_steps=100000)
            if output is not None:before[output]=want
            assert c.r==before,(hex(pc),row,col,'registers')
            assert (c.hi,c.lo,c.f)==(hi,lo,fp)
            wrapper_cases+=1
    c.put(0x8008FD8C,16,1);c.put(RESOURCE+0x10,16,4)
    # Clang may inline the new comparison into the real frame hook. Invoke
    # that hook so the fixture also proves the comparison is connected.
    invoke('compare_native_vectors',());assert c.get(relation+36,4)==0
    c.put(RESOURCE+0x16C0,c.get(RESOURCE+0x16C0,4)^1,4)
    invoke('compare_native_vectors',());assert c.get(relation+36,4)==1
    report.update(relation_coordinate_write_cases=writes,relation_coordinate_query_cases=queries,
        relation_assembled_wrapper_cases=wrapper_cases,relation_row_copies=64,
        relation_canary_and_missed_write_checked=True,relation_high_count_gameplay_tested=False)
if HOST_HOOKS:
    from native_host_hook_support import bindings,NAMES
    hook_cases=0
    hook_bindings=list(bindings()['callbacks']);hook_names=list(NAMES)
    if STATUS_MASK:
        hook_bindings+=json.loads((ROOT/'native-camera-bindings.json').read_text())['callbacks']
        hook_names+=['conker_forward_camera_pass','conker_forward_depth_camera']
    for item,name in zip(hook_bindings,hook_names):
        pc=int(item['before_guest_pc'],16)
        c.r=[0]+[0x11220000+i for i in range(1,32)]
        c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF;c.f=list(range(32));before=c.r[:];fp=c.f[:]
        def host_callback(cpu):
            assert cpu.r[29]+16==before[29],'Bridge must present the pre-wrapper guest SP'
            if name.endswith('_begin'):cpu.r[4]=before[4]+24
            elif name.endswith('_end'):cpu.r[2]=before[2]+8
            elif name=='conker_forward_depth_camera':cpu.r[10]=0
            elif name=='conker_forward_aim':cpu.f[12]^=0x80000000;cpu.f[14]^=0x80000000
        dest=symbol(name);c.callbacks[dest]=host_callback
        c.run(symbol(f'conker_host_hook_site_{pc:08X}'),symbol(f'conker_host_hook_end_{pc:08X}'),max_steps=10000)
        if name.endswith('_begin'):before[4]+=24
        elif name.endswith('_end'):before[2]+=8
        elif name=='conker_forward_depth_camera':before[10]=0
        elif name=='conker_forward_aim':fp[12]^=0x80000000;fp[14]^=0x80000000
        assert c.r==before and c.f==fp,(name,'Callback updates or guest RA/SP lost')
        del c.callbacks[dest];hook_cases+=1
    report.update(host_hook_actual_wrapper_cases=hook_cases,host_hook_runtime_forwarding_tested=False)
(ROOT/('native-roster64-inherited-code-check.json' if ROSTER64 else 'native-contact-scan-inherited-code-check.json' if CONTACT_SCAN else 'native-event-init-inherited-code-check.json' if EVENT_INIT else 'native-cache-bounds-inherited-code-check.json' if CACHE_BOUNDS else 'native-capacity-inherited-code-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-inherited-code-check.json' if RAY_PIPELINE else 'native-ray-producer-inherited-code-check.json' if RAY_PRODUCER else 'native-ray-scratch-inherited-code-check.json' if RAY_SCRATCH else 'native-events-inherited-code-check.json' if EVENTS_RESERVE else 'native-cache-inherited-code-check.json' if CACHE_RESERVE else 'native-byte-tables-inherited-code-check.json' if BYTE_TABLES else 'native-actor-active-inherited-code-check.json' if ACTIVE_MASK else 'native-actor-status-inherited-code-check.json' if STATUS_MASK else 'native-actor-contact-inherited-code-check.json' if CONTACT_MASK else 'native-actor-render-inherited-code-check.json' if RENDER_MASK else 'native-actor-effects-inherited-code-check.json' if EFFECTS_RESERVE else 'native-actor-scratch-inherited-code-check.json' if SCRATCH_RESERVE else 'native-actor-pool-inherited-code-check.json' if ACTOR_POOL else 'native-host-hooks-code-check.json' if HOST_HOOKS else 'native-relations-code-check.json' if RELATIONS else 'native-candidates-code-check.json' if CANDIDATES else 'native-float-init-code-check.json' if FLOAT_INIT else 'native-float-banks-code-check.json' if FLOATS else 'native-rankings-code-check.json' if RANKING else 'native-vectors-code-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
