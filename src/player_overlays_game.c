#include "events.h"
#include "jump_lines.h"
#include "dj_sweetspot.h"
#include "recovery_spots.h"
#include "edge_cancels.h"
#include "powershield_bubble.h"
#include "edge_cancel_overlay.h"

/* Global Hop Peak Lines (You), Recovery Sweetspots, DJ Sweetspot (You), Powershield Bubble, Edge
 * Cancel Overlay and Double Jump Height (You):
 * Target Practice's and Grabs-ercise's Hop Peak Lines (jump_lines.h) and where
 * to start every recovery from (recovery_spots.h, T14, which was only the up-Bs
 * as Up-B Overlay (You)), for every human player's fighter, in any match on the
 * six legal stages, and since T13 where a double
 * jump grabs each ledge at its peak (dj_sweetspot.h), under every ledge of any
 * stage, and since T14 the powershield events' dotted circle where a powershield would
 * reflect (powershield_bubble.h), on any stage, and Edge Cancel Training's lines for where to land
 * to slide off each edge (edge_cancel_overlay.h), on the legal stages, and Target Practice's and
 * Grabs-ercise's Double Jump Height (jump_lines.h), the Gecko code's line where your next jump in
 * the air peaks, on any stage. "You" is each port the game says is human
 * (Fighter_GetSlotType 0), so in a VS match with two humans both get theirs,
 * as each human gets their own OSDs (Threat Lines (You)'s rule until T13, when
 * it became only the lowest human, so teammates' and opponents' lines split). Each port's active fighter
 * (Fighter_GetGObj follows Zelda and Sheik as they transform; never Nana).
 *
 * They're lines and marks off the character, so they draw behind the fighters
 * and items, as the events' Hop Peak Lines do: from a GObj of their own on
 * LINES_GX_LINK's LINES_GX_PASS (laser_lines.h), made at each match start
 * beside the stage overlays' (PlayerOverlays_MatchStart).
 *
 * Recovery Sweetspots can be for everyone in the match instead, CPUs included.
 * Either way yours are blue and your opponents' red.
 *
 * An event that draws one of them itself (EventDesc's own_hop_lines,
 * own_upb_overlay, own_ps_bubble, own_edge_cancel and own_double_jump) is left alone: Target Practice
 * and Grabs-ercise draw their Hop Peak Lines while their row or Hop Peak Lines (You) is On, and their
 * Double Jump Height the same way, Fox Upthrow Followup Practice's row alone decides its own, and Up-B
 * Sweetspot keeps only its own guides. The two powershield events draw your
 * Powershield Bubble in their own row's color, which is this setting's while it's on, and
 * Edge Cancel Training always draws its own lines.
 * Edgeguard's own rows for these leave a
 * fighter to this when it's drawing for them. No event draws DJ Sweetspot itself:
 * Ledgedash Training's and Under Fire's rows turn on this setting. */

#define PORTS 6
static JumpLines hop_lines[PORTS]; /* By port: the heights for its fighter's kind, and its double jump. */
static u8 edge_moves[PORTS]; /* By port: its last aerial or air dodge, for Edge Cancel Overlay. */
static GOBJ *drawer;

/* Whether the event being played draws this overlay itself. event_desc stays
 * the last event's after leaving it, so only an event's match counts. */
enum { OWN_HOP_LINES, OWN_UPB_OVERLAY, OWN_PS_BUBBLE, OWN_EDGE_CANCEL, OWN_DOUBLE_JUMP };
static bool EventDraws(int overlay) {
    EventDesc *desc = event_vars->event_desc;
    if (Scene_GetCurrentMajor() != MJRKIND_EVENT || !desc) return false;
    return overlay == OWN_HOP_LINES ? desc->own_hop_lines :
        overlay == OWN_UPB_OVERLAY ? desc->own_upb_overlay :
        overlay == OWN_PS_BUBBLE ? desc->own_ps_bubble :
        overlay == OWN_EDGE_CANCEL ? desc->own_edge_cancel : desc->own_double_jump;
}

