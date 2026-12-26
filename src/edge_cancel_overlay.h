#ifndef TM_EDGE_CANCEL_OVERLAY_H
#define TM_EDGE_CANCEL_OVERLAY_H
/* The Edge Cancel Overlay (T14): where on each floor to land to slide off its
 * edge, which skips the rest of the landing lag. Edge Cancel Training draws it
 * for you, the global Edge Cancel Overlay for every human player
 * (player_overlays_game.c), and the Gecko code
 * (slippi-gecko-codes/edge-cancel-overlay) in vanilla Melee.
 *
 * At each edge, on the floor:
 * - A thin blue line in from it, as far as the slide goes at your top drift
 *   speed.
 * - Coming down toward it, a thick line in from it, as far as the slide goes at
 *   the speed you have now, in a step for each frame of sliding. A landing on
 *   the first step leaves on the next frame and saves the most lag (green), and
 *   on the last step it saves one frame (yellow).
 * - In the air facing it, a yellow arrow, since you have to hold toward it to
 *   slide off instead of teetering.
 * The lag is the last aerial's you did, L-canceled, or an air dodge's.
 *
 * notes/EDGE-CANCELS.md has the game's rules, and docs/EDGE-CANCEL-TRAINING.md
 * what it shows. The Gecko code includes it too, so it uses no Training Mode
 * globals but GUIDE_START's (upb_guides.h), and its natives are that one's.
 * Include MexTK first. */
#include "stage_floors.h"
#include "threat_lines.h"
#include "upb_guides.h"

#define EDGE_PAST_THE_END .1f  // A floor holds your feet this far past its end (mpLib_8004DD90_Floor).
#define EDGE_WAVELAND_LAG 10   // An air dodge's landing.
#define EDGE_WIDE 20.f         // Randall is narrower, and never still.
#define EDGE_LEAST_HEIGHT 6.f  // Fountain's platforms sink into the stage.
#define EDGE_FLOORS 8
#define EDGE_MOVING .05f       // Slower than this isn't going anywhere.

#define EDGE_AERIALS 5         // The moves are the aerials, neutral, forward, back, up and down,
#define EDGE_WAVELAND 5        // and an air dodge.

#define EDGE_BAR_WIDTH 24
#define EDGE_THIN_WIDTH 10
static const GXColor Edge_Drift_Color = {60, 90, 110, 160}, Edge_Arrow_Color = {255, 240, 0, 255};

// The edges ------------------------------------------------------------------

// The main stage's line is -1, since it can be several.
typedef struct EdgeFloor { float left, right; int line; } EdgeFloor;

static inline int EdgeFloor_Height(const EdgeFloor *floor, float x, float *y) {
    Vec3 ground;
    int line;
    if (floor->line >= 0) return LineY(floor->line, x, y);
    if (!FindSolidGround(x, &ground, &line)) return 0;
    *y = ground.Y;
    return 1;
}
static inline float EdgeFloor_Edge(const EdgeFloor *floor, int side) { return side < 0 ? floor->left : floor->right; }
/* The stage's floors as they are now, since Fountain's platforms move: the main
 * stage first, then the platforms. Returns how many. */
static inline int EdgeFloors_Find(EdgeFloor floors[EDGE_FLOORS]) {
    float ground;
    int count = 1;
    floors[0].line = -1;
    GroundEdges(&floors[0].left, &floors[0].right);
    for (int i = 0; i < LineCount() && count < EDGE_FLOORS; ++i) {
        Vec2 a, b;
        int platform;
        if (!FloorLine(i, &a, &b, &platform) || !platform || b.X - a.X < EDGE_WIDE || fabs(a.Y - b.Y) > .5f) continue;
        if (EdgeFloor_Height(&floors[0], (a.X + b.X) / 2, &ground) && a.Y - ground < EDGE_LEAST_HEIGHT) continue;
        floors[count++] = (EdgeFloor){a.X, b.X, i};
    }
    return count;
}
/* How much of your speed along the floor by an edge goes sideways: Yoshi's
 * Story slopes down to its ledges. */
static inline float EdgeFloor_Level(const EdgeFloor *floor, int side) {
    float edge = EdgeFloor_Edge(floor, side), at, in;
    if (floor->line >= 0 || !EdgeFloor_Height(floor, edge - side * .1f, &at) ||
        !EdgeFloor_Height(floor, edge - side * 1.1f, &in)) return 1;
    return 1 / sqrtf(1 + (at - in) * (at - in));
}

// The landing ----------------------------------------------------------------

