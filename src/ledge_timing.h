#ifndef TM_LEDGE_TIMING_H
#define TM_LEDGE_TIMING_H
/* The ledge options' timing (T14): how long a getup, getup attack, roll or
 * jump from the ledge lasts, when it can't be hit and when the attack hits.
 * It's part of Recovery Punish Timing (recovery_punish.h), with the same tint
 * and fuse: cyan while they can't be hit, magenta while the attack would hit
 * you, green while they can be hit, and a fuse that ends on the first frame
 * they can act.
 *
 * Training Mode (action_cues_game.c's Cue_Draw and recovery_punish_game.c) and
 * the Recovery Punish Timing and Timing Fuses Only Gecko codes all include
 * this. The hit messages in recovery_readout.h read recovery_punish.h alone.
 *
 * It only reads the fighter's state and animation frame. Define FUSE_BEGIN(count)
 * and GrColl_RaycastMultiple as recovery_punish.h says. */
#include "recovery_punish.h"

/* A ledge option: its frames, up to the first they can act on, the first one
 * they can be hit on, and its hit, start to end - 1, or 0 and 0. Animation
 * frames are its own, since each state runs its first one as it starts.
 *
 * Nothing cancels them (their IASA callbacks are empty), so each lasts as long
 * as its animation. A jump is two states: getting off the ledge, which can't be
 * hit, then the rise, which can, up to the fall they can act in. The second
 * also runs its first frame as it starts, so its frame 1 is the option's first
 * open one. */
typedef struct LedgeMove { u8 frames, open, hit, hit_end; } LedgeMove;
enum {
    LEDGE_GETUP_SLOW, LEDGE_GETUP, LEDGE_ATTACK_SLOW, LEDGE_ATTACK, LEDGE_ROLL_SLOW, LEDGE_ROLL,
    LEDGE_JUMP_SLOW, LEDGE_JUMP, /* The slow ones are from 100% (PlCo 0x488). */
    LEDGE_OPTIONS,
};
#define LEDGE_FIRST 254 /* CliffClimbSlow, then Quick, CliffAttack's two and CliffEscape's two, */
#define LEDGE_JUMP_FIRST 260 /* CliffJumpSlow1 and 2, */
#define LEDGE_LAST 263 /* and CliffJumpQuick1 and 2. */
/* By fighter kind. */
static const LedgeMove ledge_moves[][LEDGE_OPTIONS] = {
    /* scripts/ledge_timing.py --write */
    [FTKIND_MARIO] = {{60, 56}, {35, 31}, {70, 37, 40, 45}, {56, 21, 24, 37}, {80, 57}, {50, 28}, {49, 20}, {39, 16}},
    [FTKIND_FOX] = {{60, 56}, {35, 31}, {70, 54, 57, 60}, {55, 22, 25, 35}, {80, 63}, {50, 35}, {52, 20}, {52, 15}},
    [FTKIND_FALCON] = {{59, 50}, {33, 23}, {69, 34, 37, 41}, {55, 21, 24, 30}, {79, 55}, {49, 25}, {54, 19}, {44, 12}},
    [FTKIND_DK] = {{60, 56}, {35, 31}, {70, 34, 37, 50}, {55, 6, 9, 17}, {80, 62}, {50, 35}, {38, 23}, {28, 12}},
    [FTKIND_KIRBY] = {{60, 56}, {34, 31}, {70, 40, 43, 60}, {56, 16, 19, 24}, {80, 54}, {50, 29}, {48, 18}, {38, 15}},
    [FTKIND_BOWSER] = {{60, 56}, {33, 31}, {70, 41, 44, 49}, {55, 35, 7, 35}, {80, 60}, {50, 34}, {48, 18}, {38, 4}},
    [FTKIND_LINK] = {{60, 56}, {33, 31}, {70, 47, 50, 56}, {56, 24, 27, 30}, {80, 57}, {49, 39}, {58, 22}, {43, 16}},
    [FTKIND_SHEIK] = {{60, 56}, {35, 31}, {70, 54, 57, 60}, {55, 22, 25, 35}, {80, 72}, {50, 40}, {58, 20}, {58, 15}},
    [FTKIND_NESS] = {{60, 56}, {35, 31}, {70, 37, 39, 42}, {56, 21, 24, 37}, {80, 57}, {50, 28}, {48, 19}, {38, 15}},
    [FTKIND_PEACH] = {{60, 56}, {33, 31}, {70, 41, 44, 48}, {55, 7, 10, 15}, {80, 65}, {51, 40}, {49, 21}, {39, 11}},
    [FTKIND_POPO] = {{60, 56}, {35, 31}, {70, 36, 39, 43}, {55, 24, 27, 31}, {80, 57}, {50, 28}, {48, 20}, {39, 16}},
    [FTKIND_NANA] = {{60, 56}, {35, 31}, {70, 36, 39, 43}, {55, 24, 27, 31}, {80, 57}, {50, 28}, {48, 20}, {39, 16}},
    [FTKIND_PIKACHU] = {{60, 56}, {33, 31}, {70, 51, 54, 60}, {54, 19, 22, 25}, {80, 71}, {50, 25}, {54, 27}, {43, 16}},
    [FTKIND_SAMUS] = {{59, 56}, {33, 31}, {69, 35, 38, 41}, {55, 21, 24, 28}, {79, 68}, {49, 37}, {55, 20}, {44, 12}},
    [FTKIND_YOSHI] = {{60, 56}, {34, 31}, {70, 30, 33, 38}, {56, 16, 19, 24}, {80, 70}, {50, 24}, {48, 26}, {38, 14}},
    [FTKIND_JIGGLYPUFF] = {{60, 56}, {34, 31}, {70, 40, 43, 60}, {56, 16, 19, 24}, {80, 54}, {50, 29}, {48, 18}, {39, 15}},
    [FTKIND_MEWTWO] = {{60, 56}, {34, 31}, {70, 47, 50, 53}, {56, 23, 26, 31}, {80, 75}, {50, 28}, {68, 22}, {53, 16}},
    [FTKIND_LUIGI] = {{60, 56}, {35, 31}, {70, 37, 40, 45}, {56, 21, 24, 37}, {80, 57}, {50, 28}, {49, 20}, {39, 16}},
    [FTKIND_MARTH] = {{59, 56}, {33, 31}, {69, 35, 38, 42}, {55, 21, 24, 28}, {79, 57}, {49, 39}, {58, 19}, {51, 12}},
    [FTKIND_ZELDA] = {{60, 56}, {33, 31}, {70, 31, 34, 40}, {54, 24, 27, 31}, {80, 65}, {51, 40}, {49, 21}, {39, 11}},
    [FTKIND_YOUNGLINK] = {{60, 56}, {33, 31}, {70, 47, 50, 56}, {56, 24, 27, 30}, {80, 57}, {49, 39}, {58, 22}, {43, 16}},
    [FTKIND_DRMARIO] = {{60, 56}, {35, 31}, {70, 37, 40, 45}, {56, 21, 24, 37}, {80, 57}, {50, 28}, {49, 20}, {39, 16}},
    [FTKIND_FALCO] = {{60, 56}, {35, 31}, {70, 54, 57, 60}, {55, 22, 25, 35}, {80, 63}, {50, 35}, {58, 20}, {58, 15}},
    [FTKIND_PICHU] = {{60, 56}, {33, 31}, {70, 51, 54, 60}, {54, 19, 22, 25}, {80, 71}, {50, 25}, {54, 27}, {43, 16}},
    [FTKIND_GAW] = {{60, 56}, {35, 31}, {70, 54, 55, 60}, {56, 40, 42, 48}, {80, 57}, {50, 28}, {48, 18}, {38, 13}},
    [FTKIND_GANONDORF] = {{59, 50}, {34, 23}, {69, 34, 37, 41}, {55, 21, 24, 30}, {79, 55}, {49, 25}, {54, 19}, {44, 12}},
    [FTKIND_ROY] = {{59, 56}, {33, 31}, {69, 35, 38, 42}, {55, 21, 24, 28}, {79, 57}, {49, 39}, {58, 19}, {51, 12}},
    /* end */
};

