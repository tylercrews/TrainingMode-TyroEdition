/* Production Fox Upthrow Followup Practice with fixtures at the engine boundary: both
 * fighters, which test_uthrow.py moves between states, a stage's floors, the D-pad and
 * the text as drawn. */
#include "../src/uthrow.c"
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
static u32 values[TM_UT_PREF_COUNT], writes;
static int slot_type;
static const s16 *suppressed;
static u32 overlay;
static int overlaid;

// Engine ----------------------------------------------------------------------

void memset(void *to, int value, int size) { u8 *p = to; while (size--) *p++ = value; }
void memcpy(void *to, const void *from, int size) { u8 *d = to; const u8 *s = from; while (size--) *d++ = *s++; }
/* The CPU's IASA: what it was given, and the state the game goes to. Tumbling, only a flick
 * of the stick gets it out for an air dodge. */
static struct { int count, down, stick_x, stick_y, c_x, c_y, state; } pressed;
static void CPUIASA(GOBJ *object) {
    FighterData *f = object->userdata;
    int tumbling = (f->state_id >= ASID_DAMAGEFLYHI && f->state_id <= ASID_DAMAGEFLYROLL) || f->state_id == ASID_DAMAGEFALL;
    int down = f->input.down, state = f->state_id;
    if (!down && !f->input.lstick.X && !f->input.cstick.X && !f->input.cstick.Y) return;
    ++pressed.count;
    pressed.down = down;
    pressed.stick_x = f->input.lstick.X * 100; pressed.stick_y = f->input.lstick.Y * 100;
    pressed.c_x = f->input.cstick.X * 100; pressed.c_y = f->input.cstick.Y * 100;
    pressed.state = state;
    f->state_id = down & 0x80000000 ? (tumbling ? state : ASID_ESCAPEAIR) : !down && f->input.lstick.X ? ASID_FALL : ASID_ATTACKAIRN;
}
static GOBJ item;
static GOBJ *plinks[64];
/* Fox's blaster, out: the game crashes if it's gone before he can put it away. */
static int gun_out, gun_lost;
static int items_gone;
void Item_Destroy(GOBJ *object) { plinks[MATCHPLINK_ITEM] = 0; ++items_gone; if (gun_out) gun_lost = 1; }
static void State(FighterData *f, int state) {
    f->TM.state_prev[0] = f->state_id;
    f->state_id = state;
    f->state.frame = 0;
    f->cb.Anim = 0; f->cb.IASA = f->ply ? (void *)CPUIASA : 0; f->cb.Phys = 0; f->cb.Coll = 0;
}
GOBJ *Fighter_GetGObj(int ply) { return ply < 2 ? &fighters[ply] : 0; }
GOBJ *Fighter_GetSubcharGObj(int ply, int ms) { return ms ? &nanas[ply] : &fighters[ply]; }
int Fighter_GetExternalID(int ply) { return kinds[ply]; }
int Fighter_GetCostumeID(int ply) { return ply ? 3 : 0; }
int *Fighter_GetStaleMoveTable(int ply) { return stale[ply]; }
int Stage_GetExternalID(void) { return GRKINDEXT_BATTLE; }
float Stage_GetBlastzoneLeft(void) { return -246; }
float Stage_GetBlastzoneRight(void) { return 246; }
float Stage_GetBlastzoneTop(void) { return top; }
float Stage_GetBlastzoneBottom(void) { return -140; }
void Fighter_EnterSleep(GOBJ *object, int ms) { State(object->userdata, ASID_SLEEP); if (object == &fighters[0]) gun_out = 0; }
void Fighter_EnterRebirth(GOBJ *object) { State(object->userdata, ASID_REBIRTH); ((FighterData *)object->userdata)->flags.dead = 0; }
void Fighter_EnterFall(GOBJ *object) { State(object->userdata, ASID_FALL); }
void Fighter_EnterWait(GOBJ *object) { State(object->userdata, ASID_WAIT); }
void Fighter_SetGrounded(FighterData *f) { f->phys.air_state = 0; }
void Fighter_SetAirborne(FighterData *f) { f->phys.air_state = 1; }
void Fighter_SetPosition(int ply, int ms, Vec3 *position) {}
void Fighter_UpdateCameraBox(GOBJ *object) {}
void Fighter_SetAllHurtboxState(GOBJ *object, int kind) {}
void Fighter_SetHUDDamage(int ply, u16 percent) {}
void Match_CreateHUD(int ply) { stc_matchhud->element_data[ply].is_removed = 0; }
void Fighter_ZeroCPUInputs(FighterData *f) {
    f->cpu.held = 0;
    f->cpu.lstickX = f->cpu.lstickY = f->cpu.cstickX = f->cpu.cstickY = 0;
}
void EnvironmentCollision_WaitLanding(GOBJ *object) {}
void JOBJ_SetMtxDirtySub(JOBJ *object) {}
void Fighter_SetSlotType(int ply, int kind) { if (!ply) slot_type = kind; }
int Fighter_GetSlotType(int ply) { return slot_type; }
static void Overlay(GOBJ *object, const GXColor *color) {
    if (object == &fighters[0]) { overlay = color ? *(u32 *)color : 0; overlaid = color != 0; }
}
static void Suppress(const s16 *on) { suppressed = on; }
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

