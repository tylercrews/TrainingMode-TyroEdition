/* Knockback Trajectory from the production src/kb_trajectory_game.c. The
 * fighters, the stage's lines (for the line check, GrColl_RaycastMultiple),
 * its blast zones, the common data and the setting are fixtures;
 * tests/test_kb_trajectory.py drives it. GFX_Start is recorded here, and the
 * test reads the vertices from the GX FIFO writes. Floats cross as their bits. */
#include "../src/kb_trajectory_game.c"
#include "../src/osd_style.c" /* OSD_PaletteColor, for the colors. */

float sqrtf(float v) {
    float x = v > 1.f ? v : 1.f;
    if (v <= 0.f) return 0.f;
    for (int i = 0; i < 24; ++i) x = .5f * (x + v / x);
    return x;
}

/* For structure copies. */
void memcpy(void *to, const void *from, int size) {
    volatile unsigned char *d = to;
    for (const unsigned char *s = from; size--;) *d++ = *s++;
}

static unsigned test_on;
static EventVars test_event_vars;

/* Each port's fighter and its Nana. */
static GOBJ test_fighters[PORTS][2];
static FighterData test_data[PORTS][2];
static u8 test_present[PORTS][2];
static ftCommonData test_common;

/* The stage's lines for the line check: each from (x0, y0) to (x1, y1), its
 * LINECHECK_ kind, and the normal it's crossed against, out of the solid. */
#define TEST_LINES 16
static int test_line_count, test_line_kind[TEST_LINES];
static float test_line[TEST_LINES][6];
#define TEST_CASTS 1200
static int test_casts, test_cast_checks[8];

/* Every GFX_Start (vertices, shape, size, no_depth). */
#define TEST_BEGINS 16
static int test_begins, test_begin[TEST_BEGINS][4];
static int test_links, test_link, test_creates;

static float test_float(uint32_t bits) {
    union { uint32_t u; float f; } v = {bits};
    return v.f;
}
static uint32_t test_bits(float value) {
    union { float f; uint32_t u; } v = {value};
    return v.u;
}

