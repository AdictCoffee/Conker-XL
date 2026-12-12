/* v13i: visibility of nearby enemies. The bots only fight what the relation
 * table REL6 marks as seen (bit (1<<e) of channel 0 = line clear and inside the
 * nav graph, channel 1 = line clear): the candidate lists double the weight of
 * enemies not seen (func_1508A1BC) and the script's target/attack checks read
 * the same bits. Retail refreshes them in func_1508C5B8 with a round robin of
 * 4 pairs per call (plus the 3 nearest unseen enemies of each human). With 16
 * players that covers the 64 enemy pairs in about half a second; with 179/45
 * there are 8055 pairs, so a bot standing next to an enemy could wait up to a
 * minute before "seeing" it (user video, 25-11-2026: most bots stood beside
 * enemies without attacking, the ones near P1 fought).
 * After each refreshed candidate row r (14 per frame, every row each 16
 * frames as with 16 players) the bot r re-checks, with the retail line test
 * func_1508C1A4, its VIS_NEAREST nearest enemies within VIS_RANGE and its
 * current target. Bits are cleared first, as func_1508C5B8 does, so lost
 * sight is also refreshed. VIS1: magic,version,rows,checks,seen_now,lost,
 * seen_after,clear_after,target_checks,last_row,last_enemy,last_distance. */
#define VIS_NEAREST 3
#define VIS_RANGE 4000
volatile u32 conker_native_visibility[12] = {0x56495331, 1};
void func_1508C1A4(int a, int b);
void native_relation_write(u32 row, u32 col, u32 channels, u32 set);
u32 native_relation_query(u32 row, u32 col, u32 channels);

/* Octagonal distance without a multiply: max + min/2 (overestimates <12%). */
static int native_vis_distance(int dx, int dz) {
    dx = native_hunt_abs(dx); dz = native_hunt_abs(dz);
    return dx > dz ? dx + (dz >> 1) : dz + (dx >> 1);
}
static void native_vis_check(u32 r, u32 e, int d) {
    u32 before = native_relation_query(r, e, 1) != 0, after;
    native_relation_write(r, e, 3, 0);
    native_relation_write(e, r, 3, 0);
    func_1508C1A4((int)r, (int)e);
    after = native_relation_query(r, e, 1) != 0;
    conker_native_visibility[3]++;
    if (after && !before) conker_native_visibility[4]++;
    if (before && !after) conker_native_visibility[5]++;
    if (after) conker_native_visibility[6]++;
    if (native_relation_query(r, e, 2)) conker_native_visibility[7]++;
    conker_native_visibility[9] = r; conker_native_visibility[10] = e; conker_native_visibility[11] = (u32)d;
}

__attribute__((noinline)) void native_candidate_visibility(void) {
    u32 resource = RESOURCE, n = COUNT, r, c, k, own, pick[VIS_NEAREST], np = 0, team;
    int pd[VIS_NEAREST], rx, rz, cx, cz, d;
    if (n <= 16 || n > RAPTOR_PARTICIPANTS || resource < 0x80000000U || resource > 0x807FE600U ||
        conker_native_candidates.resource != resource || !conker_native_candidates.initializations ||
        conker_native_relations.resource != resource || !conker_native_relations.initializations)
        return;
    r = *(volatile u8*)(resource + 0x1704);
    if (r >= n || !*(volatile u8*)(native_hunt_actor(r) + 0x1CA) || !native_hunt_xz(r, &rx, &rz)) return;
    team = *(volatile u8*)(native_hunt_actor(r) + 0x128);
    conker_native_visibility[2]++;
    for (c = 0; c < n; c++) {
        u32 id = conker_native_candidates.ids[r][c];
        if (id >= n) break;
        if (id == r || *(volatile u8*)(native_hunt_actor(id) + 0x128) == team ||
            !*(volatile u8*)(native_hunt_actor(id) + 0x1CA) || !native_hunt_xz(id, &cx, &cz))
            continue;
        d = native_vis_distance(cx - rx, cz - rz);
        if (d > VIS_RANGE) continue;
        /* keep the VIS_NEAREST smallest, sorted */
        k = np < VIS_NEAREST ? np++ : VIS_NEAREST;
        if (k == VIS_NEAREST) { if (d >= pd[VIS_NEAREST - 1]) continue; k = VIS_NEAREST - 1; }
        while (k && pd[k - 1] > d) { pd[k] = pd[k - 1]; pick[k] = pick[k - 1]; k--; }
        pd[k] = d; pick[k] = id;
    }
    for (k = 0; k < np; k++) native_vis_check(r, pick[k], pd[k]);
    own = conker_native_vectors.targets[r];
    if (own < n && own != r && *(volatile u8*)(native_hunt_actor(own) + 0x128) != team &&
        *(volatile u8*)(native_hunt_actor(own) + 0x1CA) && native_hunt_xz(own, &cx, &cz)) {
        for (k = 0; k < np && pick[k] != own; k++) {}
        if (k == np) { native_vis_check(r, own, native_vis_distance(cx - rx, cz - rz)); conker_native_visibility[8]++; }
    }
}
