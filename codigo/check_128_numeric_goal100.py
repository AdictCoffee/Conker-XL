# Adapted from v55 for224; see raptor128-regression-provenance.json
from pathlib import Path
import sys,ast,re,struct,json,hashlib
R=Path(sys.argv[1]);sys.path.insert(0,str(R));from mips_test_cpu import CPU
B=R/'cbfd-native-source/mods/numeric_options64/build';raw=(B/'mod_binary.bin').read_bytes()
S={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
node=next(n for n in ast.parse((R/'check_native_render_mask.py').read_text()).body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'goal_cpu','exec'),ns)
class Model(ns['RenderCPU']):
    def simple(self,w):
        if w>>26==0 and w&63==0x2A:
            rs=w>>21&31;rt=w>>16&31;rd=w>>11&31
            def signed(v):return v-0x100000000 if v&0x80000000 else v
            self.r[rd]=int(signed(self.r[rs])<signed(self.r[rt]))
        else:super().simple(w)
cases=[]
for mode,max_value,active,expected in ((2,40,1,1),(2,100,1,1),(2,5,1,1),(2,40,0,7),(1,40,1,7),(0,40,1,7),(2,41,1,7)):
    c=Model(raw);c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
    c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1);c.put(0x800BE616,active,1)
    c.put(0x8008FE96,max_value,1);c.put(0x800E0BF2,7,1)
    for address in (0x8008FE95,0x8008FE97,0x800E0BF1,0x800E0BF3):c.put(address,0xA5,1)
    c.put(0x800AB740,2,1);c.put(0x800AB742,12,1);c.put(0x800AB747,2,1)
    c.run(S['configure_numeric_pilot'],0xFFFFFFFF,max_steps=10000)
    assert c.get(0x800E0BF2,1)==expected
    assert c.get(0x8008FE96,1)==(5 if expected==1 else max_value)
    if expected==1:assert c.get(0x8008FE7E,1)==1 and c.get(0x8008FE86,1)==6 and c.get(0x800E0BE2,1)==6
    assert c.get(0x800AB742,1)==224 and c.get(0x800AB747,1)==0
    assert all(c.get(a,1)==0xA5 for a in (0x8008FE95,0x8008FE97,0x800E0BF1,0x800E0BF3))
    cases.append(dict(mode=mode,original_max=max_value,active=active,goal=expected))
report=dict(result='PASSED',numeric_mod_sha256=hashlib.sha256((B/'conker_numeric_pilot.nrm').read_bytes()).hexdigest(),raptor_goal='1..5 x100',
            compiled_hook_cases=cases,neighbors_preserved=True,callbacks=False,live_menu_verified=False)
(R/'raptor128-numeric-check.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
