/* Production Home Run Contest Field Play with fixtures at the engine boundary:
 * the stage's lines as the contest leaves them, its camera takeover each frame,
 * and its floor pieces. */
#include "../src/homerun.c"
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
static void (*follow)(GOBJ *);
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
void Match_EndVS(void) { ++ended; }
int Pause_CheckStatus(int arg) { return paused; }
GOBJ *GObj_Create(int entity_class, int p_link, int p_priority) { return &follow_gobj; }
GOBJProc *GObj_AddProc(GOBJ *gobj, void *cb, int priority) { follow = cb; follow_priority = priority; return 0; }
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
static void Line(int i, float x0, float y0, float x1, float y1) {
    descs[i].vert_prev = i * 2; descs[i].vert_next = i * 2 + 1; descs[i].is_floor = 1;
    lines[i].desc = &descs[i];
    verts[i * 2].pos_curr = (Vec2){x0, y0}; verts[i * 2 + 1].pos_curr = (Vec2){x1, y1};
}
void TestInit(void) {
    event_vars = &vars;
    vars.game_timer = 1;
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
void TestMove(int x, int y) { ft[0].phys.pos = (Vec3){x, y, 0}; }
void TestSet(int key, int value) {
    if (key == 0) paused = value;
    if (key == 1) ft[0].flags.dead = value;
    if (key == 2) ft[0].flags.has_follower = value;
    if (key == 3) ft[0].facing_direction = value;
}
void TestMenu(int row) { Options_Main[row].OnSelect(0); }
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
        case 19: return !subjects[1].kind && !subjects[1].is_disable;
    }
    return -1;
}
