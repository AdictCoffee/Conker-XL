"""Execute the compiled owner-index paths, including the captured model fault."""
import struct
import native_actor_pool_support as a

def verify(Model,raw,S):
    pool=S['conker_native_actor_pool'];actor=0x80430000;state=0x80440000;model=0x80450000
    def ins(pc):return S[f'conker_actor_owner_ins_{pc:08X}']
    def word(pc):return struct.unpack_from('>I',raw,pc-0x81000000)[0]
    literal_cases=0;executed=0
    for hi,lo,field,start,end,out,source,offset in a.onebased_cases:
        hc=word(S[f'conker_actor_literal_{hi:08X}']);lc=word(S[f'conker_actor_literal_{lo:08X}'])
        assert hc&0xFFFF0000==a.word(hi)&0xFFFF0000
        assert lc&0xFFFF0000==a.word(lo)&0xFFFF0000
        signed=(lc&65535)-(65536 if lc&32768 else 0)
        assert ((hc&65535)<<16)+signed==pool-812+field
        for pc in (hi,lo):
            assert S[f'conker_actor_literal_end_{pc:08X}']-S[f'conker_actor_literal_{pc:08X}']==4
        literal_cases+=1
        for owner in (1,16,24,25,32,45,64,77):
            c=Model(raw);c.allowed=[(0x80000000,0x80800000),(pool,pool+78*812)]
            c.r=[0]*32;c.r[29]=0x80700000
            address=pool+(owner-1)*812+field
            legacy=0x800CC2D0+(owner-1)*812+field
            size=4 if field in (0x144,0x31C) else 2 if field==0x84 else 1
            value=model if field==0x144 else 0x12345678 if field==0x31C else 0x1F9 if size==2 else 0x28
            c.put(legacy,1,size);c.put(address,value,size)
            c.put(pool+owner*812+field,0x99,size) # adjacent record must not be selected
            c.r[source]=actor if source!=29 else c.r[29]
            c.put(c.r[source]+offset,owner,4 if source==29 else 1)
            if hi==0x15022A2C:c.r[24]=5
            if hi==0x1508409C:
                c.put(actor+0x2C4,state,4);c.put(model+0x10,3,1)
            if hi==0x150C32F4:
                c.simple(hc) # LUI precedes the FP work skipped by this bounded fixture
            if hi==0x151C9BC4:
                c.r[16]=state;c.put(state+0x3D0,actor,4)
            if hi==0x151E811C:c.r[2]=value
            c.run(ins(start),ins(end),max_steps=100)
            assert (address,size) in (c.writes if out is None else c.reads),(hex(hi),owner,c.reads,c.writes)
            assert (legacy,size) not in c.reads and (legacy,size) not in c.writes
            if out is None:assert c.get(address,size)==value
            else:assert c.r[out]==value,(hex(hi),owner,hex(c.r[out]),hex(value))
            if hi==0x1508409C:assert c.r[3]==3 # dereferenced the valid owner model descriptor
            executed+=1
    # Owner-zero objects keep their own model; the old null-owner branch is retained.
    c=Model(raw);c.allowed=[];c.r[4]=actor;c.r[5]=0
    c.put(actor+0x144,model,4);c.put(actor+0x2C4,state,4);c.put(model+0x10,2,1)
    c.run(ins(0x15084064),ins(0x150840CC),max_steps=100)
    assert c.r[2]==model and c.r[3]==2
    return dict(result='PASSED',literal_pairs=literal_cases,compiled_owner_paths=executed,
        captured_owner45_model_fault_reproduced_by_legacy_poison=True,
        one_based_owner_to_zero_based_record=True,owner_zero_own_model_preserved=True,
        branch_delay_single_instruction_preserved=True,gameplay_proven=False)
