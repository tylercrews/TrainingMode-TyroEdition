/* Production Edgeguard launch and side-B logic, with fixtures only at native
 * engine boundaries. Python passes and reads floats as thousandths. */
#include "../src/edgeguard.c"
int Stage_GetExternalID() { return GRKINDEXT_BATTLE; } /* For recovery_spots.h. */
static EventVars vars;
static GOBJ gobjs[2];
static FighterData fighters[2];
static ftCommonData common;
static float attributes[128];
static u32 preferences[TM_EG_PREF_COUNT];
#define FLAGS (TM_FLAG_RECOVERY_SPOTS_ALL + 1)
static u32 flags[FLAGS]; /* The On/Offs (TM_SETTING_FLAG). */
static u32 air_dodge_color = TM_LINE_AIR_DODGE_DEFAULT; /* The Air Dodge Lines color. */
void TestAirDodgeColor(int value) { air_dodge_color = value; }
static int flag_writes;
static float rand_float;
static int rand_int;
static float launch_mag, launch_angle, launch_distance;
static int launch_percent;
void memset(void *dest, int value, int size) { u8 *p = dest; while (size--) *p++ = value; }
void memcpy(void *dest, const void *src, int size) { u8 *d = dest; const u8 *s = src; while (size--) *d++ = *s++; }
static u32 Read(unsigned field, unsigned index) {
    if (field == TM_SETTING_FLAG) return index < FLAGS ? flags[index] : 0;
    if (field == TM_SETTING_LINE_COLOR && index == TM_LINE_AIR_DODGE) return air_dodge_color;
    return field == TM_SETTING_EDGEGUARD && index < TM_EG_PREF_COUNT ? preferences[index] : 0;
}
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_EDGEGUARD && index < TM_EG_PREF_COUNT) preferences[index] = value;
    if (field == TM_SETTING_FLAG && index < FLAGS) flags[index] = value, ++flag_writes;
}
static const TMSettingsAPI api = {Read, Write, 0};
static u32 NextRand(void);
static u32 lcg;
float HSD_Randf(void) { return lcg ? (NextRand() & 0xFFFF) / 65536.f : rand_float; }
int HSD_Randi(int max) { return lcg ? NextRand() % max : rand_int % max; }
GOBJ *Fighter_GetGObj(int ply) { return &gobjs[ply]; }
float sqrtf(float v) {
    float x = v > 1.f ? v : 1.f;
    if (v <= 0.f) return v; /* The game's hands a negative straight back. */
    for (int i = 0; i < 24; ++i) x = .5f * (x + v / x);
    return x;
}
/* The series, unchanged within a quarter turn, where the launch and recovery
 * angles are; past it, folded back in, for Recovery Sweetspots' rings (Fox's
 * reaches -150 degrees). */