uint32_t Settings_Get(unsigned field, unsigned index) {
    return field == TM_SETTING_FLAG && index == TM_FLAG_KB_TRAJECTORY && test_on;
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
GOBJ *GObj_Create(int entity_class, int p_link, int p_priority) { ++test_creates; return &test_fighters[0][0]; }
void GObj_AddGXLink(GOBJ *gobj, void *cb, int gx_link, int gx_pri) {
    test_links += cb == (void *)KnockbackTrajectory_GX;
    test_link = gx_link;
}
/* mpCheckMultiple over the fixture lines: the nearest one of the kinds in
 * checks that the move from (x0, y0) to (x1, y1) crosses from its normal's
 * side to the other (a floor going down, a ceiling going up, a wall going in),
 * where, and its normal. */
int GrColl_RaycastMultiple(float x0, float y0, float x1, float y1, Vec3 *pos, int *line, int *kind, Vec3 *normal,
                           int checks, int skip, int only) {
    if (test_casts < TEST_CASTS) ++test_casts;
    for (int bit = 0; bit < 4; ++bit) test_cast_checks[bit] += checks >> bit & 1;
    test_cast_checks[4] += skip == -1 && only == -1;
    int best = -1;
    float best_t = 2;
    for (int i = 0; i < test_line_count; ++i) {
        if (!(test_line_kind[i] & checks)) continue;
        float *l = test_line[i];
        float nx = l[4], ny = l[5];
        float from = (x0 - l[0]) * nx + (y0 - l[1]) * ny, to = (x1 - l[0]) * nx + (y1 - l[1]) * ny;
        if (from < 0 || to >= 0) continue;
        float t = from / (from - to);
        float hx = x0 + (x1 - x0) * t, hy = y0 + (y1 - y0) * t;
        float dx = l[2] - l[0], dy = l[3] - l[1];
        float along = ((hx - l[0]) * dx + (hy - l[1]) * dy) / (dx * dx + dy * dy);
        if (along < 0 || along > 1 || t >= best_t) continue;
        best = i, best_t = t;
    }
    if (best < 0) return 0;
    if (pos) *pos = (Vec3){x0 + (x1 - x0) * best_t, y0 + (y1 - y0) * best_t, 0};
    if (line) *line = best;
    if (kind) *kind = test_line_kind[best];
    if (normal) *normal = (Vec3){test_line[best][4], test_line[best][5], 0};
    return 1;
}

/* The stage's ledges: where each is, and 1 for a floor's left end, 0 for its right. */
#define TEST_LEDGES 4
static int test_ledge_count, test_ledge_left[TEST_LEDGES], test_searches[2];
static Vec2 test_ledge[TEST_LEDGES];
static float test_anim_length[PORTS][2];
/* mpColl_80044164 and mpColl_800443C4: the grab box, from the fighter to
 * cliffgrab_width past the side of its ECB, swept from the decomp's prev_pos
 * (0x10) to its cur_pos (0x4), with the ECB's bottom out past the ledge and
 * under it. */
static int TestSearch(CollData *coll, int *line, int left) {
    ++test_searches[left];
    float sign = left ? 1 : -1, *was = (float *)((char *)coll + 0x10), *now = (float *)((char *)coll + 4);
    float side = left ? coll->ecbCurr_right.X : -coll->ecbCurr_left.X;
    float x0 = was[0] * sign, x1 = now[0] * sign, low = was[1] < now[1] ? was[1] : now[1];
    float high = was[1] < now[1] ? now[1] : was[1], half = coll->cliffgrab_height * .5f;
    float near = x0 < x1 ? x0 : x1, far = (x0 < x1 ? x1 : x0) + side + coll->cliffgrab_width;
    for (int i = 0; i < test_ledge_count; ++i) {
        float x = test_ledge[i].X * sign, y = test_ledge[i].Y;
        if (test_ledge_left[i] != left || x < near || x > far) continue;
        if (y < low + coll->cliffgrab_y_offset - half || y > high + coll->cliffgrab_y_offset + half) continue;
        if (x1 + coll->ecbCurr_bot.X * sign >= x || now[1] + coll->ecbCurr_bot.Y >= y) continue;
        *line = i;
        return 1;
    }
    return 0;
}
int GrColl_SearchLedgeLeft(CollData *coll, int *line) { return TestSearch(coll, line, 1); }
int GrColl_SearchLedgeRight(CollData *coll, int *line) { return TestSearch(coll, line, 0); }
void GrColl_GetGroundLineEndLeft(int line, Vec3 *at) { *at = (Vec3){test_ledge[line].X, test_ledge[line].Y, 0}; }
void GrColl_GetGroundLineEndRight(int line, Vec3 *at) { *at = (Vec3){test_ledge[line].X, test_ledge[line].Y, 0}; }
float Fighter_GetCurrentAnimLength(GOBJ *gobj) {
    int i = gobj - &test_fighters[0][0];
    return test_anim_length[i / 2][i % 2];
}

static void TestClear(void *at, unsigned size) {
    for (unsigned i = 0; i < size; ++i) ((volatile unsigned char *)at)[i] = 0;
}
int TestInit(void) {
    test_on = 1;
    TestClear(&test_event_vars, sizeof(test_event_vars));
    test_event_vars.GFX_Start = TestGFXStart;
    event_vars = &test_event_vars;
    TestClear(test_fighters, sizeof(test_fighters));
    TestClear(test_data, sizeof(test_data));
    TestClear(test_present, sizeof(test_present));
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) {
            test_fighters[ply][ms].userdata = &test_data[ply][ms];
            test_data[ply][ms].fighter = &test_fighters[ply][ms];
        }
    TestClear(&test_common, sizeof(test_common));
    test_common.kb_frameDecay = 0.051f;
    test_common.x1b0 = 1.f;
    test_common.kb_bounceDecay = 0.8f;
    *stc_ftcommon = &test_common;
    stc_stage->blastzoneLeft = -250, stc_stage->blastzoneRight = 250;
    stc_stage->blastzoneTop = 200, stc_stage->blastzoneBottom = -150;
    test_line_count = test_ledge_count = 0;
    test_links = test_link = test_creates = 0;
    KnockbackTrajectory_SceneChange();
    KnockbackTrajectory_MatchStart();
    return 1;
}
void TestSet(int what, uint32_t value) {
    switch (what) {
    case 0: test_on = value; break;
    case 1: test_line_count = value; break;
    case 2: *stc_ftcommon = value ? &test_common : 0; break;
    case 3: stc_stage->blastzoneLeft = test_float(value); break;
    case 4: stc_stage->blastzoneRight = test_float(value); break;
    case 5: stc_stage->blastzoneTop = test_float(value); break;
    case 6: stc_stage->blastzoneBottom = test_float(value); break;
    case 7: test_ledge_count = value; break;
    }
}
/* Line i from (x0, y0) to (x1, y1), its LINECHECK_ kind, crossed against the normal (nx, ny). */
void TestLine(int i, int kind, uint32_t x0, uint32_t y0, uint32_t x1, uint32_t y1, uint32_t nx, uint32_t ny) {
    test_line_kind[i] = kind;
    float *l = test_line[i];
    l[0] = test_float(x0), l[1] = test_float(y0), l[2] = test_float(x1), l[3] = test_float(y1);
    l[4] = test_float(nx), l[5] = test_float(ny);
}
void TestLedge(int i, int left, uint32_t x, uint32_t y) {
    test_ledge_left[i] = left;
    test_ledge[i] = (Vec2){test_float(x), test_float(y)};
}
/* What decides its ledge grabs: which way it faces, its animation's frame,
 * rate and length, the ledge cooldown, and the grab box. held: the ledge it
 * hangs from, or -1. */
