"""Compiled224 component fixtures. Not a gameplay emulator/certification."""
from pathlib import Path
import ast,re,struct,json,hashlib
from mips_test_cpu import CPU
R=Path(__file__).resolve().parent;B=R/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(B/'mod_binary.bin').read_bytes();S={n:int(v,16)for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
ns=dict(CPU=CPU,struct=struct)
for filename,name in(('check_native_render_mask.py','RenderCPU'),('check_native_roster64.py','Model')):
 tree=ast.parse((R/filename).read_text());node=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name==name)
 if name=='Model':ns['ns']=ns.copy();ns['signed']=lambda v:v-0x100000000 if v&0x80000000 else v
 exec(compile(ast.Module(body=[node],type_ignores=[]),filename,'exec'),ns)
Model=ns['Model'];STOP=0xFFFFFFFF;SP=0x80700000;res=0x80420000;pool=S['conker_native_actor_pool'];groups={}
def setup(code=raw,n=224):
 c=Model(code);c.hi=0x11223344;c.lo=0x55667788;c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81800000),(0x80C80000,0x80D80000),(0x80E00000,0x80EFC100)]
 c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1);c.put(0x800E0BB0,2,1)
 c.put(0x8008FD8C,n,1);c.put(0x800D23B0,res,4);c.put(res,0x2000,4);c.put(res+16,n,4)
 return c
def call(c,name,args=(),steps=1000000):
 c.r=[0]*32;c.r[29]=SP;c.r[31]=STOP
 for i,v in enumerate(args):c.r[4+i]=v
 c.run(S[name]if isinstance(name,str)else name,STOP,max_steps=steps);assert c.r[29]==SP,name
 return c.r[2]
def word(pc):return struct.unpack_from('>I',raw,S[f'.L{pc:08X}']-0x81000000)[0]
def guard(c,addr,value):c.put(addr,value,4)

# Execute every unsigned counter instruction against byte128. They can be in
# branch delay slots; execute the instruction itself, with its actual base.
signed=json.loads((R/'raptor128-signed-count-audit.json').read_text());countercases=0
for row in signed['accesses']:
 if row['opcode']!=32:continue
 pc=int(row['pc'],16);w=word(pc);assert w>>26==36,(row,hex(w))
 c=setup();rs=w>>21&31;rt=w>>16&31;imm=w&65535;imm-=65536 if imm&32768 else 0
 c.r[rs]=(int(row['address'],16)-imm)&0xFFFFFFFF;c.put(int(row['address'],16),224,1);c.simple(w);assert c.r[rt]==224;countercases+=1
groups['unsigned_counters']=countercases
# Round robin index127 increments to128, compares againstCOUNT128, wraps0.
c=setup();c.put(res+0x1702,223,1);c.r[5]=res;c.r[6]=224
c.run(S['.L1508C9F8'],S['.L1508CA18'],max_steps=20);assert c.r[4]==0
groups['participant_index_wrap']=True
c=setup();c.r[2]=0x80440000;c.put(0x80440002,224,1);c.simple(word(0x151E18CC));assert c.r[19]==224
groups['unsigned_descriptor_maximum']=True

# Test the real controller branch and the subsequent team-menu cap.
button_samples=[]
for mode, current, buttons, after, bounded in (
 # 1.49: up (bit 1) adds, down (bit 2) takes off; 5 units both ways in modes 0/2/9/10.
 (2,0,1,5,5),(2,5,1,10,10),(2,106,1,111,111),(2,108,1,113,111),(2,111,1,116,111),
 (2,5,2,0,0),(2,10,2,5,5),(2,0,2,0,0),(2,5,0,5,5),(2,5,3,5,5),(1,5,1,6,6),(0,5,1,10,10),(9,10,2,5,5),(8,5,1,6,6),(8,5,2,4,4)):
 c=setup(n=0);config=0x80410000;counter=0x8008FDA0;team_slot=0x80420074
 c.put(config+0x42,mode,1);c.put(config+0x22,buttons,2);c.put(SP+0x64,config,4)
 c.put(counter,current,1);c.put(0x800E0BB1,1,1)
 c.r[3]=buttons;c.r[5]=config;c.r[6]=team_slot;c.r[7]=current;c.r[10]=counter
 c.r[12]=1;c.r[13]=SP+0xA0;c.r[29]=SP
 c.run(S['.L151E1A50'],S['.L151E1A90'],max_steps=300)
 assert c.get(counter,1)==after,(mode,current,buttons,c.get(counter,1),after)
 c.r[4]=0x800E0BB1;c.r[7]=after;c.r[17]=0;c.r[19]=224;c.r[20]=2
 c.run(S['.L151E1B54'],S['.L151E1BF4'],max_steps=400)
 assert c.get(counter,1)==bounded,(current,c.get(counter,1),bounded)
 button_samples.append(dict(mode=mode, buttons=buttons, counters=[current,after,bounded],
                            total_before=(current+1)*2,total_after=(bounded+1)*2))
groups['raptor_add_ten_bot_slots']=button_samples

# Full compiled retail menu paths, including roster/team/kind stores at127.
menu=[]
for bots in(0,5,7,15,31,47,63,64,100,111):
 for team in(0,1):
  c=setup(n=0);sp=SP
  for i in range(224):c.put(S['conker_native_roster']+i,255,1)
  c.put(S['conker_native_roster'],0,1);c.put(S['conker_native_teams'],team,1)
  c.put(sp+0x5A,1,2);c.put(sp+0x64,0x80410000,4);c.put(sp+0xA0+team,1,1);c.put(sp+0xA0+1-team,0,1)
  c.put(0x8008FDA0,bots,1);c.put(0x8008FDC4,0,1);c.put(0x800E0BB1,1,1)
  c.r[4]=0x800E0BB1;c.r[10]=0x8008FDA0;c.r[11]=S['conker_native_teams'];c.r[13]=sp+0xA0
  c.r[7]=bots;c.r[8]=1;c.r[17]=0;c.r[19]=224;c.r[20]=2;c.r[29]=sp;c.r[31]=0
  c.run(S['.L151E1B54'],S['.L151E1E48'],max_steps=40000)
  n=(bots+1)*2;d=(n+4)//5;want=(n-d,d)
  assert(c.get(sp+0xA0,1),c.get(sp+0xA1,1))==want,(bots,team,want,[c.get(sp+i,1)for i in(0x78,0x79,0xA0,0xA1)],[c.get(S['conker_native_roster64']+i,4)for i in range(0,28,4)])
  roster=[c.get(S['conker_native_roster']+i,1)for i in range(224)]
  assert roster[:n].count(0)==1 and roster[:n].count(254)==n-1 and roster[n:]==[255]*(224-n)
  teams=[c.get(S['conker_native_teams']+i,1)for i in range(n)];assert tuple(teams.count(i)for i in(0,1))==want
  c.r[11]=S['conker_native_roster'];c.r[6]=0x80084060;c.r[13]=3
  c.run(S['.L151E2BD0'],S['.L151E2C88'],max_steps=40000);assert c.get(0x8008FD88,1)==n
  c.r[2]=0;c.r[10]=res;c.r[11]=S['conker_native_roster'];c.r[8]=8;c.r[9]=4;c.put(res+8,7,1)
  c.run(S['.L151E2D20'],S['.L151E2E6C'],max_steps=50000)
  assert[c.get(S['conker_native_kind']+i,1)for i in range(224)]==[11 if c.get(S['conker_native_teams']+i,1)==0 else 7 for i in range(224)]
  bt=S['conker_native_byte_tables'];assert[c.get(bt+i,4)for i in(16,244,472,700,960)]==[0x524F3634,0x54453634,0x4B493634,0x52453634,0x454E4436]
  menu.append(dict(total=n,teams=want,human_team=team))
groups['compiled_menu_and_roster']=menu

# Same authored points and height with more distinct positions on spawn.
positions=json.loads((R/'raptor128-spawn-spacing-fixture.json').read_text())['centers']
class SpawnVerificationModel(Model):
 def simple(self, instruction):
  if instruction >> 26 == 0 and instruction & 63 == 0x18:
   left, right = (ns['signed'](self.r[(instruction >> shift) & 31]) for shift in (21,16))
   product = (left * right) & 0xFFFFFFFFFFFFFFFF
   self.hi, self.lo = product >> 32, product & 0xFFFFFFFF
  else:
   super().simple(instruction)
c=SpawnVerificationModel(raw); c.allowed=setup().allowed
c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1);c.put(0x8008FD8C,224,1)
table=0x80430000;point_out=0x80540000
c.put(0x800D2128,16,4);c.put(0x800D212C,table,4)
for i,(x,y,z) in enumerate(positions):
 for j,coord in enumerate((x,y,z)):c.put(table+24*i+2*j,coord&65535,2)
def coords():
 return tuple(struct.unpack('>h',c.get(point_out+i,2).to_bytes(2,'big'))[0] for i in (0,2,4))
def shortword(place, xyz):
 for j,coord in enumerate(xyz):c.put(place+2*j,coord&65535,2)
call(c,'native_reset_spawn_spacing')
occupied={i:set() for i in range(16)}
placed={i:0 for i in range(16)};overflow=0
for i in range(224):
 team=int(i>=179);point=(i-179)%8 if team else 8+i%8
 actor=pool+i*812;state=0x80580000+512*i;original=tuple(positions[point])
 c.put(actor,31 if team else 1,4);c.put(actor+0x127,i,1);c.put(actor+0x128,team,1)
 c.put(actor+0x31C,state,4);c.put(state+0x11B,point,1);c.put(S['conker_native_roster']+i,254 if i else 0,1)
 shortword(point_out,original);call(c,'native_space_raptor_spawn',(actor,point_out))
 x,y,z=coords()
 assert y==original[1] and (x<0)==bool(team)
 if placed[point]<19:
  assert (x-original[0])**2+(z-original[2])**2<=56**2,(i,point,original,coords())
  assert all((x-xx)**2+(z-zz)**2>=25**2 for xx,zz in occupied[point]),(point,coords())
  occupied[point].add((x,z));placed[point]+=1
 else:
  assert coords()==original,(i,point,coords());overflow+=1
 if not i:assert coords()==original
 shortword(point_out,original);call(c,'native_space_raptor_spawn',(actor,point_out))
 assert coords()==original
spacing=S['conker_native_spawn_spacing']
assert overflow==27 and c.get(spacing+8,4)==196 and c.get(spacing+12,4)==overflow,(overflow,c.get(spacing+8,4),c.get(spacing+12,4))
call(c,'native_reset_spawn_spacing')
assert c.get(spacing+8,4)==0 and c.get(spacing+16,4)==2
assert all(c.get(spacing+i*4,4)==0 for i in range(5,29))
actor=pool+179*812;state=c.get(actor+0x31C,4);c.put(state+0x11B,8,1)
original=tuple(positions[8]);shortword(point_out,original);call(c,'native_space_raptor_spawn',(actor,point_out))
assert coords()==original and c.get(spacing+12,4)==1
groups['raptor_first_spawn_spacing']=dict(unique_per_point={k:len(v) for k,v in occupied.items()},
                                       positions_checked=224, spaced=196, overflow_keeps_retail=27, human_fixed=True,
                                       wrong_team_and_respawn_keep_retail=True)

# When a hit has already been accepted, the real damage write can lower HP
# for either team across every slot. The collision/selection is a separate path.
c=setup()
for i in range(224):
 actor=pool+i*812
 for damage,expected in ((1,5),(6,0),(7,0)):
  c.r[16]=actor;c.r[3]=6;c.r[2]=damage;c.put(actor+0x1CA,6,1)
  c.run(S['.L1505BB44'],S['.L1505BB60'],max_steps=20)
  assert c.get(actor+0x1CA,1)==expected,(i,damage)
groups['retail_apply_accepted_damage']=672

# Replay wall hopping and stationary combat, including the last roster slot.
seed=setup();c=SpawnVerificationModel(raw)
c.mem=seed.mem;c.allowed=seed.allowed;c.hi=seed.hi;c.lo=seed.lo
vec=S['conker_native_vectors'];wb=S['conker_native_word_banks']
links=S['conker_native_script_links'];rel=S['conker_native_relations'];st=0x80580000
c.put(res+0xEA4,10,4);c.put(0x800BE9E4,10,4)
for base,off in ((vec,12),(wb,12),(links,16),(rel,12)):c.put(base+off,res,4)
c.put(links+20,224,4);c.put(rel+16,224,4);c.put(rel+20,1,4)
c.put(S['conker_native_spawn_spacing']+16,1,4)
c.put(res+0x14F4+4,121,4);c.put(res+0x14F4+8,118,4)
c.put(res+0x1174+4,65,4);c.put(res+0x1174+8,65,4)
fixtures={
 0:(1,0,5,52,223,2000), 31:(1,0,4,121,223,100),
 32:(1,0,4,121,223,100), 33:(1,0,4,121,223,100),
 81:(1,0,5,52,223,4900), 82:(1,0,5,52,223,50),
 222:(31,1,6,52,0,9000), 223:(31,1,5,52,0,0),
}
def fp(x):return int.from_bytes(struct.pack('>f',x),'big')
def bank(i,j):return wb+40+(j*224+i)*4
for i,(kind,team,action,goal,target,x) in fixtures.items():
 a=pool+i*812
 for off,value,size in ((0,kind,4),(0x127,i,1),(0x128,team,1),(0x1CA,6,1),
                        (0x31C,st+i*512,4),(0x3B,i+1,1),(0x14,fp(x),4)):
  c.put(a+off,value,size)
 c.put(S['conker_native_roster']+i,254 if i else 0,1)
 c.put(bank(i,6),action,4);c.put(bank(i,3),goal,4)
 c.put(bank(i,26),0 if i==33 else 0xFFFFFFFF,4);c.put(vec+48+896+4*i,target,4)
call(c,'native_relation_write',(82,223,3,1))
for tick in range(14):
 for i in (31,32,223):c.put(pool+i*812+0x18,fp((tick%4)*45),4)
 c.put(bank(31,6),4 if tick%2==0 else 2,4)
 c.put(pool+32*812+0x14,fp(100+32*tick),4)
 c.put(pool+81*812+0x14,fp(4900+32*tick),4)
 call(c,'native_weapon_route_tick')
changed={31,222,223}
for i,(_,_,action,goal,target,x) in fixtures.items():
 assert c.get(bank(i,3),4)==(0xFFFFFFFF if i in changed else goal),(i,c.get(bank(i,3),4))
 assert c.get(vec+48+896+4*i,4)==target
 assert c.get(pool+i*812+0x1CA,1)==6
 assert c.get(pool+i*812+0x14,4)==fp(x+32*13 if i in (32,81) else x)
assert c.get(S['conker_native_combat_route']+16,4)==2
assert c.get(S['conker_native_weapon_route']+16,4)==1
c.put(res+4,31,4)
assert call(c,'vector_vm_read',(res+0x14F4,1))==118
groups['raptor_stalled_routes']=dict(recovered_weapon=31,replanned_combat=[222,223],
                                   moving_armed_human_and_close_melee_preserved=True)

# v13g: the retail candidate list refresh (func_1508A1BC) rebuilds one row per
# call and is called once per frame, so with224 rows each list was ~7.5 s old.
# The wrapper calls it ceil(COUNT/16) times: every row refreshes each16 frames.
crf=S['conker_native_candidate_refresh']
for count,reps in ((16,1),(17,2),(100,7),(224,14)):
 c=setup(n=count)
 c.put(res+0x14,0,4);c.put(res+0x1704,0,1);c.put(crf+8,0,4);c.put(crf+12,0,4)
 call(c,'func_1508A1BC',())
 assert c.get(crf+8,4)==1 and c.get(crf+16,4)==reps and c.get(crf+12,4)==reps-1,(count,c.get(crf+16,4))
 assert c.get(res+0x1704,1)==reps%count,(count,c.get(res+0x1704,1))
vs=(B.parent/'src'/'vectors.s').read_text(encoding='utf-8')
assert '.Lcrf_done:' in vs and '\nfunc_1508A1BC:' in vs and c.get(crf+4,4)==3 and c.get(crf+20,4)==0
groups['candidate_refresh_rows']=dict(rows_per_frame={16:1,17:2,100:7,224:14},refresh_frames=16)

# v13h: a target already chased by more than3 bots in combat drops in the
# freshly refreshed row (+300 weight per extra chaser) and the row is re-sorted.
cand=S['conker_native_candidates'];cids=cand+40;cws=cids+224*224*4;crw=S['conker_native_target_crowd']
def crowd(chasers):
 c=setup();c.put(cand+12,res,4);c.put(cand+20,1,4);c.put(res+0x1704,10,1)
 for k in range(224):c.put(vec+48+896+4*k,0xFFFFFFFF,4)
 for col,(i,w) in enumerate(((200,100),(201,500),(0xFFFFFFFF,0))):c.put(cids+(10*224+col)*4,i,4);c.put(cws+(10*224+col)*4,w,4)
 for k in range(20,20+chasers):c.put(vec+48+896+4*k,200,4);c.put(bank(k,6),5,4)
 call(c,'native_candidate_crowd',())
 return [(c.get(cids+(10*224+col)*4,4),c.get(cws+(10*224+col)*4,4)) for col in range(2)],c
row,c=crowd(6);assert row==[(201,500),(200,1000)],row;assert c.get(crw+12,4)==1 and c.get(crw+28,4)==6
row,c=crowd(3);assert row==[(200,100),(201,500)],row;assert c.get(crw+12,4)==0
groups['target_crowd']=dict(chasers6_weight=1000,reordered=True,chasers3_unchanged=True,free=3,step=300)

