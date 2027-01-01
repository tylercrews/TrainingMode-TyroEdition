/* Production Home Run Contest Field Play with fixtures at the engine boundary:
 * the stage's lines as the contest leaves them, its camera takeover each frame,
 * and its floor pieces. */
#include "../src/homerun.c"
#include <stdarg.h>
#define LINES 12
#define SCALE 1000
static EventVars vars;
static GOBJ event, fighters[2], follow_gobj, map_gobj, piece_gobjs[80];
static FighterData ft[2];
static JOBJ joints[2];
static CmSubject subjects[2];
static MapData map_data, piece_data[80];
static GOBJ *pieces[FIELD_PIECES];
static CollDataStage stage;
static CollLine lines[LINES];
static CollLineDesc descs[LINES];
static CollVert verts[LINES * 2];
static grGroundParam params;
static int paused, ended, saved, made, destroyed, wrong_order, sleeps, rebirths, follow_priority;
static void (*follow)(GOBJ *), (*steady)(GOBJ *);
static int steady_link, steady_priority;
static GOBJ steady_gobj;
int GrColl_CheckIfLineEnabled(int line) { return 1; }
int GrColl_RaycastGround(Vec3 *pos, int *index, int *kind, Vec3 *slope, int a, int b, int c, void *cb,
                         float x0, float y0, float x1, float y1, float z) { return 0; }
