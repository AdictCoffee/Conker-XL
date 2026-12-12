"""Real initialization through64, compared with original individual setters."""
from pathlib import Path
import json,hashlib,sys
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
PREFIX='native-roster64' if ROSTER64 else 'native-contact-scan' if CONTACT_SCAN else 'native-event-init'
sys.argv.append('--event-init')
import check_native_events as t
R=Path(__file__).resolve().parent
c=t.c;S=t.symbols;pool=t.pool;active=S['conker_native_active_mask'];kind=S['conker_native_kind']
cases=[]
for count in (0,1,15,16,17,32,64,65,255):
    for selection in (0,1,0x55AA,0xFFFF):
        # First build the untouched retail low16 reference at its old addresses.
        old=t.RetailCPU(b'');old.hi=0x13572468;old.lo=0x24681357
        old.allowed=[(t.e.OLD,t.e.OLD+1868),(0x806FE000,0x80700100),(0x800D2456,0x800D2458),(0x800D2132,0x800D2134)]
        for row,target in enumerate(t.e.tables[0x15085748]['entries']):old.put(0x8009D970+row*4,int(target,16),4)
        for machine in (c,old):
            for addr,value in ((0x80087260,90),(0x80087264,8),(0x8008726C,3),(0x800BE616,0),(0x8008FD8C,count)):machine.put(addr,value,1)
            machine.put(0x8008FDBC,0,2)
            for i in range(64):machine.put(0x80087270+i,i+1,1)
        for i in range(64):c.put(kind+i,i+1,1)
        def old_zero(machine):
            assert machine.r[4:6]==[t.e.OLD,524]
            for i in range(524):machine.store(t.e.OLD+i,0,1)
        old.callbacks[0x100226F0]=old_zero
        t.registers(old);old.r[4:6]=[7,selection];old.run(0x15017300,0xFFFFFFFF,max_steps=10000)
        low=bytes(old.get(t.e.OLD+i,1) for i in range(452))
        tail=bytes(old.get(t.e.OLD+452+i,1) for i in range(72))
        expected=bytearray(1868);expected[:452]=low;expected[1796:]=tail
        # Move the reference tail to its expanded address, then apply untouched
        # original setters individually to high rows. No modified-loop model.
        for i,v in enumerate(expected):old.put(t.e.OLD+i,v,1)
        limit=min(64,max(16,count))
        for index in range(16,min(count,64)):
            for prop,value in ((0,index+1),(5,3),(2,90)):
                t.registers(old);old.r[4:7]=[index,prop,value]
                old.run(0x15085710,0xFFFFFFFF,max_steps=200)
        expected=bytes(old.get(t.e.OLD+i,1) for i in range(1868))
        # NRM unresolved imports share a JAL placeholder. Dispatch precisely
        # by return address, as in the preceding low16 equivalence proof.
        targets=[]
        for pc in (0x15017354,0x15017434):
            at=S[f'.L{pc:08X}'];w=c.word(at);targets.append(((at+4)&0xF0000000)|((w&0x3FFFFFF)<<2))
        def imported(machine):
            if machine.r[31]==S['.L15017354']+8:
                assert machine.r[4:6]==[pool,1868]
                for i in range(1868):machine.store(pool+i,0,1)
            else:
                assert machine.r[31]==S['.L15017434']+8
                machine.store(machine.r[29],machine.r[4],4)
        for target in targets:c.callbacks[target]=imported
        for i in range(1868):c.put(pool+i,0xAA,1)
        t.registers(c);c.r[4:6]=[7,selection];before=c.r[:];c.calls=[]
        c.run(S['func_15017300'],0xFFFFFFFF,max_steps=50000)
        actual=bytes(c.get(pool+i,1) for i in range(1868))
        assert actual==expected,(count,selection,[(i,a,b) for i,(a,b) in enumerate(zip(actual,expected)) if a!=b][:12])
        high=((1<<min(count,64))-1)&~0xFFFF if count>16 else 0
        assert [c.get(active+40,4),c.get(active+44,4)]==[selection|(high&0xFFFFFFFF),high>>32]
        assert c.r[29]==0x80700000 and c.r[31]==0xFFFFFFFF
        assert all(c.r[i]==before[i] for i in (*range(16,24),30))
        assert (c.hi,c.lo)==(0x13572468,0x24681357)
        t.canaries();cases.append(dict(count=count,selection=selection,iteration_limit=limit))
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((t.BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),initialization_cases=cases,case_count=len(cases),original_setters_used_as_high_row_reference=True,low16_retail_equivalent=True,high_rows_exact=True,activation64_exact=True,stack_registers_hilo_and_guards_preserved=True,participants=16,high_count_gameplay_tested=False,limitation='Compiled initialization and ACT6 helpers; only kernel bzero and the original parameter spill stub are callbacks. Full high-count gameplay remains untested.')
(R/(PREFIX+'-initialization-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='initialization_cases'},indent=2))
