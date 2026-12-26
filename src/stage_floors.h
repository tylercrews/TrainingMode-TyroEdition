#ifndef TM_STAGE_FLOORS_H
#define TM_STAGE_FLOORS_H
/* The live stage's floors: their lines, heights and edges. stage_points.h puts
 * fighters on them, and the Edge Cancel Overlay (edge_cancel_overlay.h) draws on
 * them. The Edge Cancel Overlay Gecko code includes it too, so it uses no
 * Training Mode globals, and calls only GrColl_CheckIfLineEnabled and
 * Stage_GetExternalID, which that defines as their addresses. Include MexTK
 * first. */

/* FD's main-stage edge. Ground positions scale from FD's original X values
 * to each stage's live edges, so FD keeps exactly 0/±35/±70 and the player ±50. */
#define FD_EDGE 85.5656967f

/* Live collision geometry, as in Techchase: current vertices follow Fountain's
 * moving platforms, and only enabled lines count (Stadium's base layout). */
static int IsPlatformLine(const CollLineDesc *line) {
    /* Native MapLine.lo_flags LINE_FLAG_PLATFORM is 0x0100. */
    return ((const u8 *)line)[0xE] & 1;
}
static int FloorLine(int i, Vec2 *a, Vec2 *b, int *platform) {
    CollDataStage *stage = *stc_colldata;
    CollLine *lines = *stc_collline;
    CollVert *verts = *stc_collvert;
    if (!stage || !lines || !verts || i < 0 || i >= stage->line_num) return 0;
    CollLineDesc *line = lines[i].desc;
    if (!line || !line->is_floor || line->disabled || !GrColl_CheckIfLineEnabled(i) ||
        line->vert_prev < 0 || line->vert_next < 0 ||
        line->vert_prev >= stage->vert_num || line->vert_next >= stage->vert_num) return 0;
    *a = verts[line->vert_prev].pos_curr;
    *b = verts[line->vert_next].pos_curr;
    if (a->X > b->X) { Vec2 swap = *a; *a = *b; *b = swap; }
    *platform = IsPlatformLine(line);
    return b->X - a->X >= 0.01f;
}
static int LineCount(void) { return *stc_colldata ? (*stc_colldata)->line_num : 0; }
static int LineY(int i, float x, float *y) {
    Vec2 a, b;
    int platform;
    if (!FloorLine(i, &a, &b, &platform) || x < a.X || x > b.X) return 0;
    *y = a.Y + (b.Y - a.Y) * (x - a.X) / (b.X - a.X);
    return 1;
}
static int FindSolidGround(float x, Vec3 *position, int *index) {
    int found = 0;
    for (int i = 0; i < LineCount(); ++i) {
        Vec2 a, b;
        int platform;
        float y;
        if (!FloorLine(i, &a, &b, &platform) || platform || !LineY(i, x, &y)) continue;
        if (!found || y > position->Y) { *position = (Vec3){x, y, 0}; *index = i; found = 1; }
    }
    return found;
}
static void GroundEdges(float *left, float *right) {
    *left = -FD_EDGE; *right = FD_EDGE;
    int found = 0;
    for (int i = 0; i < LineCount(); ++i) {
        Vec2 a, b;
        int platform;
        if (!FloorLine(i, &a, &b, &platform) || platform) continue;
        if (!found || a.X < *left) *left = a.X;
        if (!found || b.X > *right) *right = b.X;
        found = 1;
    }
}
static int LegalStage(void) {
    int stage = Stage_GetExternalID();
    return stage == GRKINDEXT_STORY || stage == GRKINDEXT_IZUMI || stage == GRKINDEXT_FD ||
        stage == GRKINDEXT_PSTAD || stage == GRKINDEXT_BATTLE || stage == GRKINDEXT_OLDPU;
}

#endif
