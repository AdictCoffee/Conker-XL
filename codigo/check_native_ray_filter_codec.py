"""Build and execute the prepared descriptor codec, without a game package."""
from pathlib import Path
import ast,json,struct,re,hashlib,subprocess,os
from mips_test_cpu import CPU
from native_ray_filter_pipeline_support import c_state
ROOT=Path(__file__).resolve().parent;BUILD=ROOT/'native-ray-filter-codec';BUILD.mkdir(exist_ok=True)
source=BUILD/'codec.c';source.write_text('typedef unsigned int u32;typedef unsigned char u8;\n'+c_state(),encoding='utf-8')
TOOLS=ROOT/'native-tools';LLVM=TOOLS/'llvm-mingw-20261006-ucrt-x86_64/bin'
env=dict(os.environ);env.update(ZIG_LIB_DIR=str(TOOLS/'zig-x86_64-windows-0.15.2/lib'),ZIG_GLOBAL_CACHE_DIR=str(TOOLS/'zig-cache'))
def execute(args):subprocess.run([str(x) for x in args],env=env,check=True,capture_output=True)
execute([TOOLS/'zig-x86_64-windows-0.15.2/zig.exe','cc','-target','mips-linux-musl','-mcpu=mips2','-mabi=32','-O2','-G0','-mno-abicalls','-ffunction-sections','-fno-builtin','-c',source,'-o',BUILD/'codec.o'])
exports=['native_ray_filter_capture','native_ray_filter_commit','native_ray_filter_query','conker_native_ray_filter']
execute([LLVM/'ld.lld.exe',BUILD/'codec.o','-nostdlib','-T',ROOT/'cbfd-native-source/mods/mod.ld','-Map',BUILD/'codec.map','--gc-sections',*['--undefined='+x for x in exports],'-o',BUILD/'codec.elf'])
execute([LLVM/'llvm-objcopy.exe','-O','binary',BUILD/'codec.elf',BUILD/'codec.bin'])
raw=(BUILD/'codec.bin').read_bytes();mapping=(BUILD/'codec.map').read_text()
symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',mapping,re.M)}
tree=ast.parse((ROOT/'check_native_render_mask.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'codec_cpu','exec'),ns)
class CodecCPU(ns['RenderCPU']):
    def simple(self,w):
        if w>>26==0 and w&63==0x2A:
            x=self.r[w>>21&31];y=self.r[w>>16&31]
            self.r[w>>11&31]=int((x-0x100000000 if x&0x80000000 else x)<(y-0x100000000 if y&0x80000000 else y));self.r[0]=0
        else:super().simple(w)
c=CodecCPU(raw);c.hi=1;c.lo=2;c.allowed=[(0x80000000,0x81400000)]
STATE=symbols['conker_native_ray_filter'];SP=0x80700000;MASK=0x80500000;COPIED=0x80500100;DATA=0x80600000
def invoke(name,args):
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=SP;c.r[31]=0xFFFFFFFF
    for i,v in enumerate(args):c.r[4+i]=v
    before=c.r[:];c.run(symbols[name],0xFFFFFFFF,max_steps=4000)
    assert c.r[29]==SP and c.r[16:24]==before[16:24] and c.r[30]==before[30]
    assert c.get(STATE+32,4)==0x52465041 and c.get(STATE+36,4)==0x52465042
    return c.r[2]
for i,v in enumerate((0xA5A55A5A,0x5A5AA5A5,0x1555)):c.put(MASK+i*4,v,4)
c.put(COPIED-4,0x11223344,4);c.put(COPIED+12,0x55667788,4)
assert invoke('native_ray_filter_capture',[COPIED,MASK,0xA5A55A5A])==1
assert [c.get(COPIED+i*4,4) for i in range(3)]==[c.get(MASK+i*4,4) for i in range(3)]
assert c.get(COPIED-4,4)==0x11223344 and c.get(COPIED+12,4)==0x55667788
prior=bytes(c.mem.get(COPIED+i,0) for i in range(12))
assert invoke('native_ray_filter_capture',[COPIED,MASK,0])==0
assert bytes(c.mem.get(COPIED+i,0) for i in range(12))==prior
cases=[];queries=0
for size,field in ((208,204),(176,172)):
    for extra in (0,4,20,256):
        tail=size+extra
        for pattern in (0,(1<<77)-1,(1<<31)|(1<<32)|(1<<63)|(1<<64)|(1<<76)):
            words=[pattern&0xFFFFFFFF,pattern>>32&0xFFFFFFFF,pattern>>64]
            for i,v in enumerate(words):c.put(MASK+i*4,v,4)
            original=bytes((n*37+11)&255 for n in range(tail))
            for n,v in enumerate(original):c.put(DATA+n,v,1)
            c.put(DATA+field,words[0],4);c.put(DATA-4,0x11223344,4);c.put(DATA+tail+16,0x55667788,4)
            before=bytes(c.mem.get(DATA+n,0) for n in range(tail))
            assert invoke('native_ray_filter_commit',[DATA,MASK,tail,field])==1
            descriptor=c.get(DATA+field,4);assert descriptor==DATA+tail
            after=bytes(c.mem.get(DATA+n,0) for n in range(tail))
            assert after[:field]==before[:field] and after[field+4:]==before[field+4:]
            assert after[size:tail]==original[size:tail] # caller extras untouched
            assert c.get(DATA-4,4)==0x11223344 and c.get(DATA+tail+16,4)==0x55667788
            assert [c.get(descriptor+n*4,4) for n in range(4)]==[0x50503737]+words
            for index in range(77):
                want=1<<(index&31) if pattern&(1<<index) else 0
                assert invoke('native_ray_filter_query',[descriptor,index])==want;queries+=1
            cases.append(dict(payload=size,extra=extra,pattern=hex(pattern),tail=tail))
# Failure must not alter a copied payload or commit a partially initialized mask.
before=bytes(c.mem.get(DATA+n,0) for n in range(512));c.put(DATA+204,0,4)
before=bytes(c.mem.get(DATA+n,0) for n in range(512))
assert invoke('native_ray_filter_commit',[DATA,MASK,208,204])==0
assert bytes(c.mem.get(DATA+n,0) for n in range(512))==before
for index in (0,31,32,63,64,76):
    assert invoke('native_ray_filter_query',[0,index])==0
    assert invoke('native_ray_filter_query',[0xFFFFFFFF,index])==1<<(index&31)
for pointer in (1,0x80000001,0x807FFFF4,0x80800000,0x81000000):
    old=c.get(STATE+24,4)
    assert invoke('native_ray_filter_query',[pointer,63])==0x80000000
    assert c.get(STATE+24,4)==old+1
assert invoke('native_ray_filter_query',[0x80800000,77])==0
report=dict(result='PASSED standalone compiled codec; no game package or installation',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    binary_sha256=hashlib.sha256(raw).hexdigest(),payload_cases=cases,mask_queries=queries,
    caller_extra_bytes_preserved=True,mismatch_rejected_without_payload_writes=True,
    descriptor_bounds_checked=True,constants_and_invalid_indices=True,saved_registers_and_canaries=True,
    limitations='Real compiled helper code with synthetic payloads; constructor stack wrappers, descriptor propagation, object copies and native gameplay not tested')
(ROOT/'native-ray-filter-codec-check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='payload_cases'},indent=2))
