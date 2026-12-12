/* CONKER 224 TANK AI (1.29, 4 teams and 224 tanks since 1.30).
 * Teams: index & 3. The user tells teams by the flag colour (actor+0x68 =
 * min(team,3)+1, four colours) and the TANK script keeps 4-entry team tables
 * (0x1FA8..0x1FD8, 0x215C, 0x216C), so TANK has 4 teams.
 * native_tank_pair_allied: same team, TANK with 5..224 tanks. Used by
 * native_relation_write (a set between allies becomes a clear) and
 * native_relation_query (allies read as 0): in the 1.28 match the ally's
 * turret fired at P1 through this table although its AI target never was P1. */
int native_tank_mode(void);

__attribute__((noinline)) int native_tank_pair_allied(u32 row, u32 col) {
    u32 n = COUNT;
    if (n < 5 || n > 224 || row >= n || col >= n || row == col) return 0;
    if (!native_tank_mode()) return 0;
    return (row & 3) == (col & 3);
}

/* 1.30: the TANK script (header 0x10B8, resource = script + 0x2158, decoded
 * from the 8-tank match of 1.23, tank_v28.bin.script.json) tests
 * - its relation word resource+0x20D8 with `and word,(1<<target)` at two sites
 *   (channel 0): with more than 16 tanks the word cannot hold the target bit;
 * - its presence mask resource+0x14 (0xFF with 8) with `and mask,(1<<i)` at six
 *   sites: 32 bits at most.
 * Vision is answered from the 224-row relation table (as WAR/HEIST), presence
 * is "i < COUNT" from 16 on (the retail bit below 16).
 * TRL1: magic, version, tests, high_rows, high_columns, changed, presence,
 * refusals, last_row, last_column, last_site, hits[8]. */
typedef struct {u32 magic,version,tests,high_rows,high_columns,changed,presence,refusals,last_row,last_column,last_site,hits[8];} TankRelationTests;
volatile TankRelationTests conker_native_tank_relations = {0x54524C31, 1};
__attribute__((noinline)) u32 native_tank_relation_test(u32 script, u32 next, u32 locals, u32 original) {
    static const unsigned short end[8] = {0x0E70, 0x129E, 0x061C, 0x16D6, 0x19AA, 0x1A84, 0x1F06, 0x1F5A};
    static const short local[8] = {-12, -32, 0, -4, -4, -4, -4, -8};
    static const unsigned short code[8][4] = {
        {0x0409, 0xFFEC, 0x20D8, 0xFFF0}, {0x0409, 0xFFBC, 0x20D8, 0xFFC0},
        {0x0409, 0xFFC4, 0x0014, 0xFFC8}, {0x0409, 0xFF74, 0x0014, 0xFF78},
        {0x0409, 0xFFD4, 0x0014, 0xFFD8}, {0x0409, 0xFFA4, 0x0014, 0xFFA8},
        {0x0409, 0xFFE0, 0x0014, 0xFFE4}, {0x0409, 0xFFC4, 0x0014, 0xFFC8}};
    volatile TankRelationTests* s = &conker_native_tank_relations;
    u32 resource = RESOURCE, n = COUNT, row, col, site, result, pc, k;
    if (!native_tank_mode() || n <= 16 || n > 224 || script < 0x80000000U || script > 0x807F0000U || (script & 1U) ||
        next < script || next - script > 0xFFFFU) return original;
    for (site = 0; site < 8; site++) if (next - script == end[site]) break;
    if (site == 8) return original;
    if (*(volatile unsigned short*)script != 0x10B8 || *(volatile unsigned short*)(script + 10) != 0x2158 ||
        script + 0x2158 != resource || locals < 0x80C80248U || locals > 0x80D7FFFCU || (locals & 3U)) {s->refusals++; return original;}
    pc = script + end[site] - 8;
    for (k = 0; k < 4; k++) if (*(volatile unsigned short*)(pc + k * 2) != code[site][k]) {s->refusals++; return original;}
    s->hits[site]++; s->last_site = site;
    col = site == 2 ? *(volatile u32*)(resource + 4) : *(volatile u32*)(locals + (int)local[site]);
    s->last_column = col; s->high_columns += (col >= 16 && col < 224);
    if (site >= 2) {   /* presence */
        s->presence++;
        result = col < 16 ? original : (col < n ? 1U : 0U);
        s->changed += (result != original);
        return result;
    }
    if (conker_native_relations.resource != resource || !conker_native_relations.initializations) {s->refusals++; return original;}
    row = *(volatile u32*)(resource + 4);
    if (row >= n) {s->refusals++; return original;}
    s->tests++; s->high_rows += (row >= 16); s->last_row = row;
    result = 0;
    if (col < n && (conker_native_relations.rows[row][col >> 5] & (1U << (col & 31))))
        result = col < 16 ? (1U << col) : 1U;
    s->changed += (result != original);
    return result;
}

