#ifndef TM_WALLRIDE_H
#define TM_WALLRIDE_H
/* Wallriding: Fox's and Falco's up-B into the side of the stage, for Up-B
 * Sweetspot. A wall only ever pushes you sideways (mpColl_80044E10 and its
 * mirror) and the travel never looks at it (ftFx_SpecialAirHi_Coll), so you
 * rise exactly as far as the same angle does in open air, travel * sin(angle),
 * and only the sideways part is lost. So beside a wall, how high you start
 * decides the angle, and how far out doesn't matter. An underside does stop
 * you: a ceiling pushes down.
 * scripts/wallride.py flies all of this with the game's own code, and
 * tests/test_wallride.py checks this file against it. See "Wallriding" in
 * notes/UPB-SWEETSPOT-RESEARCH.md. */
#include "upb_guides.h"

/* How far above the X a ride should end, and how far either way always grabs.
 * The travel ends moving up, so he goes on up a little and grabs on the way
 * back down. Any higher lands on the stage. Lower grabs from a straight side,
 * as far as WALL_AIM_LOWEST, but Yoshi's Story's goes in under the ledge, and
 * from there the ledge is still behind him. */
#define WALL_AIM_ABOVE 6.0f
#define WALL_AIM_ROOM 2.0f
#define WALL_AIM_LOWEST 12.0f

#define WALL_LINES 16
#define WALL_NEAR 0.1f // Two lines' ends this close are joined.
// The side has to go down at least this far: Battlefield's is a 6 tall lip.
#define WALL_LEAST 10.0f

// CollLine's live flags (byte 7), as scripts and dj_sweetspot.h read them.
#define WALL_KIND_CEIL 0x02
#define WALL_KIND_WALL 0x0C
#define WALL_KIND_EMPTY 0x80

/* The stage's side under a ledge: the wall lines running down from it with
 * nothing else between, from the live collision. */
typedef struct WallRun {
    s16 line[WALL_LINES];
    int count;
    Vec2 ledge;
    float outward; // 1 off the right ledge, -1 off the left.
} WallRun;

// Line i's ends, and which of ceiling and wall it is now, or 0.
static inline int Wall_Line(int i, Vec2 *a, Vec2 *b) {
    CollDataStage *stage = *stc_colldata;
    CollLine *line = &(*stc_collline)[i];
    CollVert *verts = *stc_collvert;
    const u8 *flags = (const u8 *)line;
    int kind = flags[7] & (WALL_KIND_CEIL | WALL_KIND_WALL);
    if (!kind || !(flags[5] & 1) || (flags[7] & WALL_KIND_EMPTY) || !line->desc)
        return 0;
    int prev = line->desc->vert_prev, next = line->desc->vert_next;
    if (prev < 0 || next < 0 || prev >= stage->vert_num || next >= stage->vert_num)
        return 0;
    *a = verts[prev].pos_curr;
    *b = verts[next].pos_curr;
    return kind;
}

static inline int Wall_LineCount(void) {
    return *stc_colldata && *stc_collline && *stc_collvert ? (*stc_colldata)->line_num : 0;
}

static inline bool Wall_Has(const WallRun *run, int line) {
    for (int i = 0; i < run->count; i++)
        if (run->line[i] == line)
            return true;
    return false;
}

static inline WallRun Wall_Find(Vec2 ledge, float outward) {
    WallRun run = { .count = 0, .ledge = ledge, .outward = outward };
    Vec2 at = ledge;
    int lines = Wall_LineCount();
    for (int i = 0; i < lines && run.count < WALL_LINES; i++) {
        Vec2 a, b;
        if (!(Wall_Line(i, &a, &b) & WALL_KIND_WALL) || Wall_Has(&run, i))
            continue;
        if (a.Y < b.Y) {
            Vec2 swap = a;
            a = b;
            b = swap;
        }
        if (a.Y == b.Y || fabs(a.X - at.X) > WALL_NEAR || fabs(a.Y - at.Y) > WALL_NEAR)
            continue;
        run.line[run.count++] = i;
        at = b;
        i = -1; // The next one down can be any line.
    }
    if (ledge.Y - at.Y < WALL_LEAST)
        run.count = 0;
    return run;
}

/* How far along a unit `way` from `from` the line a-b is, or -1. */
static inline float Wall_Hit(Vec2 from, Vec2 way, Vec2 a, Vec2 b) {
    float ex = b.X - a.X, ey = b.Y - a.Y, cross = way.X * ey - way.Y * ex;
    if (fabs(cross) < 0.0001f)
        return -1;
    float x = a.X - from.X, y = a.Y - from.Y;
    float on = (x * way.Y - y * way.X) / cross;
    if (on < -0.0001f || on > 1.0001f)
        return -1;
    return (x * ey - y * ex) / cross;
}

