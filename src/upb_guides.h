#ifndef TM_UPB_GUIDES_H
#define TM_UPB_GUIDES_H
/* Up-B sweetspot guides: each fighter's up-B, and where it has to start from to
 * grab a ledge. Shared by Up-B Sweetspot (its line guides, which add the live
 * lines, B0XX Angles and the Landing Line) and Recovery Sweetspots, Edgeguard's
 * too (recovery_spots.h, UpB_DrawOverlay at both ledges). Everything here is
 * static inline, so each event's DAT gets its own copy. The guides only depend
 * on the character and the ledge: they're drawn for a standstill, and knockback,
 * DI and where anyone is never move them (T14; before, Fox's and Falco's ring
 * followed their knockback). The guides and every number behind them are in
 * notes/UPB-SWEETSPOT-RESEARCH.md, and the Slippi Up-B Overlay codes
 * (slippi-gecko-codes/up-b-overlay) draw the same shapes. */
#include "events.h"

/* Every shape here starts with this. The Slippi Gecko codes, which have no
 * event_vars, define their own. */
#ifndef GUIDE_START
#define GUIDE_START(count, ...) event_vars->GFX_Start(count, __VA_ARGS__)
#endif

enum guide {
    GUIDE_NONE,  // The ledge target only.
    GUIDE_AIMED, // A ring at the travel distance, and the angle you're holding.
    GUIDE_PATH,  // Where an animated path should start.
};

/* Each fighter's up-B. States are its action states from the decompilation,
 * grounded and aerial. Path numbers are the air version flown with the game's
 * own code at normal size (scripts/recovery_spots.py, which
 * tests/test_recovery_spots.py checks them against): the rise and forward
 * movement at the peak, the fastest grab, and at the end, a slower grab falling
 * back to the ledge. toward is the same with the stick held toward the stage,
 * for the up-Bs that turns, and 0 for the rest. They were the animations' whole
 * motion until T14, which most don't get in the air. */
typedef struct UpBPath {
    float rise, forward;
    float end_rise, end_forward;
} UpBPath;

typedef struct UpBInfo {
    u16 first, last;
    u8 guide;
    u16 charge;           // GUIDE_AIMED: the aerial start-up, which reads the stick as it ends.
    UpBPath path, toward; // GUIDE_PATH
} UpBInfo;

static const UpBInfo UpB_Info[FTKIND_ROY + 1] = {
    [FTKIND_MARIO]     = { 347, 348, GUIDE_PATH, 0, { 30.3f, 16.7f, 24.7f, 19.7f }, { 23.4f, 26.9f, 17.0f, 28.9f } },
    [FTKIND_DRMARIO]   = { 347, 348, GUIDE_PATH, 0, { 35.4f, 16.7f, 29.8f, 19.7f }, { 28.5f, 26.9f, 22.1f, 28.8f } },
    [FTKIND_LUIGI]     = { 355, 356, GUIDE_PATH, 0, { 41.8f, 0, 35.5f, 0 } },
    [FTKIND_MARTH]     = { 367, 368, GUIDE_PATH, 0, { 50.7f, 7.7f, 41.5f, 10.9f }, { 45.0f, 24.8f, 34.4f, 30.5f } },
    [FTKIND_ROY]       = { 367, 368, GUIDE_PATH, 0, { 43.8f, 10.2f, 33.8f, 12.1f }, { 26.0f, 38.6f, 14.3f, 43.6f } },
    [FTKIND_FALCON]    = { 353, 356, GUIDE_PATH, 0, { 37.6f, 11.9f, 14.4f, 19.8f } },
    [FTKIND_GANONDORF] = { 353, 356, GUIDE_PATH, 0, { 41.9f, 13.2f, 16.0f, 22.1f } },
    [FTKIND_PEACH]     = { 361, 364, GUIDE_PATH, 0, { 29.0f, 3.3f, 26.7f, 3.9f }, { 26.2f, 13.9f, 23.9f, 13.9f } },
    [FTKIND_KIRBY]     = { 385, 392, GUIDE_PATH, 0, { 45.5f, 0, -2.7f, 0 } },
    [FTKIND_SAMUS]     = { 353, 354, GUIDE_PATH, 0, { 46.1f, 0, 43.1f, 0 } },
    [FTKIND_GAW]       = { 373, 374, GUIDE_PATH, 0, { 75.6f, 9.1f, 65.8f, 11.9f }, { 66.3f, 37.4f, 56.2f, 36.2f } },
    [FTKIND_FOX]       = { 353, 359, GUIDE_AIMED, 354 },
    [FTKIND_FALCO]     = { 353, 359, GUIDE_AIMED, 354 },
    [FTKIND_SHEIK]     = { 355, 360, GUIDE_AIMED, 358 },
    [FTKIND_ZELDA]     = { 349, 354, GUIDE_AIMED, 352 },
    [FTKIND_MEWTWO]    = { 353, 358, GUIDE_AIMED, 356 },
    [FTKIND_PIKACHU]   = { 353, 358, GUIDE_AIMED, 356 },
    [FTKIND_PICHU]     = { 353, 358, GUIDE_AIMED, 356 },
    [FTKIND_DK]        = { 381, 382, GUIDE_NONE },
    [FTKIND_BOWSER]    = { 359, 360, GUIDE_NONE },
    [FTKIND_LINK]      = { 356, 357, GUIDE_NONE },
    [FTKIND_YOUNGLINK] = { 356, 357, GUIDE_NONE },
    [FTKIND_NESS]      = { 358, 366, GUIDE_NONE },
    [FTKIND_POPO]      = { 347, 356, GUIDE_NONE },
    [FTKIND_NANA]      = { 347, 356, GUIDE_NONE },
    // Yoshi and Jigglypuff have no recovery up-B.
};

