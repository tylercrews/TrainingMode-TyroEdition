/* Ledgechase's own code, loaded beside the game's in tests/ledgechase_sim.py's emulator. The CPU is the
 * simulator's fighter, so its input checks, jumps and attacks are the game's (cb.IASA and the fastfall
 * check are called for real). Resetting is the simulator's job: these fixtures only count that it happened. */
#include "../src/ledgechase.c"

#define SIM_CPU ((GOBJ *)0x81010000)
static EventVars sim_vars;
static GOBJ sim_event, sim_human;
static FighterData sim_human_data;
static JOBJ sim_joint;
static Savestate_v1 sim_savestate;
static union { LedgechaseData data; unsigned char bytes[EVENT_DATASIZE]; } sim_storage;
static Vec3 sim_ledge[2];
static unsigned sim_seed = 1;
int sim_resets;
static LedgeDash sim_dash; // One to fly instead of LedgeDashes'.

void memset(void *dest, int value, int size) { u8 *bytes = dest; while (size-- > 0) *bytes++ = value; }
void memcpy(void *dest, const void *source, int size) {
    u8 *out = dest; const u8 *in = source;
    while (size-- > 0) *out++ = *in++;
}
static unsigned SimGet(unsigned field, unsigned index) { return 0; }
static void SimSet(unsigned field, unsigned index, unsigned value) { }
static const TMSettingsAPI sim_api = {SimGet, SimSet, 0};
static void SimPalette(const s16 *value) { }
static int SimProtected(GOBJ *fighter) { return 1; }
static int SimSave(Savestate_v1 *state, int flags) { return 1; }
static int SimLoad(Savestate_v1 *state, int flags) { ++sim_resets; return 1; }

GOBJ *Fighter_GetGObj(int player) { return player ? SIM_CPU : &sim_human; }
GOBJ *Fighter_GetSubcharGObj(int player, int ms) { return ms ? 0 : Fighter_GetGObj(player); }
int HSD_Randi(int maximum) {
    sim_seed = sim_seed * 1103515245u + 12345u;
    return (sim_seed >> 8) % maximum;
}
void Stage_GetLeftOfLineCoordinates(int line, Vec3 *position) { *position = sim_ledge[0]; }
void Stage_GetRightOfLineCoordinates(int line, Vec3 *position) { *position = sim_ledge[1]; }
int Coll_CheckLedge(CollData *coll) { return 1; }
int GrColl_RaycastGround(Vec3 *position, int *line, int *kind, Vec3 *slope, int a, int b, int c, void *cb,
                         float x, float y, float to_x, float to_y, float e) { return 0; }
int Pause_CheckStatus(int kind) { return 0; }
/* The stage's side platform by the ledge, if it has one. */
static CollDataStage sim_stage;
static CollLineDesc sim_line_desc;
static CollLine sim_line;
static CollVert sim_verts[2];
int SimPlatform(int left, int right, int height) {
    sim_verts[0].pos_curr = (Vec2) {left / 1000.f, height / 1000.f};
    sim_verts[1].pos_curr = (Vec2) {right / 1000.f, height / 1000.f};
    sim_line_desc.vert_prev = 0;
    sim_line_desc.vert_next = 1;
    sim_line_desc.is_floor = sim_line_desc.is_unk = 1;
    sim_line.desc = &sim_line_desc;
    sim_stage.line_num = left != right;
    sim_stage.vert_num = 2;
    *stc_colldata = &sim_stage;
    *stc_collline = &sim_line;
    *stc_collvert = sim_verts;
    return 1;
}
int SimPlatformJump(int jump) { if (jump) Data()->platform_jump = jump; return Data()->platform_jump; }
int SimOption(void) { return Data()->option; }
int Stage_GetExternalID(void) { return GRKINDEXT_BATTLE; }
int GrColl_CheckIfLineEnabled(int line) { return 1; }
int GrColl_RaycastMultiple(float from_x, float from_y, float to_x, float to_y, Vec3 *at, int *line, int *kind, Vec3 *normal, int checks, int skip, int only) { return 0; }
GOBJProc *GObj_AddProc(GOBJ *gobj, void *callback, int priority) {  return 0; }
int SFX_Play(int id) { return 0; }
void EnvironmentCollision_WaitLanding(GOBJ *fighter) { }
void Fighter_ApplyIntang(GOBJ *fighter, int frames) { }
void Fighter_EnableCollUpdate(FighterData *ft) { }
void Fighter_EnterCliffWait(GOBJ *fighter) { }
void Fighter_EnterFall(GOBJ *fighter) { }
void Fighter_EnterRebirth(GOBJ *fighter) { }
void Fighter_EnterSleep(GOBJ *fighter, int ms) { }
void Fighter_EnterWait(GOBJ *fighter) { }
void Fighter_MoveToCliff(GOBJ *fighter) { }
void Fighter_SetAirborne(FighterData *ft) { }
void Fighter_SetAllHurtboxState(GOBJ *fighter, int state) { }
void Fighter_SetGrounded(FighterData *ft) { }
void Fighter_SetHUDDamage(int player, u16 percent) { }
void Fighter_SetPosition(int player, int ms, Vec3 *position) { }
void Fighter_UpdateCameraBox(GOBJ *fighter) { }
void JOBJ_SetMtxDirtySub(JOBJ *joint) { }
void Match_CorrectCamera(void) { }
void Match_EndVS(void) { }
void Memcard_SaveIfChanged(void) { }

