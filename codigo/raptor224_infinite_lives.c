/* RAPTOR224 v13o: infinite lives.
 * The RAPTOR "people" option (option 2, 0x800E0BE2) is the number of lives.
 * At match start func_1507D4F8 copies it (via 0x80087260) into byte 8 of every
 * participant's 28-byte event record (func_15085710 field 2). With goal 500 the
 * matches last long enough for bots to run out of lives and stop respawning.
 * The options mod adds a sixth value (6, shown as INFINITE); with it, every
 * frame of a RAPTOR match with more than 16 players refills each participant's
 * lives byte to 6, so nobody runs out.
 * INF1: magic, version, frames, refills, last_row. */
typedef struct {u32 magic,version,frames,refills,last_row;} InfiniteLives;
volatile InfiniteLives conker_native_infinite_lives={0x494E4631,1};
__attribute__((noinline)) void native_infinite_lives_frame(void){
    volatile InfiniteLives* s=&conker_native_infinite_lives;
    u32 g=*(volatile u32*)0x8008FDD4,n=COUNT,r;
    volatile u8* lives;
    if(g<0x80000000U || g>0x807FFF80U)return;
    /* WAR 1.0: also TOTAL WAR / COLORS (modes 9/10), whose SET-UP has the same lives option. */
    if((*(volatile u8*)(g+0x42)!=2 && *(volatile u8*)(g+0x42)!=9 && *(volatile u8*)(g+0x42)!=10) || n<=16 || n>RAPTOR_PARTICIPANTS)return;
    if(*(volatile u8*)0x800E0BE2!=6)return;
    s->frames++;
    lives=conker_native_event_block+12; /* 4-byte header + record field 2 at +8 */
    for(r=0;r<n;r++,lives+=28)
        if(*lives<6){*lives=6;s->refills++;s->last_row=r;}
}
RECOMP_HOOK_RETURN("func_1501BBB8") void native_infinite_lives(void){native_infinite_lives_frame();}