static inline const UpBInfo *GetUpBInfo(FighterData *ft) {
    if (ft->kind < 0 || ft->kind > FTKIND_ROY || !UpB_Info[ft->kind].last)
        return 0;
    return &UpB_Info[ft->kind];
}

// An aimed or path guide: everyone but the ledge-target-only fighters, Yoshi and Jigglypuff.
static inline bool UpB_HasGuide(FighterData *ft) {
    const UpBInfo *info = GetUpBInfo(ft);
    return info && info->guide != GUIDE_NONE;
}

static inline bool IsSpacie(FighterData *ft) {
    return ft->kind == FTKIND_FOX || ft->kind == FTKIND_FALCO;
}

#define ATTR_F(ft, offset) (((float *)(ft)->special_attributes)[(offset) / 4])
#define ATTR_I(ft, offset) (((int *)(ft)->special_attributes)[(offset) / 4])

/* The least stick the aimed up-Bs take before they go straight up. Fox and
 * Falco add the two axes (|x| + |y|); the rest use the stick's length. */
static inline float AimedThreshold(FighterData *ft) {
    switch (ft->kind) {
        case FTKIND_FOX: case FTKIND_FALCO: return ATTR_F(ft, 0x64);
        case FTKIND_SHEIK: return ATTR_F(ft, 0x40);
        case FTKIND_ZELDA: return ATTR_F(ft, 0x50);
        case FTKIND_MEWTWO: return ATTR_F(ft, 0x58);
        case FTKIND_PIKACHU: case FTKIND_PICHU: return ATTR_F(ft, 0x8C);
    }
    return 1;
}

/* The teleports and Quick Attack's first zip move at a constant speed for a
 * set number of frames: speed = per_tilt * tilt + base. */
static inline int TravelFrames(FighterData *ft) {
    switch (ft->kind) {
        case FTKIND_SHEIK: return ATTR_I(ft, 0x38);
        case FTKIND_ZELDA: return ATTR_I(ft, 0x48);
        case FTKIND_MEWTWO: return ATTR_I(ft, 0x50);
        case FTKIND_PIKACHU: case FTKIND_PICHU: return ATTR_I(ft, 0x60);
    }
    return 0;
}

