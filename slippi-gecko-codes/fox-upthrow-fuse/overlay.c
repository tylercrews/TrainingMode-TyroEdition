/* Standalone Slippi NTSC 1.02 Fox Upthrow Fuse: the one under Fox's feet in
 * Training Mode's Fox Upthrow Followup Practice (src/uthrow.c). It shows his
 * whole up throw and burns down to the first frame he can act on, with the last
 * YELLOW_FRAMES yellow. A heavier character makes it longer.
 *
 * src/throw_timing.h, which Training Mode uses too, has the frames. It only
 * reads game state and draws. No Training Mode exports or heap use. */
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
#include "../../src/throw_timing.h"

/* src/uthrow.c's. */
#define YELLOW_FRAMES 4
#define FUSE_DROP 5.f
#define UP_THROW (ASID_THROWHI - INV_THROW_FIRST)
static const GXColor fuse_red = {230, 50, 50, 230}, fuse_yellow = {230, 216, 0, 230};

static void draw_fuse(FighterData *ft) {
    float rate = ft->state.rate;
    if (ft->kind != FTKIND_FOX || ft->state_id != ASID_THROWHI || !(rate > .1f)) return;
    if (ft->flags.dead || ft->flags.sleep || ft->flags.invisible) return;
    int frames = Throw_Steps(rate, throw_moves[FTKIND_FOX][UP_THROW].frames), now = Throw_Steps(rate, ft->state.frame - rate / 2);
    if (now >= frames) return;
    float left = ft->phys.pos.X - frames * FUSE_UNIT / 2, right = left + frames * FUSE_UNIT, y = ft->phys.pos.Y - FUSE_DROP, z = ft->phys.pos.Z;
    float x = left + now * FUSE_UNIT, yellow = right - YELLOW_FRAMES * FUSE_UNIT;
    int red = now < frames - YELLOW_FRAMES;
    FUSE_BEGIN((3 + red) * 4);
    Fuse_Quad(left - FUSE_PAD, y - FUSE_SAFE_HALF - FUSE_PAD, right + FUSE_PAD, y + FUSE_SAFE_HALF + FUSE_PAD, z, fuse_backing);
    if (red) Fuse_Quad(x, y - FUSE_SAFE_HALF, yellow, y + FUSE_SAFE_HALF, z, fuse_red);
    Fuse_Quad(red ? yellow : x, y - FUSE_SAFE_HALF, right, y + FUSE_SAFE_HALF, z, fuse_yellow);
    Fuse_Quad(x - FUSE_SPARK_HALF_W, y - FUSE_SPARK_HALF_H, x + FUSE_SPARK_HALF_W, y + FUSE_SPARK_HALF_H, z, fuse_spark);
}

extern void native_draw(GOBJ *, int);
void gecko_draw(GOBJ *obj, int pass) {
    FighterData *ft = obj->userdata;
    /* Before the fighter's own model, so it draws over them, and only on the
     * call with the camera's flag at 0, so once a frame. */
    if (ft && pass == FUSE_GX_PASS && FUSE_CameraFlag() == 0) draw_fuse(ft);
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
