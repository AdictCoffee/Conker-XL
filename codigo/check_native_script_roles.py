"""Reproduce the captured VM overrun; execute compiled isolation and fallback."""
import native_actor_pool_support as a

def verify(Model,raw,S):
    r=0x80430000;p=S['conker_native_script_roles']
    class Retail(Model):
        def word(self,pc):
            return a.word(pc) if 0x150ADEE4<=pc<=0x150ADEF0 else super().word(pc)
    old=Retail(raw);old.allowed=[(0x80000000,0x80800000)]
    for index,value in ((22,4),(23,29)):
        old.put(r+0x1ee4+index*4,value,4)
        old.r[7]=r+0x1ee4;old.r[12]=index;old.r[10]=0
        old.run(0x150ADEE4,0x150ADBC4)
        assert old.get(r+0x1ee4+index*4,4)==0
    assert r+0x1ee4+22*4==r+0x1f3c
    c=Model(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.hi=0x11223344;c.lo=0x55667788
    c.put(0x800D23B0,r,4);c.put(0x8008FD8C,64,1)
    c.put(r,0x203f,4);c.put(r+16,64,4)
    c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1)
    def invoke(name,args=()):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xffffffff
        for i,v in enumerate(args):c.r[4+i]=v
        c.run(S[name],0xffffffff,max_steps=20000)
        assert c.r[29]==0x80700000
        return c.r[2]
    for i in range(16):c.put(r+0x1ee4+i*4,i&3,4)
    for i in range(0x100):c.put(r+0x1f24+i,0xAB,1)
    c.put(r+0x1f3c,4,4);c.put(r+0x1f40,29,4)
    neighbour=[c.get(r+0x1f24+i,1) for i in range(0x100)]
    cases=0
    for i in range(64):
        invoke('vector_vm_store',(r+0x1ee4,i,i&3))
        assert invoke('vector_vm_read',(r+0x1ee4,i))==i&3
        assert c.get(p+32+i*4,4)==i&3
        assert [c.get(r+0x1f24+j,1) for j in range(0x100)]==neighbour
        if i<16:assert c.get(r+0x1ee4+i*4,4)==i&3
        cases+=1
    assert [invoke('vector_vm_read',(r+0x1f3c,i)) for i in (0,1)]==[4,29]
    assert c.get(p+28,4)==0x53524131 and c.get(p+288,4)==0x53524132
    assert c.get(p+20,4)==c.get(p+24,4)==64
    # Other modes and retail16 keep their original memory path.
    for count,mode in ((16,2),(64,1)):
        c.put(0x8008FD8C,count,1);c.put(r+16,count,4);c.put(0x80410042,mode,1)
        stores=c.get(p+20,4)
        invoke('vector_vm_store',(r+0x1ee4,2,0x99))
        assert c.get(r+0x1eec,4)==0x99 and c.get(p+20,4)==stores
        assert invoke('vector_vm_read',(r+0x1ee4,2))==0x99
    # Reused address invalidates through the actual constructor helper.
    c.put(0x8008FD8C,64,1);c.put(r+16,64,4);c.put(0x80410042,2,1)
    c.put(S['conker_native_spawn_table64']+8,0,4)
    invoke('native_spawn_table_expand',(16,))
    assert c.get(p+12,4)==0
    assert invoke('vector_vm_read',(r+0x1ee4,2))==0x99
    assert invoke('vector_vm_read',(r+0x1ee4,22))==0
    assert c.get(p+16,4)==2
    return dict(retail_overrun_reproduced=[22,23],compiled_role_cases=cases,
                neighbouring_actions_preserved=[4,29],retail16_and_other_modes=True,
                reused_resource_reinitialized=True,callbacks=False,gameplay_verified=False)
