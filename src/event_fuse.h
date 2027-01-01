#ifndef TM_EVENT_FUSE_H
#define TM_EVENT_FUSE_H
/* A fuse like Recovery Punish Timing's, for an event to draw under a character's feet with its own parts. Draw it from a
 * GObj on GX link LINES_GX_LINK, on pass LINES_GX_PASS and only while FUSE_CameraFlag() is 0: the camera draws that pass
 * twice, and it's see-through. */
#include "laser_lines.h"
#include "recovery_punish.h" // Its size and colors.

#define FUSE_DROP 5.f // Under the feet: what's over a character would cover it.
/* Each part ends on a frame. A hit is thicker. */
typedef struct FusePart { int end, hit; GXColor color; } FusePart;
static const GXColor fuse_red = {230, 50, 50, 230}, fuse_yellow = {230, 216, 0, 230};
static void FuseBar(float x0, float x1, float y, float half, float z, GXColor color) {
    GFX_AddVtx(x0, y - half, z, color);
    GFX_AddVtx(x1, y - half, z, color);
    GFX_AddVtx(x1, y + half, z, color);
    GFX_AddVtx(x0, y + half, z, color);
}
/* It's burnt up to `at`, in frames, and each is `unit` wide. It's `size` times as thick as Recovery Punish Timing's. */
static void DrawFuse(FighterData *you, const FusePart *parts, int count, float at, float unit, float size) {
    float start = you->phys.pos.X - parts[count - 1].end * unit / 2, y = you->phys.pos.Y - FUSE_DROP, z = you->phys.pos.Z, spark = start + at * unit, pad = FUSE_PAD * size;
    event_vars->GFX_Start((count * 2 + 1) * 4, (GFX_Params){.shape = GX_QUADS, .no_depth = true});
    for (int lit = 0; lit < 2; ++lit)
        for (int i = 0; i < count; ++i) {
            float from = start + (i ? parts[i - 1].end : 0) * unit, to = start + parts[i].end * unit, half = (parts[i].hit ? FUSE_FIRE_HALF : FUSE_SAFE_HALF) * size;
            if (!lit) FuseBar(i ? from : from - pad, i < count - 1 ? to : to + pad, y, half + pad, z, fuse_backing);
            else FuseBar(from > spark ? from : spark < to ? spark : to, to, y, half, z, parts[i].color);
        }
    FuseBar(spark - FUSE_SPARK_HALF_W, spark + FUSE_SPARK_HALF_W, y, FUSE_SPARK_HALF_H * size, z, fuse_spark);
}
#endif
