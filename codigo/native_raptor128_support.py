"""Experimental224 integration layered over the frozen55 generator.

The file keeps its 128 name because build_native_vectors imports it as
`experimental128`; every dimension below is the 224 one.

Participant224, actor253+sentinel253,254records; seven participant mask
words, eight actor mask words. Original resource strides, mirrors and map
lists stay. Byte fields still fit: participant index 0..223 (FF stays
"no participant"), identity tags 1..236, actor indices 0..253.

Row strides of the per-participant ranking/candidate matrices are 224, which
is not a power of two: the three retail `sll x,4` row computations become
`(x<<8)-(x<<5)` using $at, which is never live at those sites.
"""
from pathlib import Path
import re,json
R=Path(__file__).resolve().parent
PARTICIPANTS=224;ACTORS=253;RECORDS=254;MATRICES=8064
P=PARTICIPANTS;A=ACTORS;REC=RECORDS
PW=(P+31)//32          # participant mask words: 7
AW=(A+31)//32          # actor mask words: 8
LAST=(1<<(A-32*(AW-1)))-1   # bits of the last actor word: 0x1FFFFFFF
REL=8                  # relation words per channel (power of two, >=PW)
DESC=4+4*AW            # ray filter descriptor bytes: magic + AW words = 36
WIDE=32                # wide local descriptor growth over the55 frames (16 in128)
FILTER_MAGIC=0x50323533 # 'P253'
assert PW==7 and AW==8 and LAST==0x1FFFFFFF and DESC==36 and REL>=PW
assert P+12<=255 and REC<=255 and 2*(MATRICES*64+128)<=0x100000
WORD_PATCHES={};APPLIED=[]
def imm(w,n):return(w&0xFFFF0000)|(n&65535)
def rep(s,old,new,minimum=1):
 n=s.count(old);assert n>=minimum,(old,n);return s.replace(old,new)
def times224(dst,src):
 """dst=src*224 without a multiply; $at is free at every caller."""
 assert dst not in('at',src)
 return f'sll $at,${src},5\nsll ${dst},${src},8\nsubu ${dst},${dst},$at'
def configure(g):
 a=g['actors'];audit=json.loads((R/'raptor128-signed-count-audit.json').read_text())
 for row in audit['accesses']:
  if row['opcode']==32:
   pc=int(row['pc'],16);assert g['word'](pc)==int(row['word'],16),row
   WORD_PATCHES[pc]=(int(row['word'],16)&0x03FFFFFF)|(36<<26)
 # The selected-participant round-robin byte must wrap atCOUNT before its
 # signed8-bit conversion turns values>=128 negative and indexes before the pool.
 assert a.word(0x1508C9F8)==0x80A41702 and a.word(0x1508CA04)==0x000E2603
 WORD_PATCHES[0x1508C9F8]=0x90A41702
 WORD_PATCHES[0x1508CA04]=0x000E2602
 # Candidate rotation increments the byte before comparing it with the
 # count. Sign-extending >=128 bypasses the reset and makes the row negative.
 for pc, original in ((0x1508A210, 0x80591704), (0x1508A23C, 0x80431704),
                      (0x1508A25C, 0x80431704)):
  assert a.word(pc) == original, hex(pc)
  WORD_PATCHES[pc] = (original & 0x03FFFFFF) | (36 << 26)
 # Menu maximum comes from descriptor byte+2;224 is a valid unsigned cap.
 assert g['word'](0x151E18CC)==0x80530002
 WORD_PATCHES[0x151E18CC]=0x90530002
 # v13: after the 80/20 balance a team target can exceed127 (179 cavemen).
 # The slot-assignment loop compares target (sp+78+team) with the running
 # team count (sp+A0+team) as signed bytes, so161 read as-95 assigned no
 # cavemen at all. Read both unsigned; the clamp pass runs before balancing.
 for pc,original in((0x151E1DE0,0x80E40000),(0x151E1DE4,0x80620000),(0x151E1E18,0x80620000)):
  assert g['word'](pc)==original,hex(pc)
  WORD_PATCHES[pc]=(original&0x03FFFFFF)|(36<<26)
 # v13j (from RAPTOR512 v3): func_1508C5B8 keeps the nearest participants of
 # each human in a byte list with sentinel -1 read with lb, so participants
 # 128..223 became negative rows. Read it unsigned with sentinel 255.
 assert a.word(0x1508C62C)==0x2417FFFF
 WORD_PATCHES[0x1508C62C]=0x241700FF
 for pc,original in((0x1508C73C,0x80590000),(0x1508C770,0x80590000),(0x1508C788,0x82060000),(0x1508C7EC,0x82060000)):
  assert a.word(pc)==original,hex(pc)
  WORD_PATCHES[pc]=(original&0x03FFFFFF)|(36<<26)
 new={int(f['vram'],16)for f in audit['new_functions']}
 dispatch=json.loads((R/'raptor128-dispatch-audit.json').read_text())
 # HEIST 1.22: func_151674F8's four JALR are calls to each object type's drawer.
 calls=[x for x in dispatch['indirect_sites'] if x['function']=='func_151674F8' and x['kind'].startswith('indirect function call (JALR)')]
 assert len(calls)==4,len(calls)
 tables=[x for x in dispatch['indirect_sites'] if x not in calls]
 assert all(x['kind']=='local jump table' and x['delay_word']=='00000000'for x in tables)
 assert not dispatch['external_branches']
 for row in tables:a.tables[int(row['pc'],16)]=row
 g['starts']=tuple(dict.fromkeys((*g['starts'],*sorted(new))))
 # v13c: the animation command interpreter (func_1507BC14) is re-emitted so
 # it can refuse data pointers and invalid handlers instead of jumping to them.
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x1507BC14)))
 # v13n: options screen re-emitted (SCORE shown x100, see block() at 0x151E3A78).
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x151E3344)))
 # WAR 1.2: display-list buffer allocator re-emitted (bigger buffers in WAR, see block()).
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x15015E80)))
 # HEIST 1.22: object drawer re-emitted (per-frame budget for effect draws, see block()).
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x151674F8)))
 # 1.28 TANK: matrix pool allocator re-emitted (more matrices with more than 8 tanks, see block()).
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x15004E80)))
 # 1.35 TANK: object allocator re-emitted (live object cap above 300 with more than 16 tanks, see block()).
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x1513264C)))
 # 1.40: level loop re-emitted (it frees the display lists, see block() at 0x15018860).
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x1501878C)))
 # 1.51: actor sound dispatcher re-emitted (pickup voice gate at 0x10010650).
 g['starts']=tuple(dict.fromkeys((*g['starts'],0x10010630)))
 # All dictionaries here were already classified by their64-side modules.
 for name in('capacity','roster64'):
  d=g[name].changes
  for pc,w in list(d.items()):
   if w&65535==77:d[pc]=imm(w,A)
   elif w&65535==78:d[pc]=imm(w,REC)
   elif name=='roster64'and w&65535==64:d[pc]=imm(w,P)
 for pc,w in list(g['contact_scan'].counts.items()):
  assert w&65535==77;g['contact_scan'].counts[pc]=imm(w,A)
 for pc,w in list(g['bounds'].changes.items()):
  assert w&65535==64;g['bounds'].changes[pc]=imm(w,P)
 # Actor memset length exceeds16bits. Its ORI is a call delay slot: the LUI
 # is inserted before JAL at162C0, and only the low half stays in162C4.
 g['capacity'].changes[0x150162C4]=0x34A50000|((A*812)&65535)
 for name in('actors','effects','byte_tables','cache','events'):
  module=g[name]
  for pc,line in list(module.relocations.items()):
   if name=='actors':
    def actor_offset(m):
     off=int(m[1]);idx,field=divmod(off,812)
     return 'conker_native_actor_pool+'+str((idx+A-77)*812+field)if idx in(77,78)else m[0]
    line=re.sub(r'conker_native_actor_pool\+(\d+)',actor_offset,line)
   elif name=='effects':line=line.replace('conker_native_effect_pool+1232',f'conker_native_effect_pool+{A*16}')
   elif name=='byte_tables':line=re.sub(r'(conker_native_(?:roster|teams|kind)\+)64\b',r'\g<1>'+str(P),line)
   elif name=='cache':line=line.replace('conker_native_query_cache+1536',f'conker_native_query_cache+{P*24}')
   else:
    line=re.sub(r'conker_native_event_block\+(\d+)',lambda m:'conker_native_event_block+'+str(int(m[1])+((P-64)*28 if int(m[1])>=1796 else 0)),line)
   module.relocations[pc]=line
 for pc,w in list(g['events'].word_changes.items()):
  assert w&65535 in(1864,1868);g['events'].word_changes[pc]=imm(w,(w&65535)+(P-64)*28)
 # Local wide masks: the producer's eight words still fit32 aligned bytes
 # (+16 over55); the pipeline descriptor (magic+8 words=36) needs +32.
 for name,threshold,grow in(('ray_producer',0x38,16),('ray_pipeline',None,WIDE)):
  mod=g[name]
  for pc,w in list(mod.changes.items()):
   op=w>>26;rs=w>>21&31;rt=w>>16&31;n=w&65535
   if rs!=29:continue
   if op==9 and rt==29:n=n-grow if n&32768 else n+grow
   elif n>=(threshold if threshold is not None else(0x50 if a.owner(pc)==0x151C0698 else 0x5C)):n+=grow
   mod.changes[pc]=imm(w,n)
 g['ray_pipeline'].changes[0x151C0C88]=0x24070000|(208+DESC) #208 original + descriptor
 old_assembly=g['ray_pipeline'].assembly
 def assembly(*args):
  lines=old_assembly(*args)
  lines=[l.replace('addiu $t2,$t2,192',f'addiu $t2,$t2,{176+DESC}')for l in lines]
  # WAR 1.10: the commit sites read the payload pointer (ctor1 0x48, ctor2 0x50)
  # and ctor2's extra-bytes argument (0x200) from the stack. The base pipeline
  # hardcodes them with its own +16 growth; offsets past the threshold grow by
  # WIDE more here, so all three loads must add WIDE (1.9 read mask words and
  # never installed a single projectile filter).
  if args[0]==0x151C0CC8:lines=[l.replace(f'lw $a0,{96+0x58}($sp)',f'lw $a0,{96+0x58+WIDE}($sp)')for l in lines]
  if args[0]==0x151C26A0:lines=[l.replace(f'lw $a0,{96+0x60}($sp)',f'lw $a0,{96+0x60+WIDE}($sp)').replace('lw $a2,624($sp)',f'lw $a2,{624+WIDE}($sp)')for l in lines]
  return lines
 g['ray_pipeline'].assembly=assembly
 APPLIED.append(dict(signed_count_loads=len(WORD_PATCHES),new_owners=sorted(map(hex,new)),new_dispatches=[x['pc']for x in dispatch['indirect_sites']]))

