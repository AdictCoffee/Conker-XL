"""Execute compiled wrappers and both full constructors with explicit callbacks."""
from pathlib import Path
import ast,re,struct,json,hashlib,math,sys
from mips_test_cpu import CPU
import native_actor_pool_support as a
import native_ray_pipeline_assembly as layout
ROOT=Path(__file__).resolve().parent
BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
if ACTOR_CAPACITY:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build'
if CACHE_BOUNDS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'
if EVENT_INIT:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build'
if CONTACT_SCAN:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
if ROSTER64:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(BUILD/'mod_binary.bin').read_bytes()
symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(BUILD/'mod.map').read_text(),re.M)}
node=next(n for n in ast.parse((ROOT/'check_native_render_mask.py').read_text()).body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'pipeline_cpu','exec'),ns)
SP=0x80700000;RET=0xFFFFFFFF;DATA=0x80600000;MASK=0x80500000
STATE=symbols['conker_native_ray_filter'];PRODUCER=symbols['conker_native_ray_producer']
def fb(v):return int.from_bytes(struct.pack('>f',float(v)),'big')
def fv(v):return struct.unpack('>f',v.to_bytes(4,'big'))[0]
def signed(v):return v-0x100000000 if v&0x80000000 else v
class PipelineCPU(ns['RenderCPU']):
    def __init__(self,retail=False):
        super().__init__(raw);self.hi=0x12345678;self.lo=0x87654321;self.f=[fb(100+i) for i in range(32)]
        self.retail=retail;self.fp_condition=False;self.allowed=[(0x80000000,0x81400000)]
    def word(self,pc):return a.word(pc) if self.retail and 0x15000000<=pc<0x15200000 else super().word(pc)
    def simple(self,w):
        op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63;fd=w>>6&31;imm=w&65535;imm-=65536 if imm&32768 else 0
        if op in (49,57):
            at=(self.r[rs]+imm)&0xFFFFFFFF
            if op==49:self.f[rt]=self.get(at,4)
            else:self.store(at,self.f[rt],4)
        elif op==17 and rs==4:self.f[rd]=self.r[rt]
        elif op==17 and rs==0:self.r[rt]=self.f[rd]
        elif op==17 and rs==16:
            x,y=fv(self.f[rd]),fv(self.f[rt])
            if fn==50:self.fp_condition=x==y
            elif fn==60:self.fp_condition=x<y
            elif fn==13:self.f[fd]=int(x)&0xFFFFFFFF
            elif fn in (0,1,2):self.f[fd]=fb(x+y if fn==0 else x-y if fn==1 else x*y)
            else:raise AssertionError(('Unsupported FP',hex(w)))
        elif op==0 and fn==0x1B:
            assert self.r[rt];self.lo=self.r[rs]//self.r[rt];self.hi=self.r[rs]%self.r[rt]
        elif op==0 and fn==0x2A:self.r[rd]=int(signed(self.r[rs])<signed(self.r[rt]))
        else:super().simple(w)
        self.r[0]=0
def registers(c):
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=SP;c.r[31]=RET
def invoke(c,name,args):
    registers(c)
    for i,v in enumerate(args):c.r[4+i]=v
    before=c.r[:];c.run(symbols[name],RET,max_steps=4000)
    assert c.r[29]==SP and c.r[16:24]==before[16:24] and c.r[30]==before[30]
    assert c.get(STATE+32,4)==0x52465041 and c.get(STATE+36,4)==0x52465042
    return c.r[2]

