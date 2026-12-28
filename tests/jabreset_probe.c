/* Production Jab Reset Training with fixtures at the engine boundary: two
 * fighters test_jabreset.py fills in every frame from the game's own code, a
 * flat stage and the text as drawn. */
#include "../MexTK/mex.h"
#include "../src/events.h"
void Corner(float x, float y, float z, GXColor color);
#define GFX_AddVtx Corner // The jab timer's, instead of into the pipe.
#include "../src/jabreset.c"
#include <stdarg.h>

static EventVars vars;
static GOBJ event, fighters[2], nanas[2];
static FighterData ft[2], nana_ft[2];
static JOBJ joints[2];
static CmSubject subjects[4];
static CollDataStage stage;
static CollLine lines[4];
static CollLineDesc descs[4];
static CollVert verts[8];
static int paused, ended, saved_card, placed, stale[2][11], kinds[2], restarted[4], random_next;
static u32 values[TM_JR_PREF_COUNT], writes;

// Engine ----------------------------------------------------------------------

void memset(void *to, int value, int size) { u8 *p = to; while (size--) *p++ = value; }
void memcpy(void *to, const void *from, int size) { u8 *d = to; const u8 *s = from; while (size--) *d++ = *s++; }
static void State(FighterData *f, int state) {
    f->TM.state_prev[0] = f->state_id;
    f->state_id = state;
    f->state.frame = 0;
    f->cb.Anim = 0; f->cb.IASA = 0; f->cb.Phys = 0; f->cb.Coll = 0;
}
GOBJ *Fighter_GetGObj(int ply) { return ply < 2 ? &fighters[ply] : 0; }
GOBJ *Fighter_GetSubcharGObj(int ply, int ms) { return ms ? &nanas[ply] : &fighters[ply]; }
int Fighter_GetExternalID(int ply) { return kinds[ply]; }
int Fighter_GetCostumeID(int ply) { return ply ? 3 : 0; }
int *Fighter_GetStaleMoveTable(int ply) { return stale[ply]; }
int Stage_GetExternalID(void) { return GRKINDEXT_FD; }
float Stage_GetBlastzoneLeft(void) { return -246; }
float Stage_GetBlastzoneRight(void) { return 246; }
float Stage_GetBlastzoneTop(void) { return 188; }
float Stage_GetBlastzoneBottom(void) { return -140; }
void Fighter_EnterSleep(GOBJ *object, int ms) { State(object->userdata, ASID_SLEEP); }
void Fighter_EnterRebirth(GOBJ *object) { State(object->userdata, ASID_REBIRTH); ((FighterData *)object->userdata)->flags.dead = 0; }
void Fighter_EnterWait(GOBJ *object) { State(object->userdata, ASID_WAIT); }
void Fighter_SetGrounded(FighterData *f) { f->phys.air_state = 0; }
void Fighter_SetAirborne(FighterData *f) { f->phys.air_state = 1; }
void Fighter_SetPosition(int ply, int ms, Vec3 *position) {}
void Fighter_UpdateCameraBox(GOBJ *object) {}
void Fighter_SetAllHurtboxState(GOBJ *object, int kind) {}
void Fighter_SetHUDDamage(int ply, u16 percent) {}
void Fighter_ZeroCPUInputs(FighterData *f) {
    f->cpu.held = 0;
    f->cpu.lstickX = f->cpu.lstickY = f->cpu.cstickX = f->cpu.cstickY = 0;
}
void EnvironmentCollision_WaitLanding(GOBJ *object) {}
void JOBJ_SetMtxDirtySub(JOBJ *object) {}
int GrColl_CheckIfLineEnabled(int line) { return 1; }
int GrColl_RaycastGround(Vec3 *pos, int *index, int *kind, Vec3 *slope, int a, int b, int c, void *cb,
                         float x0, float y0, float x1, float y1, float z) { return 0; }
void Match_CorrectCamera(void) { ++placed; }
void Match_EndVS(void) { ++ended; }
void Memcard_SaveIfChanged(void) { ++saved_card; }
int Pause_CheckStatus(int arg) { return paused ? 2 : 0; }
int HSD_Randi(int max) { return random_next % max; }
int SFX_PlayCommon(int id) { return 0; }
void ActionStateChange(float start, float speed, float blend, GOBJ *fighter, int state, int flags, GOBJ *other) {
    State(fighter->userdata, state);
}

static u32 Read(unsigned field, unsigned index) { return field == TM_SETTING_JAB_RESET ? values[index] : 0; }
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_JAB_RESET) { values[index] = value; ++writes; }
}
static const TMSettingsAPI api = {Read, Write, 0};
static int Restart(int hmn, int hmn_costume, int cpu, int costume) {
    restarted[0]++; restarted[1] = hmn; restarted[2] = cpu; restarted[3] = costume;
    return 1;
}