/* Their ECB in the travel, `degrees` above level: the side toward the stage,
 * which meets walls, and the top, which meets undersides. Lines through what
 * posing the travel at each angle gives (the table under "The landing line" in
 * the notes, and coll_data's in scripts/wallride.py's flights). */
static inline void Wall_ECB(FighterData *ft, float degrees, float *side, float *side_y, float *top) {
    bool falco = ft->kind == FTKIND_FALCO;
    *side = 4 - degrees / 30;
    if (*side < 2)
        *side = 2;
    *side_y = falco ? 5.4f + 0.031f * degrees : 4.1f + 0.037f * degrees;
    *top = falco ? 7.9f + 0.053f * degrees : 5.9f + 0.068f * degrees;
}

/* Whether the travel from `from` along the unit vector `way`, up and toward
 * the stage, meets the run before it ends, with no underside or other wall in
 * front of it: he rides up from there. *contact is where he is as he meets it. */
static inline bool Wall_Rides(const WallRun *run, FighterData *ft, Vec2 from, Vec2 way, Vec2 *contact) {
    if (!run->count || way.Y <= 0 || way.X * run->outward >= 0)
        return false;
    float side, side_y, top;
    Wall_ECB(ft, atan2(way.Y, fabs(way.X)) / M_1DEGREE, &side, &side_y, &top);
    int lines = Wall_LineCount();
    // Right against it, his side would be inside it: it pushes him out first.
    float push = 0;
    for (int i = 0; i < run->count; i++) {
        Vec2 a, b;
        if (!Wall_Line(run->line[i], &a, &b))
            continue;
        float in = Wall_Hit((Vec2) { from.X, from.Y + side_y }, (Vec2) { -run->outward, 0 }, a, b);
        if (in >= 0 && side - in > push)
            push = side - in;
    }
    from.X += run->outward * push;
    Vec2 front = { from.X - run->outward * side, from.Y + side_y }, over = { from.X, from.Y + top };
    float nearest = AimedDistance(ft, 1);
    bool rides = false;
    for (int i = 0; i < lines; i++) {
        Vec2 a, b;
        int kind = Wall_Line(i, &a, &b);
        if (!kind)
            continue;
        float at = Wall_Hit(front, way, a, b);
        if (at > -0.01f && at <= nearest) { // Touching it counts.
            nearest = at;
            rides = Wall_Has(run, i);
        }
        at = kind & WALL_KIND_CEIL ? Wall_Hit(over, way, a, b) : -1;
        if (at >= 0 && at <= nearest) {
            nearest = at;
            rides = false;
        }
    }
    *contact = (Vec2) { from.X + way.X * nearest, from.Y + way.Y * nearest };
    return rides;
}

// The height a ride should end at, for the X at target_y.
static inline float Wall_AimY(float target_y) { return target_y + WALL_AIM_ABOVE; }

/* The way to aim from height y to ride up to there: false if it's not above
 * him, or farther up than he goes. */
static inline bool Wall_Way(const WallRun *run, FighterData *ft, float y, float target_y, Vec2 *way) {
    float up = (Wall_AimY(target_y) - y) / AimedDistance(ft, 1);
    if (up <= 0 || up >= 1)
        return false;
    *way = (Vec2) { -run->outward * sqrtf(1 - up * up), up };
    return true;
}

/* Where he is at height y on the way up from contact: the wall leads him from
 * there to the ledge. */
static inline Vec2 Wall_At(const WallRun *run, Vec2 contact, float y) {
    Vec2 at = { run->ledge.X + run->outward * 2, y }; // His side is 2 from him by there.
    float rise = run->ledge.Y - contact.Y;
    if (rise > 0 && y < run->ledge.Y)
        at.X = contact.X + (at.X - contact.X) * (y - contact.Y) / rise;
    return at;
}

// The marks -------------------------------------------------------------

/* A height beside the wall, and the angle that rides up to the ledge from it. */
typedef struct WallMark {
    float y;
    u8 degrees;
    bool plain; // On a B0XX, with no modifier.
} WallMark;

#define WALL_MARKS 11
typedef struct WallMarks {
    WallMark mark[WALL_MARKS];
    int count;
} WallMarks;

/* The marks start right against the wall, 2 out from the ledge: a ride that
 * works from there works from anywhere farther out, up to the ring, since the
 * ways an underside gets in front of it are all closer in. */
