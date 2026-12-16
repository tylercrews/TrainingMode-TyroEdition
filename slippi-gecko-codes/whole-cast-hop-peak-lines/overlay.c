/* Standalone Slippi NTSC 1.02 Hop Peak Lines for the whole cast: Grabs-ercise's
 * Hop Peak Lines (its Jump Lines submenu), in its default colors. On the six
 * legal stages, for each fighter that's yours (online, the local player's;
 * offline, every human's), it draws two dashed lines over the main floor and
 * each platform: sky blue at the top of the character at a short hop's peak,
 * in short dashes close together, and gray at a full hop's, in long dashes far
 * apart. For Fox and Falco they're where the highest laser each
 * hop can shoot flies, as in the events. Like the events, each is darker over the main
 * floor and lighter over the top platform (src/laser_lines.h's ShadedColor).
 * Fighters, items and anything else solid in front of the plane they move in
 * draw over the lines, as they do over the Up-B Overlay's gap fill.
 * Each goes only as far past its floor's ends as the character drifts by the
 * hop's peak (T12: the events' HopReach), flat at the floor's height (the
 * events follow Yoshi's Story's ramps and Fountain's lips, and stop at walls;
 * this doesn't), the platforms' from their live collision lines. Lines of one
 * hop and shade that meet, as high within MERGE, are one, as src/hop_reach.h's
 * Hop_Merge draws them, and each is fitted to its ends (PeakFit, PeakFitted),
 * as the Hop Peak Lines codes draw them.
 * Above them all, a light red dotted line at the highest double jump: from a
 * full hop's apex off the highest floor there is now (the top platform,
 * Stadium's side ones, or the main floor), as src/jump_lines.h's
 * JumpLines_DrawHops draws it, in the Double Jump Lines default, red,
 * lightened as over the top platform. It goes only as far past that floor's
 * ends as the full hop and then the double jump drift out by their peaks
 * (T12), cut to the blast zones. Kirby and Jigglypuff get five, one for each
 * of their jumps in the air, each from the last one's apex, each wider by its
 * jump's drift (a V), the first densely dotted and the rest in groups of 2 to
 * 5, each fitted to its ends (PeakFit, PeakFitted).
 * The dashes and dots are src/peak_dashes.h's, as in the events.
 * tables.h, which scripts/whole_cast_hop_peak_lines.py writes from the ISO,
 * has the heights, how far each line reaches and the stages. No Training
 * Mode exports; it only reads game state and draws. */
#include "../../MexTK/mex.h"
#include "tables.h"
#include "../../src/peak_dashes.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
#define PlayerGObj ((GOBJ *(*)(int))0x80034110)     /* Player_GetEntity: the port's active fighter */
#define SlotType ((int (*)(int))0x8003241C)          /* PlayerBlock_LoadSlotType: 0 human, 1 CPU */
#define StageID ((int (*)(void))0x80225194)          /* Stage_GetExternalID */
#define BlastzoneLeft ((float (*)(void))0x80224B50)  /* Stage_GetBlastzoneLeft */
#define BlastzoneRight ((float (*)(void))0x80224B38) /* Stage_GetBlastzoneRight */
#define LineEnabled ((int (*)(int))0x80054ED8)       /* GrColl_CheckIfLineEnabled: on, and not hidden */
#define ClearVtxDesc ((void (*)(void))0x8036C244)
#define SetCurrentMtx ((void (*)(int))0x80341510)
#define CObjCurrent ((void *(*)(void))0x8036A288)
#define CObjViewingMtx ((void (*)(void *, Mtx))0x803695F0)
#define LoadPosMtxImm ((void (*)(Mtx, int))0x80341494)
#define SetLineWidth ((void (*)(int, int))0x80361A74)
#define SetupRenderMode ((void (*)(int))0x8036199C)
#define SetZMode ((void (*)(int, int, int))0x80361BB8)
#define SetVtxAttrFmt ((void (*)(int, int, int, int, int))0x8033C414)
#define SetVtxDesc ((void (*)(int, int))0x8033BF00)
#define SetCullMode ((void (*)(int))0x80361AD8)
#define Begin ((void (*)(int, int, int))0x8033D0DC)

