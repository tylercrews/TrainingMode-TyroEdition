#ifndef TM_MATCH_SWAP_H
#define TM_MATCH_SWAP_H
/* "Change Characters/Stage": one submenu for events whose fighters and stage
 * both come from the CSS/SSS, so the pause menu spends one row instead of
 * Change Characters and Change Stage. It lists fighter_swap.h's Player
 * Character and CPU Character, then a Stage row of the six tournament-legal
 * stages (stage_swap.h's). Left/Right picks, X/Y picks a fighter's costume,
 * and A on any of the three restarts the match once with every pick that
 * differs from what's playing, skipping the CSS/SSS.
 *
 * Each including event links MatchSwap_Menu from an OPTKIND_MENU row, defines
 * MatchSwap_BeforeRestart for its own cleanup (it runs for a fighter change, a
 * stage change or both) and calls MatchSwap_Init from Event_Init, after any
 * FighterSwap_Restrict. It's for stage-select events with a training CSS, as
 * restart_on_stage and restart_on_fighters require. One with no CPU drops that
 * row after MatchSwap_Init (edgecancel.c). The plain pause menu lists the rows
 * through EventMenu_GetOption. See
 * notes/MID-EVENT-CHARACTER-STAGE-SWAP.md. */
#include "fighter_swap.h"

#define MATCH_SWAP_STAGES 6
static const s16 MatchSwap_Stages[MATCH_SWAP_STAGES] = {
    GRKINDEXT_FD, GRKINDEXT_BATTLE, GRKINDEXT_OLDPU, GRKINDEXT_STORY, GRKINDEXT_IZUMI, GRKINDEXT_PSTAD,
};
/* The last is only offered when the match is on another stage, to keep it. */
static const char *MatchSwap_StageNames[MATCH_SWAP_STAGES + 1] = {
    "Final Destination", "Battlefield", "Dream Land", "Yoshi's Story", "Fountain of Dreams",
    "Pokemon Stadium", "Current Stage",
};
#define MATCH_SWAP_KEEP_STAGE MATCH_SWAP_STAGES

static void MatchSwap_BeforeRestart(void);
static void FighterSwap_BeforeRestart(void) { MatchSwap_BeforeRestart(); }

static int MatchSwap_LiveStage; // the index playing now, or MATCH_SWAP_KEEP_STAGE
static char MatchSwap_StageStatus[2][48];
static void MatchSwap_Describe(void);
static void MatchSwap_ChangeStage(GOBJ *menu, int value) { MatchSwap_Describe(); }
static EventOption MatchSwap_StageOption = {
    .kind = OPTKIND_STRING,
    .name = "Stage",
    .value_num = MATCH_SWAP_STAGES,
    .values = MatchSwap_StageNames,
    .OnChange = MatchSwap_ChangeStage,
    .desc = { MatchSwap_StageStatus[0], MatchSwap_StageStatus[1],
        "Left/Right: stage. A: restart with this menu's picks.",
        "Skips the character and stage select." },
};

static void MatchSwap_Describe(void)
{
    sprintf(MatchSwap_StageStatus[0], "Selected: %s.", MatchSwap_StageNames[MatchSwap_StageOption.val]);
    sprintf(MatchSwap_StageStatus[1], "Playing now: %s.", MatchSwap_LiveStage == MATCH_SWAP_KEEP_STAGE ?
        "a stage off this list" : MatchSwap_StageNames[MatchSwap_LiveStage]);
}
static int MatchSwap_StageChanged(void)
{
    return !MatchSwap_StageOption.disable && MatchSwap_StageOption.val != MatchSwap_LiveStage &&
        MatchSwap_StageOption.val < MATCH_SWAP_STAGES;
}
static int MatchSwap_Changed(void)
{
    return FighterSwap_Changed(0) || FighterSwap_Changed(1) || MatchSwap_StageChanged();
}
/* One restart with every pick that differs: the two requests join it. */
static int MatchSwap_Apply(void)
{
    int hmn = FighterSwap_Changed(0), cpu = FighterSwap_Changed(1), stage = MatchSwap_StageChanged();
    if (!hmn && !cpu && !stage) return 0;
    MatchSwap_BeforeRestart();
    int restarted = 0;
    if (hmn || cpu)
        restarted = event_vars->restart_on_fighters(hmn ? FighterSwap_Pick[0].kind : -1,
            FighterSwap_Pick[0].costume, cpu ? FighterSwap_Pick[1].kind : -1, FighterSwap_Pick[1].costume);
    if (stage) {
        event_vars->restart_on_stage(MatchSwap_Stages[MatchSwap_StageOption.val]);
        restarted = 1;
    }
    return restarted;
}