# Codec is executed from the actual mod image, including high bits32/63/64/76.
c=PipelineCPU();payload_cases=0;queries=0
for size,field in ((208,204),(176,172)):
    for extra in (0,1,3,4,15,20,255,256):
        for pattern in (0,(1<<77)-1,(1<<31)|(1<<32)|(1<<63)|(1<<64)|(1<<76)):
            original_tail=size+extra;tail=(original_tail+3)&~3;words=[pattern&0xFFFFFFFF,pattern>>32&0xFFFFFFFF,pattern>>64]
            for i,v in enumerate(words):c.put(MASK+i*4,v,4)
            for n in range(tail+20):c.put(DATA+n,(n*37+11)&255,1)
            c.put(DATA+field,words[0],4);c.put(DATA-4,0x12345678,4);c.put(DATA+tail+16,0x87654321,4)
            before=bytes(c.get(DATA+n,1) for n in range(tail))
            assert invoke(c,'native_ray_filter_commit',[DATA,MASK,original_tail,field])==1
            desc=c.get(DATA+field,4);assert desc==DATA+tail
            after=bytes(c.get(DATA+n,1) for n in range(tail))
            assert after[:field]==before[:field] and after[field+4:]==before[field+4:]
            assert c.get(DATA-4,4)==0x12345678 and c.get(DATA+tail+16,4)==0x87654321
            for index in range(77):
                assert invoke(c,'native_ray_filter_query',[desc,index])==(1<<(index&31) if pattern&(1<<index) else 0);queries+=1
            payload_cases+=1

# Execute the actual expanded AND site with high indices and preserved live
# registers, rather than inferring its arguments from helper-only tests.
query_wrapper_cases=0
for pattern in (0,(1<<77)-1,(1<<31)|(1<<32)|(1<<63)|(1<<64)|(1<<76)):
    for index in (0,15,24,31,32,63,64,76,77,0xFFFFFFFF):
        c=PipelineCPU();registers(c);c.r[14]=MASK;c.r[17]=index
        for n,v in enumerate((0x50503737,pattern&0xFFFFFFFF,pattern>>32&0xFFFFFFFF,pattern>>64)):c.put(MASK+n*4,v,4)
        before=c.r[:];floats=c.f[:];hi,lo=c.hi,c.lo
        c.run(symbols['conker_ray_pipeline_site_15081910'],symbols['conker_ray_pipeline_end_15081910'],max_steps=4000)
        expected=before[:];expected[24]=1<<(index&31) if index<77 and pattern&(1<<index) else 0
        assert c.r==expected and c.f==floats and (c.hi,c.lo)==(hi,lo)
        query_wrapper_cases+=1

# Original, unchanged five reader paths pass the exact descriptor u32 in
# the real raycast argument slot, including the JAL delay-slot stores.
forwarding_cases=0
for start,stop,source in ((0x151C1DF0,0x151C1E48,('stack',0xDC)),
    (0x151C4C60,0x151C4CA0,('stack',0x178)),(0x151C4DF4,0x151C4E2C,('stack',0x178)),
    (0x151C12FC,0x151C130C,('object',0xCC)),(0x151C44AC,0x151C44C0,('object',0xAC))):
    for pointer in (0,0xFFFFFFFF,MASK):
        c=PipelineCPU(retail=True);registers(c);c.r[16]=DATA;c.r[18]=DATA
        c.put((SP if source[0]=='stack' else DATA)+source[1],pointer,4)
        seen=[]
        c.callbacks[0x15081690]=lambda m:seen.append(m.get(m.r[29]+0x38,4))
        c.run(start,stop,max_steps=1000);assert seen==[pointer]
        forwarding_cases+=1

