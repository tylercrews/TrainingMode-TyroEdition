#ifndef TM_DJ_SWEETSPOT_H
#define TM_DJ_SWEETSPOT_H
/* DJ Sweetspot (You) (T13): under every ledge, a dotted line where a double
 * jump's rings show when it grabs the ledge at its peak, as low as your
 * character can be and still grab it, out and in under the stage as far as the
 * jump can drift to the ledge from. And at each ledge a short one, the mark:
 * where that jump's Double Jump Height line is, so lining the two up lines the
 * jump up (DJSweetspot_Mark). One of each for each human player's character
 * (src/player_overlays_game.c draws them), in the Double Jump Lines color
 * lightened, as the Hop Peak Lines' highest double jump. Ledgedash Training's
 * and Under Fire's rows turn on the same setting. See docs/DJ-SWEETSPOT.md.
 *
 * The rule (the decomp's mpColl_80046904 and mpColl_80044164):
 * - The game looks for a ledge only on a frame you move down, so a double
 *   jump can't grab one while it rises: its first chance is the first frame
 *   after its peak that moves it down (one later for Link, Ganondorf and
 *   Kirby's first two, which hang at the top a frame).
 * - That frame's ledge-grab box sweeps from last frame's position to this
 *   one, so its top is the peak plus cliffgrab_y_offset plus half of
 *   cliffgrab_height. The jump grabs there if that reaches the ledge line. From
 *   the line, it just does; lower, it never gets there and you fall away;
 *   higher, you still grab, but your character rises higher over the ledge than
 *   it has to.
 * - The rings spawn at your feet once the frame that starts them has moved
 *   you, so they're already a frame of the jump (three, for some characters)
 *   from where you were when you pressed it. The line is where they are, since
 *   they're what you see: `ring`, `ring_out` and `ring_back`.
 * - The box's far side reaches cliffgrab_width past the side of your ECB
 *   toward the ledge, from where that frame leaves you: holding toward the
 *   ledge from the jump's first frame, that's the jump's drift through that
 *   frame, plus cliffgrab_width. The ECB isn't counted, so the line stops a
 *   little short.
 * - From under the stage, you drift out, still facing it, and grab once you're
 *   outside the ledge, if the stage isn't in the way (DJSweetspot_Inside).
 * - You have to face the ledge, and hold the stick less than 0.66 down.
 * How fast you were falling, a fastfall included, doesn't matter: a jump in the
 * air replaces your speed.
 * Every jump in the air grabs this way: JumpAerialF and B, the animated ones
 * included, and Kirby's and Jigglypuff's five. */
#include "jump_lines.h"

/* A jump in the air, from where the fighter was the frame before it: how far
 * it rises to its peak, and how far it drifts with the stick held toward the
 * ledge from its first frame, through the first frame after the peak, when it
 * can grab. Then where its rings are: how far up, and how far over drifting
 * toward the ledge, or away from it facing it (DJSweetspotBack), 0 for Kirby's
 * and Jigglypuff's jumps, which have none. scripts/dj_sweetspot.py prints these
 * from the ISO, and tests/test_dj_sweetspot.py checks them: the basic double
 * jumps' rises are DoubleJumpRise's, the drifts a frame past JumpReach's (two
 * for the ones that hang).
 * Ness, Peach, Yoshi and Mewtwo rise with their animation (Ness's forward one),
 * and Peach and Yoshi dip first, so their rings are under where they jumped. By
 * internal kind; Nana's is Popo's. */
