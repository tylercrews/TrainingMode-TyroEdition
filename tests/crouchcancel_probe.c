/* Production Crouch Cancel Training with fixtures at the engine boundary: two
 * fighters whose animations, hitlag and interrupts run in the game's order, a
 * flat stage and the text as drawn. The knockback and trigonometry are the
 * game's own, from the DOL (test_crouchcancel.py). */
#include "../src/crouchcancel.c"
#include <stdarg.h>

static EventVars vars;
static RNGControl rng;
static GOBJ event, fighters[2], nanas[2], menu_gobj;
static FighterData ft[2], nana_ft[2];
static JOBJ joints[2], joint_pool[32];
static CmSubject subjects[4];
static MenuData menu_data;
static evMenu assets;
static CollDataStage stage;
static CollLine lines[2];
static CollLineDesc descs[2];
static CollVert verts[4];
static int paused, ended, saved_card, sleeps, camera, joints_used, destroyed_texts, destroyed_gobjs, sounds;
static int attack_iasa, attack_length, entered_by, stale[2][11];
static u32 values[TM_CC_PREF_COUNT], writes;
static GOBJ items[4], *item_lists[64]; // What's still out from the last attempt, linked in this order.
static int provoked;
static float eased; // Where the event's think leaves the CPU's stick.
static struct { int crouch, shield; } entered; // When the CPU last crouched and shielded.
static int frame;

// Engine ----------------------------------------------------------------------

void memset(void *to, int value, int size) { u8 *p = to; while (size--) *p++ = value; }
void memcpy(void *to, const void *from, int size) { u8 *d = to; const u8 *s = from; while (size--) *d++ = *s++; }
static void State(FighterData *f, int state) {
    f->TM.state_prev[0] = f->state_id;
    f->state_id = state;
    f->state.frame = 0;
    f->flags.past_iasa = 0;
    f->flags.nudge_disable = 0;
}
GOBJ *Fighter_GetGObj(int ply) { return ply < 2 ? &fighters[ply] : 0; }
GOBJ *Fighter_GetSubcharGObj(int ply, int ms) { return ms ? &nanas[ply] : &fighters[ply]; }
int Fighter_GetExternalID(int ply) { return ply ? CKIND_MARTH : CKIND_FOX; }
int Fighter_GetCostumeID(int ply) { return 0; }
int *Fighter_GetStaleMoveTable(int ply) { return stale[ply]; }
static int stage_id = GRKINDEXT_FD;
int Stage_GetExternalID(void) { return stage_id; }
void TestStage(int fountain) { stage_id = fountain ? GRKINDEXT_IZUMI : GRKINDEXT_FD; }
/* Fox's blaster, out: the game crashes if it's gone before he can put it away. */
static int gun_out, gun_lost;
void Fighter_EnterSleep(GOBJ *object, int ms) { State(object->userdata, ASID_SLEEP); ++sleeps; if (object == &fighters[0]) gun_out = 0; }
void Fighter_EnterRebirth(GOBJ *object) { State(object->userdata, ASID_REBIRTH); ((FighterData *)object->userdata)->flags.dead = 0; }
void Fighter_EnterWait(GOBJ *object) { State(object->userdata, ASID_WAIT); }
void Fighter_SetGrounded(FighterData *f) { f->phys.air_state = 0; }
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
void Match_CorrectCamera(void) { ++camera; }
void Match_EndVS(void) { ++ended; }
void Memcard_SaveIfChanged(void) { ++saved_card; }
int Pause_CheckStatus(int arg) { return paused ? 2 : 0; }
int HSD_Randi(int max) { return 0; }
int SFX_PlayCommon(int id) { sounds = id; return 0; }
/* The second takes the third with it, like someone's bomb, and the fourth won't go. */
void Item_Destroy(GOBJ *item) {
    if (gun_out) gun_lost = 1;
    if (item == &items[3]) return;
    GOBJ **at = &item_lists[MATCHPLINK_ITEM];
    while (*at && *at != item) at = &(*at)->next;
    if (*at) *at = item == &items[1] && item->next == &items[2] ? items[2].next : item->next;
}
static int ItemsOut(void) {
    int count = 0;
    for (GOBJ *item = item_lists[MATCHPLINK_ITEM]; item; item = item->next) ++count;
    return count;
}
/* The entry leaves the state on its first frame, as the native ones do. */
void ActionStateChange(float start, float speed, float blend, GOBJ *fighter, int state, int flags, GOBJ *other) {
    State(fighter->userdata, state);
    entered_by = 0;
}
void Fighter_AdvanceScript(GOBJ *fighter) { ((FighterData *)fighter->userdata)->state.frame = 0; }
void TestNativeEntry(GOBJ *fighter) { entered_by = 1; }
static int CueRemaining(GOBJ *fighter) {
    int state = ((FighterData *)fighter->userdata)->state_id;
    return state >= ASID_WAIT && state <= ASID_SQUATRV ? 0 : -1;
}

