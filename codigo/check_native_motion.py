"""Execute compiled MIPS telemetry: motion, menu retention, and dimension guards.

Uses synthetic actor fixtures; does not claim to emulate gameplay or the host JIT.
"""
from pathlib import Path
import re,struct,json
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent
BUILD=ROOT/'cbfd-native-source/mods/bot_diagnostics/build'
mapping=(BUILD/'mod.map').read_text()
def symbol(name):
    match=re.search(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+'+re.escape(name)+r'$',mapping,re.M)
    assert match,name
    return int(match[1],16)
FRAME=symbol('diagnostics_frame');STATE=symbol('conker_bot_diagnostics');MOTION=symbol('conker_bot_motion')
raw=(BUILD/'mod_binary.bin').read_bytes()
class NativeCPU(CPU):
    def word(self,pc):return struct.unpack_from('>I',self.code,pc-0x81000000)[0]
    def simple(self,w):
        op=w>>26;fn=w&63;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31
        if op==0 and fn==0x26:self.r[rd]=self.r[rs]^self.r[rt]
        elif op==14:self.r[rt]=self.r[rs]^(w&65535)
        elif op==0 and fn in (0x18,0x19):
            a,b=self.r[rs],self.r[rt]
            if fn==0x18:
                a=a-0x100000000 if a&0x80000000 else a
                b=b-0x100000000 if b&0x80000000 else b
            product=(a*b)&0xFFFFFFFFFFFFFFFF
            self.lo=product&0xFFFFFFFF;self.hi=product>>32
        elif op==0 and fn==0x12:self.r[rd]=self.lo
        elif op==0 and fn==0x10:self.r[rd]=self.hi
        elif op==0 and fn==0x2A:
            a,b=self.r[rs],self.r[rt]
            self.r[rd]=int((a-0x100000000 if a&0x80000000 else a)<(b-0x100000000 if b&0x80000000 else b))
        else:super().simple(w)
c=NativeCPU(raw)
for i,value in enumerate(raw):c.put(0x81000000+i,value,1)
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80702000)]
RESOURCE=0x80180000
c.put(0x800D23B0,RESOURCE,4);c.put(0x8008FD90,1,1)
# Allocation is tested separately in the live process, skip its import here.
c.put(STATE+8*4,1024*1024,4)
def frame():
    c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
    c.run(FRAME,0xFFFFFFFF,max_steps=100000)
def position(i,axis,value):c.put(0x800CC2D0+i*0x32C+0x14+axis*4,value,4)
checks=0
for count in (2,8,16):
    c.put(0x8008FD8C,1,1);frame()
    c.put(0x8008FD8C,count,1);c.put(RESOURCE,0x200F,4);c.put(RESOURCE+0x10,count,4)
    for i in range(count):
        at=0x800CC2D0+i*0x32C;c.put(at,1,4);c.put(at+0x31C,0x80400000+i*0x400,4)
        for axis in range(3):position(i,axis,0x3F800000)
    frame();assert c.get(MOTION+32,4)==0
    for i in range(1,count):position(i,0,0x40000000+i)
    frame();assert c.get(MOTION+32,4)==((1<<count)-2)
    assert c.get(MOTION+28,4)==2
    before=bytes(c.get(MOTION+i,1) for i in range(556))
    c.put(RESOURCE,0,4);frame()
    after=bytes(c.get(MOTION+i,1) for i in range(556))
    assert after[:12]==before[:12] and after[16:]==before[16:]
    assert c.get(MOTION+12,4)==0
    checks+=1
for count in (0,1,17,255):
    before=bytes(c.get(MOTION+i,1) for i in range(556))
    c.put(0x8008FD8C,count,1);c.put(RESOURCE,0x200F,4);c.put(RESOURCE+0x10,count,4)
    frame();after=bytes(c.get(MOTION+i,1) for i in range(556))
    assert after[:12]==before[:12] and after[16:]==before[16:]
    checks+=1
hook_checks=0
build_info=json.loads((ROOT/'native-diagnostics-build.json').read_text())
hooks=[int(pc,16) for pc in build_info.get('hook_functions',[])]
if len(hooks)>=2:
    c=NativeCPU(raw)
    for i,value in enumerate(raw):c.put(0x81000000+i,value,1)
    c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80702000)]
    c.put(0x800D23B0,RESOURCE,4);c.put(RESOURCE,0x200F,4)
    c.put(RESOURCE+0x10,16,4);c.put(0x8008FD8C,16,1);c.put(0x8008FD90,1,1)
    for i in range(16):c.put(RESOURCE+0x11C+i*4,0xFFFFFFFF,4)
    def invoke(name,args=()):
        c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        for i,value in enumerate(args):c.r[4+i]=value
        c.run(symbol(name),0xFFFFFFFF,max_steps=100000)
    outer,inner=hooks[:2];args=(0xA0123456,0xB0234567,0xC0345678)
    invoke(f'entry_{outer:08X}',(1,2,3));invoke(f'entry_{inner:08X}',args)
    # Simulate an original callee write between compiled entry/return hooks.
    c.put(RESOURCE+0x5C+3*4,1,4);c.put(RESOURCE+0x11C+3*4,7,4)
    invoke(f'exit_{inner:08X}')
    event=[c.get(STATE+184+i*4,4) for i in range(14)]
    assert event[2:6]==[inner,inner,1,3] and event[11:14]==list(args)
    assert c.get(STATE+12*4,4)==1
    invoke(f'exit_{outer:08X}');assert c.get(STATE+12*4,4)==0
    calls=symbol('conker_bot_calls')
    for i in (0,1):assert c.get(calls+16+12*i,4)==c.get(calls+20+12*i,4)==1
    assert c.get(STATE+3*4,4)==1
    hook_checks=1
result={'compiled_mips_cases':checks,'nested_hook_cases':hook_checks,
        'motion_masks_correct':True,'retains_match_after_menu':True,
        'dimension_guards_correct':True,'guest_actor_resource_writes':False,
        'limitation':'Synthetic integer instruction checks; gameplay and host hook compatibility require live testing.'}
(ROOT/'native-motion-code-check.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
