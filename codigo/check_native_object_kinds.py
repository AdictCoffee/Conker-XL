"""Test compiled native and VM kind overrides at participant indices0..63."""
import native_object_kind_support as support

def verify(Model,raw,S):
    r=0x80430000;p=S['conker_native_object_kinds']
    c=Model(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.hi=0x11223344;c.lo=0x55667788
    c.put(0x800D23B0,r,4);c.put(0x8008FD8C,64,1);c.put(r,0x203F,4);c.put(r+16,64,4)
    c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1)
    c.put(r+0xEA4,10,4)
    for i in range(32):c.put(r+0xFF0+i*4,0x100+i,4)
    for i in range(32):c.put(r+0x1070+i*4,0xBB00+i,4)
    def invoke(name,args=()):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        for i,v in enumerate(args):c.r[4+i]=v
        c.run(S[name],0xFFFFFFFF,max_steps=30000)
        assert c.r[29]==0x80700000
        return c.r[2]
    for i in range(32):assert invoke('vector_vm_read',(r+0xFF0,i))==0x100+i
    assert invoke('vector_vm_read',(r+0xFF0,63))==0
    neighbours=[c.get(r+0x1070+i*4,4) for i in range(32)]
    cases=0
    for i in range(64):
        address=r+0xFF0+i*4
        invoke('vector_vm_store',(r+0xFF0,i,1111+i))
        assert invoke('native_kind_read_effective',(address,))==1111+i
        invoke('native_kind_store_effective',(address,38+i))
        assert invoke('vector_vm_read',(r+0xFF0,i))==38+i
        assert c.get(p+32+i*4,4)==38+i
        if i<32:assert c.get(address,4)==38+i
        assert [c.get(r+0x1070+j*4,4) for j in range(32)]==neighbours
        assert c.get(r+0xEA4,4)==10
        cases+=1
    wrappers=0
    for pc,op in support.sites.items():
        for suffix in (('_fall','_taken') if pc==0x1508DD38 else ('',)):
            for i in (0,31,32,45,63):
                # Run actual emitted save/call/restore; no callback substitutes.
                address=r+0xFF0+i*4;w=support.a.word(pc);rs=w>>21&31;rt=w>>16&31
                imm=(w&65535)-(65536 if w&32768 else 0)
                c.r=[0]+[0x12340000+j for j in range(1,32)];c.r[29]=0x80700000
                c.r[rs]=(address-imm)&0xFFFFFFFF
                before=c.r[:];hi,lo=c.hi,c.lo
                name=f'conker_kind_site_{pc:08X}{suffix}'
                c.run(S[name],S[name+'_end'],max_steps=30000)
                if op==35:before[rt]=c.get(p+32+i*4,4)
                else:assert c.get(p+32+i*4,4)==before[rt]
                assert c.r==before and (c.hi,c.lo)==(hi,lo),(hex(pc),suffix,i)
                assert [c.get(r+0x1070+j*4,4) for j in range(32)]==neighbours
                wrappers+=1
    for taken in (False,True):
        c.r=[0]+[0x12340000+j for j in range(1,32)];c.r[29]=0x80700000
        c.r[1]=int(taken);c.r[10]=r+0xFF0+45*4
        before=c.r[:];before[16]=c.get(p+32+45*4,4)
        stop=S[f'conker_kind_continuation_{0x1508DD44 if taken else 0x1508DD3C:08X}']
        c.run(S['conker_kind_branch_1508DD34'],stop,max_steps=30000)
        assert c.r==before
    assert c.get(p+28,4)==0x4F4B4131 and c.get(p+288,4)==0x4F4B4132
    for count,mode in ((16,2),(64,1)):
        c.put(0x8008FD8C,count,1);c.put(r+16,count,4);c.put(0x80410042,mode,1)
        before=c.get(p+20,4);invoke('native_kind_store_effective',(r+0xFF8,0x99))
        assert c.get(r+0xFF8,4)==0x99 and c.get(p+20,4)==before
        assert invoke('vector_vm_read',(r+0xFF0,2))==0x99
    c.put(0x8008FD8C,64,1);c.put(r+16,64,4);c.put(0x80410042,2,1)
    c.put(S['conker_native_spawn_table64']+8,0,4);invoke('native_spawn_table_expand',(16,))
    assert c.get(p+12,4)==0
    assert invoke('vector_vm_read',(r+0xFF0,2))==0x99
    assert invoke('vector_vm_read',(r+0xFF0,63))==0
    return dict(result='PASSED',compiled_cross_native_vm_cases=cases,compiled_wrapper_cases=wrappers,
        original32_and_object_count_preserved=True,neighbour1070_preserved=True,
        wrapper_gprs_sp_hi_lo_preserved=True,original_branch_outcomes_executed=True,reused_resource_reinitialized=True,
        retail16_and_other_modes=True,callbacks=False,gameplay_verified=False)