def source(text):
 # Schedule a reset once per new spawn-table construction.
 text=rep(text,'u32 native_spawn_table_expand(u32 total){',
          'void native_reset_spawn_spacing(void);\nu32 native_spawn_table_expand(u32 total){\n    native_reset_spawn_spacing();')
 # These dimensions describe new participant banks, not original resource strides.
 text=text.replace('[64]',f'[{P}]').replace('[64*64]',f'[{P}*{P}]').replace('[64*24]',f'[{P}*24]')
 text=text.replace('i<64*64',f'i<{P}*{P}').replace('r*64+c',f'r*{P}+c')
 text=re.sub(r'\b(COUNT|n|index|i|row|col|count|r|c|a|b)(\s*(?:>=|<=|>|<|==|!=)\s*)64\b',r'\g<1>\g<2>'+str(P),text)
 text=re.sub(r'(native_raptor_team_limit\(\)\s*(?:==|!=)\s*)64\b',r'\g<1>'+str(P),text)
 text=text.replace('mode==64',f'mode=={P}').replace('? 64 : 8',f'? {P} : 8').replace('total>64',f'total>{P}')
 text=re.sub(r'(\{0x[0-9A-Fa-f]+,\d+,)64\b',r'\g<1>'+str(P),text)
 text=text.replace('count=64',f'count={P}').replace('delta<256',f'delta<{P*4}').replace('previous>48',f'previous>{P-16}')
 upper=(P-64+31)//32
 text=text.replace('last_position[192]',f'last_position[{P*3}];u32 moved_upper[{upper}]')
 text=text.replace('m->moved_low=0;m->moved_high=0;','m->moved_low=0;m->moved_high=0;'+''.join(f'm->moved_upper[{k}]=0;'for k in range(upper)))
 text=text.replace('else m->moved_high|=1U<<(i-32);','else if(i<64)m->moved_high|=1U<<(i-32);else m->moved_upper[(i-64)>>5]|=1U<<(i&31);')
 # Participant cap and array sentinel in floor helper (64-unit step is physical).
 lo=text.index('u32 native_wall_actor(')
 hi=text.index('\n}',lo)+2;text=text[:lo]+text[lo:hi].replace('return 64;',f'return {P};')+text[hi:]
 # Old resource tables have16 entries. Their64-byte stride/mirror stays64.
 text=text.replace('u8 pool[78*812]',f'u8 pool[{REC}*812]')
 text=text.replace('0x41503235,1,77,78,',f'0x41503235,2,{A},{REC},')
 text=text.replace('u8 pool[77*16]',f'u8 pool[{A}*16]').replace('u8 results[77]',f'u8 results[{A}]')
 text=re.sub(r'\b(index|i)(\s*(?:>=|<=|>|<)\s*)77\b',r'\g<1>\g<2>'+str(A),text)
 text=text.replace('1,77,77,',f'2,{A},{A},').replace(',1,77,',f',2,{A},').replace('0x53435231,1,77,25',f'0x53435231,2,{A},{A}')
 # Correct aliases after widening the three byte tables; preserve guard words.
 # 55 layout: header20, roster[64]@20, guard, teams@88, guard, kind@156, guard, results@224.
 teams=20+P+4;kind=teams+P+4;results=kind+P+4
 assert teams%4==0 and kind%4==0 and results%4==0
 for old,new in((88,teams),(156,kind),(224,results)):
  text=text.replace(f'conker_native_byte_tables+{old}\\n',f'conker_native_byte_tables+{new}\\n')
 text=text.replace('conker_native_byte_tables+224"',f'conker_native_byte_tables+{results}"')
 start=text.index('volatile ByteTables conker_native_byte_tables');end=text.index('\n',start)
 line=text[start:end];m=re.search(r'0x524F3634,\{([^}]+)\}',line);assert m
 roster=[0]+[255]*15+[254]*(P-16)
 text=text[:start]+line[:m.start(1)]+','.join(map(str,roster))+line[m.end(1):]+text[end:]
 grow=(P-64)*28
 text=text.replace('block[1868]',f'block[{1868+grow}]').replace('conker_native_event_block+1864',f'conker_native_event_block+{1864+grow}')
 text=text.replace('for(row=0;row<16;row++)for(i=0;i<28;i++)if(e->block',f'for(row=0;row<COUNT && row<{P};row++)for(i=0;i<28;i++)if(e->block')
 text=rep(text,f'0x43434836,1,{P},0,64,',f'0x43434836,2,{P},0,{P},')
 # REL channels need eight words each, preserving low16 packed mirror.
 start=text.index('typedef struct {',text.index('CandidateState;'))
 end=text.index('RECOMP_IMPORT(".", void conker_forward_object_begin',start)
 rel=text[start:end];assert f'u32 rows[{P}][4]'in rel
 rel=rel.replace(f'rows[{P}][4]',f'rows[{P}][{2*REL}]').replace('c<4',f'c<{2*REL}').replace('c==2 ? packed>>16',f'c=={REL} ? packed>>16').replace('rows[row][2]',f'rows[row][{REL}]').replace('rows[r][2]',f'rows[r][{REL}]').replace('[b*2+index]',f'[b*{REL}+index]')
 text=text[:start]+rel+text[end:]
 text=text.replace('[channel*2+(col>>5)]',f'[channel*{REL}+(col>>5)]')
 old='result=!(conker_native_relations.rows[row][0]|conker_native_relations.rows[row][1]|\n                     conker_native_relations.rows[row][2]|conker_native_relations.rows[row][3]);'
 new='result=!('+ '|'.join(f'conker_native_relations.rows[row][{i}]'for i in range(2*REL))+');'
 text=rep(text,old,new)
 # Grow only the mask fields, not e.g. XYZ vectors or bank counts.
 for type_,old,new in(('RenderMask','words[3]',f'words[{AW}]'),('ContactMask','words[3]',f'words[{AW}]'),('RayProducerState','words[3]',f'words[{AW}]'),('ActiveMask','words[2]',f'words[{PW}]'),('StatusMasks','words[3][2]',f'words[3][{PW}]')):
  pat=r'(typedef struct \{[^{}]*\} '+type_+r';)';m=re.search(pat,text);assert m,type_
  decl=m[0];assert old in decl,(type_,decl);text=text[:m.start()]+decl.replace(old,new)+text[m.end():]
 def function(name,body):
  nonlocal text
  m=re.search(r'(?m)^(?:__attribute__\(\(noinline\)\) )?(?:static )?(?:void|u32|int) '+name+r'\([^\n{]*\)\s*\{',text);assert m,name
  at=m.end();level=1
  while level:
   if text[at]=='{':level+=1
   elif text[at]=='}':level-=1
   at+=1
  text=text[:m.end()]+body+'}'+text[at:]
 function('native_render_clear',f'u32 i;for(i=0;i<{AW};i++)conker_native_render_mask.words[i]=0;conker_native_render_mask.clears++;')
 function('native_contact_clear',f'u32 i;for(i=0;i<{AW};i++)conker_native_contact_mask.words[i]=0;conker_native_contact_mask.clears++;')
 function('native_contact_aggregate',f'u32 i,v=0,w;volatile ContactMask*m=&conker_native_contact_mask;m->aggregates++;for(i=0;i<{AW};i++){{w=m->words[i];if(filtered&&i<{PW})w&=~native_status_word(0,i*32);if(!i&&exclude_zero)w&=~1U;v|=w;}}return v;')
 function('native_status_clear',f'u32 i;if(bank>=3)return;for(i=0;i<{PW};i++)conker_native_status_masks.words[bank][i]=0;*native_status_legacy(bank)=0;conker_native_status_masks.clears++;')
 function('native_status_reset',f'u32 bank,i;for(bank=0;bank<3;bank++){{for(i=0;i<{PW};i++)conker_native_status_masks.words[bank][i]=0;conker_native_status_masks.words[bank][0]=*native_status_legacy(bank);}}conker_native_status_masks.resets++;')
 function('native_status_any',f'u32 i,v=0;if(bank>=3)return 0;for(i=0;i<{PW};i++)v|=conker_native_status_masks.words[bank][i];return v;')
 function('native_active_initialize',f'u32 index,i,count=COUNT;volatile ActiveMask*m=&conker_native_active_mask;for(i=0;i<{PW};i++)m->words[i]=0;m->words[0]=selection&65535U;if(count>{P})count={P};for(index=16;index<count;index++)m->words[index>>5]|=1U<<(index&31);m->initializations++;')
 function('native_active_clear',f'u32 i;for(i=0;i<{PW};i++)conker_native_active_mask.words[i]=0;conker_native_active_mask.clears++;')
 function('native_ray_producer_init',f'u32 i;for(i=0;i<{AW};i++)words[i]=i=={AW-1}?0x{LAST:08X}U:0xFFFFFFFFU;conker_native_ray_producer.initializations++;')
 function('native_ray_producer_publish',f'u32 i;volatile RayProducerState*m=&conker_native_ray_producer;if(words[0]!=retail_low)m->mismatches++;for(i=0;i<{AW};i++)m->words[i]=words[i];m->publishes++;')
 function('native_ray_filter_capture',f'u32 i;if(source[0]!=low){{conker_native_ray_filter.copy_errors++;return 0;}}for(i=0;i<{AW};i++)destination[i]=source[i];conker_native_ray_filter.captures++;return 1;')
 function('native_ray_filter_commit',f'u32 base=(u32)data,end,slot=base+field,i;if(tail>0xFFFFFFFCU){{conker_native_ray_filter.bad_pointers++;return 0;}}tail=(tail+3U)&~3U;end=base+tail;if(base<0x80000000U||end<base||end>0x{0x80800000-DESC:08X}U||slot<base||slot>end-4||(end&3)||(slot&3)||tail<field+4){{conker_native_ray_filter.bad_pointers++;return 0;}}if(*(volatile u32*)slot!=words[0]){{conker_native_ray_filter.copy_errors++;return 0;}}*(volatile u32*)end=0x{FILTER_MAGIC:08X}U;for(i=0;i<{AW};i++)*(volatile u32*)(end+4+i*4)=words[i];*(volatile u32*)slot=end;conker_native_ray_filter.commits++;return 1;')
 function('native_ray_filter_query',f'u32 bit;if(index>={A})return 0;bit=1U<<(index&31);conker_native_ray_filter.queries++;if(!descriptor)return 0;if(descriptor==0xFFFFFFFFU)return bit;if(descriptor<0x80000000U||descriptor>0x{0x80800000-DESC:08X}U||(descriptor&3)||*(volatile u32*)descriptor!=0x{FILTER_MAGIC:08X}U){{conker_native_ray_filter.bad_pointers++;return bit;}}return *(volatile u32*)(descriptor+4+(index>>5)*4)&bit;')
 function('native_ray_filter_default',f'u32 i;descriptor[0]=0x{FILTER_MAGIC:08X}U;for(i=0;i<{AW};i++)descriptor[i+1]=all?(i=={AW-1}?0x{LAST:08X}U:0xFFFFFFFFU):0;')
 text=re.sub(r'\b4096\b',str(MATRICES),text)
 # WAR 1.0: modes 9/10 (TOTAL WAR, COLORS) also get 224 players.
 # native_raptor_team_limit() (menu team cap, spawn rows, walls, spacing) becomes
 # 224 for modes 2/9/10; every RAPTOR script/map path (script banks, spawn point
 # routing, weapons, pickups, relations) switches to native_raptor_mode_limit(),
 # which stays 224 only in RAPTOR (mode 2).
 text=text.replace('native_raptor_team_limit()','native_raptor_mode_limit()')
 text=text.replace('u32 native_raptor_team_limit(void);','u32 native_raptor_team_limit(void);\nu32 native_raptor_mode_limit(void);')
 old='return game>=0x80000000U && game<=0x807FFF80U && *(volatile u8*)(game+0x42)==2 ? 224 : 8;'
 assert text.count(old)==1
 text=text.replace(old,'u32 m;\n    if(game<0x80000000U || game>0x807FFF80U)return 8;\n    m=*(volatile u8*)(game+0x42);\n    return m==0 || m==2 || m==9 || m==10 ? 224 : 8;  /* HEIST 1.0: mode 0 too */\n}\n__attribute__((noinline)) u32 native_raptor_mode_limit(void){\n    u32 game=*(volatile u32*)0x8008FDD4;\n    '+old)
 # Engine paths back on the shared limit: team balance, spawn rows, walls.
 text=rep(text,'if(native_raptor_mode_limit()!=224 || *(volatile u8*)0x800E0BB0!=2)return;','if(native_raptor_team_limit()!=224 || *(volatile u8*)0x800E0BB0!=2)return;')
 text=rep(text,'dinos=(total+4)/5;','dinos=native_raptor_mode_limit()==224?(total+4)/5:total/2;  /* WAR: 50/50 */')
 text=rep(text,'if(native_raptor_mode_limit()==224 && n<=224 && n>base)extra=n-base;','if(native_raptor_team_limit()==224 && n<=224 && n>base)extra=n-base;')
 # 1.32: TANK too. The level's spawn rows (48 bytes each: 16 participant rows
 # + map extras, 23 in TANK) size the tables 0x800D2104/0x800D2108 that
 # func_15017114 fills for i < COUNT: with 224 tanks it wrote ~800 bytes past
 # them, broke the heap and the allocator halted ("syscall at 0x150AD770",
 # return address 0x800380BC). The rows grow for participants above 16 as in
 # HEIST/RAPTOR/WAR (extras moved after them).
 text=rep(text,'u32 native_spawn_table_allocation(u32 original,u32 base_bytes){',
          'int native_tank_mode(void);\nu32 native_spawn_table_allocation(u32 original,u32 base_bytes){')
 text=rep(text,'if(native_raptor_team_limit()==224 && n<=224 && n>base)extra=n-base;',
          'if((native_raptor_team_limit()==224 || native_tank_mode()) && n<=224 && n>base)extra=n-base;')
 lo=text.index('u32 native_wall_actor(');hi=text.index('\n}',lo)+2
 text=text[:lo]+text[lo:hi].replace('native_raptor_mode_limit()','native_raptor_team_limit()')+text[hi:]
 # WAR 1.4: resource+0xFF0 is a 32-slot per-participant table (WAR: forced
 # class weapon; func_1508DC24 reads it at 0x1508DD38). On death the game
 # clears slot i at 0x1508AB2C; with 224 players slots 32..223 landed on the
 # map weapon tables 0x1070..0x136C (timers, weapon per point 0x1174, ...),
 # zeroing every class weapon. The widened kind bank now also covers WAR.
 lo=text.index('static volatile u32* native_kind_bank(u32 resource){');hi=text.index('\n}',lo)+2
 assert text[lo:hi].count('native_raptor_mode_limit()!=224')==1
 text=text[:lo]+text[lo:hi].replace('native_raptor_mode_limit()!=224','native_raptor_team_limit()!=224')+text[hi:]
 # WAR script arrays beyond the 16 retail slots go to shadow banks (see war224_vm_shadow.c).
 # WAR 1.10: the WAR script's init loop also covers COUNT (native_prepare_war_script).
 text=rep(text,'void vector_vm_store(u32 base,u32 index,u32 value,u32 script) {\n    native_prepare_raptor_script(script);',
          'int native_war_shadow_store(u32 base,u32 index,u32 value);\nint native_war_shadow_read(u32 base,u32 index,u32* out);\nu32 native_prepare_war_script(u32 script);\nu32 native_prepare_tank_script(u32 script);\nvoid vector_vm_store(u32 base,u32 index,u32 value,u32 script) {\n    native_prepare_raptor_script(script);native_prepare_war_script(script);native_prepare_tank_script(script);')
 old='    } else *(volatile u32*)(base+index*4)=value;\n}\n'
 lo=text.index('void vector_vm_store(');at=text.index(old,lo)
 text=text[:at]+'    } else if(!native_war_shadow_store(base,index,value))*(volatile u32*)(base+index*4)=value;\n}\n'+text[at+len(old):]
 old='    return *(volatile u32*)(base+index*4);\n}\nRECOMP_HOOK_RETURN("func_1508BC20") void reset_native_vectors'
 text=rep(text,old,'    {u32 shadow;if(native_war_shadow_read(base,index,&shadow))return shadow;}\n'+old)
 text+=f'\n/* Experimental224 ABI marker; no claim of gameplay validation. */\nvolatile u32 conker_experimental128[8]={{0x58323234,1,{P},{A},{REC},{PW},{AW},{MATRICES}}};\n'
 text+='\n#define RAPTOR_PARTICIPANTS '+str(P)+'\n'
 # v13d diagnostics written by the guarded hit-reaction dispatch (assembly).
 text+=('\n/* HGT1: magic,version,skipped,last_type,last_attacker,last_victim,last_param,reserved */\n'
        'volatile u32 conker_native_hit_guard[8]={0x48475431,1};\n')
 # v13c diagnostics written by the guarded animation interpreter (assembly).
 text+=('\n/* ANG1: magic,version,default_stops,bad_handlers,last_op,last_handler,'
        'last_stream,last_key,last_actor,reserved */\n'
        'volatile u32 conker_native_anim_guard[10]={0x414E4731,1};\n')
 text+='\n'+(R/'raptor128_spawn_spacing.c').read_text(encoding='utf-8')
 text+='\n'+(R/'raptor128_combat_route.c').read_text(encoding='utf-8')
 text+='\n'+(R/'raptor128_wall_slide.c').read_text(encoding='utf-8')
 text+='\n'+(R/'raptor128_wall_detour.c').read_text(encoding='utf-8')
 # v12: a vertical face chosen as floor is also a false projection.
 old='(floor-y<=50*256 && y-old_y<=128*256) || floor-old_floor<=50*256 || old_floor-old_y>50*256 ||'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,'((floor-y<=50*256 && y-old_y<=128*256) || floor-old_floor<=50*256 || old_floor-old_y>50*256) &&\n       !native_wall_vertical_rise(actor,floor,old_floor,i) ||')
 assert text.count('void native_wall_floor_check(u32 actor,u32 frame){')==1
 text=text.replace('void native_wall_floor_check(u32 actor,u32 frame){','u32 native_wall_vertical_rise(u32,int,int,u32);\nu32 native_wall_vertical_keep(const volatile u32*,u32);\nextern volatile u32 native_wall_vertical_pending;\nvoid native_wall_floor_check(u32 actor,u32 frame){')
 # v12b: forget a pending vertical decision from an earlier call, then keep the
 # horizontal step when the saved floor already is a vertical face.
 old='conker_native_wall_floor.checks++;'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,old+'native_wall_vertical_pending=0;')
 old='floor>=16000*256 || floor<= -16000*256 || old_floor>=16000*256 || old_floor<= -16000*256)return;'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,old+'\n    if(native_wall_vertical_keep(b->floor,i)){\n        if(y-old_y>128*256)*(volatile u32*)(actor+0x18)=b->position[1];\n        *(volatile u32*)(frame+0xBC)=b->floor[0];\n        conker_native_wall_floor.rejected++;conker_native_wall_floor.last_actor=i;\n        return;\n    }')
 # v12c: a roof-projection rejection whose saved floor is a vertical face slides
 # along the face's base edge and steps out of the wall instead of freezing.
 old='if(!keep && native_wall_bot_detour(i,b->floor,x,z,old_x,old_z,old_floor,chosen)){'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,'if(!keep && (native_wall_vertical_edge_step(i,b->floor,x,z,old_x,old_z,chosen) ||\n                 native_wall_bot_detour(i,b->floor,x,z,old_x,old_z,old_floor,chosen))){')
 text=text.replace('u32 native_wall_vertical_keep(const volatile u32*,u32);\nextern','u32 native_wall_vertical_keep(const volatile u32*,u32);\nu32 native_wall_vertical_edge_step(u32,const volatile u32*,int,int,int,int,u32*);\nextern',1)
 # v13e: a grounded step into the void is a wall (see raptor128_wall_vertical.c).
 old='candidate=*(volatile u32*)(frame+0xBC);'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,old+'\n    if(native_wall_void_step(actor,frame,(volatile void*)b,i,candidate))return;')
 text=text.replace('u32 native_wall_vertical_keep(const volatile u32*,u32);\nu32 native_wall_vertical_edge_step','u32 native_wall_vertical_keep(const volatile u32*,u32);\nu32 native_wall_void_step(u32,u32,volatile void*,u32,u32);\nu32 native_wall_vertical_edge_step',1)
 # HEIST 1.0 (1.18): the wall guard also covers HEIST matches of 2..16 players
 # (same mod pool, type-1 actors, resource header 0x2xxx with COUNT, measured
 # in an 8-player HEIST); RAPTOR/WAR keep their >16 rule.
 old='if(native_raptor_team_limit()!=224 || n<=16 || n>224 ||'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,'if(native_raptor_team_limit()!=224 || (n<=16 && !(native_heist_mode() && n>=2)) || n>224 ||')
 old='u32 native_wall_actor(u32 actor){'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,'int native_heist_mode(void);\n'+old)
 # 1.45 (user: "the walls do not work" in TANK, as in the other minigames
 # before): the wall guard (floor capture/check in func_1504CB98) asked for the
 # 224 team cap of modes 0/2/9/10 and actor kinds 1/31. TANK (mode 1, >16) and
 # tank actors (kind 30) are accepted too.
 old='if(native_raptor_team_limit()!=224 || (n<=16 && !(native_heist_mode() && n>=2)) || n>224 ||'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,'if((native_raptor_team_limit()!=224 && !native_tank_mode()) || (n<=16 && !(native_heist_mode() && n>=2)) || n>224 ||')
 old='if(*(volatile u32*)actor!=1 && *(volatile u32*)actor!=31)return 224;'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,'if(*(volatile u32*)actor!=1 && *(volatile u32*)actor!=31 && !(*(volatile u32*)actor==30 && native_tank_mode()))return 224;')
 old='int native_heist_mode(void);\nu32 native_wall_actor(u32 actor){'
 assert text.count(old)==1,text.count(old)
 text=text.replace(old,'int native_heist_mode(void);\nint native_tank_mode(void);\nu32 native_wall_actor(u32 actor){')
 text+='\n'+(R/'raptor128_wall_vertical.c').read_text(encoding='utf-8')
 text+=r'''
/* v13g CRF1: magic,version,calls,extra_rows,last_reps. Retail refreshes one
 * candidate row per frame (16 players: every list each16 frames). */
volatile u32 conker_native_candidate_refresh[6]={0x43524631,3};
'''
 # v13h: re-rank each refreshed row by how many bots already chase each target.
 old='void mirror_native_candidate_row(void) {\n    u32 resource=RESOURCE,r,c;\n'
 assert text.count(old)==1,text.count(old)
 # v13i: then re-check line of sight to that bot's nearest enemies (REL6 bits).
 text=text.replace(old,'void native_candidate_crowd(void);\nvoid native_candidate_visibility(void);\n'+old+'    native_candidate_crowd();\n    native_candidate_visibility();\n')
 text+='\n'+(R/'raptor128_target_crowd.c').read_text(encoding='utf-8')
 text+='\n'+(R/'raptor128_visibility.c').read_text(encoding='utf-8')
 # v13j (from RAPTOR512 v5c/v5e): NaN/overlap physics guard and the guard that
 # stops the compressed-audio stream from resuming on freed heap tables.
 text+='\n'+(R/'raptor512_physics_guard.c').read_text(encoding='utf-8').replace('GUARD_ACTORS',str(A)).replace('GUARD_PARTICIPANTS',str(P))
 text+='\n'+(R/'raptor512_audio_guard.c').read_text(encoding='utf-8')
 text+='\n'+(R/'raptor224_infinite_lives.c').read_text(encoding='utf-8')
 text+='\n'+(R/'raptor224_menu_heap_guard.c').read_text(encoding='utf-8')
 # WAR 1.0: raptor half-hunt only in RAPTOR; WAR script shadow banks + probe.
 text=rep(text,'u32 hunter = native_hunt_ok &&','u32 hunter = native_hunt_ok && native_raptor_mode_limit()==224 &&')
 # WAR 1.3: pickup toucher identity -> participant+1 at the weapon manager
 # consumer (0x1508E480). Measured in WAR: bots 16..223 have identities 29+
 # (the map reserves 17..28), so retail's identity-1 handed every bot pickup
 # to another participant (e.g. identity 134 -> participant 133). RAPTOR keeps
 # its own filtered version below; WAR resolves any participant identity.
 text=rep(text,'u32 native_raptor_pickup_participant(u32 object){',
          'int native_war_mode(void);\nint native_heist_mode(void);\nint native_tank_mode(void);\nu32 native_raptor_pickup_participant(u32 object){')
 text=rep(text,'    identity=*(volatile u32*)(object+0x80);\n',
          '    identity=*(volatile u32*)(object+0x80);\n'
          '    if(identity && n>16 && n<=224 && (native_war_mode() || native_heist_mode() || native_tank_mode())){\n'
          '        for(i=0;i<n;i++){\n'
          '            actor=(u32)&conker_native_actor_state.pool[i*812];\n'
          '            if(*(volatile u32*)actor && *(volatile u8*)(actor+0x127)==i && *(volatile u8*)(actor+0x3B)==identity){\n'
          '                m->resolved++;m->changed+=(identity!=i+1);m->last_participant=i;return i+1;\n'
          '            }\n'
          '        }\n'
          '        m->missing++;return identity;\n'
          '    }\n')
 text+='\n'+(R/'war224_vm_shadow.c').read_text(encoding='utf-8')
 # WAR 1.1: spawns by team base and instant weapons.
 text=rep(text,'void native_space_raptor_spawn(u32 actor, volatile short* position) {',
          'int native_war_mode(void);\nint native_heist_mode(void);\nint native_tank_mode(void);\nvoid native_war_spawn(u32 actor,volatile short* position);\n'
          'void native_space_raptor_spawn(u32 actor, volatile short* position) {\n    if(native_war_mode() || native_heist_mode() || native_tank_mode()){native_war_spawn(actor,position);return;}')
 text+='\n/* WAR 1.3d probe WGV1: magic,version, slot0 count/last_participant/last_weapon, slot1 count/last_participant/last_weapon */\nvolatile u32 conker_native_war_give[8]={0x57475631,1};\n'
 text+='\n/* WAR 1.3e probe WGV2: rings of the last 64 calls of func_15080620 (give weapon by participant) and func_1506045C (actor weapon change): [magic,ver,index,0] then 64 x {ra,a0,a1,a2} */\nvolatile u32 conker_native_war_give_ring[260]={0x57475632,1};\nvolatile u32 conker_native_war_switch_ring[260]={0x57475332,1};\n'
 text+='\n'+(R/'war224_spawn.c').read_text(encoding='utf-8')
 text+='\n'+(R/'war224_weapons.c').read_text(encoding='utf-8')
 # 1.49: WAR to 200 team kills (HUD numbers and end of match).
 text+='\n'+(R/'war224_kills.c').read_text(encoding='utf-8')
 # 1.51: actor sound gate (log + pickup voice throttle).
 text+='\n'+(R/'sound224_gate.c').read_text(encoding='utf-8')
 # 1.53: the 1.52 per-point 5 s respawn wait was removed (user: keep instant respawn); only the sound gate stays.
 # WAR 1.5: relation tests of the WAR AI script (resource+0x21B4) read the
 # 224-row relation table (see war224_relations.c).
 text=rep(text,'__attribute__((noinline)) u32 native_script_relation_test(u32 script,u32 next,u32 locals,u32 original){',
          'int native_war_mode(void);\nint native_heist_mode(void);\nint native_tank_mode(void);\nu32 native_war_relation_test(u32 script,u32 next,u32 locals,u32 original);\nu32 native_heist_relation_test(u32 script,u32 next,u32 locals,u32 original);\nu32 native_tank_relation_test(u32 script,u32 next,u32 locals,u32 original);\n'
          '__attribute__((noinline)) u32 native_script_relation_test(u32 script,u32 next,u32 locals,u32 original){')
 # 1.30: TANK with more than 16 tanks: vision (R0x20D8) and presence (R0x14) tests (tank224_ai.c).
 text=rep(text,'    u32 resource=RESOURCE,n=COUNT,row,col,channel,site,result,bit;\n    if(n<=16 || n>224 || script!=conker_native_script_links.script ||',
          '    u32 resource=RESOURCE,n=COUNT,row,col,channel,site,result,bit;\n    if(native_war_mode())return native_war_relation_test(script,next,locals,original);\n    if(native_heist_mode() && n>16)return native_heist_relation_test(script,next,locals,original);\n    if(native_tank_mode() && n>16)return native_tank_relation_test(script,next,locals,original);\n    if(n<=16 || n>224 || script!=conker_native_script_links.script ||')
 text+='\n'+(R/'war224_relations.c').read_text(encoding='utf-8')
 text+='\n'+(R/'war224_class.c').read_text(encoding='utf-8')
 # WAR 1.15: stuck bots (combat target blocked after seconds without a hit, walking goal dropped).
 text+='\n'+(R/'war224_stuck.c').read_text(encoding='utf-8')
 text+='\n'+(R/'heist224_hud.c').read_text(encoding='utf-8')
 text+='\n'+(R/'heist224_draw.c').read_text(encoding='utf-8')
 # 1.27: TANK rank texts 13..224 (HUD and scoreboard, see block()).
 text+='\n'+(R/'tank224_hud.c').read_text(encoding='utf-8')
 old='void native_relation_write(u32 row,u32 col,u32 channels,u32 set) {\n    u32 bit,index,b;\n    if(!relation_ready(row,col))return;'
 assert text.count(old)==1
 text=text.replace(old,'int native_war_pair_blocked(u32 row,u32 col);\n'+old+'\n    if(set && native_war_pair_blocked(row,col))return;')
 # 1.29: TANK allies never see each other as enemies (tank224_ai.c). The 1.28
 # match had the relation 0<->8 (P1 and its ally) set in both channels in ~70
 # of 350 samples; the turret fires at what this table marks, not at the AI
 # target. In TANK with 9..16 tanks a set between allies becomes a clear (so
 # stale bits also go away, mirror included) and a query between allies is 0.
 text+='\n'+(R/'tank224_ai.c').read_text(encoding='utf-8')
 old2='    if(set && native_war_pair_blocked(row,col))return;'
 assert text.count(old2)==1
 text=text.replace(old2,old2+'\n    if(set && native_tank_pair_allied(row,col))set=0;')
 text=text.replace('int native_war_pair_blocked(u32 row,u32 col);\n'+old,'int native_war_pair_blocked(u32 row,u32 col);\nint native_tank_pair_allied(u32 row,u32 col);\n'+old,1)
 oldq='u32 native_relation_query(u32 row,u32 col,u32 channels) {\n    u32 bit,index,b,flags=0;\n    if(!relation_ready(row,col))return 0;'
 assert text.count(oldq)==1,text.count(oldq)
 text=text.replace(oldq,'int native_tank_pair_allied(u32 row,u32 col);\n'+oldq+'\n    if(native_tank_pair_allied(row,col))return 0;')
 # WAR 1.9: projectile descriptors may live in the mod's memory above 8 MB.
 text=rep(text,'u32 native_ray_filter_commit(u8* data,volatile u32* words,u32 tail,u32 field){',
          'u32 native_ray_filter_commit_inner(u8* data,volatile u32* words,u32 tail,u32 field){')
 old='end=base+tail;if(base<0x80000000U||end<base||end>0x807FFFDCU||'
 assert text.count(old)==1;text=text.replace(old,'end=base+tail;if(base<0x80000000U||end<base||end>0x817FFFDCU||')
 old='if(descriptor<0x80000000U||descriptor>0x807FFFDCU||(descriptor&3)||*(volatile u32*)descriptor!=0x50323533U)'
 assert text.count(old)==1;text=text.replace(old,'if(descriptor<0x80000000U||descriptor>0x817FFFDCU||(descriptor&3)||*(volatile u32*)descriptor!=0x50323533U)')
 text+='\n'+(R/'war224_ray_commit.c').read_text(encoding='utf-8')
 text+='\n/* WAR 1.9 probe PJA1: projectile allocations ok/failed, constructor 0x151C0698 (words 2,3) and 0x151C229C (words 4,5). */\nvolatile u32 conker_native_war_projectiles[6]={0x504A4131,1};\n'
 text+='/* WAR 1.11 probe WPN1: [magic,ver] then ctor1 shots by owner hand weapon [65] (64 = no pool owner), then ctor2 [65]. */\nvolatile u32 conker_native_war_weapon_shots[132]={0x57504E31,1};\n'
 text+='\n/* WAR 1.6 probe ATK1: rings of the last 64 entries of func_1505C7D8 (attack collision: a0 attacker actor, a1, a2, a3) and of its calls to func_1505C1E4 (attacker, victim, s6, s3): [magic,ver,index,0] then 64 x 4 words */\nvolatile u32 conker_native_war_attack[260]={0x41544B31,1};\nvolatile u32 conker_native_war_attack_hit[260]={0x41544831,1};\n'
 text+='/* WAR 1.7: per-participant kill scores (game descriptor+0x46+2i, 16 slots) and deaths (0x800E0AD0+2i, 16 slots) of participants 16..223 in TOTAL WAR / COLORS: scores [0..223], deaths [224..447]. Cleared with the retail tables at match start (0x151E2954). */\nvolatile unsigned short conker_native_war_scores[448];\n'
 text+='/* WAR 1.6 probe ATK2: [magic,ver] then stage counters all attackers (words 2..7) and P1 (words 10..15), see native_raptor128_support.py */\nvolatile u32 conker_native_war_attack_stages[18]={0x41544B32,1};\n'
 text+='\n/* WAR 1.5 probe DMG1: rings of the last 64 calls of func_1505D024 (event damage: a0 victim, a1 flags, a2, a3) and func_1505B9C4 (apply damage: a1 victim, a2, a3, sp+0x10 word): [magic,ver,index,0] then 64 x 4 words */\nvolatile u32 conker_native_war_damage_event[260]={0x444D4531,1};\nvolatile u32 conker_native_war_damage_apply[260]={0x444D4131,1};\n'
 return text