#define PROBE_PI 3.14159265f
float sin(float a) {
    while (a > PROBE_PI) a -= 2 * PROBE_PI;
    while (a < -PROBE_PI) a += 2 * PROBE_PI;
    if (a > PROBE_PI / 2) a = PROBE_PI - a;
    if (a < -PROBE_PI / 2) a = -PROBE_PI - a;
    float a2 = a * a;
    return a * (1.f - a2 / 6.f * (1.f - a2 / 20.f * (1.f - a2 / 42.f * (1.f - a2 / 72.f))));
}
float cos(float a) {
    if (a > PROBE_PI / 2 || a < -PROBE_PI / 2) return sin(a + PROBE_PI / 2);
    float a2 = a * a;
    return 1.f - a2 / 2.f * (1.f - a2 / 12.f * (1.f - a2 / 30.f * (1.f - a2 / 56.f)));
}
float atan2(float y, float x) {
    float t = y / x;
    for (int i = 0; i < 2; ++i) t = t / (1.f + sqrtf(1.f + t * t));
    float t2 = t * t;
    return 4.f * t * (1.f - t2 * (1.f / 3.f - t2 * (.2f - t2 / 7.f)));
}
static float Milli(int value) { return value / 1000.f; }
void TestEdgeguardInit(void) {
    *event_vars_ptr_loc = &vars;
    vars.settings = &api;
    *stc_ftcommon = &common;
    common.force_applied_to_kb_mag_multiplier = .03f;
    common.x154 = .4f;
    common.kb_frameDecay = .051f;
    gobjs[0].userdata = &fighters[0];
    gobjs[1].userdata = &fighters[1];
    fighters[0].phys.air_state = 1;
    FighterData *ft = &fighters[1];
    ft->kind = FTKIND_FOX;
    ft->special_attributes = attributes;
    attributes[0x24 / 4] = 15.f;
    attributes[0x28 / 4] = 1.5f;
    attributes[0x2C / 4] = .05f;
    attributes[0x30 / 4] = 1.f / 60.f;
    attributes[0x3C / 4] = 2.f;
    attributes[0x40 / 4] = .07f;
    attributes[0x44 / 4] = 5.f;
    attributes[0x48 / 4] = .08f;
    ft->attr.model_scaling = .96f;
    ft->scale.Y = 1.f;
    ft->attr.jump_v_initial_velocity = 3.68f;
    ft->attr.air_jump_v_multiplier = 1.2f;
    ft->attr.max_jumps = 2;
    ft->attr.gravity = .23f;
    ft->attr.terminal_velocity = 2.8f;
    ft->attr.aerial_drift_stick_mult = .06f;
    ft->attr.aerial_drift_base = .02f;
    ft->attr.aerial_drift_max = .83f;
    ft->attr.aerial_friction = .02f;
    ft->coll_data.cliffgrab_width = 11.f;
    ft->coll_data.cliffgrab_y_offset = 13.f;
    ft->coll_data.cliffgrab_height = 9.f;
    ft->coll_data.ecbCurr_bot.Y = 2.f;
    ft->jump.jumps_used = 2;
}
void TestCPU(int gravity, int terminal) {
    fighters[1].attr.gravity = Milli(gravity);
    fighters[1].attr.terminal_velocity = Milli(terminal);
}
void TestLedgeHeight(int y) { ledge_positions[0].Y = ledge_positions[1].Y = Milli(y); }
void TestRand(int value, int choice) { rand_float = Milli(value); rand_int = choice; lcg = 0; }
void TestRows(int height, int distance) {
    Options_Main[OPT_MAIN_KB_HEIGHT].val = height;
    Options_Main[OPT_MAIN_KB_DISTANCE].val = distance;
}
void TestCustom(int row, int value) { Options_CustomKnockback[row].val = value; }
/* The CPU's checked rows, for Sweetspot. */
static u32 launch_rows;
void TestLaunchRows(u32 rows) { launch_rows = rows; }
int TestSweetMove(void) { return sweet_move; }
void TestLaunch(int side_idx, int inland) {
    launch_distance = inland;
    launch_percent = ChooseLaunch(&fighters[1], launch_rows, side_idx, &launch_distance, &launch_mag, &launch_angle);
}
int TestLaunchInfo(int key) {
    switch (key) {
        case 0: return launch_mag * 1000.f;
        case 1: return launch_angle * 1000.f;
        case 2: return launch_distance * 1000.f;
        case 4: return LaunchState(launch_mag) * 1000;
        case 5: return launch_frames * 1000;
        case 6: return FlyKnockback(&fighters[1], launch_mag, launch_frames).along * 1000.f;
        case 7: return FlyKnockback(&fighters[1], launch_mag, launch_frames).speed * 1000.f;
        case 8: return FlyKnockback(&fighters[1], launch_mag, launch_frames).fallen * 1000.f;
        case 9: return FlyKnockback(&fighters[1], launch_mag, launch_frames).fall_speed * 1000.f;
    }
    return launch_percent * 1000;
}
void TestPreference(int index, int value) { preferences[index] = value; }
int TestReadPreference(int index) { return preferences[index]; }
void TestLoadKnockback(void) { LoadKnockback(); }
int TestRow(int key) {
    switch (key) {
        case 0: return Options_Main[OPT_MAIN_KB_HEIGHT].val;
        case 1: return Options_Main[OPT_MAIN_KB_DISTANCE].val;
        case 3: return Options_Main[OPT_MAIN_KB_HEIGHT].disable;
    }
    return Options_Main[OPT_MAIN_KB_DISTANCE].disable;
}
void TestChangeHeight(int value) {
    Options_Main[OPT_MAIN_KB_HEIGHT].val = value;
    ChangeKnockbackHeight(0, value);
}
void TestChangeDistance(int value) {
    Options_Main[OPT_MAIN_KB_DISTANCE].val = value;
    ChangeKnockbackDistance(0, value);
}
/* Knockback Trajectory's row: changed to `value`, or loaded if it's under 0. */
int TestTrajectoryRow(int value) {
    EventOption *option = &Options_Main[OPT_MAIN_KB_TRAJECTORY];
    if (value < 0)
        LoadSettings(&RecMenu_Fox);
    else
        ChangeKBTrajectory(0, value);
    return option->val << 1 | option->val_prev;
}
int TestTrajectoryFlag(void) { return TM_FLAG_KB_TRAJECTORY; }
void TestChangeCustom(void) { ChangeCustomKB_MagMin(0, 0); }
void TestLoadSettings(void) { LoadSettings(0); }
int TestSideRow(void) { return Options_Main[OPT_MAIN_SIDE].val; }
void TestChangeSide(int row) {
    Options_Main[OPT_MAIN_SIDE].val = row;
    ChangeSide(0, row);
}
int TestChooseSide(void) { return ChooseSide(); }
void TestDPad(int down) { ReadDPad(down); }
int TestResetTimer(void) { return reset_timer; }
void TestClearReset(void) { reset_timer = -1; }

