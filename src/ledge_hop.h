#ifndef TM_LEDGE_HOP_H
#define TM_LEDGE_HOP_H
/* When a ledge hop's attack goes: Ledgechase's CPU lets go of the ledge, falls a little, double jumps in and
 * attacks. Frames count from the one it lets go on, which is 1. tests/ledgechase_sim.py flies all of this in the
 * game's own code. */
#include "laser_lines.h"

/* The frames each aerial can hit on, by internal kind, in CPU_AIR_ATTACKS' order: neutral, forward, down, back
 * and up. Frame 1 is the one it starts on. scripts/ledge_aerials.py prints these from the ISO. */
typedef struct LedgeAerial { u8 first, last; } LedgeAerial;
static const LedgeAerial LedgeAerials[FTKIND_ROY + 1][5] = {
    {{3, 32}, {18, 22}, {10, 29}, {6, 17}, {4, 9}}, // Mario
    {{4, 31}, {6, 45}, {5, 24}, {4, 19}, {8, 14}}, // Fox
    {{7, 29}, {14, 30}, {16, 20}, {10, 17}, {6, 13}}, // Captain Falcon
    {{10, 26}, {25, 29}, {18, 23}, {7, 15}, {6, 8}}, // Donkey Kong
    {{10, 34}, {10, 26}, {18, 34}, {6, 20}, {11, 13}}, // Kirby
    {{8, 23}, {8, 11}, {14, 39}, {9, 17}, {22, 25}}, // Bowser
    {{4, 39}, {14, 33}, {13, 64}, {6, 23}, {5, 49}}, // Link
    {{3, 30}, {5, 7}, {15, 33}, {4, 19}, {5, 20}}, // Sheik
    {{5, 23}, {8, 21}, {20, 28}, {10, 19}, {8, 11}}, // Ness
    {{3, 23}, {16, 20}, {12, 31}, {6, 22}, {7, 11}}, // Peach
    {{6, 23}, {19, 22}, {3, 52}, {8, 11}, {6, 23}}, // Popo
    {{6, 23}, {19, 22}, {3, 52}, {8, 11}, {6, 23}}, // Nana
    {{3, 28}, {10, 24}, {14, 26}, {4, 37}, {3, 8}}, // Pikachu
    {{5, 29}, {4, 31}, {18, 22}, {9, 12}, {5, 21}}, // Samus
    {{3, 33}, {19, 21}, {18, 44}, {10, 30}, {5, 6}}, // Yoshi
    {{6, 28}, {7, 22}, {5, 27}, {9, 12}, {9, 12}}, // Jigglypuff
    {{5, 38}, {5, 7}, {18, 21}, {12, 15}, {9, 11}}, // Mewtwo
    {{3, 31}, {7, 10}, {10, 14}, {6, 17}, {5, 7}}, // Luigi
    {{6, 21}, {4, 7}, {6, 9}, {7, 11}, {5, 8}}, // Marth
    {{6, 27}, {8, 11}, {14, 17}, {5, 8}, {14, 16}}, // Zelda
    {{4, 27}, {14, 33}, {13, 64}, {6, 23}, {5, 49}}, // Young Link
    {{3, 31}, {18, 22}, {10, 29}, {6, 16}, {4, 9}}, // Dr. Mario
    {{4, 31}, {6, 45}, {5, 24}, {4, 19}, {8, 14}}, // Falco
    {{3, 28}, {10, 24}, {14, 26}, {4, 37}, {4, 9}}, // Pichu
    {{20, 29}, {10, 32}, {12, 38}, {10, 21}, {7, 22}}, // Mr. Game & Watch
    {{7, 21}, {14, 19}, {16, 20}, {10, 15}, {6, 16}}, // Ganondorf
    {{7, 20}, {5, 7}, {7, 10}, {8, 10}, {5, 10}}, // Roy
};

/* Frames until a fighter `height` over the stage lands, up to 60, fast falling from its peak. It can still be
 * on its way up from under the stage. */
