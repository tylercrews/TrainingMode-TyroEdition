#ifndef TM_JUMP_LINES_H
#define TM_JUMP_LINES_H
/* Hop Peak Lines and Double Jump Height, for any character. Shared by Target
 * Practice and Grabs-ercise, whose Jump Lines submenu saves to Target
 * Practice's rows, the global Hop Peak Lines (You), and Powershield
 * Training's CPU Hop Peak Lines (its CPU's hops alone). Fox's and Falco's
 * lines are their lasers (laser_jumps.h): where a laser shot at the jump's
 * peak flies. Samus's (T11) are her super missile's the same way
 * (SAMUS_MISSILE_RISE). Everyone else's are the top of
 * the character: the highest its hurtboxes reach in a short hop, a full hop or
 * a double jump, measured from the ISO by scripts/jump_tops.py. Where the hop
 * lines go, only where each hop can peak, is hop_reach.h (T12). See
 * docs/JUMP-LINES.md. */
#include "laser_jumps.h"
#include "hop_reach.h"

/* The top of each character's highest hurtbox, at its highest: a short hop's
 * and a full hop's above the floor they're from, and a double jump's above
 * where the fighter was the frame before it. By internal kind, Mario to Roy
 * (Nana's is Popo's). Fox's, Falco's and Samus's are measured too, but their
 * lines are their lasers and Samus's missile. scripts/jump_tops.py prints this,
 * and tests/test_grabercise.py checks it against the ISO. */
static const float JumpTops[FTKIND_ROY + 1][3] = {
    {25.4237f, 43.3278f, 38.9203f}, // Mario
    {25.0705f, 46.1507f, 54.0952f}, // Fox
    {33.9823f, 55.2353f, 42.4083f}, // Captain Falcon
    {42.2896f, 64.4716f, 48.7423f}, // Donkey Kong
    {25.3591f, 38.8591f, 36.5262f}, // Kirby
    {32.2201f, 53.1518f, 49.5578f}, // Bowser
    {29.1737f, 48.5832f, 37.7470f}, // Link
    {37.0045f, 46.8346f, 50.8249f}, // Sheik
    {24.5971f, 47.2981f, 58.2953f}, // Ness
    {29.7162f, 44.5961f, 45.0419f}, // Peach
    {23.5029f, 45.6377f, 43.1270f}, // Popo
    {23.5029f, 45.6377f, 43.1270f}, // Nana
    {26.6645f, 44.0673f, 41.3656f}, // Pikachu
    {36.9225f, 48.5216f, 36.8018f}, // Samus
    {34.4728f, 49.9826f, 73.2571f}, // Yoshi
    {20.5160f, 31.8654f, 35.2330f}, // Jigglypuff
    {28.3362f, 49.0384f, 75.0781f}, // Mewtwo
    {31.3827f, 59.5988f, 47.1998f}, // Luigi
    {31.1105f, 52.1510f, 41.6699f}, // Marth
    {31.7808f, 44.7618f, 34.0110f}, // Zelda
    {26.0926f, 48.2323f, 36.3828f}, // Young Link
    {25.5337f, 43.4378f, 38.9204f}, // Dr. Mario
    {28.6339f, 68.5523f, 56.8650f}, // Falco
    {23.4494f, 43.9308f, 43.2639f}, // Pichu
    {21.0790f, 39.0790f, 37.0115f}, // Mr. Game & Watch
    {38.2677f, 46.8679f, 37.3939f}, // Ganondorf
    {26.9420f, 47.2681f, 34.6894f}, // Roy
};
/* Kirby and Jigglypuff jump five times in the air, each from its own speed
 * (ftCo_800D74A4), so each has its own height; JumpTops' double jump is the
 * first. Each jump's line has its own dots (PeakDots). */
