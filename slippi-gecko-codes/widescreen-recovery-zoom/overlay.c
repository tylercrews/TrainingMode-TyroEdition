/* Standalone Slippi NTSC 1.02 Widescreen 16:9 Recovery Zoom: the camera zoomed
 * out PERCENT (0, 10 or 20, from the build script), and moved over and zoomed
 * out further while anyone's offstage or high up, just enough to show everyone
 * and the blast zones by whoever's out there: their side's, the bottom and the top.
 *
 * entry.S runs it where the game has just filled in the CObj it draws with, the
 * same place as that folder's zoom.S, so only the picture changes. Everything
 * else here is read: the game's own camera, the fighters and the stage. The
 * view moves from one drawn frame to the next in this code's own memory, which
 * nothing in a match reads. No Training Mode exports.
 *
 * Each frame it takes the box around everyone and those blast zones, and slides
 * the camera sideways and up or down, without turning it, until the box is in
 * view. It only zooms out as far as the box needs to fit, so the side nobody's
 * on stays out of it. (It zoomed out around the middle at first, which showed
 * the whole stage to reach one blast zone.)
 *
 * It moves like springs that never overshoot, so it speeds up and slows down
 * gradually, and keeps showing a blast zone for HOLD frames once it's not needed.
 * That goes up and down with every double jump and dip past the ledge, and
 * following it made the view pump out and in: up to 5 times in one recovery. */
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
#define MOST 2.2f
#define OFF_FULL 40.f   /* How far off the stage, or under it, the blast zones there show all the way from. */
#define OFF_SEEN 15.f   /* And whoever's out there. On the stage the game's camera has them. */
#define UNDER 10.f      /* Below the ledge by this much counts as under the stage. */
#define BOTTOM_FROM 40.f /* From this far over the ledge on down it starts to show the bottom one, */
#define BOTTOM_FULL 50.f /* and this much lower it shows all the way. */
#define TOP_FROM 90.f   /* From this far under the top one on up it starts to show it, */
#define TOP_FULL 60.f   /* and this much higher it shows all the way. */
#define HIGH_FROM 70.f  /* From this far over the ledge on up it keeps a fighter in view, so that */
#define HIGH_FULL 30.f  /* jumps from the ground don't move it, and this much higher all of them. */
#define HIT_LOWER 45.f  /* That starts this much lower for someone hit upward, whom the camera's too slow */
#define HIT_FROM 2.f    /* to follow: from this much knockback up, */
#define HIT_FULL 2.f    /* and this much more for all of it. */
#define AHEAD 24        /* Someone hit upward counts from as high as they'll be within this many frames, */
#define SHARE .4f       /* The camera follows them up too, so it only makes room for this much of that. */
#define KB_DECAY .051f  /* so it can start when they're hit and go slowly. Knockback loses this a frame. */
#define HEAD 30.f       /* Over a fighter's feet, under them and to each side: what always shows of them. */
#define FEET 9.f
#define BODY 18.f
#define MARGIN 6.f      /* How far past a blast zone it shows. */
#define BUCKET 5        /* How long it keeps showing a blast zone: this many frames */
#define BUCKETS 15      /* times this many. */
#define PULL_OUT .1f    /* How hard the springs pull: they're most of the way there in 4 over this many frames. */
#define PULL_WITH .13f  /* Out or over to a blast zone, over to keep someone in view, and back. */
#define PULL_IN .04f

enum { LEFT, RIGHT, BOTTOM, TOP, EDGES };
typedef struct Box { float at[EDGES]; } Box;

/* Which way it's moved, across and up in units and how much is in view, and how
 * fast each is going. The zoom's 0 before the first frame. */
enum { ACROSS, UPWARD, ZOOM, SPRINGS };
static float view[SPRINGS], speed[SPRINGS];
static float held[BUCKETS][EDGES + 1]; /* How much of each blast zone it's had to show lately, 0 to 1, and the zoom. */
static float to_zoom; /* What the last frame wanted. */
static int tick;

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

