#ifndef AIRDODGE_LEDGE_H
#define AIRDODGE_LEDGE_H

/* Air Dodge Ledge Lines: how high over a ledge your feet have to be when you air
 * dodge to still grab it, with and without fast falling as soon as you can, and
 * how far out from it that holds. The Slippi Gecko code
 * (slippi-gecko-codes/airdodge-ledge-lines) draws them; a Tyro event can include
 * this too. All static inline, so each user gets its own copy.
 * scripts/airdodge_ledge_lines.py works out the same numbers from the ISO.
 *
 * - The air dodge (ftCo_EscapeAir) sets your speed to escapeair_vel (PlCo 0x338,
 *   3.1) along the stick, or 0 for a neutral one, and keeps
 *   escapeair_veldecaymult (0x33C, 0.9) of it every frame, with no gravity, until
 *   its script sets command variable 0 (frame 30, or Peach's and Zelda's 20th).
 *   From that frame it falls and drifts like Fall (ft_80084DB0), fast fall
 *   included.
 * - It never grabs a ledge: its collision only lands (ft_80082C74). On the frame
 *   its animation ends (frame 50, 49 or 40: the animation's length), you're in
 *   the helpless fall (ftCo_FallSpecial), whose collision does grab.
 * - That first check sweeps the ledge-grab box over the frame's drop
 *   (mpColl_80044164), from where the air dodge's last frame left you. So it
 *   still grabs if the top of the box (cliffgrab_y_offset + cliffgrab_height / 2
 *   over your feet) was at or over the ledge then. You have to face the ledge.
 * - A level air dodge (neutral, or straight toward or away from the stage)
 *   doesn't move you up or down until gravity comes back, so the line is how far
 *   the air dodge's gravity frames drop you, less the box's top.
 * - Fast fall needs you moving down (ftCommon_CheckFallFast), so the soonest is
 *   the frame after gravity comes back: the fast-fall line drops one frame of
 *   gravity, then fast falls. The grab needs the stick less than 0.66 down
 *   (PlCo 0x480, ftCliffCommon_80081298), so let go of down after the tap; the
 *   fast fall keeps going.
 * - Reach: an air dodge straight toward the stage, holding toward it after,
 *   carries you this far by that first check (its own frame's drift included,
 *   since the box sweeps it), and the box reaches cliffgrab_width past the side of
 *   your ECB. The ECB isn't counted, so the lines stop a little short.
 * Everything is in single precision, step by step, like the game. */

/* The frame gravity comes back on, and the frame the helpless fall starts on
 * (the animation's length), from each character's EscapeAir in the ISO. Nana
 * and the bosses have none: only a port's main fighter gets lines. */
typedef struct AirDodgeFrames {
    unsigned char gravity, end;
} AirDodgeFrames;

static const AirDodgeFrames AirDodge_Frames[] = {
    [FTKIND_MARIO] = { 30, 49 },     [FTKIND_FOX] = { 30, 50 },     [FTKIND_FALCON] = { 30, 50 },
    [FTKIND_DK] = { 30, 50 },        [FTKIND_KIRBY] = { 30, 50 },   [FTKIND_BOWSER] = { 30, 50 },
    [FTKIND_LINK] = { 30, 50 },      [FTKIND_SHEIK] = { 30, 50 },   [FTKIND_NESS] = { 30, 49 },
    [FTKIND_PEACH] = { 20, 50 },     [FTKIND_POPO] = { 30, 49 },    [FTKIND_PIKACHU] = { 30, 50 },
    [FTKIND_SAMUS] = { 30, 50 },     [FTKIND_YOSHI] = { 30, 50 },   [FTKIND_JIGGLYPUFF] = { 30, 50 },
    [FTKIND_MEWTWO] = { 30, 40 },    [FTKIND_LUIGI] = { 30, 49 },   [FTKIND_MARTH] = { 30, 50 },
    [FTKIND_ZELDA] = { 20, 50 },     [FTKIND_YOUNGLINK] = { 30, 50 }, [FTKIND_DRMARIO] = { 30, 49 },
    [FTKIND_FALCO] = { 30, 50 },     [FTKIND_PICHU] = { 30, 50 },   [FTKIND_GAW] = { 30, 50 },
    [FTKIND_GANONDORF] = { 30, 50 }, [FTKIND_ROY] = { 30, 50 },
};

static inline int AirDodge_GetFrames(int kind, AirDodgeFrames *frames) {
    if (kind < 0 || kind >= (int)(sizeof(AirDodge_Frames) / sizeof(AirDodge_Frames[0]))) return 0;
    *frames = AirDodge_Frames[kind];
    return frames->end != 0;
}

/* The lines, relative to the ledge: rise is how far over it your feet have to be
 * (under it when negative), and reach how far out from it. */
typedef struct AirDodgeLedge {
    float rise, fast_fall_rise, reach;
} AirDodgeLedge;

/* One frame of holding the stick all the way toward the stage
 * (ftCommon_CalcSelfAccel_AccelToVelClampedFrom, which the air dodge's falling
 * frames and the helpless fall both use), for a speed toward it of vel >= 0. */
static inline float AirDodge_Drift(float vel, float accel, float max, float friction, float limit) {
    if (vel + accel > max) {
        accel = -friction;
        if (vel + accel < max) accel = max - vel;
        if (vel + accel > limit) accel = limit - vel;
    }
    return vel + accel;
}

static inline float AirDodge_Fall(float vel, float gravity, float terminal) {
    vel -= gravity;
    return vel < -terminal ? -terminal : vel;
}

static inline AirDodgeLedge AirDodgeLedge_Compute(FighterData *ft, float speed, float decay,
                                                  AirDodgeFrames frames) {
    float gravity = ft->attr.gravity, terminal = ft->attr.terminal_velocity;
    float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base;
    float max = ft->attr.aerial_drift_max, friction = ft->attr.aerial_friction;
    float limit = ft->attr.horizontal_air_mobility_constant;
    CollData *coll = &ft->coll_data;
    float x = 0, vx = speed, y = 0, vy = 0, fast_y = 0, fast_vy = 0;
    for (int frame = 1; frame < frames.end; ++frame) {
        if (frame < frames.gravity) {
            vx *= decay;
        } else {
            vy = AirDodge_Fall(vy, gravity, terminal);
            fast_vy = fast_vy < 0 ? -ft->attr.fastfall_velocity : AirDodge_Fall(fast_vy, gravity, terminal);
            vx = AirDodge_Drift(vx, accel, max, friction, limit);
        }
        x += vx;
        y += vy;
        fast_y += fast_vy;
    }
    // The helpless fall's first frame drifts too, and the box sweeps that.
    x += AirDodge_Drift(vx, accel, max, friction, limit);
    float top = coll->cliffgrab_y_offset + coll->cliffgrab_height * 0.5f;
    return (AirDodgeLedge) { -y - top, -fast_y - top, x + coll->cliffgrab_width };
}

// Dots along each line, about this far apart, with one on the ledge's x and one
// at the reach.
#define AIRDODGE_DOT_SPACING 5.0f

static inline int AirDodge_DotGaps(float reach) {
    int gaps = (int)(reach / AIRDODGE_DOT_SPACING);
    if (gaps * AIRDODGE_DOT_SPACING < reach) ++gaps;
    return gaps < 1 ? 1 : gaps;
}

#endif
