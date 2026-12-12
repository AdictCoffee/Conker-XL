/* HEIST 1.21: bag counter. func_151E966C (HEIST HUD) draws, for each team,
 * one money icon per bag of the goal (the goal copy at 0x80087268), coloured up
 * to the bags collected (0x800E0AA0+2*team) and grey after. With the goal up to
 * 50 the rows overflow the screen. When the goal is above 10 the asm patches in
 * that function draw a single icon (moved 20 px left) and record the bags
 * collected + 1 in conker_native_heist_hud; at the end of that team's block
 * this helper prints "collected/goal" next to the icon in the team colour, with
 * the same text calls as the WAR flag counter (func_151E9D18: func_1504332C
 * colour, func_15042D94(x, y, 0x80, fmt, ...), y = (icon y >> 2) + 1).
 * HHD1: magic, version, texts, last team, last collected, last goal. */
volatile u32 conker_native_heist_hud;
volatile u32 conker_native_heist_hud_probe[6] = {0x48484431, 1};
static const char native_heist_bag_fmt[8] = "%d/%d";
void func_1504332C(int r, int g, int b, int a);
void func_15042D94(int x, int y, int flags, const char* fmt, int a, int b);

void native_heist_bag_text(u32 team, int x, int y4, u32 flag) {
    int goal = *(volatile signed char*)0x80087268, have = (int)flag - 1;
    const volatile unsigned char* rgb = (const volatile unsigned char*)(0x800ABA90 + (team & 3) * 4);
    conker_native_heist_hud = 0;
    if (team > 3 || goal <= 0 || have < 0) return;
    if (have > 99) have = 99;
    func_1504332C(rgb[0], rgb[1], rgb[2], 0xFF);
    func_15042D94(x + 8, (y4 >> 2) + 1, 0x80, native_heist_bag_fmt, have, goal);
    conker_native_heist_hud_probe[2]++;
    conker_native_heist_hud_probe[3] = team;
    conker_native_heist_hud_probe[4] = (u32)have;
    conker_native_heist_hud_probe[5] = (u32)goal;
}
