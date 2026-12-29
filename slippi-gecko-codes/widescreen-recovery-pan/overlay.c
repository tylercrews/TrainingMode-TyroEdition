/* Standalone Slippi NTSC 1.02 Widescreen 16:9 Recovery Pan: the camera zoomed
 * out PERCENT (0, 10 or 20, from the build script), and moved toward whoever's
 * offstage or high up, looking ahead of them, so their side's blast zone comes
 * into view as they get near it.
 *
 * entry.S runs it where the game has just filled in the CObj it draws with, the
 * same place as ../widescreen-zoomed-out/zoom.S, so only the picture changes. Everything
 * else here is read: the game's own camera, the fighters and the stage. The
 * view moves from one drawn frame to the next in this code's own memory, which
 * nothing in a match reads. No Training Mode exports.
 *
 * With everyone on the stage it's the game's own camera exactly. Otherwise it
 * takes the box around everyone, longer in front of whoever's out there, and
 * slides the camera, without turning it, no further than it takes to have the
 * box in view, zooming out only if it doesn't fit. How far out they are says how
 * much of the way there it goes. The boxes and that amount are what's smoothed, so
 * the view is always somewhere between the game's and one framed on the players.
 *
 * Recovery Zoom (../widescreen-recovery-zoom) instead zooms out until the blast
 * zones by them show, which is most of the stage. Sliding until they showed, and
 * staying there a while, didn't work: at ledge height the bottom one and the
 * side's are too much for one screen, so it still zoomed all the way out, and it
 * was left looking under the stage with everyone back on it. */
#include "../../MexTK/mex.h"
#define atan2 ((float (*)(float, float))0x80022C30)
#define cos ((float (*)(float))0x80326240)
#define sin ((float (*)(float))0x803263D4)
#define sqrtf ((float (*)(float))0x8000D5BC)
#define PlayerGObj ((GOBJ *(*)(int))0x80034110) /* Player_GetEntity: the port's active fighter */
#define StageID ((int (*)(void))0x80225194)
#define LineLeft ((void (*)(int, Vec3 *))0x80053ECC)
#define LineRight ((void (*)(int, Vec3 *))0x80053DA4)
#define PORTS 6
#define GetEye ((void (*)(COBJ *, Vec3 *))0x80368784)
#define SetEye ((void (*)(COBJ *, Vec3 *))0x803687F0)
#define GetInterest ((void (*)(COBJ *, Vec3 *))0x803686AC)
#define SetInterest ((void (*)(COBJ *, Vec3 *))0x80368718)
#define RADIANS .0174532925f

/* The camera the game worked out (80452C68), and the stage's numbers (8049E6C8)
 * its blast zone getters read. */
#define CAMERA ((const struct { void *gobj; int mode; int x8[3]; Vec3 interest, x20, eye; } *)0x80452C68)
#define STAGE ((const float *)0x8049E6C8)
enum { OFFSET_X = 4, OFFSET_Y = 5, BLAST_LEFT = 29, BLAST_RIGHT = 30, BLAST_TOP = 31, BLAST_BOTTOM = 32 };
#define MODE_NORMAL 0

