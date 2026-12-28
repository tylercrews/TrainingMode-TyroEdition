/* Standalone Slippi NTSC 1.02 Widescreen 16:9 Recovery Zoom: the camera zoomed
 * out 35% as in ../widescreen-zoomed-out, and further while anyone's offstage,
 * just enough to show the blast zone on their side and the one under them.
 *
 * entry.S runs it where the game has just filled in the CObj it draws with, the
 * same place as that folder's zoom.S, so only the picture changes. Everything
 * else here is read: the game's own camera, the fighters and the stage. The
 * zoom eases from one drawn frame to the next in this code's own memory, which
 * nothing in a match reads. No Training Mode exports. */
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
enum { OFFSET_X = 4, OFFSET_Y = 5, BLAST_LEFT = 29, BLAST_RIGHT = 30, BLAST_BOTTOM = 32 };
#define MODE_NORMAL 0

/* How much is in view, in multiples of the game's own camera. */
#define BASE 1.35f
#define MOST 2.2f
#define OFF_FULL 40.f   /* How far off the stage, or under it, it zooms all the way from. */
#define UNDER 10.f      /* Below the ledge by this much counts as under the stage. */
#define BOTTOM_FROM 40.f /* From this far over the ledge on down it starts to show the bottom one, */
#define BOTTOM_FULL 50.f /* and this much lower it shows all the way. */
#define MARGIN 6.f      /* How far past a blast zone it shows. */
#define EASE_OUT .06f   /* How much of the way it goes each frame. */
#define EASE_IN .03f

static float zoom; /* 0 before the first frame. */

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

/* How far the camera would have to open up to show (x, y), sideways or down:
 * the tangent from the middle of the view, over the game's own (edge). The game
 * never rolls its camera, so its right is level. */
static float to_show(float x, float y, int down, float edge) {
    Vec3 eye = CAMERA->eye, at = CAMERA->interest;
    float fx = at.X - eye.X, fy = at.Y - eye.Y, fz = at.Z - eye.Z;
    float level = sqrtf(fx * fx + fz * fz), length = sqrtf(level * level + fy * fy);
    if (level < 1) return 0;
    x -= eye.X, y -= eye.Y;
    float ahead = (x * fx - eye.Z * fz) / level; /* Along the ground, */
    float depth = (ahead * level + y * fy) / length;
    if (depth < 1) return 0;
    if (down) return (ahead * fy - y * level) / length / depth / edge;
    float side = (-x * fz - eye.Z * fx) / level;
    return (side < 0 ? -side : side) / depth / (edge * 16 / 9);
}

static float wanted(float edge) {
    Vec3 ledges[2];
    float want = BASE;
    if (CAMERA->mode != MODE_NORMAL || !stage_ledges(ledges)) return want;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        /* Asleep is out of stocks or not back yet, wherever they were KO'd. */
        if (!ft || ft->state_id == ASID_SLEEP) continue;
        float x = ft->phys.pos.X, y = ft->phys.pos.Y;
        int right = x > (ledges[0].X + ledges[1].X) * .5f;
        float off = right ? x - ledges[1].X : ledges[0].X - x, under = ledges[right].Y - UNDER - y;
        float amount = ramp((off > under ? off : under) / OFF_FULL);
        if (amount <= 0) continue;
        float line = STAGE[OFFSET_X] + (right ? STAGE[BLAST_RIGHT] + MARGIN : STAGE[BLAST_LEFT] - MARGIN);
        float show[2] = { to_show(line, y, 0, edge), to_show(x, STAGE[OFFSET_Y] + STAGE[BLAST_BOTTOM] - MARGIN, 1, edge) };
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
    float want = wanted(edge);
    if (zoom < BASE) zoom = want;
    zoom += (want - zoom) * (want > zoom ? EASE_OUT : EASE_IN);
    cobj->projection_param.perspective.fov = 2 * atan2(edge * zoom, 1) / RADIANS;
}
