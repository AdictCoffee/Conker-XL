"""Bounded original-MIPS destruction/list/free paths with owned tail descriptors."""
from pathlib import Path
import ast,json,hashlib,struct
import native_actor_pool_support as a
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent;SP=0x80700000;RET=0xFFFFFFFF;HEAP=0x80600004
fixture=ROOT/'native-ray-producer-match-c-ram.bin';ram=fixture.read_bytes()
node=next(n for n in ast.parse((ROOT/'audit_native_projectile_payload.py').read_text()).body if isinstance(n,ast.ClassDef) and n.name=='OriginalCPU')
ns=dict(CPU=CPU,a=a);exec(compile(ast.Module(body=[node],type_ignores=[]),'lifecycle_cpu','exec'),ns)
cases=[]
for kind,header,payload in ((22,0x110,0xB0),(25,0x170,0xD0),(72,0x170,0xD0)):
    # The real dispatch uses 13 u32 entries per type (52B), not8B.
    destroy=int.from_bytes(ram[0x8B4D0+kind*52:0x8B4D4+kind*52],'big')
    immediate=int.from_bytes(ram[0x8B4D4+kind*52:0x8B4D8+kind*52],'big')
    assert (destroy,immediate)==((0,0) if kind==22 else (0x151323AC,0x151323F8))
    for mode in ('retire_then_free','immediate'):
        for variant in (0,1):
            c=ns['OriginalCPU']();c.r[29]=SP;c.r[31]=RET
            for n in range(0x16):c.put(0x8002AC34+n,ram[0x2AC34+n],1)
            for at in (0x800380B0,0x800380B4,0x800380B8,0x800380BC):c.put(at,HEAP,4)
            c.put(HEAP+8,0x10000,4);c.put(0x8002AC30,0x10000,4)
            c.callbacks[0x10024880]=lambda m:m.r.__setitem__(2,0)
            c.r[4:8]=[header+payload+16,1,1,0];c.put(SP+0x10,0,4)
            c.run(0x10003C6C,RET);obj=c.r[2];assert obj>=HEAP+12
            for n in range(header+payload+16):c.put(obj+n,0,1)
            c.put(obj,kind,1);c.put(0x800DCE50+kind*4,obj,4)
            if variant:c.put(obj+0x60,0x100,4);c.put(obj+0x68,1,1)
            desc=obj+header+payload;field=0xAC if kind==22 else 0xCC
            c.put(obj+header+field,desc,4)
            words=[0x50503737,0x80000001,0x80000001,0x1001]
            for n,v in enumerate(words):c.put(desc+n*4,v,4)
            for at,size in ((0x8008B4D0,52*73),(0x800899B0,72)):
                for n in range(size):c.put(at+n,ram[at-0x80000000+n],1)
            # Resource refcounts/model releases and audio cleanup are external
            # services, explicitly mocked. Dispatch, unlink/relink and heap
            # allocate/free run as actual original code.
            c.callbacks[0x15132444]=lambda m:None
            c.callbacks[0x1000FD38]=lambda m:None
            c.put(0x800DD190,0,4);c.r[4]=obj;c.r[31]=RET
            c.run(0x1516972C if mode=='retire_then_free' else 0x1516979C,RET)
            assert c.r[29]==SP
            if mode=='retire_then_free':
                assert c.get(obj,1)==1 and c.get(0x800DCE54,4)==obj
                assert [c.get(desc+n*4,4) for n in range(4)]==words
                assert c.get(obj+header+field,4)==desc
                assert not any(obj+header<=at<obj+header+payload+16 for at,size in c.writes)
                c.r[4]=obj;c.r[31]=RET;c.run(0x15169824,RET)
            assert c.get(HEAP+8,4)==0x10000 and c.get(0x800380B8,4)==HEAP and c.get(0x800DCE54,4)==0
            cases.append(dict(type=kind,mode=mode,variant=variant,allocation_bytes=header+payload+16,retire_dispatch=hex(destroy),free_dispatch=hex(immediate)))
report=dict(status='PASSED bounded original-MIPS lifecycle',fixture=str(fixture),fixture_sha256=hashlib.sha256(ram).hexdigest(),
    dispatch_stride=52,cases=cases,descriptor_stays_in_same_allocation=True,retire_does_not_copy_payload=True,
    original_free_reads_allocation_header=True,whole_free_block_restored=True,
    limitations=['Resource refcounts/model and audio release mocked; arbitrary GC interleavings not exercised',
        'Known source paths reviewed; incomplete decompilation does not prove no unknown aliases',
        'Not a native gameplay or64 participant proof'])
(ROOT/'native-projectile-lifecycle-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='cases'},indent=2))