static int MatchSwap_Input(GOBJ *menu, EventOption *option, int buttons)
{
    int is_stage = option == &MatchSwap_StageOption;
    if (!is_stage && FighterSwap_Slot(option) < 0) return 0;
    if (buttons & HSD_BUTTON_A) {
        SFX_PlayCommon(MatchSwap_Apply() ? 1 : 4);
        return 1;
    }
    return is_stage ? 0 : FighterSwap_Input(menu, option, buttons);
}
static int MatchSwap_Style(EventOption *option, EventMenuRowStyle *style)
{
    int changed = MatchSwap_Changed();
    if (option == &MatchSwap_StageOption) {
        style->value_color = (GXColor){255, 255, 255, 255};
        style->icon_kind = -1;
        style->icon_costume = 0;
        style->hint = changed ? "Left/Right: Stage   A: Restart" : "Left/Right: Stage";
        return 1;
    }
    if (!FighterSwap_Style(option, style)) return 0;
    style->hint = changed ? "Left/Right: Character   X/Y: Color   A: Restart" : "Left/Right: Character   X/Y: Color";
    return 1;
}
static const EventMenuRowHooks MatchSwap_RowHooks = { MatchSwap_Input, MatchSwap_Style };

static EventMenuRow MatchSwap_Rows[] = {
    { .option = &FighterSwap_Options[0] }, { .option = &FighterSwap_Options[1] }, { .option = &MatchSwap_StageOption },
};
static EventMenu MatchSwap_Menu = {
    .name = "Change Characters/Stage",
    .option_num = countof(MatchSwap_Rows),
    .rows = MatchSwap_Rows,
    .row_hooks = &MatchSwap_RowHooks,
    .purpose = "Pick both characters and a tournament-legal stage, then restart.",
};

/* Every row starts on what's playing. A stage off the list adds Current Stage,
 * which keeps it. The cursor starts on the first row that can change. */
static void MatchSwap_Init(void)
{
    FighterSwap_Init();
    for (int slot = 0; slot < 2; ++slot)
        FighterSwap_Options[slot].desc[2] = "Left/Right: character. X/Y: costume color. A: restart with this menu's picks.";
    int current = Stage_GetExternalID();
    MatchSwap_LiveStage = MATCH_SWAP_KEEP_STAGE;
    for (int i = 0; i < MATCH_SWAP_STAGES; ++i)
        if (MatchSwap_Stages[i] == current) MatchSwap_LiveStage = i;
    MatchSwap_StageOption.val = MatchSwap_StageOption.val_prev = MatchSwap_LiveStage;
    MatchSwap_StageOption.value_num = MatchSwap_LiveStage == MATCH_SWAP_KEEP_STAGE ?
        MATCH_SWAP_STAGES + 1 : MATCH_SWAP_STAGES;
    MatchSwap_Describe();
    MatchSwap_Menu.scroll = MatchSwap_Menu.cursor = 0;
    for (int row = (int)countof(MatchSwap_Rows) - 1; row >= 0; --row)
        if (!MatchSwap_Rows[row].option->disable) MatchSwap_Menu.cursor = row;
}

#endif
