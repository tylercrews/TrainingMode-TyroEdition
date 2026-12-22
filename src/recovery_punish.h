#ifndef TM_RECOVERY_PUNISH_H
#define TM_RECOVERY_PUNISH_H
/* Recovery Punish Timing (T13): when you can hit a character out of its
 * recovery without its recovery hitting you back. The character is green while
 * it can be hit, magenta while its hitboxes would hit back, and cyan while it
 * can't be hit (invincible or intangible, T14). Hitting back wins over
 * invulnerable, since that's when to stay away. So far it's Fox's up-B charge,
 * with a fuse over his head that burns through the charge's three windows, so
 * you can see the next one coming. The rest of the cast's recoveries, and what
 * this needs for them, are in notes/RECOVERY-PUNISH-TODO.md.
 *
 * Every character also has an invincibility fuse (T14), cyan, just above where
 * the recovery's goes: what's left of the invincibility the game counts down
 * after grabbing the ledge or respawning.
 *
 * Training Mode's global setting (TM_FLAG_RECOVERY_PUNISH: the tint in
 * action_cues_game.c's Cue_Draw, the fuses in recovery_punish_game.c) and the
 * Recovery Punish Timing Gecko code (slippi-gecko-codes/recovery-punish-timing)
 * both include this, so they show the same windows and draw the same fuses.
 * The Fox Up-B Fuse code (slippi-gecko-codes/fox-up-b-fuse) has Fox's part
 * alone. Every fighter in the match, humans' and CPUs'.
 *
 * It only reads the fighter as the game has it, so it keeps nothing between
 * frames: hitlag freezes it, and a savestate or a rollback needs nothing done.
 *
 * To draw the fuse, define FUSE_BEGIN(count) before including this: it starts
 * a batch of count GX_QUADS vertices with no depth test, in world space. */

/* Fox's charge, on the ground (SpecialHiHold) and in the air
 * (SpecialHiHoldAir). Both run PlFx.dat's same script: from script frame 20,
 * seven times a one-frame hitbox and a frame without, then nothing more until
 * the 43-frame animation ends and he launches. A script event at frame F is in
 * effect from animation frame F, which is also the move's frame, since the
 * charge runs its first animation frame as it starts: no hitbox up to 19, fire
 * on 20 to 32 (a hitbox on every other one), none on 33 to 42, and he launches
 * on 43. The fuse counts from frame 0. */
#define FUSE_STATE_GROUND 353
#define FUSE_STATE_AIR 354
#define FUSE_FIRE_START 20
#define FUSE_FIRE_END 33
#define FUSE_FRAMES 43

/* The fuse, in world units: 0.4 a frame (17.2 across), centered over Fox,
 * FUSE_LIFT above his feet, clear of the flames. The fire's part is twice as
 * thick as the rest, so the windows read without their colors. A dark backing
 * shows the whole charge, burnt part included, and the spark is where it's
 * burning now. */
#define FUSE_UNIT 0.4f
#define FUSE_LIFT 18.f
#define FUSE_SAFE_HALF 0.5f
#define FUSE_FIRE_HALF 1.f
#define FUSE_PAD 0.3f
#define FUSE_SPARK_HALF_W 0.3f
#define FUSE_SPARK_HALF_H 1.6f
/* Once a frame: the match camera calls each GX link for passes 0 and 1 twice,
 * with its flag (0x80031060) at 1 and then 0, and pass 2 with it at 0. */
#define FUSE_GX_PASS 0
#define FUSE_CameraFlag ((int (*)(void))0x80031060)
/* Four vertices a quad: the backing's three windows, what's left of each
 * window, and the spark. */
#define FUSE_MAX_VERTICES ((3 + 3 + 1) * 4)

/* The invincibility fuse: the same units a frame, its spark clear of the
 * recovery fuse's. The ledge's 30 frames (PlCo 0x49C) fit INV_LEDGE_FRAMES.
 * The respawn's 120 (PlCo 0x5D8) burn through INV_FRAMES twice. */
#define INV_LIFT 21.f
#define INV_SPARK_HALF_H 1.f
#define INV_LEDGE_FRAMES 30
#define INV_FRAMES 60
/* A throw gives its thrower 8 frames (PlCo 0x348) on the respawn timer. */
#define INV_THROW_FRAMES 8
#define INV_THROW_FIRST 219 /* ThrowF, ThrowB, ThrowHi, ThrowLw */
#define INV_THROW_LAST 222
/* The backing, the fuse and the spark. */
#define INV_MAX_VERTICES (3 * 4)

