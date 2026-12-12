"""Audit captured retail heap links and actor movement; no live process access."""
from pathlib import Path
import json, struct
R=Path(__file__).resolve().parent
def audit(path):
    ram=path.read_bytes()
    def u(p):
        assert 0x80000000<=p<=0x807ffffc,hex(p)
        return struct.unpack_from('>I',ram,p-0x80000000)[0]
    globals={hex(p):hex(u(p)) for p in range(0x800380a0,0x800380e0,4)}
    nodes=[];seen=set();p=u(0x800380b4);prev=0;errors=[]
    while p:
        if p in seen or not 0x80000000<=p<0x80800000:
            errors.append(['invalid/loop',hex(p)]);break
        seen.add(p)
        nxt,back,tag=u(p),u(p+4),u(p+8)
        size=tag&0xffffff;kind=tag>>24
        row=dict(address=hex(p),next=hex(nxt),previous=hex(back),kind=kind,size=size)
        if kind==0:row.update(free_next=hex(u(p+12)),free_previous=hex(u(p+16)))
        nodes.append(row)
        if back!=prev:errors.append(['backlink',row])
        if nxt and nxt!=p+12+size:errors.append(['size/next',row])
        prev,p=p,nxt
        if len(nodes)>100000:raise AssertionError('too many heap nodes')
    frees=[n for n in nodes if n['kind']==0]
    free_seen=[];free_nodes=[];p=u(0x800380b8);prev=0
    while p:
        if p in free_seen or not 0x80000000<=p<0x807ffff0:errors.append(['bad free chain',hex(p)]);break
        free_seen.append(p)
        free_nodes.append(dict(address=hex(p),next=hex(u(p)),previous=hex(u(p+4)),size=u(p+8),free_next=hex(u(p+12)),free_previous=hex(u(p+16))))
        if u(p+16)!=prev:errors.append(['free backlink',hex(p),hex(u(p+16)),hex(prev)])
        prev,p=p,u(p+12)
    if {int(n['address'],16) for n in frees}!=set(free_seen):errors.append(['free set mismatch'])
    reverse=[];p=u(u(0x800380bc));seen_reverse=set()
    while p:
        if p in seen_reverse or not 0x80000000<=p<0x807ffff0:errors.append(['reverse invalid',hex(p)]);break
        seen_reverse.add(p)
        reverse.append(dict(address=hex(p),next=hex(u(p)),previous=hex(u(p+4)),kind=u(p+8)>>24,size=u(p+8)&0xffffff))
        p=u(p+4)
    hist={}
    for n in nodes:
        k=str(n['kind']);x=hist.setdefault(k,dict(blocks=0,bytes=0));x['blocks']+=1;x['bytes']+=n['size']
    return dict(file=path.name,globals=globals,nodes=len(nodes),errors=errors,types=hist,free_total=sum(n['size'] for n in free_nodes),free_largest=max((n['size'] for n in free_nodes),default=0),free_count=len(free_nodes),free_tail=free_nodes[-5:],reverse_count=len(reverse),reverse_tail=reverse[-5:],tail=nodes[-5:]),dict(forward=nodes,reverse=reverse,free=free_nodes)

reports=[]
for name in ('native-roster64-v40-live-match-a-ram.bin','native-roster64-v40-live-match-b-ram.bin','native-roster64-v40-live-freeze-ram.bin','native-ram-47572.bin'):
    out,nodes=audit(R/name);reports.append(out)
    (R/(name.replace('-ram.bin','').replace('.bin','')+'-heap-nodes.json')).write_text(json.dumps(nodes,indent=2)+'\n')
stack=(R/'native-roster64-v40-halt-guest-stack.bin').read_bytes()
print('GUEST STACK starting80031420')
for off in range(0,0x240,16):print(f'{0x80031420+off:08X}', ' '.join(f'{x:08X}' for x in struct.unpack_from('>4I',stack,off)))
pool=0x810d0af0
mods=[(R/f'native-roster64-v40-live-{s}-mod.bin').read_bytes() for s in ('match-a','match-b','freeze')]
def actors(mod):
    out=[]
    for i in range(77):
        off=pool-0x81000000+i*812;a=mod[off:off+812]
        out.append(dict(index=i,kind=struct.unpack_from('>I',a,0)[0],id=a[0x3b],active=a[0x2fa],pos=struct.unpack_from('>fff',a,0x14),matrices=hex(struct.unpack_from('>I',a,0x1d4)[0]),aux=hex(struct.unpack_from('>I',a,0x2d0)[0]),state=hex(struct.unpack_from('>I',a,0x31c)[0])))
    return out
aa,bb,cc=map(actors,mods)
for a,b,c in zip(aa,bb,cc):a.update(pos_b=b['pos'],pos_freeze=c['pos'],moved=a['pos']!=b['pos'],aux_freeze=c['aux'])
report=dict(heap=reports,actors=aa,moving_bots=[a['index'] for a in aa[1:64] if a['moved']],raptors=[a for a in aa[:64] if a['kind']==31])
(R/'native-roster64-v40-heap-analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(heap=reports,moving_bots=report['moving_bots'],raptors=report['raptors']),indent=2))
