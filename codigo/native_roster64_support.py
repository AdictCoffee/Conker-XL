"""Experimental RAPTOR roster64; other modes keep their menu team bound.

The original menu still builds and counts each roster entry. Only its team
bound, balanced target counts and constructor traversal bounds are changed.
"""
import native_actor_pool_support as a
import native_actor_index_bounds_support as bounds
import native_byte_table_support as b

changes=dict(bounds.changes)
# Both radar passes still stopped at actor25: with the51/13 roster every
# raptor is beyond that bound.82B64 is the actor allocator's failure sentinel,
# not a character/weapon identifier; actor25 is now a valid row.
for pc in (0x15093784,0x1509483C,0x15082B64):
    assert a.word(pc)==0x24010019 and a.owner(pc) in a.affected
    changes[pc]=0x2401004D
# Contact generation still tested only rows0..24 despite the three-word
# contact mask. Also cover collision-target selection, pending-hit dispatch,
# pointer validation and the two actor searches used by script/object links.
# Every site below is an actor bound/sentinel, not a weapon or action ID.
combat_bounds=(0x15038244,0x15038254,0x15038284,0x150382A4,
               0x15038330,0x150383E8,0x1505D754,0x1505DD58,
               0x15063994,0x1506C500,0x1509EE58,0x150A06D0,
               0x150E165C)
for pc in combat_bounds:
    assert a.word(pc)&65535==25 and a.owner(pc) in a.affected
    changes[pc]=(a.word(pc)&0xFFFF0000)|77
for pc in (0x151E1990,0x151E2C7C,0x151E2D20,0x151E2E60):
    assert a.word(pc)&65535==16
    changes[pc]=(a.word(pc)&0xFFFF0000)|64
assert a.word(0x151E1D24)==0x24030008
changes[0x151E1D24]=0 # Original branch delay: limit supplied before the branch.
# The per-frame activation pass still stopped at25, leaving2FA zero in every
# later actor. Its list atSP+5C held25 bytes; grow the frame with the loop so
# all77 dependency candidates fit without touching the caller's stack.
activation_words={0x150619A8:(0x27BDFF80,0x27BDFF40),
                  0x15061A70:(0x2A810019,0x2A81004D),
                  0x15061B48:(0x27BD0080,0x27BD00C0)}
for pc,(old,new) in activation_words.items():
    assert a.word(pc)==old
    changes[pc]=new
# This identity search is unrolled four rows per iteration. Its terminal
# counter is capacity+1, hence26 rather than the usual literal25. Include
#77 usable actors and the allocated empty sentinel77, stopping at78.
assert a.word(0x15083EE8)==0x2405001A and a.owner(0x15083EE8) in a.affected
changes[0x15083EE8]=0x2405004E
# Area damage uses a one-based actor counter starting at1, with row0 at
# counter1. The original terminal26 therefore excludes every row>=25.
# Keep the separate4-entry human-only path; scan all77 usable rows otherwise.
assert a.word(0x1505C9E4)==0x240B001A and a.owner(0x1505C9E4) in a.affected
changes[0x1505C9E4]=0x240B004E
sites=(0x151E1D14,0x151E1D70,0x151E2C68,0x15016A28,0x15016ACC,0x1508E694,0x1504CB98,0x1504FE88,0x15050100,0x1508E480)
assert a.word(sites[0])==0x27A70078
assert a.word(sites[1])==0x240F0128
assert a.word(sites[2])==0x00EFC004
assert a.word(0x15016A28)==0x00432021
assert a.word(0x15016ACC)==0x01F8C821
assert a.word(0x1508E694)==0x8FBF004C
assert a.word(0x1504CB98)==0x27BDFE40
assert a.word(0x1504FE88)==0xC7AA00BC
assert a.word(0x15050100)==0xC7B00190
assert a.word(0x1508E480)==0x8C510080
assert all(a.owner(p) in a.affected|b.owners for p in (*changes,*sites))

