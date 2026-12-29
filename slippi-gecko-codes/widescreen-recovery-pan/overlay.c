/* Standalone Slippi NTSC 1.02 Widescreen 16:9 Recovery Pan: the camera zoomed
 * out PERCENT (0, 10 or 20, from the build script), and opened up further on the
 * side someone's on while they're offstage or high up.
 *
 * entry.S runs it where the game has just filled in the CObj it draws with, the
 * same place as ../widescreen-zoomed-out/zoom.S, so only the picture changes. Everything
 * else here is read: the game's own camera, the fighters and the stage. The
 * view moves from one drawn frame to the next in this code's own memory, which
 * nothing in a match reads. No Training Mode exports.
 *
 * It works out how much further than the game's own view each edge of the screen
 * should reach, never less than it does. Then it zooms out just enough for that
 * and slides over just enough, so when one side opens up the other side's edge stays
 * where the game has it. That takes half the zoom of opening up both sides, as
 * Recovery Zoom (../widescreen-recovery-zoom) does, and still feels like the
 * game's camera zooming out, since it never slides without zooming and never
 * loses anything the game shows. Following whoever's out there by sliding
 * instead felt like leaping left and right. */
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
/* How much further than the game's an edge reaches, in multiples of half its view. */
#define MOST_LINE .9f   /* The most it opens up for a side's blast zone, */
#define MOST_UNDER .6f  /* the bottom one, */
#define MOST_BODY 2.4f  /* and to have someone in view. */
#define OFF_FULL 90.f   /* How far past the ledge it's all the way open. */
#define UNDER_FULL 90.f /* How far under the ledge it's all the way open at the bottom. */
#define TOP_FROM 90.f   /* From this far under the top blast zone on up it starts to show it, */
#define TOP_FULL 60.f   /* and this much higher it shows all the way. */
#define HIGH_FROM 70.f  /* From this far over the ledge on up it keeps a fighter in view, so that */
#define HIGH_FULL 30.f  /* jumps from the ground don't move it, and this much higher all of them. */
#define HIT_LOWER 45.f  /* That starts this much lower for someone hit upward, whom the camera's too slow */
#define HIT_FROM 2.f    /* to follow: from this much knockback up, */
#define HIT_FULL 2.f    /* and this much more for all of it. */
#define AHEAD 24        /* Someone hit upward counts from as high as they'll be within this many frames, */
#define SHARE .8f       /* The camera follows them up too, so it only makes room for this much of that. */
#define KB_DECAY .051f  /* Knockback loses this a frame. */
#define SOON 14.f       /* Someone moving away offstage counts from where they'll be in this many frames, */
#define SOON_MOST 25.f  /* this far at most. */
#define HEAD 26.f       /* Over a fighter's feet, under them and to each side: what always shows of them. */
#define FEET 12.f
#define BODY 16.f
#define MARGIN 10.f     /* How far past a blast zone it shows. */
#define HOLD 15         /* An edge stays as far out as it's had to be in the last HOLD * HOLDS frames, */
#define HOLDS 3         /* since what's wanted goes up and down with every double jump. */
#define GIVE 8.f        /* When the game's view grows, an edge this much further than it gives up half as much. */
#define HOLDS_BACK 1    /* With everyone back over the stage it's this many HOLDs. */
#define PULL_OUT .14f   /* How hard the springs pull: they're most of the way there in 4 over this many frames. */
#define BLEND .4f       /* How gently the zoom goes from fitting one way to fitting the other. */
#define START .5f       /* The most an edge speeds up in a frame, so a sudden drop doesn't jolt it. */
#define PULL_IN .04f
#define PULL_BACK .08f /* In, once everyone's back over the stage. */

enum { LEFT, RIGHT, BOTTOM, TOP, EDGES };

/* How much further than the game's each one reaches where the players are, in
 * the stage's units; how far it had to in each of the last HOLDs, and where that
 * put it, outward from the stage's middle; and where the game's was last frame. */
static struct { float at, speed, held[HOLDS], place[HOLDS], was; } edges[EDGES];
static int started;     /* Whether any of that's from the frame before. */
static int frame;       /* Within the HOLD the newest held is for. */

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
static struct { Vec3 eye, ahead, right, up; float see[2], half[2]; } cam; /* half: its view where the players are. */