static int LedgeHop_FramesToLand(float height, float vy, float gravity, float fastfall) {
    for (int frame = 1; frame < 60; ++frame) {
        vy = vy <= 0 ? -fastfall : vy - gravity;
        height += vy;
        if (vy <= 0 && height <= 0) return frame;
    }
    return 60;
}
/* The highest it gets from here. */
static float LedgeHop_Peak(float height, float vy, float gravity) {
    return vy > 0 ? height + vy * vy / (2 * gravity) - vy * .5f : height;
}
/* Its height `frames` from now, with no fastfall. */
static float LedgeHop_HeightIn(float height, float vy, float gravity, int frames) {
    return height + vy * frames - gravity * frames * (frames + 1) * .5f;
}
/* How far in it is `frames` from now, holding in. */
static float LedgeHop_InsideIn(float inside, float vx, float accel, float most, int frames) {
    while (frames-- > 0) {
        if (vx < most) vx = vx + accel < most ? vx + accel : most;
        inside += vx;
    }
    return inside;
}
/* How many frames before landing an aerial's first hit should be out: late, so it hits someone standing there,
 * but not the same every time. A quick one still has to be out that long, so it can't go too early. */
static int LedgeHop_Lead(LedgeAerial move, unsigned roll) {
    int out = move.last - move.first + 1, most = out < 5 ? 5 : out > 12 ? 12 : out;
    return 3 + roll % (most - 2);
}

/* Jigglypuff's Back Air refresh: she jumps turned away from the stage, hits back over it, and takes the ledge
 * again. Sing takes it with her back to it. A fall only takes it facing it, so a jump has to turn her around. */
enum LedgeBack { LEDGE_BACK_SING, LEDGE_BACK_JUMP, LEDGE_BACK_JUMP_SING };
enum {
    LEDGE_REFRESH_TURN = 45,    // How far the stick is held back for the jump to turn her: over .3 of the way.
    LEDGE_REFRESH_ATTACK = 5,   // Frames from the jump until she's turned and can back air.
    LEDGE_REFRESH_REACH = 12,   // How far behind her the back air is centered at its longest.
    LEDGE_REFRESH_OUT = 6,      // How far outside the ledge she comes down.
};
/* The frames she jumps and attacks on, how she gets back, and how high over the ledge she Sings or jumps for it. */
typedef struct LedgeRefresh { u8 jump, attack, back; s8 height; } LedgeRefresh;
#define LEDGE_REFRESH_ROLLS (3 * 6 * 4 * 6)
static LedgeRefresh LedgeRefresh_Plan(unsigned roll) {
    LedgeRefresh plan;
    plan.jump = 2 + roll % 3;
    plan.attack = plan.jump + LEDGE_REFRESH_ATTACK + roll / 3 % 6;
    static const u8 backs[] = {LEDGE_BACK_SING, LEDGE_BACK_JUMP, LEDGE_BACK_SING, LEDGE_BACK_JUMP_SING}; // Sing is the quickest.
    plan.back = backs[roll / 18 % countof(backs)];
    int lower = roll / 72 % 6;
    // Her second jump rises about 19. Alone it should only just reach the ledge, and before a Sing get over it.
    plan.height = (plan.back == LEDGE_BACK_SING ? 0 : plan.back == LEDGE_BACK_JUMP ? -22 : -14) - lower;
    return plan;
}
/* How far inside the ledge to be for the back air to reach someone `target` inside it, without coming over it. */
static float LedgeRefresh_Inside(float target) {
    float inside = target - LEDGE_REFRESH_REACH;
    return inside < -10 ? -10 : inside > -2 ? -2 : inside;
}

/* What else a CPU does off the ledge that isn't a ledge hop onto the stage with an attack: whether it jumps first, one
 * move, and where it ends up. Frames count from letting go, and `press` from the jump if there is one. Each is
 * picked among `more` later ones too, every one of them checked in tests/test_ledgechase_sim.py. */