def c_state():return r'''
/* The host reserves512MB, but retail initialization still selected4MB.
 * Select the game's existing Expansion Pak path before its heap is created;
 * never extend a live heap or overwrite its free lists. */
RECOMP_HOOK("func_10003930") void native_roster_memory8(void){
    *(volatile u8*)0x80038080=1;
}
typedef struct {u32 magic,version,menu_calls,balanced_calls,total,cavemen,raptors;} Roster64State;
volatile Roster64State conker_native_roster64={0x52533634,1};
u32 native_raptor_team_limit(void){
    u32 game=*(volatile u32*)0x8008FDD4;
    return game>=0x80000000U && game<=0x807FFF80U && *(volatile u8*)(game+0x42)==2 ? 64 : 8;
}
void native_raptor_balance(volatile u8* frame){
    u32 total,dinos,cavemen,hc,hd;
    conker_native_roster64.menu_calls++;
    if(native_raptor_team_limit()!=64 || *(volatile u8*)0x800E0BB0!=2)return;
    total=frame[0x78]+frame[0x79];
    hc=frame[0xA0];hd=frame[0xA1];
    if(total<2 || total>64 || hc+hd>4 || hc+hd>total)return;
    dinos=(total+4)/5;if(dinos<hd)dinos=hd;
    cavemen=total-dinos;
    if(cavemen<hc){cavemen=hc;dinos=total-cavemen;}
    frame[0x78]=cavemen;frame[0x79]=dinos;
    conker_native_roster64.balanced_calls++;
    conker_native_roster64.total=total;conker_native_roster64.cavemen=cavemen;conker_native_roster64.raptors=dinos;
}
u32 native_roster_low32_bit(u32 index){return index<32 ? 1U<<index : 0;}

/* Resource rows contain 16 original participant templates followed by map
 * objects. Shift the map objects, rather than overwrite them with more bots.
 * Keep this buffer in the original guest heap so its retail free path works. */
typedef struct {u32 magic,version,extra,old_base,old_total,new_base,new_total,table,bytes;} SpawnTable64State;
volatile SpawnTable64State conker_native_spawn_table64={0x53543634,1};
u32 native_spawn_table_allocation(u32 original,u32 base_bytes){
    u32 base=base_bytes/48,n=COUNT,extra=0;
    if(native_raptor_team_limit()==64 && n<=64 && n>base)extra=n-base;
    conker_native_spawn_table64.extra=extra;
    conker_native_spawn_table64.old_base=base;
    conker_native_spawn_table64.bytes=original+extra*48;
    return original+extra*48;
}
u32 native_spawn_table_expand(u32 total){
    volatile SpawnTable64State* s=&conker_native_spawn_table64;
    u32 base=*(volatile u8*)0x800D2101,extra=s->extra,i,j,p=*(volatile u32*)0x800D20FC;
    s->old_total=total;s->new_total=total;s->new_base=base;s->table=p;
    if(!extra)return total;
    /* Fail visibly instead of allowing a mismatched allocation or byte count. */
    if(base!=s->old_base || !base || total<base || total+extra>255 ||
       total*48+extra*48>s->bytes || p<0x80000000U || p+s->bytes>0x80800000U){
        s->magic=0x53544552;__builtin_trap();
    }
    volatile u8* rows=(volatile u8*)p;
    for(i=total*48;i>base*48;i--)rows[i-1+extra*48]=rows[i-1];
    for(i=base;i<base+extra;i++){
        for(j=0;j<48;j++)rows[i*48+j]=rows[(i%base)*48+j];
        /* Zero requests a free identity from retail17074/83DA0. Copying
         *1..16 aliases actors; assigning17..64 would collide with map IDs. */
        rows[i*48+0x28]=0;
    }
    *(volatile u8*)0x800D2101=base+extra;
    s->new_base=base+extra;s->new_total=total+extra;
    return total+extra;
}

typedef struct {
    u32 magic,version,matches,active,resource,participants,humans,samples,moved_low,moved_high,first_frame,last_frame;
    u32 last_state[64],last_position[192];
} Motion64State;
volatile Motion64State conker_native_motion64={0x4D503634,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_motion64(void){
    volatile Motion64State* m=&conker_native_motion64;
    u32 resource=RESOURCE,n=COUNT,i,j,first;
    if(n<2 || n>64 || resource<0x80000000U || resource>0x807FD800U ||
       (*(volatile u32*)resource&0xF000)!=0x2000 || *(volatile u32*)(resource+0x10)!=n){m->active=0;return;}
    for(i=0;i<n;i++){
        volatile u32* actor=(volatile u32*)&conker_native_actor_state.pool[i*812];
        if(!actor[0] || actor[0x31C/4]<0x80000000U || actor[0x31C/4]>=0x80800000U){m->active=0;return;}
    }
    first=!m->active || m->resource!=resource || m->participants!=n;
    if(first){m->matches++;m->active=1;m->resource=resource;m->participants=n;
        m->humans=*(volatile u8*)0x8008FD90;m->samples=0;m->moved_low=0;m->moved_high=0;
        m->first_frame=conker_native_actor_state.frames;}
    for(i=0;i<n;i++){
        volatile u32* actor=(volatile u32*)&conker_native_actor_state.pool[i*812];
        m->last_state[i]=actor[0x31C/4];
        for(j=0;j<3;j++){
            u32 at=i*3+j,value=actor[0x14/4+j];
            if(!first && m->last_position[at]!=value){
                if(i<32)m->moved_low|=1U<<i;else m->moved_high|=1U<<(i-32);
            }
            m->last_position[at]=value;
        }
    }
    m->samples++;m->last_frame=conker_native_actor_state.frames;
}
/* RAPTOR's eight weapon points have a shared240-tick delay. Clear each
 * weapon's own wait after retail bookkeeping, and restore its pickup state
 * immediately. Bonus objects8/9 retain their original timers and animation.
 * Merely writing EAC=0 never executes the retail positive-to-zero rearm. */
typedef struct {u32 magic,version,calls,respawns,resource,last_point,rejected;} InstantWeaponsState;
volatile InstantWeaponsState conker_native_instant_weapons={0x57504E30,1};
void native_raptor_instant_weapons(void){
    u32 r=RESOURCE,n=COUNT,p,count,i,j,o,state,scale,id,code,timer;
    volatile InstantWeaponsState* m=&conker_native_instant_weapons;
    if(native_raptor_team_limit()!=64 || n<=16 || n>64 ||
       r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+0x10)!=n ||
       *(volatile u32*)(r+0xEA4)!=10)return;
    count=*(volatile u32*)0x800DBEF0;p=*(volatile u32*)0x800DBEF4;
    if(!count || count>256 || p<0x80000000U || p>0x80800000U-count*160)return;
    m->calls++;m->resource=r;
    for(i=0;i<8;i++){
        id=*(volatile u32*)(r+0xEF0+i*4);
        code=*(volatile u32*)(r+0x1174+i*4);
        timer=*(volatile u32*)(r+0x1070+i*4);
        if(id!=0x3006+i || (code!=0x3F && code!=0x41) ||
           (*(volatile u32*)(r+0x11F4+i*4)&6)!=6 ||
           !timer || timer>=0x80000000U)continue;
        for(j=0;j<count;j++){
            o=p+j*160;
            if(*(volatile u8*)(o+0x72)!=(id&255))continue;
            state=*(volatile u32*)(o+0x7C);
            if((*(volatile u16*)(o+0x54)!=0x6A && *(volatile u16*)(o+0x54)!=0x6B) ||
               state<0x80000000U || state>0x807FFFF0U){m->rejected++;break;}
            scale=*(volatile u32*)(state+12);
            /* Positive finite scale from the retail pickup initializer. */
            if(!scale || scale>=0x7F800000U){m->rejected++;break;}
            *(volatile u32*)(o+0x2C)=scale;
            *(volatile u32*)(o+0x30)=scale;
            *(volatile u32*)(o+0x34)=scale;
            *(volatile u16*)(state+4)=2;
            *(volatile u8*)(o+0x6E)=0;
            *(volatile u32*)(r+0x1070+i*4)=0;
            m->respawns++;m->last_point=i;
            break;
        }
    }
}

/* Reject an impossible upward floor projection before the movement routine
 * snaps Y to it. Retail's floor fallback can pick a roof when the horizontal
 * step enters solid temple geometry. Roll back that horizontal step and its
 * floor/ceiling descriptors; ordinary stairs and airborne motion still run
 * through the original solver. Integer decoding preserves all FPU state. */
typedef struct {u32 ready,identity,state,position[3],ceiling,floor[18];} WallFloorRow;
typedef struct {u32 magic,version,captures,checks,rejected,last_actor,old_floor,new_floor;WallFloorRow rows[64];} WallFloorState;
volatile WallFloorState conker_native_wall_floor={0x57464C52,1};
int native_wall_coord(u32 bits,int* value){
    u32 e=(bits>>23)&255,m=(bits&0x7FFFFF)|0x800000;
    if(e>=142)return 0;
    m=e<119 ? 0 : m>>(142-e);
    *value=(bits>>31) ? -(int)m : (int)m;return 1;
}
u32 native_wall_actor(u32 actor){
    u32 base=(u32)conker_native_actor_state.pool,r=RESOURCE,n=COUNT,i;
    if(native_raptor_team_limit()!=64 || n<=16 || n>64 ||
       r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+16)!=n ||
       actor<base || actor>=base+n*812 || (actor-base)%812)return 64;
    i=(actor-base)/812;
    if(*(volatile u32*)actor!=1 && *(volatile u32*)actor!=31)return 64;
    if(*(volatile u8*)(actor+0x127)!=i || !*(volatile u8*)(actor+0x1CA))return 64;
    return i;
}
void native_wall_floor_capture(u32 actor){
    u32 i=native_wall_actor(actor),j;volatile WallFloorRow* b;
    if(i>=64)return;
    b=&conker_native_wall_floor.rows[i];b->ready=1;
    b->identity=*(volatile u8*)(actor+0x3B);b->state=*(volatile u32*)(actor+0x31C);
    for(j=0;j<3;j++)b->position[j]=*(volatile u32*)(actor+0x14+j*4);
    b->ceiling=*(volatile u32*)(actor+0x118);
    for(j=0;j<18;j++)b->floor[j]=*(volatile u32*)(actor+0x180+j*4);
    conker_native_wall_floor.captures++;
}
u32 native_wall_slide_axis(const volatile u32*,int,int,int,int,int);
u32 native_wall_bot_detour(u32,const volatile u32*,int,int,int,int,int,u32*);
void native_wall_floor_check(u32 actor,u32 frame){
    u32 i=native_wall_actor(actor),j,candidate;int y,floor,old_y,old_floor,x,z,old_x,old_z,dx,dz;
    volatile WallFloorRow* b;
    if(i>=64 || frame<0x80000000U || frame>0x807FFE00U)return;
    b=&conker_native_wall_floor.rows[i];
    if(!b->ready || b->identity!=*(volatile u8*)(actor+0x3B) || b->state!=*(volatile u32*)(actor+0x31C))return;
    conker_native_wall_floor.checks++;
    candidate=*(volatile u32*)(frame+0xBC);
    if(!native_wall_coord(*(volatile u32*)(actor+0x18),&y) || !native_wall_coord(candidate,&floor) ||
       !native_wall_coord(b->position[1],&old_y) || !native_wall_coord(b->floor[0],&old_floor) ||
       (floor-y<=50*256 && y-old_y<=128*256) || floor-old_floor<=50*256 || old_floor-old_y>50*256 ||
       !native_wall_coord(*(volatile u32*)(actor+0x14),&x) || !native_wall_coord(*(volatile u32*)(actor+0x1C),&z) ||
       !native_wall_coord(b->position[0],&old_x) || !native_wall_coord(b->position[2],&old_z))return;
    dx=x-old_x;dz=z-old_z;
    /* Teleports/respawn and invalid/sentinel floor values are not wall steps. */
    if(dx>64*256 || dx< -64*256 || dz>64*256 || dz< -64*256 ||
       floor>=16000*256 || floor<= -16000*256 || old_floor>=16000*256 || old_floor<= -16000*256)return;
    if(y-old_y>128*256)*(volatile u32*)(actor+0x18)=b->position[1];
    u32 keep=native_wall_slide_axis(b->floor,x,z,old_x,old_z,old_floor);
    u32 chosen[2];
    if(!keep && native_wall_bot_detour(i,b->floor,x,z,old_x,old_z,old_floor,chosen)){
        *(volatile u32*)(actor+0x14)=chosen[0];
        *(volatile u32*)(actor+0x1C)=chosen[1];
    }else{
        if(keep!=1)*(volatile u32*)(actor+0x14)=b->position[0];
        if(keep!=2)*(volatile u32*)(actor+0x1C)=b->position[2];
    }
    *(volatile u32*)(actor+0x118)=b->ceiling;
    for(j=0;j<18;j++)*(volatile u32*)(actor+0x180+j*4)=b->floor[j];
    *(volatile u32*)(frame+0xBC)=b->floor[0];
    conker_native_wall_floor.rejected++;conker_native_wall_floor.last_actor=i;
    conker_native_wall_floor.old_floor=b->floor[0];conker_native_wall_floor.new_floor=candidate;
}

/* Instant weapon points must not make an already armed bot prefer another
 * pickup. Keep its weapon preference consistent with its actual assignment;
 * retail's existing successful-pickup branch then leaves weapon-seeking.
 * Never grant a weapon/ammo, change human input, or modify raptor goals. */
typedef struct {u32 magic,version,checks,aligned;} ArmedGoalState;
volatile ArmedGoalState conker_native_armed_goal={0x41474C31,1};
void native_raptor_armed_goal(void){
    u32 r=RESOURCE,n=COUNT,i,a,state,point,code;
    if(native_raptor_team_limit()!=64 || n<=16 || n>64 ||
       conker_native_word_banks.resource!=r || conker_native_script_participants.resource!=r ||
       r<0x80000000U || r>0x807FD800U || (*(volatile u32*)r&0xF000)!=0x2000 ||
       *(volatile u32*)(r+16)!=n)return;
    for(i=0;i<n;i++){
        if(conker_native_byte_tables.roster[i]!=254)continue;
        a=(u32)&conker_native_actor_state.pool[i*812];
        if(*(volatile u32*)a!=1 || *(volatile u8*)(a+0x128)!=0 ||
           *(volatile u8*)(a+0x127)!=i || !*(volatile u8*)(a+0x1CA))continue;
        state=*(volatile u32*)(a+0x31C);point=conker_native_word_banks.banks[26][i];
        if(state<0x80000000U || state>0x807FFE00U || point>=8)continue;
        code=*(volatile u32*)(r+0x1174+point*4);
        if((code!=0x3F && code!=0x41) || (*(volatile u8*)(state+0x75)&127)!=code)continue;
        conker_native_armed_goal.checks++;
        if(conker_native_script_participants.banks[5][i]==code)continue;
        conker_native_script_participants.banks[5][i]=code;
        if(i<16)*(volatile u32*)(r+0x2250+i*4)=code;
        conker_native_armed_goal.aligned++;
    }
}

/* Pickup callbacks write actor+3B (unique identity), not participant+1.
 * RAPTOR's map reserves identities17..28, so extra participants have gaps.
 * Convert only at the weapon manager consumer, before retail subtracts1.
 * Keep object+80 in its original identity format for every other reader. */
typedef struct {u32 magic,version,checks,resolved,changed,missing,last_identity,last_participant;} PickupIdentityState;
volatile PickupIdentityState conker_native_pickup_identity={0x50554931,1};
u32 native_raptor_pickup_participant(u32 object){
    u32 r=RESOURCE,n=COUNT,identity,i,id,point=10,actor,code,type;
    volatile PickupIdentityState* m=&conker_native_pickup_identity;
    if(object<0x80000000U || object>0x807FFF60U)return 0;
    identity=*(volatile u32*)(object+0x80);
    if(!identity || native_raptor_team_limit()!=64 || n<=16 || n>64 ||
       r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+16)!=n ||
       *(volatile u32*)(r+0xEA4)!=10)return identity;
    id=*(volatile u8*)(object+0x72);type=*(volatile u16*)(object+0x54);
    for(i=0;i<10;i++)if((*(volatile u32*)(r+0xEF0+i*4)&255)==id){point=i;break;}
    if(point>=10)return identity;
    code=*(volatile u32*)(r+0x1174+point*4);
    if(point<8 ? ((type!=0x6A && type!=0x6B) || (code!=0x3F && code!=0x41)) :
                 (type!=0x6E || code!=0x8AE))return identity;
    m->checks++;m->last_identity=identity;
    for(i=0;i<n;i++){
        actor=(u32)&conker_native_actor_state.pool[i*812];
        if(*(volatile u32*)actor && *(volatile u8*)(actor+0x127)==i &&
           *(volatile u8*)(actor+0x3B)==identity){
            m->resolved++;m->changed+=(identity!=i+1);m->last_participant=i;
            return i+1;
        }
    }
    m->missing++;m->last_participant=0xFFFFFFFFU;
    return 0; /* Retail no-pickup sentinel; never use an unchecked row. */
}

'''

