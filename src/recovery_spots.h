#ifndef TM_RECOVERY_SPOTS_H
#define TM_RECOVERY_SPOTS_H
/* Recovery Sweetspots (T14): where to start every recovery from to grab the
 * ledge, for all 26 characters. Training Mode's Recovery Sweetspots (You or
 * Everyone, player_overlays_game.c) and its Slippi Gecko codes draw it.
 *
 * Every mark only depends on the character and the ledge, so none of them move:
 * it's your feet's spot for a move done from a standstill, held toward the
 * stage, relative to the ledge, out from the stage and up, in tenths. The up-Bs
 * with a guide of their own (upb_guides.h) are drawn by that. The rest are
 * scripts/recovery_spots.py's, which flies each move with the game's own code
 * and has the rules. notes/RECOVERY-SWEETSPOT-TODO.md lists every move, and
 * what's left out and why.
 *
 * The shape says which move it is:
 * - Up-B: a ring, or a dot with a line on from it. The dot is the fastest grab.
 * - Side-B: a solid thick bar. - Double jump: a dotted line, where the rings
 *   show. - Air dodge: a dashed line. - Grapple: a thin slanted line, dim where
 *   Battlefield's side is a ceiling, which it can't hold onto.
 * - Down-B, mashed: two thin lines.
 * A line's lowest spot is what counts: from over it you still grab, on the way
 * down after, as long as you've still the distance. */
#include "upb_guides.h"
#include "peak_dashes.h"

enum RecoverySpotMove {
    SPOT_UP_B, SPOT_SIDE_B, SPOT_DOUBLE_JUMP, SPOT_AIR_DODGE, SPOT_GRAPPLE, SPOT_DOWN_B,
    SPOT_MOVES,
    SPOT_RING = SPOT_MOVES, // Ness's up-B: x0 is its radius, y0 how far over the X its middle is.
};

/* A mark from (x0, y0) to (x1, y1), in tenths. dim is for a shorter version of
 * a move, an up-B turned toward the stage, or where a grapple can't hold onto
 * Battlefield. */
typedef struct RecoverySpot {
    u8 move, dim;
    s16 x0, y0, x1, y1;
} RecoverySpot;

