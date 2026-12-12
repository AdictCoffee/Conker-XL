"""Compare two real RAM captures for the16-participant relocation rehearsal."""
from pathlib import Path
import struct,sys,json
ROOT=Path(__file__).resolve().parent
a,b=Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes()
label=sys.argv[3] if len(sys.argv)>3 else 'v3'
assert label in ('v3','v4','capacity77-v1','capacity77-v2','tables64-v1','tables64-v2','tables64-v3','raycast77-v1','status64-v1','pages510-v1','contact77-v1','contact77-v2','render77-v1','floats64-v1','candidates64-v1','relations64-v1','ranking64-v1','vectors64-v1')
assert len(a)==len(b)==0x800000
BASE=0x418000 if label.startswith(('capacity77-','tables64-','raycast77-','status64-','pages510-','contact77-','render77-','floats64-','candidates64-','relations64-','ranking64-','vectors64-')) else 0x410000
for ram in (a,b):
    assert ram[0x8fd8c]==16 and ram[0x8fd90]==1
    assert struct.unpack_from('>I',ram,0x2be04)[0]==0,'Guest OS fault context is present'
    assert ram[0x3330:0x3334].hex()=='27bdffd8','Graphics-task entry was corrupted'
    for page in range(511 if label in ('pages510-v1','contact77-v1','contact77-v2','render77-v1','floats64-v1','candidates64-v1','relations64-v1','ranking64-v1','vectors64-v1') else 508):
        address=struct.unpack_from('>I',ram,0x43b40+page*8)[0]
        assert not address or (address%4096==0 and 0<address<0x400000),f'Guest code page {page} has invalid pointer {address:08x}'
actors=[]
for index in range(16):
    at=BASE+index*0x32c
    state_a,state_b=struct.unpack_from('>I',a,at)[0],struct.unpack_from('>I',b,at)[0]
    pa,pb=struct.unpack_from('>I',a,at+0x31c)[0],struct.unpack_from('>I',b,at+0x31c)[0]
    assert state_a and state_b and 0x80000000<=pa<0x80800000 and 0x80000000<=pb<0x80800000
    xyz_a,xyz_b=struct.unpack_from('>3f',a,at+0x14),struct.unpack_from('>3f',b,at+0x14)
    actors.append({'index':index,'actor_address':hex(0x80000000+at),'state_pointer_a':hex(pa),
        'state_pointer_b':hex(pb),'position_a':xyz_a,'position_b':xyz_b,'moved':xyz_a!=xyz_b})
assert len({v['state_pointer_a'] for v in actors})==16
assert len({v['state_pointer_b'] for v in actors})==16
assert not any(a[0xcc2d0:0xd1548]) and not any(b[0xcc2d0:0xd1548]),'Old actor pool still contains writes'
report={'participants':16,'humans':1,'bots':15,'new_actor_base':hex(0x80000000+BASE),'graphics_task_entry_intact':True,
    'guest_faults_present':False,'old_actor_pool_zero':True,'distinct_state_pointers':16,
    'bots_with_position_changes':sum(v['moved'] for v in actors[1:]),'actors':actors,
    'limitations':['Does not verify match completion, all maps, scoring or all respawn paths.',
        'Roster still16 participants;64 is not implemented. Internal actor capacity may be larger.']}
(ROOT/f'relocated-{label}-match-runtime-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='actors'},indent=2))


