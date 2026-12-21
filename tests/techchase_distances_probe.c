/* Techchase Distances from the production src/techchase_distances_game.c. The
 * fighters, the stage's floor lines (through the game's own collision
 * pointers), the common data and the floor's friction (for the knockback
 * slide), the settings and the savestate restore serial are fixtures;
 * tests/test_techchase_distances.py drives it. GFX_Start and
 * Develop_DrawSphere are recorded here, and the test reads the vertices from
 * the GX FIFO writes. Floats cross as their bits. */
#include "../src/techchase_distances_game.c"
#include "../src/osd_style.c" /* OSD_PaletteColor, for the color. */

float sqrtf(float v) {
    float x = v > 1.f ? v : 1.f;
    if (v <= 0.f) return 0.f;
    for (int i = 0; i < 24; ++i) x = .5f * (x + v / x);
    return x;
}

static unsigned test_value, test_see_thru, test_serial;
static EventVars test_event_vars;

/* Each port's fighter and its Nana. */
static GOBJ test_fighters[PORTS][2];
static FighterData test_data[PORTS][2];
static u8 test_present[PORTS][2];

#define TEST_LINES 16
static CollDataStage test_stage;
static CollLine test_lines[TEST_LINES];
static CollLineDesc test_descs[TEST_LINES];
static CollVert test_verts[TEST_LINES * 2];
static u8 test_enabled[TEST_LINES];
static ftCommonData test_common;
static float test_floor_friction;

/* Every GFX_Start (vertices, shape, size, no_depth) and Develop_DrawSphere
 * (radius, both ends, the diffuse and ambient colors). */
#define TEST_BEGINS 16
static int test_begins, test_begin[TEST_BEGINS][4];
#define TEST_SPHERES 96
static int test_spheres;
static float test_sphere[TEST_SPHERES][7];
static u32 test_sphere_color[TEST_SPHERES][2];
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
    if (field == TM_SETTING_TECHCHASE_DISTANCES && index == 0) return test_value;
    return field == TM_SETTING_FLAG && index == TM_FLAG_TRAILS_TRANSLUCENT && test_see_thru;
}
static unsigned TestRestoreSerial(void) { return test_serial; }
static void TestGFXStart(u16 count, GFX_Params params) {
    if (test_begins >= TEST_BEGINS) return;
    int *begin = test_begin[test_begins++];
    begin[0] = count;
    begin[1] = params.shape;
    begin[2] = params.size;
    begin[3] = params.no_depth;
}
void Develop_DrawSphere(float size, Vec3 *a, Vec3 *b, GXColor *diffuse, GXColor *ambient) {
    if (test_spheres >= TEST_SPHERES) return;
    float *s = test_sphere[test_spheres];
    s[0] = size, s[1] = a->X, s[2] = a->Y, s[3] = a->Z, s[4] = b->X, s[5] = b->Y, s[6] = b->Z;
    test_sphere_color[test_spheres][0] = diffuse->r << 24 | diffuse->g << 16 | diffuse->b << 8 | diffuse->a;
    test_sphere_color[test_spheres][1] = ambient->r << 24 | ambient->g << 16 | ambient->b << 8 | ambient->a;
    ++test_spheres;
}
GOBJ *Fighter_GetSubcharGObj(int ply, int ms) {
    if (ply < 0 || ply >= PORTS || ms < 0 || ms > 1 || !test_present[ply][ms]) return 0;
    return &test_fighters[ply][ms];
}
int GrColl_CheckIfLineEnabled(int line) { return line >= 0 && line < TEST_LINES && test_enabled[line]; }
float Stage_GetGroundFrictionMultiplier(FighterData *fighter_data) { return test_floor_friction; }
GOBJ *GObj_Create(int entity_class, int p_link, int p_priority) { ++test_creates; return &test_fighters[0][0]; }
void GObj_AddGXLink(GOBJ *gobj, void *cb, int gx_link, int gx_pri) {
    test_links += cb == (void *)TechchaseDistances_GX;
    test_link = gx_link;
}

static void TestClear(void *at, unsigned size) {
    for (unsigned i = 0; i < size; ++i) ((volatile unsigned char *)at)[i] = 0;
}
int TestInit(void) {
    test_value = TM_COLOR_RED;
    test_see_thru = test_serial = 0;
    TestClear(&test_event_vars, sizeof(test_event_vars));
    test_event_vars.get_restore_serial = TestRestoreSerial;
    test_event_vars.GFX_Start = TestGFXStart;
    event_vars = &test_event_vars;
    TestClear(test_fighters, sizeof(test_fighters));
    TestClear(test_data, sizeof(test_data));
    TestClear(test_present, sizeof(test_present));
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) test_fighters[ply][ms].userdata = &test_data[ply][ms];
    TestClear(&test_stage, sizeof(test_stage));
    TestClear(test_lines, sizeof(test_lines));
    TestClear(test_descs, sizeof(test_descs));
    TestClear(test_verts, sizeof(test_verts));
    TestClear(test_enabled, sizeof(test_enabled));
    test_stage.lines = test_descs;
    for (int i = 0; i < TEST_LINES; ++i) test_lines[i].desc = &test_descs[i];
    *stc_colldata = &test_stage;
    *stc_collline = test_lines;
    *stc_collvert = test_verts;
    TestClear(&test_common, sizeof(test_common));
    test_common.x200 = 1.f;
    test_common.kb_frameDecay = 0.051f;
    *stc_ftcommon = &test_common;
    test_floor_friction = 1.f;
    test_links = test_link = test_creates = 0;
    TechchaseDistances_SceneChange();
    TechchaseDistances_MatchStart();
    return 1;
}
void TestSet(int what, int value) {
    switch (what) {
    case 0: test_value = value; break;
    case 1: test_see_thru = value; break;
    case 2: test_serial = value; break;
    case 3: test_stage.line_num = value, test_stage.vert_num = value * 2; break;
    case 4: test_floor_friction = test_float(value); break;
    case 5: test_common.x200 = test_float(value); break;
    case 6: test_common.kb_frameDecay = test_float(value); break;
    }
}
/* Line i from (x0, y0) to (x1, y1), with vertices 2i and 2i + 1. Bit 0 of
 * how: a floor (else a wall); bit 2: disabled in its flags; bit 3:
 * GrColl_CheckIfLineEnabled says no. prev and next are the lines it connects
 * to, -1 for none. */
