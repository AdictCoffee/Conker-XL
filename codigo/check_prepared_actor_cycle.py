"""Private compiled-byte overlay proof. No game/package/memory mutation."""
from pathlib import Path
import re,json,struct,ast,hashlib
from mips_test_cpu import CPU
import native_actor_index_bounds_support as bounds
R=Path(__file__).resolve().parent;B=R/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
original=(B/'mod_binary.bin').read_bytes();raw=bytearray(original)
S={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
for pc in (0x1503F98C,0x1503F9CC):struct.pack_into('>I',raw,S[f'.L{pc:08X}']-0x81000000,bounds.changes[pc])
tree=ast.parse((R/'check_native_render_mask.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'cycle_cpu','exec'),ns)
class Model(ns['RenderCPU']):
    def simple(self,w):
        if w>>26==0 and w&63==0x19:
            value=self.r[w>>21&31]*self.r[w>>16&31];self.hi=value>>32;self.lo=value&0xFFFFFFFF
        else:super().simple(w)
POOL=S['conker_native_actor_pool'];cases=0
for current in (0,24,25,31,32,63,64,76):
    for target in (None,0,24,25,31,32,63,64,76):
        c=Model(raw);c.hi=0;c.lo=0;c.allowed=[(0x800C67F1,0x800C67F2)]
        c.r[31]=0xFFFFFFFF;c.put(0x800C67F0,1,1);c.put(0x800C67F1,current,1)
        for i in range(77):c.put(POOL+i*812+0xF8,0x800000 if i==target else 0,4)
        c.run(S['func_1503F964'],0xFFFFFFFF,max_steps=5000)
        expected=current if target is None or target==current else target
        assert c.get(0x800C67F1,1)==expected,(current,target,expected)
        actor_reads=[at for at,size in c.reads if POOL<=at<POOL+78*812]
        assert actor_reads and max(actor_reads)<POOL+77*812
        assert c.r[29]==0x80700000 and c.r[31]==0xFFFFFFFF;cases+=1
report=dict(result='PASSED private prototype',installed_mod_sha256=hashlib.sha256((B/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),prototype_instruction_overlay={hex(pc):hex(bounds.changes[pc]) for pc in (0x1503F98C,0x1503F9CC)},cycle_cases=cases,actor_indices=[0,24,25,31,32,63,64,76],wrap_at77=True,sentinel_never_read=True,reviewed_future_guard_sites=list(map(hex,bounds.changes)),package_changed=False,process_changed=False,runtime_tested=False,limitation='Two cyclic iterator guards executed in a private code overlay. Six other guards need compiled path fixtures after integration; no high-count gameplay.')
(R/'native-prepared-actor-cycle-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