// Text ------------------------------------------------------------------------

#define TEXTS 4
#define LINES 4
static Text texts[TEXTS];
static char drawn[TEXTS][LINES][80];
static u32 colors[TEXTS][LINES];
static int texts_used, line_count[TEXTS];
static char *Put(char *out, const char *from) { while (*from) *out++ = *from++; return out; }
static void Format(char *out, const char *fmt, va_list args) {
    for (const char *c = fmt; *c; ++c) {
        if (*c != '%') { *out++ = *c; continue; }
        ++c;
        if (*c == '%') *out++ = '%';
        else if (*c == 's') out = Put(out, va_arg(args, const char *));
        else if (*c == 'd') {
            int number = va_arg(args, int), size = 1;
            if (number < 0) { *out++ = '-'; number = -number; }
            while (number / size >= 10) size *= 10;
            for (; size; size /= 10) *out++ = '0' + number / size % 10;
        }
        else out = Put(out, "<bad format>");
    }
    *out = 0;
}
int sprintf(char *out, const char *fmt, ...) {
    va_list args; va_start(args, fmt); Format(out, fmt, args); va_end(args);
    return 0;
}
int Text_CreateCanvas(int sis, GOBJ *cam, int entity, int plink, int priority, int gxlink, int gxpri, int cobjpri) { return 1; }
Text *Text_CreateText(int sis, int canvas) { line_count[texts_used % TEXTS] = 0; return &texts[texts_used++ % TEXTS]; }
int Text_AddSubtext(Text *text, float x, float y, char *fmt, ...) {
    int line = line_count[text - texts]++;
    va_list args; va_start(args, fmt); Format(drawn[text - texts][line], fmt, args); va_end(args);
    return line;
}
void Text_SetText(Text *text, int line, const char *fmt, ...) {
    va_list args; va_start(args, fmt); Format(drawn[text - texts][line], fmt, args); va_end(args);
}
void Text_SetColor(Text *text, int line, GXColor *color) { colors[text - texts][line] = *(u32 *)color; }
static void (*panel)(GOBJ *, int);
static void (*timer)(GOBJ *, int);
static GOBJ timer_gobj;
GOBJ *GObj_Create(int a, int b, int c) { return &timer_gobj; }
void GObj_AddGXLink(GOBJ *gobj, void *cb, int link, int priority) { if (gobj == &event) panel = cb; else timer = cb; }
static struct { float x, y; GXColor color; } corners[32];
static int corner_count, corners_promised;
static void GFXStart(u16 count, GFX_Params params) { corners_promised = count; }
void Corner(float x, float y, float z, GXColor color) {
    if (corner_count < 32) { corners[corner_count].x = x; corners[corner_count].y = y; corners[corner_count].color = color; }
    ++corner_count;
}
static char panel_rows[5][2][16];
static int panel_draws;
static void InfoPanel(const char **label, const char **info, int count) {
    ++panel_draws;
    for (int i = 0; i < count; ++i) { Put(panel_rows[i][0], label[i])[0] = 0; Put(panel_rows[i][1], info[i])[0] = 0; }
}

#include "practice_speed_stubs.h"

// Test ------------------------------------------------------------------------

