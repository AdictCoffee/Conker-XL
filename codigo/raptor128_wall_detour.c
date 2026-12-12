/* A route that immediately requests the same blocked direction needs a
 * local escape. Limit the detour to the bot's validated floor triangle. */
typedef struct {
    u32 generation, last_frame, streak;
    int anchor_x, anchor_z;
} WallDetourRow;
static WallDetourRow wall_detours[RAPTOR_PARTICIPANTS];

static u32 wall_position_bits(int eighths) {
    u32 sign = eighths < 0 ? 0x80000000U : 0;
    u32 value = eighths < 0 ? (u32)-eighths : (u32)eighths;
    if (!value) return 0;
    u32 bit = 0;
    for (u32 rest = value; rest > 1; rest >>= 1) bit++;
    return sign | ((124 + bit) << 23) | ((value << (23 - bit)) & 0x7FFFFFU);
}

__attribute__((noinline)) u32 native_wall_bot_detour(u32 index, const volatile u32* floor,
                                                    int x, int z, int old_x, int old_z, int old_floor,
                                                    u32* chosen) {
    if (COUNT <= 16 || COUNT > RAPTOR_PARTICIPANTS || index >= COUNT || conker_native_byte_tables.roster[index] != 254)
        return 0;
    u32 action = conker_native_word_banks.banks[6][index];
    if (action != 2 && action != 4 && action != 5 && action != 6) return 0;
    if (conker_native_word_banks.resource != RESOURCE) return 0;
    u32 generation = conker_native_spawn_spacing.resets;
    u32 frame = *(volatile u32*)0x800BE9AC;
    if (!generation || !frame) return 0;
    WallDetourRow* bot = &wall_detours[index];
    if (bot->generation == generation && bot->last_frame == frame) return 0;

    int anchor_dx = old_x - bot->anchor_x, anchor_dz = old_z - bot->anchor_z;
    if (bot->generation != generation || frame - bot->last_frame > 3 ||
        anchor_dx < -24 * 256 || anchor_dx > 24 * 256 ||
        anchor_dz < -24 * 256 || anchor_dz > 24 * 256) {
        bot->generation = generation;
        bot->anchor_x = old_x;
        bot->anchor_z = old_z;
        bot->streak = 0;
    }
    bot->last_frame = frame;
    if (bot->streak < 30) bot->streak++;
    if (bot->streak < 14) return 0;

    int px[3], pz[3];
    x >>= 5;
    z >>= 5;
    old_x >>= 5;
    old_z >>= 5;
    if (!cached_wall_floor(floor, old_floor >> 8, px, pz, old_x, old_z) ||
        !inside_wall_floor(px, pz, old_x, old_z) || inside_wall_floor(px, pz, x, z))
        return 0;
    int dx = x - old_x, dz = z - old_z;
    int length = (dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz);
    if (length < 8) return 0;
    /* Leave two rounding margins below the eight-unit combined limit. */
    int step = length < 46 ? length : 46;
    int back = step / 3;
    int sx = -(dz * step) / length, sz = (dx * step) / length;
    int bx = -(dx * back) / length, bz = -(dz * back) / length;
    int sign = index & 1 ? 1 : -1;
    for (u32 side = 0; side < 2; side++, sign = -sign) {
        int nx = old_x + bx + sign * sx, nz = old_z + bz + sign * sz;
        if (!inside_wall_floor(px, pz, nx, nz)) continue;
        chosen[0] = wall_position_bits(nx);
        chosen[1] = wall_position_bits(nz);
        conker_native_wall_slide.detours++;
        conker_native_wall_slide.last_detour = index;
        return 1;
    }
    return 0;
}
