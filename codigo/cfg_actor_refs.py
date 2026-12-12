"""Track LUI provenance along branch paths, including likely delay slots.

This inventories literal halves only, not a proof of complete relocation.
Indexed ADDU and register copies preserve high-half provenance. Calls stop
caller-saved values after executing their delay instruction.
"""
from pathlib import Path
from collections import defaultdict
import struct, json, sys
ROOT=Path(__file__).resolve().parent
INPUT=sys.argv[4] if len(sys.argv)>4 else 'game.bin'
game=(ROOT/INPUT).read_bytes()
size=json.loads((ROOT/'rom_inventory.json').read_text())['code_size']
words=list(struct.unpack('>'+str(size//4)+'I',game[:size]))
BASE=0x15000000
OLD,END=0x800cc2d0,0x800d1548
OUTPUT='cfg-actor-refs.json'
if len(sys.argv)>1:
    OLD,END=int(sys.argv[1],0),int(sys.argv[2],0)
    OUTPUT=sys.argv[3]
HIGHS={OLD>>16,(OLD+0x8000)>>16,(END-1)>>16,(END-1+0x8000)>>16}
MEMOPS={9,13,32,33,35,36,37,39,40,41,43,49,57,55,63}
SAVED={16,17,18,19,20,21,22,23,28,29,30}

def writes(w):
    op,rs,rt,rd,fn=w>>26,(w>>21)&31,(w>>16)&31,(w>>11)&31,w&63
    if op==0 and fn not in (8,12,13,17,19,24,25,26,27,28,29,30,31): return {rd}
    if op in (8,9,10,11,12,13,14,15,24,25,26,27,32,33,34,35,36,37,38,39,48,52,55): return {rt}
    if op in (16,17,18) and rs in (0,1,2): return {rt}
    if op==3: return {31}
    return set()

def flow(at):
    w=words[at]; op,rs,rt,fn=w>>26,(w>>21)&31,(w>>16)&31,w&63
    imm=w&65535; signed=imm if imm<32768 else imm-65536
    if op in (2,3):
        target=(((BASE+at*4+4)&0xf0000000)|((w&0x3ffffff)<<2))-BASE
        return 'call' if op==3 else 'jump',[at+2] if op==3 else [target//4]
    if op==0 and fn in (8,9): return ('call',[at+2]) if fn==9 else ('jump',[])
    if op==17 and rs==8 and rt in (0,1,2,3):
        return 'likely' if rt in (2,3) else 'branch',[at+1+signed,at+2]
    if op in (4,5,6,7,20,21,22,23) or (op==1 and rt in (0,1,2,3,16,17,18,19)):
        target=at+1+signed
        likely=op in (20,21,22,23) or (op==1 and rt in (2,3,18,19))
        if op==4 and rs==rt: return 'jump',[target]
        return 'likely' if likely else 'branch',[target,at+2]
    return 'normal',[at+1]

groups=[]
for origin,w in enumerate(words):
    if w>>26!=15 or w&65535 not in HIGHS: continue
    high=(w&65535)<<16
    reg=(w>>16)&31
    found=set(); indexed_found=set(); visited=set()
    previous_kind,previous_nexts=flow(origin-1) if origin else ('normal',[])
    if previous_kind=='normal': queue=[(origin+1,reg,False)]
    elif previous_kind=='call': queue=[(origin+1,reg,False)] if reg in SAVED else []
    else: queue=[(target,reg,False) for target in (previous_nexts[:1] if previous_kind=='likely' else previous_nexts)]
    def transfer(at,r,indexed):
        if not 0<=at<len(words): return []
        word=words[at]; op,rs,rt,rd,fn=word>>26,(word>>21)&31,(word>>16)&31,(word>>11)&31,word&63
        imm=word&65535; signed=imm if imm<32768 else imm-65536
        if rs==r and op in MEMOPS:
            address=(high|imm) if op==13 else (high+signed)&0xffffffff
            found.add((at,address))
            if indexed: indexed_found.add((at,address))
        out=[] if r in writes(word) else [(r,indexed)]
        # ADDU/OR copies and indexed address construction. A subtraction of
        # the provenance register is not an address copy.
        if op==0 and fn in (33,37) and r in (rs,rt):
            other=rt if rs==r else rs
            out.append((rd,indexed or other!=0))
        return list(set(out))
    while queue:
        at,r,indexed=queue.pop()
        if (at,r,indexed) in visited or not 0<=at<len(words): continue
        visited.add((at,r,indexed))
        kind,nexts=flow(at)
        for nr,ni in transfer(at,r,indexed):
            if kind=='normal': queue.append((at+1,nr,ni)); continue
            # Likely-not-taken annuls the delay instruction.
            if kind=='likely': queue.append((nexts[1],nr,ni))
            for dr,di in transfer(at+1,nr,ni):
                if kind=='call' and dr not in SAVED: continue
                for target in nexts[:1] if kind=='likely' else nexts:
                    queue.append((target,dr,di))
    if any(OLD<=a<END for _,a in found):
        groups.append({'lui_pc':hex(BASE+origin*4),'high':hex(high),
            'targets':[{'pc':hex(BASE+at*4),'address':hex(a),'indexed':(at,a) in indexed_found} for at,a in sorted(found)],
            'mixed_addresses':any(not OLD<=a<END for _,a in found),
            'visited_nodes':len(visited)})
report={'status':'Branch-aware literal provenance; indirect jumps and computed pointers still require audit',
    'input':INPUT,'range_start':hex(OLD),'range_end':hex(END),'actor_lui_groups':groups}
(ROOT/OUTPUT).write_text(json.dumps(report,indent=2)+'\n')
if OUTPUT!='cfg-actor-refs.json':
    print(json.dumps({'groups':len(groups),'mixed':sum(g['mixed_addresses'] for g in groups),
        'targets':sum(len(g['targets']) for g in groups),'output':OUTPUT},indent=2))
    sys.exit(0)
old=json.loads((ROOT/'relocation-inventory.json').read_text())
oldpairs={(g['lui_pc'],t['pc']) for g in old['actor_lui_groups'] for t in g['targets']}
newpairs={(g['lui_pc'],t['pc']) for g in groups for t in g['targets'] if OLD<=int(t['address'],16)<END}
print(json.dumps({'groups':len(groups),'mixed':sum(g['mixed_addresses'] for g in groups),'new_pairs':len(newpairs-oldpairs),
    'missing_old_pairs':len(oldpairs-newpairs),
    'new_examples':sorted(newpairs-oldpairs)[:30]},indent=2))
