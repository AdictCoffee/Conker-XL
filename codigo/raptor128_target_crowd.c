/* v13h: crowd-aware candidate lists. In the v13g3 match (fresh lists) the
 * raptors already chased near targets (median 539 units), but 179 cavemen
 * share 45 raptors: neighbouring cavemen all pick the same nearest raptor and
 * up to 9 trail it in a line (0.4 per raptor actually in reach). With the
 * original 8-16 players a target never has that many chasers. After each
 * retail row refresh, a candidate already chased by more than CROWD_FREE bots
 * in combat (action 5) gets CROWD_STEP weight per extra chaser and the row is
 * re-sorted, so newcomers spread over the next targets. A bot's own current
 * target does not count itself. CRW1: magic,version,rows,reorders,frames,
 * last_row,last_target,last_chasers (+ hunt words below). */
#define CROWD_FREE 3
#define CROWD_STEP 300
/* Half hunt, half defend (user request after the v13g3 match: 61% of the
 * raptors stayed at the far end of their base while ~30 cavemen invaded it).
 * Raptor bots with an odd slot are hunters: a candidate inside the raptor base
 * (octagon of radius HUNT_BASE_R around the mean of the8 raptor spawn points,
 * table *(0x800D212C)) and farther than HUNT_NEAR from the hunter on some axis
 * gets HUNT_STEP extra weight, so hunters go for cavemen outside the base but
 * still fight one right next to them. Even slots defend as retail. No
 * multiplications (the compiled-check CPU has none). CRW1 v2 words8..11:
 * hunter rows, hunt penalties, base x, base z. */
/* v13h2: with radius1500 the hunters only reached the base entrance, where
 * the caveman stream arrives; 2500 makes them intercept around midfield. */
#define HUNT_BASE_R 2500
/* v13h2 target inertia (user: a raptor "looked at many at once and did
 * nothing for seconds"). Lists refresh every16 frames and a raptor often has
 * ~10 cavemen at nearly the same distance, so the best entry kept changing.
 * The bot's current target counts KEEP_SHIFT (1/4) plus KEEP_BONUS closer, so
 * another one must be clearly nearer to make it switch. */
#define KEEP_SHIFT 2
#define KEEP_BONUS 64
#define HUNT_NEAR 300
#define HUNT_STEP 2000
volatile u32 conker_native_target_crowd[12] = {0x43525731, 2};
/* WAR 1.13: near visible enemies first (user decision after the 1.12 match).
 * With an enemy within 600 units at the same height, bots 16..223 kept walking
 * to a node (actions 6/7) 34% of the time: 76% of them saw it (REL6 channel 0)
 * but chased another candidate at a median 2401 units. Retail bots 1..15 do the
 * same (81%, 1583), so it is the retail choice, but with 224 players there are
 * far more such moments (combat with an enemy near: 54% for bots 16+, 71% for
 * retail). In TOTAL WAR / COLORS, an enemy candidate within WAR_NEAR
 * (octagonal distance) that the bot sees gets weight distance/4 if lower, so
 * the nearest visible enemy heads the list; the inertia below still applies.
 * WNR1: magic, version, rows, boosted, last_row, last_id, last_distance. */
#define WAR_NEAR 700
volatile u32 conker_native_war_near[7] = {0x574E5231, 1};
int native_war_mode(void);
u32 native_relation_query(u32 row, u32 col, u32 channels);
static u8 native_crowd_count[RAPTOR_PARTICIPANTS];
static u32 native_crowd_frame = 0xFFFFFFFFU, native_hunt_ok;
static int native_hunt_bx, native_hunt_bz;

/* slot*812 without mult (812 = 512+256+32+8+4); the barriers keep the
 * compiler from folding the shifts back into a multiplication. */
static u32 native_hunt_actor(u32 slot) {
    u32 o = slot << 9;
    __asm__("" : "+r"(o)); o += slot << 8;
    __asm__("" : "+r"(o)); o += slot << 5;
    __asm__("" : "+r"(o)); o += slot << 3;
    __asm__("" : "+r"(o)); o += slot << 2;
    return (u32)conker_native_actor_state.pool + o;
}
static int native_hunt_xz(u32 slot, int* x, int* z) {
    u32 a = native_hunt_actor(slot);
    if (!native_wall_coord(*(volatile u32*)(a + 0x14), x) || !native_wall_coord(*(volatile u32*)(a + 0x1C), z)) return 0;
    *x >>= 8; *z >>= 8;
    return 1;
}
static int native_hunt_abs(int v) { return v < 0 ? -v : v; }