# v13h: half of the raptors hunt. Odd raptor slots see cavemen inside the raptor
# base (mean of spawn points0..7) as +2000 farther unless within300 of them.
def hunt(row,cave30_x):
 c=setup();c.put(cand+12,res,4);c.put(cand+20,1,4);c.put(res+0x1704,row,1)
 for k in range(224):c.put(vec+48+896+4*k,0xFFFFFFFF,4)
 c.put(0x800D2128,16,4);c.put(0x800D212C,0x80480000,4)
 for k in range(8):c.put(0x80480000+k*24,(-4000)&65535,2);c.put(0x80480000+k*24+4,0,2)
 for i,x in ((row,-4500),(30,cave30_x),(31,-1000)):
  c.put(pool+i*812+0x14,fp(x),4);c.put(pool+i*812+0x1C,fp(0),4);c.put(pool+i*812+0x128,1 if i==row else 0,1)
 c.put(S['conker_native_roster']+row,254,1)
 for col,(i,w) in enumerate(((30,1400),(31,3000),(0xFFFFFFFF,0))):c.put(cids+(row*224+col)*4,i,4);c.put(cws+(row*224+col)*4,w,4)
 call(c,'native_candidate_crowd',())
 return [(c.get(cids+(row*224+col)*4,4),c.get(cws+(row*224+col)*4,4)) for col in range(2)],c
row,c=hunt(201,-3800);assert row==[(31,3000),(30,3400)],row;assert c.get(crw+32,4)==1 and c.get(crw+36,4)==1 and c.get(crw+40,4)==(-4000)&0xFFFFFFFF
row,c=hunt(200,-3800);assert row==[(30,1400),(31,3000)],row;assert c.get(crw+32,4)==0
row,c=hunt(201,-4300);assert row==[(30,1400),(31,3000)],row;assert c.get(crw+36,4)==0
groups['raptor_half_hunt']=dict(odd_hunter_leaves_base=True,even_defender_unchanged=True,adjacent_caveman_kept=True,base_radius=2500,near=300,step=2000)

# v13h2: target inertia. The current target counts 1/4 + 64 closer: 201 (500)
# beats 200 (450) while it is the bot's target; a clearly nearer one (300) wins.
def keep(other_w):
 c=setup();c.put(cand+12,res,4);c.put(cand+20,1,4);c.put(res+0x1704,10,1)
 for k in range(224):c.put(vec+48+896+4*k,0xFFFFFFFF,4)
 c.put(vec+48+896+4*10,201,4)
 for col,(i,w) in enumerate(((200,other_w),(201,500),(0xFFFFFFFF,0))):c.put(cids+(10*224+col)*4,i,4);c.put(cws+(10*224+col)*4,w,4)
 call(c,'native_candidate_crowd',())
 return [(c.get(cids+(10*224+col)*4,4),c.get(cws+(10*224+col)*4,4)) for col in range(2)]
assert keep(450)==[(201,311),(200,450)],keep(450)
assert keep(300)==[(200,300),(201,311)],keep(300)
groups['target_inertia']=dict(current_kept_against_450=True,clearly_nearer_300_wins=True,shift=2,bonus=64)

# WAR 1.13: in TOTAL WAR / COLORS a visible enemy within 700 heads the list with
# weight distance/4; not seen, too far, a teammate or RAPTOR keep the retail order.
wnr=S['conker_native_war_near']
def war_near(mode,visible,x201,team201=1):
 c=setup();c.put(0x80410042,mode,1);c.put(cand+12,res,4);c.put(cand+20,1,4);c.put(res+0x1704,10,1)
 c.put(rel+12,res,4);c.put(rel+20,1,4)
 for k in range(224):c.put(vec+48+896+4*k,0xFFFFFFFF,4)
 for i,x,team in((10,0,0),(200,3000,1),(201,x201,team201)):
  c.put(pool+i*812+0x14,fp(x),4);c.put(pool+i*812+0x1C,fp(0),4);c.put(pool+i*812+0x128,team,1);c.put(pool+i*812+0x1CA,6,1)
 if visible:c.put(rel+48+(10*16+(201>>5))*4,1<<(201&31),4)
 for col,(i,w) in enumerate(((200,100),(201,900),(0xFFFFFFFF,0))):c.put(cids+(10*224+col)*4,i,4);c.put(cws+(10*224+col)*4,w,4)
 call(c,'native_candidate_crowd',())
 return [(c.get(cids+(10*224+col)*4,4),c.get(cws+(10*224+col)*4,4)) for col in range(2)],c
row,c=war_near(9,True,300);assert row==[(201,75),(200,100)],row;assert c.get(wnr+12,4)==1 and c.get(wnr+20,4)==201 and c.get(wnr+24,4)==300
row,c=war_near(10,True,-600);assert row==[(200,100),(201,150)],row
assert war_near(9,False,300)[0]==[(200,100),(201,900)]
assert war_near(9,True,900)[0]==[(200,100),(201,900)]
assert war_near(9,True,300,team201=0)[0]==[(200,100),(201,900)]
assert war_near(2,True,300)[0]==[(200,100),(201,900)]
groups['war_near_visible']=dict(near_visible_first=True,weight='distance/4',near=700,unseen_far_teammate_raptor_unchanged=True)

# WAR 1.15/1.17: stuck bots. Bot 40 (uzis) stands still without a hit on its visible
# target 41 -> 41 is blocked for it and relation writes are refused; bot 50 keeps
# hitting; bot 60 is pinned walking -> goal dropped; bot 70 walks; bot 80 (melee)
# needs the longer window; bot 90 (unarmed) stands still while its target loses
# health -> kept; bots 100 and 5 (retail) fight a dead target -> switched at once.
wsk=S['conker_native_war_stuck'];whits=S['conker_native_war_hits'];roster=S['conker_native_roster']
BT=32+224*32;BA=BT+896;DEADW=BA+896
def stuck_case(mode,steps=130):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(wb+12,res,4);c.put(rel+12,res,4);c.put(rel+20,1,4);c.put(0x800BE9E4,2,4)
 for k in range(224):c.put(vec+48+896+4*k,0xFFFFFFFF,4)
 def bot(i,action,x,team,weapon,target=None,goal=None,hp=6):
  a=pool+i*812;st=0x80660000+i*0x200
  c.put(a+0x14,fp(x),4);c.put(a+0x1C,fp(0),4);c.put(a+0x128,team,1);c.put(a+0x1CA,hp,1);c.put(a+0x31C,st,4);c.put(st+0x78,weapon,1)
  c.put(roster+i,254,1);c.put(bank(i,6),action,4)
  if target is not None:c.put(vec+48+896+4*i,target,4)
  if goal is not None:c.put(bank(i,3),goal,4)
 bot(40,8,0,0,9,41);bot(41,0,300,1,0)
 bot(50,8,1000,0,9,51);bot(51,0,1300,1,0)
 bot(60,7,2000,0,0,None,58);bot(70,7,3000,0,0,None,58)
 bot(80,8,4000,0,0x22,81);bot(81,0,4300,1,0)
 bot(90,8,5000,0,0,91);bot(91,0,5300,1,0,hp=200)
 bot(100,8,6000,0,9,101);bot(101,0,6200,1,0,hp=0)
 bot(5,8,7000,0,9,6);bot(6,0,7200,1,0,hp=0)
 c.put(rel+48+(40*16+(41>>5))*4,1<<(41&31),4)
 for step in range(steps):
  c.put(whits+50*4,step,4);c.put(pool+70*812+0x14,fp(3000+40*step),4);c.put(pool+91*812+0x1CA,max(1,200-step),1)
  call(c,'native_war_stuck_tick',(),steps=800000)
 return c
c=stuck_case(9)
blocked=(c.get(wsk+BT+40*4,4),c.get(wsk+BA+40*4,4)>0,c.get(rel+48+(40*16+1)*4,4)&(1<<9))
assert blocked==(41,True,0),blocked
call(c,'native_relation_write',(40,41,1,1));assert c.get(rel+48+(40*16+1)*4,4)&(1<<9)==0 and c.get(wsk+28,4)>=1
call(c,'native_relation_write',(40,42,1,1));assert c.get(rel+48+(40*16+1)*4,4)&(1<<10)
assert c.get(wsk+BA+50*4,4)==0 and c.get(wsk+BA+80*4,4)==0 and c.get(wsk+BA+90*4,4)==0
assert c.get(bank(60,3),4)==0xFFFFFFFF and c.get(bank(70,3),4)==58,(hex(c.get(bank(60,3),4)),c.get(bank(70,3),4))
assert c.get(wsk+12,4)==1 and c.get(wsk+16,4)==1,(c.get(wsk+12,4),c.get(wsk+16,4))
assert (c.get(wsk+BT+100*4,4),c.get(wsk+BT+5*4,4),c.get(wsk+DEADW,4))==(101,6,2),(c.get(wsk+BT+100*4,4),c.get(wsk+BT+5*4,4),c.get(wsk+DEADW,4))
c=stuck_case(9,steps=250)
assert c.get(wsk+BT+80*4,4)==81 and c.get(wsk+BA+90*4,4)==0,(c.get(wsk+BT+80*4,4),c.get(wsk+BA+90*4,4))
# 1.20 TANK crash: func_151E2834 fills the kind table with 8 when option 8 == 8.
# The moved start used to run up to the retail end 0x80087280 (never reached).
kind=S['conker_native_kind']
c=setup(n=224);opts=0x80420100;c.put(opts+8,8,1);c.r[10]=opts
for k in range(228):c.put(kind+k,0x5A,1)
c.run(S['.L151E2B6C'],S['.L151E2BA0'],max_steps=2000)
assert [c.get(kind+k,1) for k in range(224)]==[8]*224 and c.get(kind+224,1)==0x5A,'tank kind fill'
c=setup(n=224);c.put(opts+8,3,1);c.r[10]=opts
for k in range(228):c.put(kind+k,0x5A,1)
c.run(S['.L151E2B6C'],S['.L151E2BD0'],max_steps=200)
assert c.get(kind,1)==0x5A,'option 8 != 8 leaves the table'
groups['tank_kind_fill']=dict(filled=224,stops_at_table_end=True,other_modes_untouched=True)
# 1.22: HEIST effect budget in the re-emitted func_151674F8 instance loop.
fxl=S['conker_native_heist_fx_left'];fxp=S['conker_native_heist_fx']
def fx_case(drawer,left,stop):
 c=setup(n=224);rec,obj,slot=0x80420200,0x80420300,0x80420500
 c.put(rec+8,drawer,4);c.put(obj+8,0x80420400,4);c.put(slot,0,4);c.put(fxl,left,4);c.put(fxp+12,0,4)
 c.r[20]=rec;c.r[16]=obj;c.r[17]=slot;c.r[19]=0x80431230;c.r[22]=0;c.r[29]=SP
 c.run(S['.L151677D8'],stop,max_steps=200)
 return c
c=fx_case(0x1513CBF0,0,S['.L15167800'])
assert (c.r[2],c.get(0x80420500,4),c.get(fxp+12,4),c.get(fxl,4))==(0x80431230,0x80420400,1,0),(hex(c.r[2]),hex(c.get(0x80420500,4)))
c=fx_case(0x1513DB00,3,0x1513DB00);assert c.get(fxl,4)==2 and c.r[4]==0x80431230 and c.r[5]==0x80420300 and c.get(0x80420500,4)==0x80420400
c=fx_case(S['native_heist_mode'],0,S['.L15167800']);assert c.get(fxl,4)==0 and c.get(fxp+12,4)==0 and c.get(0x80420500,4)==0x80420400
ticks=[]
for mode,n in ((0,224),(2,224),(9,224),(10,224),(1,224),(9,16)):
 c=setup(n=n);c.put(0x80410042,mode,1);c.put(fxl,7,4);call(c,'native_heist_fx_tick',(),steps=4000);ticks.append(c.get(fxl,4))
assert ticks==[200,200,200,200,0x7FFFFFFF,0x7FFFFFFF],ticks   # 1.37: TANK unbudgeted again (shells were skipped)
# 1.30: display-list guard before each draw (limit >= 40000): fewer than 6000 commands left -> not drawn.
dlg=[]
for used,limit in ((60000,63600),(1000,63600),(60000,22000)):
 c=setup(n=224);rec,obj,slot=0x80420200,0x80420300,0x80420500;gfx=0x80431230
 c.put(rec+8,S['native_heist_mode'],4);c.put(obj+8,0x80420400,4);c.put(slot,0,4);c.put(fxp+12,0,4)
 c.put(0x800BEBA4,limit,4);c.put(0x800BE9C0,1,1);c.put(0x800BE9CC,gfx-used*8,4);c.put(0x800BE9C8,0x80100000,4)
 c.r[20]=rec;c.r[16]=obj;c.r[17]=slot;c.r[19]=gfx;c.r[22]=0;c.r[29]=SP
 stop=S['.L15167800'] if (used,limit)==(60000,63600) else S['native_heist_mode']
 c.run(S['.L151677D8'],stop,max_steps=200);dlg.append((c.get(fxp+12,4),c.get(slot,4)==0x80420400))
assert dlg==[(1,True),(0,True),(0,True)],dlg   # skipped one counted; the other two reach the drawer
groups['dl_guard']=dict(skipped_near_limit=True,drawn_with_room=True,small_buffers_untouched=True)
groups['heist_fx_budget']=dict(effect_skipped_when_empty=True,effect_drawn_and_counted=True,other_drawers_untouched=True,budget_modes_heist_raptor_war=True)# 1.21: HEIST bag counter in func_151E966C.
hud=S['conker_native_heist_hud']
def bag_case(mode,goal,have=3):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(0x80087268,goal,1);c.put(hud,0,4)
 c.r[29]=SP;c.put(SP+0xe4,100,4);c.put(SP+0x104,0x300,4);c.r[21]=0x80087268;c.r[20]=have
 c.run(S['.L151E9998'],S['.L151E99A4'],max_steps=60)
 return c
c=bag_case(0,50)
assert (c.r[5],c.r[20],c.get(hud,4),c.r[10])==(1,1,4,80),(c.r[5],c.r[20],c.get(hud,4),c.r[10])
c.run(S['.L151E9A20'],S['.L151E9A24'],max_steps=20);assert c.r[10]==1
c=bag_case(2,50);assert (c.r[5],c.r[20],c.get(hud,4),c.r[10])==(50,3,0,100)
c=bag_case(0,5);assert (c.r[5],c.r[20],c.get(hud,4),c.r[10])==(5,3,0,100)
c.run(S['.L151E9A20'],S['.L151E9A24'],max_steps=20);assert c.r[10]==5
groups['heist_bag_hud']=dict(goal50_one_icon=True,counter_flag='have+1',raptor_unchanged=True,goal5_unchanged=True)
# 1.20: HEIST (mode 0) gets the same rules.
c=stuck_case(0)
assert (c.get(wsk+BT+40*4,4),c.get(wsk+BA+40*4,4)>0)==(41,True)
assert c.get(bank(60,3),4)==0xFFFFFFFF and c.get(bank(70,3),4)==58
assert (c.get(wsk+BT+100*4,4),c.get(wsk+BT+5*4,4),c.get(wsk+DEADW,4))==(101,6,2)
heist_stuck=True
c=stuck_case(2)
assert c.get(wsk+12,4)==0 and c.get(wsk+16,4)==0 and c.get(wsk+DEADW,4)==0 and c.get(bank(60,3),4)==58
groups['war_stuck']=dict(heist_same_rules=heist_stuck,combat_target_blocked=True,relation_set_refused=True,hitting_bot_kept=True,walk_goal_dropped=True,walking_bot_kept=True,melee_longer_window=True,target_losing_health_kept=True,dead_target_switched=['bot 100','retail bot 5'],raptor_unchanged=True)

# v13i: after each refreshed row the bot re-checks line of sight (retail
# func_1508C1A4, stubbed here: it needs level geometry) to its 3 nearest live
# enemies within 4000 and to its current target, clearing the REL6 bits first.
vis=S['conker_native_visibility']
def relbit(row,col,ch):return rel+48+(row*16+ch*8+(col>>5))*4,1<<(col&31)
def visibility(count=224):
 c=setup(n=count);c.put(cand+12,res,4);c.put(cand+20,1,4);c.put(rel+12,res,4);c.put(rel+16,count,4);c.put(rel+20,1,4)
 c.put(res+0x1704,200,1)
 for k in range(224):c.put(vec+48+896+4*k,0xFFFFFFFF,4)
 c.put(vec+48+896+4*200,16,4)
 # slot: (x, team, hp)
 for i,(x,team,hp) in {200:(0,1,6),10:(100,0,6),11:(50,0,6),12:(300,0,6),13:(5000,0,6),14:(200,0,0),15:(150,1,6),16:(2000,0,6)}.items():
  a=pool+i*812;c.put(a+0x14,fp(x),4);c.put(a+0x1C,fp(0),4);c.put(a+0x128,team,1);c.put(a+0x1CA,hp,1)
 for col,i in enumerate((10,11,12,13,14,15,16,0xFFFFFFFF)):c.put(cids+(200*224+col)*4,i,4);c.put(cws+(200*224+col)*4,100*col,4)
 for row,col in ((200,12),(12,200)):
  for ch in (0,1):at,bit=relbit(row,col,ch);c.put(at,c.get(at,4)|bit,4)
 seen=[]
 def stub(cpu):
  a,b=cpu.r[4],cpu.r[5];seen.append((a,b))
  if b==11:
   for row,col in ((a,b),(b,a)):
    for ch in (0,1):at,bit=relbit(row,col,ch);cpu.put(at,cpu.get(at,4)|bit,4)
 c.callbacks[S['func_1508C1A4']]=stub
 call(c,'native_candidate_visibility',())
 return seen,c
