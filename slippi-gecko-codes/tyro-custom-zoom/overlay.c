/* Standalone Slippi NTSC 1.02 Tyro Custom Zoom, with Slippi's Widescreen 16:9: the
 * game's own camera, zoomed out PERCENT (0, 10 or 20, from the build script), except:
 *
 * - On the ledge, or just off it: everything around the ledge down to a little past
 *   the lowest that character can double jump back to it from.
 * - Further off the stage: out to the bottom corner of the blast zone on their side,
 *   and no further.
 * - High up: up to the top blast zone, with the bottom of the view staying at the stage.
 *
 * entry.S runs it where the game has just filled in the CObj it draws with, the
 * same place as ../widescreen-zoomed-out/zoom.S, so only the picture changes. Everything
 * else here is read: the game's own camera, the fighters and the stage. The
 * view moves from one drawn frame to the next in this code's own memory, which
 * nothing in a match reads. No Training Mode exports.
 *
 * Each of those is a box that has to be in view, with everyone in it. The view is
 * framed on that box on its own, not on where the game's camera happens to be, so it
 * holds still while someone holds the ledge. How much it's that view, and not the
 * game's own, goes from 0 to 1 and back, and both are smoothed. */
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
#define MOST 4.f        /* The most it ever zooms out. */
#define PAST_LINE 18.f  /* How far past the double jump line it shows around the ledge, */
#define UNDER_LINE 37.f /* and under it, so the percents at the bottom don't cover it, */
#define ONTO 12.f       /* and how far past the ledge someone has to be for all of that. */
#define FAR_FROM .7f    /* From this much of that distance off the ledge on it opens up to the corner, */
#define FAR_FULL 35.f   /* and this much further off it's all the way. */
#define MARGIN 8.f      /* How far past the blast zones it shows. */
#define HIGH_FROM 70.f  /* From this far over the ledge on up it's for a fighter up there, so that */
#define HIGH_FULL 45.f  /* jumps from the ground don't move it, and this much higher all of it. */
#define TOP_FROM 100.f  /* From this far under the top blast zone on up it opens up to it, */
#define TOP_FULL 60.f   /* and this much higher it's all the way. */
#define LOW_FROM 75.f   /* Someone off the side this far over the ledge doesn't need to see under it, */
#define LOW_FULL 50.f   /* and this much lower does. */
#define HIT_LOWER 45.f  /* That starts this much lower for someone hit upward, whom the camera's too slow */
#define HIT_FROM 2.f    /* to follow: from this much knockback up, */
#define HIT_FULL 2.f    /* and this much more for all of it. */
#define AHEAD 24        /* Someone hit upward counts from as high as they'll be within this many frames, */
#define SHARE .7f       /* and it makes room for this much of that. */
#define KB_DECAY .051f  /* Knockback loses this a frame. */
#define UNDER_STAGE 45.f /* How far under the ledges the bottom of the view stays for someone up high: about
                          * the stage's own bottom, so the percents don't cover who's on it. */
#define SOON 10.f       /* Everyone's kept in view where they'll be in this many frames, */
#define SOON_MOST 30.f  /* this far off at most. */
#define HEAD 32.f       /* Over a fighter's feet, under them and to each side: what always shows of them. */
#define FEET 14.f
#define BODY 24.f
#define HOLD 20         /* How many frames it waits before going back. */
#define PULL .12f       /* How hard the springs pull: they're most of the way there in 4 over this many frames. */
#define PULL_OUT .14f   /* From the game's view to this one, */
#define PULL_IN .06f    /* and back. */
#define RUSH .03f       /* How much harder they pull for someone hit straight up. */

enum { LEFT, RIGHT, BOTTOM, TOP, EDGES };
typedef struct Box { float at[EDGES]; } Box;
typedef struct Spring { float at, speed; } Spring;

static Spring view[3];  /* The middle of its own view where the players are, across and up, and half its height. */
static Spring amount;   /* How much of the way it is from the game's view to that. */
static int wait;        /* How much longer it stays. */
static int started;     /* Whether any of that's from the frame before. */

/* How far under the ledge each character can double jump back to it from, by
 * internal kind (recovery_spots.h's double jump lines, rounded up). */
static const u8 double_jump_line[FTKIND_ROY + 1] = {
    45, 54, 44, 47, 37, 45, 40, 56, 65, 56, 48, 48, 43, 39,
    70, 35, 79, 51, 46, 32, 41, 45, 56, 36, 45, 39, 43,
};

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

