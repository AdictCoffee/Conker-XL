/* WAR224 1.1: spawns at each team's base.
 * The spawn table expansion gives participants 16..223 copies of the rows of
 * participants 0..15. With 224 players those 16 are all one team, so in WAR
 * 1.0 every bot (squirrels and Tediz) spawned at that team's base. The WAR map
 * has 20 spawn points (0x800D2128, table *(0x800D212C), 24 bytes, short x,y,z):
 * one base at z < 0 and the other at z > 0.
 * In TOTAL WAR / COLORS, the spawn resolver hook (0x1508548C, every spawn):
 *  - participants 0..15 keep the retail point; the base side of their team is
 *    recorded;
 *  - participants 16..223 go to a point on their team's side (the recorded
 *    side, or the side opposite the other team), chosen by index, on a
 *    19-slot hexagonal ring (26/52 units) so they do not stack.
 * WSP1: magic, version, uses, kept, moved, rejected, last_actor, last_point,
 * side[2] (-1 unknown, 0 = z<0, 1 = z>0), resource. */
/* WAR 1.12: the bots never got down from elevated points. Each base has a
 * tower point (y ~1250 against -521..56 for the rest; (836,-3890) south,
 * (-1144,3667) north) and every bot with index%10 == 1 spawned on it. In WAR
 * 1.11 those 19 bots moved 63..104 units in a whole match. Participants
 * 16..223 now skip points more than 1000 above the lowest point of their side
 * (all points are kept if that leaves none); 0..15 keep the retail point.
 * Field high counts the points skipped (version 2). */
typedef struct {u32 magic,version,uses,kept,moved,rejected,last_actor,last_point;int side[2];u32 resource,high;} WarSpawn;
volatile WarSpawn conker_native_war_spawn={0x57535031,2,0,0,0,0,0,0,{-1,-1},0,0};
int native_war_mode(void);
int native_heist_mode(void);
/* HEIST 1.0 (CONKER 224 1.18): four teams, each with a base of four spawn
 * points (8-player match, 09-12-2026: 32 points; bases around (7051,-223),
 * (-8053,-168), (1952,4698) and (-2650,-5047), the other points spread over
 * the middle and up to y 1670). Participants 0..15 keep the retail point and
 * record their team's base anchor (the nearest of points 0..3); participants
 * 16..223 go to a point within 600 units of their team's anchor (not more
 * than 1000 above it), chosen by index, on the same 19-slot ring. Before a
 * team has been seen, its anchor is point <team>.
 * HSP1: magic, version, uses, kept, moved, rejected, last_actor, last_point,
 * anchor[4], resource. */
