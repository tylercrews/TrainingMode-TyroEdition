#ifndef TM_DJ_SWEETSPOT_H
#define TM_DJ_SWEETSPOT_H
/* DJ Sweetspot (You) (T13): under every ledge, a dotted line where a double
 * jump grabs the ledge at its peak, as low as your character can be and still
 * grab it, and only as far out as the jump can drift to the ledge. One for
 * each human player's character (src/player_overlays_game.c draws them), in the
 * Double Jump Lines color lightened, as the Hop Peak Lines' highest double
 * jump. Ledgedash Training's and Under Fire's rows turn on the same setting.
 * See docs/DJ-SWEETSPOT.md.
 *
 * The rule (the decomp's mpColl_80046904 and mpColl_80044164):
 * - The game looks for a ledge only on a frame you move down, so a double
 *   jump can't grab one while it rises: its first chance is the first frame
 *   after its peak.
 * - That frame's ledge-grab box sweeps from last frame's position to this
 *   one, so its top is the peak plus cliffgrab_y_offset plus half of
 *   cliffgrab_height. The jump grabs there if that reaches the ledge line. With
 *   your feet on the line, it just does; lower, it never gets there and you
 *   fall away; higher, you still grab, but your character rises higher over the
 *   ledge than it has to.
 * - The box's far side reaches cliffgrab_width past the side of your ECB
 *   toward the ledge, from where that frame leaves you: holding toward the
 *   ledge from the jump's first frame, that's the jump's drift through that
 *   frame, plus cliffgrab_width. The ECB isn't counted, so the line stops a
 *   little short.
 * - You have to face the ledge, and hold the stick less than 0.66 down.
 * Every jump in the air grabs this way: JumpAerialF and B, the animated ones
 * included, and Kirby's and Jigglypuff's five. */
#include "jump_lines.h"

/* A jump in the air, from where the fighter was the frame before it: how far
 * it rises to its peak, and how far it drifts with the stick held toward the
 * ledge from its first frame, through the first frame after the peak, when it
 * can grab. scripts/dj_sweetspot.py prints these from the ISO, and
 * tests/test_dj_sweetspot.py checks them: the basic double jumps' rises are
 * DoubleJumpRise's, the drifts one frame past JumpReach's. Ness, Peach, Yoshi
 * and Mewtwo rise with their animation (Ness's forward one, which the line
 * uses both ways). By internal kind; Nana's is Popo's. */
typedef struct DJSweetspotJump { float rise, drift; } DJSweetspotJump;
static const DJSweetspotJump DJSweetspot_Jumps[FTKIND_ROY + 1] = {
    {26.7000f, 21.5320f}, // Mario
    {40.2040f, 16.6900f}, // Fox
    {28.5600f, 24.3400f}, // Captain Falcon
    {28.9680f, 25.0000f}, // Donkey Kong
    {24.0000f, 15.4200f}, // Kirby
    {28.7700f, 18.0500f}, // Bowser
    {20.9000f, 20.0000f}, // Link
    {38.0000f, 21.2000f}, // Sheik
    {47.8994f, 46.6632f}, // Ness
    {33.2190f, 57.0100f}, // Peach
    {32.5000f, 19.8000f}, // Popo
    {32.5000f, 19.8000f}, // Nana
    {29.4400f, 20.4000f}, // Pikachu
    {26.1240f, 25.8100f}, // Samus
    {52.5000f, 64.8000f}, // Yoshi
    {20.4500f, 26.0320f}, // Jigglypuff
    {59.0319f, 52.0500f}, // Mewtwo
    {32.7360f, 24.0700f}, // Luigi
    {25.1880f, 23.4500f}, // Marth
    {21.4440f, 23.7480f}, // Zelda
    {23.0120f, 21.0000f}, // Young Link
    {26.7000f, 22.5000f}, // Dr. Mario
    {41.7780f, 19.3400f}, // Falco
    {29.4400f, 20.4000f}, // Pichu
    {26.7000f, 24.9500f}, // Mr. Game & Watch
    {22.2300f, 15.9200f}, // Ganondorf
    {21.8200f, 19.8500f}, // Roy
};
/* Kirby's and Jigglypuff's five jumps in the air, each from its own speed
 * (ftCo_800D74A4); the table's row above is their first. */
static const DJSweetspotJump DJSweetspot_MultiJumps[2][JUMP_LINES_MULTI] = {
    {{24.0000f, 15.4200f}, {24.0000f, 15.4200f}, {17.8500f, 13.5480f}, {14.4400f, 12.3000f}, {10.4000f, 10.4280f}}, // Kirby
    {{20.4500f, 26.0320f}, {18.9600f, 24.9520f}, {16.1480f, 22.7920f}, {13.7760f, 21.7120f}, {11.5900f, 19.5520f}}, // Jigglypuff
};
/* Jump `jump` in the air (JumpLines_NextJump's count): Kirby's and
 * Jigglypuff's own, everyone else's double jump. False for a kind outside the
 * cast. */