#define JUMP_LINES_MULTI PEAK_JUMPS
static const float MultiJumpTops[2][JUMP_LINES_MULTI] = {
    {36.5262f, 35.9975f, 29.3190f, 25.3803f, 20.8078f}, // Kirby
    {35.2330f, 33.0935f, 29.6485f, 26.6178f, 23.7931f}, // Jigglypuff
};
/* How far each jump in the air drifts out by its peak (T12), the stick held
 * out from its first frame: a double jump's (by internal kind, Kirby's and
 * Jigglypuff's their first in the air), and Kirby's and Jigglypuff's five. Ness,
 * Peach, Yoshi and Mewtwo rise with their animation, longer, so they go
 * farther (Ness his animation's forward motion too). Double Jump Height's line
 * and the Hop Peak Lines' highest double jumps go this far to each side.
 * scripts/jump_reach.py prints these from the ISO, and tests/test_grabercise.py
 * checks them. */
static const float JumpReach[FTKIND_ROY + 1] = {
    20.6720f, // Mario
    15.8600f, // Fox
    23.2200f, // Captain Falcon
    24.0000f, // Donkey Kong
    14.7960f, // Kirby
    17.2500f, // Bowser
    19.0000f, // Link
    20.4000f, // Sheik
    45.9886f, // Ness
    55.9100f, // Peach
    19.1000f, // Popo
    19.1000f, // Nana
    19.5500f, // Pikachu
    24.9200f, // Samus
    63.6000f, // Yoshi
    24.9520f, // Jigglypuff
    50.8500f, // Mewtwo
    23.3900f, // Luigi
    22.5500f, // Marth
    22.7980f, // Zelda
    20.0000f, // Young Link
    21.6000f, // Dr. Mario
    18.5100f, // Falco
    19.5500f, // Pichu
    23.9500f, // Mr. Game & Watch
    15.1400f, // Ganondorf
    18.9500f, // Roy
};
static const float MultiJumpReach[2][JUMP_LINES_MULTI] = {
    {14.7960f, 14.7960f, 12.9240f, 11.6760f, 9.8040f}, // Kirby
    {24.9520f, 23.8720f, 21.7120f, 20.6320f, 18.4720f}, // Jigglypuff
};

static inline bool JumpLines_Lasers(const FighterData *ft) {
    return ft->kind == FTKIND_FOX || ft->kind == FTKIND_FALCO;
}
/* Samus's super missile (T11): her cannon's height over TopN on the frame the
 * aerial one spawns, which it flies at the whole way (scripts/samus_missile.py:
 * part 56 on SpecialAirSSmash's frame 15). Its physics is a fall's, so it comes
 * out wherever the jump has her, highest from the apex. Powershield Training
 * aims her missiles with it too. */
#define SAMUS_MISSILE_RISE 9.9186f
static inline bool JumpLines_Missiles(const FighterData *ft) { return ft->kind == FTKIND_SAMUS; }
static inline bool JumpLines_Cast(const FighterData *ft) { return ft->kind >= 0 && ft->kind <= FTKIND_ROY; }
static inline bool JumpLines_Multi(const FighterData *ft) {
    return ft->kind == FTKIND_KIRBY || ft->kind == FTKIND_JIGGLYPUFF;
}
/* How far jump `jump` in the air drifts out by its peak (JumpLines_NextJump's
 * count): Kirby's and Jigglypuff's own, everyone else's double jump, or 0 for a
 * kind outside the cast. */
static inline float JumpLines_JumpReach(int kind, int jump) {
    if (kind == FTKIND_KIRBY || kind == FTKIND_JIGGLYPUFF)
        return MultiJumpReach[kind == FTKIND_JIGGLYPUFF][jump < JUMP_LINES_MULTI ? jump : JUMP_LINES_MULTI - 1];
    return kind >= 0 && kind <= FTKIND_ROY ? JumpReach[kind] : 0;
}

/* Apex rise for a jump that applies gravity before moving from its first
 * frame: a double jump (ftCo_JumpAerial_Phys). */
static inline float Rise(float velocity, float gravity) {
    float height = 0;
    if (gravity <= 0) return 0;
    for (int i = 0; i < 256; ++i) {
        velocity -= gravity;
        if (velocity <= 0) break;
        height += velocity;
    }
    return height;
}
// A double jump sets its own speed, so it rises this much from anywhere.
static inline float DoubleJumpRise(FighterData *ft) {
    return Rise(ft->attr.jump_v_initial_velocity * ft->attr.air_jump_v_multiplier, ft->attr.gravity);
}
/* A hop's apex above the floor, with no B on its first frame: that frame
 * rises the whole speed (ftCo_Jump_Phys skips its gravity, see Jump), then it
 * rises as a double jump does. */