typedef struct DJSweetspotJump { float rise, drift, ring, ring_out, ring_back; } DJSweetspotJump;
static const DJSweetspotJump DJSweetspot_Jumps[FTKIND_ROY + 1] = {
    {26.7000f, 21.5320f, 2.2050f, 0.8840f, 0.8840f}, // Mario
    {40.2040f, 16.6900f, 4.1860f, 0.8800f, 0.8800f}, // Fox
    {28.5600f, 24.3400f, 7.5900f, 3.0600f, 3.0600f}, // Captain Falcon
    {28.9680f, 25.0000f, 2.3570f, 1.0000f, 1.0000f}, // Donkey Kong
    {24.0000f, 16.0440f, 0.0000f, 0.0000f, 0.0000f}, // Kirby
    {28.7700f, 18.0500f, 2.6700f, 0.8900f, 0.8900f}, // Bowser
    {20.9000f, 21.0000f, 2.0900f, 1.0000f, 1.0000f}, // Link
    {38.0000f, 21.2000f, 2.9600f, 0.9600f, 0.9600f}, // Sheik
    {47.8994f, 46.6632f, 0.0000f, 0.8600f, 0.8600f}, // Ness
    {33.2190f, 57.0100f, -1.5018f, 3.1100f, 3.1100f}, // Peach
    {32.5000f, 19.8000f, 2.5000f, 0.8800f, 0.8800f}, // Popo
    {32.5000f, 19.8000f, 2.5000f, 0.8800f, 0.8800f}, // Nana
    {29.4400f, 20.4000f, 2.4900f, 0.8500f, 0.8500f}, // Pikachu
    {26.1240f, 25.8100f, 1.8240f, 0.8900f, 0.8900f}, // Samus
    {52.5000f, 64.8000f, -1.4470f, 3.6000f, 1.1790f}, // Yoshi
    {20.4500f, 26.0320f, 0.0000f, 0.0000f, 0.0000f}, // Jigglypuff
    {59.0319f, 52.0500f, 0.0000f, 0.9500f, 0.9500f}, // Mewtwo
    {32.7360f, 24.0700f, 2.0910f, 0.8900f, 0.8900f}, // Luigi
    {25.1880f, 23.4500f, 2.0270f, 0.9950f, 0.9950f}, // Marth
    {21.4440f, 23.7480f, 4.9800f, 2.8480f, 2.8480f}, // Zelda
    {23.0120f, 21.0000f, 2.1956f, 1.0000f, 1.0000f}, // Young Link
    {26.7000f, 22.5000f, 2.2050f, 0.9000f, 0.9000f}, // Dr. Mario
    {41.7780f, 19.3400f, 3.6840f, 0.9200f, 0.9200f}, // Falco
    {29.4400f, 20.4000f, 2.4900f, 0.8500f, 0.8500f}, // Pichu
    {26.7000f, 24.9500f, 2.2050f, 0.9500f, 0.9500f}, // Mr. Game & Watch
    {22.2300f, 16.7000f, 6.6300f, 2.8800f, 2.8800f}, // Ganondorf
    {21.8200f, 19.8500f, 2.1740f, 0.9950f, 0.9950f}, // Roy
};
/* Kirby's and Jigglypuff's five jumps in the air, each from its own speed
 * (ftCo_800D74A4); the table's row above is their first. */
static const DJSweetspotJump DJSweetspot_MultiJumps[2][JUMP_LINES_MULTI] = {
    { // Kirby
        {24.0000f, 16.0440f, 0, 0, 0},
        {24.0000f, 16.0440f, 0, 0, 0},
        {17.8500f, 13.5480f, 0, 0, 0},
        {14.4400f, 12.3000f, 0, 0, 0},
        {10.4000f, 10.4280f, 0, 0, 0},
    },
    { // Jigglypuff
        {20.4500f, 26.0320f, 0, 0, 0},
        {18.9600f, 24.9520f, 0, 0, 0},
        {16.1480f, 22.7920f, 0, 0, 0},
        {13.7760f, 21.7120f, 0, 0, 0},
        {11.5900f, 19.5520f, 0, 0, 0},
    },
};
/* A jump drifting out from under the stage, still facing it: DJ_SWEETSPOT_PATH
 * points spread evenly over its frames, the last the first it can grab on. Each
 * is how far out and up it is from where the fighter was the frame before it,
 * in hundredths, and the most its ECB's top and half its width get to around
 * there, in tenths. Yoshi, Kirby and Jigglypuff turn around with the stick more
 * than 0.3 away on the jump's first frame, so they start it just under that. */