static inline float TravelSpeed(FighterData *ft, float tilt) {
    switch (ft->kind) {
        case FTKIND_SHEIK: return ATTR_F(ft, 0x44) * tilt + ATTR_F(ft, 0x48);
        case FTKIND_ZELDA: return ATTR_F(ft, 0x54) * tilt + ATTR_F(ft, 0x58);
        case FTKIND_MEWTWO: return ATTR_F(ft, 0x5C) * tilt + ATTR_F(ft, 0x60);
        case FTKIND_PIKACHU: case FTKIND_PICHU: return ATTR_F(ft, 0x90) * tilt + ATTR_F(ft, 0x94);
    }
    return 0;
}

/* How far the travel goes, from the live attributes, at a stick length of
 * tilt (the threshold up to 1).
 * - Firefox and Firebird ignore tilt: x74 speed for x68 frames, slowing by x78
 *   a frame from frame x70. Fox 81.5, Falco 60.1.
 * - The rest: Sheik 30-40, Zelda 62-84, Mewtwo 40-50, Pikachu 39.5-49.5,
 *   Pichu 26.4-35.2. */
static inline float AimedDistance(FighterData *ft, float tilt) {
    if (!IsSpacie(ft))
        return TravelFrames(ft) * TravelSpeed(ft, tilt);
    float speed = ATTR_F(ft, 0x74), slow = ATTR_F(ft, 0x78), distance = 0;
    int frames = ATTR_F(ft, 0x68), slow_from = ATTR_F(ft, 0x70);
    for (int i = 1; i <= frames; i++) {
        if (i >= slow_from)
            speed -= slow;
        distance += speed;
    }
    return distance;
}

// The ledge target ------------------------------------------------------

/* How far each fighter's ECB reaches toward the ledge standing: Wait1, which
 * the Up-B Sweetspot platform's RebirthWait plays, averaged over its loop with
 * the skeleton posed from the ISO (mpColl_LoadECB_JObj's six joints, centered
 * when narrower than 10, each side at least 2 out). Up-B Sweetspot reads the
 * live ECB on its platform instead; Edgeguard's fighters are never standing
 * still when it's needed, so its overlays use these, as the Gecko codes do.
 * They're scripts/upb_overlay_numbers.py's CHARACTERS, plus Game & Watch,
 * measured the same way (scripts/fighter_ecb_pose.py PlGw PlGwNr.dat Wait1).
 * Anyone else is at the game's 2-unit minimum here. */
#define ECB_FRONT_MIN 2.0f
static const float UpB_StandingFront[FTKIND_ROY + 1] = {
    [FTKIND_FOX] = 2.00f, [FTKIND_FALCO] = 2.30f, [FTKIND_MARTH] = 2.00f, [FTKIND_SHEIK] = 3.07f,
    [FTKIND_FALCON] = 4.07f, [FTKIND_PEACH] = 2.00f, [FTKIND_PIKACHU] = 2.00f, [FTKIND_SAMUS] = 2.03f,
    [FTKIND_LUIGI] = 2.36f, [FTKIND_MARIO] = 2.15f, [FTKIND_DRMARIO] = 2.14f, [FTKIND_GANONDORF] = 5.67f,
    [FTKIND_MEWTWO] = 3.14f, [FTKIND_ZELDA] = 2.00f, [FTKIND_ROY] = 2.21f, [FTKIND_PICHU] = 2.00f,
    [FTKIND_KIRBY] = 2.00f, [FTKIND_GAW] = 2.18f,
};

static inline float UpB_StandingECBFront(FighterData *ft) {
    if (ft->kind < 0 || ft->kind > FTKIND_ROY || !UpB_StandingFront[ft->kind])
        return ECB_FRONT_MIN;
    return UpB_StandingFront[ft->kind];
}

/* The ledge-grab box (mpColl_80044164) reaches cliffgrab_width past the ECB's
 * side toward the ledge (`front`, the side it faces), and is cliffgrab_height
 * tall, centered cliffgrab_y_offset above the feet. So it holds the ledge while
 * your position is from the ledge out to that reach, and from
 * cliffgrab_y_offset ± cliffgrab_height / 2 below it.
 * - The X (target) is the middle of that: the most room for an up-B that ends
 *   there, level or rising, and then falls into the grab.
 * - The game checks the box only while you move down, and then grabs as soon as
 *   you're in it. So coming down, the travel grabs at the top of the box, on its
 *   way to the X: snap is that spot, above the X.
 * outward is 1 off the right ledge and -1 off the left. */