/* Port ply's fighter, if a human player's and set up. */
static FighterData *Yours(int ply) {
    if (Fighter_GetSlotType(ply) != 0) return 0;
    GOBJ *fighter = Fighter_GetGObj(ply);
    return fighter ? fighter->userdata : 0;
}

/* Both ledges of a legal stage, as Edgeguard and the Up-B Overlay Gecko codes
 * find them: the game walks each line to the end of the floor and returns the
 * live ledge. False on any other stage. */
static bool LegalLedges(Vec2 ledges[2]) {
    static const struct { u8 stage, left, right; } lines[] = {
        { GRKINDEXT_IZUMI, 0x03, 0x07 }, { GRKINDEXT_PSTAD, 0x33, 0x36 }, { GRKINDEXT_STORY, 0x02, 0x06 },
        { GRKINDEXT_OLDPU, 0x03, 0x05 }, { GRKINDEXT_BATTLE, 0x00, 0x05 }, { GRKINDEXT_FD, 0x00, 0x02 },
    };
    int stage = Stage_GetExternalID();
    for (unsigned i = 0; i < countof(lines); ++i) {
        if (lines[i].stage != stage) continue;
        Vec3 pos;
        Stage_GetLeftOfLineCoordinates(lines[i].left, &pos);
        ledges[0] = (Vec2) { pos.X, pos.Y };
        Stage_GetRightOfLineCoordinates(lines[i].right, &pos);
        ledges[1] = (Vec2) { pos.X, pos.Y };
        return true;
    }
    return false;
}

/* Each human player's Hop Peak Lines, as the events draw them (JumpLines_DrawHops),
 * in the global line colors: the hop lines over each floor and the highest
 * double jump's dots. Once per character, as the Whole Cast Gecko code draws
 * them: two humans playing one character share the same lines. A port measures
 * its fighter again only when its kind changes (Zelda and Sheik). */
static void DrawHopLines(void) {
    int sh = Settings_Get(TM_SETTING_LINE_COLOR, TM_LINE_SHORT_HOP);
    int fh = Settings_Get(TM_SETTING_LINE_COLOR, TM_LINE_FULL_HOP);
    int dj = Settings_Get(TM_SETTING_LINE_COLOR, TM_LINE_DOUBLE_JUMP);
    u32 drawn = 0;
    for (int ply = 0; ply < PORTS; ++ply) {
        FighterData *ft = Yours(ply);
        if (!ft || !JumpLines_Cast(ft) || drawn & (1u << ft->kind)) continue;
        drawn |= 1u << ft->kind;
        JumpLines_Measure(&hop_lines[ply], ft);
        JumpLines_DrawHops(&hop_lines[ply], sh, fh, dj);
    }
}

/* Recovery Sweetspots at both ledges (RecoverySpots_Draw): each human player's,
 * or everyone's. Yours are blue, a shade for each move, and so are your
 * teammates', and your opponents' red (Recovery_Yours), you being the human on
 * the lowest port, as for the Threat Range Lines. Yours have the air dodge's in
 * the Air Dodge Lines color once one's picked. Yours go over your opponents',
 * and once per character: two on one share a set, yours if either is. The
 * double jump's stays out for
 * a fighter whose DJ Sweetspot (You) is drawn, since it's the same line. Fox
 * and Falco also get where to side-B from to edge cancel on the stage's platforms
 * (edge_cancels.h), and where their up-B drops them into the bottom blast zone. */