static inline float HopApex(FighterData *ft, float velocity) { return velocity + Rise(velocity, ft->attr.gravity); }
/* A full hop's. A double jump sets its own speed, so it goes highest from
 * there. */
static inline float FullHopApex(FighterData *ft) { return HopApex(ft, ft->attr.jump_v_initial_velocity); }

/* One fighter's lines: the heights, for the kind they were measured for, and
 * Double Jump Height's line from frame to frame. */
typedef struct JumpLines {
    int kind;           // -1 until measured.
    float hops[2];      // A short hop's and a full hop's line, above the floor,
    float reach[2];     // and how far each drifts out by its peak (HopReach).
    float dj_rise;      // Fox, Falco and Samus: a double jump's rise.
    /* The highest each jump in the air can go, its line above the floor: a
     * double jump from a full hop's apex, then Kirby's and Jigglypuff's next
     * four, each from the last one's apex. `highests` of them: 1, Kirby's
     * and Jigglypuff's JUMP_LINES_MULTI, or none for a kind outside the cast. */
    float highest[JUMP_LINES_MULTI];
    /* How far past the highest floor's ends each one's line goes (T12): the full
     * hop's drift and each jump's to its peak (JumpReach, MultiJumpReach), so
     * Kirby's and Jigglypuff's go wider with each jump, a V. */
    float highest_reach[JUMP_LINES_MULTI];
    int highests;
    bool ready;         // A jump in the air could come last frame,
    int used;           // with this many jumps used,
    float line, line_x; // and its line was here, the fighter at line_x,
    float line_reach;   // as far each way as the jump drifts (JumpLines_JumpReach),
    int line_jump;      // in this jump's dots (JumpLines_NextJump).
    bool frozen;        // One came: its line holds at `held` until the fighter lands,
    float held, held_x; // around where it came from,
    float held_reach;   // as wide as that jump's,
    int held_jump;      // in its dots.
} JumpLines;

static inline void JumpLines_Reset(JumpLines *lines) {
    lines->kind = -1;
    lines->ready = lines->frozen = false;
    lines->used = 0;
}
/* Measure the fighter's lines, again only when its kind changes (Zelda and
 * Sheik swap in the match). Fox's and Falco's are walked from the live
 * attributes: the highest laser each hop can shoot (PeakPress), and the
 * double jump's rise. Samus's are a super missile from each hop's apex
 * (HopApex), from the live attributes too. The highest double jump is one from
 * a full hop's apex (FullHopApex): its laser line for Fox and Falco, its
 * missile line for Samus, and everyone else's top at its highest (JumpTops'
 * double jump, which is Kirby's and Jigglypuff's first jump in the air). Kirby and Jigglypuff
 * then jump again from each one's apex, which is its speed's Rise above where
 * it started (the game's own speeds, multi_jump_desc, which their OnLoad
 * points at their special attributes), to the top of the character in the
 * next one (MultiJumpTops). Each hop's reach, how far it drifts out by its
 * peak, is HopReach's from the live attributes, for everyone, and each highest
 * line's, the full hop's and then each jump's in the air to its peak
 * (JumpLines_JumpReach). */