/* How far to move on an axis for a box's low edge to be right at the view's, and its high one. */
static void line_up(const Box *box, int axis, float zoom, float *low, float *high) {
    float over[4], away[4];
    corners(box, axis, over, away);
    *low = over[0] + away[0] * zoom, *high = over[2] - away[2] * zoom;
    if (over[1] + away[1] * zoom < *low) *low = over[1] + away[1] * zoom;
    if (over[3] - away[3] * zoom > *high) *high = over[3] - away[3] * zoom;
}

/* How far to move on an axis: no further than it takes to have a box in view,
 * and not to show past the edges of a bigger one, where that's possible. */
static float to_move(const Box *box, const Box *most, int axis, float zoom) {
    float low, high, move = 0;
    line_up(most, axis, zoom, &low, &high);
    if (low > high) move = (low + high) * .5f; /* It all fits. */
    else if (move < low) move = low;
    else if (move > high) move = high;
    line_up(box, axis, zoom, &low, &high);
    if (high > low) return (low + high) * .5f;
    return move > low ? low : move < high ? high : move;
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

static float mix(float from, float to, float by) { return from + (to - from) * by; }
static float soon(float speed) {
    speed *= SOON;
    return speed > SOON_MOST ? SOON_MOST : speed < -SOON_MOST ? -SOON_MOST : speed;
}
static void show(Box *box, int edge, float at) {
    if (edge & 1 ? at > box->at[edge] : at < box->at[edge]) box->at[edge] = at;
}

/* What has to be in view and what's as much as should be, and how much that's what
 * the view goes by. */
static float look(const Vec3 ledges[2], Box *box, Box *limit, float *rush) {
    float much = 0, *zone = limit->at, stage = ledges[0].Y < ledges[1].Y ? ledges[0].Y : ledges[1].Y;
    for (int i = 0; i < EDGES; ++i) {
        zone[i] = STAGE[i < BOTTOM ? OFFSET_X : OFFSET_Y] + (i & 1 ? MARGIN : -MARGIN)
                + STAGE[i == BOTTOM ? BLAST_BOTTOM : i == TOP ? BLAST_TOP : BLAST_LEFT + i];
        box->at[i] = i & 1 ? -10000 : 10000;
    }
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        /* Not a star KO, who's in the background, or anyone out of stocks, not
         * back yet or coming down on the platform, which starts at the top. */
        if (!ft || ft->state_id >= ASID_DEADDOWN && ft->state_id <= ASID_REBIRTHWAIT) continue;
        float x = ft->phys.pos.X, y = ft->phys.pos.Y, dx = soon(ft->phys.self_vel.X + ft->phys.kb_vel.X),
              dy = soon(ft->phys.self_vel.Y + ft->phys.kb_vel.Y);
        int right = x > (ledges[0].X + ledges[1].X) * .5f, side = right * 2 - 1;
        int hold = ft->state_id >= ASID_CLIFFCATCH && ft->state_id <= ASID_CLIFFJUMPQUICK2;
        float past = (x - ledges[right].X) * side, floor = ledges[right].Y, under = floor - y;
        float one[EDGES] = { x + (dx < 0 && past > 0 ? dx : 0) - BODY, x + (dx > 0 && past > 0 ? dx : 0) + BODY,
                             y + (dy < 0 && past > 0 ? dy : 0) - FEET, y + HEAD };
        /* No further than the blast zones. */
        for (int i = 0; i < EDGES; ++i) show(box, i, (i & 1 ? one[i] > zone[i] : one[i] < zone[i]) ? zone[i] : one[i]);
        float near = hold ? 1 : ramp(past / ONTO);
        if (past <= 0 && under > 10) near = ramp((under - 10) / ONTO); /* Under the stage. */
        if (near > 0) {
            float around = PAST_LINE + (ft->kind <= FTKIND_ROY ? double_jump_line[ft->kind] : 55);
            if (past < 0) past = 0;
            if (under < 0) under = 0;
            float far = hold ? 0 : ramp((sqrtf(past * past + under * under) - around * FAR_FROM) / FAR_FULL);
            show(box, right, mix(ledges[right].X + around * side, zone[right], far));
            show(box, BOTTOM, mix(stage - UNDER_STAGE, mix(floor - around + PAST_LINE - UNDER_LINE, zone[BOTTOM], far),
                                  ramp((floor + LOW_FROM - y) / LOW_FULL)));
            show(box, TOP, floor + HEAD);
            if (near > much) much = near;
        }
        float hit = ramp((ft->phys.kb_vel.Y - HIT_FROM) / HIT_FULL), peak = highest(ft), from = HIGH_FROM - HIT_LOWER * hit;
        if (hit > *rush) *rush = hit;
        float high = ramp((peak - stage - from) / HIGH_FULL);
        if (high > 0) {
            show(box, TOP, mix(y + (peak - y) * SHARE + HEAD, zone[TOP], ramp((peak - zone[TOP] + TOP_FROM) / TOP_FULL)));
            show(box, BOTTOM, stage - UNDER_STAGE);
            if (high > much) much = high;
        }
    }
    limit->at[BOTTOM] = box->at[BOTTOM];
    return much;
}

