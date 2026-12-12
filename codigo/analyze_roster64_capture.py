"""Summarize paused automatic/fatal snapshots without attaching another debugger."""
from pathlib import Path
import json,sys,struct,ast,collections
R=Path(__file__).resolve().parent;phase=sys.argv[1]
monitor=json.loads((R/f'native-roster64-{phase}-exception.json').read_text())
node=next(n for n in ast.parse((R/'inspect_native_heap.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='audit')
ns={'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'heap_audit','exec'),ns)
items=monitor.get('requested_snapshots',[])+[e for e in monitor['exceptions'] if 'snapshot' in e]
out=[];last=None
for item in items:
    files=item['snapshot']
    if 'ram' not in files or 'mod' not in files:continue
    ram=Path(files['ram']).read_bytes();mod=Path(files['mod']).read_bytes()
    def get(p,n):
        if 0x80000000<=p and p+n<=0x80800000:return ram[p-0x80000000:p-0x80000000+n]
        if 0x81000000<=p and p+n<=0x81000000+len(mod):return mod[p-0x81000000:p-0x81000000+n]
        return b''
    def u(p):
        b=get(p,4);return struct.unpack('>I',b)[0] if len(b)==4 else None
    pool_at=mod.find(b'AP25\0\0\0\1');assert pool_at>=0
    pool=0x81000000+pool_at+32;n=ram[0x8FD8C];resource=u(0x800D23B0)
    event_at=mod.find(b'EV64\0\0\0\1\0\0\0@')
    actors=[]
    for i in range(min(n,64)):
        a=get(pool+i*812,812);state=struct.unpack_from('>I',a,0x31C)[0]
        model=struct.unpack_from('>I',a,0x144)[0];owner=a[0x65]
        resolved=u(pool+(owner-1)*812+0x144) if 1<=owner<=77 else model
        actors.append(dict(index=i,kind=struct.unpack_from('>I',a)[0],variant=a[4],id=a[0x3B],physical_id=a[0x13F],
            owner=owner,active=a[0x2FA],position=list(struct.unpack_from('>fff',a,0x14)),
            state=hex(state),model=hex(model),resolved_model=hex(resolved) if resolved is not None else None,
            radar_type=a[0x328],
            event_lives=mod[event_at+36+i*28+8] if event_at>=0 else None,
            event_health=mod[event_at+36+i*28+9] if event_at>=0 else None))
    row=dict(label=item.get('label','exception'),participants=n,resource=hex(resource),pool=hex(pool),actors=actors,
        actor_kinds=dict(collections.Counter(a['kind'] for a in actors)),actor_variants=dict(collections.Counter(a['variant'] for a in actors)),
        radar_types=dict(collections.Counter(a['radar_type'] for a in actors)),
        event_healths={str(k):dict(collections.Counter(a['event_health'] for a in actors if a['kind']==k)) for k in set(a['kind'] for a in actors)})
    if last and last['resource']==row['resource'] and last['participants']==n:
        row['positions_changed_since_previous']=[a['index'] for a,b in zip(actors,last['actors']) if a['position']!=b['position']]
    for magic,key,count,after in ((b'SR64','roles',1,288),(b'SC64','timers',2,544),
        (b'SP64','script_participants',9,2336),(b'OK64','object_kinds',1,288)):
        at=mod.find(magic+b'\0\0\0\1\0\0\0@')
        if at<0:continue
        header=struct.unpack_from('>8I',mod,at)
        row[key]=dict(address=hex(0x81000000+at),resource=hex(header[3]),initializations=header[4],stores=header[5],reads=header[6],
            canaries=[hex(header[7]),hex(struct.unpack_from('>I',mod,at+after)[0])],
            banks=[list(struct.unpack_from('>64I',mod,at+32+b*256)) for b in range(count)])
    at=mod.find(b'MP64\0\0\0\1')
    if at>=0:
        vals=struct.unpack_from('>12I',mod,at)
        row['motion']=dict(zip(('magic','version','matches','active','resource','participants','humans','samples','moved_low','moved_high','first_frame','last_frame'),vals))
    at=mod.find(b'VM64\0\0\0\1\0\0\0@')
    if at>=0 and at+296<=len(mod):
        links=dict(zip(('magic','version','capacity','script','resource','participants','patches','refusals','before'),struct.unpack_from('>9I',mod,at)))
        links['address']=hex(0x81000000+at)
        links['scratch20d0']=list(struct.unpack_from('>64I',mod,at+36))
        links['canaries']=[hex(links['before']),hex(struct.unpack_from('>I',mod,at+292)[0])]
        script=links['script']
        if 0x80000000<=script<=0x807FFB68:
            links['script_operands']={hex(o):hex(struct.unpack('>H',get(script+o,2))[0]) for o in (0x76,0x43E,0x446,0x44E,0x496)}
        row['script_links']=links
    heap,_=ns['audit'](Path(files['ram']))
    row['heap']={k:heap[k] for k in ('nodes','errors','free_total','free_largest','free_count')}
    out.append(row);last=row
report=dict(pid=monitor['pid'],snapshots=out,monitor_finished=monitor.get('monitor_finished',False),
    gameplay64_proven=False,limitation='Movement and allocated records do not prove visible models, correct AI or match stability.')
(R/f'native-roster64-{phase}-capture-analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps([dict(label=r['label'],participants=r['participants'],kinds=r['actor_kinds'],radar_types=r['radar_types'],event_healths=r['event_healths'],
    heap=r['heap'],motion=r.get('motion'),changed=r.get('positions_changed_since_previous'),
    script_links={k:v for k,v in r.get('script_links',{}).items() if k!='scratch20d0'},
    banks={k:{j:r[k][j] for j in ('resource','initializations','stores','reads','canaries')} for k in ('roles','timers','script_participants','object_kinds') if k in r}) for r in out],indent=2))
