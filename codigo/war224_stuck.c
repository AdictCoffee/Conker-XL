/* WAR 1.15/1.17: stuck bots in TOTAL WAR / COLORS.
 * 1.15 (1.14 match): bots in combat (action 8) stood still without a single
 * damage event while the relation table said they saw their target (the
 * retail line test passes through some walls); a few bots walking to a node
 * (actions 6/7) stayed pinned.
 * 1.17 (1.16 match and user report):
 *  - bot 163 stood 35 s in combat with no weapon in hand, outside the 1.15 rule
 *    (guns only). Any weapon now counts: guns as before (no damage event of
 *    its own), other weapons (melee, unarmed, rockets and the 0x16 whose hits
 *    are attributed to other actors) when the target's health does not drop
 *    for WSK_COMBAT_OTHER ticks;
 *  - "the killer keeps hitting a target that already died": in combat with a
 *    target whose health is 0 (death animation), the target is blocked at once
 *    for WSK_DEAD ticks, so the AI switches target. Measured: the retail bots
 *    1..15 do the same (28-35% of their combat samples, ~3 s each) and the
 *    bots 16+ 21%; the dead-target rule applies to every bot (not to humans).
 * A blocked target has its relation bits cleared and native_relation_write
 * refuses to set them while the block lasts.
 *  - Walking: a bot 16+ in action 6/7 that moves less than WSK_STILL units for
 *    WSK_WALK ticks drops its goal (word bank 3 = -1, flag 1).
 * Damage events per attacker come from the DMG1 hook at func_1505D024
 * (conker_native_war_hits). WSK1 v2: magic, version, ticks, combat blocks,
 * walk replans, last bot, last target, refused relation sets; after the rows
 * and the block tables, dead-target blocks. */
#define WSK_STILL 24
#define WSK_COMBAT 240
#define WSK_COMBAT_OTHER 480
#define WSK_WALK 240
#define WSK_BLOCK 360
#define WSK_DEAD 300
#define WSK_COOLDOWN 150
typedef struct {u32 mode, target, hits, age, cooldown; int x, z; u32 thp;} WarStuckRow;
typedef struct {u32 magic, version, ticks, combat_blocks, walk_replans, last_bot, last_target, refused;
                WarStuckRow rows[224]; u32 block_target[224], block_age[224]; u32 dead_blocks;} WarStuck;
volatile WarStuck conker_native_war_stuck = {0x57534B31, 2};
volatile u32 conker_native_war_hits[224];
int native_war_mode(void);
int native_heist_mode(void);
int native_tank_mode(void);   /* 1.35: stuck tanks too (user: with 224 they jam into each other) */
int native_wall_coord(u32 bits, int* out);
void native_relation_write(u32 row, u32 col, u32 channels, u32 set);

__attribute__((noinline)) int native_war_pair_blocked(u32 row, u32 col) {
    volatile WarStuck* s = &conker_native_war_stuck;
    if (row >= 224 || !s->block_age[row] || s->block_target[row] != col || !(native_war_mode() || native_heist_mode() || native_tank_mode())) return 0;
    s->refused++;
    return 1;
}

static u32 native_war_gun(u32 actor) {
    u32 st = *(volatile u32*)(actor + 0x31C), w;
    if (st < 0x80000000U || st > 0x807FFE00U) return 0;
    w = *(volatile u8*)(st + 0x78);
    return w == 9 || w == 0x39 || w == 0x23 || w == 0x24;
}

static void native_war_block(volatile WarStuck* s, u32 i, u32 t, u32 ticks) {
    s->block_target[i] = t;
    s->block_age[i] = ticks;
    native_relation_write(i, t, 3, 0);
    s->last_bot = i; s->last_target = t;
}

RECOMP_HOOK_RETURN("func_1501BBB8") void native_war_stuck_tick(void) {
    volatile WarStuck* s = &conker_native_war_stuck;
    u32 n = COUNT, i, el = *(volatile u32*)0x800BE9E4;
    /* 1.20: also HEIST (mode 0). Measured in a 224 HEIST: action 8 is combat (target at a median 128,
     * 17.1 % of combat samples on a dead target), 6 is walking (255 units per 0.5 s). */
    if (!(native_war_mode() || native_heist_mode() || native_tank_mode()) || n <= 16 || n > 224 || !el || el > 30 ||
        conker_native_word_banks.resource != RESOURCE)
        return;
    s->ticks++;
    for (i = 1; i < n; i++) {
        volatile WarStuckRow* row = &s->rows[i];
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        u32 action, mode, t, hits, gun, thp = 0;
        int x, z, dx, dz;
        if (s->block_age[i]) {
            s->block_age[i] = s->block_age[i] > el ? s->block_age[i] - el : 0;
            if (!s->block_age[i]) s->block_target[i] = 0xFFFFFFFFU;
        }
        if (row->cooldown) row->cooldown = row->cooldown > el ? row->cooldown - el : 0;
        if (!*(volatile u8*)(actor + 0x1CA) || conker_native_byte_tables.roster[i] != 254) { row->mode = 0; continue; }
        action = conker_native_word_banks.banks[6][i];
        t = conker_native_vectors.targets[i];
        if (t < n && t != i) thp = *(volatile u8*)((u32)&conker_native_actor_state.pool[t * 812] + 0x1CA);
        /* Dead target: switch at once (every bot). */
        if (action == 8 && t < n && t != i && !thp) {
            if (!(s->block_age[i] && s->block_target[i] == t)) {
                native_war_block(s, i, t, WSK_DEAD);
                s->dead_blocks++;
            }
            row->mode = 0;
            continue;
        }
        if (i < 16) continue;
        mode = action == 8 ? 1 : (action == 6 || action == 7) ? 2 : 0;
        if (!mode || !native_wall_coord(*(volatile u32*)(actor + 0x14), &x) ||
            !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z)) {
            row->mode = 0;
            continue;
        }
        gun = mode == 1 && native_war_gun(actor);
        hits = conker_native_war_hits[i];
        dx = x - row->x; dz = z - row->z;
        if (row->mode != mode || (mode == 1 && (row->target != t || (gun && row->hits != hits) || (!gun && thp < row->thp))) ||
            dx < -WSK_STILL * 256 || dx > WSK_STILL * 256 || dz < -WSK_STILL * 256 || dz > WSK_STILL * 256) {
            row->mode = mode; row->target = t; row->hits = hits; row->thp = thp; row->x = x; row->z = z; row->age = 0;
            continue;
        }
        if (row->cooldown) continue;
        row->age += el;
        if (mode == 1 && row->age >= (gun ? WSK_COMBAT : WSK_COMBAT_OTHER) && t < n && t != i) {
            native_war_block(s, i, t, WSK_BLOCK);
            s->combat_blocks++;
            row->age = 0; row->cooldown = WSK_COOLDOWN;
        } else if (mode == 2 && row->age >= WSK_WALK) {
            conker_native_word_banks.banks[3][i] = 0xFFFFFFFFU;
            conker_native_vectors.flags[i] = 1;
            s->walk_replans++; s->last_bot = i; s->last_target = 0xFFFFFFFFU;
            row->age = 0; row->cooldown = WSK_COOLDOWN;
        }
    }
}
