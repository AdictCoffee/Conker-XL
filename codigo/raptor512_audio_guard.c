/* RAPTOR512 v5e: compressed-audio stream guard.
 * The stream player (state D_800E0E04) owns heap tables: the 0x8000-byte
 * x^(4/3) table D_800E0E30 (copied to D_800E1078) and three assets of bank
 * 0x17 (D_800E0E20/24/28, Huffman tables), allocated once (D_800E0E2C = 1).
 * When a stream ends the audio thread frees them (state 3 -> 0) without
 * clearing D_800E0E20..28 or D_800E1078. Pausing sets state 2 even when
 * nothing plays and resuming turns 2 into 7 and then 1 (playing), so the
 * decoder runs on freed blocks. With 16 players those blocks stay intact;
 * with 512 the heap reuses them at once (text tables, 16-byte records) and the
 * decoder follows garbage pointers: the three crashes measured (jump to 0,
 * read of 0xC3ADDAC5) were all inside func_151F2E88 -> func_151F86B0/85C4.
 * At the start of every audio frame, a playing/opening/resuming state whose
 * tables are gone becomes stopped (0). The retail start path reallocates them.
 * AUD1: magic, version, frames, blocked, last_state, last_e30, last_1078. */
typedef struct {u32 magic,version,frames,blocked,last_state,last_e30,last_1078;} AudioGuard;
volatile AudioGuard conker_native_audio_guard={0x41554431,1};
__attribute__((noinline)) void native_audio_guard_frame(void){
    volatile AudioGuard* g=&conker_native_audio_guard;
    volatile u32* state=(volatile u32*)0x800E0E04;
    u32 s=*state,e30=*(volatile u32*)0x800E0E30,t1078=*(volatile u32*)0x800E1078;
    g->frames++;
    if((s==1 || s==5 || s==7) && (!*(volatile u8*)0x800E0E2C || !e30 || t1078!=e30)){
        *state=0;
        g->blocked++;g->last_state=s;g->last_e30=e30;g->last_1078=t1078;
    }
}
RECOMP_HOOK("func_151F2E88") void native_audio_guard(void){native_audio_guard_frame();}
