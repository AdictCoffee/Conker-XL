"""Execute status64 helpers and compare real wrappers with retail low16 code."""
from pathlib import Path
import json,re,struct,hashlib,ast,sys
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
ACTOR_CAPACITY='--actor-capacity' in sys.argv or CACHE_BOUNDS
RAY_PIPELINE='--ray-pipeline' in sys.argv or ACTOR_CAPACITY
RAY_PRODUCER='--ray-producer' in sys.argv or RAY_PIPELINE
RAY_SCRATCH='--ray-scratch' in sys.argv or RAY_PRODUCER
EVENTS_RESERVE='--events-reserve' in sys.argv or RAY_SCRATCH
CACHE_RESERVE='--cache-reserve' in sys.argv or EVENTS_RESERVE
BYTE_TABLES='--byte-tables' in sys.argv or CACHE_RESERVE
ACTIVE_MASK='--active-mask' in sys.argv or BYTE_TABLES
from mips_test_cpu import CPU
import native_status_mask_support as status
ROOT=Path(__file__).resolve().parent
BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_status/build'
if ACTIVE_MASK:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_actor_active/build'
if BYTE_TABLES:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_byte_tables/build'
if CACHE_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache/build'
if EVENTS_RESERVE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_events/build'
if RAY_SCRATCH:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_scratch/build'
if RAY_PRODUCER:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_producer/build'
if RAY_PIPELINE:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_ray_pipeline/build'
if ACTOR_CAPACITY:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_capacity/build'
if CACHE_BOUNDS:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_cache_bounds/build'
if EVENT_INIT:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_event_init/build'
if CONTACT_SCAN:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_contact_scan/build'
if ROSTER64:BUILD=ROOT/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(BUILD/'mod_binary.bin').read_bytes()
symbols={n:int(a,16) for a,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(BUILD/'mod.map').read_text(),re.M)}
tree=ast.parse((ROOT/'check_native_render_mask.py').read_text())
node=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'status_cpu','exec'),ns)
class StatusCPU(ns['RenderCPU']):
    def simple(self,w):
        if w>>26==0 and w&63==0x26:
            self.r[w>>11&31]=self.r[w>>21&31]^self.r[w>>16&31];self.r[0]=0
        else:super().simple(w)
class RetailCPU(StatusCPU):
    def word(self,pc):return status.actors.word(pc)
c=StatusCPU(raw);c.hi=0x12345678;c.lo=0x89ABCDEF
c.allowed=[(0x81000000,0x81400000),(0x806FE000,0x80700400),(0x800D18A0,0x800D18A4),(0x800E0BCC,0x800E0BCE)]
state=symbols['conker_native_status_masks'];words=state+44
legacy=[0x800D18A0,0x800D18A2,0x800E0BCC]
def canaries():assert c.get(state+40,4)==0x53545331 and c.get(state+68,4)==0x53545332
def seed(bank,bits):
    c.put(words+bank*8,bits&0xFFFFFFFF,4);c.put(words+bank*8+4,bits>>32,4);c.put(legacy[bank],bits&65535,2)
