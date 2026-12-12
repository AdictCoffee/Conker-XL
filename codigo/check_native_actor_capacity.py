"""Execute compiled actor reset prefix and first free-slot scan, without gameplay."""
from pathlib import Path
import re,json,struct,hashlib,sys
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent
ROSTER64='--roster64' in sys.argv
CONTACT_SCAN='--contact-scan' in sys.argv or ROSTER64
EVENT_INIT='--event-init' in sys.argv or CONTACT_SCAN
CACHE_BOUNDS='--cache-bounds' in sys.argv or EVENT_INIT
PREFIX='native-roster64' if ROSTER64 else 'native-contact-scan' if CONTACT_SCAN else 'native-event-init' if EVENT_INIT else 'native-cache-bounds' if CACHE_BOUNDS else 'native-capacity'
B=ROOT/('cbfd-native-source/mods/participant_vectors_roster64/build' if ROSTER64 else 'cbfd-native-source/mods/participant_vectors_contact_scan/build' if CONTACT_SCAN else 'cbfd-native-source/mods/participant_vectors_event_init/build' if EVENT_INIT else 'cbfd-native-source/mods/participant_vectors_cache_bounds/build' if CACHE_BOUNDS else 'cbfd-native-source/mods/participant_vectors_capacity/build')
raw=(B/'mod_binary.bin').read_bytes()
symbols={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
build=json.loads((ROOT/(PREFIX+'-build.json')).read_text())
def word(pc):return struct.unpack_from('>I',raw,pc-0x81000000)[0]
for pc,w in build['capacity_words'].items():
    assert word(symbols['.L'+f'{int(pc,16):08X}'])==int(w,16),(pc,w)
POOL=symbols['conker_native_actor_pool'];SP=0x80700000
class Model(CPU):
    def word(self,pc):return word(pc)
m=Model(raw);m.allowed=[(SP-0x100,SP),(POOL,POOL+77*812)]
for i in range(78*812):m.put(POOL+i,0xA5,1)
call=symbols['.L150162C0'];w=word(call);assert w>>26==3
target=((call+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
def bzero(c):
    assert c.r[4:6]==[POOL,77*812]
    for i in range(c.r[5]):c.store(c.r[4]+i,0,1)
m.callbacks[target]=bzero
m.run(symbols['func_150162B0'],symbols['.L150162C8'])
assert not any(m.get(POOL+i,1) for i in range(77*812))
assert all(m.get(POOL+77*812+i,1)==0xA5 for i in range(812))
cases=[]
for free in (0,24,25,31,32,63,64,76,77):
    c=Model(raw);c.allowed=[(SP-0x100,SP)]
    for i in range(78):c.put(POOL+i*812,0 if i==free else 1,4)
    c.run(symbols['func_1505ED34'],symbols['.L1505ED78'])
    assert c.r[2]==free and c.r[6]==77,(free,c.r[2],c.r[6])
    actor_reads=[at for at,size in c.reads if POOL<=at<POOL+78*812]
    assert max(actor_reads)<POOL+77*812,'Sentinel inspected as a usable actor'
    cases.append(free)
report=dict(result='PASSED',tested_mod_sha256=hashlib.sha256((B/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),reviewed_capacity_words=len(build['capacity_words']),reset_bytes=77*812,sentinel_record_preserved=True,free_slot_cases=cases,failed_scan_returns77=True,participants=16,high_count_gameplay_tested=False,limitation='Actual compiled reset prefix with bzero callback and first free-slot scan; fallback actor reclamation and gameplay are not simulated.')
(ROOT/(PREFIX+'-core-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