typedef struct UpBTargets {
    Vec2 target, snap;
    float reach;  // The grab box's reach out from the ledge.
} UpBTargets;

static inline UpBTargets UpB_GetTargets(FighterData *ft, Vec2 ledge, float outward, float front) {
    CollData *coll = &ft->coll_data;
    UpBTargets t;
    t.reach = front + coll->cliffgrab_width;
    t.target = (Vec2) { ledge.X + outward * t.reach * 0.5f, ledge.Y - coll->cliffgrab_y_offset };
    t.snap = (Vec2) { t.target.X, t.target.Y + coll->cliffgrab_height * 0.5f };
    return t;
}

// Drawing ---------------------------------------------------------------

#define ARC_STEP 4 // Degrees of ring per line.
// Fox's and Falco's ring goes on under the stage to 30 degrees short of level,
// so it doesn't stick up into the stage, and past straight above the snap, over
// the stage, to 2 short of 45 degrees past it: the gap fill after straight up
// shows, and the ring stops about where the travel down and back to the ledge
// would start to clip the stage's corner (about 46 past straight up for Fox's
// snap). There's no gap at 45: only near straight does the stick snap.
#define UNDER_STAGE_SWEEP 240
#define OVER_STAGE_ARC 43
// Half the length of Fox's and Falco's ticks where holding straight sweetspots.
#define LEVEL_TICK 6
// Degrees either side of each straight mark that a bit of ring runs through
// it, at the mark's distance.
#define STRAIGHT_ARC 2
// Half the width of the X, and of the bar over it where coming down snaps.
#define TARGET_SIZE 2.5f
// Fox's and Falco's gap fill is a band along the ring, from LEVEL_TICK inside
// it to LEVEL_TICK outside, where the ticks reach, and leaves this many degrees
// clear either side of each straight direction, which the stick does aim (the
// tick), the same as the bit of ring through the tick.
#define GAP_FILL_CLEAR STRAIGHT_ARC

static const GXColor White = { 0xff, 0xff, 0xff, 0xff };
static const GXColor Blue = { 0x30, 0xc8, 0xff, 0xff };
static const GXColor DimBlue = { 0x1c, 0x6c, 0x94, 0xff };

/* A guide's colors: the ring at the full travel and the fastest path, the
 * least-tilt edge and the path for holding toward the stage, the X, the bar
 * and the straight marks, and Fox's and Falco's gap fill. Any of the last three
 * isn't drawn when its alpha is 0. The overlays blend premultiplied (GFX_Start's render mode, like the
 * Blast Zone Overlay's glow), so the fill's red is scaled by its alpha. */
typedef struct UpBColors {
    GXColor full, dim, mark, gap;
} UpBColors;
#define GAP_FILL_COLOR { 0x40, 0x00, 0x00, 0x40 } // Faint red: a quarter opaque.
static const UpBColors UpB_Colors = {
    { 0x30, 0xc8, 0xff, 0xff }, { 0x1c, 0x6c, 0x94, 0xff }, { 0xff, 0xff, 0xff, 0xff }, GAP_FILL_COLOR,
};
/* on_top draws over the stage, which is what Fox's and Falco's marks need to be
 * seen from under it. */
static inline void DrawLine(Vec2 a, Vec2 b, GXColor color, int width, bool on_top) {
    GUIDE_START(2, (GFX_Params) { .shape = GX_LINES, .size = width, .no_depth = on_top });
    GFX_AddVtx(a.X, a.Y, 0, color);
    GFX_AddVtx(b.X, b.Y, 0, color);
}

static inline void DrawDot(Vec2 at, GXColor color, bool on_top) {
    GUIDE_START(1, (GFX_Params) { .shape = GX_POINTS, .size = 42, .no_depth = on_top });
    GFX_AddVtx(at.X, at.Y, 0, color);
}