__attribute__((noinline)) void native_candidate_crowd(void) {
    u32 resource = RESOURCE, n = COUNT, r, c, k, frame, own, moved = 0;
    if (n <= 16 || n > RAPTOR_PARTICIPANTS || resource < 0x80000000U || resource > 0x807FE600U ||
        conker_native_candidates.resource != resource || !conker_native_candidates.initializations)
        return;
    r = *(volatile u8*)(resource + 0x1704);
    if (r >= n) return;
    frame = *(volatile u32*)0x800BE9AC;
    if (frame != native_crowd_frame) {
        native_crowd_frame = frame;
        for (k = 0; k < n; k++) native_crowd_count[k] = 0;
        for (k = 0; k < n; k++) {
            u32 t = conker_native_vectors.targets[k];
            if (t < n && t != k && conker_native_word_banks.banks[6][k] == 5 && native_crowd_count[t] < 255)
                native_crowd_count[t]++;
        }
        conker_native_target_crowd[4]++;
        native_hunt_ok = 0;
        {
            u32 table = *(volatile u32*)0x800D212C;
            if (*(volatile u32*)0x800D2128 == 16 && table >= 0x80000000U && table <= 0x807FFE80U) {
                int sx = 0, sz = 0;
                for (k = 0; k < 8; k++) { sx += *(volatile short*)(table + k * 24); sz += *(volatile short*)(table + k * 24 + 4); }
                native_hunt_bx = sx >> 3; native_hunt_bz = sz >> 3;
                native_hunt_ok = native_hunt_bx < -512;
                conker_native_target_crowd[10] = (u32)native_hunt_bx; conker_native_target_crowd[11] = (u32)native_hunt_bz;
            }
        }
    }
    own = conker_native_vectors.targets[r];
    {
        u32 actor = native_hunt_actor(r);
        int hx = 0, hz = 0;
        u32 hunter = native_hunt_ok && (r & 1) && *(volatile u8*)(actor + 0x128) == 1 &&
                     conker_native_byte_tables.roster[r] == 254 && native_hunt_xz(r, &hx, &hz);
        int wx = 0, wz = 0;
        u32 wteam = *(volatile u8*)(actor + 0x128);
        u32 near = native_war_mode() && *(volatile u8*)(actor + 0x1CA) && native_hunt_xz(r, &wx, &wz);
        if (hunter) conker_native_target_crowd[8]++;
        if (near) conker_native_war_near[2]++;
        for (c = 0; c < n; c++) {
            u32 id = conker_native_candidates.ids[r][c], chasers, extra;
            int w = (int)conker_native_candidates.weights[r][c], cx, cz;
            if (id >= n) break;
            if (w < 0) continue;
            chasers = native_crowd_count[id];
            if (id == own && chasers) chasers--;
            for (extra = CROWD_FREE; extra < chasers; extra++) { w += CROWD_STEP; __asm__("" : "+r"(w)); }
            if (chasers > CROWD_FREE) { conker_native_target_crowd[6] = id; conker_native_target_crowd[7] = chasers; }
            if (hunter && native_hunt_xz(id, &cx, &cz)) {
                int bx = native_hunt_abs(cx - native_hunt_bx), bz = native_hunt_abs(cz - native_hunt_bz);
                int dx = native_hunt_abs(cx - hx), dz = native_hunt_abs(cz - hz);
                if (bx < HUNT_BASE_R && bz < HUNT_BASE_R && bx + bz < HUNT_BASE_R + (HUNT_BASE_R >> 1) &&
                    (dx > HUNT_NEAR || dz > HUNT_NEAR)) {
                    w += HUNT_STEP;
                    conker_native_target_crowd[9]++;
                }
            }
            if (near && id != r && *(volatile u8*)(native_hunt_actor(id) + 0x128) != wteam &&
                *(volatile u8*)(native_hunt_actor(id) + 0x1CA) && native_hunt_xz(id, &cx, &cz)) {
                int ax = native_hunt_abs(cx - wx), az = native_hunt_abs(cz - wz);
                int d = ax > az ? ax + (az >> 1) : az + (ax >> 1);
                if (d < WAR_NEAR && (d >> 2) < w && native_relation_query(r, id, 1)) {
                    w = d >> 2;
                    conker_native_war_near[3]++;
                    conker_native_war_near[4] = r; conker_native_war_near[5] = id; conker_native_war_near[6] = (u32)d;
                }
            }
            if (id == own) {
                w -= (w >> KEEP_SHIFT) + KEEP_BONUS;
                if (w < 0) w = 0;
            }
            conker_native_candidates.weights[r][c] = (u32)w;
        }
    }
    /* Insertion sort of the valid prefix by weight (stable). */
    for (k = 1; k < c; k++) {
        u32 id = conker_native_candidates.ids[r][k], w = conker_native_candidates.weights[r][k], j = k;
        while (j && (int)conker_native_candidates.weights[r][j - 1] > (int)w) {
            conker_native_candidates.ids[r][j] = conker_native_candidates.ids[r][j - 1];
            conker_native_candidates.weights[r][j] = conker_native_candidates.weights[r][j - 1];
            j--;
        }
        if (j != k) moved = 1;
        conker_native_candidates.ids[r][j] = id;
        conker_native_candidates.weights[r][j] = w;
    }
    conker_native_target_crowd[2]++;
    if (moved) { conker_native_target_crowd[3]++; conker_native_target_crowd[5] = r; }
}
