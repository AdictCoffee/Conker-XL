/* v12: the temple wall corner near (2651,-701)/(2492,-784) contains faces whose
 * vertices share X/Z at different heights. The floor search can pick one of
 * them, so an actor "stands" anywhere up the wall (captured Y 113..939).
 * A face with no area seen from above is never a floor: when the new floor
 * descriptor is such a face and the projected floor rises, the RAPTOR wall
 * guard rolls the step back exactly as it does for a false roof projection.
 *
 * v12b: the live v12 test showed bots at Y71 whose *saved* floor already was
 * that face (its bottom edge lies on the ground, so retail accepted it without
 * a rise). Rolling the step back restored the face again and froze them.
 * When the saved floor is itself vertical, keep the horizontal step and only
 * hold the floor height; retail wall collision still stops the body, and the
 * floor search finds the real ground once the actor leaves that edge.
 *
 * v12c: the live v12b test showed four cavemen frozen in a line on the base
 * edge of that face, (2492,-784)-(2651,-701). Their step was rejected by the
 * false *roof* projection branch (not the vertical rise one), and the slide /
 * detour cannot use a vertical saved floor, so the whole step was reverted
 * every frame. For that case keep the step component along the base edge and
 * push two units out of the wall, away from the rejected step; the saved
 * floor, ceiling and floor height are restored as usual. Off that edge the
 * floor search finds the real ground and the normal slide/detour apply. */
typedef struct {
    u32 magic, version, checks, vertical, rejected, last_actor, last_floor, last_old_floor, kept,
        edge_steps, last_edge;
} WallVerticalStats;
volatile WallVerticalStats conker_native_wall_vertical = {0x57565431, 3};
volatile u32 native_wall_vertical_pending;

static int wall_face_vertical(const volatile u32* words) {
    int wx[3], wz[3], longest = 0;
    for (u32 i = 0; i < 3; i++) {
        wx[i] = wall_vertex(words, i * 3);
        wz[i] = wall_vertex(words, i * 3 + 2);
    }
    int area = wall_xz_area(wx, wz, &longest);
    return longest >= 0 && (area < 0 ? -area : area) <= longest;
}

__attribute__((noinline)) u32 native_wall_vertical_rise(u32 actor, int floor, int old_floor, u32 index) {
    volatile WallVerticalStats* stats = &conker_native_wall_vertical;
    stats->checks++;
    if (floor - old_floor <= 256 || floor >= 16000 * 256 || old_floor <= -16000 * 256) return 0;
    if (!wall_face_vertical((const volatile u32*)(actor + 0x18C))) return 0;
    stats->vertical++;
    stats->rejected++;
    stats->last_actor = index;
    stats->last_floor = (u32)floor;
    stats->last_old_floor = (u32)old_floor;
    native_wall_vertical_pending = index + 1;
    return 1;
}

/* Called by the guard after a vertical rise was rejected for this actor. */
__attribute__((noinline)) u32 native_wall_vertical_keep(const volatile u32* saved_floor, u32 index) {
    if (native_wall_vertical_pending != index + 1) return 0;
    native_wall_vertical_pending = 0;
    if (!wall_face_vertical(saved_floor + 3)) return 0;
    conker_native_wall_vertical.kept++;
    return 1;
}

/* Positions are in 1/256 units on entry (as in the guard); chosen[] receives
 * float bits. Returns 1 when a step along/out of the vertical saved floor was
 * produced. */
__attribute__((noinline)) u32 native_wall_vertical_edge_step(u32 index, const volatile u32* saved_floor,
                                                            int x, int z, int old_x, int old_z,
                                                            u32* chosen) {
    if (!wall_face_vertical(saved_floor + 3)) return 0;
    int wx[3], wz[3];
    for (u32 i = 0; i < 3; i++) {
        wx[i] = wall_vertex(saved_floor + 3, i * 3);
        wz[i] = wall_vertex(saved_floor + 3, i * 3 + 2);
    }
    /* Base edge direction: the longest XZ edge of the face (world units). */
    int ex = 0, ez = 0, best = 0;
    for (u32 i = 0; i < 3; i++) {
        u32 j = i == 2 ? 0 : i + 1;
        int dx = wx[j] - wx[i], dz = wz[j] - wz[i];
        int length = (dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz);
        if (length > best) { best = length; ex = dx; ez = dz; }
    }
    if (best < 4) return 0;
    /* Keep everything in 32-bit ints (no 64-bit division in the mod). */
    while (best > 256) {
        ex /= 2; ez /= 2;
        best = (ex < 0 ? -ex : ex) + (ez < 0 ? -ez : ez);
    }
    x >>= 5; z >>= 5; old_x >>= 5; old_z >>= 5;           /* eighths */
    int sx = x - old_x, sz = z - old_z;                     /* |s| <= 512 */
    int dd = ex * ex + ez * ez;
    int along = sx * ex + sz * ez;
    int tx = along * ex / dd, tz = along * ez / dd;
    /* Outward normal: opposite to the rejected step's component into the wall. */
    int nx = -ez, nz = ex;
    int into = sx * nx + sz * nz;
    if (into > 0) { nx = -nx; nz = -nz; }
    int px = 0, pz = 0;
    /* Push only when the step really points across the edge (>~2 eighths). */
    if (into > 2 * best || into < -2 * best) {
        px = nx * 16 / best;
        pz = nz * 16 / best;
    }
    if (!tx && !tz && !px && !pz) return 0;
    chosen[0] = wall_position_bits(old_x + tx + px);
    chosen[1] = wall_position_bits(old_z + tz + pz);
    conker_native_wall_vertical.edge_steps++;
    conker_native_wall_vertical.last_edge = index;
    return 1;
}

