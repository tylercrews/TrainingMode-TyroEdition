/* DJ Sweetspot (You) from the production src/dj_sweetspot.h: the ledges it
 * finds, the line under each and its dots. The stage's collision lines (through
 * the game's own collision pointers, with their live flags and their descs'),
 * the stage's ID and the fighter (its kind, jumps used, ledge-grab box and
 * attributes) are fixtures; tests/test_dj_sweetspot.py drives it. GFX_Start is
 * recorded here, and the test reads the vertices from the GX FIFO writes.
 * Floats cross as their bits. */
#include "../src/dj_sweetspot.h"

/* The game's sqrtf, closely enough. */
float sqrtf(float value) {
    if (value <= 0) return 0;
    float root = value > 1 ? value : 1;
    for (int i = 0; i < 24; ++i) root = (root + value / root) / 2;
    return root;
}

#define TEST_LINES 200
#define TEST_STARTS 8
static CollDataStage test_stage;
static CollLine test_lines[TEST_LINES];
static CollLineDesc test_descs[TEST_LINES];
static CollVert test_verts[TEST_LINES * 2];
static int test_stage_id;
static EventVars test_event_vars;
static FighterData test_ft;
static DJLedge test_ledges[DJ_SWEETSPOT_LEDGES + 4];
static int test_found;
/* GFX_Start calls, and each one's count, shape, size and no_depth. */
static int test_starts, test_start[TEST_STARTS][4];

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
    TestClear(&test_stage, sizeof(test_stage));
    TestClear(test_lines, sizeof(test_lines));
    TestClear(test_descs, sizeof(test_descs));
    TestClear(test_verts, sizeof(test_verts));
    TestClear(&test_ft, sizeof(test_ft));
    TestClear(&test_event_vars, sizeof(test_event_vars));
    TestClear(test_ledges, sizeof(test_ledges));
    test_event_vars.GFX_Start = TestGFXStart;
    event_vars = &test_event_vars;
    test_stage.lines = test_descs;
    for (int i = 0; i < TEST_LINES; ++i) test_lines[i].desc = &test_descs[i];
    *stc_colldata = &test_stage;
    *stc_collline = test_lines;
    *stc_collvert = test_verts;
    test_stage_id = GRKINDEXT_BATTLE;
    test_found = 0;
    return 1;
}
/* The stage's ID and how many lines it has. */
void TestStage(int id, int count) {
    test_stage_id = id;
    test_stage.line_num = count;
    test_stage.vert_num = count * 2;
}
/* No collision at all, as before a stage loads: which = 0 the stage, 1 the
 * lines, 2 the vertices. */
void TestNoCollision(int which) {
    if (which == 0) *stc_colldata = 0;
    if (which == 1) *stc_collline = 0;
    if (which == 2) *stc_collvert = 0;
}
/* Line i from (x0, y0) to (x1, y1), with vertices 2i and 2i + 1, linked to no
 * other line. how's low nibble is its kinds (0x01 floor, 0x02 ceiling, 0x04
 * right wall, 0x08 left wall), in the desc's byte 0xD and the live flags' byte
 * 7; 0x100, a platform (desc byte 0xE bit 0); 0x200, a ledge (desc byte 0xE bit
 * 1); 0x400, not enabled (live byte 5 bit 0 clear); 0x800, empty (live byte 7
 * bit 7). */
void TestLine(int i, uint32_t x0, uint32_t y0, uint32_t x1, uint32_t y1, int how) {
    CollLineDesc *d = &test_descs[i];
    TestClear(d, sizeof(*d));
    d->vert_prev = i * 2;
    d->vert_next = i * 2 + 1;
    d->line_prev = d->line_next = -1;
    ((u8 *)d)[0xD] = how & 0xF;
    ((u8 *)d)[0xE] = (how >> 8 & 1) | (how >> 8 & 2);
    u8 *live = (u8 *)&test_lines[i];
    live[4] = live[6] = 0;
    live[5] = !(how & 0x400);
    live[7] = (how & 0xF) | (how & 0x800 ? 0x80 : 0);
    test_verts[i * 2].pos_curr = (Vec2){test_float(x0), test_float(y0)};
    test_verts[i * 2 + 1].pos_curr = (Vec2){test_float(x1), test_float(y1)};
}
/* Line i's neighbors along the floor, or -1. */
void TestLink(int i, int prev, int next) {
    test_descs[i].line_prev = prev;
    test_descs[i].line_next = next;
}
/* DJSweetspot_Ledges, at most max; returns how many. */
int TestLedges(int max) {
    test_found = DJSweetspot_Ledges(test_ledges, max);
    return test_found;
}
/* Ledge i of the last TestLedges: 0 x, 1 y, 2 bottom (bits), 3 out. */
uint32_t TestLedge(int i, int what) {
    const DJLedge *l = &test_ledges[i];
    switch (what) {
    case 0: return test_bits(l->x);
    case 1: return test_bits(l->y);
    case 2: return test_bits(l->bottom);
    case 3: return l->out;
    }
    return 0;
}
/* The fighter: its kind, jumps used, and its ledge-grab box (width, y offset,
 * height, as bits). */