enum LedgeRouteFlag {
    LEDGE_ROUTE_STAGE = 1,  // Ends on the stage. The rest take the ledge back.
    LEDGE_ROUTE_FAST = 2,   // Fast falls until it goes.
};
typedef struct LedgeRoute { u8 action, jump, more_jump, press, more_press, flags; } LedgeRoute; // action is a CPUACT.
enum LedgeRouteId { ROUTE_PUFF_EMPTY, ROUTE_PUFF_FAIR, ROUTE_PUFF_FALLING_FAIR, ROUTE_PUFF_POUND,
    ROUTE_FOX_UPB, ROUTE_FALCO_UPB, ROUTE_SPACIE_SIDEB, ROUTE_MARTH_UPB, ROUTE_MARTH_SIDEB,
    ROUTE_SHEIK_UPB, ROUTE_PEACH_UPB, ROUTE_PIKACHU_UPB, ROUTE_SAMUS_UPB, ROUTE_YOSHI_DOWNB, ROUTE_DOC_SIDEB,
    ROUTE_GANON_UPB, ROUTE_MARIO_SIDEB, ROUTE_YOUNGLINK_UPB, ROUTE_DONKEY_UPB, ROUTE_LINK_UPB, ROUTE_ROY_UPB,
    ROUTE_MEWTWO_UPB, ROUTE_ZELDA_UPB, ROUTE_PICHU_UPB, ROUTE_KIRBY_UPB, ROUTE_BOWSER_UPB, ROUTE_COUNT };