static u32 Read(unsigned field, unsigned index) { return field == TM_SETTING_CROUCH_CANCEL ? values[index] : 0; }
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_CROUCH_CANCEL) { values[index] = value; ++writes; }
}
static const TMSettingsAPI api = {Read, Write, 0};

// Text and models --------------------------------------------------------------

#define TEXTS 18
#define LINES 12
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
void Text_SetScale(Text *text, int line, float x, float y) {}
void Text_Destroy(Text *text) { ++destroyed_texts; }
JOBJ *JOBJ_LoadJoint(JOBJDesc *desc) {
    static DOBJ dobjs[8]; static MOBJ mobjs[8]; static HSD_Material mats[8];
    static int used;
    JOBJ *joint = &joint_pool[joints_used++ % 32];
    int i = used++ % 4;
    joint->dobj = &dobjs[i]; dobjs[i].next = &dobjs[i + 4]; dobjs[i + 4].mobj = &mobjs[i]; mobjs[i].mat = &mats[i];
    return joint;
}
void JOBJ_AddChild(JOBJ *joint, JOBJ *child) {}
void JOBJ_GetChild(JOBJ *joint, JOBJ **out, int index, ...) {
    va_list args; va_start(args, index);
    for (int at = index; at != -1; at = va_arg(args, int)) *out++ = &joint_pool[joints_used++ % 32];
    va_end(args);
}
void DOBJ_SetFlags(DOBJ *dobj, int flags) {}
static GOBJ table_gobj;
GOBJ *GObj_Create(int entity_class, int p_link, int p_priority) { return &table_gobj; }
void GObj_AddObject(GOBJ *gobj, u8 kind, void *object) { gobj->hsd_object = object; }
static void (*panel)(GOBJ *, int);
void GObj_AddGXLink(GOBJ *gobj, void *cb, int link, int priority) { if (gobj == &event) panel = cb; }
void GXLink_Common(GOBJ *gobj, int pass) {}
void GObj_Destroy(GOBJ *gobj) { ++destroyed_gobjs; }
static char panel_rows[4][2][16];
static int panel_draws;
static void InfoPanel(const char **label, const char **info, int count, int stick_row, const Vec2 *direction) {
    ++panel_draws;
    for (int i = 0; i < count; ++i) { Put(panel_rows[i][0], label[i])[0] = 0; Put(panel_rows[i][1], info[i])[0] = 0; }
}

// Test ------------------------------------------------------------------------