def value(bank):return c.get(words+bank*8,4)|(c.get(words+bank*8+4,4)<<32)
def registers():
    c.r=[0]+[0x80500000+i*64 for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
def invoke(name,args=()):
    registers()
    for i,v in enumerate(args):c.r[4+i]=v
    c.run(symbols[name],0xFFFFFFFF,max_steps=2000);canaries();return c.r[2]
helper_cases=0
for bank in range(3):
    for index in list(range(64))+[64,77,0xFFFFFFFF]:
        seed(bank,0)
        out=invoke('native_status_update',(bank,index,1));expected=1<<index if index<64 else 0
        assert value(bank)==expected and c.get(legacy[bank],2)==expected&65535 and out==expected&65535
        assert invoke('native_status_word',(bank,index))==(expected>>(32*(index>>5)) if index<64 else 0)
        assert invoke('native_status_any',(bank,))==((expected&0xFFFFFFFF)|(expected>>32))
        invoke('native_status_update',(bank,index,0));assert value(bank)==0 and c.get(legacy[bank],2)==0
        canaries();helper_cases+=1
for bank in range(3):
    seed(bank,0xA5A55A5AFF00F0F0);invoke('native_status_clear',(bank,));assert value(bank)==0
for bank in range(3):c.put(legacy[bank],0x1234+bank,2);c.put(words+bank*8+4,0xFFFFFFFF,4)
invoke('native_status_reset')
assert [value(bank) for bank in range(3)]==[0x1234,0x1235,0x1236]

def setup(pc,q,index,other,seedbits):
    for bank in range(3):seed(bank,seedbits)
    registers();c.hi=0x13572468;c.lo=index
    kind,count,item=status.sites[pc]
    if kind=='query':
        if item.get('indices'):
            c.r[19]=index;c.r[5]=other;c.r[8]=(1<<(index&31))|(1<<(other&31))
        else:
            c.r[item['index']]=index
            first=status.actors.word(pc)
            if first>>26 not in (33,37):
                last=status.actors.word(pc+(count-1)*4);maskreg=last>>21&31;c.r[maskreg]=seedbits&65535
                shift=first;c.r[shift>>16&31]=1
            elif count==2:c.r[3]=1<<(index&31)
        first=status.actors.word(pc)
        if first>>26 in (33,37):
            base=c.r[first>>21&31];delta=first&65535;delta-=65536 if delta&32768 else 0
            c.put((base+delta)&0xFFFFFFFF,seedbits&65535,2)
    elif kind=='write':
        bank=item['bank'];ix=item['index'];bit=1<<(index&31)
        if ix is None:c.put(c.r[29]+0x148,index,4)
        else:c.r[ix]=index
        if pc in (0x1507D6B8,0x15055D98):c.r[2]=legacy[0];c.r[13]=1
        elif pc==0x1507DCD8:c.r[9]=legacy[1];c.r[10]=(seedbits&65535)&~bit
        elif pc==0x1508E908:c.r[2]=legacy[0];c.r[15]=(seedbits&65535)&~bit
        elif pc==0x1508E910:c.r[10]=legacy[1];c.r[25]=(seedbits&65535)|bit
        elif pc==0x1508E914:c.r[2]=legacy[0];c.r[24]=(seedbits&65535)|bit
        elif pc==0x151E8B10:c.r[19]=legacy[2];c.r[1]=0x800E0000;c.r[25]=1;c.put(c.r[16]+0x128,0x5A,1)
        elif pc==0x151E8C30:c.r[19]=legacy[2];c.r[1]=0x800E0000;c.r[12]=seedbits&65535;c.r[17]=bit;c.put(c.r[29]+0x12C,0x55AA0011,4)
    else:
        c.r[1]=0x800D0000;c.r[19]=legacy[2]
    return kind,count,item

low_cases=0;high_cases=0
for pc,(kind,count,q) in status.sites.items():
    for index in range(16):
        for bits in (0,0xFFFF,0x55AA):
            other=(index+7)%16;setup(pc,q,index,other,bits)
            old=RetailCPU(b'');old.mem=c.mem.copy();old.r=c.r[:];old.hi=c.hi;old.lo=c.lo;old.allowed=c.allowed[:]
            old.run(pc,pc+count*4,max_steps=20)
            beforehi, beforelo=c.hi,c.lo
            c.run(symbols[f'conker_status_site_{pc:08X}'],symbols[f'conker_status_end_{pc:08X}'],max_steps=3000)
            assert c.r==old.r,(hex(pc),index,[(r,hex(c.r[r]),hex(old.r[r])) for r in range(32) if c.r[r]!=old.r[r]])
            assert (c.hi,c.lo)==(beforehi,beforelo)
            if pc==0x15055D98:
                # Original SH is the following branch delay; the helper has
                # already mirrored its update before evaluating that branch.
                old.simple(status.actors.word(0x15055DB0))
            assert all(c.get(a,2)==old.get(a,2) for a in legacy),(hex(pc),index,bits,[(hex(a),c.get(a,2),old.get(a,2)) for a in legacy])
            canaries();low_cases+=1
    for index in (16,24,31,32,63,64,77,0xFFFFFFFF):
        bits=0xA5A55A5A55AA00FF;other=32 if index!=32 else 15
        kind,count,item=setup(pc,q,index,other,bits)
        before=c.r[:];hi,lo=c.hi,c.lo
        c.run(symbols[f'conker_status_site_{pc:08X}'],symbols[f'conker_status_end_{pc:08X}'],max_steps=3000)
        if kind=='query':
            indices=item.get('indices',[item.get('index')]);expected=0
            for reg in indices:
                ix=before[reg]
                if ix<64 and bits&(1<<ix):expected|=1<<(ix&31)
            assert c.r[item['result']]==expected,(hex(pc),index,hex(c.r[item['result']]),hex(expected))
        elif kind=='write':
            expected=bits
            if index<64:expected=bits|(1<<index) if item['operation'] else bits&~(1<<index)
            assert value(item['bank'])==expected,(hex(pc),index,hex(value(item['bank'])),hex(expected))
        else:assert value(item['bank'])==0
        assert (c.hi,c.lo)==(hi,lo) and c.r[29]==before[29] and c.r[31]==before[31]
        assert all(c.get(a,2)==value(bank)&65535 for bank,a in enumerate(legacy))
        canaries();high_cases+=1
routes=0
for pc,r in status.tables.items():
    for target in r['unique_targets']:
        registers();c.r[r['register']]=int(target,16);before=c.r[:]
        c.run(symbols[f'conker_status_dispatch_{pc:08X}'],symbols[f'conker_status_target_{int(target,16):08X}'],max_steps=200)
        assert c.r==before;routes+=1
    registers();c.r[r['register']]=0xDEADBEEF
    try:c.run(symbols[f'conker_status_dispatch_{pc:08X}'],0xFFFFFFFF,max_steps=200)
    except AssertionError as e:assert 'Unsupported instruction0000000d' in str(e)
    else:raise AssertionError('Invalid status dispatch target accepted')
registers();before=c.r[:];hi,lo=c.hi,c.lo
for bank in range(3):c.put(legacy[bank],bank+0x55AA,2);c.put(words+bank*8+4,0xFFFFFFFF,4)
c.run(symbols['conker_status_reset_site'],symbols['conker_status_reset_end'],max_steps=2000)
assert c.r==before and (c.hi,c.lo)==(hi,lo)
assert [value(bank) for bank in range(3)]==[bank+0x55AA for bank in range(3)]
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((BUILD/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),helper_cases=helper_cases,retail_low16_wrapper_cases=low_cases,high_and_invalid_wrapper_cases=high_cases,native_dispatch_routes=routes,actor_initialization_wrapper_preserves_registers=True,status_bits=64,participants=16,high_count_gameplay_tested=False,limitations=['Aggregate script API1509FE8C still pending','Native camera forwarding not gameplay-validated'])
(ROOT/('native-roster64-status-check.json' if ROSTER64 else 'native-contact-scan-status-check.json' if CONTACT_SCAN else 'native-event-init-status-check.json' if EVENT_INIT else 'native-cache-bounds-status-check.json' if CACHE_BOUNDS else 'native-capacity-status-check.json' if ACTOR_CAPACITY else 'native-ray-pipeline-status-check.json' if RAY_PIPELINE else 'native-ray-producer-status-check.json' if RAY_PRODUCER else 'native-ray-scratch-status-check.json' if RAY_SCRATCH else 'native-events-status-check.json' if EVENTS_RESERVE else 'native-cache-status-check.json' if CACHE_RESERVE else 'native-byte-tables-status-check.json' if BYTE_TABLES else 'native-actor-active-status-check.json' if ACTIVE_MASK else 'native-actor-status-mask-check.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
