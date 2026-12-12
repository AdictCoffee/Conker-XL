"""Execute all four widened cache paths with high participant indices."""
from pathlib import Path
import json,re,struct,hashlib,ast,sys
from mips_test_cpu import CPU
R=Path(__file__).resolve().parent
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
PREFIX='native-roster64' if ROSTER64 else 'native-contact-scan' if CONTACT_SCAN else 'native-event-init' if EVENT_INIT else 'native-cache-bounds'
B=R/('cbfd-native-source/mods/participant_vectors_roster64/build' if ROSTER64 else 'cbfd-native-source/mods/participant_vectors_contact_scan/build' if CONTACT_SCAN else 'cbfd-native-source/mods/participant_vectors_event_init/build' if EVENT_INIT else 'cbfd-native-source/mods/participant_vectors_cache_bounds/build')
raw=(B/'mod_binary.bin').read_bytes()
symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
tree=ast.parse((R/'check_native_render_mask.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'bounds_cpu','exec'),ns)
POOL=symbols['conker_native_query_cache'];STATE=symbols['conker_native_query_cache_state'];ACTIVE=symbols['conker_native_active_mask'];SP=0x80700000;LIST=0x80040000
def setup():
    c=ns['RenderCPU'](raw);c.hi=0x12345678;c.lo=0x90ABCDEF
    c.allowed=[(0x81000000,0x81400000),(SP-0x1000,SP+0x100)]
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=SP;c.r[31]=0xFFFFFFFF
    c.put(0x800D3094,192,4)
    for i in range(1536):c.put(POOL+i,0,1)
    c.put(ACTIVE+40,0,4);c.put(ACTIVE+44,0,4)
    return c
def enable(c,index):c.put(ACTIVE+40+(index>>5)*4,1<<(index&31),4)
def set_asset(c,index,asset):c.put(POOL+index*24+(asset>>6)*8,1<<(asset&63),8)
def canaries(c):assert c.get(STATE+24,4)==0x43434231 and c.get(POOL+1536,4)==0x43434232
def run(c,name):
    before=c.r[:];c.run(symbols[name],0xFFFFFFFF,max_steps=100000)
    assert c.r[29]==SP and c.r[31]==0xFFFFFFFF
    assert all(c.r[i]==before[i] for i in (*range(16,24),30))
    canaries(c)
cases=0
for index in (0,15,16,31,32,63):
    for asset in (5,64,128,191):
        for present in (False,True):
            c=setup();enable(c,index)
            if present:set_asset(c,index,asset)
            c.r[4:6]=[index,asset];run(c,'func_150A29C8')
            assert c.r[2]==(0 if present else 1),(index,asset,present,c.r[2]);cases+=1
    for target in (None,5,64,128):
        c=setup();enable(c,index)
        if target is not None:set_asset(c,index,target)
        for i,asset in enumerate((5,64,128)):c.put(LIST+i*4,asset,4)
        c.r[4:7]=[index,3,LIST];run(c,'func_150A2AEC')
        assert c.r[2]==(0xFFFFFFFF if target is None else target),(index,target,c.r[2]);cases+=1
    for present in (False,True):
        c=setup();enable(c,index)
        if present:set_asset(c,index,128)
        c.r[4]=128;run(c,'func_150A2CA4')
        assert c.r[2]==(index if present else 0xFFFFFFFF),(index,present,c.r[2]);cases+=1
    # Execute the actual cache row save-and-clear segment, including delay slot.
    c=setup();c.put(SP+0x50,index,4);old=0x123456789ABCDEF0;c.put(POOL+index*24,old,8)
    c.run(symbols['.L150A15FC'],symbols['.L150A1648'],max_steps=50)
    assert c.get(SP+0x80,8)==old and c.get(POOL+index*24,8)==0
    assert c.r[21]==POOL+index*24;canaries(c);cases+=1
c=setup();c.put(SP+0x50,64,4);c.run(symbols['.L150A15FC'],symbols['.L150A1648'],max_steps=50)
assert c.r[21]==0 and not any(POOL<=at<POOL+1536 for at,size in c.reads)
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((B/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),cache_bound=64,participant_indices=[0,15,16,31,32,63],asset_indices=[5,64,128,191],compiled_path_cases=cases+1,actual_active_queries_and_u64_shifts=True,callbacks_used=False,registers_stack_and_canaries_preserved=True,participants=16,high_count_gameplay_tested=False,limitation='Whole cache-hit functions and row save/clear segment executed. Geometry fallback and full gameplay remain separate.')
(R/(PREFIX+'-bounds-check.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