#define SCENE (*(volatile unsigned *)0x80479D30) /* major, pending, previous, minor */
#define ONLINE_DATA R13_PTR(-0x49E4)           /* Slippi's online data buffer: its first byte is the local port */
#define PORTS 6
#define FLOORS (1 + PLATFORMS)
#define LINE_WIDTH 12 /* 2 pixels, in sixths: laser_lines.h's PEAK_LINE_WIDTH */
#define ALPHA 230     /* and PEAK_ALPHA */
#define SUNK 1.f      /* and SUNK_PLATFORM: a platform closer than this to the main floor is sunk */
#define MERGE .5f     /* hop_reach.h's HOP_MERGE: lines and floors this close in height are as high */
#define JOIN .05f     /* and HOP_JOIN: lines' ends this close meet */
enum { SHADE_DARK, SHADE_BASE, SHADE_LIGHT };

/* The short hop's, the full hop's and the double jump's colors, the events'
 * defaults: Sky Blue, Gray and Red (laser_lines.h's LineColors). */
enum { COLOR_SHORT_HOP, COLOR_FULL_HOP, COLOR_DOUBLE_JUMP };
static const unsigned char line_rgb[3][3] = {{120, 200, 255}, {160, 160, 160}, {255, 70, 70}};

/* Online (Slippi's in-game scene, major 8 minor 2, with its buffer), only the
 * local player's port; otherwise a human's, not a CPU's. */
static int yours(int port) {
    unsigned scene = SCENE;
    unsigned char *online = ONLINE_DATA;
    if (scene >> 24 == 8 && (scene & 0xFF) == 2 && online) return online[0] == port;
    return SlotType(port) == 0;
}

/* laser_lines.h's ShadedColor, as RGBA: 3/5 of each channel over the main
 * floor, halfway to white over the top platform, at alpha 230, premultiplied. */
static unsigned shaded(int color, int shade) {
    unsigned rgba = ALPHA;
    for (int i = 0; i < 3; ++i) {
        int v = line_rgb[color][i];
        v = shade == SHADE_DARK ? v * 3 / 5 : shade == SHADE_LIGHT ? v + (255 - v) / 2 : v;
        rgba |= (unsigned)(v * ALPHA / 255) << (24 - 8 * i);
    }
    return rgba;
}

/* Each floor: its height, its shade, and where it ends (x0 left, x1 right). */
typedef struct Floor { float y; int shade; float x0, x1; } Floor;

/* The main floor (dark), with the stage's ends for it (its base layout's on
 * Stadium), then each of the stage's platforms whose line the game has on
 * (Stadium turns its own off while it's transformed), from where its ends are
 * now, so Fountain's follow its side platforms. One across the middle is the
 * top platform (light), one on a side a side platform (base), and one sunk
 * into the stage (a hidden Fountain platform) has none. */
static int floors(const HopStage *stage, Floor *out) {
    int count = 0;
    out[count++] = (Floor){stage->main, SHADE_DARK, stage->left, stage->right};
    for (int i = 0; i < PLATFORMS; ++i) {
        int id = stage->lines[i];
        if (id == NO_LINE || !LineEnabled(id)) continue;
        CollLine *lines = *stc_collline;
        CollVert *verts = *stc_collvert;
        if (!lines || !verts || !lines[id].desc) continue;
        Vec2 a = verts[lines[id].desc->vert_prev].pos_curr, b = verts[lines[id].desc->vert_next].pos_curr;
        float y = (a.Y + b.Y) * .5f, x0 = a.X < b.X ? a.X : b.X, x1 = a.X < b.X ? b.X : a.X;
        if (y < stage->main + SUNK) continue;
        out[count++] = (Floor){y, (a.X < 0 && b.X < 0) || (a.X > 0 && b.X > 0) ? SHADE_BASE : SHADE_LIGHT, x0, x1};
    }
    return count;
}

/* A hop's line from left to right at y, hop 0 the short hop's and 1 the full
 * hop's, over a floor of shade. */
typedef struct Line { float left, right, y; int hop, shade; } Line;

