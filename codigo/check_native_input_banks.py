"""Bounded execution of signed controls and all converted retail transfers."""
import native_input_banks_support as s

def verify(Model,raw,S):
    r=0x80430000;c=Model(raw);p=S['conker_native_input_banks']
    c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.hi=0x11223344;c.lo=0x55667788
    c.put(0x800D23B0,r,4);c.put(0x8008FD8C,64,1);c.put(r,0x2001,4);c.put(r+16,64,4)
    for i in range(0xA0):c.put(r+0x1705+i,(i*13+129)&255,1)
    def invoke(name,args=()):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        for i,v in enumerate(args):c.r[4+i]=v
        c.run(S[name],0xFFFFFFFF,max_steps=30000);return c.r[2]
    invoke('reset_native_word_banks');invoke('reset_native_input_banks')
    address=lambda off,i:p+40+s.OFFSETS.index(off)*64+i
    sign=lambda v:(v-256 if v&128 else v)&0xFFFFFFFF
    direct=0
    for off in s.OFFSETS:
        for i in (0,1,15,16,31,32,48,63):
            for value in (-128,-50,0,50,127,0xABCD):
                before=[c.get(r+0x1705+j,1) for j in range(0xA0)]
                invoke('input_store_effective',(r+off+i,value&0xFFFFFFFF,off))
                assert c.get(address(off,i),1)==value&255
                assert invoke('input_read_effective',(r+off+i,off))==sign(value&255)
                expected=before[:]
                if i<16:expected[off-0x1705+i]=value&255
                assert [c.get(r+0x1705+j,1) for j in range(0xA0)]==expected
                direct+=1
    transfers=0
    for pc,(off,op) in s.sites.items():
        w=s.a.word(pc);rs=w>>21&31;rt=w>>16&31;imm=w&65535;imm-=65536 if imm&32768 else 0
        for i in (1,16,63):
            c.r=[0]+[0xABCDEF00+j for j in range(1,32)];c.r[29]=0x80700000
            c.r[rs]=r+off+i-imm;before=c.r[:];expected=before[:];hi,lo=c.hi,c.lo
            if op==32:expected[rt]=sign(c.get(address(off,i),1))
            name=f'conker_input_site_{pc:08X}'
            c.run(S[name],S[name+'_end'],max_steps=20000)
            assert c.r==expected,(hex(pc),i)
            assert (c.hi,c.lo)==(hi,lo)
            if op==40:assert c.get(address(off,i),1)==before[rt]&255
            transfers+=1
    branches=0
    for delay,pc in s.delays.items():
        w=s.a.word(pc);off,op=s.sites[delay];dw=s.a.word(delay);rs=dw>>21&31;rt=dw>>16&31
        di=dw&65535;di-=65536 if di&32768 else 0
        c.r=[0]+[0xABCDEF00+j for j in range(1,32)];c.r[29]=0x80700000;c.r[rs]=r+off+63-di
        before=c.r[:];seen=[]
        if w>>26==3:
            # Stub only the original callee; require the zero-byte store to
            # have completed BEFORE it observes the array, then return.
            callpc=S[f'conker_input_site_{delay:08X}_end']
            callword=c.word(callpc);assert callword>>26==3
            target=((callpc+4)&0xF0000000)|((callword&0x3FFFFFF)<<2)
            def callee(cpu):
                assert cpu.get(address(off,63),1)==0;seen.append(True)
            c.callbacks[target]=callee
            stop=S[f'.L{pc+8:08X}']
        else:
            imm=w&65535;imm-=65536 if imm&32768 else 0
            stop=S[f'.L{pc+4+imm*4:08X}']
        c.run(S[f'.L{pc:08X}'],stop,max_steps=20000)
        assert c.get(address(off,63),1)==before[rt]&255
        assert c.r[:31]==before[:31]
        if w>>26==3:assert seen==[True]
        else:assert c.r[31]==before[31]
        c.callbacks.clear();branches+=1
    invoke('compare_native_input_banks');assert c.get(p+32,4)==0
    c.put(r+0x1705,0x7B,1);invoke('compare_native_input_banks');assert c.get(p+32,4)==1
    assert c.get(p+36,4)==0x494E4131 and c.get(p+296,4)==0x494E4132
    # Original byte writes alias the next axis and the later event records.
    assert 0x1705+16==0x1715 and 0x1735+63==0x1774
    return dict(direct_cases=direct,compiled_transfers=transfers,compiled_delay_paths=branches,
                signed_loads=True,byte_only_mirrors=True,adjacent_event_records_preserved=True,
                missed_writer_detected=True,callee_stub='Only150ADA68 in delay ordering fixture',
                gameplay_verified=False)