/* One actionable frame of a plan, 40 out unless told otherwise. */
static SpacieGeo TestGeo(int out, int h, int vy, int kbx, int kby) {
    return (SpacieGeo) {
        .dir = 1.f, .out = Milli(out), .h = Milli(h), .vy = Milli(vy), .kbx = Milli(kbx),
        .kby = Milli(kby), .reach = 14.3f,
    };
}
int TestStageThink(int out, int h, int vy, int kbx, int kby) {
    SpacieGeo g = TestGeo(out, h, vy, kbx, kby);
    sp_plan = SpacieMakePlan(&fighters[1], &g, SP_PLAN_TO_STAGE);
    sp_plan.aim = g.out;
    fighters[1].cpu.held = 0;
    SpacieSideBThink(&fighters[1], 0, &g);
    return (fighters[1].cpu.held & PAD_BUTTON_B) != 0;
}
/* Far out above the ledge with a double jump left, or `hmn_grounded` at the ledge. */
int TestStagePlan(int key, int out, int h, int hmn_grounded) {
    SpacieGeo g = TestGeo(out, h, 0, 0, 0);
    fighters[1].jump.jumps_used = 1;
    fighters[0].phys.air_state = !hmn_grounded;
    SpaciePlan p = SpacieMakePlan(&fighters[1], &g, SP_PLAN_TO_STAGE);
    fighters[1].jump.jumps_used = 2;
    fighters[0].phys.air_state = 1;
    float value = key == 0 ? p.lo : key == 1 ? p.hi : p.aim;
    return value * 1000.f;
}
int TestDashHeight(int out, int h, int kbx, int kby) {
    SpacieGeo g = TestGeo(out, h, 0, kbx, kby);
    int frame;
    float dash_h;
    int result = SimulateSideB(&fighters[1], &g, false, &frame, &dash_h);
    return result == SIDEB_LAND_STAGE ? dash_h * 1000.f : -999999;
}
int TestCarryUp(int kbx, int kby) {
    SpacieGeo g = TestGeo(0, 0, 0, kbx, kby);
    return SpacieCarryUp(&g) * 1000.f;
}

/* Closed-loop recovery: tests/recovery_sim.py runs a fighter in the game's own
 * code, and copies it here (sim_fighter) each frame for the production
 * Recovery_Think. The stage is real lines read back through the production
 * stage readers. */
typedef struct SimOut { int held, stick_x, stick_y, cstick_x, cstick_y, var1; } SimOut;
SimOut sim_out;
/* Ness's thunder, while it's out. */
u8 sim_thunder[0xF10];
GOBJ sim_thunder_gobj = { .userdata = sim_thunder };
void *sim_fighter = &fighters[1];
/* ax, ay, bx, by, then 1 floor, 2 ceiling, 4 right wall, 8 left wall. */
float sim_segs[64][5];
float sim_ledge[2][2];
float sim_blast_bottom;
static CollDataStage sim_stage;
static CollDataStage *sim_stage_ptr;
static CollLine sim_lines[64];
static CollLineDesc sim_descs[64];
static CollVert sim_verts[128];

