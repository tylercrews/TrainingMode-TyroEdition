/* Production Meteor Cancel Training with fixtures at the engine boundary: two
 * fighters test_meteorcancel.py fills in every frame from the game's own code,
 * a flat stage and the text as drawn. */
#include "../src/meteorcancel.c"
#include <stdarg.h>

static EventVars vars;
static GOBJ event, fighters[2], nanas[2];
static FighterData ft[2], nana_ft[2];
static JOBJ joints[2], hips[2];
static FighterBone bones[2][8];
static CmSubject subjects[4];
static CollDataStage stage;
static CollLine lines[4];
static CollLineDesc descs[4];
static CollVert verts[8];
static int paused, ended, saved_card, placed, stale[2][11], kinds[2], restarted[5], entered, clears;
static u32 values[TM_MC_PREF_COUNT], writes;
static Vec2 hip_at; // Your hip, from your feet.
static const s16 *overlay;
static GOBJ items[2], *item_lists[64];
static ItemData item_data[2];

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
/* Fox's blaster, out: the game crashes if it's gone before he can put it away. */
static int gun_out, gun_lost;
void Fighter_EnterSleep(GOBJ *object, int ms) { State(object->userdata, ASID_SLEEP); if (object == &fighters[0]) gun_out = 0; }
void Fighter_EnterRebirth(GOBJ *object) { State(object->userdata, ASID_REBIRTH); ((FighterData *)object->userdata)->flags.dead = 0; }
void Fighter_EnterWait(GOBJ *object) { State(object->userdata, ASID_WAIT); }
void Fighter_EnterFall(GOBJ *object) { State(object->userdata, ASID_FALL); entered = ASID_FALL; }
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
s8 Fighter_BoneLookup(FighterData *f, int bone) { return bone == HipN ? 4 : 0; }
int JOBJ_GetWorldPosition(JOBJ *joint, Vec3 *add, Vec3 *out) {
    int i = joint == &hips[1];
    *out = (Vec3){ft[i].phys.pos.X + hip_at.X * ft[i].facing_direction, ft[i].phys.pos.Y + hip_at.Y, 0};
    return 0;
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
int HSD_Randi(int max) { return 0; }
int SFX_PlayCommon(int id) { return 0; }
void Item_Destroy(GOBJ *item) {
    if (gun_out) gun_lost = 1;
    GOBJ **at = &item_lists[MATCHPLINK_ITEM];
    while (*at && *at != item) at = &(*at)->next;
    if (*at) { *at = item->next; ++clears; }
}
void ActionStateChange(float start, float speed, float blend, GOBJ *fighter, int state, int flags, GOBJ *other) {
    State(fighter->userdata, state);
    entered = fighter == &fighters[1] ? state : entered;
}
void Fighter_AdvanceScript(GOBJ *fighter) {}

static u32 Read(unsigned field, unsigned index) { return field == TM_SETTING_METEOR_CANCEL ? values[index] : 0; }
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_METEOR_CANCEL) { values[index] = value; ++writes; }
}
static const TMSettingsAPI api = {Read, Write, 0};
static void Overlay(const s16 *value) { overlay = value; }
static int Restart(int hmn, int hmn_costume, int cpu, int costume) {
    restarted[0]++; restarted[1] = hmn; restarted[2] = cpu; restarted[3] = costume; restarted[4] = overlay != 0;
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

#include "practice_speed_stubs.h"

// Test ------------------------------------------------------------------------

/* Both characters' FTKIND_* and the CPU's CKIND_*, and the move that's saved. */
void TestStart(int hmn, int cpu, int cpu_ckind, int move) {
    memset(&vars, 0, sizeof(vars));
    memset(ft, 0, sizeof(ft));
    memset(nana_ft, 0, sizeof(nana_ft));
    memset(PadGetEngine(0), 0, sizeof(HSD_Pad));
    memset(restarted, 0, sizeof(restarted));
    memset(item_lists, 0, sizeof(item_lists));
    event_vars = &vars;
    vars.game_timer = 1;
    vars.settings = &api;
    vars.HUD_DrawInfoPanel = InfoPanel;
    vars.set_cpu_invincibility_overlay = Overlay;
    vars.restart_on_fighters = Restart;
    vars.carry_store = CarryStore;
    vars.carry_take = CarryTake;
    for (int i = 0; i < 2; ++i) {
        fighters[i].userdata = &ft[i]; fighters[i].hsd_object = &joints[i];
        nanas[i].userdata = &nana_ft[i]; nanas[i].hsd_object = &joints[i];
        ft[i].fighter = &fighters[i];
        ft[i].camera_subject = &subjects[i];
        ft[i].bones = bones[i];
        bones[i][4].joint = &hips[i];
        nana_ft[i].camera_subject = &subjects[i + 2];
        nana_ft[i].flags.ms = 1;
        ft[i].ply = nana_ft[i].ply = i;
    }
    ft[0].kind = hmn; ft[1].kind = cpu;
    kinds[0] = CKIND_FOX; kinds[1] = cpu_ckind;
    values[TM_MC_MOVE] = move;
    hip_at = (Vec2){1, 7};
    descs[0].vert_prev = 0; descs[0].vert_next = 1; descs[0].is_floor = 1;
    lines[0].desc = &descs[0];
    verts[0].pos_curr = (Vec2){-85, 0}; verts[1].pos_curr = (Vec2){85, 0};
    stage.line_num = 1; stage.vert_num = 2;
    *stc_colldata = &stage; *stc_collline = lines; *stc_collvert = verts;
    *stc_gobj_lookup = item_lists;
    texts_used = panel_draws = paused = writes = ended = saved_card = placed = clears = 0;
    Event_Init(&event);
}
/* A floor whose ledges are at different heights and slope up to the middle (x1000). */
void TestSlope(int half, int left, int middle, int right) {
    float w = half / 1000.f, heights[3] = {left / 1000.f, middle / 1000.f, right / 1000.f};
    for (int i = 0; i < 2; ++i) {
        descs[i].vert_prev = 2 * i; descs[i].vert_next = 2 * i + 1; descs[i].is_floor = 1;
        lines[i].desc = &descs[i];
        verts[2 * i].pos_curr = (Vec2){w * (i - 1), heights[i]};
        verts[2 * i + 1].pos_curr = (Vec2){w * i, heights[i + 1]};
    }
    stage.line_num = 2; stage.vert_num = 4;
}
/* The event's part of a frame. Python fills in the fighters before it and reads them after. */
void TestThink(int down, int repeat) {
    HSD_Pad *pad = PadGetEngine(0);
    pad->down = pad->held = down;
    pad->repeat = repeat;
    entered = 0;
    Event_Think(&event);
    pad->down = pad->held = pad->repeat = 0;
    ++vars.game_timer;
}
int TestFighter(int who) { return (int)&ft[who]; }
/* What the game's state changes put back, for the state you or the CPU are in now. */
void TestNative(int who) { ft[who].cb.Phys = 0; ft[who].cb.Coll = 0; }
/* Whether the event moves the CPU this frame, and if so it sets its speed. */
int TestGlide(void) {
    if (ft[1].cb.Phys != Glide) return 0;
    ft[1].cb.Phys(&fighters[1]);
    ft[1].cb.Coll(&fighters[1]);
    return 1;
}
int TestHang(void) {
    if (ft[0].cb.Phys != HoldInAir || ft[0].cb.Coll != NoCollision || ft[0].cb.IASA || ft[0].cb.Anim) return 0;
    ft[0].cb.Phys(&fighters[0]);
    return 1;
}
void TestHitbox(int i, int active, int element) { ft[1].hitbox[i].active = active; ft[1].hitbox[i].attribute = element; }
int TestActive(void) {
    int out = 0;
    for (int i = 0; i < 4; ++i) out |= (ft[1].hitbox[i].active != 0) << i;
    return out;
}
int TestNudge(void) { return ft[0].flags.nudge_disable && ft[1].flags.nudge_disable && ft[1].hurt.kind_game == 2 && !ft[0].hurt.kind_game; }
void TestHip(int x, int y) { hip_at = (Vec2){x / 1000.f, y / 1000.f}; }
void TestFollower(int who) { ft[who].flags.has_follower = 1; }
void TestPause(int value) { paused = value; }
// Two items, one of them the CPU's.
void TestItems(void) {
    items[0].next = &items[1]; items[1].next = 0;
    items[0].userdata = &item_data[0]; items[1].userdata = &item_data[1];
    item_data[0].fighter_gobj = &fighters[0]; item_data[1].fighter_gobj = &fighters[1];
    item_lists[MATCHPLINK_ITEM] = &items[0];
}
void TestPick(int move) { Options_Main[OPT_MOVE].OnChange(0, move); }
int TestText(int text, int line) { return (int)drawn[text][line]; }
int TestColor(int text, int line) { return colors[text][line]; }
int TestPanel(int row, int column) { return (int)panel_rows[row][column]; }
int TestDrawPanel(void) { int before = panel_draws; panel(&event, 0); panel(&event, 2); return panel_draws - before; }
int TestDescription(int line) { return (int)Options_Main[OPT_MOVE].desc[line]; }
int TestMove(int i) { return (int)Options_Main[OPT_MOVE].values[i]; }
int TestHits(void) { return (int)mc_hits; }
int TestFirsts(void) { return (int)mc_first; }
int TestOffered(int i) { return i < FighterSwap_SlotSize(1) ? FighterSwap_SlotKind(1, i) : -1; }
int TestInfo(int key) {
    switch (key) {
        case 0: return attempt.phase;
        case 1: return placed;
        case 2: return setup.pick;
        case 3: return setup.percent;
        case 4: return setup.side;
        case 5: return attempt.hit;
        case 6: return result.cancel;
        case 7: return result.by;
        case 8: return result.late;
        case 9: return result.early[JUMP];
        case 10: return result.early[UP_B];
        case 11: return result.window;
        case 12: return result.hitstun;
        case 13: return entered;
        case 14: return Options_Main[OPT_MOVE].value_num;
        case 15: return values[TM_MC_MOVE];
        case 16: return writes;
        case 17: return ended * 10 + stc_match->state;
        case 18: return overlay ? *overlay : -1;
        case 19: return event_osds.header->hidden && event_osds.osd[0]->hidden;
        case 20: return nana_ft[0].state_id == ASID_SLEEP && nana_ft[0].phys.pos.Y < -900;
        case 21: return nana_ft[1].state_id == ASID_SLEEP && nana_ft[1].phys.pos.Y < -900;
        case 22: return clears;
        case 23: return attempt.landed;
        case 24: return Options_Main[OPT_MOVE].val;
        case 25: return result.fell * 1000;
        case 26: return ft[0].input.held;
        case 27: return stale[0][3] | stale[1][3];
        case 28: return saved_card;
    }
    return 0;
}
int TestRestart(int i) { return restarted[i]; }
void TestStale(void) { stale[0][3] = stale[1][3] = 5; }
void TestExit(void) { Exit(0); }
void TestGun(void) { gun_out = 1; gun_lost = 0; }
int TestGunLost(void) { return gun_lost; }
