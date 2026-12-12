"""Branch-aware exact scalar COUNT provenance, including address aliases."""
from pathlib import Path
import json,struct,tomllib
import native_actor_pool_support as a
R=Path(__file__).resolve().parent
game=bytearray((R/'native-prepared-game.bin').read_bytes())
import native_byte_table_support as bt
for pc in range(bt.numeric_start,bt.numeric_end,4):struct.pack_into('>I',game,pc-0x15000000,bt.word(pc))
words=list(struct.unpack('>'+str(len(game)//4)+'I',game));BASE=0x15000000
def word(pc):return words[(pc-BASE)//4]
def writes(w):
 op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63
 if op==0 and fn not in(8,12,13,17,19,24,25,26,27,28,29,30,31):return{rd}
 if op in(8,9,10,11,12,13,14,15,24,25,26,27,32,33,34,35,36,37,38,39,48,52,55):return{rt}
 if op in(16,17,18) and rs in(0,1,2):return{rt}
 if op==3:return{31}
 return set()
def flow(pc):
 w=word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;imm=w&65535;imm-=65536 if imm&32768 else 0
 if op in(2,3):return ('call',[pc+8]) if op==3 else ('jump',[((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)])
 if op==0 and w&63 in(8,9):return ('call',[pc+8]) if w&63==9 else ('jump',[])
 if op==17 and rs==8:return ('likely' if rt&2 else 'branch',[pc+4+imm*4,pc+8])
 if op in(1,4,5,6,7,20,21,22,23):
  if op==4 and rs==rt:return 'jump',[pc+4+imm*4]
  return ('likely' if op>=20 or op==1 and rt in(2,3,18,19) else 'branch'),[pc+4+imm*4,pc+8]
 return 'normal',[pc+4]
TARGETS={0x8008FD8C:'COUNT',0x8008FD88:'pending_count',0x800D2100:'spawn_total',0x800D2101:'spawn_participants'}
hits={};origins=0
for start,f in a.functions.items():
 end=start+f['size']
 if start<BASE or end>BASE+len(game):continue
 for origin in range(start,end,4):
  w=word(origin)
  if w>>26!=15 or w&65535 not in(0x8009,0x800D):continue
  origins+=1;reg=w>>16&31;prior,nxt=flow(origin-4) if origin>start else('normal',[])
  value=(w&65535)<<16
  if prior=='normal':queue=[(origin+4,reg,value)]
  elif prior=='call':queue=[(origin+4,reg,value)] if reg in set(range(16,24))|{28,29,30} else[]
  else:queue=[(p,reg,value) for p in(nxt[:1] if prior=='likely' else nxt)]
  visited=set()
  def transfer(pc,r,value):
   if not start<=pc<end:return[]
   w=word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;imm=w&65535;imm-=65536 if imm&32768 else 0
   address=(value+imm)&0xFFFFFFFF
   if rs==r and op in(32,36,40) and address in TARGETS:
    hits[pc]=dict(pc=hex(pc),word=f'{w:08X}',opcode=op,function=f['name'],vram=hex(start),size=f['size'],origin=hex(origin),address=hex(address),counter=TARGETS[address])
   out=[] if r in writes(w) else[(r,value)]
   if op in(9,13) and rs==r:
    nv=(value+imm)&0xFFFFFFFF if op==9 else value|(w&65535)
    if 0x8008FD80<=nv<=0x8008FD98 or 0x800D20F0<=nv<=0x800D2110:out.append((rt,nv))
   elif op==0 and w&63 in(33,37) and (rs==r and rt==0 or rt==r and rs==0):out.append((rd,value))
   return list(set(out))
  while queue:
   pc,r,value=queue.pop()
   if(pc,r,value)in visited or not start<=pc<end:continue
   visited.add((pc,r,value));kind,nxt=flow(pc)
   for nr,nv in transfer(pc,r,value):
    if kind=='normal':queue.append((pc+4,nr,nv));continue
    if kind=='likely':queue.append((nxt[1],nr,nv))
    for dr,dv in transfer(pc+4,nr,nv):
     if kind=='call' and dr not in set(range(16,24))|{28,29,30}:continue
     for p in(nxt[:1] if kind=='likely' else nxt):queue.append((p,dr,dv))
base=Path(json.loads((R/'BASE64.json').read_text())['backup'])/'native-prepared-roster64-v55'
current=set(json.loads((base/'native-roster64-build.json').read_text())['replacements']);new={}
for row in hits.values():
 if row['opcode']!=32 or row['function']in current:continue
 start=int(row['vram'],16);f=a.functions[start]
 if start in new:continue
 indirect=[];external=[]
 for pc in range(start,start+f['size'],4):
  w=a.word(pc);op=w>>26;rs=w>>21&31
  if op==0 and w&63 in(8,9) and rs!=31:indirect.append(dict(pc=hex(pc),word=f'{w:08X}',register=rs))
  if op in(1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
   imm=w&65535;imm-=65536 if imm&32768 else 0;target=pc+4+imm*4
   if not start<=target<start+f['size']:external.append(dict(pc=hex(pc),target=hex(target)))
 new[start]=dict(function=f['name'],vram=hex(start),size=f['size'],indirect_jumps=indirect,external_branches=external)
# v13n: the options screen (func_151E3344) is re-emitted so RAPTOR SCORE shows x100;
# its switches are local jump tables audited like the rest.
# HEIST 1.22: func_151674F8 (object drawer) calls each type's drawer with jalr; those are calls, not jump tables.
for start in(0x151E3344,0x15015E80,0x151674F8):
 f=a.functions[start];indirect=[];external=[]
 for pc in range(start,start+f['size'],4):
  w=a.word(pc);op=w>>26;rs=w>>21&31
  if op==0 and w&63 in((8,) if start==0x151674F8 else (8,9)) and rs!=31:indirect.append(dict(pc=hex(pc),word=f'{w:08X}',register=rs))
  if op in(1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
   imm=w&65535;imm-=65536 if imm&32768 else 0;target=pc+4+imm*4
   if not start<=target<start+f['size']:external.append(dict(pc=hex(pc),target=hex(target)))
 new.setdefault(start,dict(function=f['name'],vram=hex(start),size=f['size'],indirect_jumps=indirect,external_branches=external))
report=dict(scope='Exact scalar global COUNT; prepared code and integrated numeric menu; no claim about arbitrary computed pointers',origins=origins,accesses=[hits[p]for p in sorted(hits)],signed_loads=sum(r['opcode']==32 for r in hits.values()),new_functions=list(new.values()))
(R/'raptor128-signed-count-audit.json').write_text(json.dumps(report,indent=2),encoding='utf8')
(R/'raptor128-dispatch-input.json').write_text(json.dumps(dict(functions=list(new.values())),indent=2),encoding='utf8')
print(json.dumps(dict(origins=origins,signed_loads=report['signed_loads'],new_functions=len(new),opcodes={str(op):sum(x['opcode']==op for x in hits.values())for op in(32,36,40)})))
