/* Production event metadata, percentages, positioning, and spotdodge adapter.
 * Native eligibility is modeled only at the Wait IASA boundary below. */
#define Fighter_IASACheck_AllGrounded TestTCNativeWaitIASA
#include "../src/techchase.c"
#undef Fighter_IASACheck_AllGrounded

static EventVars test_vars;
static unsigned saved_preferences[TM_TECHCHASE_PREF_COUNT];
static unsigned writes;
static unsigned last_field, last_index;
static unsigned saved_distances; /* TM_SETTING_TECHCHASE_DISTANCES, the global setting. */
static unsigned TestTCGet(unsigned field, unsigned index) {
    return field == TM_SETTING_TECHCHASE_DISTANCES ? saved_distances : saved_preferences[index];
}
static void TestTCSet(unsigned field, unsigned index, unsigned value) {
    last_field = field; last_index = index; ++writes;
    if (field == TM_SETTING_TECHCHASE_DISTANCES) saved_distances = value;
    else saved_preferences[index] = value;
}
static const TMSettingsAPI test_api = {TestTCGet, TestTCSet, 0};
static CollDataStage test_stage;
static CollLine test_lines[180];
static CollLineDesc test_descriptors[180];
static CollVert test_vertices[360];
static int test_enabled[180];
static int test_stage_id;
static GOBJ test_cpu, test_hmn;
static FighterData test_cpu_data, test_hmn_data;
static Figatree test_animation;
static int native_calls;
static float test_roll;
static int test_coin, randi_calls, randf_calls, randi_max;

int GrColl_CheckIfLineEnabled(int line) { return test_enabled[line]; }
int HSD_Randi(int max) { ++randi_calls; randi_max = max; return test_coin % max; }
float HSD_Randf(void) { ++randf_calls; return test_roll; }
int Stage_GetExternalID(void) { return test_stage_id; }
GOBJ *Fighter_GetGObj(int player) { return player ? &test_cpu : &test_hmn; }
__attribute__((noinline)) int TestTCNativeWaitIASA(GOBJ *cpu) {
    FighterData *data = cpu->userdata;
    ++native_calls;
    if (data->state_id == ASID_WAIT && data->input.held & 0x80000000u &&
        data->input.lstick.Y <= -0.7f && data->input.timer_lstick_tilt_y < 4)
        data->state_id = ASID_ESCAPE;
    return 0;
}
__attribute__((noinline)) int TestTCNativeSpotdodgeEnter(GOBJ *cpu) {
    ((FighterData *)cpu->userdata)->state_id = ASID_ESCAPE;
    return 1;
}
/* Change Characters/Stage (match_swap.h): what's playing, the restart
 * requests, the carry and the overlay pointer, as eventMenu keeps them. */
