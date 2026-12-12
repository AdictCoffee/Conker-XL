/* The game caches the floor triangle at actor+0x18C as three XYZ shorts.
 * Keep a tangent component only when that component remains on this floor. */
typedef struct {
    u32 magic, version, checks, slide_x, slide_z, blocked, detours, last_detour;
} WallSlideStats;
volatile WallSlideStats conker_native_wall_slide = {0x57534C38, 1};

static int wall_vertex(const volatile u32* words, u32 half) {
    u32 word = words[half / 2];
    return (int)(short)(half & 1 ? word & 0xFFFFU : word >> 16);
}

static long long wall_edge(int ax, int az, int bx, int bz, int x, int z) {
    return (long long)(bx - ax) * (z - az) - (long long)(bz - az) * (x - ax);
}

static int inside_wall_floor(const int* px, const int* pz, int x, int z) {
    long long a = wall_edge(px[0], pz[0], px[1], pz[1], x, z);
    long long b = wall_edge(px[1], pz[1], px[2], pz[2], x, z);
    long long c = wall_edge(px[2], pz[2], px[0], pz[0], x, z);
    return (a >= 0 && b >= 0 && c >= 0) || (a <= 0 && b <= 0 && c <= 0);
}

/* v12: world-unit XZ area of a cached triangle; 0 when it is too large to
 * evaluate in 32 bits. A wall face seen from above has (almost) no area. */
static int wall_xz_area(const int* wx, const int* wz, int* longest) {
    int lo_x = wx[0], hi_x = wx[0], lo_z = wz[0], hi_z = wz[0], edge = 0;
    for (u32 i = 1; i < 3; i++) {
        if (wx[i] < lo_x) lo_x = wx[i];
        if (wx[i] > hi_x) hi_x = wx[i];
        if (wz[i] < lo_z) lo_z = wz[i];
        if (wz[i] > hi_z) hi_z = wz[i];
    }
    if (hi_x - lo_x > 8192 || hi_z - lo_z > 8192) {
        *longest = -1;
        return 0;
    }
    for (u32 i = 0; i < 3; i++) {
        u32 j = i == 2 ? 0 : i + 1;
        int dx = wx[j] - wx[i], dz = wz[j] - wz[i];
        int length = (dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz);
        if (length > edge) edge = length;
    }
    *longest = edge;
    return (wx[1] - wx[0]) * (wz[2] - wz[0]) - (wz[1] - wz[0]) * (wx[2] - wx[0]);
}

/* A cached floor is usable when it is not a vertical face and its plane passes
 * through the recorded floor height at the old position. This accepts the
 * temple ramps (71..147) that the v11 flatness limit rejected. */
static int cached_wall_floor(const volatile u32* floor, int old_floor, int* px, int* pz,
                             int old_x, int old_z) {
    int wx[3], wy[3], wz[3], longest = 0;
    for (u32 i = 0; i < 3; i++) {
        wx[i] = wall_vertex(floor + 3, i * 3);
        wy[i] = wall_vertex(floor + 3, i * 3 + 1);
        wz[i] = wall_vertex(floor + 3, i * 3 + 2);
        px[i] = wx[i] * 8;
        pz[i] = wz[i] * 8;
    }
    int area = wall_xz_area(wx, wz, &longest);
    int size = area < 0 ? -area : area;
    if (longest < 0 || size <= longest) return 0;
    int x = old_x >> 3, z = old_z >> 3;
    if (x - wx[0] > 8192 || wx[0] - x > 8192 || z - wz[0] > 8192 || wz[0] - z > 8192) return 0;
    int w0 = (wx[2] - wx[1]) * (z - wz[1]) - (wz[2] - wz[1]) * (x - wx[1]);
    int w1 = (wx[0] - wx[2]) * (z - wz[2]) - (wz[0] - wz[2]) * (x - wx[2]);
    int w2 = area - w0 - w1;
    long long height = (long long)w0 * wy[0] + (long long)w1 * wy[1] + (long long)w2 * wy[2];
    long long diff = height - (long long)old_floor * area;
    long long tolerance = (long long)size * 6;
    return diff <= tolerance && diff >= -tolerance;
}

__attribute__((noinline)) u32 native_wall_slide_axis(const volatile u32* floor, int x, int z,
                                                   int old_x, int old_z, int old_floor) {
    volatile WallSlideStats* stats = &conker_native_wall_slide;
    int px[3], pz[3];
    stats->checks++;
    x >>= 5;
    z >>= 5;
    old_x >>= 5;
    old_z >>= 5;
    if (cached_wall_floor(floor, old_floor >> 8, px, pz, old_x, old_z) &&
        inside_wall_floor(px, pz, old_x, old_z) && !inside_wall_floor(px, pz, x, z)) {
        int allow_x = x != old_x && inside_wall_floor(px, pz, x, old_z);
        int allow_z = z != old_z && inside_wall_floor(px, pz, old_x, z);
        int dx = x - old_x, dz = z - old_z;
        if (dx < 0) dx = -dx;
        if (dz < 0) dz = -dz;
        if (allow_x && (!allow_z || dx >= dz)) {
            stats->slide_x++;
            return 1;
        }
        if (allow_z) {
            stats->slide_z++;
            return 2;
        }
    }
    stats->blocked++;
    return 0;
}