/* The aerial or air dodge you're in, or else the last one, which is what move
 * holds. */
static inline int EdgeOverlay_Move(const FighterData *ft, int move) {
    if (ft->state_id >= ASID_ATTACKAIRN && ft->state_id <= ASID_ATTACKAIRLW) return ft->state_id - ASID_ATTACKAIRN;
    return ft->state_id == ASID_ESCAPEAIR ? EDGE_WAVELAND : move;
}
/* ftCo_LandingAir_EnterWithLag: an L-cancel halves it, rounded down. */
static inline int EdgeOverlay_AerialLag(const FighterData *ft, int aerial, int canceled) {
    int lag = (&ft->attr.n_air_landing_lag)[aerial];
    if (canceled) lag /= 2;
    return lag > 1 ? lag : 1;
}
/* How close to the edge you have to land, going this fast. The landing's first
 * frame doesn't slide, leaving on frame n acts on n + 1, and standing it out
 * acts on frame `lag`. */
static inline float EdgeOverlay_Reach(const FighterData *ft, float speed, int lag, float level) {
    float left = speed, slide = lag > 2 ? ThreatLines_Slide(ft, &left, lag - 2) * level - EDGE_PAST_THE_END : 0;
    return slide > 0 ? slide : 0;
}

// The lines ------------------------------------------------------------------

static inline void EdgeOverlay_Line(const EdgeFloor *floor, float from, float to, GXColor color, int width) {
    Vec2 a = {from, 0}, b = {to, 0};
    // Just inside the ends, which another floor's line can share.
    if (EdgeFloor_Height(floor, fclamp(from, floor->left + .01f, floor->right - .01f), &a.Y) &&
        EdgeFloor_Height(floor, fclamp(to, floor->left + .01f, floor->right - .01f), &b.Y)) DrawLine(a, b, color, width, true);
}
/* One edge's, for this fighter as it is now. */
static inline void EdgeOverlay_Draw(FighterData *ft, const EdgeFloor *floor, int side, int move) {
    float edge = EdgeFloor_Edge(floor, side), level = EdgeFloor_Level(floor, side), wide = floor->right - floor->left, y;
    float speed = side * ft->phys.self_vel.X;
    int lag = move < EDGE_AERIALS ? EdgeOverlay_AerialLag(ft, move, 1) : EDGE_WAVELAND_LAG, most = lag - 2;
    float drift = fmin(EdgeOverlay_Reach(ft, ft->attr.aerial_drift_max, lag, level), wide);
    if (drift > 0) EdgeOverlay_Line(floor, edge - side * drift, edge, Edge_Drift_Color, EDGE_THIN_WIDTH);
    if (!ft->phys.air_state) return;
    if (ft->facing_direction == side && EdgeFloor_Height(floor, edge - side * .01f, &y)) {
        Vec2 tip = {edge + side * 8, y + 3};
        DrawLine((Vec2){edge + side * 2, y + 3}, tip, Edge_Arrow_Color, EDGE_THIN_WIDTH, true);
        DrawLine((Vec2){tip.X - side * 2, tip.Y + 2}, tip, Edge_Arrow_Color, EDGE_THIN_WIDTH, true);
        DrawLine((Vec2){tip.X - side * 2, tip.Y - 2}, tip, Edge_Arrow_Color, EDGE_THIN_WIDTH, true);
    }
    if (speed <= EDGE_MOVING) return;
    // A step for each frame of sliding, from the edge in.
    float near = 0, slide = -EDGE_PAST_THE_END;
    for (int i = 0; i < most && near < wide; ++i) {
        slide += ThreatLines_Slide(ft, &speed, 1) * level;
        float far = fmin(slide, wide);
        if (far <= near) continue;
        EdgeOverlay_Line(floor, edge - side * far, edge - side * near,
                         (GXColor){most > 1 ? 80 + 175 * i / (most - 1) : 80, 255, 40, 255}, EDGE_BAR_WIDTH);
        near = far;
    }
}
/* Every edge's, for a fighter in a match: none while it's out of the match, or
 * in knockback or teching. move is its last aerial or air dodge, which this
 * keeps up to date. */
static inline void EdgeOverlay_DrawAll(FighterData *ft, const EdgeFloor *floors, int count, u8 *move) {
    *move = EdgeOverlay_Move(ft, *move);
    if (ThreatLines_Hidden(ft) || ThreatLines_Stunned(ft)) return;
    for (int i = 0; i < count; ++i)
        for (int side = -1; side <= 1; side += 2) EdgeOverlay_Draw(ft, &floors[i], side, *move);
}

#endif