void memset(void *to, int value, int size) { u8 *p = to; while (size--) *p++ = value; }
void memcpy(void *to, const void *from, int size) { u8 *d = to; const u8 *s = from; while (size--) *d++ = *s++; }
GOBJ *Fighter_GetGObj(int ply) { return ply ? 0 : &fighters[0]; }
GOBJ *Fighter_GetSubcharGObj(int ply, int ms) { return &fighters[ms]; }
void Fighter_EnterSleep(GOBJ *object, int ms) { ((FighterData *)object->userdata)->state_id = ASID_SLEEP; ++sleeps; }
void Fighter_EnterRebirth(GOBJ *object) {
    FighterData *f = object->userdata;
    f->state_id = ASID_REBIRTH; f->flags.dead = 0; ++rebirths;
}
void Fighter_EnterWait(GOBJ *object) { ((FighterData *)object->userdata)->state_id = ASID_WAIT; }
void Fighter_SetGrounded(FighterData *f) { f->phys.air_state = 0; }
void Fighter_SetPosition(int ply, int ms, Vec3 *position) { }
void Fighter_UpdateCameraBox(GOBJ *object) { }
void Fighter_SetAllHurtboxState(GOBJ *object, int kind) { }
void EnvironmentCollision_WaitLanding(GOBJ *object) { }
void JOBJ_SetMtxDirtySub(JOBJ *object) { }
void Memcard_SaveIfChanged(void) { ++saved; }
static int slot_type;
static char archive_asked[8];
void Fighter_SetSlotType(int ply, int kind) { if (!ply) slot_type = kind; }
int Fighter_GetSlotType(int ply) { return slot_type; }
void Fighter_ZeroCPUInputs(FighterData *f) { f->cpu.held = 0; f->cpu.lstickX = f->cpu.lstickY = f->cpu.cstickX = f->cpu.cstickY = 0; }
// No model here: tests/test_uthrow.py has the controller.
void *Archive_GetPublicAddress(HSD_Archive *archive, char *symbol) { for (int i = 0; i < 4; ++i) archive_asked[i] = symbol[i]; return 0; }
void Match_EndVS(void) { ++ended; }
int Pause_CheckStatus(int arg) { return paused; }
GOBJ *GObj_Create(int entity_class, int p_link, int p_priority) {
    if (p_link == 7) return &follow_gobj;
    steady_link = p_link;
    return &steady_gobj;
}
GOBJProc *GObj_AddProc(GOBJ *gobj, void *cb, int priority) {
    if (gobj == &steady_gobj) { steady = cb; steady_priority = priority; }
    else { follow = cb; follow_priority = priority; }
    return 0;
}
// The camera snaps to its subjects: with none, it stays where it was.
void Match_CorrectCamera(void) {
    if (!subjects[0].kind && !subjects[0].is_disable) stc_matchcam->x14_current.X = ft[0].phys.pos.X;
}
GOBJ *Stage_GetMapGObj(int index) { return index == 10 ? &map_gobj : 0; }
static int PieceIndex(GOBJ *piece) { return ((MapData *)piece->userdata)->xc4 >> 16; }
void Stage_DestroyMapGObj(GOBJ *piece) { piece->userdata = 0; ++destroyed; }
GOBJ *HomeRun_CreateFloorPiece(int index) {
    for (int i = 0; i < 80; ++i) {
        if (piece_gobjs[i].userdata) continue;
        piece_gobjs[i].userdata = &piece_data[i];
        piece_data[i].xc4 = index << 16 | 100; // The low half is its sign's number.
        ++made;
        return &piece_gobjs[i];
    }
    ++wrong_order; // More pieces alive than the stage ever has.
    return 0;
}
/* The OSDs: the row's saved flags, TM's observer and the text as drawn. */
static Text texts[OSD_SPOTS];
static char osd_lines[OSD_SPOTS][3][24];
static u32 line_colors[OSD_SPOTS][3];
static int text_count, dash_flag, pivot_flag, fuse_flag, flag_writes;
static ftCommonData common;
static void (*observer_timing)(FighterData *, int, int);
static void (*observer_clear)(void);
static u32 Read(unsigned field, unsigned index) {
    if (field != TM_SETTING_FLAG) return 0;
    return index == TM_FLAG_MAX_DASH_DANCE ? dash_flag : index == TM_FLAG_PIVOT_FSMASH ? pivot_flag : index == TM_FLAG_DASH_FUSE ? fuse_flag : 0;
}
static void Write(unsigned field, unsigned index, u32 value) {
    if (field != TM_SETTING_FLAG) return;
    if (index == TM_FLAG_MAX_DASH_DANCE) { dash_flag = value; ++flag_writes; }
    if (index == TM_FLAG_PIVOT_FSMASH) { pivot_flag = value; ++flag_writes; }
    if (index == TM_FLAG_DASH_FUSE) fuse_flag = value;
}
static const TMSettingsAPI api = {Read, Write, 0};
static void SetObserver(void (*contact)(FighterData *, int, int, int, int), void (*timing)(FighterData *, int, int),
                        void (*clear)(void)) {
    observer_timing = timing;
    observer_clear = clear;
}
/* The character switch: you're Fox in slot 0, and slot 1 is empty (0x21), as CSS_InitPlayerData leaves it. */
static int menu_sfx, fighter_restarts, restart_args[4], carried, carry_tag;
int Fighter_GetExternalID(int ply) { return ply ? 0x21 : CKIND_FOX; }
int Fighter_GetCostumeID(int ply) { return 0; }
int SFX_PlayCommon(int sfx) { menu_sfx = sfx; return 0; }
int sprintf(char *out, const char *format, ...) {
    va_list args;
    va_start(args, format);
    char *start = out;
    for (; *format; ++format) {
        if (format[0] == '%' && format[1] == 's') {
            for (const char *s = va_arg(args, const char *); *s; ++s) *out++ = *s;
            ++format;
        } else *out++ = *format;
    }
    *out = 0;
    va_end(args);
    return out - start;
}
static int RestartOnFighters(int hmn_kind, int hmn_costume, int cpu_kind, int cpu_costume) {
    ++fighter_restarts;
    restart_args[0] = hmn_kind; restart_args[1] = hmn_costume;
    restart_args[2] = cpu_kind; restart_args[3] = cpu_costume;
    return 1;
}
static void *CarryStore(u32 tag, u32 size) { carry_tag = tag; return size == sizeof(carried) ? &carried : 0; }
static const void *CarryTake(u32 tag, u32 size) {
    if (!tag || tag != carry_tag) return 0;
    carry_tag = 0;
    return &carried;
}
int Text_CreateCanvas(int sis, GOBJ *cam, int entity, int plink, int priority, int gxlink, int gxpri, int cobjpri) { return 1; }
Text *Text_CreateText(int sis, int canvas) { return &texts[text_count++ % OSD_SPOTS]; }
static void Draw(Text *text, int row, const char *fmt, va_list args) {
    char *out = osd_lines[text - texts][row];
    for (const char *c = fmt; *c; ++c) {
        if (c[0] != '%' || c[1] != 'd') { *out++ = *c; continue; }
        int number = va_arg(args, int), size = 1;
        while (number / size >= 10) size *= 10;
        for (; size; size /= 10) *out++ = '0' + number / size % 10;
        ++c;
    }
    *out = 0;
}
int Text_AddSubtext(Text *text, float x, float y, char *fmt, ...) {
    int row = y / 22;
    va_list args; va_start(args, fmt); Draw(text, row, fmt, args); va_end(args);
    return row;
}
void Text_SetText(Text *text, int row, const char *fmt, ...) {
    va_list args; va_start(args, fmt); Draw(text, row, fmt, args); va_end(args);
}
void Text_SetColor(Text *text, int row, GXColor *color) { line_colors[text - texts][row] = *(u32 *)color; }
static void Line(int i, float x0, float y0, float x1, float y1) {
    descs[i].vert_prev = i * 2; descs[i].vert_next = i * 2 + 1; descs[i].is_floor = 1;
    lines[i].desc = &descs[i];
    verts[i * 2].pos_curr = (Vec2){x0, y0}; verts[i * 2 + 1].pos_curr = (Vec2){x1, y1};
}
/* The fuse, drawn behind the fighters. Its vertices go to the GX pipe, which a test reads. */
static void (*draw_fuse)(GOBJ *, int);
static int vertices;
void GObj_AddGXLink(GOBJ *gobj, void *cb, int link, int priority) { if (link == LINES_GX_LINK) draw_fuse = cb; }
static void GFXStart(u16 count, GFX_Params params) { if (params.shape == GX_QUADS && params.no_depth) vertices += count; }
void TestCameraFlag(int flag) {
    u32 *code = (u32 *)0x80031060;
    code[0] = 0x38600000 | flag; code[1] = 0x4E800020;
    asm volatile("dcbst 0,%0; sync; icbi 0,%0; isync" : : "r"(code));
}
int TestDrawFuse(int pass) { vertices = 0; draw_fuse(0, pass); return vertices; }
int TestFusePass(void) { return LINES_GX_PASS; }
int TestFuseFrame(void) { return Fuse_Frame(&ft[0]); }
int TestFuseLength(int kind) { return coasting_dash[kind]; }
void TestFuseRow(int on) { Options_Main[OPT_FUSE].val = on; Options_Main[OPT_FUSE].OnChange(0, on); }
int TestFuseValue(int saved) { return saved ? fuse_flag : Options_Main[OPT_FUSE].val; }
void TestInit(void) {
    TestCameraFlag(0);
    event_vars = &vars;
    *stc_ftcommon = &common;
    vars.game_timer = 1;
    vars.settings = &api;
    vars.set_powershield_observer = SetObserver;
    vars.GFX_Start = GFXStart;
    vars.restart_on_fighters = RestartOnFighters;
    vars.carry_store = CarryStore;
    vars.carry_take = CarryTake;
    fighters[0].userdata = &ft[0]; fighters[1].userdata = &ft[1];
    for (int i = 0; i < 2; ++i) {
        fighters[i].hsd_object = &joints[i];
        ft[i].camera_subject = &subjects[i];
        ft[i].flags.ms = i;
    }
    ft[0].phys.pos = (Vec3){-25, 44, 0}; // The contest's own spawn, on the pillar.
    ft[0].facing_direction = 1;
    // GrHr.dat's floors, the last pushed out to 34652.3 by the stage's update.
    Line(0, -201.62f, 1.9f, -22.82f, 1.716f);
    Line(1, -47.64f, 36.41f, -43.52f, 39.77f);
    Line(2, -43.52f, 39.77f, 49.98f, 39.77f);
    Line(3, 28.75f, 1.716f, 34652.3f, 2.084f);
    Line(4, 49.98f, 39.77f, 54.09f, 36.41f);
    stage.line_num = 5; stage.vert_num = 10;
    *stc_colldata = &stage; *stc_collline = lines; *stc_collvert = verts;
    params.scale = 1; stc_stage->grGroundParam = &params;
    map_gobj.userdata = &map_data; map_data.xc4 = (int)pieces;
    for (int i = 0; i < 17; ++i) pieces[i] = HomeRun_CreateFloorPiece(i);
    made = 0;
    Event_Init(&event);
}
// The stage's update, then the event's own proc after it.
static void StageUpdate(void) {
    for (int i = 0; i < 2; ++i) { subjects[i].kind = 1; subjects[i].is_disable = 1; }
    follow(0);
}
void TestThink(int down) {
    ft[0].input.down = down;
    Event_Think(&event);
    StageUpdate();
    ft[0].input.down = 0;
    ++vars.game_timer;
}
/* One frame of your own camera update, as Fox, at x (thousandths) facing a way, then the event's. */
int TestSubject(void) { return (int)&subjects[0]; }
void TestSteady(int x, int facing) {
    ft[0].phys.pos.X = subjects[0].cam_pos.X = x / 1000.f;
    subjects[0].boundleft_proj = facing > 0 ? -9 : -22;
    subjects[0].boundright_proj = facing > 0 ? 22 : 9;
    steady(0);
}
void TestMove(int x, int y) { ft[0].phys.pos = (Vec3){x, y, 0}; }
void TestSet(int key, int value) {
    if (key == 0) paused = value;
    if (key == 1) ft[0].flags.dead = value;
    if (key == 2) ft[0].flags.has_follower = value;
    if (key == 3) ft[0].facing_direction = value;
}
/* The event read again with its flags saved (bit 0 Max Dash Dance, 1 Pivot Fsmash), as the fighter `kind`. */
void TestDashOSDs(int saved, int kind) {
    dash_flag = saved & 1; pivot_flag = saved >> 1; ft[0].kind = kind; text_count = 0; Event_Init(&event);
}
void TestDashChange(int value) {
    Options_Main[OPT_OSDS].val = value;
    Options_Main[OPT_OSDS].OnChange(0, value);
}
/* A state change, as ShiftStates.asm reports it, for Popo or you, or Nana. */
void TestDashTiming(int state, int count, int facing, int next, int who) {
    ft[who].state_id = state; ft[who].TM.state_frame = count; ft[who].facing_direction = facing;
    if (observer_timing) observer_timing(&ft[who], 2, next);
}
/* The fighter and PlCo's numbers, for a test to write, and the observer as TM calls it for them. */
int TestFighter(void) { return (int)&ft[0]; }
int TestCommon(void) { return (int)&common; }
void TestTiming(int phase, int next) { if (observer_timing) observer_timing(&ft[0], phase, next); }
void TestDashClear(void) { observer_clear(); }
int TestOSDsValue(int value) { return (int)Options_Main[OPT_OSDS].values[value]; }
int TestDashText(int osd, int row) { return (int)osd_lines[osd][row]; }
int TestDashInfo(int key) {
    if (key < 6) return line_colors[key / 3][key % 3];
    if (key < 8) return texts[key - 6].hidden;
    if (key == 8) return dash_flag;
    if (key == 9) return flag_writes;
    if (key == 10) return observer_timing != 0;
    if (key == 11) return Options_Main[OPT_OSDS].val == Options_Main[OPT_OSDS].val_prev ? Options_Main[OPT_OSDS].val : -1;
    if (key < 40) return longest_dash[key - 12];
    if (key == 40) return pivot_flag;
    if (key == 41) return Options_Main[OPT_OSDS].kind == OPTKIND_STRING ? Options_Main[OPT_OSDS].value_num : -1;
    return -1;
}
void TestShow(int on) { Options_Main[OPT_SHOW].val = on; Options_Main[OPT_SHOW].OnChange(0, on); }
/* Your own pad's buttons, for one frame, while the fighter's are the CPU's. */
void TestPadThink(int down) { PadGetEngine(0)->down = down; TestThink(0); PadGetEngine(0)->down = 0; }
int TestShowInfo(int key) {
    switch (key) {
        case 0: return ft[0].cpu.lstickX;
        case 1: return slot_type;
        case 2: return ft[0].cpu.ai;
        case 3: return Options_Main[OPT_SHOW].val;
        case 4: return *(int *)archive_asked;
    }
    return ft[0].cpu.held | ft[0].cpu.lstickY | ft[0].cpu.cstickX | ft[0].cpu.cstickY;
}
void TestMenu(int row) { Options_Main[row].OnSelect(0); }
/* The pause menu as the menu code reads it. */
int TestRowName(int row) { EventOption *option = EventMenu_GetOption(Event_Menu, row); return option ? (int)option->name : 0; }
void TestSwapPick(int index) { FighterSwap_Options[0].val = index; FighterSwap_Options[0].OnChange(0, index); }
int TestSwapPress(int x) {
    return Event_Menu->row_hooks->input(0, EventMenu_GetOption(Event_Menu, 0), x ? HSD_BUTTON_X : HSD_BUTTON_A);
}
int TestSwapText(int line) { return (int)FighterSwap_Options[0].desc[line]; }
int TestSwap(int key) {
    if (key < 4) return restart_args[key];
    if (key == 4) return fighter_restarts;
    if (key == 5) return menu_sfx;
    if (key == 6) return FighterSwap_Options[0].val;
    if (key == 7) return FighterSwap_Options[0].disable;
    return FighterSwap_Options[0].value_num;
}
void TestRestarted(void) { Event_Init(&event); }
int TestInfo(int key) {
    int count = 0;
    switch (key) {
        case 0: return ft[0].phys.pos.X * SCALE;
        case 1: return ft[0].phys.pos.Y * SCALE;
        case 2: return ft[0].facing_direction;
        case 3: return ft[0].state_id;
        case 4: return ft[0].flags.dead;
        case 5: return !subjects[0].kind && !subjects[0].is_disable;
        case 6: return PieceIndex(pieces[0]);
        case 7: while (count < FIELD_PIECES && pieces[count]) ++count; return count;
        case 8: // Whether the pieces run on in order, with nothing after them.
            for (int i = 0; i < FIELD_PIECES; ++i) {
                if (!pieces[i]) { for (; i < FIELD_PIECES; ++i) if (pieces[i]) return 0; return 1; }
                if (PieceIndex(pieces[i]) != PieceIndex(pieces[0]) + i) return 0;
            }
            return 1;
        case 9: return made;
        case 10: return destroyed;
        case 11: return wrong_order;
        case 12: return rebirths;
        case 13: return ft[1].phys.pos.X * SCALE;
        case 14: return ft[1].cpu.leader_log[0].pos.X * SCALE;
        case 15: return follow_priority;
        case 16: return ended;
        case 17: return stc_match->end_kind;
        case 18: return ft[0].coll_data.ground_index;
        case 20: return steady_link;
        case 21: return steady_priority;
        case 22: return Options_Main[OPT_HELP].menu == &Menu_Help ? Menu_Help.option_num : 0;
        case 19: return !subjects[1].kind && !subjects[1].is_disable;
    }
    return -1;
}