#define DJ_SWEETSPOT_PATH 8
typedef struct DJSweetspotBack { s16 out, up; u8 top, side; } DJSweetspotBack;
static const DJSweetspotBack DJSweetspot_Backs[FTKIND_ROY + 1][DJ_SWEETSPOT_PATH] = {
    {{261, 633, 132, 27}, {519, 1180, 128, 39}, {777, 1642, 94, 47}, {1121, 2125, 80, 48}, {1379, 2388, 80, 35},
     {1637, 2565, 89, 31}, {1895, 2656, 111, 31}, {2153, 2662, 111, 31}}, // Mario
    {{258, 1187, 112, 33}, {424, 1863, 113, 33}, {673, 2705, 101, 22}, {839, 3151, 102, 23},
     {1088, 3648, 108, 23}, {1254, 3864, 108, 23}, {1503, 4016, 100, 23}, {1669, 4002, 94, 20}}, // Fox
    {{306, 759, 139, 69}, {642, 1401, 136, 69}, {866, 1764, 95, 73}, {1202, 2211, 145, 73},
     {1538, 2541, 169, 47}, {1874, 2754, 169, 46}, {2098, 2831, 165, 50}, {2434, 2849, 163, 50}}, // Captain Falcon
    {{300, 677, 157, 43}, {600, 1264, 140, 63}, {900, 1761, 130, 94}, {1300, 2284, 145, 90},
     {1600, 2571, 145, 49}, {1900, 2768, 120, 49}, {2200, 2875, 104, 48}, {2500, 2893, 111, 46}}, // Donkey Kong
    {{55, 552, 108, 34}, {174, 1176, 55, 34}, {297, 1560, 55, 34}, {448, 1872, 55, 33}, {628, 2112, 61, 31},
     {877, 2320, 87, 27}, {1065, 2392, 102, 26}, {1252, 2392, 104, 26}}, // Kirby
    {{264, 762, 145, 70}, {519, 1407, 130, 102}, {684, 1772, 100, 109}, {925, 2222, 120, 109},
     {1165, 2555, 120, 108}, {1405, 2771, 119, 108}, {1565, 2850, 127, 70}, {1805, 2871, 127, 90}}, // Bowser
    {{300, 594, 149, 23}, {500, 935, 149, 30}, {800, 1364, 148, 46}, {1100, 1694, 134, 48},
     {1300, 1859, 128, 42}, {1600, 2024, 131, 32}, {1800, 2079, 132, 45}, {2100, 2079, 129, 46}}, // Link
    {{276, 852, 125, 48}, {600, 1820, 96, 27}, {840, 2420, 87, 21}, {1080, 2912, 87, 22}, {1320, 3296, 80, 22},
     {1640, 3640, 80, 22}, {1880, 3772, 82, 22}, {2120, 3796, 82, 20}}, // Sheik
    {{657, 289, 53, 25}, {1422, 765, 47, 22}, {2084, 1570, 49, 20}, {2532, 2573, 49, 29}, {2996, 3506, 37, 29},
     {3474, 4222, 46, 27}, {3966, 4666, 47, 25}, {4486, 4787, 50, 20}}, // Ness
    {{751, -309, 92, 22}, {1411, 33, 87, 26}, {2181, 708, 87, 27}, {2841, 1344, 84, 26}, {3611, 2152, 83, 27},
     {4271, 2736, 83, 25}, {5041, 3183, 84, 25}, {5701, 3321, 84, 21}}, // Peach
    {{258, 720, 83, 20}, {574, 1540, 82, 20}, {790, 2050, 82, 20}, {1070, 2590, 87, 20}, {1280, 2890, 83, 23},
     {1490, 3100, 67, 23}, {1770, 3240, 67, 20}, {1980, 3240, 67, 20}}, // Popo
    {{258, 720, 83, 20}, {574, 1540, 82, 20}, {790, 2050, 82, 20}, {1070, 2590, 87, 20}, {1280, 2890, 83, 23},
     {1490, 3100, 67, 23}, {1770, 3240, 67, 20}, {1980, 3240, 67, 20}}, // Nana
    {{255, 714, 86, 30}, {510, 1329, 95, 33}, {765, 1845, 95, 29}, {1020, 2262, 88, 36}, {1275, 2580, 76, 36},
     {1530, 2799, 77, 27}, {1785, 2919, 83, 23}, {2040, 2940, 84, 26}}, // Pikachu
    {{356, 690, 108, 33}, {623, 1138, 84, 23}, {979, 1643, 79, 23}, {1335, 2043, 85, 24}, {1602, 2273, 79, 24},
     {1958, 2488, 86, 24}, {2225, 2580, 86, 23}, {2581, 2610, 78, 20}}, // Samus
    {{342, -295, 120, 39}, {920, 343, 150, 39}, {1595, 1638, 168, 25}, {2435, 3012, 166, 20},
     {3275, 4057, 170, 20}, {4115, 4775, 164, 29}, {4835, 5131, 157, 39}, {5675, 5249, 120, 39}}, // Yoshi
    {{71, 457, 47, 79}, {266, 976, 47, 80}, {488, 1298, 47, 80}, {775, 1563, 47, 78}, {1099, 1770, 47, 75},
     {1531, 1956, 47, 66}, {1855, 2029, 47, 64}, {2179, 2044, 47, 63}}, // Jigglypuff
    {{645, 251, 101, 29}, {1245, 771, 81, 25}, {1965, 1484, 57, 26}, {2565, 2387, 43, 34}, {3285, 3550, 40, 36},
     {3885, 4688, 44, 33}, {4605, 5763, 63, 22}, {5205, 5894, 70, 22}}, // Mewtwo
    {{350, 795, 150, 38}, {684, 1480, 119, 50}, {1002, 2054, 91, 80}, {1304, 2518, 91, 40},
     {1590, 2871, 122, 35}, {1863, 3114, 126, 35}, {2135, 3247, 96, 35}, {2407, 3269, 124, 35}}, // Luigi
    {{297, 583, 143, 20}, {590, 1089, 144, 28}, {878, 1518, 143, 43}, {1255, 1972, 116, 43},
     {1532, 2223, 116, 39}, {1805, 2398, 116, 40}, {2075, 2496, 116, 40}, {2345, 2517, 117, 37}}, // Marth
    {{285, 498, 105, 32}, {570, 930, 102, 31}, {855, 1297, 103, 35}, {1235, 1684, 103, 35},
     {1520, 1897, 100, 25}, {1805, 2044, 98, 35}, {2090, 2126, 100, 38}, {2375, 2143, 100, 38}}, // Zelda
    {{300, 626, 118, 20}, {500, 988, 118, 23}, {800, 1448, 117, 38}, {1100, 1810, 106, 38},
     {1300, 1996, 102, 34}, {1600, 2193, 106, 26}, {1800, 2269, 107, 36}, {2100, 2301, 104, 38}}, // Young Link
    {{270, 633, 144, 35}, {540, 1180, 133, 44}, {810, 1642, 83, 49}, {1170, 2125, 79, 77}, {1440, 2388, 79, 43},
     {1710, 2565, 75, 32}, {1980, 2656, 85, 38}, {2250, 2662, 99, 38}}, // Dr. Mario
    {{270, 1054, 135, 43}, {523, 1955, 129, 43}, {772, 2704, 114, 26}, {1021, 3299, 125, 26},
     {1187, 3611, 125, 22}, {1436, 3951, 117, 25}, {1685, 4138, 116, 25}, {1934, 4172, 116, 22}}, // Falco
    {{255, 714, 76, 26}, {510, 1329, 76, 26}, {765, 1845, 56, 26}, {1020, 2262, 56, 20}, {1275, 2580, 56, 24},
     {1530, 2799, 58, 24}, {1785, 2919, 59, 20}, {2040, 2940, 59, 20}}, // Pichu
    {{295, 633, 91, 25}, {595, 1180, 91, 25}, {895, 1642, 91, 25}, {1295, 2125, 91, 25}, {1595, 2388, 91, 36},
     {1895, 2565, 91, 36}, {2195, 2656, 60, 36}, {2495, 2662, 60, 36}}, // Mr. Game & Watch
    {{288, 663, 152, 77}, {470, 1040, 139, 83}, {728, 1508, 88, 83}, {890, 1755, 147, 76},
     {1124, 2028, 161, 70}, {1280, 2145, 161, 66}, {1514, 2223, 162, 48}, {1670, 2210, 163, 55}}, // Ganondorf
    {{297, 618, 132, 20}, {493, 973, 134, 24}, {782, 1420, 134, 40}, {1067, 1764, 124, 44},
     {1255, 1937, 107, 44}, {1532, 2110, 113, 40}, {1715, 2169, 115, 38}, {1985, 2171, 115, 38}}, // Roy
};
static const DJSweetspotBack DJSweetspot_MultiBacks[2][JUMP_LINES_MULTI][DJ_SWEETSPOT_PATH] = {
    { // Kirby
        {{55, 552, 108, 34}, {174, 1176, 55, 34}, {297, 1560, 55, 34}, {448, 1872, 55, 33}, {628, 2112, 61, 31},
         {877, 2320, 87, 27}, {1065, 2392, 102, 26}, {1252, 2392, 104, 26}},
        {{55, 552, 104, 32}, {174, 1176, 54, 32}, {297, 1560, 54, 32}, {448, 1872, 54, 31}, {628, 2112, 59, 29},
         {877, 2320, 84, 25}, {1065, 2392, 98, 24}, {1252, 2392, 101, 24}},
        {{55, 471, 100, 30}, {140, 870, 59, 30}, {212, 1096, 54, 30}, {344, 1375, 54, 30}, {505, 1582, 54, 29},
         {690, 1717, 58, 26}, {815, 1767, 75, 24}, {1002, 1782, 81, 23}},
        {{55, 420, 96, 28}, {108, 660, 58, 28}, {212, 960, 53, 28}, {297, 1120, 53, 28}, {448, 1300, 53, 27},
         {565, 1380, 53, 25}, {753, 1440, 62, 23}, {877, 1440, 68, 21}},
        {{34, 242, 92, 25}, {80, 452, 68, 26}, {140, 630, 53, 26}, {253, 837, 53, 26}, {344, 935, 53, 25},
         {448, 1001, 53, 24}, {565, 1035, 53, 22}, {690, 1037, 53, 20}},
    },
    { // Jigglypuff
        {{71, 457, 47, 79}, {266, 976, 47, 80}, {488, 1298, 47, 80}, {775, 1563, 47, 78}, {1099, 1770, 47, 75},
         {1531, 1956, 47, 66}, {1855, 2029, 47, 64}, {2179, 2044, 47, 63}},
        {{71, 439, 47, 74}, {207, 820, 47, 74}, {407, 1143, 47, 74}, {775, 1485, 47, 73}, {1099, 1674, 47, 70},
         {1423, 1805, 47, 63}, {1747, 1879, 47, 60}, {2071, 1895, 47, 59}},
        {{71, 403, 47, 69}, {207, 748, 47, 69}, {407, 1035, 47, 69}, {673, 1265, 47, 68}, {883, 1386, 47, 66},
         {1207, 1520, 47, 63}, {1531, 1596, 47, 58}, {1855, 1615, 47, 55}},
        {{71, 370, 47, 63}, {207, 682, 47, 64}, {333, 858, 47, 64}, {577, 1074, 47, 64}, {883, 1232, 47, 50},
         {1207, 1333, 47, 49}, {1423, 1368, 47, 48}, {1747, 1373, 47, 49}},
        {{71, 337, 47, 57}, {154, 529, 47, 57}, {333, 770, 47, 49}, {488, 898, 47, 47}, {775, 1043, 47, 46},
         {991, 1107, 47, 46}, {1315, 1156, 47, 45}, {1531, 1156, 47, 45}},
    },
};
/* Jump `jump` in the air (JumpLines_NextJump's count): Kirby's and
 * Jigglypuff's own, everyone else's double jump. False for a kind outside the
 * cast. */