// The rows are scripts/recovery_spots.py --write's.
static const RecoverySpot Recovery_Spots[] = {
    {SPOT_AIR_DODGE, 0, 0, -21, 505, -21}, // Mario
    {SPOT_DOUBLE_JUMP, 0, 0, -445, 326, -445},
    {SPOT_DOWN_B, 0, 172, -273, 313, -273},
    {SPOT_SIDE_B, 0, 0, -239, 142, -239},
    {SPOT_AIR_DODGE, 0, 0, 228, 524, 228}, // Fox
    {SPOT_DOUBLE_JUMP, 0, 0, -535, 268, -535},
    {SPOT_SIDE_B, 1, 105, -173, 235, -173},
    {SPOT_SIDE_B, 1, 293, -173, 423, -173},
    {SPOT_SIDE_B, 1, 480, -173, 610, -173},
    {SPOT_SIDE_B, 0, 667, -173, 797, -173},
    {SPOT_AIR_DODGE, 0, 0, 48, 517, 48}, // Captain Falcon
    {SPOT_DOUBLE_JUMP, 0, 0, -435, 303, -435},
    {SPOT_SIDE_B, 0, 582, 412, 713, 412},
    {SPOT_AIR_DODGE, 0, 0, 10, 539, 10}, // Donkey Kong
    {SPOT_DOUBLE_JUMP, 0, 0, -466, 390, -466},
    {SPOT_UP_B, 0, 638, -402, 750, -368},
    {SPOT_UP_B, 0, 750, -368, 862, -270},
    {SPOT_UP_B, 0, 862, -270, 960, -132},
    {SPOT_UP_B, 0, 960, -132, 1072, 60},
    {SPOT_AIR_DODGE, 0, 0, 43, 499, 43}, // Kirby
    {SPOT_DOUBLE_JUMP, 0, 0, -365, 260, -365},
    {SPOT_AIR_DODGE, 0, 0, 70, 524, 70}, // Bowser
    {SPOT_DOUBLE_JUMP, 0, 0, -441, 302, -441},
    {SPOT_UP_B, 0, 201, -428, 231, -424},
    {SPOT_UP_B, 0, 231, -424, 256, -416},
    {SPOT_UP_B, 0, 256, -416, 282, -404},
    {SPOT_UP_B, 0, 282, -404, 320, -380},
    {SPOT_AIR_DODGE, 0, 0, 20, 529, 20}, // Link
    {SPOT_DOUBLE_JUMP, 0, 0, -398, 310, -398},
    {SPOT_GRAPPLE, 0, 618, -93, 591, -136},
    {SPOT_GRAPPLE, 1, 591, -136, 480, -231},
    {SPOT_UP_B, 0, 269, -629, 329, -604},
    {SPOT_UP_B, 0, 329, -604, 383, -534},
    {SPOT_UP_B, 0, 383, -534, 437, -419},
    {SPOT_UP_B, 0, 437, -419, 497, -239},
    {SPOT_AIR_DODGE, 0, 0, 42, 511, 42}, // Sheik
    {SPOT_DOUBLE_JUMP, 0, 0, -555, 312, -555},
    {SPOT_AIR_DODGE, 0, 0, 1, 525, 1}, // Ness
    {SPOT_DOUBLE_JUMP, 0, 0, -649, 578, -649},
    {SPOT_RING, 0, 882, 146, 0, 0},
    {SPOT_AIR_DODGE, 0, 0, 112, 652, 112}, // Peach
    {SPOT_DOUBLE_JUMP, 0, 0, -552, 639, -552},
    {SPOT_SIDE_B, 1, 238, 328, 358, 328},
    {SPOT_SIDE_B, 0, 303, 328, 423, 328},
    {SPOT_AIR_DODGE, 0, 0, 4, 496, 4}, // Popo
    {SPOT_DOUBLE_JUMP, 0, 0, -480, 309, -480},
    {SPOT_SIDE_B, 0, 967, -94, 1107, -94},
    {SPOT_UP_B, 0, 70, -278, 70, 157},
    {SPOT_AIR_DODGE, 0, 0, 65, 488, 65}, // Pikachu
    {SPOT_DOUBLE_JUMP, 0, 0, -430, 286, -430},
    {SPOT_SIDE_B, 1, 450, 420, 560, 420},
    {SPOT_SIDE_B, 0, 592, 392, 702, 392},
    {SPOT_AIR_DODGE, 0, 0, -6, 472, -6}, // Samus
    {SPOT_DOUBLE_JUMP, 0, 0, -388, 349, -388},
    {SPOT_GRAPPLE, 0, 583, -95, 556, -138},
    {SPOT_GRAPPLE, 1, 556, -138, 445, -233},
    {SPOT_AIR_DODGE, 0, 0, 40, 537, 40}, // Yoshi
    {SPOT_DOUBLE_JUMP, 0, 0, -694, 742, -694},
    {SPOT_AIR_DODGE, 0, 0, -11, 619, -11}, // Jigglypuff
    {SPOT_DOUBLE_JUMP, 0, 0, -349, 350, -349},
    {SPOT_SIDE_B, 0, 291, -172, 401, -172},
    {SPOT_AIR_DODGE, 0, 0, -155, 425, -155}, // Mewtwo
    {SPOT_DOUBLE_JUMP, 0, 0, -790, 621, -790},
    {SPOT_AIR_DODGE, 0, 0, -69, 489, -69}, // Luigi
    {SPOT_DOUBLE_JUMP, 0, 0, -506, 352, -506},
    {SPOT_DOWN_B, 0, 309, -311, 453, -311},
    {SPOT_SIDE_B, 1, 461, 371, 604, 371},
    {SPOT_SIDE_B, 0, 610, 341, 753, 341},
    {SPOT_AIR_DODGE, 0, 0, -47, 522, -47}, // Marth
    {SPOT_DOUBLE_JUMP, 0, 0, -457, 345, -457},
    {SPOT_SIDE_B, 0, 0, -254, 140, -254},
    {SPOT_AIR_DODGE, 0, 0, 138, 619, 138}, // Zelda
    {SPOT_DOUBLE_JUMP, 0, 0, -320, 319, -320},
    {SPOT_AIR_DODGE, 0, 0, 30, 529, 30}, // Young Link
    {SPOT_DOUBLE_JUMP, 0, 0, -408, 310, -408},
    {SPOT_GRAPPLE, 0, 441, -67, 414, -110},
    {SPOT_GRAPPLE, 1, 414, -110, 303, -205},
    {SPOT_UP_B, 0, 325, -624, 397, -599},
    {SPOT_UP_B, 0, 397, -599, 477, -519},
    {SPOT_UP_B, 0, 477, -519, 549, -400},
    {SPOT_UP_B, 0, 549, -400, 621, -237},
    {SPOT_AIR_DODGE, 0, 0, -21, 505, -21}, // Dr. Mario
    {SPOT_DOUBLE_JUMP, 0, 0, -445, 336, -445},
    {SPOT_DOWN_B, 0, 172, -273, 313, -273},
    {SPOT_AIR_DODGE, 0, 0, 178, 520, 178}, // Falco
    {SPOT_DOUBLE_JUMP, 0, 0, -556, 294, -556},
    {SPOT_SIDE_B, 1, 105, -175, 238, -175},
    {SPOT_SIDE_B, 1, 270, -175, 403, -175},
    {SPOT_SIDE_B, 1, 435, -175, 568, -175},
    {SPOT_SIDE_B, 0, 600, -175, 733, -175},
    {SPOT_AIR_DODGE, 0, 0, 135, 488, 135}, // Pichu
    {SPOT_DOUBLE_JUMP, 0, 0, -360, 286, -360},
    {SPOT_SIDE_B, 1, 450, 492, 560, 492},
    {SPOT_SIDE_B, 0, 592, 484, 702, 484},
    {SPOT_AIR_DODGE, 0, 0, -4, 527, -4}, // Mr. Game & Watch
    {SPOT_DOUBLE_JUMP, 0, 0, -445, 360, -445},
    {SPOT_AIR_DODGE, 0, 0, 31, 489, 31}, // Ganondorf
    {SPOT_DOUBLE_JUMP, 0, 0, -381, 228, -381},
    {SPOT_SIDE_B, 0, 486, 412, 633, 412},
    {SPOT_AIR_DODGE, 0, 0, 14, 522, 14}, // Roy
    {SPOT_DOUBLE_JUMP, 0, 0, -421, 309, -421},
    {SPOT_SIDE_B, 0, 0, -225, 142, -225},
};
/* Where each character's start in it, by internal kind, and the end. */
static const u8 Recovery_First[FTKIND_ROY + 2] = {
    0, 4, 10, 13, 19, 21, 27, 35, 37, 40, 44, 48, 48, 52,
    56, 58, 61, 63, 68, 71, 73, 81, 84, 90, 94, 96, 99, 102,
};
// End of the table.