static inline void JumpLines_Measure(JumpLines *lines, FighterData *ft) {
    if (lines->kind == ft->kind) return;
    lines->kind = ft->kind;
    lines->hops[0] = lines->hops[1] = lines->dj_rise = 0;
    lines->reach[0] = HopReach(ft, ft->attr.hop_v_initial_velocity);
    lines->reach[1] = HopReach(ft, ft->attr.jump_v_initial_velocity);
    float out = lines->reach[1];
    for (int jump = 0; jump < JUMP_LINES_MULTI; ++jump) {
        out += JumpLines_JumpReach(ft->kind, jump);
        lines->highest_reach[jump] = out;
    }
    lines->highests = 0;
    if (JumpLines_Lasers(ft)) {
        const Blaster *blaster = BlasterOf(ft);
        PeakPress(ft, blaster, ft->attr.hop_v_initial_velocity, &lines->hops[0]);
        PeakPress(ft, blaster, ft->attr.jump_v_initial_velocity, &lines->hops[1]);
        lines->dj_rise = DoubleJumpRise(ft);
        lines->highest[0] = FullHopApex(ft) + lines->dj_rise + blaster->air;
        lines->highests = 1;
    } else if (JumpLines_Missiles(ft)) {
        lines->hops[0] = HopApex(ft, ft->attr.hop_v_initial_velocity) + SAMUS_MISSILE_RISE;
        lines->hops[1] = FullHopApex(ft) + SAMUS_MISSILE_RISE;
        lines->dj_rise = DoubleJumpRise(ft);
        lines->highest[0] = FullHopApex(ft) + lines->dj_rise + SAMUS_MISSILE_RISE;
        lines->highests = 1;
    } else if (JumpLines_Multi(ft)) {
        const float *tops = MultiJumpTops[ft->kind == FTKIND_JIGGLYPUFF];
        float apex = FullHopApex(ft);
        lines->hops[0] = JumpTops[ft->kind][0];
        lines->hops[1] = JumpTops[ft->kind][1];
        for (int jump = 0; jump < JUMP_LINES_MULTI; ++jump) {
            lines->highest[jump] = apex + tops[jump];
            apex += Rise(ft->multi_jump_desc->jump_vel_y[jump], ft->attr.gravity);
        }
        lines->highests = JUMP_LINES_MULTI;
    } else if (JumpLines_Cast(ft)) {
        lines->hops[0] = JumpTops[ft->kind][0];
        lines->hops[1] = JumpTops[ft->kind][1];
        lines->highest[0] = FullHopApex(ft) + JumpTops[ft->kind][2];
        lines->highests = 1;
    }
}
/* Which jump in the air comes next, as PeakDots and MultiJumpTops count them:
 * Kirby's and Jigglypuff's the one they're on (their first in the air comes
 * with one jump used, or none off a ledge), and everyone else's the first. */
static inline int JumpLines_NextJump(const FighterData *ft) {
    if (!JumpLines_Multi(ft)) return 0;
    int jump = ft->jump.jumps_used > 1 ? ft->jump.jumps_used - 1 : 0;
    return jump < JUMP_LINES_MULTI ? jump : JUMP_LINES_MULTI - 1;
}
/* The next jump in the air's line above TopN now: a laser at a double jump's
 * peak for Fox and Falco, a super missile for Samus, the top of the character
 * for everyone else, Kirby's and Jigglypuff's for the jump they're on. */
static inline float JumpLines_DoubleJump(const JumpLines *lines, const FighterData *ft) {
    if (JumpLines_Lasers(ft)) return lines->dj_rise + BlasterOf((FighterData *)ft)->air;
    if (JumpLines_Missiles(ft)) return lines->dj_rise + SAMUS_MISSILE_RISE;
    if (JumpLines_Multi(ft)) return MultiJumpTops[ft->kind == FTKIND_JIGGLYPUFF][JumpLines_NextJump(ft)];
    return JumpLines_Cast(ft) ? JumpTops[ft->kind][2] : 0;
}
static inline float JumpLines_DoubleJumpLine(const JumpLines *lines, const FighterData *ft) {
    return ft->phys.pos.Y + JumpLines_DoubleJump(lines, ft);
}

/* Side-Bs that leave the fighter helpless in the air (they enter FallSpecial,
 * ftCo_80096900): Fox's and Falco's, Captain Falcon's and Ganondorf's, the
 * Ice Climbers', Yoshi's and Zelda's. */
