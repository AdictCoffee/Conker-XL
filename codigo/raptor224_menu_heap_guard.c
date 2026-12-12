/* RAPTOR224 v13p: menu text heap guard.
 * func_151E6964 reloads the menu strings. Before loading it frees the previous
 * blocks: *(0x800E0BD4), then, if *(0x8008FDD8) is set, that one,
 * *(0x800E0B88) and *(0x800E0BD8), through the retail heap free (0x10004074).
 * After a 224-player match those globals can still point at blocks that were
 * freed and reused: in the v13o crash 0x800E0BD4 = 0x80281580 sat 0xC0 bytes
 * inside a live 0x120-byte block, its fake header held 0xFFFF64FF and the free
 * read 0xFFFF6507. With 16 players the same stale pointer kept landing on an
 * equivalent block; with 224 the heap is reused at once.
 * At the entry of func_151E6964 each pointer must be a live heap block
 * (node = ptr-12: kind != 0, next == node+12+size, neighbours link back);
 * otherwise it is dropped (set to 0) instead of freed. A bad pointer in the
 * second group clears 0x8008FDD8 so that group is skipped (a small leak).
 * MHG1: magic, version, calls, dropped, last_bad_ptr, last_slot. */
typedef struct {u32 magic,version,calls,dropped,last_ptr,last_slot;} MenuHeapGuard;
volatile MenuHeapGuard conker_native_menu_heap_guard={0x4D484731,1};
static int menu_heap_ram(u32 a){return a>=0x80000000U && a<0x807FFFF0U && !(a&3);}
__attribute__((noinline)) int native_heap_live_block(u32 p){
    u32 n,next,prev,tag;
    if(!menu_heap_ram(p) || p<0x8000000CU)return 0;
    n=p-12;next=*(volatile u32*)n;prev=*(volatile u32*)(n+4);tag=*(volatile u32*)(n+8);
    if(!(tag>>24))return 0;
    if(next){
        if(next!=n+12+(tag&0xFFFFFFU) || !menu_heap_ram(next))return 0;
        if(*(volatile u32*)(next+4)!=n)return 0;
    }
    if(prev){
        if(!menu_heap_ram(prev) || *(volatile u32*)prev!=n)return 0;
    }else if(*(volatile u32*)0x800380B4!=n)return 0;
    return 1;
}
static void menu_heap_drop(volatile u32* slot,u32 id){
    volatile MenuHeapGuard* g=&conker_native_menu_heap_guard;
    g->dropped++;g->last_ptr=*slot;g->last_slot=id;*slot=0;
}
__attribute__((noinline)) void native_menu_heap_guard_frame(void){
    volatile u32* bd4=(volatile u32*)0x800E0BD4;
    volatile u32* fdd8=(volatile u32*)0x8008FDD8;
    volatile u32* b88=(volatile u32*)0x800E0B88;
    volatile u32* bd8=(volatile u32*)0x800E0BD8;
    conker_native_menu_heap_guard.calls++;
    if(*bd4 && !native_heap_live_block(*bd4))menu_heap_drop(bd4,0xBD4);
    if(*fdd8 && (!native_heap_live_block(*fdd8) || (*b88 && !native_heap_live_block(*b88)) ||
                 (*bd8 && !native_heap_live_block(*bd8)) || !*b88 || !*bd8))
        menu_heap_drop(fdd8,0xFDD8);
}
/* Run once per frame (same hook as the physics guard). A first build hooked the
 * entry of func_151E6964 and crashed 3 s after launch (it runs at boot), like
 * the earlier entry hook on func_15007830. A pointer goes stale when its block
 * is freed and reused during a match, long before the menu reloads its texts,
 * so the per-frame check drops it in time. */
RECOMP_HOOK_RETURN("func_1501BBB8") void native_menu_heap_guard(void){native_menu_heap_guard_frame();}