void TestFighterLedge(int ply, int ms, int facing, uint32_t frame, uint32_t rate, uint32_t length, int cooldown,
                      int held) {
    FighterData *ft = &test_data[ply][ms];
    ft->facing_direction = facing;
    ft->state.frame = test_float(frame);
    ft->state.rate = test_float(rate);
    test_anim_length[ply][ms] = test_float(length);
    ft->ledge_cooldown = cooldown;
    ft->flags.x221d_8 = held >= 0;
    if (held >= 0) ft->state_var.state_var1 = held;
}
void TestFighterBox(int ply, int ms, uint32_t width, uint32_t y, uint32_t height) {
    CollData *coll = &test_data[ply][ms].coll_data;
    coll->cliffgrab_width = test_float(width);
    coll->cliffgrab_y_offset = test_float(y);
    coll->cliffgrab_height = test_float(height);
}
/* A port's fighter (ms 0) or Nana (ms 1). Bit 0 of how: present; bit 1: in
 * the air; bit 2: dead; bit 3: invisible; bit 4: frozen; bit 5: in hitlag;
 * bit 6: in hitstun. */
void TestFighter(int ply, int ms, int kind, int state, int how, uint32_t x, uint32_t y) {
    test_present[ply][ms] = how & 1;
    FighterData *ft = &test_data[ply][ms];
    ft->kind = kind;
    ft->state_id = state;
    ft->phys.air_state = how >> 1 & 1;
    ft->flags.dead = how >> 2 & 1;
    ft->flags.invisible = how >> 3 & 1;
    ft->flags.freeze = how >> 4 & 1;
    ft->flags.hitlag = how >> 5 & 1;
    ft->flags.hitstun = how >> 6 & 1;
    ft->phys.pos.X = test_float(x);
    ft->phys.pos.Y = test_float(y);
}
/* Its speeds: its own (phys.self_vel) and the knockback (phys.kb_vel). */
void TestFighterSpeed(int ply, int ms, uint32_t vx, uint32_t vy, uint32_t kx, uint32_t ky) {
    FighterData *ft = &test_data[ply][ms];
    ft->phys.self_vel.X = test_float(vx);
    ft->phys.self_vel.Y = test_float(vy);
    ft->phys.kb_vel.X = test_float(kx);
    ft->phys.kb_vel.Y = test_float(ky);
}
/* Its gravity, terminal velocity and air friction (attr), and in its damage
 * state's variables the hitstun left, the surface it last bounced off, and
 * dmg.hitlag_frames. */
void TestFighterMore(int ply, int ms, uint32_t gravity, uint32_t fall, uint32_t friction, uint32_t hitstun,
                     int surface, uint32_t hitlag) {
    FighterData *ft = &test_data[ply][ms];
    ft->attr.gravity = test_float(gravity);
    ft->attr.terminal_velocity = test_float(fall);
    ft->attr.aerial_friction = test_float(friction);
    FtDamage *dmg = (FtDamage *)&ft->state_var;
    dmg->hitstun = test_float(hitstun);
    dmg->hit_env_kind = surface;
    ft->dmg.hitlag_frames = test_float(hitlag);
}
/* Its ECB's points from its position: 0 the top, 1 the bottom, 2 the left, 3 the right. */
void TestFighterECB(int ply, int ms, int which, uint32_t x, uint32_t y) {
    CollData *coll = &test_data[ply][ms].coll_data;
    Vec2 *point = which == 0 ? &coll->ecbCurr_top : which == 1 ? &coll->ecbCurr_bot :
                  which == 2 ? &coll->ecbCurr_left : &coll->ecbCurr_right;
    *point = (Vec2){test_float(x), test_float(y)};
}
void TestGX(int pass) {
    test_begins = test_casts = test_searches[0] = test_searches[1] = 0;
    TestClear(test_cast_checks, sizeof(test_cast_checks));
    KnockbackTrajectory_GX(0, pass);
}
int TestBegins(void) { return test_begins; }
int TestBegin(int i, int what) { return test_begin[i][what]; }
int TestCasts(int what) { return what < 0 ? test_casts : test_cast_checks[what]; }
uint32_t TestPalette(int value) { return OSD_PaletteColor(value); }
/* A fighter's planned path: -1 whether there is one, -2 its points, -3 its
 * stun segments, -4 whether it ends in a knockdown, -5 whether it grabs a
 * ledge, -6 and -7 the ledge's x and y, else point what / 2's x
 * (even) or y (odd). */