/* v13e: virtual walls at ledges into the void. In the first long224 match
 * 80 actors (and P1) walked through the arena's boundary walls at z=+-1524 and
 * z~+-2100 and fell forever; the guard above only rejects impossible rises.
 * A grounded actor (on its saved floor) whose horizontal step leads to no
 * floor, or to a floor more than800 units lower, keeps its previous position,
 * height and floor, as if it had touched a wall. Jumps (not grounded) and
 * ordinary ledges (castle walls are ~760 high) are unchanged. */
volatile u32 conker_native_wall_void[8] = {0x57564431, 2};
int native_war_mode(void);
int native_heist_mode(void);
int native_tank_mode(void);
/* HEIST 1.18: void rescue. Measured in a 224 HEIST (frame-level trace): at
 * the hole edges (e.g. (957,-1612), (690,-1845), (-1218,-1916)) the floor query
 * returns "no floor" (-10000) under an actor that has NOT moved (the step guard
 * above had just held it at the edge). A zero step is ignored above and on the
 * next frame the saved floor is already the void, so the actor falls (25 falls
 * in 120 s). Each actor keeps a safe grounded spot 48..96 units back along its
 * path (start-of-frame data: position, ceiling, floor descriptors); when the
 * new floor is the void and the actor is still within 300 units of that spot
 * and less than 400 below it, it is put back there. HEIST only. */