static inline bool DJSweetspot_Jump(int kind, int jump, DJSweetspotJump *out) {
    if (kind == FTKIND_KIRBY || kind == FTKIND_JIGGLYPUFF) {
        if (jump < 0) jump = 0;
        if (jump >= JUMP_LINES_MULTI) jump = JUMP_LINES_MULTI - 1;
        *out = DJSweetspot_MultiJumps[kind == FTKIND_JIGGLYPUFF][jump];
        return true;
    }
    if (kind < 0 || kind > FTKIND_ROY) return false;
    *out = DJSweetspot_Jumps[kind];
    return true;
}
/* That jump's path out from under the stage, for a kind in the cast. */
static inline const DJSweetspotBack *DJSweetspot_Back(int kind, int jump) {
    if (kind != FTKIND_KIRBY && kind != FTKIND_JIGGLYPUFF) return DJSweetspot_Backs[kind];
    if (jump < 0) jump = 0;
    if (jump >= JUMP_LINES_MULTI) jump = JUMP_LINES_MULTI - 1;
    return DJSweetspot_MultiBacks[kind == FTKIND_JIGGLYPUFF][jump];
}

/* A ledge the game lets you grab: the end of a floor, and its ledge line's
 * lowest point, the height the grab box has to reach. out is the side you
 * grab it from: -1 off a floor's left end (facing right), 1 off its right. */
