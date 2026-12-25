#ifndef TM_CROUCH_CANCEL_H
#define TM_CROUCH_CANCEL_H
/* How far a crouch cancel holds up: the first percent a hit knocks a crouching
 * fighter down at, and the first it takes them off the ground at. Worked out as
 * scripts/crouch_cancel.py does for notes/frame-curiosities/CROUCH-CANCEL.md,
 * which explains it, but with the game's own knockback. */
#include "events.h"
#include "crouch_cancel_hits.h"

#define CC_NEVER 1000 /* Not by 999%. */
#define CC_ANGLES 48  /* More than any character's hits have. */
#define CC_DEGREE .017453293f

typedef struct CCLimits {
    s16 down;   /* The first percent, before the hit, that knocks you down. */
    s16 up;     /* The first that pops you up, DIing straight down. */
    s16 up_bad; /* The same with the worst DI that still crouches. */
} CCLimits;

/* The common data MexTK has no name for. */
static inline float CC_Common(int offset) { return *(float *)((u8 *)*stc_ftcommon + offset); }
#define CC_KB_SPEED 0x100     /* Launch speed for each unit of knockback. */
#define CC_KB_CROUCH 0x124    /* Knockback's multiplier in Squat and SquatWait. */
#define CC_ANGLE_GROUND 0x148 /* 361's angle on the ground past CC_ANGLE_STEEP, in degrees, */
#define CC_ANGLE_FLAT 0x14C   /* and the knockback it's flat under. */
#define CC_ANGLE_STEEP 0x150
#define CC_KB_CAP 0x108
#define CC_TUMBLE 0x160       /* Hitstun that knocks you down, */
#define CC_HITSTUN 0x154      /* and hitstun for each unit of knockback. */
#define CC_DI 0x1A8           /* The most DI turns you, in degrees. */
#define CC_INTO_FLOOR 0x1E8   /* How far under level sends you into the floor, in radians, */
#define CC_BOUNCE 0x1EC       /* and how much speed the bounce off it keeps. */
#define CC_DECAY 0x204        /* The launch speed lost before the first frame moves. */
#define CC_ASDI_TILT 0x4B0    /* How far a stick has to be for ASDI, */
#define CC_ASDI 0x4BC         /* and how far it moves you. */

static float CC_TumbleKnockback(void) { return CC_Common(CC_TUMBLE) / CC_Common(CC_HITSTUN); }

/* The game's knockback for a fresh hit on a crouching fighter at a percent. */
static float CC_Knockback(FighterData *ft, ftHit *hit, int percent) {
    float before = ft->dmg.percent, pending = ft->dmg.percent_temp;
    ft->dmg.percent = percent;
    ft->dmg.percent_temp = hit->dmg;
    float kb = Fighter_KnockbackCalculate(1.f, 1.f, 1.f, ft->attr.weight, ft, hit, hit->dmg);
    ft->dmg.percent = before;
    ft->dmg.percent_temp = pending;
    return kb * CC_Common(CC_KB_CROUCH);
}

/* How far off the floor the first frame out of hitlag ends, 0 or less for one
 * that leaves you on it. The stick does the DI and the pull. */
static float CC_Height(float kb, int angle, float gravity, Vec2 stick) {
    float turn = angle;
    if (angle == 361) {
        float flat = CC_Common(CC_ANGLE_FLAT), ground = CC_Common(CC_ANGLE_GROUND);
        float rising = ground * (kb - flat) / (CC_Common(CC_ANGLE_STEEP) - flat) + 1;
        turn = kb < flat ? 0 : rising < ground ? rising : ground;
    }
    turn *= CC_DEGREE;
    float x = cos(turn), y = sin(turn);
    if (y < 1e-6f) { /* It doesn't point off the floor. */
        if (kb < CC_TumbleKnockback()) return 0;
        if (y < -sin(CC_Common(CC_INTO_FLOOR))) y *= -CC_Common(CC_BOUNCE);
    }
    float speed = kb * CC_Common(CC_KB_SPEED);
    x *= speed;
    y *= speed;
    float size = sqrtf(x * x + y * y);
    if (size <= 0) return 0;
    float across = (x * stick.Y - y * stick.X) / size;
    turn = atan2(y, x) + CC_Common(CC_DI) * CC_DEGREE * across * fabs(across);
    float pull = sqrtf(stick.X * stick.X + stick.Y * stick.Y) >= CC_Common(CC_ASDI_TILT) ? CC_Common(CC_ASDI) * stick.Y : 0;
    float left = size - CC_Common(CC_DECAY);
    return pull + (left > 0 ? left : 0) * sin(turn) - gravity;
}