int GrColl_CheckIfLineEnabled(int line) { return 1; }
float Stage_GetBlastzoneBottom(void) { return sim_blast_bottom; }
float Stage_GetBlastzoneLeft(void) { return -224; }
float Stage_GetBlastzoneRight(void) { return 224; }
float Vec2_Normalize(Vec2 *v) {
    float length = sqrtf(v->X * v->X + v->Y * v->Y);
    if (length > 0.f) { v->X /= length; v->Y /= length; }
    return length;
}
void TestSeed(int seed) { lcg = seed ? seed : 1; }
void TestHumanState(int state) { fighters[0].state_id = state; }
static u32 NextRand(void) { lcg = lcg * 1103515245u + 12345u; return lcg >> 8; }
/* The stage's lines, blast zone and ledges, for the fighter copied in. */
void TestSimConfigure(int segments) {
    for (int i = 0; i < segments; ++i) {
        float *s = sim_segs[i];
        CollLineDesc *line = &sim_descs[i];
        memset(line, 0, sizeof(*line));
        line->vert_prev = i * 2;
        line->vert_next = i * 2 + 1;
        ((u8 *)line)[0xD] = (int)s[4];
        sim_verts[i * 2].pos_curr = (Vec2) { s[0], s[1] };
        sim_verts[i * 2 + 1].pos_curr = (Vec2) { s[2], s[3] };
        sim_lines[i].desc = line;
    }
    sim_stage.line_num = segments;
    sim_stage.vert_num = segments * 2;
    *stc_colldata = &sim_stage;
    *stc_collline = sim_lines;
    *stc_collvert = sim_verts;
    edge_walls_dir = 0.f; /* A stage loads with nothing read of it yet. */
    ledge_positions[0] = (Vec2) { sim_ledge[0][0], sim_ledge[0][1] };
    ledge_positions[1] = (Vec2) { sim_ledge[1][0], sim_ledge[1][1] };
    fighters[0].phys.pos.X = 0.f; /* The player stands mid stage, out of it. */
    fighters[0].phys.air_state = 0;
    fighters[0].hurt.intang_frames.ledge = 0;
}
/* The fields the game's own fighter doesn't have are here: what Training Mode
 * counts (frame), and hitlag, which the simulator only waits out. */
void TestSimThink(int opt_flags, int frame, int hitlag) {
    FighterData *ft = &fighters[1];
    ft->TM.state_frame = frame;
    ft->flags.hitlag = hitlag;
    ft->cpu.held = 0; /* The game's CPU clears them all before the event's think. */
    ft->cpu.lstickX = ft->cpu.lstickY = ft->cpu.cstickX = ft->cpu.cstickY = 0;
    if (!Sweet_Think(&gobjs[1], opt_flags))
        Recovery_Think(&gobjs[1], opt_flags);
    sim_out = (SimOut) {
        ft->cpu.held, ft->cpu.lstickX, ft->cpu.lstickY, ft->cpu.cstickX, ft->cpu.cstickY, ft->fighter_var.ft_var1,
    };
}
/* Popo's Nana: beside him, or not there. The simulator's Popo has no port. */
static bool sim_nana;
GOBJ *Fighter_GetSubcharGObj(int ply, int sub) {
    static FighterData nana;
    static GOBJ gobj;
    if (!sub) return &gobjs[ply];
    gobj.userdata = &nana;
    nana.phys.pos = fighters[1].phys.pos;
    return sim_nana ? &gobj : 0;
}
void TestSimNana(int there) { sim_nana = there; }
int TestPlan(void) {
    int kind = fighters[1].kind;
    return kind == FTKIND_PIKACHU || kind == FTKIND_PICHU ? pk_plan.way : kind == FTKIND_LUIGI ? lg_plan.kind : sp_plan.kind;
}
int TestPlanValue(int key) {
    float value = key == 0 ? lg_plan.lo : key == 1 ? lg_plan.hi : key == 2 ? lg_plan.out_lo : lg_plan.out_hi;
    return value * 1000.f;
}
/* The rows a CPU's menu has on before anything's saved. */
int TestDefaultRows(int kind) {
    FighterData ft = { .kind = kind };
    GOBJ gobj = { .userdata = &ft };
    return RecoveryMenuOptFlags(&gobj);
}
static EventMenu *const row_menus[] = {
    &RecMenu_Fox, &RecMenu_Falco, &RecMenu_Luigi, &RecMenu_Pikachu, &RecMenu_Sheik, &RecMenu_Falcon, &RecMenu_Marth,
    &RecMenu_Yoshi, &RecMenu_Peach, &RecMenu_DrMario, &RecMenu_IceClimbers, &RecMenu_Puff, &RecMenu_Samus,
    &RecMenu_Pichu, &RecMenu_Ganondorf, &RecMenu_Roy, &RecMenu_Mario, &RecMenu_GameWatch,
    &RecMenu_Zelda, &RecMenu_Mewtwo, &RecMenu_DK, &RecMenu_Link, &RecMenu_YoungLink,
    &RecMenu_Bowser, &RecMenu_Kirby, &RecMenu_Ness,
};
int TestRowCount(int menu) { return menu < (int)countof(row_menus) ? row_menus[menu]->option_num : 0; }
/* Row bits: what Edgeguard loads from what it saved, and back. */
int TestLoadRows(int menu) {
    return LoadRecoveryRows(row_menus[menu], RecoveryPref(row_menus[menu]));
}
void TestSaveRows(int menu, int rows) {
    SaveRecoveryRows(row_menus[menu], RecoveryPref(row_menus[menu]), rows);
}
/* The side-B simulation at a dash height, on the configured stage. */
int TestSideBResult(int out, int h, int kby) {
    SpacieGeo g = TestGeo(out, h, 0, 0, kby);
    g.ledge = ledge_positions[1];
    g.dir = -1.f;
    int frame;
    float dash_h;
    int result = SimulateSideB(&fighters[1], &g, false, &frame, &dash_h);
    return result * 100 + frame;
}
/* Pikachu's Quick Attack in his head from the last SimIn, with nothing in the way:
 * where the startup, the first zip and its pause, and the second and its pause
 * end, as how far toward the stage and how far up in thousandths. */
