"""Minimal32-bit instruction runner for bounded ROM helper validation.

Only listed integer instructions are supported; unsupported execution fails.
It is not an N64 or gameplay emulator.
"""
import struct
class CPU:
    def __init__(self,code,data=b''):
        self.code=code;self.r=[0]*32;self.mem={};self.writes=[];self.reads=[];self.allowed=[];self.callbacks={};self.calls=[]
        self.r[29]=0x80700000;self.r[31]=0x15012340
        for n,v in enumerate(data):self.mem[0x80082b20+n]=v
    def get(self,at,size):
        self.reads.append((at,size))
        return int.from_bytes(bytes(self.mem.get(at+n,0) for n in range(size)),'big')
    def put(self,at,value,size):
        for n in range(size):self.mem[at+n]=(value>>(8*(size-n-1)))&255
    def store(self,at,value,size):
        assert any(a<=at and at+size<=b for a,b in self.allowed),('Out of range write',hex(at),size)
        self.put(at,value,size);self.writes.append((at,size))
    def word(self,pc):return struct.unpack_from('>I',self.code,pc-0x15000000)[0]
    def simple(self,w):
        if not w:return
        op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;fn=w&63;shift=(w>>6)&31;imm=w&65535;si=imm-65536 if imm&32768 else imm;a,b=self.r[rs],self.r[rt]
        if op==15:self.r[rt]=imm<<16
        elif op==13:self.r[rt]=a|imm
        elif op==12:self.r[rt]=a&imm
        elif op==9:self.r[rt]=(a+si)&0xffffffff
        elif op==10:self.r[rt]=int((a-0x100000000 if a&0x80000000 else a)<si)
        elif op==11:self.r[rt]=int(a<(si&0xffffffff))
        elif op in (32,33,35,36,37):
            size=4 if op==35 else 2 if op in (33,37) else 1
            v=self.get((a+si)&0xffffffff,size)
            if op in (32,33) and v&(1<<(size*8-1)):v-=1<<(size*8)
            self.r[rt]=v&0xffffffff
        elif op in (40,41,43):self.store((a+si)&0xffffffff,b,4 if op==43 else 2 if op==41 else 1)
        elif op==0 and fn==0x21:self.r[rd]=(a+b)&0xffffffff
        elif op==0 and fn==0x23:self.r[rd]=(a-b)&0xffffffff
        elif op==0 and fn==0x2b:self.r[rd]=int(a<b)
        elif op==0 and fn==0x25:self.r[rd]=a|b
        elif op==0 and fn==0x24:self.r[rd]=a&b
        elif op==0 and fn==0x27:self.r[rd]=(~(a|b))&0xffffffff
        elif op==0 and fn==0:self.r[rd]=(b<<shift)&0xffffffff
        elif op==0 and fn==2:self.r[rd]=b>>shift
        elif op==0 and fn==3:self.r[rd]=((b-0x100000000 if b&0x80000000 else b)>>shift)&0xffffffff
        elif op==0 and fn==4:self.r[rd]=(b<<(a&31))&0xffffffff
        else:raise AssertionError(f'Unsupported instruction{w:08x}')
        self.r[0]=0
    def run(self,pc,stop,max_steps=20000):
        for steps in range(max_steps):
            if pc==stop:return steps
            w=self.word(pc);op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31
            if op==3 or op==0 and w&63==9:
                dest=self.r[rs] if op==0 else ((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
                self.r[w>>11&31 if op==0 else 31]=pc+8;self.simple(self.word(pc+4))
                self.calls.append((dest,self.r[4:8]))
                if dest in self.callbacks:self.callbacks[dest](self);pc+=8
                else:pc=dest
            elif op==2:
                dest=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2);self.simple(self.word(pc+4));pc=dest
            elif op==1 and rt in (0,1,2,3):
                signed=self.r[rs]-0x100000000 if self.r[rs]&0x80000000 else self.r[rs]
                taken=signed>=0 if rt&1 else signed<0
                si=w&65535;si=si-65536 if si&32768 else si
                if taken or rt<2:self.simple(self.word(pc+4))
                pc=pc+4+si*4 if taken else pc+8
            elif op in (4,5,6,7,20,21,22,23):
                signed=self.r[rs]-0x100000000 if self.r[rs]&0x80000000 else self.r[rs]
                taken=((self.r[rs]==self.r[rt]) if op in (4,20) else
                       (self.r[rs]!=self.r[rt]) if op in (5,21) else
                       signed<=0 if op in (6,22) else signed>0)
                si=w&65535;si=si-65536 if si&32768 else si
                if taken or op<20:self.simple(self.word(pc+4))
                pc=pc+4+si*4 if taken else pc+8
            elif op==0 and w&63==8:
                dest=self.r[rs];self.simple(self.word(pc+4));pc=dest
            elif op==17 and rs==8:
                assert hasattr(self,'fp_condition'),'Floating-point branch without an explicit FP model'
                taken=bool(self.fp_condition)==bool(rt&1)
                si=w&65535;si=si-65536 if si&32768 else si
                if taken or not rt&2:self.simple(self.word(pc+4))
                pc=pc+4+si*4 if taken else pc+8
            else:self.simple(w);pc+=4
        raise AssertionError('Loop did not terminate')
