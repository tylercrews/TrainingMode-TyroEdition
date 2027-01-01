/* Standalone Slippi NTSC 1.02 Recovery Punish Timing: Training Mode's global
 * setting of that name. While a character recovers it's green while it can be
 * hit without the recovery hitting back, magenta while it would and cyan while
 * it can't be hit, under a fuse that burns through the move's windows, so you
 * can see the next one coming. Every fighter also gets a fuse for the ledge or
 * respawn invincibility it has left.
 *
 * src/recovery_punish.h, which Training Mode draws them with, has the moves
 * and the fuses, and src/ledge_timing.h the getups, attacks, rolls and jumps
 * from the ledge. It only reads game state and draws. No Training Mode exports
 * or heap use. */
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
/* The effective hurt status, from both script and game code. */
#define HurtStatus ((int (*)(GOBJ *))0x8007B868)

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

/* The Invincibility Overlay's whole-body invincibility or intangibility. */
static int protected(GOBJ *obj) {
    FighterData *ft = obj->userdata;
    if (HurtStatus(obj) > 0) return 1;
    /* SetAllHurtCapsules does not set the status: count it when no capsule is vulnerable. */
    if (!ft->hurt_num || ft->hurt_num > countof(ft->hurtbox)) return 0;
    for (unsigned i = 0; i < ft->hurt_num; ++i)
        if (ft->hurtbox[i].state <= 0) return 0;
    return 1;
}

extern void native_draw(GOBJ *, int);
void gecko_draw(GOBJ *obj, int pass) {
    FighterData *ft = obj->userdata;
    if (!ft) { native_draw(obj, pass); return; }
    RecoveryMove storage;
    RecoveryNow now = Recovery_Now(ft);
    if (!now.move) now = Ledge_Now(ft, &storage);
    RecoveryNow fuse = now.move ? now : Throw_Now(ft, &storage); /* A throw has no tint. */
    InvFuse inv = InvFuse_Left(ft, fuse);
    if (!fuse.move && inv.left <= 0) { native_draw(obj, pass); return; }
    /* Before the fighter's own model, so it draws over them. The game draws the
     * model only on the calls with the camera's flag at 0, so this is once a
     * frame. */
    if (pass == FUSE_GX_PASS && FUSE_CameraFlag() == 0) {
        if (fuse.move) RecoveryFuse_Draw(ft, fuse);
        if (inv.left > 0) InvFuse_Draw(ft, inv, fuse);
    }
    /* The invincibility has no tint of its own, so the Invincibility Overlay's
     * and Stoplight's still show. */
    if (!now.move) { native_draw(obj, pass); return; }
    /* The Invincibility Stoplight's composition: replace the selected tint for
     * this draw only, then restore all three native color structures, so
     * whatever another code set is what gets restored. */
    ColorOverlay saved[3];
    __builtin_memcpy(saved, ft->color, sizeof(saved));
    unsigned selected = ft->color[0].colanim ? 0 : 1;
    for (unsigned i = 0; i < 3; ++i) ft->color[i].color_enable = 0;
    ft->color[selected].hex = Recovery_Tint(now, protected(obj));
    ft->color[selected].color_enable = 1;
    native_draw(obj, pass);
    __builtin_memcpy(ft->color, saved, sizeof(saved));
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
