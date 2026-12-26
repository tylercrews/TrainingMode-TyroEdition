/* Standalone Slippi NTSC 1.02 Edge Cancel Overlay: Training Mode's global Edge
 * Cancel Overlay. For each fighter that's yours (online, the local player's;
 * offline, every human's), where to land by each edge of the stage and its
 * platforms to slide off it, which skips the landing lag, behind your
 * character, on the six legal stages. src/edge_cancel_overlay.h, which Training
 * Mode draws it with, works it out from the live fighter and stage, so it's one
 * code for every character.
 *
 * All it keeps between frames is which aerial or air dodge each port did last,
 * read off the fighter as it's drawn. If Slippi rolls one back, the lines are
 * for the wrong move until the next one, and nothing in the game reads it. No
 * Training Mode exports; it only reads game state and draws. */
#include "../../MexTK/mex.h"
/* The header's natives, by address. */
#define atan2 ((float (*)(float, float))0x80022C30)
#define cos ((float (*)(float))0x80326240)
#define sin ((float (*)(float))0x803263D4)
#define sqrtf ((float (*)(float))0x8000D5BC)
#define GrColl_CheckIfLineEnabled ((int (*)(int))0x80054ED8)
#define Stage_GetExternalID ((int (*)(void))0x80225194)
static void begin(int count, int width);
#define GUIDE_START(count, ...) do { GFX_Params p_ = __VA_ARGS__; begin(count, p_.size); } while (0)
#include "../../src/edge_cancel_overlay.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
#define PlayerGObj ((GOBJ *(*)(int))0x80034110)    /* Player_GetEntity: the port's active fighter */
#define SlotType ((int (*)(int))0x8003241C)         /* PlayerBlock_LoadSlotType: 0 human, 1 CPU */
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
#define ONLINE_DATA (*(unsigned char **)((char *)R13 - 0x49E4)) /* Slippi's online data buffer; its first byte is the local port. */
#define PORTS 6

static u8 moves[PORTS]; /* EdgeOverlay_Move's: the last one each port did. */

/* Online (Slippi's in-game scene, major 8 minor 2, with its buffer), only the
 * local player's port; otherwise a human's, not a CPU's. */
static int yours(int port) {
    unsigned scene = SCENE;
    unsigned char *online = ONLINE_DATA;
    if (scene >> 24 == 8 && (scene & 0xFF) == 2 && online) return online[0] == port;
    return SlotType(port) == 0;
}

/* Tyro's GFX_Start for lines, with depth testing off so the stage never hides
 * them. */
static __attribute__((noinline)) void begin(int count, int width) {
    Mtx mtx;
    ClearVtxDesc();
    SetCurrentMtx(0);
    CObjViewingMtx(CObjCurrent(), mtx);
    LoadPosMtxImm(mtx, 0);
    SetLineWidth(width, 5);
    SetupRenderMode(0x68000002);
    SetZMode(GX_DISABLE, GX_ALWAYS, GX_DISABLE);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_POS, GX_POS_XYZ, GX_F32, 0);
    SetVtxAttrFmt(GX_VTXFMT0, GX_VA_CLR0, GX_CLR_RGBA, GX_RGBA8, 0);
    SetVtxDesc(GX_VA_POS, GX_DIRECT);
    SetVtxDesc(GX_VA_CLR0, GX_DIRECT);
    SetCullMode(0);
    Begin(GX_LINES, GX_VTXFMT0, count);
}

/* On GX link 4's pass 0 only, so the fighters draw over it. */
static void draw(GOBJ *gobj, int pass) {
    if (pass != 0 || !LegalStage()) return;
    EdgeFloor floors[EDGE_FLOORS];
    int count = 0;
    for (int port = 0; port < PORTS; ++port) {
        GOBJ *fighter = PlayerGObj(port);
        if (!fighter || !yours(port)) continue;
        if (!count) count = EdgeFloors_Find(floors);
        EdgeOverlay_DrawAll(fighter->userdata, floors, count, &moves[port]);
    }
}

void gecko_match_start(void) {
    for (int port = 0; port < PORTS; ++port) moves[port] = 0;
    GOBJ *gobj = GObjCreate(0, 7, 0);
    if (gobj) GObjAddGXLink(gobj, draw, 4, 255);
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