/* The kind's two lines over each floor, the short hop's then the full hop's:
 * at its height plus the hop's, from its left end out as far as the hop drifts
 * by its peak (hop_reaches) to its right end out as far. Then those of one hop
 * and shade less than MERGE apart in height that overlap or meet (within JOIN)
 * are one, from the leftmost end to the rightmost, halfway between, until none
 * are (hop_reach.h's Hop_Merge): side platforms' lines meeting in the middle,
 * for a character that drifts far. Returns how many. */
static int hop_lines(int kind, const Floor *list, int n, Line *out) {
    int count = 0;
    for (int f = 0; f < n; ++f)
        for (int hop = 0; hop < 2; ++hop)
            out[count++] = (Line){list[f].x0 - hop_reaches[kind][hop], list[f].x1 + hop_reaches[kind][hop],
                                  list[f].y + hop_heights[kind][hop], hop, list[f].shade};
    for (int merged = 1; merged;) {
        merged = 0;
        for (int i = 0; i < count; ++i)
            for (int j = i + 1; j < count; ++j) {
                Line *a = &out[i], *b = &out[j];
                float dy = a->y - b->y;
                if (a->hop != b->hop || a->shade != b->shade || !(dy < MERGE && dy > -MERGE) ||
                    a->left > b->right + JOIN || b->left > a->right + JOIN)
                    continue;
                if (b->left < a->left) a->left = b->left;
                if (b->right > a->right) a->right = b->right;
                a->y = (a->y + b->y) * .5f;
                for (int k = j; k + 1 < count; ++k) out[k] = out[k + 1];
                --count;
                --j;
                merged = 1;
            }
    }
    return count;
}

/* Training Mode's stage overlay begin for lines, depth tested without writing
 * depth, as the Up-B Overlay's gap fill is: fighters, items and the stage's
 * front hide them, and the background behind doesn't. */
static void begin(int count) {
    Mtx mtx;
    ClearVtxDesc();
    SetCurrentMtx(0);
    CObjViewingMtx(CObjCurrent(), mtx);
    LoadPosMtxImm(mtx, 0);
    SetLineWidth(LINE_WIDTH, 5);
    SetupRenderMode(0x68000002);
    SetZMode(GX_ENABLE, GX_LEQUAL, GX_DISABLE);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_POS, GX_POS_XYZ, GX_F32, 0);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_CLR0, GX_CLR_RGBA, GX_RGBA8, 0);
    SetVtxDesc(GX_VA_POS, GX_DIRECT);
    SetVtxDesc(GX_VA_CLR0, GX_DIRECT);
    SetCullMode(0);
    Begin(GX_LINES, GX_VTXFMT0, count);
}

static void vertex(float x, float y, unsigned rgba) {
    gx_pipe->d.F32 = x;
    gx_pipe->d.F32 = y;
    gx_pipe->d.F32 = 0;
    gx_pipe->d.U8 = rgba >> 24;
    gx_pipe->d.U8 = rgba >> 16;
    gx_pipe->d.U8 = rgba >> 8;
    gx_pipe->d.U8 = rgba;
}

/* The kind's highest jumps' lines above the floor, and how many: everyone's
 * double jump from a full hop's apex, and Kirby's and Jigglypuff's five jumps
 * in the air, one after another (src/jump_lines.h's JumpLines.highest). And
 * how far each goes past the highest floor's ends, into *reach
 * (JumpLines.highest_reach). */
static const float *highest(int kind, int *count, const float **reach) {
    if (kind == FTKIND_KIRBY || kind == FTKIND_JIGGLYPUFF) {
        *count = MULTI_JUMPS;
        *reach = multi_reaches[kind == FTKIND_JIGGLYPUFF];
        return multi_heights[kind == FTKIND_JIGGLYPUFF];
    }
    *count = 1;
    *reach = &hop_reaches[kind][2];
    return &hop_heights[kind][2];
}

/* The line from left to right at y in pattern, fitted to its ends (PeakFit),
 * as the events' Hop_Dashes and JumpLines_DrawSpans draw theirs. Vertices as
 * PeakFitted gives them. */
static int fitted(float left, float right, float y, const PeakPattern *pattern, unsigned rgba,
                  void (*out)(float x, float y, unsigned rgba)) {
    float space;
    int gaps = PeakFit(right - left, pattern, &space);
    return PeakFitted(left, right, y, pattern, gaps, space, rgba, out);
}