/* 1.30: four participant loops of the TANK script stop at 16 ("Lx = Li < 16"
 * at 0x962, 0x16B8, 0x198C, 0x1A66); the others use R0x10 = COUNT. As for
 * RAPTOR/WAR/HEIST, their bound becomes COUNT (16 again with 16 or fewer).
 * Every instruction is checked first. TIN1: magic, version, patches, restores,
 * refusals, script, count, frame. */
typedef struct {u32 magic,version,patches,restores,refusals,script,count,frame;} TankInitLoops;
volatile TankInitLoops conker_native_tank_init = {0x54494E31, 1};
__attribute__((noinline)) u32 native_prepare_tank_script(u32 script) {
    static const unsigned short site[4] = {0x0962, 0x16B8, 0x198C, 0x1A66};
    static const u32 head[4] = {0x0212FF30U, 0x0212FF7CU, 0x0212FFDCU, 0x0212FFACU};
    static const unsigned short ivar[4] = {0xFFEC, 0xFFFC, 0xFFFC, 0xFFFC};
    volatile TankInitLoops* w = &conker_native_tank_init;
    u32 n = COUNT, k, cur, want, changed = 0;
    if (!native_tank_mode() || n < 2 || n > 224 || script < 0x80000000U || script > 0x807F9000U || (script & 1U)) return 0;
    volatile unsigned short* h = (volatile unsigned short*)script;
    if (h[0] != 0x10B8U || h[4] != 0x201EU || h[5] != 0x2158U || script + 0x2158U != RESOURCE) return 0;
    want = n > 16U ? n : 16U;
    for (k = 0; k < 4; k++) {
        if (*(volatile u32*)(script + site[k]) != head[k] || *(volatile unsigned short*)(script + site[k] + 4) != ivar[k]) {w->refusals++; return 0;}
        cur = *(volatile unsigned short*)(script + site[k] + 6);
        if (cur < 16U || cur > 224U) {w->refusals++; return 0;}
    }
    for (k = 0; k < 4; k++) {
        cur = *(volatile unsigned short*)(script + site[k] + 6);
        if (cur != want) {*(volatile unsigned short*)(script + site[k] + 6) = (unsigned short)want; changed = 1;}
    }
    if (changed) {if (want == 16U) w->restores++; else w->patches++; w->frame = *(volatile u32*)0x800BE9ACU;}
    w->script = script; w->count = n;
    return 1;
}

/* 1.30: with more than 16 tanks the script reads the AI side (0xE64) and the
 * target (0x11C) of every participant from the mod's 224-entry banks; the asm
 * at func_1508C5B8 only covers 5..16 tanks in the retail 16 slots. Every frame:
 * side[i] = i & 3 (bank and retail slot), and a target of the same team is
 * dropped (-1). TSD1: magic, version, frames, dropped, last_frame_count. */
volatile u32 conker_native_tank_sides[5] = {0x54534431, 1};

/* 1.35 (user: "the bots should focus on attacking instead of driving to the
 * enemy base"). In the 16-tank match the bots spent 51 % of the time in action
 * 6 (word bank 0x19C: walking to the objective) and 13 % in combat (8). A bot
 * walking (6/7) whose target (0x11C bank) is a live enemy it sees (relation
 * channel 0) drops its walking goal (bank 0xDC = -1, flag 0x5C = 1, as the
 * RAPTOR combat-route replan does) so the script picks the fight; at most once
 * every TANK_FOCUS_COOLDOWN ticks per bot. TAF1: magic, version, replans, last. */