int SimInit(void) {
    *event_vars_ptr_loc = &sim_vars;
    sim_vars.event_gobj = &sim_event;
    sim_vars.settings = &sim_api;
    sim_vars.Savestate_Save_v1 = SimSave;
    sim_vars.Savestate_Load_v1 = SimLoad;
    sim_vars.savestate = &sim_savestate;
    sim_vars.is_protected = SimProtected;
    sim_vars.set_cpu_invincibility_overlay = SimPalette;
    sim_event.userdata = sim_storage.bytes;
    sim_human.userdata = &sim_human_data;
    sim_human.hsd_object = &sim_joint;
    Event_Init(&sim_event);
    return 1;
}
/* The ledge's place, in thousandths. */
int SimLedge(int x, int y) {
    sim_ledge[0] = (Vec3) {-x / 1000.f, y / 1000.f, 0};
    sim_ledge[1] = (Vec3) {x / 1000.f, y / 1000.f, 0};
    return 1;
}
int SimSeed(int seed) { sim_seed = seed * 2654435761u; return seed; } // Mixed, so neighbors differ.
int SimSetup(int row, int value) { Options_Setup[row].val = value; return value; }
int SimMain(int row, int value) { Options_Main[row].val = value; return value; }
/* Which of Ledge_Rows are this CPU's, their place in its menu, and only one of them On. */
int SimRow(int index, int field) {
    LoadLedgeRows(); // It's known who the CPU is by now.
    if (index >= countof(Ledge_Rows)) return -1;
    const LedgeRow *row = &Ledge_Rows[index];
    if (row->menu != ledge_menu) return 0;
    return field == 0 ? 1 : field == 1 ? (int)ledge_menu->options[row->row].name : row->on;
}
int SimOnly(int index) {
    for (int i = 0; i < ledge_menu->option_num; ++i) ledge_menu->options[i].val = 0;
    ledge_menu->options[Ledge_Rows[index].row].val = 1;
    ApplyPreset(LC_PRESET_CHARACTER);
    Options_Chances[CHANCE_PRESET].val = LC_PRESET_CHARACTER;
    return index;
}
/* A new attempt on the ledge `side`, 1 the right one, with this ledge option and aerial, on its first frame.
 * With option -1 it's whatever the event picks. */
int SimStart(int side, int option, int air) {
    LedgechaseData *data = Data();
    Options_Main[OPT_SIDE].val = side;
    Options_Main[OPT_AIR].val = air;
    Options_Setup[SETUP_ENTRY].val = LC_ENTRY_SPAWN;
    data->initialized = 1;
    ResetAttempt(0);
    if (option >= 0) data->option = option;
    data->act_frame = 1;
    float distance = LC_Distance(Options_Main[OPT_DISTANCE].val);
    sim_human_data.phys.pos = data->ledge;
    sim_human_data.phys.pos.X += data->inward * distance;
    sim_human_data.facing_direction = -data->inward;
    sim_resets = 0;
    sim_dash.jump = 0;
    return data->ledge_line;
}
/* Her refresh's plan for a roll, which is one of LEDGE_REFRESH_ROLLS. */
int SimRefresh(int roll, int field) {
    LedgeRefresh plan = LedgeRefresh_Plan(roll);
    int values[] = {plan.jump, plan.attack - plan.jump, plan.back, plan.height, LEDGE_REFRESH_ROLLS};
    return values[field];
}
/* What a route or a ledgedash can pick: how many there are, and which one this attempt gets (after SimStart). */
int SimRoute(int id, int field) {
    const LedgeRoute *route = &LedgeRoutes[id];
    int values[] = {route->more_jump + 1, route->more_press + 1, route->flags & LEDGE_ROUTE_STAGE, route->jump};
    return id < ROUTE_COUNT ? values[field] : -1;
}
int SimRouteFrames(int id, int jump, int press) {
    LedgechaseData *data = Data();
    data->option = LC_ROUTE;
    data->route = LedgeRoutes[id];
    data->route.jump += jump;
    data->route.press += press;
    data->air[0].action = data->route.action;
    return 1;
}
/* Any route, for finding new ones. */
int SimRouteSet(int action, int jump, int press, int flags) {
    LedgechaseData *data = Data();
    data->option = LC_ROUTE;
    data->route = (LedgeRoute) {action, jump, 0, press, 0, flags};
    data->air[0].action = action;
    return 1;
}
int SimDash(int kind, int index, int field) {
    LedgeDash dash = LedgeDashes[kind][index];
    return field == 0 ? dash.jump : field == 1 ? dash.dodge : dash.angle;
}
int SimDashSet(int jump, int dodge, int angle) { sim_dash = (LedgeDash) {jump, dodge, angle}; return jump; }
int SimDashPick(int index) { return Data()->air[0].lead = index; }
int SimThink(void) {
    FighterData *ft = SIM_CPU->userdata;
    ft->cpu.held = 0; // The game's CPU clears them all before the event's think.
    ft->cpu.lstickX = ft->cpu.lstickY = ft->cpu.cstickX = ft->cpu.cstickY = 0;
    Event_Think(&sim_event);
    if (sim_dash.jump && Data()->hop_frame[0] == 1) Data()->dash[0] = sim_dash;
    return sim_resets;
}