int OSGetTick(void) { return 0; }
COBJ *COBJ_GetCurrent(void) { return 0; }
int CObj_SetCurrent(COBJ *cobj) { return 1; }
static float Taylor(float a, float term, int n) {
    float sum = 0;
    for (; n < 20; n += 2) { sum += term; term *= -a * a / (n * (n + 1)); }
    return sum;
}
float sqrtf(float a) { float root = a > 1 ? a : 1; for (int i = 0; i < 30; ++i) root = (root + a / root) / 2; return a > 0 ? root : 0; }
float sin(float a) { return Taylor(a, a, 2); }
float cos(float a) { return Taylor(a, 1, 1); }
static int started[4][3], starts;
static void GFXStart(u16 count, GFX_Params params) { started[starts % 4][0] = count; started[starts % 4][1] = params.shape; ++starts; }
static UThrowCarry carried;
static int has_carry;
static void *CarryStore(u32 tag, u32 size) { has_carry = 1; return &carried; }
static const void *CarryTake(u32 tag, u32 size) { int had = has_carry; has_carry = 0; return had ? &carried : 0; }

static u32 Read(unsigned field, unsigned index) { return field == TM_SETTING_UTHROW ? values[index] : 0; }
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_UTHROW) { values[index] = value; ++writes; }
}
static const TMSettingsAPI api = {Read, Write, 0};
static int Restart(int hmn, int hmn_costume, int cpu, int costume) {
    restarted[0]++; restarted[1] = hmn; restarted[2] = cpu; restarted[3] = costume;
    return 1;
}

// Text ------------------------------------------------------------------------

#define TEXTS 10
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
static float line_y[TEXTS][LINES];
void Text_SetPosition(Text *text, int line, float x, float y) { line_y[text - texts][line] = y; }
void Text_SetScale(Text *text, int line, float x, float y) {}
void Text_SetColor(Text *text, int line, GXColor *color) { colors[text - texts][line] = *(u32 *)color; }
static void (*display)(GOBJ *, int), (*draw_lines)(GOBJ *, int);
void GObj_AddGXLink(GOBJ *gobj, void *cb, int link, int priority) {
    if (gobj == &event) display = cb;
    else if (link == LINES_GX_LINK) draw_lines = cb;
}

// The controller's model: 20 joints with 5 parts each, all of them its own children.
static struct { JOBJ joint[20]; DOBJ part[20][5]; MOBJ look[20][5]; HSD_Material color[20][5]; } model;
static JOBJ model_root;
static GOBJ inputs;
static void (*think_inputs)(GOBJ *), (*track_lines)(GOBJ *);
static Arch_LabData lab;
static u8 heap[0x400];
static int heap_used;
void *calloc(int size) { void *got = heap + heap_used; heap_used += (size + 31) & ~31; return got; }
void HSD_Free(void *data) {}
void *Archive_GetPublicAddress(HSD_Archive *archive, char *symbol) { return &lab; }
JOBJ *JOBJ_LoadJoint(JOBJDesc *desc) { return desc == lab.controller ? &model.joint[0] : &model_root; }
void JOBJ_AddChild(JOBJ *parent, JOBJ *child) {}
void JOBJ_GetChild(JOBJ *joint, JOBJ **child, int index, ...) { *child = &model.joint[index]; }
GOBJ *GObj_Create(int a, int b, int c) { return &inputs; }
void GObj_AddUserData(GOBJ *gobj, int kind, void *destroy, void *data) { gobj->userdata = data; }
GOBJProc *GObj_AddProc(GOBJ *gobj, void *cb, int priority) {
    if (priority == 15) track_lines = cb;
    else think_inputs = cb;
    return 0;
}
void GObj_AddObject(GOBJ *gobj, u8 kind, void *object) {}
void GXLink_Common(GOBJ *gobj, int pass) {}
void OSReport(char *text, ...) {}
void __assert(const char *file, int line, const char *text) {}
static void StartModel(void) {
    memset(&model, 0, sizeof(model)); memset(heap, 0, sizeof(heap)); heap_used = 0;
    lab.controller = (JOBJDesc *)&lab;
    for (int i = 0; i < 20; ++i) {
        model.joint[i].dobj = model.part[i];
        for (int k = 0; k < 5; ++k) {
            model.part[i][k].next = k < 4 ? &model.part[i][k + 1] : 0;
            model.part[i][k].mobj = &model.look[i][k];
            model.look[i][k].mat = &model.color[i][k];
        }
    }
}
/* Whether the controller's on screen, which buttons are lit, as the pad's bits, and its two
 * sticks, in hundredths of all the way. */