static inline void DrawCross(Vec2 at, float size, GXColor color) {
    GUIDE_START(4, (GFX_Params) { .shape = GX_LINES, .size = 12 });
    GFX_AddVtx(at.X - size, at.Y - size, 0, color);
    GFX_AddVtx(at.X + size, at.Y + size, 0, color);
    GFX_AddVtx(at.X - size, at.Y + size, 0, color);
    GFX_AddVtx(at.X + size, at.Y - size, 0, color);
}

/* The aimed up-Bs all take their angle from the stick the game gives fighters
 * (atan2 of input.lstick). It reads in 80ths of a full tilt, inside a circle of
 * radius 80 (gmmain.c's pad clamp), and Fighter_procInput reads an axis at or
 * under its deadzone as 0 (PlCo.dat: 0.28 across and up). So a tilted axis
 * reads at least 23/80, and the shallowest angle off straight is atan(23 / 76),
 * 16.8 degrees, 76 being the most the other axis can then read inside the
 * circle. Nothing between can be aimed: near straight reads straight. */
#define STICK_UNITS 80

typedef struct Stick {
    float least_x, least_y;       // The least a tilted axis reads, in 80ths.
    float gap_level, gap_upright; // Degrees from straight across and straight
                                  // up to the shallowest angle off them.
} Stick;

// The step past the deadzone, in 80ths.
static inline float LeastAxis(float deadzone) { return (int)(deadzone * STICK_UNITS + 1); }

/* Degrees from straight to the shallowest angle, when the axis across straight
 * reads `least` and the other as much as the circle lets it. */
static inline float Gap(float least) {
    return atan2(least, (int)sqrtf(STICK_UNITS * STICK_UNITS - least * least)) / M_1DEGREE;
}

static inline Stick GetStick(void) {
    ftCommonData *common = *stc_ftcommon;
    float x = LeastAxis(common->x0), y = LeastAxis(common->x4);
    return (Stick) { x, y, Gap(y), Gap(x) };
}

/* Ring angles are degrees around the X: 90 straight above it, 0 straight out
 * past the ledge, -90 straight below. Up-B from there, aimed at the X, holds
 * the stick the other way. This is the least tilt that aims along `angle`:
 * past the up-B's threshold, with both axes reading at least their least. */
static inline float LeastTilt(FighterData *ft, const Stick *stick, float angle) {
    float a = angle * M_1DEGREE, tilt = AimedThreshold(ft);
    float up = stick->least_y / STICK_UNITS / fabs(sin(a));
    float across = stick->least_x / STICK_UNITS / fabs(cos(a));
    if (up > tilt)
        tilt = up;
    if (across > tilt)
        tilt = across;
    return tilt > 1 ? 1 : tilt;
}

/* How far round the ring goes, in ring angles: from `top` down to `bottom`.
 * Fox and Falco can recover from under the stage, so theirs carries on under
 * it, and a little way over it past straight above the snap (OVER_STAGE_ARC);
 * the rest get the offstage half. */
typedef struct RingSpan {
    float top, bottom;
} RingSpan;

static inline RingSpan UpB_Span(FighterData *ft) {
    if (IsSpacie(ft))
        return (RingSpan) { 90 + OVER_STAGE_ARC, 90 - UNDER_STAGE_SWEEP };
    return (RingSpan) { 90, -90 };
}

// Whether straight direction `straight` (180, 90, 0, -90 or -180) is upright.
static inline bool Upright(int straight) { return straight == 90 || straight == -90; }

/* The stretch of the quarter below straight direction `top` (180, 90, 0 or
 * -90) the stick can aim, within the span: a gap off each end. */
static inline bool Quarter(const Stick *stick, int top, const RingSpan *span, float *from, float *to) {
    *from = top - (Upright(top) ? stick->gap_upright : stick->gap_level);
    *to = top - 90 + (Upright(top) ? stick->gap_level : stick->gap_upright);
    if (*from > span->top)
        *from = span->top;
    if (*to < span->bottom)
        *to = span->bottom;
    return *from > *to;
}