#define TANK_FOCUS_COOLDOWN 90
volatile u32 conker_native_tank_focus[4] = {0x54414631, 1};
static unsigned short native_tank_focus_cd[224];
u32 native_relation_query(u32 row, u32 col, u32 channels);
/* 1.36 (user: "the AI still drives to the enemy bases; I asked that they just
 * kill each other"). Each frame 16 bots (round robin) take a new target.
 * 1.41 (user: "they keep shooting at it although they are outside the walls",
 * tanks piled against their own base wall). 1.36 took the nearest enemy at any
 * distance and wrote it as seen (channels 0 and 1): across a base wall the
 * nearest enemies are in the next base. Live in 1.40, the real line test
 * (VIS1, func_1508C1A4) cleared 1600 of those forced sights in 5 s and found
 * 15 new ones. Now the target is the nearest live enemy that the line test
 * already marks as seen (channel 0), and nothing is written to the vision
 * table; a bot that sees no enemy keeps its target and its walk.
 * TNT1 v2: magic, version, assignments, last bot, last enemy, cursor, none seen. */
/* 1.48 (user: "some tanks stand still aiming upwards"). Live (1.47): the
 * still tanks (e.g. team 0 at (6300,-539,-695)) were in combat with an enemy
 * they see ~1670 units away and 253 units higher, out of reach of a shell.
 * An enemy more than TANK_TARGET_DY units above or below is no longer taken;
 * a bot whose current target is that far up or down and sees no other enemy
 * drops it (target -1), so the script walks instead of aiming at a ledge.
 * TNT1 v3 word 7: targets dropped for height. */
#define TANK_TARGET_DY (150 * 256)
int native_wall_coord(u32 bits, int* out);
static int native_tank_dy(u32 a, u32 b, int* dy) {
    int ya, yb;
    if (!native_wall_coord(*(volatile u32*)(native_hunt_actor(a) + 0x18), &ya) ||
        !native_wall_coord(*(volatile u32*)(native_hunt_actor(b) + 0x18), &yb)) return 0;
    *dy = yb - ya; if (*dy < 0) *dy = -*dy;
    return 1;
}
volatile u32 conker_native_tank_nearest[8] = {0x544E5431, 3};
static void native_tank_nearest_targets(u32 resource, u32 n) {
    u32 k, i, e, best, t, cur = conker_native_tank_nearest[5];
    int x, z, ex, ez, d, bd, dy;
    if (conker_native_vectors.resource != resource || conker_native_relations.resource != resource || !conker_native_relations.initializations) return;
    for (k = 0; k < 16; k++, cur++) {
        i = cur % n;
        if (conker_native_byte_tables.roster[i] != 254 || !*(volatile u8*)(native_hunt_actor(i) + 0x1CA) || !native_hunt_xz(i, &x, &z)) continue;
        best = 0xFFFFFFFFU; bd = 0x7FFFFFFF;
        for (e = 0; e < n; e++) {
            if ((e & 3) == (i & 3) || !*(volatile u8*)(native_hunt_actor(e) + 0x1CA) || !native_relation_query(i, e, 1) || !native_hunt_xz(e, &ex, &ez)) continue;
            if (!native_tank_dy(i, e, &dy) || dy > TANK_TARGET_DY) continue;
            d = native_vis_distance(ex - x, ez - z);
            if (d < bd) {bd = d; best = e;}
        }
        if (best == 0xFFFFFFFFU) {
            conker_native_tank_nearest[6]++;
            t = conker_native_vectors.targets[i];
            if (t < n && native_tank_dy(i, t, &dy) && dy > TANK_TARGET_DY) {
                conker_native_vectors.targets[i] = 0xFFFFFFFFU;
                if (i < 16) *(volatile u32*)(resource + 0x11C + i * 4) = 0xFFFFFFFFU;
                conker_native_tank_nearest[7]++;
            }
            continue;
        }
        conker_native_vectors.targets[i] = best;
        if (i < 16) *(volatile u32*)(resource + 0x11C + i * 4) = best;
        conker_native_tank_nearest[2]++; conker_native_tank_nearest[3] = i; conker_native_tank_nearest[4] = best;
    }
    conker_native_tank_nearest[5] = cur % n;
}

