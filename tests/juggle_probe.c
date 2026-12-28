/* Production Juggle Training with fixtures at the engine boundary: you standing
 * somewhere, a CPU test_juggle.py fills in every frame from the game's own code,
 * a stage's floors and the text as drawn. */
#include "../src/juggle.c"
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
static int paused, ended, saved_card, placed, stale[2][11], kinds[2], restarted[4];
static u32 seed;
static float top;
static u32 values[TM_JUGGLE_PREF_COUNT], writes;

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
float Stage_GetBlastzoneTop(void) { return top; }
float Stage_GetBlastzoneBottom(void) { return -140; }
void Fighter_EnterSleep(GOBJ *object, int ms) { State(object->userdata, ASID_SLEEP); }
void Fighter_EnterRebirth(GOBJ *object) { State(object->userdata, ASID_REBIRTH); ((FighterData *)object->userdata)->flags.dead = 0; }
void Fighter_EnterFall(GOBJ *object) { State(object->userdata, ASID_FALL); }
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
static u32 Random(void) { return (seed = seed * 214013 + 2531011) >> 16 & 0x7FFF; }
int HSD_Randi(int max) { return Random() * max >> 15; }
float HSD_Randf(void) { return Random() / 32768.f; }
int SFX_PlayCommon(int id) { return 0; }
void ActionStateChange(float start, float speed, float blend, GOBJ *fighter, int state, int flags, GOBJ *other) {
    State(fighter->userdata, state);
}

static u32 Read(unsigned field, unsigned index) { return field == TM_SETTING_JUGGLE ? values[index] : 0; }
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_JUGGLE) { values[index] = value; ++writes; }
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
void GObj_AddGXLink(GOBJ *gobj, void *cb, int link, int priority) { if (gobj == &event) panel = cb; }
static char panel_rows[5][2][16];
static int panel_draws;
static void InfoPanel(const char **label, const char **info, int count) {
    ++panel_draws;
    for (int i = 0; i < count; ++i) { Put(panel_rows[i][0], label[i])[0] = 0; Put(panel_rows[i][1], info[i])[0] = 0; }
}

// Test ------------------------------------------------------------------------

/* Both characters' FTKIND_* and CKIND_*, and the stage's top blast zone. The settings are TestSet's. */
void TestStart(int hmn, int hmn_ckind, int cpu, int cpu_ckind, int top_blast, int random) {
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
    top = top_blast;
    seed = random;
    *stc_colldata = &stage; *stc_collline = lines; *stc_collvert = verts;
    texts_used = panel_draws = paused = writes = ended = saved_card = placed = 0;
    Event_Init(&event);
}
void TestSet(int id, u32 value) { values[id] = value; }
/* Floors, in hundredths. */
void TestFloor(int i, int left, int right, int y, int platform) {
    memset(&descs[i], 0, sizeof(descs[i]));
    descs[i].vert_prev = i * 2; descs[i].vert_next = i * 2 + 1; descs[i].is_floor = 1;
    ((u8 *)&descs[i])[0xE] = platform;
    lines[i].desc = &descs[i];
    verts[i * 2].pos_curr = (Vec2){left * .01f, y * .01f};
    verts[i * 2 + 1].pos_curr = (Vec2){right * .01f, y * .01f};
    stage.line_num = i + 1; stage.vert_num = i * 2 + 2;
}
/* The event's part of a frame. Python fills in the CPU before it and reads it after. */
void TestThink(void) {
    Event_Think(&event);
    ++vars.game_timer;
}
int TestFighter(int who) { return (int)&ft[who]; }
void TestFollower(int who) { ft[who].flags.has_follower = 1; }
void TestPause(int value) { paused = value; }
void TestRow(int row, int value) {
    Options_Main[row].val = value;
    if (Options_Main[row].OnChange) Options_Main[row].OnChange(0, value);
}
int TestRowValue(int row) { return Options_Main[row].val; }
int TestSaved(int id) { return values[id]; }
int TestText(int text, int line) { return (int)drawn[text][line]; }
int TestColor(int text, int line) { return colors[text][line]; }
int TestPanel(int row, int column) { return (int)panel_rows[row][column]; }
int TestDrawPanel(void) { int before = panel_draws; panel(&event, 0); panel(&event, 2); return panel_draws - before; }
int TestDescription(int option, int line) { return (int)Options_Main[option].desc[line]; }
int TestFirst(int kind, int aerial) { return LedgeAerials[kind][aerial].first; }
void TestDead(int who, int on) { ft[who].flags.dead = on; }
void TestStale(void) { stale[0][3] = stale[1][3] = 5; }
void TestExit(void) { Exit(0); }
void TestResetStats(void) { ResetStats(0); }
int TestInfo(int key) {
    switch (key) {
        case 0: return attempt.phase;
        case 1: return attempt.hits;
        case 2: return result.end;
        case 3: return result.hits;
        case 4: return result.did.option;
        case 5: return result.did.aerial;
        case 6: return result.did.jumped;
        case 7: return result.did.fast;
        case 8: return stats.attempts;
        case 9: return stats.hits;
        case 10: return stats.best;
        case 11: return stats.kos;
        case 12: return plan.made;
        case 13: return plan.option;
        case 14: return plan.aerial;
        case 15: return plan.when;
        case 16: return plan.fast;
        case 17: return plan.drift;
        case 18: return plan.dodge;
        case 19: return plan.started;
        case 20: return writes;
        case 21: return ended * 10 + stc_match->state;
        case 22: return texts[0].hidden;
        case 23: return nana_ft[1].state_id == ASID_SLEEP && nana_ft[1].phys.pos.Y < -900;
        case 24: return nana_ft[0].state_id == ASID_SLEEP;
        case 25: return stale[0][3] | stale[1][3];
        case 26: return saved_card;
        case 27: return attempt.di[0];
        case 28: return attempt.di[1];
        case 29: return placed;
        case 30: return attempt.timer;
        case 31: return plan.x * 1000;
        case 32: return stc_match->time_seconds;
        case 33: return attempt.percent;
        case 34: return attempt.grounded;
    }
    return 0;
}
