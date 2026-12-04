/* Standalone Slippi NTSC 1.02 Air Dodge Ledge Lines, for every character.
 * Off both ledges of each legal stage, it draws two dotted lines for each
 * fighter that's yours (online, the local player's; offline, every human's):
 * red where your feet have to be when you air dodge to still grab the ledge,
 * and green where they have to be to air dodge, fast fall as soon as you can,
 * and still grab it. src/airdodge_ledge.h works them out from the live
 * character. No Training Mode exports; it only reads game state and draws. */
#include "../../MexTK/mex.h"
#include "../../src/airdodge_ledge.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
#define PlayerGObj ((GOBJ *(*)(int))0x80034110)    /* Player_GetEntity: the port's active fighter */
#define SlotType ((int (*)(int))0x8003241C)         /* PlayerBlock_LoadSlotType: 0 human, 1 CPU */
#define StageID ((int (*)(void))0x80225194)         /* Stage_GetExternalID */
#define LeftLedge ((void (*)(int, Vec3 *))0x80053ECC)  /* Stage_GetLeftOfLineCoordinates */
#define RightLedge ((void (*)(int, Vec3 *))0x80053DA4) /* Stage_GetRightOfLineCoordinates */
#define ClearVtxDesc ((void (*)(void))0x8036C244)
#define SetCurrentMtx ((void (*)(int))0x80341510)
#define CObjCurrent ((void *(*)(void))0x8036A288)
#define CObjViewingMtx ((void (*)(void *, Mtx))0x803695F0)
#define LoadPosMtxImm ((void (*)(Mtx, int))0x80341494)
#define SetPointSize ((void (*)(int, int))0x80361C60)
#define SetupRenderMode ((void (*)(int))0x8036199C)
#define SetZMode ((void (*)(int, int, int))0x80361BB8)
#define SetVtxAttrFmt ((void (*)(int, int, int, int, int))0x8033C414)
#define SetVtxDesc ((void (*)(int, int))0x8033BF00)
#define SetCullMode ((void (*)(int))0x80361AD8)
#define Begin ((void (*)(int, int, int))0x8033D0DC)

#define SCENE (*(volatile unsigned *)0x80479D30) /* major, pending, previous, minor */
#define ONLINE_DATA R13_PTR(-0x49E4)           /* Slippi's online data buffer: its first byte is the local port */
#define DOT_SIZE 24                            /* 4 pixels, in sixths */

/* External stage ID and the floor lines its left and right ledges end, as the
 * Double-Jump Height Indicators use. The game walks to the end of the floor. */
static const unsigned char stages[][3] = {
    {2, 0x03, 0x07}, {3, 0x33, 0x36}, {8, 0x02, 0x06}, {28, 0x03, 0x05}, {31, 0x00, 0x05}, {32, 0x00, 0x02},
};
static const GXColor dodge_color = {0xFF, 0x46, 0x46, 0xFF}; /* Training Mode's Red */
static const GXColor fast_color = {0x8D, 0xFF, 0x6E, 0xFF};  /* and Green */

/* Online (Slippi's in-game scene, major 8 minor 2, with its buffer), only the
 * local player's port; otherwise a human's, not a CPU's. */
static int yours(int port) {
    unsigned scene = SCENE;
    unsigned char *online = ONLINE_DATA;
    if (scene >> 24 == 8 && (scene & 0xFF) == 2 && online) return online[0] == port;
    return SlotType(port) == 0;
}

/* Tyro's GFX_Start for points, with depth testing off so nothing hides them. */
static void begin(int count) {
    Mtx mtx;
    ClearVtxDesc();
    SetCurrentMtx(0);
    CObjViewingMtx(CObjCurrent(), mtx);
    LoadPosMtxImm(mtx, 0);
    SetPointSize(DOT_SIZE, 5);
    SetupRenderMode(0x68000002);
    SetZMode(GX_DISABLE, GX_ALWAYS, GX_DISABLE);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_POS, GX_POS_XYZ, GX_F32, 0);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_CLR0, GX_CLR_RGBA, GX_RGBA8, 0);
    SetVtxDesc(GX_VA_POS, GX_DIRECT);
    SetVtxDesc(GX_VA_CLR0, GX_DIRECT);
    SetCullMode(0);
    Begin(GX_POINTS, GX_VTXFMT0, count);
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

static void draw(GOBJ *gobj, int pass) {
    if (pass != 2) return; /* The match camera draws three passes: dots once. */
    int stage = StageID();
    unsigned at = 0;
    while (at < countof(stages) && stages[at][0] != stage) ++at;
    if (at == countof(stages)) return;
    Vec3 ledges[2];
    LeftLedge(stages[at][1], &ledges[0]);
    RightLedge(stages[at][2], &ledges[1]);
    ftCommonData *common = *stc_ftcommon;
    for (int port = 0; port < 6; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        if (!fighter || !yours(port)) continue;
        FighterData *ft = fighter->userdata;
        AirDodgeFrames frames;
        if (!AirDodge_GetFrames(ft->kind, &frames)) continue;
        AirDodgeLedge lines = AirDodgeLedge_Compute(ft, common->escapeair_vel, common->escapeair_veldecaymult, frames);
        int gaps = AirDodge_DotGaps(lines.reach);
        begin(4 * (gaps + 1));
        for (int side = 0; side < 2; ++side) {
            float outward = side ? 1.0f : -1.0f, step = outward * lines.reach / gaps;
            for (int line = 0; line < 2; ++line) {
                float y = ledges[side].Y + (line ? lines.fast_fall_rise : lines.rise);
                for (int i = 0; i <= gaps; ++i) vertex(ledges[side].X + step * i, y, line ? fast_color : dodge_color);
            }
        }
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