static inline bool DJSweetspot_Jump(int kind, int jump, DJSweetspotJump *out) {
    if (kind == FTKIND_KIRBY || kind == FTKIND_JIGGLYPUFF) {
        if (jump < 0) jump = 0;
        if (jump >= JUMP_LINES_MULTI) jump = JUMP_LINES_MULTI - 1;
        *out = DJSweetspot_MultiJumps[kind == FTKIND_JIGGLYPUFF][jump];
        return true;
    }
    if (kind < 0 || kind > FTKIND_ROY) return false;
    *out = DJSweetspot_Jumps[kind];
    return true;
}

/* A ledge the game lets you grab: the end of a floor, and its ledge line's
 * lowest point, the height the grab box has to reach. out is the side you
 * grab it from: -1 off a floor's left end (facing right), 1 off its right. */
typedef struct DJLedge { float x, y, bottom; int out; } DJLedge;
#define DJ_SWEETSPOT_LEDGES 16 /* Every legal stage and Brinstar has 2. */
#define DJ_LEDGE_NEAR 5.f      /* mpColl_80044164: the ledge line's end within this of the floor's. */
#define DJ_LEDGE_OUTSIDE 2.f   /* Ledge_Find's test (src/ledgedash.c): a floor this far outside the ledge, */
#define DJ_LEDGE_CLEAR 5.f     /* within this over or under it, buries it, */
#define DJ_LEDGE_UNDER 1.f     /* as does the stage's inside there, this far under it. */
#define DJ_LEDGE_WALK 256      /* Steps along a floor at most, should one ever loop. */

/* A collision line's live flags (the decomp's CollLine.flags) and its desc's
 * (MapLine.lo_flags), as bytes. */
static inline bool DJ_LineFloor(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[7] & 0x01; }
static inline bool DJ_LineEmpty(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[7] & 0x80; }
static inline bool DJ_LineEnabled(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[5] & 0x01; }
static inline bool DJ_LineLedge(const CollLine *lines, int i) { return ((const u8 *)lines[i].desc)[0xE] & 0x02; }
static inline bool DJ_LinePlatform(const CollLine *lines, int i) { return ((const u8 *)lines[i].desc)[0xE] & 0x01; }
static inline int DJ_LineKinds(const CollLine *lines, int i) { return ((const u8 *)&lines[i])[7] & 0x0F; }
/* A floor the game's ledge search takes (mpLib_80051BA8_Floor): a floor now,
 * enabled, not empty. */
static inline bool DJ_LedgeFloor(const CollLine *lines, int i) {
    return DJ_LineFloor(lines, i) && DJ_LineEnabled(lines, i) && !DJ_LineEmpty(lines, i);
}
/* The end of the floor line i is part of, on side `right`: the game walks the
 * lines before (mpLib_80053ECC_Floor) or after it (mpLib_80053DA4_Floor) while
 * they're floors. */
static inline Vec2 DJ_FloorEnd(const CollLine *lines, const CollVert *verts, int count, int i, int right) {
    for (int step = 0; step < DJ_LEDGE_WALK; ++step) {
        int next = right ? lines[i].desc->line_next : lines[i].desc->line_prev;
        if (next < 0 || next >= count || !DJ_LineFloor(lines, next)) break;
        i = next;
    }
    return verts[right ? lines[i].desc->vert_next : lines[i].desc->vert_prev].pos_curr;
}
/* Line i's ends, left first. */
static inline void DJ_Ends(const CollLine *lines, const CollVert *verts, int i, Vec2 *a, Vec2 *b) {
    *a = verts[lines[i].desc->vert_prev].pos_curr;
    *b = verts[lines[i].desc->vert_next].pos_curr;
    if (a->X > b->X) {
        Vec2 swap = *a;
        *a = *b;
        *b = swap;
    }
}
/* Whether the ledge at end isn't one you can reach from out: a floor just
 * outside it (Ledge_Find's test in src/ledgedash.c), as where Pokémon
 * Stadium's base floor meets the main one, or the stage's inside just outside
 * and under it, as where the base floor runs into Rock's rock or the rock's top
 * steps up. Inside is hop_reach.h's Hop_Inside test on the live lines: an odd
 * number of solid lines over the point, every enabled line but a platform,
 * Randall or an upright one. */