/* How much is in view, in multiples of the game's own camera. */
#define BASE (1 + PERCENT / 100.f)
#define MOST 1.6f       /* The most to show what's ahead of them, */
#define MOST_ALL 2.2f   /* and to have everyone in view. */
#define OFF_FULL 30.f   /* How far past the ledge it's all for them. */
#define FALL 8.f        /* Someone falling counts from as low as they'll be in this many frames, so it can start gently. */
#define UNDER 0.f      /* Below the ledge by this much counts as under the stage, */
#define UNDER_FULL 40.f /* and this much lower is all of it. */
#define HIGH_FROM 70.f  /* From this far over the ledge on up it's for a fighter up there, so that */
#define HIGH_FULL 40.f  /* jumps from the ground don't move it, and this much higher all of it. */
#define HIT_LOWER 45.f  /* That starts this much lower for someone hit upward, whom the camera's too slow */
#define HIT_FROM 2.f    /* to follow: from this much knockback up, */
#define HIT_FULL 2.f    /* and this much more for all of it. */
#define AHEAD 24        /* Someone hit upward counts from as high as they'll be within this many frames, */
#define SHARE .8f       /* and it makes room for this much of that, since the game's camera follows too. */
#define KB_DECAY .051f  /* Knockback loses this a frame. */
#define HEAD 26.f       /* Over a fighter's feet, under them and to each side: what always shows of them. */
#define FEET 11.f
#define BODY 18.f
#define SEE_SIDE 60.f   /* How far ahead of them it looks, no further than MARGIN past the blast zone: out, */
#define SEE_DOWN 35.f   /* down */
#define SEE_UP 25.f     /* and up. */
#define MARGIN 6.f
#define PULL_ALL .35f   /* How hard the springs pull: they're most of the way there in 4 over this many frames. */
#define PULL_AHEAD .16f
#define PULL_OUT .15f   /* The boxes', and how much of the way it goes, there and back. */
#define PULL_IN .06f
#define PULL_MOVE .3f   /* Where it ends up, since the game's camera can back up all at once under it. */
#define PULL_KO .1f     /* The boxes, for CALM frames after someone's KO'd or back: they're suddenly elsewhere. */
#define CALM 40
#define PULL_ZOOM_OUT .12f
#define PULL_ZOOM_IN .035f /* The zoom comes back slowest, so it doesn't go in and out with every double jump. */

enum { LEFT, RIGHT, BOTTOM, TOP, EDGES };
typedef struct Box { float at[EDGES]; } Box;
typedef struct Spring { float at, speed; } Spring;

static Spring boxes[2][EDGES];  /* The box around everyone, and the one with what's ahead of them. */
static Spring amount, zoom;     /* How much of the way there the view goes, 0 to 1, and how much is in it. */
static Spring moved[2];         /* How far from the game's view it is, across and up. */
static int last, calm;          /* How many were in it, and how much longer it takes that gently. */
static int started;             /* Whether the boxes are anywhere yet. */

static float ramp(float at) { return at <= 0 ? 0 : at >= 1 ? 1 : at * at * (3 - 2 * at); }

/* Both ledges of a legal stage (player_overlays_game.c's LegalLedges). */
static int stage_ledges(Vec3 ledges[2]) {
    static const u8 lines[][3] = { /* The stage, and its ledges' line IDs. */
        { GRKINDEXT_IZUMI, 0x03, 0x07 }, { GRKINDEXT_PSTAD, 0x33, 0x36 }, { GRKINDEXT_STORY, 0x02, 0x06 },
        { GRKINDEXT_OLDPU, 0x03, 0x05 }, { GRKINDEXT_BATTLE, 0x00, 0x05 }, { GRKINDEXT_FD, 0x00, 0x02 },
    };
    int stage = StageID();
    for (int i = 0; i < countof(lines); ++i) {
        if (lines[i][0] != stage) continue;
        LineLeft(lines[i][1], &ledges[0]);
        LineRight(lines[i][2], &ledges[1]);
        return 1;
    }
    return 0;
}

/* The game's camera: where it is, its three directions (it never rolls, so its
 * right is level) and how much it sees at a distance of 1, across and up. */
static struct { Vec3 eye, ahead, right, up; float see[2]; } cam;

static float dot(const Vec3 *a, const Vec3 *b) { return a->X * b->X + a->Y * b->Y + a->Z * b->Z; }

/* A box's corners from the camera: how far over (across, or up) and how far away
 * the two at its low edge on that axis are, then the two at its high one. */
static void corners(const Box *box, int axis, float over[4], float away[4]) {
    for (int i = 0; i < 4; ++i) {
        int high = i >> 1, other = i & 1;
        Vec3 to = { box->at[axis ? other : high] - cam.eye.X, box->at[BOTTOM + (axis ? high : other)] - cam.eye.Y, -cam.eye.Z };
        over[i] = dot(&to, axis ? &cam.up : &cam.right);
        away[i] = dot(&to, &cam.ahead) * cam.see[axis];
        if (away[i] < 1) away[i] = 1;
    }
}