/* The line colors' Green (141 255 110) and Magenta (255 80 255), and the
 * timing colors' cyan (0 255 255): the tint at the Invincibility Stoplight's
 * alpha, and the fuses at the lines' alpha 230, premultiplied like theirs. */
#define FUSE_TINT_ALPHA 150
static const GXColor fuse_safe_tint = {141, 255, 110, FUSE_TINT_ALPHA};
static const GXColor fuse_fire_tint = {255, 80, 255, FUSE_TINT_ALPHA};
static const GXColor fuse_invulnerable_tint = {0, 255, 255, FUSE_TINT_ALPHA};
static const GXColor fuse_safe_color = {127, 230, 99, 230};
static const GXColor fuse_fire_color = {230, 72, 230, 230};
static const GXColor fuse_invulnerable_color = {0, 230, 230, 230};
static const GXColor fuse_backing = {14, 14, 14, 180};
static const GXColor fuse_spark = {255, 250, 200, 255};

/* The animation frame of Fox's charge, or -1 when this isn't one. A dead,
 * sleeping or invisible Fox (Techchase Training's Tech Invisibility) shows
 * nothing. */
static inline int FoxFuse_Frame(FighterData *ft) {
    if (ft->kind != FTKIND_FOX || (ft->state_id != FUSE_STATE_GROUND && ft->state_id != FUSE_STATE_AIR)) return -1;
    if (ft->flags.dead || ft->flags.sleep || ft->flags.invisible) return -1;
    float frame = ft->state.frame;
    if (!(frame >= 0)) return -1;
    return frame < FUSE_FRAMES ? (int)frame : FUSE_FRAMES - 1;
}
/* Whether the fire's hitboxes are out on this frame of the charge. The gaps
 * between its hits are a frame each, too short to time, so it's one window. */
static inline int FoxFuse_Fire(int frame) { return frame >= FUSE_FIRE_START && frame < FUSE_FIRE_END; }
/* Fox's tint on this frame of the charge. The charge itself is never
 * invulnerable, so invulnerable is what respawning or dropping from the ledge
 * left him. */
static inline GXColor FoxFuse_Tint(int frame, int invulnerable) {
    return FoxFuse_Fire(frame) ? fuse_fire_tint : invulnerable ? fuse_invulnerable_tint : fuse_safe_tint;
}

/* What's left of the invincibility the game counts down, counting this frame,
 * and how many frames wide its fuse is by itself. */
typedef struct InvFuse { int left, width; } InvFuse;
/* The longer of the ledge's timer (0x1990) and the respawn's (0x1994). They
 * run every frame, hitlag included, and other things set them too, like a
 * walljump (14, the ledge's). Without a countdown (standing on the respawn
 * platform), left is 0. A move's own invincibility isn't on either: that's the
 * recovery fuse's.
 *
 * A throw's 8 frames don't count, but a longer timer running through a throw
 * does. The throw starts its 8 on its first frame, so by its nth it can't have
 * put more than 8 - n there. */
static inline InvFuse InvFuse_Left(FighterData *ft) {
    int ledge = ft->hurt.intang_frames.ledge, respawn = ft->hurt.intang_frames.respawn;
    if (ft->flags.dead || ft->flags.sleep || ft->flags.invisible) return (InvFuse){0, 0};
    if (ft->state_id >= INV_THROW_FIRST && ft->state_id <= INV_THROW_LAST) {
        float rate = ft->state.rate, frame = ft->state.frame;
        int since = rate > 0 && frame > 0 ? (int)(frame / rate + 0.5f) : 0;
        if (respawn <= INV_THROW_FRAMES - since) respawn = 0;
    }
    if (ledge > 0 && ledge >= respawn)
        return (InvFuse){ledge, ledge > INV_LEDGE_FRAMES ? INV_FRAMES : INV_LEDGE_FRAMES};
    return respawn > 0 ? (InvFuse){respawn, INV_FRAMES} : (InvFuse){0, 0};
}

#ifdef FUSE_BEGIN
static void FoxFuse_Vertex(float x, float y, float z, GXColor color) {
    gx_pipe->d.F32 = x;
    gx_pipe->d.F32 = y;
    gx_pipe->d.F32 = z;
    gx_pipe->d.U8 = color.r;
    gx_pipe->d.U8 = color.g;
    gx_pipe->d.U8 = color.b;
    gx_pipe->d.U8 = color.a;
}

static void FoxFuse_Quad(float x0, float y0, float x1, float y1, float z, GXColor color) {
    FoxFuse_Vertex(x0, y0, z, color);
    FoxFuse_Vertex(x1, y0, z, color);
    FoxFuse_Vertex(x1, y1, z, color);
    FoxFuse_Vertex(x0, y1, z, color);
}