static inline bool DJ_Buried(const CollLine *lines, const CollVert *verts, int count, int randall, Vec2 end,
                             int out) {
    float x = end.X + out * DJ_LEDGE_OUTSIDE, under = end.Y - DJ_LEDGE_UNDER;
    bool inside = false;
    for (int i = 0; i < count; ++i) {
        if (!DJ_LineEnabled(lines, i) || DJ_LineEmpty(lines, i) || !DJ_LineKinds(lines, i)) continue;
        Vec2 a, b;
        DJ_Ends(lines, verts, i, &a, &b);
        if (x < a.X || x > b.X || b.X - a.X < HOP_TINY) continue;
        float y = Hop_SegY(a.X, a.Y, b.X, b.Y, x);
        if (DJ_LineFloor(lines, i) && y >= end.Y - DJ_LEDGE_CLEAR && y <= end.Y + DJ_LEDGE_CLEAR) return true;
        if (i != randall && !DJ_LinePlatform(lines, i) && x < b.X && y > under) inside = !inside;
    }
    return inside;
}
/* Every ledge on the stage as it is now, at most max: each end of a floor
 * whose ledge line (a floor line with the ledge flag, within DJ_LEDGE_NEAR of
 * the floor's end, as the game's grab takes them) isn't buried (DJ_Buried). Yoshi's Story's
 * Randall (HOP_RANDALL) circles the stage, so it gets none, as it gets no Hop
 * Peak Lines. Two ledge lines at one end are one ledge, at the lower bottom. */
static inline int DJSweetspot_Ledges(DJLedge *ledges, int max) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts) return 0;
    int count = stage->line_num, found = 0;
    int randall = Stage_GetExternalID() == GRKINDEXT_STORY ? HOP_RANDALL : -1;
    for (int i = 0; i < count; ++i) {
        if (i == randall || !DJ_LedgeFloor(lines, i) || !DJ_LineLedge(lines, i)) continue;
        Vec2 a = verts[lines[i].desc->vert_prev].pos_curr, b = verts[lines[i].desc->vert_next].pos_curr;
        float bottom = a.Y < b.Y ? a.Y : b.Y;
        for (int right = 0; right < 2; ++right) {
            Vec2 end = DJ_FloorEnd(lines, verts, count, i, right);
            float from = right ? end.X - b.X : a.X - end.X;
            int out = right ? 1 : -1;
            if (!(from < DJ_LEDGE_NEAR) || DJ_Buried(lines, verts, count, randall, end, out)) continue;
            int at = 0;
            while (at < found && !(ledges[at].x == end.X && ledges[at].y == end.Y && ledges[at].out == out)) ++at;
            if (at < found) {
                if (bottom < ledges[at].bottom) ledges[at].bottom = bottom;
            } else if (found < max) {
                ledges[found++] = (DJLedge){end.X, end.Y, bottom, out};
            }
        }
    }
    return found;
}

/* The line under one ledge for jump `jump` in the air: your feet's height
 * there, the ledge line's bottom less the grab box's top over your feet less
 * the jump's rise, from the ledge out as far as you can start and still reach
 * it, the jump's drift plus cliffgrab_width, in the jump's dots. The box is
 * the fighter's own, live. False for a kind outside the cast. */
static inline bool DJSweetspot_Span(const FighterData *ft, int jump, const DJLedge *ledge, JumpSpan *span) {
    DJSweetspotJump j;
    if (!DJSweetspot_Jump(ft->kind, jump, &j)) return false;
    const CollData *coll = &ft->coll_data;
    float top = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f;
    float reach = j.drift + coll->cliffgrab_width;
    *span = (JumpSpan){ledge->out < 0 ? ledge->x - reach : ledge->x, reach, ledge->bottom - top - j.rise, jump};
    return true;
}
/* A fighter's line under each ledge, for its next jump in the air
 * (JumpLines_NextJump: Kirby's and Jigglypuff's the one they're on, so their
 * line moves down and its dots thin out as they jump), dotted in line color
 * `color` lightened (JumpLines_DrawSpans, SHADE_LIGHT), as the Hop Peak Lines'
 * highest double jump. */
static inline void DJSweetspot_Draw(const FighterData *ft, const DJLedge *ledges, int count, int color) {
    JumpSpan spans[JUMP_LINES_MULTI];
    int jump = JumpLines_NextJump(ft), lines = 0;
    for (int i = 0; i < count; ++i) {
        if (DJSweetspot_Span(ft, jump, &ledges[i], &spans[lines])) ++lines;
        if (lines == JUMP_LINES_MULTI || (i == count - 1 && lines)) {
            JumpLines_DrawSpans(spans, lines, color, SHADE_LIGHT);
            lines = 0;
        }
    }
}

#endif
