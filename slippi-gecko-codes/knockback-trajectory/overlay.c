/* Standalone Slippi NTSC 1.02 Knockback Trajectory: Training Mode's global
 * Knockback Trajectory. For every fighter, from the end of a hit's hitlag
 * (when the game has applied the DI): where its knockback carries it, magenta
 * while it can't act and red after, to where the knockback runs out, with an
 * X where a tumble lands in a knockdown, or a circle around a ledge it would
 * grab. All of it behind the fighters and
 * items. src/kb_trajectory.h, which Training Mode draws it with, has the
 * flight and how DI works.
 *
 * It keeps nothing between frames: each draw works the flight out again from
 * the fighter as the game has it, so Slippi's rollback, which resimulates
 * frames without drawing them, needs nothing done. No Training Mode exports;
 * it only reads game state and draws. */
#include "../../MexTK/mex.h"
/* kb_trajectory.h's natives, by address. */
#define sqrtf ((float (*)(float))0x8000D5BC)
#define GrColl_RaycastMultiple \
    ((int (*)(float, float, float, float, Vec3 *, int *, int *, Vec3 *, int, int, int))0x80051EC8) /* mpCheckMultiple */
#define GrColl_SearchLedgeLeft ((int (*)(CollData *, int *))0x80044164)
#define GrColl_SearchLedgeRight ((int (*)(CollData *, int *))0x800443C4)
#define GrColl_GetGroundLineEndLeft ((void (*)(int, Vec3 *))0x80053ECC)
#define GrColl_GetGroundLineEndRight ((void (*)(int, Vec3 *))0x80053DA4)
#define Fighter_GetCurrentAnimLength ((float (*)(GOBJ *))0x8006F484)
#define Fighter_GetSubcharGObj ((GOBJ *(*)(int, int))0x8003418C) /* 1 is Nana */
#include "../../src/kb_trajectory.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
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

#define PORTS 6
/* Training Mode's width and alpha (kb_trajectory_game.c): 3 pixels, in sixths. */
#define LINE_WIDTH 18
#define LINE_ALPHA 220
/* Training Mode's palette Magenta and Red (OSD_PaletteColor's
 * TM_COLOR_MAGENTA and TM_COLOR_RED), at LINE_ALPHA, premultiplied. */
#define STUN_COLOR 0xFF50FFFFu
#define FREE_COLOR 0xFF4646FFu
#define PREMULTIPLIED(c) \
    {(c >> 24) * LINE_ALPHA / 255, (c >> 16 & 255) * LINE_ALPHA / 255, (c >> 8 & 255) * LINE_ALPHA / 255, LINE_ALPHA}
/* Behind the fighters and items: GX link 4 on pass 0, which the match camera
 * draws before the fighters' link 5 and the items' link 6, as Training Mode's
 * LINES_GX_LINK and LINES_GX_PASS (src/laser_lines.h). */
#define GX_LINK 4
#define GX_PASS 0

/* Training Mode's GFX_Start for lines, with depth testing off so the stage
 * never hides them. */
static void begin(int count) {
    Mtx mtx;
    ClearVtxDesc();
    SetCurrentMtx(0);
    CObjViewingMtx(CObjCurrent(), mtx);
    LoadPosMtxImm(mtx, 0);
    SetLineWidth(LINE_WIDTH, 5);
    SetupRenderMode(0x68000002);
    SetZMode(GX_DISABLE, GX_ALWAYS, GX_DISABLE);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_POS, GX_POS_XYZ, GX_F32, 0);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_CLR0, GX_CLR_RGBA, GX_RGBA8, 0);
    SetVtxDesc(GX_VA_POS, GX_DIRECT);
    SetVtxDesc(GX_VA_CLR0, GX_DIRECT);
    SetCullMode(0);
    Begin(GX_LINES, GX_VTXFMT0, count);
}

static void vertex(float x, float y, GXColor color) {
    gx_pipe->d.F32 = x;
    gx_pipe->d.F32 = y;
    gx_pipe->d.F32 = 0;
    gx_pipe->d.U8 = color.r;
    gx_pipe->d.U8 = color.g;
    gx_pipe->d.U8 = color.b;
    gx_pipe->d.U8 = color.a;
}

/* Each fighter's flight, every port's and Nana, but not one that's invisible. */
static void draw(GOBJ *gobj, int pass) {
    if (pass != GX_PASS) return;
    GXColor stun = PREMULTIPLIED(STUN_COLOR), actionable = PREMULTIPLIED(FREE_COLOR);
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) {
            GOBJ *fighter = Fighter_GetSubcharGObj(ply, ms);
            FighterData *ft = fighter ? fighter->userdata : 0;
            if (!ft || (ms && ft->kind != FTKIND_NANA) || ft->flags.invisible) continue;
            KBTPath path;
            if (!KBT_Plan(ft, &path)) continue;
            begin(KBT_Emit(&path, 0, stun, actionable));
            KBT_Emit(&path, vertex, stun, actionable);
        }
}

void gecko_match_start(void) {
    GOBJ *gobj = GObjCreate(0, 7, 0);
    if (gobj) GObjAddGXLink(gobj, draw, GX_LINK, 0);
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