static inline bool SideBHelpless(int kind) {
    return kind == FTKIND_FOX || kind == FTKIND_FALCO || kind == FTKIND_FALCON || kind == FTKIND_GANONDORF ||
           kind == FTKIND_POPO || kind == FTKIND_NANA || kind == FTKIND_YOSHI || kind == FTKIND_ZELDA;
}
/* In the air with a jump left, and able to use it later: not helpless, air
 * dodging (it ends helpless), on the ledge, dead or on the revival platform,
 * or in an up-B or a side-B that ends helpless. A move's states all carry its
 * attack kind (Fighter_ChangeMotionState sets atk_kind from each state's move
 * ID), so every character's up-B is ATKKIND_SPECIALHI. Every up-B ends
 * helpless or on the ground but Yoshi's Egg Throw and Jigglypuff's Sing. */
static inline bool JumpLines_Ready(const FighterData *ft) {
    int state = ft->state_id;
    if (!ft->phys.air_state || ft->jump.jumps_used >= ft->attr.max_jumps) return false;
    if (state <= ASID_REBIRTHWAIT || (state >= ASID_FALLSPECIAL && state <= ASID_FALLSPECIALB) ||
        state == ASID_ESCAPEAIR || (state >= ASID_CLIFFCATCH && state <= ASID_CLIFFESCAPEQUICK))
        return false;
    if (ft->atk_kind == ATKKIND_SPECIALHI) return ft->kind == FTKIND_YOSHI || ft->kind == FTKIND_JIGGLYPUFF;
    return ft->atk_kind != ATKKIND_SPECIALS || !SideBHelpless(ft->kind);
}
/* Kirby's and Jigglypuff's jumps in the air are their own states,
 * JumpAerialF1 to F5 from here; Kirby's JumpAerialF1Met to F5Met follow. */
#define MULTI_JUMP_FIRST 341
/* A jump in the air's state: JumpAerialF or B, or Kirby's and Jigglypuff's
 * own. */
static inline bool JumpLines_AirJump(const FighterData *ft) {
    int state = ft->state_id;
    int states = ft->kind == FTKIND_KIRBY ? 2 * JUMP_LINES_MULTI : ft->kind == FTKIND_JIGGLYPUFF ? JUMP_LINES_MULTI : 0;
    return state == ASID_JUMPAERIALF || state == ASID_JUMPAERIALB ||
           (state >= MULTI_JUMP_FIRST && state < MULTI_JUMP_FIRST + states);
}
/* Each frame, after the fighters move: a jump in the air comes on the frame
 * its state starts and it's counted, the frame after it was last ready, and
 * its line holds at last frame's height, the one the jump peaks at, around
 * where the fighter was then (T12: it only goes as far as the jump drifts), until the
 * fighter lands, grabs the ledge or dies. Kirby and Jigglypuff can still jump
 * after it, so their next jump's line stays live beside it, and the next one
 * they use holds in its place. The jump coming back (it does on the ledge)
 * lets the held line go. */
static inline void JumpLines_Track(JumpLines *lines, FighterData *ft) {
    int state = ft->state_id, used = ft->jump.jumps_used;
    bool ready = JumpLines_Ready(ft);
    if (lines->ready && used > lines->used && JumpLines_AirJump(ft)) {
        lines->frozen = true;
        lines->held = lines->line;
        lines->held_x = lines->line_x;
        lines->held_reach = lines->line_reach;
        lines->held_jump = lines->line_jump;
    } else if (!ft->phys.air_state || used < lines->used || state <= ASID_REBIRTHWAIT ||
               (state >= ASID_CLIFFCATCH && state <= ASID_CLIFFESCAPEQUICK)) {
        lines->frozen = false;
    }
    if (ready) {
        lines->line = JumpLines_DoubleJumpLine(lines, ft);
        lines->line_x = ft->phys.pos.X;
        lines->line_jump = JumpLines_NextJump(ft);
        lines->line_reach = JumpLines_JumpReach(ft->kind, lines->line_jump);
    }
    lines->ready = ready;
    lines->used = used;
}

/* The line colors' names (their RGB is LineColors, in laser_lines.h), after
 * Off: Target Practice's Lowest Laser Lines lists them all, and the hop color
 * rows, Target Practice's and Grabs-ercise's, from White (LineColorText + 1). */
