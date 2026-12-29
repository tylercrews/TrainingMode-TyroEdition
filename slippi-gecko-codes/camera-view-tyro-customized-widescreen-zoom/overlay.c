/* Standalone Slippi NTSC 1.02 Camera View Tyro Customized Widescreen Zoom, with Slippi's Widescreen 16:9: the
 * game's own camera, zoomed out PERCENT (0, 10 or 20, from the build script), except:
 *
 * - On the ledge, or just off it: out to a little past where that character can double
 *   jump back to it from, with the stage's floor as high on the screen as it was, so
 *   it's the space over the stage that opens up and what's on it stays level. When
 *   the game's camera was in close it stays about that close at first, and eases out.
 * - Further off the stage, or deep under the ledge: out to the bottom corner of the
 *   blast zone on their side, and no further. Only that moves the floor up.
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
 * game's own, goes from 0 to 1 and back, and both are smoothed.
 *
 * It's drawn from straight in front and further back, through the game's own lens. When
 * someone's offstage the game's camera comes in close and turns to the side, and zooming
 * out from there by widening the lens stretched the picture and put the blast zone at a
 * slant. */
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
#define MOST 170.f      /* The most it ever shows over and under its middle, in the stage's units. */
#define TILT .12f       /* It looks straight ahead, not turned to the side as the game's does, and down by this much
                         * for each unit back: enough not to look at the stage from under it, and no more, since
                         * that makes the blast zone's sides lean. */
#define PAST_LINE 18.f  /* How far past the double jump line it shows to the side of the ledge. */
#define LEDGE_VIEW 78.f /* How much it shows over and under its middle around the ledge, */
#define CLOSE_GROW 1.3f /* but at first only this much more than the game's did, so a fight at the ledge isn't */
#define CLOSE_VIEW 42.f /* pulled away from, and at least this. */
#define CLOSE_SIDE .4f  /* This much of what's to the side of the ledge shows then. */
#define OPEN_WAIT 45.f  /* It opens up all the way if someone's still off after this many frames, */
#define OPEN_TIME 120.f /* over this many, */
#define OPEN_FROM 28.f  /* or when they're this far off the ledge, */
#define OPEN_FULL 35.f  /* and this much further off it's all the way. */
#define OPEN_HIT 1.5f   /* Anyone hit off harder than this counts as further off already: where the knockback */
#define OPEN_AHEAD 25.f /* over that takes them in this many frames. Weaker ones often only go to the ledge. */
#define FLOOR_LOW -.42f /* with the stage's floor as high on the screen as it was on the stage, from this */
#define FLOOR_HIGH -.3f /* to this (-1 is the bottom, 1 the top), so what's on the stage stays level. */
#define FLOOR_FAR .2f   /* For someone further off it goes up to here, to show what's under it, */
#define FAR_VIEW 108.f  /* or higher where the blast zone's so low that it'd show more than this over and under its middle. */
#define OVER_TOP 10.f   /* How far over the top platform it shows, so the stage above the ledge is always in view too, */
#define ONTO 12.f       /* and how far past the ledge someone has to be for all of that. */
#define FAR_FROM .7f    /* From this much of that distance off the ledge on it opens up to the corner, */
#define FAR_FULL 35.f   /* and this much further off it's all the way. */
#define DEEP_FROM 25.f  /* From this far under the ledge on it does too, or the percents would cover them, */
#define DEEP_FULL 50.f  /* and this much lower it's all the way. */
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
static float level;     /* How high on the screen the stage's floor was in the game's view, before it left that. */
static float close;     /* How much it showed over and under its middle around the ledge at first, */
static float open;      /* and how long someone's been off, in frames, for it to open up from that. */
static int wait;        /* How much longer it stays. */
static int started;     /* Whether any of that's from the frame before. */

/* How far under the ledge each character can double jump back to it from, by
 * internal kind (recovery_spots.h's double jump lines, rounded up). */
static const u8 double_jump_line[FTKIND_ROY + 1] = {
    45, 54, 44, 47, 37, 45, 40, 56, 65, 56, 48, 48, 43, 39,
    70, 35, 79, 51, 46, 32, 41, 45, 56, 36, 45, 39, 43,
};

static float ramp(float at) { return at <= 0 ? 0 : at >= 1 ? 1 : at * at * (3 - 2 * at); }

/* Both ledges of a legal stage (player_overlays_game.c's LegalLedges), and how high its
 * top platform is, or where Battlefield's would be on the two without one. 0 anywhere else. */
static int stage_ledges(Vec3 ledges[2]) {
    static const u8 lines[][4] = { /* The stage, its ledges' line IDs, and that height. */
        { GRKINDEXT_IZUMI, 0x03, 0x07, 43 }, { GRKINDEXT_PSTAD, 0x33, 0x36, 55 }, { GRKINDEXT_STORY, 0x02, 0x06, 42 },
        { GRKINDEXT_OLDPU, 0x03, 0x05, 52 }, { GRKINDEXT_BATTLE, 0x00, 0x05, 55 }, { GRKINDEXT_FD, 0x00, 0x02, 55 },
    };
    int stage = StageID();
    for (int i = 0; i < countof(lines); ++i) {
        if (lines[i][0] != stage) continue;
        LineLeft(lines[i][1], &ledges[0]);
        LineRight(lines[i][2], &ledges[1]);
        return lines[i][3];
    }
    return 0;
}