#define WALL_MARK_OUT 2
#define WALL_MARK_BLAST 1 // At least this far above the bottom blast zone.

static inline void Wall_AddMark(WallMarks *marks, const WallRun *run, FighterData *ft, float target_y,
                                Vec2 way, bool plain) {
    Vec2 from = { run->ledge.X + run->outward * WALL_MARK_OUT, Wall_AimY(target_y) - way.Y * AimedDistance(ft, 1) };
    Vec2 contact;
    way.X *= -run->outward;
    if (marks->count >= WALL_MARKS || from.Y < Stage_GetBlastzoneBottom() + WALL_MARK_BLAST
        || !Wall_Rides(run, ft, from, way, &contact))
        return;
    marks->mark[marks->count++] =
        (WallMark) { from.Y, (int)(atan2(way.Y, fabs(way.X)) / M_1DEGREE + 0.5f), plain };
}

// Every 10 degrees the stick can aim.
static inline WallMarks Wall_StickMarks(const WallRun *run, FighterData *ft, float target_y) {
    WallMarks marks = { .count = 0 };
    for (int degrees = 20; degrees <= 70; degrees += 10)
        Wall_AddMark(&marks, run, ft, target_y, (Vec2) { cos(degrees * M_1DEGREE), sin(degrees * M_1DEGREE) }, false);
    return marks;
}

// Drawing ---------------------------------------------------------------

#define WALL_DIGIT_SCALE 0.9f // Digits are 1.5 by 3 at 1.
#define WALL_DIGIT_STEP 2.4f

// Two digits, centered on `at`, in the world, so they stay by their marks.
static inline void Wall_DrawNumber(int number, Vec2 at, GXColor color) {
    static const u8 lit[10] = { 0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F };
    static const s8 bars[7][4] = { // Half units: x, y to x, y.
        { 0, 6, 3, 6 }, { 3, 6, 3, 3 }, { 3, 3, 3, 0 }, { 3, 0, 0, 0 },
        { 0, 0, 0, 3 }, { 0, 3, 0, 6 }, { 0, 3, 3, 3 },
    };
    u8 digits[2] = { lit[number / 10 % 10], lit[number % 10] };
    int count = 0;
    for (int i = 0; i < 14; i++)
        count += digits[i / 7] >> (i % 7) & 1;
    GUIDE_START(count * 2, (GFX_Params) { .shape = GX_LINES, .size = 10, .no_depth = true });
    for (int i = 0; i < 14; i++) {
        if (!(digits[i / 7] >> (i % 7) & 1))
            continue;
        const s8 *bar = bars[i % 7];
        float x = at.X + (i / 7 ? 0.5f : -0.5f) * WALL_DIGIT_STEP - 0.75f * WALL_DIGIT_SCALE;
        float y = at.Y - 1.5f * WALL_DIGIT_SCALE, scale = 0.5f * WALL_DIGIT_SCALE;
        GFX_AddVtx(x + bar[0] * scale, y + bar[1] * scale, 0, color);
        GFX_AddVtx(x + bar[2] * scale, y + bar[3] * scale, 0, color);
    }
}

#define WALL_TICK_FROM 3 // Out from the ledge.
#define WALL_TICK_TO 7
#define WALL_NUMBER_OUT 10
#define WALL_NUMBER_STAGGER 6 // Every other B0XX number is farther out: they're too close together.

/* A tick at each mark's height, with its angle beside it. */
static inline void Wall_DrawMarks(const WallMarks *marks, const WallRun *run, bool stagger) {
    if (!marks->count)
        return;
    GUIDE_START(marks->count * 2, (GFX_Params) { .shape = GX_LINES, .size = 12, .no_depth = true });
    for (int i = 0; i < marks->count; i++) {
        const WallMark *mark = &marks->mark[i];
        GXColor color = mark->plain ? White : Blue;
        float to = WALL_TICK_TO + (stagger && i % 2 ? WALL_NUMBER_STAGGER : 0);
        GFX_AddVtx(run->ledge.X + run->outward * WALL_TICK_FROM, mark->y, 0, color);
        GFX_AddVtx(run->ledge.X + run->outward * to, mark->y, 0, color);
    }
    for (int i = 0; i < marks->count; i++) {
        float out = WALL_NUMBER_OUT + (stagger && i % 2 ? WALL_NUMBER_STAGGER : 0);
        Wall_DrawNumber(marks->mark[i].degrees, (Vec2) { run->ledge.X + run->outward * out, marks->mark[i].y }, White);
    }
}

#endif
