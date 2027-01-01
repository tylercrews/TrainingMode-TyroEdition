/* Production event, with fixtures only at native engine boundaries. */
#include "../src/upbsweetspot.c"
enum { HMN, MARTH, PLAYERS };
static EventVars vars;
static GOBJ event, fighters[PLAYERS];
static FighterData ft[PLAYERS];
static JOBJ joints[PLAYERS];
static CmSubject subjects[PLAYERS];
static ftCommonData common;
static unsigned preferences[TM_UPB_PREF_COUNT] = {1, 0, TM_UPB_MARTH_FSMASH, 0, 0};
static int swings, dtilts, freezes, loads;
static float marth_rate = 1;

void memset(void *dest, int value, int size) { u8 *p = dest; while (size--) *p++ = value; }
void memcpy(void *dest, const void *src, int size) { u8 *d = dest; const u8 *s = src; while (size--) *d++ = *s++; }
int sprintf(char *out, const char *fmt, ...) { *out = 0; return 0; }
static u32 Read(unsigned field, unsigned index) { return preferences[index]; }
static void Write(unsigned field, unsigned index, u32 value) { preferences[index] = value; }
static const TMSettingsAPI api = {Read, Write, 0};
static int Save(void *state, int flags) { return 1; }
static int Load(void *state, int flags) {
    ++loads;
    vars.game_timer = 1;
    /* A savestate puts Marth back in Wait at full speed. */
    ft[MARTH].state_id = ASID_WAIT;
    ft[MARTH].state.frame = 0;
    marth_rate = 1;
    return 1;
}
GOBJ *Fighter_GetGObj(int player) { return player < PLAYERS ? &fighters[player] : 0; }
GOBJ *Fighter_GetSubcharGObj(int player, int ms) { return 0; }
int Stage_GetExternalID(void) { return GRKINDEXT_FD; }
static float blast_bottom = -140, blast_side = 246; /* Final Destination's. */
float Stage_GetBlastzoneBottom(void) { return blast_bottom; }
float Stage_GetBlastzoneLeft(void) { return -blast_side; }
float Stage_GetBlastzoneRight(void) { return blast_side; }
void Stage_GetLeftOfLineCoordinates(int line, Vec3 *pos) { *pos = (Vec3){-85, 0, 0}; }
void Stage_GetRightOfLineCoordinates(int line, Vec3 *pos) { *pos = (Vec3){85, 0, 0}; }
int GrColl_RaycastGround(Vec3 *pos, int *line, int *kind, Vec3 *unk1, int unk2, int unk3, int unk4, void *cb,
    float x, float y, float to_x, float to_y, float unk5) { *pos = (Vec3){x, 0, 0}; *line = 1; return 1; }
