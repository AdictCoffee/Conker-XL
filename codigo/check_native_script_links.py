"""Run compiled script adaptation and VM stores against captured bytecode."""
from pathlib import Path
import json,struct
import native_script_links_support as support
import native_word_banks_support as words

def verify(Model,raw,S):
    audit=support.audit();R=Path(__file__).resolve().parent
    capture=json.loads((R/'native-roster64-v44-match-live-exception.json').read_text())
    ram=(R/Path(capture['requested_snapshots'][0]['snapshot']['ram']).name).read_bytes()
    start=ram.index(bytes.fromhex('801b0000001c801b00b4801800d580182000c0190005'))-32
    image=ram[start:start+0x4AE0]
    assert image[:2]==bytes.fromhex('10be')
    script=0x80400000;resource=script+0x4AE0;state=S['conker_native_script_links']
    c=Model(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.hi=0x11223344;c.lo=0x55667788
    for i,v in enumerate(image):c.put(script+i,v,1)
    c.put(0x800D23B0,resource,4);c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1)
    def invoke(name,args=()):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        for i,v in enumerate(args):c.r[4+i]=v
        c.run(S[name],0xFFFFFFFF,max_steps=100000)
        assert c.r[29]==0x80700000
        return c.r[2]
    def code():return bytes(c.get(script+i,1) for i in range(len(image)))
    cases=[]
    for count in (17,18,24,25,31,32,33,51,63,64,17,64):
        c.put(0x8008FD8C,count,1);c.put(resource,0x2000+count-1,4);c.put(resource+16,count,4)
        before=code();assert invoke('native_prepare_raptor_script',(script,))==1
        expected=bytearray(image)
        for off,old,arg,value in support.PATCHES:
            expected[off+arg:off+arg+2]=(value+count-16).to_bytes(2,'big')
        assert code()==expected
        assert invoke('native_prepare_raptor_script',(script,))==1 and code()==expected
        assert c.get(state+12,4)==script and c.get(state+16,4)==resource
        for index in range(count):
            invoke('vector_vm_store',(resource+0x20D0,index,0xFFFFFFFF,script))
            assert invoke('vector_vm_read',(resource+0x20D0,index))==0xFFFFFFFF
        # Extra20D0 writes would invade2110. Keep2110 intact.
        assert all(c.get(resource+0x2110+i*4,4)==0 for i in range(16))
        cases.append(count)
    # Changing back to retail16 must restore cached code, rather than run
    # the previous64-entry loop against small legacy arrays.
    c.put(0x8008FD8C,16,1);c.put(resource+16,16,4)
    assert invoke('native_prepare_raptor_script',(script,))==1 and code()==image
    c.put(0x8008FD8C,64,1);c.put(resource+16,64,4)
    assert invoke('native_prepare_raptor_script',(script,))==1
    expected=code()
    for count,mode,arg in ((1,2,script),(65,2,script),(64,1,script),(64,2,0),(64,2,script+2)):
        c.put(0x8008FD8C,count,1);c.put(0x80410042,mode,1)
        assert invoke('native_prepare_raptor_script',(arg,))==0 and code()==expected
    c.put(0x8008FD8C,64,1);c.put(0x80410042,2,1)
    # An unexpected opcode is rejected transactionally, with zero code edits.
    c.put(script+0x444,0xFFFF,2);bad=code()
    assert invoke('native_prepare_raptor_script',(script,))==0 and code()==bad
    c.put(script+0x444,0x861E,2)
    # Execute the actual compiled VM array-store wrapper. S0 must be forwarded
    # before A3 is reused, and every saved VM register/HI/LO must survive.
    c.put(state+16,0,4)
    for off,old,arg,value in support.PATCHES:c.put(script+off+arg,value,2)
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000
    c.r[16]=script;c.r[7]=resource+0xDC;c.r[12]=0;c.r[10]=0xFFFFFFFF
    before=c.r[:];hi,lo=c.hi,c.lo
    # Last imported JAL is the untouched native interpreter continuation.
    entry=S['func_150ADEE4'];pc=entry
    while True:
        w=c.word(pc)
        if w>>26==3:
            target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
            if target not in S.values():break
        pc+=4
        assert pc<entry+600
    c.run(entry,pc,max_steps=100000)
    assert c.get(state+16,4)==resource and c.get(script+0x76,2)==64
    expected_regs=before[:];expected_regs[12]=before[12]*4;expected_regs[7]=before[7]+expected_regs[12]
    assert c.r==expected_regs and (c.hi,c.lo)==(hi,lo)
    # Interpret the unchanged reviewed bytecode loop; only its immediate bound
    # is adapted. Array writes execute the compiled helpers, not a fake bank.
    rows=json.loads((R/'native-script-participant-audit.json').read_text())['instructions']
    base=int(json.loads((R/'native-script-participant-audit.json').read_text())['script_base'],16)
    lookup={int(x['pc'],16)-base:x for x in rows}
    locals={};at=0x6A;writes=0;iterations=0
    def operand(arg):
        t,v=arg
        if t==0:return locals[v]
        assert t==4
        return v
    for step in range(3000):
        if at==0xEA:break
        row=lookup[at];op=row['opcode'];args=row['operands'];nxt=int(row['end'],16)-base
        if op==14:locals[args[0][1]]=operand(args[1])
        elif op==18:locals[args[0][1]]=int(operand(args[1])<c.get(script+0x76,2));iterations+=1
        elif op==16:
            if not operand(args[0]):nxt=args[1][1]
        elif op==30:
            value=operand(args[0])&0xFFFFFFFF;off=args[1][1];index=operand(args[2])
            invoke('vector_vm_store',(resource+off,index,value,script));writes+=1
            assert invoke('vector_vm_read',(resource+off,index))==value
        elif op==1:locals[args[0][1]]=operand(args[1])+operand(args[2])
        elif op==15:nxt=args[0][1]
        else:raise AssertionError(row)
        at=nxt
    else:raise AssertionError('Init loop did not terminate')
    assert writes==64*12 and iterations==65
    for off in (0xDC,0x1DC,0x11C,0x2DC,0x20D0,0x49C,0x15C,0x2250,0x55C,0x59C):
        assert all(invoke('vector_vm_read',(resource+off,i))==0xFFFFFFFF for i in range(64))
    assert all(invoke('vector_vm_read',(resource+0x45C,i))==1 for i in range(64))
    assert all(invoke('vector_vm_read',(resource+0x19C,i))==0 for i in range(64))
    assert c.get(state+32,4)==0x564D4131 and c.get(state+292,4)==0x564D4132
    # Resolve both IDs using the actual compiled actor search. The old fixed
    # map IDs now find bots; adapted IDs must find the shifted map rows.
    pool=S['conker_native_actor_pool'];resolved=[]
    for i in range(76):
        c.put(pool+i*812,1 if i<64 else 2,4);c.put(pool+i*812+0x13F,i,1)
    for off,old,arg,value in support.PATCHES[1:]:
        before_id=value&0xFFF;after_id=c.get(script+off+arg,2)&0xFFF
        old_actor=invoke('func_1505EEF4',(before_id,))
        new_actor=invoke('func_1505EEF4',(after_id,))
        assert old_actor==pool+before_id*812 and c.get(old_actor,4)==1
        assert new_actor==pool+after_id*812 and c.get(new_actor,4)==2
        resolved.append(dict(original_id=before_id,adapted_id=after_id,map_actor=True))
    return dict(result='PASSED',counts=cases,patch_bytes_only=10,transactional_rejection=True,
                vm_wrapper_script_pointer_and_registers=True,compiled_initialization_writes=writes,
                isolated_extra20D0=True,cached64_to16_restored=True,retail16_and_other_modes=True,callbacks=False,
                actual_actor_lookup=resolved,audit=audit,gameplay_verified=False)
