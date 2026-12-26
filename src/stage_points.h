#ifndef TM_STAGE_POINTS_H
#define TM_STAGE_POINTS_H
/* Standing points on the live stage, and putting a grounded fighter on one.
 * Shared by the events that place fighters by stage position (Low Laser Puff
 * Practice, Ledgegrab Speedrun). */
#include "events.h"
#include "stage_floors.h"

/* Solid ground at x, moving toward center if a non-legal stage has a gap. */
static void GroundPoint(float x, Vec3 *position, int *index) {
    float inward = x;
    for (int i = 0; i < 4; ++i, inward *= .5f)
        if (FindSolidGround(inward, position, index)) return;
    Vec3 slope;
    int kind;
    *position = (Vec3){x, 0, 0};
    *index = -1;
    GrColl_RaycastGround(position, index, &kind, &slope, -1, -1, -1, 0, x, 10, x, -20, 0);
}
/* side -1/0/1: left, top, right one-way platform. Puff stands at its center. */
static int FindPlatform(int side, Vec3 *position, int *index) {
    if (!LegalStage()) return 0;
    int found = 0;
    float best = 0;
    for (int i = 0; i < LineCount(); ++i) {
        Vec2 a, b;
        int platform;
        float y;
        if (!FloorLine(i, &a, &b, &platform) || !platform || b.X - a.X < 10) continue;
        float x = (a.X + b.X) * .5f;
        if (side < 0 ? x >= -10 : side > 0 ? x <= 10 : a.X > 0 || b.X < 0) continue;
        if (!LineY(i, x, &y)) continue;
        float score = side ? -fabs(x) : y;
        if (!found || score > best) { *position = (Vec3){x, y, 0}; *index = i; best = score; found = 1; }
    }
    return found;
}
static void ClearVelocity(FighterData *ft) {
    ft->phys.self_vel = ft->phys.kb_vel = ft->phys.self_vel_ground = (Vec3){0};
    ft->phys.atk_shield_kb_vel = (Vec3){0};
    ft->phys.nudge_vel = (Vec2){0};
}
static void UpdatePosition(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    Vec3 pos = ft->phys.pos;
    ft->phys.pos_prev = pos;
    ft->coll_data.topN_Curr = ft->coll_data.topN_CurrCorrect = pos;
    ft->coll_data.topN_Prev = ft->coll_data.topN_Proj = pos;
    ft->coll_data.coll_test = *stc_colltest;
    JOBJ *joint = fighter->hsd_object;
    joint->trans = pos;
    JOBJ_SetMtxDirtySub(joint);
    Fighter_SetPosition(ft->ply, ft->flags.ms, &pos);
}
static void GroundAt(GOBJ *fighter, Vec3 ground, int line) {
    FighterData *ft = fighter->userdata;
    if (line >= 0) ft->coll_data.ground_index = line;
    ft->phys.pos = ground;
    ClearVelocity(ft);
    UpdatePosition(fighter);
    EnvironmentCollision_WaitLanding(fighter);
    Fighter_SetGrounded(ft);
    ft->hurt.kind_game = ft->hurt.kind_script = 0;
    ft->hurt.intang_frames.ledge = ft->hurt.intang_frames.respawn = 0;
    Fighter_SetAllHurtboxState(fighter, 0);
}

#endif