void JOBJ_SetMtxDirtySub(JOBJ *joint) { }
void Fighter_SetPosition(int ply, int ms, Vec3 *pos) { }
void EnvironmentCollision_WaitLanding(GOBJ *f) { }
void Fighter_SetGrounded(FighterData *f) { f->phys.air_state = 0; }
void Fighter_UpdateCameraBox(GOBJ *f) { }
void Match_CorrectCamera(void) { }
void Fighter_EnterSleep(GOBJ *f, int ms) { }
void Fighter_EnterRebirth(GOBJ *f) { }
void Fighter_EnterRebirthWait(GOBJ *f) {
    FighterData *data = f->userdata;
    data->state_id = ASID_REBIRTHWAIT;
    data->phys.air_state = 1;
}
void Fighter_UpdateRebirthPlatformPos(GOBJ *f) { }
/* Both put a grounded fighter in the air themselves. */
void Fighter_EnterDamageFall(GOBJ *f) {
    FighterData *data = f->userdata;
    data->state_id = ASID_DAMAGEFALL;
    data->phys.air_state = 1;
}
void Fighter_EnterFall(GOBJ *f) {
    FighterData *data = f->userdata;
    data->state_id = ASID_FALL;
    data->phys.air_state = 1;
}
void Fighter_EnterWait(GOBJ *f) { ((FighterData *)f->userdata)->state_id = ASID_WAIT; }
void FSmash_GetASForAnalogAngle(GOBJ *f) {
    FighterData *data = f->userdata;
    ++swings;
    data->state_id = ASID_ATTACKS4S;
    data->state.frame = 0;
}
void ActionStateChange(float frame, float speed, float blend, GOBJ *f, int state, int flags, GOBJ *source) {
    FighterData *data = f->userdata;
    ++dtilts;
    data->state_id = state;
    data->state.frame = frame;
}
void Fighter_AdvanceScript(GOBJ *f) { }
/* Counts each time he stops, not each frame the event holds him there. */
void FrameSpeedChange(GOBJ *f, float speed) {
    if (speed == 0 && marth_rate != 0) ++freezes;
    marth_rate = speed;
}
void Fighter_ZeroCPUInputs(FighterData *f) { }
int SFX_Play(int id) { return 0; }
float sqrtf(float value) {
    float root = value > 1 ? value : 1;
    for (int i = 0; i < 24; ++i) root = (root + value / root) / 2;
    return root;
}
float HSD_Randf(void) { return .5f; }
void Fighter_SetHUDDamage(int player, u16 percent) { }
/* Folded to within a quarter turn, where the series holds: Fox's ring reaches -150 degrees. */
#define PROBE_PI 3.14159265f
float sin(float a) {
    while (a > PROBE_PI) a -= 2 * PROBE_PI;
    while (a < -PROBE_PI) a += 2 * PROBE_PI;
    if (a > PROBE_PI / 2) a = PROBE_PI - a;
    if (a < -PROBE_PI / 2) a = -PROBE_PI - a;
    float a2 = a * a;
    return a * (1.f - a2 / 6.f * (1.f - a2 / 20.f * (1.f - a2 / 42.f * (1.f - a2 / 72.f))));
}
float cos(float a) { return sin(a + PROBE_PI / 2); }
static float Atan(float t) {
    for (int i = 0; i < 2; ++i) t = t / (1.f + sqrtf(1.f + t * t));
    float t2 = t * t;
    return 4.f * t * (1.f - t2 * (1.f / 3.f - t2 * (.2f - t2 / 7.f)));
}
/* Every quadrant: twice the half angle, whose tangent is y / (r + x). */
float atan2(float y, float x) {
    float r = sqrtf(x * x + y * y);
    if (x + r <= 0) return y < 0 ? -PROBE_PI : PROBE_PI;
    return 2 * Atan(y / (r + x));
}
int CObj_SetCurrent(COBJ *camera) { return 1; }
COBJ *COBJ_GetCurrent(void) { return 0; }
static int on_top_vertices;
static void GFXStart(u16 count, GFX_Params params) {
    if (params.no_depth) on_top_vertices += count;
}

