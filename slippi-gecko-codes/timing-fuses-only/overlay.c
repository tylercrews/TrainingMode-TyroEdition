/* Standalone Slippi NTSC 1.02 Timing Fuses Only: the fuses of Training Mode's
 * Recovery Punish Timing and Smash Attack Timing, without the tint those put
 * on the character, which was overwhelming to play with. One for the recovery
 * or smash attack a fighter is doing and one for the ledge or respawn
 * invincibility it has left, lined up when it has both, as Training Mode draws
 * them (recovery_punish_game.c's RecoveryPunish_GX).
 *
 * src/recovery_punish.h, src/ledge_timing.h and src/smash_timing.h, which
 * Training Mode draws them with, have the moves and the fuses. It only reads game state and draws. No
 * Training Mode exports or heap use. */
#include "../../MexTK/mex.h"

#define ClearVtxDesc ((void (*)(void))0x8036C244)
#define SetCurrentMtx ((void (*)(int))0x80341510)
#define CObjCurrent ((void *(*)(void))0x8036A288)
#define CObjViewingMtx ((void (*)(void *, Mtx))0x803695F0)
#define LoadPosMtxImm ((void (*)(Mtx, int))0x80341494)
#define SetupRenderMode ((void (*)(int))0x8036199C)
#define SetZMode ((void (*)(int, int, int))0x80361BB8)
#define SetVtxAttrFmt ((void (*)(int, int, int, int, int))0x8033C414)
#define SetVtxDesc ((void (*)(int, int))0x8033BF00)
#define SetCullMode ((void (*)(int))0x80361AD8)
#define Begin ((void (*)(int, int, int))0x8033D0DC)
/* recovery_punish.h's native, mpCheckMultiple. */
#define GrColl_RaycastMultiple \
    ((int (*)(float, float, float, float, Vec3 *, int *, int *, Vec3 *, int, int, int))0x80051EC8)

/* Tyro's GFX_Start for quads, with depth testing off so the stage never hides
 * them. */
static void begin(int count) {
    Mtx mtx;
    ClearVtxDesc();
    SetCurrentMtx(0);
    CObjViewingMtx(CObjCurrent(), mtx);
    LoadPosMtxImm(mtx, 0);
    SetupRenderMode(0x68000002);
    SetZMode(GX_DISABLE, GX_ALWAYS, GX_DISABLE);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_POS, GX_POS_XYZ, GX_F32, 0);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_CLR0, GX_CLR_RGBA, GX_RGBA8, 0);
    SetVtxDesc(GX_VA_POS, GX_DIRECT);
    SetVtxDesc(GX_VA_CLR0, GX_DIRECT);
    SetCullMode(0);
    Begin(GX_QUADS, GX_VTXFMT0, count);
}
#define FUSE_BEGIN(count) begin(count)
#include "../../src/ledge_timing.h"
#include "../../src/throw_timing.h"
#include "../../src/smash_timing.h"

extern void native_draw(GOBJ *, int);
void gecko_draw(GOBJ *obj, int pass) {
    FighterData *ft = obj->userdata;
    /* Before the fighter's own model, so it draws over them. The game draws the
     * model only on the calls with the camera's flag at 0, so this is once a
     * frame. */
    if (ft && pass == FUSE_GX_PASS && FUSE_CameraFlag() == 0) {
        RecoveryMove storage;
        RecoveryNow now = Recovery_Now(ft);
        if (!now.move) now = Ledge_Now(ft, &storage);
        if (!now.move) now = Throw_Now(ft, &storage);
        if (!now.move) now = Smash_Now(ft, &storage);
        if (now.move) RecoveryFuse_Draw(ft, now);
        InvFuse inv = InvFuse_Left(ft, now);
        if (inv.left > 0) InvFuse_Draw(ft, inv, now);
    }
    native_draw(obj, pass);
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
