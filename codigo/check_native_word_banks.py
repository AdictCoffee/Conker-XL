"""Bounded compiled fixtures called by the roster64 proof; no gameplay model."""
import native_word_banks_support as support

def verify(Model,raw,S):
    resource=0x80430000;state=S['conker_native_word_banks'];c=Model(raw)
    c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.hi=0x11223344;c.lo=0x55667788
    c.put(0x800D23B0,resource,4);c.put(0x8008FD8C,64,1)
    c.put(resource,0x2001,4);c.put(resource+0x10,64,4)
    for b,offset in enumerate(support.OFFSETS):
        for i in range(16):c.put(resource+offset+i*4,0xAB000000+b*256+i,4)
    def invoke(name,args=()):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        for i,v in enumerate(args):c.r[4+i]=v
        c.run(S[name],0xFFFFFFFF,max_steps=100000)
        return c.r[2]
    invoke('reset_native_word_banks');invoke('reset_native_vectors')
    for b,offset in enumerate(support.OFFSETS):
        for i in range(64):assert c.get(state+40+(b*64+i)*4,4)==0xAB000000+b*256+(i&15)
    assert c.get(state+40+len(support.OFFSETS)*256,4)==0x57424132
    cases=0
    def bank_address(offset,index):
        if offset==0x5C:return S['conker_native_vectors']+48+index*4
        if offset==0x11C:return S['conker_native_vectors']+304+index*4
        return state+40+(support.OFFSETS.index(offset)*64+index)*4
    for offset in support.OFFSETS:
        for index in (0,1,15,16,31,32,63):
            old=[c.get(resource+o,4) for o in support.OFFSETS]
            ranking_before=[c.get(resource+0x15B4+i*4,4) for i in range(64)]
            value=0xBC000000+offset+index
            invoke('vector_store_effective',(resource+offset+index*4,value,offset))
            assert c.get(bank_address(offset,index),4)==value
            assert invoke('vector_read_effective',(resource+offset+index*4,offset))==value
            invoke('vector_vm_store',(resource+offset,index,value+1))
            assert invoke('vector_vm_read',(resource+offset,index))==value+1
            if index<16:assert c.get(resource+offset+index*4,4)==value+1
            else:assert [c.get(resource+o,4) for o in support.OFFSETS]==old
            if offset==0x1574:assert [c.get(resource+0x15B4+i*4,4) for i in range(64)]==ranking_before
            cases+=1
    # Every emitted transfer preserves the retail register effect, even when
    # its address lives in a saved register or RA is being used as data.
    wrappers=0
    for pc,(offset,op) in support.sites.items():
        suffixes=('_taken',) if pc in support.delays and support.a.word(pc-4)>>26>=20 else ('_fall','_taken') if pc in support.delays else ('',)
        w=support.a.word(pc);rs=w>>21&31;rt=w>>16&31;imm=w&65535;imm-=65536 if imm&32768 else 0
        for suffix in suffixes:
            for index in (1,16,63):
                c.r=[0]+[0x12560000+i for i in range(1,32)];c.r[29]=0x80700000
                c.r[rs]=resource+offset+index*4-imm
                before=c.r[:];hi,lo=c.hi,c.lo
                name=f'conker_word_site_{pc:08X}{suffix}'
                expected=before[:]
                if op==35:expected[rt]=c.get(bank_address(offset,index),4)
                c.run(S[name],S[name+'_end'],max_steps=20000)
                assert c.r==expected,(hex(pc),index,suffix,[(i,hex(a),hex(b)) for i,(a,b) in enumerate(zip(c.r,expected)) if a!=b])
                assert (c.hi,c.lo)==(hi,lo)
                if op==43:assert c.get(bank_address(offset,index),4)==before[rt]
                wrappers+=1
    branches=0
    for delay,pc in support.delays.items():
        w=support.a.word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31
        imm=w&65535;imm-=65536 if imm&32768 else 0
        target=pc+4+imm*4;off,dop=support.sites[delay];dw=support.a.word(delay)
        drs=dw>>21&31;drt=dw>>16&31;di=dw&65535;di-=65536 if di&32768 else 0
        for taken in ((True,) if rs==rt and op in (4,20) else (False,True)):
            c.r=[0]+[0x12560000+i for i in range(1,32)];c.r[29]=0x80700000
            c.r[drs]=resource+off+63*4-di
            # No delay-address register is also a branch condition operand.
            assert drs not in (rs,rt) or rt==0 and drs!=rs
            if op in (4,20):
                if rt==0:c.r[rs]=0 if taken else 0x1234
                else:c.r[rs]=0x1234;c.r[rt]=0x1234 if taken else 0x4567
            elif op in (5,21):
                if rt==0:c.r[rs]=0x1234 if taken else 0
                else:c.r[rs]=0x1234;c.r[rt]=0x4567 if taken else 0x1234
            elif op in (7,23):c.r[rs]=1 if taken else 0
            elif op==1 and rt==1:c.r[rs]=0 if taken else 0xFFFFFFFF
            else:raise AssertionError(hex(w))
            c.r[0]=0;before=c.r[:];hi,lo=c.hi,c.lo
            expected=before[:];execute=taken or op<20
            previous=c.get(bank_address(off,63),4)
            if execute and dop==35:expected[drt]=previous
            stop=S[f'.L{target if taken else pc+8:08X}']
            try:c.run(S[f'.L{pc:08X}'],stop,max_steps=20000)
            except AssertionError as e:raise AssertionError((hex(pc),hex(w),taken,hex(stop),str(e))) from e
            assert c.r==expected,(hex(pc),taken,'branch condition or delay effect')
            assert (c.hi,c.lo)==(hi,lo)
            assert c.get(bank_address(off,63),4)==(before[drt] if execute and dop==43 else previous)
            branches+=1
    invoke('compare_native_word_banks');assert c.get(state+32,4)==0
    # The real navigation initializer used COUNT stores atEB0, overflowing
    # the following node-ID array atEF0 for indices16..63. Execute it, rather
    # than only checking individual stores, with both retail and high counts.
    navigation_cases=[]
    for count in (16,64):
        for nodes in (0,10):
            c.put(0x8008FD8C,count,1);c.put(resource+0x10,count,4)
            c.put(resource+0xEA4,nodes,4)
            for i in range(32):c.put(resource+0xEF0+i*4,0xCCD00000+i,4)
            invoke('func_1508DA1C')
            assert all(c.get(bank_address(0xEB0,i),4)==0xFFFFFFFF for i in range(count))
            assert all(c.get(resource+0xEF0+i*4,4)==0xCCD00000+i for i in range(32))
            assert c.get(resource+0xEA4,4)==nodes
            for o,expected in ((0xF70,0xFFFFFFFF),(0xFF0,0),(0x1070,1),(0x10F0,0xFFFFFFFF),(0x12F4,0)):
                assert all(c.get(resource+o+i*4,4)==expected for i in range(nodes))
            navigation_cases.append(dict(count=count,scene_nodes=nodes,node_ids_preserved=True,node_initialization_preserved=True,callbacks=False))
    # Negative control executes the original routine:64 participant stores
    # overwrite all32 scene IDs despite valid10-node geometry data.
    class RetailNav(Model):
        def word(self,pc):return support.a.word(pc) if 0x1508DA1C<=pc<0x1508DAEC else super().word(pc)
    old=RetailNav(raw);old.allowed=[(0x80000000,0x80800000)]
    old.put(0x800D23B0,resource,4);old.put(resource+0x10,64,4);old.put(resource+0xEA4,10,4)
    for i in range(32):old.put(resource+0xEF0+i*4,0xCCD00000+i,4)
    old.r[29]=0x80700000;old.r[31]=0xFFFFFFFF
    old.run(0x1508DA1C,0xFFFFFFFF,max_steps=100000)
    assert all(old.get(resource+0xEF0+i*4,4)==0xFFFFFFFF for i in range(32))
    c.put(0x8008FD8C,64,1);c.put(resource+0x10,64,4)
    # Detect an uncaptured retail writer rather than synchronize away evidence.
    c.put(resource+0x9C,0xCAFEBABE,4);invoke('compare_native_word_banks')
    assert c.get(state+32,4)==1
    assert c.get(state+36,4)==0x57424131 and c.get(state+40+len(support.OFFSETS)*256,4)==0x57424132
    return dict(banks=len(support.OFFSETS),native_sites=len(support.sites),direct_and_vm_cases=cases,
        compiled_transfer_cases=wrappers,compiled_branch_paths=branches,
        watched1574_timer_does_not_overwrite_ranking=True,
        navigation_initializer_cases=navigation_cases,
        original64_navigation_overrun_reproduced=True,
        neighbour_overruns_prevented=True,missed_writer_detected=True,callbacks=False,
        high_defaults='Repeated finalized16 asset entries; gameplay semantics remain experimental',gameplay_verified=False)
