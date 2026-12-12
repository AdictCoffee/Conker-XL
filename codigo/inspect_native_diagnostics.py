"""Summarize captured mod state and its bounded event ring; no live writes."""
from pathlib import Path
import struct,json,sys,collections
ROOT=Path(__file__).resolve().parent
reports=[]
for name in sys.argv[1:]:
    data=(ROOT/name).read_bytes();offset=data.find(b'BNAT\0\0\0\1')
    assert offset>=0
    header=struct.unpack_from('>14I',data,offset)
    magic,version,frames,count,resource,participants,humans,allocation,size,ok,*rest=header
    assert ok==1 and size==1024*1024
    events=[]
    for serial in range(max(0,count-4096),count):
        e=struct.unpack_from('>14I',data,offset+184+(serial%4096)*56)
        assert e[0]==serial
        events.append(e)
    call_offset=data.find(b'CALL\0\0\0\1')
    calls=[]
    if call_offset>=0:
        call_count=struct.unpack_from('>I',data,call_offset+8)[0]
        assert call_count<=32
        calls=[dict(zip(('pc','entries','returns'),struct.unpack_from('>3I',data,call_offset+12+i*12))) for i in range(call_count)]
        for call in calls:call['pc']=hex(call['pc'])
    reports.append({'snapshot':name,'frames':frames,'events':count,'participants':participants,
      'resource':hex(resource),'allocation':hex(allocation),'allocation_bytes':size,'hook_calls':calls,
      'flag_changes':sum(e[6]!=e[7] for e in events),'target_changes':sum(e[8]!=e[9] for e in events),
      'flags_cleared':sum(e[6]!=0 and e[7]==0 for e in events),
      'targets_selected':sum(e[8]!=e[9] and e[9]<participants for e in events),
      'owners_observed':dict(collections.Counter(hex(e[2]) for e in events)),
      'events_by_hook_and_phase':dict(collections.Counter(f'{e[3]:08X}/phase{e[4]}' for e in events)),
      'changes_inside_hooked_calls':dict(collections.Counter(hex(e[3]) for e in events if e[4]==1)),
      'flag_clears_inside_hooked_calls':dict(collections.Counter(hex(e[3]) for e in events if e[4]==1 and e[6]!=0 and e[7]==0)),
      'target_selections_inside_hooked_calls':dict(collections.Counter(hex(e[3]) for e in events if e[4]==1 and e[8]!=e[9] and e[9]<participants)),
      'limitation':'Entry/frame owner may be the last call rather than the writer; return changes can also occur in nested callees.'})
if len(reports)==2:
    assert reports[1]['frames']>reports[0]['frames'], 'Frame counter did not advance'
    assert reports[0]['resource']==reports[1]['resource']
    first={c['pc']:c for c in reports[0]['hook_calls']}
    reports[1]['hook_call_deltas']=[{'pc':c['pc'],'entries':c['entries']-first[c['pc']]['entries'],
        'returns':c['returns']-first[c['pc']]['returns']} for c in reports[1]['hook_calls'] if c['pc'] in first]
(ROOT/'native-diagnostics-inspection.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports,indent=2))