/* What the engine does to Marth between the event's thinks. */
static void Engine(void) {
    FighterData *marth = &ft[MARTH];
    bool dtilt = marth->state_id == ASID_ATTACKLW3;
    if (!dtilt && (marth->state_id < ASID_ATTACKS4HI || marth->state_id > ASID_ATTACKS4LW)) return;
    marth->state.frame += marth_rate;
    ftHit *tipper = &marth->hitbox[MARTH_TIPPER_HITBOX];
    // Their scripts: down-tilt's hitboxes at 7 until 10, forward smash's at 10 until 14.
    tipper->active = marth->state.frame >= (dtilt ? 7 : 10) && marth->state.frame < (dtilt ? 10 : 14);
    tipper->pos.X = marth->phys.pos.X + marth->facing_direction * (dtilt ? 18 : 30);
}
void TestUpBLoaded(void) { }
int TestUpBInit(int attack) {
    *event_vars_ptr_loc = &vars;
    vars.event_gobj = &event;
    vars.settings = &api;
    vars.Savestate_Save_v1 = (void *)Save;
    vars.Savestate_Load_v1 = (void *)Load;
    vars.GFX_Start = GFXStart;
    *stc_ftcommon = &common;
    common.x0 = common.x4 = .28f; /* PlCo.dat's stick deadzones. */
    common.kb_frameDecay = .051f; /* And its knockback decay and meteor cancel lockout, */
    common.meteor_lockout = 40;
    common.force_applied_to_kb_mag_multiplier = .03f; /* and knockback's speed and hitstun. */
    common.x154 = .4f;
    common.x160 = 32; /* Hitstun that tumbles: 80 knockback. */
    for (int i = 0; i < PLAYERS; ++i) {
        fighters[i].userdata = &ft[i];
        fighters[i].hsd_object = &joints[i];
        ft[i].ply = i;
        ft[i].camera_subject = &subjects[i];
    }
    Options_Main[OPT_MARTH].val = attack;
    GetLedgePositions(ledge_positions);
    vars.game_timer = 1;
    return 0;
}
void TestUpBThink(int frames) {
    while (frames--) {
        Engine();
        Event_Think(&event);
        ++vars.game_timer;
    }
}
void TestUpBFakeGrab(void) { ft[HMN].state_id = ASID_CLIFFCATCH; ft[HMN].phys.air_state = 1; }
void TestUpBStart(int state) {
    static float attributes[64];
    ft[HMN].special_attributes = attributes;
    ft[HMN].state_id = state;
    ft[HMN].kind = FTKIND_FOX;
    ft[HMN].phys.air_state = 1;
}
void TestUpBDown(int buttons) { ft[HMN].input.down = buttons; }
void TestUpBKind(int kind) { ft[HMN].kind = kind; ft[HMN].scale.Y = 1; }
void TestUpBAttack(int attack) { Options_Main[OPT_MARTH].val = attack; }
void TestUpBRate(int percent) { marth_rate = percent / 100.f; }
/* Game & Watch's attributes, as the ISO has them. */
void TestUpBGameAndWatch(void) {
    static float attributes[64];
    attributes[0x58 / 4] = .25f;
    attributes[0x5C / 4] = .5235988f;
    ft[HMN].special_attributes = attributes;
    TestUpBKind(FTKIND_GAW);
}
void TestUpBState(int state) { ft[HMN].state_id = state; }
void TestUpBMove(int x, int y) { ft[HMN].phys.pos.X = x; ft[HMN].phys.pos.Y = y; }
/* Enough travel attributes for AimedDistance: Firefox's constant speed and its
 * 0.5 least stick (|x| + |y|), and Sheik's 20 frames at 1 per unit of tilt plus
 * 1, with 0.5 the least tilt. */
void TestUpBAimed(int kind) {
    static float attributes[64];
    attributes[0x64 / 4] = .5f;
    attributes[0x68 / 4] = 30;
    attributes[0x70 / 4] = 31;
    attributes[0x74 / 4] = 2.72f;
    ((int *)attributes)[0x38 / 4] = 20;
    attributes[0x40 / 4] = .5f;
    attributes[0x44 / 4] = 1;
    attributes[0x48 / 4] = 1;
    ((int *)attributes)[0x60 / 4] = 5; /* Pikachu's. */
    attributes[0x8C / 4] = .5f;
    attributes[0x90 / 4] = 4;
    attributes[0x94 / 4] = 5.9f;
    ft[HMN].special_attributes = attributes;
    TestUpBKind(kind);
}
void TestUpBB0XX(int on) { Options_Main[OPT_B0XX].val = on; }
void TestUpBLanding(int on) { Options_Main[OPT_LANDING].val = on; }
int TestUpBLandingDisabled(void) { return Options_Main[OPT_LANDING].disable; }
/* A ledge-grab box, in tenths (Fox's is 110, 130, 90), and the targets it
 * gives, the way the platform settles them. */
void TestUpBBox(int width, int y_offset, int height) {
    ft[HMN].coll_data.cliffgrab_width = width / 10.f;
    ft[HMN].coll_data.cliffgrab_y_offset = y_offset / 10.f;
    ft[HMN].coll_data.cliffgrab_height = height / 10.f;
    SetTargets(&ft[HMN]);
}
/* The processed stick, in thousandths. */
void TestUpBStick(int x, int y) { ft[HMN].input.lstick = (Vec2){ x / 1000.f, y / 1000.f }; }
/* Knockback left, in thousandths a frame. */
void TestUpBKnockback(int x, int y) { ft[HMN].phys.kb_vel = (Vec3){ x / 1000.f, y / 1000.f, 0 }; }
/* Hitstun left in tenths of a frame (0 for none), whether it was a meteor, the
 * meteor's countdown to when it can cancel, and frames since up-B was pressed. */
