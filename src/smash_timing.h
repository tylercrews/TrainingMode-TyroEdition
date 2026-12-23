#ifndef TM_SMASH_TIMING_H
#define TM_SMASH_TIMING_H
/* Smash Attack Timing (T14): when a smash attack hits, and how long you have
 * to punish it. It's Recovery Punish Timing's tint and fuse
 * (recovery_punish.h) for smash attacks: green while they can be hit, magenta
 * while a hitbox is out, cyan while they can't be hit, and a fuse over them
 * that ends on the first frame they can act.
 *
 * Training Mode's global setting (TM_FLAG_SMASH_TIMING: the tint in
 * action_cues_game.c's Cue_Draw, the fuse in recovery_punish_game.c) and the
 * Smash Attack Timing Gecko code (slippi-gecko-codes/smash-attack-timing) both
 * include this. Every fighter in the match, humans' and CPUs'.
 *
 * It only reads the fighter's state and animation frame. Charging holds the
 * animation still, so the fuse waits too, and so does hitlag.
 *
 * Define FUSE_BEGIN(count) and GrColl_RaycastMultiple as recovery_punish.h
 * says. */
#include "recovery_punish.h"

/* A smash attack's state: its frames, up to the first it can act on, and its
 * hits, start to end - 1, the unused ones empty. Animation frames are move
 * frames, since a smash runs its first one as it starts. Gaps under
 * RECOVERY_GAP frames are part of a hit, as in recovery_punish.h. */
#define SMASH_HITS 3
typedef struct SmashMove { u16 state; u8 kind, frames, hits[SMASH_HITS][2]; } SmashMove;
#define SMASH_FORWARD 60 /* AttackS4S */
#define SMASH_FORWARD_FIRST 58 /* AttackS4Hi, HiS, S, LwS and Lw: the aimed ones time the same. */
#define SMASH_FORWARD_LAST 62
/* 60, 63 and 64 are everyone's forward, up and down smash. Past 340 they're a
 * character's own: Ness's bat, then his yo-yos, each with a state for charging
 * and one for letting go, which carry on from its frame. The yo-yo hits while
 * it charges. Peach's club, pan and racket, Mr. Game & Watch's torch, and the
 * Links' second swing. */