/* A stretch of ring around center, from ring angle `from` down to `to`, at
 * radius, or with `least` at the least tilt that aims each way. */
static inline void DrawRingArc(FighterData *ft, const Stick *stick, Vec2 center, float from, float to,
                               float radius, bool least, GXColor color, bool on_top, float outward) {
    int steps = (int)((from - to) / ARC_STEP) + 1;
    if (least)
        steps *= 2; // It curves fastest at the ends.
    GUIDE_START(steps + 1, (GFX_Params) { .shape = GX_LINESTRIP, .size = 10, .no_depth = on_top });
    for (int i = 0; i <= steps; i++) {
        float angle = from - (from - to) * i / steps;
        if (least)
            radius = AimedDistance(ft, LeastTilt(ft, stick, angle));
        float a = angle * M_1DEGREE;
        GFX_AddVtx(center.X + outward * cos(a) * radius, center.Y + sin(a) * radius, 0, color);
    }
}

/* Fox's and Falco's gaps, filled: a faint translucent red over each side of
 * each gap beside a straight direction, from GAP_FILL_CLEAR degrees off the
 * straight direction to the gap's edge, and from LEVEL_TICK inside the ring to
 * LEVEL_TICK outside, where the ticks reach, around the ring's center (the snap above level, the X
 * otherwise), within the span. Up-B from inside one and no stick aims at the
 * center: straight is the tick, and anything off it is at least the gap off.
 * Quads ARC_STEP degrees or less wide.
 * Unlike the lines, the fill is depth tested (GFX_Start without no_depth):
 * anything solid in front of the plane the fighters move in, fighters, items
 * like Yoshi's Story's Shy Guys and the stage's front, hides it, so it doesn't
 * cover who you're edgeguarding, while the background behind still shows it. */
static inline int GapFill(const Stick *stick, Vec2 target, Vec2 snap, const RingSpan *ring, float travel,
                          float outward, GXColor color, bool draw) {
    float inner = travel - LEVEL_TICK, outer = travel + LEVEL_TICK;
    int quads = 0;
    for (int straight = 180; straight >= ring->bottom; straight -= 90) {
        float gap = Upright(straight) ? stick->gap_upright : stick->gap_level, span = gap - GAP_FILL_CLEAR;
        int steps = (int)(span / ARC_STEP) + 1;
        for (int side = 1; side >= -1; side -= 2) {
            float edge = straight + side * gap, middle = straight + side * gap * 0.5f;
            if (edge > ring->top || edge < ring->bottom)
                continue;
            quads += steps;
            if (!draw)
                continue;
            Vec2 center = middle > 0 ? snap : target;
            for (int i = 0; i < steps; i++) {
                float a0 = (straight + side * (GAP_FILL_CLEAR + span * i / steps)) * M_1DEGREE;
                float a1 = (straight + side * (GAP_FILL_CLEAR + span * (i + 1) / steps)) * M_1DEGREE;
                float x0 = outward * cos(a0), y0 = sin(a0), x1 = outward * cos(a1), y1 = sin(a1);
                GFX_AddVtx(center.X + x0 * inner, center.Y + y0 * inner, 0, color);
                GFX_AddVtx(center.X + x0 * outer, center.Y + y0 * outer, 0, color);
                GFX_AddVtx(center.X + x1 * outer, center.Y + y1 * outer, 0, color);
                GFX_AddVtx(center.X + x1 * inner, center.Y + y1 * inner, 0, color);
            }
        }
    }
    return quads;
}

static inline void DrawGapFill(const Stick *stick, Vec2 target, Vec2 snap, const RingSpan *ring, float travel,
                               float outward, GXColor color) {
    int quads = GapFill(stick, target, snap, ring, travel, outward, color, false);
    if (!quads)
        return;
    GUIDE_START(quads * 4, (GFX_Params) { .shape = GX_QUADS });
    GapFill(stick, target, snap, ring, travel, outward, color, true);
}