/* Whose marks they are is the color, and the move is its shade (T14): one
 * player's are all shades of one color, so two characters' at once read apart.
 * The first four are the game's port colors in order, and gray is for a port
 * past them. */
typedef struct RecoveryColors { GXColor of[SPOT_MOVES]; } RecoveryColors;
enum { SHADES_RED, SHADES_BLUE, SHADES_YELLOW, SHADES_GREEN, SHADES_GRAY, SHADES_ORANGE, SHADES_COUNT };
static const RecoveryColors Recovery_Shades[SHADES_COUNT] = {
    [SHADES_RED] = { {
        [SPOT_UP_B] = { 0xff, 0x46, 0x46, 0xff }, [SPOT_SIDE_B] = { 0xff, 0x82, 0x64, 0xff },
        [SPOT_AIR_DODGE] = { 0xff, 0xb9, 0xaf, 0xff }, [SPOT_DOUBLE_JUMP] = { 0xff, 0x82, 0xa5, 0xff },
        [SPOT_GRAPPLE] = { 0xff, 0xd2, 0xdc, 0xff }, [SPOT_DOWN_B] = { 0xd2, 0x28, 0x5a, 0xff },
    } },
    [SHADES_BLUE] = { {
        [SPOT_UP_B] = { 0x46, 0x82, 0xff, 0xff }, [SPOT_SIDE_B] = { 0x46, 0xbe, 0xff, 0xff },
        [SPOT_AIR_DODGE] = { 0x50, 0xff, 0xff, 0xff }, [SPOT_DOUBLE_JUMP] = { 0x9b, 0xb4, 0xff, 0xff },
        [SPOT_GRAPPLE] = { 0xbe, 0xe1, 0xff, 0xff }, [SPOT_DOWN_B] = { 0x00, 0x96, 0xc8, 0xff },
    } },
    [SHADES_YELLOW] = { {
        [SPOT_UP_B] = { 0xff, 0xc8, 0x00, 0xff }, [SPOT_SIDE_B] = { 0xff, 0xeb, 0x32, 0xff },
        [SPOT_AIR_DODGE] = { 0xff, 0xff, 0x9b, 0xff }, [SPOT_DOUBLE_JUMP] = { 0xe6, 0xbe, 0x64, 0xff },
        [SPOT_GRAPPLE] = { 0xff, 0xf0, 0xcd, 0xff }, [SPOT_DOWN_B] = { 0xd2, 0x9b, 0x00, 0xff },
    } },
    [SHADES_GREEN] = { {
        [SPOT_UP_B] = { 0x32, 0xc8, 0x46, 0xff }, [SPOT_SIDE_B] = { 0x82, 0xeb, 0x46, 0xff },
        [SPOT_AIR_DODGE] = { 0xb4, 0xff, 0xaa, 0xff }, [SPOT_DOUBLE_JUMP] = { 0x64, 0xdc, 0xa0, 0xff },
        [SPOT_GRAPPLE] = { 0xd7, 0xff, 0xd2, 0xff }, [SPOT_DOWN_B] = { 0x1e, 0x96, 0x3c, 0xff },
    } },
    [SHADES_GRAY] = { {
        [SPOT_UP_B] = { 0xa0, 0xa0, 0xa0, 0xff }, [SPOT_SIDE_B] = { 0xbe, 0xbe, 0xbe, 0xff },
        [SPOT_AIR_DODGE] = { 0xe6, 0xe6, 0xe6, 0xff }, [SPOT_DOUBLE_JUMP] = { 0xaa, 0xaa, 0xbe, 0xff },
        [SPOT_GRAPPLE] = { 0xd2, 0xd2, 0xdc, 0xff }, [SPOT_DOWN_B] = { 0x82, 0x82, 0x82, 0xff },
    } },
    [SHADES_ORANGE] = { {
        [SPOT_UP_B] = { 0xff, 0x82, 0x1e, 0xff }, [SPOT_SIDE_B] = { 0xff, 0xaa, 0x32, 0xff },
        [SPOT_AIR_DODGE] = { 0xff, 0xd7, 0x8c, 0xff }, [SPOT_DOUBLE_JUMP] = { 0xff, 0xaa, 0x78, 0xff },
        [SPOT_GRAPPLE] = { 0xff, 0xe1, 0xc3, 0xff }, [SPOT_DOWN_B] = { 0xd2, 0x64, 0x14, 0xff },
    } },
};
static inline const RecoveryColors *Recovery_PortShades(int port) {
    return &Recovery_Shades[port >= 0 && port < SHADES_GRAY ? port : SHADES_GRAY];
}

