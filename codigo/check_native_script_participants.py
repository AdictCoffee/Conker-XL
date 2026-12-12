"""Prove independent script participant banks and preserve neighbouring code."""
import native_actor_pool_support as a
import native_script_participant_support as banks

def verify(Model,raw,S):
    audit=banks.audit();r=0x80430000;p=S['conker_native_script_participants']
    class Retail(Model):
        def word(self,pc):return a.word(pc) if 0x150ADEE4<=pc<=0x150ADEF0 else super().word(pc)
    #2310's entry16 lands on the first word of the2350 code payload.
    old=Retail(raw);old.allowed=[(0x80000000,0x80800000)]
    old.put(r+0x2350,0x1FBF8600,4);old.r[7]=r+0x2310;old.r[12]=16;old.r[10]=20
    old.run(0x150ADEE4,0x150ADBC4)
    assert old.get(r+0x2350,4)==20
    c=Model(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.hi=0x11223344;c.lo=0x55667788
    def invoke(name,args=()):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xffffffff
        for i,v in enumerate(args):c.r[4+i]=v
        c.run(S[name],0xffffffff,max_steps=60000)
        assert c.r[29]==0x80700000
        return c.r[2]
    c.put(0x800D23B0,r,4);c.put(0x8008FD8C,64,1);c.put(r,0x203f,4);c.put(r+16,64,4)
    c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1)
    for off in range(0x2090,0x2598,4):c.put(r+off,0xAABBCCDD,4)
    for b,off in enumerate(banks.OFFSETS):
        for i in range(16):c.put(r+off+i*4,(b+1)*100+i,4)
    neighbours={off:c.get(r+off,4) for off in range(0x2090,0x2598,4) if not 0x2110<=off<0x2350}
    # Initialization copies only the legitimate16 entries. Extra target and
    # weapon selector entries must start with retail's -1 sentinel, not zero.
    for b,off in enumerate(banks.OFFSETS):
        assert invoke('vector_vm_read',(r+off,3))==(b+1)*100+3
        default=0xFFFFFFFF if off in (0x2110,0x2190,0x2250) else 0
        assert invoke('vector_vm_read',(r+off,63))==default
    cases=0
    for i in range(64):
        for b,off in enumerate(banks.OFFSETS):
            value=(b+1)*1000+i
            invoke('vector_vm_store',(r+off,i,value))
            assert invoke('vector_vm_read',(r+off,i))==value
            assert c.get(p+32+(b*64+i)*4,4)==value
            if i<16:assert c.get(r+off+i*4,4)==value
            assert all(c.get(r+off,4)==v for off,v in neighbours.items())
            cases+=1
    # Full interleaved writes cannot alias another bank or the code payload.
    for i in range(64):
        for b,off in enumerate(banks.OFFSETS):assert invoke('vector_vm_read',(r+off,i))==(b+1)*1000+i
    for count,mode in ((16,2),(64,1)):
        c.put(0x8008FD8C,count,1);c.put(r+16,count,4);c.put(0x80410042,mode,1)
        stores=c.get(p+20,4)
        invoke('vector_vm_store',(r+0x2250,2,0x99))
        assert c.get(r+0x2258,4)==0x99 and c.get(p+20,4)==stores
        assert invoke('vector_vm_read',(r+0x2250,2))==0x99
    c.put(0x8008FD8C,64,1);c.put(r+16,64,4);c.put(0x80410042,2,1)
    c.put(S['conker_native_spawn_table64']+8,0,4)
    invoke('native_spawn_table_expand',(16,))
    assert c.get(p+12,4)==0
    assert invoke('vector_vm_read',(r+0x2250,2))==0x99
    assert invoke('vector_vm_read',(r+0x2250,63))==0xFFFFFFFF
    assert c.get(p+16,4)==2
    assert c.get(p+28,4)==0x53504131 and c.get(p+2336,4)==0x53504132
    # Excluded map tables and payload keep their retail VM path as well.
    for off,index in ((0x2090,3),(0x20D0,15),(0x2350,19),(0x2430,7),(0x2450,7)):
        before=c.get(p+20,4);invoke('vector_vm_store',(r+off,index,0x42))
        assert c.get(r+off+index*4,4)==0x42 and c.get(p+20,4)==before
        assert invoke('vector_vm_read',(r+off,index))==0x42
    return dict(result='PASSED',participant_offsets=list(map(hex,banks.OFFSETS)),compiled_cases=cases,
        retail2310_overwrites2350_reproduced=True,neighbouring_code_and_map_tables_preserved=True,
        low16_compatibility=True,independent_banks=True,extra_sentinel_defaults=True,
        reused_resource_reinitialized=True,retail16_and_other_modes=True,callbacks=False,gameplay_verified=False)