static void DrawRecoverySpots(bool everyone) {
    Vec2 ledges[2];
    if (!LegalLedges(ledges)) return;
    bool dj = Settings_Get(TM_SETTING_FLAG, TM_FLAG_DJ_SWEETSPOT);
    unsigned air_dodge = Settings_Get(TM_SETTING_LINE_COLOR, TM_LINE_AIR_DODGE);
    int you = 0;
    while (you < PORTS && Fighter_GetSlotType(you) != 0) ++you;
    if (you == PORTS) you = -1;
    bool teams = you >= 0 && Match_CheckIfTeams();
    int your_team = teams ? Fighter_GetTeam(you) : 0;
    FighterData *fighters[2][PORTS]; /* Your opponents', then yours. */
    u32 kinds[2] = {0, 0};
    for (int ply = 0; ply < PORTS; ++ply) {
        GOBJ *fighter = everyone || Fighter_GetSlotType(ply) == 0 ? Fighter_GetGObj(ply) : 0;
        FighterData *ft = fighter ? fighter->userdata : 0;
        fighters[0][ply] = fighters[1][ply] = 0;
        if (!ft || ft->kind < 0 || ft->kind > FTKIND_ROY) continue;
        bool yours = Recovery_Yours(ply, you, teams, teams ? Fighter_GetTeam(ply) : 0, your_team);
        if (kinds[yours] & (1u << ft->kind)) continue;
        kinds[yours] |= 1u << ft->kind;
        fighters[yours][ply] = ft;
    }
    for (int yours = 0; yours < 2; ++yours) {
        RecoveryColors colors = Recovery_Shades[yours ? SHADES_BLUE : SHADES_RED];
        if (yours && air_dodge != TM_LINE_AUTO) colors.of[SPOT_AIR_DODGE] = SolidLineColor(air_dodge);
        for (int ply = 0; ply < PORTS; ++ply) {
            FighterData *ft = fighters[yours][ply];
            if (!ft || (!yours && kinds[1] & (1u << ft->kind))) continue;
            bool human = Fighter_GetSlotType(ply) == 0;
            for (int side = 0; side < 2; ++side)
                RecoverySpots_Draw(ft, ledges[side], side * 2 - 1, &colors, everyone, dj && human ? 1 << SPOT_DOUBLE_JUMP : 0);
            EdgeCancels_Draw(ft, colors.of[SPOT_SIDE_B]);
            RecoverySpots_DrawKillLine(ft, colors.of[SPOT_UP_B]);
        }
    }
}

/* Each human player's DJ Sweetspot line under every ledge (DJSweetspot_Draw),
 * for its next jump in the air, in the Double Jump Lines color lightened. Once
 * per character and jump, as the Hop Peak Lines are once per character: two
 * humans on one character share theirs, unless they're Kirbys or Jigglypuffs
 * on different jumps. The stage's ledges are found once for everyone. */
static void DrawDJSweetspots(void) {
    DJLedge ledges[DJ_SWEETSPOT_LEDGES];
    int count = DJSweetspot_Ledges(ledges, DJ_SWEETSPOT_LEDGES);
    if (!count) return;
    int dj = Settings_Get(TM_SETTING_LINE_COLOR, TM_LINE_DOUBLE_JUMP), drawn[PORTS], drawns = 0;
    for (int ply = 0; ply < PORTS; ++ply) {
        FighterData *ft = Yours(ply);
        if (!ft || !JumpLines_Cast(ft)) continue;
        int key = ft->kind * JUMP_LINES_MULTI + JumpLines_NextJump(ft), seen = 0;
        for (int i = 0; i < drawns; ++i) seen |= drawn[i] == key;
        if (seen) continue;
        drawn[drawns++] = key;
        DJSweetspot_Draw(ft, ledges, count, dj);
    }
}

/* Each human player's Powershield Bubble (PSBubble_Circle), as the powershield
 * events draw yours and the Gecko code everyone's offline: where a powershield
 * would reflect if they pressed now, and the live reflector on its two frames.
 * Hidden in the air and the shield's other states. LINES_GX_LINK and its pass are
 * PS_BUBBLE_GX_LINK's. */
typedef char player_overlays_bubble_link[(PS_BUBBLE_GX_LINK == LINES_GX_LINK && PS_BUBBLE_GX_PASS == LINES_GX_PASS) ? 1 : -1];
static void DrawPowershieldBubbles(unsigned color) {
    for (int ply = 0; ply < PORTS; ++ply) {
        FighterData *ft = Yours(ply);
        Vec3 at;
        float radius;
        if (!ft || !PSBubble_Circle(ft, &at, &radius)) continue;
        int dots = PSBubble_Dots(radius);
        event_vars->GFX_Start(dots * 2, (GFX_Params){.shape = GX_LINES, .size = PEAK_LINE_WIDTH, .no_depth = true});
        PSBubble_Emit(at, radius, dots, ShadedColor(color - TM_COLOR_WHITE, SHADE_BASE));
    }
}

