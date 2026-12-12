"""Exercise the compiled area-damage candidate scan and its one-based end.

Stops at the first eligible candidate, before geometric and damage services.
This proves reachability, not the amount of damage during gameplay.
"""
import struct

def verify(Model,raw,S):
    pool=S['conker_native_actor_pool'];sp=0x80700000
    boundary=S['.L1505C9E4']-0x81000000
    assert struct.unpack_from('>I',raw,boundary)[0]==0x240B004E
    old=bytearray(raw);struct.pack_into('>I',old,boundary,0x240B001A)
    class CandidateReached(Exception):pass
    class Scan(Model):
        def word(self,pc):
            if pc==S['.L1505CA54']:raise CandidateReached()
            return super().word(pc)
    def run(code,target=None,hp=6,kind=31):
        c=Scan(code);c.hi=c.lo=0;c.allowed=[(0x80000000,0x80800000),(pool,pool+78*812)]
        c.r[29]=sp;c.r[20]=pool+812;c.r[19]=1
        c.put(sp+0x184,0,4) # no excluded one-based actor
        if target is not None:
            c.put(pool+target*812,kind,4);c.put(pool+target*812+0x1CA,hp,1)
        c.run(S['.L1505C9E4'],S['.L1505C9E8'],max_steps=2)
        c.put(sp+0x178,c.r[11],4)
        reached=False
        try:c.run(S['.L1505CA30'],S['.L1505CF4C'],max_steps=5000)
        except CandidateReached:reached=True
        rows=[(p-pool)//812 for p,n in c.reads if n==4 and pool<=p<pool+78*812 and (p-pool)%812==0]
        assert all(0<=i<77 for i in rows)
        return reached,rows,c
    reached,rows,c=run(raw)
    assert not reached and rows==list(range(77)) and not c.writes
    baseline_missing=[]
    for i in range(77):
        before,_,_=run(old,i);after,rows,c=run(raw,i)
        assert after and c.r[16]==pool+i*812 and rows[-1]==i
        if not before:baseline_missing.append(i)
    assert baseline_missing==list(range(25,77))
    for i in (0,24,25,32,51,63,76):
        reached,rows,_=run(raw,i,hp=0)
        assert not reached and rows==list(range(77))
    return dict(result='PASSED',eligible_actor_cases=77,empty_and_zero_health_scans=8,
        baseline_missing_indices=baseline_missing,one_based_terminal=78,
        usable_rows=77,sentinel_not_read=True,callbacks=False,
        limitation='Real compiled candidate selection; geometry, health changes and player attacks require live validation.')