void TestUpBHitstun(int tenths, int meteor, int countdown, int since_up_b) {
    FtDamage *dmg = (FtDamage *)&ft[HMN].state_var;
    ft[HMN].flags.hitstun = tenths > 0;
    dmg->hitstun = tenths / 10.f;
    dmg->is_meteor = meteor;
    dmg->meteor_lockout = countdown;
    ft[HMN].input.timer_specialhi = since_up_b;
}
/* The Knockback rows, by index into their values. */
void TestUpBKnockbackRows(int amount, int angle) {
    Options_Main[OPT_KNOCKBACK].val = amount;
    Options_Main[OPT_KNOCKBACK_ANGLE].val = angle;
}
/* The Start row: 0 the platform, 1 midair. */
void TestUpBStartRow(int start) { Options_Main[OPT_START].val = start; }
/* Gravity and terminal velocity, in thousandths a frame. */
void TestUpBFallSpeed(int gravity, int terminal) {
    ft[HMN].attr.gravity = gravity / 1000.f;
    ft[HMN].attr.terminal_velocity = terminal / 1000.f;
}
int TestUpBKnockbackAngleDisabled(void) { return Options_Main[OPT_KNOCKBACK_ANGLE].disable; }
void TestUpBChangeKnockback(int amount) {
    Options_Main[OPT_KNOCKBACK].val = amount;
    ChangeKnockback(0, amount);
}
void TestUpBBlastBottom(int y) { blast_bottom = y; }
void TestUpBBlastSide(int x) { blast_side = x; }
void TestUpBDraw(void) { on_top_vertices = 0; Draw_Guides(0, 2); }
int TestUpBDrawPass(int pass) { on_top_vertices = 0; Draw_Guides(0, pass); return on_top_vertices; }
int TestUpBOnTopVertices(void) { return on_top_vertices; }
/* Wallriding, for tests/test_wallride.py, which loads a stage's own collision
 * and Fox's or Falco's own attributes first. Positions are hundredths. */