/* Widths, in sixths of a pixel, and how far apart a down-B's two lines are. */
#define SPOT_BAR_WIDTH 24
#define SPOT_LINE_WIDTH 12
#define SPOT_THIN_WIDTH 8
#define SPOT_PAIR 1.f
#define SPOT_TENTH .1f

static inline void Spot_Vertex(float x, float y, unsigned rgba) {
    GFX_AddVtx(x, y, 0, (GXColor) { rgba >> 24, rgba >> 16, rgba >> 8, rgba });
}

/* A level line in pattern p, fitted to its ends (PeakFit). */
static inline void Spot_Dashes(Vec2 a, Vec2 b, const PeakPattern *p, GXColor color) {
    float left = a.X < b.X ? a.X : b.X, right = a.X < b.X ? b.X : a.X, space;
    int gaps = PeakFit(right - left, p, &space);
    unsigned rgba = (unsigned)color.r << 24 | color.g << 16 | color.b << 8 | color.a;
    GUIDE_START(PeakFitted(left, right, a.Y, p, gaps, space, 0, 0),
                (GFX_Params) { .shape = GX_LINES, .size = SPOT_LINE_WIDTH, .no_depth = true });
    PeakFitted(left, right, a.Y, p, gaps, space, rgba, Spot_Vertex);
}

/* Ness's ring: PK Thunder 2 goes any way the thunder hits him from, so it has
 * no gaps, and it goes on under and over the stage as Fox's does. Its middle is
 * over the X by how far he falls on the way. */
