/* WAR224 v1: shadow banks for the WAR script's per-participant arrays.
 * The AI script keeps arrays of 16 entries in its resource. RAPTOR's are known
 * and widened one by one (script roles, timers, participant banks...). WAR's
 * script uses other offsets that are not mapped yet. With 224 players its VM
 * stores for participants 16..223 would land past those arrays and corrupt the
 * resource. In TOTAL WAR / COLORS (modes 9/10) only, a VM store with index
 * 16..223 to an offset that no widened bank handles goes to a shadow bank for
 * that offset (up to WAR_SHADOW_BANKS offsets); later VM reads of that offset
 * and index come from the shadow. Offsets never stored (constant tables) keep
 * reading memory. Banks reset when the resource or COUNT changes.
 * WSH1 also records which offsets were used and their highest index, to map
 * the WAR script later: magic, version, resource, count, banks_used, stores,
 * reads, overflow, last_offset, last_index, offsets[48], max_index[48]. */
#define WAR_SHADOW_BANKS 48
typedef struct {u32 magic,version,resource,count,banks_used,stores,reads,overflow,last_offset,last_index;
                u32 offsets[WAR_SHADOW_BANKS],max_index[WAR_SHADOW_BANKS];} WarShadow;
volatile WarShadow conker_native_war_shadow={0x57534831,1};
static u32 war_shadow_data[WAR_SHADOW_BANKS][224];
__attribute__((noinline)) int native_war_mode(void){
    u32 g=*(volatile u32*)0x8008FDD4,m;
    if(g<0x80000000U || g>0x807FFF80U)return 0;
    m=*(volatile u8*)(g+0x42);
    return m==9 || m==10;
}
/* HEIST 1.0 (CONKER 224 1.18): mode 0, four teams. The callers also check
 * COUNT > 16 (or the HEIST script header), so 8-player HEIST is unchanged. */
__attribute__((noinline)) int native_heist_mode(void){
    u32 g=*(volatile u32*)0x8008FDD4;
    if(g<0x80000000U || g>0x807FFF80U)return 0;
    return *(volatile u8*)(g+0x42)==0;
}
static int war_shadow_slot(u32 offset,int create){
    volatile WarShadow* s=&conker_native_war_shadow;
    u32 i,j,r=RESOURCE,n=COUNT;
    if(s->resource!=r || s->count!=n){s->resource=r;s->count=n;s->banks_used=0;}
    for(i=0;i<s->banks_used;i++)if(s->offsets[i]==offset)return (int)i;
    if(!create)return -1;
    if(s->banks_used>=WAR_SHADOW_BANKS){s->overflow++;return -1;}
    i=s->banks_used;s->offsets[i]=offset;s->max_index[i]=0;
    for(j=0;j<224;j++)war_shadow_data[i][j]=0;
    s->banks_used=i+1;
    return (int)i;
}
/* WAR 1.1: only the script's per-participant tables. WAR 1.0 shadowed every
 * offset, including map tables with 25 entries (weapon points 0xEF0/0x1174/
 * 0x11F4/0x1274, markers 0x14F4, 0x2480), so the engine stopped seeing the
 * script's weapon state. Measured per-participant tables (index up to 223):
 * 0x5DC and the nine 64-byte banks 0x2238..0x23B8. */
/* WAR 1.10: 0x21F8 is another 16-entry per-participant table (the script's
 * init loop sets it to -1 next to 0x2338); with the init loop widened to COUNT
 * its stores for 16..223 must not spill into the 0x2238 banks. */
/* HEIST 1.0: the HEIST script (header 0x10B7, resource = script + 0x4418)
 * keeps five 16-entry tables indexed by the current bot (resource+0x4) at
 * 0x21CC, 0x220C, 0x224C, 0x228C and 0x22CC (stride 64, right after its
 * relation word 0x21C8), plus 0xE1C (16 entries, indexed by participant
 * loops) and 0x5DC (256 entries, init loop). */