/* Each human player's Edge Cancel Overlay (EdgeOverlay_DrawAll), as Edge Cancel
 * Training's Free Play has it: every edge of the stage and its platforms, for the
 * speed they're going and the last aerial or air dodge they did, a neutral air
 * until then. The floors are found once for everyone. */
static void DrawEdgeCancels(void) {
    EdgeFloor floors[EDGE_FLOORS];
    int count = EdgeFloors_Find(floors);
    for (int ply = 0; ply < PORTS; ++ply) {
        FighterData *ft = Yours(ply);
        if (ft) EdgeOverlay_DrawAll(ft, floors, count, &edge_moves[ply]);
    }
}

/* Double Jump Height (You): each human player's next jump in the air
 * (JumpLines_DrawDoubleJump), as the events draw it. Every human's own, on one
 * character or not, since each is around where they are. A jump they use holds
 * its line, so each is followed every frame after the fighters move, but not
 * while paused, and starts over once the setting's turned on. */
static bool DrawsDoubleJumps(void) {
    return Settings_Get(TM_SETTING_FLAG, TM_FLAG_DOUBLE_JUMP) && !EventDraws(OWN_DOUBLE_JUMP);
}
static void PlayerOverlays_Track(GOBJ *gobj) {
    if (Pause_CheckStatus(1) == 2) return;
    bool on = DrawsDoubleJumps();
    for (int ply = 0; ply < PORTS; ++ply) {
        FighterData *ft = on ? Yours(ply) : 0;
        if (!ft || !JumpLines_Cast(ft)) {
            hop_lines[ply].ready = hop_lines[ply].frozen = false;
            continue;
        }
        JumpLines_Measure(&hop_lines[ply], ft);
        JumpLines_Track(&hop_lines[ply], ft);
    }
}
static void DrawDoubleJumps(void) {
    int color = Settings_Get(TM_SETTING_LINE_COLOR, TM_LINE_DOUBLE_JUMP);
    for (int ply = 0; ply < PORTS; ++ply) {
        FighterData *ft = Yours(ply);
        if (!ft || !JumpLines_Cast(ft)) continue;
        JumpLines_Measure(&hop_lines[ply], ft);
        JumpLines_DrawDoubleJump(&hop_lines[ply], ft, color);
    }
}

static void PlayerOverlays_GX(GOBJ *gobj, int pass) {
    if (pass != LINES_GX_PASS) return;
    if (Settings_Get(TM_SETTING_FLAG, TM_FLAG_HOP_LINES_YOU) && LegalStage() && !EventDraws(OWN_HOP_LINES))
        DrawHopLines();
    if (Settings_Get(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS) && !EventDraws(OWN_UPB_OVERLAY))
        DrawRecoverySpots(Settings_Get(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS_ALL));
    if (Settings_Get(TM_SETTING_FLAG, TM_FLAG_EDGE_CANCEL) && LegalStage() && !EventDraws(OWN_EDGE_CANCEL))
        DrawEdgeCancels();
    if (Settings_Get(TM_SETTING_FLAG, TM_FLAG_DJ_SWEETSPOT)) DrawDJSweetspots();
    if (DrawsDoubleJumps()) DrawDoubleJumps();
    unsigned bubble = Settings_Get(TM_SETTING_POWERSHIELD_BUBBLE, 0);
    if (bubble && bubble < TM_COLOR_COUNT && !EventDraws(OWN_PS_BUBBLE)) DrawPowershieldBubbles(bubble);
}
void PlayerOverlays_SceneChange(void) {
    drawer = 0; /* Native scene cleanup owns the old GObj. */
}
void PlayerOverlays_MatchStart(void) {
    if (drawer) return;
    for (int ply = 0; ply < PORTS; ++ply) {
        JumpLines_Reset(&hop_lines[ply]);
        edge_moves[ply] = 0;
    }
    drawer = GObj_Create(0, 7, 0);
    if (!drawer) return;
    GObj_AddProc(drawer, PlayerOverlays_Track, 15); /* As Grabs-ercise's. */
    GObj_AddGXLink(drawer, PlayerOverlays_GX, LINES_GX_LINK, 0);
}