/* Both characters' kinds, weight and gravity (x1000), and what's saved. */
void TestStart(int hmn, int cpu, int weight, int gravity, int hit, int percent, int hit_cpu) {
    memset(&vars, 0, sizeof(vars));
    memset(ft, 0, sizeof(ft));
    memset(nana_ft, 0, sizeof(nana_ft));
    memset(&menu_data, 0, sizeof(menu_data));
    memset(PadGetEngine(0), 0, sizeof(HSD_Pad));
    memset(PadGetMaster(0), 0, sizeof(HSD_Pad));
    event_vars = &vars;
    vars.game_timer = 1;
    vars.settings = &api;
    vars.cue_remaining = CueRemaining;
    vars.rng = &rng;
    vars.menu_gobj = &menu_gobj;
    vars.menu_assets = &assets;
    vars.HUD_DrawInfoPanelWithStick = InfoPanel;
    menu_gobj.userdata = &menu_data;
    menu_data.curr_menu = &Menu_Main;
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
    ft[0].attr.weight = weight; ft[0].attr.gravity = gravity / 1000.f;
    values[TM_CC_HIT] = hit; values[TM_CC_PERCENT] = percent; values[TM_CC_CPU] = hit_cpu;
    descs[0].vert_prev = 0; descs[0].vert_next = 1; descs[0].is_floor = 1;
    lines[0].desc = &descs[0];
    verts[0].pos_curr = (Vec2){-85, 0}; verts[1].pos_curr = (Vec2){85, 0};
    stage.line_num = 1; stage.vert_num = 2;
    *stc_colldata = &stage; *stc_collline = lines; *stc_collvert = verts;
    memset(item_lists, 0, sizeof(item_lists));
    *stc_gobj_lookup = item_lists;
    provoked = frame = texts_used = panel_draws = paused = writes = ended = saved_card = 0;
    Event_Init(&event);
}
void TestTiming(int iasa, int length) { attack_iasa = iasa; attack_length = length; }
static int CantShield(FighterData *f) { return CantShieldOut(f); }
// ftCo_Wait_IASA and Squat's: a held L shields, and a stick down crouches.
static void Interrupt(FighterData *f, int shield) {
    if (shield && f->input.held & PAD_TRIGGER_L) {
        State(f, f->input.held_prev & PAD_TRIGGER_L ? ASID_GUARDON : ASID_GUARDREFLECT);
        entered.shield = frame;
    }
    else if (f->input.lstick.Y < -.6875f && f->state_id != ASID_SQUAT) { State(f, ASID_SQUAT); entered.crouch = frame; }
}
/* One frame: hitlag, animation, the event, then input. Then the hits: `you` is
 * the damage the CPU's hit does you with its hitlag, and `cpu` the state yours
 * leaves it in. */
void TestFrame(int down) {
    ++frame;
    for (int i = 0; i < 2; ++i) {
        FighterData *f = &ft[i];
        if (f->dmg.hitlag_frames > 0) {
            f->dmg.hitlag_frames -= 1;
            if (f->dmg.hitlag_frames <= 0) { f->dmg.hitlag_frames = 0; f->flags.hitlag = 0; }
        }
        if (!f->flags.hitlag && f->state_id != ASID_SLEEP) f->state.frame += 1;
    }
    FighterData *cpu = &ft[1];
    if (attempt.phase == PHASE_ATTACK && cpu->state_id == Hit(setup.pick)->state && !cpu->flags.hitlag) {
        if (cpu->state.frame >= attack_length) State(cpu, ASID_WAIT);
        else if (attack_iasa && cpu->state.frame >= attack_iasa) cpu->flags.past_iasa = 1;
    }
    HSD_Pad *pad = PadGetEngine(0);
    pad->down = pad->held = pad->repeat = down;
    cpu->input.lstick.X = 0;
    Event_Think(&event);
    eased = cpu->input.lstick.X;
    pad->down = pad->held = pad->repeat = 0;
    cpu->input.held_prev = cpu->input.held;
    cpu->input.held = cpu->cpu.held;
    cpu->input.lstick = (Vec2){cpu->cpu.lstickX / 127.f, cpu->cpu.lstickY / 127.f};
    if (cpu->state_id == ASID_WAIT || cpu->state_id == ASID_SQUAT) Interrupt(cpu, 1);
    else if (cpu->flags.past_iasa) Interrupt(cpu, !CantShield(cpu));
    ++vars.game_timer;
}
/* A frame of an aerial the game's own code flies: where that has the CPU after
 * its animation, then the event's think. Speeds and heights are floats. */