static const LedgeRoute LedgeRoutes[ROUTE_COUNT] = {
    [ROUTE_PUFF_EMPTY] = {CPUACT_NONE, 2, 3},
    [ROUTE_PUFF_FAIR] = {CPUACT_FAIR, 2, 2, 1, 8},
    [ROUTE_PUFF_FALLING_FAIR] = {CPUACT_FAIR, 0, 0, 2, 5},
    [ROUTE_PUFF_POUND] = {CPUACT_SIDEBTOWARD, 2, 2, 4, 10, LEDGE_ROUTE_STAGE},
    [ROUTE_FOX_UPB] = {CPUACT_UPB, 0, 0, 2, 2}, // The fire's charge takes the ledge, so it never goes off.
    [ROUTE_FALCO_UPB] = {CPUACT_UPB, 2, 2, 1, 1}, // He hangs too low to do it without a jump.
    [ROUTE_SPACIE_SIDEB] = {CPUACT_SIDEBTOWARD, 2, 1, 5, 9, LEDGE_ROUTE_STAGE},
    [ROUTE_MARTH_UPB] = {CPUACT_UPB, 0, 0, 16, 3, LEDGE_ROUTE_FAST},
    [ROUTE_MARTH_SIDEB] = {CPUACT_SIDEBTOWARD, 0, 0, 2, 3},
    // The rest are from scripts/ledge_routes.py stalls: the soonest frames that always take the ledge back.
    [ROUTE_SHEIK_UPB] = {CPUACT_UPB, 0, 0, 19, 3},
    [ROUTE_PEACH_UPB] = {CPUACT_UPB, 0, 0, 12, 3, LEDGE_ROUTE_FAST},
    [ROUTE_PIKACHU_UPB] = {CPUACT_UPB, 0, 0, 20, 3, LEDGE_ROUTE_FAST},
    [ROUTE_SAMUS_UPB] = {CPUACT_UPB, 0, 0, 14, 3, LEDGE_ROUTE_FAST},
    [ROUTE_YOSHI_DOWNB] = {CPUACT_DOWNB, 2, 0, 10, 4},
    [ROUTE_DOC_SIDEB] = {CPUACT_SIDEBTOWARD, 2, 0, 1, 3},
    [ROUTE_GANON_UPB] = {CPUACT_UPB, 0, 0, 11, 2, LEDGE_ROUTE_FAST},
    [ROUTE_MARIO_SIDEB] = {CPUACT_SIDEBTOWARD, 0, 0, 2, 3},
    [ROUTE_YOUNGLINK_UPB] = {CPUACT_UPB, 0, 0, 20, 3, LEDGE_ROUTE_FAST},
    [ROUTE_DONKEY_UPB] = {CPUACT_UPB, 0, 0, 7, 2, LEDGE_ROUTE_FAST},
    [ROUTE_LINK_UPB] = {CPUACT_UPB, 0, 0, 14, 3, LEDGE_ROUTE_FAST},
    [ROUTE_ROY_UPB] = {CPUACT_UPB, 0, 0, 12, 2, LEDGE_ROUTE_FAST},
    [ROUTE_MEWTWO_UPB] = {CPUACT_UPB, 0, 0, 20, 3, LEDGE_ROUTE_FAST},
    [ROUTE_ZELDA_UPB] = {CPUACT_UPB, 2, 0, 1, 3},
    [ROUTE_PICHU_UPB] = {CPUACT_UPB, 0, 0, 19, 3, LEDGE_ROUTE_FAST},
    [ROUTE_KIRBY_UPB] = {CPUACT_UPB, 0, 0, 20, 3, LEDGE_ROUTE_FAST},
    [ROUTE_BOWSER_UPB] = {CPUACT_UPB, 0, 0, 8, 3, LEDGE_ROUTE_FAST},
};
/* The aerials each character with one row for them uses from a ledge hop, by internal kind. */
enum { LEDGE_NAIR = 1, LEDGE_FAIR = 2, LEDGE_DAIR = 4, LEDGE_BAIR = 8, LEDGE_UAIR = 16 };
static const u8 LedgeHopAerials[FTKIND_ROY + 1] = {
    [FTKIND_SHEIK] = LEDGE_FAIR | LEDGE_NAIR | LEDGE_BAIR,
    [FTKIND_FALCON] = LEDGE_NAIR | LEDGE_UAIR | LEDGE_FAIR,
    [FTKIND_PEACH] = LEDGE_FAIR | LEDGE_NAIR | LEDGE_DAIR,
    [FTKIND_POPO] = LEDGE_NAIR | LEDGE_BAIR | LEDGE_UAIR,
    [FTKIND_PIKACHU] = LEDGE_NAIR | LEDGE_FAIR | LEDGE_UAIR,
    [FTKIND_SAMUS] = LEDGE_NAIR | LEDGE_FAIR | LEDGE_UAIR,
    [FTKIND_YOSHI] = LEDGE_NAIR | LEDGE_DAIR | LEDGE_FAIR,
    [FTKIND_DRMARIO] = LEDGE_NAIR | LEDGE_BAIR | LEDGE_UAIR,
    [FTKIND_LUIGI] = LEDGE_NAIR | LEDGE_DAIR | LEDGE_FAIR,
    [FTKIND_MARIO] = LEDGE_NAIR | LEDGE_BAIR | LEDGE_UAIR,
    [FTKIND_YOUNGLINK] = LEDGE_NAIR | LEDGE_FAIR | LEDGE_DAIR,
    [FTKIND_DK] = LEDGE_BAIR | LEDGE_NAIR | LEDGE_UAIR,
    [FTKIND_LINK] = LEDGE_NAIR | LEDGE_UAIR | LEDGE_DAIR,
    [FTKIND_ROY] = LEDGE_FAIR | LEDGE_NAIR | LEDGE_DAIR,
    [FTKIND_GAW] = LEDGE_FAIR | LEDGE_BAIR | LEDGE_UAIR,
    [FTKIND_MEWTWO] = LEDGE_NAIR | LEDGE_BAIR,
    [FTKIND_ZELDA] = LEDGE_NAIR | LEDGE_FAIR | LEDGE_BAIR,
    [FTKIND_PICHU] = LEDGE_NAIR | LEDGE_FAIR | LEDGE_UAIR,
    [FTKIND_NESS] = LEDGE_FAIR | LEDGE_NAIR | LEDGE_UAIR,
    [FTKIND_KIRBY] = LEDGE_FAIR | LEDGE_BAIR | LEDGE_NAIR,
    [FTKIND_BOWSER] = LEDGE_FAIR | LEDGE_NAIR | LEDGE_BAIR,
};
/* Ledgedashes, by internal kind: the frame it jumps on, the one it air dodges on, holding in between, and how far down
 * from flat it aims. The first is the soonest there is, and each one after lands a frame or so later, the most inside
 * of its frame's. scripts/ledge_routes.py finds these in the game's own code, the same on every legal stage. */
