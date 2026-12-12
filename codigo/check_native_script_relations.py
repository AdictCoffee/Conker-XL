"""Execute compiled relation decisions with captured bytecode and real writers."""
from pathlib import Path
import json
import native_script_relations_support as support

def verify(Model,raw,S):
    checks,equality=support.audit();R=Path(__file__).resolve().parent
    ram=(R/'native-roster64-v48-live-auto1-later-ram.bin').read_bytes()
    at=ram.index(bytes.fromhex('801b0000001c801b00b4801800d580182000c0190005'))-32
    image=ram[at:at+0x4AE0];script=0x80400000;resource=script+0x4AE0;locals=0x80600000
    c=Model(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    for i,v in enumerate(image):c.put(script+i,v,1)
    c.put(0x800D23B0,resource,4);c.put(resource,0x203F,4);c.put(resource+16,64,4)
    c.put(0x8008FD8C,64,1);c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1)
    links=S['conker_native_script_links'];rel=S['conker_native_relations']
    for off,value in ((12,script),(16,resource),(20,64)):c.put(links+off,value,4)
    c.put(rel+12,resource,4);c.put(rel+16,64,4);c.put(rel+20,1,4)
    def call(name,args):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        c.hi=0x11223344;c.lo=0x55667788
        for i,v in enumerate(args):c.r[4+i]=v&0xFFFFFFFF
        saved=c.r[16:24];c.run(S[name],0xFFFFFFFF,max_steps=30000)
        assert c.r[29]==0x80700000 and c.r[16:24]==saved
        assert (c.hi,c.lo)==(0x11223344,0x55667788)
        return c.r[2]
    # Writers must generate the bank queried by VM decisions. Include columns
    # separated by16 and32 and distinct channel eligibility for the same pair.
    cases=0
    for row in (0,15,16,31,32,51,63):
        c.put(resource+4,row,4)
        for col in range(64):
            for channels in (0,1,2,3):
                call('native_relation_write',(row,col,3,0))
                call('native_relation_write',(row,col,channels,1))
                for pc,end,code,local,channel in checks:
                    c.put(locals+local,col,4)
                    # Packed value seen by an old script, with both failure
                    # classes: channel crossover at16 and wrapped index32.
                    packed=c.get(resource+0x16C0+row*4,4) if row<16 else 0
                    original=packed&((1<<(channel*16))<<(col&31)&0xFFFFFFFF)
                    want=(1<<(col+channel*16) if col<16 else 1) if channels&(1<<channel) else 0
                    got=call('native_script_relation_test',(script,script+end,locals,original))
                    assert got==want,(row,col,channels,hex(pc),hex(got),hex(want))
                    cases+=1
                call('native_relation_write',(row,col,3,0))
    # Aggregate==0 must consider both full channels, including only high bits.
    equal_cases=0
    for row in (0,16,51,63):
        c.put(resource+4,row,4)
        for col in (0,15,16,31,32,51,63):
            for ch in (1,2):
                call('native_relation_write',(row,col,ch,1))
                assert call('native_script_relation_test',(script,script+equality[1],locals,1))==0
                call('native_relation_write',(row,col,3,0))
                assert call('native_script_relation_test',(script,script+equality[1],locals,0))==1
                equal_cases+=2
    # No wrapped participant for -1,64,65; corrupt/foreign/retail16 paths fall back.
    pc,end,code,local,ch=checks[0];c.put(resource+4,0,4)
    for col in (0xFFFFFFFF,64,65):
        c.put(locals+local,col,4)
        assert call('native_script_relation_test',(script,script+end,locals,0xDEAD))==0
    fallback=0
    for count,mode,scr,nxt,frame in ((16,2,script,script+end,locals),(64,1,script,script+end,locals),
                                    (64,2,script+2,script+end,locals),(64,2,script,script+0x100,locals),
                                    (64,2,script,script+end,0)):
        c.put(0x8008FD8C,count,1);c.put(0x80410042,mode,1)
        assert call('native_script_relation_test',(scr,nxt,frame,0xBADF00D))==0xBADF00D
        fallback+=1
    c.put(0x8008FD8C,64,1);c.put(0x80410042,2,1)
    c.put(script+pc,0xFFFF,2)
    assert call('native_script_relation_test',(script,script+end,locals,0xBAD))==0xBAD
    for i,v in enumerate(code):c.put(script+pc+i,v,1)
    # Actual replacement handlers preserve every other VM register/HI/LO and
    # store the result before entering the untouched native dispatcher.
    wrappers=[]
    for name,test_end,initial_left,initial_right,want in (
        ('func_150ADE94',end,0,1,1),('func_150ADF68',equality[1],0,0,0)):
        call('native_relation_write',(0,51,1,1));c.put(locals+local,51,4)
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000
        c.r[16]=script;c.r[17]=script+test_end;c.r[20]=locals;c.r[6]=0x80601000
        c.r[11]=initial_left;c.r[12]=initial_right;c.hi=0x11223344;c.lo=0x55667788
        before=c.r[:];entry=S[name];point=entry
        while True:
            w=c.word(point)
            if w>>26==3:
                target=((point+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
                if target not in S.values():break
            point+=4;assert point<entry+600
        c.run(entry,point,max_steps=30000)
        expected=before[:];expected[11]=want
        assert c.r==expected and (c.hi,c.lo)==(0x11223344,0x55667788)
        # JAL delay-slot is the native store, so execute it explicitly.
        assert c.word(point+4)==0xACCB0000
        c.put(c.r[6],c.r[11],4);assert c.get(0x80601000,4)==want
        wrappers.append(name)
    # Show live evidence that retail packing discarded real high targets.
    m=(R/'native-roster64-v48-live-auto1-later-mod.bin').read_bytes();p=m.index(b'REL6')
    rows=[[int.from_bytes(m[p+48+i*16+j*4:p+52+i*16+j*4],'big') for j in range(4)] for i in range(64)]
    high_only=[i for i,r in enumerate(rows) if any(r) and (r[0]&0xFFFF)==0 and (r[2]&0xFFFF)==0]
    assert high_only and any(i<51 for i in high_only)
    return dict(result='PASSED',compiled_decisions=cases,compiled_aggregate_cases=equal_cases,
                site_count=11,original_vm_wrappers=wrappers,fallback_cases=fallback+1,
                channels_independent=True,indices_16_32_do_not_alias=True,callbacks=False,
                captured_v48_rows_invisible_to_retail_packing=high_only,
                limitation='Verified compiled relation decisions; combat, damage and live AI require gameplay validation.')