/* How far both of Quick Attack's zips go (T14): the farthest Pikachu and Pichu can
 * start, each way around the X, and still sweetspot the ledge with the second one.
 * The ring is only as far as the first goes. It's the limit, for full tilt and the
 * best pair of angles, like a narrow zip up toward the ledge and then one straight
 * up for the deepest ones out from it. The second has to be more than 38 degrees off
 * the first (Pichu's 5), and grab on its way down or as soon as they stop rising.
 * Falling farther to the ledge doesn't count. From nearly everywhere between it and
 * the ring some other pair makes it too. Unlike the ring it has no gaps: some pair
 * works every way.
 * These are how far from the X, in tenths, every ARC_STEP degrees from straight
 * above it out past the ledge to straight below. scripts/recovery_spots.py flies
 * every pair with the game's own code. */
#define TWO_ZIPS_POINTS (180 / ARC_STEP + 1)
// The lines are scripts/recovery_spots.py --write's.
static const u16 UpB_TwoZips[2][TWO_ZIPS_POINTS] = {
    { // Pikachu
        1024, 1027, 1020, 993, 1004, 1037, 1054, 1039, 1019, 1044, 1078, 1086, 1093, 1094, 1101, 1057,
        1069, 1107, 1107, 1085, 1085, 1111, 1117, 1117, 1106, 1075, 1096, 1118, 1099, 1069, 1072, 1108,
        1105, 1095, 1088, 1086, 1041, 1019, 1040, 1054, 1036, 976, 1002, 1024, 1027, 1024,
    },
    { // Pichu
        951, 948, 981, 994, 990, 984, 1022, 1037, 1046, 1056, 1068, 1081, 1096, 1104, 1118, 1131,
        1141, 1151, 1161, 1132, 1159, 1160, 1134, 1139, 1171, 1174, 1153, 1178, 1178, 1171, 1163, 1155,
        1144, 1137, 1125, 1116, 1104, 1094, 1083, 1061, 1032, 1039, 1034, 1022, 989, 982,
    },
};
// End of the lines.

static inline bool UpB_HasTwoZips(FighterData *ft) {
    return ft->kind == FTKIND_PIKACHU || ft->kind == FTKIND_PICHU;
}

static inline void DrawTwoZips(FighterData *ft, Vec2 target, float outward, GXColor color) {
    const u16 *far = UpB_TwoZips[ft->kind == FTKIND_PICHU];
    GUIDE_START(TWO_ZIPS_POINTS, (GFX_Params) { .shape = GX_LINESTRIP, .size = 10 });
    for (int i = 0; i < TWO_ZIPS_POINTS; i++) {
        float a = (90 - i * ARC_STEP) * M_1DEGREE, radius = far[i] * 0.1f;
        GFX_AddVtx(target.X + outward * cos(a) * radius, target.Y + sin(a) * radius, 0, color);
    }
}

/* The ring at the travel around the X, over the span (UpB_Span) from straight
 * above it, or a little past, out past the ledge and down, less the angles the
 * stick can't aim: a gap either side of each straight direction, which Fox's
 * and Falco's fill with faint red (DrawGapFill). A mark on each straight direction is where
 * holding straight sweetspots, with a bit of ring through it at its distance.
 * The teleports and Quick Attack go farther with more tilt, so a dim edge
 * inside follows the least tilt that aims each way, and their marks run
 * between the two, with a bit of each at its ends.
 * Above the X the up-B comes down, and grabs at the snap on its way to the X,
 * so the ring above level, and the mark straight above, go around the snap.
 * Quick Attack's second line, for both zips, is outside it (DrawTwoZips). */