/* 1.41/1.46: vertex copies of the tank models. Each tank owns copies of its
 * model's vertices (func_15084044: count*16 bytes, 3988/3984 for the tanks, at
 * actor+0x28C/+0x290 + 8*mesh, meshes < 7); func_150843AC releases them with
 * func_100043B4(p,3), which only sets the block state to 3: the heap pass
 * func_10004250 (every frame) turns 4->3->2 and frees state 2.
 * 1.41 released a replaced copy only on an actor kind change 5 -> 30. Live
 * with 1.45 (census, TANK 224, crash at ~2 min): it released 222 and refused
 * 354; just before the crash 651 copies were alive, 298 pointed to by actors
 * and 353 (1.4 MB) referenced by nothing at all (no actor field, static RAM,
 * live heap block or mod word); largest free block 26..31 KB. Respawns do not
 * always go straight from 5 to 30 frame to frame.
 * 1.46: a sweep instead. Every TANK_VTX_SWEEP frames: the pointers in every
 * pool record's fields 0x28C..0x2C3 and the shared model table 0x800D19A0
 * (0xBB entries) form the referenced set, and the block sizes of the copies
 * they point to form the copy sizes. Each heap block in state 1 with a copy
 * size that is not referenced is a suspect; a suspect found again (same data
 * pointer, still unreferenced, state 1) by the next sweep is released as the
 * game does (state 3). TVL1 v2: magic, version, sweeps, released, suspects,
 * copy sizes, last released pointer, blocks walked. */
