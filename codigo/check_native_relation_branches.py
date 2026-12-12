"""Execute converted queries and their real branch-likely delays."""
from pathlib import Path
import re,struct,json,sys,hashlib
from mips_test_cpu import CPU
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
RAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER
EVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH
ROOT=Path(__file__).resolve().parent
actor_pool=EVENTS_RESERVE or '--cache-reserve' in sys.argv or '--byte-tables' in sys.argv or '--actor-pool' in sys.argv
host_hooks='--host-hooks' in sys.argv
variant='roster64' if ROSTER64 else 'contact_scan' if CONTACT_SCAN else 'event_init' if EVENT_INIT else 'cache_bounds' if CACHE_BOUNDS else 'capacity' if ACTOR_CAPACITY else 'ray_pipeline' if RAY_PIPELINE else 'ray_producer' if RAY_PRODUCER else 'ray_scratch' if RAY_SCRATCH else 'events' if EVENTS_RESERVE else 'cache' if '--cache-reserve' in sys.argv else 'byte_tables' if '--byte-tables' in sys.argv else 'actor_active' if '--active-mask' in sys.argv else 'actor_status' if '--status-mask' in sys.argv else 'actor_contact' if '--contact-mask' in sys.argv else 'actor_render' if '--render-mask' in sys.argv else 'actor_effects' if '--effects-reserve' in sys.argv else 'actor_scratch' if '--scratch-reserve' in sys.argv else 'actor_pool' if actor_pool else 'host_hooks' if host_hooks else 'relations'
build=ROOT/f'cbfd-native-source/mods/participant_vectors_{variant}/build'
mapping=(build/'mod.map').read_text();raw=(build/'mod_binary.bin').read_bytes()
game=(ROOT/'game.bin').read_bytes();RESOURCE=0x80180000
def symbol(name):
    match=re.search(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+'+re.escape(name)+r'$',mapping,re.M)
    assert match,name
    return int(match[1],16)
class BranchCPU(CPU):
    def word(self,pc):return struct.unpack_from('>I',self.code,pc-0x81000000)[0]
    def simple(self,w):
        op=w>>26;fn=w&63;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31
        if op==0 and fn==0x10:self.r[rd]=self.hi
        elif op==0 and fn==0x12:self.r[rd]=self.lo
        elif op==0 and fn==0x11:self.hi=self.r[rs]
        elif op==0 and fn==0x13:self.lo=self.r[rs]
        elif op==0 and fn==6:self.r[rd]=self.r[rt]>>(self.r[rs]&31)
        elif op==0 and fn==0x2A:
            a,b=self.r[rs],self.r[rt]
            self.r[rd]=int((a-0x100000000 if a&0x80000000 else a)<(b-0x100000000 if b&0x80000000 else b))
        else:super().simple(w)
c=BranchCPU(raw);c.hi=0x12345678;c.lo=0x90ABCDEF
for i,value in enumerate(raw):c.put(0x81000000+i,value,1)
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80702000)]
c.put(0x800D23B0,RESOURCE,4)
relation=symbol('conker_native_relations')
c.put(relation+12,RESOURCE,4);c.put(relation+20,1,4)
audit=json.loads((ROOT/'native-relations-audit.json').read_text());cases=0
word_banks=None;converted_delays=0
if ROSTER64:import native_word_banks_support as word_banks
for item in audit['sites']:
    if item['kind']!='query':continue
    pc=int(item['pc'],16)
    for row,col in ((0,0),(15,15),(16,31),(63,63)):
        for flags in range(4):
            for i in range(4):c.put(relation+48+row*16+i*4,0,4)
            for b in range(2):
                if flags&(1<<b):c.put(relation+48+row*16+(b*2+(col>>5))*4,1<<(col&31),4)
            c.r=[0]+[0x806F0000+i*64 for i in range(1,32)]
            c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
            source,reg=item['row_source']
            if source=='stack':c.put(c.r[29]+reg,row,4)
            else:c.r[reg]=row if source=='direct' else row*4+(RESOURCE if source=='pointer' else 0)
            c.r[item['column_register']]=col
            start=symbol(f'conker_relation_site_{pc:08X}');end=symbol(f'conker_relation_end_{pc:08X}')
            before=c.r[:];hi,lo=c.hi,c.lo
            c.run(start,end,max_steps=100000)
            filtered=flags&item['channels']
            value=((filtered&1)<<col)|((filtered&2)<<(15+col)) if col<16 else filtered
            expected=before[:];expected[item['result_register']]=value
            assert c.r==expected,(hex(pc),row,col,flags,'registers')
            assert (c.hi,c.lo)==(hi,lo)
            branch=c.word(end);op=branch>>26;rs=branch>>21&31;rt=branch>>16&31
            assert op==item['branch_opcode'] and rs==item['result_register'] and rt==0
            delay=struct.unpack_from('>I',game,pc-0x15000000+8)[0]
            converted=word_banks is not None and pc+8 in word_banks.delays
            if converted:assert c.word(end+4)==0,'Converted branch must have a NOP delay'
            else:assert c.word(end+4)==delay,'Original branch delay changed'
            taken=(value==0) if op in (4,20) else (value!=0)
            after=c.r[:]
            if taken or op<20:
                c.simple(delay);after=c.r[:];c.r=expected[:]
            if converted:
                stop=symbol('.L'+(item['target'][2:].upper() if taken else f'{pc+12:08X}'))
                converted_delays+=1
            else:
                delta=branch&65535;delta-=65536 if delta&32768 else 0
                stop=end+4+delta*4 if taken else end+8
            c.run(end,stop,max_steps=20000 if converted else 2)
            assert c.r==after,(hex(pc),row,col,flags,'branch delay')
            cases+=1
report={'result':'PASSED','real_query_and_branch_delay_cases':cases,
    'converted_word_delay_paths':converted_delays,
    'tested_mod_sha256':hashlib.sha256((build/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),
    'branch_likely_taken_and_annulled_paths_checked':True,'live_participants':16,
    'limitation':'Compiled query and branch fixtures; not full gameplay.'}
(ROOT/f'native-{variant.replace("_","-")}-branch-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