/* Both characters' FTKIND_* and CKIND_*, and the saved start. */
void TestStart(int hmn, int hmn_ckind, int cpu, int cpu_ckind, int start) {
    memset(&vars, 0, sizeof(vars));
    memset(ft, 0, sizeof(ft));
    memset(nana_ft, 0, sizeof(nana_ft));
    memset(PadGetEngine(0), 0, sizeof(HSD_Pad));
    memset(restarted, 0, sizeof(restarted));
    event_vars = &vars;
    vars.game_timer = 1;
    vars.settings = &api;
    vars.HUD_DrawInfoPanel = InfoPanel;
    vars.restart_on_fighters = Restart;
    vars.carry_store = CarryStore;
    vars.carry_take = CarryTake;
    vars.GFX_Start = GFXStart;
    for (int i = 0; i < 2; ++i) {
        fighters[i].userdata = &ft[i]; fighters[i].hsd_object = &joints[i];
        nanas[i].userdata = &nana_ft[i]; nanas[i].hsd_object = &joints[i];
        ft[i].fighter = &fighters[i];
        ft[i].camera_subject = &subjects[i];
        nana_ft[i].camera_subject = &subjects[i + 2];
        nana_ft[i].flags.ms = 1;
        ft[i].ply = nana_ft[i].ply = i;
    }
    ft[0].kind = hmn; ft[1].kind = cpu;
    kinds[0] = hmn_ckind; kinds[1] = cpu_ckind;
    values[TM_JR_START] = start;
    descs[0].vert_prev = 0; descs[0].vert_next = 1; descs[0].is_floor = 1;
    lines[0].desc = &descs[0];
    verts[0].pos_curr = (Vec2){-56, 0}; verts[1].pos_curr = (Vec2){56, 0};
    stage.line_num = 1; stage.vert_num = 2;
    *stc_colldata = &stage; *stc_collline = lines; *stc_collvert = verts;
    texts_used = panel_draws = paused = writes = ended = saved_card = placed = 0;
    Event_Init(&event);
}
/* The event's part of a frame. Python fills in the fighters before it and reads them after. */
void TestThink(int down, int repeat) {
    HSD_Pad *pad = PadGetEngine(0);
    pad->down = pad->held = down;
    pad->repeat = repeat;
    Event_Think(&event);
    pad->down = pad->held = pad->repeat = 0;
    ++vars.game_timer;
}
int TestFighter(int who) { return (int)&ft[who]; }
void TestFollower(int who) { ft[who].flags.has_follower = 1; }
void TestRandom(int value) { random_next = value; }
void TestPause(int value) { paused = value; }
void TestStartRow(int value) { Options_Main[OPT_START].val = value; Options_Main[OPT_START].OnChange(0, value); }
int TestText(int text, int line) { return (int)drawn[text][line]; }
int TestColor(int text, int line) { return colors[text][line]; }
int TestPanel(int row, int column) { return (int)panel_rows[row][column]; }
int TestDrawPanel(void) { int before = panel_draws; panel(&event, 0); panel(&event, 2); return panel_draws - before; }
int TestDescription(int option, int line) {
    EventOption *options = option < OPT_COUNT ? Options_Main : (option -= OPT_COUNT, Options_Help);
    return option < countof(Options_Help) || options == Options_Main ? (int)options[option].desc[line] : 0;
}
void TestTimer(int value) { Options_Main[OPT_TIMER].val = value; Options_Main[OPT_TIMER].OnChange(0, value); }
int TestTimerSaved(void) { return values[TM_JR_TIMER]; }
/* The countdown's corners, x1000: -1 if it promised another count. */
int TestDrawTimer(void) { corner_count = corners_promised = 0; timer(&timer_gobj, 0); timer(&timer_gobj, 2); return corner_count == corners_promised ? corner_count : -1; }
int TestCorner(int i, int y) { return (y ? corners[i].y : corners[i].x) * 1000; }
int TestOffered(int i) { return i < FighterSwap_SlotSize(1) ? FighterSwap_SlotKind(1, i) : -1; }
int TestSpot(int cpu, int you, int way, int percent) { return ((u8 *)&jr_spots[cpu][you][way])[percent]; }
int TestWindow(int cpu) { return jr_window[cpu]; }
int TestFrame(int cpu) { return jr_frame[cpu]; }
int TestConstant(int key) {
    static const int all[] = {COMBO_APART, COMBO_JAB, COMBO_RANDOM, WAIT_LEAST, WAIT_RANDOM, COMBO_BACK, SHINE_LOOP, SHINE_DAMAGE};
    return all[key];
}
int TestInfo(int key) {
    switch (key) {
        case 0: return attempt.phase;
        case 1: return placed;
        case 2: return attempt.way;
        case 3: return setup.percent;
        case 4: return setup.side;
        case 5: return result.end;
        case 6: return result.push;
        case 7: return result.frame;
        case 8: return result.window;
        case 9: return result.sdis;
        case 10: return result.rose * 1000;
        case 11: return attempt.holding;
        case 12: return attempt.combo;
        case 13: return attempt.hits_at - attempt.now;
        case 14: return attempt.now;
        case 15: return values[TM_JR_START];
        case 16: return writes;
        case 17: return ended * 10 + stc_match->state;
        case 18: return event_osds.header->hidden && event_osds.osd[0]->hidden && event_osds.osd[1]->hidden;
        case 19: return Options_Main[OPT_START].disable * 10 + Options_Main[OPT_START].val;
        case 20: return nana_ft[0].state_id == ASID_SLEEP && nana_ft[0].phys.pos.Y < -900;
        case 21: return nana_ft[1].state_id == ASID_SLEEP && nana_ft[1].phys.pos.Y < -900;
        case 22: return ft[0].input.held;
        case 23: return stale[0][3] | stale[1][3];
        case 24: return saved_card;
        case 25: return attempt.ready;
    }
    return 0;
}
int TestRestart(int i) { return restarted[i]; }
void TestStale(void) { stale[0][3] = stale[1][3] = 5; }
void TestExit(void) { Exit(0); }