float pika_flight[3][2];
void TestPikaFlight(int ax, int ay, int bx, int by) {
    FighterData *ft = &fighters[1];
    SpacieGeo g = { .ledge = { 500.f, 500.f }, .dir = 1.f, .out = 500.f, .h = 500.f };
    PikaRun r;
    PikaStart(ft, &g, g.out, g.h, 0.f, 0.f, &r);
    for (int i = 0; ; ++i) {
        pika_flight[i][0] = g.out - r.s.out;
        pika_flight[i][1] = r.s.h - g.h;
        if (i == 2)
            return;
        PikaZip(ft, &r, i ? (PikaAim) { bx, by } : (PikaAim) { ax, ay }, i, 0.f);
    }
}
/* Whether a frame down from (out0, h0) to (out, h) grabs, with Pikachu's box. */
int TestSweepGrabs(int out0, int h0, int out, int h) {
    SideBSim s = { .out = Milli(out), .h = Milli(h), .reach = 11.5f, .box_lo = 6.f, .box_hi = 16.f, .bottom = 2.5f };
    return SweepGrabs(&s, Milli(out0), Milli(h0));
}
int TestWallInset(int depth) {
    SpacieGeo g = { .ledge = ledge_positions[1], .dir = -1.f };
    return SpacieWallInset(&g, Milli(depth)) * 1000.f;
}
int TestFirefoxTravel(void) { return SpacieFirefoxTravel(&fighters[1]) * 1000.f; }
void TestRefreshCyclone(void) {
    fighters[1].fighter_var.ft_var1 = 0x01000000;
    Recovery_RefreshCyclone(&fighters[1]);
}
void TestKind(int kind) { fighters[1].kind = kind; }
int TestCycloneFlag(void) { return fighters[1].fighter_var.ft_var1; }
/* The real Reset_CPU, with the stale flag a match can start with. */
void Fighter_EnterFall(GOBJ *f) {}
/* The game's own, for a test that's loaded its code (recovery_sim.py). */
float Fighter_KnockbackCalculate(float ratio, float attack, float defense, float weight, FighterData *fp, ftHit *hit, int dmg) {
    return ((float (*)(float, float, float, float, FighterData *, ftHit *, int))0x80079AB0)(ratio, attack, defense, weight, fp, hit, dmg);
}
void ActionStateChange(float a, float b, float c, GOBJ *f, int s, int fl, GOBJ *o) {}
void Fighter_UpdateStateFrameInfo(GOBJ *f) {}
void Fighter_UpdateCameraBox(GOBJ *f) {}
void Match_CorrectCamera(void) {}
void Fighter_EnableCollUpdate(FighterData *f) {}
void Fighter_SetHUDDamage(int ply, u16 damage) {}
static CmSubject camera_subject;
int TestResetCpuClears(int stale) {
    FighterData *ft = &fighters[1];
    ft->camera_subject = &camera_subject;
    ft->fighter_var.ft_var1 = stale;
    Reset_CPU(&gobjs[1], 1, 60, 100.f, 45.f, 15.f);
    return ft->fighter_var.ft_var1;
}
/* The real resets after TestLaunch, with the CPU's attributes for both. Then you
 * (key 0) or the CPU (1) as it left them, in thousandths. */