typedef struct DJLedge { float x, y, bottom; int out; } DJLedge;
#define DJ_SWEETSPOT_LEDGES 16 /* Every legal stage and Brinstar has 2. */
#define DJ_LEDGE_NEAR 5.f      /* mpColl_80044164: the ledge line's end within this of the floor's. */
#define DJ_LEDGE_OUTSIDE 2.f   /* Ledge_Find's test (src/ledgedash.c): a floor this far outside the ledge, */
#define DJ_LEDGE_CLEAR 5.f     /* within this over or under it, buries it, */
#define DJ_LEDGE_UNDER 1.f     /* as does the stage's inside there, this far under it. */
#define DJ_LEDGE_WALK 256      /* Steps along a floor at most, should one ever loop. */

/* A collision line's live flags (the decomp's CollLine.flags) and its desc's
 * (MapLine.lo_flags), as bytes. */
static inline bool DJ_LineFloor(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[7] & 0x01; }
static inline bool DJ_LineEmpty(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[7] & 0x80; }
static inline bool DJ_LineEnabled(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[5] & 0x01; }
static inline bool DJ_LineLedge(const CollLine *lines, int i) { return ((const u8 *)lines[i].desc)[0xE] & 0x02; }
static inline bool DJ_LinePlatform(const CollLine *lines, int i) { return ((const u8 *)lines[i].desc)[0xE] & 0x01; }
static inline int DJ_LineKinds(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[7] & 0x0F; }
/* A floor the game's ledge search takes (mpLib_80051BA8_Floor): a floor now,
 * enabled, not empty. */
