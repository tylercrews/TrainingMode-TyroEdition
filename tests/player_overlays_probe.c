/* Hop Peak Lines (You), Recovery Sweetspots, DJ Sweetspot (You), Powershield
 * Bubble, Edge Cancel Overlay and Double Jump Height (You) from the production src/player_overlays_game.c: whose overlays it draws, where and
 * when. jump_lines.h, recovery_spots.h, edge_cancels.h, dj_sweetspot.h, powershield_bubble.h and edge_cancel_overlay.h,
 * which draw them, have their own tests (test_targets.py, test_grabercise.py,
 * test_recovery_spots.py, test_edge_cancels.py, test_dj_sweetspot.py, test_powershield.py, test_edgecancel.py), so here they're stand-ins that record each call;
 * laser_lines.h is the real one, for LINES_GX_LINK and LegalStage.
 * tests/test_player_overlays.py drives it. */
#define TM_JUMP_LINES_H
#define TM_RECOVERY_SPOTS_H
#define TM_EDGE_CANCELS_H
#define TM_DJ_SWEETSPOT_H
#define TM_POWERSHIELD_BUBBLE_H
#define TM_EDGE_CANCEL_OVERLAY_H
#include "../src/laser_lines.h"

typedef struct JumpLines { int kind, measures; bool ready, frozen; } JumpLines;
enum { SPOT_UP_B, SPOT_SIDE_B, SPOT_DOUBLE_JUMP };
typedef struct RecoveryColors { GXColor of[4]; } RecoveryColors;
#define SPOT_AIR_DODGE 3
enum { SHADES_BLUE, SHADES_RED }; /* Each color is ten times its shades', plus the move. */
static const RecoveryColors Recovery_Shades[] = {
    { { { 0 }, { 1 }, { 2 }, { 3 } } }, { { { 10 }, { 11 }, { 12 }, { 13 } } },
};
static inline bool Recovery_Yours(int port, int you, bool teams, int team, int your_team) { /* recovery_spots.h's. */
    return port == you || (you >= 0 && teams && team == your_team);
}

/* Every call to the stand-ins, in order: what, the port (from the fighter or
 * the lines), and three values. Recovery Sweetspots' third is whose shades it's in. */
enum { CALL_MEASURE, CALL_HOPS, CALL_UPB, CALL_DJ, CALL_BATCH, CALL_BUBBLE, CALL_EDGES, CALL_TRACK, CALL_DOUBLE };
#define TEST_CALLS 32
static int test_calls, test_call[TEST_CALLS][5];
static FighterData test_data[6];
static GOBJ test_fighters[6];
static JumpLines *test_lines_base;

