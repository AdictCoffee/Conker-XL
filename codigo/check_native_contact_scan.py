"""Compiled eligible77 scan, per-index wrappers and original continuation filters."""
from pathlib import Path
import re,json,struct,hashlib,ast,sys
from mips_test_cpu import CPU
import native_actor_pool_support as actors
import native_contact_scan_support as scan
R=Path(__file__).resolve().parent;PREFIX='native-roster64' if '--roster64' in sys.argv else 'native-contact-scan';B=R/('cbfd-native-source/mods/participant_vectors_roster64/build' if '--roster64' in sys.argv else 'cbfd-native-source/mods/participant_vectors_contact_scan/build');raw=(B/'mod_binary.bin').read_bytes()
S={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
tree=ast.parse((R/'check_native_render_mask.py').read_text());node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'scan_cpu','exec'),ns)
class Model(ns['RenderCPU']):
    def simple(self,w):
        if w>>26==0 and w&63==0x19:
            value=self.r[w>>21&31]*self.r[w>>16&31];self.hi=value>>32;self.lo=value&0xFFFFFFFF
        else:super().simple(w)
CONTACT=S['conker_native_contact_mask'];STATUS=S['conker_native_status_masks'];POOL=S['conker_native_actor_pool'];SP=0x806FFFA0
def setup(hits,removed=()):
    c=Model(raw);c.hi=0x12345678;c.lo=0x90ABCDEF;c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80700100)]
    c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=SP;c.r[31]=0xFFFFFFFF
    words=[sum(1<<(i&31) for i in hits if i>>5==w) for w in range(3)]
    for w,value in enumerate(words):c.put(CONTACT+52+w*4,value,4)
    flags=[sum(1<<(i&31) for i in removed if i>>5==w) for w in range(2)]
    for w,value in enumerate(flags):c.put(STATUS+44+w*4,value,4)
    c.put(0x800CC268,words[0],4);c.put(0x800D18A0,flags[0]&65535,2)
    c.r[6]=POOL;c.r[7]=812;c.r[16]=0x80500000
    for i in range(77):
        aux=0x80400000+i*0x400;c.put(POOL+i*812+0x31C,aux,4)
    return c
def guards(c):
    assert c.get(CONTACT+48,4)==0x434F4E31 and c.get(CONTACT+64,4)==0x434F4E32
    assert c.get(STATUS+40,4)==0x53545331 and c.get(STATUS+68,4)==0x53545332
wrappers=0
for pc,dest in scan.sites.items():
    for index in (*range(77),77,0xFFFFFFFF):
        for removed in ((),(index,) if index<64 else ()):
            c=setup((index,) if index<77 else (),removed);c.r[2]=index;before=c.r[:]
            c.run(S[f'conker_contact_scan_site_{pc:08X}'],S[f'conker_contact_scan_end_{pc:08X}'],max_steps=500)
            expected=before[:];expected[dest]=1<<(index&31) if index<77 and index not in removed else 0
            assert c.r==expected and (c.hi,c.lo)==(0x12345678,0x90ABCDEF)
            guards(c);wrappers+=1
searches=[]
for hits,removed,blocked in (((),(),()),((24,),(),()),((25,),(),()),((31,),(),()),((32,),(),()),((63,),(),()),((64,),(),()),((76,),(),()),((0,32,64),(),(0,32)),((0,32,76),(0,32),()),((32,63),(32,63),()),((31,32,63),(31,), (32,)),((76,),(),(76,))):
    c=setup(hits,removed)
    for index in blocked:c.put(POOL+index*812+0x65,1,1)
    eligible=sorted(set(hits)-set(removed)-set(blocked));wanted=eligible[0] if eligible else 77
    stop=S['.L150BDE28'] if wanted<77 else S['.L150BDE7C']
    c.run(S['.L150BDD70'],stop,max_steps=100000)
    assert c.r[2]==wanted,(hits,removed,blocked,c.r[2],wanted)
    if wanted<77:assert c.r[8]==POOL+wanted*812
    assert c.r[29]==SP;guards(c)
    searches.append(dict(hits=hits,eliminated=removed,blocked_by_original_parent_filter=blocked,selected=wanted))
class Original(Model):
    def word(self,pc):return actors.word(pc)
equivalent=0
for hits,removed,blocked in (((),(),()),((0,),(),()),((15,),(),()),((24,),(),()),((0,15,24),(0,),(15,)),((0,15),(0,15),())):
    wanted=sorted(set(hits)-set(removed)-set(blocked))
    for retail in (True,False):
        c=setup(hits,removed)
        if retail:c.__class__=Original
        for index in blocked:c.put(POOL+index*812+0x65,1,1)
        start=0x150BDD70 if retail else S['.L150BDD70']
        stop=(0x150BDE28 if wanted else 0x150BDE7C) if retail else S['.L150BDE28' if wanted else '.L150BDE7C']
        c.run(start,stop,max_steps=100000)
        assert c.r[2]==(wanted[0] if wanted else 25 if retail else 77)
        assert c.r[29]==SP;guards(c)
    equivalent+=1
c=setup(())
for pc,w in scan.counts.items():assert c.word(S[f'.L{pc:08X}'])==w
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((B/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),wrapper_cases=wrappers,search_cases=searches,original_low25_equivalence_cases=equivalent,compiled_contact_and_status_queries=True,original_actor_continuation_filter_executed=True,callbacks_used=False,no_index_aliasing=True,failure_index=77,registers_stack_hilo_and_guards_preserved=True,participants=16,high_count_gameplay_tested=False,limitation='Compiled search and continuation through actor selection. Later animation/damage services and full high-count gameplay remain separate.')
(R/(PREFIX+'-scan-check.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='search_cases'},indent=2))