#define LEDGE_DASHES 6
typedef struct LedgeDash { u8 jump, dodge, angle; } LedgeDash;
static const LedgeDash LedgeDashes[FTKIND_ROY + 1][LEDGE_DASHES] = {
    [0] = {{2, 7, 45}, {2, 7, 30}, {2, 7, 17}, {2, 8, 30}, {3, 9, 30}, {2, 9, 45}}, // Mario, lands on 7, 8, 9, 10, 11, 12 3/4/7/8/8/9 in
    [1] = {{2, 5, 17}, {2, 6, 45}, {3, 7, 45}, {3, 7, 30}, {3, 8, 60}, {4, 9, 60}}, // Fox, lands on 6, 8, 9, 10, 11, 12 3/5/4/7/5/4 in
    [2] = {{2, 13, 17}, {2, 14, 45}, {2, 14, 30}, {2, 14, 17}, {2, 15, 30}, {2, 16, 30}}, // Falcon, lands on 13, 14, 15, 16, 17, 18 3/4/5/7/8/10 in
    [3] = {{2, 14, 30}, {2, 14, 17}, {2, 15, 30}, {2, 16, 45}, {2, 16, 30}, {4, 17, 17}}, // Donkey Kong, lands on 15, 16, 17, 18, 19, 20 4/7/7/7/10/9 in
    [4] = {{2, 8, 17}, {2, 9, 30}, {3, 10, 30}, {2, 10, 45}, {2, 10, 30}, {3, 12, 45}}, // Kirby, lands on 9, 10, 11, 12, 13, 14 3/4/3/4/7/6 in
    [5] = {{2, 13, 30}, {2, 13, 17}, {2, 14, 30}, {2, 15, 45}, {2, 15, 30}, {3, 16, 30}}, // Bowser, lands on 14, 15, 16, 17, 18, 19 3/6/6/5/9/8 in
    [6] = {{2, 11, 17}, {2, 12, 30}, {2, 13, 30}, {3, 14, 30}, {2, 15, 45}, {3, 15, 30}}, // Link, lands on 13, 14, 15, 16, 17, 18 5/5/7/7/8/10 in
    [7] = {{2, 9, 30}, {3, 10, 30}, {2, 9, 17}, {2, 10, 30}, {2, 11, 45}, {4, 12, 30}}, // Sheik, lands on 10, 11, 12, 13, 14, 15 4/3/8/8/8/8 in
    [8] = {{2, 17, 45}, {3, 18, 30}, {2, 17, 30}, {2, 18, 45}, {2, 19, 60}, {3, 20, 60}}, // Ness, lands on 18, 19, 20, 21, 22, 23 3/5/8/8/7/7 in
    [9] = {{2, 31, 45}, {2, 31, 30}, {2, 32, 30}, {3, 33, 30}, {3, 34, 45}, {2, 34, 60}}, // Peach, lands on 31, 32, 33, 34, 35, 36 1/2/5/4/4/4 in
    [10] = {{2, 7, 30}, {2, 7, 17}, {2, 8, 30}, {3, 9, 30}, {3, 10, 45}, {4, 11, 45}}, // Ice Climbers, lands on 8, 9, 10, 11, 12, 13 2/5/7/7/6/5 in
    [11] = {{2, 7, 30}, {2, 7, 17}, {2, 8, 30}, {3, 9, 30}, {3, 10, 45}, {4, 11, 45}}, // Nana, lands on 8, 9, 10, 11, 12, 13 2/5/7/7/6/5 in
    [12] = {{2, 6, 17}, {2, 7, 45}, {2, 7, 30}, {2, 8, 45}, {3, 9, 45}, {5, 10, 17}}, // Pikachu, lands on 7, 8, 9, 10, 11, 12 3/3/6/6/6/6 in
    [13] = {{2, 17, 17}, {2, 18, 45}, {2, 18, 17}, {2, 19, 17}, {2, 20, 30}, {2, 20, 17}}, // Samus, lands on 17, 18, 19, 20, 21, 22 4/3/6/7/8/9 in
    [14] = {{2, 21, 30}, {3, 22, 30}, {2, 22, 45}, {3, 23, 45}, {4, 24, 45}, {4, 25, 60}}, // Yoshi, lands on 23, 24, 25, 26, 27, 28 3/3/3/3/2/2 in
    [15] = {{2, 10, 17}, {2, 11, 30}, {2, 12, 45}, {2, 12, 30}, {3, 12, 17}, {2, 14, 45}}, // Jigglypuff, lands on 11, 12, 13, 14, 15, 16 2/3/3/6/7/7 in
    [16] = {{2, 27, 30}, {4, 30, 45}, {6, 33, 60}}, // Mewtwo, lands on 29, 33, 36 3/4/2 in
    [17] = {{2, 8, 60}, {2, 8, 30}, {3, 9, 30}, {2, 9, 45}, {4, 10, 17}, {2, 10, 45}}, // Luigi, lands on 8, 9, 10, 11, 12, 13 2/5/4/6/7/9 in
    [18] = {{2, 17, 45}, {2, 17, 30}, {2, 18, 45}, {2, 19, 45}, {2, 20, 60}, {2, 20, 45}}, // Marth, lands on 17, 18, 19, 20, 21, 22 3/4/5/7/6/9 in
    [19] = {{2, 18, 45}, {2, 18, 30}, {2, 19, 30}, {2, 20, 30}, {3, 21, 30}, {2, 22, 45}}, // Zelda, lands on 18, 19, 20, 21, 22, 23 3/4/6/8/7/9 in
    [20] = {{2, 8, 30}, {2, 8, 17}, {2, 9, 45}, {2, 9, 30}, {3, 10, 17}, {2, 10, 30}}, // Young Link, lands on 8, 9, 10, 11, 12, 13 3/4/4/6/8/9 in
    [21] = {{2, 7, 45}, {2, 7, 30}, {2, 7, 17}, {2, 8, 30}, {3, 9, 30}, {2, 9, 45}}, // Dr. Mario, lands on 7, 8, 9, 10, 11, 12 3/4/7/8/8/9 in
    [22] = {{2, 6, 17}, {3, 7, 17}, {2, 7, 45}, {3, 8, 45}, {3, 8, 30}, {5, 10, 30}}, // Falco, lands on 7, 8, 9, 10, 11, 12 4/3/4/4/7/5 in
    [23] = {{2, 5, 45}, {2, 5, 30}, {2, 6, 45}, {3, 7, 45}, {5, 8, 17}, {3, 8, 60}}, // Pichu, lands on 6, 7, 8, 9, 10, 11 2/4/5/4/6/4 in
    [24] = {{2, 11, 17}, {2, 12, 45}, {2, 12, 30}, {2, 12, 17}, {2, 13, 30}, {2, 14, 45}}, // Mr. Game & Watch, lands on 11, 12, 13, 14, 15, 16 3/4/5/8/8/8 in
    [25] = {{2, 17, 17}, {2, 18, 17}, {2, 19, 17}, {2, 20, 17}, {3, 21, 17}, {5, 22, 17}}, // Ganondorf, lands on 17, 18, 19, 20, 21, 22 2/3/3/3/3/2 in
    [26] = {{2, 16, 30}, {2, 17, 45}, {2, 17, 30}, {2, 18, 45}, {3, 19, 30}, {2, 20, 45}}, // Roy, lands on 16, 17, 18, 19, 20, 21 4/4/6/5/7/8 in
};
/* The stick for an angle down from flat, of 127. */
static const u8 LedgeDash_Stick[][3] = {{17, 121, 37}, {30, 109, 63}, {45, 89, 89}, {60, 63, 109}};