static void TestRecord(int what, int ply, int a, int b, int c) {
    if (test_calls >= TEST_CALLS) return;
    int *call = test_call[test_calls++];
    call[0] = what, call[1] = ply, call[2] = a, call[3] = b, call[4] = c;
}
static inline void JumpLines_Reset(JumpLines *lines) { lines->kind = -1; }
static inline bool JumpLines_Cast(const FighterData *ft) { return ft->kind >= 0 && ft->kind <= FTKIND_ROY; }
static inline void JumpLines_Measure(JumpLines *lines, FighterData *ft) {
    if (lines->kind == ft->kind) return;
    lines->kind = ft->kind;
    ++lines->measures;
    TestRecord(CALL_MEASURE, ft - test_data, ft->kind, lines->measures, 0);
}
static inline void JumpLines_DrawHops(const JumpLines *lines, int short_color, int full_color, int dj_color) {
    TestRecord(CALL_HOPS, lines - test_lines_base, short_color, full_color, dj_color);
}
/* Double Jump Height's: whether it was ready last frame, and whose lines were drawn at whose fighter. */
static inline void JumpLines_Track(JumpLines *lines, FighterData *ft) {
    TestRecord(CALL_TRACK, ft - test_data, lines->ready, 0, 0);
    lines->ready = true;
}
static inline void JumpLines_DrawDoubleJump(const JumpLines *lines, const FighterData *ft, int color) {
    TestRecord(CALL_DOUBLE, ft - test_data, lines - test_lines_base, color, 0);
}
static int test_skip, test_air_dodge, test_plain; /* Its last skip, air dodge color and whether it was plain. */
static inline void RecoverySpots_Draw(FighterData *ft, Vec2 ledge, float outward, const RecoveryColors *colors, bool plain, int skip) {
    GXColor dodge = colors->of[SPOT_AIR_DODGE];
    test_skip = skip;
    test_plain = plain;
    test_air_dodge = dodge.r << 24 | dodge.g << 16 | dodge.b << 8 | dodge.a;
    TestRecord(CALL_UPB, ft - test_data, ledge.X, outward, colors->of[SPOT_UP_B].r / 10);
}
/* Edge cancels are counted apart, by port, so the calls stay one a ledge. */
static int test_edges[6], test_edge_color;
static inline void EdgeCancels_Draw(FighterData *ft, GXColor side_b) {
    ++test_edges[ft - test_data];
    test_edge_color = side_b.r;
}
/* And the kill lines. */
static int test_kills[6], test_kill_color;
static inline void RecoverySpots_DrawKillLine(FighterData *ft, GXColor up_b) {
    ++test_kills[ft - test_data];
    test_kill_color = up_b.r;
}
/* DJ Sweetspot's: the stage has test_ledge_count ledges (the first's x its
 * search count), and a fighter's next jump is its jumps used. */
#define JUMP_LINES_MULTI 5
#define DJ_SWEETSPOT_LEDGES 16
typedef struct DJLedge { float x, y, bottom; int out; } DJLedge;
static int test_ledge_count, test_ledge_searches;
static inline int JumpLines_NextJump(const FighterData *ft) { return ft->jump.jumps_used; }
static inline int DJSweetspot_Ledges(DJLedge *ledges, int max) {
    ++test_ledge_searches;
    for (int i = 0; i < test_ledge_count && i < max; ++i) ledges[i] = (DJLedge){test_ledge_searches, 0, 0, i};
    return test_ledge_count < max ? test_ledge_count : max;
}
static inline void DJSweetspot_Draw(const FighterData *ft, const DJLedge *ledges, int count, int color) {
    TestRecord(CALL_DJ, ft - test_data, JumpLines_NextJump(ft), count, color);
}
/* Powershield Bubble's: a fighter with a shield has a circle, its radius its
 * shield, at its port (x). One dot a unit of radius, and each batch it starts. */
#define PS_BUBBLE_GX_LINK MATCHGX_4
#define PS_BUBBLE_GX_PASS 0
static int PSBubble_Circle(FighterData *ft, Vec3 *center, float *radius) {
    *center = (Vec3){ft - test_data, 0, 0};
    *radius = ft->shield.health;
    return *radius > 0;
}
static int PSBubble_Dots(float radius) { return radius; }
static void PSBubble_Emit(Vec3 at, float radius, int dots, GXColor color) {
    TestRecord(CALL_BUBBLE, at.X, radius, dots, color.r << 24 | color.g << 16 | color.b << 8 | color.a);
}
/* Edge Cancel Overlay's: the floors are counted by search, and a fighter's move
 * is its state while that's set, and stays. */
#define EDGE_FLOORS 8
typedef struct EdgeFloor { float left, right; int line; } EdgeFloor;
static int test_floor_searches;
static int EdgeFloors_Find(EdgeFloor *floors) {
    floors[0].line = ++test_floor_searches;
    return 3;
}
static void EdgeOverlay_DrawAll(FighterData *ft, const EdgeFloor *floors, int count, u8 *move) {
    if (ft->state_id) *move = ft->state_id;
    TestRecord(CALL_EDGES, ft - test_data, *move, count, floors[0].line == test_floor_searches);
}
static void TestGFXStart(u16 count, GFX_Params params) {
    TestRecord(CALL_BATCH, count, params.shape == GX_LINES, params.size, params.no_depth);
}

#include "../src/player_overlays_game.c"

