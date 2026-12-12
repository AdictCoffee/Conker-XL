"""Frame selection/restoration and the actual compiled draw-capacity guard."""
def verify(Model,raw,S):
    import native_actor_pool_support as original
    class RetailFrame(Model):
        def word(self,pc):return original.word(pc) if 0x1502C380<=pc<0x1502C3BC else super().word(pc)
    c=RetailFrame(raw);c.hi=c.lo=0;c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000),(0x80E00000,0x80E80100)]
    p=S['conker_native_matrix_pool'];bases=(0x80E00040,0x80E400C0)
    originals=(0x80400000,0x80408000)
    def invoke(name):
        c.r=[0]*32;c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF;c.run(S[name],0xFFFFFFFF,max_steps=2000000)
    def frame():
        c.r=[0]*32;c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF;c.run(0x1502C380,0xFFFFFFFF,max_steps=100)
        invoke('redirect_native_matrix_pool')
    def set_originals(values=originals,cap=500):
        for i,v in enumerate(values):c.put(0x800C3E80+i*4,v,4)
        c.put(0x800C3E7C,cap,2)
    set_originals();cases=0
    for n in (1,16,17,64,16,64,1):
        c.put(0x8008FD8C,n,1)
        for selection in (0,1):
            c.put(0x800BE9C0,selection,1);frame()
            expected=bases if n>16 else originals
            assert [c.get(0x800C3E80+i*4,4) for i in range(2)]==list(expected)
            assert c.get(0x800C3E88,4)==c.get(0x800C3E8C,4)==expected[selection],(n,selection,hex(c.get(0x800C3E88,4)),hex(c.get(0x800C3E8C,4)),hex(expected[selection]))
            assert c.get(0x800C3E7C,2)==(4096 if n>16 else 500)
            cases+=1
    c.put(0x8008FD8C,64,1);set_originals((0x80500000,0x80508000),600);frame()
    assert c.get(p+20,4)==600 and c.get(p+24,4)==0x80500000
    #20 cavemen consume480 matrices. The next24-matrix skeleton fails at
    #retail500;4096 admits all64 plus map objects without removing the guard.
    guard_cases=0
    actor=S['conker_native_actor_pool']
    for limit,used,request,ok in ((500,480,24,False),(4096,480,24,True),(4096,1512,24,True),(4096,4080,16,True),(4096,4080,17,False)):
        c.put(0x800C3E7C,limit,2);c.put(0x800C3E8C,bases[0],4);c.put(0x800C3E88,bases[0]+used*64,4)
        c.put(actor+0x1D4,0xDEADBEEF,4)
        c.r=[0]*32;c.r[2]=request;c.r[16]=actor;c.r[29]=0x80700000
        stop=S['.L1502DCD8'] if ok else S['.L1502DF24']
        c.run(S['.L1502DC98'],stop,max_steps=100)
        assert c.get(actor+0x1D4,4)==(0xDEADBEEF if ok else 0)
        guard_cases+=1
    c.put(0x800BE9C0,0,1);frame()
    c.put(0x800C3E88,bases[0]+1600*64,4);invoke('compare_native_matrix_pool')
    assert c.get(p+48,4)==c.get(p+52,4)==1600 and c.get(p+40,4)==0
    c.put(0x80E800C0,0,4);invoke('compare_native_matrix_pool');assert c.get(p+40,4)==1
    blocked=RetailFrame(raw);blocked.hi=blocked.lo=0;blocked.allowed=c.allowed
    blocked.put(0x80E00000,0xCAFEBABE,4);blocked.r[29]=0x80700000;blocked.r[31]=0xFFFFFFFF
    blocked.run(S['reserve_native_matrix_buffers'],0xFFFFFFFF,max_steps=10000)
    assert blocked.r[2]==0 and blocked.get(0x80E00000,4)==0xCAFEBABE and blocked.get(p+56,4)==0
    assert all((b&0xFFFFFF)==(b&0x1FFFFFFF) for b in bases)
    return dict(frame_cases=cases,draw_guard_cases=guard_cases,retail500_exhaustion_reproduced=True,
                double_buffer_selection=True,legacy_restore=True,scene_reinitialization=True,
                guard_damage_detected=True,occupied_gap_rejected=True,rt64_24bit_addresses=True,
                callbacks=False,gameplay_verified=False)