static const SmashMove smash_moves[] = {
    /* scripts/smash_timing.py --write */
    {60, FTKIND_MARIO, 42, {{12, 17}}},
    {63, FTKIND_MARIO, 40, {{9, 12}}},
    {64, FTKIND_MARIO, 38, {{5, 7}, {14, 15}}},
    {60, FTKIND_FOX, 40, {{12, 23}}},
    {63, FTKIND_FOX, 42, {{7, 18}}},
    {64, FTKIND_FOX, 46, {{6, 11}}},
    {60, FTKIND_FALCON, 60, {{18, 22}}},
    {63, FTKIND_FALCON, 40, {{21, 23}, {27, 29}}},
    {64, FTKIND_FALCON, 45, {{19, 23}, {29, 33}}},
    {60, FTKIND_DK, 55, {{22, 24}}},
    {63, FTKIND_DK, 54, {{14, 17}}},
    {64, FTKIND_DK, 56, {{10, 14}}},
    {60, FTKIND_KIRBY, 50, {{13, 22}}},
    {63, FTKIND_KIRBY, 50, {{13, 24}}},
    {64, FTKIND_KIRBY, 50, {{7, 23}}},
    {60, FTKIND_BOWSER, 66, {{29, 34}}},
    {63, FTKIND_BOWSER, 53, {{16, 22}, {30, 31}}},
    {64, FTKIND_BOWSER, 68, {{14, 33}}},
    {60, FTKIND_LINK, 50, {{15, 19}}},
    {63, FTKIND_LINK, 52, {{11, 16}, {26, 29}, {41, 44}}},
    {64, FTKIND_LINK, 42, {{9, 12}, {21, 24}}},
    {341, FTKIND_LINK, 50, {{10, 14}}},
    {60, FTKIND_SHEIK, 46, {{12, 13}, {27, 30}}},
    {63, FTKIND_SHEIK, 40, {{12, 17}}},
    {64, FTKIND_SHEIK, 46, {{5, 10}, {16, 25}}},
    {341, FTKIND_NESS, 50, {{16, 18}}},
    {342, FTKIND_NESS, 49, {{12, 32}}},
    {343, FTKIND_NESS, 49, {{12, 32}}},
    {344, FTKIND_NESS, 49, {{12, 32}}},
    {345, FTKIND_NESS, 59, {{12, 32}}},
    {346, FTKIND_NESS, 59, {{12, 32}}},
    {347, FTKIND_NESS, 59, {{12, 32}}},
    {349, FTKIND_PEACH, 40, {{15, 19}}},
    {350, FTKIND_PEACH, 40, {{15, 19}}},
    {351, FTKIND_PEACH, 40, {{15, 19}}},
    {63, FTKIND_PEACH, 45, {{13, 23}}},
    {64, FTKIND_PEACH, 40, {{5, 23}}},
    {60, FTKIND_POPO, 47, {{13, 15}}},
    {63, FTKIND_POPO, 44, {{14, 19}}},
    {64, FTKIND_POPO, 36, {{6, 12}}},
    {60, FTKIND_NANA, 47, {{13, 15}}},
    {63, FTKIND_NANA, 44, {{14, 19}}},
    {64, FTKIND_NANA, 36, {{6, 12}}},
    {60, FTKIND_PIKACHU, 50, {{16, 24}}},
    {63, FTKIND_PIKACHU, 41, {{8, 18}}},
    {64, FTKIND_PIKACHU, 51, {{7, 26}}},
    {60, FTKIND_SAMUS, 44, {{10, 14}}},
    {63, FTKIND_SAMUS, 58, {{12, 30}}},
    {64, FTKIND_SAMUS, 45, {{6, 9}, {14, 17}}},
    {60, FTKIND_YOSHI, 44, {{14, 17}}},
    {63, FTKIND_YOSHI, 40, {{11, 16}}},
    {64, FTKIND_YOSHI, 50, {{6, 9}, {21, 23}}},
    {60, FTKIND_JIGGLYPUFF, 45, {{12, 21}}},
    {63, FTKIND_JIGGLYPUFF, 45, {{7, 11}}},
    {64, FTKIND_JIGGLYPUFF, 48, {{9, 11}}},
    {60, FTKIND_MEWTWO, 52, {{18, 20}}},
    {63, FTKIND_MEWTWO, 70, {{9, 35}}},
    {64, FTKIND_MEWTWO, 38, {{20, 22}}},
    {60, FTKIND_LUIGI, 42, {{12, 14}}},
    {63, FTKIND_LUIGI, 40, {{9, 12}}},
    {64, FTKIND_LUIGI, 38, {{5, 7}, {14, 16}}},
    {60, FTKIND_MARTH, 48, {{10, 14}}},
    {63, FTKIND_MARTH, 46, {{13, 17}}},
    {64, FTKIND_MARTH, 62, {{5, 8}, {20, 23}}},
    {60, FTKIND_ZELDA, 40, {{16, 25}}},
    {63, FTKIND_ZELDA, 51, {{5, 16}, {24, 35}}},
    {64, FTKIND_ZELDA, 32, {{4, 8}, {13, 17}}},
    {60, FTKIND_YOUNGLINK, 50, {{15, 18}}},
    {63, FTKIND_YOUNGLINK, 52, {{11, 15}, {26, 29}, {40, 45}}},
    {64, FTKIND_YOUNGLINK, 42, {{9, 12}, {21, 24}}},
    {341, FTKIND_YOUNGLINK, 40, {{10, 14}}},
    {60, FTKIND_DRMARIO, 42, {{12, 17}}},
    {63, FTKIND_DRMARIO, 40, {{9, 12}}},
    {64, FTKIND_DRMARIO, 38, {{5, 7}, {14, 16}}},
    {60, FTKIND_FALCO, 40, {{12, 22}}},
    {63, FTKIND_FALCO, 44, {{7, 16}}},
    {64, FTKIND_FALCO, 46, {{6, 11}}},
    {60, FTKIND_PICHU, 50, {{16, 34}}},
    {63, FTKIND_PICHU, 41, {{9, 12}}},
    {64, FTKIND_PICHU, 51, {{7, 14}}},
    {346, FTKIND_GAW, 42, {{13, 34}}},
    {63, FTKIND_GAW, 40, {{24, 29}}},
    {64, FTKIND_GAW, 35, {{15, 20}}},
    {60, FTKIND_GANONDORF, 60, {{20, 25}}},
    {63, FTKIND_GANONDORF, 40, {{21, 30}}},
    {64, FTKIND_GANONDORF, 47, {{19, 23}, {29, 33}}},
    {60, FTKIND_ROY, 54, {{12, 15}}},
    {63, FTKIND_ROY, 46, {{15, 25}}},
    {64, FTKIND_ROY, 72, {{6, 9}, {23, 26}}},
    /* end */
};

/* The smash attack a fighter's in and its frame, or no move, as Recovery_Now
 * has it. storage is the caller's, and has to outlive the result. Past its
 * last frame they can act, so there's nothing to show. */
static inline RecoveryNow Smash_Now(FighterData *ft, RecoveryMove *storage) {
    RecoveryNow none = {0, 0};
    if (ft->flags.dead || ft->flags.sleep || ft->flags.invisible) return none;
    int state = ft->state_id;
    if (state >= SMASH_FORWARD_FIRST && state <= SMASH_FORWARD_LAST) state = SMASH_FORWARD;
    for (unsigned i = 0; i < countof(smash_moves); ++i) {
        const SmashMove *row = &smash_moves[i];
        if (row->state != state || row->kind != ft->kind) continue;
        float frame = ft->state.frame;
        if (!(frame >= 0 && frame < row->frames)) return none;
        storage->frames = row->frames;
        for (int j = 0; j < RECOVERY_WINDOWS; ++j) {
            RecoveryWindow window = {0, 0, RECOVERY_HIT};
            if (j < SMASH_HITS) { window.start = row->hits[j][0]; window.end = row->hits[j][1]; }
            storage->windows[j] = window;
        }
        return (RecoveryNow){storage, (int)frame};
    }
    return none;
}
#endif