seen,c=visibility()
assert seen==[(200,11),(200,10),(200,12),(200,16)],seen
assert [c.get(vis+4*k,4) for k in range(2,12)]==[1,4,1,1,1,1,1,200,16,2000],[c.get(vis+4*k,4) for k in range(12)]
for row,col in ((200,12),(12,200)):
 for ch in (0,1):at,bit=relbit(row,col,ch);assert not c.get(at,4)&bit,(row,col,ch)
for ch in (0,1):at,bit=relbit(11,200,ch);assert c.get(at,4)&bit
seen,c=visibility(16);assert seen==[] and c.get(vis+8,4)==0
groups['nearby_visibility']=dict(checked_nearest=[11,10,12],target_checked=16,dead_same_team_far_skipped=True,
                                 stale_seen_cleared=True,count16_retail=True,nearest=3,range=4000)
# v13j (from RAPTOR512 v5c): physics guard: NaN X/Z restored, bit-identical X/Z pushed apart.
pg=S['conker_native_physics_guard'];c=setup(n=224);c.put(0x8008FD8C,224,1)
for i in range(253):c.put(pool+i*812,0,4)
def setpos(i,x,z):c.put(pool+i*812,1,4);c.put(pool+i*812+0x14,fp(x),4);c.put(pool+i*812+0x1C,fp(z),4)
setpos(10,100.0,200.0);setpos(200,50.0,60.0);setpos(201,50.0,60.0)
call(c,'native_physics_guard_frame',steps=4000000)
assert (c.get(pool+200*812+0x14,4),c.get(pool+200*812+0x1C,4))!=(c.get(pool+201*812+0x14,4),c.get(pool+201*812+0x1C,4))
c.put(pool+10*812+0x14,0x7FC00000,4);c.put(pool+10*812+0x23C,0x7FC00000,4)
call(c,'native_physics_guard_frame',steps=4000000)
assert c.get(pool+10*812+0x14,4)==fp(100.0) and c.get(pool+10*812+0x23C,4)==0 and c.get(pg+12,4)==1 and c.get(pg+16,4)>=1
groups['physics_guard']=dict(nan_restored=True,overlap_nudged=True)
# v13j (from RAPTOR512 v5e): the compressed-audio stream never plays/opens/resumes on freed tables.
ag=S['conker_native_audio_guard'];audio_cases=[]
for st,e2c,e30,t1078,want in((1,0,0,0x8021F130,0),(7,0,0,0x8021F130,0),(5,0,0,0,0),(1,1,0x80300000,0x8021F130,0),
                             (1,1,0x80300000,0x80300000,1),(7,1,0x80300000,0x80300000,7),(5,1,0x80300000,0x80300000,5),
                             (2,0,0,0x8021F130,2),(3,1,0x80300000,0x80300000,3),(0,0,0,0,0)):
 c=setup();c.put(0x800E0E04,st,4);c.put(0x800E0E2C,e2c,1);c.put(0x800E0E30,e30,4);c.put(0x800E1078,t1078,4)
 before=c.get(ag+12,4);call(c,'native_audio_guard_frame')
 got=c.get(0x800E0E04,4);assert got==want,(st,e2c,hex(e30),hex(t1078),got)
 assert c.get(ag+12,4)-before==int(got!=st);audio_cases.append((st,got))
groups['audio_stream_guard']=dict(cases=audio_cases,freed_tables_stop=True,valid_streams_untouched=True)
# v13m: end-of-match check (func_151E565C): RAPTOR goal 100 with more than 16 players compares against 500.
goal=[]
for value,mode in((1,2),(3,2),(5,2),(3,3),(100,2),(6,2)):
 c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1)
 c.r=[0]*32;c.r[29]=SP;c.r[3]=value
 c.run(S['.L151E5BD4'],S['.L151E5BDC'],max_steps=40);goal.append(c.r[3])
assert goal==[100,300,500,3,100,6],goal
groups['raptor_goal500']=goal
# v13n: the options screen shows RAPTOR SCORE (option 18) x100.
shown=[]
for opt,value,mode in((18,1,2),(18,4,2),(18,4,3),(17,4,2)):
 c=setup();c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1)
 c.r=[0]*32;c.r[29]=SP;c.r[16]=opt;c.r[17]=value;c.r[25]=0xFFFFFFFF  # print type <0: bgez falls through
 c.run(S['.L151E3A78'],S['.L151E3A80'],max_steps=40);shown.append(c.r[17])
assert shown==[100,400,4,4],shown
# v13o: lives value 6 (INFINITE) branches to the game's "%s" print at 0x151E3B50; 5 prints as a number.
c=setup();c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1)
c.r=[0]*32;c.r[29]=SP;c.r[16]=2;c.r[17]=6;c.r[25]=0xFFFFFFFF
c.run(S['.L151E3A78'],S['.L151E3B50'],max_steps=40)
c=setup();c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1)
c.r=[0]*32;c.r[29]=SP;c.r[16]=2;c.r[17]=5;c.r[25]=0xFFFFFFFF
c.run(S['.L151E3A78'],S['.L151E3A80'],max_steps=40);assert c.r[17]==5
shown.append('lives6->INFINITE')
groups['raptor_score_display']=shown
# v13o: infinite lives refill every participant's lives byte (record+8) to 6.
blk=S['conker_native_event_block'];inf=S['conker_native_infinite_lives']
def lives_run(opt2,mode,count):
 c=setup(n=count);c.put(0x8008FD8C,count,1);c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1);c.put(0x800E0BE2,opt2,1)
 for r in range(224):c.put(blk+12+28*r,r%3,1)
 c.put(blk+12+28*224,0x5A,1);call(c,'native_infinite_lives_frame',steps=200000)
 return [c.get(blk+12+28*r,1) for r in (0,1,2,223)],c.get(blk+12+28*224,1)
v,after=lives_run(6,2,224);assert v==[6,6,6,6] and after==0x5A,(v,after)
v,_=lives_run(5,2,224);assert v==[0,1,2,223%3],v
v,_=lives_run(6,0,224);assert v==[0,1,2,223%3],v
v,_=lives_run(6,2,16);assert v==[0,1,2,223%3],v
groups['infinite_lives']=dict(refill_to=6,rows=224,past_end_untouched=True,needs_option6_raptor_over16=True)
# v13p: menu text heap guard. Three real heap nodes A,B,C; pointers to A+12 are
# kept, a pointer into the middle of B (the v13o crash shape) is dropped.
mhg=S['conker_native_menu_heap_guard']
def heap_case(bd4,fdd8,b88,bd8):
 c=setup();A,B,C=0x80300000,0x80300100,0x80300300
 c.put(0x800380B4,A,4)
 for n,nx,pv,tag in((A,B,0,0x010000F4),(B,C,A,0x010001F4),(C,0,B,0x01000040)):c.put(n,nx,4);c.put(n+4,pv,4);c.put(n+8,tag,4)
 c.put(B+12+0xC0-12,0x040203FF,4);c.put(B+12+0xC0-8,0xFFFF64FF,4);c.put(B+12+0xC0-4,0x00FFFFFF,4)
 vals={'A':A+12,'B':B+12,'C':C+12,'mid':B+12+0xC0,'0':0}
 for addr,v in((0x800E0BD4,bd4),(0x8008FDD8,fdd8),(0x800E0B88,b88),(0x800E0BD8,bd8)):c.put(addr,vals[v],4)
 call(c,'native_menu_heap_guard_frame',steps=20000)
 return [c.get(a,4)==vals[v] for a,v in((0x800E0BD4,bd4),(0x8008FDD8,fdd8))],c.get(mhg+12,4)
assert heap_case('A','B','C','A')==([True,True],0)
assert heap_case('mid','B','C','A')==([False,True],1)
assert heap_case('A','B','mid','A')==([True,False],1)
assert heap_case('0','0','0','0')==([True,True],0)
groups['menu_heap_guard']=dict(live_kept=True,stale_bd4_dropped=True,stale_group_skipped=True)
# WAR 1.0: shared team limit for modes 2/9/10, RAPTOR-only limit for mode 2.
lim=[]
for mode in(0,2,9,10,8):
 c=setup();c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1)
 call(c,'native_raptor_team_limit');t=c.r[2];call(c,'native_raptor_mode_limit');lim.append((mode,t,c.r[2]))
assert lim==[(0,224,8),(2,224,224),(9,224,8),(10,224,8),(8,8,8)],lim   # HEIST 1.0: mode 0 shares the 224 team limit
# WAR balance is 50/50; RAPTOR keeps 80/20.
def balance(mode,total,hc=1,hd=0):
 c=setup();c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1);c.put(0x800E0BB0,2,1)
 fr=0x80600000;c.put(fr+0x78,total-1,1);c.put(fr+0x79,1,1);c.put(fr+0xA0,hc,1);c.put(fr+0xA1,hd,1)
 c.r[4]=fr;call(c,'native_raptor_balance',(fr,));return c.get(fr+0x78,1),c.get(fr+0x79,1)
assert balance(9,224)==(112,112) and balance(10,100)==(50,50) and balance(2,224)==(179,45),(balance(9,224),balance(10,100),balance(2,224))
# WAR script shadow banks: index>=16 stores/reads go to the shadow in modes 9/10 only.
ws=S['conker_native_war_shadow']
def war_vm(mode,index):
 c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,mode,1)
 base=res+0x2278;c.put(base+index*4,0x11111111,4)
 call(c,'native_war_shadow_store',(base,index,0xABCD))
 stored=c.get(ws+20,4);c.r[6]=0x80610000
 call(c,'native_war_shadow_read',(base,index,0x80610000))
 return stored,c.r[2],c.get(0x80610000,4),c.get(base+index*4,4)
assert war_vm(9,100)==(1,1,0xABCD,0x11111111),war_vm(9,100)
assert war_vm(2,100)[0:2]==(0,0) and war_vm(9,5)[0:2]==(0,0)
assert war_vm(9,100)==(1,1,0xABCD,0x11111111)
def war_off(off):
 c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,9,1)
 return call(c,'native_war_shadow_offset',(off,))
assert [war_off(o) for o in(0x5DC,0x2238,0x23B8,0x2278,0xEF0,0x1174,0x14F4,0x2480,0x2250,0x21F8)]==[1,1,1,1,0,0,0,0,0,1]
# WAR 1.10: a shadowed table never stored for an index reads 0, not the next bank.
c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,9,1);c.put(res+0x22B8+40*4,0xFFFFFFFF,4)
assert call(c,'native_war_shadow_read',(res+0x22B8,40,0x80610000))==1 and c.get(0x80610000,4)==0
# WAR 1.10: the real WAR script (fixture) gets its init loop bound widened to COUNT,
# then the loop body's twelve stores (decoded from the fixture at 0x7E..0xD6) run
# through the VM store path for every index up to that bound.
blob=(R/'war-script-224.bin').read_bytes();assert len(blob)==0x4EB0
body=[]
for p in range(0x7E,0xDE,8):
 op,imm,off,loc=struct.unpack_from('>HhHh',blob,p);assert op&63==30 and loc==-4,hex(p);body.append((off,imm&0xFFFFFFFF))
assert [o for o,v in body]==[0xDC,0x1DC,0x11C,0x19C,0x45C,0x2DC,0x21F8,0x49C,0x15C,0x2338,0x55C,0x59C]
def war_init(mode,n):
 c=setup(n=n);c.put(0x80410042,mode,1);script=res-0x4EB0
 for k in range(0,len(blob),4):c.put(script+k,int.from_bytes(blob[k:k+4],'big'),4)
 c.put(res,0x2000,4);c.put(res+16,n,4)
 for k in range(16):c.put(res+0x2238+k*4,0x5A5A0000+k,4)   # bank 0 entries of participants 0..15
 for off in(0x55C,0x45C,0x19C):
  for k in range(16):c.put(res+off+k*4,0x77,4)                 # stale values before the loop
 call(c,'native_prepare_war_script',(script,));bound=c.get(script+0x76,2)
 for i in range(bound):
  for off,v in body:call(c,'vector_vm_store',(res+off,i,v,script),steps=200000)
 rd=lambda off,i:call(c,'vector_vm_read',(res+off,i),steps=200000)
 return bound,c,rd
wi=[]
for mode,n in((9,224),(10,100),(9,16),(2,224)):
 bound,c,rd=war_init(mode,n)
 if mode in(9,10) and n>16:
  for off,v in body:assert all(rd(off,i)==v for i in range(n)),(hex(off),[rd(off,i) for i in(0,16,100,n-1)])
  assert all(c.get(res+0x2238+k*4,4)==0x5A5A0000+k for k in range(16))
 wi.append((mode,n,bound))
assert wi==[(9,224,224),(10,100,100),(9,16,16),(2,224,16)],wi
c=setup(n=224);c.put(0x80410042,9,1);script=res-0x4EB0
for k in range(0,len(blob),4):c.put(script+k,int.from_bytes(blob[k:k+4],'big'),4)
c.put(script+0x74,0x1234,2);assert call(c,'native_prepare_war_script',(script,))==0 and c.get(script+0x76,2)==16
groups['war_init_loop']=dict(bounds=wi,stores_per_index=len(body),changed_bytes_refused=True)
# WAR 1.1 spawns: participant 3 (team 0) spawning at z<0 records side 0; team-1 bot 120 goes to a z>0 point.
wsp=S['conker_native_war_spawn'];pool=S['conker_native_actor_pool']
c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,9,1)
tab=0x80620000;c.put(0x800D2128,4,4);c.put(0x800D212C,tab,4)
for k,(x,y,z) in enumerate(((100,1,-6000),(-200,5,6000),(300,1,-5800),(-400,7,5900))):
 c.put(tab+k*24,x&0xFFFF,2);c.put(tab+k*24+2,y,2);c.put(tab+k*24+4,z&0xFFFF,2)
pos=0x80630000
def spawn(idx,team,z):
 a=pool+idx*812;c.put(a+0x128,team,1);c.put(pos,0,2);c.put(pos+2,0,2);c.put(pos+4,z&0xFFFF,2)
 call(c,'native_war_spawn',(a,pos));s16=lambda v:v-65536 if v&0x8000 else v
 return s16(c.get(pos,2)),s16(c.get(pos+2,2)),s16(c.get(pos+4,2))
assert spawn(3,0,-6000)==(0,0,-6000)
p=spawn(120,1,-6000);assert p[2]>0 and p[1] in(5,7),p
p=spawn(40,0,-6000);assert p[2]<0,p
# WAR 1.12: bots 16..223 never get the elevated tower point of their side; retail 0..15 keep theirs.
c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,9,1);c.put(0x800D2128,4,4);c.put(0x800D212C,tab,4)
for k,(x,y,z) in enumerate(((100,-521,-6000),(836,1250,-3890),(765,54,-3959),(-200,5,6000))):
 c.put(tab+k*24,x&0xFFFF,2);c.put(tab+k*24+2,y&0xFFFF,2);c.put(tab+k*24+4,z&0xFFFF,2)
assert spawn(1,0,-3890)==(0,0,-3890)
ys=sorted({spawn(i,0,-6000)[1] for i in range(16,80)})
assert ys==[-521,54] and c.get(wsp+4,4)==2 and c.get(wsp+44,4)==64,(ys,c.get(wsp+44,4))
# WAR 1.1 instant weapons: a taken point (timer -1, pickup hidden) becomes available.
c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,9,1);c.put(res+0xEA4,25,4)
for i in range(16):c.put(res+0xEF0+i*4,0x3001+i,4);c.put(res+0x1070+i*4,0,4)
c.put(res+0x1070+2*4,0xFFFFFFFF,4)
plist=0x80640000;c.put(0x800DBEF0,2,4);c.put(0x800DBEF4,plist,4)
st=0x80650000
for j,(t,idb) in enumerate(((0x8004,255),(0x39,3))):
 o=plist+j*160;c.put(o+0x54,t,2);c.put(o+0x72,idb,1);c.put(o+0x6E,1,1);c.put(o+0x7C,st,4);c.put(o+0x2C,0,4)
c.put(st+12,0x3F800000,4);c.put(st+4,0,2)
call(c,'native_war_instant_weapons',steps=200000)
o=plist+160
assert c.get(res+0x1070+8,4)==0 and c.get(o+0x6E,1)==0 and c.get(o+0x2C,4)==0x3F800000 and c.get(st+4,2)==2 and c.get(plist+0x6E,1)==1
# WAR 1.8: a positive countdown (point 19, beyond the old 16) is reset too; a pickup with a toucher waits.
c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,9,1);c.put(res+0xEA4,25,4)
for i in range(25):c.put(res+0xEF0+i*4,0x3001+i,4);c.put(res+0x1070+i*4,0,4)
c.put(res+0x1070+19*4,230,4);c.put(res+0x1070+3*4,78,4)
plist=0x80640000;c.put(0x800DBEF0,2,4);c.put(0x800DBEF4,plist,4)
for j,(idb,st,toucher) in enumerate(((20,0x80650000,0),(4,0x80651000,29))):
 o=plist+j*160;c.put(o+0x54,0x54,2);c.put(o+0x72,idb,1);c.put(o+0x6E,1,1);c.put(o+0x7C,st,4);c.put(o+0x2C,0,4);c.put(o+0x80,toucher,4)
 c.put(st+12,0x3F800000,4);c.put(st+4,0,2)
