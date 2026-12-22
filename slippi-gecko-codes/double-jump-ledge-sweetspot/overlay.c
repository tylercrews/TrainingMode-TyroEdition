/* Standalone Slippi NTSC 1.02 Double Jump Ledge Sweetspot: Training Mode's
 * global DJ Sweetspot (You). Under every ledge, for each fighter that's yours
 * (online, the local player's; offline, every human's), a light red dotted
 * line where its double jump's rings show when it grabs the ledge at the jump's
 * peak, as low as they can be, out and in under the stage as far as the jump
 * can drift to the ledge from, and a short one at the ledge where that jump's
 * Double Jump Height line is, to line the two up. All of it behind the fighters and items.
 * src/dj_sweetspot.h, which Training Mode draws it with, has the rule, the
 * jumps' tables and the ledge search.
 *
 * It keeps nothing between frames: each draw reads the stage and the fighters
 * as the game has them, so Slippi's rollback, which resimulates frames without
 * drawing them, needs nothing done. No Training Mode exports; it only reads
 * game state and draws. */
#include "../../MexTK/mex.h"
/* dj_sweetspot.h's native, by address. */
#define Stage_GetExternalID ((int (*)(void))0x80225194)
#include "../../src/dj_sweetspot.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
#define PlayerGObj ((GOBJ *(*)(int))0x80034110) /* Player_GetEntity: the port's active fighter */
#define SlotType ((int (*)(int))0x8003241C)      /* PlayerBlock_LoadSlotType: 0 human, 1 CPU */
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

/* Online (Slippi's in-game scene, major 8 minor 2, with its buffer), only the
 * local player's port; otherwise a human's, not a CPU's. */
static int yours(int port) {
    unsigned scene = SCENE;
    unsigned char *online = ONLINE_DATA;
    if (scene >> 24 == 8 && (scene & 0xFF) == 2 && online) return online[0] == port;
    return SlotType(port) == 0;
}

/* Training Mode's GFX_Start for lines, with depth testing off so the stage
 * never hides them. */
static void begin(int count) {
    Mtx mtx;
    ClearVtxDesc();
    SetCurrentMtx(0);
    CObjViewingMtx(CObjCurrent(), mtx);
    LoadPosMtxImm(mtx, 0);
    SetLineWidth(PEAK_LINE_WIDTH, 5);
    SetupRenderMode(0x68000002);
    SetZMode(GX_DISABLE, GX_ALWAYS, GX_DISABLE);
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

/* A line's dots, its jump's, fitted to its ends (jump_lines.h's
 * JumpLines_DrawSpans); how many vertices. */
static int dots(const JumpSpan *l, unsigned rgba, void (*out)(float x, float y, unsigned rgba)) {
    float space;
    int gaps = PeakFit(l->total, &PeakDots[l->jump], &space);
    return PeakFitted(l->left, l->left + l->total, l->y, &PeakDots[l->jump], gaps, space, rgba, out);
}

/* The fighter's line under each ledge and the mark at it, for its next jump in
 * the air, in one batch, in the Double Jump Lines' default color lightened: DJSweetspot_Draw,
 * without Training Mode's GFX_Start. */
static void lines(const FighterData *ft, const DJLedge *ledges, int count) {
    JumpSpan spans[DJ_SWEETSPOT_LEDGES * 2];
    GXColor c = ShadedColor(TM_LINE_DOUBLE_JUMP_DEFAULT, SHADE_LIGHT);
    unsigned rgba = (unsigned)c.r << 24 | c.g << 16 | c.b << 8 | c.a;
    int jump = JumpLines_NextJump(ft), vertices = 0;
    for (int i = 0; i < count; ++i) { /* Never false: the kind's in the cast. */
        DJSweetspot_Span(ft, jump, &ledges[i], &spans[i * 2]);
        DJSweetspot_Mark(ft, &ledges[i], &spans[i * 2 + 1]);
    }
    for (int i = 0; i < count * 2; ++i) vertices += dots(&spans[i], 0, 0);
    begin(vertices);
    for (int i = 0; i < count * 2; ++i) dots(&spans[i], rgba, vertex);
}

/* player_overlays_game.c's DrawDJSweetspots: each of your fighters, once per
 * character and jump, so two humans on one character share their lines unless
 * they're Kirbys or Jigglypuffs on different jumps. Behind the fighters and
 * items (laser_lines.h's LINES_GX_LINK and LINES_GX_PASS). */
static void draw(GOBJ *gobj, int pass) {
    if (pass != LINES_GX_PASS) return;
    DJLedge ledges[DJ_SWEETSPOT_LEDGES];
    int count = DJSweetspot_Ledges(ledges, DJ_SWEETSPOT_LEDGES), drawn[PORTS], drawns = 0;
    if (!count) return;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        if (!ft || !JumpLines_Cast(ft) || !yours(port)) continue;
        int key = ft->kind * JUMP_LINES_MULTI + JumpLines_NextJump(ft), seen = 0;
        for (int i = 0; i < drawns; ++i) seen |= drawn[i] == key;
        if (seen) continue;
        drawn[drawns++] = key;
        lines(ft, ledges, count);
    }
}

void gecko_match_start(void) {
    GOBJ *gobj = GObjCreate(0, 7, 0);
    if (gobj) GObjAddGXLink(gobj, draw, LINES_GX_LINK, 0);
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
