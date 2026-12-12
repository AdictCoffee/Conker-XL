/* Request a standard route refresh when a bot pursues across the same patch
 * of floor for several seconds. A reachable opponent keeps the combat path. */
typedef struct {
    u32 identity, state, target, age, cooldown;
    int x, z;
} CombatRouteRow;

typedef struct {
    u32 magic, version, round_generation, ticks, replans, last_bot, last_goal;
    CombatRouteRow rows[RAPTOR_PARTICIPANTS];
} CombatRouteRecovery;

volatile CombatRouteRecovery conker_native_combat_route = {0x43525438, 1};

__attribute__((noinline)) void native_raptor_combat_route_tick(void) {
    volatile CombatRouteRecovery* route = &conker_native_combat_route;
    u32 resource = RESOURCE, elapsed = *(volatile u32*)0x800BE9E4;
    const u32 no_goal = 0xFFFFFFFFU;
    if (COUNT <= 16 || COUNT > RAPTOR_PARTICIPANTS || !native_weapon_route_ready(resource, COUNT) || !elapsed || elapsed > 30 ||
        conker_native_relations.resource != resource)
        return;
    u32 generation = conker_native_spawn_spacing.resets;
    if (!generation) return;
    if (route->round_generation != generation) {
        route->round_generation = generation;
        route->ticks = route->replans = 0;
        for (u32 i = 0; i < RAPTOR_PARTICIPANTS; i++) route->rows[i].identity = 0;
    }
    route->ticks++;

    for (u32 i = 0; i < COUNT; i++) {
        volatile CombatRouteRow* bot = &route->rows[i];
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        u32 record = *(volatile u32*)(actor + 0x31C);
        u32 identity = *(volatile u8*)(actor + 0x3B);
        u32 kind = *(volatile u32*)actor;
        u32 action = conker_native_word_banks.banks[6][i];
        u32 goal = conker_native_word_banks.banks[3][i];
        u32 target = conker_native_vectors.targets[i];
        int x, y, z, tx, ty, tz;
        if (!identity || conker_native_byte_tables.roster[i] != 254 || (kind != 1 && kind != 31) ||
            *(volatile u8*)(actor + 0x127) != i || !*(volatile u8*)(actor + 0x1CA) ||
            record < 0x80000000U || record > 0x807FFE00U) {
            bot->identity = bot->cooldown = 0;
            continue;
        }
        if (bot->cooldown > elapsed) bot->cooldown -= elapsed;
        else bot->cooldown = 0;
        if ((action != 5 && action != 6) || goal == no_goal || target >= COUNT || target == i ||
            !native_wall_coord(*(volatile u32*)(actor + 0x14), &x) ||
            !native_wall_coord(*(volatile u32*)(actor + 0x18), &y) ||
            !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z)) {
            bot->age = 0;
            bot->target = no_goal;
            continue;
        }
        u32 enemy = (u32)&conker_native_actor_state.pool[target * 812];
        if (!*(volatile u8*)(enemy + 0x1CA) ||
            *(volatile u8*)(enemy + 0x128) == *(volatile u8*)(actor + 0x128)) {
            bot->age = 0;
            bot->target = no_goal;
            continue;
        }
        if (bot->identity != identity || bot->state != record) bot->cooldown = 0;
        if (bot->identity != identity || bot->state != record || bot->target != target) {
            bot->identity = identity;
            bot->state = record;
            bot->target = target;
            bot->x = x;
            bot->z = z;
            bot->age = 0;
            continue;
        }
        int dx = x - bot->x, dz = z - bot->z;
        if (dx < -24 * 256 || dx > 24 * 256 || dz < -24 * 256 || dz > 24 * 256) {
            bot->x = x;
            bot->z = z;
            bot->age = 0;
            continue;
        }
        if (bot->cooldown) continue;
        bot->age += elapsed;
        if (bot->age < 90 + (i & 15)) continue;
        bot->age = 0;
        bot->cooldown = 120;
        if (native_wall_coord(*(volatile u32*)(enemy + 0x14), &tx) &&
            native_wall_coord(*(volatile u32*)(enemy + 0x18), &ty) &&
            native_wall_coord(*(volatile u32*)(enemy + 0x1C), &tz)) {
            dx = x - tx;
            dz = z - tz;
            int dy = y - ty;
            if (dx > -180 * 256 && dx < 180 * 256 && dz > -180 * 256 && dz < 180 * 256 &&
                dy > -120 * 256 && dy < 120 * 256 && native_relation_query(i, target, 3))
                continue;
        }
        conker_native_word_banks.banks[3][i] = no_goal;
        conker_native_vectors.flags[i] = 1;
        if (i < 16) {
            *(volatile u32*)(resource + 0xDC + i * 4) = no_goal;
            *(volatile u32*)(resource + 0x5C + i * 4) = 1;
        }
        route->replans++;
        route->last_bot = i;
        route->last_goal = goal;
    }
}