call(c,'native_war_instant_weapons',steps=400000)
assert c.get(res+0x1070+19*4,4)==0 and c.get(plist+0x6E,1)==0 and c.get(res+0x1070+3*4,4)==78 and c.get(plist+160+0x6E,1)==1
# 1.25 TANK: 8 ally groups (team = index & 7) and a 16-player menu maximum.
tg=[]
# 1.30: TANK has 4 teams (index & 3), one per flag colour and per base.
for mode,idx in ((1,13),(1,5),(1,200),(0,13),(9,13)):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(0x800BE616,0,1);c.put(0x800E0B94,0,1)
 tg.append(call(c,'func_151E5F64',(idx,),steps=200))
assert tg==[1,1,0,13,13],tg
# 1.26: in a real match 0x800BE616 is 1 (teams-table path); TANK still groups by index (& 3 since 1.30).
for mode,idx,want in ((1,13,1),(1,6,2),(0,13,0)):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(0x800BE616,1,1);c.put(0x800E0B94,0,1)
 got=call(c,'func_151E5F64',(idx,),steps=400);tg.append(got)
 assert got==want,(mode,idx,got)
# TANK spawns. 20 points like the TANK map (bases of 4 + middle); 1.30: tanks 0..3 anchor the 4 bases, i >= 4 joins base i & 3.
tpts=[(7156,-901,683),(-7146,-901,-674),(517,-1546,7029),(-545,-1546,-7031),(7355,-901,670),(6655,-539,-284),(6934,-540,1506),
 (-7447,-901,-667),(-6462,-539,249),(-6923,-541,-1418),(790,-1546,7030),(210,-1184,6280),(-100,-1185,7735),(-786,-1546,-7021),
 (-185,-1185,-6285),(-162,-1185,-7739),(-3772,-1067,-5288),(3778,-1069,5341),(2257,-138,2336),(-2169,-145,-2462)]
def tank_spawn_setup(n):
 c=setup(n=n);c.put(0x8008FD8C,n,1);c.put(0x80410042,1,1)
 ttab=0x80630000;c.put(0x800D2128,20,4);c.put(0x800D212C,ttab,4)
 for i,(x,y,z) in enumerate(tpts):c.put(ttab+i*24,x&0xFFFF,2);c.put(ttab+i*24+2,y&0xFFFF,2);c.put(ttab+i*24+4,z&0xFFFF,2)
 return c
c=tank_spawn_setup(16)
tpos={}
def tspawn(i,x,y,z):
 c.put(SP+0x78,x&0xFFFF,2);c.put(SP+0x7A,y&0xFFFF,2);c.put(SP+0x7C,z&0xFFFF,2)
 call(c,'native_space_raptor_spawn',(pool+i*812,SP+0x78),steps=400000)
 g=lambda o:(c.get(SP+0x78+o,2)^0x8000)-0x8000
 tpos[i]=(g(0),g(2),g(4))
for i,p in enumerate((0,1,2,3,16,17,18,19)):tspawn(i,*tpts[p])
for i in range(8,16):tspawn(i,*tpts[0])   # retail put them all at P1's base
assert [tpos[i] for i in range(4)]==[tpts[p] for p in (0,1,2,3)],'leaders keep the retail point'
for i in range(4,16):
 lx,_,lz=tpos[i&3];x,_,z=tpos[i]
 assert abs(x-lx)<1300 and abs(z-lz)<1300 and (x,z)!=(lx,lz),(i,tpos[i],tpos[i&3])
assert tpos[4]==tpts[4],tpos[4]   # P1's first teammate takes the next point of base 0
tsp=[c.get(S['conker_native_tank_spawn']+4*k,4) for k in range(6)]
assert tsp[2]==16 and tsp[3]==4 and tsp[4]==12,tsp
c=tank_spawn_setup(224);tpos={}
for i in range(4):tspawn(i,*tpts[i])
tspawn(223,*tpts[17]);lx,_,lz=tpos[3];x,_,z=tpos[223]
assert abs(x-lx)<1300 and abs(z-lz)<1300 and (x,z)!=(lx,lz),tpos[223]
groups['tank_spawn']=dict(teammate_of_p1=list(tpos.get(4,tpts[4])),moved=tsp[4],tank223=list(tpos[223]))
tmax=[]
for mode in (1,0,8):
 c=setup(n=8);c.put(0x80410042,mode,1);c.r[20]=8;c.r[29]=SP
 c.run(S['.L151E1430'],S['.L151E1434'],max_steps=40);tmax.append(c.r[20])
assert tmax==[224,8,8],tmax
groups['tank_groups']=dict(team_index_and3=tg,menu_max=tmax)
# 1.30 menu: counter read unsigned, steps of 4 (10 since 1.41) above 8 players in TANK, never below 0.
c=setup(n=8);c.put(0x80650000,200,1);c.r[19]=0x80650000;c.r[29]=SP
c.run(S['.L151E1374'],S['.L151E1378'],max_steps=10);assert c.r[2]==200,c.r[2]
mstep=[]
for mode,a1,v0 in ((1,1,10),(1,1,3),(2,1,10),(1,1,0),(1,1,6),(1,1,8),(1,1,223),(1,1,9),(1,1,79)):
 c=setup(n=8);c.put(0x80410042,mode,1);c.r[29]=SP;c.r[2]=v0;c.r[5]=a1
 c.run(S['.L151E1380'],S['.L151E1384'],max_steps=400);inc=c.r[15]
 c.r[2]=v0;c.r[5]=a1;c.run(S['.L151E13D8'],S['.L151E13DC'],max_steps=400);mstep.append((inc,c.r[13]))
assert mstep==[(39,0),(39,0),(11,9),(39,0),(39,0),(39,0),(239,199),(39,0),(119,39)],mstep   # 1.44: TANK totals 1,40,80..200,224 (10 more per team)
assert word(0x151E1514)==0x2A8100E0 and word(0x151E1520)==0x240400E0
mt=[]
for mode,s4,stop in ((1,16,'native_tank_menu_teams'),(1,1,'native_tank_menu_teams'),(2,16,'.L151E1680')):
 c=setup(n=8);c.put(0x80410042,mode,1);c.r=[0]*32;c.r[29]=SP;c.r[20]=s4;c.r[31]=STOP
 c.run(S['.L151E1678'],S[stop],max_steps=60);mt.append(c.r[4] if stop=='native_tank_menu_teams' else True)
assert mt==[16,1,True],mt   # 1.42: teams from 1 player on
groups['tank_menu']=dict(unsigned_counter=200,steps=mstep,teams_drawn_from_1=True)
# 1.27/1.30: AI sides (resource+0xE64) rewritten to index & 3 at the entry of func_1508C5B8, TANK with 5..16 tanks.
tside={};ttgt={}
# 1.28: targets measured at the start of the 1.27 match (resource+0x11C); same-team targets become -1.
t0=[-1,9,10,4,11,2,9,6,0,1,5,4,11,2,8,200]
for mode,n in ((1,16),(1,9),(1,8),(2,16),(1,4),(1,17)):
 c=setup(n=n);c.put(0x80410042,mode,1)
 for i in range(16):c.put(res+0xE64+4*i,i,4);c.put(res+0x11C+4*i,t0[i]&0xFFFFFFFF,4)
 c.r=[0]*32;c.r[29]=SP;c.r[31]=STOP;c.run(S['func_1508C5B8'],S['.L1508C5BC'],max_steps=800)
 tside[(mode,n)]=[c.get(res+0xE64+4*i,4) for i in range(16)]
 ttgt[(mode,n)]=[(c.get(res+0x11C+4*i,4)^0x80000000)-0x80000000 for i in range(16)]
assert tside[(1,16)]==[i&3 for i in range(16)],tside[(1,16)]
assert tside[(1,9)]==[i&3 for i in range(9)]+list(range(9,16)),tside[(1,9)]
assert tside[(1,8)]==[i&3 for i in range(8)]+list(range(8,16)),tside[(1,8)]
assert all(tside[k]==list(range(16)) for k in ((2,16),(1,4),(1,17))),tside
assert ttgt[(1,16)]==[-1,-1,-1,4,11,2,9,6,-1,-1,5,4,11,2,8,200],ttgt[(1,16)]
assert ttgt[(1,9)]==[-1,9,10,4,11,2,9,6,-1]+t0[9:],ttgt[(1,9)]   # 9 and 10 are not tanks with COUNT 9
assert all(ttgt[k]==t0 for k in ((1,8),(2,16),(1,4),(1,17))),ttgt
groups['tank_ai_sides']=dict(tank16=tside[(1,16)],targets16=ttgt[(1,16)],others_untouched=True)
# 1.30: more than 16 tanks: sides and targets in the 224-entry banks every frame (native_tank_frame).
tf={}
for mode in (1,2):
 c=setup(n=224);c.put(0x80410042,mode,1);call(c,'reset_native_word_banks',steps=400000)
 call(c,'vector_vm_read',(res+0x11C,0),steps=400000)
 call(c,'vector_vm_store',(res+0x11C,100,4,0),steps=400000);call(c,'vector_vm_store',(res+0x11C,101,6,0),steps=400000)
 call(c,'vector_vm_store',(res+0xE64,200,77,0),steps=400000)
 call(c,'native_tank_frame',steps=800000)
 tf[mode]=(call(c,'vector_vm_read',(res+0xE64,200),steps=400000),call(c,'vector_vm_read',(res+0xE64,7),steps=400000),
           c.get(res+0xE64+7*4,4),call(c,'vector_vm_read',(res+0x11C,100),steps=400000),call(c,'vector_vm_read',(res+0x11C,101),steps=400000))
assert tf[1]==(0,3,3,0xFFFFFFFF,6),tf[1]
assert tf[2][0]==77 and tf[2][3]==4 and tf[2][4]==6,tf[2]
groups['tank_banks']=dict(side_bank_200=tf[1][0],target_same_team_dropped=True,raptor_untouched=True)
# 1.28: matrix pool count (func_15004E80 at 0x15004EA8): TANK with 9..16 tanks adds (COUNT-8)*20 (1.30: not above 16).
tmtx={}
for mode,n in ((1,16),(1,9),(1,8),(2,16),(1,224),(1,17)):
 c=setup(n=n);c.put(0x80410042,mode,1);c.r=[0]*32;c.r[29]=SP;c.r[15]=200
 c.run(S['.L15004EA8'],S['.L15004EAC'],max_steps=40);tmtx[(mode,n)]=(c.r[15],c.r[4])
assert tmtx=={(1,16):(360,360),(1,9):(220,220),(1,8):(200,200),(2,16):(200,200),(1,224):(200,200),(1,17):(200,200)},tmtx
# 1.28: one-matrix path of func_1502DF38 refuses when the pool is full (crash_v32 wrote matrix 201).
mbase=0x80660000;actor=0x80670000;mres={}
for used in (199,200):
 c=setup(n=16);c.r=[0]*32;c.r[29]=SP;c.put(0x800C3E7C,200,2);c.put(0x800C3E8C,mbase,4);c.put(0x800C3E88,mbase+used*64,4)
 c.r[16]=0x800C3E88;c.r[17]=actor;c.put(actor+0x1D4,0x12345678,4)
 stop=S['.L1502E424'] if used==199 else S['.L1502E460']
 c.run(S['.L1502E420'],stop,max_steps=40);mres[used]=(c.get(actor+0x1D4,4),c.r[5]==mbase+used*64)
assert mres[199]==(0x12345678,True) and mres[200][0]==0,mres
groups['tank_matrix_pool']=dict(count=tmtx[(1,16)][0],full_pool_refused=True)
# 1.29/1.30: TANK teammates (index & 3) never see each other in the relation table (1.28 match: 0<->8 set, the ally's turret fired at P1).
REL=S['conker_native_relations']
def relbit(c,row,col,ch):return c.get(REL+48+(row*16+ch*8+(col>>5))*4,4)>>(col&31)&1
tally={}
for mode,n in ((1,16),(1,17),(1,224),(2,16),(1,4)):
 c=setup(n=n);c.put(0x80410042,mode,1);call(c,'reset_native_relations')
 # stale bit 0->8 (both channels) already set before the write
 for ch in (0,1):c.put(REL+48+(0*16+ch*8)*4,c.get(REL+48+(0*16+ch*8)*4,4)|(1<<8),4)
 call(c,'native_relation_write',(0,8,3,1));call(c,'native_relation_write',(8,0,3,1));call(c,'native_relation_write',(0,1,3,1))
 q=(call(c,'native_relation_query',(0,8,3)),call(c,'native_relation_query',(8,0,3)),call(c,'native_relation_query',(0,1,3)))
 mirror=c.get(res+0x16C0,4)
 tally[(mode,n)]=(relbit(c,0,8,0),relbit(c,0,8,1),relbit(c,8,0,0),relbit(c,0,1,0),q[0]!=0,q[1]!=0,q[2]!=0,mirror>>8&1,mirror>>24&1,mirror>>1&1)
assert all(tally[k][:7]==(0,0,0,1,False,False,True) for k in ((1,16),(1,17),(1,224))),tally
assert tally[(1,16)][7:]==(0,0,1),tally[(1,16)]
assert all(tally[k]==(1,1,1,1,True,True,True,1,1,1) for k in ((2,16),(1,4))),tally
groups['tank_ally_relations']=dict(teammates_cleared=True,enemy_kept=True,other_modes_untouched=True)
# 1.30: TANK script (header 0x10B8, resource = script + 0x2158): loops of 16 -> COUNT, vision/presence tests.
scr=0x80640000;r2=scr+0x2158;loc=0x80C90000
def tank_script(n,mode):
 c=setup(n=n);c.put(0x80410042,mode,1);c.put(0x800D23B0,r2,4);c.put(r2,0x2007,4);c.put(r2+0x10,n,4)
 c.put(scr,0x10B8,2);c.put(scr+8,0x201E,2);c.put(scr+10,0x2158,2)
 for site,head,ivar in ((0x962,0x0212FF30,0xFFEC),(0x16B8,0x0212FF7C,0xFFFC),(0x198C,0x0212FFDC,0xFFFC),(0x1A66,0x0212FFAC,0xFFFC)):
  c.put(scr+site,head,4);c.put(scr+site+4,ivar,2);c.put(scr+site+6,16,2)
 for end,code in ((0x0E70,(0x0409,0xFFEC,0x20D8,0xFFF0)),(0x129E,(0x0409,0xFFBC,0x20D8,0xFFC0)),(0x061C,(0x0409,0xFFC4,0x0014,0xFFC8)),
                  (0x16D6,(0x0409,0xFF74,0x0014,0xFF78)),(0x1F5A,(0x0409,0xFFC4,0x0014,0xFFC8))):
  for k,h in enumerate(code):c.put(scr+end-8+2*k,h,2)
 return c
bounds={}
for n,mode in ((224,1),(16,1),(224,2)):
 c=tank_script(n,mode);call(c,'native_prepare_tank_script',(scr,),steps=4000)
 bounds[(n,mode)]=[c.get(scr+s+6,2) for s in (0x962,0x16B8,0x198C,0x1A66)]
assert bounds=={(224,1):[224]*4,(16,1):[16]*4,(224,2):[16]*4},bounds
c=tank_script(224,1);call(c,'reset_native_relations');c.put(r2+4,30,4)
call(c,'native_relation_write',(30,200,1,1));call(c,'native_relation_write',(30,5,1,1))
rt=[]
for end,local,col,orig in ((0x0E70,-12,200,0),(0x0E70,-12,201,0),(0x129E,-32,5,0),(0x16D6,-4,100,0),(0x16D6,-4,230,0),(0x16D6,-4,5,0x20),(0x061C,0,0,0),(0x1F5A,-8,223,0)):
 if local:c.put(loc+local,col,4)
 rt.append(call(c,'native_tank_relation_test',(scr,scr+end,loc,orig),steps=4000))
assert rt==[1,0,1<<5,1,0,0x20,1,1],rt
c.put(0x80410042,2,1);assert call(c,'native_tank_relation_test',(scr,scr+0x0E70,loc,7),steps=4000)==7
groups['tank_script_224']=dict(loop_bounds=bounds[(224,1)],tests=rt)
# 1.31: score-team search with the 32-bit mask full (black screen with 224 TANK): slot >= 32 is used as is.
t32=[]
for v1,mask,want in ((40,0xFFFFFFFF,40),(31,0xFFFFFFFF,32),(3,0x00000007,3),(0,0x0000000F,4)):
 c=setup(n=224);c.r=[0]*32;c.r[29]=SP;c.r[3]=v1;c.r[4]=mask;c.r[6]=0x80650000;c.r[2]=(1<<(v1&31))&0xFFFFFFFF
 c.run(S['.L151E2FEC'],S['.L151E3014'],max_steps=400);t32.append((c.get(0x80650000,1),c.r[3]))
assert [x[0] for x in t32]==[40,32,3,4],t32
groups['tank_team_slots']=dict(full_mask_slots=[t32[0][0],t32[1][0]],free_bit_kept=True)
# 1.32: the TANK script's loop at 0x13A0 (i < COUNT) stores -1 into the 16-entry tables 0x211C/0x20DC:
# with 224 tanks, indexes 16..223 go to the shadow banks instead of past the resource (heap crash).
sh={}
for mode in (1,9):
 c=setup(n=224);c.put(0x80410042,mode,1)
 for off in (0x211C,0x20DC):c.put(res+off+200*4,0x5A5A5A5A,4);c.put(res+off+3*4,0,4)
 for off in (0x211C,0x20DC):
  call(c,'vector_vm_store',(res+off,200,0xFFFFFFFF,0),steps=400000);call(c,'vector_vm_store',(res+off,3,0xFFFFFFFF,0),steps=400000)
 sh[mode]=[(c.get(res+off+200*4,4),c.get(res+off+3*4,4),call(c,'vector_vm_read',(res+off,200),steps=400000)) for off in (0x211C,0x20DC)]