int TestInputs(int what) {
    think_inputs(&inputs);
    int lit = 0;
    for (int i = 0; i < BTN_NUM; ++i) {
        GXColor c = model.color[button_lookup[i].jobj][button_lookup[i].dobj].diffuse;
        if (c.r == 255 && c.g == 255 && c.b == 255) lit |= button_bits[i];
    }
    JOBJ *stick = &model.joint[what < 4 ? 10 : 8];
    float at = what & 1 ? stick->trans.Y : stick->trans.X;
    return what == 0 ? model.joint[0].trans.Z == 0 : what == 1 ? lit : (int)(at * 100 / 2.3f + (at < 0 ? -.5f : .5f));
}

// Test ------------------------------------------------------------------------

/* What 0x80031060 returns, the camera's flag: li r3,flag; blr. */
void TestCameraFlag(int flag) {
    u32 *code = (u32 *)0x80031060;
    code[0] = 0x38600000 | flag; code[1] = 0x4E800020;
    asm volatile("dcbst 0,%0; sync; icbi 0,%0; isync" : : "r"(code));
}
/* The CPU's FTKIND_* and CKIND_*, and its gravity and terminal velocity by TestFall. */
void TestStart(int cpu, int cpu_ckind, int random) {
    float gravity = ft[1].attr.gravity, terminal = ft[1].attr.terminal_velocity;
    memset(&vars, 0, sizeof(vars));
    memset(ft, 0, sizeof(ft));
    memset(nana_ft, 0, sizeof(nana_ft));
    memset(PadGetEngine(0), 0, sizeof(HSD_Pad));
    memset(restarted, 0, sizeof(restarted));
    event_vars = &vars;
    vars.game_timer = 1;
    vars.settings = &api;
    vars.hudcam_gobj = &event;
    vars.GFX_Start = GFXStart;
    vars.carry_store = CarryStore;
    vars.carry_take = CarryTake;
    vars.restart_on_fighters = Restart;
    vars.set_osd_suppression = Suppress;
    vars.set_timing_overlay = Overlay;
    overlay = 0;
    TestCameraFlag(0);
    for (int i = 0; i < 2; ++i) {
        fighters[i].userdata = &ft[i]; fighters[i].hsd_object = &joints[i];
        nanas[i].userdata = &nana_ft[i]; nanas[i].hsd_object = &joints[i];
        ft[i].fighter = &fighters[i];
        ft[i].camera_subject = &subjects[i];
        nana_ft[i].camera_subject = &subjects[i + 2];
        nana_ft[i].flags.ms = 1;
        ft[i].ply = nana_ft[i].ply = i;
    }
    ft[0].kind = FTKIND_FOX; ft[1].kind = cpu;
    ft[1].attr.gravity = gravity; ft[1].attr.terminal_velocity = terminal;
    ft[0].attr.jump_startup_time = 3; ft[0].attr.aerial_friction = .02f; ft[0].attr.air_jump_h_multiplier = .9f;
    ft[0].attr.jump_h_initial_velocity = .72f; ft[0].attr.jump_h_max_velocity = 1.7f;
    ft[0].attr.ground_to_air_jump_momentum_multiplier = .83f;
    ft[0].attr.aerial_drift_stick_mult = .06f; ft[0].attr.aerial_drift_base = .02f; ft[0].attr.aerial_drift_max = .83f;
    slot_type = 0;
    kinds[0] = CKIND_FOX; kinds[1] = cpu_ckind;
    top = 200;
    seed = random;
    *stc_colldata = &stage; *stc_collline = lines; *stc_collvert = verts;
    memset(&pressed, 0, sizeof(pressed));
    *stc_gobj_lookup = plinks;
    texts_used = paused = writes = ended = saved_card = placed = starts = 0;
    StartModel();
    Event_Init(&event);
}
void TestSet(int id, u32 value) { values[id] = value; }
/* As floats' bits. */
void TestFall(u32 gravity, u32 terminal) { ft[1].attr.gravity = *(float *)&gravity; ft[1].attr.terminal_velocity = *(float *)&terminal; }
void TestNoFloors(void) { stage.line_num = stage.vert_num = 0; }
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
/* The event's part of a frame. */
void TestThink(void) {
    Event_Think(&event);
    ++vars.game_timer;
    PadGetEngine(0)->down = 0;
}
int TestFighter(int who) { return (int)&ft[who]; }
void TestState(int who, int state) { State(&ft[who], state); }
void TestHitstun(int on) { ft[1].flags.hitstun = on; }
void TestAir(int air) { ft[1].phys.air_state = air; }
/* Damage, from a new move or not, with hitlag or without. */
void TestHurt(int damage, int fresh, int hitlag) {
    ft[1].dmg.percent += damage;
    ft[1].dmg.atk_instance_hurtby += fresh;
    ft[1].dmg.hitlag_frames = hitlag;
}
/* The game takes a KO's percent off the HUD. */
void TestDead(int who, int on) {
    ft[who].flags.dead = on;
    if (on) stc_matchhud->element_data[who].is_removed = 1;
}
int TestPercentGone(int who) { return stc_matchhud->element_data[who].is_removed; }
void TestFollower(void) { ft[1].flags.has_follower = 1; }
void TestPause(int value) { paused = value; }
void TestPad(int held) {
    HSD_Pad *pad = PadGetEngine(0);
    pad->down = held & ~pad->held;
    pad->held = held;
}
void TestRow(int row, int value) {
    Options_Main[row].val = value;
    if (Options_Main[row].OnChange) Options_Main[row].OnChange(0, value);
}
int TestRowValue(int row) { return Options_Main[row].val; }
/* A number row as the menu writes it, or a list's choice. */
static char row_text[64];
int TestRowText(int row) {
    if (Options_Main[row].kind == OPTKIND_STRING) return (int)Options_Main[row].values[Options_Main[row].val];
    sprintf(row_text, Options_Main[row].format, Options_Main[row].val);
    return (int)row_text;
}
int TestRange(int row, int most) { return Options_Main[row].value_min + (most ? Options_Main[row].value_num - 1 : 0); }
int TestDescription(int option, int line) { return (int)Options_Main[option].desc[line]; }
int TestSaved(int id) { return values[id]; }
int TestText(int text, int line) { return (int)drawn[text][line]; }
int TestAt(int text, int y) { return y ? texts[text].trans.Y : texts[text].trans.X; }
int TestLineAt(int text, int line) { return line_y[text][line]; }
int TestHidden(int text) { return texts[text].hidden; }
int TestColor(int text, int line) { return colors[text][line]; }
void TestRestart(void) { MatchSwap_BeforeRestart(); }
void TestResetStats(void) { ResetStats(0); }
void TestExit(void) { Exit(0); }
int TestDisplay(int pass) { int before = starts; display(&event, pass); return starts - before; }
/* You, as someone whose lines don't need a blaster, in the air or not with your jumps used, then a frame of the
 * line's own process, and the batches it draws on a pass. */