/* The ledge option a fighter's in and its frame, or no move, as Recovery_Now
 * has it. storage is the caller's, and has to outlive the result. */
static inline RecoveryNow Ledge_Now(FighterData *ft, RecoveryMove *storage) {
    RecoveryNow none = {0, 0};
    int option = ft->state_id - LEDGE_FIRST, second = 0;
    if (ft->flags.dead || ft->flags.sleep || ft->flags.invisible) return none;
    if (option < 0 || ft->state_id > LEDGE_LAST || (unsigned)ft->kind >= countof(ledge_moves)) return none;
    if (ft->state_id >= LEDGE_JUMP_FIRST) {
        second = option & 1;
        option = LEDGE_JUMP_SLOW + (ft->state_id - LEDGE_JUMP_FIRST) / 2;
    }
    const LedgeMove *row = &ledge_moves[ft->kind][option];
    float frame = ft->state.frame;
    if (second) frame += row->open - 1;
    if (!(frame >= 0 && frame < row->frames)) return none;
    storage->frames = row->frames;
    for (int i = 0; i < RECOVERY_WINDOWS; ++i) storage->windows[i] = (RecoveryWindow){0, 0, RECOVERY_SAFE};
    /* Bowser's attack hits before he can be hit. Hitting back wins. */
    int open = row->hit_end && row->hit < row->open ? row->hit : row->open;
    storage->windows[0] = (RecoveryWindow){0, open, RECOVERY_INVULNERABLE};
    storage->windows[1] = (RecoveryWindow){row->hit, row->hit_end, RECOVERY_HIT};
    return (RecoveryNow){storage, (int)frame};
}
#endif