static int entered_state, entered_frame, entered_lag;
void Fighter_EnterAerial(GOBJ *f, int state) { entered_state = state; }
void Fighter_ApplyAnimation(GOBJ *f, float frame, float speed, float blend) { entered_frame = frame; }
void Fighter_SubactionFastForward(GOBJ *f) {}
void Fighter_HitboxDisableAll(GOBJ *f) {}
void EnvironmentCollision_WaitLanding(GOBJ *f) {}
void Fighter_SetGrounded(FighterData *ft) { ft->phys.air_state = 0; }
void Fighter_EnterSpecialLanding(GOBJ *f, int interrupt, float lag) {
    entered_state = ASID_LANDINGFALLSPECIAL, entered_frame = 0, entered_lag = lag;
}
int GrColl_RaycastGround(Vec3 *at, int *line, int *kind, Vec3 *slope, int a, int b, int c, void *cb, float from_x, float from_y,
                         float to_x, float to_y, float d) {
    *at = (Vec3) { from_x, 0.f, 0.f };
    *line = 3;
    return 1;
}
void TestResets(int side_idx, int inland) {
    fighters[0].attr = fighters[1].attr;
    fighters[0].camera_subject = fighters[1].camera_subject = &camera_subject;
    fighters[0].phys.air_state = 1;
    Reset_HMN(&gobjs[0], side_idx, 0, inland);
    Reset_CPU(&gobjs[1], side_idx, launch_percent, launch_mag, launch_angle, launch_distance);
}
int TestResetInfo(int ply, int key) {
    FighterData *ft = &fighters[ply];
    float hitstun;
    memcpy(&hitstun, &ft->state_var.state_var1, sizeof(float));
    float values[] = { ft->phys.pos.X, ft->phys.pos.Y, ft->facing_direction, ft->phys.self_vel_ground.X, ft->phys.kb_vel.X,
                       ft->phys.kb_vel.Y, ft->phys.self_vel.Y, hitstun, ft->phys.air_state, entered_state, entered_lag,
                       ft->coll_data.ground_index, ft->dmg.hitlag_frames };
    return values[key] * 1000.f;
}

/* The Player and CPU Recovery Sweetspots. Draw_RecoverySpots's vertices go to
 * the GX pipe, which the test records. */
int CObj_SetCurrent(COBJ *camera) { return 1; }
COBJ *COBJ_GetCurrent(void) { return 0; }
static void GFXStart(u16 count, GFX_Params params) {}
static float overlay_attributes[2][64];
/* Ledges at x = -85 and 85 (Final Destination's) and PlCo.dat's 0.28 stick
 * deadzones, as the Up-B Sweetspot probe has them. */
void TestOverlayInit(void) {
    vars.GFX_Start = GFXStart;
    common.x0 = common.x4 = .28f;
    ledge_positions[0] = (Vec2) { -85.f, 0.f };
    ledge_positions[1] = (Vec2) { 85.f, 0.f };
}
/* Fighter `ply` (0 you, 1 the CPU) as `kind`, with a ledge-grab box in tenths
 * (Fox's is 110, 130, 90) and the Up-B Sweetspot probe's attributes: Firefox's
 * 81.6 for any stick past 0.5 of |x| + |y|, and Sheik's 20 * (tilt + 1) past a
 * 0.5 tilt. Pikachu's are his own: 5 frames at 4 * tilt + 5.9. */