/* Each character that's yours, once, in port order (two humans on the same
 * character share its lines), then on a legal stage each one's dashed hop
 * lines (hop_lines), then each one's dotted highest jumps over the highest
 * floor, each from x0 - reach to x1 + reach (the leftmost and rightmost ends
 * of the floors as high, within MERGE: both of Stadium's side platforms), cut
 * to the blast zones, in its jump's dots, in one GX_LINES batch. Every frame,
 * so Zelda's and Sheik's swap when they transform. */
static void draw(GOBJ *gobj, int pass) {
    if (pass != 2) return; /* The match camera draws three passes: the lines once. */
    int kinds[PORTS], count = 0;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        if (!fighter || !fighter->userdata) continue; /* none, or still being set up */
        int kind = ((FighterData *)fighter->userdata)->kind, seen = 0;
        if ((unsigned)kind >= HOP_KINDS || !yours(port)) continue;
        for (int i = 0; i < count; ++i) seen |= kinds[i] == kind;
        if (!seen) kinds[count++] = kind;
    }
    if (!count) return;
    int id = StageID();
    unsigned at = 0;
    while (at < countof(hop_stages) && hop_stages[at].id != id) ++at;
    if (at == countof(hop_stages)) return; /* Not a legal stage: the platform lines aren't known. */
    Floor list[FLOORS];
    Line hops[2 * FLOORS];
    int n = floors(&hop_stages[at], list), vertices = 0;
    float left = BlastzoneLeft(), right = BlastzoneRight(), top = list[0].y, x0 = right, x1 = left;
    const PeakPattern *patterns[2] = {&PeakShortHop, &PeakFullHop};
    for (int f = 0; f < n; ++f)
        if (list[f].y > top) top = list[f].y;
    for (int f = 0; f < n; ++f)
        if (list[f].y > top - MERGE) {
            if (list[f].x0 < x0) x0 = list[f].x0;
            if (list[f].x1 > x1) x1 = list[f].x1;
        }
    float from[PORTS][MULTI_JUMPS], to[PORTS][MULTI_JUMPS]; /* Each one's highest lines' ends. */
    for (int k = 0, jumps; k < count; ++k) {
        const float *reach;
        int lines = hop_lines(kinds[k], list, n, hops);
        for (int i = 0; i < lines; ++i) vertices += fitted(hops[i].left, hops[i].right, 0, patterns[hops[i].hop], 0, 0);
        highest(kinds[k], &jumps, &reach);
        for (int jump = 0; jump < jumps; ++jump) {
            from[k][jump] = x0 - reach[jump] < left ? left : x0 - reach[jump];
            to[k][jump] = x1 + reach[jump] > right ? right : x1 + reach[jump];
            vertices += fitted(from[k][jump], to[k][jump], 0, &PeakDots[jump], 0, 0);
        }
    }
    begin(vertices);
    for (int k = 0; k < count; ++k) {
        int lines = hop_lines(kinds[k], list, n, hops);
        for (int i = 0; i < lines; ++i)
            fitted(hops[i].left, hops[i].right, hops[i].y, patterns[hops[i].hop],
                   shaded(COLOR_SHORT_HOP + hops[i].hop, hops[i].shade), vertex);
    }
    unsigned light_red = shaded(COLOR_DOUBLE_JUMP, SHADE_LIGHT);
    for (int k = 0, jumps; k < count; ++k) {
        const float *reach, *lines = highest(kinds[k], &jumps, &reach);
        for (int jump = 0; jump < jumps; ++jump)
            fitted(from[k][jump], to[k][jump], top + lines[jump], &PeakDots[jump], light_red, vertex);
    }
}

void gecko_match_start(void) {
    GOBJ *gobj = GObjCreate(0, 7, 0);
    if (gobj) GObjAddGXLink(gobj, draw, 5, 0);
}

/* Freestanding GCC may emit these for structure copies. */
void memcpy(void *to, const void *from, int size) {
    unsigned char *d = to; const unsigned char *s = from;
    while (size--) *d++ = *s++;
}
void memset(void *to, int value, int size) {
    unsigned char *d = to;
    while (size--) *d++ = value;
}