#define TANK_POOL_RECORDS 253
#define TANK_VTX_SWEEP 15
#define TANK_VTX_REF 8192
#define TANK_VTX_SUS 4096
volatile u32 conker_native_tank_vertex[8] = {0x54564C31, 2};
static u32 native_tank_ref_key[TANK_VTX_REF], native_tank_ref_stamp[TANK_VTX_REF];
static u32 native_tank_sus_key[TANK_VTX_SUS], native_tank_sus_stamp[TANK_VTX_SUS];
static u32 native_tank_vtx_stamp, native_tank_vtx_frames, native_tank_vtx_sizes[8], native_tank_vtx_nsizes;
static u32 native_tank_vtx_hash(u32 p) {return (p >> 2) * 2654435761U;}
static void native_tank_ref_add(u32 p) {
    u32 k = native_tank_vtx_hash(p) & (TANK_VTX_REF - 1), n;
    for (n = 0; n < TANK_VTX_REF; n++, k = (k + 1) & (TANK_VTX_REF - 1)) {
        if (native_tank_ref_stamp[k] != native_tank_vtx_stamp) {native_tank_ref_stamp[k] = native_tank_vtx_stamp; native_tank_ref_key[k] = p; return;}
        if (native_tank_ref_key[k] == p) return;
    }
}
static int native_tank_ref_has(u32 p) {
    u32 k = native_tank_vtx_hash(p) & (TANK_VTX_REF - 1), n;
    for (n = 0; n < TANK_VTX_REF; n++, k = (k + 1) & (TANK_VTX_REF - 1)) {
        if (native_tank_ref_stamp[k] != native_tank_vtx_stamp) return 0;
        if (native_tank_ref_key[k] == p) return 1;
    }
    return 1;   /* full table: treat as referenced */
}
/* 1 = it was a suspect of the previous sweep (release it); else it becomes one now. */
static int native_tank_sus_check(u32 p) {
    u32 k = native_tank_vtx_hash(p) & (TANK_VTX_SUS - 1), n, s;
    for (n = 0; n < TANK_VTX_SUS; n++, k = (k + 1) & (TANK_VTX_SUS - 1)) {
        s = native_tank_sus_stamp[k];
        if (s != native_tank_vtx_stamp && s != native_tank_vtx_stamp - 2) {native_tank_sus_stamp[k] = native_tank_vtx_stamp; native_tank_sus_key[k] = p; return 0;}
        if (native_tank_sus_key[k] == p) {
            if (s == native_tank_vtx_stamp - 2) {native_tank_sus_stamp[k] = 0; return 1;}
            return 0;
        }
    }
    return 0;
}
static int native_tank_heap_ram(u32 a) {return a >= 0x80000000U && a < 0x807FFFF0U && !(a & 3);}
__attribute__((noinline)) void native_tank_vertex_sweep(void) {
    volatile u32* s = conker_native_tank_vertex;
    u32 i, off, p, h, next, tag, size, k, walked = 0;
    native_tank_vtx_stamp += 2;   /* previous sweep = stamp - 2; stamp 0 marks a free suspect slot */
    if (native_tank_vtx_stamp < 4) native_tank_vtx_stamp = 4;
    s[2]++;
    for (i = 0; i < 0xBB; i++) {p = *(volatile u32*)(0x800D19A0U + i * 4); if (p) native_tank_ref_add(p);}
    for (i = 0; i < TANK_POOL_RECORDS; i++) {
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        for (off = 0x28C; off < 0x2C4; off += 4) {
            p = *(volatile u32*)(actor + off);
            if (!native_tank_heap_ram(p) || p < 0x8000000CU) continue;
            native_tank_ref_add(p);
            tag = *(volatile u32*)(p - 4);
            if (!(tag >> 24)) continue;
            size = tag & 0xFFFFFFU;
            for (k = 0; k < native_tank_vtx_nsizes && native_tank_vtx_sizes[k] != size; k++) {}
            if (k == native_tank_vtx_nsizes && k < 8 && size >= 256 && size <= 0x10000) native_tank_vtx_sizes[native_tank_vtx_nsizes++] = size;
        }
    }
    s[5] = native_tank_vtx_nsizes;
    if (!native_tank_vtx_nsizes) return;
    h = *(volatile u32*)0x800380B4U;
    while (native_tank_heap_ram(h) && walked < 60000) {
        walked++;
        tag = *(volatile u32*)(h + 8); size = tag & 0xFFFFFFU;
        if ((tag >> 24) == 1) {
            for (k = 0; k < native_tank_vtx_nsizes && native_tank_vtx_sizes[k] != size; k++) {}
            if (k < native_tank_vtx_nsizes && !native_tank_ref_has(h + 12)) {
                if (native_tank_sus_check(h + 12)) {
                    *(volatile u32*)(h + 8) = size | (3U << 24);
                    s[3]++; s[6] = h + 12;
                } else s[4]++;
            }
        }
        next = *(volatile u32*)h;
        if (!next || next <= h) break;
        h = next;
    }
    s[7] = walked;
}
/* 1.47 probe TMV1 (user: "some walls I climb at once instead of stopping").
 * The 1.45 wall guard never ran in TANK (1.46 match: every WFLR counter 0
 * while native_wall_actor accepts the tanks): tanks do not move through
 * func_1504CB98. func_15058898 also queries the floor (func_1510E8BC, out at
 * sp+0x7C) and aims the turret (func_1505DADC). After its first floor query
 * (0x15058A20) this counts the callers by kind and, for tanks, the floors
 * more than 50 units above the tank. TMV1: magic, version, calls, tank calls,
 * other calls, tank rises > 50, P1 rises > 50, last other kind, largest rise,
 * last rising tank. */