/* How much has to be in view for a box to fit, wherever it's moved to. */
static float to_fit(const Box *box) {
    float most = 0, over[4], away[4];
    for (int axis = 0; axis < 2; ++axis) {
        corners(box, axis, over, away);
        for (int low = 0; low < 2; ++low)
            for (int high = 2; high < 4; ++high) {
                float need = (over[high] - over[low]) / (away[high] + away[low]);
                if (need > most) most = need;
            }
    }
    return most;
}

/* How far to move on an axis to have a box in view, from where it'd move
 * otherwise: no further than it takes, or the middle if it doesn't fit. */
static float to_reach(const Box *box, int axis, float zoom, float from) {
    float over[4], away[4];
    corners(box, axis, over, away);
    float most = over[0] + away[0] * zoom, least = over[2] - away[2] * zoom;
    if (over[1] + away[1] * zoom < most) most = over[1] + away[1] * zoom;
    if (over[3] - away[3] * zoom > least) least = over[3] - away[3] * zoom;
    if (least > most) return (least + most) * .5f;
    return from < least ? least : from > most ? most : from;
}

/* The highest a fighter's knockback carries them in the next AHEAD frames, or
 * where they are if it isn't taking them up. */
static float highest(FighterData *ft) {
    float y = ft->phys.pos.Y, hit = ft->phys.kb_vel.Y, own = ft->phys.self_vel.Y;
    for (int i = 0; i < AHEAD && hit > 0 && hit + own > 0; ++i) {
        y += hit + own;
        hit -= KB_DECAY;
        own -= ft->attr.gravity;
        if (own < -ft->attr.terminal_velocity) own = -ft->attr.terminal_velocity;
    }
    return y;
}

static void pull(Spring *spring, float to, float by) {
    spring->speed += by * (by * (to - spring->at) - 2 * spring->speed);
    spring->at += spring->speed;
}

/* The box around everyone, just them and with what's ahead of whoever's out
 * there, and how much it's for them. Returns 0 with nobody to look at. */
static int look(const Vec3 ledges[2], Box *all, Box *ahead, float *most) {
    int count = 0;
    *most = 0;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        /* Not a star KO, who's in the background, or anyone out of stocks, not
         * back yet or coming down on the platform, which starts at the top. */
        if (!ft || ft->state_id >= ASID_DEADDOWN && ft->state_id <= ASID_REBIRTHWAIT) continue;
        float x = ft->phys.pos.X, y = ft->phys.pos.Y;
        int right = x > (ledges[0].X + ledges[1].X) * .5f, side = right * 2 - 1;
        float floor = ledges[right].Y, peak = highest(ft);
        float from = HIGH_FROM - HIT_LOWER * ramp((ft->phys.kb_vel.Y - HIT_FROM) / HIT_FULL);
        float out = ramp((x - ledges[right].X) * side / OFF_FULL), over = ramp((peak - floor - from) / HIGH_FULL);
        /* Only off the stage: falling onto it isn't going under it. */
        float falling = ft->phys.self_vel.Y + ft->phys.kb_vel.Y, low = falling < 0 ? y + falling * FALL * ramp(out * 5) : y;
        float under = ramp((floor - UNDER - low) / UNDER_FULL);
        Box one = { { x - BODY, x + BODY, y - FEET + (low - y) * under, y + HEAD + (peak - y) * SHARE * over } };
        float see[EDGES] = { right ? 0 : -SEE_SIDE * out, right ? SEE_SIDE * out : 0, -SEE_DOWN * under, SEE_UP * over };
        for (int i = 0; i < EDGES; ++i) {
            float line = STAGE[i < BOTTOM ? OFFSET_X : OFFSET_Y] + STAGE[i == BOTTOM ? BLAST_BOTTOM : i == TOP ? BLAST_TOP : BLAST_LEFT + i];
            float to = one.at[i] + see[i];
            line += i & 1 ? MARGIN : -MARGIN;
            if (i & 1 ? to > line : to < line) to = line;
            if (!count || (i & 1 ? one.at[i] > all->at[i] : one.at[i] < all->at[i])) all->at[i] = one.at[i];
            if (!count || (i & 1 ? to > ahead->at[i] : to < ahead->at[i])) ahead->at[i] = to;
        }
        if (out > *most) *most = out;
        if (under > *most) *most = under;
        if (over > *most) *most = over;
        ++count;
    }
    return count;
}

