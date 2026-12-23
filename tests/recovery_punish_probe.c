/* Recovery Punish Timing's fuse from the production src/recovery_punish_game.c.
 * The fighters and the setting are fixtures; tests/test_recovery_punish.py
 * drives it, stubbing the camera's flag (0x80031060) in place. GFX_Start is
 * recorded here, and the test reads the vertices from the GX FIFO writes.
 * Floats cross as their bits. */
#include "../src/recovery_punish_game.c"

static unsigned test_on, test_smash_on;
static EventVars test_event_vars;

/* Each port's fighter and its partner (Nana's slot). */
static GOBJ test_fighters[PORTS][2];
static FighterData test_data[PORTS][2];
static u8 test_present[PORTS][2];

/* Every GFX_Start (vertices, shape, size, no_depth). */
#define TEST_BEGINS 16
static int test_begins, test_begin[TEST_BEGINS][4];
static int test_links, test_link, test_creates;

static float test_float(uint32_t bits) {
    union { uint32_t u; float f; } v = {bits};
    return v.f;
}

uint32_t Settings_Get(unsigned field, unsigned index) {
    return field == TM_SETTING_FLAG && (index == TM_FLAG_RECOVERY_PUNISH ? test_on :
                                        index == TM_FLAG_SMASH_TIMING && test_smash_on);
}
static void TestGFXStart(u16 count, GFX_Params params) {
    if (test_begins >= TEST_BEGINS) return;
    int *begin = test_begin[test_begins++];
    begin[0] = count;
    begin[1] = params.shape;
    begin[2] = params.size;
    begin[3] = params.no_depth;
}
GOBJ *Fighter_GetSubcharGObj(int ply, int ms) {
    if (ply < 0 || ply >= PORTS || ms < 0 || ms > 1 || !test_present[ply][ms]) return 0;
    return &test_fighters[ply][ms];
}
static GOBJ test_drawer;
GOBJ *GObj_Create(int entity_class, int p_link, int p_priority) { ++test_creates; return &test_drawer; }
void GObj_AddGXLink(GOBJ *gobj, void *cb, int gx_link, int gx_pri) {
    test_links += cb == (void *)RecoveryPunish_GX;
    test_link = gx_link;
}

/* A floor from x0 to x1 at y, if there is one, and the line checks made. */
static float test_floor_x0, test_floor_x1, test_floor_y;
static int test_floor, test_casts;
void TestFloor(int on, uint32_t x0, uint32_t x1, uint32_t y) {
    test_floor = on, test_casts = 0;
    test_floor_x0 = test_float(x0), test_floor_x1 = test_float(x1), test_floor_y = test_float(y);
}
int TestCasts(void) { return test_casts; }
int GrColl_RaycastMultiple(float from_x, float from_y, float to_x, float to_y, Vec3 *coll_pos, int *line_index,
                           int *line_kind, Vec3 *normal, int checks, int joint_skip, int joint_only) {
    ++test_casts;
    if (from_x != to_x || checks != LINECHECK_FLOOR || joint_skip != -1 || joint_only != -1) return -1000;
    return test_floor && from_x >= test_floor_x0 && from_x <= test_floor_x1 && from_y >= test_floor_y && to_y <= test_floor_y;
}
/* The ECB's bottom, from the fighter's position. */
void TestECB(int slot, uint32_t bottom) {
    test_data[slot / 2][slot % 2].coll_data.ecbCurr_bot.Y = test_float(bottom);
}

static void TestClear(void *at, unsigned size) {
    for (unsigned i = 0; i < size; ++i) ((volatile unsigned char *)at)[i] = 0;
}
int TestInit(void) {
    test_on = 1, test_smash_on = 0;
    TestClear(&test_event_vars, sizeof(test_event_vars));
    test_event_vars.GFX_Start = TestGFXStart;
    event_vars = &test_event_vars;
    TestClear(test_fighters, sizeof(test_fighters));
    TestClear(test_data, sizeof(test_data));
    TestClear(test_present, sizeof(test_present));
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) test_fighters[ply][ms].userdata = &test_data[ply][ms];
    test_links = test_link = test_creates = 0;
    RecoveryPunish_SceneChange();
    RecoveryPunish_MatchStart();
    return 1;
}
void TestOn(int on) { test_on = on; }
void TestSmashOn(int on) { test_smash_on = on; }
void TestMatchStart(void) { RecoveryPunish_MatchStart(); }
void TestSceneChange(void) { RecoveryPunish_SceneChange(); }
/* slot: the port times 2, plus 1 for its partner. how: 1 present, 2 dead,
 * 4 asleep, 8 invisible. Eight arguments, PowerPC's argument registers. */
