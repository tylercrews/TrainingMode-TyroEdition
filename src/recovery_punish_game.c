#include "events.h"
#include "laser_lines.h"
#define FUSE_BEGIN(count) event_vars->GFX_Start(count, (GFX_Params){.shape = GX_QUADS, .no_depth = true})
#include "recovery_punish.h"

/* Global Recovery Punish Timing (Beta, T13, recovery_punish.h):
 * TM_FLAG_RECOVERY_PUNISH, an On/Off, Global Overlays & Gameplay's last left
 * row and Edgeguard's row. Every Fox charging his up-B, humans' and CPUs',
 * each port's: the tint is Cue_Draw's (action_cues_game.c), and this draws
 * the fuse over him.
 *
 * The fuse is off the character, so it draws behind the fighters and items,
 * from a GObj on LINES_GX_LINK's LINES_GX_PASS (laser_lines.h) made at each
 * match start, with no depth test, so the stage never hides it. The camera
 * calls the link for that pass twice a frame, so it draws on the call with the
 * camera's flag at 0, once, as the Gecko code does. It's read from the
 * fighter as it is every frame, so a savestate load or a fighter swap needs
 * nothing done. */

#define PORTS 6
static GOBJ *drawer;

static void RecoveryPunish_GX(GOBJ *gobj, int pass) {
    if (pass != LINES_GX_PASS || FUSE_CameraFlag() != 0 || !Settings_Get(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH))
        return;
    for (int ply = 0; ply < PORTS; ++ply) {
        GOBJ *fighter = Fighter_GetSubcharGObj(ply, 0); /* Fox has no partner fighter. */
        FighterData *ft = fighter ? fighter->userdata : 0;
        int frame = ft ? FoxFuse_Frame(ft) : -1;
        if (frame >= 0) FoxFuse_Draw(ft, frame);
    }
}
void RecoveryPunish_SceneChange(void) { drawer = 0; /* Native scene cleanup owns the old GObj. */ }
void RecoveryPunish_MatchStart(void) {
    if (drawer) return;
    drawer = GObj_Create(0, 7, 0);
    if (drawer) GObj_AddGXLink(drawer, RecoveryPunish_GX, LINES_GX_LINK, 0);
}
