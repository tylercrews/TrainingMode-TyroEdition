#include "events.h"
#include "laser_lines.h"
#define FUSE_BEGIN(count) event_vars->GFX_Start(count, (GFX_Params){.shape = GX_QUADS, .no_depth = true})
#define RECOVERY_SHOW_VANISHED
#include "ledge_timing.h" // and recovery_punish.h
#include "throw_timing.h"
#include "smash_timing.h"

/* Global Recovery Punish Timing (T13, recovery_punish.h):
 * TM_FLAG_RECOVERY_PUNISH, an On/Off, Global Overlays & Gameplay's first right
 * row and Edgeguard's row. Every fighter, humans' and CPUs', Nana included: the
 * tint is Cue_Draw's (action_cues_game.c), and this draws the recovery fuse
 * (recovery_punish.h's moves and, T14, ledge_timing.h's getups, attacks, rolls
 * and jumps from the ledge, and throw_timing.h's throws, which have no tint) and
 * the ledge and respawn invincibility's, just above.
 *
 * The fuses are off the character, so they draw behind the fighters and items,
 * from a GObj on LINES_GX_LINK's LINES_GX_PASS (laser_lines.h) made at each
 * match start, with no depth test, so the stage never hides it. The camera
 * calls the link for that pass twice a frame, so it draws on the call with the
 * camera's flag at 0, once, as the Gecko code does. It's read from the
 * fighter as it is every frame, so a savestate load or a fighter swap needs
 * nothing done.
 *
 * Global Smash Attack Timing (T14, smash_timing.h), TM_FLAG_SMASH_TIMING, the
 * row under it, is the same for smash attacks, without the invincibility's
 * fuse. With both on, that one lines up with the smash's too. */

#define PORTS 6
static GOBJ *drawer;

static void RecoveryPunish_GX(GOBJ *gobj, int pass) {
    if (pass != LINES_GX_PASS || FUSE_CameraFlag() != 0) return;
    int recoveries = Settings_Get(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH);
    int smashes = Settings_Get(TM_SETTING_FLAG, TM_FLAG_SMASH_TIMING);
    if (!recoveries && !smashes) return;
    for (int slot = 0; slot < PORTS * 2; ++slot) {
        /* The second is Nana, or the asleep one of Zelda and Sheik, which shows nothing. */
        GOBJ *fighter = Fighter_GetSubcharGObj(slot / 2, slot % 2);
        FighterData *ft = fighter ? fighter->userdata : 0;
        if (!ft) continue;
        RecoveryMove storage;
        RecoveryNow now = {0, 0};
        if (recoveries) now = Recovery_Now(ft);
        if (!now.move && recoveries) now = Ledge_Now(ft, &storage);
        if (!now.move && recoveries) now = Throw_Now(ft, &storage);
        if (!now.move && smashes) now = Smash_Now(ft, &storage);
        if (now.move) RecoveryFuse_Draw(ft, now);
        if (!recoveries) continue;
        InvFuse inv = InvFuse_Left(ft, now);
        if (inv.left > 0) InvFuse_Draw(ft, inv, now);
    }
}
void RecoveryPunish_SceneChange(void) { drawer = 0; /* Native scene cleanup owns the old GObj. */ }
void RecoveryPunish_MatchStart(void) {
    if (drawer) return;
    drawer = GObj_Create(0, 7, 0);
    if (drawer) GObj_AddGXLink(drawer, RecoveryPunish_GX, LINES_GX_LINK, 0);
}
