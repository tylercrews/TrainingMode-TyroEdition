#include "events.h"

/* Character select for Passing Practice Co-op (T11): the VS select, always in Teams
 * mode, with every human on one team and every CPU (the enemy) on another. It
 * opens with you, a second human and a CPU in, on their last characters
 * (Settings_OpenTeamSelect with two humans, before the CSS loads). The second
 * human's door is the one Grab Punish's teammate CPU has, and the CPU's the
 * one its enemy has, so all three Doubles events share those memories. The
 * team buttons still pick the colors:
 * - A human's color: every human comes along.
 * - A CPU's color onto the humans' color: it goes on to the next one.
 * The select opens on the teams of the last Doubles match (saved in EventInit's
 * TwoVsOne_PrepareMatch), as grabpunish_css.c's does. A team change does what
 * the native team button does (80261B6C): set the door's team and its match
 * player's team, then redraw the portrait. */

static s8 prev_team[4]; // Each door's team last frame; -1 when closed.
static u8 your_team, enemy_team; // From the save.
static bool team_loaded;         // The humans' doors have the saved team.

static bool IsOpen(MnSlChrDoor *door) { return door->p_kind == PKIND_HMN || door->p_kind == PKIND_CPU; }
// The enemy's saved team, unless that's the humans' team now.
static int EnemyTeam(int team) { return enemy_team != team ? enemy_team : (team + 1) % 3; }

static void SetTeam(int port, int team) {
    MnSlChrDoor *door = &stc_css_data->doors[port];
    if (door->team == team)
        return;
    door->team = team;
    (*stc_css_minorscene)->vs_data.match_init.playerData[port].team = team;
    CSS_UpdateCSP(port);
}

static void Teams_Think(GOBJ *gobj) {
    VSMinorData *scene = *stc_css_minorscene;
    MatchInit *match = &scene->vs_data.match_init;
    MnSlChrDoor *doors = stc_css_data->doors;

    // Undo the Teams / Free-for-all toggle, as the toggle itself would.
    if (!match->is_teams) {
        match->is_teams = 1;
        CSS_SetModeTexture(scene->css_kind);
    }

    // The humans' team: the saved one at first, then whichever color a human
    // just picked, else that of a human who was already in (so one who joins
    // doesn't bring their door's color), else any human's.
    int team = -1;
    for (int i = 0; i < 4 && team < 0; i++)
        if (doors[i].p_kind == PKIND_HMN && !team_loaded) team = your_team;
    for (int i = 0; i < 4 && team < 0; i++)
        if (doors[i].p_kind == PKIND_HMN && prev_team[i] >= 0 && doors[i].team != prev_team[i]) team = doors[i].team;
    for (int i = 0; i < 4 && team < 0; i++)
        if (doors[i].p_kind == PKIND_HMN && prev_team[i] >= 0) team = doors[i].team;
    for (int i = 0; i < 4 && team < 0; i++)
        if (doors[i].p_kind == PKIND_HMN) team = doors[i].team;
    if (team >= 0) {
        team_loaded = true;
        for (int i = 0; i < 4; i++)
            if (doors[i].p_kind == PKIND_HMN) SetTeam(i, team);
        // A CPU on the humans' team moves off it: one just changed onto it
        // goes on to the next color, and any other (newly opened, or one the
        // humans moved onto) takes the enemy's.
        for (int i = 0; i < 4; i++) {
            if (doors[i].p_kind != PKIND_CPU || doors[i].team != team) continue;
            bool clicked = prev_team[i] >= 0 && prev_team[i] != team;
            SetTeam(i, clicked ? (team + 1) % 3 : EnemyTeam(team));
        }
    }

    for (int i = 0; i < 4; i++)
        prev_team[i] = IsOpen(&doors[i]) ? doors[i].team : -1;
}

void OnCSSLoad(HSD_Archive *archive) {
    // Before the CSS sets its mode texture, so it opens in Teams.
    (*stc_css_minorscene)->vs_data.match_init.is_teams = 1;
    for (int i = 0; i < 4; i++)
        prev_team[i] = -1;
    your_team = TM_GetSetting(TM_SETTING_GRAB_PUNISH, TM_GP_YOUR_TEAM);
    enemy_team = TM_GetSetting(TM_SETTING_GRAB_PUNISH, TM_GP_ENEMY_TEAM);
    team_loaded = false;
    // Natively, opening a door that hasn't picked since the load rolls a random
    // character (80261B34). Here every door starts on its remembered one.
    for (int i = 0; i < 4; i++)
        stc_css_data->doors[i].selected_since_load = 1;
    // Priority 2: after the CSS's own input handling, like Toggle CSS Icon.
    GOBJ *gobj = GObj_Create(4, 5, 0);
    GObj_AddProc(gobj, Teams_Think, 2);
}
