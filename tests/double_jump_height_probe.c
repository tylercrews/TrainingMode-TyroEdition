/* The events' Double Jump Height, for tests/test_double_jump_height_gecko.py to
 * hold the Gecko code to: src/jump_lines.h's own measuring, tracking and ready
 * rules, run on the same FighterData the test gives the code. TestStep is
 * Grabs-ercise's TrackLines (measure, then track, after the fighters move), and
 * TestLine is JumpLines_DrawDoubleJump's choice of height, without the drawing. */
#include "../src/jump_lines.h"

static JumpLines lines;

void TestReset(void) { JumpLines_Reset(&lines); }

void TestStep(FighterData *ft) {
    JumpLines_Measure(&lines, ft);
    JumpLines_Track(&lines, ft);
}

// 1 and the line's height in *y when it shows, as JumpLines_DrawDoubleJump picks it.
int TestLine(FighterData *ft, float *y) {
    if (JumpLines_Ready(ft)) {
        *y = JumpLines_DoubleJumpLine(&lines, ft);
        return 1;
    }
    if (lines.frozen) {
        *y = lines.held;
        return 1;
    }
    return 0;
}