static inline bool DJ_LedgeFloor(const CollLine *lines, int i) {
    return DJ_LineFloor(lines, i) && DJ_LineEnabled(lines, i) && !DJ_LineEmpty(lines, i);
}
/* The end of the floor line i is part of, on side `right`: the game walks the
 * lines before (mpLib_80053ECC_Floor) or after it (mpLib_80053DA4_Floor) while
 * they're floors. */
static inline Vec2 DJ_FloorEnd(const CollLine *lines, const CollVert *verts, int count, int i, int right) {
    for (int step = 0; step < DJ_LEDGE_WALK; ++step) {
        int next = right ? lines[i].desc->line_next : lines[i].desc->line_prev;
        if (next < 0 || next >= count || !DJ_LineFloor(lines, next)) break;
        i = next;
    }
    return verts[right ? lines[i].desc->vert_next : lines[i].desc->vert_prev].pos_curr;
}
/* Line i's ends, left first. */
static inline void DJ_Ends(const CollLine *lines, const CollVert *verts, int i, Vec2 *a, Vec2 *b) {
    *a = verts[lines[i].desc->vert_prev].pos_curr;
    *b = verts[lines[i].desc->vert_next].pos_curr;
    if (a->X > b->X) {
        Vec2 swap = *a;
        *a = *b;
        *b = swap;
    }
}
/* Whether the ledge at end isn't one you can reach from out: a floor just
 * outside it (Ledge_Find's test in src/ledgedash.c), as where Pokémon
 * Stadium's base floor meets the main one, or the stage's inside just outside
 * and under it, as where the base floor runs into Rock's rock or the rock's top
 * steps up. Inside is hop_reach.h's Hop_Inside test on the live lines: an odd
 * number of solid lines over the point, every enabled line but a platform,
 * Randall or an upright one. */
static inline bool DJ_Buried(const CollLine *lines, const CollVert *verts, int count, int randall, Vec2 end,
                             int out) {
    float x = end.X + out * DJ_LEDGE_OUTSIDE, under = end.Y - DJ_LEDGE_UNDER;
    bool inside = false;
    for (int i = 0; i < count; ++i) {
        if (!DJ_LineEnabled(lines, i) || DJ_LineEmpty(lines, i) || !DJ_LineKinds(lines, i)) continue;
        Vec2 a, b;
        DJ_Ends(lines, verts, i, &a, &b);
        if (x < a.X || x > b.X || b.X - a.X < HOP_TINY) continue;
        float y = Hop_SegY(a.X, a.Y, b.X, b.Y, x);
        if (DJ_LineFloor(lines, i) && y >= end.Y - DJ_LEDGE_CLEAR && y <= end.Y + DJ_LEDGE_CLEAR) return true;
        if (i != randall && !DJ_LinePlatform(lines, i) && x < b.X && y > under) inside = !inside;
    }
    return inside;
}
/* Yoshi's Story's Randall, or no line on any other stage. */
static inline int DJ_Randall(void) { return Stage_GetExternalID() == GRKINDEXT_STORY ? HOP_RANDALL : -1; }
/* Every ledge on the stage as it is now, at most max: each end of a floor
 * whose ledge line (a floor line with the ledge flag, within DJ_LEDGE_NEAR of
 * the floor's end, as the game's grab takes them) isn't buried (DJ_Buried). Yoshi's Story's
 * Randall (HOP_RANDALL) circles the stage, so it gets none, as it gets no Hop
 * Peak Lines. Two ledge lines at one end are one ledge, at the lower bottom. */