assert sh[1]==[(0x5A5A5A5A,0xFFFFFFFF,0xFFFFFFFF)]*2,sh[1]
groups['tank_script_shadow']=dict(high_index_shadowed=True,low_index_in_memory=True)
# 1.34: TANK with more than 16 tanks is won by kills per team (200, team = index & 3): func_151E565C says "not over" until then.
WS=S['conker_native_war_scores'];gate=[]
for mode,n,setup_scores,over in ((1,224,(),0),(1,224,((200,150),(4,50)),0),(1,224,((3,120),(103,80)),0),(1,224,((5,150),(100,150)),0),(1,224,(),1),(2,224,(),0),(1,16,(),0)):
 c=setup(n=n);c.put(0x80410042,mode,1);c.put(0x800E0C20,over,1)
 for i,v in setup_scores:
  if i<16:c.put(0x80410046+2*i,v,2)
  else:c.put(WS+2*i,v,2)
 gate.append(call(c,'native_tank_goal_gate',steps=20000))
assert gate==[1,0,0,1,0,0,0],gate
c=setup(n=224);c.put(0x80410042,1,1);c.put(0x800E0C20,0,1)
assert call(c,'func_151E565C',(0x11,0x22,0x33,0x44),steps=20000)==0 and c.r[4]==0x11 and c.r[7]==0x44
groups['tank_kill_goal']=dict(team_goal=200,gate=gate)
# 1.35: live object cap (func_1513264C, 0x800DC63C < 301): TANK > 16 -> 560 for bots, 640 when the current actor is a human.
ocap=[]
for mode,n,count,cur in ((1,224,400,5),(1,224,600,5),(1,224,600,0),(1,224,650,0),(2,224,400,0),(1,16,400,0),(1,224,300,None)):
 c=setup(n=n);c.put(0x80410042,mode,1);c.put(0x8008FD90,1,1);c.r=[0]*32;c.r[29]=SP;c.r[14]=count
 if cur is None:c.put(0x800D154C,0x80001234,4)
 else:c.put(0x800D154C,pool+cur*812,4);c.put(pool+cur*812+0x127,cur,1)
 c.run(S['.L15132674'],S['.L15132678'],max_steps=60);ocap.append(c.r[1])
assert ocap==[1,0,1,0,0,0,1],ocap
groups['tank_object_cap']=dict(bot_cap=560,human_cap=640,others_retail_301=True)
# 1.35: attack focus: a walking bot (action 6/7) whose target is a live enemy it sees replans (goal -1, flag 1).
foc={}
for tgt,see,act in ((51,1,6),(54,1,6),(51,0,6),(51,1,8)):
 c=setup(n=224);c.put(0x80410042,1,1);c.put(0x800BE9E4,2,4)
 call(c,'reset_native_word_banks',steps=400000);call(c,'vector_vm_read',(res+0x11C,0),steps=400000);call(c,'reset_native_relations')
 for i in (50,tgt):c.put(pool+i*812+0x1CA,100,1);c.put(S['conker_native_roster']+i,254,1)
 call(c,'vector_vm_store',(res+0x19C,50,act,0),steps=400000);call(c,'vector_vm_store',(res+0x11C,50,tgt,0),steps=400000)
 call(c,'vector_vm_store',(res+0xDC,50,7,0),steps=400000);call(c,'vector_vm_store',(res+0x5C,50,0,0),steps=400000)
 if see:call(c,'native_relation_write',(50,tgt,1,1))
 call(c,'native_tank_frame',steps=900000)
 foc[(tgt,see,act)]=(call(c,'vector_vm_read',(res+0xDC,50),steps=400000),call(c,'vector_vm_read',(res+0x5C,50),steps=400000))
assert foc[(51,1,6)]==(0xFFFFFFFF,1),foc
assert all(foc[k]==(7,0) for k in ((54,1,6),(51,0,6),(51,1,8))),foc   # 54 is a teammate (54&3 == 50&3)
groups['tank_attack_focus']=dict(replan_on_visible_enemy=True,teammate_or_unseen_or_combat_untouched=True)
# 1.36: big display lists outside the heap (0x80800000/0x80880000), heap fallback if the region is not empty.
dlr=[]
for dirty in (0,1):
 c=setup(n=224);c.allowed=c.allowed+[(0x80800000,0x80900000)]
 if dirty:c.put(0x80812340,7,4)
 dlr.append((call(c,'native_dl_buffer',(512000,0),steps=3000000),call(c,'native_dl_buffer',(512000,1),steps=3000000),call(c,'native_dl_buffer',(22400*8,0),steps=3000000)))
assert dlr==[(0x80800000,0x80880000,0),(0,0,0)],dlr
c=setup(n=224);c.allowed=c.allowed+[(0x80800000,0x80900000)];c.r=[0]*32;c.r[29]=SP;c.r[25]=512000
c.run(S['.L15015ED0'],S['.L15015ED8'],max_steps=3000000);assert c.r[2]==0x80800000 and c.r[25]==512000 and c.r[29]==SP
c.r[10]=512000;c.run(S['.L15015F00'],S['.L15015F08'],max_steps=3000000);assert c.r[2]==0x80880000 and c.r[29]==SP
groups['dl_outside_heap']=dict(buffers=[hex(x) for x in dlr[0][:2]],dirty_region_refused=True)
# 1.36: the TANK HUD entry calls the team-kill counter.
c=setup(n=224);c.put(0x80410042,1,1);c.r=[0]*32;c.r[29]=SP;c.r[31]=STOP;c.r[4]=0x1234
c.run(S['func_150918EC'],S['native_tank_hud_kills'],max_steps=200)   # reaching the call is the check
groups['tank_hud_kills']=dict(called_from_hud=True)
# 1.36: every bot takes the nearest live enemy as a seen target (round robin 16 per frame).
def fbits(v):return struct.unpack('>I',struct.pack('>f',v))[0]
c=setup(n=224);c.put(0x80410042,1,1);c.put(0x800BE9E4,2,4)
call(c,'reset_native_word_banks',steps=400000);call(c,'vector_vm_read',(res+0x11C,0),steps=400000);call(c,'reset_native_relations')
for i,x in ((20,0.0),(21,1000.0),(25,300.0),(24,50.0)):
 c.put(pool+i*812+0x1CA,100,1);c.put(S['conker_native_roster']+i,254,1);c.put(pool+i*812+0x14,fbits(x),4);c.put(pool+i*812+0x1C,fbits(0.0),4)
before=call(c,'vector_vm_read',(res+0x11C,20),steps=400000)
call(c,'native_tank_frame',steps=3000000);call(c,'native_tank_frame',steps=3000000)
none=call(c,'vector_vm_read',(res+0x11C,20),steps=400000)
assert none==before,(none,before)   # 1.41: no enemy seen -> target kept, no sight forced
assert not call(c,'native_relation_query',(20,25,1))
c.put(S['conker_native_tank_nearest']+20,0,4)   # round-robin cursor back to bot 0
call(c,'native_relation_write',(20,21,1,1))   # only the far enemy 21 is seen (25 is nearer but behind a wall)
call(c,'native_tank_frame',steps=3000000);call(c,'native_tank_frame',steps=3000000)
near=(call(c,'vector_vm_read',(res+0x11C,20),steps=400000),call(c,'native_relation_query',(20,25,1)))
assert near[0]==21 and not near[1],near   # 24 is a teammate of 20 (both & 3 == 0)
groups['tank_nearest_targets']=dict(bot20_target=near[0],unseen_nearer_ignored=True,no_sight_written=True)
# 1.46: vertex-copy sweep. Heap: A (3988, held by actor 20 +0x28C), B (3988, no owner),
# C (100 bytes, no owner, not a copy size), D (3988, no owner on sweep 1, owned by actor 21 on sweep 2),
# E (3988, owned only through the shared model table 0x800D19A0).
def vtx_sweep():
 c=setup(n=224);c.put(0x80410042,1,1)
 sizes=(3988,3988,100,3988,3988,16);nodes=[];a=0x80300000
 for sz in sizes:nodes.append(a);a+=12+sz
 c.put(0x800380B4,nodes[0],4)
 for k,(nd,sz) in enumerate(zip(nodes,sizes)):
  c.put(nd,nodes[k+1] if k+1<len(nodes) else 0,4);c.put(nd+4,nodes[k-1] if k else 0,4);c.put(nd+8,0x01000000|sz,4)
 A,B,C,D,E,_=[nd+12 for nd in nodes]
 c.put(pool+20*812+0x28C,A,4);c.put(0x800D19A0+5*4,E,4)
 call(c,'native_tank_vertex_sweep',steps=6000000)
 first=[c.get(nd+8,4)>>24 for nd in nodes[:5]]
 c.put(pool+21*812+0x290,D,4)
 call(c,'native_tank_vertex_sweep',steps=6000000)
 second=[c.get(nd+8,4)>>24 for nd in nodes[:5]]
 return first,second
vs=vtx_sweep()
assert vs==([1,1,1,1,1],[1,3,1,1,1]),vs   # only B (unowned in two sweeps) is released
groups['tank_vertex_sweep']=dict(first=vs[0],second=vs[1])
# 1.27: rank texts above 12 (crash_v31: rank 15 read text entry 23 = 0xBC806507).
RT=S['conker_native_rank_text']
def rtext(a):
 out=b''
 while True:
  ch=c.get(a+len(out),1)
  if ch==0:return out
  out+=bytes([ch])
rk=[]
for rank,want in ((15,b'15\xb9'),(5,None),(200,b'200\xb9'),(13,b'13\xb9'),(12,None)):
 c=setup(n=16);c.r=[0]*32;c.r[29]=SP;c.r[24]=(((rank^0x80)-0x80)*4)&0xFFFFFFFF;c.r[25]=0x1234
 c.run(S['.L1509201C'],S['.L15092020'],max_steps=40)
 if want is None:assert c.r[25]==0x1234,(rank,hex(c.r[25]))
 else:assert c.r[25]==RT+rank*8 and rtext(c.r[25])==want,(rank,hex(c.r[25]))
 rk.append(rank)
for rank,want in ((16,b'16\xb9'),(9,None),(222,b'222\xb7')):
 c=setup(n=16);c.r=[0]*32;c.r[29]=SP;c.r[14]=(((rank^0x80)-0x80)*4)&0xFFFFFFFF;c.r[25]=0x1234;c.r[7]=0x800ADCF4
 c.run(S['.L15092FF0'],S['.L15092FF4'],max_steps=40)
 if want is None:assert c.r[25]==0x1234,(rank,hex(c.r[25]))
 else:assert c.r[25]==RT+rank*8 and rtext(c.r[25])==want,(rank,hex(c.r[25]))
for rank,want in ((15,b'15\xb9'),(1,None),(12,None),(21,b'21\xb6')):
 c=setup(n=16);c.r=[0]*32;c.r[29]=SP;c.r[2]=rank-1;c.r[13]=0x1234;c.r[7]=0x800B0000
 c.run(S['.L151EABC0'],S['.L151EABC4'],max_steps=40)
 if want is None:assert c.r[13]==0x1234,(rank,hex(c.r[13]))
 else:assert c.r[13]==RT+rank*8 and rtext(c.r[13])==want,(rank,hex(c.r[13]))
groups['tank_rank_text']=dict(hud=rk,retail_up_to=12)
# HEIST 1.24: HEIST points use ids 0x3001..0x3004 and 0x3009..0x300C; both kinds respawn.
c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,0,1);c.put(res+0xEA4,8,4)
for i,pid in enumerate((0x3001,0x3002,0x3003,0x3004,0x3009,0x300A,0x300B,0x300C)):c.put(res+0xEF0+i*4,pid,4);c.put(res+0x1070+i*4,0,4)
c.put(res+0x1070+0*4,120,4);c.put(res+0x1070+4*4,0xFFFFFFFF,4)
plist=0x80640000;c.put(0x800DBEF0,2,4);c.put(0x800DBEF4,plist,4)
for j,(idb,st) in enumerate(((1,0x80650000),(9,0x80651000))):
 o=plist+j*160;c.put(o+0x54,0x3A,2);c.put(o+0x72,idb,1);c.put(o+0x6E,1,1);c.put(o+0x7C,st,4);c.put(o+0x2C,0,4);c.put(o+0x80,0,4)
 c.put(st+12,0x3F800000,4);c.put(st+4,0,2)
call(c,'native_war_instant_weapons',steps=400000)
assert c.get(res+0x1070,4)==0 and c.get(res+0x1070+16,4)==0 and c.get(plist+0x6E,1)==0 and c.get(plist+160+0x6E,1)==0
# 1.35: TANK power-ups are instant too, except the gas (assumed type 0x58).
c.put(0x80410042,1,1);c.put(res+0x1070,120,4);c.put(plist+0x6E,1,1);call(c,'native_war_instant_weapons',steps=400000)
assert c.get(res+0x1070,4)==0 and c.get(plist+0x6E,1)==0,'TANK power-up respawned'
c.put(plist+0x54,0x58,2);c.put(res+0x1070,120,4);c.put(plist+0x6E,1,1);call(c,'native_war_instant_weapons',steps=400000)
assert c.get(res+0x1070,4)==120 and c.get(plist+0x6E,1)==1,'TANK gas keeps its timer'
# 1.46: 0x58 was not the bomb: an available 0x58 is left alone in TANK again (no type hidden yet).
c.put(res+0x1070,0,4);c.put(plist+0x6E,0,1);c.put(plist+0x2C,0x3F800000,4);c.put(0x80650004,2,2);call(c,'native_war_instant_weapons',steps=400000)
assert c.get(plist+0x6E,1)==0 and c.get(plist+0x2C,4)==0x3F800000 and c.get(0x80650004,2)==2,'TANK 0x58 untouched'
# 1.47: the bomb is type 0x50, off the script points (id 5): hidden in TANK, untouched in HEIST.
o2=plist+160;c.put(o2+0x54,0x50,2);c.put(o2+0x72,5,1);c.put(o2+0x6E,0,1);c.put(o2+0x2C,0x3F800000,4);c.put(0x80651004,2,2)
call(c,'native_war_instant_weapons',steps=400000)
assert c.get(o2+0x6E,1)==1 and c.get(o2+0x2C,4)==0 and c.get(0x80651004,2)==0,'TANK bomb 0x50 hidden'
c.put(0x80410042,0,1);c.put(o2+0x6E,0,1);c.put(o2+0x2C,0x3F800000,4);c.put(0x80651004,2,2);call(c,'native_war_instant_weapons',steps=400000)
assert c.get(o2+0x6E,1)==0 and c.get(o2+0x2C,4)==0x3F800000,'HEIST 0x50 untouched'
c.put(0x80410042,1,1)
c.put(0x80410042,0,1);c.put(plist+0x6E,0,1);c.put(plist+0x2C,0x3F800000,4);c.put(0x80650004,2,2);call(c,'native_war_instant_weapons',steps=400000)
assert c.get(plist+0x6E,1)==0 and c.get(plist+0x2C,4)==0x3F800000,'HEIST 0x58 untouched'
heist_weapons=True
# WAR 1.2/1.14: display-list allocation size: 64000 commands in WAR (>16), retail elsewhere.
dl=[]
for mode,count,a0 in((9,224,22400),(10,224,22400),(2,224,22400),(9,16,22400),(0,224,22400),(0,8,22400)):
 c=setup(n=count);c.put(0x8008FD8C,count,1);c.put(0x80410042,mode,1)
 c.r=[0]*32;c.r[29]=SP;c.r[4]=a0
 c.run(S['.L15015ECC'],S['.L15015ED0'],max_steps=40);dl.append(c.r[4])
assert dl==[64000,64000,22400,22400,64000,22400],dl
# 1.26: TANK with more than 8 tanks also gets 64000; the requested count is kept.
for mode,count,want in((1,16,64000),(1,8,22400)):
 c=setup(n=count);c.put(0x8008FD8C,count,1);c.put(0x80410042,mode,1)
 c.r=[0]*32;c.r[29]=SP;c.r[4]=22400
 c.run(S['.L15015ECC'],S['.L15015ED0'],max_steps=60)
 assert c.r[4]==want and c.get(S['conker_native_dl_count'],4)==want,(mode,count,c.r[4]);dl.append(c.r[4])
# 1.26: overflow limit capped at the requested count (TANK crash: buffers not adjacent).
dlim=[]
for cnt,b1,b2 in((24400,0x8010AE00,0x80188430),(0,0x8010AE00,0x80188430),(64000,0x80100000,0x80100000+64000*8)):
 c=setup(n=16);c.put(S['conker_native_dl_count'],cnt,4)
 c.r=[0]*32;c.r[29]=SP;c.r[2]=b2;c.r[12]=b1
 c.run(S['.L15015F18'],S['.L15015F2C'],max_steps=40);dlim.append(c.get(0x800BEBA4,4))
assert dlim==[24000,63798,63600],dlim
# WAR 1.3: a pickup touched by identity 134 (participant 121) resolves to 122 (participant+1); RAPTOR path unchanged.
def pick(mode,ident,slot_ident):
 c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,mode,1)
 for i,idn in slot_ident:
  a=pool+i*812;c.put(a,1,4);c.put(a+0x127,i,1);c.put(a+0x3B,idn,1)
 obj=0x80660000;c.put(obj+0x80,ident,4)
 return call(c,'native_raptor_pickup_participant',(obj,),steps=400000)
