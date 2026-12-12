"""Execute expanded event initialization and actual indexed event setters.

Only kernel bzero is simulated. Game initialization, its mask queries, loop,
switch dispatch, all invoked setters and their returns execute ROM words.
"""
from pathlib import Path
import json
from rom_tool import unpack
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent
parts,_,data,_,_,_=unpack((ROOT/'raptor16-tables64-v2.z64').read_bytes());code=b''.join(parts)
cases=[]
for count,low in [(1,1),(16,0xffff),(64,0xffff),(64,0x8001)]:
    m=CPU(code,data);sp=m.r[29];ra=m.r[31]
    for n in list(range(16,24))+[30]:m.r[n]=0x75430000+n
    saved=m.r[:];m.r[4]=2;m.r[5]=low
    m.put(0x8008fd8c,count,1);m.put(0x80087260,3,1);m.put(0x8008726c,5,1);m.put(0x800be616,0,1)
    for n in range(64):m.put(0x80430080+n,11 if n<51 else 9,1)
    m.allowed=[(sp-0x40,sp+8),(0x80431000,0x8043174c),(0x80431800,0x80431808),
        (0x800d2456,0x800d2458),(0x800d2132,0x800d2134)]
    def bzero(cpu):
        at,size=cpu.r[4],cpu.r[5];assert at==0x80431000 and size==1868
        for n in range(size):cpu.store(at+n,0,1)
        for reg in list(range(1,16))+[24,25]:cpu.r[reg]=0xdeadbeef
    m.callbacks[0x100226f0]=bzero
    steps=m.run(0x15017300,ra)
    active={n for n in range(64) if (n<16 and low&(1<<n)) or 16<=n<count}
    types={args[0]:args[2] for target,args in m.calls if target==0x15085710 and args[1]==0}
    assert set(types)==active and len(types)==len(active)
    for n in range(64):
        at=0x80431004+28*n
        assert m.get(at,4)==(11 if n<51 else 9) if n in active else m.get(at,4)==0
        if n in active:assert m.get(at+8,1)==3 and m.get(at+9,1)==5
    assert m.r[29]==sp and m.r[31]==ra
    assert all(m.r[n]==saved[n] for n in list(range(16,24))+[30])
    assert m.get(0x80431748,2)==low
    assert m.get(0x80431800,4)|(m.get(0x80431804,4)<<32)==(low|sum(1<<n for n in range(16,count)))
    cases.append({'participants':count,'original_mask':hex(low),'initialized_records':len(active),
        'game_setter_calls':sum(target==0x15085710 for target,args in m.calls),'instructions':steps})
report={'status':'passed','cases':cases,'all64_event_records_in_bounds':True,
    'saved_registers_stack_and_return_preserved':True,'actual_game_setters_executed':True,
    'limitation':'Synthetic participants and RAM; only kernel clearing is stubbed. This does not verify AI, collisions, sound caches or real64-person gameplay.'}
(ROOT/'participant64-event-init-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
