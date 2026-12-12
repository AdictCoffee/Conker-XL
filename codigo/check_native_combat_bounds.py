"""Exercise compiled actor traversal beyond25; gameplay remains a live test.

Floating point is modeled only for the reviewed collision geometry. The
collision-response service itself is an explicit callback, not simulated.
"""
import struct,math

def verify(Model,raw,S):
    class Geometry(Model):
        def __init__(self,code):
            super().__init__(code);self.f=[0]*32;self.fp_condition=False
        def simple(self,w):
            op=w>>26;rs=w>>21&31;rt=w>>16&31;fs=w>>11&31;fd=w>>6&31;fn=w&63
            imm=w&65535;si=imm-65536 if imm&32768 else imm
            if op in (49,53):
                self.f[rt]=self.get((self.r[rs]+si)&0xffffffff,4)
                if op==53:self.f[rt+1]=self.get((self.r[rs]+si+4)&0xffffffff,4)
            elif op in (57,61):
                self.store((self.r[rs]+si)&0xffffffff,self.f[rt],4)
                if op==61:self.store((self.r[rs]+si+4)&0xffffffff,self.f[rt+1],4)
            elif op==17 and rs==4:self.f[fs]=self.r[rt]
            elif op==17 and rs==0:self.r[rt]=self.f[fs]
            elif op==17 and rs==20 and fn==32:
                v=self.f[fs];self.f[fd]=bits(v-0x100000000 if v&0x80000000 else v)
            elif op==17 and rs==16:
                x,y=value(self.f[fs]),value(self.f[rt])
                if fn in (0,1,2,3,4,5,6,7):
                    z={0:lambda:x+y,1:lambda:x-y,2:lambda:x*y,3:lambda:x/y,
                       4:lambda:math.sqrt(x),5:lambda:abs(x),6:lambda:x,7:lambda:-x}[fn]()
                    self.f[fd]=bits(z)
                elif fn in (50,60,62):self.fp_condition={50:x==y,60:x<y,62:x<=y}[fn]
                else:raise AssertionError(('Unmodeled FP operation',hex(w)))
            else:super().simple(w)
    def bits(v):return struct.unpack('>I',struct.pack('>f',v))[0]
    def value(v):return struct.unpack('>f',struct.pack('>I',v))[0]
    pool=S['conker_native_actor_pool']
    def call_target(pc):
        at=S[f'.L{pc:08X}'];w=struct.unpack_from('>I',raw,at-0x81000000)[0]
        assert w>>26==3
        return (at+4)&0xf0000000 | (w&0x3ffffff)<<2
    def setup():
        c=Geometry(raw);c.hi=c.lo=0;c.r[29]=0x80700000;c.r[31]=0xffffffff
        c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
        return c
    # Empty-contact skip path visits every actor and respects the sentinel.
    c=setup();c.r[17]=0;c.r[16]=pool;c.r[21]=77
    c.run(S['.L1505D82C'],S['.L1505DAA0'],max_steps=6000)
    visited=[(p-pool)//812 for p,n in c.reads if n==4 and pool<=p<pool+78*812 and (p-pool)%812==0]
    assert visited==list(range(77)) and c.r[17]==77
    c=setup();c.r[16]=pool;c.r[3]=c.r[8]=0
    c.run(S['.L150381E8'],S['.L150383F8'],max_steps=6000)
    visited=[(p-pool)//812 for p,n in c.reads if n==4 and pool<=p<pool+78*812 and (p-pool)%812==0]
    assert visited==list(range(77)) and c.r[8]==77
    c=setup();c.r[21]=pool;c.r[22]=812;c.r[17]=0
    c.run(S['.L1505DB70'],S['.L1505DD64'],max_steps=8000)
    visited=[(p-pool)//812 for p,n in c.reads if n==4 and pool<=p<pool+78*812 and (p-pool)%812==0]
    assert visited==list(range(77)) and c.r[17]==77
    # Source P1 and one eligible high target: the real compiled geometry must
    # call collision response for that target, including its stack argument.
    contacts=[]
    for index in (1,24,25,31,32,51,63,64,76):
        c=setup();source=pool;target=pool+index*812;state=0x80450000
        for a,kind,x in ((source,1,0),(target,31,10)):
            c.put(a,kind,4);c.put(a+0xe4,40,2);c.put(a+0xec,bits(1),4)
            c.put(a+0x14,bits(x),4);c.put(a+0x2fa,1,1);c.put(a+0x31c,state,4)
        captured=[]
        def response(q):
            captured.append((q.r[4],q.r[5],q.get(q.r[29]+0x1c,4)))
            q.r[2]=0
        c.callbacks[S['func_1505D408']]=response;c.r[4]=source;c.r[5]=0
        c.run(S['func_1505D6F0'],0xffffffff,max_steps=18000)
        assert captured==[(source,target,index)],(index,captured)
        assert c.r[29]==0x80700000
        contacts.append(index)
    # Pending hurt/action flags must be processed and cleared for a high bot.
    hurt=[]
    for index in (24,25,32,51,63,76):
        c=setup();a=pool+index*812;state=0x80450000
        c.put(a,31,4);c.put(a+0x31c,state,4);c.put(state+0x1b4,1,1)
        calls=[]
        def reaction(q):calls.append(q.r[4]);q.r[2]=0
        c.callbacks[call_target(0x15063770)]=reaction
        c.run(S['func_150636F0'],0xffffffff,max_steps=10000)
        assert calls==[a] and c.get(state+0x1b4,1)==0
        assert c.r[29]==0x80700000;hurt.append(index)
    # Pointer-index validation must retain a valid actor instead of taking
    # the external-object fallback merely because its index exceeds24.
    guards=[]
    for index in (0,24,25,32,51,63,76,77):
        c=setup();c.r[25]=index;c.r[2]=pool+index*812
        stop=S['.L1506C530'] if index<77 else S['.L1506C510']
        c.run(S['.L1506C500'],stop,max_steps=15)
        assert c.r[16]==pool+index*812;guards.append(index)
    # Script entity lookup and object-link search must find high actors. The
    # matching/check services have explicit deterministic fixture responses.
    searches=[]
    for index in (24,25,32,51,63,64,76):
        c=setup();a=pool+index*812;descriptor=0x80460000
        c.put(a,31,4);c.put(a+0x13f,index,1);c.put(descriptor+8,31,4)
        c.put(c.r[29]+0x34,11,4);c.r[17]=descriptor;c.r[18]=0
        calls=[]
        def match(q):calls.append(q.r[4]);q.r[2]=0
        c.callbacks[call_target(0x150A0694)]=match
        c.run(S['.L150A0674'],S['.L150A09B4'],max_steps=10000)
        assert c.r[2]==0x2000+index and calls==[index],(index,c.r[2],calls)
        c=setup();c.put(a,31,4);args=0x80460000;c.put(args+8,31,4)
        c.r[6]=args;c.r[17]=0x80470000;links=[]
        def link(q):links.append(q.r[5]);q.r[2]=1
        c.callbacks[call_target(0x1509EE38)]=link
        c.run(S['.L1509EE10'],S['.L1509EFDC'],max_steps=10000)
        assert c.r[2]==1 and links==[index],(index,c.r[2],links)
        searches.append(index)
    sweeps=[]
    for index in (24,25,32,51,63,64,76):
        c=setup();a=pool+index*812;c.put(a,31,4);c.put(a+0x1ca,6,1)
        c.r[16]=pool;c.r[17]=0;c.r[18]=c.r[22]=c.r[23]=0xffffffff;c.r[20]=0
        c.r[14]=0;hits=[]
        def sweep(q):hits.append(q.r[5]);q.r[2]=100
        c.callbacks[call_target(0x150E1700)]=sweep
        c.run(S['.L150E165C'],S['.L150E1734'],max_steps=10000)
        assert c.r[18]==index and hits==[0],(index,c.r[18],hits)
        visited=[(p-pool)//812 for p,n in c.reads if n==4 and pool<=p<pool+78*812 and (p-pool)%812==0]
        assert visited==list(range(77));sweeps.append(index)
    return dict(result='PASSED',contact_empty_rows=77,selection_empty_rows=77,
                geometry_candidate_empty_rows=77,collision_targets=contacts,
                pending_reaction_targets=hurt,pointer_guard_indices=guards,
                actor_and_link_search_indices=searches,
                swept_hit_selection_indices=sweeps,
                compiled_geometry=True,explicit_service_callbacks=['1505D408','15063628','150A29C8','15114050','15049440'],
                actual_damage_not_emulated=True,gameplay_verified=False)