int TestAttributes(void) { return (int)&ft[1].attr; }
void TestFly(int state, int air, int state_frame, int y, int rise, int feet, int hitlag, int iasa) {
    FighterData *cpu = &ft[1], *you = &ft[0];
    if (state != cpu->state_id) State(cpu, state);
    ++frame;
    if (you->dmg.hitlag_frames > 0 && (you->dmg.hitlag_frames -= 1) <= 0) you->flags.hitlag = 0;
    cpu->phys.air_state = air;
    cpu->state.frame = *(float *)&state_frame;
    cpu->phys.pos.Y = *(float *)&y;
    cpu->phys.self_vel.Y = *(float *)&rise;
    cpu->coll_data.ecbCurr_bot.Y = *(float *)&feet;
    cpu->dmg.hitlag_frames = hitlag;
    cpu->flags.hitlag = hitlag > 0;
    cpu->flags.past_iasa = iasa;
    Event_Think(&event);
    ++vars.game_timer;
}
// Every hitbox out before the event's think, and how many still are after it, with the CPU on this frame of its state.
int TestHitboxes(int state_frame) {
    ft[1].state.frame = state_frame;
    for (int i = 0; i < 4; ++i) ft[1].hitbox[i].active = 1;
    Event_Think(&event);
    int out = 0;
    for (int i = 0; i < 4; ++i) out += ft[1].hitbox[i].active;
    return out;
}
// What the event uses for a hit, which for a whole move isn't what its first hit measures.
int TestLimit(int index) { return (int)&limits[index]; }
int TestButtons(void) { return (int)&ft[1].cpu.held; }
/* Another stage's floors, one line at a time from 0 (x1000), and a new attempt
 * with this hit on it. */