void TestUpBWall(int kind, void *attributes, int side, int x, int y, int bottom) {
    blast_bottom = bottom;
    side_idx = side;
    ledge_positions[side] = (Vec2){ x / 100.f, y / 100.f };
    ft[HMN].kind = kind;
    ft[HMN].special_attributes = attributes;
    ft[HMN].coll_data.cliffgrab_width = 11;
    ft[HMN].coll_data.cliffgrab_y_offset = 13;
    ft[HMN].coll_data.cliffgrab_height = 9;
    ft[HMN].facing_direction = -Outward();
    attempt.midair = true;
    SetTargets(&ft[HMN]);
    FindWall(&ft[HMN]);
}
/* A charge ending at (x, y), with the stick held this many tenths of a degree up. */
void TestUpBWallAim(int x, int y, int tenths) {
    float a = tenths * .1f * M_1DEGREE;
    upb = (struct upb){ .aiming = true, .launch = { x / 100.f, y / 100.f }, .aim = { -Outward() * cos(a), sin(a) } };
    upb.distance = AimedDistance(&ft[HMN], 1);
    TrackWall(&ft[HMN]);
}
int TestUpBWallInfo(int key) {
    GXColor color;
    switch (key) {
    case 0: return wall.count;
    case 1: return upb.rides;
    case 2: return upb.needs_ride;
    case 3: return atan2(upb.need.Y, -upb.need.X * Outward()) / M_1DEGREE * 100;
    case 4: return Degrees(upb.need);
    case 5: color = AimColor(&ft[HMN]); return color.r << 16 | color.g << 8 | color.b;
    }
    const WallMarks *marks = &wall_marks[key >= 100];
    int i = key % 100 - 10;
    if (i < 0) return marks->count;
    const WallMark *mark = &marks->mark[i / 3];
    return i % 3 == 0 ? mark->y * 100 : i % 3 == 1 ? mark->degrees : mark->plain;
}
/* Pikachu or Pichu with their own attributes, aerial friction, gravity and most drift (ten-thousandths) and grab box (hundredths). */
void TestUpBZips(int kind, void *attributes, int friction, int gravity, int drift, int width, int y_offset, int height) {
    ft[HMN].special_attributes = attributes;
    ft[HMN].attr.aerial_friction = friction / 10000.f;
    ft[HMN].attr.gravity = gravity / 10000.f;
    ft[HMN].attr.aerial_drift_max = drift / 10000.f;
    ft[HMN].coll_data.ecbCurr_right.X = 2;
    ft[HMN].coll_data.ecbCurr_left.X = -2;
    TestUpBKind(kind);
    TestUpBBox(width, y_offset, height);
    ft[HMN].coll_data.cliffgrab_width = width / 100.f;
    ft[HMN].coll_data.cliffgrab_y_offset = y_offset / 100.f;
    ft[HMN].coll_data.cliffgrab_height = height / 100.f;
    SetTargets(&ft[HMN]);
}
/* A frame of a zip or its coast, positions and speeds in thousandths. */
void TestUpBFly(int state, int frame, int x, int y, int vx, int vy) {
    ft[HMN].phys.pos_prev = ft[HMN].phys.pos;
    ft[HMN].state_id = state;
    ft[HMN].TM.state_frame = frame;
    ft[HMN].phys.pos.X = x / 1000.f;
    ft[HMN].phys.pos.Y = y / 1000.f;
    ft[HMN].phys.self_vel = (Vec3){ vx / 1000.f, vy / 1000.f, 0 };
}
int TestUpBZipInfo(int key) {
    GXColor color;
    switch (key) {
    case 0: return upb.zip;
    case 1: return upb.has_need;
    case 2: return Degrees(upb.need);
    case 3: return upb.bend.X * 1000;
    case 4: return upb.bend.Y * 1000;
    case 5: {
        ZipLedge ledge = Zip_Ledge(&ft[HMN]);
        Stick stick = GetStick();
        return Degrees(Zip_Second(&ft[HMN], &stick, &ledge, upb.bend, upb.need, 0).aim);
    }
    case 6: color = AimColor(&ft[HMN]); break;
    case 7: color = upb.first_color; break;
    case 8: { Vec2 end; color = SecondZipColor(&ft[HMN], &end); break; }
    case 9: { Vec2 end; SecondZipColor(&ft[HMN], &end); return end.X * 1000; }
    case 10: { Vec2 end; SecondZipColor(&ft[HMN], &end); return end.Y * 1000; }
    }
    return color.r << 16 | color.g << 8 | color.b;
}
int TestUpBInfo(int key) {
    switch (key) {
    case 0: return swings;
    case 1: return freezes;
    case 2: return ft[MARTH].state_id >= ASID_ATTACKS4HI && ft[MARTH].state_id <= ASID_ATTACKS4LW;
    case 3: return marth_rate * 100;
    case 4: return ft[HMN].state_id == ASID_REBIRTHWAIT;
    case 5: return ft[MARTH].hitbox[MARTH_TIPPER_HITBOX].active;
    case 6: return ft[MARTH].hitbox[MARTH_TIPPER_HITBOX].pos.X * 10;
    case 7: return loads;
    case 8: return dtilts;
    case 9: return ft[MARTH].state.frame;
    case 10: return ft[HMN].phys.pos.X * 10;
    case 11: return ft[HMN].phys.pos.Y * 10;
    case 12: return ft[HMN].facing_direction;
    case 13: return ft[HMN].phys.kb_vel.X * 1000;
    case 14: return ft[HMN].phys.kb_vel.Y * 1000;
    case 15: return ft[HMN].state_id;
    case 16: return ft[HMN].phys.self_vel.Y * 1000;
    case 17: return ft[HMN].jump.jumps_used;
    case 18: return attempt.target.X * 10;
    case 19: return attempt.target.Y * 10;
    }
    return -1;
}
