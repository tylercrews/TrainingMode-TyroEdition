#include "events.h"
#include "laser_lines.h"
#include "kb_trajectory.h"

/* Global Knockback Trajectory (T13, kb_trajectory.h): TM_FLAG_KB_TRAJECTORY,
 * an On/Off. Every fighter's, humans' and CPUs', each port's and Nana: from
 * the end of a hit's hitlag, where its knockback carries it, magenta while it
 * can't act and red after, with an X where a tumble lands in a knockdown, or a
 * circle around a ledge it would grab on the way.
 *
 * The line is off the character, so it draws behind the fighters and items,
 * from a GObj on LINES_GX_LINK's LINES_GX_PASS (laser_lines.h) made at each
 * match start, with no depth test, so the stage never hides it. It's worked
 * out again every frame from the fighter as it is, so it keeps nothing between
 * frames, and a savestate load or a fighter swap needs nothing done. A fighter
 * that's invisible (Techchase Training's Tech Invisibility) shows nothing. */

#define PORTS 6
#define KBT_LINE_WIDTH 18 /* 3 pixels, in sixths. */
#define KBT_LINE_ALPHA 220
static GOBJ *drawer;

static void KBT_Vertex(float x, float y, GXColor color) { GFX_AddVtx(x, y, 0, color); }
/* A palette color at the line's alpha, premultiplied. */
static GXColor KBT_Color(int value) {
    u32 rgba = OSD_PaletteColor(value);
    return (GXColor){(rgba >> 24) * KBT_LINE_ALPHA / 255, (rgba >> 16 & 255) * KBT_LINE_ALPHA / 255,
                     (rgba >> 8 & 255) * KBT_LINE_ALPHA / 255, KBT_LINE_ALPHA};
}
static void KnockbackTrajectory_GX(GOBJ *gobj, int pass) {
    if (pass != LINES_GX_PASS || !Settings_Get(TM_SETTING_FLAG, TM_FLAG_KB_TRAJECTORY)) return;
    GXColor stun = KBT_Color(TM_COLOR_MAGENTA), actionable = KBT_Color(TM_COLOR_RED);
    for (int ply = 0; ply < PORTS; ++ply)
        for (int ms = 0; ms < 2; ++ms) {
            GOBJ *fighter = Fighter_GetSubcharGObj(ply, ms);
            FighterData *ft = fighter ? fighter->userdata : 0;
            if (!ft || (ms && ft->kind != FTKIND_NANA) || ft->flags.invisible) continue;
            KBTPath path;
            if (!KBT_Plan(ft, &path)) continue;
            event_vars->GFX_Start(KBT_Emit(&path, 0, stun, actionable),
                                  (GFX_Params){.shape = GX_LINES, .size = KBT_LINE_WIDTH, .no_depth = true});
            KBT_Emit(&path, KBT_Vertex, stun, actionable);
        }
}
void KnockbackTrajectory_SceneChange(void) { drawer = 0; /* Native scene cleanup owns the old GObj. */ }
void KnockbackTrajectory_MatchStart(void) {
    if (drawer) return;
    drawer = GObj_Create(0, 7, 0);
    if (drawer) GObj_AddGXLink(drawer, KnockbackTrajectory_GX, LINES_GX_LINK, 0);
}