volatile u32 conker_native_tank_move[10] = {0x544D5631, 1};
__attribute__((noinline)) void native_tank_move_probe(u32 actor, u32 floor_ptr) {
    volatile u32* s = conker_native_tank_move;
    u32 base = (u32)conker_native_actor_state.pool, kind, i;
    int y, floor, rise;   /* units * 256 (native_wall_coord: no FPU, as the wall guard) */
    if (!native_tank_mode()) return;
    s[2]++;
    if (actor < base || actor >= base + TANK_POOL_RECORDS * 812 || floor_ptr < 0x80000000U || floor_ptr > 0x807FFFFCU) return;
    kind = *(volatile u32*)actor;
    if (kind != 30) {s[4]++; s[7] = kind; return;}
    s[3]++;
    i = (actor - base) / 812;
    if (!native_wall_coord(*(volatile u32*)(actor + 0x18), &y) || !native_wall_coord(*(volatile u32*)floor_ptr, &floor)) return;
    rise = floor - y;
    if (rise > 50 * 256 && rise < 16000 * 256) {
        s[5]++; if (!i) s[6]++; s[9] = i;
        if ((u32)(rise >> 8) > s[8]) s[8] = (u32)(rise >> 8);
    }
}
/* 1.48 tank wall guard (TWG1). Live (1.47, TMV1): every func_15058898 call was
 * a tank (27385 in 60 s), and 231 floors came back more than 50 units above
 * the tank (largest 1193): the climbs the user sees. func_15058898 ends by
 * storing the floor of this frame at actor+0x180 (0x15058E8C, from sp+0x7C)
 * after its floor queries (func_1510E8BC: triangle data at +0x184..). Before
 * that store, for tanks (kind 30, participants < COUNT, TANK > 16): a tank on
 * the ground (|y - old floor| <= 50) whose new floor is more than 50 units
 * above the old one is put back where it was on its last accepted frame
 * (X/Z and the words +0x184..+0x1C4) and keeps the old floor: it stops at the
 * wall instead of climbing it. Steps of more than 64 units on X or Z
 * (respawn, teleport) are accepted. TWG1: magic, version, checks, blocked,
 * accepted, last blocked tank, largest blocked rise. */