/* The full tilts that hold a crouch as high as it goes (y -0.625), as far to
 * either side as they reach. No other crouching stick does worse. */
static const Vec2 cc_down_di[] = {{0, -1}};
static const Vec2 cc_bad_di[] = {{-.775f, -.625f}, {-.7625f, -.625f}, {-.75f, -.625f},
                                 {.75f, -.625f}, {.7625f, -.625f}, {.775f, -.625f}};

/* The least knockback that takes you off the ground with the worst of `sticks`,
 * or 0 if none does. */
static float CC_Liftoff(int angle, float gravity, const Vec2 *sticks, int count) {
    float least = 0;
    for (int i = 0; i < count; ++i) {
        float low = 0, high = least ? least - 1e-4f : CC_Common(CC_KB_CAP);
        if (CC_Height(high, angle, gravity, sticks[i]) <= 0) continue;
        for (int step = 0; step < 32; ++step) {
            float middle = (low + high) * .5f;
            if (middle <= low || middle >= high) break;
            if (CC_Height(middle, angle, gravity, sticks[i]) > 0) high = middle;
            else low = middle;
        }
        least = high;
    }
    return least;
}

/* The first percent the hit does at least this much knockback at. */
static int CC_FirstPercent(FighterData *ft, ftHit *hit, float least) {
    if (least <= 0 || CC_Knockback(ft, hit, CC_NEVER - 1) < least) return CC_NEVER;
    int low = -1, high = CC_NEVER - 1; /* low doesn't do it, high does. */
    while (high - low > 1) {
        int middle = (low + high) / 2;
        if (CC_Knockback(ft, hit, middle) >= least) high = middle;
        else low = middle;
    }
    return high;
}
/* Every hit of a character against ft. The liftoff only depends on the angle,
 * which many share, and is most of the work. */
static void CC_MeasureAll(FighterData *ft, const CCHit *hits, int count, CCLimits *out) {
    float gravity = ft->attr.gravity;
    struct { int angle; float good, bad; } angles[CC_ANGLES];
    int known = 0;
    for (int i = 0; i < count; ++i) {
        const CCHit *from = &hits[i];
        ftHit hit = {.dmg = from->damage, .dmg_f = from->damage, .angle = from->angle, .kb_growth = from->growth,
                     .kb = from->base, .wdsk = from->set};
        int at = 0;
        while (at < known && angles[at].angle != from->angle) ++at;
        if (at == known) {
            if (known == CC_ANGLES) at = CC_ANGLES - 1;
            else ++known;
            angles[at].angle = from->angle;
            angles[at].good = CC_Liftoff(from->angle, gravity, cc_down_di, countof(cc_down_di));
            angles[at].bad = CC_Liftoff(from->angle, gravity, cc_bad_di, countof(cc_bad_di));
        }
        out[i].down = CC_FirstPercent(ft, &hit, CC_TumbleKnockback());
        out[i].up = CC_FirstPercent(ft, &hit, angles[at].good);
        out[i].up_bad = CC_FirstPercent(ft, &hit, angles[at].bad);
    }
}

/* The last percent each leaves you standing at, or only knocks you down at:
 * -1 for a hit that never does, and CC_NEVER - 1 for one that always does. */
static inline int CC_LastStanding(const CCLimits *limits, int bad) {
    int up = bad ? limits->up_bad : limits->up;
    return (up < limits->down ? up : limits->down) - 1;
}
static inline int CC_LastKnockdown(const CCLimits *limits) { return limits->up - 1; }

#endif