/* Moves the view, and says how far across and up from the game's it is. */
static void follow(const Vec3 ledges[2], float move[2]) {
    Box now[2];
    float most;
    int count = look(ledges, &now[0], &now[1], &most);
    pull(&amount, most, most > amount.at ? PULL_OUT : PULL_IN);
    if (amount.at < 0) amount.at = amount.speed = 0;
    /* With nobody out there they aren't used, so they start from the players.
     * With nobody at all they stay where they were. */
    if (count != last) calm = CALM;
    else if (calm) --calm;
    last = count;
    int fresh = count && (!started || amount.at < .001f);
    for (int which = 0; which < 2; ++which)
        for (int i = 0; i < EDGES; ++i) {
            Spring *edge = &boxes[which][i];
            float to = now[which].at[i];
            if (fresh) edge->at = to, edge->speed = 0;
            else if (count) pull(edge, to, calm ? PULL_KO : which ? PULL_AHEAD : PULL_ALL);
            now[which].at[i] = edge->at;
        }
    started |= count;
    float need = started ? to_fit(&now[1]) : BASE, players = started ? to_fit(&now[0]) : BASE;
    if (need > MOST) need = MOST;
    if (players > need) need = players > MOST_ALL ? MOST_ALL : players;
    if (need < BASE) need = BASE;
    need = BASE + (need - BASE) * amount.at;
    if (zoom.at < BASE) zoom.at = need, zoom.speed = 0;
    pull(&zoom, need, need > zoom.at ? PULL_ZOOM_OUT : PULL_ZOOM_IN);
    /* By how much is in view so far. What's ahead comes after having everyone in it. */
    for (int axis = 0; axis < 2; ++axis) {
        float to = started ? to_reach(&now[0], axis, zoom.at, to_reach(&now[1], axis, zoom.at, 0)) : 0;
        pull(&moved[axis], to * amount.at, PULL_MOVE);
        move[axis] = moved[axis].at;
    }
}

void recovery_pan(COBJ *cobj) {
    float half = cobj->projection_param.perspective.fov * RADIANS * .5f, edge = sin(half) / cos(half);
    Vec3 eye, at;
    GetEye(cobj, &eye);
    GetInterest(cobj, &at);
    float fx = at.X - eye.X, fy = at.Y - eye.Y, fz = at.Z - eye.Z;
    float level = sqrtf(fx * fx + fz * fz), length = sqrtf(level * level + fy * fy);
    Vec3 ledges[2];
    if (level < 1) return;
    float move[2];
    /* Anywhere else it stays put, at once: Onett's cars go by where this camera
     * is, and a match there can start with the last one's view still in memory. */
    if (CAMERA->mode != MODE_NORMAL || !stage_ledges(ledges)) {
        started = 0;
        amount = zoom = moved[0] = moved[1] = (Spring){ 0, 0 };
        cobj->projection_param.perspective.fov = 2 * atan2(edge * BASE, 1) / RADIANS;
        return;
    }
    cam.eye = eye;
    cam.ahead = (Vec3){ fx / length, fy / length, fz / length };
    cam.right = (Vec3){ -fz / level, 0, fx / level };
    cam.up = (Vec3){ -fx * fy / level / length, level / length, -fz * fy / level / length };
    cam.see[0] = edge * 16 / 9;
    cam.see[1] = edge;
    follow(ledges, move);
    Vec3 by = { cam.right.X * move[0] + cam.up.X * move[1], cam.up.Y * move[1],
                cam.right.Z * move[0] + cam.up.Z * move[1] };
    eye = (Vec3){ eye.X + by.X, eye.Y + by.Y, eye.Z + by.Z };
    at = (Vec3){ at.X + by.X, at.Y + by.Y, at.Z + by.Z };
    SetEye(cobj, &eye);
    SetInterest(cobj, &at);
    cobj->projection_param.perspective.fov = 2 * atan2(edge * zoom.at, 1) / RADIANS;
}