/* How high its feet can be over the ledge to take it, falling, from its ledge grab box. */
typedef struct LedgeReach { float low, high; } LedgeReach;
static LedgeReach LedgeReach_Of(CollData *coll) {
    return (LedgeReach) {-coll->cliffgrab_y_offset - coll->cliffgrab_height * .5f, -coll->cliffgrab_y_offset + coll->cliffgrab_height * .5f};
}

/* Fox's and Falco's double lasers from a ledge hop. Each height is the pair of heights its lasers fly at, over
 * the stage: Low hits someone standing or crouching, Mid the top of someone standing, High someone jumping. */
enum LedgeLaser { LEDGE_LASER_RANDOM, LEDGE_LASER_LOW, LEDGE_LASER_MID, LEDGE_LASER_HIGH, LEDGE_LASER_COUNT };
static const float LedgeLaser_Heights[LEDGE_LASER_COUNT][2] = {{0, 0}, {8, 8}, {17, 8}, {26, 8}};
#define LEDGE_LASER_MAX_DROP 9
#define LEDGE_LASER_FRAMES 80
/* The frames it jumps, presses B and fast falls on, and its second laser's. */
typedef struct LedgeLaserPlan { u8 jump, press, fastfall, second; float heights[2]; } LedgeLaserPlan;

