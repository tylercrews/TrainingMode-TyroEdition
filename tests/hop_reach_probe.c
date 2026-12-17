/* The Hop Peak Lines' reach and where they go, from the production
 * src/hop_reach.h. The fighter (with its attributes), the stage's collision
 * lines (through the game's own collision pointers) and the stage's ID are
 * fixtures; tests/test_hop_reach.py drives it. GFX_Start is recorded here, and
 * the test reads the vertices from the GX FIFO writes. Floats cross as their
 * bits. */
#include "../src/hop_reach.h"

/* The game's sqrtf, closely enough. */
float sqrtf(float value) {
    if (value <= 0) return 0;
    float root = value > 1 ? value : 1;
    for (int i = 0; i < 24; ++i) root = (root + value / root) / 2;
    return root;
}

#define TEST_LINES 200
static CollDataStage test_stage;
static CollLine test_lines[TEST_LINES];
static CollLineDesc test_descs[TEST_LINES];
static CollVert test_verts[TEST_LINES * 2];
static u8 test_enabled[TEST_LINES];
static int test_stage_id;
static EventVars test_event_vars;
static FighterData test_ft;
static HopLines test_work;
static int test_starts, test_start[4]; /* GFX_Start calls, and the last one's count, shape, size and no_depth. */

static float test_float(uint32_t bits) {
    union { uint32_t u; float f; } v = {bits};
    return v.f;
}
static uint32_t test_bits(float value) {
    union { float f; uint32_t u; } v = {value};
    return v.u;
}
static void TestClear(void *at, unsigned size) {
    for (unsigned i = 0; i < size; ++i) ((volatile unsigned char *)at)[i] = 0;
}

int Stage_GetExternalID(void) { return test_stage_id; }
static float test_blast[2] = {-240, 240};
float Stage_GetBlastzoneLeft(void) { return test_blast[0]; }
float Stage_GetBlastzoneRight(void) { return test_blast[1]; }
int GrColl_CheckIfLineEnabled(int line) { return line >= 0 && line < TEST_LINES && test_enabled[line]; }
static void TestGFXStart(u16 count, GFX_Params params) {
    ++test_starts;
    test_start[0] = count;
    test_start[1] = params.shape;
    test_start[2] = params.size;
    test_start[3] = params.no_depth;
}

int TestInit(void) {
    TestClear(&test_stage, sizeof(test_stage));
    TestClear(test_lines, sizeof(test_lines));
    TestClear(test_descs, sizeof(test_descs));
    TestClear(test_verts, sizeof(test_verts));
    TestClear(test_enabled, sizeof(test_enabled));
    TestClear(&test_ft, sizeof(test_ft));
    TestClear(&test_event_vars, sizeof(test_event_vars));
    test_event_vars.GFX_Start = TestGFXStart;
    event_vars = &test_event_vars;
    test_stage.lines = test_descs;
    for (int i = 0; i < TEST_LINES; ++i) test_lines[i].desc = &test_descs[i];
    *stc_colldata = &test_stage;
    *stc_collline = test_lines;
    *stc_collvert = test_verts;
    test_stage_id = GRKINDEXT_BATTLE;
    return 1;
}
/* The stage's ID and how many lines it has. */
void TestStage(int id, int count) {
    test_stage_id = id;
    test_stage.line_num = count;
    test_stage.vert_num = count * 2;
}
/* Line i from (x0, y0) to (x1, y1), with vertices 2i and 2i + 1. how's low
 * byte is CollLineDesc byte 0xD (0x01 floor, 0x02 ceiling, 0x04 right wall,
 * 0x08 left wall, 0x10 disabled); 0x100, a platform (byte 0xE bit 0); 0x200,
 * GrColl_CheckIfLineEnabled says no. */
void TestLine(int i, uint32_t x0, uint32_t y0, uint32_t x1, uint32_t y1, int how) {
    CollLineDesc *d = &test_descs[i];
    TestClear(d, sizeof(*d));
    d->vert_prev = i * 2;
    d->vert_next = i * 2 + 1;
    d->line_prev = d->line_next = -1;
    ((u8 *)d)[0xD] = how;
    ((u8 *)d)[0xE] = how >> 8 & 1;
    test_enabled[i] = !(how >> 9 & 1);
    test_verts[i * 2].pos_curr = (Vec2){test_float(x0), test_float(y0)};
    test_verts[i * 2 + 1].pos_curr = (Vec2){test_float(x1), test_float(y1)};
}
/* The fighter's kind, and one of its common attributes, by its index from
 * walk_initial_velocity (threat_ranges.py's ATTRS). */
void TestFighter(int kind) { test_ft.kind = kind; }
void TestAttr(int index, uint32_t value) { ((uint32_t *)&test_ft.attr)[index] = value; }
uint32_t TestReach(uint32_t velocity) { return test_bits(HopReach(&test_ft, test_float(velocity))); }
/* HopLines_Find for two hops, heights sh and fh and reaches rsh and rfh;
 * returns how many lines. */