static float dot(const Vec3 *a, const Vec3 *b) { return a->X * b->X + a->Y * b->Y + a->Z * b->Z; }

/* How much further than the game's own view an edge has to reach to show (x, y). */
static float to_show(int edge, float x, float y) {
    Vec3 to = { x - cam.eye.X, y - cam.eye.Y, -cam.eye.Z };
    int up = edge >= BOTTOM;
    float away = dot(&to, &cam.ahead) * cam.see[up], over = dot(&to, up ? &cam.up : &cam.right);
    if (away < 1) return 0;
    return (edge & 1 ? over : -over) / away - 1;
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

/* The larger of the two, and a bit more when they're close, so going from one to
 * the other doesn't jolt. With either at 0 it's exactly the other. */
static float larger(float a, float b) { return (a + b + sqrtf((a - b) * (a - b) + BLEND * a * b)) * .5f; }

static void most(float *want, float need) { if (need > *want) *want = need; }

/* How much further each edge should reach, and whether anyone's off the stage. */
static int look(const Vec3 ledges[2], float want[EDGES]) {
    int anyone = 0;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        /* Not a star KO, who's in the background, or anyone out of stocks, not
         * back yet or coming down on the platform, which starts at the top. */
        if (!ft || ft->state_id >= ASID_DEADDOWN && ft->state_id <= ASID_REBIRTHWAIT) continue;
        float x = ft->phys.pos.X, y = ft->phys.pos.Y, line[EDGES];
        for (int i = 0; i < EDGES; ++i)
            line[i] = STAGE[i < BOTTOM ? OFFSET_X : OFFSET_Y] + (i & 1 ? MARGIN : -MARGIN)
                    + STAGE[i == BOTTOM ? BLAST_BOTTOM : i == TOP ? BLAST_TOP : BLAST_LEFT + i];
        int right = x > (ledges[0].X + ledges[1].X) * .5f, side = right * 2 - 1;
        float past = (x - ledges[right].X) * side, floor = ledges[right].Y;
        if (past > 0 || y < floor - 10) {
            /* Where they're headed, since the view opens gently: out or down, no further than the blast zone. */
            float out = (ft->phys.self_vel.X + ft->phys.kb_vel.X) * side, fall = ft->phys.self_vel.Y + ft->phys.kb_vel.Y;
            out = out < 0 ? 0 : out * SOON > SOON_MOST ? SOON_MOST : out * SOON;
            fall = fall > 0 || past <= 0 ? 0 : -fall * SOON > SOON_MOST ? SOON_MOST : -fall * SOON;
            float soon = x + out * side, low = y - fall;
            float off = ramp((past > 0 ? past : 0) / OFF_FULL), under = ramp((floor - y) / UNDER_FULL);
            soon += BODY * side, low -= FEET;
            if ((line[right] - soon) * side < 0) soon = line[right];
            if (low < line[BOTTOM]) low = line[BOTTOM];
            float near = ramp((past > 0 ? past : 0) / 15.f), deep = ramp((floor - y) / 20.f);
            float body = to_show(right, soon, y), zone = to_show(right, line[right], y);
            most(&want[right], (body > MOST_BODY ? MOST_BODY : body) * near);
            most(&want[right], (zone > MOST_LINE ? MOST_LINE : zone) * off);
            body = to_show(BOTTOM, x, low), zone = to_show(BOTTOM, x, line[BOTTOM]);
            most(&want[BOTTOM], (body > MOST_BODY ? MOST_BODY : body) * deep);
            most(&want[BOTTOM], (zone > MOST_UNDER ? MOST_UNDER : zone) * under);
            anyone = 1;
        }
        float peak = highest(ft), from = HIGH_FROM - HIT_LOWER * ramp((ft->phys.kb_vel.Y - HIT_FROM) / HIT_FULL);
        if (peak > line[TOP]) peak = line[TOP];
        float over = ramp((peak - floor - from) / HIGH_FULL), high = ramp((peak - line[TOP] + TOP_FROM) / TOP_FULL);
        float body = to_show(TOP, x, y + (peak - y) * SHARE + HEAD), zone = to_show(TOP, x, line[TOP]);
        most(&want[TOP], (body > MOST_BODY ? MOST_BODY : body) * over);
        most(&want[TOP], (zone > MOST_BODY ? MOST_BODY : zone) * high);
        if (over > 0) anyone = 1;
    }
    return anyone;
}