int native_tank_mode(void);
__attribute__((noinline)) int native_war_shadow_offset(u32 off){
    /* CONKER 224 1.32 (TANK): the TANK script's loop at 0x13A0 ("i < R0x10" =
     * COUNT) stores -1 into the 16-entry tables 0x211C and 0x20DC for every
     * participant: with 224 tanks that ran ~900 bytes past the resource into
     * the heap (crash in the heap walk at match start). In TANK every table that
     * is not one of the 224-entry word banks keeps indexes 16..223 in a shadow
     * bank (team tables use indexes 0..3 and are untouched). */
    if(native_tank_mode())return 1;
    if(native_heist_mode())
        return off==0x5DCU || off==0xE1CU || (off>=0x21CCU && off<=0x22CCU && !((off-0x21CCU)&63U));
    return off==0x5DCU || off==0x21F8U || (off>=0x2238U && off<=0x23B8U && !((off-0x2238U)&63U));
}
__attribute__((noinline)) int native_war_shadow_store(u32 base,u32 index,u32 value){
    volatile WarShadow* s=&conker_native_war_shadow;
    u32 off=base-RESOURCE;int k;
    if(index<16 || index>=224 || COUNT<=16 || !(native_war_mode() || native_heist_mode() || native_tank_mode()) || !native_war_shadow_offset(off))return 0;
    k=war_shadow_slot(off,1);
    if(k<0)return 0;
    war_shadow_data[k][index]=value;
    if(index>s->max_index[k])s->max_index[k]=index;
    s->stores++;s->last_offset=off;s->last_index=index;
    return 1;
}
__attribute__((noinline)) int native_war_shadow_read(u32 base,u32 index,u32* out){
    int k;
    if(index<16 || index>=224 || COUNT<=16 || !(native_war_mode() || native_heist_mode() || native_tank_mode()) || !native_war_shadow_offset(base-RESOURCE))return 0;
    k=war_shadow_slot(base-RESOURCE,0);
    /* WAR 1.10: a per-participant table never stored for 16..223 reads 0, as a
     * fresh slot would. 1.9 fell back to memory past the 16 entries, i.e. the
     * next bank: 0x22B8[32..47] read 0x2338's -1 and set the grenade action 12. */
    if(k<0){*out=0;conker_native_war_shadow.reads++;return 1;}
    *out=war_shadow_data[k][index];conker_native_war_shadow.reads++;
    return 1;
}

/* WAR 1.10: the WAR script's init loop (script+0x70: "L-32 = L-4 < 16") sets
 * the per-participant tables (0xDC, 0x1DC, 0x11C, 0x19C=0, 0x45C=1, 0x2DC,
 * 0x21F8, 0x49C, 0x15C, 0x2338, 0x55C, 0x59C) for participants 0..15 only.
 * The widened word banks of 16..223 kept the copies made before the loop ran
 * (0 or the previous match), so 0x55C ("grenade target", -1 = none) was not -1
 * and the script chose action 13: in WAR 1.9 127 bots threw one grenade each
 * at the start. As RAPTOR does with its own script, the loop bound becomes
 * COUNT (and 16 again for 16 or fewer players). Every halfword checked first.
 * WIN1: magic, version, patches, restores, refusals, script, count, frame. */
typedef struct {u32 magic,version,patches,restores,refusals,script,count,frame;} WarInitLoop;
volatile WarInitLoop conker_native_war_init={0x57494E31,1};
__attribute__((noinline)) u32 native_prepare_war_script(u32 script){
    volatile WarInitLoop* w=&conker_native_war_init;
    u32 n=COUNT,cur,want;
    u32 war=native_war_mode(),heist=!war && native_heist_mode();
    if(!(war || heist) || n<2 || n>224 || script<0x80000000U || script>0x807F9000U)return 0;
    volatile u16* h=(volatile u16*)script;
    if(war && (h[0]!=0x10BAU || h[4]!=0x4DAEU || h[5]!=0x4EB0U || script+h[5]!=RESOURCE))return 0;
    /* HEIST 1.0: the HEIST script has the same init loop at script+0x70
     * ("L-40 = L-4 < 16", as RAPTOR's) and its body only stores into widened
     * word banks (0xDC, 0x1DC, 0x11C, 0x19C, 0x45C, 0x2DC, 0x15C, 0x55C, 0x59C). */
    if(heist && (h[0]!=0x10B7U || h[4]!=0x4250U || h[5]!=0x4418U || script+h[5]!=RESOURCE))return 0;
    if(*(volatile u32*)(script+0x70)!=(war?0x0212FFE0U:0x0212FFD8U) || *(volatile u16*)(script+0x74)!=0xFFFCU){w->refusals++;return 0;}
    cur=*(volatile u16*)(script+0x76);
    if(cur<16U || cur>224U){w->refusals++;return 0;}
    want=n>16U?n:16U;
    if(cur!=want){
        *(volatile u16*)(script+0x76)=(u16)want;
        if(want==16U)w->restores++;else w->patches++;
        w->frame=*(volatile u32*)0x800BE9ACU;
    }
    w->script=script;w->count=n;
    return 1;
}