# Every enlarged SP reference independently matches the original byte address.
frame_cases=0
for pc,w in layout.changes.items():
    if pc in layout.sites or pc in (0x151C0C88,0x151C2624):continue
    owner=a.owner(pc);frame,threshold=(0x308,0x40) if owner==0x151C0698 else (0x1A0,0x4C)
    old=PipelineCPU(retail=True);new=PipelineCPU();registers(old);registers(new)
    old.r[29]=SP-frame;new.r[29]=SP-frame-16
    for off in range(0x400):
        v=(off*37+11)&255;old.put(SP-frame+off,v,1);new.put(SP-frame-16+off+(16 if off>=threshold else 0),v,1)
    old.simple(a.word(pc));new.run(symbols[f'.L{pc:08X}'],symbols[f'.L{pc:08X}']+4,max_steps=10)
    op=a.word(pc)>>26;rt=a.word(pc)>>16&31
    if op==9 and rt==29:assert new.r[29]-old.r[29] in (-32,0)
    elif op==9:assert new.r[rt]==old.r[rt] if a.word(pc)&65535>=threshold else new.r[rt]==old.r[rt]-16
    elif op in (32,33,35,36,37):assert new.r[rt]==old.r[rt]
    elif op==49:assert new.f[rt]==old.f[rt]
    else:
        assert len(old.writes)==len(new.writes)==1
        x,size=old.writes[0];y,size2=new.writes[0];assert x==y and size==size2 and old.get(x,size)==new.get(y,size)
    frame_cases+=1

# Full original and compiled constructors. Geometry/forwarding/allocation and
# audiovisual services are mocks; actual branch delays, template copies,
# capture/commit helpers, default paths, stack and return code execute.
constructor_cases=[]
def constructor(owner,use_producer,pattern,extra=0,allocation_ok=True,forward_ok=True):
    family='CC' if owner==0x151C0698 else 'AC';frame=0x308 if family=='CC' else 0x1A0
    size,field,objoff=(208,204,0x170) if family=='CC' else (176,172,0x110)
    outputs=[]
    for retail in (True,False):
        c=PipelineCPU(retail);registers(c);before=c.r[:];floats=c.f[:]
        src=0x80510000;c.r[4]=src;c.r[5]=0;c.r[6]=src+0x400 if family=='CC' else 0;c.r[7]=0
        for off in range(0x100):c.put(SP+off,0,1)
        for off in range(0x500):c.put(src+off,0,1)
        for off in (0x14,0x18,0x1C):c.put(src+off,fb(10),4)
        c.put(0x800BE616,1,1);c.put(0x800BE9F0,0 if use_producer else 0x24,4)
        for at in (0x800AA9A0,0x800AA9A4,0x800AA9A8,0x800AA9AC):c.put(at,fb(1),4)
        if family=='AC':
            for arg in (6,7,8,9,10):c.put(SP+arg*4,fb(1),4)
            c.put(SP+14*4,use_producer,4);c.put(SP+24*4,extra,4);c.put(SP+23*4,0xFFFFFFFF,4)
        expected=pattern if use_producer else (0 if family=='CC' else (1<<77)-1)
        low=expected&0xFFFFFFFF;observed=[];copies=[];allocation=[];services=[]
        def service(target,m):
            services.append(hex(target));sp=m.r[29]
            if target==0x151D5B6C:
                for i,v in enumerate((low,expected>>32&0xFFFFFFFF,expected>>64)):m.put(PRODUCER+40+i*4,v,4)
                m.r[2]=low
            elif target in (0x151C196C,0x151C4B0C):
                ptr=m.get(sp+(0x28 if family=='CC' else 0x40),4)
                if retail:assert ptr==low
                else:assert [m.get(ptr+i*4,4) for i in range(4)]==[0x50503737,low,expected>>32&0xFFFFFFFF,expected>>64]
                observed.append(ptr)
                # Deterministic zero transform; do not overwrite the stored mask.
                dest=m.r[4] if family=='CC' else m.get(sp+0x24,4)
                for n in range(100):m.store(dest+n,0,1)
                m.r[2]=int(forward_ok)
            elif target in (0x15132A4C,0x1513D2F0):
                amount=m.r[7] if family=='CC' else m.get(sp+0x24,4)
                assert amount==(size+extra if retail else size+((extra+3)&~3)+16);allocation.append(amount)
                for n in range(size+extra+24):m.put(DATA+objoff+n,0xA5,1)
                m.r[2]=DATA if allocation_ok else 0
            elif target==0x10022EC0:
                dest,source,length=m.r[4:7];assert length==size and dest==DATA+objoff
                content=bytes(m.get(source+i,1) for i in range(length));copies.append(content)
                for i,v in enumerate(content):m.store(dest+i,v,1)
            elif target==0x15145740:
                for n in range(3):m.store(m.r[5]+n*4,fb(1),4)
                m.r[2]=0
            else:m.r[2]=1 if target in (0x151C43E0,0x151C455C) else 0
        routes={};targets=set()
        for pc in range(owner,owner+a.functions[owner]['size'],4):
            w=a.word(pc)
            if w>>26!=3:continue
            target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
            if retail:c.callbacks[target]=lambda m,t=target:service(t,m)
            else:
                at=symbols[f'.L{pc:08X}'];w2=c.word(at);assert w2>>26==3
                linked=((at+4)&0xF0000000)|((w2&0x3FFFFFF)<<2)
                routes[at+8]=target;targets.add(linked)
        if not retail:
            for target in targets:c.callbacks[target]=lambda m:service(routes[m.r[31]],m)
        c.run(owner if retail else symbols[a.functions[owner]['name']],RET,max_steps=20000)
        assert c.r[29]==SP and c.r[31]==RET and c.r[16:24]==before[16:24] and c.r[30]==before[30]
        assert c.f[20:32]==floats[20:32]
        if allocation and allocation_ok:
            assert len(copies)==1
            data=DATA+objoff;contents=bytes(c.get(data+n,1) for n in range(size))
            if not retail:
                tail=size+((extra+3)&~3)
                assert c.get(data+field,4)==data+tail
                assert [c.get(data+tail+n*4,4) for n in range(4)]==[0x50503737,low,expected>>32&0xFFFFFFFF,expected>>64]
                assert all(c.get(data+size+n,1)==0xA5 for n in range(extra))
                assert c.get(data+tail+16,4)==0xA5A5A5A5
                assert c.get(STATE+24,4)==0 and c.get(STATE+28,4)==0
        else:contents=b''
        outputs.append((c,contents,copies,allocation,services))
    old,new=outputs
    assert old[2]==new[2] and old[4]==new[4]
    if old[1]:assert old[1][:field]==new[1][:field] and old[1][field+4:]==new[1][field+4:]
    return dict(family=family,producer=use_producer,pattern=hex(expected),extra=extra,allocation_ok=allocation_ok,forward_ok=forward_ok,service_calls=len(old[4]))
