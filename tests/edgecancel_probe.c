/* Production Edge Cancel Training with fixtures at the engine boundary: a
 * fighter test_edgecancel.py fills in every frame from the game's own code, the
 * stage's floors, and the text and lines as drawn. */
#include "../src/edgecancel.c"
#include <stdarg.h>

static EventVars vars;
static GOBJ event, fighter, bars;
static FighterData ft;
static JOBJ joint;
static CmSubject subject;
static CollDataStage stage;
static CollLine lines[EDGE_FLOORS];
static CollLineDesc descs[EDGE_FLOORS];
static CollVert verts[2 * EDGE_FLOORS];
static int paused, ended, saved_card, placed, random_next, stood_line;
static u32 values[TM_EC_PREF_COUNT], writes;

// Engine ----------------------------------------------------------------------

void memset(void *to, int value, int size) { u8 *p = to; while (size--) *p++ = value; }
void memcpy(void *to, const void *from, int size) { u8 *d = to; const u8 *s = from; while (size--) *d++ = *s++; }
static void State(FighterData *f, int state) { f->state_id = state; f->state.frame = 0; }
GOBJ *Fighter_GetGObj(int ply) { return ply ? 0 : &fighter; }
int Fighter_GetExternalID(int ply) { return ply ? -1 : CKIND_FOX; }
int Fighter_GetCostumeID(int ply) { return 0; }
int Stage_GetExternalID(void) { return GRKINDEXT_BATTLE; }
float Stage_GetBlastzoneLeft(void) { return -224; }
float Stage_GetBlastzoneRight(void) { return 224; }
float Stage_GetBlastzoneTop(void) { return 200; }
float Stage_GetBlastzoneBottom(void) { return -109; }
void Fighter_EnterSleep(GOBJ *object, int ms) { State(object->userdata, ASID_SLEEP); }
void Fighter_EnterRebirth(GOBJ *object) { State(object->userdata, ASID_REBIRTH); ((FighterData *)object->userdata)->flags.dead = 0; }
void Fighter_EnterWait(GOBJ *object) { State(object->userdata, ASID_WAIT); }
void Fighter_SetGrounded(FighterData *f) { f->phys.air_state = 0; stood_line = f->coll_data.ground_index; }
void Fighter_SetPosition(int ply, int ms, Vec3 *position) {}
void Fighter_UpdateCameraBox(GOBJ *object) {}
void Fighter_SetAllHurtboxState(GOBJ *object, int kind) {}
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
float sqrtf(float v) { float x = v > 1 ? v : 1; for (int i = 0; i < 30; ++i) x = .5f * (x + v / x); return x; }

static u32 Read(unsigned field, unsigned index) { return field == TM_SETTING_EDGE_CANCEL ? values[index] : 0; }
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_EDGE_CANCEL) { values[index] = value; ++writes; }
}
static const TMSettingsAPI api = {Read, Write, 0};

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
static void (*panel)(GOBJ *, int), (*bar)(GOBJ *, int);
static int bar_link;
GOBJ *GObj_Create(int a, int b, int c) { return &bars; }
void GObj_AddGXLink(GOBJ *gobj, void *cb, int link, int priority) {
    if (gobj == &event) panel = cb;
    else bar = cb, bar_link = link;
}
static char panel_rows[5][2][16];
static int panel_draws;
static void InfoPanel(const char **label, const char **info, int count) {
    ++panel_draws;
    for (int i = 0; i < count; ++i) { Put(panel_rows[i][0], label[i])[0] = 0; Put(panel_rows[i][1], info[i])[0] = 0; }
}
/* Each batch as it's drawn: how many vertices, their shape and whether it's over
 * the stage. test_edgecancel.py reads the vertices out of the pipe. */
static int batches[64], draws;
static void Start(u16 count, GFX_Params params) { if (draws < 64) batches[draws++] = count | params.shape << 16 | params.no_depth << 24; }

// Test ------------------------------------------------------------------------