static inline void Spot_Ring(Vec2 middle, Vec2 snap, float radius, float outward, GXColor color) {
    for (int over = 0; over < 2; ++over) {
        Vec2 center = over ? snap : middle;
        float from = over ? 90 + OVER_STAGE_ARC : 0, to = over ? 0 : 90 - UNDER_STAGE_SWEEP;
        int steps = (int)((from - to) / ARC_STEP) + 1;
        GUIDE_START(steps + 1, (GFX_Params) { .shape = GX_LINESTRIP, .size = 10, .no_depth = true });
        for (int i = 0; i <= steps; ++i) {
            float a = (from - (from - to) * i / steps) * M_1DEGREE;
            GFX_AddVtx(center.X + outward * cos(a) * radius, center.Y + sin(a) * radius, 0, color);
        }
    }
}

static inline GXColor Spot_Dim(GXColor c) {
    return (GXColor) { c.r * 9 / 16, c.g * 9 / 16, c.b * 9 / 16, c.a };
}

/* Every mark of ft's at one ledge, outward being 1 off the right one and -1 off
 * the left, each move's in its own shade of `colors`. Plain leaves out the dim
 * marks (but a grapple's), the X and what goes with it, for when there are
 * several players' at once. skip is a bit for each move to leave out.
 * Draw with the match camera current. */
static inline void RecoverySpots_Draw(FighterData *ft, Vec2 ledge, float outward, const RecoveryColors *colors,
                                      bool plain, int skip) {
    if (ft->kind < 0 || ft->kind > FTKIND_ROY)
        return;
    UpBColors guide = { .full = colors->of[SPOT_UP_B] };
    if (!plain)
        guide = (UpBColors) { guide.full, Spot_Dim(guide.full), UpB_Colors.mark, UpB_Colors.gap };
    UpB_DrawOverlay(ft, ledge, outward, &guide);
    UpBTargets t = UpB_GetTargets(ft, ledge, outward, UpB_StandingECBFront(ft));
    bool cross = false, dot = true;
    for (int i = Recovery_First[ft->kind]; i < Recovery_First[ft->kind + 1]; ++i) {
        const RecoverySpot *s = &Recovery_Spots[i];
        bool ring = s->move == SPOT_RING;
        int move = ring ? SPOT_UP_B : s->move;
        if (skip >> move & 1 || (plain && s->dim && move != SPOT_GRAPPLE))
            continue;
        GXColor color = colors->of[move];
        if (s->dim)
            color = Spot_Dim(color);
        Vec2 a = { ledge.X + outward * s->x0 * SPOT_TENTH, ledge.Y + s->y0 * SPOT_TENTH };
        Vec2 b = { ledge.X + outward * s->x1 * SPOT_TENTH, ledge.Y + s->y1 * SPOT_TENTH };
        switch (s->move) {
            case SPOT_RING: {
                float over = s->y0 * SPOT_TENTH;
                Spot_Ring((Vec2) { t.target.X, t.target.Y + over }, (Vec2) { t.snap.X, t.snap.Y + over },
                          s->x0 * SPOT_TENTH, outward, color);
                cross = true;
                break;
            }
            case SPOT_UP_B:
                DrawLine(a, b, color, SPOT_LINE_WIDTH, true);
                if (dot) // The first stretch starts at the fastest grab.
                    DrawDot(a, color, true);
                dot = false;
                cross = true;
                break;
            case SPOT_SIDE_B:
                DrawLine(a, b, color, SPOT_BAR_WIDTH, true);
                break;
            case SPOT_DOUBLE_JUMP:
                Spot_Dashes(a, b, &PeakDots[0], color);
                break;
            case SPOT_AIR_DODGE:
                Spot_Dashes(a, b, &PeakShortHop, color);
                break;
            case SPOT_GRAPPLE:
                DrawLine(a, b, color, SPOT_THIN_WIDTH, true);
                break;
            case SPOT_DOWN_B:
                for (int side = -1; side <= 1; side += 2)
                    DrawLine((Vec2) { a.X, a.Y + side * SPOT_PAIR * .5f }, (Vec2) { b.X, b.Y + side * SPOT_PAIR * .5f },
                             color, SPOT_THIN_WIDTH, true);
                break;
        }
    }
    if (cross && !plain)
        DrawCross(t.target, TARGET_SIZE, guide.mark);
}

#endif