#define TANK_WALL_RISE (50 * 256)
#define TANK_WALL_WORDS 17   /* +0x184..+0x1C4 */
typedef struct {u32 valid, x, z, words[TANK_WALL_WORDS];} TankWallRow;
static TankWallRow native_tank_wall_rows[224];
volatile u32 conker_native_tank_wall[7] = {0x54574731, 1};
__attribute__((noinline)) void native_tank_floor_guard(u32 actor, u32 floor_ptr) {
    volatile u32* s = conker_native_tank_wall;
    u32 base = (u32)conker_native_actor_state.pool, i, j, n = COUNT;
    int x, z, y, f0, f1, ox, oz;
    TankWallRow* r;
    if (!native_tank_mode() || n <= 16 || n > 224) return;
    if (actor < base || actor >= base + n * 812 || (actor - base) % 812 || floor_ptr < 0x80000000U || floor_ptr > 0x807FFFFCU) return;
    if (*(volatile u32*)actor != 30) return;
    i = (actor - base) / 812; r = &native_tank_wall_rows[i];
    if (!native_wall_coord(*(volatile u32*)(actor + 0x14), &x) || !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z) ||
        !native_wall_coord(*(volatile u32*)(actor + 0x18), &y) || !native_wall_coord(*(volatile u32*)(actor + 0x180), &f0) ||
        !native_wall_coord(*(volatile u32*)floor_ptr, &f1)) return;
    s[2]++;
    if (r->valid && native_wall_coord(r->x, &ox) && native_wall_coord(r->z, &oz) &&
        x - ox <= 64 * 256 && ox - x <= 64 * 256 && z - oz <= 64 * 256 && oz - z <= 64 * 256 &&
        f1 - f0 > TANK_WALL_RISE && f1 - f0 < 16000 * 256 && y - f0 <= TANK_WALL_RISE && f0 - y <= TANK_WALL_RISE) {
        *(volatile u32*)(actor + 0x14) = r->x;
        *(volatile u32*)(actor + 0x1C) = r->z;
        for (j = 0; j < TANK_WALL_WORDS; j++) *(volatile u32*)(actor + 0x184 + j * 4) = r->words[j];
        *(volatile u32*)floor_ptr = *(volatile u32*)(actor + 0x180);
        s[3]++; s[5] = i;
        if ((u32)((f1 - f0) >> 8) > s[6]) s[6] = (u32)((f1 - f0) >> 8);
        return;
    }
    r->valid = 1; r->x = *(volatile u32*)(actor + 0x14); r->z = *(volatile u32*)(actor + 0x1C);
    for (j = 0; j < TANK_WALL_WORDS; j++) r->words[j] = *(volatile u32*)(actor + 0x184 + j * 4);
    s[4]++;
}
__attribute__((noinline)) void native_tank_vertex_release(u32 resource) {
    (void)resource;
    if (++native_tank_vtx_frames < TANK_VTX_SWEEP) return;
    native_tank_vtx_frames = 0;
    native_tank_vertex_sweep();
}
void native_relation_write(u32 row, u32 col, u32 channels, u32 set);static void native_tank_attack_focus(u32 resource, u32 n) {
    u32 i, t, action, el = *(volatile u32*)0x800BE9E4;
    if (!el || el > 30 || conker_native_word_banks.resource != resource || conker_native_vectors.resource != resource) return;
    for (i = 0; i < n; i++) {
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        if (native_tank_focus_cd[i]) {native_tank_focus_cd[i] = native_tank_focus_cd[i] > el ? native_tank_focus_cd[i] - el : 0; continue;}
        if (conker_native_byte_tables.roster[i] != 254 || !*(volatile u8*)(actor + 0x1CA)) continue;
        action = conker_native_word_banks.banks[6][i];
        if (action != 6 && action != 7) continue;
        t = conker_native_vectors.targets[i];
        if (t >= n || t == i || (t & 3) == (i & 3)) continue;
        if (!*(volatile u8*)((u32)&conker_native_actor_state.pool[t * 812] + 0x1CA) || !native_relation_query(i, t, 1)) continue;
        conker_native_word_banks.banks[3][i] = 0xFFFFFFFFU;
        conker_native_vectors.flags[i] = 1;
        if (i < 16) {*(volatile u32*)(resource + 0xDC + i * 4) = 0xFFFFFFFFU; *(volatile u32*)(resource + 0x5C + i * 4) = 1;}
        native_tank_focus_cd[i] = TANK_FOCUS_COOLDOWN;
        conker_native_tank_focus[2]++; conker_native_tank_focus[3] = i;
    }
}
RECOMP_HOOK_RETURN("func_1501BBB8") void native_tank_frame(void) {
    u32 resource = RESOURCE, n = COUNT, i, t;
    volatile u32 *sides, *targets;
    if (n <= 16 || n > 224 || !native_tank_mode() || resource < 0x80000000U || resource > 0x807FE600U) return;
    sides = native_word_bank(resource, 0xE64U);
    targets = conker_native_vectors.resource == resource ? conker_native_vectors.targets : (volatile u32*)0;
    conker_native_tank_sides[2]++;
    for (i = 0; i < n; i++) {
        if (sides) sides[i] = i & 3;
        if (i < 16) *(volatile u32*)(resource + 0xE64 + i * 4) = i & 3;
        if (targets) {
            t = targets[i];
            if (t < n && t != i && (t & 3) == (i & 3)) {targets[i] = 0xFFFFFFFFU; conker_native_tank_sides[3]++;}
        }
        if (i < 16) {
            t = *(volatile u32*)(resource + 0x11C + i * 4);
            if (t < n && t != i && (t & 3) == (i & 3)) *(volatile u32*)(resource + 0x11C + i * 4) = 0xFFFFFFFFU;
        }
    }
    conker_native_tank_sides[4] = n;
    native_tank_attack_focus(resource, n);
    native_tank_nearest_targets(resource, n);
    native_tank_vertex_release(resource);
}

/* 1.30: TANK menu with more than 4 players (func_151E1214, asm at 0x151E1678):
 * instead of one label per player (224 labels run off the screen) the four
 * teams and their sizes, in the team colours (0x800ABA90 + team*4, as the
 * HEIST bag counter), on the same row (y 0x82). Team t has (total+3-t)/4. */
void func_1504332C(int r, int g, int b, int a);
void func_15042D94(int x, int y, int flags, const char* fmt, int a, int b);
static const char native_tank_team_fmt[4] = "%d";
volatile u32 conker_native_tank_menu[6] = {0x544D4E31, 1};
void native_tank_menu_teams(u32 total) {
    u32 t;
    if (total > 224) total = 224;
    /* 1.49 (user: "take the colours off the TANK numbers"): all four in white. */
    func_1504332C(0xFF, 0xFF, 0xFF, 0xFF);
    for (t = 0; t < 4; t++)
        func_15042D94(80 + (int)t * 48, 0x82, 1, native_tank_team_fmt, (int)((total + 3 - t) / 4), 0);
    func_1504332C(0xFF, 0xFF, 0xFF, 0xFF);
    conker_native_tank_menu[2]++; conker_native_tank_menu[3] = total;
}

