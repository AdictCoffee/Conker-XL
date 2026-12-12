"""Execute both actual radar traversal paths up to graphics emission."""
def verify(Model,raw,S):
    c=Model(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.hi=c.lo=0;c.r[29]=0x80700000
    pool=S['conker_native_actor_pool'];events=S['conker_native_event_block']
    # Overview radar: empty rows take the real skip path without FP rendering.
    for i in range(78):c.put(pool+i*812+0x328,0,1)
    c.put(0x8008FD8C,0,1);c.r[17]=0;c.r[18]=pool;c.r[22]=0x8008FD8C;c.r[23]=0xFFFFFFFF
    c.run(S['.L15093504'],S['.L15093790'],max_steps=6000)
    assert c.r[17]==77 and c.r[18]==pool+77*812
    assert [p for p,n in c.reads if n==1 and pool<=p<pool+78*812 and (p-pool)%812==0x328]==[pool+i*812+0x328 for i in range(77)]
    # Local radar: a live high-index raptor must reach the red palette path.
    # Only the draw itself is outside this bounded integer fixture.
    cases=[]
    for index in (51,63):
        c=Model(raw);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
        c.hi=c.lo=0;c.r[29]=0x80700000;c.r[23]=0
        c.put(0x807000B8,0xFFFFFFFF,4);c.put(0x807000A0,0xFFFFFFFF,4)
        c.put(0x8008FD8C,64,1)
        for prop,target in enumerate((0x150859F8,0x15085A10,0x15085A2C,0x15085A48,0x15085A64,0x15085A80,0x15085A9C)):
            c.put(0x8009D9A0+prop*4,target,4)
        a=pool+index*812
        c.put(a,31,4);c.put(a+0x328,1,1);c.put(a+0x1CA,6,1)
        c.put(a+0x31C,0x80450000,4);c.put(0x80450075,0,1)
        c.put(events+4+index*28+8,6,1);c.put(events+4+index*28+9,6,1)
        c.run(S['.L15094234'],S['.L15094370'],max_steps=10000)
        assert c.r[23]==index and c.r[20]==a and c.r[16]==0
        visited=[(p-pool)//812 for p,n in c.reads if n==4 and pool<=p<pool+78*812 and (p-pool)%812==0]
        assert visited==list(range(index+1)),visited
        cases.append(dict(index=index,palette_index=c.r[16],actor_rows_visited=len(visited)))
    allocator=[]
    for index in (0,24,25,51,63,76,77):
        c=Model(raw);c.r[2]=index;c.r[3]=0xFFFFFFFF
        stop=S['.L15083298'] if index==77 else S['.L15082B7C']
        c.run(S['.L15082B64'],stop,max_steps=12)
        assert c.r[2]==(0 if index==77 else index)
        allocator.append(dict(index=index,rejected=index==77))
    return dict(result='PASSED',overview_rows=77,local_raptor_cases=cases,
                allocator_sentinel_cases=allocator,actual_compiled_paths=True,
                callbacks=False,graphics_emission_not_executed=True,gameplay_verified=False)