void TestOverlayFighter(int ply, int kind, int width, int y_offset, int height) {
    FighterData *ft = &fighters[ply];
    float *a = overlay_attributes[ply];
    memset(a, 0, sizeof(overlay_attributes[ply]));
    if (kind == FTKIND_FOX || kind == FTKIND_FALCO) {
        a[0x64 / 4] = .5f;
        a[0x68 / 4] = 30;
        a[0x70 / 4] = 31;
        a[0x74 / 4] = 2.72f;
    } else if (kind == FTKIND_SHEIK) {
        ((int *)a)[0x38 / 4] = 20;
        a[0x40 / 4] = .5f;
        a[0x44 / 4] = 1;
        a[0x48 / 4] = 1;
    } else if (kind == FTKIND_PIKACHU) {
        ((int *)a)[0x60 / 4] = 5;
        a[0x8C / 4] = .5f;
        a[0x90 / 4] = 4;
        a[0x94 / 4] = 5.9f;
    }
    ft->kind = kind;
    ft->special_attributes = a;
    ft->scale.Y = 1.f;
    ft->coll_data.cliffgrab_width = width / 10.f;
    ft->coll_data.cliffgrab_y_offset = y_offset / 10.f;
    ft->coll_data.cliffgrab_height = height / 10.f;
}
/* Fighter `ply` falling with knockback left, in thousandths a frame. */
void TestOverlayKnockback(int ply, int x, int y) {
    FighterData *ft = &fighters[ply];
    ft->state_id = ASID_FALL;
    ft->phys.air_state = 1;
    ft->phys.kb_vel = (Vec3) { x / 1000.f, y / 1000.f, 0 };
}
void TestOverlayRows(int player, int cpu) {
    Options_Main[OPT_MAIN_SPOTS_PLAYER].val = player;
    Options_Main[OPT_MAIN_SPOTS_CPU].val = cpu;
}
void TestFlag(int index, int value) { flags[index] = value; }
int TestRecoverySpotsFlag(int everyone) { return everyone ? TM_FLAG_RECOVERY_SPOTS_ALL : TM_FLAG_RECOVERY_SPOTS; }
/* A stage with one platform. */
void TestOverlayPlatform(int left, int right, int y) {
    static CollDataStage stage = { .line_num = 1, .vert_num = 2 };
    static CollLineDesc desc = { .vert_prev = 0, .vert_next = 1, .is_floor = 1 };
    static CollLine line = { .desc = &desc };
    static CollVert verts[2];
    ((u8 *)&desc)[0xE] = 1;
    verts[0].pos_curr = (Vec2) { left, y };
    verts[1].pos_curr = (Vec2) { right, y };
    *stc_colldata = &stage;
    *stc_collline = &line;
    *stc_collvert = verts;
}
int TestDJSweetspotFlag(void) { return TM_FLAG_DJ_SWEETSPOT; }
void TestOverlayDraw(int pass) { Draw_RecoverySpots(0, pass); }
/* What recovery_spots.h and edge_cancels.h draw for fighter `ply`: as the CPU's
 * or yours, without the double jump's line or with it. */
void TestSpotsOf(int ply, int cpu, int skip_dj) { DrawRecoverySpots(&gobjs[ply], cpu, skip_dj ? 1 << SPOT_DOUBLE_JUMP : 0); }
/* Recovery Punish Timing's row: key 0 its value, 1 its previous value, 2 whether it's greyed out. */
int TestRecoveryPunishRow(int key) {
    EventOption *option = &Options_Main[OPT_MAIN_RECOVERY_PUNISH];
    return key == 0 ? option->val : key == 1 ? option->val_prev : option->disable;
}
void TestChangeRecoveryPunish(int value) {
    Options_Main[OPT_MAIN_RECOVERY_PUNISH].val = value;
    ChangeRecoveryPunish(0, value);
}
int TestRecoveryPunishFlag(void) { return TM_FLAG_RECOVERY_PUNISH; }

/* What You Hit Them Out Of. The last message: its count, color, format, then
 * what it's formatted with. */
int message[7];
static int hit_floor;
int GrColl_RaycastMultiple(float from_x, float from_y, float to_x, float to_y, Vec3 *coll_pos, int *line_index, int *line_kind,
                           Vec3 *normal, int checks, int joint_skip, int joint_only) { return hit_floor; }
static GOBJ *Display(int kind, int queue, int color, char *format, int a, int b, int c) {
    ++message[0];
    message[1] = kind, message[2] = color, message[3] = (int)format, message[4] = a, message[5] = b, message[6] = c;
    return 0;
}
/* The CPU as `kind`, a frame into `state` as the hits are checked, you already
 * being hit or not, then its state after them, what each of you took, and whose
 * hit was the last on you. */