/* 1.34: TANK with more than 16 tanks is won by kills, per team (user: 200
 * kills, 56 tanks per team with 224). The retail end check (func_151E565C)
 * decides with 16-bit masks of who is still in (0x800D18A0) and ended
 * 224-tank matches at once. Its entry asks this gate: while no team (index &
 * 3) has TANK_TEAM_KILL_GOAL kills summed over its tanks (game descriptor
 * +0x46 + 2i for i < 16, conker_native_war_scores[i] from 16 on) the match goes
 * on (1 = skip the retail check); at the goal the retail check runs and ends it.
 * TGL1: magic, version, goal, gated, released, best team kills, best team. */
#define TANK_TEAM_KILL_GOAL 200U
extern volatile unsigned short conker_native_war_scores[448];
volatile u32 conker_native_tank_goal[7] = {0x54474C31, 2, TANK_TEAM_KILL_GOAL};
__attribute__((noinline)) int native_tank_goal_gate(void) {
    volatile u32* s = conker_native_tank_goal;
    u32 n = COUNT, g = *(volatile u32*)0x8008FDD4, i, v, sum[4] = {0, 0, 0, 0}, best = 0, who = 0;
    if (n <= 16 || n > 224 || g < 0x80000000U || g > 0x807FFF80U || !native_tank_mode()) return 0;
    if (*(volatile signed char*)0x800E0C20) return 0;   /* already over: keep the retail answer */
    for (i = 0; i < n; i++) {
        v = i < 16 ? *(volatile unsigned short*)(g + 0x46 + i * 2) : conker_native_war_scores[i];
        if (v < 10000U) sum[i & 3] += v;
    }
    for (i = 0; i < 4; i++) if (sum[i] > best) {best = sum[i]; who = i;}
    s[5] = best; s[6] = who;
    if (best < TANK_TEAM_KILL_GOAL) {s[3]++; return 1;}
    s[4]++;
    return 0;
}
/* 1.36 (user: "there is no UI with each team's kills"): the TANK HUD
 * (func_150918EC, asm at its entry) first draws the four team kill totals
 * (index & 3; same sums as the 200-kill goal) in the team colours along the
 * top of the screen, "%d" each, x 80/128/176/224, y 0x0C. TANK with 5..224.
 * THK1: magic, version, draws, totals[4]. */
static const char native_tank_kills_fmt[4] = "%d";
volatile u32 conker_native_tank_hud[7] = {0x54484B31, 1};
void native_tank_hud_kills(void) {
    u32 n = COUNT, g = *(volatile u32*)0x8008FDD4, i, v, sum[4] = {0, 0, 0, 0};
    if (n < 5 || n > 224 || g < 0x80000000U || g > 0x807FFF80U || !native_tank_mode()) return;
    for (i = 0; i < n; i++) {
        v = i < 16 ? *(volatile unsigned short*)(g + 0x46 + i * 2) : conker_native_war_scores[i];
        if (v < 10000U) sum[i & 3] += v;
    }
    for (i = 0; i < 4; i++) {
        const volatile unsigned char* rgb = (const volatile unsigned char*)(0x800ABA90 + i * 4);
        func_1504332C(rgb[0], rgb[1], rgb[2], 0xFF);
        func_15042D94(80 + (int)i * 48, 0x0C, 1, native_tank_kills_fmt, (int)sum[i], 0);
        conker_native_tank_hud[3 + i] = sum[i];
    }
    func_1504332C(0xFF, 0xFF, 0xFF, 0xFF);
    conker_native_tank_hud[2]++;
}
/* 1.38 shell probes (see native_raptor128_support.py): OBJ1 / DYN1 = magic, version, index, sentinel count, then 64 x 4 words. */
volatile u32 conker_native_obj_probe[260] = {0x4F424A31, 1};
volatile u32 conker_native_dyn_probe[260] = {0x44594E31, 1};
