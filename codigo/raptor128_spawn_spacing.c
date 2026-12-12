/* Keep the retail point and height. Spread the first arrivals around that
 * point using a staggered grid with a 26-unit pitch and a 52-unit radius. */
typedef struct {
    u32 magic, version, uses, rejected, resets;
    u32 seen[8], used[16];
    u32 point_by_actor[RAPTOR_PARTICIPANTS];
} SpawnSpacing;
volatile SpawnSpacing conker_native_spawn_spacing = {0x53505838, 1};

__attribute__((noinline)) void native_reset_spawn_spacing(void) {
    volatile SpawnSpacing* spacing = &conker_native_spawn_spacing;
    spacing->uses = spacing->rejected = 0;
    spacing->resets++;
    for (u32 i = 0; i < 8; i++) spacing->seen[i] = 0;
    for (u32 i = 0; i < 16; i++) spacing->used[i] = 0;
    for (u32 i = 0; i < RAPTOR_PARTICIPANTS; i++) spacing->point_by_actor[i] = 0;
}

void native_space_raptor_spawn(u32 actor, volatile short* position) {
    static const signed char xz[19][2] = {
        {0, 0}, {26, 0}, {13, 22}, {-13, 22}, {-26, 0}, {-13, -22}, {13, -22},
        {52, 0}, {39, 22}, {26, 44}, {0, 44}, {-26, 44}, {-39, 22}, {-52, 0},
        {-39, -22}, {-26, -44}, {0, -44}, {26, -44}, {39, -22}
    };
    volatile SpawnSpacing* spacing = &conker_native_spawn_spacing;
    u32 pool = (u32)conker_native_actor_state.pool;
    u32 index, state, table, point, team, used, bit, kind, best = 19;
    int center_x, center_z, original_x, original_z, distance, best_distance = 56 * 56 + 1;

    if (COUNT <= 16 || COUNT > RAPTOR_PARTICIPANTS || native_raptor_team_limit() != RAPTOR_PARTICIPANTS ||
        !spacing->resets || actor < pool || actor >= pool + COUNT * 812 || (actor - pool) % 812)
        return;
    index = (actor - pool) / 812;
    kind = *(volatile u32*)actor;
    team = *(volatile u8*)(actor + 0x128);
    if (*(volatile u8*)(actor + 0x127) != index || team > 1 || kind != (team ? 31U : 1U))
        return;
    bit = 1U << (index & 31);
    if (spacing->seen[index >> 5] & bit) return;
    spacing->seen[index >> 5] |= bit;

    table = *(volatile u32*)0x800D212C;
    state = *(volatile u32*)(actor + 0x31C);
    if (*(volatile u32*)0x800D2128 != 16 || table < 0x80000000U || table > 0x807FFE80U ||
        state < 0x80000000U || state > 0x807FFE00U) {
        spacing->rejected++;
        return;
    }
    point = *(volatile u8*)(state + 0x11B);
    if (point >= 16 || (point < 8) != team) {
        spacing->rejected++;
        return;
    }
    center_x = *(volatile short*)(table + point * 24);
    center_z = *(volatile short*)(table + point * 24 + 4);
    original_x = position[0] - center_x;
    original_z = position[2] - center_z;
    if ((team ? center_x >= -512 : center_x <= 512) ||
        original_x < -41 || original_x > 41 || original_z < -41 || original_z > 41) {
        spacing->rejected++;
        return;
    }
    used = spacing->used[point];
    for (u32 i = 0; i < 19; i++) {
        int x = original_x - xz[i][0], z = original_z - xz[i][1];
        distance = x * x + z * z;
        if (!(used & (1U << i)) && distance < best_distance) {
            best = i;
            best_distance = distance;
        }
    }
    if (best == 19) {
        spacing->rejected++;
        return;
    }
    spacing->used[point] |= 1U << best;
    if (conker_native_byte_tables.roster[index] != 254) return;
    position[0] = center_x + xz[best][0];
    position[2] = center_z + xz[best][1];
    spacing->point_by_actor[index] = ((point + 1) << 8) | (best + 1);
    spacing->uses++;
}