/* The three windows, as frames of the charge. */
static int FoxFuse_SegmentStart(int i) { return i == 0 ? 0 : i == 1 ? FUSE_FIRE_START : FUSE_FIRE_END; }
static int FoxFuse_SegmentEnd(int i) { return i == 0 ? FUSE_FIRE_START : i == 1 ? FUSE_FIRE_END : FUSE_FRAMES; }

/* The backing for the whole charge, the unburnt part of each window in its
 * color, then the spark: one batch of quads, on frame (FoxFuse_Frame) of ft's
 * charge. */
static void FoxFuse_Draw(FighterData *ft, int frame) {
    float left = ft->phys.pos.X - FUSE_FRAMES * FUSE_UNIT / 2;
    float y = ft->phys.pos.Y + FUSE_LIFT, z = ft->phys.pos.Z;
    int lit = 0;
    for (int i = 0; i < 3; ++i) lit += frame < FoxFuse_SegmentEnd(i);
    FUSE_BEGIN((3 + lit + 1) * 4);
    for (int i = 0; i < 3; ++i) {
        float half = (i == 1 ? FUSE_FIRE_HALF : FUSE_SAFE_HALF) + FUSE_PAD;
        float x0 = left + FoxFuse_SegmentStart(i) * FUSE_UNIT - (i == 0 ? FUSE_PAD : 0);
        float x1 = left + FoxFuse_SegmentEnd(i) * FUSE_UNIT + (i == 2 ? FUSE_PAD : 0);
        FoxFuse_Quad(x0, y - half, x1, y + half, z, fuse_backing);
    }
    for (int i = 0; i < 3; ++i) {
        if (frame >= FoxFuse_SegmentEnd(i)) continue;
        int from = frame > FoxFuse_SegmentStart(i) ? frame : FoxFuse_SegmentStart(i);
        float half = i == 1 ? FUSE_FIRE_HALF : FUSE_SAFE_HALF;
        FoxFuse_Quad(left + from * FUSE_UNIT, y - half, left + FoxFuse_SegmentEnd(i) * FUSE_UNIT, y + half, z,
                     i == 1 ? fuse_fire_color : fuse_safe_color);
    }
    float x = left + frame * FUSE_UNIT;
    FoxFuse_Quad(x - FUSE_SPARK_HALF_W, y - FUSE_SPARK_HALF_H, x + FUSE_SPARK_HALF_W, y + FUSE_SPARK_HALF_H, z,
                 fuse_spark);
}

/* The invincibility fuse, one batch: its backing, what's left of it, and its
 * spark. frame is FoxFuse_Frame's, -1 without a recovery.
 *
 * By itself it's centered over the character and burns to its right end.
 * During a recovery it starts at the recovery fuse's spark instead, so its end
 * is over the frame of the move they can be hit again on.
 *
 * With more than INV_FRAMES left, only the spark crosses it and it stays full:
 * there's another pass after this one. */
static void InvFuse_Draw(FighterData *ft, InvFuse inv, int frame) {
    int more = inv.left > INV_FRAMES;
    int pass = (inv.left - 1) % INV_FRAMES + 1; /* What's left of this pass. */
    float x = ft->phys.pos.X, y = ft->phys.pos.Y + INV_LIFT, z = ft->phys.pos.Z;
    float start = x - inv.width * FUSE_UNIT / 2, end = x + inv.width * FUSE_UNIT / 2;
    if (frame >= 0) {
        start = x - FUSE_FRAMES * FUSE_UNIT / 2 + frame * FUSE_UNIT;
        end = start + (more ? INV_FRAMES : pass) * FUSE_UNIT;
    }
    float spark = end - pass * FUSE_UNIT;
    FUSE_BEGIN(INV_MAX_VERTICES);
    FoxFuse_Quad(start - FUSE_PAD, y - FUSE_SAFE_HALF - FUSE_PAD, end + FUSE_PAD, y + FUSE_SAFE_HALF + FUSE_PAD, z,
                 fuse_backing);
    FoxFuse_Quad(more ? start : spark, y - FUSE_SAFE_HALF, end, y + FUSE_SAFE_HALF, z, fuse_invulnerable_color);
    FoxFuse_Quad(spark - FUSE_SPARK_HALF_W, y - INV_SPARK_HALF_H, spark + FUSE_SPARK_HALF_W, y + INV_SPARK_HALF_H, z,
                 fuse_spark);
}
#endif
#endif
