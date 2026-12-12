"""Execute compiled menu construction, COUNT, kind initialization and observer64.

Bounded integer fixtures only, not a gameplay emulator. No native callbacks.
"""
from pathlib import Path
import ast,re,struct,json,hashlib
from mips_test_cpu import CPU
import native_roster64_support as support
R=Path(__file__).resolve().parent;B=R/'cbfd-native-source/mods/participant_vectors_roster64/build'
raw=(B/'mod_binary.bin').read_bytes()
S={n:int(v,16) for v,n in re.findall(r'^([0-9a-f]+)\s+[0-9a-f]+\s+[0-9a-f]+\s+\d+\s+(\S+)$',(B/'mod.map').read_text(),re.M)}
node=next(n for n in ast.parse((R/'check_native_render_mask.py').read_text()).body if isinstance(n,ast.ClassDef) and n.name=='RenderCPU')
ns=dict(CPU=CPU,struct=struct);exec(compile(ast.Module(body=[node],type_ignores=[]),'roster_cpu','exec'),ns)
def signed(v):return v-0x100000000 if v&0x80000000 else v
class Model(ns['RenderCPU']):
    def simple(self,w):
        rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63
        if w>>26==0 and fn==0x19:
            v=self.r[rs]*self.r[rt];self.hi=v>>32;self.lo=v&0xFFFFFFFF
        elif w>>26==0 and fn==0x18:   # mult (signed); v13j physics guard (index*812), as in RAPTOR512
            v=(signed(self.r[rs])*signed(self.r[rt]))&0xFFFFFFFFFFFFFFFF;self.hi=v>>32;self.lo=v&0xFFFFFFFF
        elif w>>26==0 and fn==0x1B:   # divu
            a,b=self.r[rs],self.r[rt];assert b;self.lo=(a//b)&0xFFFFFFFF;self.hi=(a%b)&0xFFFFFFFF
        elif w>>26==0 and fn==0x1A:
            a,b=signed(self.r[rs]),signed(self.r[rt]);assert b
            q=(abs(a)//abs(b))*(-1 if (a<0)!=(b<0) else 1)
            self.lo=q&0xFFFFFFFF;self.hi=(a-q*b)&0xFFFFFFFF
        elif w>>26==0 and fn==0x2A:self.r[rd]=int(signed(self.r[rs])<signed(self.r[rt]))
        elif w>>26==0 and fn==0x26:self.r[rd]=self.r[rs]^self.r[rt]
        elif w>>26==14:self.r[rt]=self.r[rs]^(w&65535)
        else:super().simple(w)
def setup():
    c=Model(raw);c.hi=0x11223344;c.lo=0x55667788
    c.r=[0]+[0x12340000+i*64 for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
    c.allowed=[(0x81000000,0x81400000),(0x80000000,0x80800000)]
    c.put(0x8008FDD4,0x80410000,4);c.put(0x80410042,2,1);c.put(0x800E0BB0,2,1)
    return c
def canaries(c):
    p=S['conker_native_byte_tables']
    assert [c.get(p+i,4) for i in (16,84,152,220,304)]==[0x524F3634,0x54453634,0x4B493634,0x52453634,0x454E4436]
for pc,w in support.changes.items():assert struct.unpack_from('>I',raw,S[f'.L{pc:08X}']-0x81000000)[0]==w

# Execute compiled byte flag hook, then the original selector and heap
# initializer. A word store of1 would leave the big-endian flag byte zero.
class HeapInit(Model):
    def word(self,pc):return support.a.word(pc) if 0x10000000<=pc<0x10030000 else super().word(pc)
c=HeapInit(raw);c.allowed=[(0x80000000,0x80800000)];c.r[31]=0xFFFFFFFF
c.put(0x80038080,0x00123456,4)
c.run(S['native_roster_memory8'],0xFFFFFFFF)
assert c.get(0x80038080,4)==0x01123456
c.run(0x10003930,0xFFFFFFFF);c.run(0x10003BD0,0xFFFFFFFF)
assert [c.get(p,4) for p in (0x80038090,0x80038094,0x80038098,0x8003809C)]==[0x807F5000,0x807FE000,0x807F5000,0x807FE000]
assert [c.get(p,4) for p in (0x800380B0,0x800380B4,0x800380B8,0x800380BC)]==[0x800E9D10]*4
assert c.get(0x800E9D18,4)==0x807F5000-0x800E9D10-20
assert [c.get(0x800E9D10+p,4) for p in (0,4,12,16)]==[0]*4

# Real menu from its team-size calculation through all bot roster writes.
menu=[]
for bots in (0,3,4,7,15,31):
    for team in (0,1):
        c=setup();sp=c.r[29]
        for i in range(64):c.put(S['conker_native_roster']+i,255,1)
        c.put(S['conker_native_roster'],0,1);c.put(S['conker_native_teams'],team,1)
        c.put(sp+0x5A,1,2);c.put(sp+0x64,0x80410000,4)
        c.put(sp+0xA0+team,1,1);c.put(sp+0xA0+1-team,0,1)
        c.put(0x8008FDA0,bots,1);c.put(0x8008FDC4,0,1);c.put(0x800E0BB1,1,1)
        c.r[4]=0x800E0BB1;c.r[10]=0x8008FDA0;c.r[11]=S['conker_native_teams'];c.r[13]=sp+0xA0
        c.r[7]=bots;c.r[8]=1;c.r[17]=0;c.r[19]=64;c.r[20]=2;c.r[31]=0
        c.run(S['.L151E1B54'],S['.L151E1E48'],max_steps=20000)
        n=(bots+1)*2;dinos=(n+4)//5;want=(n-dinos,dinos)
        assert tuple(c.get(sp+0xA0+i,1) for i in range(2))==want,(bots,team,want,[c.get(sp+at,1) for at in (0x78,0x79,0xA0,0xA1)],[c.get(S['conker_native_roster64']+at,4) for at in range(0,28,4)])
        assert c.r[16]==n and c.r[29]==sp
        roster=[c.get(S['conker_native_roster']+i,1) for i in range(64)]
        teams=[c.get(S['conker_native_teams']+i,1) for i in range(n)]
        assert roster[:n].count(0)==1 and roster[:n].count(254)==n-1 and roster[n:]==[255]*(64-n)
        assert tuple(teams.count(i) for i in range(2))==want and teams[0]==team
        canaries(c)
        # Execute actual original constructor COUNT path, including guarded bit.
        c.r[11]=S['conker_native_roster'];c.r[6]=0x80084060;c.r[13]=3
        c.run(S['.L151E2BD0'],S['.L151E2C88'],max_steps=20000)
        assert c.get(0x8008FD88,1)==n
        # Initialization uses the real original RAPTOR conditional kind writes.
        c.r[2]=0;c.r[10]=0x80420000;c.r[11]=S['conker_native_roster'];c.r[8]=8;c.r[9]=4
        c.put(0x80420008,7,1)
        c.run(S['.L151E2D20'],S['.L151E2E6C'],max_steps=30000)
        kinds=[c.get(S['conker_native_kind']+i,1) for i in range(64)]
        assert kinds==[11 if c.get(S['conker_native_teams']+i,1)==0 else 7 for i in range(64)]
        canaries(c);menu.append(dict(bots_setting=bots,human_team=team,total=n,cavemen=want[0],raptors=want[1]))

# Wrapper full-register and HI/LO preservation, including no alias at32/64.
wrapper_cases=0
for index in (0,15,16,24,25,31,32,63,64,76,77,0xFFFFFFFF):
    c=setup();c.r[7]=index;before=c.r[:];hi,lo=c.hi,c.lo
    c.run(S['conker_roster64_site_151E2C68'],S['conker_roster64_end_151E2C68'],max_steps=500)
    before[24]=1<<index if index<32 else 0
    assert c.r==before and (c.hi,c.lo)==(hi,lo);wrapper_cases+=1
for mode in (0,1,2,3,4,5,6,7,8,9):
    c=setup();c.put(0x80410042,mode,1);before=c.r[:];hi,lo=c.hi,c.lo
    c.run(S['conker_roster64_site_151E1D14'],S['conker_roster64_end_151E1D14'],max_steps=500)
    before[3]=64 if mode==2 else 8;before[7]=before[29]+0x78
    assert c.r==before and (c.hi,c.lo)==(hi,lo);wrapper_cases+=1

# Execute the retail constructor's actual pointer and state stores, without
# allocator callbacks. The original28-row allocation fails exactly at28;
# the corrected76-row allocation accepts all64 participant writes.
class RetailSpawnStores(Model):
    def word(self,pc):return support.a.word(pc)
spawn_store_cases=[]
for rows in (28,76):
    failed_at=None;visited=[]
    c=RetailSpawnStores(raw);c.hi=0;c.lo=0
    c.r[29]=0x80700000;ptr=0x80480000;state=0x80490000
    c.put(0x800D2104,ptr,4);c.put(0x800D2108,state,4)
    c.allowed=[(ptr,ptr+rows*4),(state,state+rows)]
    for i in range(64):
        c.r[2]=0x80500000+i*16;c.r[16]=i;c.r[17]=i*4
        c.r[18]=0x800D2104;c.r[21]=0x800D2108;c.r[20]=2
        try:
            c.run(0x150171D4,0x150171EC,max_steps=10)
            c.run(0x150171F4,0x15017204,max_steps=10)
        except AssertionError as e:
            assert e.args[0][0]=='Out of range write',e
            failed_at=i;break
        assert c.get(ptr+i*4,4)==0x80500000+i*16 and c.get(state+i,1)==2
        visited.append(i)
    assert failed_at==(28 if rows==28 else None)
    spawn_store_cases.append(dict(rows=rows,writes_completed=len(visited),expected_overrun_at=failed_at))

# Eight compiled actor guards: full cycle and each remaining signed limit.
spawn_cases=[]
for mode in (1,2,3):
    for n in (1,16,17,28,32,64):
        for extras in (0,12,60):
            c=setup();sp=c.r[29];base=16;total=base+extras;p=0x80480000
            c.put(0x80410042,mode,1);c.put(0x8008FD8C,n,1)
            c.r[2]=extras*48;c.r[3]=base*48;before=c.r[:];hi,lo=c.hi,c.lo
            c.run(S['conker_roster64_site_15016A28'],S['conker_roster64_end_15016A28'],max_steps=2000)
            extra=max(0,n-base) if mode==2 else 0
            before[4]=(total+extra)*48
            assert c.r==before and (c.hi,c.lo)==(hi,lo)
            # Unique rows make corruption of the map extras detectable.
            original=bytes((i*37+j*11)&255 for i in range(total) for j in range(48))
            for j,v in enumerate(original):c.put(p+j,v,1)
            c.put(p+(total+extra)*48,0xCAFEF00D,4)
            c.put(0x800D20FC,p,4);c.put(0x800D2101,base,1);c.put(sp+0x58,0xAABBCCDD,4)
            c.r[15]=base;c.r[24]=extras;c.r[25]=0xBADF00D;before=c.r[:]
            c.run(S['conker_roster64_site_15016ACC'],S['conker_roster64_end_15016ACC'],max_steps=120000)
            before[25]=total+extra
            assert c.r==before and (c.hi,c.lo)==(hi,lo)
            got=bytes(c.get(p+j,1) for j in range((total+extra)*48))
            clones=[]
            for i in range(base,base+extra):
                row=bytearray(original[(i%base)*48:(i%base+1)*48]);row[0x28]=0;clones.append(bytes(row))
            want=original[:base*48]+b''.join(clones)+original[base*48:]
            assert got==want and c.get(0x800D2101,1)==base+extra
            assert c.get(p+(total+extra)*48,4)==0xCAFEF00D
            # Execute the adjacent original instructions too: the expansion
            # must consume the sum AFTER MFLO, not an old value of T9.
            c.r[3]=0x800D2100;c.put(0x800D2100,base,1);c.put(0x800D2101,base,1)
            for j,v in enumerate(original):c.put(p+j,v,1)
            c.r[25]=0xBADF00D;c.lo=extras
            c.run(S['.L15016AC0'],S['.L15016AD0'],max_steps=120000)
            assert c.r[25]==total+extra and c.r[4]==0xAABBCCDD
            spawn_cases.append(dict(mode=mode,participants=n,map_extras=extras,allocated_rows=total+extra,participant_rows=base+extra))

# Eight compiled actor guards: full cycle and each remaining signed limit.
# The original tag-fill and free-ID search execute without callbacks. Map
# IDs17..28 survive; new participant IDs29..76 avoid all duplicate identities.
c=setup();p=0x80480000;sp=c.r[29]
c.put(0x8008FD8C,64,1);c.r[2]=12*48;c.r[3]=16*48
c.run(S['conker_roster64_site_15016A28'],S['conker_roster64_end_15016A28'])
c.put(0x800D20FC,p,4);c.put(0x800D2101,16,1)
for i in range(28):c.put(p+i*48+0x28,i+1,1)
c.r[15]=16;c.r[24]=12
c.run(S['conker_roster64_site_15016ACC'],S['conker_roster64_end_15016ACC'],max_steps=120000)
c.put(0x800D2100,76,1)
tagger=RetailSpawnStores(raw);tagger.mem=c.mem.copy();tagger.allowed=c.allowed
tagger.r[16]=0x800D20FC;tagger.r[29]=sp;tagger.hi=0;tagger.lo=0
tagger_steps=tagger.run(0x15017074,0x150170DC,max_steps=3000000)
tags=[tagger.get(p+i*48+0x28,1) for i in range(76)]
assert tags==list(range(1,17))+list(range(29,77))+list(range(17,29))
assert len(set(tags))==76 and not tagger.callbacks

cycle_cases=0
for current in (0,24,25,31,32,63,64,76):
    for target in (None,0,24,25,31,32,63,64,76):
        c=setup();pool=S['conker_native_actor_pool']
        c.put(0x800C67F0,1,1);c.put(0x800C67F1,current,1)
        for i in range(77):c.put(pool+i*812+0xF8,0x800000 if i==target else 0,4)
        c.run(S['func_1503F964'],0xFFFFFFFF,max_steps=5000)
        assert c.get(0x800C67F1,1)==(current if target is None or target==current else target)
        assert all(at<pool+77*812 for at,size in c.reads if pool<=at<pool+78*812);cycle_cases+=1
guard_cases=0
for pc in support.bounds.changes:
    if pc in (0x1503F98C,0x1503F9CC):continue
    for index in (0,24,25,31,32,63,64,76,77,78,0xFFFFFFFF):
        c=setup();w=c.word(S[f'.L{pc:08X}']);rs=w>>21&31;rt=w>>16&31;c.r[rs]=index
        c.simple(w);assert c.r[rt]==int(signed(index)<77);guard_cases+=1

# Execute the actual activation loop, expanded dependency list and stack
# epilogue. The three callees are explicit bounded stubs: geometry itself is
# not simulated. Include77 queued dependencies, high-index activation and a
# dependency on the last usable slot; never inspect the sentinel at77.
activation_cases=[]
for scenario in ('all','none','last_dependency','sparse63'):
    c=setup();pool=S['conker_native_actor_pool'];sp=c.r[29];visited=[]
    c.allowed=[(sp-192,sp),(pool,pool+77*812)]
    for i in range(78):
        c.put(pool+i*812,1 if scenario!='sparse63' or i==63 else 0,4)
        c.put(pool+i*812+0x2FA,0xA0,1)
        c.put(pool+i*812+0x20B,1 if scenario in ('none','last_dependency') else 0,1)
    for at in (sp-196,sp,sp+4):c.put(at,0xCAFEBABE,4)
    def geometry(cpu):
        index=(cpu.r[4]-pool)//812
        assert 0<=index<77;visited.append(index)
        cpu.r[2]=int(scenario in ('all','sparse63') or scenario=='last_dependency' and index==76)
    def resolve(cpu):cpu.r[2]=pool+(76 if scenario=='last_dependency' else 0)*812
    #617BC remains a native import. Use its compiled call target (the import
    # relocation slot) rather than inventing a local replacement symbol.
    pc=S['.L15061A00'];w=c.word(pc);assert w>>26==3
    c.callbacks[((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)]=lambda cpu:None
    c.callbacks[S['func_150623F4']]=geometry
    c.callbacks[S['func_15083E90']]=resolve
    before=c.r[:]
    c.run(S['func_150619A8'],0xFFFFFFFF,max_steps=30000)
    assert c.r[29]==sp and c.r[31]==before[31] and c.r[16:23]==before[16:23]
    assert [c.get(at,4) for at in (sp-196,sp,sp+4)]==[0xCAFEBABE]*3
    assert visited==([63] if scenario=='sparse63' else list(range(77)))
    want=lambda i:0xA1 if scenario in ('all','last_dependency') or scenario=='sparse63' and i==63 else 0xA0
    assert all(c.get(pool+i*812+0x2FA,1)==want(i) for i in range(77))
    assert c.get(pool+77*812+0x2FA,1)==0xA0
    if scenario=='none':assert [c.get(sp-192+0x5C+i,1) for i in range(77)]==list(range(77))
    activation_cases.append(dict(scenario=scenario,visited=visited,stack_bytes=192,sentinel_untouched=True))

# New 64-slot observer executes against distinct actor records and both words.
c=setup();pool=S['conker_native_actor_pool'];motion=S['conker_native_motion64']
c.put(0x8008FD8C,64,1);c.put(0x8008FD90,1,1);c.put(0x800D23B0,0x80430000,4)
c.put(0x80430000,0x2001,4);c.put(0x80430010,64,4)
for i in range(64):
    c.put(pool+i*812,1,4);c.put(pool+i*812+0x31C,0x80500000+i*256,4)
    c.put(pool+i*812+0x14,0x3F800000,4)
def observe():
    c.r[31]=0xFFFFFFFF;c.run(S['sample_native_motion64'],0xFFFFFFFF,max_steps=50000)
    assert c.r[29]==0x80700000
observe()
assert c.get(motion+20,4)==64 and c.get(motion+32,4)==c.get(motion+36,4)==0
for i in range(1,64):c.put(pool+i*812+0x14,0x40000000,4)
observe()
assert c.get(motion+32,4)==0xFFFFFFFE and c.get(motion+36,4)==0xFFFFFFFF
assert len({c.get(motion+48+i*4,4) for i in range(64)})==64
c.put(0x8008FD8C,1,1);observe()
assert c.get(motion+12,4)==0 and c.get(motion+20,4)==64 and c.get(motion+28,4)==2

report=dict(result='PASSED',mod_sha256=hashlib.sha256((B/'conker_participant_vectors.nrm').read_bytes()).hexdigest(),menu_cases=menu,wrapper_cases=wrapper_cases,spawn_table_cases=spawn_cases,retail_spawn_store_cases=spawn_store_cases,cycle_cases=cycle_cases,actor_guard_instruction_cases=guard_cases,activation_cases=activation_cases,motion64_cases=3,callbacks_used=True,callback_scope='Only activation fixtures stub617BC,623F4,83E90; all prior fixtures have no callbacks.',gameplay64_verified=False,limitation='Actual compiled bounded menu/count/kind, spawn expansion and activation loops. Activation geometry and link resolution use explicit stubs. High-count gameplay, sound cleanup and remaining aggregate script APIs are not verified.')
report['memory8_fixture']={'compiled_byte_hook':True,'original_selector_and_initializer':True,'heap_limit':'0x807F5000','initial_payload_bytes':0x807F5000-0x800E9D10-20,'runtime_verified':False}
report['identity_fixture']={'compiled_expansion':True,'retail_tag_fill_and_search':True,'distinct_tags':len(set(tags)),'preserved_map_tags':tags[64:],'new_actor_tags':tags[16:64],'callbacks':False,'runtime_verified':False}
from check_native_word_banks import verify as verify_word_banks
report['word_bank_fixture']=verify_word_banks(Model,raw,S)
from check_native_input_banks import verify as verify_input_banks
report['input_bank_fixture']=verify_input_banks(Model,raw,S)
from check_native_matrix_pool import verify as verify_matrix_pool
report['matrix_pool_fixture']=verify_matrix_pool(Model,raw,S)
from check_native_script_roles import verify as verify_script_roles
report['script_role_fixture']=verify_script_roles(Model,raw,S)
from check_native_script_timers import verify as verify_script_timers
report['script_timer_fixture']=verify_script_timers(Model,raw,S)
from check_native_actor_onebased import verify as verify_actor_onebased
report['actor_onebased_fixture']=verify_actor_onebased(Model,raw,S)
from check_native_script_participants import verify as verify_script_participants
report['script_participant_fixture']=verify_script_participants(Model,raw,S)
from check_native_object_kinds import verify as verify_object_kinds
report['object_kind_fixture']=verify_object_kinds(Model,raw,S)
from check_native_script_links import verify as verify_script_links
report['script_links_fixture']=verify_script_links(Model,raw,S)
from check_native_radar_bounds import verify as verify_radar_bounds
report['radar_bounds_fixture']=verify_radar_bounds(Model,raw,S)
from check_native_combat_bounds import verify as verify_combat_bounds
report['combat_bounds_fixture']=verify_combat_bounds(Model,raw,S)
from check_native_spawn_points import verify as verify_spawn_points
report['spawn_point_fixture']=verify_spawn_points(Model,raw,S)
from check_native_script_relations import verify as verify_script_relations
report['script_relation_fixture']=verify_script_relations(Model,raw,S)
from check_native_identity_lookup import verify as verify_identity_lookup
report['identity_lookup_fixture']=verify_identity_lookup(Model,raw,S)
from check_native_area_damage_bounds import verify as verify_area_damage_bounds
report['area_damage_bounds_fixture']=verify_area_damage_bounds(Model,raw,S)
from check_native_instant_weapons import verify as verify_instant_weapons
report['instant_weapons_fixture']=verify_instant_weapons(Model,raw,S)
from check_native_wall_floor import verify as verify_wall_floor
report['wall_floor_fixture']=verify_wall_floor(Model,raw,S,R)
from check_native_armed_goal import verify as verify_armed_goal
report['armed_goal_fixture']=verify_armed_goal(Model,raw,S)
from check_native_pickup_identity import verify as verify_pickup_identity
report['pickup_identity_fixture']=verify_pickup_identity(Model,raw,S,R)
from check_native_weapon_navigation import verify as verify_weapon_navigation
report['weapon_navigation_fixture']=verify_weapon_navigation(Model,raw,S,R)
(R/'native-roster64-roster-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
