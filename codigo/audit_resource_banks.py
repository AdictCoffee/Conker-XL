"""Bounded provenance after loading the multiplayer resource pointer.

Offsets are candidates, not inferred array sizes. Loaded pointers, stack
spills/reloads and indirect jumps require manual follow-up.
"""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parent
raw=(ROOT/'raptor16-contact77-v1-game.bin').read_bytes()
size=json.loads((ROOT/'rom_inventory.json').read_text())['code_size']
words=struct.unpack('>'+str(size//4)+'I',raw[:size]);BASE=0x15000000
SAVED=set(range(16,24))|{28,29,30}
LOADS={32,33,34,35,36,37,38,39,48,49,52,55};STORES={40,41,42,43,46,56,57,60,63}
def fields(w):return w>>26,(w>>21)&31,(w>>16)&31,(w>>11)&31,w&63
def written(w):
    op,rs,rt,rd,fn=fields(w)
    if op==0 and fn not in (8,12,13,17,19,24,25,26,27,28,29,30,31):return {rd}
    if op in LOADS|{8,9,10,11,12,13,14,15,24,25,26,27}:return {rt}
    if op in (16,17,18) and rs in (0,1,2):return {rt}
    return {31} if op==3 else set()
def flow(at):
    w=words[at];op,rs,rt,rd,fn=fields(w);si=(w&65535)-(65536 if w&32768 else 0)
    if op in (2,3):return ('call',[at+2]) if op==3 else ('jump',[((((BASE+at*4+4)&0xf0000000)|((w&0x3ffffff)<<2))-BASE)//4])
    if op==0 and fn in (8,9):return ('call',[at+2]) if fn==9 else ('jump',[])
    if op==17 and rs==8:return ('likely' if rt&2 else 'branch'),[at+1+si,at+2]
    if op in (4,5,6,7,20,21,22,23) or (op==1 and rt in (0,1,2,3,16,17,18,19)):
        if op==4 and rs==rt:return 'jump',[at+1+si]
        return ('likely' if op in (20,21,22,23) or op==1 and rt in (2,3,18,19) else 'branch'),[at+1+si,at+2]
    return 'normal',[at+1]
refs=json.loads((ROOT/'computed-resource-pointer-refs.json').read_text())['accesses']
origins=sorted({(int(r['pc'],16)-BASE)//4 for r in refs if r['access']=='read' and r['opcode']==35 and not r['indexed']})
found=set();calls=set();bounds=[]
for origin in origins:
    reg=(words[origin]>>16)&31
    kind,targets=flow(origin-1)
    starts=[origin+1] if kind=='normal' else ([origin+1] if reg in SAVED else []) if kind=='call' else targets[:1] if kind=='likely' else targets
    queue=[(at,reg,0,False) for at in starts];seen=set()
    def transfer(at,r,delta,indexed):
        if not 0<=at<len(words):return []
        w=words[at];op,rs,rt,rd,fn=fields(w);si=(w&65535)-(65536 if w&32768 else 0)
        if rs==r and op in LOADS|STORES:
            offset=delta+si
            if 0<=offset<0x1900:found.add((origin,at,offset,indexed,'read' if op in LOADS else 'write',op))
        result=[] if r in written(w) else [(r,delta,indexed)]
        if op==9 and rs==r:
            # Retain the origin of incremented array pointers instead of
            # inventing adjacent banks along unconstrained loop paths.
            if delta and si in (4,8,12,16,-4,-8,-12,-16):result.append((rt,delta,True))
            elif 0<=delta+si<0x1900:result.append((rt,delta+si,indexed))
        if op==0 and r in (rs,rt) and fn in (33,37):
            other=rt if rs==r else rs
            if fn==33 or other==0:result.append((rd,delta,indexed or other!=0))
        return list(set(result))
    while queue:
        state=queue.pop();at,r,delta,indexed=state
        if state in seen or not 0<=at<len(words):continue
        if len(seen)>=20000:bounds.append(hex(BASE+origin*4));break
        seen.add(state);kind,targets=flow(at)
        for nr,nd,ni in transfer(at,r,delta,indexed):
            if kind=='normal':queue.append((at+1,nr,nd,ni));continue
            if kind=='likely':queue.append((targets[1],nr,nd,ni))
            for dr,dd,di in transfer(at+1,nr,nd,ni):
                if kind=='call':
                    if dr in (4,5,6,7):calls.add((origin,at,dr,dd,di))
                    if dr not in SAVED:continue
                for dest in targets[:1] if kind=='likely' else targets:queue.append((dest,dr,dd,di))
rows=[{'origin_load':hex(BASE+o*4),'pc':hex(BASE+at*4),'resource_offset':hex(delta),'indexed':idx,'access':access,'opcode':op} for o,at,delta,idx,access,op in sorted(found)]
report={'source':'raptor16-contact77-v1-game.bin','resource_pointer_load_origins':len(origins),'bounded_origins':bounds,
    'limitations':['Offsets do not establish array dimensions or index bounds','Loop pointer increments normalized to original bank','Stack spills and loaded pointers not followed','Indirect jumps and interprocedural aliases not followed','No ROM or process mutation'],
    'accesses':rows,'resource_argument_calls':[{'origin_load':hex(BASE+o*4),'call_pc':hex(BASE+pc*4),'argument_register':r,'resource_offset':hex(delta),'indexed':idx} for o,pc,r,delta,idx in sorted(calls)]}
(ROOT/'computed-resource-bank-refs.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'resource_pointer_load_origins':len(origins),'unique_memory_accesses':len({r['pc'] for r in rows}),'resource_offsets':sorted({r['resource_offset'] for r in rows},key=lambda x:int(x,16)),'argument_calls':len(calls),'bounded_origins':bounds},indent=2))