assert pick(9,134,[(0,1),(121,134)])==122 and pick(9,1,[(0,1),(121,134)])==1 and pick(9,77,[(0,1)])==77
assert pick(2,134,[(0,1),(121,134)])==134   # RAPTOR keeps its point/type-filtered path (no weapon point here)
assert pick(0,134,[(0,1),(121,134)])==122   # HEIST 1.0: same identity resolution as WAR
groups['war_mode']=dict(pickup_identity=True,dl_commands=dl,spawn_by_team=True,instant_weapons=True,shadow_whitelist=True,limits=lim,balance_war=[112,112],raptor_balance=[179,45],shadow_store_read=True,raptor_untouched=True)
# WAR 1.4: a WAR death clears 0xFF0+4*p for p>=32 in the widened bank, not on the map weapon tables.
kind=[]
for mode in(9,2):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(res+0xFF0+100*4,33,4)
 call(c,'native_kind_store_effective',(res+0xFF0+100*4,0),steps=200000)
 kind.append((c.get(res+0xFF0+100*4,4),call(c,'native_kind_read_effective',(res+0xFF0+100*4,),steps=200000)))
assert kind==[(33,0),(33,0)],kind
# WAR 1.5: relation tests of the captured WAR script (war-script-224.bin) read the 224-row table.
wimg=(R/'war-script-224.bin').read_bytes();wscript=0x80400000;wres=wscript+0x4EB0;wloc=0x80C90000
c=setup(n=224);c.put(0x80410042,9,1)
for i,v in enumerate(wimg):c.put(wscript+i,v,1)
c.put(0x800D23B0,wres,4);c.put(wres,0x2000,4);c.put(wres+16,224,4)
rel=S['conker_native_relations'];c.put(rel+12,wres,4);c.put(rel+16,224,4);c.put(rel+20,1,4)
wsites=((0x11CC,-40,0),(0x1354,-40,0),(0x1584,-628,0),(0x2042,-68,1),(0x2524,-28,0),(0x2B30,-312,1),(0x2D80,-56,0),(0x2DA8,-56,1),(0x33B0,-12,0))
wcases=0
for row,col in((100,200),(5,10),(200,40),(17,3)):
 c.put(wres+4,row,4)
 for chans in(0,1,2,3):
  call(c,'native_relation_write',(row,col,3,0),steps=200000);call(c,'native_relation_write',(row,col,chans,1),steps=200000)
  for end,loc,ch in wsites:
   c.put(wloc+loc,col,4)
   want=((1<<(col+ch*16)) if col<16 else 1) if chans&(1<<ch) else 0
   got=call(c,'native_script_relation_test',(wscript,wscript+end,wloc,0x5A5A),steps=400000)
   assert got==want,(row,col,chans,hex(end),hex(got),hex(want));wcases+=1
  eq=call(c,'native_script_relation_test',(wscript,wscript+0x332E,wloc,7),steps=400000)
  assert eq==(0 if chans else 1),(row,col,chans,eq);wcases+=1
 call(c,'native_relation_write',(row,col,3,0),steps=200000)
# Unknown site, RAPTOR mode, 16 players and a changed bytecode keep the retail result.
assert call(c,'native_script_relation_test',(wscript,wscript+0x1000,wloc,0x5A5A),steps=400000)==0x5A5A
c.put(0x80410042,2,1);assert call(c,'native_script_relation_test',(wscript,wscript+0x11CC,wloc,0x5A5A),steps=400000)==0x5A5A
c.put(0x80410042,9,1);c.put(0x8008FD8C,16,1);assert call(c,'native_script_relation_test',(wscript,wscript+0x11CC,wloc,0x5A5A),steps=400000)==0x5A5A
c.put(0x8008FD8C,224,1);c.put(wscript+0x11C6,0xFFFF,2);assert call(c,'native_script_relation_test',(wscript,wscript+0x11CC,wloc,0x5A5A),steps=400000)==0x5A5A
groups['war_relations']=dict(kind_bank_war=kind,relation_cases=wcases,fallbacks=4)
# HEIST 1.0: relation tests of the captured HEIST script (heist-script-224.bin, header 0x10B7,
# resource = script + 0x4418, relation word 0x21C8) read the 224-row table.
himg=(R/'heist-script-224.bin').read_bytes();assert len(himg)==0x4418 and himg[:2]==b'\x10\xb7'
hscript=0x80400000;hres=hscript+0x4418;hloc=0x80C90000
c=setup(n=224);c.put(0x80410042,0,1)
for i in range(0,len(himg),4):c.put(hscript+i,int.from_bytes(himg[i:i+4],'big'),4)
c.put(0x800D23B0,hres,4);c.put(hres,0x2000,4);c.put(hres+16,224,4)
c.put(rel+12,hres,4);c.put(rel+16,224,4);c.put(rel+20,1,4)
hsites=((0xF38,-28,0),(0x10A2,-28,0),(0x120A,-28,0),(0x12AE,-28,0),(0x13A8,-28,0),(0x1760,-884,0),(0x1E00,-28,0),
        (0x207C,-68,1),(0x2674,-92,1),(0x2854,-56,0),(0x288C,-56,1),(0x2F80,-12,0))
hcases=0
for row,col in((100,200),(5,10),(200,40),(17,3)):
 c.put(hres+4,row,4)
 for chans in(0,1,2,3):
  call(c,'native_relation_write',(row,col,3,0),steps=200000);call(c,'native_relation_write',(row,col,chans,1),steps=200000)
  for end,loc,ch in hsites:
   c.put(hloc+loc,col,4)
   want=((1<<(col+ch*16)) if col<16 else 1) if chans&(1<<ch) else 0
   got=call(c,'native_script_relation_test',(hscript,hscript+end,hloc,0x5A5A),steps=400000)
   assert got==want,(row,col,chans,hex(end),hex(got),hex(want));hcases+=1
  eq=call(c,'native_script_relation_test',(hscript,hscript+0x2EFE,hloc,7),steps=400000)
  assert eq==(0 if chans else 1),(row,col,chans,eq);hcases+=1
 call(c,'native_relation_write',(row,col,3,0),steps=200000)
assert call(c,'native_script_relation_test',(hscript,hscript+0x1000,hloc,0x5A5A),steps=400000)==0x5A5A
c.put(0x8008FD8C,8,1);assert call(c,'native_script_relation_test',(hscript,hscript+0xF38,hloc,0x5A5A),steps=400000)==0x5A5A
c.put(0x8008FD8C,224,1);c.put(hscript+0xF32,0xFFFF,2);assert call(c,'native_script_relation_test',(hscript,hscript+0xF38,hloc,0x5A5A),steps=400000)==0x5A5A
# HEIST: init loop bound widened (same bytes as RAPTOR's) and the per-participant shadow list.
hi=[]
for mode,n in((0,224),(0,100),(0,8),(9,224)):
 c=setup(n=n);c.put(0x80410042,mode,1)
 for i in range(0,len(himg),4):c.put(hscript+i,int.from_bytes(himg[i:i+4],'big'),4)
 c.put(0x800D23B0,hres,4);c.put(hres,0x2000,4);c.put(hres+16,n,4)
 call(c,'native_prepare_war_script',(hscript,));hi.append((mode,n,c.get(hscript+0x76,2)))
assert hi==[(0,224,224),(0,100,100),(0,8,16),(9,224,16)],hi
def hoff(mode,off):
 c=setup(n=224);c.put(0x80410042,mode,1);return call(c,'native_war_shadow_offset',(off,))
ho=[hoff(0,o) for o in(0x5DC,0xE1C,0x21CC,0x220C,0x224C,0x228C,0x22CC,0x21C8,0x2238,0x1F20,0xEF0)]
assert ho==[1,1,1,1,1,1,1,0,0,0,0],ho
assert hoff(9,0x21CC)==0 and hoff(9,0x2238)==1
# HEIST: participants 0..15 record their team's base; bots 16+ spawn at their team's base points.
hsp=S['conker_native_heist_spawn']
c=setup(n=224);c.put(0x8008FD8C,224,1);c.put(0x80410042,0,1)
tab=0x80620000;bases=((7051,-43,-223),(-8053,6,-168),(1952,16,4698),(-2650,-17,-5047))
pts=list(bases)+[(250,742,1798),(-2220,1668,466),(1587,1671,-642),(-866,741,-1952),(6934,-44,-88),(6920,-43,-353),(-7924,7,-288),(-7892,7,-49),(1965,16,4835),(-2623,-17,-5218)]
c.put(0x800D2128,len(pts),4);c.put(0x800D212C,tab,4)
for k,(x,y,z) in enumerate(pts):c.put(tab+k*24,x&0xFFFF,2);c.put(tab+k*24+2,y&0xFFFF,2);c.put(tab+k*24+4,z&0xFFFF,2)
pos=0x80630000
def hspawn(idx,team,p):
 a=pool+idx*812;c.put(a+0x128,team,1);c.put(pos,p[0]&0xFFFF,2);c.put(pos+2,p[1]&0xFFFF,2);c.put(pos+4,p[2]&0xFFFF,2)
 call(c,'native_war_spawn',(a,pos),steps=400000);s16=lambda v:v-65536 if v&0x8000 else v
 return s16(c.get(pos,2)),s16(c.get(pos+2,2)),s16(c.get(pos+4,2))
assert hspawn(2,1,(1952,16,4698))==(1952,16,4698)      # team 1's retail participant spawns at the north base
near=lambda q,b:abs(q[0]-b[0])<700 and abs(q[2]-b[2])<700
for idx in range(16,60):
 q=hspawn(idx,1,(0,0,0));assert near(q,bases[2]),(idx,q)  # team 1 bots -> north base, learned
 q=hspawn(idx+100,3,(0,0,0));assert near(q,bases[3]),(idx,q)  # team 3 unseen -> point 3 (south)
assert c.get(hsp+32+4,4)==2 and c.get(hsp+16,4)>=88
groups['heist_mode']=dict(relation_cases=hcases,fallbacks=3,init_loop=hi,shadow_offsets=ho,spawn_bases=True,learned_anchor=2)

# WAR 1.6: participants 16..223 without a weapon point get a class point of their team's base.
def classes(mode,n=224,p0=12):
 c=setup(n=n);c.put(0x80410042,mode,1);c.put(res+0xEA4,25,4)
 table=[9,33,2222,34,20,57,35,22,21,21,36,36,9,33,2222,34,20,57,35,32,32,32,32,32,32]
 for j,v in enumerate(table):c.put(res+0x1174+j*4,v,4)
 for i in range(16):c.put(res+0xEB0+i*4,0xFFFFFFFF,4)
 c.put(res+0xEB0,p0,4)
 wb=S['conker_native_word_banks'];c.put(wb+12,res,4)
 for i in range(224):
  a=pool+i*812;c.put(a+0x127,i,1);c.put(a+0x128,0 if i<112 else 1,1)
  c.put(wb+40+26*896+i*4,0xFFFFFFFF if i>=16 else 0,4)
 c.put(wb+40+26*896+40*4,5,4)   # participant 40 already holds point 5
 call(c,'native_war_assign_classes',steps=2000000)
 return [c.get(wb+40+26*896+i*4,4) for i in (20,26,40,130,223)],c.get(S['conker_native_vectors']+48+20*4,4)
got,flag=classes(9)
assert got==[[12,13,15,16,17,18,11][20%7],[12,13,15,16,17,18,11][26%7],5,[0,1,3,4,5,6,10][130%7],[0,1,3,4,5,6,10][223%7]] and flag==1,(got,flag)
got2,_=classes(9,p0=5)   # participant 0 (team 0) holds point 5: team 0 uses base 0..10
assert got2[0]==[0,1,3,4,5,6,10][20%7] and got2[3]==[12,13,15,16,17,18,11][130%7],got2
assert classes(2)[0][0]==0xFFFFFFFF and classes(9,n=16)[0][0]==0xFFFFFFFF
groups['war_classes']=dict(team0_base_b=got,team0_base_a=got2,raptor_and_16_untouched=True)
# WAR 1.7: scores/deaths of participants >= 16 live in conker_native_war_scores (WAR only).
wbank=S['conker_native_war_scores'];desc=0x80410000
def score_read(mode,i):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(wbank+2*i,7,2);c.put(desc+0x46+2*i,0x123,2)
 c.r=[0]*32;c.r[29]=SP;c.r[25]=desc;c.r[13]=2*i;c.r[2]=desc+2*i
 c.run(S['.L151E6200'],S['.L151E6204'],max_steps=40);return c.r[4]
def death_read(mode,i):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(wbank+448+2*i,3,2);c.put(0x800E0AD0+2*i,0x55,2)
 c.r=[0]*32;c.r[29]=SP;c.r[20]=2*i;c.r[2]=0x800E0AD0+2*i
 c.run(S['.L151E592C'],S['.L151E5930'],max_steps=40);return c.r[24]
sres=[score_read(9,100),score_read(10,223),score_read(9,5),score_read(2,100),score_read(0,100)]
dres=[death_read(9,100),death_read(9,5),death_read(2,100),death_read(0,150)]
assert sres==[7,7,0x123,0x123,7] and dres==[3,0x55,0x55,3],(sres,dres)   # HEIST 1.0: mode 0 uses the bank too
c=setup(n=224)
for k in range(0,896,4):c.put(wbank+k,0xFFFFFFFF,4)
c.r=[0]*32;c.r[29]=SP;c.run(S['.L151E2954'],S['.L151E2958'],max_steps=2000)
assert all(c.get(wbank+k,4)==0 for k in range(0,896,4))
def hud_read(mode,i):
 c=setup(n=224);c.put(0x80410042,mode,1);c.put(wbank+2*i,7,2);c.put(desc+0x46+2*i,0x123,2)
 c.r=[0]*32;c.r[29]=SP;c.r[4]=desc+2*i
 c.run(S['.L151EA004'],S['.L151EA008'],max_steps=60);return c.r[3],c.r[4]
hres=[hud_read(9,100),hud_read(10,223),hud_read(9,5),hud_read(2,100),hud_read(0,200)]
assert [h[0] for h in hres]==[7,7,0x123,0x123,7] and all(h[1]==desc+2*i for h,i in zip(hres,(100,223,5,100,200))),hres
groups['war_scores']=dict(score_reads=sres,death_reads=dres,hud_team_sum_reads=[h[0] for h in hres],cleared_at_match_start=True)
# WAR 1.9: a projectile payload in the mod's memory (above 8 MB) accepts the 253-actor descriptor.
rc=[]
for base in (0x80600000,0x81300000):
 c=setup(n=224);words=0x80700400
 for k,v in enumerate((0xFFFFFFFE,0xFFFFFFFF,0x00010000,0xFFFFFFFF,0,0,0,0x1FFFFFFF)):c.put(words+4*k,v,4)
 c.put(base+204,0xFFFFFFFE,4)
 ok=call(c,'native_ray_filter_commit',(base,words,208,204),steps=200000)
 d=c.get(base+204,4)
 rc.append((ok,d==base+208,c.get(base+208,4),call(c,'native_ray_filter_query',(d,0),steps=20000),call(c,'native_ray_filter_query',(d,1),steps=20000),call(c,'native_ray_filter_query',(d,80),steps=20000)))
assert rc==[(1,True,0x50323533,0,2,1<<16)]*2,rc
c=setup(n=224);c.put(0x81300000+204,0x12345678,4)
assert call(c,'native_ray_filter_commit',(0x81300000,words,208,204),steps=200000)==0
diag=S['conker_native_ray_commit_diag'];assert c.get(diag+8,4)==1 and c.get(diag+20,4)==1 and c.get(diag+24,4)==0x81300000
# WAR 1.10: run the real commit sites of both projectile constructors. The payload
# pointer (ctor1 frame+0x78, ctor2 frame+0x80) and ctor2's extra bytes (frame+0x230)
# live past the grown descriptor; 1.9 read mask words there and never committed.
sites=[]
want=(0xFFFFFFFE,0xFFFFFFFF,0x00010000,0xFFFFFFFF,0,0,0,0x1FFFFFFF)
for pc,data,local,field,tailslot,extra in((0x151C0CC8,0x78,0x44,0xCC,None,None),(0x151C26A0,0x80,0x50,0xAC,0x230,0x1A)):
 c=setup(n=224);payload=0x81300000;sp=SP-0x400
 for k,v in enumerate(want):c.put(sp+local+4*k,v,4)
 c.put(sp+data,payload,4);c.put(payload+field,want[0],4)
 if tailslot:c.put(sp+tailslot,extra,4)
 tail=208 if tailslot is None else extra+176;aligned=(tail+3)&~3
 c.r=[0]*32;c.r[29]=sp
 c.run(S[f'conker_ray_pipeline_site_{pc:08X}'],S[f'conker_ray_pipeline_end_{pc:08X}']-4,max_steps=200000)
 spok=c.r[29]==sp;d=c.get(payload+field,4)
 sites.append((spok,d==payload+aligned,c.get(d,4)==0x50323533,call(c,'native_ray_filter_query',(d,0),steps=20000),call(c,'native_ray_filter_query',(d,1),steps=20000),call(c,'native_ray_filter_query',(d,80),steps=20000)))
assert sites==[(True,True,True,0,2,1<<16)]*2,sites
groups['war_ray_commit']=dict(commits=rc,mismatch_rejected=True,constructor_sites=sites)
# WAR 1.11 probe WPN1: both constructor entries count shots by the owner's hand weapon.
wp=S['conker_native_war_weapon_shots']
c=setup(n=224);owner=pool+100*812;stp=0x80650000;c.put(owner+0x31C,stp,4);c.put(stp+0x78,0x16,1)
c.r=[0]*32;c.r[29]=SP;c.r[4]=owner;c.run(S['.L151C0698'],S['.L151C069C'],max_steps=300)
c.r=[0]*32;c.r[29]=SP;c.put(SP+0x30,owner,4);c.run(S['.L151C229C'],S['.L151C22A0'],max_steps=300)
c.r=[0]*32;c.r[29]=SP;c.put(SP+0x30,0,4);c.run(S['.L151C229C'],S['.L151C22A0'],max_steps=300)
wpn=(c.get(wp,4),c.get(wp+8+0x16*4,4),c.get(wp+268+0x16*4,4),c.get(wp+268+256,4))
assert wpn==(0x57504E31,1,1,1),wpn
groups['war_ray_commit']['weapon_shots_probe']=True