static const char *LineColorText[TM_TARGETS_LOW_LINE_COUNT] = {
    "Off", "White", "Red", "Green", "Blue", "Yellow", "Cyan", "Magenta", "Orange", "Pink", "Purple", "Teal", "Lime",
    "Gray", "Sky Blue", "Lavender"
};
// A hop's color: its row's, Sky Blue (78C8FF) and Gray (A0A0A0) unless picked otherwise.
static inline int JumpLines_HopColor(int value, int hop) {
    if (value < 0 || value >= TM_TARGETS_COLOR_COUNT)
        value = hop ? TM_TARGETS_FH_COLOR_DEFAULT : TM_TARGETS_SH_COLOR_DEFAULT;
    return value;
}
/* How far out from the middle the double jump's dots go at most, whatever
 * the blast zones: past every legal stage's. */
#define JUMP_LINES_DOTS_REACH 1200.f
/* A double jump's dotted line (T12): from left, total long, at y, in
 * PeakDots[jump]. */
typedef struct JumpSpan { float left, total, y; int jump; } JumpSpan;
/* `count` dotted lines (at most JUMP_LINES_MULTI), each in its jump's dots
 * fitted to its ends (PeakFit, PeakFitted), so a dot or group marks each end,
 * in line color `color` (the Global Overlays page's Double Jump Lines,
 * TM_LINE_DOUBLE_JUMP: red unless picked otherwise) in `shade`. One GX_LINES
 * batch, 2 pixels wide, drawn as DrawOverFloors draws (no depth test, on
 * LINES_GX_LINK's LINES_GX_PASS). */
static inline void JumpLines_DrawSpans(const JumpSpan *spans, int count, int color, int shade) {
    if (color < 0 || color >= TM_TARGETS_COLOR_COUNT) color = TM_LINE_DOUBLE_JUMP_DEFAULT;
    GXColor c = ShadedColor(color, shade);
    int gaps[JUMP_LINES_MULTI], vertices = 0;
    float space[JUMP_LINES_MULTI];
    for (int i = 0; i < count; ++i) {
        const JumpSpan *l = &spans[i];
        gaps[i] = PeakFit(l->total, &PeakDots[l->jump], &space[i]);
        vertices += PeakFitted(l->left, l->left + l->total, 0, &PeakDots[l->jump], gaps[i], space[i], 0, 0);
    }
    if (!vertices) return;
    event_vars->GFX_Start(vertices, (GFX_Params){.shape = GX_LINES, .size = PEAK_LINE_WIDTH, .no_depth = true});
    for (int i = 0; i < count; ++i) {
        const JumpSpan *l = &spans[i];
        PeakFitted(l->left, l->left + l->total, l->y, &PeakDots[l->jump], gaps[i], space[i],
                   (unsigned)c.r << 24 | c.g << 16 | c.b << 8 | c.a, PeakVertex);
    }
}
/* Hop Peak Lines: each hop's dashed line over each floor, only where the hop
 * can peak (hop_reach.h: following the floor, a drift past its ends), in its
 * row's color, darker over solid ground and lighter over the top platform; the
 * short hop's dashes short and close together, the full hop's long and far
 * apart (peak_dashes.h), each line starting and ending on a dash. That's on the
 * legal stages; any other's collision is too big for hop_reach.h's work (Big
 * Blue has 650 solid lines) and much of it moves, so there the lines are as
 * they were: from blast zone to blast zone over PeakFloors' floors (only the
 * main one, off the legal stages; DrawOverFloors). Then, above them all, the
 * highest a double jump goes: from a full hop's apex off the highest floor
 * PeakFloors finds (the top platform, Stadium's side ones, or the main floor),
 * dotted like Double Jump Height's line, in line color `dj_color` lightened as
 * over the top platform. On the legal stages it goes only as far as the full
 * hop and then the double jump drift out past that floor's ends (T12:
 * highest_reach, worked out once with the heights; past both of Stadium's side
 * platforms, which are as high), and across from blast zone to blast zone on
 * the others. Kirby and Jigglypuff get one for each of their five jumps in the
 * air, each from the last one's apex, in that jump's dots: the first dense,
 * the rest in groups of 2 to 5, each one wider by its jump's drift, a V. */
