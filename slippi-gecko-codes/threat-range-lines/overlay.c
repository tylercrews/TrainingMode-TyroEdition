/* Standalone Slippi NTSC 1.02 Threat Range Lines: Training Mode's Threat Lines
 * (You), with -DTEAMMATES its Threat Lines (Team), with -DOPPONENTS its
 * Threat Lines (Opps), or with -DALL all three. You are the local player
 * online, and offline the human player on the lowest port; a teammate is
 * anyone else on your team in a teams match, and an opponent anyone else.
 * For each of those fighters it draws colored lines on the floors around it,
 * as far as its dash (teal), and its short hop (sky blue) and full hop (gray)
 * out of a dash, reach on each, its wavedash (lavender) and how far that keeps
 * sliding once it can act (yellow, fainter), and below a platform it stands on
 * its drop through it (blue); in a run, its short hop (sky blue), wavedash
 * (lavender) and that one's slide (yellow) out of the run. -DLINES=<mask>
 * (THREAT_LINE_BIT, all of them by default) draws only some: each line has a
 * code of its own. Each is drawn over a black outline, so it shows on any stage.
 * src/threat_lines.h, which Training Mode draws them with, has the flights and
 * places them: where the fighter stands, held in the air, through landing lag
 * and while it dashes, following it in a run, and hidden in knockback and
 * teching until it's on the ground again.
 * No Training Mode exports; it only reads game state and draws. */
#include "../../MexTK/mex.h"
#define GrColl_CheckIfLineEnabled ((int (*)(int))0x80054ED8) /* threat_lines.h's floor lines (Line_CheckIfEnabled) */
#include "../../src/threat_lines.h"

#define GObjCreate ((GOBJ *(*)(int, int, int))0x803901F0)
#define GObjAddGXLink ((void (*)(GOBJ *, void *, int, int))0x8039069C)
#define SubcharGObj ((GOBJ *(*)(int, int))0x8003418C) /* Fighter_GetSubcharGObj: 0 is the main fighter, not Nana */
#define SlotType ((int (*)(int))0x8003241C)           /* PlayerBlock_LoadSlotType: 0 human, 1 CPU */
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

/* Native player blocks (each one's team at 0x47) and the match's teams flag
 * (MatchInfo + 0x24D0), as the Invincibility Overlay code reads them. */
#define TEAM(port) (*(volatile u8 *)(0x80453080 + (port) * 0xE90 + 0x47))
#define TEAMS_MATCH (*(volatile u8 *)0x8046DB70)

/* Each port's lines: where they are, and whose. */
static ThreatAnchor anchors[6];

#ifndef LINES
#define LINES THREAT_LINES_ALL
#endif
#if defined(ALL)
#define WHO THREAT_WHO_ALL
#elif defined(TEAMMATES)
#define WHO (1u << THREAT_TEAMMATE)
#elif defined(OPPONENTS)
#define WHO (1u << THREAT_OPPONENT)
#else
#define WHO (1u << THREAT_YOU)
#endif

/* You: online (Slippi's in-game scene, major 8 minor 2, with its buffer) the
 * local player's port; otherwise the lowest human player's, or -1. */
static int you(void) {
    unsigned scene = SCENE;
    unsigned char *online = ONLINE_DATA;
    if (scene >> 24 == 8 && (scene & 0xFF) == 2 && online) return online[0];
    for (int port = 0; port < 6; ++port)
        if (SlotType(port) == 0) return port;
    return -1;
}

/* Training Mode's stage overlay begin for lines width wide, with depth
 * testing off so nothing hides them. */
static void begin(int count, int width) {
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

static void vertex(float x, float y, GXColor color) {
    gx_pipe->d.F32 = x;
    gx_pipe->d.F32 = y;
    gx_pipe->d.F32 = 0;
    gx_pipe->d.U8 = color.r;
    gx_pipe->d.U8 = color.g;
    gx_pipe->d.U8 = color.b;
    gx_pipe->d.U8 = color.a;
}

/* Each port's main fighter's lines, their outline's GX_LINES batch and then
 * theirs but the dash, and then each one's dash line over every fighter's
 * others, the last port first, as Training Mode's ThreatLines_Draw. A port that isn't drawn forgets its lines. There's
 * no savestate serial outside Training Mode. The plan is on the stack: a
 * static one's zeros would be part of the code. */
static void draw(GOBJ *gobj, int pass) {
    if (pass != 2) return; /* The match camera draws three passes: the lines once. */
    ThreatPlan plan;
    unsigned dashes = 0; /* The ports with a dash line to draw last. */
    int planned = -1;    /* The port whose plan plan holds. */
    /* Whose each port's lines are (ThreatLines_Who); the All code doesn't ask. */
    int mine = WHO == THREAT_WHO_ALL ? -1 : you();
    bool teams = WHO != THREAT_WHO_ALL && mine >= 0 && TEAMS_MATCH;
    int my_team = teams ? TEAM(mine) : 0;
    for (int port = 0; port < 6; ++port) {
        ThreatAnchor *a = &anchors[port];
        GOBJ *fighter = SubcharGObj(port, 0);
        if (!fighter || !fighter->userdata ||
            (WHO != THREAT_WHO_ALL && !(WHO >> ThreatLines_Who(port, mine, teams, teams ? TEAM(port) : 0, my_team) & 1))) {
            ThreatLines_Clear(a);
            continue;
        }
        if (!ThreatLines_Track(a, fighter, 0)) continue;
        ThreatLines_Plan(a, fighter->userdata, &plan, LINES);
        planned = port;
        int lines = ThreatLines_Emit(a, &plan, 0, ThreatColors, THREAT_LAYER_LINES);
        int count = lines + ThreatLines_Emit(a, &plan, 0, ThreatColors, THREAT_LAYER_DASH);
        if (!count) continue; /* Nothing on any floor, like on a stage with none in reach. */
        begin(count, THREAT_OUTLINE_WIDTH);
        ThreatLines_Emit(a, &plan, vertex, ThreatColors, THREAT_LAYER_OUTLINE);
        if (lines) {
            begin(lines, THREAT_LINE_WIDTH);
            ThreatLines_Emit(a, &plan, vertex, ThreatColors, THREAT_LAYER_LINES);
        }
        if (lines < count) dashes |= 1u << port;
    }
    for (int port = 5; port >= 0; --port) {
        if (!(dashes >> port & 1)) continue;
        ThreatAnchor *a = &anchors[port];
        if (port != planned) ThreatLines_PlanDash(a, a->fighter->userdata, &plan);
        int count = ThreatLines_Emit(a, &plan, 0, ThreatColors, THREAT_LAYER_DASH);
        if (!count) continue;
        begin(count, THREAT_LINE_WIDTH);
        ThreatLines_Emit(a, &plan, vertex, ThreatColors, THREAT_LAYER_DASH);
    }
}

void gecko_match_start(void) {
    for (int port = 0; port < 6; ++port) ThreatLines_Clear(&anchors[port]);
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