void TestLineFighter(int air, int used) {
    ft[0].kind = FTKIND_MARTH;
    ft[0].phys.air_state = air;
    ft[0].jump.jumps_used = used;
    ft[0].attr.max_jumps = 2;
}
void TestTrackLines(void) { track_lines(&inputs); }
int TestDrawLines(int pass) { int before = starts; draw_lines(&inputs, pass); return starts - before; }
int TestLinesPass(void) { return LINES_GX_PASS; }
int TestStarted(int i, int what) { return started[i][what]; }
/* The window at a percent with a DI angle, you standing at x and y (hundredths) and facing a way. Past the floor's bit it's
 * whether the floor ends it. */
int TestWindow(int percent, int angle, int x, int y, int facing) {
    ft[0].phys.pos = (Vec3){x * .01f, y * .01f, 0};
    ft[0].facing_direction = facing;
    attempt.phase = PHASE_FOLLOW;
    attempt.di = angle;
    WorkOutWindow(&ft[0], &ft[1], percent);
    return window.frames | window.floor << 16;
}
/* The best up air's frame, the frames to jump on for it and the ones to press it on, a byte each, or -1. */
int TestBest(int percent, int angle, int facing, int what) {
    const UThrowBest *run = BestUpAir(facing, angle, percent);
    if (!run) return -1;
    const UThrowWay *way = &UThrow_Ways[run->way];
    int last = UTHROW_LAST_PRESS(run->hit), values[] = {run->hit, way->jump, way->jump_last, last - way->start, last - way->start_last,
        way->double_jump, way->full, way->back, last - way->press, UTHROW_ACROSS(way->across), UTHROW_FIRST_HIT(run->hit, way)};
    return run->hit || !what ? values[what] : 0;
}
/* Where Fox is and how fast he's going across, as floats' bits, for the CPU playing him. */
void TestFox(u32 x, u32 y, u32 speed) {
    ft[0].phys.pos.X = *(float *)&x; ft[0].phys.pos.Y = *(float *)&y; ft[0].phys.self_vel.X = *(float *)&speed;
}
/* How fast he's going up, and the CPU's place, its fall and what's left of its launch, as floats' bits. */
void TestFace(int way) { ft[0].facing_direction = way; }
void TestRise(u32 speed) {
    ft[0].phys.self_vel.Y = *(float *)&speed;
    ft[0].attr.gravity = .23f; ft[0].attr.terminal_velocity = 2.8f;
}
void TestFlown(u32 x, u32 y, u32 fall, u32 across, u32 up) {
    ft[1].phys.pos.X = *(float *)&x; ft[1].phys.pos.Y = *(float *)&y; ft[1].phys.self_vel.Y = *(float *)&fall;
    ft[1].phys.kb_vel.X = *(float *)&across; ft[1].phys.kb_vel.Y = *(float *)&up;
}
void TestCPUAt(u32 x) { ft[1].phys.pos.X = *(float *)&x; }
/* The up air's frame. */
void TestAttackFrame(int frame) { ft[0].state.frame = frame; }
void TestStick(int y) { PadGetEngine(0)->fstickY = y * .01f; }
void TestCStick(int y) { PadGetEngine(0)->fsubstickY = y * .01f; }
int TestInfo(int key) {
    switch (key) {
        case 0: return attempt.phase;
        case 1: return next.percent;
        case 2: return next.rep;
        case 3: return next.di;
        case 4: return stats.hits;
        case 5: return stats.attempts;
        case 6: return result.hit;
        case 7: return result.frame;
        case 8: return window.frames;
        case 9: return ft[1].cpu.lstickX;
        case 10: return ft[1].cpu.lstickY;
        case 11: return placed;
        case 12: return writes;
        case 13: return ended * 10 + stc_match->state;
        case 14: return nana_ft[1].state_id == ASID_SLEEP && nana_ft[1].phys.pos.Y < -900;
        case 15: return ft[0].input.held;
        case 16: return FighterSwap_SlotSize(0) * 100 + FighterSwap_SlotSize(1);
        case 17: return stale[0][3] | stale[1][3];
        case 18: return saved_card;
        case 19: return texts_used;
        case 20: return ft[1].cpu.ai * 1000 + (ft[1].cpu.held != 0);
        case 21: return slot_type;
        case 22: return ft[0].cpu.held;
        case 23: return ft[0].cpu.lstickX;
        case 24: return ft[0].cpu.lstickY;
        case 25: return ft[0].cpu.cstickY;
        case 26: return suppressed ? *suppressed : -1;
        case 27: return overlay;
        case 28: return attempt.left;
        case 29: return overlaid;
        case 30: return attempt.wait;
        case 31: return attempt.waited;
    }
    return 0;
}
/* How long ago its tech says it was pressed, its stick across and its buttons. */
int TestTech(int what) { return what == 0 ? ft[1].input.timer_LR : what == 1 ? ft[1].cpu.lstickX : ft[1].cpu.held; }
int TestPressed(int what) { return ((int *)&pressed)[what]; }
void TestGun(void) { plinks[MATCHPLINK_ITEM] = &item; gun_out = 1; gun_lost = 0; }
int TestGunLost(void) { return gun_lost; }
void TestItem(void) { plinks[MATCHPLINK_ITEM] = &item; }
int TestItems(void) { return plinks[MATCHPLINK_ITEM] != 0; }
void TestStale(void) { stale[0][3] = stale[1][3] = 5; }
