/* Standalone Slippi NTSC 1.02 Fox Up-B Fuse. While any Fox charges his up-B,
 * he's green while he can be hit without his fire hitting back and magenta
 * while it can, and a fuse over his head burns through the charge's three
 * windows, so you can see the next one coming. It only reads game state and
 * draws. No Training Mode exports or heap use. */
#include "../../MexTK/mex.h"

/* Fox's charge, on the ground (SpecialHiHold) and in the air
 * (SpecialHiHoldAir). Both run PlFx.dat's same script: from script frame 20,
 * seven times a one-frame hitbox and a frame without, then nothing more until
 * the 43-frame animation ends and he launches. A script event at frame F is in
 * effect from animation frame F (the move's frame F + 1), and the charge shows
 * animation frames 0-42, so it's 20 frames without a hitbox, 13 of fire (a
 * hitbox on every other one, 20 to 32) and 10 without. */
#define FUSE_STATE_GROUND 353
#define FUSE_STATE_AIR 354
#define FUSE_FIRE_START 20
#define FUSE_FIRE_END 33
#define FUSE_FRAMES 43

/* The fuse, in world units: 0.4 a frame (17.2 across), centered over Fox,
 * FUSE_LIFT above his feet, clear of the flames. The fire's part is twice as
 * thick as the rest, so the windows read without their colors. A dark backing
 * shows the whole charge, burnt part included, and the spark is where it's
 * burning now. */
#define FUSE_UNIT 0.4f
#define FUSE_LIFT 18.f
#define FUSE_SAFE_HALF 0.5f
#define FUSE_FIRE_HALF 1.f
#define FUSE_PAD 0.3f
#define FUSE_SPARK_HALF_W 0.3f
#define FUSE_SPARK_HALF_H 1.6f
/* Once a frame: the match camera calls the fighter callback for passes 0 and
 * 1 twice, and the game draws the model only on the calls with its flag
 * (0x80031060) at 0. */
#define FUSE_GX_PASS 0
#define CameraFlag ((int (*)(void))0x80031060)

/* The line colors' Green (141 255 110) and Magenta (255 80 255): the tint at
 * the Invincibility Stoplight's alpha, and the fuse at the lines' alpha 230,
 * premultiplied like theirs. */
#define FUSE_TINT_ALPHA 150
static const GXColor safe_tint = {141, 255, 110, FUSE_TINT_ALPHA};
static const GXColor fire_tint = {255, 80, 255, FUSE_TINT_ALPHA};
static const GXColor safe_color = {127, 230, 99, 230};
static const GXColor fire_color = {230, 72, 230, 230};
static const GXColor backing = {14, 14, 14, 180};
static const GXColor spark = {255, 250, 200, 255};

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
/* The effective hurt status, from both script and game code. */
#define HurtStatus ((int (*)(GOBJ *))0x8007B868)

/* The animation frame of Fox's charge, or -1 when this isn't one. */
static int charge_frame(FighterData *ft) {
    if (ft->kind != FTKIND_FOX || (ft->state_id != FUSE_STATE_GROUND && ft->state_id != FUSE_STATE_AIR)) return -1;
    if (ft->flags.dead || ft->flags.sleep || ft->flags.invisible) return -1;
    float frame = ft->state.frame;
    if (!(frame >= 0)) return -1;
    return frame < FUSE_FRAMES ? (int)frame : FUSE_FRAMES - 1;
}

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

static void vertex(float x, float y, float z, GXColor color) {
    gx_pipe->d.F32 = x;
    gx_pipe->d.F32 = y;
    gx_pipe->d.F32 = z;
    gx_pipe->d.U8 = color.r;
    gx_pipe->d.U8 = color.g;
    gx_pipe->d.U8 = color.b;
    gx_pipe->d.U8 = color.a;
}

static void quad(float x0, float y0, float x1, float y1, float z, GXColor color) {
    vertex(x0, y0, z, color);
    vertex(x1, y0, z, color);
    vertex(x1, y1, z, color);
    vertex(x0, y1, z, color);
}

/* The three windows, as frames of the charge. */
static int segment_start(int i) { return i == 0 ? 0 : i == 1 ? FUSE_FIRE_START : FUSE_FIRE_END; }
static int segment_end(int i) { return i == 0 ? FUSE_FIRE_START : i == 1 ? FUSE_FIRE_END : FUSE_FRAMES; }

/* The backing for the whole charge, the unburnt part of each window in its
 * color, then the spark: one batch of quads. */
static void draw_fuse(FighterData *ft, int frame) {
    float left = ft->phys.pos.X - FUSE_FRAMES * FUSE_UNIT / 2;
    float y = ft->phys.pos.Y + FUSE_LIFT, z = ft->phys.pos.Z;
    int lit = 0;
    for (int i = 0; i < 3; ++i) lit += frame < segment_end(i);
    begin((3 + lit + 1) * 4);
    for (int i = 0; i < 3; ++i) {
        float half = (i == 1 ? FUSE_FIRE_HALF : FUSE_SAFE_HALF) + FUSE_PAD;
        float x0 = left + segment_start(i) * FUSE_UNIT - (i == 0 ? FUSE_PAD : 0);
        float x1 = left + segment_end(i) * FUSE_UNIT + (i == 2 ? FUSE_PAD : 0);
        quad(x0, y - half, x1, y + half, z, backing);
    }
    for (int i = 0; i < 3; ++i) {
        if (frame >= segment_end(i)) continue;
        int from = frame > segment_start(i) ? frame : segment_start(i);
        float half = i == 1 ? FUSE_FIRE_HALF : FUSE_SAFE_HALF;
        quad(left + from * FUSE_UNIT, y - half, left + segment_end(i) * FUSE_UNIT, y + half, z,
             i == 1 ? fire_color : safe_color);
    }
    float x = left + frame * FUSE_UNIT;
    quad(x - FUSE_SPARK_HALF_W, y - FUSE_SPARK_HALF_H, x + FUSE_SPARK_HALF_W, y + FUSE_SPARK_HALF_H, z, spark);
}

extern void native_draw(GOBJ *, int);
void gecko_draw(GOBJ *obj, int pass) {
    FighterData *ft = obj->userdata;
    int frame = ft ? charge_frame(ft) : -1;
    if (frame < 0) { native_draw(obj, pass); return; }
    /* Before Fox's own model, so he draws over it. */
    if (pass == FUSE_GX_PASS && CameraFlag() == 0) draw_fuse(ft, frame);
    int fire = frame >= FUSE_FIRE_START && frame < FUSE_FIRE_END;
    /* Invincible, he can't be hit: no green, so the invincibility codes' colors show. */
    if (!fire && protected(obj)) { native_draw(obj, pass); return; }
    /* The Invincibility Stoplight's composition: replace the selected tint for
     * this draw only, then restore all three native color structures, so
     * whatever another code set is what gets restored. */
    ColorOverlay saved[3];
    __builtin_memcpy(saved, ft->color, sizeof(saved));
    unsigned selected = ft->color[0].colanim ? 0 : 1;
    for (unsigned i = 0; i < 3; ++i) ft->color[i].color_enable = 0;
    ft->color[selected].hex = fire ? fire_tint : safe_tint;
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