static inline int DJSweetspot_Ledges(DJLedge *ledges, int max) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts) return 0;
    int count = stage->line_num, found = 0;
    int randall = DJ_Randall();
    for (int i = 0; i < count; ++i) {
        if (i == randall || !DJ_LedgeFloor(lines, i) || !DJ_LineLedge(lines, i)) continue;
        Vec2 a = verts[lines[i].desc->vert_prev].pos_curr, b = verts[lines[i].desc->vert_next].pos_curr;
        float bottom = a.Y < b.Y ? a.Y : b.Y;
        for (int right = 0; right < 2; ++right) {
            Vec2 end = DJ_FloorEnd(lines, verts, count, i, right);
            float from = right ? end.X - b.X : a.X - end.X;
            int out = right ? 1 : -1;
            if (!(from < DJ_LEDGE_NEAR) || DJ_Buried(lines, verts, count, randall, end, out)) continue;
            int at = 0;
            while (at < found && !(ledges[at].x == end.X && ledges[at].y == end.Y && ledges[at].out == out)) ++at;
            if (at < found) {
                if (bottom < ledges[at].bottom) ledges[at].bottom = bottom;
            } else if (found < max) {
                ledges[found++] = (DJLedge){end.X, end.Y, bottom, out};
            }
        }
    }
    return found;
}

/* How far in under the stage a jump can start and drift out to the ledge, from
 * height y: as far as it drifts by the frame it can grab, unless the stage is
 * in the way. Along the jump (DJ_BACK_STEPS between its points) and up the
 * ECB's diamond (DJ_BACK_HEIGHTS, from the feet, its widest halfway up), each
 * height's room is from the ledge in to the first solid line there, looking
 * from outside: every enabled line but a platform or Randall. The start can't be
 * further in than that room, less the diamond's half-width there, plus how far
 * the jump has drifted out by then. Never less than 0, right under the ledge.
 * Sliding out along a sloped underside isn't counted, so it can be a little
 * short, never too far. */
#define DJ_BACK_STEPS 3
#define DJ_BACK_HEIGHTS 9
#define DJ_BACK_WIDEST 12.f /* Over any ECB's half-width. */
#define DJ_BACK_LINES 48 /* Solid lines near one ledge: every legal stage has far fewer. */
typedef struct DJWall { float low, high, in, slope; } DJWall; /* in: at low, how far in from the ledge. */
static inline float DJSweetspot_Inside(const DJLedge *ledge, const DJSweetspotBack *back, float y) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts) return 0;
    DJWall walls[DJ_BACK_LINES];
    int count = stage->line_num, found = 0, randall = DJ_Randall();
    const DJSweetspotBack *last = &back[DJ_SWEETSPOT_PATH - 1];
    float most = last->out * .01f, bottom = y, top = y;
    for (int i = 0; i < DJ_SWEETSPOT_PATH; ++i) {
        float feet = y + back[i].up * .01f, head = feet + back[i].top * .1f;
        if (feet < bottom) bottom = feet;
        if (head > top) top = head;
    }
    for (int i = 0; i < count; ++i) {
        if (i == randall || !DJ_LineEnabled(lines, i) || DJ_LineEmpty(lines, i) || !DJ_LineKinds(lines, i) ||
            DJ_LinePlatform(lines, i))
            continue;
        Vec2 a = verts[lines[i].desc->vert_prev].pos_curr, b = verts[lines[i].desc->vert_next].pos_curr;
        if (a.Y > b.Y) {
            Vec2 swap = a;
            a = b;
            b = swap;
        }
        // One lying flat has no height to be in the way at: the lines at its ends do.
        if (b.Y - a.Y < HOP_TINY || a.Y > top || b.Y <= bottom) continue;
        float low = (ledge->x - a.X) * ledge->out, high = (ledge->x - b.X) * ledge->out;
        float far = most + DJ_BACK_WIDEST;
        if ((low < -DJ_LEDGE_NEAR && high < -DJ_LEDGE_NEAR) || (low > far && high > far)) continue;
        if (found == DJ_BACK_LINES) return 0;
        walls[found++] = (DJWall){a.Y, b.Y, low, (high - low) / (b.Y - a.Y)};
    }
    float in = most, out0 = 0, up0 = 0, top0 = back[0].top * .1f, side0 = back[0].side * .1f;
    for (int i = 0; i < DJ_SWEETSPOT_PATH; ++i) {
        float out1 = back[i].out * .01f, up1 = back[i].up * .01f, top1 = back[i].top * .1f, side1 = back[i].side * .1f;
        for (int step = i ? 1 : 0; step <= DJ_BACK_STEPS; ++step) {
            float t = step * (1.f / DJ_BACK_STEPS);
            float drifted = out0 + (out1 - out0) * t, feet = y + up0 + (up1 - up0) * t;
            float tall = top0 + (top1 - top0) * t, side = side0 + (side1 - side0) * t;
            for (int h = 0; h < DJ_BACK_HEIGHTS; ++h) {
                float part = h * (1.f / (DJ_BACK_HEIGHTS - 1)), at = feet + tall * part;
                float start = drifted - side * (part < .5f ? part * 2 : 2 - part * 2);
                for (int w = 0; w < found; ++w) {
                    if (at < walls[w].low || at >= walls[w].high) continue;
                    float room = walls[w].in + walls[w].slope * (at - walls[w].low);
                    if (room > -DJ_LEDGE_NEAR && room + start < in) in = room + start;
                }
            }
        }
        out0 = out1;
        up0 = up1;
        top0 = top1;
        side0 = side1;
    }
    return in > 0 ? in : 0;
}