void TestFighter(int slot, int kind, int state, int how, uint32_t frame, uint32_t x, uint32_t y, uint32_t z) {
    int ply = slot / 2, ms = slot % 2;
    FighterData *ft = &test_data[ply][ms];
    test_present[ply][ms] = how & 1;
    ft->kind = kind;
    ft->state_id = state;
    ft->flags.dead = !!(how & 2);
    ft->flags.sleep = !!(how & 4);
    ft->flags.invisible = !!(how & 8);
    ft->state.frame = test_float(frame);
    ft->phys.pos = (Vec3){test_float(x), test_float(y), test_float(z)};
}
void TestVar(int slot, int index, int value) {
    (&test_data[slot / 2][slot % 2].state_var.state_var1)[index] = value;
}
/* A grapple's chain in its item state, at the word-th fighter variable, and what's left of the hang. */
void TestChain(int slot, int word, int state, uint32_t left) {
    static GOBJ chain;
    static ItemData item;
    FighterData *ft = &test_data[slot / 2][slot % 2];
    chain.userdata = &item;
    item.state = state;
    ft->fighter_var.ft_var4 = ft->fighter_var.ft_var5 = 0;
    (&ft->fighter_var.ft_var1)[word] = (int)&chain;
    ft->state_var.state_var2 = left;
}
/* The ledge's and the respawn's timers, and the animation's rate. */
void TestTimers(int slot, int ledge, int respawn, uint32_t rate) {
    FighterData *ft = &test_data[slot / 2][slot % 2];
    ft->hurt.intang_frames.ledge = ledge;
    ft->hurt.intang_frames.respawn = respawn;
    ft->state.rate = test_float(rate);
}
/* A move of the test's own, on ply 0's fighter: each window is start << 16 | end << 8 | what. */
void TestMove(int frames, int frame, int w0, int w1, int w2, int ledge) {
    int words[3] = {w0, w1, w2};
    RecoveryMove move = {frames};
    for (int i = 0; i < 3; ++i) move.windows[i] = (RecoveryWindow){words[i] >> 16, words[i] >> 8, words[i]};
    RecoveryNow now = {&move, frame};
    test_begins = 0;
    RecoveryFuse_Draw(&test_data[0][0], now);
    if (ledge) InvFuse_Draw(&test_data[0][0], (InvFuse){ledge, INV_LEDGE_FRAMES}, now);
}
uint32_t TestMoveTint(int frames, int frame, int w0, int w1, int w2, int invulnerable) {
    int words[3] = {w0, w1, w2};
    RecoveryMove move = {frames};
    for (int i = 0; i < 3; ++i) move.windows[i] = (RecoveryWindow){words[i] >> 16, words[i] >> 8, words[i]};
    GXColor c = Recovery_Tint((RecoveryNow){&move, frame}, invulnerable);
    return c.r << 24 | c.g << 16 | c.b << 8 | c.a;
}
void TestGX(int pass) {
    test_begins = 0;
    RecoveryPunish_GX(&test_drawer, pass);
}
int TestBegins(void) { return test_begins; }
int TestBegin(int i, int what) { return test_begin[i][what]; }
enum { INFO_LINKS, INFO_LINK, INFO_CREATES, INFO_LINES_GX_LINK, INFO_LINES_GX_PASS, INFO_GX_QUADS, INFO_FLAG,
       INFO_MAX_VERTICES, INFO_OFF_KIND, INFO_OFF_STATE, INFO_OFF_FRAME, INFO_OFF_POS,
       INFO_INV_MAX_VERTICES, INFO_OFF_LEDGE, INFO_OFF_RESPAWN, INFO_OFF_RATE, INFO_OFF_VARS,
       INFO_OFF_ECB, INFO_AIR_DODGE, INFO_SMASH_FLAG };
int TestInfo(int what) {
    FighterData *ft = &test_data[0][0];
    switch (what) {
    case INFO_LINKS: return test_links;
    case INFO_LINK: return test_link;
    case INFO_CREATES: return test_creates;
    case INFO_LINES_GX_LINK: return LINES_GX_LINK;
    case INFO_LINES_GX_PASS: return LINES_GX_PASS;
    case INFO_GX_QUADS: return GX_QUADS;
    case INFO_FLAG: return TM_FLAG_RECOVERY_PUNISH;
    case INFO_SMASH_FLAG: return TM_FLAG_SMASH_TIMING;
    case INFO_MAX_VERTICES: return FUSE_MAX_VERTICES;
    case INFO_OFF_KIND: return (u8 *)&ft->kind - (u8 *)ft;
    case INFO_OFF_STATE: return (u8 *)&ft->state_id - (u8 *)ft;
    case INFO_OFF_FRAME: return (u8 *)&ft->state.frame - (u8 *)ft;
    case INFO_OFF_POS: return (u8 *)&ft->phys.pos - (u8 *)ft;
    case INFO_INV_MAX_VERTICES: return INV_MAX_VERTICES;
    case INFO_OFF_LEDGE: return (u8 *)&ft->hurt.intang_frames.ledge - (u8 *)ft;
    case INFO_OFF_RESPAWN: return (u8 *)&ft->hurt.intang_frames.respawn - (u8 *)ft;
    case INFO_OFF_VARS: return (u8 *)&ft->state_var - (u8 *)ft;
    case INFO_OFF_ECB: return (u8 *)&ft->coll_data.ecbCurr_bot.Y - (u8 *)ft;
    case INFO_AIR_DODGE: return ASID_ESCAPEAIR;
    case INFO_OFF_RATE: return (u8 *)&ft->state.rate - (u8 *)ft;
    }
    return -1;
}