#define MOST_LINES 16
static CollLine floors[MOST_LINES];
static CollLineDesc floor_descs[MOST_LINES];
static CollVert floor_verts[2 * MOST_LINES];
void TestFloor(int i, int ax, int ay, int bx, int by, int platform) {
    floor_descs[i].vert_prev = 2 * i; floor_descs[i].vert_next = 2 * i + 1; floor_descs[i].is_floor = 1;
    ((u8 *)&floor_descs[i])[0xE] = platform;
    floors[i].desc = &floor_descs[i];
    floor_verts[2 * i].pos_curr = (Vec2){ax / 1000.f, ay / 1000.f};
    floor_verts[2 * i + 1].pos_curr = (Vec2){bx / 1000.f, by / 1000.f};
    stage.line_num = i + 1; stage.vert_num = 2 * i + 2;
    *stc_collline = floors; *stc_collvert = floor_verts;
}
void TestPlace(int pick, int hmn, int side) {
    ft[0].kind = hmn;
    Refresh(); // Which goes back to the saved pick for someone new.
    setup.pick = pick;
    setup.side = side;
    Place();
}
// The end of a frame: the CPU's hit lands on you, for this damage and hitlag.
void TestHitYou(int damage, int hitlag, int cpu_hitlag, int from, int state, int air) {
    ft[0].state_id = from;
    State(&ft[0], state);
    ft[0].dmg.percent += damage;
    ft[0].flags.hitlag = ft[1].flags.hitlag = ft[0].flags.hitstun = 1;
    ft[0].dmg.hitlag_frames = hitlag; ft[1].dmg.hitlag_frames = cpu_hitlag;
    ft[0].phys.air_state = air;
}
void TestYou(int state, int air, int hitstun) {
    if (state != ft[0].state_id) State(&ft[0], state);
    ft[0].phys.air_state = air;
    ft[0].flags.hitstun = hitstun;
}
// You start this, with the attack the game would call it.
void TestAct(int state) {
    State(&ft[0], state);
    ft[0].atk_kind = state == 60 ? ATKKIND_FSMASH : state == 44 ? ATKKIND_JAB1 : 0;
}
void TestStick(int x, int y, int cx, int cy) {
    ft[0].input.lstick = (Vec2){x / 1000.f, y / 1000.f};
    ft[0].input.cstick = (Vec2){cx / 1000.f, cy / 1000.f};
}
void TestHitCPU(int state) { State(&ft[1], state); }
void TestMove(int x, int y) { ft[0].phys.pos = (Vec3){x / 1000.f, y / 1000.f, 0}; }
void TestFollower(int who) { ft[who].flags.has_follower = 1; }
void TestPause(int value) { paused = value; }
void TestItems(int count) {
    for (int i = 0; i < count; ++i) items[i].next = i + 1 < count ? &items[i + 1] : 0;
    item_lists[MATCHPLINK_ITEM] = count ? &items[0] : 0;
}
// Whether the CPU's in a move that does something when it's hit, and where the event puts what that move looks at.
static void Provoked(GOBJ *fighter) { ++provoked; }
void TestWaiting(int on) { ft[1].flags.shield_enable = on; ON_STRUCK(&ft[1]) = on ? Provoked : 0; }
int TestOffset(int which) {
    FighterData *f = &ft[1];
    void *at[] = {&ON_STRUCK(f), &f->shield.hit_direction, &f->fighter_var.ft_var1, &f->fighter_var.ft_var2, &f->fighter_var.ft_var3,
        &f->input.lstick.X};
    return (u8 *)at[which] - (u8 *)f;
}
void TestOption(int value) { Options_Main[OPT_PERCENT].val = value; ChangePercent(&menu_gobj, value); }
void TestOpen(void) { texts_used = 10; destroyed_texts = destroyed_gobjs = 0; OpenMoves(&menu_gobj); }
int TestMenu(int down) {
    if (!menu_data.custom_gobj_think) return -1;
    HSD_Pad *pad = PadGetMaster(0);
    pad->down = pad->repeat = down;
    int out = menu_data.custom_gobj_think(menu_data.custom_gobj);
    pad->down = pad->repeat = 0;
    return out;
}
/* The limits, measured: 3 s16s for each of the CPU's hits. */
int TestLimits(int cpu, int weight, int gravity) {
    ft[0].attr.weight = weight;
    *(int *)&ft[0].attr.gravity = gravity;
    int count = cc_first[cpu + 1] - cc_first[cpu];
    memset(limits, 0, sizeof(limits));
    CC_MeasureAll(&ft[0], &cc_hits[cc_first[cpu]], count, limits);
    return (int)limits;
}
int TestNative(int kind, int state) {
    ft[1].kind = kind;
    entered_by = -1;
    EnterAttack(&fighters[1], state);
    return entered_by;
}
int TestText(int text, int line) { return (int)drawn[text][line]; }
int TestColor(int text, int line) { return colors[text][line]; }
int TestPanel(int row) { panel_rows[row][1][0] = 0; panel(&event, 2); return (int)panel_rows[row][1]; }
int TestString(int which) { return (int)(which < 3 ? move_desc[which] : move_value); }
int TestHitAt(int index) { return (int)&cc_hits[index]; }
int TestSpacing(int row) { return (int)cc_spacing[row]; }
int TestInfo(int key) {
    switch (key) {
        case 0: return ft[0].phys.pos.X * 1000;
        case 1: return ft[1].phys.pos.X * 1000;
        case 2: return ft[0].facing_direction;
        case 3: return ft[1].facing_direction;
        case 4: return ft[0].dmg.percent;
        case 5: return ft[1].state_id;
        case 6: return attempt.phase;
        case 7: return setup.pick;
        case 8: return entered.shield;
        case 9: return entered.crouch;
        case 10: return frame;
        case 11: return attempt.free_at - attempt.now;
        case 12: return ft[0].flags.nudge_disable && ft[1].flags.nudge_disable;
        case 13: return nana_ft[1].phys.pos.X;
        case 14: return nana_ft[0].phys.pos.X * 1000;
        case 15: return values[TM_CC_HIT];
        case 16: return values[TM_CC_CPU];
        case 17: return values[TM_CC_PERCENT];
        case 18: return writes;
        case 19: return table.scroll * 100 + table.cursor;
        case 20: return destroyed_texts * 10 + destroyed_gobjs;
        case 21: return menu_data.custom_gobj_think != 0;
        case 22: return ft[0].input.held;
        case 23: return texts[0].hidden;
        case 24: return cc_first[ft[1].kind];
        case 25: return camera;
        case 26: return setup.count;
        case 27: return sounds;
        case 28: return ft[1].state.frame;
        case 29: return result.lead;
        case 30: return (int)&cc_first;
        case 31: return ft[1].cpu.held;
        case 32: return ended * 10 + stc_match->state;
        case 33: return attempt.crowded;
        case 34: return ft[1].fighter_var.ft_var1;
        case 36: return result.hits;
        case 37: return listed_count;
        case 38: return listed[table.scroll + table.cursor];
        case 35: return rng.gnw_hammer == rng.luigi_misfire ? rng.gnw_hammer : -1;
        case 39: return provoked;
        case 40: return ft[1].fighter_var.ft_var2;
        case 41: return ft[1].fighter_var.ft_var3;
        case 42: return rng.peach_item;
        case 43: return eased * 1000;
        case 44: return ItemsOut();
        case 45: return Ready(setup.pick);
        case 46: return rng.gnw_chef;
    }
    return 0;
}
void TestGun(void) { gun_out = 1; gun_lost = 0; }
int TestGunLost(void) { return gun_lost; }
