/* WAR224 1.1: instant weapon respawn (as in RAPTOR) for TOTAL WAR / COLORS.
 * Measured in a WAR match: 16 weapon points with script ids 0x3001+i at
 * resource+0xEF0, their timer at resource+0x1070 (0 = available, 0xFFFFFFFF =
 * taken and waiting), and the matching pickup objects in the engine list
 * (count 0x800DBEF0, array 0x800DBEF4, 160 bytes) with id byte +0x72 = i+1.
 * A taken pickup has +0x6E = 1, scale 0 and state+4 = 0; an available one
 * +0x6E = 0, its scale and state+4 = 2. Each frame, a taken point is made
 * available again the same way the RAPTOR version does it: scale restored from
 * its state (+12), state+4 = 2, +0x6E = 0, timer = 0. Bonus objects (types with
 * bit 15, the 0x8004.. series) are not touched.
 * WWP1: magic, version, calls, respawns, rejected, last_point.
 * WAR 1.8: measured in WAR 1.7, a taken point keeps a positive retail countdown
 * in its timer (16, 230, 78, 218, 206, 98...) while its pickup stays hidden;
 * -1 only lasts a moment. Every point of the map (resource+0xEA4, 25 in TOTAL
 * WAR) with a nonzero timer is now made available again, unless its pickup
 * still holds a toucher identity (+0x80, the hand-over in progress). */
typedef struct {u32 magic,version,calls,respawns,rejected,last_point,gas_hidden;} WarWeapons;
volatile WarWeapons conker_native_war_weapons={0x57575031,2};
int native_war_mode(void);
int native_heist_mode(void);
/* 1.35 TANK (any count, user: power-ups instant except the poison gas that sends you back to your base).
 * TANK "GAS ATTACK" has 4 points 0x3001..0x3004; their pickups (types 0x58, 0x47, 0x51, 0x46) use the
 * WAR timers. The gas is assumed to be type 0x58 (point 1, the one seen counting down): it is not touched. */
int native_tank_mode(void);
#define TANK_GAS_TYPE 0x50   /* 1.47: the radioactive bomb (measured, see below) */
/* HEIST 1.24: also HEIST (mode 0). Its 8 points use ids 0x3001..0x3004 and 0x3009..0x300C (measured), so any 0x30xx id is accepted and paired with the pickup by its low byte (WAR's ids are 0x3001+i, unchanged). */
__attribute__((noinline)) void native_war_instant_weapons(void){
    volatile WarWeapons* m=&conker_native_war_weapons;
    u32 r=RESOURCE,n=COUNT,count,p,i,j,o,id,state,scale,points;
    u32 tank=native_tank_mode();
    if(!(native_war_mode() || native_heist_mode() || tank) || (n<=16 && !tank) || n<2 || n>RAPTOR_PARTICIPANTS || r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+0x10)!=n ||
       *(volatile u32*)(r+0xEA4)>32)return;
    count=*(volatile u32*)0x800DBEF0;p=*(volatile u32*)0x800DBEF4;
    if(!count || count>256 || p<0x80000000U || p>0x80800000U-count*160)return;
    m->calls++;points=*(volatile u32*)(r+0xEA4);
    /* 1.47: the bomb is type 0x50 (bomb_watch, 1.46 match: the two largest
     * death bursts, 18 and 15 tanks in one second, came 9-10 s after a 0x50
     * was taken; 0x58 did not fit). Its pickups (ids 5 and 8) are not on the
     * script points 0x3001..0x3004, so every pickup of that type in the engine
     * list is kept taken: hidden (+0x6E = 1, scale 0, state+4 = 0). */
    if(tank)for(j=0;j<count;j++){
        o=p+j*160;
        if(*(volatile u16*)(o+0x54)!=TANK_GAS_TYPE)continue;
        state=*(volatile u32*)(o+0x7C);
        if(state<0x80000000U || state>0x807FFFF0U){m->rejected++;continue;}
        *(volatile u32*)(o+0x2C)=0;*(volatile u32*)(o+0x30)=0;*(volatile u32*)(o+0x34)=0;
        *(volatile u16*)(state+4)=0;*(volatile u8*)(o+0x6E)=1;
        m->gas_hidden++;
    }
    for(i=0;i<points;i++){
        id=*(volatile u32*)(r+0xEF0+i*4);
        if((id&0xFF00)!=0x3000 || !(id&255) || (*(volatile u32*)(r+0x1070+i*4)==0 && !tank))continue;
        for(j=0;j<count;j++){
            o=p+j*160;
            if(*(volatile u16*)(o+0x54)>=0x8000 || *(volatile u8*)(o+0x72)!=(id&255))continue;
            /* 1.45 (user: "remove the power-up that makes the tank hide in its
             * base or die, like a radioactive bomb"): in TANK the gas pickup is
             * kept taken every frame: hidden (+0x6E = 1, scale 0, state+4 = 0),
             * so nobody can pick it up. WWP1 word 6 counts it.
             * 1.46: hiding type 0x58 did not remove the bomb (user: "it is still
             * there"), so 0x58 is back on its retail timer (as in 1.35..1.44)
             * and TANK_GAS_TYPE stays unset (0) until the bomb's type is measured. */
            if(tank && (*(volatile u16*)(o+0x54)==0x58 || *(volatile u16*)(o+0x54)==TANK_GAS_TYPE))break;
            if(*(volatile u32*)(r+0x1070+i*4)==0)break;
            if(*(volatile u32*)(o+0x80))break;
            state=*(volatile u32*)(o+0x7C);
            if(state<0x80000000U || state>0x807FFFF0U){m->rejected++;break;}
            scale=*(volatile u32*)(state+12);
            if(!scale || scale>=0x7F800000U){m->rejected++;break;}
            *(volatile u32*)(o+0x2C)=scale;*(volatile u32*)(o+0x30)=scale;*(volatile u32*)(o+0x34)=scale;
            *(volatile u16*)(state+4)=2;*(volatile u8*)(o+0x6E)=0;
            *(volatile u32*)(r+0x1070+i*4)=0;
            m->respawns++;m->last_point=i;
            break;
        }
    }
}
RECOMP_HOOK_RETURN("func_1501BBB8") void native_war_weapons_frame(void){native_war_instant_weapons();}