static KBTPath test_path;
uint32_t TestPlan(int ply, int ms, int what) {
    if (what == -1) return KBT_Plan(&test_data[ply][ms], &test_path);
    if (what == -2) return test_path.count;
    if (what == -3) return test_path.stun;
    if (what == -4) return test_path.knockdown;
    if (what == -5) return test_path.ledge;
    if (what == -6) return test_bits(test_path.ledge_at.X);
    if (what == -7) return test_bits(test_path.ledge_at.Y);
    Vec2 p = test_path.points[what / 2];
    return test_bits(what & 1 ? p.Y : p.X);
}
/* A fixture fighter's FighterData, for tests/test_knockback_trajectory_gecko.py to copy. */
uint32_t TestFighterData(int ply, int ms) { return (uint32_t)&test_data[ply][ms]; }
int TestWallFrames(int kind) { return KBT_WallFrames(kind); }
uint32_t TestInfo(int what) {
    switch (what) {
    case 0: return test_links;
    case 1: return test_link;
    case 2: return test_creates;
    case 3: return LINES_GX_LINK;
    case 4: return LINES_GX_PASS;
    case 5: return GX_LINES;
    case 6: return KBT_LINE_WIDTH;
    case 7: return KBT_LINE_ALPHA;
    case 8: return TM_COLOR_MAGENTA;
    case 9: return TM_COLOR_RED;
    case 10: return FTKIND_NANA;
    case 11: return KBT_FRAMES;
    case 12: return test_bits(KBT_X);
    case 13: return sizeof(KBTPath);
    case 14: return LINECHECK_FLOOR;
    case 15: return LINECHECK_CEILING;
    case 16: return LINECHECK_WALLS;
    case 17: return ASID_DAMAGEHI1;
    case 18: return ASID_DAMAGEFLYHI;
    case 19: return ASID_DAMAGEFLYROLL;
    case 20: return ASID_DAMAGEFALL;
    case 21: return ASID_FLYREFLECTWALL;
    case 22: return ASID_FLYREFLECTCEIL;
    case 23: return TM_FLAG_KB_TRAJECTORY;
    case 24: return ASID_DAMAGEAIR3;
    case 25: return ASID_FALL;
    case 26: return ASID_FALLAERIALB;
    /* Where MexTK keeps what the model reads, to check against the decomp's. */
    case 27: return __builtin_offsetof(ftCommonData, x1b0);
    case 28: return __builtin_offsetof(ftCommonData, kb_bounceDecay);
    case 29: return __builtin_offsetof(ftCommonData, kb_frameDecay);
    case 30: return __builtin_offsetof(FighterData, state_var) + __builtin_offsetof(FtDamage, hitstun);
    case 31: return __builtin_offsetof(FighterData, state_var) + __builtin_offsetof(FtDamage, hit_env_kind);
    case 32: return __builtin_offsetof(FighterData, attr.gravity);
    case 33: return __builtin_offsetof(FighterData, attr.terminal_velocity);
    case 34: return __builtin_offsetof(FighterData, attr.aerial_friction);
    case 35: return __builtin_offsetof(FighterData, dmg.hitlag_frames);
    case 36: return __builtin_offsetof(FighterData, phys.self_vel);
    case 37: return __builtin_offsetof(FighterData, phys.kb_vel);
    case 38: return __builtin_offsetof(FighterData, phys.pos);
    case 39: return ASID_WAIT;
    case 40: return __builtin_offsetof(FighterData, coll_data.ecbCurr_top);
    case 41: return __builtin_offsetof(FighterData, coll_data.ecbCurr_bot);
    case 42: return __builtin_offsetof(FighterData, coll_data.ecbCurr_left);
    case 43: return __builtin_offsetof(FighterData, coll_data.ecbCurr_right);
    case 44: return sizeof(FighterData);
    case 45: return KBT_CIRCLE;
    case 46: return KBT_CEILING_FRAMES;
    case 47: return test_searches[0];
    case 48: return test_searches[1];
    case 49: return __builtin_offsetof(FighterData, facing_direction);
    case 50: return __builtin_offsetof(FighterData, state.frame);
    case 51: return __builtin_offsetof(FighterData, state.rate);
    case 52: return __builtin_offsetof(FighterData, ledge_cooldown);
    case 53: return __builtin_offsetof(FighterData, state_var);
    case 54: return __builtin_offsetof(CollData, topN_Curr);
    case 55: return __builtin_offsetof(CollData, topN_CurrCorrect);
    case 56: return __builtin_offsetof(CollData, cliffgrab_width);
    case 57: return __builtin_offsetof(FighterData, coll_data);
    case 58: return sizeof(CollData);
    }
    return 0;
}
