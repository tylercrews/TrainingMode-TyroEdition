/* The events' Double Jump Height, for tests/test_double_jump_height_gecko.py to
 * hold the Gecko code to: src/jump_lines.h's own measuring, tracking and ready
 * rules, run on the same FighterData the test gives the code. TestStep is
 * Grabs-ercise's TrackLines (measure, then track, after the fighters move), and
 * TestLines is JumpLines_DrawDoubleJump's lines (JumpLines_DoubleJumpSpans),
 * without the drawing. */
#include "../src/jump_lines.h"

static JumpLines lines;

void TestReset(void) { JumpLines_Reset(&lines); }

void TestStep(FighterData *ft) {
    JumpLines_Measure(&lines, ft);
    JumpLines_Track(&lines, ft);
}

/* How many lines show, 0 to 2, in the order JumpLines_DrawDoubleJump draws
 * them: each one's JumpSpan (left, total, y, which jump's dots) in spans and
 * its shade in shades. */
int TestLines(FighterData *ft, JumpSpan *spans, int *shades) {
    return JumpLines_DoubleJumpSpans(&lines, ft, spans, shades);
}