/* Moves the view, a drawn frame's worth. own is the game's, as view is. */
static void follow(const Vec3 ledges[2], const float own[3]) {
    Box box, limit;
    float rush = 0, much = look(ledges, &box, &limit, &rush), to[3] = { own[0], own[1], own[2] * BASE };
    if (much > 0) {
        float zoom = to_fit(&box);
        if (zoom < BASE) zoom = BASE;
        if (zoom > MOST) zoom = MOST;
        for (int axis = 0; axis < 2; ++axis) to[axis] += to_move(&box, &limit, axis, zoom);
        to[2] = own[2] * zoom;
    }
    if (!started) amount.at = amount.speed = wait = 0;
    if (much >= amount.at) wait = HOLD;
    else if (wait) --wait, much = amount.at;
    if (amount.at < .001f)
        for (int i = 0; i < 3; ++i) view[i].at = to[i] = i == 2 ? own[2] * BASE : own[i], view[i].speed = 0;
    for (int i = 0; i < 3; ++i) pull(&view[i], to[i], PULL + RUSH * rush);
    pull(&amount, much, much > amount.at ? PULL_OUT + RUSH * rush : PULL_IN);
    if (amount.at < 0) amount.at = amount.speed = 0;
    if (amount.at > 1) amount.at = 1, amount.speed = 0;
    started = 1;
}

/* still: drawing the same frame again, as Fountain of Dreams does for its
 * reflection, so nothing moves. */
void custom_zoom(COBJ *cobj, int still) {
    float half = cobj->projection_param.perspective.fov * RADIANS * .5f, edge = sin(half) / cos(half), zoom = BASE;
    Vec3 eye, at, ledges[2];
    GetEye(cobj, &eye);
    GetInterest(cobj, &at);
    float fx = at.X - eye.X, fy = at.Y - eye.Y, fz = at.Z - eye.Z;
    float level = sqrtf(fx * fx + fz * fz), length = sqrtf(level * level + fy * fy);
    /* Anywhere else it stays put, at once: Onett's cars go by where this camera
     * is, and a match there can start with the last one's view still in memory. */
    if (level < 1 || CAMERA->mode != MODE_NORMAL || !stage_ledges(ledges)) {
        started = 0;
    } else {
        cam.eye = eye;
        cam.ahead = (Vec3){ fx / length, fy / length, fz / length };
        cam.right = (Vec3){ -fz / level, 0, fx / level };
        cam.up = (Vec3){ -fx * fy / level / length, level / length, -fz * fy / level / length };
        cam.see[0] = edge * cobj->projection_param.perspective.aspect; /* 16:9 with the widescreen code. */
        cam.see[1] = edge;
        /* Where the players are, along the middle of the view. */
        float away = -eye.Z / cam.ahead.Z, own[3] = { eye.X + cam.ahead.X * away, eye.Y + cam.ahead.Y * away, edge * away };
        if (!still || !started) follow(ledges, own);
        if (amount.at > 0) {
            float x = (view[0].at - own[0]) * amount.at, y = (view[1].at - own[1]) * amount.at;
            zoom = mix(BASE, view[2].at / own[2], amount.at);
            eye.X += x, eye.Y += y, at.X += x, at.Y += y;
            SetEye(cobj, &eye);
            SetInterest(cobj, &at);
        }
    }
    cobj->projection_param.perspective.fov = 2 * atan2(edge * zoom, 1) / RADIANS;
}
