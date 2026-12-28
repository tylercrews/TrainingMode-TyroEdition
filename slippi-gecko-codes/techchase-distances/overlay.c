/* Standalone Slippi NTSC 1.02 Techchase Distances: Training Mode's Techchase
 * Distances, in orange. For every fighter (you can techchase a human), from a
 * knockdown's landing until its option ends: a line along the floor from where
 * its left roll stops to where its right one does, ticks across it at each
 * option's spot, and after a missed tech its getup attack's hitboxes, the
 * first hit bright and the later ones faint, under a ^ (face up) or v (face
 * down), all from where the landing's knockback slide stops. All of it behind
 * the fighters and items. src/techchase_distances.h,
 * which Training Mode draws it with, has the table and the tracking.
 *
 * Training Mode tracks each fighter as it draws. Here a process does it once
 * a simulated frame, from the frame before's tracking: a tech is placed on its
 * first frame, and Slippi's rollback resimulates frames without drawing them,
 * often the very landing whose tech it mispredicted. Each frame's tracking is
 * kept (TCD_FRAMES of them) and stamped with its match frame, so a replayed
 * frame starts from the tracking of the frame before it, as it first did,
 * whether or not Slippi's savestate restores the match heap they're on.
 * No Training Mode exports; it only reads game state and draws. */
#include "../../MexTK/mex.h"
/* Vanilla's FighterData: no Training Mode state frame (TCD_StateFrame). */
#define TCD_VANILLA
/* techchase_distances.h's natives, by address. */
#define GrColl_CheckIfLineEnabled ((int (*)(int))0x80054ED8) /* Line_CheckIfEnabled */
#define sqrtf ((float (*)(float))0x8000D5BC)
#define Stage_GetGroundFrictionMultiplier ((float (*)(FighterData *))0x80084A40)
#include "../../src/techchase_distances.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddProc ((void *(*)(GOBJ *, void *, int))0x8038FD54)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
#define GObjAddUserData ((void (*)(GOBJ *, int, void *, void *))0x80390B68)
#define MemAlloc ((void *(*)(int))0x8037F1E4)
#define MemFree ((void *)0x8037F1B0)
#define SubcharGObj ((GOBJ *(*)(int, int))0x8003418C) /* Fighter_GetSubcharGObj: 1 is Nana */
#define DrawCapsule ((void (*)(float, Vec3 *, Vec3 *, GXColor *, GXColor *))0x80008FC8) /* Develop_DrawSphere */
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
/* Training Mode's width and alphas (techchase_distances_game.c): 3 pixels,
 * in sixths; the line almost solid; and the getup attack as Training Mode
 * draws it with Hitbox Trails See-Thru on, the first hit at the See-Thru
 * trails' current frame's alpha and the later ones a little more opaque than
 * their history's. At the plain trails' alphas (216 and 84) it all felt a lot
 * different from Training Mode's. */
#define LINE_WIDTH 18
#ifdef OPAQUE_LINE /* The Opaque Line code: solid, and drawn over the getup attack, which would tint it. */
#define LINE_ALPHA 255
#else
#define LINE_ALPHA 235  /* TCD_LINE_ALPHA */
#endif
#define BRIGHT_ALPHA 96 /* TM_TRAIL_TRANSLUCENT_CURRENT_ALPHA */
#define FAINT_ALPHA 48  /* TCD_SEE_THRU_FAINT_ALPHA */
/* Training Mode's palette Orange (OSD_PaletteColor's TM_COLOR_ORANGE), and
 * the line in it at LINE_ALPHA, premultiplied. */
#define COLOR 0xFF9628FFu
static const GXColor line_color = {(COLOR >> 24) * LINE_ALPHA / 255, (COLOR >> 16 & 255) * LINE_ALPHA / 255,
                                   (COLOR >> 8 & 255) * LINE_ALPHA / 255, LINE_ALPHA};
/* Behind the fighters and items: GX link 4 on pass 0, which the match camera
 * draws before the fighters' link 5 and the items' link 6, as Training Mode's
 * LINES_GX_LINK and LINES_GX_PASS (src/laser_lines.h). */
#define GX_LINK 4
#define GX_PASS 0
/* Slippi rolls back at most 7 frames: a replayed frame needs the frame
 * before's tracking, and every frame since then is kept too. */
#define TCD_FRAMES 16

/* One simulated frame's tracking: by port, its fighter, then Nana. */
typedef struct {
    u32 frame; /* The match frame, if set. */
    u32 set;
    TCDAnchor anchors[PORTS][2];
} TCDFrame;
typedef struct {
    u32 latest; /* The last frame tracked, which the draw shows. */
    u32 tracked;
    TCDFrame frames[TCD_FRAMES];
} TCDBank;