# 1.32: TANK (16 rows + 7 extras) also grows to 224 participant rows (func_15017114 tables, heap halt).
srow={}
for mode in (1,8):
 c=setup(n=224);c.put(0x80410042,mode,1);c.r[2]=7*48;c.r[3]=16*48;c.r[29]=SP
 c.run(S['conker_roster64_site_15016A28'],S['conker_roster64_end_15016A28']);srow[mode]=c.r[4]//48
assert srow=={1:231,8:23},srow
groups['tank_spawn_rows']=dict(tank224_rows=srow[1],other_mode_rows=srow[8])
# Real spawn transformation16+12 to224+12, preserving map rows and uniqueIDs.
c=setup();p=0x80480000;c.r[2]=12*48;c.r[3]=16*48;c.r[29]=SP
c.run(S['conker_roster64_site_15016A28'],S['conker_roster64_end_15016A28']);assert c.r[4]==236*48
c.put(0x800D20FC,p,4);c.put(0x800D2101,16,1)
original=bytes((i*37+j*11)&255 for i in range(28)for j in range(48))
for j,v in enumerate(original):c.put(p+j,v,1)
for i in range(28):c.put(p+i*48+0x28,i+1,1)
guard(c,p+236*48,0xC0FFEE01);c.r[15]=16;c.r[24]=12
c.run(S['conker_roster64_site_15016ACC'],S['conker_roster64_end_15016ACC'],max_steps=200000)
assert c.r[25]==236 and c.get(0x800D2101,1)==224 and c.get(p+236*48,4)==0xC0FFEE01
for i in range(12):assert bytes(c.get(p+(224+i)*48+j,1)for j in range(48))==bytes((i0 if j!=0x28 else 17+i)for j,i0 in enumerate(original[(16+i)*48:(17+i)*48]))
import native_actor_pool_support as original_actor
counter_fixes={int(row['pc'],16)for row in signed['accesses']if row['opcode']==32}
class Tagger(Model):
 def word(self,pc):
  if 0x15000000<=pc<0x15200000:
   key=f'.L{pc:08X}'
   w=original_actor.word(pc)
   if pc in counter_fixes:w=(w&0x03FFFFFF)|(36<<26)
   return w
  return super().word(pc)
tag=Tagger(raw);tag.mem=c.mem.copy();tag.hi=tag.lo=0;tag.allowed=c.allowed
tag.put(0x800D2100,236,1);tag.r[16]=0x800D20FC;tag.r[29]=SP
# Tag allocation stays original, using real table bytes. Calls to the lookup
# are run as guest code rather than native callbacks.
tag.run(0x15017074,0x150170DC,max_steps=60000000) # O(rows^3) retail search: ~20M steps for236 rows
tags=[tag.get(p+i*48+0x28,1)for i in range(236)]
assert tags==list(range(1,17))+list(range(29,237))+list(range(17,29))
assert len(set(tags))==236
groups['spawn_rows_and_identity_allocation']=dict(participants=224,total_rows=236,unique_identities=236,canary=True)

# Participant arrays and channels cross every32-bit boundary up to127.
c=setup();cases=0
for off in(*range(0x1C,0x59D,64),0x1574,0xDDC,0xE64,0xEB0,0x1EE4,0x2518,0x2558,*range(0x2110,0x2311,64),0xFF0):
 for index in(0,15,16,31,32,63,64,95,96,127,128,159,160,191,192,223):
  value=0x12340000+off+index
  call(c,'vector_vm_store',(res+off,index,value,0));assert call(c,'vector_vm_read',(res+off,index))==value,(hex(off),index)
  cases+=1
groups['participant_vm_banks']=cases
c=setup();call(c,'finalize_native_ai_banks',steps=3000000)
candidate=S['conker_native_candidates'];ids=candidate+40;weights=ids+224*224*4
for row in(0,15,16,63,64,127,128,178,179,223):
 for col in(16,63,64,95,96,127,128,191,192,223):
  assert c.get(ids+(row*224+col)*4,4)==0xFFFFFFFF
  assert c.get(weights+(row*224+col)*4,4)==0
c.r[29]=SP;c.run(S['.L1508A220'],S['.L1508A228'],max_steps=12)
assert c.r[11]==ids and c.r[9]==weights
for row in(0,64,127,128,223):
 c.r[9]=row;c.run(S['.L1508BA30'],S['.L1508BA48'],max_steps=24);assert c.r[17]==S['conker_native_rankings']+40+row*224
call(c,'begin_native_ranking');assert c.get(S['conker_native_rankings']+40+224*224-1,1)==0
for off in(0x1705,0x1715,0x1725,0x1735):
 call(c,'input_store_effective',(res+off+223,128,off));assert call(c,'input_read_effective',(res+off+223,off))==0xFFFFFF80
for off in(0x17A8,0x17E8,0x1828,0x1868):
 call(c,'native_float_store',(res+off+223*4,0xC1234567,off));assert call(c,'native_float_read',(res+off+223*4,off))==0xC1234567
# Execute the candidate cursor increment, equality check, reset and stride.
for participant_count in (64, 127, 128, 223, 224):
 for current in (participant_count - 2, participant_count - 1):
  c.r[29] = SP
  c.r[2] = res
  c.put(0x800D23B0, res, 4)
  c.put(res + 0x10, participant_count, 4)
  c.put(res + 0x1704, current, 1)
  c.run(S['.L1508A210'], S['.L1508A268'], max_steps=80)
  expected = (current + 1) % participant_count
  assert c.get(res + 0x1704, 1) == expected
  assert c.r[3] == expected and c.r[10] == expected * 224
groups['candidate_cursor_wrap_and_stride_224']=10
groups['candidate_ranking_float_and_signed_input_224']=True
call(c,'reset_native_relations');cases=0
for row in(0,16,63,64,127,128,178,179,223):
 for col in(0,15,16,31,32,63,64,95,96,127,128,159,160,191,192,223):
  for channel in(1,2):
   call(c,'native_relation_write',(row,col,channel,1));v=call(c,'native_relation_query',(row,col,channel));assert v
   call(c,'native_relation_write',(row,col,channel,0));assert not call(c,'native_relation_query',(row,col,channel));cases+=1
groups['relation_channel_cases']=cases
call(c,'native_relation_write',(223,223,2,1));call(c,'native_relation_copy',(223,222));assert call(c,'native_relation_query',(222,223,2))==2

# Audited bytecode map remaps and relationship AND/EQ use all eight row words.
import native_script_links_support as links_support,native_script_relations_support as relations_support
script=res-0x4AE0
for at,value,size in((0,0x10BE,2),(8,0x49BA,2),(10,0x4AE0,2),(0x20,0x801B0000,4),(0x24,0x1C,2)):c.put(script+at,value,size)
for off,hexbytes,operand,value in links_support.PATCHES:
 for j,v in enumerate(bytes.fromhex(hexbytes)):c.put(script+off+j,v,1)
assert call(c,'native_prepare_raptor_script',(script,))==1
assert c.get(script+0x76,2)==224 and c.get(script+0x43E,2)==0x2014+208 and c.get(script+0x496,2)==0x2011+208
c.put(res+4,223,4);local=0x80D7FEC0;checks,equality=relations_support.audit()
for off,end,hexbytes,slot,channel in checks:
 for j,v in enumerate(hexbytes):c.put(script+off+j,v,1)
 c.put(local+slot,223,4);call(c,'native_relation_write',(223,223,1<<channel,1))
 assert call(c,'native_script_relation_test',(script,script+end,local,0))!=0,(hex(off),channel)
for j,v in enumerate(equality[2]):c.put(script+equality[0]+j,v,1)
assert call(c,'native_script_relation_test',(script,script+equality[1],local,1))==0
call(c,'native_relation_write',(223,223,3,0));assert call(c,'native_script_relation_test',(script,script+equality[1],local,0))==1
groups['script_remap_and_high_relation_tests']=11

# Every audited AND site uses the real relocated operand stack. Cover the
# banks either side of a word boundary and the exact safe frame limits.
decisions=0
for frame in (0x80C80248,0x80D7FEC0,0x80D7FFFC):
 for row,col in ((0,16),(25,31),(63,32),(64,63),(102,64),(123,96),(127,127),(178,191),(200,160),(223,223)):
  c.put(res+4,row,4)
  for off,end,code,slot,channel in checks:
   c.put(frame+slot,col,4)
   call(c,'native_relation_write',(row,col,3,0))
   call(c,'native_relation_write',(row,col,1<<(1-channel),1))
   assert call(c,'native_script_relation_test',(script,script+end,frame,1))==0
   call(c,'native_relation_write',(row,col,1<<channel,1))
   assert call(c,'native_script_relation_test',(script,script+end,frame,0))==1
   decisions+=2
off,end,code,slot,channel=checks[0]
for frame in (0x800D505C,0x80C80244,0x80D7FEC2,0x80D80000):
 assert call(c,'native_script_relation_test',(script,script+end,frame,0xDEAD))==0xDEAD
groups['real_vm_stack_relation_cases']=dict(decisions=decisions,rejected_frames=4)


# Masks: seven participant words / eight actor words, including top253 cutoff.
maskcases=0
call(c,'native_status_clear',(0,));call(c,'native_active_clear')
call(c,'native_active_initialize',(0xFFFF,))
for i in range(224):
 assert call(c,'native_active_query',(i,))==1<<(i&31)
 call(c,'native_status_update',(0,i,1));assert call(c,'native_status_word',(0,i))&(1<<(i&31));maskcases+=1
for name in('native_render_clear','native_contact_clear'):call(c,name)
for i in range(253):
 call(c,'native_render_set',(i,));assert call(c,'native_render_word',(i,))&(1<<(i&31))
 call(c,'native_contact_set',(i,0x800CC268,0));assert call(c,'native_contact_word',(i,0))&(1<<(i&31));maskcases+=1
assert not call(c,'native_active_query',(224,)) and not call(c,'native_render_word',(253,)) and not call(c,'native_contact_word',(253,0))
assert call(c,'native_contact_word',(223,1))==0 and call(c,'native_contact_word',(224,1))==0x1FFFFFFF # all224 participants eliminated
call(c,'native_status_clear',(0,));assert call(c,'native_contact_word',(223,1))==0xFFFFFFFF
groups['mask_boundary_cases']=maskcases

# Descriptor copies all eight words; caller extras survive, no write beyond36.
c=setup();d=0x80540000;source=0x80541000;payload=0x80542000;tests=0
call(c,'native_ray_producer_init',(source,));want=[0xFFFFFFFF]*7+[0x1FFFFFFF]
assert[c.get(source+i*4,4)for i in range(8)]==want
for i in(0,31,32,63,64,95,96,127,128,156,160,191,192,223,224,252):
 call(c,'native_ray_producer_clear',(source,i));want[i>>5]&=~(1<<(i&31))
call(c,'native_ray_filter_capture',(d,source,want[0]));assert[c.get(d+i*4,4)for i in range(8)]==want
for field,tail in((0xCC,208),(0xAC,193),(0xAC,260)):
 for j in range(tail):c.put(payload+j,(j*11)&255,1)
 c.put(payload+field,want[0],4);before=bytes(c.get(payload+j,1)for j in range(tail));aligned=(tail+3)&~3
 guard(c,payload+aligned+36,0xCAFEF00D);assert call(c,'native_ray_filter_commit',(payload,d,tail,field))==1
 descriptor=c.get(payload+field,4);assert descriptor==payload+aligned and c.get(descriptor,4)==0x50323533
 assert c.get(payload+aligned+36,4)==0xCAFEF00D
 for j in range(tail):
  if not field<=j<field+4:assert c.get(payload+j,1)==before[j]
 for index in range(253):assert bool(call(c,'native_ray_filter_query',(descriptor,index)))==bool(want[index>>5]&(1<<(index&31)));tests+=1
 assert call(c,'native_ray_filter_query',(descriptor,253))==0
groups['ray_payload_and_filter_queries']=tests

# Identity resolver reaches all253 slots, with zero-kind sentinel not accepted.
c=setup();tags=[(i*37)%253+1 for i in range(253)]
for i,t in enumerate(tags):c.put(pool+i*812,1,4);c.put(pool+i*812+0x3B,t,1)
c.put(pool+253*812,0,4);c.put(pool+253*812+0x3B,254,1)
for i,t in enumerate(tags):
 assert call(c,'func_15083E90',(t,))==pool+i*812,i
 assert call(c,'func_15083FB0',(t,))==i,i
assert call(c,'func_15083E90',(254,))==0
assert len(set(tags))==253
groups['actor_identity_search_cases']=506

# Pickup uses unique tags, even where they exceed127 or contain map gaps.
o=0x80460000;c=setup();tags=list(range(1,17))+list(range(29,237));c.put(res+0xEA4,10,4)
for i in range(10):c.put(res+0xEF0+i*4,0x3006+i if i<8 else 0x3004+i-8,4);c.put(res+0x1174+i*4,(0x41 if i%2 else 0x3F)if i<8 else 0x8AE,4)
for i,t in enumerate(tags):c.put(pool+i*812,1 if i<179 else 31,4);c.put(pool+i*812+0x127,i,1);c.put(pool+i*812+0x3B,t,1)
for i,t in enumerate(tags):
 for point in(0,7,8,9):
  c.put(o+0x72,point+6 if point<8 else point-8+4,1);c.put(o+0x54,0x6A if point<8 else 0x6E,2)
  c.r=[0]*32;c.r[16]=pool+i*812;c.r[17]=o;c.r[29]=SP
  c.run(S['.L1511E534'],S['.L1511E544'],max_steps=8);assert c.get(o+0x80,4)==t
  c.r[2]=o;c.run(S['.L1508E480'],S['.L1508E494'],max_steps=20000);assert c.r[17]==i,(i,t,c.r[17])
groups['pickup_producer_consumer_cases']=896

# Actual area candidate scan covers253, independently of geometry/health logic.
class Reached(Exception):pass
class Scan(Model):
 def word(self,pc):
  if pc==S['.L1505CA54']:raise Reached()
  return super().word(pc)