int TestFind(uint32_t sh, uint32_t fh, uint32_t rsh, uint32_t rfh) {
    float heights[2] = {test_float(sh), test_float(fh)}, reaches[2] = {test_float(rsh), test_float(rfh)};
    HopLines_Find(&test_work, heights, reaches, 2);
    return test_work.lines;
}
/* The last TestFind's work: 0, how many solid lines; 1, pieces; 2, floors; 3,
 * lines; 4, points; 5, floor i's point count; 6, its shade; 7, line i's point
 * count; 8, its shade; 9, its hop; 10 and 11, floor i's point n's x and y; 12
 * and 13, line i's. */
uint32_t TestWork(int what, int i, int n) {
    const HopRun *f = &test_work.floor[i], *l = &test_work.line[i];
    switch (what) {
    case 0: return test_work.solids;
    case 1: return test_work.pieces;
    case 2: return test_work.floors;
    case 3: return test_work.lines;
    case 4: return test_work.points;
    case 5: return f->count;
    case 6: return f->shade;
    case 7: return l->count;
    case 8: return l->shade;
    case 9: return l->hop;
    case 10: return test_bits(test_work.point[f->first + n].X);
    case 11: return test_bits(test_work.point[f->first + n].Y);
    case 12: return test_bits(test_work.point[l->first + n].X);
    case 13: return test_bits(test_work.point[l->first + n].Y);
    }
    return 0;
}
/* HopLines_Draw of the last TestFind's lines in line colors sh and fh, with
 * the hops' patterns; returns how many GFX_Start calls. */
int TestDraw(int sh, int fh) {
    int colors[2] = {sh, fh};
    const PeakPattern *patterns[2] = {&PeakShortHop, &PeakFullHop};
    test_starts = 0;
    HopLines_Draw(&test_work, colors, patterns, 0);
    return test_starts;
}
/* HopLines_DrawLowest: the lowest laser's lines `height` over each floor, in
 * line color `value`; returns how many GFX_Start calls. */
int TestDrawLowest(uint32_t height, int value) {
    test_starts = 0;
    HopLines_DrawLowest(test_float(height), value);
    return test_starts;
}
int TestStart(int what) { return test_start[what]; }
/* Hop_Dashes' vertex count for a line through n points (x, y) at `at` (n * 2
 * floats), in the short hop's (0) or full hop's (1) pattern. */
int TestDashes(const float *at, int n, int hop) {
    return Hop_Dashes((const Vec2 *)at, n, hop ? &PeakFullHop : &PeakShortHop, 0, 0, 0);
}
/* Hop_Dashes drawn (to the FIFO) in a pattern: 0 and 1 the hops', 2 to 6
 * PeakDots', 7 the lowest laser's dash-dots (with its dot); returns how many
 * vertices. */
int TestPattern(const float *at, int n, int which) {
    const PeakPattern *patterns[8] = {&PeakShortHop, &PeakFullHop, &PeakDots[0], &PeakDots[1],
                                      &PeakDots[2],  &PeakDots[3], &PeakDots[4], &HopLowDashes};
    return Hop_Dashes((const Vec2 *)at, n, patterns[which], which == 7 ? PEAK_DOT : 0, 0xFFFFFFFF, PeakVertex);
}
int TestInfo(int what) {
    switch (what) {
    case 0: return HOP_SOLIDS;
    case 1: return HOP_PIECES;
    case 2: return HOP_CHAINS;
    case 3: return HOP_LINES;
    case 4: return HOP_POINTS;
    case 5: return HOP_BREAKS;
    case 6: return sizeof(HopLines);
    case 7: return HOP_RANDALL;
    case 8: return PEAK_LINE_WIDTH;
    case 9: return GRKINDEXT_STORY;
    case 10: return GRKINDEXT_IZUMI;
    case 11: return GRKINDEXT_PSTAD;
    case 12: return GRKINDEXT_OLDPU;
    case 13: return GRKINDEXT_FD;
    case 14: return FTKIND_ROY;
    case 15: return (int)((u8 *)&test_ft.attr - (u8 *)&test_ft);
    }
    return -1;
}
uint32_t TestConstant(int what) {
    switch (what) {
    case 0: return test_bits(HOP_TINY);
    case 1: return test_bits(HOP_JOIN);
    case 2: return test_bits(HOP_ABOVE);
    case 3: return test_bits(HOP_SHORTEST);
    case 4: return test_bits(HOP_MERGE);
    case 5: return test_bits(SUNK_PLATFORM);
    case 6: return test_bits(PeakShortHop.dash);
    case 7: return test_bits(PeakShortHop.every);
    case 8: return test_bits(PeakFullHop.dash);
    case 9: return test_bits(PeakFullHop.every);
    }
    return 0;
}