void TestHitSetup(int kind, int state, int frame, int hmn_hit) {
    FighterData *hmn = &fighters[0], *cpu = &fighters[1];
    vars.Message_Display = (void *)Display;
    message[0] = 0;
    cpu->kind = kind;
    cpu->ply = 1;
    cpu->state_id = state;
    cpu->state.frame = frame;
    (&cpu->state_var.state_var1)[2] = 30 - frame; /* Firefox's flight counts down instead. */
    hmn->dmg.percent = cpu->dmg.percent = 50.f;
    hmn->flags.hitstun = hmn_hit;
}
void TestHit(int cpu_state, int cpu_took, int hmn_took, int hmn_hit, int from) {
    FighterData *hmn = &fighters[0], *cpu = &fighters[1];
    Hits_Before(0);
    cpu->state_id = cpu_state;
    cpu->dmg.percent += cpu_took;
    hmn->dmg.percent += hmn_took;
    hmn->flags.hitlag = hmn->flags.hitlag_victim = hmn_hit;
    hmn->dmg.source_ply = from;
    Hits_After(0);
    hmn->flags.hitlag = hmn->flags.hitlag_victim = hmn->flags.hitstun = 0;
}
/* The name of row `i` of the recoveries, or 0 for a character who isn't a CPU
 * here, or -1 past the end. */
int TestHitName(int i) {
    if (i >= countof(recovery_states))
        return -1;
    int kind = recovery_states[i].kind;
    if (kind != FTKIND_ANY && (kind >= countof(RecoveryMenus) || !RecoveryMenus[kind]))
        return 0;
    return (int)RecoveryName(recovery_states[i].kind, &recovery_moves[recovery_states[i].move]);
}
int TestColor(int which) { return which == 0 ? MSGCOLOR_GREEN : which == 1 ? MSGCOLOR_YELLOW : MSGCOLOR_RED; }
int TestFlagWrites(void) { return flag_writes; }
/* Recovery Punish Timing's row: 0 how far under CPU Recovery Sweetspots, 1 whether
 * it's a toggle, 2 its name, 3 whether it changes through
 * ChangeRecoveryPunish, 4 the number of Edgeguard's own preferences. */
int TestRecoveryPunishInfo(int what) {
    EventOption *option = &Options_Main[OPT_MAIN_RECOVERY_PUNISH];
    switch (what) {
    case 0: return OPT_MAIN_RECOVERY_PUNISH - OPT_MAIN_SPOTS_CPU;
    case 1: return option->kind == OPTKIND_TOGGLE;
    case 2: return (int)option->name;
    case 3: return option->OnChange == ChangeRecoveryPunish;
    case 4: return TM_EG_PREF_COUNT;
    }
    return -1;
}
/* Row 0 is yours, 1 the CPU's; key 0 its value, 1 its previous value, 2 whether it's greyed out. */
int TestOverlayRow(int row, int key) {
    EventOption *option = &Options_Main[row ? OPT_MAIN_SPOTS_CPU : OPT_MAIN_SPOTS_PLAYER];
    return key == 0 ? option->val : key == 1 ? option->val_prev : option->disable;
}
void TestChangeOverlay(int row, int value) {
    Options_Main[row ? OPT_MAIN_SPOTS_CPU : OPT_MAIN_SPOTS_PLAYER].val = value;
    (row ? ChangeCPUSpots : ChangePlayerSpots)(0, value);
}
int TestOverlayPreference(int row) { return row ? TM_EG_SPOTS_CPU : TM_EG_SPOTS_PLAYER; }
/* The standing ECB front the overlay uses for `kind`, in hundredths. */
int TestStandingFront(int kind) {
    static FighterData ft;
    ft.kind = kind;
    return UpB_StandingECBFront(&ft) * 100.f + .5f;
}
/* Whether one of Sheik's, Zelda's and Mewtwo's up-Bs pressed now works, by the CPUs' own check. */
int TestVanishPressed(int rows) {
    FighterData *ft = &fighters[1];
    SpacieGeo g = SpacieGetGeo(ft);
    return VanishesPressed(ft, rows, &g);
}
/* Whether the up-B makes it from here, by the CPU's own table. */
int TestUpBReaches(int opt_flags) {
    FighterData *ft = &fighters[1];
    SpacieGeo g = SpacieGetGeo(ft);
    return UpBReaches(ft, opt_flags, &g);
}
/* Whether Bowser Bomb ends at the ledge from here. */
int TestBombGrabs(void) {
    FighterData *ft = &fighters[1];
    SpacieGeo g = SpacieGetGeo(ft);
    return BombGrabs(ft, &g);
}