/* Pick the frames whose two lasers come closest to `want`, from hanging with the feet at `hang` over the ledge.
 * A laser leaves from `air` over the feet of the frame before it (laser_lines.h), and the fighter lands once
 * the bottom of its ECB is down to the stage. A jump in the air starts at its own speed whatever the fall was, and
 * goes on rising through the blaster. */
static int LedgeLaser_Plan(FighterData *ft, float hang, const float *want, LedgeLaserPlan *plan) {
    const Blaster *blaster = BlasterOf(ft);
    float gravity = ft->attr.gravity, terminal = ft->attr.terminal_velocity, fast = ft->attr.fastfall_velocity;
    float jump_speed = ft->attr.jump_v_initial_velocity * ft->attr.air_jump_v_multiplier;
    float best = 1000;
    for (int drop = 0; drop <= LEDGE_LASER_MAX_DROP; ++drop) {
        float feet[LEDGE_LASER_FRAMES], vy = jump_speed;
        int jump = 2 + drop, peak = 0;
        feet[jump - 1] = hang - gravity - fast * drop;
        for (int frame = jump; frame < LEDGE_LASER_FRAMES; ++frame) {
            vy -= gravity;
            if (vy < -terminal) vy = -terminal;
            if (!peak && vy < 0) peak = frame; // The first frame it falls, and it can fast fall from the next.
            feet[frame] = feet[frame - 1] + vy;
        }
        if (!peak || feet[peak - 1] + blaster->ecb_bottom < 1) continue; // It never gets over the stage.
        for (int press = jump + 1; press <= peak + 4; ++press) {
            int first = press + blaster->delay, second = first + blaster->loop;
            if (second >= LEDGE_LASER_FRAMES) break;
            // Fast falling between the two only lowers the second. None before the second is the last choice.
            for (int fastfall = first > peak ? first : peak + 1; fastfall <= second; ++fastfall) {
                float a = feet[first - 1], b = fastfall < second ? feet[fastfall - 1] - fast * (second - fastfall) : feet[second - 1];
                if (first <= peak && a + blaster->air < 2) continue; // Into the side of the stage.
                if (first > peak && a + blaster->ecb_bottom <= .5f) continue;
                if (second <= peak || b + blaster->ecb_bottom <= .5f) continue; // Landed.
                float high = a + blaster->air - want[0], low = b + blaster->air - want[1];
                float miss = (high < 0 ? -high : high) + (low < 0 ? -low : low) + drop * .1f;
                if (miss >= best) continue;
                best = miss;
                *plan = (LedgeLaserPlan) {jump, press, fastfall, second, {a + blaster->air, b + blaster->air}};
            }
        }
    }
    return best < 1000;
}