static unsigned long long test_flags; /* TM_SETTING_FLAG bits that read On. */
static unsigned test_bubble; /* TM_SETTING_POWERSHIELD_BUBBLE. */
static unsigned test_air_dodge_color = TM_LINE_AUTO; /* TM_LINE_AIR_DODGE's line color. */
void TestAirDodgeColor(int value) { test_air_dodge_color = value; }
static int test_teams, test_team[6]; /* Whether it's a teams match, and each port's team. */
static int test_slot_type[6], test_stage, test_major, test_links, test_link, test_creates;
static EventVars test_event_vars;
static EventDesc test_desc;

uint32_t Settings_Get(unsigned field, unsigned index) {
    if (field == TM_SETTING_LINE_COLOR && index == TM_LINE_AIR_DODGE) return test_air_dodge_color;
    if (field == TM_SETTING_LINE_COLOR) return 10 + index; /* So each line's color reads apart. */
    if (field == TM_SETTING_POWERSHIELD_BUBBLE && !index) return test_bubble;
    return field == TM_SETTING_FLAG && index < 64 && (test_flags >> index & 1);
}
int Fighter_GetSlotType(int ply) { return ply >= 0 && ply < 6 ? test_slot_type[ply] : 3; }
GOBJ *Fighter_GetGObj(int ply) { return ply >= 0 && ply < 6 && test_slot_type[ply] != 3 ? &test_fighters[ply] : 0; }
int Match_CheckIfTeams() { return test_teams; }
int Fighter_GetTeam(int ply) { return test_team[ply]; }
int Stage_GetExternalID() { return test_stage; }
u8 Scene_GetCurrentMajor() { return test_major; }
/* Each line's ledge, at x = minus or plus 100 more than its ID. */
void Stage_GetLeftOfLineCoordinates(int line, Vec3 *pos) { *pos = (Vec3){-100 - line, 5, 0}; }
void Stage_GetRightOfLineCoordinates(int line, Vec3 *pos) { *pos = (Vec3){100 + line, 5, 0}; }
GOBJ *GObj_Create(int entity_class, int p_link, int p_priority) { ++test_creates; return &test_fighters[0]; }
static void (*test_proc)(GOBJ *);
static int test_priority, test_paused;
GOBJProc *GObj_AddProc(GOBJ *gobj, void *cb, int priority) { test_proc = cb; test_priority = priority; return 0; }
int Pause_CheckStatus(int kind) { return test_paused ? 2 : 0; }
void TestPause(int on) { test_paused = on; }
int TestTrack(void) { test_calls = 0; test_proc(0); return test_calls; }
void GObj_AddGXLink(GOBJ *gobj, void *cb, int gx_link, int gx_pri) {
    test_links += cb == (void *)PlayerOverlays_GX;
    test_link = gx_link;
}

