#ifndef TM_THROW_TIMING_H
#define TM_THROW_TIMING_H
/* The throws' timing (T14): a fuse for whoever's throwing, from the throw's
 * first frame to the first one they can act on. Cyan is its 8 invincible
 * frames, magenta is while the throw has a hitbox of its own out (it can hit
 * anyone who isn't being thrown), and green is the rest, when they can be hit.
 * It's part of Recovery Punish Timing (recovery_punish.h) and its Gecko codes,
 * as a fuse alone: a throw isn't a recovery, so it has no tint.
 *
 * How long a throw lasts goes by the weight of whoever's thrown: it plays at
 * 100 / their weight (Throw_DetermineSpeedFromWeight, 800DD4B0), so a heavier
 * one takes longer. Percent isn't in it. The speed's in the thrower's state, so
 * this needs nothing from who's thrown, and a throw with a set speed is right
 * too. The invincibility isn't part of the animation, so it's always 8.
 *
 * Define FUSE_BEGIN(count) and GrColl_RaycastMultiple as recovery_punish.h says. */
#include "recovery_punish.h"

/* A throw: its animation's frames, and its hits, start to end - 1. */
#define THROW_HITS 5
typedef struct ThrowMove { u8 frames, hits[THROW_HITS][2]; } ThrowMove;
/* By fighter kind, forward, back, up and down. */
static const ThrowMove throw_moves[][4] = {
    /* scripts/throw_timing.py --write */
    [FTKIND_MARIO] = {{28}, {67}, {40}, {40}},
    [FTKIND_FOX] = {{34, {{10, 11}}}, {39}, {39}, {44}},
    [FTKIND_FALCON] = {{40, {{11, 18}}}, {50, {{12, 20}}}, {44, {{11, 29}}}, {40}},
    [FTKIND_DK] = {{20}, {40}, {44}, {60}},
    [FTKIND_KIRBY] = {{62}, {50}, {80}, {88, {{56, 57}}}},
    [FTKIND_BOWSER] = {{60}, {40}, {70, {{20, 52}}}, {85, {{47, 48}}}},
    [FTKIND_LINK] = {{40, {{12, 16}}}, {40, {{11, 16}}}, {50, {{26, 27}}}, {50, {{22, 24}}}},
    [FTKIND_SHEIK] = {{48, {{20, 24}}}, {48, {{15, 20}}}, {58, {{19, 23}}}, {58, {{31, 36}}}},
    [FTKIND_NESS] = {{53}, {53}, {56}, {50, {{10, 30}}}},
    [FTKIND_PEACH] = {{34, {{14, 15}}}, {50, {{20, 21}}}, {50, {{20, 25}}}, {65}},
    [FTKIND_POPO] = {{50, {{24, 28}}}, {40}, {60, {{25, 31}}}, {50}},
    [FTKIND_NANA] = {{50, {{24, 28}}}, {40}, {60, {{25, 31}}}, {50}},
    [FTKIND_PIKACHU] = {{44, {{10, 26}}}, {50}, {44, {{14, 20}}}, {48, {{12, 20}}}},
    [FTKIND_SAMUS] = {{42}, {42}, {42}, {42}},
    [FTKIND_YOSHI] = {{40}, {44}, {44}, {44}},
    [FTKIND_JIGGLYPUFF] = {{36, {{10, 11}}}, {50}, {42}, {85, {{10, 13}, {23, 26}, {36, 39}, {49, 52}, {62, 63}}}},
    [FTKIND_MEWTWO] = {{75}, {50}, {70}, {50, {{15, 25}}}},
    [FTKIND_LUIGI] = {{28}, {67}, {40}, {40}},
    [FTKIND_MARTH] = {{32}, {45}, {45}, {43}},
    [FTKIND_ZELDA] = {{50}, {50}, {50}, {65, {{24, 26}, {30, 32}, {36, 38}, {42, 44}}}},
    [FTKIND_YOUNGLINK] = {{40, {{12, 16}}}, {40, {{11, 16}}}, {50, {{26, 27}}}, {50, {{22, 24}}}},
    [FTKIND_DRMARIO] = {{28}, {67}, {40}, {40}},
    [FTKIND_FALCO] = {{34, {{10, 11}}}, {39}, {39}, {44}},
    [FTKIND_PICHU] = {{44, {{10, 26}}}, {50}, {44, {{14, 20}}}, {48, {{12, 20}}}},
    [FTKIND_GAW] = {{70}, {70}, {70}, {70}},
    [FTKIND_GANONDORF] = {{40, {{11, 18}}}, {50, {{12, 20}}}, {44, {{11, 29}}}, {40}},
    [FTKIND_ROY] = {{32}, {45}, {45}, {43}},
    /* end */
};

/* How many of the animation's steps come before a point in it, which is also the
 * throw's frame that reaches it. The game runs the first step as the throw starts,
 * so frame n is n + 1 steps in, added up in floats as the game does. */
static inline int Throw_Steps(float rate, float point) {
    int steps = 0;
    for (float at = rate; at < point; at += rate) ++steps;
    return steps;
}
/* The throw's fuse and its frame, or no move, as Recovery_Now has it. storage is
 * the caller's, and has to outlive the result. Kirby's out of sight for a few
 * frames of his, which RECOVERY_SHOW_VANISHED covers as it does Sheik's. */
static inline RecoveryNow Throw_Now(FighterData *ft, RecoveryMove *storage) {
    RecoveryNow none = {0, 0};
    float rate = ft->state.rate;
    if (ft->flags.dead || ft->flags.sleep || !(rate > .1f)) return none;
#ifndef RECOVERY_SHOW_VANISHED
    if (ft->flags.invisible) return none;
#endif
    if (ft->state_id < INV_THROW_FIRST || ft->state_id > INV_THROW_LAST || (unsigned)ft->kind >= countof(throw_moves)) return none;
    const ThrowMove *row = &throw_moves[ft->kind][ft->state_id - INV_THROW_FIRST];
    int frames = Throw_Steps(rate, row->frames), now = Throw_Steps(rate, ft->state.frame - rate / 2);
    if (now >= frames) return none;
    storage->frames = frames;
    for (int i = 0; i < RECOVERY_WINDOWS; ++i) storage->windows[i] = (RecoveryWindow){0, 0, RECOVERY_SAFE};
    storage->windows[0] = (RecoveryWindow){0, INV_THROW_FRAMES < frames ? INV_THROW_FRAMES : frames, RECOVERY_INVULNERABLE};
    /* A short hit can fall between two steps of a fast throw, and then it never comes out. */
    int invincible = storage->windows[0].end;
    for (int i = 0, used = 1; i < THROW_HITS; ++i) {
        int start = Throw_Steps(rate, row->hits[i][0]), end = Throw_Steps(rate, row->hits[i][1]);
        if (end <= start) continue;
        /* On a light enough character the first hit's out while they're still invincible. Hitting wins. */
        if (used == 1 && start < invincible) storage->windows[0].end = start;
        storage->windows[used++] = (RecoveryWindow){start, end, RECOVERY_HIT};
        if (used == 2 && end < invincible && !row->hits[THROW_HITS - 1][1])
            storage->windows[used++] = (RecoveryWindow){end, invincible, RECOVERY_INVULNERABLE};
    }
    return (RecoveryNow){storage, now};
}
#endif