void TestStart(int mode, int target) {
    memset(&vars, 0, sizeof(vars));
    memset(&ft, 0, sizeof(ft));
    memset(PadGetEngine(0), 0, sizeof(HSD_Pad));
    event_vars = &vars;
    vars.game_timer = 1;
    vars.settings = &api;
    vars.HUD_DrawInfoPanel = InfoPanel;
    vars.GFX_Start = Start;
    fighter.userdata = &ft; fighter.hsd_object = &joint;
    ft.camera_subject = &subject;
    values[TM_EC_MODE] = mode;
    values[TM_EC_TARGET] = target;
    *stc_colldata = &stage; *stc_collline = lines; *stc_collvert = verts;
    stage.line_num = stage.vert_num = 0;
    texts_used = panel_draws = paused = writes = ended = saved_card = placed = random_next = 0;
    Event_Init(&event);
}
/* A floor (x1000), left to right. */
void TestFloor(int x0, int y0, int x1, int y1, int platform) {
    int i = stage.line_num++, v = 2 * i;
    stage.vert_num += 2;
    memset(&descs[i], 0, sizeof(descs[i]));
    descs[i].vert_prev = v; descs[i].vert_next = v + 1; descs[i].is_floor = 1;
    ((u8 *)&descs[i])[0xE] = platform;
    lines[i].desc = &descs[i];
    verts[v].pos_curr = (Vec2){x0 / 1000.f, y0 / 1000.f}; verts[v + 1].pos_curr = (Vec2){x1 / 1000.f, y1 / 1000.f};
}
void TestSink(int line, int y) { verts[2 * line].pos_curr.Y = verts[2 * line + 1].pos_curr.Y = y / 1000.f; }
void TestThink(int down) {
    HSD_Pad *pad = PadGetEngine(0);
    fighter.userdata = &ft;
    ft.camera_subject = &subject;
    pad->down = pad->held = down;
    Event_Think(&event);
    pad->down = pad->held = 0;
    ++vars.game_timer;
}
int TestFighter(void) { return (int)&ft; }
int TestBars(int pass) { draws = 0; bar(&bars, pass); return draws; }
int TestBatch(int i) { return batches[i]; }
void TestRandom(int value) { random_next = value; }
void TestPause(int value) { paused = value; }
void TestMode(int value) { Options_Main[OPT_MODE].val = value; Options_Main[OPT_MODE].OnChange(0, value); }
void TestTarget(int value) { Options_Main[OPT_TARGET].val = value; Options_Main[OPT_TARGET].OnChange(0, value); }
int TestText(int text, int line) { return (int)drawn[text][line]; }
int TestColor(int text, int line) { return colors[text][line]; }
int TestPanel(int row, int column) { return (int)panel_rows[row][column]; }
int TestDrawPanel(void) { int before = panel_draws; panel(&event, 0); panel(&event, 2); return panel_draws - before; }
int TestReach(int speed, int lag) { return EdgeOverlay_Reach(&ft, speed / 1000.f, lag, 1) * 1000; }
int TestDescription(int option, int line) {
    int help = option >= OPT_COUNT;
    if (help && option - OPT_COUNT >= (int)countof(Options_Help)) return -1;
    return (int)(help ? Options_Help[option - OPT_COUNT] : Options_Main[option]).desc[line];
}
int TestInfo(int key) {
    switch (key) {
        case 0: return result.kind;
        case 1: return result.saved;
        case 2: return result.most;
        case 3: return result.early;
        case 4: return result.canceled;
        case 5: return result.distance * 1000;
        case 6: return result.reach * 1000;
        case 7: return result.past * 1000;
        case 8: return result.ledge;
        case 9: return setup.floor;
        case 10: return setup.side;
        case 11: return setup.move;
        case 12: return setup.made;
        case 13: return setup.tries;
        case 14: return placed;
        case 15: return attempt.lag;
        case 16: return floor_count;
        case 17: return values[TM_EC_MODE];
        case 18: return writes;
        case 19: return ended * 10 + stc_match->state;
        case 20: return texts[0].hidden;
        case 21: return bar_link;
        case 22: return MatchSwap_Menu.option_num * 10 + (MatchSwap_Rows[1].option == &MatchSwap_StageOption);
        case 23: return stood_line;
        case 24: return attempt.done;
        case 25: return ft.input.held;
        case 26: return saved_card;
        case 27: return values[TM_EC_TARGET] * 10 + Options_Main[OPT_TARGET].disable;
    }
    return 0;
}
void TestExit(void) { Exit(0); }