void TestLine(int i, uint32_t x0, uint32_t y0, uint32_t x1, uint32_t y1, int how, int prev, int next) {
    CollLineDesc *d = &test_descs[i];
    TestClear(d, sizeof(*d));
    d->vert_prev = i * 2;
    d->vert_next = i * 2 + 1;
    d->line_prev = prev;
    d->line_next = next;
    d->is_floor = how & 1;
    d->disabled = how >> 2 & 1;
    test_enabled[i] = !(how >> 3 & 1);
    test_verts[i * 2].pos_curr = (Vec2){test_float(x0), test_float(y0)};
    test_verts[i * 2 + 1].pos_curr = (Vec2){test_float(x1), test_float(y1)};
}
/* A port's fighter (ms 0) or Nana (ms 1). Bit 0 of how: present; bit 1: in
 * the air; bit 2: dead; bit 3: invisible. */
void TestFighter(int ply, int ms, int kind, uint32_t x, uint32_t y, int state, int how) {
    test_present[ply][ms] = how & 1;
    FighterData *ft = &test_data[ply][ms];
    ft->kind = kind;
    ft->phys.pos.X = test_float(x);
    ft->phys.pos.Y = test_float(y);
    ft->state_id = state;
    ft->phys.air_state = how >> 1 & 1;
    ft->flags.dead = how >> 2 & 1;
    ft->flags.invisible = how >> 3 & 1;
}
/* The rest of it: the way it faces, its state's frame (TM.state_frame) and
 * the floor line it's on (coll_data.ground_index). */
void TestFighterMore(int ply, int ms, uint32_t facing, int frame, int ground) {
    FighterData *ft = &test_data[ply][ms];
    ft->facing_direction = test_float(facing);
    ft->TM.state_frame = frame;
    ft->coll_data.ground_index = ground;
}
/* Its knockback slide: the knockback (phys.kb_vel), the ground speed it's
 * kept as on the ground (phys's 0xF0) and its ground friction. */
void TestFighterSlide(int ply, int ms, uint32_t kb_x, uint32_t kb_y, uint32_t ground, uint32_t friction) {
    FighterData *ft = &test_data[ply][ms];
    ft->phys.kb_vel.X = test_float(kb_x);
    ft->phys.kb_vel.Y = test_float(kb_y);
    ft->phys.self_vel_ground.Y = test_float(ground);
    ft->attr.ground_friction = test_float(friction);
}
void TestGX(int pass) {
    test_begins = test_spheres = 0;
    TechchaseDistances_GX(0, pass);
}
int TestBegins(void) { return test_begins; }
int TestBegin(int i, int what) { return test_begin[i][what]; }
int TestSpheres(void) { return test_spheres; }
uint32_t TestSphere(int i, int what) {
    return what < 7 ? test_bits(test_sphere[i][what]) : test_sphere_color[i][what - 7];
}
uint32_t TestAnchor(int ply, int ms, int what) {
    TCDAnchor *a = &anchors[ply][ms];
    switch (what) {
    case 0: return test_bits(a->x);
    case 1: return test_bits(a->y);
    case 2: return a->live;
    case 3: return a->down;
    case 4: return a->face;
    case 5: return a->facing;
    case 6: return a->line;
    case 7: return a->rolls;
    }
    return 0;
}
void TestSceneChange(void) { TechchaseDistances_SceneChange(); }
void TestMatchStart(void) { TechchaseDistances_MatchStart(); }
uint32_t TestPalette(int color) { return OSD_PaletteColor(color); }
int TestInfo(int what) {
    switch (what) {
    case 0: return test_links;
    case 1: return test_link;
    case 2: return test_creates;
    case 3: return LINES_GX_LINK;
    case 4: return LINES_GX_PASS;
    case 5: return ASID_DOWNBOUNDU;
    case 6: return ASID_PASSIVE;
    case 7: return ASID_WAIT;
    case 8: return FTKIND_NANA;
    case 9: return GX_LINES;
    case 10: return TCD_LINE_WIDTH;
    case 11: return TCD_LINE_ALPHA;
    case 12: return TM_TRAIL_CURRENT_ALPHA;
    case 13: return TCD_FAINT_ALPHA;
    case 14: return TM_TRAIL_TRANSLUCENT_CURRENT_ALPHA;
    case 15: return TCD_SEE_THRU_FAINT_ALPHA;
    case 16: return test_bits(TCD_TICK);
    case 17: return test_bits(TCD_MARK_GAP);
    case 18: return test_bits(TCD_MARK_WIDTH);
    case 19: return test_bits(TCD_MARK_HEIGHT);
    case 20: return TM_COLOR_COUNT;
    case 21: return ASID_DAMAGEFALL;
    case 22: return FTKIND_ROY;
    case 23: return TM_TRAIL_HISTORY_ALPHA;
    case 24: return TM_TRAIL_TRANSLUCENT_HISTORY_ALPHA;
    }
    return -1;
}
