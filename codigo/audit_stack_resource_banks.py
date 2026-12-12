"""Read-only resource provenance with stack-spill/reload tracking.

Explores both branch outcomes; offsets/indexed flags remain hypotheses.
No callee bodies or dynamically computed field selectors are followed.
"""
from pathlib import Path
import struct,json,sys
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent;BASE=0x15000000
retail=len(sys.argv)>1 and sys.argv[1]=='retail';exact='exact' in sys.argv
raw=(ROOT/'game.bin').read_bytes()[:0x1fa130] if retail else b''.join(unpack((ROOT/'raptor16-ranking64-v1.z64').read_bytes(),511)[0])
words=struct.unpack('>'+str(len(raw)//4)+'I',raw)
SAVED=set(range(16,24))|{28,29,30}
LOADS={32,33,34,35,36,37,38,39,48,49,52,53,55};STORES={40,41,42,43,46,56,57,60,61,63}
def fields(w):return w>>26,(w>>21)&31,(w>>16)&31,(w>>11)&31,w&63
def written(w):
    op,rs,rt,rd,fn=fields(w)
    if op==0 and fn not in (8,12,13,17,19,24,25,26,27,28,29,30,31):return {rd}
    # LWC1/LDC1 target the independent FPR bank, never the numbered GPR.
    if op in (LOADS-{49,53})|{8,9,10,11,12,13,14,15,24,25,26,27}:return {rt}
    if op in (16,17,18) and rs in (0,1,2):return {rt}
    return {31} if op==3 else set()
def flow(at):
    w=words[at];op,rs,rt,rd,fn=fields(w);si=(w&65535)-(65536 if w&32768 else 0)
    if op in (2,3):return ('call',[at+2]) if op==3 else ('jump',[((((BASE+at*4+4)&0xf0000000)|((w&0x3ffffff)<<2))-BASE)//4])
    if op==0 and fn in (8,9):return ('call',[at+2]) if fn==9 else ('jump',[])
    if op==17 and rs==8:return ('likely' if rt&2 else 'branch'),[at+1+si,at+2]
    if op in (4,5,6,7,20,21,22,23) or op==1:
        if op==4 and rs==rt:return 'jump',[at+1+si]
        return ('likely' if op in (20,21,22,23) or op==1 and rt in (2,3,18,19) else 'branch'),[at+1+si,at+2]
    return 'normal',[at+1]
refs=json.loads((ROOT/('retail-resource-pointer-fpr-fixed.json' if retail else 'resource-pointer-fpr-fixed.json')).read_text())['accesses']
origins=sorted({(int(r['pc'],16)-BASE)//4 for r in refs if r['access']=='read' and r['opcode']==35 and not r['indexed']})
found=set();calls=set();bounds=[];returns=set()
for origin in origins:
    reg=(words[origin]>>16)&31
    kind,targets=flow(origin-1)
    starts=[origin+1] if kind=='normal' else ([origin+1] if reg in SAVED else []) if kind=='call' else targets[:1] if kind=='likely' else targets
    queue=[(at,reg,0,False) for at in starts];seen=set()
    def transfer(at,r,delta,indexed):
        if not 0<=at<len(words):return []
        w=words[at];op,rs,rt,rd,fn=fields(w);si=(w&65535)-(65536 if w&32768 else 0)
        # Stack token = 0x10000 + signed offset relative to current SP.
        if r>=0x8000:
            slot=r-0x10000
            result=[(r,delta,indexed)]
            if rs==29 and op in STORES and si==slot:result=[]
            if rs==29 and op==35 and si==slot:result.append((rt,delta,indexed))
            if op==9 and rs==29 and rt==29:result=[(r-si,delta,indexed)]
            return result
        if rs==r and op in LOADS|STORES:
            offset=delta+si
            if 0<=offset<0x2800:found.add((origin,at,offset,indexed,'read' if op in LOADS else 'write',op))
        result=[] if r in written(w) else [(r,delta,indexed)]
        if op==43 and rs==29 and rt==r:result.append((0x10000+si,delta,indexed))
        if op==9 and rs==r:
            if not exact and delta and si in (4,8,12,16,-4,-8,-12,-16):result.append((rt,delta,True))
            elif 0<=delta+si<0x2800:result.append((rt,delta+si,indexed))
        if op==0 and r in (rs,rt) and fn in (33,37):
            other=rt if rs==r else rs
            if fn==33 or other==0:result.append((rd,delta,indexed or other!=0))
        return list(set(result))
    while queue:
        state=queue.pop();at,r,delta,indexed=state
        if state in seen or not 0<=at<len(words):continue
        if len(seen)>=100000:bounds.append(hex(BASE+origin*4));break
        seen.add(state);kind,targets=flow(at)
        for nr,nd,ni in transfer(at,r,delta,indexed):
            if kind=='normal':queue.append((at+1,nr,nd,ni));continue
            if kind=='likely':queue.append((targets[1],nr,nd,ni))
            for dr,dd,di in transfer(at+1,nr,nd,ni):
                if words[at]==0x03e00008 and dr==2:returns.add((origin,at,dd,di))
                if kind=='call':
                    if dr in (4,5,6,7):calls.add((origin,at,dr,dd,di))
                    # Candidate audit: some leaf/internal calls preserve
                    # volatile registers. Retain aliases for manual review;
                    # this deliberately overapproximates the ABI.
                for dest in targets[:1] if kind=='likely' else targets:queue.append((dest,dr,dd,di))
rows=[{'origin_load':hex(BASE+o*4),'pc':hex(BASE+at*4),'resource_offset':hex(delta),'indexed':idx,'access':access,'opcode':op} for o,at,delta,idx,access,op in sorted(found)]
report={'source':'raptor16-ranking64-v1','bounded_origins':bounds,'accesses':rows,'returns':[{'origin':hex(BASE+o*4),'pc':hex(BASE+p*4),'offset':hex(d),'indexed':i} for o,p,d,i in sorted(returns)],'calls':[{'origin':hex(BASE+o*4),'pc':hex(BASE+p*4),'reg':r,'offset':hex(d),'indexed':i} for o,p,r,d,i in sorted(calls)],'limitations':['No callee or loaded-pointer tracking','Stack tokens follow paths independently; no full CPU simulation','No ROM/process mutation']}
(ROOT/(('retail-' if retail else '')+('exact-' if exact else '')+'stack-resource-bank-refs.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'origins':len(origins),'accesses':len({r['pc'] for r in rows}),'bounds':bounds,'vectors':[r for r in rows if int(r['resource_offset'],16) in (0x5c,0x11c)]},indent=2))
