#ifndef TM_GOAL_MARKER_H
#define TM_GOAL_MARKER_H
/* The gold ! over the ledge or edge an event wants you at (Ledgegrab Speedrun and
 * Edge Cancel Training), in stage units: 8 vertices of a GX_QUADS batch. Draw it
 * once grown by an edge in black, then again in gold. */
#include "events.h"

/* It's raised to clear a fighter standing there. The dot is square; the bar
 * narrows toward it. */
#define BANG_RAISE 20
#define BANG_DOT 1.125f
#define BANG_GAP .75f
#define BANG_LENGTH 6.5f
#define BANG_NARROW .625f
#define BANG_WIDE 1.375f
#define BANG_VERTICES 8

static void GoalMarker_Bar(float x, float bottom, float top, float half_bottom, float half_top, GXColor color) {
    GFX_AddVtx(x - half_bottom, bottom, 0, color);
    GFX_AddVtx(x + half_bottom, bottom, 0, color);
    GFX_AddVtx(x + half_top, top, 0, color);
    GFX_AddVtx(x - half_top, top, 0, color);
}
static void GoalMarker_Add(Vec2 target, float edge, GXColor color) {
    float dot = target.Y + BANG_RAISE, bar = dot + BANG_DOT * 2 + BANG_GAP;
    GoalMarker_Bar(target.X, dot - edge, dot + BANG_DOT * 2 + edge, BANG_DOT + edge, BANG_DOT + edge, color);
    GoalMarker_Bar(target.X, bar - edge, bar + BANG_LENGTH + edge, BANG_NARROW + edge, BANG_WIDE + edge, color);
}

#endif