/* Moves the edges, a drawn frame's worth. */
static void follow(const Vec3 ledges[2]) {
    float want[EDGES] = { 0, 0, 0, 0 }, away = -cam.eye.Z / cam.ahead.Z;
    float middle[2] = { cam.eye.X + cam.ahead.X * away, cam.eye.Y + cam.ahead.Y * away };
    int out = look(ledges, want), holds = out ? HOLDS : HOLDS_BACK, next = !started || ++frame >= HOLD;
    if (next) frame = 0;
    for (int i = 0; i < EDGES; ++i) {
        float half = cam.half[i >> 1], here = (i & 1 ? middle[i >> 1] : -middle[i >> 1]) + half;
        float need = want[i] * half, to = need;
        if (!started) {
            edges[i].at = edges[i].speed = 0;
            for (int j = 0; j < HOLDS; ++j) edges[i].held[j] = 0;
        } else if (here > edges[i].was) {
            /* The game's view grew toward this edge, which stays put instead of being pushed out with it. */
            edges[i].at -= (here - edges[i].was) * edges[i].at / (edges[i].at + GIVE);
        }
        edges[i].was = here;
        if (next) {
            for (int j = HOLDS - 1; j > 0; --j) edges[i].held[j] = edges[i].held[j - 1], edges[i].place[j] = edges[i].place[j - 1];
            edges[i].held[0] = 0, edges[i].place[0] = here;
        }
        /* No further than it got, since the camera catching up can cut what it wanted short. */
        float got = need < edges[i].at ? need : edges[i].at;
        if (got > edges[i].held[0]) edges[i].held[0] = got, edges[i].place[0] = here + got;
        for (int j = 0; j < holds; ++j) {
            float still = edges[i].place[j] - here;
            most(&to, still < edges[i].held[j] ? still : edges[i].held[j]);
        }
        float by = to > edges[i].at ? PULL_OUT : out ? PULL_IN : PULL_BACK;
        float more = by * (by * (to - edges[i].at) - 2 * edges[i].speed);
        edges[i].speed += more > START ? START : more;
        edges[i].at += edges[i].speed;
        if (edges[i].at < 0) edges[i].at = edges[i].speed = 0;
    }
    started = 1;
}

/* still: drawing the same frame again, as Fountain of Dreams does for its
 * reflection, so nothing moves. */
void recovery_pan(COBJ *cobj, int still) {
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
        cam.see[0] = edge * 16 / 9;
        cam.see[1] = edge;
        for (int axis = 0; axis < 2; ++axis) cam.half[axis] = cam.see[axis] * -eye.Z / cam.ahead.Z;
        if (!still || !started) follow(ledges);
        float move[2];
        zoom = 1 + larger(BASE - 1, larger((edges[LEFT].at + edges[RIGHT].at) * .5f / cam.half[0],
                                           (edges[BOTTOM].at + edges[TOP].at) * .5f / cam.half[1]));
        for (int axis = 0; axis < 2; ++axis) {
            float more = (zoom - 1) * cam.half[axis], least = edges[axis * 2 + 1].at - more, furthest = more - edges[axis * 2].at;
            move[axis] = least > 0 ? least : furthest < 0 ? furthest : 0;
        }
        if (move[0] || move[1]) {
            Vec3 by = { cam.right.X * move[0] + cam.up.X * move[1], cam.up.Y * move[1],
                        cam.right.Z * move[0] + cam.up.Z * move[1] };
            eye = (Vec3){ eye.X + by.X, eye.Y + by.Y, eye.Z + by.Z };
            at = (Vec3){ at.X + by.X, at.Y + by.Y, at.Z + by.Z };
            SetEye(cobj, &eye);
            SetInterest(cobj, &at);
        }
    }
    cobj->projection_param.perspective.fov = 2 * atan2(edge * zoom, 1) / RADIANS;
}
