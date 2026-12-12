/* HEIST 1.22: per-frame budget for effect draws. Measured in a 224 HEIST:
 * the frame rate drops (30 -> 7..17 fps) when the display list grows past
 * ~17 000 commands, even with nothing in view; the graphics thread of the
 * executable then saturates a core. The extra commands of a peak (24 000 vs
 * 7 000) were ~1 840 small textured quads drawn one by one with their own
 * light and texture setup: effects (smoke/sparks; one texture with fading
 * alpha 0x64..0xC0 was 1 177 of them) of object types 27/28/73/74/86, whose
 * drawers are func_1513CBF0 and func_1513DB00. func_151674F8 (re-emitted)
 * draws every object instance; before each effect draw it takes one unit of
 * conker_native_heist_fx_left and skips the draw when none is left. The
 * budget is refilled here once per frame: HFX_BUDGET in a HEIST of more than
 * 16 players, unlimited otherwise. Effects keep living and updating.
 * HFX1: magic, version, frames, skipped draws, budget. */
#define HFX_BUDGET 200
volatile int conker_native_heist_fx_left = 0x7FFFFFFF;
volatile u32 conker_native_heist_fx[5] = {0x48465831, 1};
/* 1.26: display-list command count actually requested by func_15015E80
 * (written at both allocations; caps the overflow limit at 0x15015F24). */
volatile int conker_native_dl_count = 0;
int native_heist_mode(void);
int native_war_mode(void);
/* 1.23: also RAPTOR (mode 2) and WAR (9/10) with more than 16 players (user request after the HEIST test). */
static int native_fx_mode(void) {
    u32 game = *(volatile u32*)0x8008FDD4, m;
    if (game < 0x80000000U || game > 0x807FFF80U) return 0;
    m = *(volatile u8*)(game + 0x42);
    return m == 0 || m == 2 || m == 9 || m == 10;   /* 1.37: not TANK again (its shells were skipped by the budget) */
}

RECOMP_HOOK_RETURN("func_1501BBB8") void native_heist_fx_tick(void) {
    u32 n = COUNT;
    if (native_fx_mode() && n > 16 && n <= 224) {
        conker_native_heist_fx_left = HFX_BUDGET;
        conker_native_heist_fx[2]++;
        conker_native_heist_fx[4] = HFX_BUDGET;
    } else {
        conker_native_heist_fx_left = 0x7FFFFFFF;
    }
}


/* CONKER 224 1.36: the two big display lists (512000 bytes each, 64000
 * commands: WAR/HEIST with more than 16 players, TANK with more than 8) live
 * outside the heap at 0x80800000 and 0x80880000 (RDRAM below the 16 MB RT64
 * window, under the mod's matrix buffers at 0x80E00000 and the VM stack at
 * 0x80C80000). With 224 tanks the heap ran out (1.35: 1.1 MB free in pieces)
 * and shells could not be created. The region is checked to be all zero the
 * first time; if not, 0 is returned and the heap is used as before. The game
 * never frees these buffers one by one (tag 0xFF, dropped with the level).
 * DLR1: magic, version, state (0 unchecked, 1 in use, 2 refused), uses. */
volatile u32 conker_native_dl_reserve[4] = {0x444C5231, 1};
__attribute__((noinline)) u32 native_dl_buffer(u32 bytes, u32 which) {
    volatile u32* p = (volatile u32*)0x80800000U;
    u32 i;
    if (bytes != 512000U || which > 1) return 0;
    if (!conker_native_dl_reserve[2]) {
        for (i = 0; i < 0x100000U / 4; i++) if (p[i]) {conker_native_dl_reserve[2] = 2; return 0;}
        conker_native_dl_reserve[2] = 1;
    }
    if (conker_native_dl_reserve[2] != 1) return 0;
    conker_native_dl_reserve[3]++;
    return 0x80800000U + which * 0x80000U;
}