/* The box around everyone, how high the highest head is, and how much of each
 * blast zone to show, or 0 with nobody to look at. */
static int look(const Vec3 ledges[2], Box *box, float *head, float show[EDGES]) {
    int count = 0;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        /* Not a star KO, who's in the background, or anyone out of stocks, not
         * back yet or coming down on the platform, which starts at the top. */
        if (!ft || ft->state_id >= ASID_DEADUP && ft->state_id <= ASID_REBIRTHWAIT) continue;
        float x = ft->phys.pos.X, y = ft->phys.pos.Y;
        int right = x > (ledges[0].X + ledges[1].X) * .5f, side = right * 2 - 1;
        float ledge = ledges[right].X, floor = ledges[right].Y, off = (x - ledge) * side, under = floor - UNDER - y;
        float amount = ramp((off > under ? off : under) / OFF_FULL);
        float top = STAGE[OFFSET_Y] + STAGE[BLAST_TOP], peak = highest(ft);
        if (peak > top) peak = top;
        float from = HIGH_FROM - HIT_LOWER * ramp((ft->phys.kb_vel.Y - HIT_FROM) / HIT_FULL);
        float over = ramp((peak - floor - from) / HIGH_FULL), seen = ramp(off / OFF_SEEN);
        /* Whoever's on the stage or jumping from it doesn't move it: past the
         * ledge, or up high, is where the game's own camera falls behind. */
        float feet = y - FEET, near = off > 0 ? ledge + off * side * seen : x;
        Box one = { { near, near, feet,
                      floor + HEAD + (y + (peak - y) * SHARE - floor) * over } };
        float much[EDGES] = { right ? 0 : amount, right ? amount : 0,
                              amount * ramp((floor + BOTTOM_FROM - y) / BOTTOM_FULL), ramp((peak - top + TOP_FROM) / TOP_FULL) };
        for (int i = 0; i < EDGES; ++i) {
            if (!count || (i & 1 ? one.at[i] > box->at[i] : one.at[i] < box->at[i])) box->at[i] = one.at[i];
            if (much[i] > show[i]) show[i] = much[i];
        }
        if (!count || y + HEAD > *head) *head = y + HEAD;
        ++count;
    }
    return count;
}

/* One spring's next frame, toward its place from where it rests. It's slow to
 * come back, unless it has to for someone. */
static void move(int i, float to, float rest, int must) {
    float far = to - rest, now = view[i] - rest;
    float pull = must ? PULL_WITH : (far < 0 ? -far : far) > (now < 0 ? -now : now) ? PULL_OUT : PULL_IN;
    speed[i] += pull * (pull * (to - view[i]) - 2 * speed[i]);
    view[i] += speed[i];
}

/* Moves the view toward having everyone in it, and as much of the blast zones as
 * fits by MOST. */
