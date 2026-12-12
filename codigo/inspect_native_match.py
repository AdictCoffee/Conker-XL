"""Inspect native-port snapshots; does not rely on emulator page tables."""
from pathlib import Path
import struct,json,sys,math
ROOT=Path(__file__).resolve().parent
def inspect(path):
    data=path.read_bytes();assert len(data)==0x800000
    def word(at):return struct.unpack_from('>I',data,at)[0]
    def floating(at):return struct.unpack_from('>f',data,at)[0]
    count=data[0x8fd8c];assert 1<=count<=16
    resource=word(0xd23b0);base=0xcc2d0
    actors=[]
    for i in range(count):
        at=base+i*0x32c
        actors.append({'index':i,'actor_address':hex(0x80000000+at),'state':hex(word(at+0x31c)),
                       'position':[floating(at+off) for off in (0x14,0x18,0x1c)],
                       'actor_flags':hex(word(at))})
    assert all(math.isfinite(v) for a in actors for v in a['position'])
    assert all(int(a['actor_flags'],16)!=0 and 0x80000000<=int(a['state'],16)<0x80800000 for a in actors), 'Inactive actor or invalid state pointer'
    assert len({a['state'] for a in actors})==count, 'Aliased participant states'
    info={'snapshot':str(path),'participants':count,'humans':data[0x8fd90],
          'phase':data[0xe0b94],'resource':hex(resource),'actors':actors,
          'limitations':'Movement and captured fields do not prove complete mode stability.'}
    if 0x80000000<=resource<=0x807fd800:
        p=resource-0x80000000
        info['flags']=[word(p+0x5c+i*4) for i in range(count)]
        info['targets']=[word(p+0x11c+i*4) for i in range(count)]
        info['resource_participants']=word(p+0x10)
    return info
reports=[inspect(ROOT/name) for name in sys.argv[1:]]
if len(reports)==2:
    a,b=reports;assert a['participants']==b['participants'] and a['humans']==b['humans']
    count=a['participants'];humans=a['humans']
    moved=[i for i in range(humans,count) if a['actors'][i]['position']!=b['actors'][i]['position']]
    summary={'participants':count,'humans':humans,'bots':count-humans,'bots_moved':moved,
             'distinct_state_pointers':len({v['state'] for v in b['actors']}),
             'stable_resource':a['resource']==b['resource'],'reports':reports}
else:summary={'reports':reports}
(ROOT/'native-match-inspection.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='reports'},indent=2))