static void TestClear(void *at, unsigned size) {
    for (unsigned i = 0; i < size; ++i) ((volatile unsigned char *)at)[i] = 0;
}
int TestInit(void) {
    TestClear(&test_event_vars, sizeof(test_event_vars));
    TestClear(&test_desc, sizeof(test_desc));
    TestClear(test_data, sizeof(test_data));
    TestClear(test_fighters, sizeof(test_fighters));
    TestClear(test_slot_type, sizeof(test_slot_type));
    event_vars = &test_event_vars;
    test_event_vars.GFX_Start = TestGFXStart;
    test_bubble = 0;
    test_lines_base = hop_lines;
    for (int ply = 0; ply < 6; ++ply) {
        test_fighters[ply].userdata = &test_data[ply];
        test_slot_type[ply] = 3;
        hop_lines[ply].measures = 0;
    }
    test_flags = test_calls = test_links = test_creates = test_major = 0;
    test_teams = test_paused = 0;
    test_ledge_count = 2;
    test_ledge_searches = test_floor_searches = 0;
    test_stage = GRKINDEXT_BATTLE;
    PlayerOverlays_SceneChange();
    PlayerOverlays_MatchStart();
    return 0;
}
/* Port ply: its slot type (0 human, 1 CPU, 3 not present) and kind. */
void TestPort(int ply, int slot_type, int kind) {
    test_slot_type[ply] = slot_type;
    test_data[ply].kind = kind;
}
void TestTeams(int teams, int a, int b, int c, int d) {
    test_teams = teams;
    test_team[0] = a, test_team[1] = b, test_team[2] = c, test_team[3] = d;
}
void TestFlags(unsigned low, unsigned high) { test_flags = (unsigned long long)high << 32 | low; }
/* Port ply's jumps used, and how many ledges the stage has. */
void TestJumps(int ply, int used) { test_data[ply].jump.jumps_used = used; }
/* The global Powershield Bubble's color, and port ply's shield. */
void TestBubble(int value) { test_bubble = value; }
void TestShield(int ply, int health) { test_data[ply].shield.health = health; }
void TestLedges(int count) { test_ledge_count = count; }
int TestLedgeSearches(void) { return test_ledge_searches; }
void TestStage(int stage) { test_stage = stage; }
/* Port ply's state, and how often the floors were found. */
void TestState(int ply, int state) { test_data[ply].state_id = state; }
int TestFloorSearches(void) { return test_floor_searches; }
/* In an event's match (or not), that owns hop lines, up-B overlay, Powershield Bubble and Edge Cancel Overlay or not. */
void TestEvent(int major, int own_hops, int own_upb, int own_bubble, int own_edges) {
    test_major = major;
    test_desc.own_hop_lines = own_hops;
    test_desc.own_upb_overlay = own_upb;
    test_desc.own_ps_bubble = own_bubble;
    test_desc.own_edge_cancel = own_edges;
    test_event_vars.event_desc = &test_desc;
}
void TestOwnDoubleJump(int own) { test_desc.own_double_jump = own; }
int TestEdges(int ply) { return ply < 0 ? test_edge_color : test_edges[ply]; }
int TestKills(int ply) { return ply < 0 ? test_kill_color : test_kills[ply]; }
int TestDraw(int pass) {
    test_calls = 0;
    TestClear(test_edges, sizeof(test_edges));
    TestClear(test_kills, sizeof(test_kills));
    PlayerOverlays_GX(0, pass);
    return test_calls;
}
int TestCall(int i, int key) { return test_call[i][key]; }
void TestSceneChange(void) { PlayerOverlays_SceneChange(); }
void TestMatchStart(void) { PlayerOverlays_MatchStart(); }
int TestInfo(int what) {
    switch (what) {
        case 0: return test_links;
        case 1: return test_link;
        case 2: return test_creates;
        case 3: return LINES_GX_LINK;
        case 4: return LINES_GX_PASS;
        case 5: return TM_FLAG_HOP_LINES_YOU;
        case 6: return TM_FLAG_RECOVERY_SPOTS;
        case 7: return MJRKIND_EVENT;
        case 8: return TM_LINE_SHORT_HOP;
        case 9: return TM_LINE_FULL_HOP;
        case 10: return TM_LINE_DOUBLE_JUMP;
        case 11: return FTKIND_ZELDA;
        case 12: return FTKIND_SHEIK;
        case 13: return FTKIND_ROY;
        case 14: return TM_FLAG_DJ_SWEETSPOT;
        case 15: return FTKIND_KIRBY;
        case 16: return TM_FLAG_RECOVERY_SPOTS_ALL;
        case 17: return test_skip;
        case 18: return TM_FLAG_EDGE_CANCEL;
        case 19: return test_air_dodge;
        case 20: return test_plain;
        case 21: return TM_FLAG_DOUBLE_JUMP;
        case 22: return test_priority;
    }
    return -1;
}
/* The legal stages' external IDs, in LegalLedges' order, then -1. */
int TestStageID(int i) {
    static const int ids[] = {GRKINDEXT_IZUMI, GRKINDEXT_PSTAD, GRKINDEXT_STORY, GRKINDEXT_OLDPU,
                              GRKINDEXT_BATTLE, GRKINDEXT_FD};
    return i < (int)countof(ids) ? ids[i] : -1;
}