typedef struct {u32 magic,version,uses,kept,moved,rejected,last_actor,last_point;int anchor[4];u32 resource;} HeistSpawn;
volatile HeistSpawn conker_native_heist_spawn={0x48535031,1,0,0,0,0,0,0,{-1,-1,-1,-1},0};
static int native_heist_abs(int v){return v<0?-v:v;}
static void native_heist_spawn(u32 actor,volatile short* position,u32 index,const signed char (*ring)[2]){
    volatile HeistSpawn* s=&conker_native_heist_spawn;
    u32 team=*(volatile u8*)(actor+0x128),n=*(volatile u32*)0x800D2128,table=*(volatile u32*)0x800D212C;
    u32 i,len=0,list[32],pick,slot,r=RESOURCE;int a,ax,ay,az,best=-1,bd=0x7FFFFFFF,d;
    if(s->resource!=r){s->resource=r;for(i=0;i<4;i++)s->anchor[i]=-1;}
    if(team>3 || n<4 || n>32 || table<0x80000000U || table>0x807FFC00U){s->rejected++;return;}
    s->uses++;
    if(index<16){
        for(i=0;i<4;i++){
            d=native_heist_abs(*(volatile short*)(table+i*24)-position[0])+native_heist_abs(*(volatile short*)(table+i*24+4)-position[2]);
            if(d<bd){bd=d;best=(int)i;}
        }
        if(best>=0 && bd<1500)s->anchor[team]=best;
        s->kept++;return;
    }
    a=s->anchor[team]<0?(int)team:s->anchor[team];
    ax=*(volatile short*)(table+a*24);ay=*(volatile short*)(table+a*24+2);az=*(volatile short*)(table+a*24+4);
    for(i=0;i<n;i++){
        int px=*(volatile short*)(table+i*24),py=*(volatile short*)(table+i*24+2),pz=*(volatile short*)(table+i*24+4);
        if(native_heist_abs(px-ax)<600 && native_heist_abs(pz-az)<600 && py<=ay+1000)list[len++]=i;
    }
    if(!len)list[len++]=(u32)a;
    pick=list[index%len];slot=(index/len)%19;
    position[0]=(short)(*(volatile short*)(table+pick*24)+ring[slot][0]);
    position[1]=*(volatile short*)(table+pick*24+2);
    position[2]=(short)(*(volatile short*)(table+pick*24+4)+ring[slot][1]);
    s->moved++;s->last_actor=index;s->last_point=pick;
}
/* CONKER 224 1.26: TANK groups (mode 1, more than 8 tanks; group = index & 7).
 * In the 1.25 test (16 tanks) tanks 8..15 all spawned around P1's base, among
 * enemies. Tanks 0..7 keep the retail point and record their group's anchor
 * (the nearest of the map's spawn points; TANK has 20: four bases of four
 * points about 200..1000 apart, plus four in the middle). Tank i >= 8 goes to
 * slot j = i>>3 of its group: the anchor first, then the other points within
 * 1200 (xz) and 400 (y) of it that are not another group's anchor, cycling;
 * from the second lap on, on a 19-slot ring (x8: 208/416 units), so it is
 * never on top of the leader.
 * TSP1: magic, version, uses, kept, moved, rejected, last_actor, last_point,
 * anchor[8], resource. */
