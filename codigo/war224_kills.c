/* CONKER 224 1.49: WAR (TOTAL WAR / COLORS, modes 9/10) with more than 16
 * players is played to 200 kills per team (user: "the score shows the kills
 * of the two teams and it goes up to 200").
 * Kills of a team = deaths of the players of the other team. Deaths per
 * participant: 0x800E0AD0 + 2i for i < 16 (retail), conker_native_war_scores
 * [224 + i] from 16 on (WAR 1.7 redirect). Team of participant i: byte
 * 0x800E0C00 + i (0 = first team, else second), as the retail team HUD reads.
 * - HUD (func_151E9D18, 0x151EA03C): the two team numbers (stored at
 *   0x800E0AA0/0x800E0AA2 and drawn) are the team kills.
 * - End (func_151E565C, 0x151E5F38, before it stores the result at
 *   0x800E0C20): the match is over only when a team has WAR_TEAM_KILL_GOAL
 *   kills; that team is the winner (0x800E0AAA). Before that the retail
 *   result (time, score options) is ignored.
 * WKL1: magic, version, hud calls, end checks, kills team 0, kills team 1,
 * ended, winner. */
#define WAR_TEAM_KILL_GOAL 200U
extern volatile unsigned short conker_native_war_scores[448];
int native_war_mode(void);
volatile u32 conker_native_war_kills[8] = {0x574B4C31, 2};
static int native_war_kills_active(void) {
    u32 n = COUNT;
    return native_war_mode() && n > 16 && n <= 224;
}
/* 1.50 (user: "the WAR score does not go up when killing"). Live in 1.49
 * (TOTAL WAR 224): 0x800E0C00 is a team table only for participants 0..15
 * (past that it held 0/255 garbage), and the deaths of participants 16..223
 * are never recorded (all 0), so the HUD showed 0 and 10. The real data: the
 * team is actor+0x128 (112 with 0, 112 with 1) and the kill score of every
 * participant is kept (game descriptor +0x46 + 2i for i < 16,
 * conker_native_war_scores[i] from 16; 141 kills among 16..223 at that
 * moment). A team's kills = the sum of its players' kill scores. */
static void native_war_team_kills(u32* k0, u32* k1) {
    u32 i, n = COUNT, g = *(volatile u32*)0x8008FDD4U, t0 = 0, t1 = 0;
    int kills;
    if (g < 0x80000000U || g > 0x807FFF80U) {*k0 = *k1 = 0; return;}
    for (i = 0; i < n; i++) {
        kills = i < 16 ? *(volatile short*)(g + 0x46 + i * 2) : (short)conker_native_war_scores[i];
        if (kills <= 0) continue;
        if (*(volatile u8*)((u32)&conker_native_actor_state.pool[i * 812] + 0x128)) t1 += (u32)kills; else t0 += (u32)kills;
    }
    *k0 = t0; *k1 = t1;
    conker_native_war_kills[4] = *k0; conker_native_war_kills[5] = *k1;
}
/* 1 = the HUD numbers were written (WAR > 16), 0 = retail. */
__attribute__((noinline)) int native_war_hud_kills(void) {
    u32 k0, k1;
    if (!native_war_kills_active()) return 0;
    native_war_team_kills(&k0, &k1);
    *(volatile short*)0x800E0AA0U = (short)(k0 > 0x7FFF ? 0x7FFF : k0);
    *(volatile short*)0x800E0AA2U = (short)(k1 > 0x7FFF ? 0x7FFF : k1);
    conker_native_war_kills[2]++;
    return 1;
}
/* Returns the result func_151E565C stores at 0x800E0C20 (1 = over). */
__attribute__((noinline)) u32 native_war_end_decision(u32 retail) {
    u32 k0, k1;
    if (!native_war_kills_active()) return retail;
    conker_native_war_kills[3]++;
    native_war_team_kills(&k0, &k1);
    if (k0 < WAR_TEAM_KILL_GOAL && k1 < WAR_TEAM_KILL_GOAL) return 0;
    *(volatile u8*)0x800E0AAAU = k1 > k0 ? 1 : 0;
    conker_native_war_kills[6]++; conker_native_war_kills[7] = k1 > k0 ? 1 : 0;
    return 1;
}
