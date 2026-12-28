/* Standalone Slippi NTSC 1.02 Recovery Sweetspots, for whoever's on screen:
 * Training Mode's global Recovery Sweetspots on Everyone. Where to start every
 * recovery from to grab the ledge, at both ledges of the six legal stages, for
 * each character in the match in their port's color. src/recovery_spots.h,
 * which Training Mode draws it with, has every mark. The per-character codes
 * beside this one are the same marks, recorded
 * (scripts/build_recovery_sweetspots_gecko.py).
 *
 * It keeps nothing between frames: each draw reads the stage and the fighters
 * as the game has them, so Slippi's rollback, which resimulates frames without
 * drawing them, needs nothing done. No Training Mode exports; it only reads
 * game state and draws. */
#include "../../MexTK/mex.h"
/* upb_guides.h's natives, by address. */
#define atan2 ((float (*)(float, float))0x80022C30)
#define cos ((float (*)(float))0x80326240)
#define sin ((float (*)(float))0x803263D4)
#define sqrtf ((float (*)(float))0x8000D5BC)
static void begin(int count, int shape, int size);
#define GUIDE_START(count, ...) do { GFX_Params p_ = __VA_ARGS__; begin(count, p_.shape, p_.size); } while (0)
#include "../../src/recovery_spots.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
#define PlayerGObj ((GOBJ *(*)(int))0x80034110) /* Player_GetEntity: the port's active fighter */
#define StageID ((int (*)(void))0x80225194)
#define LineLeft ((void (*)(int, Vec3 *))0x80053ECC)
#define LineRight ((void (*)(int, Vec3 *))0x80053DA4)
#define ClearVtxDesc ((void (*)(void))0x8036C244)
#define SetCurrentMtx ((void (*)(int))0x80341510)
#define CObjCurrent ((void *(*)(void))0x8036A288)
#define CObjViewingMtx ((void (*)(void *, Mtx))0x803695F0)
#define LoadPosMtxImm ((void (*)(Mtx, int))0x80341494)
#define SetLineWidth ((void (*)(int, int))0x80361A74)
#define SetPointSize ((void (*)(int, int))0x80361C60)
#define SetupRenderMode ((void (*)(int))0x8036199C)
#define SetZMode ((void (*)(int, int, int))0x80361BB8)
#define SetVtxAttrFmt ((void (*)(int, int, int, int, int))0x8033C414)
#define SetVtxDesc ((void (*)(int, int))0x8033BF00)
#define SetCullMode ((void (*)(int))0x80361AD8)
#define Begin ((void (*)(int, int, int))0x8033D0DC)
#define PORTS 6

/* Training Mode's GFX_Start, with depth testing off so the stage never hides
 * any of it. */
static __attribute__((noinline)) void begin(int count, int shape, int size) {
    Mtx mtx;
    ClearVtxDesc();
    SetCurrentMtx(0);
    CObjViewingMtx(CObjCurrent(), mtx);
    LoadPosMtxImm(mtx, 0);
    SetLineWidth(size, 5);
    SetPointSize(size, 5);
    SetupRenderMode(0x68000002);
    SetZMode(GX_DISABLE, GX_ALWAYS, GX_DISABLE);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_POS, GX_POS_XYZ, GX_F32, 0);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_CLR0, GX_CLR_RGBA, GX_RGBA8, 0);
    SetVtxDesc(GX_VA_POS, GX_DIRECT);
    SetVtxDesc(GX_VA_CLR0, GX_DIRECT);
    SetCullMode(0);
    Begin(shape, GX_VTXFMT0, count);
}

/* Both ledges of a legal stage (player_overlays_game.c's LegalLedges). */
static int stage_ledges(Vec2 ledges[2]) {
    static const u8 lines[][3] = { /* The stage, and its ledges' line IDs. */
        { GRKINDEXT_IZUMI, 0x03, 0x07 }, { GRKINDEXT_PSTAD, 0x33, 0x36 }, { GRKINDEXT_STORY, 0x02, 0x06 },
        { GRKINDEXT_OLDPU, 0x03, 0x05 }, { GRKINDEXT_BATTLE, 0x00, 0x05 }, { GRKINDEXT_FD, 0x00, 0x02 },
    };
    int stage = StageID();
    for (int i = 0; i < countof(lines); ++i) {
        if (lines[i][0] != stage) continue;
        Vec3 left, right;
        LineLeft(lines[i][1], &left);
        LineRight(lines[i][2], &right);
        ledges[0] = (Vec2) { left.X, left.Y };
        ledges[1] = (Vec2) { right.X, right.Y };
        return 1;
    }
    return 0;
}

/* player_overlays_game.c's DrawRecoverySpots for everyone, behind the fighters
 * and items (laser_lines.h's LINES_GX_LINK and LINES_GX_PASS). Two on one
 * character share a set, in the first's color. */
static void draw(GOBJ *gobj, int pass) {
    static const GXColor ports[PORTS] = {
        { 0xff, 0x46, 0x46, 0xff }, { 0x50, 0x8c, 0xff, 0xff }, { 0xff, 0xd2, 0x28, 0xff },
        { 0x46, 0xd2, 0x5a, 0xff }, { 0xb4, 0xb4, 0xb4, 0xff }, { 0xb4, 0xb4, 0xb4, 0xff },
    };
    Vec2 ledges[2];
    unsigned drawn = 0;
    if (pass != 0 || !stage_ledges(ledges)) return;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        FighterData *ft = fighter ? fighter->userdata : 0;
        if (!ft || ft->kind < 0 || ft->kind > FTKIND_ROY || drawn >> ft->kind & 1) continue;
        drawn |= 1u << ft->kind;
        for (int side = 0; side < 2; ++side)
            RecoverySpots_Draw(ft, ledges[side], side * 2 - 1, &ports[port], 0, ports[port]);
    }
}

void gecko_match_start(void) {
    GOBJ *gobj = GObjCreate(0, 7, 0);
    if (gobj) GObjAddGXLink(gobj, draw, 4, 0);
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