static TCDFrame *tracking(TCDBank *bank, u32 frame) {
    TCDFrame *f = &bank->frames[frame % TCD_FRAMES];
    return f->set && f->frame == frame ? f : 0;
}

static void think(GOBJ *gobj) {
    TCDBank *bank = gobj->userdata;
    u32 frame = stc_match->time_frames;
    /* The frame before's tracking, or else the last one's (none on the first
     * frame), so tracking the same frame again (paused, or replayed after a
     * rollback) starts from the same place and ends up the same. */
    TCDFrame *before = tracking(bank, frame - 1);
    if (!before && bank->tracked && bank->latest != frame) before = tracking(bank, bank->latest);
    TCDFrame *now = &bank->frames[frame % TCD_FRAMES];
    if (before) *now = *before;
    else
        for (int ply = 0; ply < PORTS; ++ply)
            for (int ms = 0; ms < 2; ++ms) TCD_Clear(&now->anchors[ply][ms]);
    now->frame = frame;
    now->set = 1;
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) {
            TCDAnchor *a = &now->anchors[ply][ms];
            GOBJ *fighter = SubcharGObj(ply, ms);
            FighterData *ft = fighter ? fighter->userdata : 0;
            if (!ft || (ms && ft->kind != FTKIND_NANA)) TCD_Clear(a);
            else TCD_Track(a, fighter, 0); /* There's no savestate serial outside Training Mode. */
        }
    bank->latest = frame;
    bank->tracked = 1;
}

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

/* One getup attack sphere, or the capsule from it to the next frame's, around
 * the anchor (mirrored by its facing): techchase_distances_game.c's TCD_Sphere. */
static void sphere(const TCDAnchor *a, const TCDSphere *s, const TCDSphere *next, GXColor *diffuse) {
    GXColor ambient = {0, 0, 0, 0};
    const TCDSphere *to = next ? next : s;
    Vec3 from = {a->x + a->facing * (float)s->z / TCD_UNIT, a->y + (float)s->y / TCD_UNIT, 0};
    Vec3 at = {a->x + a->facing * (float)to->z / TCD_UNIT, a->y + (float)to->y / TCD_UNIT, 0};
    float r = (float)(s->r > to->r ? s->r : to->r) / TCD_UNIT;
    DrawCapsule(r, &from, &at, diffuse, &ambient);
}
/* The getup attack's spheres, each hitbox's frames joined into capsules: the
 * later hits' faint first, then the first hit's bright over them, as
 * techchase_distances_game.c's TCD_DrawSpheres. */
static void spheres(const TCDAnchor *a) {
    const TCDSphere *s;
    int count = TCD_Spheres_Of(a, &s);
    for (int pass = 0; pass < 2; ++pass) {
        bool faint = pass == 0;
        GXColor diffuse = {COLOR >> 24, COLOR >> 16 & 255, COLOR >> 8 & 255, faint ? FAINT_ALPHA : BRIGHT_ALPHA};
        for (int i = 0; i < count; ++i) {
            if (!(s[i].flags & TCD_FAINT) != !faint) continue;
            bool joined = i + 1 < count && TCD_Joined(&s[i], &s[i + 1]);
            if (joined) sphere(a, &s[i], &s[i + 1], &diffuse);
            else if (!(i > 0 && TCD_Joined(&s[i - 1], &s[i]))) sphere(a, &s[i], 0, &diffuse);
        }
    }
}

/* The last frame tracked, each fighter still there that isn't invisible. */
static void draw(GOBJ *gobj, int pass) {
    TCDBank *bank = gobj->userdata;
    TCDFrame *now = pass == GX_PASS && bank->tracked ? tracking(bank, bank->latest) : 0;
    if (!now) return;
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) {
            const TCDAnchor *a = &now->anchors[ply][ms];
            GOBJ *fighter = SubcharGObj(ply, ms);
            if (!a->live || !fighter || fighter != a->fighter || !fighter->userdata ||
                ((FighterData *)fighter->userdata)->flags.invisible)
                continue;
#ifdef OPAQUE_LINE
            spheres(a);
#endif
            begin(TCD_Emit(a, 0, line_color));
            TCD_Emit(a, vertex, line_color);
#ifndef OPAQUE_LINE
            spheres(a);
#endif
        }
}

void gecko_match_start(void) {
    GOBJ *gobj = GObjCreate(0, 7, 0);
    if (!gobj) return;
    TCDBank *bank = MemAlloc(sizeof(*bank));
    if (!bank) return;
    bank->tracked = 0;
    for (int i = 0; i < TCD_FRAMES; ++i) bank->frames[i].set = 0;
    GObjAddUserData(gobj, 4, MemFree, bank);
    GObjAddProc(gobj, think, 22); /* After the fighters and items, as the Hitbox Trails codes. */
    GObjAddGXLink(gobj, draw, GX_LINK, 0);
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
