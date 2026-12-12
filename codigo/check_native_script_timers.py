"""Execute captured retail heap-header overrun and compiled timer isolation."""
import native_actor_pool_support as a
def verify(Model,raw,S):
    r=0x80430000;p=S['conker_native_script_timers'];h=r+0x25b4
    class Retail(Model):
        def word(self,pc):return a.word(pc) if 0x150ADEE4<=pc<=0x150ADEF0 else super().word(pc)
    old=Retail(raw);old.allowed=[(0x80000000,0x80800000)]
    for index in (23,24):
        old.put(h+(index-23)*4,0x80500000,4)
        old.r[7]=r+0x2558;old.r[12]=index;old.r[10]=0
        old.run(0x150ADEE4,0x150ADBC4)
        assert old.get(h+(index-23)*4,4)==0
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
    for i in range(0x110):c.put(r+0x2598+i,0xab,1)
    c.put(h,0x80500000,4);c.put(h+4,0x80420000,4)
    neighbours=[c.get(r+0x2598+i,1) for i in range(0x110)]
    for b in range(2):
        for i in range(16):c.put(r+0x2518+b*64+i*4,0,4)
    cases=0
    for i in range(64):
        for b in range(2):
            base=r+0x2518+b*64;value=(i+1)*20+b
            invoke('vector_vm_store',(base,i,value))
            assert invoke('vector_vm_read',(base,i))==value
            assert c.get(p+32+(b*64+i)*4,4)==value
            if i<16:assert c.get(base+i*4,4)==value
            assert [c.get(r+0x2598+j,1) for j in range(0x110)]==neighbours
            cases+=1
    # A decrement and zero/reset for the two offending participants must not
    # change either link, nor alias timerA23 with timerB7.
    for i in (23,24):
        invoke('vector_vm_store',(r+0x2558,i,0xffffffff))
        invoke('vector_vm_store',(r+0x2558,i,0))
    assert c.get(h,4)==0x80500000 and c.get(h+4,4)==0x80420000
    assert invoke('vector_vm_read',(r+0x2518,23))==480
    assert invoke('vector_vm_read',(r+0x2558,7))==161
    assert c.get(p+28,4)==0x53434131 and c.get(p+544,4)==0x53434132
    for count,mode in ((16,2),(64,1)):
        c.put(0x8008FD8C,count,1);c.put(r+16,count,4);c.put(0x80410042,mode,1)
        before=c.get(p+20,4)
        invoke('vector_vm_store',(r+0x2558,2,0x99))
        assert c.get(r+0x2560,4)==0x99 and c.get(p+20,4)==before
        assert invoke('vector_vm_read',(r+0x2558,2))==0x99
    c.put(0x8008FD8C,64,1);c.put(r+16,64,4);c.put(0x80410042,2,1)
    c.put(S['conker_native_spawn_table64']+8,0,4)
    invoke('native_spawn_table_expand',(16,))
    assert c.get(p+12,4)==0
    assert invoke('vector_vm_read',(r+0x2558,2))==0x99
    assert invoke('vector_vm_read',(r+0x2558,23))==0
    assert c.get(p+16,4)==2
    return dict(retail_heap_header_overrun=[23,24],compiled_timer_cases=cases,
                neighbour_and_heap_links_preserved=True,independent_timer_banks=True,
                reused_resource_reinitialized=True,retail16_and_other_modes=True,
                callbacks=False,gameplay_verified=False)
