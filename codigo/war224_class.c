/* WAR224 1.6: class weapon for participants 16..223.
 * In WAR the class weapon comes from the weapon point a participant took
 * (resource+0xEB0+4p, word bank 26 for p >= 16; func_1508DC24 gives
 * 0x1174[point]). The WAR script never assigns a point, it only reads it; the
 * point is stored when the participant touches the point's pickup. Measured in
 * WAR 1.5 with 224 players: bots 16..223 are in combat (action 8) but 199-203
 * of them have no point and no class weapon (only 3 pickups in a whole match),
 * so only bots 1..15 can attack.
 * In a 12-player match team 0 took points 11,12,16,18 and team 1 took
 * 0,1,5,6,10: each base has the same seven classes (weapons 9, 0x21, 0x22,
 * 0x14, 0x39, 0x23, 0x24 on points 12,13,15,16,17,18,11 and 0,1,3,4,5,6,10).
 * Every frame, in TOTAL WAR / COLORS with more than 16 players, a participant
 * 16..223 with no point gets point i%7 of its team's base (learnt from the
 * points held by participants 0..15, default team 0 -> 11..18) and the pickup
 * flag (bank 0x5C) set to 1, as when it picks the point. Points whose weapon is
 * 0, 32 or 0x8AE (grenade ammo) are skipped.
 * WCL1: magic, version, frames, assigned, last_bot, last_point, base[2], resource. */
typedef struct {u32 magic,version,frames,assigned,last_bot,last_point;u32 base[2];u32 resource;} WarClass;
volatile WarClass conker_native_war_class={0x57434C31,1,0,0,0,0,{0xFFFFFFFFU,0xFFFFFFFFU},0};
int native_war_mode(void);
RECOMP_HOOK_RETURN("func_1501BBB8") void native_war_assign_classes(void){
    static const unsigned char base_pts[2][7]={{0,1,3,4,5,6,10},{12,13,15,16,17,18,11}};
    volatile WarClass* s=&conker_native_war_class;
    u32 r=RESOURCE,n=COUNT,pool=(u32)conker_native_actor_state.pool,i,team,p,w,a,b;
    volatile u32* pts;
    if(!native_war_mode() || n<=16 || n>224 || !valid_resource(r) ||
       conker_native_word_banks.resource!=r || *(volatile u32*)(r+0xEA4)!=25)return;
    if(s->resource!=r){s->resource=r;s->base[0]=s->base[1]=0xFFFFFFFFU;}
    s->frames++;
    for(i=0;i<16;i++){
        p=*(volatile u32*)(r+0xEB0+i*4);
        if(p>=19 || p==9)continue;
        team=*(volatile u8*)(pool+i*812+0x128);
        if(team<2)s->base[team]=p>=11 ? 1 : 0;
    }
    pts=conker_native_word_banks.banks[26];
    for(i=16;i<n;i++){
        a=pool+i*812;
        if(*(volatile u8*)(a+0x127)!=i || pts[i]<25)continue;
        team=*(volatile u8*)(a+0x128);
        if(team>1)continue;
        b=s->base[team];
        if(b>1)b=s->base[team^1]<2 ? s->base[team^1]^1 : (team==0 ? 1 : 0);
        p=base_pts[b][i%7];
        w=*(volatile u32*)(r+0x1174+p*4);
        if(!w || w==32 || w==0x8AE)continue;
        pts[i]=p;conker_native_vectors.flags[i]=1;
        s->assigned++;s->last_bot=i;s->last_point=p;
    }
}
