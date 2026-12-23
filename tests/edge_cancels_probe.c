/* The platform edge cancels' drawing from the production src/edge_cancels.h, over
 * tests/recovery_spots_probe.c's math and GX recording. tests/test_edge_cancels.py
 * lays out the floor lines. */
#include "recovery_spots_probe.c"
#include "../src/edge_cancels.h"

#define TEST_LINES 12
static CollDataStage test_stage;
static CollLineDesc test_descs[TEST_LINES];
static CollLine test_lines[TEST_LINES];
static CollVert test_verts[TEST_LINES * 2];
static int test_line_off[TEST_LINES];

int GrColl_CheckIfLineEnabled(int line) { return !test_line_off[line]; }
void TestNoStage(void) { *stc_colldata = 0; }
void TestLines(int count) {
    test_stage.line_num = count;
    test_stage.vert_num = count * 2;
    *stc_colldata = &test_stage;
    *stc_collline = test_lines;
    *stc_collvert = test_verts;
}
/* A line in tenths. */
void TestLine(int i, int x0, int y0, int x1, int y1) {
    test_verts[i * 2].pos_curr = (Vec2) { x0 / 10.f, y0 / 10.f };
    test_verts[i * 2 + 1].pos_curr = (Vec2) { x1 / 10.f, y1 / 10.f };
}
void TestLineKind(int i, int floor, int platform, int disabled, int off) {
    CollLineDesc *line = &test_descs[i];
    line->vert_prev = i * 2;
    line->vert_next = i * 2 + 1;
    line->is_floor = floor;
    ((u8 *)line)[0xE] = platform;
    line->disabled = disabled;
    test_line_off[i] = off;
    test_lines[i].desc = line;
}
int TestDrawEdgeCancels(int kind, int one) {
    static const GXColor port = { 0x50, 0x8c, 0xff, 0xff };
    test_starts = 0;
    test_ft.kind = kind;
    EdgeCancels_Draw(&test_ft, one ? &port : 0, Recovery_Colors[SPOT_SIDE_B], Recovery_Colors[SPOT_UP_B]);
    return test_starts;
}