/* How low each character's feet hang from the ledge, by internal kind (tests/ledgechase_sim.py's Climber.hang). */
static const float LedgeHang[FTKIND_ROY + 1] = {
    [0] = -11.8f, // Mario
    [1] = -14.4f, // Fox
    [2] = -23.1f, // Falcon
    [3] = -20.0f, // Donkey Kong
    [4] = -9.2f, // Kirby
    [5] = -23.5f, // Bowser
    [6] = -18.8f, // Link
    [7] = -19.9f, // Sheik
    [8] = -10.7f, // Ness
    [9] = -17.2f, // Peach
    [10] = -12.3f, // Ice Climbers
    [12] = -10.3f, // Pikachu
    [13] = -22.9f, // Samus
    [14] = -13.2f, // Yoshi
    [15] = -9.4f, // Jigglypuff
    [16] = -13.8f, // Mewtwo
    [17] = -13.4f, // Luigi
    [18] = -23.7f, // Marth
    [19] = -18.9f, // Zelda
    [20] = -14.8f, // Young Link
    [21] = -11.8f, // Dr. Mario
    [22] = -16.5f, // Falco
    [23] = -6.2f, // Pichu
    [24] = -16.1f, // Mr. Game & Watch
    [25] = -25.7f, // Ganondorf
    [26] = -22.3f, // Roy
};
/* Jumping up to the side platform by the ledge. */
enum LedgePlatformMove { PLATFORM_AERIAL, PLATFORM_DROP, PLATFORM_LASER };
enum {
    PLATFORM_LIP = -5,          // Its feet are this low when its body clears the ledge.
    PLATFORM_IN = 8,            // How far onto the platform it aims for,
    PLATFORM_EDGE = 1,          // and the least it can land on.
    PLATFORM_LAST_JUMP = 5,     // The latest frame it jumps on.
    PLATFORM_LASER_HEIGHT = 9,  // How high over the stage a laser from the drop flies.
};
/* How far the bottom of the ECB is over the feet: at the top of a double jump, falling from it, and in a neutral air.
 * A multijump doesn't tuck. */
static const float PLATFORM_TUCK = 5.4f, PLATFORM_TUCK_FALL = 6.4f, PLATFORM_TUCK_NAIR = 3;
/* A platform from the ledge: its near and far ends inside it, and its height over it. */
typedef struct LedgePlatform { float near, far, height; } LedgePlatform;
static float LedgePlatform_Target(const LedgePlatform *platform) {
    return platform->near + PLATFORM_IN < PLATFORM_IN ? PLATFORM_IN : platform->near + PLATFORM_IN;
}
/* The frame it lands on the platform, jumping on `jump` with its feet hanging at `hang`, or 0 if it doesn't. It
 * holds in as it jumps, which starts it at full drift past the side of the stage. A multijumper goes straight up
 * first, and goes on jumping until it's high enough. */
static int LedgePlatform_Lands(FighterData *ft, const LedgePlatform *platform, float hang, int jump, int move) {
    float height = hang, inside = -3, vy = 0, vx = 0, gravity = ft->attr.gravity, terminal = ft->attr.terminal_velocity;
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base, most = ft->attr.aerial_drift_max;
    int multi = ft->flags.is_multijump && ft->multi_jump_desc, left = multi ? ft->attr.max_jumps - 1 : 1, used = 0;
    float feet = multi ? 0 : move == PLATFORM_AERIAL ? PLATFORM_TUCK_NAIR : PLATFORM_TUCK;
    float falling = feet == PLATFORM_TUCK ? PLATFORM_TUCK_FALL : feet, last = height + feet, target = LedgePlatform_Target(platform);
    for (int frame = 1; frame < 120; ++frame) {
        if (frame == jump || (used && used < left && vy <= .5f && height + feet < platform->height)) {
            if (used >= left) return 0;
            vy = multi ? ft->multi_jump_desc->jump_vel_y[used < 5 ? used : 4] :
                ft->attr.jump_v_initial_velocity * ft->attr.air_jump_v_multiplier;
            if (!multi) vx = ft->attr.air_jump_h_multiplier;
            ++used;
        }
        vy -= gravity;
        if (vy < -terminal) vy = -terminal;
        if (multi ? height > -9 : used) {
            vx += inside + vx * 4 < target ? accel : -accel;
            if (vx > most) vx = most;
        }
        height += vy;
        inside += vx;
        if (height < PLATFORM_LIP && inside > -3) inside = -3; // Against the side of the stage.
        float now = height + (vy < 0 && last >= platform->height ? falling : feet), was = last;
        last = now;
        if (vy < 0 && now < platform->height) {
            if (was < platform->height) {
                if (used >= left) return 0;
            } else return inside >= platform->near + PLATFORM_EDGE && inside <= platform->far - PLATFORM_EDGE ? frame : 0;
        }
    }
    return 0;
}

#endif