static void follow(const Vec3 ledges[2]) {
    Box all, wide;
    float show[EDGES + 1] = { 0, 0, 0, 0, BASE }, busy = 0, head;
    int count = look(ledges, &all, &head, show), first = view[ZOOM] < BASE;
    /* No further out than it got, since the camera catching up can cut what it wanted short. */
    float *now = held[tick / BUCKET];
    int fresh = show[LEFT] > 0 || show[RIGHT] > 0 || show[BOTTOM] > 0 || show[TOP] > 0;
    if (view[ZOOM] > BASE) show[EDGES] = to_zoom < view[ZOOM] ? to_zoom : view[ZOOM];
    for (int i = 0; i <= EDGES; ++i) {
        if (tick % BUCKET == 0 || show[i] > now[i]) now[i] = show[i];
        for (int j = 0; j < BUCKETS; ++j)
            if (held[j][i] > show[i]) show[i] = held[j][i];
        if (i < EDGES && show[i] > busy) busy = show[i];
    }
    if (++tick >= BUCKET * BUCKETS) tick = 0;
    if (!count) {
        if (first) view[ZOOM] = BASE;
        move(ZOOM, BASE, BASE, 0), move(ACROSS, 0, 0, 0), move(UPWARD, 0, 0, 0);
        return;
    }
    /* Once it's moved off the game's camera it has to make room for all of them,
     * jumping or not. */
    all.at[LEFT] -= BODY * busy, all.at[RIGHT] += BODY * busy;
    if (head > all.at[TOP]) all.at[TOP] += (head - all.at[TOP]) * busy;
    for (int i = 0; i < EDGES; ++i) {
        float line = STAGE[i < BOTTOM ? OFFSET_X : OFFSET_Y] + STAGE[i == BOTTOM ? BLAST_BOTTOM : i == TOP ? BLAST_TOP : BLAST_LEFT + i];
        wide.at[i] = all.at[i] + (line + (i & 1 ? MARGIN : -MARGIN) - all.at[i]) * show[i];
    }
    float need = to_fit(&wide), players = to_fit(&all);
    if (need > MOST) need = MOST;
    /* A blast zone nobody's by anymore doesn't take it any further out. */
    if (!fresh && need > view[ZOOM] && !first) need = view[ZOOM];
    if (players > need) need = players > MOST ? MOST : players;
    to_zoom = fresh ? need : players > MOST ? MOST : players; /* Not what it's only holding. */
    if (show[EDGES] > need) need = show[EDGES];
    if (need < BASE) need = BASE;
    if (first) view[ZOOM] = need;
    move(ZOOM, need, BASE, 0);
    /* By how much is in view so far, so it doesn't move away from anyone faster
     * than it zooms out. They come before the blast zones. */
    for (int axis = 0; axis < 2; ++axis) {
        float zones = to_reach(&wide, axis, view[ZOOM], 0), to = to_reach(&all, axis, view[ZOOM], zones);
        if (first) view[axis] = to;
        move(axis, to, 0, to != zones);
    }
}

void recovery_zoom(COBJ *cobj) {
    float half = cobj->projection_param.perspective.fov * RADIANS * .5f, edge = sin(half) / cos(half);
    Vec3 eye, at;
    GetEye(cobj, &eye);
    GetInterest(cobj, &at);
    float fx = at.X - eye.X, fy = at.Y - eye.Y, fz = at.Z - eye.Z;
    float level = sqrtf(fx * fx + fz * fz), length = sqrtf(level * level + fy * fy);
    Vec3 ledges[2];
    if (level < 1) return;
    /* Anywhere else it stays put, at once: Onett's cars go by where this camera
     * is, and a match there can start with the last one's view still in memory. */
    if (CAMERA->mode != MODE_NORMAL || !stage_ledges(ledges)) {
        for (int i = 0; i < SPRINGS; ++i) view[i] = speed[i] = 0;
        cobj->projection_param.perspective.fov = 2 * atan2(edge * BASE, 1) / RADIANS;
        return;
    }
    cam.eye = eye;
    cam.ahead = (Vec3){ fx / length, fy / length, fz / length };
    cam.right = (Vec3){ -fz / level, 0, fx / level };
    cam.up = (Vec3){ -fx * fy / level / length, level / length, -fz * fy / level / length };
    cam.see[0] = edge * 16 / 9;
    cam.see[1] = edge;
    follow(ledges);
    Vec3 by = { cam.right.X * view[ACROSS] + cam.up.X * view[UPWARD], cam.up.Y * view[UPWARD],
                cam.right.Z * view[ACROSS] + cam.up.Z * view[UPWARD] };
    eye = (Vec3){ eye.X + by.X, eye.Y + by.Y, eye.Z + by.Z };
    at = (Vec3){ at.X + by.X, at.Y + by.Y, at.Z + by.Z };
    SetEye(cobj, &eye);
    SetInterest(cobj, &at);
    cobj->projection_param.perspective.fov = 2 * atan2(edge * view[ZOOM], 1) / RADIANS;
}