def assembly(pc,save,restore,argument):
    out=[f'.global conker_roster64_site_{pc:08X}',f'conker_roster64_site_{pc:08X}:']+save()
    if pc==0x151E1D14:
        out+=['jal native_raptor_team_limit','nop','sw $v0,12($sp)']+restore(3)+['addiu $a3,$sp,0x78']
    elif pc==0x151E1D70:
        out+=['addiu $a0,$sp,96','jal native_raptor_balance','nop']+restore()+['addiu $t7,$zero,296']
    elif pc==0x151E2C68:
        out+=argument(4,7)+['jal native_roster_low32_bit','nop','sw $v0,12($sp)']+restore(24)
    elif pc==0x15016A28:
        out+=argument(4,2)+argument(5,3)+['addu $a0,$a0,$a1','jal native_spawn_table_allocation','nop','sw $v0,12($sp)']+restore(4)
    elif pc==0x15016ACC:
        out+=argument(4,15)+argument(5,24)+['addu $a0,$a0,$a1','jal native_spawn_table_expand','nop','sw $v0,12($sp)']+restore(25)
    elif pc==0x1508E694:
        out+=['addiu $sp,$sp,-16','sw $gp,0($sp)','jal native_raptor_instant_weapons','nop','jal native_raptor_armed_goal','nop','jal native_weapon_route_tick','nop','lw $gp,0($sp)','addiu $sp,$sp,16']+restore()+['lw $ra,0x4C($sp)']
    elif pc in (0x1504CB98,0x1504FE88,0x15050100):
        out+=(argument(4,4) if pc==0x1504CB98 else ['addu $a0,$s0,$zero'])+['addiu $a1,$sp,96','addiu $sp,$sp,-16','sw $gp,0($sp)',
              'jal '+('native_wall_floor_capture' if pc==0x1504CB98 else 'native_wall_floor_check'),
              'nop','lw $gp,0($sp)','addiu $sp,$sp,16']+restore()
        if pc==0x15050100:out+=['lwc1 $f18,0x14($s0)']
        out += [f'.word 0x{a.word(pc):08X}']
    elif pc==0x1508E480:
        out+=argument(4,2)+['addiu $sp,$sp,-16','sw $gp,0($sp)','jal native_raptor_pickup_participant','nop','lw $gp,0($sp)','addiu $sp,$sp,16','sw $v0,12($sp)']+restore(17)
    else:raise AssertionError(hex(pc))
    return out+[f'.global conker_roster64_end_{pc:08X}',f'conker_roster64_end_{pc:08X}:']