static inline void JumpLines_DrawHops(const JumpLines *lines, int short_color, int full_color, int dj_color) {
    int colors[2] = {JumpLines_HopColor(short_color, 0), JumpLines_HopColor(full_color, 1)};
    const PeakPattern *patterns[2] = {&PeakShortHop, &PeakFullHop};
    PeakFloor floors[PEAK_FLOORS];
    int count = PeakFloors(floors);
    bool legal = LegalStage();
    if (legal) HopLines_DrawHops(lines->hops, lines->reach, 2, colors, patterns);
    else DrawOverFloors(floors, count, 2, lines->hops, colors, patterns);
    if (!count || !lines->highests) return;
    float top = floors[0].y, x0, x1;
    for (int f = 1; f < count; ++f)
        if (floors[f].y > top) top = floors[f].y;
    float left = Stage_GetBlastzoneLeft(), right = Stage_GetBlastzoneRight();
    if (left < -JUMP_LINES_DOTS_REACH) left = -JUMP_LINES_DOTS_REACH;
    if (right > JUMP_LINES_DOTS_REACH) right = JUMP_LINES_DOTS_REACH;
    x0 = right;
    x1 = left;
    for (int f = 0; f < count; ++f)
        if (floors[f].y > top - HOP_MERGE) {
            if (floors[f].x0 < x0) x0 = floors[f].x0;
            if (floors[f].x1 > x1) x1 = floors[f].x1;
        }
    JumpSpan spans[JUMP_LINES_MULTI];
    for (int jump = 0; jump < lines->highests; ++jump) {
        float l = left, r = right;
        if (legal) {
            l = x0 - lines->highest_reach[jump];
            r = x1 + lines->highest_reach[jump];
            if (l < left) l = left;
            if (r > right) r = right;
        }
        spans[jump] = (JumpSpan){l, r - l, top + lines->highest[jump], jump};
    }
    JumpLines_DrawSpans(spans, lines->highests, dj_color, SHADE_LIGHT);
}
/* A jump in the air's line (T12): from x, as far each way as the jump drifts
 * to its peak (`reach`, JumpLines_JumpReach), at y, in jump `jump`'s dots. */
static inline JumpSpan JumpLines_Span(float x, float reach, float y, int jump) {
    return (JumpSpan){x - reach, reach * 2, y, jump};
}
/* Double Jump Height's lines, 0 to 2 of them, in the order they draw, each one's
 * shade in shades: the last jump used holds its line darkened (SHADE_DARK)
 * around where it came from, as wide as that jump drifts, and the next one's
 * is live around the fighter (SHADE_BASE) while it can come, after so it's on
 * top where they meet. The Double Jump Height Gecko code's test holds the code
 * to these. */
static inline int JumpLines_DoubleJumpSpans(const JumpLines *lines, const FighterData *ft, JumpSpan *spans,
                                            int *shades) {
    int count = 0;
    if (lines->frozen) {
        spans[count] = JumpLines_Span(lines->held_x, lines->held_reach, lines->held, lines->held_jump);
        shades[count++] = SHADE_DARK;
    }
    if (JumpLines_Ready(ft)) {
        int jump = JumpLines_NextJump(ft);
        spans[count] = JumpLines_Span(ft->phys.pos.X, JumpLines_JumpReach(ft->kind, jump),
                                      JumpLines_DoubleJumpLine(lines, ft), jump);
        shades[count++] = SHADE_BASE;
    }
    return count;
}
/* Double Jump Height: its lines (JumpLines_DoubleJumpSpans), dotted in line
 * color `color` in their shades (JumpLines_DrawSpans), each only as wide as the
 * jump can drift by its peak (T12). Each is in its jump's dots, so Kirby's and
 * Jigglypuff's get sparser with each jump they use, as their Hop Peak Lines
 * do. */
static inline void JumpLines_DrawDoubleJump(const JumpLines *lines, const FighterData *ft, int color) {
    JumpSpan spans[2];
    int shades[2], count = JumpLines_DoubleJumpSpans(lines, ft, spans, shades);
    for (int i = 0; i < count; ++i) JumpLines_DrawSpans(&spans[i], 1, color, shades[i]);
}

#endif