void TestFighter(int kind, int used, uint32_t width, uint32_t y_offset, uint32_t height) {
    test_ft.kind = kind;
    test_ft.jump.jumps_used = used;
    test_ft.coll_data.cliffgrab_width = test_float(width);
    test_ft.coll_data.cliffgrab_y_offset = test_float(y_offset);
    test_ft.coll_data.cliffgrab_height = test_float(height);
}
/* One of its common attributes, by its index from walk_initial_velocity
 * (threat_ranges.py's ATTRS), and DoubleJumpRise from them. */
void TestAttr(int index, uint32_t value) { ((uint32_t *)&test_ft.attr)[index] = value; }
uint32_t TestRise(void) { return test_bits(DoubleJumpRise(&test_ft)); }
int TestNextJump(void) { return JumpLines_NextJump(&test_ft); }
/* DJSweetspot_Jump(kind, jump): what 0 whether it's one, 1 its rise, 2 its
 * drift, 3 to 5 its rings' ring, ring_out and ring_back (bits). */
uint32_t TestJump(int kind, int jump, int what) {
    DJSweetspotJump j = {0};
    bool ok = DJSweetspot_Jump(kind, jump, &j);
    return what == 0 ? ok : test_bits((&j.rise)[what - 1]);
}
/* DJSweetspot_Back(kind, jump)'s point i: what 0 out, 1 up, 2 top, 3 side. */
int TestBack(int kind, int jump, int i, int what) {
    const DJSweetspotBack *b = &DJSweetspot_Back(kind, jump)[i];
    return what == 0 ? b->out : what == 1 ? b->up : what == 2 ? b->top : b->side;
}
/* DJSweetspot_Inside (bits) for ledge i of the last TestLedges and a kind's
 * jump, from height y. */
uint32_t TestInside(int i, int kind, int jump, uint32_t y) {
    return test_bits(DJSweetspot_Inside(&test_ledges[i], DJSweetspot_Back(kind, jump), test_float(y)));
}
/* DJSweetspot_Span for ledge i of the last TestLedges and the fighter's next
 * jump: what 0 whether there's one, 1 left, 2 total, 3 y (bits), 4 its jump. */
uint32_t TestSpan(int i, int what) {
    JumpSpan span = {0, 0, 0, -1};
    bool ok = DJSweetspot_Span(&test_ft, JumpLines_NextJump(&test_ft), &test_ledges[i], &span);
    switch (what) {
    case 0: return ok;
    case 1: return test_bits(span.left);
    case 2: return test_bits(span.total);
    case 3: return test_bits(span.y);
    case 4: return span.jump;
    }
    return 0;
}
/* DJSweetspot_Mark for ledge i of the last TestLedges, as TestSpan. */
uint32_t TestMark(int i, int what) {
    JumpSpan span = {0, 0, 0, -1};
    bool ok = DJSweetspot_Mark(&test_ft, &test_ledges[i], &span);
    switch (what) {
    case 0: return ok;
    case 1: return test_bits(span.left);
    case 2: return test_bits(span.total);
    case 3: return test_bits(span.y);
    case 4: return span.jump;
    }
    return 0;
}
/* Double Jump Height's live line (bits) with the fighter's feet at y, its
 * double jump's rise from its attributes as JumpLines_Measure has it. */
uint32_t TestDoubleJumpLine(uint32_t y) {
    JumpLines lines;
    JumpLines_Reset(&lines);
    lines.dj_rise = DoubleJumpRise(&test_ft);
    test_ft.phys.pos.Y = test_float(y);
    return test_bits(JumpLines_DoubleJumpLine(&lines, &test_ft));
}
/* DJSweetspot_Draw for the last TestLedges' ledges, in line color `color`;
 * returns how many GFX_Start calls. */
int TestDraw(int color) {
    test_starts = 0;
    DJSweetspot_Draw(&test_ft, test_ledges, test_found, color);
    return test_starts;
}
int TestStart(int i, int what) { return i < TEST_STARTS ? test_start[i][what] : -1; }
int TestInfo(int what) {
    switch (what) {
    case 0: return DJ_SWEETSPOT_LEDGES;
    case 1: return HOP_RANDALL;
    case 2: return GRKINDEXT_STORY;
    case 3: return GX_LINES;
    case 4: return PEAK_LINE_WIDTH;
    case 5: return FTKIND_KIRBY;
    case 6: return FTKIND_JIGGLYPUFF;
    case 7: return JUMP_LINES_MULTI;
    case 8: return FTKIND_ROY;
    case 9: return FTKIND_POPO;
    case 10: return FTKIND_NANA;
    case 11: return TM_LINE_DOUBLE_JUMP_DEFAULT;
    case 12: return TM_TARGETS_COLOR_COUNT;
    case 13: return DJ_LEDGE_WALK;
    case 14: return GRKINDEXT_ZEBES;
    case 15: return DJ_SWEETSPOT_PATH;
    case 16: return DJ_BACK_LINES;
    }
    return -1;
}
uint32_t TestConstant(int what) {
    switch (what) {
    case 0: return test_bits(DJ_LEDGE_NEAR);
    case 1: return test_bits(DJ_LEDGE_OUTSIDE);
    case 2: return test_bits(DJ_LEDGE_CLEAR);
    case 3: return test_bits(DJ_LEDGE_UNDER);
    }
    return 0;
}