def assembly(lines,actors):
 """Adjust known64-sized spans/frames after ordinary55 emission."""
 text='\n'.join(lines)
 text=text.replace('conker_native_candidates+16424',f'conker_native_candidates+{40+P*P*4}')
 text=text.replace('conker_native_roster+64',f'conker_native_roster+{P}')
 # Stack frames hold byte arrays indexed by actor (253) or participant (224).
 # Actor-update: depth u8[A]@3C, order u8[A] right after it.
 order=(0x3C+A+3)&~3;update=(order+A+7)&~7
 select=(0x1C+A+3)&~3        # selector: u8[A]@1C, then its saved count
 scan=(0x5C+A+7)&~7          # matching-actor scan: u8[A]@5C
 assert update<0x8000 and select+8<0x8000
 patches={
  0x1508BA88:0x24650000|P,0x1508C094:0x24450000|P,
  0x1508A280:0x24040000|(P*4),0x1508A63C:0x29810000|P,0x1508A64C:0x24050000|P,0x1508A690:0x24040000|(P*4),
  0x1502BEE4:0x27BD0000|((-update)&65535),0x1502C038:0x27A50000|order,0x1502C0DC:0x27B10000|order,0x1502C1A0:0x27BD0000|update,
  0x1507A2F8:0x27BD0000|((-(select+4))&65535),0x1507A360:0xAFA40000|select,0x1507A364:0x8FA40000|select,0x1507A3A8:0x27BD0000|(select+4),
  0x150619A8:0x27BD0000|((-scan)&65535),0x15061B48:0x27BD0000|scan,
 }
 assert (select+4)%8==0,select
 # Row computations of the candidate banks: sll x,4 -> x*224.
 rows={0x1508A264:('t2','v1',0x00035100),0x1508BA84:('v1','t3',0x000B1900),0x1508C088:('v0','a3',0x00071100)}
 # v13b: dynamic actors get identity 255-index. Retail had25 records, so
 # this gave 255..231, far from participants (1..16) and map rows (17..28).
 # With253 records the auxiliary slots224..252 got tags31..3: participant and
 # map-row identities (crash in the first224 match with16 such actors live).
 # Above COUNT, map them cyclically into COUNT+13..255, the tags no spawn row
 # uses. COUNT<=16 and participant rows keep the retail instruction.
 aux_tags={0x1506C700:('t8','t6',0x01EEC023),0x1507336C:('t4','t3',0x006B6023),
           0x15074478:('t2','t3',0x030B5023),0x15083B2C:('t0','t8',0x03384023)}
 def aux_tag(pc,dst,idx,original):
  L=f'.Laux{pc:08X}'
  return '\n'.join(['lui $at,0x8009','lbu $at,-0x274($at)',f'sltiu ${dst},$at,17',f'bne ${dst},$zero,{L}r',
   f'subu ${dst},${idx},$at',f'bltz ${dst},{L}r','subu $at,$zero,$at','addiu $at,$at,243',
   f'{L}m:',f'subu ${dst},${dst},$at',f'bgez ${dst},{L}m','nop',f'addu ${dst},${dst},$at',
   f'subu ${dst},$zero,${dst}',f'b {L}d',f'addiu ${dst},${dst},255',f'{L}r:',f'.word 0x{original:08X}',f'{L}d:'])
 aux_seen=set()
 seen=set();count_seen=set();rows_seen=set()
 def block(m):
  pc=int(m[1],16);b=m[2];owner=actors.owner(pc)
  if pc==0x150162C0:b=f'lui $a1,{(A*812)>>16}\n'+b
  if pc in WORD_PATCHES:
   old=f'.word 0x{actors.word(pc):08X}';new=f'.word 0x{WORD_PATCHES[pc]:08X}'
   # Numeric-menu COUNT loads use that menu's instruction stream.
   if old not in b:
    old=f'.word 0x{(WORD_PATCHES[pc]&0x03FFFFFF)|(32<<26):08X}'
   assert old in b,(hex(pc),'COUNT load hidden by another wrapper',b[:160])
   b=b.replace(old,new,1);count_seen.add(pc)
  if pc in patches:
   b,n=re.subn(r'\.word 0x[0-9A-F]{8}',f'.word 0x{patches[pc]:08X}',b,count=1);assert n,(hex(pc),b);seen.add(pc)
  if pc in rows:
   dst,src,retail=rows[pc]
   # The55 build already widened this to sll x,6; replace whichever is present.
   b,n=re.subn(r'\.word 0x[0-9A-F]{8}',times224(dst,src),b,count=1);assert n,(hex(pc),b);rows_seen.add(pc)
  if pc in aux_tags:
   dst,idx,original=aux_tags[pc]
   assert actors.word(pc)==original,hex(pc)
   b,n=re.subn(r'\.word 0x'+f'{original:08X}',lambda _:aux_tag(pc,dst,idx,original),b,count=1);assert n,(hex(pc),b);aux_seen.add(pc)
  if owner in(0x1508BC20,0x1508BF14,0x15081690):
   def frame(mm):
    w=int(mm[1],16);op=w>>26;rs=w>>21&31;rt=w>>16&31;n=w&65535
    if rs!=29 or op not in(9,32,33,35,36,37,40,41,43,49,53,57,61):return mm[0]
    if owner==0x15081690:
     grow=A-77
     if op==9 and rt==29:n=n-grow if n&32768 else n+grow
     elif n>=0x130:n+=grow
    else:
     grow=P-64
     threshold=0x90 if owner==0x1508BC20 else 0xBC
     if op==9 and rt==29:n=n-grow if n&32768 else n+grow
     elif n>=threshold:n+=grow
    return f'.word 0x{imm(w,n):08X}'
   b=re.sub(r'\.word 0x([0-9A-F]{8})',frame,b)
  # The team menu adds one row per side for each stored increment.
  # Five counter units add ten total slots. Only RAPTOR uses the faster add.
  if pc==0x151E1A50:
   assert actors.word(pc)==0x30780002
   # WAR 1.0: the faster +10 also applies to TOTAL WAR / COLORS (modes 9/10).
   # HEIST 1.0: also mode 0 ($t9 is rewritten by the addu below).
   b=("lw $t7,0x64($sp)\nlbu $t7,0x42($t7)\nsltiu $t9,$t7,1\naddiu $at,$t7,-9\nsltiu $at,$at,2\nxori $t7,$t7,2\n"
      "sltiu $t7,$t7,1\nor $t7,$t7,$at\nor $t7,$t7,$t9\nsll $t7,$t7,2\naddu $t9,$a3,$t7\n"+b)
  if pc==0x151E1A58:b=rep(b,'.word 0x24F90001','.word 0x27390001')
  # 1.49 (user: "up raises the number of players and down lowers it, the
  # same amount"). func_151DE8F0 builds the menu bits from the stick: 1 = up,
  # 2 = down, 4 = left, 8 = right. In the team menu (RAPTOR/WAR/HEIST...)
  # bit 2 (down) added to the bot counter and bit 1 (up) took one unit off.
  # Now up adds and down takes off, and in modes 0/2/9/10 the decrement is
  # the same 5 units (10 slots) as the increment ($t7 = 4 there, 0 elsewhere,
  # set by the 0x151E1A50 block above). TANK uses func_151E1214 (up adds).
  if pc==0x151E1A50:b=rep(b,'.word 0x30780002','.word 0x30780001')
  if pc==0x151E1A68:
   assert actors.word(pc)==0x306E0001
   b=rep(b,'.word 0x306E0001','.word 0x306E0002')
  if pc==0x151E1A74:
   assert actors.word(pc)==0x24EFFFFF   # addiu t7,a3,-1
   b=rep(b,'.word 0x24EFFFFF','subu $t7,$a3,$t7\naddiu $t7,$t7,-1')
  # 1.20 (TANK crash): func_151E2834 fills the participant-kind table with 8
  # when option 8 == 8 (TANK). The start moved to conker_native_kind but the
  # loop end stayed at the retail 0x80087280, so the loop ran up through RAM
  # until it wrote N64 0xA0000003. End at the moved table's 224th byte.
  # 1.21: HEIST bag counter (heist224_hud.c). In func_151E966C, goal > 10 in
  # mode 0 -> one icon (20 px further left) and "collected/goal" text.
  if pc==0x151E999C:
   assert actors.word(pc)==0x8FAA00E4
   b=b+'\n'+'\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','beq $at,$zero,.Lhbag_n','nop',
      'lbu $at,0x42($at)','bne $at,$zero,.Lhbag_n','nop','slti $at,$a1,11','bne $at,$zero,.Lhbag_n','nop',
      'addiu $at,$s4,1','lui $a1,%hi(conker_native_heist_hud)','sw $at,%lo(conker_native_heist_hud)($a1)',
      'addiu $a1,$zero,1','addiu $s4,$zero,1','addiu $t2,$t2,-20','.Lhbag_n:'])
  if pc==0x151E9A20:
   assert actors.word(pc)==0x82AA0000
   b=b+'\n'+'\n'.join(['lui $at,%hi(conker_native_heist_hud)','lw $at,%lo(conker_native_heist_hud)($at)',
      'beq $at,$zero,.Lhbag_l','nop','addiu $t2,$zero,1','.Lhbag_l:'])
  if pc==0x151E9A38:
   assert actors.word(pc)==0x3C19800E
   b='\n'.join(['lui $at,%hi(conker_native_heist_hud)','lw $at,%lo(conker_native_heist_hud)($at)',
      'beq $at,$zero,.Lhbag_t','nop','move $a0,$s7','move $a1,$s0','lw $a2,0x104($sp)',
      'jal native_heist_bag_text','move $a3,$at','.Lhbag_t:'])+'\n'+b
  # 1.22: HEIST effect budget (heist224_draw.c). In func_151674F8's budgeted
  # instance loop, $t9 = type drawer, $a0 = gfx, $a1 = object, $t4 = next and
  # the delay slot stores it to ($s1). Effect drawers (smoke/sparks, types
  # 27/28/73/74/86) beyond this frame's budget are skipped: gfx unchanged.
  if pc==0x151677F8:
   assert actors.word(pc)==0x0320F809 and actors.word(pc+4)==0xAE2C0000
   # 1.30: the drawer checks the display-list limit only after each draw, with
   # a 400-command margin; one tank is ~3500 commands (16 tanks: 62 584 of
   # 63 600). With the big buffers (limit >= 40000: WAR/HEIST/TANK enlarged) an
   # object is not drawn when fewer than 6000 commands are left, so the last
   # tank can never run past the buffer.
   b='\n'.join(['lui $t7,0x800C','lw $t7,-0x145C($t7)','ori $at,$zero,40000','slt $at,$t7,$at','bne $at,$zero,.Ldlg_ok','nop',
      'lui $t8,0x800C','lbu $t8,-0x1640($t8)','sll $t8,$t8,2','lui $t6,0x800C','addu $t6,$t6,$t8','lw $t6,-0x1638($t6)',
      'subu $t6,$a0,$t6','sra $t6,$t6,3','addiu $t7,$t7,-6000','slt $at,$t7,$t6','bne $at,$zero,.Lhfx_skip','nop',
      '.Ldlg_ok:'])+'\n'+b
   b='\n'.join(['lui $at,0x1513','ori $at,$at,0xCBF0','beq $t9,$at,.Lhfx_chk','nop',
      'lui $at,0x1513','ori $at,$at,0xDB00','bne $t9,$at,.Lhfx_go','nop',
      '.Lhfx_chk:','lui $t6,%hi(conker_native_heist_fx_left)','lw $t5,%lo(conker_native_heist_fx_left)($t6)',
      'blez $t5,.Lhfx_skip','addiu $t5,$t5,-1','sw $t5,%lo(conker_native_heist_fx_left)($t6)','beq $0,$0,.Lhfx_go','nop',
      '.Lhfx_skip:','lui $t6,%hi(conker_native_heist_fx+12)','lw $t5,%lo(conker_native_heist_fx+12)($t6)','addiu $t5,$t5,1',
      'sw $t5,%lo(conker_native_heist_fx+12)($t6)','sw $t4,0($s1)','move $v0,$a0','beq $0,$0,.L15167800','nop',
      '.Lhfx_go:'])+'\n'+b
  # 1.25 TANK groups: func_151E5F64 returns the participant's team; without
  # team mode it returns the index (every tank alone, 0..7 with 8 players).
  # In TANK (mode 1) return index & 7: 8 ally groups, team values stay 0..7.
  # 1.26: in a real match 0x800BE616 is 1 (measured in the 1.25 TANK crash
  # dump: teams 0..15 with 16 tanks), so the team comes from the teams table
  # and the no-team branch above never ran. The TANK check is now at the entry.
  # 1.34: TANK with more than 16 tanks ended instantly: the end-of-match check
  # func_151E565C counts who is still in with 16-bit masks (0x800D18A0). At
  # its entry, while no tank has the kill goal (tank224_ai.c) it answers
  # "not over" (v0 = 0) without running the retail check; at the goal the
  # retail check runs and ends the match. a0..a3 and ra are kept.
  if pc==0x151E565C:
   assert actors.word(pc)==0x27BDFF40
   b='\n'.join(['addiu $sp,$sp,-40','sw $ra,16($sp)','sw $a0,20($sp)','sw $a1,24($sp)','sw $a2,28($sp)','sw $a3,32($sp)',
      'jal native_tank_goal_gate','nop','lw $ra,16($sp)','lw $a0,20($sp)','lw $a1,24($sp)','lw $a2,28($sp)','lw $a3,32($sp)',
      'beq $v0,$zero,.Ltgoal_run','addiu $sp,$sp,40','jr $ra','move $v0,$zero','.Ltgoal_run:'])+'\n'+b
  # 1.35 TANK "the shot animation plays but no shell comes out": the object
  # allocator func_1513264C refuses (returns 0) when 0x800DC63C, the count of
  # live objects (shells, explosions, smoke; 17 with 8 tanks), reaches 301.
  # With 222 bots firing the count sits at the cap and almost every new shell,
  # P1's included, is refused. TANK with more than 16 tanks: cap 560, and 640
  # when the current actor (0x800D154C, inside the actor pool) is a human
  # (participant +0x127 < humans 0x8008FD90), so P1 always has room.
  if pc==0x15132674:
   assert actors.word(pc)==0x29C1012D
   b=rep(b,'.word 0x29C1012D','\n'.join([
      'lui $t8,0x8009','lw $t8,-0x22c($t8)','beq $t8,$zero,.Lobjcap_r','nop',
      'lbu $t8,0x42($t8)','xori $t8,$t8,1','bne $t8,$zero,.Lobjcap_r','nop',
      'lui $t8,0x8009','lbu $t8,-0x274($t8)','sltiu $t8,$t8,17','bne $t8,$zero,.Lobjcap_r','nop',
      'addiu $t9,$zero,560','lui $t8,0x800D','lw $t8,0x154C($t8)',
      'lui $at,%hi(conker_native_actor_pool)','addiu $at,$at,%lo(conker_native_actor_pool)',
      'sltu $at,$t8,$at','bne $at,$zero,.Lobjcap_c','nop',
      'lui $at,%hi(conker_native_actor_pool+205436)','addiu $at,$at,%lo(conker_native_actor_pool+205436)',
      'sltu $at,$t8,$at','beq $at,$zero,.Lobjcap_c','nop',
      'lbu $t8,0x127($t8)','lui $at,0x8009','lb $at,-0x270($at)','slt $t8,$t8,$at','beq $t8,$zero,.Lobjcap_c','nop',
      'addiu $t9,$zero,640',
      '.Lobjcap_c:','slt $at,$t6,$t9','beq $zero,$zero,.Lobjcap_d','nop',
      '.Lobjcap_r:','slti $at,$t6,0x12D','.Lobjcap_d:']))
  if pc==0x151E5F64:
   assert actors.word(pc)==0x3C0E800C
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','beq $at,$zero,.Ltgrp','nop',
      'lbu $at,0x42($at)','xori $at,$at,1','bne $at,$zero,.Ltgrp','nop','jr $ra','andi $v0,$a0,3','.Ltgrp:'])+'\n'+b
  # 1.30: the user tells teams by flag colour (actor+0x68 = min(team,3)+1, 4
  # colours) and the TANK script has 4-entry team tables: 4 teams, index & 3.
  # 1.27 TANK allies: the AI keeps its own side per participant at
  # resource+0xE64 (words) and skips only same-side targets. It held 0..15 in
  # the 1.26 match (measured: every tank targeted its own ally i^8, which now
  # spawns next to it). At the entry of func_1508C5B8 (candidate pass, every
  # frame) TANK with 9..16 tanks rewrites side[i] = i & 7.
  if pc==0x1508C5B8:
   assert actors.word(pc)==0x27BDFF40
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','beq $at,$zero,.Ltside','nop',
      'lbu $at,0x42($at)','xori $at,$at,1','bne $at,$zero,.Ltside','nop',
      # 1.30: 4 teams (index & 3) and 5..16 tanks; above 16 the word banks are set in C (tank224_ai.c).
      'lui $t0,0x8009','lbu $t0,-0x274($t0)','addiu $t1,$t0,-5','sltiu $t1,$t1,12','beq $t1,$zero,.Ltside','nop',
      'lui $t1,0x800D','lw $t1,0x23B0($t1)','beq $t1,$zero,.Ltside','move $t2,$zero',
      '.Ltsidel:','andi $t3,$t2,3','sw $t3,0xE64($t1)',
      # 1.28: targets picked before the sides were fixed stay (1.27 match: 1<->9 and 2->10 for the
      # whole match, 8->0 for 12 s). A target (resource+0x11C) of the same group is dropped (-1).
      'lw $t4,0x11C($t1)','sltu $at,$t4,$t0','beq $at,$zero,.Ltsiden','andi $t4,$t4,3',
      'bne $t4,$t3,.Ltsiden','addiu $t4,$zero,-1','sw $t4,0x11C($t1)','.Ltsiden:',
      'addiu $t2,$t2,1','bne $t2,$t0,.Ltsidel','addiu $t1,$t1,4',
      '.Ltside:'])+'\n'+b
  # 1.28 TANK crash (crash_v32): the matrix pool (func_15004E80, 2 buffers of
  # count*64 bytes, count = level header +0x1A = 200 in TANK) holds 14 matrices
  # per tank: 16 tanks need 224+. func_1502DB84 checks room, but the
  # one-matrix path of func_1502DF38 (0x1502E420) does not: it wrote matrix
  # 201 over the next heap block header (heap walk read 0x7AE60008).
  # TANK with more than 8 tanks: count += (COUNT-8)*20 (360 with 16).
  if pc==0x15004EA8:
   assert actors.word(pc)==0x31E4FFFF
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','beq $at,$zero,.Lmtxn','nop',
      'lbu $at,0x42($at)','xori $at,$at,1','bne $at,$zero,.Lmtxn','nop',
      # 1.30: only 9..16 tanks; above 16 the mod's own 8064-matrix pool (redirect_native_matrix_pool) is used.
      'lui $t9,0x8009','lbu $t9,-0x274($t9)','addiu $at,$t9,-9','sltiu $at,$at,8','beq $at,$zero,.Lmtxn','addiu $t9,$t9,-8',
      'sll $at,$t9,4','sll $t9,$t9,2','addu $t9,$t9,$at','addu $t7,$t7,$t9','andi $t7,$t7,0xFFFF','.Lmtxn:'])+'\n'+b
  # All modes: the one-matrix path refuses when the pool is full, like
  # func_1502DB84 (actor matrix pointer 0x1D4 = 0, nothing copied).
  if pc==0x1502E420:
   assert actors.word(pc)==0x8E050000
   b='\n'.join(['lw $at,0($s0)','lui $t8,0x800C','lw $t8,0x3E8C($t8)','subu $at,$at,$t8','addiu $at,$at,0x40',
      'lui $t8,0x800C','lhu $t8,0x3E7C($t8)','sll $t8,$t8,6','sltu $at,$t8,$at','beq $at,$zero,.Lmtxok','nop',
      'sw $zero,0x1D4($s1)','beq $zero,$zero,.L1502E460','nop','.Lmtxok:'])+'\n'+b
  # 1.27 TANK crash on fire: HUD rank texts. The retail text table has
  # ordinals 1..12 only at entries 9..20 (entry 8 + rank); entry 23 is not a
  # string (0xBC806507). With 16 tanks and individual scores P1 was 15th and
  # sprintf's %s read it (crash_v31). Ranks above 12 use conker_native_rank_text
  # (tank224_hud.c, 8 bytes per rank, same ordinal glyphs 0xB6..0xB9).
  # func_150918EC: string in $t9, rank*4 in $t8 (0x1509201C) or $t6 (0x15092FF0).
  for rpc,rreg,rword in ((0x1509201C,'t8',0xAFAD0068),(0x15092FF0,'t6',0x24E7DCF4)):
   if pc==rpc:
    assert actors.word(pc)==rword,hex(pc)
    L=f'.Lrank{pc:08X}'
    b='\n'.join([f'sltiu $at,${rreg},52',f'bne $at,$zero,{L}','nop',f'andi ${rreg},${rreg},0x3FC',f'sll ${rreg},${rreg},1',
       'lui $t9,%hi(conker_native_rank_text)','addiu $t9,$t9,%lo(conker_native_rank_text)',f'addu $t9,$t9,${rreg}',f'{L}:'])+'\n'+b
  # func_151EA15C (scoreboard): $v0 = rank-1 (>=0), string in $t5.
  if pc==0x151EABC0:
   assert actors.word(pc)==0x24E7BAA8
   b='\n'.join(['sltiu $at,$v0,12','bne $at,$zero,.Lrank151EABC0','nop','andi $at,$v0,0xFF','addiu $at,$at,1','sll $at,$at,3',
      'lui $t5,%hi(conker_native_rank_text)','addiu $t5,$t5,%lo(conker_native_rank_text)','addu $t5,$t5,$at','.Lrank151EABC0:'])+'\n'+b
  # 1.25 TANK menu (func_151E1214, modes without teams): the player maximum $s4
  # comes from 0x800AB74C (8 in TANK). In TANK it is 16 (8 groups of 2).
  if pc in (0x151E1350,0x151E1430):
   assert actors.word(pc)==0x3C138009
   L=f'.Ltmax{pc:08X}'
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','lbu $at,0x42($at)','xori $at,$at,1',
      f'bne $at,$zero,{L}','nop','addiu $s4,$zero,224',f'{L}:'])+'\n'+b
  # 1.30 TANK 224 menu. The bot counter (0x8008FDA0, via $s3) is read unsigned
  # (it goes past 127); above 8 players each press adds/removes 4 (one tank per
  # team) and a decrement never goes below 0 (lbu cannot show -1 any more).
  for cpc,cword in ((0x151E1374,0x82620000),(0x151E1394,0x82620000),(0x151E13CC,0x82620000),(0x151E13EC,0x82620000),
                    (0x151E140C,0x82620000),(0x151E1438,0x826F0000),(0x151E1458,0x826A0000)):
   if pc==cpc:
    assert actors.word(pc)==cword,hex(pc)
    b=rep(b,f'.word 0x{cword:08X}',f'.word 0x{(cword&0x03FFFFFF)|(36<<26):08X}')
  if pc==0x151E1380:
   assert actors.word(pc)==0x244F0001
   b=rep(b,'.word 0x244F0001','\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','lbu $at,0x42($at)','xori $at,$at,1',
      'bne $at,$zero,.Ltinc','addiu $t7,$v0,1',
      # 1.44 (user: 10 more per team): TANK total goes to the next multiple of 40 (1, 40, 80 ... 200, 224 capped by the loop end)
      'addu $t7,$a1,$v0','move $at,$zero','.Lti10:','addiu $at,$at,40','sltu $t5,$t7,$at','beq $t5,$zero,.Lti10','nop',
      'subu $t7,$at,$a1','.Ltinc:']))
  if pc==0x151E13D8:
   assert actors.word(pc)==0x244DFFFF
   b=rep(b,'.word 0x244DFFFF','\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','lbu $at,0x42($at)','xori $at,$at,1',
      'bne $at,$zero,.Ltdec','addiu $t5,$v0,-1',
      # 1.44: TANK total goes to the previous multiple of 40 (below 40: 1 player) (t3 is live here: t4/at only)
      'addu $t5,$a1,$v0','move $at,$zero','.Ltd10:','addiu $at,$at,40','sltu $t4,$at,$t5','bne $t4,$zero,.Ltd10','nop',
      'addiu $at,$at,-40','subu $t5,$at,$a1','.Ltdec:','bgez $t5,.Ltdec0','nop','move $t5,$zero','.Ltdec0:']))
  # The roster tail (-1 past the last player) was only written when fewer than
  # 16 players: now up to 224 (the end literal is already conker_native_roster+224).
  if pc==0x151E1514:
   assert actors.word(pc)==0x2A810010;b=rep(b,'.word 0x2A810010','.word 0x2A8100E0')
  if pc==0x151E1520:
   assert actors.word(pc)==0x24040010;b=rep(b,'.word 0x24040010','.word 0x240400E0')
  # 1.42 (user: with 1..4 players the retail icons showed first): from 1 player on.
  # With more than 4 players TANK draws the 4 teams and their sizes instead of
  # one label per player (224 labels would run off the screen): tank224_ai.c.
  if pc==0x151E1678:
   assert actors.word(pc)==0x1A800019
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','lbu $at,0x42($at)','xori $at,$at,1','bne $at,$zero,.Ltmenu','nop',
      'slti $at,$s4,1','bne $at,$zero,.Ltmenu','nop','jal native_tank_menu_teams','move $a0,$s4',
      'beq $zero,$zero,.L151E16E0','nop','.Ltmenu:'])+'\n'+b
  # 1.31: black screen with 224 TANK (game thread stuck in func_151E2834).
  # Without team mode each bot gets the first free bit of a 32-bit mask
  # ($a0) as its score team (0x151E2FEC..0x151E300C); past 32 participants
  # no bit is free and sllv only uses 5 bits, so the search never ends. From
  # 32 on the slot is used as is ($v0 = 0, team = $v1): unique scoring teams.
  for tpc,tword in ((0x151E2FEC,0x00447824),(0x151E2FFC,0x240E0001)):
   if pc==tpc:
    assert actors.word(pc)==tword,hex(pc)
    L=f'.Lteam32_{pc:08X}'
    b='\n'.join(['sltiu $at,$v1,32',f'bne $at,$zero,{L}','nop','move $v0,$zero','beq $zero,$zero,.L151E3010','nop',f'{L}:'])+'\n'+b
  if pc==0x151E2B7C:
   assert actors.word(pc)==0x3C028008;b=rep(b,'.word 0x3C028008','lui $2,%hi(conker_native_kind+224)')
  if pc==0x151E2B80:
   assert actors.word(pc)==0x24427280;b=rep(b,'.word 0x24427280','addiu $2,$2,%lo(conker_native_kind+224)')
  # The original resolver has just returned a writable XYZ short triple.
  if pc==0x1508548C:
   assert actors.word(pc)==0x3C0C800D
   b='move $a0,$s0\naddiu $a1,$sp,0x78\njal native_space_raptor_spawn\nnop\n'+b
  # v13c: guarded animation interpreter. Two224 crashes jumped to 0x8009A120,
  # the default sequence (float data) returned by func_1507BB28, read as code
  # past the214-entry handler table at0x80086730 (entries37/151/163 are NULL).
  if pc==0x1507BD04:
   b=rep(b,'.word 0x904E0000','beq $v0,$zero,.Lanim_default\nlui $at,0x800A\naddiu $at,$at,-0x5EE0\nbeq $v0,$at,.Lanim_default\nnop\n.word 0x904E0000')
  if pc==0x1507BD5C:
   b=rep(b,'.word 0x8F190000','.word 0x8F190000\nlui $at,0x1500\nsubu $t8,$t9,$at\nlui $at,0x0030\nsltu $at,$t8,$at\nbeq $at,$zero,.Lanim_bad\nnop')
  if pc==0x1507BDA0:
   b=rep(b,'.word 0x27BD0030','.word 0x27BD0030\n'+'\n'.join([
    '.Lanim_default:','lui $t8,%hi(conker_native_anim_guard)','addiu $t8,$t8,%lo(conker_native_anim_guard)',
    'lw $at,8($t8)','addiu $at,$at,1','sw $at,8($t8)','b .Lanim_record','nop',
    '.Lanim_bad:','lui $t8,%hi(conker_native_anim_guard)','addiu $t8,$t8,%lo(conker_native_anim_guard)',
    'lw $at,12($t8)','addiu $at,$at,1','sw $at,12($t8)','sw $t6,16($t8)','sw $t9,20($t8)',
    '.Lanim_record:','lw $at,0x218($s0)','sw $at,24($t8)','lbu $at,0x232($s0)','sw $at,28($t8)',
    'lui $at,0x800C','lbu $at,0x3E78($at)','sw $at,32($t8)','sw $zero,0x218($s0)','addiu $at,$zero,1',
    'b .L1507BD80','sh $at,0x21C($s0)']))
  # v13d: hit reaction dispatch in the damage routine (func_1505B9C4). Its
  # table at0x80086694 holds37 handlers (types0..36; 37/38 are NULL). The
  # third224 crash called it with type253 (attacker raptor193, victim211):
  # 0x80086694+253*4 is 0x80086A88, the default animation record 0x8009A120.
  # Skip unknown types, as if the hit had no reaction, and record the case.
  if pc==0x1505BD7C:
   b=rep(b,'.word 0x3C198008','\n'.join(['sltiu $at,$v0,37','bne $at,$zero,.Lhit_ok','nop',
    'lui $t9,%hi(conker_native_hit_guard)','addiu $t9,$t9,%lo(conker_native_hit_guard)',
    'lw $at,8($t9)','addiu $at,$at,1','sw $at,8($t9)','sw $v0,12($t9)','lw $at,0x68($sp)','sw $at,16($t9)',
    'sw $s0,20($t9)','lbu $at,0x67($sp)','sw $at,24($t9)','b .L1505BDA0','nop','.Lhit_ok:','.word 0x3C198008']))
  # v13g: the candidate refresh rebuilds a single row per call (cursor
  # resource+0x1704) and runs once per frame (caller func_1509DFC4 @0x1509E094,
  # absent from the decompiled C; 0x1508BA1C in func_1508B9BC is not hit): each
  # of224 lists was ~7.5 s old. At its return, loop back to the entry until
  # ceil(COUNT/16) rows are done (COUNT 17..224). A first attempt moved the body
  # to a normal section and crashed at once: keep it a patch. CRF1 words:
  # calls, extra rows, last reps, rows done in the current call.
  if pc==0x1508A6F4:
   b=rep(b,'.word 0x03E00008','\n'.join(['addiu $sp,$sp,0xA8',
    'lui $at,%hi(conker_native_candidate_refresh)','addiu $at,$at,%lo(conker_native_candidate_refresh)',
    'lw $v1,20($at)','addiu $v1,$v1,1','lui $t8,0x8009','lbu $t8,-0x274($t8)',
    'sltiu $t9,$t8,17','bne $t9,$zero,.Lcrf_done','addiu $t8,$t8,15',
    'sltiu $t9,$t8,240','beq $t9,$zero,.Lcrf_done','srl $t8,$t8,4',
    'sltu $t9,$v1,$t8','beq $t9,$zero,.Lcrf_done','nop',
    'sw $v1,20($at)','lw $t9,12($at)','addiu $t9,$t9,1','sw $t9,12($at)',
    'b .L1508A1BC','nop',
    '.Lcrf_done:','sw $zero,20($at)','lw $t9,8($at)','addiu $t9,$t9,1','sw $t9,8($at)','sw $v1,16($at)',
    'jr $ra','or $v0,$zero,$zero']))
  # v13m: RAPTOR goal 500. func_151E565C is the end-of-match check: per mode it
  # picks a goal from the options (RAPTOR: option 18, lb v1,0x12($a2) in the
  # delay slot at 0x151E5BB4) and at 0x151E5BD4 compares each team score with
  # it. At that join, RAPTOR (mode byte 2) with more than 16 players and goal
  # 100 compares against 500. $at/$t1 are free here ($t1 is reloaded next).
  # v13n: the SCORE option is 1..5 in RAPTOR (menu shows x100); compare x100.
  if pc==0x151E5BD4:
   b='\n'.join(['addiu $at,$v1,-1','sltiu $at,$at,5','beq $at,$zero,.Lgoal5_done',
     'lui $t1,0x8009','lw $t1,-0x22c($t1)','lbu $t1,0x42($t1)','addiu $t1,$t1,-2','bne $t1,$zero,.Lgoal5_done','nop',
     'sll $at,$v1,1','addu $at,$at,$v1','sll $at,$at,3','addu $v1,$at,$v1','sll $v1,$v1,2','.Lgoal5_done:'])+'\n'+b
  # v13n: options screen (func_151E3344). In the per-option loop $s0 is the
  # option number and $s1 its value; at 0x151E3A78 every path has loaded $s1
  # and is about to print it. RAPTOR (mode 2) shows option 18 (SCORE) x100.
  # Only $at is used: $t9/$t3 already hold the print type here.
  # v13o: lives (option 2) value 6 prints the game's own "INFINITE" string
  # (string table entry 0xB4) through the existing "%s" print at 0x151E3B50.
  if pc==0x151E3A78:
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','lbu $at,0x42($at)','addiu $at,$at,-2',
     'bne $at,$zero,.Lscore_done','nop',
     'addiu $at,$s0,-2','bne $at,$zero,.Lscore_x100','nop',
     'addiu $at,$s1,-6','beq $at,$zero,.L151E3B50','nop','b .Lscore_done','nop',
     '.Lscore_x100:','addiu $at,$s0,-18','bne $at,$zero,.Lscore_done','nop',
     'sll $at,$s1,1','addu $at,$at,$s1','sll $at,$at,3','addu $s1,$at,$s1','sll $s1,$s1,2','.Lscore_done:'])+'\n'+b
  # WAR 1.2: func_15015E80 allocates the two display-list buffers with
  # count*8 bytes, count = level header +0x1C (+400); about 22400 commands in
  # WAR. With 224 squirrels/Tediz the list overran its 0x2BC00-byte buffer and
  # wrote GBI commands (E4/FB/E7/F1) over the next heap node, crashing the
  # heap later. In TOTAL WAR / COLORS with more than 16 players both requests
  # use 64000 commands (512000 bytes; WAR 1.14: 44000 overflowed by ~3870 commands once every gun dealt damage, measured in the crash dump). RAPTOR and small matches are unchanged.
  for dl_pc,dl_label in((0x15015ECC,'.Ldlwar1'),(0x15015EFC,'.Ldlwar2')):
   if pc==dl_pc:
    # 1.26: also TANK (mode 1) with more than 8 tanks. The count actually
    # requested is kept in conker_native_dl_count for the limit below.
    b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','lbu $at,0x42($at)',f'beq $at,$zero,{dl_label}_m0','addiu $at,$at,-1',
      f'beq $at,$zero,{dl_label}_t','addiu $at,$at,-8','sltiu $at,$at,2',
      f'beq $at,$zero,{dl_label}','nop',f'{dl_label}_m0:','lui $at,0x8009','lbu $at,-0x274($at)','sltiu $at,$at,17',
      f'bne $at,$zero,{dl_label}','nop',f'beq $zero,$zero,{dl_label}_big','nop',
      f'{dl_label}_t:','lui $at,0x8009','lbu $at,-0x274($at)','sltiu $at,$at,9',f'bne $at,$zero,{dl_label}','nop',
      f'{dl_label}_big:','ori $a0,$zero,64000',dl_label+':',
      'lui $at,%hi(conker_native_dl_count)','sw $a0,%lo(conker_native_dl_count)($at)'])+'\n'+b
  # 1.36 TANK 224 (no shell, then a crash in func_151D26C0): the heap was full
  # (1.35 memory just before the crash: 1.1 MB free in pieces, largest 24 KB;
  # 569 per-tank vertex blocks of 3988 bytes = 2.3 MB). func_15167A68 asks the
  # heap with "return 0" instead of halting, so shells were not created and
  # one caller used the 0. The two 512000-byte display lists (big modes, 64000
  # commands) move out of the heap to 0x80800000/0x80880000 (heist224_draw.c,
  # checked empty first, else the heap as before): 1 MB back to the heap.
  # $t9/$t2 hold the size; a1..a3 are set again for the retail call.
  for dr_pc,dr_size,dr_which,dr_next in((0x15015ED0,'$t9',0,'.L15015ED8'),(0x15015F00,'$t2',1,'.L15015F08')):
   if pc==dr_pc:
    assert actors.word(pc)==0x0C000F10,hex(pc)
    L=f'.Ldlres{dr_which}'
    b='\n'.join(['addiu $sp,$sp,-24',f'sw {dr_size},16($sp)',f'move $a0,{dr_size}','jal native_dl_buffer',f'addiu $a1,$zero,{dr_which}',
       f'lw {dr_size},16($sp)','addiu $sp,$sp,24',f'beq $v0,$zero,{L}_call','nop',f'beq $zero,$zero,{dr_next}','nop',
       f'{L}_call:','addiu $a1,$zero,0xff','addiu $a2,$zero,2','move $a3,$zero'])+'\n'+b
  # 1.47 probe TMV1 (tank224_ai.c): after the first floor query of
  # func_15058898 (0x15058A20: "b 0x15058A50", lw v0 in its delay slot).
  # The floor out is sp+0x7C; s0 = actor. v0 is kept; ra is saved by the function.
  if pc==0x15058A20:
   assert actors.word(pc)==0x1000000B,hex(actors.word(pc))
   b='\n'.join(['addiu $sp,$sp,-24','sw $v0,16($sp)','move $a0,$s0','jal native_tank_move_probe','addiu $a1,$sp,0x94',
      'lw $v0,16($sp)','addiu $sp,$sp,24'])+'\n'+b
  # 1.48 tank wall guard (tank224_ai.c, TWG1): before func_15058898 stores
  # the frame's floor (0x15058E8C: swc1 f6,0x180(s0), f6 = sp+0x7C), the guard
  # may rewrite sp+0x7C and the tank's X/Z; f6 is reloaded after the call.
  # Nothing but ra/s0 (restored by the epilogue) is live after this store.
  if pc==0x15058E8C:
   assert actors.word(pc)==0xE6060180,hex(actors.word(pc))
   b='\n'.join(['addiu $sp,$sp,-24','move $a0,$s0','jal native_tank_floor_guard','addiu $a1,$sp,0x94',
      'addiu $sp,$sp,24','lwc1 $f6,0x7C($sp)'])+'\n'+b
  # 1.51 actor sound gate (sound224_gate.c, SND1). After the prologue of
  # func_10010630 (0x10010650: lw t6,0(s0)): s0 = actor, the sound id is the
  # halfword at 0x42(sp) (a0 saved at 0x40), a2 is in s1, a3 saved at 0x4C.
  # The rest of the function reloads a0..a3, so the call may clobber them.
  # A refused sound leaves like the retail "no actor" exit (0x10010654).
  if pc==0x10010650:
   assert actors.word(pc)==0x8E0E0000,hex(actors.word(pc))
   b='\n'.join(['lhu $a0,0x42($sp)','move $a1,$s0','jal native_sound_gate','nop','bne $v0,$zero,.Lsnd_go','nop',
      'b .L10010710','lw $ra,0x3c($sp)','.Lsnd_go:'])+'\n'+b
  # 1.49 WAR to 200 team kills (war224_kills.c, WKL1).
  # HUD: func_151E9D18 joins at 0x151EA03C to store the team numbers s1/s2 at
  # 0x800E0AA0/2 and draw them; in WAR > 16 they become the team kills.
  # s3 (display list) is callee-saved; t/a/v registers are reloaded after.
  if pc==0x151EA03C:
   assert actors.word(pc)==0x3C02800E,hex(actors.word(pc))
   b='\n'.join(['jal native_war_hud_kills','nop','beq $v0,$zero,.Lwkl_raw','lui $v0,0x800E','addiu $v0,$v0,0xAA0',
      'lh $s1,0($v0)','lh $s2,2($v0)','b .L151EA060','nop','.Lwkl_raw:'])+'\n'+b
  # End: func_151E565C stores its result (v0) at 0x800E0C20 at 0x151E5F3C and
  # returns it; in WAR > 16 native_war_end_decision replaces it (over only at
  # 200 kills, winner team at 0x800E0AAA). Only ra/s0..s5 (restored by the
  # epilogue) are live after.
  if pc==0x151E5F38:
   assert actors.word(pc)==0x3C01800E,hex(actors.word(pc))
   b='\n'.join(['move $a0,$v0','jal native_war_end_decision','nop'])+'\n'+b
  # 1.36: team kills on the TANK HUD (func_150918EC entry; a0..a3 and ra kept).
  if pc==0x150918EC:
   assert actors.word(pc)==0x27BDFD88
   b='\n'.join(['addiu $sp,$sp,-40','sw $ra,16($sp)','sw $a0,20($sp)','sw $a1,24($sp)','sw $a2,28($sp)','sw $a3,32($sp)',
      'jal native_tank_hud_kills','nop','lw $ra,16($sp)','lw $a0,20($sp)','lw $a1,24($sp)','lw $a2,28($sp)','lw $a3,32($sp)',
      'addiu $sp,$sp,40'])+'\n'+b
  # 1.26: the retail overflow limit (0x800BEBA4) is the distance between the
  # two buffers minus 400, which assumes they are adjacent. TANK crash dump
  # (1.25, 16 tanks): buffers 0x8010AE00 and 0x80188430 with a block between
  # them gave 63798 for a 24400-command buffer, so an explosion overran it.
  # The distance is capped at the requested count. $at holds 0x800C0000 for
  # the store that follows; $t5 and $t8 are dead here.
  if pc==0x15015F24:
   assert actors.word(pc)==0x25CFFE70
   b='\n'.join(['lui $t8,%hi(conker_native_dl_count)','lw $t8,%lo(conker_native_dl_count)($t8)','beq $t8,$zero,.Ldlcap',
      'slt $t5,$t8,$t6','beq $t5,$zero,.Ldlcap','nop','move $t6,$t8','.Ldlcap:'])+'\n'+b
  # WAR 1.3d probe WGV1: the script's "give weapon" native calls func_15080620
  # at 0x150988E8 (slot 0, +0x74) and 0x15098904 (slot 1, +0x75, class
  # weapon). Record count, last participant (a0) and weapon (a2) per site.
  # $a3 is free here: the jal's delay slot sets it to 0.
  for wg_pc,wg_off in((0x150988E8,8),(0x15098904,20)):
   if pc==wg_pc:
    b='\n'.join(['lui $at,%hi(conker_native_war_give)',
      f'lw $a3,%lo(conker_native_war_give+{wg_off})($at)','addiu $a3,$a3,1',
      f'sw $a3,%lo(conker_native_war_give+{wg_off})($at)',
      f'sw $a0,%lo(conker_native_war_give+{wg_off+4})($at)',
      f'sw $a2,%lo(conker_native_war_give+{wg_off+8})($at)'])+'\n'+b
  # WAR 1.3e probe WGV2: at the entry of func_15080620 and func_1506045C keep
  # a ring of the last 64 calls {caller $ra, a0, a1, a2}. At a function entry
  # $at/$t0/$t1 hold nothing the callee reads.
  for rg_pc,rg_sym in((0x15080620,'conker_native_war_give_ring'),(0x1506045C,'conker_native_war_switch_ring')):
   if pc==rg_pc:
    b='\n'.join([f'lui $at,%hi({rg_sym})',f'addiu $at,$at,%lo({rg_sym})',
      'lw $t0,8($at)','andi $t1,$t0,63','sll $t1,$t1,4','addu $t1,$t1,$at',
      'sw $ra,16($t1)','sw $a0,20($t1)','sw $a1,24($t1)','sw $a2,28($t1)',
      'addiu $t0,$t0,1','sw $t0,8($at)'])+'\n'+b
  # WAR 1.4: func_1508DC24 reads the participant's weapon point from
  # resource+0xEB0+4*i (16 retail slots) at 0x1508DD68. In TOTAL WAR / COLORS,
  # participants 16..223 read the widened word bank 26 (0xEB0) instead of the
  # point ids that follow. $s4 = i*4; $t6/$t7 are rewritten right after.
  if pc==0x1508DD68:
   wb='conker_native_word_banks+40+%d'%(26*224*4)
   b='\n'.join(['sltiu $t6,$s4,64','bne $t6,$zero,.Lwareb_raw','nop',
     'lui $t7,0x8009','lw $t7,-0x22c($t7)','lbu $t7,0x42($t7)','sltiu $t6,$t7,2','bne $t6,$zero,.Lwareb_m0','addiu $t7,$t7,-9','sltiu $t7,$t7,2',
     'beq $t7,$zero,.Lwareb_raw','nop','.Lwareb_m0:',
     f'lui $t6,%hi({wb})','addu $t6,$t6,$s4',f'lw $v1,%lo({wb})($t6)','b .Lwareb_done','nop',
     '.Lwareb_raw:',b,'.Lwareb_done:'])
  # WAR 1.5: when a participant takes a WAR weapon point, func_1508DC24 stores
  # the point in resource+0xEB0+4*p (0x1508E584) and 1 in resource+0x5C+4*p
  # (0x1508E594), raw 16-slot tables. In TOTAL WAR / COLORS, participants
  # 16..223 store into word bank 26 (0xEB0) and the 224-entry flags bank.
  # $v0 = p*4 (set at 0x1508E53C); $t3/$t9 are dead here.
  for pk_pc,pk_sym,pk_reg,pk_lbl in((0x1508E584,'conker_native_word_banks+40+%d'%(26*224*4),'$t2','.Lwpk1'),
                                     (0x1508E594,'conker_native_vectors+48','$t5','.Lwpk2')):
   if pc==pk_pc:
    b='\n'.join(['sltiu $t3,$v0,64',f'bne $t3,$zero,{pk_lbl}_raw','nop',
      'lui $t9,0x8009','lw $t9,-0x22c($t9)','lbu $t9,0x42($t9)','sltiu $t3,$t9,2',f'bne $t3,$zero,{pk_lbl}_m0','addiu $t9,$t9,-9','sltiu $t9,$t9,2',
      f'beq $t9,$zero,{pk_lbl}_raw','nop',f'{pk_lbl}_m0:',
      f'lui $t3,%hi({pk_sym})','addu $t3,$t3,$v0',f'sw {pk_reg},%lo({pk_sym})($t3)',f'b {pk_lbl}_done','nop',
      f'{pk_lbl}_raw:',b,f'{pk_lbl}_done:'])
  # 1.37 TANK crash (func_1508DC24, read of N64 0x12B): for power-up types
  # 0xB9/0xB8 (resource+0x16BC) the toucher's state (actor+0x31C) gets a timer
  # at +0x12C, and its +0x128 is compared. With 224 the toucher came from an
  # unresolved identity (resolution now also in TANK) and its "state" was 3.
  # A state outside RDRAM is skipped.
  if pc==0x1508E5E0:
   assert actors.word(pc)==0xA579012C
   b='\n'.join(['lui $at,0x8000','sltu $at,$t3,$at','bne $at,$zero,.L1508E5E4','lui $at,0x8080','sltu $at,$t3,$at','beq $at,$zero,.L1508E5E4','nop'])+'\n'+b
  if pc==0x1508E628:
   assert actors.word(pc)==0x90440128
   b='\n'.join(['lui $at,0x8000','sltu $at,$v0,$at','bne $at,$zero,.L1508E668','lui $at,0x8080','sltu $at,$v0,$at','beq $at,$zero,.L1508E668','nop'])+'\n'+b
  # 1.40: func_1501878C frees both display lists at level end with the retail
  # heap free (func_10004074 at 0x15018860/0x1501886C). Since 1.36 they live
  # at 0x80800000/0x80880000, outside the heap: the free linked them into the
  # free list (0x800380BC = 0x8087FFF4 in crash_v44b) and the next match
  # allocated inside the display list (crash reading GBI word 0xDB060008).
  # Pointers in 0x80800000..0x808FFFFF are not freed.
  for fr_pc,fr_off,fr_next in((0x15018860,-0x1638,'.L15018868'),(0x1501886C,-0x1634,'.L15018874')):
   if pc==fr_pc:
    assert actors.word(pc)==0x0C00101D,hex(pc)
    L=f'.Ldlfree{fr_pc:08X}'
    b='\n'.join(['lui $at,0x800C',f'lw $at,{fr_off}($at)','srl $at,$at,20','addiu $at,$at,-0x808',f'bne $at,$zero,{L}','nop',
       f'beq $zero,$zero,{fr_next}','nop',f'{L}:'])+'\n'+b
  # 1.41 (user: "tanks of the same team do not touch"; allies piled up and
  # pushed each other at their base). func_1505D6F0(actor s2, index s3) walks
  # every actor s0 and, when their cylinders overlap, calls func_1505D408 at
  # 0x1505D9C0, which pushes s2 out of s0. In TANK with 5..224 tanks, when both
  # are participants (actor+0x127 < COUNT) of the same team (index & 3), the
  # push is skipped (jump to 0x1505D9C8, after the call). Integer temps only:
  # the float arguments of the call are live here.
  if pc==0x1505D9AC:
   assert actors.word(pc)==0x44066000,hex(actors.word(pc))   # mfc1 a2,f12
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22C($at)','lbu $at,0x42($at)','addiu $at,$at,-1','bne $at,$zero,.Ltankpush1505D9AC','nop',
      'lui $t5,0x8009','lbu $t5,-0x274($t5)','sltiu $at,$t5,5','bne $at,$zero,.Ltankpush1505D9AC','nop',
      'lbu $t6,0x127($s2)','sltu $at,$t6,$t5','beq $at,$zero,.Ltankpush1505D9AC','nop',
      'lbu $t7,0x127($s0)','sltu $at,$t7,$t5','beq $at,$zero,.Ltankpush1505D9AC','nop',
      'xor $t6,$t6,$t7','andi $t6,$t6,3','beq $t6,$zero,.L1505D9C8','nop','.Ltankpush1505D9AC:'])+'\n'+b
  # 1.39 TANK shells (the real cause): func_1506C460, the shell spawner, counts
  # the live type-4 actors (shells) and with 5 or more destroys an old one and
  # reuses it. Retail (4 players) never had 5 in the air; with 222 bots firing
  # every new shell recycled another one at once, so P1's shell vanished
  # before hitting (1.38 probes: 518 dynamic actors in 20 s, always slots
  # 224..228). TANK with more than 16 tanks: up to 20 shells.
  if pc==0x1506C4B4:
   assert actors.word(pc)==0x28610005
   b=rep(b,'.word 0x28610005','\n'.join(['lui $t8,0x8009','lw $t8,-0x22c($t8)','beq $t8,$zero,.Lshell5','nop',
      'lbu $t8,0x42($t8)','xori $t8,$t8,1','bne $t8,$zero,.Lshell5','nop',
      'lui $t8,0x8009','lbu $t8,-0x274($t8)','sltiu $t8,$t8,17','bne $t8,$zero,.Lshell5','nop',
      'slti $at,$v1,20','beq $zero,$zero,.Lshelld','nop','.Lshell5:','slti $at,$v1,5','.Lshelld:']))
  # 1.38 TANK shell probes (no behaviour change). OBJ1 at func_15083AC8 entry:
  # ring of {caller of func_15083568 (its saved ra at 0x64($sp)), a0, a1, a3}.
  # DYN1 at func_1505ED34 exit: ring of {returned actor, caller ra}; word 3 =
  # times the full pool handed out the sentinel record 253.
  if pc==0x15083AC8:
   assert actors.word(pc)==0x27BDFFC8
   b='\n'.join(['lui $at,%hi(conker_native_obj_probe)','addiu $at,$at,%lo(conker_native_obj_probe)',
      'lw $t0,8($at)','andi $t1,$t0,63','sll $t1,$t1,4','addu $t1,$t1,$at','lw $t2,0x64($sp)',
      'sw $t2,16($t1)','sw $a0,20($t1)','sw $a1,24($t1)','sw $a3,28($t1)','addiu $t0,$t0,1','sw $t0,8($at)'])+'\n'+b
  if pc==0x1505EEA0:
   assert actors.word(pc)==0x8FBF0014
   b='\n'.join(['lui $at,%hi(conker_native_dyn_probe)','addiu $at,$at,%lo(conker_native_dyn_probe)',
      'lw $t0,8($at)','andi $t1,$t0,63','sll $t1,$t1,4','addu $t1,$t1,$at','sw $v0,16($t1)','lw $t2,0x14($sp)','sw $t2,20($t1)',
      'addiu $t0,$t0,1','sw $t0,8($at)',
      'lui $t2,%hi(conker_native_actor_pool+205436)','addiu $t2,$t2,%lo(conker_native_actor_pool+205436)',
      'bne $v0,$t2,.Ldyn_ok','nop','lw $t2,12($at)','addiu $t2,$t2,1','sw $t2,12($at)','.Ldyn_ok:'])+'\n'+b
  # WAR 1.5 probe DMG1 at the entries of func_1505D024 and func_1505B9C4.
  for dm_pc,dm_sym,dm_regs in((0x1505D024,'conker_native_war_damage_event',('$a0','$a1','$a2','$a3')),
                              (0x1505B9C4,'conker_native_war_damage_apply',('$a0','$a1','$a2','$a3'))):
   if pc==dm_pc:
    b='\n'.join([f'lui $at,%hi({dm_sym})',f'addiu $at,$at,%lo({dm_sym})',
      'lw $t0,8($at)','andi $t1,$t0,63','sll $t1,$t1,4','addu $t1,$t1,$at',
      f'sw {dm_regs[0]},16($t1)',f'sw {dm_regs[1]},20($t1)',f'sw {dm_regs[2]},24($t1)',f'sw {dm_regs[3]},28($t1)',
      'addiu $t0,$t0,1','sw $t0,8($at)'])+'\n'+b
    # WAR 1.15: damage events per attacker participant (a3 < 224) for war224_stuck.c.
    if dm_pc==0x1505D024:
     b='\n'.join(['sltiu $t1,$a3,224','beq $t1,$zero,.Lwar_hit_skip','nop',
       'lui $t1,%hi(conker_native_war_hits)','addiu $t1,$t1,%lo(conker_native_war_hits)',
       'sll $t0,$a3,2','addu $t1,$t1,$t0','lw $t0,0($t1)','addiu $t0,$t0,1','sw $t0,0($t1)',
       '.Lwar_hit_skip:'])+'\n'+b
  # WAR 1.6 probe ATK1: entry of func_1505C7D8 ($at/$t0/$t1 free) and its
  # call to func_1505C1E4 at 0x1505CF0C ($at is live there: use $t0/$t1/$t2).
  for ak_pc,ak_sym,ak_regs,ak_base in((0x1505C7D8,'conker_native_war_attack',('$a0','$a1','$a2','$a3'),'$at'),
                                      (0x1505CF0C,'conker_native_war_attack_hit',('$s1','$s0','$s6','$s3'),'$t2')):
   if pc==ak_pc:
    b='\n'.join([f'lui {ak_base},%hi({ak_sym})',f'addiu {ak_base},{ak_base},%lo({ak_sym})',
      f'lw $t0,8({ak_base})','andi $t1,$t0,63','sll $t1,$t1,4',f'addu $t1,$t1,{ak_base}',
      f'sw {ak_regs[0]},16($t1)',f'sw {ak_regs[1]},20($t1)',f'sw {ak_regs[2]},24($t1)',f'sw {ak_regs[3]},28($t1)',
      'addiu $t0,$t0,1',f'sw $t0,8({ak_base})'])+'\n'+b
  # WAR 1.7: kill scores live in the game descriptor (0x800E0AF0) at +0x46+2i,
  # 16 slots; deaths at 0x800E0AD0+2i, 16 slots, right before the descriptor.
  # With 224 players the team sums read the match options (0x800E0BE0) and the
  # team table as scores (the huge HUD numbers), a kill by participant >= 16
  # incremented a halfword over the options/team tables (0x151E622C), and the
  # death reads for >= 16 read the descriptor itself. In TOTAL WAR / COLORS each
  # access with index >= 16 is redirected to conker_native_war_scores: the
  # base register B (= table + 2i) becomes bank + off + 2i before the access.
  # (site, B, 2i, temp1, temp2, off); temps are dead at the site.
  for sc_pc,sc_b,sc_x,sc_t1,sc_t2,sc_off in(
      (0x151E573C,'$t9','$t8','$at','$t6',-0x46),(0x151E5908,'$t8','$s4','$at','$a1',-0x46),
      (0x151E596C,'$t7','$v1','$at','$v0',-0x46),(0x151E5AB8,'$t8','$s4','$at','$t9',-0x46),
      (0x151E6200,'$v0','$t5','$at','$t6',-0x46),(0x151EAC48,'$t3','$s7','$at','$t4',-0x46),
      (0x151E592C,'$v0','$s4','$at','$t8',448),(0x151E5990,'$a0','$v1','$at','$t7',448),
      (0x151EAA00,'$t1','$s7','$at','$t2',448)):
   if pc==sc_pc:
    lbl=f'.Lwsc_{sc_pc:08X}';sym=f'conker_native_war_scores{sc_off:+d}'
    b='\n'.join([f'sltiu {sc_t1},{sc_x},32',f'bne {sc_t1},$zero,{lbl}','nop',
      # 1.30: TANK (mode 1) too, like HEIST (mode 0): sltiu t2,mode,2 -> redirected.
      f'lui {sc_t1},0x8009',f'lw {sc_t1},-0x22c({sc_t1})',f'lbu {sc_t1},0x42({sc_t1})',f'sltiu {sc_t2},{sc_t1},2',f'bne {sc_t2},$zero,{lbl}_m0',f'addiu {sc_t1},{sc_t1},-9',f'sltiu {sc_t1},{sc_t1},2',
      f'beq {sc_t1},$zero,{lbl}','nop',f'{lbl}_m0:',
      f'lui {sc_t2},%hi({sym})',f'addiu {sc_t2},{sc_t2},%lo({sym})',f'addu {sc_b},{sc_t2},{sc_x}',lbl+':'])+'\n'+b
  # WAR 1.9: the in-match team HUD (func_151E9D18, the flag counters, e.g.
  # 255 / 62503 seen by the user) sums every participant's kill score by team
  # in a loop whose pointer $a0 advances 2 bytes per participant from the game
  # descriptor (lh $v1,0x46($a0) at 0x151EA004) and stores the totals at
  # 0x800E0AA0/2. For participants >= 16 the read now comes from
  # conker_native_war_scores. 2i = $a0 - descriptor; $at/$t8 are dead here
  # ($t8 is loaded right after, $at is set at 0x151EA01C).
  if pc==0x151EA004:
   b='\n'.join(['lui $at,0x8009','lw $at,-0x22c($at)','subu $t8,$a0,$at','sltiu $at,$t8,32','bne $at,$zero,.Lwhud_raw','nop',
     'lui $at,0x8009','lw $at,-0x22c($at)','lbu $at,0x42($at)','sltiu $v1,$at,2','bne $v1,$zero,.Lwhud_m0','addiu $at,$at,-9','sltiu $at,$at,2','beq $at,$zero,.Lwhud_raw','nop','.Lwhud_m0:',
     'lui $at,%hi(conker_native_war_scores)','addiu $at,$at,%lo(conker_native_war_scores)','addu $at,$at,$t8',
     'lh $v1,0($at)','b .Lwhud_done','nop','.Lwhud_raw:',b,'.Lwhud_done:'])
  # WAR 1.9 probe PJA1: projectile allocations in the two constructors
  # (0x151C0CA8 after func_15132A4C, 0x151C2680 after func_1513D2F0): words
  # 2/3 = ok/failed for the first, 4/5 for the second. $t6/$t7 are dead after
  # the allocation call.
  # WAR 1.11 probe WPN1: projectiles created by each constructor, by the hand
  # weapon (state+0x78, 0..63) of the owner actor; slot 64 = owner not a pool
  # actor. ctor1 0x151C0698 owner = $a0, ctor2 0x151C229C owner = arg12
  # (0x30($sp) at entry). Runs before the frame is allocated; $t0..$t3 are free.
  for wp_pc,wp_base,wp_owner in((0x151C0698,8,None),(0x151C229C,268,'lw $t0,0x30($sp)')):
   if pc==wp_pc:
    o='$a0' if wp_owner is None else '$t0';L=f'.Lwpn_{wp_pc:08X}'
    b='\n'.join(([wp_owner] if wp_owner else [])+[
      'lui $t1,%hi(conker_native_actor_pool)','addiu $t1,$t1,%lo(conker_native_actor_pool)',f'subu $t2,{o},$t1',
      'lui $t3,0x3','ori $t3,$t3,0x25A8','sltu $t3,$t2,$t3',f'beq $t3,$zero,{L}_none','nop',
      f'lw $t2,0x31C({o})','lui $t3,0x8080','sltu $t3,$t2,$t3',f'beq $t3,$zero,{L}_none','nop',
      'lui $t3,0x8000','sltu $t3,$t2,$t3',f'bne $t3,$zero,{L}_none','nop',
      'lbu $t2,0x78($t2)','andi $t2,$t2,63','sll $t2,$t2,2',f'b {L}_add','nop',
      f'{L}_none:','addiu $t2,$zero,256',f'{L}_add:',
      'lui $t3,%hi(conker_native_war_weapon_shots)','addiu $t3,$t3,%lo(conker_native_war_weapon_shots)',
      f'addiu $t3,$t3,{wp_base}','addu $t3,$t3,$t2','lw $t1,0($t3)','addiu $t1,$t1,1','sw $t1,0($t3)'])+'\n'+b
  for pj_pc,pj_off in((0x151C0CA8,8),(0x151C2680,16)):
   if pc==pj_pc:
    b='\n'.join(['lui $t6,%hi(conker_native_war_projectiles)','addiu $t6,$t6,%lo(conker_native_war_projectiles)',
      f'bne $v0,$zero,.Lpja_ok_{pj_pc:08X}','nop',f'lw $t7,{pj_off+4}($t6)','addiu $t7,$t7,1',f'sw $t7,{pj_off+4}($t6)',f'b .Lpja_done_{pj_pc:08X}','nop',
      f'.Lpja_ok_{pj_pc:08X}:',f'lw $t7,{pj_off}($t6)','addiu $t7,$t7,1',f'sw $t7,{pj_off}($t6)',f'.Lpja_done_{pj_pc:08X}:'])+'\n'+b
  if pc==0x151E2954:
   b='\n'.join(['lui $t0,%hi(conker_native_war_scores)','addiu $t0,$t0,%lo(conker_native_war_scores)','addiu $t1,$t0,896',
     '.Lwsc_clear:','sw $zero,0($t0)','addiu $t0,$t0,4','bne $t0,$t1,.Lwsc_clear','nop'])+'\n'+b
  # WAR 1.6 probe ATK2: how far each candidate gets in func_1505C7D8's loop.
  # Words 0..5 count all attackers, words 8..13 only P1 (attacker = record 0):
  # 0 candidate, 1 live record and not self, 2 hp > 0, 3 not +0x125,
  # 4 inside the attack shape, 5 hit (calls func_1505C1E4). Two free
  # temporaries are chosen per site (checked against the following code).
  for st_pc,st_k,ra,rb in((0x1505CA34,0,'$t8','$t9'),(0x1505CA48,1,'$t8','$t9'),(0x1505CA54,2,'$t8','$t9'),
                          (0x1505CA68,3,'$t1','$t2'),(0x1505CD7C,4,'$t2','$t3'),(0x1505CF04,5,'$t8','$t9')):
   if pc==st_pc:
    lbl=f'.Latk2_{st_k}'
    b='\n'.join([f'lui {ra},%hi(conker_native_war_attack_stages)',f'addiu {ra},{ra},%lo(conker_native_war_attack_stages)',
      f'lw {rb},{8+st_k*4}({ra})',f'addiu {rb},{rb},1',f'sw {rb},{8+st_k*4}({ra})',
      f'lui {rb},%hi(conker_native_actor_pool)',f'addiu {rb},{rb},%lo(conker_native_actor_pool)',
      f'bne {rb},$s1,{lbl}','nop',f'lw {rb},{40+st_k*4}({ra})',f'addiu {rb},{rb},1',f'sw {rb},{40+st_k*4}({ra})',lbl+':'])+'\n'+b
  if pc==0x1508BA30:b=rep(b,'sll $t7,$t1,6',times224('t7','t1'))
  if pc==0x1508BEE0:b=rep(b,'addiu $s5,$s5,64',f'addiu $s5,$s5,{P}')
  if pc==0x15017AF8:b=rep(b,'addiu $a1,$zero,1536',f'addiu $a1,$zero,{P*24}')
  if pc==0x151E2F1C:b=rep(b,'addiu $a1,$zero,77',f'addiu $a1,$zero,{A}')
  return '.L'+m[1]+':\n'+b
 text=re.sub(r'(?ms)^\.L([0-9A-F]{8}):\n(.*?)(?=^\.L[0-9A-F]{8}:|^\.size|\Z)',block,text)
 assert seen==patches.keys(),(seen^patches.keys())
 assert rows_seen==rows.keys(),(rows_seen^rows.keys())
 assert aux_seen==aux_tags.keys(),(aux_seen^aux_tags.keys())
 assert count_seen==WORD_PATCHES.keys(),set(WORD_PATCHES)-count_seen
 # Newly enlarged C helpers may useGP. All manual helper calls restore it;
 # address arguments are captured before this temporary16-byte frame.
 text=re.sub(r'(?m)^jal (native_\w+)\nnop$',r'addiu $sp,$sp,-16\nsw $gp,0($sp)\njal \1\nnop\nlw $gp,0($sp)\naddiu $sp,$sp,16',text)
 (R/'raptor128-integration-audit.json').write_text(json.dumps(dict(participants=P,actor_capacity=A,actor_records=REC,participant_mask_words=PW,actor_mask_words=AW,relation_words_per_channel=REL,descriptor_bytes=DESC,matrix_capacity=MATRICES,row_stride=P,frames=dict(actor_update=update,order_array=order,selector=select+4,matching_scan=scan,raycast_grow=A-77,ranking_grow=P-64),signed_count_sites=list(map(hex,sorted(count_seen))),patch_sites={hex(p):f'{w:08X}'for p,w in patches.items()},row_sites=sorted(map(hex,rows)),configuration=APPLIED),indent=2),encoding='utf8')
 return text.split('\n')