for target in(None,0,24,25,63,64,101,102,126,127,128,156,157,200,223,224,252):
 c=Scan(raw);c.hi=c.lo=0;c.allowed=[(0x80000000,0x80800000),(pool,pool+254*812),(S['conker_native_war_attack_stages'],S['conker_native_war_attack_stages']+72)];c.r[29]=SP;c.r[20]=pool+812;c.r[19]=1
 c.put(SP+0x184,0,4)
 if target is not None:c.put(pool+target*812,31,4);c.put(pool+target*812+0x1CA,6,1)
 c.run(S['.L1505C9E4'],S['.L1505C9E8'],max_steps=2);assert c.r[11]==254;c.put(SP+0x178,254,4);reached=False
 try:c.run(S['.L1505CA30'],S['.L1505CF4C'],max_steps=20000)
 except Reached:reached=True
 rows=[(p-pool)//812 for p,n in c.reads if n==4 and pool<=p<pool+254*812 and(p-pool)%812==0]
 assert reached==(target is not None)and all(i<253 for i in rows)
 if target is None:assert rows==list(range(253))
 else:assert c.r[16]==pool+target*812
groups['area_damage_candidate_scans']=12

# Matrix gap:8064*64 double buffer ends beforeF00000, and restores low count.
c=setup();mp=S['conker_native_matrix_pool'];bases=[0x80E00040,0x80E00040+8064*64+128]
c.put(0x800C3E80,0x80400000,4);c.put(0x800C3E84,0x80408000,4);c.put(0x800C3E7C,500,2)
for selection in(0,1):
 c.put(0x800BE9C0,selection,1);call(c,'redirect_native_matrix_pool',steps=2000000)
 assert[c.get(0x800C3E80+i*4,4)for i in range(2)]==bases and c.get(0x800C3E7C,2)==8064
 assert c.get(0x800C3E88,4)==bases[selection]
c.put(0x8008FD8C,16,1);call(c,'redirect_native_matrix_pool');assert c.get(0x800C3E7C,2)==500
assert 0x80E00000+2*(8064*64+128)==0x80EFC100<0x80F00000
groups['matrix_double_buffer_and_restore']=True

# v13b: dynamic-actor identities above COUNT avoid participant and map tags.
aux_sites={0x1506C700:(24,14,15),0x1507336C:(12,11,3),0x15074478:(10,11,24),0x15083B2C:(8,24,25)}
aux_cases=0
for pc,(dst,idx,ff) in aux_sites.items():
 nxt=S[f'.L{pc+4:08X}']
 for count,index in ((224,224),(224,230),(224,242),(224,243),(224,252),(224,100),(224,0),(16,224),(16,24),(200,200),(200,242)):
  c=setup(n=count);c.r=[0]*32;c.r[29]=SP;c.r[idx]=index;c.r[ff]=0xFF
  c.run(S[f'.L{pc:08X}'],nxt,max_steps=200)
  if count>16 and index>=count:
   want=255-((index-count)%(243-count));assert want>count+12
  else:want=(255-index)&0xFFFFFFFF
  assert c.r[dst]==want,(hex(pc),count,index,c.r[dst],want);aux_cases+=1
tags224={255-((i-224)%19) for i in range(224,253)}
assert not tags224&(set(range(1,17))|set(range(17,29))|set(range(29,237)))
groups['aux_identities_avoid_rows']=dict(sites=sorted(map(hex,aux_sites)),cases=aux_cases,range224=[min(tags224),max(tags224)])

# v13c: the animation interpreter refuses the default data sequence and
# NULL/data handlers instead of jumping to them; it stops that actor's stream.
ag=S['conker_native_anim_guard'];actor=pool+205*812
def anim(stream,table37):
 c=setup();c.r=[0]*32;c.r[29]=SP;c.r[16]=actor
 c.r[17],c.r[18],c.r[19],c.r[20],c.r[21]=0x800D1890,0x800D1891,0x800D1892,0x800D1893,0x80086730
 c.put(0x80086730+37*4,table37,4);c.put(actor+0x218,stream,4);c.put(actor+0x21C,0,2);c.put(actor+0x232,0x22,1)
 c.put(0x800C3E78,205,1);c.put(0x80240000,37,1)
 c.r[2]=stream;c.run(S['.L1507BD04'],S['.L1507BD80'],max_steps=200);return c
c=anim(0x8009A120,0x1507735C)
assert c.get(actor+0x218,4)==0 and c.get(actor+0x21C,2)==1 and c.get(ag+8,4)==1 and c.get(ag+32,4)==205 and c.get(ag+28,4)==0x22
c=anim(0x80240000,0)
assert c.get(actor+0x218,4)==0 and c.get(actor+0x21C,2)==1 and c.get(ag+12,4)==1 and c.get(ag+16,4)==37 and c.get(ag+20,4)==0
groups['animation_interpreter_guard']=dict(default_sequence_stopped=True,null_handler_refused=True,diagnostics='ANG1')

# v13d: unknown hit-reaction types are skipped instead of dispatched.
hg=S['conker_native_hit_guard']
c=setup();c.r=[0]*32;c.r[29]=SP;c.r[2]=253;c.r[16]=pool+211*812;c.put(SP+0x68,pool+193*812,4);c.put(SP+0x67,9,1)
c.run(S['.L1505BD7C'],S['.L1505BDA0'],max_steps=60)
assert c.get(hg+8,4)==1 and c.get(hg+12,4)==253 and c.get(hg+16,4)==pool+193*812 and c.get(hg+20,4)==pool+211*812
c=setup();c.r=[0]*32;c.r[29]=SP;c.r[2]=5;c.r[13]=5*4;c.put(0x80086694+5*4,0x15074394,4)
c.run(S['.L1505BD7C'],S['.L1505BD94'],max_steps=60);assert c.r[25]==0x15074394 and c.get(hg+8,4)==0
groups['hit_reaction_guard']=dict(unknown_type_skipped=253,known_type_dispatched=5,handlers=37)

# Structural frame/length checks accompany executable canary tests above.
expected={0x1502BEE4:0x27BDFDC0,0x1502C038:0x27A5013C,0x1502C0DC:0x27B1013C,0x1502C1A0:0x27BD0240,0x1507A2F8:0x27BDFEE0,0x1507A360:0xAFA4011C,0x1507A364:0x8FA4011C,0x1507A3A8:0x27BD0120,0x150619A8:0x27BDFEA0,0x15061B48:0x27BD0160,0x15081690:0x27BDFDE8,0x15081C1C:0x27BD0218}
for pc,w in expected.items():assert word(pc)==w,(hex(pc),hex(word(pc)),hex(w))
assert word(0x150162C0)==0x3C050003 and word(0x150162C4)==0x34A5227C and 0x3227C==253*812
groups['stack_frame_and_long_memset_words']=len(expected)+2

# Preserve actual55 weapon/wall policies while exercising224 rows and strides.
import check_128_wall_floor,check_128_instant_weapons,check_128_armed_goal,check_128_weapon_navigation,check_128_spawn_points
groups['wall_floor_128']=check_128_wall_floor.verify(Model,raw,S,R)
groups['instant_weapons_128']=check_128_instant_weapons.verify(Model,raw,S)
groups['armed_goal_128']=check_128_armed_goal.verify(Model,raw,S)
groups['weapon_navigation_128']=check_128_weapon_navigation.verify(Model,raw,S,R)
groups['spawn_points_128']=check_128_spawn_points.verify(Model,raw,S)

# 1.37: power-up toucher state guards in func_1508DC24 (crash read of N64 0x12B).
pg=[]
for st,stop_ok in ((3,'.L1508E5E4'),(0x80650000,'.L1508E5E4')):
 c=setup(n=224);c.r=[0]*32;c.r[29]=SP;c.r[11]=st;c.r[25]=0x258
 c.run(S['.L1508E5E0'],S[stop_ok],max_steps=40);pg.append(c.get(0x80650000+0x12C,2) if st==0x80650000 else 'skip')
assert pg==['skip',0x258],pg
for st,stop in ((3,'.L1508E668'),(0x80650000,'.L1508E62C')):
 c=setup(n=224);c.r=[0]*32;c.r[29]=SP;c.r[2]=st;c.put(0x80650000+0x128,7,1)
 c.run(S['.L1508E628'],S[stop],max_steps=40)
 if st!=3:assert c.r[4]==7
groups['tank_powerup_guard']=dict(bad_state_skipped=True,good_state_written=True)
# 1.39: shell cap in func_1506C460 (0x1506C4B4): TANK > 16 -> 20 live shells, else the retail 5.
shc=[]
for mode,n,v1 in ((1,224,10),(1,224,19),(1,224,20),(1,16,6),(2,224,10)):
 c=setup(n=n);c.put(0x80410042,mode,1);c.r=[0]*32;c.r[29]=SP;c.r[3]=v1
 c.run(S['.L1506C4B4'],S['.L1506C4B8'],max_steps=40);shc.append(c.r[1])
assert shc==[1,1,0,0,0],shc
groups['tank_shell_cap']=dict(tank224=20,others=5)
# 1.40: the level loop does not free the display lists that live outside the heap.
for off,stop in ((0x800BE9C8,'.L15018868'),):
 c=setup(n=224);c.put(off,0x80800000,4);c.r=[0]*32;c.r[29]=SP
 c.run(S['.L15018860'],S[stop],max_steps=40)
c=setup(n=224);c.put(0x800BE9CC,0x80880000,4);c.r=[0]*32;c.r[29]=SP;c.run(S['.L1501886C'],S['.L15018874'],max_steps=40)
groups['dl_not_freed']=dict(outside_heap_skipped=True)
# 1.41: tanks of the same team do not push each other (func_1505D6F0 skips func_1505D408).
def push_reaches(mode,n,pa,pb,stop):
 d=setup(n=n);d.put(0x80410042,mode,1);a=pool+10*812;b=pool+11*812;d.put(a+0x127,pa,1);d.put(b+0x127,pb,1)
 d.r=[0]*32;d.r[29]=SP;d.r[18]=a;d.r[16]=b
 try:return d.run(S['.L1505D9AC'],S[stop],max_steps=40) is not None
 except AssertionError:return False
pw={}
for key,(mode,n,pa,pb) in dict(ally=(1,224,20,24),enemy=(1,224,20,21),raptor=(2,224,20,24),not_participant=(1,224,20,255),small=(1,4,0,0)).items():
 skip=push_reaches(mode,n,pa,pb,'.L1505D9C8');push=push_reaches(mode,n,pa,pb,'.Ltankpush1505D9AC')
 assert skip!=push,(key,skip,push)
 pw[key]='skip' if skip else 'push'
assert pw==dict(ally='skip',enemy='push',raptor='push',not_participant='push',small='push'),pw
groups['tank_ally_pass']=pw
# 1.45: the wall guard also takes TANK (mode 1) and tank actors (kind 30).
wa={}
for key,(mode,kind) in dict(tank30=(1,30),tank1=(1,1),raptor30=(2,30),raptor1=(2,1),war30=(9,30)).items():
 c=setup(n=224);c.put(0x80410042,mode,1);a=pool+20*812;c.put(a,kind,4);c.put(a+0x127,20,1);c.put(a+0x1CA,100,1)
 wa[key]=call(c,'native_wall_actor',(a,),steps=400000)
assert wa==dict(tank30=20,tank1=20,raptor30=224,raptor1=20,war30=224),wa
groups['tank_walls']=wa
# 1.47: TMV1 probe after the first floor query of func_15058898 (s0 = actor, floor at sp+0x7C).
def fbits2(v):return struct.unpack('>I',struct.pack('>f',v))[0]
c=setup(n=224);c.put(0x80410042,1,1);a=pool+3*812;c.put(a,30,4);c.put(a+0x18,fbits2(10.0),4)
c.r=[0]*32;c.r[29]=SP;c.r[16]=a;c.r[2]=0x1234;c.put(SP+0x7C,fbits2(200.0),4)
c.run(S['.L15058A20'],S['native_tank_move_probe'],max_steps=20)
assert c.r[4]==a and c.r[5]==SP-24+0x94==SP+0x7C,(hex(c.r[4]),hex(c.r[5]))
call(c,'native_tank_move_probe',(a,SP+0x7C),steps=200000)
tm=[c.get(S['conker_native_tank_move']+4*k,4) for k in range(10)]
assert tm[3]==1 and tm[5]==1 and tm[8]==190 and tm[9]==3,tm
groups['tank_move_probe']=dict(call_reached=True,rise=tm[8])
# 1.48: tank targets within 150 units of height; a target far above with no other seen enemy is dropped.
def fb3(v):return struct.unpack('>I',struct.pack('>f',v))[0]
def tnt_case(see21):
 c=setup(n=224);c.put(0x80410042,1,1);c.put(0x800BE9E4,2,4)
 call(c,'reset_native_word_banks',steps=400000);call(c,'vector_vm_read',(res+0x11C,0),steps=400000);call(c,'reset_native_relations')
 for i,x,y in ((20,0.0,0.0),(21,1000.0,0.0),(25,300.0,300.0)):
  c.put(pool+i*812+0x1CA,100,1);c.put(S['conker_native_roster']+i,254,1);c.put(pool+i*812+0x14,fb3(x),4);c.put(pool+i*812+0x18,fb3(y),4);c.put(pool+i*812+0x1C,fb3(0.0),4)
 call(c,'vector_vm_store',(res+0x11C,20,25,0),steps=400000)
 call(c,'native_relation_write',(20,25,1,1))
 if see21:call(c,'native_relation_write',(20,21,1,1))
 c.put(S['conker_native_tank_nearest']+20,0,4)
 call(c,'native_tank_frame',steps=3000000);call(c,'native_tank_frame',steps=3000000)
 return call(c,'vector_vm_read',(res+0x11C,20),steps=400000)
th=(tnt_case(1),tnt_case(0))
assert th==(21,0xFFFFFFFF),th   # 25 is nearer but 300 units up
groups['tank_target_height']=dict(level_enemy_taken=th[0]==21,high_target_dropped=True)
# 1.48: tank wall guard before the floor store of func_15058898.
c=setup(n=224);c.put(0x80410042,1,1);a=pool+30*812;fp=SP+0x7C
c.put(a,30,4);c.put(a+0x14,fb3(0.0),4);c.put(a+0x18,fb3(0.0),4);c.put(a+0x1C,fb3(0.0),4);c.put(a+0x180,fb3(0.0),4);c.put(a+0x188,0x1111,4)
c.put(fp,fb3(10.0),4);call(c,'native_tank_floor_guard',(a,fp),steps=400000)
c.put(a+0x14,fb3(20.0),4);c.put(a+0x188,0x2222,4);c.put(fp,fb3(200.0),4);call(c,'native_tank_floor_guard',(a,fp),steps=400000)
blocked=(c.get(a+0x14,4)==fb3(0.0),c.get(fp,4)==fb3(0.0),c.get(a+0x188,4)==0x1111)
c.put(a+0x14,fb3(20.0),4);c.put(fp,fb3(30.0),4);call(c,'native_tank_floor_guard',(a,fp),steps=400000)
ramp=(c.get(a+0x14,4)==fb3(20.0),c.get(fp,4)==fb3(30.0))
tw=[c.get(S['conker_native_tank_wall']+4*k,4) for k in range(7)]
assert blocked==(True,True,True) and ramp==(True,True) and tw[3]==1 and tw[4]==2 and tw[6]==200,(blocked,ramp,tw)
c=setup(n=224);c.put(0x80410042,1,1);c.r=[0]*32;c.r[29]=SP;c.r[16]=a
c.run(S['.L15058E8C'],S['native_tank_floor_guard'],max_steps=20);assert c.r[4]==a and c.r[5]==SP+0x7C,(hex(c.r[4]),hex(c.r[5]))
groups['tank_wall_guard']=dict(climb_blocked=True,ramp_kept=True,hook_args=True)
# 1.49/1.50: WAR to 200 team kills. A team's kills = its players' kill scores (descriptor+0x46+2i for i<16,
# conker_native_war_scores[i] from 16); team = actor+0x128 (the 0x800E0C00 table only covers 16).
WS=S['conker_native_war_scores']
def war_setup(mode,scores):
 c=setup(n=224);c.put(0x80410042,mode,1)
 for i in range(224):c.put(pool+i*812+0x128,1 if i>=112 else 0,1);c.put(0x800E0C00+i,0xFF if i&1 else 0,1)
 for i in range(16):c.put(0x80410046+2*i,0,2)
 for i,d in scores.items():
  if i<16:c.put(0x80410046+2*i,d&0xFFFF,2)
  else:c.put(WS+i*2,d&0xFFFF,2)
 return c
d={0:5,3:-1,20:7,120:100,200:3}
c=war_setup(9,d);r=call(c,'native_war_hud_kills',steps=400000)
hud=(r,c.get(0x800E0AA0,2),c.get(0x800E0AA2,2))
assert hud==(1,12,103),hud   # team 0: 5+7 (the -1 suicide is ignored), team 1: 100+3
c=war_setup(2,d);assert call(c,'native_war_hud_kills',steps=400000)==0
c=war_setup(9,d);below=call(c,'native_war_end_decision',(1,),steps=400000)
d2=dict(d);d2[120]=250
c=war_setup(10,d2);c.put(0x800E0AAA,0x55,1);over=(call(c,'native_war_end_decision',(0,),steps=400000),c.get(0x800E0AAA,1))
c=war_setup(2,d2);other=call(c,'native_war_end_decision',(1,),steps=400000)
assert below==0 and over==(1,1) and other==1,(below,over,other)
c=setup(n=224);c.r=[0]*32;c.r[29]=SP;c.r[2]=1
c.run(S['.L151E5F38'],S['native_war_end_decision'],max_steps=10);assert c.r[4]==1
c=setup(n=224);c.r=[0]*32;c.r[29]=SP
c.run(S['.L151EA03C'],S['native_war_hud_kills'],max_steps=10)
groups['war_kill_goal']=dict(hud=hud[1:],below_goal_not_over=True,goal_winner=over[1],other_modes_retail=True)

# 1.51: actor sound gate after the prologue of func_10010630 (log only, no throttled ids yet).
c=setup(n=224);c.put(0x80410042,2,1);a=pool+7*812;c.put(a,1,4);c.put(a+0x127,7,1);c.put(0x800BE9AC,1234,4)
c.r=[0]*32;c.r[29]=SP;c.r[16]=a;c.put(SP+0x40,0x0000ABCD,4)
c.run(S['.L10010650'],S['native_sound_gate'],max_steps=10);assert c.r[4]==0xABCD and c.r[5]==a,(hex(c.r[4]),hex(c.r[5]))
ok=call(c,'native_sound_gate',(0x2E3,a),steps=200000)
sl=[c.get(S['conker_native_sound_log']+4*k,4) for k in range(8)]
assert ok==1 and sl[2]==1 and sl[6]==1234 and sl[7]==(0x2E3<<16)|(1<<8)|7,[hex(x) for x in sl]
groups['sound_gate']=dict(hook_args=True,logged=True,allowed_without_ids=True)
# 1.52/1.53: pickup voice ids once per 300 frames per player and id (weapon points stay instant).
c=setup(n=224);c.put(0x80410042,9,1);a=pool+7*812;c.put(a,1,4);c.put(a+0x127,7,1);sg=[]
for f,sid in ((5000,688),(5000,1383),(5004,688),(5004,190),(5300,688)):
 c.put(0x800BE9AC,f,4);sg.append(call(c,'native_sound_gate',(sid,a),steps=200000))
c.put(0x80410042,0,1);c.put(0x800BE9AC,6000,4);sg.append(call(c,'native_sound_gate',(1346,a),steps=200000));c.put(0x800BE9AC,6004,4);sg.append(call(c,'native_sound_gate',(1346,a),steps=200000))   # 1.54: HEIST pickup effect
c.put(0x80410042,1,1);c.put(0x800BE9AC,5304,4);sg.append(call(c,'native_sound_gate',(688,a),steps=200000))
assert sg==[1,1,0,1,1,1,0,1],sg   # last: TANK is not throttled
groups['pickup_voice']=dict(sound_gate=sg)
report=dict(result='PASSED',mod_sha256=hashlib.sha256((B/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),groups=groups,callbacks='No gameplay geometry callbacks; raw tag allocation uses original guest instructions',gameplay_verified=False,limitations=['Bounded compiled component fixtures, not full game/RT64/audio simulation','Walls and weapon navigation inherited from128 need224 gameplay regression','No running224 match observed yet'])
(R/'raptor128-compiled-check.json').write_text(json.dumps(report,indent=2),encoding='utf8');print(json.dumps(dict(result=report['result'],sha256=report['mod_sha256'],groups=list(groups)),indent=2))