static int live_kind[2], live_costume[2], sounds;
static int fighter_restarts, fighter_args[4], stage_restarts, stage_arg;
static const s16 *overlay = (const s16 *)1;
static u32 carry_tag, carry_size;
static u8 carry_data[TM_EVENT_CARRY_SIZE];
static const TechchaseCarry *taken;
int sprintf(char *out, const char *format, ...) {
    va_list args; va_start(args, format);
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
int SFX_PlayCommon(int sfx) { sounds = sounds * 10 + sfx; return 0; }
int Fighter_GetExternalID(int ply) { return live_kind[ply]; }
int Fighter_GetCostumeID(int ply) { return live_costume[ply]; }
static int TestTCRestartFighters(int hmn_kind, int hmn_costume, int cpu_kind, int cpu_costume) {
    ++fighter_restarts;
    fighter_args[0] = hmn_kind; fighter_args[1] = hmn_costume;
    fighter_args[2] = cpu_kind; fighter_args[3] = cpu_costume;
    return 1;
}
static void TestTCRestartStage(int stage) { ++stage_restarts; stage_arg = stage; }
static void *TestTCStore(u32 tag, u32 size) {
    if (size > sizeof(carry_data)) return 0;
    carry_tag = tag; carry_size = size;
    return carry_data;
}
static const void *TestTCTake(u32 tag, u32 size) {
    if (!tag || tag != carry_tag || size != carry_size) return 0;
    carry_tag = 0;
    return carry_data;
}
static void TestTCOverlay(const s16 *pointer) { overlay = pointer; }
int TestTCInit(void) {
    *event_vars_ptr_loc = &test_vars;
    test_vars.settings = &test_api;
    *stc_colldata = &test_stage; *stc_collline = test_lines; *stc_collvert = test_vertices;
    test_cpu.userdata = &test_cpu_data;
    test_hmn.userdata = &test_hmn_data;
    test_cpu_data.figatree_curr = &test_animation;
    test_animation.frame_num = 24;
    test_vars.restart_on_fighters = TestTCRestartFighters;
    test_vars.restart_on_stage = TestTCRestartStage;
    test_vars.carry_store = TestTCStore;
    test_vars.carry_take = TestTCTake;
    test_vars.set_cpu_invincibility_overlay = TestTCOverlay;
    return 1;
}
int TestTCPresetCount(void) { return Options_Chances[OPTCHANCE_PRESET].value_num; }
unsigned TestTCPresetName(int preset) { return (unsigned)Options_Preset[preset]; }
int TestTCChance(int i) { return Options_Chances[OPTCHANCE_TECHINPLACE + i].val; }
int TestTCSetPreset(int preset) {
    Options_Chances[OPTCHANCE_PRESET].val = preset;
    ChangePreset((GOBJ *)1, preset);
    return saved_preferences[TM_TECHCHASE_PRESET];
}
int TestTCReloadChances(void) {
    InitializeChances(saved_preferences[TM_TECHCHASE_PRESET]);
    return writes;
}
int TestTCPreset(void) { return Options_Chances[OPTCHANCE_PRESET].val; }
int TestTCLoadSaved(int saved) {
    InitializeChances(saved);
    return Options_Chances[OPTCHANCE_PRESET].val;
}
int TestTCSetChance(int i, int chance) {
    EventOption *option = &Options_Chances[OPTCHANCE_TECHINPLACE + i];
    option->val = chance;
    if (option->OnChange) option->OnChange((GOBJ *)1, chance);
    return writes;
}
int TestTCWriteCount(void) { return writes; }
int TestTCLastWriteField(void) { return last_field; }
int TestTCLastWriteIndex(void) { return last_index; }
int TestTCStage(int stage) {
    test_stage_id = stage;
    test_stage.line_num = test_stage.vert_num = 0;
    return stage;
}
int TestTCAddLine(int ax, int ay, int bx, int by, int native_flags, int enabled) {
    int i = test_stage.line_num++;
    test_stage.vert_num += 2;
    test_lines[i].desc = &test_descriptors[i];
    test_descriptors[i].vert_prev = 2 * i;
    test_descriptors[i].vert_next = 2 * i + 1;
    test_descriptors[i].is_floor = 1;
    ((u8 *)&test_descriptors[i])[0xE] = native_flags >> 8;
    ((u8 *)&test_descriptors[i])[0xF] = native_flags;
    test_enabled[i] = enabled;
    test_vertices[2 * i].pos_curr = (Vec2){ax / 1000.f, ay / 1000.f};
    test_vertices[2 * i + 1].pos_curr = (Vec2){bx / 1000.f, by / 1000.f};
    return i;
}
int TestTCChooseLocation(int location) {
    automatic_position = true;
    Options_Main[OPT_LOCATION].val = location;
    ApplyStartingLocation();
    return Options_Main[OPT_LOCATION].val;
}
int TestTCChangePlacement(int height, int distance) {
    Options_Main[OPT_HEIGHT].val = height;
    Options_Main[OPT_HEIGHT].OnChange((GOBJ *)1, height);
    Options_Main[OPT_DISTANCE].val = distance;
    Options_Main[OPT_DISTANCE].OnChange((GOBJ *)1, distance);
    ApplyStartingLocation();
    return writes;
}
int TestTCChangeSide(int side) {
    Options_Main[OPT_SIDE].val = side;
    Options_Main[OPT_SIDE].OnChange((GOBJ *)1, side);
    ApplyStartingLocation();
    return writes;
}
// Choose the side without the menu callback or a save, as a loaded setting.
int TestTCSetSide(int side) { Options_Main[OPT_SIDE].val = side; return side; }
int TestTCReloadPlacement(void) {
    Options_Main[OPT_HEIGHT].val = TM_GetSetting(TM_SETTING_TECHCHASE, TM_TECHCHASE_HEIGHT);
    Options_Main[OPT_DISTANCE].val = TM_GetSetting(TM_SETTING_TECHCHASE, TM_TECHCHASE_DISTANCE);
    Options_Main[OPT_SIDE].val = TM_GetSetting(TM_SETTING_TECHCHASE, TM_TECHCHASE_SIDE);
    ApplyStartingLocation();
    return automatic_position;
}
// The next HSD_Randf (roll / 1000000) and HSD_Randi (coin % max) results.
int TestTCRandom(int roll, int coin) {
    test_roll = roll / 1000000.f; test_coin = coin; randi_calls = randf_calls = 0;
    return 1;
}
int TestTCRandomCalls(int floats) { return floats ? randf_calls : randi_calls; }
int TestTCApply(void) { ApplyStartingLocation(); return Options_Main[OPT_LOCATION].val; }
int TestTCDPad(int down) { ReadDPad(down); return Options_Main[OPT_SIDE].val; }
int TestTCSideRow(void) { return Options_Main[OPT_SIDE].val | Options_Main[OPT_SIDE].val_prev << 8; }
int TestTCAutomatic(int set) { if (set >= 0) automatic_position = set; return automatic_position; }
int TestTCRowCount(int distance) { return Options_Main[distance ? OPT_DISTANCE : OPT_SIDE].value_num; }
unsigned TestTCRowValue(int distance, int i) { return (unsigned)(distance ? Options_Distance : Options_Side)[i]; }
unsigned TestTCRowName(int distance) { return (unsigned)Options_Main[distance ? OPT_DISTANCE : OPT_SIDE].name; }
int TestTCRowIndex(int distance) { return distance ? OPT_DISTANCE : OPT_SIDE; }
int TestTCPlacementSaved(int index) { return saved_preferences[index]; }
unsigned TestTCResetAddress(void) { return (unsigned)Reset; }
int TestTCLocationAvailable(int location) { return location_available[location]; }
int TestTCLocationDisabled(void) { return Options_Main[OPT_LOCATION].disable; }
int TestTCPosition(int actor, int component) {
    Vec3 position = actor ? cpu_pos : hmn_pos;
    float value = component ? position.Y : position.X;
    return (int)(value * 1000);
}
int TestTCFacing(int actor) { return actor ? cpu_facing_direction : hmn_facing_direction; }
int TestTCDodgeReset(void) { punish_phase = TC_PUNISH_START; native_calls = 0; return 1; }
int TestTCDodgeStep(int enabled, int category) {
    attempt_followup = enabled ? TC_FOLLOWUP_SPOTDODGE : TC_FOLLOWUP_NONE;
    test_cpu_data.state_id = category == TC_STATE_WAIT ? ASID_WAIT : category == TC_STATE_OPTION ? ASID_PASSIVESTANDF :
        category == TC_STATE_DODGE ? ASID_ESCAPE : ASID_DAMAGEFALL;
    test_cpu_data.cpu.held = 0; test_cpu_data.cpu.lstickY = 0;
    test_cpu_data.input.held = 0; test_cpu_data.input.lstick.Y = 0;
    test_cpu_data.input.timer_lstick_tilt_y = 100;
    return RunFollowup(&test_cpu);
}
int TestTCDodgePhase(void) { return punish_phase; }
int TestTCDodgeCalls(void) { return native_calls; }
int TestTCDodgeState(void) { return test_cpu_data.state_id == ASID_ESCAPE; }
int TestTCDodgeInputs(void) {
    return test_cpu_data.cpu.held == PAD_TRIGGER_R && test_cpu_data.cpu.lstickY == -127 &&
        test_cpu_data.input.held == (PAD_TRIGGER_R | 0x80000000u) && test_cpu_data.input.lstick.Y == -1 &&
        test_cpu_data.input.timer_lstick_tilt_y == 0;
}
int TestTCNativeColorsUnchanged(void) {
    test_cpu_data.state_id = ASID_WAIT;
    Options_Main[OPT_INVIS].val = OPTINVIS_NONE;
    Options_Main[OPT_CPU_COLOR].val = TM_CPU_INVINCIBILITY_OFF;
    u8 *bytes = (void *)&test_cpu_data.color[0];
    for (unsigned i = 0; i < 2 * sizeof(ColorOverlay); ++i) bytes[i] = i ^ 0xA5;
    Event_PostThink(0);
    for (unsigned i = 0; i < 2 * sizeof(ColorOverlay); ++i) if (bytes[i] != (u8)(i ^ 0xA5)) return 0;
    return 1;
}
int TestTCMenuCPUColorCount(void) { return Options_Main[OPT_CPU_COLOR].value_num; }
/* Techchase Distances' row: 0 its index, 1 CPU Invincibility Overlay's, 2 its
 * value count, 3 its name, 4 its value i's name, 5 its kind, 6 the field it
 * saves. */
unsigned TestTCDistancesRow(int what, int i) {
    switch (what) {
    case 0: return OPT_DISTANCES;
    case 1: return OPT_CPU_COLOR;
    case 2: return Options_Main[OPT_DISTANCES].value_num;
    case 3: return (unsigned)Options_Main[OPT_DISTANCES].name;
    case 4: return (unsigned)Options_Main[OPT_DISTANCES].values[i];
    case 5: return Options_Main[OPT_DISTANCES].kind == OPTKIND_STRING;
    case 6: return TM_SETTING_TECHCHASE_DISTANCES;
    }
    return 0;
}
unsigned TestTCPreference(int i) { return saved_preferences[i]; }
/* Change the row to value as the menu does: the saved global setting, after. */
int TestTCSetDistances(int value) {
    Options_Main[OPT_DISTANCES].val = value;
    Options_Main[OPT_DISTANCES].OnChange((GOBJ *)1, value);
    return saved_distances;
}
unsigned TestTCChancesTitle(void) { return (unsigned)Menu_Chances.name; }
int TestTCSetCPUColor(int value) {
    Options_Main[OPT_CPU_COLOR].val = value;
    ChangeCPUColor((GOBJ *)1, value);
    return saved_preferences[TM_TECHCHASE_CPU_COLOR];
}

/* CPU Followup Action. Each native state entry the tests reach is redirected
 * here: it records the entry and sets the state, as the real one would. */
static int enter_calls;
static Vec2 airdodge_stick;
static void Entered(GOBJ *cpu, int state) { ((FighterData *)cpu->userdata)->state_id = state; ++enter_calls; }
__attribute__((noinline)) void TestTCEnterSpotdodge(GOBJ *cpu) { Entered(cpu, ASID_ESCAPE); }
// GuardOn's script turns the shield bubble on; its IASA drops a shield without it.
__attribute__((noinline)) void TestTCEnterGuardOn(GOBJ *cpu) {
    Entered(cpu, ASID_GUARDON);
    ((FighterData *)cpu->userdata)->flags.shield_enable = 1;
}
__attribute__((noinline)) void TestTCEnterGuardReflect(GOBJ *cpu) { Entered(cpu, ASID_GUARDREFLECT); }
__attribute__((noinline)) void TestTCEnterRoll(GOBJ *cpu, int state) { Entered(cpu, state); }
__attribute__((noinline)) void TestTCEnterShine(GOBJ *cpu) { Entered(cpu, TC_SHINE_START); }
__attribute__((noinline)) void TestTCEnterKneebend(GOBJ *cpu) { Entered(cpu, ASID_KNEEBEND); }
__attribute__((noinline)) void TestTCEnterAirdodge(GOBJ *cpu) {
    Entered(cpu, ASID_ESCAPEAIR);
    airdodge_stick = ((FighterData *)cpu->userdata)->input.lstick;
}

int TestTCSetCPUKind(int kind) { test_cpu_data.kind = kind; RefreshFollowupChoices(); return can_shine; }
unsigned TestTCFollowupLabel(int i) { return (unsigned)Options_FollowupDisplay[i]; }
unsigned TestTCFollowupRowName(void) { return (unsigned)Options_Main[OPT_FOLLOWUP].name; }
int TestTCFollowupRowCount(void) { return Options_Main[OPT_FOLLOWUP].value_num; }
// A step or pick on the menu row: the menu sets val_prev to the old value first.
int TestTCChangeFollowup(int value) {
    EventOption *row = &Options_Main[OPT_FOLLOWUP];
    row->val_prev = row->val;
    row->val = value;
    row->OnChange((GOBJ *)1, value);
    return row->val;
}
int TestTCSetFollowupRow(int value) { Options_Main[OPT_FOLLOWUP].val = value; return value; }
int TestTCFollowupSaved(void) { return saved_preferences[TM_TECHCHASE_FOLLOWUP]; }
int TestTCLoadFollowup(int saved) {
    saved_preferences[TM_TECHCHASE_FOLLOWUP] = saved;
    LoadFollowup();
    return Options_Main[OPT_FOLLOWUP].val;
}
// The next HSD_Randi is coin % max; returns the attempt's followup.
int TestTCRollFollowup(int coin) {
    test_coin = coin; randi_calls = 0; randi_max = 0;
    RollFollowup();
    return attempt_followup;
}
int TestTCRandiMax(void) { return randi_calls ? randi_max : 0; }

/* The input proc, simplified: the raw CPU input the last tick queued becomes
 * this frame's processed input. A button is down on the frame it's first held;
 * an axis's tilt timer is 0 on a fresh crossing of 0.25, counts up while it
 * stays past, and reads 254 inside. */
static void TestTilt(char *timer, float before, float now) {
    if (fabs(now) < .25f) *timer = 254;
    else if (fabs(before) < .25f || before * now < 0) *timer = 0;
    else if ((u8)*timer < 254) ++*timer;
}
static void TestDecode(FighterData *d) {
    unsigned held = d->cpu.held;
    if (held & (PAD_TRIGGER_L | PAD_TRIGGER_R)) held |= 0x80000000u;
    d->input.down = held & ~d->input.held;
    d->input.held = held;
    Vec2 before = d->input.lstick;
    d->input.lstick = (Vec2){d->cpu.lstickX / 127.f, d->cpu.lstickY / 127.f};
    TestTilt(&d->input.timer_lstick_tilt_x, before.X, d->input.lstick.X);
    TestTilt(&d->input.timer_lstick_tilt_y, before.Y, d->input.lstick.Y);
    d->input.trigger = held & 0x80000000u ? 1 : 0;
    if (d->input.down & 0x80000000u) d->input.timer_trigger_analog = d->input.timer_trigger_digital = 0;
    else if ((u8)d->input.timer_trigger_digital < 254) ++d->input.timer_trigger_analog, ++d->input.timer_trigger_digital;
    d->input.timer_specialhi = d->input.timer_speciallw = d->input.timer_specials = d->input.timer_specialn = 255;
}
// A fresh attempt at `followup`, the CPU at x on line `ground` (-1 none), facing right.
int TestTCFollowupBegin(int followup, int cpu_x, int hmn_x, int ground) {
    attempt_followup = followup;
    punish_phase = TC_PUNISH_START;
    native_calls = enter_calls = 0;
    waveland_direction = 0;
    followup_length = 0;
    player_direction = hmn_x > cpu_x ? 1 : -1;
    FighterData *d = &test_cpu_data;
    d->phys.pos.X = cpu_x / 1000.f;
    test_hmn_data.phys.pos.X = hmn_x / 1000.f;
    d->coll_data.ground_index = ground;
    d->facing_direction = 1;
    d->shield.health = 60;
    d->flags.shield_enable = 0;
    d->cpu.held = 0; d->cpu.lstickX = d->cpu.lstickY = 0;
    d->input.held = d->input.down = 0;
    d->input.lstick = (Vec2){0, 0};
    d->input.timer_lstick_tilt_x = d->input.timer_lstick_tilt_y = 254;
    d->input.timer_trigger_analog = d->input.timer_trigger_digital = 254;
    return 1;
}
/* One frame: the input proc, then the event's tick, which zeroes the raw
 * input before the followup. `state` < 0 keeps the state an entry left;
 * `iasa` is the state's IASA (0 for none). Returns RunFollowup's action. */
int TestTCFollowupTick(int state, unsigned iasa, int airborne) {
    FighterData *d = &test_cpu_data;
    TestDecode(d);
    if (state >= 0) d->state_id = state;
    d->cb.IASA = (void *)iasa;
    d->phys.air_state = airborne;
    d->cpu.held = 0;
    d->cpu.lstickX = d->cpu.lstickY = d->cpu.cstickX = d->cpu.cstickY = 0;
    return RunFollowup(&test_cpu);
}
int TestTCFollowupState(void) { return test_cpu_data.state_id; }
int TestTCFollowupPhase(void) { return punish_phase; }
int TestTCEnterCalls(void) { return enter_calls; }
int TestTCProtected(void) { return ProtectCPU(&test_cpu_data); }
int TestTCFollowupLength(void) { return followup_length; }
int TestTCWaveland(void) { return waveland_direction; }
// The air dodge's stick, in CPU stick units (127 full).
int TestTCAirdodgeStick(int y) {
    float v = (y ? airdodge_stick.Y : airdodge_stick.X) * 127;
    return (int)(v < 0 ? v - .5f : v + .5f);
}
// Raw (next frame's) input: held, then stick X and Y in the low bytes.
unsigned TestTCRaw(void) {
    FighterData *d = &test_cpu_data;
    return (unsigned)d->cpu.held << 16 | (u8)d->cpu.lstickX << 8 | (u8)d->cpu.lstickY;
}
unsigned TestTCHeld(int down) { return down ? test_cpu_data.input.down : test_cpu_data.input.held; }
int TestTCStick(int y) { return (int)((y ? test_cpu_data.input.lstick.Y : test_cpu_data.input.lstick.X) * 1000); }
int TestTCTimer(int which) {
    FighterData *d = &test_cpu_data;
    char timers[] = {d->input.timer_lstick_tilt_x, d->input.timer_lstick_tilt_y, d->input.timer_speciallw,
                     d->input.timer_specials, d->input.timer_specialn, d->input.timer_specialhi};
    return (u8)timers[which];
}
int TestTCAnimation(int frames, int rate_thousandths, int frame) {
    test_animation.frame_num = frames;
    test_cpu_data.state.rate = rate_thousandths / 1000.f;
    test_cpu_data.state.frame = frame;
    return frames;
}
// Any other special: a followup must never reach one.
__attribute__((noinline)) void TestTCEnterWrongSpecial(GOBJ *cpu) { Entered(cpu, 9999); }
int TestTCASID(int which) {
    static const int ids[] = {ASID_WAIT, ASID_PASSIVESTANDF, ASID_GUARDON, ASID_GUARDREFLECT, ASID_ESCAPEF,
        ASID_ESCAPEB, ASID_KNEEBEND, ASID_JUMPF, ASID_ESCAPEAIR, ASID_LANDINGFALLSPECIAL, ASID_ESCAPE,
        ASID_DAMAGEFALL, ASID_GUARD, ASID_JUMPB, ASID_DAMAGEHI1};
    return ids[which];
}

/* Practice clock: the time base starts at `tick`, with the bus clock at
 * `bus_clock` (the time base runs at a quarter of it). */
int TestTCClockStart(int tick, int bus_clock) {
    os_info->bus_clock = bus_clock;
    practice_clock.seconds = practice_clock.ticks = 0;
    practice_clock.tick = tick;
    return 1;
}
// One frame at time base tick `now`; returns the whole seconds counted.
int TestTCClockFrame(int now, int paused) {
    PracticeClock_Advance(&practice_clock, now, paused);
    return practice_clock.seconds;
}

/* Change Characters/Stage. */
int TestTCSwapInit(int stage, int hmn_kind, int hmn_costume, int cpu_kind, int cpu_costume) {
    test_stage_id = stage;
    live_kind[0] = hmn_kind; live_costume[0] = hmn_costume;
    live_kind[1] = cpu_kind; live_costume[1] = cpu_costume;
    fighter_restarts = stage_restarts = sounds = 0;
    overlay = (const s16 *)1;
    MatchSwap_Init();
    return MatchSwap_StageOption.val | MatchSwap_StageOption.value_num << 8;
}
static EventOption *TestTCSwapOption(int row) { return EventMenu_GetOption(&MatchSwap_Menu, row); }
unsigned TestTCSwapInfo(int key) {
    switch (key) {
    case 0: return Options_Main[OPT_SWAP].kind == OPTKIND_MENU && Options_Main[OPT_SWAP].menu == &MatchSwap_Menu;
    case 1: return (unsigned)Options_Main[OPT_SWAP].name;
    case 2: return MatchSwap_Menu.option_num;
    case 3: return (unsigned)MatchSwap_Menu.name;
    case 4: return MatchSwap_Menu.cursor;
    case 5: return fighter_restarts;
    case 6: return stage_restarts;
    case 7: return stage_arg;
    case 8: case 9: case 10: case 11: return fighter_args[key - 8];
    case 12: return sounds;
    case 13: return (unsigned)overlay;
    case 14: return OPT_CHANCE_MENU;
    case 15: return OPT_DISTANCES;
    case 16: return Options_Main[OPT_CHANCE_MENU].menu == &Menu_Chances;
    case 17: return MatchSwap_Menu.row_hooks == &MatchSwap_RowHooks;
    case 18: return OPT_COUNT;
    }
    return 0xFFFFFFFF;
}
unsigned TestTCSwapText(int row, int what) {
    EventOption *option = TestTCSwapOption(row);
    switch (what) {
    case 0: return (unsigned)option->name;
    case 1: return (unsigned)option->values[option->val];
    case 2: case 3: case 4: case 5: return (unsigned)option->desc[what - 2];
    }
    EventMenuRowStyle style = {0};
    int styled = MatchSwap_RowHooks.style(option, &style);
    return what == 6 ? (unsigned)style.hint : styled;
}
int TestTCSwapValue(int row) { return TestTCSwapOption(row)->val; }
int TestTCSwapDisabled(int row) { return TestTCSwapOption(row)->disable; }
// Left/Right, as EventMenu_ChangeOptionVal does it.
int TestTCSwapChange(int row, int value) {
    EventOption *option = TestTCSwapOption(row);
    option->val_prev = option->val;
    option->val = value;
    if (option->OnChange) option->OnChange((GOBJ *)1, value);
    return option->val;
}
int TestTCSwapPress(int row, int buttons) { return MatchSwap_RowHooks.input((GOBJ *)1, TestTCSwapOption(row), buttons); }
int TestTCSwapPick(int slot, int costume) { return costume ? FighterSwap_Pick[slot].costume : FighterSwap_Pick[slot].kind; }
/* The carry: the restart stores it, and the next Event_Init takes it after
 * loading the saved preset's chances. */
int TestTCCarryStore(int speed, int seconds, int ticks) {
    Options_Main[OPT_SPEED].val = speed;
    practice_clock.seconds = seconds;
    practice_clock.ticks = ticks;
    MatchSwap_BeforeRestart();
    return carry_tag == TECHCHASE_CARRY_TAG && carry_size == sizeof(TechchaseCarry);
}
int TestTCCarryTake(void) {
    Options_Main[OPT_SPEED].val = 0;
    InitializeChances(saved_preferences[TM_TECHCHASE_PRESET]);
    taken = TakeCarry();
    return taken != 0;
}
int TestTCCarryInfo(int key) {
    switch (key) {
    case 0: return Options_Main[OPT_SPEED].val;
    case 1: return taken ? taken->clock_seconds : -1;
    case 2: return taken ? taken->clock_ticks : -1;
    case 3: return preset_set_getups;
    }
    return -999;
}

/* Missed Tech Lands. A landing runs the local DOL's own code: the hip test,
 * Collision_DamageFall, its landing callback, DownBound's entry and DownBoundU/D's,
 * which picks the face. Around them, the air collision lands the CPU when
 * test_lands is set, both tech checks say whether it teched (test_teched), and
 * the state change records the state the game picked. */
static FighterBone test_bones[128];
static JOBJ test_hip, test_decoy;
static int test_lands, test_teched, landed_state, air_collisions;
static unsigned message_kind, message_queue, messages;
static const char *message_text;
__attribute__((noinline)) void TestTCNativeAirCollision(GOBJ *gobj, void (*land)(GOBJ *)) {
    ++air_collisions;
    if (test_lands) land(gobj);
}
__attribute__((noinline)) int TestTCNativeTech(GOBJ *gobj) { return test_teched; }
__attribute__((noinline)) void TestTCNativeChangeState(GOBJ *gobj, int state) {
    landed_state = state;
    ((FighterData *)gobj->userdata)->state_id = state;
}
static GOBJ *TestTCMessage(int kind, int queue, int color, char *format, ...) {
    va_list args; va_start(args, format);
    message_kind = kind; message_queue = queue; ++messages;
    message_text = va_arg(args, const char *); /* The format's one %s: the choice's name. */
    va_end(args);
    return 0;
}
/* A CPU of `kind` falling in DamageFall. Its hip bone is joint `hip` (PlCo.dat's
 * parts table, which the test loads), its up axis's world y `up_y` thousandths;
 * every other joint points the other way, and so does the column only Sandbag's
 * test reads, so the wrong bone or column changes the answer. `flip` is the
 * character's flip bit. */
int TestTCLandSetup(int kind, int hip, int up_y, int flip) {
    FighterData *d = &test_cpu_data;
    float up = up_y / 1000.f;
    test_hip.flags = test_decoy.flags = 0; /* Their matrices are up to date. */
    test_hip.rotMtx[1][1] = up; test_hip.rotMtx[1][2] = -up;
    test_decoy.rotMtx[1][1] = test_decoy.rotMtx[1][2] = -up;
    for (unsigned i = 0; i < countof(test_bones); ++i) test_bones[i].joint = &test_decoy;
    test_bones[hip].joint = &test_hip;
    d->bones = test_bones;
    d->kind = kind;
    d->flags.x2226_1 = 0;
    d->flags.x2226_2 = flip;
    d->phys.air_state = 1;
    d->state_id = ASID_DAMAGEFALL;
    d->cb.Coll = TC_DAMAGEFALL_COLL;
    landed_state = -1;
    air_collisions = 0;
    return 1;
}
/* A frame's collision for an attempt landing `face`, as the event runs it:
 * returns the state the game picked, or -1 if it didn't land. */
int TestTCLand(int face, int lands, int teched) {
    attempt_face = face; test_lands = lands; test_teched = teched;
    HookLanding(&test_cpu_data);
    test_cpu_data.cb.Coll(&test_cpu);
    return landed_state;
}
// The same frame with the game's own collision, as before Missed Tech Lands.
int TestTCLandNative(void) {
    test_lands = 1; test_teched = 0;
    TC_DAMAGEFALL_COLL(&test_cpu);
    return landed_state;
}
unsigned TestTCLandInfo(int key) {
    switch (key) {
    case 0: return test_cpu_data.flags.x2226_2;
    case 1: return test_cpu_data.cb.Coll == LandFacing;
    case 2: return air_collisions;
    case 3: return ((u8 *)&test_cpu_data)[0x2226];
    case 4: return (unsigned)TC_DAMAGEFALL_COLL;
    case 5: return (unsigned)LandFacing;
    }
    return 0xFFFFFFFF;
}
// HookLanding from `state`, with collision `coll`: whether it swapped it.
int TestTCHookLanding(int state, unsigned coll) {
    test_cpu_data.state_id = state;
    test_cpu_data.cb.Coll = (void *)coll;
    HookLanding(&test_cpu_data);
    return test_cpu_data.cb.Coll == LandFacing;
}
/* The Missed Tech Lands row: 0 its index, 1 Player Side's, 2 its value count,
 * 3 its name, 4 its value i's name, 5 its value, 6 its val_prev, 7 this
 * attempt's face, 8 CPU Followup Action's index. */
unsigned TestTCFaceRow(int what, int i) {
    switch (what) {
    case 0: return OPT_FACE;
    case 1: return OPT_SIDE;
    case 2: return Options_Main[OPT_FACE].value_num;
    case 3: return (unsigned)Options_Main[OPT_FACE].name;
    case 4: return (unsigned)Options_Main[OPT_FACE].values[i];
    case 5: return Options_Main[OPT_FACE].val;
    case 6: return Options_Main[OPT_FACE].val_prev;
    case 7: return attempt_face;
    case 8: return OPT_FOLLOWUP;
    }
    return 0xFFFFFFFF;
}
// A step or pick on the menu row, as EventMenu_ChangeOptionVal does it.
int TestTCChangeFace(int value) {
    EventOption *row = &Options_Main[OPT_FACE];
    row->val_prev = row->val;
    row->val = value;
    row->OnChange((GOBJ *)1, value);
    return saved_preferences[TM_TECHCHASE_FACE];
}
int TestTCSetFace(int value) { Options_Main[OPT_FACE].val = value; return value; }
// Event_Init's load of the saved choice.
int TestTCLoadFace(int saved) {
    saved_preferences[TM_TECHCHASE_FACE] = saved;
    Options_Main[OPT_FACE].val = TM_GetSetting(TM_SETTING_TECHCHASE, TM_TECHCHASE_FACE);
    return Options_Main[OPT_FACE].val;
}
// The next HSD_Randi is coin % max; returns the attempt's face.
int TestTCRollFace(int coin) {
    test_coin = coin; randi_calls = 0; randi_max = 0;
    RollFace();
    return attempt_face;
}
/* D-Pad down's message: 0 how many, 1 its kind, 2 its queue, 3 the choice's
 * name it shows. */
unsigned TestTCMessageInfo(int key) {
    switch (key) {
    case 0: return messages;
    case 1: return message_kind;
    case 2: return message_queue;
    case 3: return (unsigned)message_text;
    }
    return 0xFFFFFFFF;
}
int TestTCFaceInit(int hmn_ply) {
    test_vars.Message_Display = TestTCMessage;
    test_hmn_data.ply = hmn_ply;
    messages = 0;
    return 1;
}