typedef struct {u32 pos[3]; u32 ceiling; u32 floor[18];} VoidSafeSlot;
typedef struct {u32 valid, age; VoidSafeSlot cand, safe;} VoidSafeRow;
volatile VoidSafeRow conker_native_void_safe[224];
/* magic, version, updates, rescues, last_actor, last_y, last_safe_y, refused */
volatile u32 conker_native_void_rescue[8] = {0x48565231, 1};
static void void_slot_from_row(volatile VoidSafeSlot* s, volatile WallFloorRow* b) {
    for (u32 j = 0; j < 3; j++) s->pos[j] = b->position[j];
    s->ceiling = b->ceiling;
    for (u32 j = 0; j < 18; j++) s->floor[j] = b->floor[j];
}
static void void_slot_copy(volatile VoidSafeSlot* d, volatile VoidSafeSlot* s) {
    for (u32 j = 0; j < 3; j++) d->pos[j] = s->pos[j];
    d->ceiling = s->ceiling;
    for (u32 j = 0; j < 18; j++) d->floor[j] = s->floor[j];
}
static u32 native_wall_void_rescue(u32 actor, u32 frame, volatile WallFloorRow* b, u32 index, u32 candidate) {
    volatile VoidSafeRow* v;
    int by, bf, bx, bz, cx, cz, x, y, z, sx, sy, sz, floor;
    if (index >= 224 || !native_heist_mode()) return 0;
    v = &conker_native_void_safe[index];
    if (v->age < 0x7FFFFFFF) v->age++;
    int now_void = !native_wall_coord(candidate, &floor) || floor <= -9000 * 256;
    /* Remember a safe spot from the start-of-frame state. */
    if (!now_void && native_wall_coord(b->position[0], &bx) && native_wall_coord(b->position[1], &by) &&
        native_wall_coord(b->position[2], &bz) && native_wall_coord(b->floor[0], &bf) &&
        bf > -9000 * 256 && bf < 16000 * 256 && by - bf <= 16 * 256 && bf - by <= 16 * 256) {
        if (!v->valid) {
            void_slot_from_row(&v->cand, b); void_slot_from_row(&v->safe, b); v->valid = 1;
        } else if (native_wall_coord(v->cand.pos[0], &cx) && native_wall_coord(v->cand.pos[2], &cz)) {
            int dx = bx - cx, dz = bz - cz;
            if (dx < 0) dx = -dx;
            if (dz < 0) dz = -dz;
            if (dx >= 48 * 256 || dz >= 48 * 256) {
                void_slot_copy(&v->safe, &v->cand); void_slot_from_row(&v->cand, b);
                conker_native_void_rescue[2]++;
            }
        }
        v->age = 0;
        return 0;
    }
    if (!now_void || !v->valid || v->age > 600) return 0;
    if (!native_wall_coord(*(volatile u32*)(actor + 0x14), &x) || !native_wall_coord(*(volatile u32*)(actor + 0x18), &y) ||
        !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z) || !native_wall_coord(v->safe.pos[0], &sx) ||
        !native_wall_coord(v->safe.pos[1], &sy) || !native_wall_coord(v->safe.pos[2], &sz))
        return 0;
    if (x - sx > 300 * 256 || sx - x > 300 * 256 || z - sz > 300 * 256 || sz - z > 300 * 256 || y < sy - 400 * 256) {
        conker_native_void_rescue[7]++;
        return 0;
    }
    conker_native_void_rescue[5] = *(volatile u32*)(actor + 0x18);
    for (u32 j = 0; j < 3; j++) *(volatile u32*)(actor + 0x14 + j * 4) = v->safe.pos[j];
    *(volatile u32*)(actor + 0x118) = v->safe.ceiling;
    for (u32 j = 0; j < 18; j++) *(volatile u32*)(actor + 0x180 + j * 4) = v->safe.floor[j];
    *(volatile u32*)(frame + 0xBC) = v->safe.floor[0];
    void_slot_copy(&v->cand, &v->safe);
    conker_native_void_rescue[3]++;
    conker_native_void_rescue[4] = index;
    conker_native_void_rescue[6] = v->safe.pos[1];
    return 1;
}
__attribute__((noinline)) u32 native_wall_void_step(u32 actor, u32 frame, volatile void* row, u32 index, u32 candidate) {
    volatile WallFloorRow* b = (volatile WallFloorRow*)row;
    int y, old_y, old_floor, x, z, old_x, old_z, floor, has_floor;
    conker_native_wall_void[2]++;
    if (native_wall_void_rescue(actor, frame, b, index, candidate)) return 1;
    if (!native_wall_coord(*(volatile u32*)(actor + 0x18), &y) || !native_wall_coord(b->position[1], &old_y) ||
        !native_wall_coord(b->floor[0], &old_floor) || !native_wall_coord(*(volatile u32*)(actor + 0x14), &x) ||
        !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z) || !native_wall_coord(b->position[0], &old_x) ||
        !native_wall_coord(b->position[2], &old_z))
        return 0;
    /* v13f: the previous position must stand over a real floor (the game
     * reports "no floor" as -10000). Airborne actors (jumps, knock-backs) may
     * not move horizontally into the void either; their vertical motion stays. */
    if (old_floor <= -9000 * 256 || old_floor >= 16000 * 256) return 0;
    int grounded = old_y - old_floor <= 16 * 256 && old_floor - old_y <= 16 * 256;
    int dx = x - old_x, dz = z - old_z;
    if (dx > 64 * 256 || dx < -64 * 256 || dz > 64 * 256 || dz < -64 * 256 || (!dx && !dz)) return 0;
    has_floor = native_wall_coord(candidate, &floor);
    int is_void = !has_floor || floor <= -9000 * 256;
    /* WAR 1.16: the WAR map has real drops deeper than 800 (ledges and
     * platforms over lower ground, e.g. -13 -> -1542). The deep-drop wall
     * froze bots on those edges (WVD1: ~70 blocks/s, bots 13/54 still at
     * (-633,321)/(-680,288) for 120 s). In TOTAL WAR / COLORS only a step into
     * no floor at all is a wall; RAPTOR keeps the 800 limit. */
    /* HEIST 1.0: same rule in HEIST (mode 0); its void edges keep the wall. */
    /* 1.45: TANK too (its wall guard is new; only a step into no floor is a wall). */
    if (!is_void && (native_war_mode() || native_heist_mode() || native_tank_mode())) return 0;
    if (!is_void && (!grounded || floor >= old_floor - 800 * 256)) return 0;
    *(volatile u32*)(actor + 0x14) = b->position[0];
    if (grounded) *(volatile u32*)(actor + 0x18) = b->position[1];
    else conker_native_wall_void[7]++;
    *(volatile u32*)(actor + 0x1C) = b->position[2];
    *(volatile u32*)(actor + 0x118) = b->ceiling;
    for (u32 j = 0; j < 18; j++) *(volatile u32*)(actor + 0x180 + j * 4) = b->floor[j];
    *(volatile u32*)(frame + 0xBC) = b->floor[0];
    conker_native_wall_void[3]++;
    conker_native_wall_void[4] = index;
    conker_native_wall_void[5] = candidate;
    conker_native_wall_void[6] = b->floor[0];
    return 1;
}
