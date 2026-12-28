#ifndef TM_EDGE_CANCELS_H
#define TM_EDGE_CANCELS_H
/* Platform edge cancels (T14): where Fox's and Falco's side-B and Pikachu's and
 * Pichu's zips land on a platform and slide off its edge, which skips the
 * landing lag. Recovery Sweetspots draws them in Training Mode
 * (player_overlays_game.c), for every edge of the stage's platforms.
 *
 * - A bar on the platform: land in it, moving toward its edge and holding that
 *   way, and you slide off.
 * - Fox and Falco also get an outline in the air for each edge: start a full
 *   side-B at it with your feet in there, from a standstill, and you land in
 *   the bar. Zips come from too many places for one.
 *
 * scripts/edge_cancels.py has the rules, and measures the rows with the game's
 * own code. notes/EDGE-CANCELS.md has the research. */
#include "upb_guides.h"

/* In tenths: feet this far over the platform, and the nearest and farthest its
 * edge can be ahead. Between two rows, between their lines. */
typedef struct EdgeCancelRow { s16 up, near, far; } EdgeCancelRow;

// The rows are scripts/edge_cancels.py --write's.
#define EDGE_CANCEL_FOX_LANDS 16.0f
#define EDGE_CANCEL_FALCO_LANDS 13.2f
#define EDGE_CANCEL_PIKACHU_LANDS 4.4f
#define EDGE_CANCEL_PICHU_LANDS 16.1f
static const EdgeCancelRow EdgeCancel_Fox[] = {
    {-47, 635, 795},
    {-46, 651, 795},
    {-45, 667, 797},
    {-43, 682, 815},
    {-41, 696, 817},
    {-38, 710, 819},
    {-34, 723, 821},
    {-29, 735, 822},
    {-23, 747, 824},
    {-17, 758, 825},
    {-10, 768, 827},
    {-2, 778, 828},
    {7, 786, 829},
    {17, 794, 830},
    {28, 802, 831},
    {40, 809, 832},
    {52, 815, 833},
    {66, 820, 834},
    {80, 824, 835},
    {95, 828, 835},
    {111, 832, 836},
    {127, 834, 836},
};
static const EdgeCancelRow EdgeCancel_Falco[] = {
    {-56, 568, 700},
    {-55, 585, 700},
    {-54, 600, 717},
    {-52, 615, 720},
    {-49, 630, 736},
    {-46, 643, 739},
    {-42, 656, 754},
    {-37, 669, 756},
    {-31, 680, 757},
    {-25, 691, 759},
    {-17, 701, 760},
    {-9, 711, 761},
    {0, 720, 763},
    {10, 728, 764},
    {21, 735, 765},
    {33, 742, 766},
    {46, 748, 767},
    {60, 753, 768},
    {74, 758, 768},
    {89, 762, 769},
    {105, 765, 769},
    {122, 767, 770},
};
// End of the rows.

/* Randall is narrower, and never still. */
#define EDGE_CANCEL_WIDTH 20.f
#define EDGE_CANCEL_PLATFORMS 8
#define EDGE_CANCEL_BAR_WIDTH 24
#define EDGE_CANCEL_LINE_WIDTH 10

typedef struct EdgeCancelPlatform { float left, right, y; } EdgeCancelPlatform;

/* Every level one-way platform that's there now, live, so Fountain of Dreams'
 * are where they've moved to. */
static inline int EdgeCancel_Platforms(EdgeCancelPlatform *out, int max) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    int count = 0;
    if (!stage || !lines || !verts)
        return 0;
    for (int i = 0; i < stage->line_num && count < max; ++i) {
        CollLineDesc *line = lines[i].desc;
        // native MapLine.lo_flags LINE_FLAG_PLATFORM is 0x0100
        if (!line || !line->is_floor || line->disabled || !(((u8 *)line)[0xE] & 1)
            || !GrColl_CheckIfLineEnabled(i)
            || line->vert_prev < 0 || line->vert_next < 0
            || line->vert_prev >= stage->vert_num || line->vert_next >= stage->vert_num)
            continue;
        Vec2 a = verts[line->vert_prev].pos_curr, b = verts[line->vert_next].pos_curr;
        float left = fmin(a.X, b.X), right = fmax(a.X, b.X);
        if (right - left < EDGE_CANCEL_WIDTH || fabs(a.Y - b.Y) > .5f)
            continue;
        out[count++] = (EdgeCancelPlatform) { left, right, a.Y };
    }
    return count;
}

/* One edge of a platform, side being 1 for its right one and -1 for its left:
 * he slides off it moving that way. */
static inline void EdgeCancel_DrawEdge(const EdgeCancelRow *rows, int count, float lands, Vec2 edge, float side,
                                       GXColor color, int bar) {
    DrawLine((Vec2) { edge.X - side * lands, edge.Y }, edge, color, bar, true);
    if (!count)
        return;
    GUIDE_START(count * 2 + 1, (GFX_Params) { .shape = GX_LINESTRIP, .size = EDGE_CANCEL_LINE_WIDTH, .no_depth = true });
    for (int i = 0; i <= count * 2; ++i) { // Up the near side, down the far one and back.
        bool up = i < count || i == count * 2;
        const EdgeCancelRow *row = &rows[i == count * 2 ? 0 : i < count ? i : count * 2 - 1 - i];
        GFX_AddVtx(edge.X - side * (up ? row->near : row->far) * .1f, edge.Y + row->up * .1f, 0, color);
    }
}

/* ft's at every platform edge, in the move's color. The bars are thin while the
 * Edge Cancel Overlay's dots are on the same floors, so those stand out. Draw
 * with the match camera current. */
static inline void EdgeCancels_Draw(FighterData *ft, GXColor side_b, GXColor up_b, bool thin) {
    const EdgeCancelRow *rows = 0;
    int count = 0;
    float lands;
    switch (ft->kind) {
        case FTKIND_FOX: rows = EdgeCancel_Fox, count = countof(EdgeCancel_Fox), lands = EDGE_CANCEL_FOX_LANDS; break;
        case FTKIND_FALCO: rows = EdgeCancel_Falco, count = countof(EdgeCancel_Falco), lands = EDGE_CANCEL_FALCO_LANDS; break;
        case FTKIND_PIKACHU: lands = EDGE_CANCEL_PIKACHU_LANDS; break;
        case FTKIND_PICHU: lands = EDGE_CANCEL_PICHU_LANDS; break;
        default: return;
    }
    GXColor color = rows ? side_b : up_b;
    int bar = thin ? EDGE_CANCEL_LINE_WIDTH : EDGE_CANCEL_BAR_WIDTH;
    EdgeCancelPlatform platforms[EDGE_CANCEL_PLATFORMS];
    int found = EdgeCancel_Platforms(platforms, EDGE_CANCEL_PLATFORMS);
    for (int i = 0; i < found; ++i) {
        EdgeCancelPlatform *p = &platforms[i];
        EdgeCancel_DrawEdge(rows, count, lands, (Vec2) { p->left, p->y }, -1, color, bar);
        EdgeCancel_DrawEdge(rows, count, lands, (Vec2) { p->right, p->y }, 1, color, bar);
    }
}

#endif
