/* Standalone Slippi NTSC 1.02 Widescreen 16:9 Recovery Zoom: the camera zoomed
 * out PERCENT (0, 10 or 20, from the build script), and further while anyone's offstage or high up, just enough to show
 * them and the blast zones by them: their side's, the bottom and the top.
 *
 * entry.S runs it where the game has just filled in the CObj it draws with, the
 * same place as that folder's zoom.S, so only the picture changes. Everything
 * else here is read: the game's own camera, the fighters and the stage. The
 * zoom moves from one drawn frame to the next in this code's own memory, which
 * nothing in a match reads. No Training Mode exports.
 *
 * It moves like a spring that never overshoots, so it speeds up and slows down
 * gradually, and stays as far out as it's had to go in the last HOLD frames.
 * What it wants goes up and down with every double jump and dip past the ledge,
 * and following that made it pump out and in: up to 5 times in one recovery. */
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
#define MOST_UP 2.8f    /* Fountain of Dreams' top blast zone takes the most. */
#define OFF_FULL 40.f   /* How far off the stage, or under it, it zooms all the way from. */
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
#define HEAD 26.f       /* Over a fighter's feet: what always shows of whoever's up high. */
#define MARGIN 6.f      /* How far past a blast zone it shows. */
#define HOLD 75         /* How many frames it stays out for once it wants less. */
#define PULL_OUT .1f    /* How hard the spring pulls: it's most of the way there in 4 over this many frames. */
#define PULL_IN .04f

static float zoom; /* 0 before the first frame. */
static float speed, held[HOLD]; /* How fast it's moving, and how far out it had to be in the last HOLD frames. */
static int next;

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

enum { DOWN = -1, SIDEWAYS, UP };

/* How far the camera would have to open up to show (x, y), sideways, down or up:
 * the tangent from the middle of the view, over the game's own (edge). The game
 * never rolls its camera, so its right is level. */
static float to_show(float x, float y, int way, float edge) {
    Vec3 eye = CAMERA->eye, at = CAMERA->interest;
    float fx = at.X - eye.X, fy = at.Y - eye.Y, fz = at.Z - eye.Z;
    float level = sqrtf(fx * fx + fz * fz), length = sqrtf(level * level + fy * fy);
    if (level < 1) return 0;
    x -= eye.X, y -= eye.Y;
    float ahead = (x * fx - eye.Z * fz) / level; /* Along the ground, */
    float depth = (ahead * level + y * fy) / length;
    if (depth < 1) return 0;
    if (way) return way * (y * level - ahead * fy) / length / depth / edge;
    float side = (-x * fz - eye.Z * fx) / level;
    return (side < 0 ? -side : side) / depth / (edge * 16 / 9);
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

static float wanted(float edge) {
    Vec3 ledges[2];
    float want = BASE;
    if (CAMERA->mode != MODE_NORMAL || !stage_ledges(ledges)) return want;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        /* Not a star KO, who's in the background, or anyone out of stocks, not
         * back yet or coming down on the platform, which starts at the top. */
        if (!ft || ft->state_id >= ASID_DEADUP && ft->state_id <= ASID_REBIRTHWAIT) continue;
        float x = ft->phys.pos.X, y = ft->phys.pos.Y;
        int right = x > (ledges[0].X + ledges[1].X) * .5f;
        float off = right ? x - ledges[1].X : ledges[0].X - x, under = ledges[right].Y - UNDER - y;
        float amount = ramp((off > under ? off : under) / OFF_FULL);
        float top = STAGE[OFFSET_Y] + STAGE[BLAST_TOP], peak = highest(ft);
        if (peak > top) peak = top;
        float from = HIGH_FROM - HIT_LOWER * ramp((ft->phys.kb_vel.Y - HIT_FROM) / HIT_FULL);
        float high = ramp((peak - top + TOP_FROM) / TOP_FULL), over = ramp((peak - ledges[right].Y - from) / HIGH_FULL);
        float up = BASE + (to_show(x, y + (peak - y) * SHARE + HEAD, UP, edge) - BASE) * over;
        if (high > 0) {
            float line = BASE + (to_show(x, top + MARGIN, UP, edge) - BASE) * high;
            if (line > up) up = line;
        }
        if (up > MOST_UP) up = MOST_UP;
        if (up > want) want = up;
        if (amount <= 0) continue;
        float line = STAGE[OFFSET_X] + (right ? STAGE[BLAST_RIGHT] + MARGIN : STAGE[BLAST_LEFT] - MARGIN);
        float show[2] = { to_show(line, y, SIDEWAYS, edge),
                          to_show(x, STAGE[OFFSET_Y] + STAGE[BLAST_BOTTOM] - MARGIN, DOWN, edge) };
        float much[2] = { amount, amount * ramp((ledges[right].Y + BOTTOM_FROM - y) / BOTTOM_FULL) };
        for (int i = 0; i < 2; ++i) {
            float need = show[i] > MOST ? MOST : show[i];
            need = BASE + (need - BASE) * much[i];
            if (need > want) want = need;
        }
    }
    return want;
}

void recovery_zoom(COBJ *cobj) {
    float half = cobj->projection_param.perspective.fov * RADIANS * .5f, edge = sin(half) / cos(half);
    float want = wanted(edge), most = want;
    if (zoom < BASE) {
        zoom = want;
        for (int i = 0; i < HOLD; ++i) held[i] = want;
    }
    /* No further than it got, since the camera catching up can cut what it wanted short. */
    held[next] = want < zoom ? want : zoom;
    next = next + 1 < HOLD ? next + 1 : 0;
    for (int i = 0; i < HOLD; ++i)
        if (held[i] > most) most = held[i];
    float pull = most > zoom ? PULL_OUT : PULL_IN;
    speed += pull * (pull * (most - zoom) - 2 * speed);
    zoom += speed;
    cobj->projection_param.perspective.fov = 2 * atan2(edge * zoom, 1) / RADIANS;
}
