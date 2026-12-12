# Adapted from v55 for224; see raptor128-regression-provenance.json
"""Execute the compiled weapon rearm and verify scoped memory changes."""
def verify(Model,raw,S):
    r=0x80420000;p=0x80440000;state=0x80450000;sp=0x80700000
    def setup(mode=2,n=224):
        c=Model(raw);c.hi=123;c.lo=456
        c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
        c.r[29]=sp;c.r[31]=0xFFFFFFFF
        c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1)
        c.put(0x8008FD8C,n,1);c.put(0x800D23B0,r,4)
        c.put(r,0x2000,4);c.put(r+16,n,4);c.put(r+0xEA4,10,4)
        c.put(0x800DBEF0,10,4);c.put(0x800DBEF4,p,4)
        for i in range(10):
            o=p+i*160;s=state+i*16
            c.put(r+0xEF0+i*4,0x3006+i if i<8 else 0x3004+i-8,4)
            c.put(r+0x1174+i*4,0x41 if i<8 else 0x8AE,4)
            c.put(r+0x11F4+i*4,6,4);c.put(r+0x1070+i*4,240,4)
            c.put(o+0x72,6+i if i<8 else 4+i-8,1)
            c.put(o+0x54,0x6B if i<8 else 0x6E,2)
            c.put(o+0x7C,s,4);c.put(o+0x6E,1,1)
            c.put(s+4,3,2);c.put(s+12,0x3FFFFFF8,4)
        c.writes=[];return c
    def run(c):c.run(S['native_raptor_instant_weapons'],0xFFFFFFFF,max_steps=20000)
    c=setup();run(c)
    for i in range(10):
        o=p+i*160;s=state+i*16
        assert c.get(r+0x1070+i*4,4)==(0 if i<8 else 240)
        assert c.get(o+0x6E,1)==(0 if i<8 else 1)
        assert c.get(s+4,2)==(2 if i<8 else 3)
        assert [c.get(o+x,4) for x in (0x2C,0x30,0x34)]==([0x3FFFFFF8]*3 if i<8 else [0]*3)
    allowed={(r+0x1070+i*4,4) for i in range(8)}
    allowed|={(p+i*160+x,4) for i in range(8) for x in (0x2C,0x30,0x34)}
    allowed|={(p+i*160+0x6E,1) for i in range(8)}|{(state+i*16+4,2) for i in range(8)}
    telemetry=S['conker_native_instant_weapons']
    assert all((at,n) in allowed or telemetry<=at<telemetry+28 or sp-256<=at<sp for at,n in c.writes)
    assert c.get(telemetry+12,4)==8
    run(c);assert c.get(telemetry+12,4)==8 # already available; no repeat reset
    for mode,n in ((0,64),(1,64),(2,16),(2,225)):
        c=setup(mode,n);run(c);assert c.get(r+0x1070,4)==240
        assert not any(at>=r and at<state+160 for at,size in c.writes)
    for field,value,size in ((r+0xEF0,0x4006,4),(r+0x1174,0x8AE,4),(r+0x11F4,0,4),
                             (r+0x1070,0xFFFFFFFF,4),(p+0x7C,0,4),(state+12,0,4)):
        c=setup();c.put(field,value,size);run(c)
        assert c.get(r+0x1070,4)==(0xFFFFFFFF if field==r+0x1070 else 240)
    # Integer-only wrapper preserves live registers and replays its displaced RA load.
    c=setup();c.r=[0]+[0x12340000+i*64 for i in range(1,32)];c.r[29]=sp
    c.put(sp+0x4C,0xABCD1234,4);before=c.r[:];hi,lo=c.hi,c.lo
    c.run(S['conker_roster64_site_1508E694'],S['conker_roster64_end_1508E694'],max_steps=20000)
    before[31]=0xABCD1234
    assert c.r==before and (c.hi,c.lo)==(hi,lo),dict(registers=[(i,hex(a),hex(b)) for i,(a,b) in enumerate(zip(before,c.r)) if a!=b],hilo=(c.hi,c.lo,hi,lo))
    return dict(result='PASSED',weapon_points=8,cooldown_after_pickup=0,
        pickup_phase='ready',scale_restored=True,bonus_timers_unchanged=True,
        no_repeated_reset=True,mode_and_capacity_guards=4,invalid_point_guards=6,
        wrapper_registers_preserved=True,live_gameplay_pending=True)
