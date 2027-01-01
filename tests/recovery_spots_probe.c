/* Recovery Sweetspots' drawing from the production src/recovery_spots.h, over
 * the real upb_guides.h: tests/test_recovery_spots.py loads each character's
 * grab box and special attributes from melee.iso and reads the vertices from
 * the GX FIFO writes. GFX_Start is recorded here. */
#include "../src/recovery_spots.h"
#ifndef offsetof
#define offsetof(type, member) __builtin_offsetof(type, member)
#endif

/* The game's math, closely enough. */
#define PROBE_PI 3.14159265f
float sqrtf(float value) {
    if (value <= 0) return 0;
    float root = value > 1 ? value : 1;
    for (int i = 0; i < 24; ++i) root = (root + value / root) / 2;
    return root;
}
float sin(float a) {
    while (a > PROBE_PI) a -= 2 * PROBE_PI;
    while (a < -PROBE_PI) a += 2 * PROBE_PI;
    if (a > PROBE_PI / 2) a = PROBE_PI - a;
    if (a < -PROBE_PI / 2) a = -PROBE_PI - a;
    float a2 = a * a;
    return a * (1.f - a2 / 6.f * (1.f - a2 / 20.f * (1.f - a2 / 42.f * (1.f - a2 / 72.f))));
}
float cos(float a) { return sin(a + PROBE_PI / 2); }
float atan2(float y, float x) {
    if (x == 0) return y < 0 ? -PROBE_PI / 2 : PROBE_PI / 2;
    float t = y / x;
    for (int i = 0; i < 2; ++i) t = t / (1.f + sqrtf(1.f + t * t));
    float t2 = t * t;
    return 4.f * t * (1.f - t2 * (1.f / 3.f - t2 * (.2f - t2 / 7.f)));
}

#define TEST_STARTS 64
static int test_starts, test_start[TEST_STARTS][4];
static EventVars test_event_vars;
static ftCommonData test_common;
static FighterData test_ft;
static unsigned test_attributes[27][256];
static float test_boxes[27][4]; /* The grab box's width, y offset and height, and the model's scale. */

static void TestGFXStart(u16 count, GFX_Params params) {
    if (test_starts < TEST_STARTS) {
        int *start = test_start[test_starts];
        start[0] = count;
        start[1] = params.shape;
        start[2] = params.size;
        start[3] = params.no_depth;
    }
    ++test_starts;
}
int TestInit(void) {
    test_event_vars.GFX_Start = TestGFXStart;
    event_vars = &test_event_vars;
    *stc_ftcommon = &test_common;
    test_common.x0 = test_common.x4 = .28f;
    return 1;
}
void *TestAttributes(int kind) { return test_attributes[kind]; }
void *TestBox(int kind) { return test_boxes[kind]; }
/* Every mark at a ledge 100 out on one side, in one of Recovery_Shades' or
 * without the dim marks and the X (plain). */
int TestDraw(int kind, int outward, int shades, int plain, int skip) {
    test_starts = 0;
    test_ft.kind = kind;
    if (kind >= 0 && kind < 27) {
        test_ft.special_attributes = test_attributes[kind];
        test_ft.coll_data.cliffgrab_width = test_boxes[kind][0];
        test_ft.coll_data.cliffgrab_y_offset = test_boxes[kind][1];
        test_ft.coll_data.cliffgrab_height = test_boxes[kind][2];
        test_ft.scale.Y = 1;
    }
    RecoverySpots_Draw(&test_ft, (Vec2) { 100.f * outward, 0 }, outward, &Recovery_Shades[shades], plain, skip);
    return test_starts;
}
/* The stage they're drawn on. */
static int test_stage_id = GRKINDEXT_FD;
int Stage_GetExternalID() { return test_stage_id; }
void TestStage(int id) { test_stage_id = id; }
/* The kill line, on a stage with these blast zones. */
static float test_blast[3];
float Stage_GetBlastzoneLeft() { return test_blast[0]; }
float Stage_GetBlastzoneRight() { return test_blast[1]; }
float Stage_GetBlastzoneBottom() { return test_blast[2]; }
int TestDrawKillLine(int kind, int shades, int left, int right, int bottom) {
    test_starts = 0;
    test_ft.kind = kind;
    test_blast[0] = left / 100.f, test_blast[1] = right / 100.f, test_blast[2] = bottom / 100.f;
    RecoverySpots_DrawKillLine(&test_ft, Recovery_Shades[shades].of[SPOT_UP_B]);
    return test_starts;
}
unsigned TestShade(int shades, int move) {
    GXColor c = Recovery_Shades[shades].of[move];
    return c.r << 24 | c.g << 16 | c.b << 8 | c.a;
}
int TestStart(int i, int what) { return i < TEST_STARTS ? test_start[i][what] : -1; }
/* Where RecoverySpots_Draw reads a fighter, for the Gecko code's test. */
int TestOffset(int what) {
    switch (what) {
        case 0: return offsetof(FighterData, special_attributes);
        case 1: return offsetof(FighterData, scale.Y);
        case 2: return offsetof(FighterData, coll_data.cliffgrab_width);
        case 3: return offsetof(FighterData, coll_data.cliffgrab_y_offset);
        case 4: return offsetof(FighterData, coll_data.cliffgrab_height);
        case 5: return offsetof(FighterData, kind);
    }
    return -1;
}