for owner in sorted(layout.owners):
    for use_producer in (False,True):
        for pattern in (0,(1<<77)-1,(1<<31)|(1<<32)|(1<<63)|(1<<64)|(1<<76)):
            for extra in ((0,) if owner==0x151C0698 else (0,1,3,4,15,20,255,256)):
                constructor_cases.append(constructor(owner,use_producer,pattern,extra))
    constructor_cases.append(constructor(owner,True,1,allocation_ok=False))
    constructor_cases.append(constructor(owner,True,1,forward_ok=False))
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    integrated_payload_cases=payload_cases,integrated_mask_queries=queries,frame_reference_cases=frame_cases,
    compiled_query_wrapper_cases=query_wrapper_cases,original_reader_forwarding_cases=forwarding_cases,
    full_constructor_cases=constructor_cases,caller_extras_preserved=True,allocation_and_forwarding_failures=True,
    saved_registers_and_canaries=True,participants=16,actor_scan_limit=77 if ACTOR_CAPACITY else 25,
    limitations='Full actual constructor MIPS with explicit environment/geometry/allocation/audio callbacks. No native gameplay, universal alias proof or77 actor scan.')
(ROOT/('native-roster64-pipeline-check.json' if ROSTER64 else 'native-contact-scan-pipeline-check.json' if CONTACT_SCAN else 'native-event-init-pipeline-check.json' if EVENT_INIT else 'native-cache-bounds-pipeline-check.json' if CACHE_BOUNDS else 'native-capacity-pipeline-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-pipeline-check.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='full_constructor_cases'},indent=2))