/* How high your feet are as you jump from the line: the ledge line's bottom less
 * the grab box's top over your feet less the jump's rise. */
static inline float DJSweetspot_Feet(const FighterData *ft, const DJSweetspotJump *j, const DJLedge *ledge) {
    const CollData *coll = &ft->coll_data;
    float top = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f;
    return ledge->bottom - top - j->rise;
}
/* The line under one ledge for jump `jump` in the air. Its height is the
 * jump's rings': where your feet are as you jump (DJSweetspot_Feet), plus how
 * far up the rings are. It goes out from the ledge as far as you can start and still reach
 * it, the jump's drift plus cliffgrab_width, and in under the stage as far as
 * you can start and drift out to it (DJSweetspot_Inside), each less how far over
 * the rings are, in the jump's dots. The box is the fighter's own, live. False
 * for a kind outside the cast. */
static inline bool DJSweetspot_Span(const FighterData *ft, int jump, const DJLedge *ledge, JumpSpan *span) {
    DJSweetspotJump j;
    if (!DJSweetspot_Jump(ft->kind, jump, &j)) return false;
    float feet = DJSweetspot_Feet(ft, &j, ledge);
    float out = j.drift + ft->coll_data.cliffgrab_width - j.ring_out;
    float in = DJSweetspot_Inside(ledge, DJSweetspot_Back(ft->kind, jump), feet) - j.ring_back;
    if (in < 0) in = 0;
    *span = (JumpSpan){ledge->x - (ledge->out < 0 ? out : in), out + in, feet + j.ring, jump};
    return true;
}
/* The mark at one ledge, for the fighter's next jump in the air: where its
 * Double Jump Height line (JumpLines_DoubleJumpLine) is when its feet are where
 * the line under the ledge has you jump from. That line's the top of your
 * character at the jump's peak, or Fox's and Falco's laser there or Samus's
 * super missile, so with the two level the jump grabs the ledge at its peak.
 * From the ledge out as far as the grab box reaches (cliffgrab_width), so where
 * your line meets the mark is also about where the jump can drift to the ledge
 * from. False for a kind outside the cast. */
static inline bool DJSweetspot_Mark(const FighterData *ft, const DJLedge *ledge, JumpSpan *span) {
    DJSweetspotJump j;
    int jump = JumpLines_NextJump(ft);
    if (!DJSweetspot_Jump(ft->kind, jump, &j)) return false;
    JumpLines lines; /* JumpLines_DoubleJump reads only this of it. */
    lines.dj_rise = j.rise;
    float width = ft->coll_data.cliffgrab_width;
    float y = DJSweetspot_Feet(ft, &j, ledge) + JumpLines_DoubleJump(&lines, ft);
    *span = (JumpSpan){ledge->out < 0 ? ledge->x - width : ledge->x, width, y, jump};
    return true;
}
/* A fighter's line under each ledge and then the mark at it, for its next jump
 * in the air (JumpLines_NextJump: Kirby's and Jigglypuff's the one they're on,
 * so theirs move and their dots thin out as they jump), dotted in line color
 * `color` lightened (JumpLines_DrawSpans, SHADE_LIGHT), as the Hop Peak Lines'
 * highest double jump. */
static inline void DJSweetspot_Draw(const FighterData *ft, const DJLedge *ledges, int count, int color) {
    JumpSpan spans[JUMP_LINES_MULTI];
    int jump = JumpLines_NextJump(ft), lines = 0;
    for (int i = 0; i < count * 2; ++i) {
        const DJLedge *ledge = &ledges[i / 2];
        if (i % 2 ? DJSweetspot_Mark(ft, ledge, &spans[lines]) : DJSweetspot_Span(ft, jump, ledge, &spans[lines]))
            ++lines;
        if (lines == JUMP_LINES_MULTI || (i == count * 2 - 1 && lines)) {
            JumpLines_DrawSpans(spans, lines, color, SHADE_LIGHT);
            lines = 0;
        }
    }
}

#endif
