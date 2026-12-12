"""Resolve every live participant tag through the compiled unrolled search."""
from pathlib import Path
import struct

def verify(Model,raw,S):
    R=Path(__file__).resolve().parent;pool=S['conker_native_actor_pool']
    boundary=S['.L15083EE8']-0x81000000
    assert struct.unpack_from('>I',raw,boundary)[0]==0x2405004E
    # Counterfactual is the exact v49 instruction, retaining all other code.
    old=bytearray(raw);struct.pack_into('>I',old,boundary,0x2405001A)
    captured=(R/'native-roster64-v49-goal100-auto1-later-mod.bin').read_bytes()
    start=captured.index(b'AP25\0\0\0\1')+32
    image=captured[start:start+78*812]
    def setup(code):
        c=Model(code);c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
        c.hi=0x11223344;c.lo=0x55667788
        return c
    def invoke(c,name,tag):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF;c.r[4]=tag
        c.hi=0x11223344;c.lo=0x55667788
        saved=c.r[16:24];c.run(S[name],0xFFFFFFFF,max_steps=8000)
        assert c.r[29]==0x80700000 and c.r[16:24]==saved
        if name=='func_15083E90':assert c.hi==0x11223344 and c.lo==0x55667788
        return c.r[2]
    before=setup(old);after=setup(raw)
    for c in (before,after):
        for i,v in enumerate(image):c.put(pool+i,v,1)
    baseline_missing=[];captured_cases=0
    for index in range(64):
        tag=image[index*812+0x3B];assert tag and int.from_bytes(image[index*812:index*812+4],'big')
        if invoke(before,'func_15083E90',tag)!=pool+index*812:baseline_missing.append(index)
        assert invoke(after,'func_15083E90',tag)==pool+index*812
        assert invoke(after,'func_15083FB0',tag)==index
        captured_cases+=2
    assert baseline_missing==list(range(26,64))
    #77 usable actors, explicit zero-kind sentinel77, absent/zero/byte args.
    c=setup(raw)
    tags=[(i*37)%251+1 for i in range(77)];assert len(set(tags))==77
    for i,tag in enumerate(tags):
        c.put(pool+i*812,1,4);c.put(pool+i*812+0x3B,tag,1)
    c.put(pool+77*812,0,4);c.put(pool+77*812+0x3B,254,1)
    for index,tag in enumerate(tags):
        assert invoke(c,'func_15083E90',tag)==pool+index*812
        assert invoke(c,'func_15083FB0',tag)==index
    for tag in (0,254,255):
        assert invoke(c,'func_15083E90',tag)==0
        assert invoke(c,'func_15083FB0',tag)==0xFFFFFFFF
    assert invoke(c,'func_15083E90',tags[63]+256)==pool+63*812
    actor_reads=[(p,n) for p,n in c.reads if pool<=p<pool+80*812]
    assert all(p+n<=pool+78*812 for p,n in actor_reads)
    assert not any(p>=pool+77*812 and (p-pool)%812==0x3B for p,n in actor_reads)
    return dict(result='PASSED',captured_actor_cases=captured_cases,synthetic_pointer_and_index_cases=154,
                baseline_missing_indices=baseline_missing,usable_actors=77,unrolled_bound_including_sentinel=78,
                sentinel_tag_rejected=True,no_reads_beyond_allocation=True,callbacks=False,
                callee_saved_sp_preserved=True,pointer_lookup_hi_lo_preserved=True,
                limitation='Compiled identity resolver and sibling index lookup; live damage, target selection and scoring still need gameplay validation.')