static inline void UpB_DrawRing(FighterData *ft, Vec2 target, Vec2 snap, float outward, const UpBColors *colors) {
    Stick stick = GetStick();
    RingSpan span = UpB_Span(ft), *ring = &span;
    bool spacie = IsSpacie(ft), on_top = spacie;
    float from, to;
    float travel = AimedDistance(ft, 1), least = spacie ? travel : AimedDistance(ft, AimedThreshold(ft));
    if (spacie && colors->gap.a)
        DrawGapFill(&stick, target, snap, ring, travel, outward, colors->gap);
    if (UpB_HasTwoZips(ft))
        DrawTwoZips(ft, target, outward, colors->full);
    for (int full = spacie || !colors->dim.a; full < 2; full++) {
        GXColor color = full ? colors->full : colors->dim;
        for (int top = 180; top > ring->bottom; top -= 90)
            if (Quarter(&stick, top, ring, &from, &to))
                DrawRingArc(ft, &stick, top > 0 ? snap : target, from, to, travel, !full, color, on_top, outward);
        for (int straight = 90; straight >= ring->bottom; straight -= 90)
            DrawRingArc(ft, &stick, straight == 90 ? snap : target, straight + STRAIGHT_ARC,
                        straight - STRAIGHT_ARC, full ? travel : least, false, color, on_top, outward);
    }
    if (!colors->mark.a)
        return;
    float inner = spacie ? travel - LEVEL_TICK : least;
    float outer = spacie ? travel + LEVEL_TICK : travel;
    int marks = 0;
    for (int straight = 90; straight >= ring->bottom; straight -= 90)
        marks++;
    GUIDE_START(marks * 2, (GFX_Params) { .shape = GX_LINES, .size = 12, .no_depth = on_top });
    for (int straight = 90; straight >= ring->bottom; straight -= 90) {
        float a = straight * M_1DEGREE, x = outward * cos(a), y = sin(a);
        Vec2 center = straight == 90 ? snap : target;
        GFX_AddVtx(center.X + x * inner, center.Y + y * inner, 0, colors->mark);
        GFX_AddVtx(center.X + x * outer, center.Y + y * outer, 0, colors->mark);
    }
}

// The bar over the X, where coming down snaps to the ledge.
static inline void DrawSnapBar(Vec2 snap, GXColor color) {
    DrawLine((Vec2) { snap.X - TARGET_SIZE, snap.Y }, (Vec2) { snap.X + TARGET_SIZE, snap.Y }, color, 12, false);
}

// Where to start a path from.
static inline void DrawPathStart(const UpBPath *path, Vec2 target, float scale, GXColor color, float outward) {
    float out = outward * scale;
    Vec2 fast = { target.X + out * path->forward, target.Y - scale * path->rise };
    Vec2 slow = { target.X + out * path->end_forward, target.Y - scale * path->end_rise };
    DrawLine(fast, slow, color, 12, false);
    DrawDot(fast, color, false);
}

/* A path's starts: the dim one for holding toward the stage, if the move
 * turns that way, then the blue one with the stick held up. */
static inline void DrawPathStarts(FighterData *ft, const UpBInfo *info, Vec2 target, float outward,
                                  const UpBColors *colors) {
    float scale = ft->scale.Y;
    if (info->toward.rise && colors->dim.a)
        DrawPathStart(&info->toward, target, scale, colors->dim, outward);
    DrawPathStart(&info->path, target, scale, colors->full, outward);
}

/* The whole guide at one ledge, as the Slippi Up-B Overlay codes draw it: the
 * ring and the bar over the X for an aimed up-B, or the path starts, then the
 * X, all from the fighter's standing ECB. Fighters without a guide get nothing.
 * With no mark color (its alpha 0), the X, the bar and the straight marks stay
 * out, for a set of guides that would be too busy with them.
 * Draw with the match camera current. */
static inline void UpB_DrawOverlay(FighterData *ft, Vec2 ledge, float outward, const UpBColors *colors) {
    const UpBInfo *info = GetUpBInfo(ft);
    if (!info || info->guide == GUIDE_NONE)
        return;
    UpBTargets t = UpB_GetTargets(ft, ledge, outward, UpB_StandingECBFront(ft));
    if (info->guide == GUIDE_AIMED) {
        UpB_DrawRing(ft, t.target, t.snap, outward, colors);
        if (colors->mark.a)
            DrawSnapBar(t.snap, colors->mark);
    } else {
        DrawPathStarts(ft, info, t.target, outward, colors);
    }
    if (colors->mark.a)
        DrawCross(t.target, TARGET_SIZE, colors->mark);
}

#endif