/* Which way its own view faces, and how much it sees at a distance of 1, across and up. */
static struct { Vec3 axes[2], ahead; float see[2]; } cam;

static float dot(const Vec3 *a, const Vec3 *b) { return a->X * b->X + a->Y * b->Y + a->Z * b->Z; }

/* What a box where the players are takes on an axis (across, or up). A camera that's
 * back at a distance along ahead has it in view from *high + see * back to *low - see * back. */
static void sides(const Box *box, int axis, float *low, float *high) {
    *low = 100000, *high = -100000;
    for (int i = 0; i < 4; ++i) {
        Vec3 at = { box->at[LEFT + (i & 1)], box->at[BOTTOM + (i >> 1)], 0 };
        float over = dot(&at, &cam.axes[axis]), away = dot(&at, &cam.ahead) * cam.see[axis];
        if (axis ? i >> 1 : i & 1) {
            if (over - away > *high) *high = over - away;
        } else if (over + away < *low) *low = over + away;
    }
}

/* Where the camera goes on an axis: no further from where it is than it takes to have
 * a box in view, and not showing past the edges of a bigger one, where that's possible. */
static float place(const Box *box, const Box *most, int axis, float at, float back) {
    float low, high, see = cam.see[axis] * back;
    sides(most, axis, &low, &high);
    low -= see, high += see;
    if (low > high) at = (low + high) * .5f; /* It all fits. */
    else if (at < low) at = low;
    else if (at > high) at = high;
    sides(box, axis, &low, &high);
    low -= see, high += see;
    if (high > low) return (low + high) * .5f;
    return at > low ? low : at < high ? high : at;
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
 * the view goes by. floor is how high on the screen the stage's goes, and off how much that counts. */
static float look(const Vec3 ledges[2], float stage, float height, Box *box, Box *limit, float *rush, float *floor_at, float *off) {
    float much = 0, *zone = limit->at, lowest = stage;
    for (int i = 0; i < EDGES; ++i) {
        zone[i] = STAGE[i < BOTTOM ? OFFSET_X : OFFSET_Y] + (i & 1 ? MARGIN : -MARGIN)
                + STAGE[i == BOTTOM ? BLAST_BOTTOM : i == TOP ? BLAST_TOP : BLAST_LEFT + i];
        box->at[i] = i & 1 ? -10000 : 10000;
    }
    float opened = ramp((open - OPEN_WAIT) / OPEN_TIME), off_by = 0;
    float furthest = (stage - zone[BOTTOM]) / FAR_VIEW - 1;
    if (furthest < FLOOR_FAR) furthest = FLOOR_FAR;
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
            float distance = hold ? 0 : sqrtf(past * past + under * under), far = ramp((distance - around * FAR_FROM) / FAR_FULL);
            float out = (ft->phys.kb_vel.X * side - OPEN_HIT) * OPEN_AHEAD;
            if (out > 0 && !hold) distance += out;
            if (distance > off_by) off_by = distance;
            float deep = hold ? 0 : ramp((under - DEEP_FROM) / DEEP_FULL);
            if (deep > far) far = deep;
            show(box, right, mix(ledges[right].X + around * mix(CLOSE_SIDE, 1, opened) * side, zone[right], far));
            float low = ramp((floor + LOW_FROM - y) / LOW_FULL), at = mix(level, furthest, far * low);
            float bottom = mix(stage - mix(close, LEDGE_VIEW, opened) * (1 + level), zone[BOTTOM], far * low);
            show(box, BOTTOM, bottom);
            if (bottom < lowest) lowest = bottom;
            show(box, TOP, mix(stage, height + OVER_TOP, opened));
            if (at > *floor_at) *floor_at = at;
            if (near > *off) *off = near;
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
    /* Once it's opened up it stays that way until they're back, on the ledge too. */
    if (*off > 0) {
        float least = OPEN_WAIT + OPEN_TIME * (off_by - OPEN_FROM) / OPEN_FULL;
        open = open + 1 > least ? open + 1 : least;
        if (open > OPEN_WAIT + OPEN_TIME) open = OPEN_WAIT + OPEN_TIME;
    } else if (open > 0) open -= 2;
    /* As much over the floor as keeps it there, for what shows under it. Not for where someone's falling to,
     * which changes all at once. */
    if (*off > 0) show(box, TOP, stage + (stage - lowest) * (1 - *floor_at) / (1 + *floor_at));
    zone[BOTTOM] = mix(box->at[BOTTOM], zone[BOTTOM], *off);
    return much;
}

/* Moves the view, a drawn frame's worth. own is the game's, as view is. edge is how much the
 * lens sees up and down at a distance of 1. It never gets wider: up close, that bends the picture. */
static void follow(const Vec3 ledges[2], float height, const float own[3], float edge) {
    Box box, limit;
    float rush = 0, off = 0, stage = ledges[0].Y < ledges[1].Y ? ledges[0].Y : ledges[1].Y, to[3] = { own[0], own[1], own[2] };
    if (!started || amount.at < .001f) {
        level = (stage - own[1]) / own[2];
        level = level < FLOOR_LOW ? FLOOR_LOW : level > FLOOR_HIGH ? FLOOR_HIGH : level;
        close = own[2] * CLOSE_GROW;
        close = close < CLOSE_VIEW ? CLOSE_VIEW : close > LEDGE_VIEW ? LEDGE_VIEW : close;
        open = 0;
    }
    float floor_at = level, much = look(ledges, stage, height, &box, &limit, &rush, &floor_at, &off);
    if (much > 0) {
        Vec3 middle = { own[0], own[1], 0 }, eye;
        float at[2], here = dot(&middle, &cam.ahead), back = here - own[2] / edge, low, high;
        for (int axis = 0; axis < 2; ++axis) {
            sides(&box, axis, &low, &high);
            float most = (low - high) * .5f / cam.see[axis];
            if (most < back) back = most;
        }
        if (back < here - MOST / edge) back = here - MOST / edge;
        /* It's over the floor by as much as puts that where it goes, or as near as it can be to the game's. */
        float up = stage * cam.axes[1].Y - floor_at * cam.see[1] * (stage * cam.ahead.Y - back);
        for (int axis = 0; axis < 2; ++axis) {
            at[axis] = dot(&middle, &cam.axes[axis]);
            at[axis] = place(&box, &limit, axis, axis ? mix(at[1], up, off) : at[0], back);
        }
        eye.X = cam.axes[0].X * at[0] + cam.axes[1].X * at[1] + cam.ahead.X * back;
        eye.Y = cam.axes[0].Y * at[0] + cam.axes[1].Y * at[1] + cam.ahead.Y * back;
        eye.Z = cam.axes[0].Z * at[0] + cam.axes[1].Z * at[1] + cam.ahead.Z * back;
        float away = -eye.Z / cam.ahead.Z;
        to[0] = eye.X + cam.ahead.X * away, to[1] = eye.Y + cam.ahead.Y * away, to[2] = away * edge;
    }
    if (!started) amount.at = amount.speed = wait = 0;
    if (much >= amount.at) wait = HOLD;
    else if (wait) --wait, much = amount.at;
    if (amount.at < .001f)
        for (int i = 0; i < 3; ++i) view[i].at = to[i] = own[i], view[i].speed = 0;
    for (int i = 0; i < 3; ++i) pull(&view[i], to[i], PULL + RUSH * rush);
    pull(&amount, much, much > amount.at ? PULL_OUT + RUSH * rush : PULL_IN);
    if (amount.at < 0) amount.at = amount.speed = 0;
    if (amount.at > 1) amount.at = 1, amount.speed = 0;
    started = 1;
}

/* still: drawing the same frame again, as Fountain of Dreams does for its
 * reflection, so nothing moves. */
void custom_zoom(COBJ *cobj, int still) {
    float half = cobj->projection_param.perspective.fov * RADIANS * .5f, edge = sin(half) / cos(half) * BASE;
    Vec3 eye, at, ledges[2];
    GetEye(cobj, &eye);
    GetInterest(cobj, &at);
    float ahead = at.Z - eye.Z;
    int height = ahead > -1 || eye.Z < 1 || CAMERA->mode != MODE_NORMAL ? 0 : stage_ledges(ledges);
    /* Anywhere else it stays put, at once: Onett's cars go by where this camera
     * is, and a match there can start with the last one's view still in memory. */
    if (!height) {
        started = 0;
    } else {
        /* How far over and up the game's is for each unit back, from where it looks, where the players are. */
        float turn = (at.X - eye.X) / ahead, tilt = (at.Y - eye.Y) / ahead;
        float own[3] = { eye.X - turn * eye.Z, eye.Y - tilt * eye.Z, edge * eye.Z * sqrtf(1 + turn * turn + tilt * tilt) };
        float length = sqrtf(1 + TILT * TILT);
        cam.ahead = (Vec3){ 0, -TILT / length, -1 / length };
        cam.axes[0] = (Vec3){ 1, 0, 0 };
        cam.axes[1] = (Vec3){ 0, 1 / length, -TILT / length };
        cam.see[0] = edge * cobj->projection_param.perspective.aspect; /* 16:9 with the widescreen code. */
        cam.see[1] = edge;
        if (!still || !started) follow(ledges, height, own, edge);
        if (amount.at > 0) {
            for (int i = 0; i < 3; ++i) own[i] = mix(own[i], view[i].at, amount.at);
            turn = mix(turn, 0, amount.at), tilt = mix(tilt, TILT, amount.at);
            at = (Vec3){ own[0], own[1], 0 };
            eye.Z = own[2] / edge / sqrtf(1 + turn * turn + tilt * tilt);
            eye.X = own[0] + turn * eye.Z, eye.Y = own[1] + tilt * eye.Z;
            SetEye(cobj, &eye);
            SetInterest(cobj, &at);
        }
    }
    cobj->projection_param.perspective.fov = 2 * atan2(edge, 1) / RADIANS;
}