typedef struct {u32 magic,version,uses,kept,moved,rejected,last_actor,last_point;int anchor[8];u32 resource;} TankSpawn;
volatile TankSpawn conker_native_tank_spawn={0x54535031,1,0,0,0,0,0,0,{-1,-1,-1,-1,-1,-1,-1,-1},0};
__attribute__((noinline)) int native_tank_mode(void){
    u32 g=*(volatile u32*)0x8008FDD4;
    if(g<0x80000000U || g>0x807FFF80U)return 0;
    return *(volatile u8*)(g+0x42)==1;
}
static void native_tank_spawn(u32 actor,volatile short* position,const signed char (*ring)[2]){
    volatile TankSpawn* s=&conker_native_tank_spawn;
    u32 pool=(u32)conker_native_actor_state.pool,index,group,n,table,i,h,len=0,list[32],pick,j,slot,r=RESOURCE;
    int a,ax,ay,az,best=-1,bd=0x7FFFFFFF,d,skip;
    /* 1.30: 4 teams (index & 3) from 5 tanks on. Retail puts tanks 0..3 on the
     * four bases (points 0..3) and 4..7 in the middle (16..19): tanks 0..3 keep
     * their point and anchor their team; tank i >= 4 takes slot i>>2 of its
     * team's base (its four points, then rings of 19: 56 per base with 224). */
    if(COUNT<=4 || COUNT>RAPTOR_PARTICIPANTS || actor<pool || actor>=pool+COUNT*812 || (actor-pool)%812)return;
    if(s->resource!=r){s->resource=r;for(i=0;i<8;i++)s->anchor[i]=-1;}
    n=*(volatile u32*)0x800D2128;table=*(volatile u32*)0x800D212C;
    if(n<2 || n>32 || table<0x80000000U || table>0x807FFC00U){s->rejected++;return;}
    index=(actor-pool)/812;group=index&3;
    s->uses++;
    if(index<4){
        for(i=0;i<n;i++){
            d=native_heist_abs(*(volatile short*)(table+i*24)-position[0])+native_heist_abs(*(volatile short*)(table+i*24+4)-position[2]);
            if(d<bd){bd=d;best=(int)i;}
        }
        if(best>=0 && bd<1500)s->anchor[group]=best;
        s->kept++;return;
    }
    a=s->anchor[group]<0?(int)(group%n):s->anchor[group];
    ax=*(volatile short*)(table+a*24);ay=*(volatile short*)(table+a*24+2);az=*(volatile short*)(table+a*24+4);
    list[len++]=(u32)a;
    for(i=0;i<n;i++){
        int px=*(volatile short*)(table+i*24),py=*(volatile short*)(table+i*24+2),pz=*(volatile short*)(table+i*24+4);
        if((int)i==a || native_heist_abs(px-ax)>=1200 || native_heist_abs(pz-az)>=1200 || native_heist_abs(py-ay)>=400)continue;
        skip=0;
        for(h=0;h<4;h++)if(h!=group && s->anchor[h]==(int)i)skip=1;
        if(!skip)list[len++]=i;
    }
    j=index>>2;pick=list[j%len];slot=(j/len)%19;
    if(!slot && pick==(u32)a)slot=1;
    position[0]=(short)(*(volatile short*)(table+pick*24)+ring[slot][0]*10);   /* 1.35: x10 (260/520 units), was x8: 56 tanks per base jammed */
    position[1]=*(volatile short*)(table+pick*24+2);
    position[2]=(short)(*(volatile short*)(table+pick*24+4)+ring[slot][1]*10);
    s->moved++;s->last_actor=index;s->last_point=pick;
}
__attribute__((noinline)) void native_war_spawn(u32 actor,volatile short* position){
    static const signed char ring[19][2]={
        {0,0},{26,0},{13,22},{-13,22},{-26,0},{-13,-22},{13,-22},
        {52,0},{39,22},{26,44},{0,44},{-26,44},{-39,22},{-52,0},
        {-39,-22},{-26,-44},{0,-44},{26,-44},{39,-22}};
    if(native_tank_mode()){native_tank_spawn(actor,position,ring);return;}
    volatile WarSpawn* s=&conker_native_war_spawn;
    u32 pool=(u32)conker_native_actor_state.pool,index,team,n,table,i,len=0,pick,slot,r=RESOURCE;
    u32 list[32];int want,side,low=32767,y;
    if(COUNT<=16 || COUNT>RAPTOR_PARTICIPANTS || actor<pool || actor>=pool+COUNT*812 || (actor-pool)%812)return;
    if(s->resource!=r){s->resource=r;s->side[0]=s->side[1]=-1;}
    index=(actor-pool)/812;team=*(volatile u8*)(actor+0x128);
    if(!native_war_mode() && native_heist_mode()){native_heist_spawn(actor,position,index,ring);return;}
    n=*(volatile u32*)0x800D2128;table=*(volatile u32*)0x800D212C;
    if(team>1 || n<2 || n>32 || table<0x80000000U || table>0x807FFC00U){s->rejected++;return;}
    s->uses++;
    side=position[2]<0?0:1;
    if(index<16){s->side[team]=side;s->kept++;return;}
    want=s->side[team];
    if(want<0){if(s->side[team^1]<0){s->rejected++;return;}want=s->side[team^1]^1;}
    for(i=0;i<n;i++)
        if(((*(volatile short*)(table+i*24+4))<0?0:1)==want){
            y=*(volatile short*)(table+i*24+2);
            if(y<low)low=y;
        }
    for(i=0;i<n;i++)
        if(((*(volatile short*)(table+i*24+4))<0?0:1)==want){
            if(*(volatile short*)(table+i*24+2)>low+1000){s->high++;continue;}
            list[len++]=i;
        }
    if(!len)
        for(i=0;i<n;i++)
            if(((*(volatile short*)(table+i*24+4))<0?0:1)==want)list[len++]=i;
    if(!len){s->rejected++;return;}
    pick=list[index%len];slot=(index/len)%19;
    position[0]=(short)(*(volatile short*)(table+pick*24)+ring[slot][0]);
    position[1]=*(volatile short*)(table+pick*24+2);
    position[2]=(short)(*(volatile short*)(table+pick*24+4)+ring[slot][1]);
    s->moved++;s->last_actor=index;s->last_point=pick;
}
