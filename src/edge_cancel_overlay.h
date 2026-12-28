#ifndef TM_EDGE_CANCEL_OVERLAY_H
#define TM_EDGE_CANCEL_OVERLAY_H
/* The Edge Cancel Overlay (T14): where on each floor to land to slide off its
 * edge, which skips the rest of the landing lag. Edge Cancel Training draws it
 * for you, the global Edge Cancel Overlay for every human player
 * (player_overlays_game.c), and the Gecko code
 * (slippi-gecko-codes/edge-cancel-overlay) in vanilla Melee.
 *
 * At each edge, along the floor:
 * - Coming down toward it, dots from it to as far as the slide goes at the speed
 *   you have now: land on any of them. One that leaves on the next frame saves
 *   the most lag (cyan), then a frame less (green), then the rest (yellow).
 * - Small dim dots past those, as far as the slide goes at your top drift speed,
 *   so there's something to aim for from the ground.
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

#define EDGE_DOT .8f           // The dots' radius, at most,
#define EDGE_DOT_LEAST .4f     // and at least, and the dim ones'.
#define EDGE_DOT_SPACE 1.5f    // About how far apart they are.
#define EDGE_DOT_SMALL .5f     // The first one's part is only its own if it's this wide.
#define EDGE_DOT_OUTLINE .25f  // Their black edge.
#define EDGE_DOTS_MOST 15      // For one speed.
#define EDGE_DOTS (2 * EDGE_DOTS_MOST)
#define EDGE_DOT_CORNERS 12
#define EDGE_DOT_VERTICES 20   // Of a GX_QUADS batch.
static const GXColor Edge_Most_Color = {0, 255, 255, 255}, Edge_More_Color = {141, 255, 110, 255}, Edge_Some_Color = {255, 240, 0, 255},
                     Edge_Drift_Color = {70, 100, 120, 170}, Edge_Dot_Outline = {0, 0, 0, 255};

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

// The dots -------------------------------------------------------------------

typedef struct EdgeDot { Vec2 at; float radius; GXColor color; } EdgeDot;

static inline void EdgeOverlay_AddDot(const EdgeDot *dot, float outline, GXColor color) {
    static const float corners[EDGE_DOT_CORNERS] = {1, .8660254f, .5f, 0, -.5f, -.8660254f, -1, -.8660254f, -.5f, 0, .5f, .8660254f};
    float radius = dot->radius + outline;
    for (int i = 1; i < EDGE_DOT_CORNERS - 2; i += 2)
        for (int j = 0; j < 4; ++j) {
            int corner = j ? i + j - 1 : 0;
            GFX_AddVtx(dot->at.X + corners[corner] * radius, dot->at.Y + corners[(corner + 9) % EDGE_DOT_CORNERS] * radius, 0, color);
        }
}
/* Dots covering how far a slide this fast goes, each in the middle of its own
 * part of it: the first is where one frame gets you off, and the rest is split
 * evenly. With `from`, only the ones past that far. Returns how many. */
static inline int EdgeOverlay_AddDots(EdgeDot *dots, FighterData *ft, const EdgeFloor *floor, int side, float speed, int lag, int dim, float from) {
    float edge = EdgeFloor_Edge(floor, side), level = EdgeFloor_Level(floor, side), left = speed;
    float reach = fmin(EdgeOverlay_Reach(ft, speed, lag, level), floor->right - floor->left);
    if (reach <= 0) return 0;
    float slide = ThreatLines_Slide(ft, &left, 1) * level - EDGE_PAST_THE_END, first = fmin(slide, reach);
    if (first < EDGE_DOT_SMALL) first = 0;
    float rest = reach - first;
    int parts = rest / EDGE_DOT_SPACE + .5f, count = 0, frame = 1;
    if (parts < 1) parts = !first || rest > EDGE_DOT_SMALL;
    if (parts > EDGE_DOTS_MOST - 1) parts = EDGE_DOTS_MOST - 1;
    if (!parts) first = reach;
    for (int i = first ? -1 : 0; i < parts; ++i) {
        float wide = i < 0 ? first : rest / parts, in = i < 0 ? first / 2 : first + (i + .5f) * wide;
        // Which frame of sliding gets that far.
        for (; slide < in && frame < lag - 2; ++frame) slide += ThreatLines_Slide(ft, &left, 1) * level;
        if (from > 0 && in - EDGE_DOT_LEAST <= from) continue;
        EdgeDot *dot = &dots[count];
        dot->at.X = edge - side * in;
        dot->radius = dim ? EDGE_DOT_LEAST : fclamp(wide * .45f, EDGE_DOT_LEAST, EDGE_DOT);
        dot->color = dim ? Edge_Drift_Color : frame == 1 ? Edge_Most_Color : frame == 2 ? Edge_More_Color : Edge_Some_Color;
        // Just inside the ends, which another floor's line can share.
        count += EdgeFloor_Height(floor, fclamp(dot->at.X, floor->left + .01f, floor->right - .01f), &dot->at.Y);
    }
    return count;
}
/* One edge's, for this fighter as it is now. */
static inline void EdgeOverlay_Draw(FighterData *ft, const EdgeFloor *floor, int side, int move) {
    float speed = side * ft->phys.self_vel.X, reach = 0;
    int lag = move < EDGE_AERIALS ? EdgeOverlay_AerialLag(ft, move, 1) : EDGE_WAVELAND_LAG, count = 0;
    EdgeDot dots[EDGE_DOTS];
    if (ft->phys.air_state && speed > EDGE_MOVING) {
        reach = EdgeOverlay_Reach(ft, speed, lag, EdgeFloor_Level(floor, side));
        count = EdgeOverlay_AddDots(dots, ft, floor, side, speed, lag, 0, 0);
    }
    count += EdgeOverlay_AddDots(&dots[count], ft, floor, side, ft->attr.aerial_drift_max, lag, 1, reach);
    if (!count) return;
    GUIDE_START(count * 2 * EDGE_DOT_VERTICES, (GFX_Params) { .shape = GX_QUADS, .no_depth = true });
    for (int i = 0; i < count; ++i) EdgeOverlay_AddDot(&dots[i], EDGE_DOT_OUTLINE, Edge_Dot_Outline);
    for (int i = 0; i < count; ++i) EdgeOverlay_AddDot(&dots[i], 0, dots[i].color);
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
