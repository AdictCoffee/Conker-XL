/* CONKER 224 1.51/1.52: actor sound gate (user: "when a character picks up a
 * weapon or anything, since the object respawns at once the character shouts
 * the pickup sound many times; only once and not again for ~5 s, in every mode
 * but TANK"). func_10010630(sound, actor, a2, a3, ...) is the game's positional
 * actor sound dispatcher (fork notes: "Init actor sound dispatcher"); it is
 * re-emitted and, after its prologue (0x10010650), asks native_sound_gate.
 * - SND1 log: every call (frame, sound id, actor kind, participant), ring of 256.
 * - 1.52, measured with 1.51 (TOTAL WAR 224, sound_watch.py): players standing
 *   on a weapon point played 688 + 1383 together (same frame) every 4 frames
 *   (15 times a second: pick up, instant respawn, pick up again); other
 *   points did the same with 1296 and 1092. The frame counter 0x800BE9AC runs
 *   at 60 per second. Those ids now play at most once every
 *   SOUND_THROTTLE_FRAMES per participant (kind 1/31 actor in its own slot)
 *   and per id. Not in TANK (mode 1).
 * - 1.52 also made each instant weapon point wait 5 s; removed in 1.53 (user:
 *   "you removed the instant weapon respawn"): only the sound limit stays.
 * SND1 v2: magic, version, calls, cursor, dropped, last dropped id, then 256 x
 * {frame, sound<<16 | kind<<8 | participant}. */
#define SOUND_THROTTLE_FRAMES 300   /* 5 s at 60 frames/s */
#define SOUND_LOG 256
#define SOUND_IDS 8
volatile u32 conker_native_sound_log[6 + SOUND_LOG * 2] = {0x534E4431, 2};
/* 1.54 (user: "HEIST is missing"): in HEIST 688 always came with 1346 (206 of 206,
 * same frame and player: the pickup effect, as 1383 in WAR). 1090 (weapon 24),
 * 81 and 1015 (weapon 25) follow the weapon in hand: shots, left alone. */
static const unsigned short native_sound_throttle_ids[SOUND_IDS] = {688, 1383, 1296, 1092, 1346};
static u32 native_sound_last[224][SOUND_IDS];
int native_tank_mode(void);
static int native_frames_within(u32 last, u32 frame) {
    return last && frame >= last && frame - last < SOUND_THROTTLE_FRAMES;
}
__attribute__((noinline)) int native_sound_gate(u32 sound, u32 actor) {
    volatile u32* s = conker_native_sound_log;
    u32 base = (u32)conker_native_actor_state.pool, kind = 0, part = 255, k, frame = *(volatile u32*)0x800BE9ACU, c;
    sound &= 0xFFFF;
    if (actor >= base && actor < base + 253 * 812 && !((actor - base) % 812)) {
        kind = *(volatile u32*)actor; part = *(volatile u8*)(actor + 0x127);
    }
    s[2]++;
    c = s[3] % SOUND_LOG; s[3] = c + 1;
    s[6 + c * 2] = frame; s[7 + c * 2] = (sound << 16) | ((kind & 0xFF) << 8) | (part & 0xFF);
    if (part >= 224 || (kind != 1 && kind != 31) || native_tank_mode() ||
        (actor - base) / 812 != part) return 1;
    for (k = 0; k < SOUND_IDS && native_sound_throttle_ids[k]; k++) {
        if (native_sound_throttle_ids[k] != sound) continue;
        if (native_frames_within(native_sound_last[part][k], frame)) {s[4]++; s[5] = sound; return 0;}
        native_sound_last[part][k] = frame ? frame : 1;
        return 1;
    }
    return 1;
}
