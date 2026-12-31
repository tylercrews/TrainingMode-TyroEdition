#include "events.h"
#include "ledgechase_logic.h"
#include "cpu_actions.h"
#include "cpu_air_attacks.h"
#include "ledge_hop.h"
#include "stage_swap.h"
#define RECOVERY_SHOW_VANISHED // as the fuses do here (recovery_punish_game.c)
#include "recovery_readout.h"

static EventMenu Menu_Main, Menu_Chances, Menu_Setup;
static void Exit(GOBJ *menu);
static void ChangeSide(GOBJ *menu, int value);
static void ChangeCPUPercent(GOBJ *menu, int value);
static void ChangePlayerPercent(GOBJ *menu, int value);
static void ChangePreset(GOBJ *menu, int value);
static void ChangeDistance(GOBJ *menu, int value);
static void ChangeColor(GOBJ *menu, int value);
static void ChangeFollowup(GOBJ *menu, int value);
static void ChangeAirAttack(GOBJ *menu, int value);
static void ChangeEntry(GOBJ *menu, int value);
static void ChangeHopHeight(GOBJ *menu, int value);
static void ChangeDropAdjust(GOBJ *menu, int value);
static void ChangeLaser(GOBJ *menu, int value);
static void ChangeRefreshes(GOBJ *menu, int value);
static void ChangeGetupChance(GOBJ *menu, int value);
static void ChangeJumpChance(GOBJ *menu, int value);
static void ChangeRollChance(GOBJ *menu, int value);
static void ChangeAttackChance(GOBJ *menu, int value);
static void ChangeHopChance(GOBJ *menu, int value);
static void ChangeDashChance(GOBJ *menu, int value);
static void ChangeCharacterChance(GOBJ *menu, int value);
static void ChangeLedgeRow(GOBJ *menu, int value);
static void ChangeRecoveryPunish(GOBJ *menu, int value);
static bool CheckHasJump(GOBJ *cpu);
static int AirReady(FighterData *ft);

static const char *SideNames[] = {"Left", "Right", "Swap on Success", "Random"};
static const char *PercentNames[] = {"0%", "25%", "50%", "75%", "100%", "125%", "150%"};
static const char *PresetNames[] = {"All Normal Options", "Getup Only", "Jump Only", "Roll Only", "Attack Only", "Tyro setting", "Getup / Roll",
    "Ledge Hop Only", "Ledge Dash Only", "Regular Four + Hop", "Regular Four + Dash", "All Six Even",
    "Dash 75 / Jump 25", "Hop / Dash", "Dash 50 / Others 10", "Character Options Only", "Planking"};
static const char *EntryNames[] = {"Spawn on Ledge", "Fall to Ledge", "Jump to Ledge"};
static const char *HopHeightNames[] = {"Low (Auto)", "Medium (Auto)", "Original"};
static const char *LaserNames[] = {"Random", "Both Low", "First Mid", "First High"};
typedef char laser_count_matches[(countof(LaserNames) == LEDGE_LASER_COUNT && LEDGE_LASER_COUNT == TM_LEDGECHASE_LASER_COUNT) ? 1 : -1];
static const char *RefreshNames[] = {"1", "2", "3", "4", "5", "7", "10", "No Limit"};
typedef char refresh_count_matches[(countof(RefreshNames) == LC_REFRESHES_COUNT) ? 1 : -1];
static const char *DistanceNames[] = {"At Ledge", "Close", "Mid", "Far", "Safe", "Side Platform"};
typedef char distance_count_matches[(countof(DistanceNames) == LC_DISTANCE_COUNT) ? 1 : -1];
static const char *ColorNames[] = {TM_CPU_INVINCIBILITY_NAMES};
static const char *FollowupNames[] = {CPU_GROUND_ACTIONS(CPU_GROUND_ACTION_NAME) "Random"};
static const u8 FollowupActions[] = {CPU_GROUND_ACTIONS(CPU_GROUND_ACTION_ID) CPUACT_RANDOM};
static const char *AirNames[] = {CPU_AIR_ATTACKS(CPU_GROUND_ACTION_NAME) "Random"};
static const u8 AirActions[] = {CPU_AIR_ATTACKS(CPU_GROUND_ACTION_ID) CPUACT_RANDOM};
static int custom_chances;
typedef char followup_count_matches[(countof(FollowupActions) == CPU_GROUND_ACTION_COUNT) ? 1 : -1];
typedef char air_count_matches[(countof(AirActions) == CPU_AIR_ATTACK_COUNT) ? 1 : -1];
typedef char preset_count_matches[(countof(PresetNames) == LC_PRESET_COUNT) ? 1 : -1];

enum { OPT_CHANCES, OPT_CHARACTER, OPT_SIDE, OPT_CPU_PERCENT, OPT_PLAYER_PERCENT, OPT_DISTANCE, OPT_COLOR, OPT_FOLLOWUP, OPT_AIR, OPT_SETUP, OPT_PUNISH, OPT_STAGE, OPT_EXIT };
enum { CHANCE_PRESET, CHANCE_GETUP, CHANCE_JUMP, CHANCE_ROLL, CHANCE_ATTACK, CHANCE_HOP, CHANCE_DASH, CHANCE_CHARACTER };
enum { SETUP_ENTRY, SETUP_HEIGHT, SETUP_ADJUST, SETUP_LASER, SETUP_REFRESHES };

static EventOption Options_Setup[] = {
    {.kind = OPTKIND_STRING, .name = "Get to Ledge", .values = EntryNames, .value_num = LC_ENTRY_COUNT, .val = LC_ENTRY_JUMP,
     .desc = {"Spawn holding ledge, fall from above, or jump from below.",
              "Fall/Jump use a real grab before the ledge option.",
              "The approach gives you time to prepare."}, .OnChange = ChangeEntry},
    // TODO: Recovery-move entry (up-B/side-B) needs character-specific routes.
    // Keep it out of the menu until those routes and their grabs are reliable.
    {.kind = OPTKIND_STRING, .name = "Ledge Hop Height", .values = HopHeightNames, .value_num = LC_HOP_HEIGHT_COUNT,
     .desc = {"Low/Medium fastfall before the double jump to lower",
              "the attack arc using character and move profiles.",
              "Original keeps the immediate jump. Ledge hop only.",
              "Some matchups and specials need manual adjustment."}, .OnChange = ChangeHopHeight},
    {.kind = OPTKIND_INT, .name = "Hop Drop Adjustment", .value_min = -12, .value_num = 25, .format = "%+d",
     .desc = {"Extra drop depth in stage units for this session.",
              "Positive lowers the hop; negative raises it.",
              "Applies to Low/Medium attack hops; depth is bounded.",
              "Tune for the selected character and aerial move."}, .OnChange = ChangeDropAdjust},
    {.kind = OPTKIND_STRING, .name = "Double Laser Height", .values = LaserNames, .value_num = countof(LaserNames),
     .desc = {"How high Fox's and Falco's ledge hop double lasers fly,",
              "with CPU Action (Jumping) on Neutral B. The second is",
              "always low. Random picks one each attempt. Ledge Hop",
              "Height doesn't change them, but the adjustment does."}, .OnChange = ChangeLaser},
    {.kind = OPTKIND_STRING, .name = "Max Refreshes", .values = RefreshNames, .value_num = LC_REFRESHES_COUNT, .val = LC_REFRESHES_DEFAULT,
     .desc = {"How many times the CPU can take the ledge back in one",
              "attempt before it has to come onto the stage. Each",
              "time, it picks another ledge option."}, .OnChange = ChangeRefreshes},
};
static EventMenu Menu_Setup = {.name = "Ledge Setup", .options = Options_Setup, .option_num = countof(Options_Setup)};

/* Ledge Options: what each CPU does from the ledge that's its own, a row each. */
#define LEDGE_ROW(label, ...) {.kind = OPTKIND_TOGGLE, .name = label, .desc = {__VA_ARGS__}, .OnChange = ChangeLedgeRow}
enum { PUFF_EMPTY, PUFF_FAIR_REFRESH, PUFF_BAIR, PUFF_RETREAT_FAIR, PUFF_FAIR, PUFF_LATE_FAIR, PUFF_UAIR, PUFF_DAIR, PUFF_LATE_DAIR, PUFF_NAIR, PUFF_POUND, PUFF_PLATFORM };
enum { SPACIE_LASERS, SPACIE_NAIR, SPACIE_BAIR, SPACIE_DAIR, SPACIE_UAIR, SPACIE_FAIR, SPACIE_SHINE, SPACIE_STALL, SPACIE_SIDEB, SPACIE_PLATFORM, SPACIE_PLATFORM_DROP, SPACIE_PLATFORM_LASER };
enum { MARTH_FAIR, MARTH_NAIR, MARTH_DAIR, MARTH_UAIR, MARTH_BAIR, MARTH_GRAB, MARTH_DASH_FAIR, MARTH_SIDEB, MARTH_UPB };
static EventOption Options_Puff[] = {
    LEDGE_ROW("Empty Refresh", "Drop, jump and take the ledge back with no attack.", "It's the safest, and leaves the least time to hit her."),
    LEDGE_ROW("Forward Air Refresh", "Forward air over the ledge, then take it back."),
    LEDGE_ROW("Back Air Refresh", "Jump turned away, back air toward the stage, then", "back to the ledge with Sing, a jump, or both."),
    LEDGE_ROW("Retreating Forward Air", "Jump with a forward air, drift out toward the blast", "zone, then fall back to the ledge."),
    LEDGE_ROW("Ledge Hop Forward Air", "Double jump onto the stage with a forward air."),
    LEDGE_ROW("Delayed Forward Air", "Jump again over the stage first, so the forward air", "comes out late."),
    LEDGE_ROW("Ledge Hop Up Air", "Double jump onto the stage with an up air."),
    LEDGE_ROW("Ledge Hop Down Air", "Double jump onto the stage with a down air."),
    LEDGE_ROW("Delayed Down Air", "Jump again over the stage first, so the down air", "comes out late."),
    LEDGE_ROW("Ledge Hop Neutral Air", "Double jump onto the stage with a neutral air."),
    LEDGE_ROW("Ledge Hop Pound", "Double jump, then Pound onto the stage."),
    LEDGE_ROW("Side Platform Drop Aerial", "Jump up to the side platform, then drop through it", "with an aerial. Only on a stage where she can."),
};
#define SPACIE_LEDGE_ROWS { \
    LEDGE_ROW("Ledge Hop Double Laser", "Double jump onto the stage with two lasers.", "Ledge Setup has their height."), \
    LEDGE_ROW("Ledge Hop Neutral Air", "Double jump onto the stage with a neutral air."), \
    LEDGE_ROW("Ledge Hop Back Air", "Double jump past you with a back air."), \
    LEDGE_ROW("Ledge Hop Down Air", "Double jump onto the stage with a down air."), \
    LEDGE_ROW("Ledge Hop Up Air", "Double jump onto the stage with an up air."), \
    LEDGE_ROW("Ledge Hop Forward Air", "Double jump onto the stage with a forward air."), \
    LEDGE_ROW("Ledgedash Shine", "Ledgedash, then shine as soon as the landing ends."), \
    LEDGE_ROW("Up-B Stall", "Start an up-B by the ledge, which takes it back", "before the fire goes off."), \
    LEDGE_ROW("Side-B Onto Stage", "Double jump, then side-B onto the stage."), \
    LEDGE_ROW("Side Platform Aerial", "Double jump up to the side platform with a neutral", "air. Only on a stage where he can reach it."), \
    LEDGE_ROW("Side Platform Drop Aerial", "Double jump up to the side platform, then drop", "through it with an aerial."), \
    LEDGE_ROW("Side Platform Drop Laser", "Double jump up to the side platform, then drop", "through it and shoot a low laser."), \
}
static EventOption Options_Fox[] = SPACIE_LEDGE_ROWS, Options_Falco[] = SPACIE_LEDGE_ROWS;
static EventOption Options_Marth[] = {
    LEDGE_ROW("Ledge Hop Forward Air", "Double jump onto the stage with a forward air."),
    LEDGE_ROW("Ledge Hop Neutral Air", "Double jump onto the stage with a neutral air."),
    LEDGE_ROW("Ledge Hop Down Air", "Double jump onto the stage with a down air."),
    LEDGE_ROW("Ledge Hop Up Air", "Double jump onto the stage with an up air."),
    LEDGE_ROW("Ledge Hop Back Air", "Double jump past you with a back air."),
    LEDGE_ROW("Ledgedash Grab", "Ledgedash, then grab as soon as the landing ends."),
    LEDGE_ROW("Ledgedash Forward Air", "Ledgedash, then short hop a forward air."),
    LEDGE_ROW("Side-B Stall", "Side-B under the ledge, then take it back."),
    LEDGE_ROW("Up-B Stall", "Fast fall, then up-B back to the ledge."),
};
static EventMenu Menu_Puff = {.name = "Jigglypuff's Ledge Options", .options = Options_Puff, .option_num = countof(Options_Puff)};
static EventMenu Menu_Fox = {.name = "Fox's Ledge Options", .options = Options_Fox, .option_num = countof(Options_Fox)};
static EventMenu Menu_Falco = {.name = "Falco's Ledge Options", .options = Options_Falco, .option_num = countof(Options_Falco)};
static EventMenu Menu_Marth = {.name = "Marth's Ledge Options", .options = Options_Marth, .option_num = countof(Options_Marth)};
/* Everyone else's: two rows each, to fit the bits that are left. */
#define LEDGE_MENU(id, title, ...) \
    static EventOption Options_##id[] = {__VA_ARGS__}; \
    static EventMenu Menu_##id = {.name = title, .options = Options_##id, .option_num = countof(Options_##id)};
LEDGE_MENU(Sheik, "Sheik's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a forward air,", "neutral air or back air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Falcon, "Captain Falcon's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "up air or forward air, picked at random."),
    LEDGE_ROW("Ledgedash Grab", "Ledgedash, then grab as soon as the landing ends."))
LEDGE_MENU(Peach, "Peach's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a forward air,", "neutral air or down air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Climbers, "Ice Climbers' Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "back air or up air, picked at random."),
    LEDGE_ROW("Ledgedash Grab", "Ledgedash, then grab as soon as the landing ends."))
LEDGE_MENU(Pikachu, "Pikachu's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "forward air or up air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Samus, "Samus' Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "forward air or up air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Yoshi, "Yoshi's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "down air or forward air, picked at random."),
    LEDGE_ROW("Down-B Stall", "Double jump, then down-B back to the ledge."))
LEDGE_MENU(Doc, "Dr. Mario's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "back air or up air, picked at random."),
    LEDGE_ROW("Side-B Stall", "Side-B by the ledge, then take it back."))
LEDGE_MENU(Luigi, "Luigi's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "down air or forward air, picked at random."),
    LEDGE_ROW("Ledgedash Grab", "Ledgedash, then grab as soon as the landing ends."))
LEDGE_MENU(Ganon, "Ganondorf's Ledge Options",
    LEDGE_ROW("Ledgedash Grab", "Ledgedash, then grab as soon as the landing ends."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Mario, "Mario's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "back air or up air, picked at random."),
    LEDGE_ROW("Side-B Stall", "Side-B by the ledge, then take it back."))
LEDGE_MENU(YoungLink, "Young Link's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "forward air or down air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Donkey, "Donkey Kong's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a back air,", "neutral air or up air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Link, "Link's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "up air or down air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Roy, "Roy's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a forward air,", "neutral air or down air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Game, "Mr. Game & Watch's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a forward air,", "back air or up air, picked at random."),
    LEDGE_ROW("Ledgedash Grab", "Ledgedash, then grab as soon as the landing ends."))
LEDGE_MENU(Mewtwo, "Mewtwo's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air", "or back air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Zelda, "Zelda's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "forward air or back air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Double jump, then up-B back to the ledge."))
LEDGE_MENU(Pichu, "Pichu's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a neutral air,", "forward air or up air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Ness, "Ness' Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a forward air,", "neutral air or up air, picked at random."),
    LEDGE_ROW("Ledgedash Grab", "Ledgedash, then grab as soon as the landing ends."))
LEDGE_MENU(Kirby, "Kirby's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a forward air,", "back air or neutral air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))
LEDGE_MENU(Bowser, "Bowser's Ledge Options",
    LEDGE_ROW("Ledge Hop Aerials", "Double jump onto the stage with a forward air,", "neutral air or back air, picked at random."),
    LEDGE_ROW("Up-B Stall", "Fall, then up-B back to the ledge."))

/* Every row, in its saved bit order (TM_LEDGECHASE_ROWS and the three after it): only ever add to the end, whatever
 * its place in its menu. A bit is what's different from the row's default, so they all start at 0. `option` is
 * the LCOption it does, with `action` (a CPUACT) in the air, on the ground after a ledgedash, or which of LedgeRoutes
 * for LC_ROUTE and of LedgePlatformMove for LC_PLATFORM. A ledge hop's CPUACT_RANDOM is one of LedgeHopAerials. */
typedef struct LedgeRow { EventMenu *menu; u8 row, on, option, action; } LedgeRow;
static const LedgeRow Ledge_Rows[] = {
    {&Menu_Puff, PUFF_BAIR, 1, LC_HOP, CPUACT_BAIR},
    {&Menu_Puff, PUFF_FAIR, 1, LC_HOP, CPUACT_FAIR},
    {&Menu_Puff, PUFF_UAIR, 1, LC_HOP, CPUACT_UAIR},
    {&Menu_Puff, PUFF_DAIR, 1, LC_HOP, CPUACT_DAIR},
    {&Menu_Puff, PUFF_NAIR, 0, LC_HOP, CPUACT_NAIR},
    {&Menu_Fox, SPACIE_LASERS, 1, LC_HOP, CPUACT_NEUTRALB},
    {&Menu_Fox, SPACIE_NAIR, 1, LC_HOP, CPUACT_NAIR},
    {&Menu_Fox, SPACIE_BAIR, 1, LC_HOP, CPUACT_BAIR},
    {&Menu_Fox, SPACIE_DAIR, 0, LC_HOP, CPUACT_DAIR},
    {&Menu_Fox, SPACIE_UAIR, 0, LC_HOP, CPUACT_UAIR},
    {&Menu_Fox, SPACIE_FAIR, 0, LC_HOP, CPUACT_FAIR},
    {&Menu_Falco, SPACIE_LASERS, 1, LC_HOP, CPUACT_NEUTRALB},
    {&Menu_Falco, SPACIE_NAIR, 1, LC_HOP, CPUACT_NAIR},
    {&Menu_Falco, SPACIE_BAIR, 1, LC_HOP, CPUACT_BAIR},
    {&Menu_Falco, SPACIE_DAIR, 1, LC_HOP, CPUACT_DAIR},
    {&Menu_Falco, SPACIE_UAIR, 0, LC_HOP, CPUACT_UAIR},
    {&Menu_Falco, SPACIE_FAIR, 0, LC_HOP, CPUACT_FAIR},
    {&Menu_Marth, MARTH_FAIR, 1, LC_HOP, CPUACT_FAIR},
    {&Menu_Marth, MARTH_NAIR, 1, LC_HOP, CPUACT_NAIR},
    {&Menu_Marth, MARTH_DAIR, 1, LC_HOP, CPUACT_DAIR},
    {&Menu_Marth, MARTH_UAIR, 0, LC_HOP, CPUACT_UAIR},
    {&Menu_Marth, MARTH_BAIR, 0, LC_HOP, CPUACT_BAIR},
    {&Menu_Puff, PUFF_EMPTY, 1, LC_ROUTE, ROUTE_PUFF_EMPTY},
    {&Menu_Puff, PUFF_FAIR_REFRESH, 1, LC_ROUTE, ROUTE_PUFF_FAIR},
    {&Menu_Puff, PUFF_RETREAT_FAIR, 1, LC_ROUTE, ROUTE_PUFF_RETREAT_FAIR},
    {&Menu_Puff, PUFF_POUND, 1, LC_ROUTE, ROUTE_PUFF_POUND},
    {&Menu_Puff, PUFF_LATE_FAIR, 1, LC_LATE_HOP, CPUACT_FAIR},
    {&Menu_Puff, PUFF_LATE_DAIR, 0, LC_LATE_HOP, CPUACT_DAIR},
    {&Menu_Fox, SPACIE_SHINE, 1, LC_DASH, CPUACT_DOWNB},
    {&Menu_Fox, SPACIE_STALL, 1, LC_ROUTE, ROUTE_FOX_UPB},
    {&Menu_Fox, SPACIE_SIDEB, 1, LC_ROUTE, ROUTE_SPACIE_SIDEB},
    {&Menu_Falco, SPACIE_SHINE, 1, LC_DASH, CPUACT_DOWNB},
    {&Menu_Falco, SPACIE_STALL, 1, LC_ROUTE, ROUTE_FALCO_UPB},
    {&Menu_Falco, SPACIE_SIDEB, 1, LC_ROUTE, ROUTE_SPACIE_SIDEB},
    {&Menu_Marth, MARTH_GRAB, 1, LC_DASH, CPUACT_GRAB},
    {&Menu_Marth, MARTH_DASH_FAIR, 1, LC_DASH, CPUACT_FAIR},
    {&Menu_Marth, MARTH_SIDEB, 1, LC_ROUTE, ROUTE_MARTH_SIDEB},
    {&Menu_Marth, MARTH_UPB, 1, LC_ROUTE, ROUTE_MARTH_UPB},
    {&Menu_Fox, SPACIE_PLATFORM, 1, LC_PLATFORM, PLATFORM_AERIAL},
    {&Menu_Fox, SPACIE_PLATFORM_DROP, 1, LC_PLATFORM, PLATFORM_DROP},
    {&Menu_Fox, SPACIE_PLATFORM_LASER, 1, LC_PLATFORM, PLATFORM_LASER},
    {&Menu_Falco, SPACIE_PLATFORM, 1, LC_PLATFORM, PLATFORM_AERIAL},
    {&Menu_Falco, SPACIE_PLATFORM_DROP, 1, LC_PLATFORM, PLATFORM_DROP},
    {&Menu_Falco, SPACIE_PLATFORM_LASER, 1, LC_PLATFORM, PLATFORM_LASER},
    {&Menu_Puff, PUFF_PLATFORM, 1, LC_PLATFORM, PLATFORM_DROP},
    {&Menu_Sheik, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Sheik, 1, 1, LC_ROUTE, ROUTE_SHEIK_UPB},
    {&Menu_Falcon, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Falcon, 1, 1, LC_DASH, CPUACT_GRAB},
    {&Menu_Peach, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Peach, 1, 1, LC_ROUTE, ROUTE_PEACH_UPB},
    {&Menu_Climbers, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Climbers, 1, 1, LC_DASH, CPUACT_GRAB},
    {&Menu_Pikachu, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Pikachu, 1, 1, LC_ROUTE, ROUTE_PIKACHU_UPB},
    {&Menu_Samus, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Samus, 1, 1, LC_ROUTE, ROUTE_SAMUS_UPB},
    {&Menu_Yoshi, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Yoshi, 1, 1, LC_ROUTE, ROUTE_YOSHI_DOWNB},
    {&Menu_Doc, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Doc, 1, 1, LC_ROUTE, ROUTE_DOC_SIDEB},
    {&Menu_Luigi, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Luigi, 1, 1, LC_DASH, CPUACT_GRAB},
    {&Menu_Ganon, 0, 1, LC_DASH, CPUACT_GRAB},
    {&Menu_Ganon, 1, 1, LC_ROUTE, ROUTE_GANON_UPB},
    {&Menu_Mario, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Mario, 1, 1, LC_ROUTE, ROUTE_MARIO_SIDEB},
    {&Menu_YoungLink, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_YoungLink, 1, 1, LC_ROUTE, ROUTE_YOUNGLINK_UPB},
    {&Menu_Donkey, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Donkey, 1, 1, LC_ROUTE, ROUTE_DONKEY_UPB},
    {&Menu_Link, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Link, 1, 1, LC_ROUTE, ROUTE_LINK_UPB},
    {&Menu_Roy, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Roy, 1, 1, LC_ROUTE, ROUTE_ROY_UPB},
    {&Menu_Game, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Game, 1, 1, LC_DASH, CPUACT_GRAB},
    {&Menu_Mewtwo, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Mewtwo, 1, 1, LC_ROUTE, ROUTE_MEWTWO_UPB},
    {&Menu_Zelda, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Zelda, 1, 1, LC_ROUTE, ROUTE_ZELDA_UPB},
    {&Menu_Pichu, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Pichu, 1, 1, LC_ROUTE, ROUTE_PICHU_UPB},
    {&Menu_Ness, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Ness, 1, 1, LC_DASH, CPUACT_GRAB},
    {&Menu_Kirby, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Kirby, 1, 1, LC_ROUTE, ROUTE_KIRBY_UPB},
    {&Menu_Bowser, 0, 1, LC_HOP, CPUACT_RANDOM},
    {&Menu_Bowser, 1, 1, LC_ROUTE, ROUTE_BOWSER_UPB},
};
/* The first 72 fill three settings of 24 bits. The rest are in the fourth, after MORE_PLANKING's bit. */
#define LEDGE_ROWS_FULL (3 * TM_LEDGECHASE_ROWS_EACH)
#define MORE_ROWS 4
#define LEDGE_ROW_PREF(i) ((i) < LEDGE_ROWS_FULL ? TM_LEDGECHASE_ROWS + (i) / TM_LEDGECHASE_ROWS_EACH : TM_LEDGECHASE_ROWS4)
#define LEDGE_ROW_BIT(i) (1u << ((i) < LEDGE_ROWS_FULL ? (i) % TM_LEDGECHASE_ROWS_EACH : (i) - LEDGE_ROWS_FULL + MORE_ROWS))
typedef char ledge_rows_fit[(countof(Ledge_Rows) <= LEDGE_ROWS_FULL + TM_LEDGECHASE_ROWS_EACH - 2 - MORE_ROWS && TM_LEDGECHASE_ROWS4 == TM_LEDGECHASE_ROWS + 3) ? 1 : -1];
/* The fourth 24 bits are other settings: where each one's start and how many it has. 0 is each one's default. */
enum { MORE_REFRESHES = 0, MORE_REFRESHES_BITS = 3, MORE_PLANKING = 3, MORE_PLANKING_BITS = 1 };
static int LoadMore(int shift, int bits) { return TM_GetSetting(TM_SETTING_LEDGECHASE, TM_LEDGECHASE_ROWS4) >> shift & ((1 << bits) - 1); }
static void SaveMore(int shift, int bits, int value) {
    int mask = ((1 << bits) - 1) << shift;
    TM_SetSetting(TM_SETTING_LEDGECHASE, TM_LEDGECHASE_ROWS4, (TM_GetSetting(TM_SETTING_LEDGECHASE, TM_LEDGECHASE_ROWS4) & ~mask) | (value << shift & mask));
}
static EventMenu *ledge_menu; // The CPU's, or 0 if it has none yet.

static EventOption Options_Main[] = {
    {.kind = OPTKIND_MENU, .name = "Ledge Option Chances", .menu = &Menu_Chances,
     .desc = {"Choose a saved preset or edit chances", "for this session."}},
    {.kind = OPTKIND_MENU, .name = "Ledge Options",
     .desc = {"The CPU's own ledge options. The Character Options", "chance picks one that's On."}},
    {.kind = OPTKIND_STRING, .name = "Ledge Side", .values = SideNames, .value_num = LC_SIDE_COUNT,
     .desc = {"Choose a ledge. Swap changes sides only", "after you hit or grab the CPU."}, .OnChange = ChangeSide},
    {.kind = OPTKIND_TOGGLE, .name = "CPU 100%",
     .desc = {"Off starts the CPU at 0%. On starts at 100%", "for the native slow ledge options."}, .OnChange = ChangeCPUPercent},
    {.kind = OPTKIND_STRING, .name = "Player Percent", .values = PercentNames, .value_num = countof(PercentNames),
     .desc = {"Choose your starting damage, from 0% to 150%."}, .OnChange = ChangePlayerPercent},
    {.kind = OPTKIND_STRING, .name = "Player Distance", .values = DistanceNames, .value_num = LC_DISTANCE_COUNT,
     .val = 1, .desc = {"How far inside the ledge you start. Side Platform", "is on the one by the CPU's ledge, or Close on", "Final Destination, which has none."}, .OnChange = ChangeDistance},
    {.kind = OPTKIND_STRING, .name = "CPU Invincibility Overlay", .values = ColorNames, .value_num = TM_CPU_INVINCIBILITY_COUNT,
     .val = TM_CPU_INVINCIBILITY_DEFAULT,
     .desc = {"Choose a color for the CPU's natural", "invincibility and intangibility."}, .OnChange = ChangeColor},
    {.kind = OPTKIND_STRING, .name = "CPU Action (Grounded)", .values = FollowupNames, .value_num = countof(FollowupNames),
     .desc = {"CPU acts on its first legal grounded frame", "after the ledge option and any aerial attack."}, .OnChange = ChangeFollowup},
    {.kind = OPTKIND_STRING, .name = "CPU Action (Jumping)", .values = AirNames, .value_num = countof(AirNames),
     .desc = {"Attack after ledge-jump recovery or during a ledge hop.",
              "Ledge Setup adjusts hop height. Specials vary.",
              "Neutral B repeats; Fox/Falco request two laser loops.",
              "Grounded CPU Action still follows after landing."}, .OnChange = ChangeAirAttack},
    {.kind = OPTKIND_MENU, .name = "Ledge Setup", .menu = &Menu_Setup,
     .desc = {"Choose how the CPU reaches ledge and tune low hops."}},
    {.kind = OPTKIND_TOGGLE, .name = "Recovery Punish Timing",
     .desc = {"Global setting. Colors and a fuse show when a move",
              "can be hit, and each hit says what you hit the CPU",
              "out of, on which frame, and how many frames it had",
              "been open."}, .OnChange = ChangeRecoveryPunish},
    {.kind = OPTKIND_MENU, .name = "Change Stage", .menu = &StageSwap_Menu,
     .desc = {"Restart on another tournament-legal stage. It's back", "to Final Destination the next time you come in."}},
    {.kind = OPTKIND_FUNC, .name = "Exit", .desc = {"Save settings and return to Event Select."}, .OnSelect = Exit},
};
static EventOption Options_Chances[] = {
    {.kind = OPTKIND_STRING, .name = "Preset", .values = PresetNames, .value_num = LC_PRESET_COUNT,
     .desc = {"The preset is saved. Manual chance changes",
              "below last only for this session. All Six is equal;",
              "its displayed percentages are rounded. Editing one",
              "switches to the displayed whole-percent chances."}, .OnChange = ChangePreset},
    {.kind = OPTKIND_INT, .name = "Getup Chance", .val = 25, .value_num = 101, .format = "%d%%",
     .desc = {"Chance of a normal ledge getup."}, .OnChange = ChangeGetupChance},
    {.kind = OPTKIND_INT, .name = "Jump Chance", .val = 25, .value_num = 101, .format = "%d%%",
     .desc = {"Chance of the native ledge jump, then aerial action", "and fastfall once the action permits."}, .OnChange = ChangeJumpChance},
    {.kind = OPTKIND_INT, .name = "Roll Chance", .val = 25, .value_num = 101, .format = "%d%%",
     .desc = {"Chance of a ledge roll."}, .OnChange = ChangeRollChance},
    {.kind = OPTKIND_INT, .name = "Attack Chance", .val = 25, .value_num = 101, .format = "%d%%",
     .desc = {"Chance of a ledge getup attack."}, .OnChange = ChangeAttackChance},
    {.kind = OPTKIND_INT, .name = "Ledge Hop Chance", .value_num = 101, .format = "%d%%",
     .desc = {"Drop, double jump inward, then fastfall to stage.",
              "Uses the character's native aerial jump."}, .OnChange = ChangeHopChance},
    {.kind = OPTKIND_INT, .name = "Ledge Dash Chance", .value_num = 101, .format = "%d%%",
     .desc = {"Drop, double jump, then air dodge onto the stage, on",
              "one of up to six timings each character has. The",
              "soonest leaves the most invincibility."}, .OnChange = ChangeDashChance},
    {.kind = OPTKIND_INT, .name = "Character Options Chance", .value_num = 101, .format = "%d%%",
     .desc = {"Chance of one of the CPU's own Ledge Options that's",
              "On, each as likely as the others. With none On, or",
              "a CPU without any, the other chances are used."}, .OnChange = ChangeCharacterChance},
};
static EventMenu Menu_Main = {.name = "Ledgechase Training", .options = Options_Main, .option_num = countof(Options_Main), .on_exit = Exit};
static EventMenu Menu_Chances = {.name = "Ledge Option Chances", .options = Options_Chances, .option_num = countof(Options_Chances)};
EventMenu *Event_Menu = &Menu_Main;

typedef struct LedgechaseData {
    EventDesc *desc; // Common event prefix.
    int initialized, side, option, act_frame, legal_frames, vulnerable_frames;
    int option_started, elapsed, followup_started[2], punish_timer;
    int reset_timer, success;
    const char *name; // What it's doing from the ledge, for the hit message.
    int acting, open, hit_shown; // Frames since it left the ledge, and since it could be hit then.
    int refreshes; // How many times it's taken the ledge back this attempt.
    int followup_active[2], followup_pending[2], followup_state[2], followup_action[2];
    Vec3 ledge;
    int ledge_line, inward;
    int return_phase[2], return_jumps[2];
    struct {
        int action, started, pending, state, repeat_tick, loops, last_state;
        float last_frame;
        int cancelled; // It has pressed its L-cancel.
        int lead; // How many frames before landing the aerial's hit should come out.
        int turned; // It has retreated as far as it's going to.
        LedgeLaserPlan laser;
    } air[2];
    LedgeRefresh refresh; // Jigglypuff's.
    LedgeRoute route; // LC_ROUTE's, with the frames it picked.
    LedgeDash dash[2]; // LC_DASH's. A jump of 0 goes when it can.
    int platform, platform_jump, platform_step; // LC_PLATFORM's LedgePlatformMove, the frame it jumps on and where it is after.
    int late; // A ledge hop that jumps once more over the stage.
    int refresh_attacked, refresh_jumps; // It has used her Back Air, and how many jumps she had used then.
    int hop_frame[2]; // Since it let go of the ledge, which is 1.
    float drop_target[2];
    int drop_frames[2], entry_complete, entry_elapsed, entry_jump[2];
} LedgechaseData;
typedef char ledgechase_data_size[(sizeof(LedgechaseData) <= EVENT_DATASIZE) ? 1 : -1];

static LedgechaseData *Data(void) { return event_vars->event_gobj->userdata; }
static GOBJ *FighterBody(int player, int ms) {
    GOBJ *leader = Fighter_GetGObj(player);
    if (!ms) return leader;
    // Zelda/Sheik also have a secondary GOBJ, but it is a sleeping alternate
    // form. Only Ice Climbers' active follower participates in an attempt.
    if (!leader || !((FighterData *)leader->userdata)->flags.has_follower) return 0;
    return Fighter_GetSubcharGObj(player, ms);
}
static void ApplyPreset(int preset) {
    custom_chances = 0;
    for (int i = 0; i < LC_OPTION_COUNT; ++i)
        Options_Chances[CHANCE_GETUP + i].val = LC_PresetChance(preset, i);
}
static void ReboundChances(int changed) {
    custom_chances = 1;
    int chances[LC_OPTION_COUNT];
    for (int i = 0; i < LC_OPTION_COUNT; ++i) chances[i] = Options_Chances[CHANCE_GETUP + i].val;
    if (!ledge_menu) chances[LC_CHARACTER] = 0;
    LC_Rebound(chances, changed, ledge_menu ? LC_OPTION_COUNT : LC_SHARED_COUNT);
    for (int i = 0; i < LC_OPTION_COUNT; ++i) Options_Chances[CHANCE_GETUP + i].val = chances[i];
}
static void ChangeGetupChance(GOBJ *menu, int value) { ReboundChances(LC_GETUP); }
static void ChangeJumpChance(GOBJ *menu, int value) { ReboundChances(LC_JUMP); }
static void ChangeRollChance(GOBJ *menu, int value) { ReboundChances(LC_ROLL); }
static void ChangeAttackChance(GOBJ *menu, int value) { ReboundChances(LC_ATTACK); }
static void ChangeHopChance(GOBJ *menu, int value) { ReboundChances(LC_HOP); }
static void ChangeDashChance(GOBJ *menu, int value) { ReboundChances(LC_DASH); }
static void ChangeCharacterChance(GOBJ *menu, int value) { ReboundChances(LC_CHARACTER); }

static EventMenu *LedgeMenu(int kind) {
    static EventMenu *const menus[FTKIND_ROY + 1] = {
        [FTKIND_JIGGLYPUFF] = &Menu_Puff, [FTKIND_FOX] = &Menu_Fox, [FTKIND_FALCO] = &Menu_Falco, [FTKIND_MARTH] = &Menu_Marth,
        [FTKIND_SHEIK] = &Menu_Sheik,
        [FTKIND_FALCON] = &Menu_Falcon,
        [FTKIND_PEACH] = &Menu_Peach,
        [FTKIND_POPO] = &Menu_Climbers,
        [FTKIND_PIKACHU] = &Menu_Pikachu,
        [FTKIND_SAMUS] = &Menu_Samus,
        [FTKIND_YOSHI] = &Menu_Yoshi,
        [FTKIND_DRMARIO] = &Menu_Doc,
        [FTKIND_LUIGI] = &Menu_Luigi,
        [FTKIND_GANONDORF] = &Menu_Ganon,
        [FTKIND_MARIO] = &Menu_Mario,
        [FTKIND_YOUNGLINK] = &Menu_YoungLink,
        [FTKIND_DK] = &Menu_Donkey,
        [FTKIND_LINK] = &Menu_Link,
        [FTKIND_ROY] = &Menu_Roy,
        [FTKIND_GAW] = &Menu_Game,
        [FTKIND_MEWTWO] = &Menu_Mewtwo,
        [FTKIND_ZELDA] = &Menu_Zelda,
        [FTKIND_PICHU] = &Menu_Pichu,
        [FTKIND_NESS] = &Menu_Ness,
        [FTKIND_KIRBY] = &Menu_Kirby,
        [FTKIND_BOWSER] = &Menu_Bowser,
    };
    return kind >= 0 && kind <= FTKIND_ROY ? menus[kind] : 0;
}
/* The CPU's rows as they're saved, or their defaults. */
static void LoadLedgeRows(void) {
    ledge_menu = LedgeMenu(((FighterData *)Fighter_GetGObj(1)->userdata)->kind);
    Options_Main[OPT_CHARACTER].menu = ledge_menu;
    Options_Main[OPT_CHARACTER].disable = Options_Chances[CHANCE_CHARACTER].disable = !ledge_menu;
    for (unsigned i = 0; i < countof(Ledge_Rows); ++i) {
        const LedgeRow *row = &Ledge_Rows[i];
        if (row->menu != ledge_menu) continue;
        int changed = (TM_GetSetting(TM_SETTING_LEDGECHASE, LEDGE_ROW_PREF(i)) & LEDGE_ROW_BIT(i)) != 0;
        EventOption *option = &ledge_menu->options[row->row];
        option->val = option->val_prev = changed ^ row->on;
    }
}
static void SaveLedgeRows(void) {
    for (unsigned i = 0; i < countof(Ledge_Rows); ++i) {
        const LedgeRow *row = &Ledge_Rows[i];
        if (row->menu != ledge_menu) continue;
        unsigned bits = TM_GetSetting(TM_SETTING_LEDGECHASE, LEDGE_ROW_PREF(i)) & ~LEDGE_ROW_BIT(i);
        if (!!ledge_menu->options[row->row].val != row->on) bits |= LEDGE_ROW_BIT(i);
        TM_SetSetting(TM_SETTING_LEDGECHASE, LEDGE_ROW_PREF(i), bits);
    }
}
/* Whether a ledge option ends back on the ledge. */
static int IsRefreshOption(int option, int action) {
    return option == LC_ROUTE ? !(LedgeRoutes[action].flags & LEDGE_ROUTE_STAGE) :
        option == LC_HOP && action == CPUACT_BAIR && ledge_menu == &Menu_Puff;
}
enum { LC_NEAR_PLATFORM = 12, LC_HOLD_DOWN = 7 }; // How far out from it, and frames before the top, it starts holding down.
enum { LC_REACHES_PLATFORM = 16 }; // How far in from the ledge one can start for a hop to come down on it.
enum { LC_UNDER_PLATFORM = 8 }; // How far under it a hop's peak stays, with its feet tucked.
enum { LC_ON_PLATFORM = 8 }; // Any higher than this over the ledge and it's on a platform.
enum { PLATFORM_UP, PLATFORM_FALL, PLATFORM_DONE }; // platform_step
/* The side platform by the CPU's ledge, where it is now. 0 on Final Destination. */
static int SidePlatform(LedgechaseData *data, LedgePlatform *platform) {
    Vec3 at;
    Vec2 a, b;
    int line, kind;
    if (!FindPlatform(data->side ? 1 : -1, &at, &line) || !FloorLine(line, &a, &b, &kind)) return 0;
    float ends[2] = {(a.X - data->ledge.X) * data->inward, (b.X - data->ledge.X) * data->inward};
    *platform = (LedgePlatform) {ends[data->side], ends[!data->side], at.Y - data->ledge.Y};
    return 1;
}
/* The latest frame it can jump on and still land on it, or 0 if it never does. */
static int LastPlatformJump(LedgechaseData *data, int move) {
    LedgePlatform platform;
    FighterData *ft = Fighter_GetGObj(1)->userdata;
    float hang = ft->kind <= FTKIND_ROY ? LedgeHang[ft->kind] : 0;
    if (!hang || !SidePlatform(data, &platform)) return 0;
    for (int jump = PLATFORM_LAST_JUMP; jump >= 2; --jump)
        if (LedgePlatform_Lands(ft, &platform, hang, jump, move)) return jump;
    return 0;
}
/* One of the CPU's rows that are On, or 0: only ones that go back to the ledge (LEDGE_PLANK), only ones that don't
 * (LEDGE_LAND), or either. */
enum { LEDGE_LAND, LEDGE_PLANK, LEDGE_EITHER };
static const LedgeRow *PickLedgeRow(LedgechaseData *data, int kind) {
    int on = 0;
    for (int pass = 0, pick = 0; pass < 2; ++pass) {
        for (unsigned i = 0; ledge_menu && i < countof(Ledge_Rows); ++i) {
            const LedgeRow *row = &Ledge_Rows[i];
            if (row->menu != ledge_menu || !ledge_menu->options[row->row].val) continue;
            if (row->option == LC_PLATFORM && !LastPlatformJump(data, row->action)) continue;
            if (kind != LEDGE_EITHER && IsRefreshOption(row->option, row->action) != kind) continue;
            if (!pass) ++on;
            else if (!pick--) return row;
        }
        if (!on) return 0;
        pick = HSD_Randi(on);
    }
    return 0;
}

/* The floor line each ledge is on: the game walks it to the end of the floor. */
static int LedgeLine(int side) {
    static const struct { u8 stage, line[2]; } stages[] = {
        {GRKINDEXT_FD, {0, 2}}, {GRKINDEXT_BATTLE, {0, 5}}, {GRKINDEXT_OLDPU, {3, 5}},
        {GRKINDEXT_STORY, {2, 6}}, {GRKINDEXT_IZUMI, {3, 7}}, {GRKINDEXT_PSTAD, {0x33, 0x36}},
    };
    int stage = Stage_GetExternalID();
    for (unsigned i = 0; i < countof(stages); ++i) if (stages[i].stage == stage) return stages[i].line[side];
    return stages[0].line[side];
}
static void ClearProtection(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    ft->hurt.kind_game = 0;
    ft->hurt.kind_script = 0;
    ft->hurt.intang_frames.ledge = 0;
    ft->hurt.intang_frames.respawn = 0;
    Fighter_SetAllHurtboxState(fighter, 0);
}
static void SetPercent(GOBJ *fighter, int percent) {
    FighterData *ft = fighter->userdata;
    ft->dmg.percent = percent;
    // This field is pending damage to add, not a copy of the current percent.
    ft->dmg.percent_temp = 0;
    Fighter_SetHUDDamage(ft->ply, percent);
}
static void SeedFollower(GOBJ *sub, GOBJ *leader) {
    FighterData *ft = sub->userdata, *main = leader->userdata;
    for (unsigned i = 0; i < countof(ft->cpu.leader_log); ++i) {
        ft->cpu.leader_log[i].pos = main->phys.pos;
        ft->cpu.leader_log[i].facing_direction = main->facing_direction;
    }
}
static void PlaceHuman(GOBJ *fighter, LedgechaseData *data, int follower) {
    FighterData *ft = fighter->userdata;
    float distance = LC_Distance(Options_Main[OPT_DISTANCE].val) + follower * 3;
    Vec3 platform;
    int platform_line = -1;
    if (Options_Main[OPT_DISTANCE].val == LC_DISTANCE_PLATFORM && !FindPlatform(data->side ? 1 : -1, &platform, &platform_line))
        platform_line = -1;
    ft->phys.pos = data->ledge;
    ft->phys.pos.X += data->inward * distance;
    ft->facing_direction = -data->inward;
    ft->facing_direction_prev = ft->facing_direction;
    ClearVelocity(ft);
    Vec3 ground, slope;
    int line, kind;
    float x = ft->phys.pos.X, y = data->ledge.Y;
    if (platform_line >= 0) {
        ft->phys.pos = platform;
        ft->phys.pos.X += data->inward * follower * 3;
        ft->coll_data.ground_index = platform_line;
    } else if (GrColl_RaycastGround(&ground, &line, &kind, &slope, -1, -1, -1, 0, x, y + 10, x, y - 20, 0)) {
        ft->phys.pos = ground;
        ft->coll_data.ground_index = line;
    }
    UpdatePosition(fighter);
    EnvironmentCollision_WaitLanding(fighter);
    Fighter_SetGrounded(ft);
    Fighter_EnterWait(fighter);
    ClearProtection(fighter);
    SetPercent(fighter, Options_Main[OPT_PLAYER_PERCENT].val * 25);
    Fighter_UpdateCameraBox(fighter);
}
/* Whether its double jump is an animation that speeds up as it goes, which an aerial cancels. */
static int HasAnimatedJump(FighterData *ft) {
    return ft->kind == FTKIND_NESS || ft->kind == FTKIND_YOSHI || ft->kind == FTKIND_PEACH || ft->kind == FTKIND_MEWTWO;
}
static float JumpRise(FighterData *ft) {
    if (HasAnimatedJump(ft)) return 0;
    float velocity = ft->attr.jump_v_initial_velocity * ft->attr.air_jump_v_multiplier;
    if (ft->flags.is_multijump && ft->multi_jump_desc) velocity = ft->multi_jump_desc->jump_vel_y[0];
    return LC_JumpRise(velocity, ft->attr.gravity);
}
static float EntryOutside(FighterData *ft) {
    float distance = ft->coll_data.cliffgrab_width * 0.5f;
    return distance < 3 ? 3 : distance > 6 ? 6 : distance;
}
static void PlaceCPU(GOBJ *fighter, LedgechaseData *data) {
    FighterData *ft = fighter->userdata;
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
    ft->facing_direction = data->inward;
    ft->facing_direction_prev = data->inward;
    ClearVelocity(ft);
    ClearProtection(fighter);
    SetPercent(fighter, Options_Main[OPT_CPU_PERCENT].val ? 100 : 0);
    if (Options_Setup[SETUP_ENTRY].val != LC_ENTRY_SPAWN) {
        Fighter_SetAirborne(ft);
        Fighter_EnterFall(fighter);
        ClearVelocity(ft);
        ft->ledge_cooldown = 0;
        ft->phys.pos = data->ledge;
        ft->phys.pos.X -= data->inward * EntryOutside(ft);
        float rise = JumpRise(ft);
        // Aim just above the lip instead of jumping well over the stage.
        // Animation-driven jumps use a slightly deeper conservative fallback.
        float depth = rise > 0 ? rise - 5 : 16;
        if (depth < 12) depth = 12;
        if (depth > 70) depth = 70;
        ft->phys.pos.Y += Options_Setup[SETUP_ENTRY].val == LC_ENTRY_FALL ? 24 : -depth;
        Fighter_EnableCollUpdate(ft);
        UpdatePosition(fighter);
        ft->cpu.ai = 15;
        Fighter_UpdateCameraBox(fighter);
        return; // Let native Fall/Jump collision perform the actual grab.
    }
    ft->state_var.state_var1 = data->ledge_line;
    Fighter_EnterCliffWait(fighter);
    ft->state_var.state_var3 = 0;
    ft->state_var.state_var2 = 0x40000000; // Native float hang timeout = 2.0f.
    Fighter_SetAirborne(ft);
    Fighter_EnableCollUpdate(ft);
    Coll_CheckLedge(&ft->coll_data);
    Fighter_MoveToCliff(fighter);
    UpdatePosition(fighter);
    Fighter_ApplyIntang(fighter, (*stc_ftcommon)->cliff_invuln_time + 1);
    ft->cpu.ai = 15;
    Fighter_UpdateCameraBox(fighter);
}

/* Pick what the CPU does from the ledge, and when. Again each time it takes the ledge back. */
/* One of LedgeHopAerials, evenly. */
static int PickHopAerial(void) {
    int kind = ((FighterData *)Fighter_GetGObj(1)->userdata)->kind, own = kind <= FTKIND_ROY ? LedgeHopAerials[kind] : 0, count = 0;
    for (int i = 0; i < 5; ++i) count += own >> i & 1;
    for (int i = 0, pick = count ? HSD_Randi(count) : 0; i < 5; ++i)
        if (own >> i & 1 && !pick--) return CPUACT_NAIR + i;
    return CPUACT_NAIR;
}
static void PickOption(LedgechaseData *data) {
    int chances[LC_OPTION_COUNT];
    for (int i = 0; i < LC_OPTION_COUNT; ++i) chances[i] = Options_Chances[CHANCE_GETUP + i].val;
    data->option = !custom_chances && Options_Chances[CHANCE_PRESET].val == LC_PRESET_ALL ?
        HSD_Randi(LC_SHARED_COUNT) : LC_SelectOption(chances, HSD_Randi(100));
    const LedgeRow *row = 0;
    int refresh = LC_CanRefresh(Options_Setup[SETUP_REFRESHES].val, data->refreshes);
    if (data->option == LC_CHARACTER) {
        int planking = !custom_chances && Options_Chances[CHANCE_PRESET].val == LC_PRESET_PLANKING;
        row = PickLedgeRow(data, !refresh ? LEDGE_LAND : planking ? LEDGE_PLANK : LEDGE_EITHER);
        data->option = row ? row->option : LC_SelectShared(chances, HSD_Randi(100));
    }
    data->act_frame = LC_ActFrame(HSD_Randi(100), HSD_Randi((*stc_ftcommon)->cliff_invuln_time + 5),
        (*stc_ftcommon)->cliff_invuln_time + 1);
    data->legal_frames = data->vulnerable_frames = data->option_started = data->elapsed = 0;
    data->followup_started[0] = data->followup_started[1] = 0;
    data->refresh_attacked = 0;
    data->late = data->option == LC_LATE_HOP;
    if (data->late) data->option = LC_HOP;
    data->platform_step = PLATFORM_UP;
    if (data->option == LC_PLATFORM) data->platform = row->action;
    if (data->option == LC_ROUTE) {
        data->route = LedgeRoutes[row->action];
        data->route.jump += HSD_Randi(data->route.more_jump + 1);
        data->route.press += HSD_Randi(data->route.more_press + 1);
    }
    for (int ms = 0; ms < 2; ++ms) {
        data->followup_active[ms] = data->followup_pending[ms] = 0;
        data->return_phase[ms] = 0;
        int action = FollowupActions[Options_Main[OPT_FOLLOWUP].val];
        if (action == CPUACT_RANDOM)
            action = CPUCounterActionsGroundRandom[HSD_Randi(countof(CPUCounterActionsGroundRandom))];
        // A ledgedash row brings what it does on the ground.
        data->followup_action[ms] = row && data->option == LC_DASH ? row->action : action;
        memset(&data->air[ms], 0, sizeof(data->air[ms]));
        int aerial = AirActions[Options_Main[OPT_AIR].val];
        if (aerial == CPUACT_RANDOM) aerial = AirActions[1 + HSD_Randi(countof(AirActions) - 2)];
        data->air[ms].action = data->option == LC_ROUTE ? data->route.action :
            data->option == LC_PLATFORM ? (row->action == PLATFORM_AERIAL ? CPUACT_NAIR : CPUACT_NONE) :
            !row ? aerial : row->option == LC_HOP && row->action == CPUACT_RANDOM ? PickHopAerial() : row->action;
        data->air[ms].lead = HSD_Randi(1000); // A roll until it lets go, which is when it's known who's playing.
    }
    if (!refresh && data->option != LC_ROUTE && IsRefreshOption(data->option, data->air[0].action)) {
        data->option = HSD_Randi(LC_NATIVE_COUNT);
        row = 0;
    }
    static const char *const names[] = {"Getup", "Ledge Jump", "Ledge Roll", "Getup Attack", "Ledge Hop", "Ledgedash"};
    static const char *const hops[] = {"Ledge Hop Neutral Air", "Ledge Hop Forward Air", "Ledge Hop Down Air", "Ledge Hop Back Air", "Ledge Hop Up Air"};
    data->name = !row ? names[data->option] : row->option == LC_HOP && row->action == CPUACT_RANDOM ?
        hops[data->air[0].action - CPUACT_NAIR] : ledge_menu->options[row->row].name;
    data->acting = data->open = 0;
    data->punish_timer = -1;
}
static void ResetAttempt(int success) {
    LedgechaseData *data = Data();
    if (!data->initialized) return;
    int setting = Options_Main[OPT_SIDE].val;
    unsigned random_side = setting == LC_SIDE_RANDOM ? HSD_Randi(2) : 0;
    int next_side = LC_NextSide(setting, data->side, success, random_side);
    event_vars->Savestate_Load_v1(event_vars->savestate, Savestate_Silent);
    // The common savestate restores the complete event userdata too. Keep
    // attempt ownership and the selected side across that baseline restore.
    data->initialized = 1;
    data->side = next_side;
    data->ledge_line = LedgeLine(data->side);
    data->inward = data->side ? -1 : 1;
    if (data->side) Stage_GetRightOfLineCoordinates(data->ledge_line, &data->ledge);
    else Stage_GetLeftOfLineCoordinates(data->ledge_line, &data->ledge);
    for (int player = 0; player < 2; ++player) {
        GOBJ *leader = Fighter_GetGObj(player);
        for (int ms = 0; ms < 2; ++ms) {
            GOBJ *fighter = FighterBody(player, ms);
            if (!fighter) continue;
            if (player) PlaceCPU(fighter, data);
            else PlaceHuman(fighter, data, ms);
            if (ms) SeedFollower(fighter, leader);
        }
    }
    data->refreshes = 0;
    PickOption(data);
    data->reset_timer = -1;
    data->success = 0;
    data->entry_complete = Options_Setup[SETUP_ENTRY].val == LC_ENTRY_SPAWN;
    data->entry_elapsed = data->entry_jump[0] = data->entry_jump[1] = 0;
    data->drop_frames[0] = data->drop_frames[1] = 0;
    Match_CorrectCamera();
}

/* AI is disabled and both raw and processed inputs are controlled. The event
 * runs after CPU input decoding; changing only the raw input would add a frame. */
static void SyncSpecialInput(FighterData *ft) {
    // Grounded special checks read these cached classifications, not down.
    // Replace the earlier decoded input so Down B cannot become a crouch or
    // inherit a stale neutral/side special. Keep the native stick thresholds.
    ft->input.timer_specialhi = ft->input.timer_speciallw =
        ft->input.timer_specials = ft->input.timer_specialn = 255;
    if (!(ft->input.down & PAD_BUTTON_B)) return;
    float x = fabs(ft->input.lstick.X), y = ft->input.lstick.Y;
    ftCommonData *common = *stc_ftcommon;
    if (y >= common->x21c) ft->input.timer_specialhi = 0;
    if (y < -common->x21c) ft->input.timer_speciallw = 0;
    if (x >= common->x218) ft->input.timer_specials = 0;
    if (x < common->x218 && fabs(y) < common->x21c) ft->input.timer_specialn = 0;
}
static void NeutralCPU(GOBJ *cpu) {
    FighterData *ft = cpu->userdata;
    ft->cpu.ai = 15;
    ft->cpu.held = 0;
    ft->cpu.lstickX = ft->cpu.lstickY = ft->cpu.cstickX = ft->cpu.cstickY = 0;
    ft->input.held = ft->input.down = 0;
    ft->input.lstick = ft->input.cstick = (Vec2){0, 0};
    ft->input.trigger = 0;
    SyncSpecialInput(ft);
}
static void QueueInput(GOBJ *cpu, unsigned held, int x, int y) {
    FighterData *ft = cpu->userdata;
    ft->cpu.held = held;
    ft->cpu.lstickX = x;
    ft->cpu.lstickY = y;
    unsigned processed = held;
    if (held & (PAD_TRIGGER_R | PAD_TRIGGER_L)) processed |= 0x80000000u; // HSD_PAD_LR
    ft->input.held = ft->input.down = processed;
    ft->input.lstick = (Vec2){x / 127.f, y / 127.f};
    SyncSpecialInput(ft);
    ft->input.timer_lstick_tilt_x = ft->input.timer_lstick_tilt_y = 0;
    if (processed & 0x80000000u) {
        ft->input.trigger = 1;
        ft->input.timer_trigger_analog = ft->input.timer_trigger_digital = 0;
    }
}
static void RunNativeIASA(GOBJ *cpu) {
    FighterData *ft = cpu->userdata;
    if (ft->flags.dead || ft->flags.freeze || ft->flags.hitlag || ft->dmg.hitlag_frames > 0) return;
    if (ft->cb.IASA) ft->cb.IASA(cpu);
}
static int IsLedgeOption(int state) {
    return state >= ASID_CLIFFCLIMBSLOW && state <= ASID_CLIFFJUMPQUICK2;
}
static void RunLedgeOption(GOBJ *cpu, int option, int inward) {
    FighterData *ft = cpu->userdata;
    if (ft->state_id != ASID_CLIFFWAIT) return;
    // Normal getup requires the native stick-release latch. A neutral first
    // frame arms it; never force an option before that native requirement.
    if ((option == LC_GETUP || option >= LC_HOP) && !ft->state_var.state_var3) return;
    if (option == LC_GETUP) QueueInput(cpu, 0, inward * 127, 0);
    else if (option == LC_JUMP) QueueInput(cpu, PAD_BUTTON_X, 0, 0);
    else if (option == LC_ROLL) QueueInput(cpu, PAD_TRIGGER_R, 0, 0);
    else if (option >= LC_HOP) QueueInput(cpu, 0, -inward * 127, 0);
    else QueueInput(cpu, PAD_BUTTON_A, 0, 0);
    RunNativeIASA(cpu);
    if (IsLedgeOption(ft->state_id)) NeutralCPU(cpu);
}

/* Which of LedgeAerials' moves an action is, or -1. */
static int AerialIndex(int action) {
    static const u8 aerials[] = {CPUACT_NAIR, CPUACT_FAIR, CPUACT_DAIR, CPUACT_BAIR, CPUACT_UAIR};
    for (unsigned i = 0; i < countof(aerials); ++i) if (action == aerials[i]) return i;
    return -1;
}
// How high over the stage and how far in a canceled jump has to get, and how far out its hit can end.
enum { LC_CANCEL_PEAK = 4, LC_CANCEL_INSIDE = 4, LC_HIT_OUTSIDE = -3 };
enum { LC_HIT_DEPTH = -3 }; // How far under the stage the feet can be when an aerial first hits.
enum { FIRST_SPECIAL = 341 }; // Every state from here is the character's own.
enum { LC_LIP_DEPTH = 9 }; // How far under the ledge a stage's side can start sloping in, less a little.
enum { LC_RETURN_LEDGE, LC_RETURN_DROP, LC_RETURN_JUMP, LC_RETURN_DODGE, LC_RETURN_LANDED };
// Fox and Falco share the native blaster motion-state IDs.
enum { LC_BLASTER_START = 344, LC_BLASTER_LOOP, LC_BLASTER_END };
static int IsBlaster(LedgechaseData *data, FighterData *ft) {
    return data->air[ft->flags.ms].action == CPUACT_NEUTRALB && (ft->kind == FTKIND_FOX || ft->kind == FTKIND_FALCO);
}
static int HasLaserPlan(LedgechaseData *data, FighterData *ft) {
    return data->option == LC_HOP && IsBlaster(data, ft) && data->air[ft->flags.ms].laser.jump;
}
static int DelayLaserFastfall(LedgechaseData *data, FighterData *ft) {
    int ms = ft->flags.ms;
    if ((data->option != LC_JUMP && data->option != LC_HOP) || !IsBlaster(data, ft)) return 0;
    if (HasLaserPlan(data, ft)) return data->hop_frame[ms] < data->air[ms].laser.fastfall;
    return !data->air[ms].started || (ft->state_id != LC_BLASTER_END && data->air[ms].loops < 2) ||
        ft->state_id == LC_BLASTER_LOOP;
}
static float HopDropTarget(FighterData *ft, LedgechaseData *data) {
    float hang = ft->phys.pos.Y - data->ledge.Y;
    int action = data->air[ft->flags.ms].action;
    if (data->option != LC_HOP || action == CPUACT_NONE || Options_Setup[SETUP_HEIGHT].val == LC_HOP_ORIGINAL)
        return hang;
    float adjust = Options_Setup[SETUP_ADJUST].val;
    float rise = JumpRise(ft);
    if (!rise) {
        // Animation-driven jumps are not described by the ballistic attrs.
        // Small initial depth profiles retain their native rise; tune in game.
        float extra = ft->kind == FTKIND_PEACH ? 2 : ft->kind == FTKIND_YOSHI ? 6 : 4;
        if (Options_Setup[SETUP_HEIGHT].val == LC_HOP_MEDIUM) extra *= 0.5f;
        extra += adjust;
        if (extra < 0) extra = 0;
        if (extra > 12) extra = 12;
        return hang - extra;
    }
    float peak = action == CPUACT_NEUTRALB && (ft->kind == FTKIND_FALCO || ft->kind == FTKIND_FOX) ? 10 :
        action == CPUACT_DAIR ? 22 : action == CPUACT_FAIR ? 16 : action == CPUACT_UAIR ? 10 : 14;
    if (Options_Setup[SETUP_HEIGHT].val == LC_HOP_MEDIUM) peak += 12;
    peak -= adjust;
    LedgePlatform platform; // Under one it can drift in to, or an aerial would land on it. Yoshi's reach out past the ledge.
    if (SidePlatform(data, &platform) && platform.near < LC_REACHES_PLATFORM && peak > platform.height - LC_UNDER_PLATFORM) peak = platform.height - LC_UNDER_PLATFORM;
    if (peak < 8) peak = 8;
    if (peak > 40) peak = 40;
    return LC_LowDropTarget(hang, rise, peak);
}
static int RunEntry(LedgechaseData *data) {
    int ready = 1;
    for (int ms = 0; ms < 2; ++ms) {
        GOBJ *cpu = FighterBody(1, ms);
        if (!cpu) continue;
        FighterData *ft = cpu->userdata;
        if (ft->state_id == ASID_CLIFFWAIT) {
            ft->state_var.state_var2 = 0x40000000;
            continue;
        }
        ready = 0;
        if (ft->state_id == ASID_CLIFFCATCH) continue;
        if (!ft->phys.air_state) { ResetAttempt(0); return 0; }
        if (Options_Setup[SETUP_ENTRY].val == LC_ENTRY_JUMP && !data->entry_jump[ms]) {
            if (ft->jump.jumps_used > 1) data->entry_jump[ms] = 1;
            else if (ft->state_id == ASID_FALL && CheckHasJump(cpu)) {
                int jumps = ft->jump.jumps_used;
                QueueInput(cpu, PAD_BUTTON_X, 0, 0);
                RunNativeIASA(cpu);
                if (ft->jump.jumps_used > jumps) data->entry_jump[ms] = 1;
                else continue;
            }
        }
        float inside = (ft->phys.pos.X - data->ledge.X) * data->inward;
        float error = inside + EntryOutside(ft);
        QueueInput(cpu, 0, error < -1 ? data->inward * 60 : error > 1 ? -data->inward * 60 : 0, 0);
    }
    if (ready) { data->entry_complete = 1; return 1; }
    if (++data->entry_elapsed >= 240) ResetAttempt(0);
    return 0;
}
/* Pick when the attack goes, on the frame it lets go. */
static void PlanHopAttack(FighterData *ft, LedgechaseData *data) {
    int ms = ft->flags.ms, action = data->air[ms].action, roll = data->air[ms].lead;
    data->air[ms].laser.jump = data->dash[ms].jump = 0;
    if (data->option == LC_DASH && ft->kind <= FTKIND_ROY) {
        int count = 0;
        while (count < LEDGE_DASHES && LedgeDashes[ft->kind][count].jump) ++count;
        if (count) data->dash[ms] = LedgeDashes[ft->kind][roll % count];
    }
    if (data->option != LC_HOP) return;
    if (IsBlaster(data, ft)) {
        int height = Options_Setup[SETUP_LASER].val;
        if (height == LEDGE_LASER_RANDOM) height = 1 + roll % (LEDGE_LASER_COUNT - 1);
        float want[2], adjust = Options_Setup[SETUP_ADJUST].val;
        for (int i = 0; i < 2; ++i) want[i] = LedgeLaser_Heights[height][i] - adjust;
        if (!LedgeLaser_Plan(ft, ft->phys.pos.Y - data->ledge.Y, want, &data->air[ms].laser)) data->air[ms].laser.jump = 0;
    } else if (AerialIndex(action) >= 0 && ft->kind <= FTKIND_ROY)
        data->air[ms].lead = LedgeHop_Lead(LedgeAerials[ft->kind][AerialIndex(action)], roll);
}
/* The stick to be `target` inside the ledge. */
static int DriftTo(FighterData *ft, LedgechaseData *data, float target) {
    float off = (ft->phys.pos.X + ft->phys.self_vel.X * 4 - data->ledge.X) * data->inward - target;
    return off > .5f ? -data->inward * 127 : off < -.5f ? data->inward * 127 : 0;
}
/* The stick under the ledge, where it could go under the stage: in when it's `out` or more from it, and back out once
 * it's about to pass it. Yoshi's, Peach's and Mewtwo's jumps dip before they rise, so they go straight up first. */
static int StickUnderLip(FighterData *ft, LedgechaseData *data, float out) {
    int dips = ft->kind == FTKIND_YOSHI || ft->kind == FTKIND_PEACH || ft->kind == FTKIND_MEWTWO;
    float next = (ft->phys.pos.X + ft->phys.self_vel.X * (dips ? 4 : 2) - data->ledge.X) * data->inward;
    if (dips) out = 4;
    return next > -1 ? -data->inward * 127 : next < -out ? data->inward * 127 : 0;
}
/* Which way to hold on the way up and over. From under the stage it only comes in as far as its side, and back out
 * past it, since every stage's slopes in under the ledge: Final Destination's shoves it out, but Battlefield's
 * leaves it under the stage. Over it, it drifts to
 * where its attack reaches you, or just onto the stage. */
static int HopDrift(FighterData *ft, LedgechaseData *data) {
    float inside = (ft->phys.pos.X - data->ledge.X) * data->inward, speed = ft->phys.self_vel.X * data->inward;
    float height = ft->phys.pos.Y - data->ledge.Y;
    int action = data->air[ft->flags.ms].action, index = AerialIndex(action);
    if (height < -LC_LIP_DEPTH) return StickUnderLip(ft, data, ft->coll_data.ecbCurr_right.X);
    float target = 12;
    if (data->option == LC_HOP && index >= 0) {
        // Forward and neutral airs reach ahead, down and up airs over it, and a back air behind it.
        static const s8 past[] = {-6, -8, -2, 8, -2};
        FighterData *hmn = Fighter_GetGObj(0)->userdata;
        target = (hmn->phys.pos.X - data->ledge.X) * data->inward + past[index];
        if (target < 8) target = 8;
        if (target > 60) target = 60;
    }
    return inside + speed * 3 < target ? data->inward * 127 : 0;
}
/* A fresh press of the trigger just before an aerial lands. It's only while the aerial can't be interrupted,
 * when it can't air dodge. */
static int LCancel(FighterData *ft, LedgechaseData *data) {
    int ms = ft->flags.ms;
    if (data->air[ms].cancelled || !ft->phys.air_state || ft->flags.past_iasa || ft->phys.self_vel.Y >= 0 ||
        ft->state_id < ASID_ATTACKAIRN || ft->state_id > ASID_ATTACKAIRLW) return 0;
    float bottom = ft->phys.pos.Y - data->ledge.Y + ft->coll_data.ecbCurr_bot.Y;
    if ((ft->phys.pos.X - data->ledge.X) * data->inward < 0 || bottom + ft->phys.self_vel.Y * 3 > 0) return 0;
    data->air[ms].cancelled = 1;
    return 1;
}
static int IsRefresh(LedgechaseData *data, FighterData *ft) {
    return data->option == LC_HOP && ft->kind == FTKIND_JIGGLYPUFF && data->air[ft->flags.ms].action == CPUACT_BAIR;
}
/* Jigglypuff's Back Air refresh (ledge_hop.h), from the frame after she lets go until she has the ledge again. */
static void RunRefresh(GOBJ *cpu, LedgechaseData *data) {
    FighterData *ft = cpu->userdata, *hmn = Fighter_GetGObj(0)->userdata;
    LedgeRefresh *plan = &data->refresh;
    int *phase = &data->return_phase[0], frame = data->hop_frame[0], state = ft->state_id;
    float height = ft->phys.pos.Y - data->ledge.Y;
    if (*phase == LC_RETURN_DROP) {
        if (frame < plan->jump || state != ASID_FALL) return;
        QueueInput(cpu, PAD_BUTTON_X, -data->inward * LEDGE_REFRESH_TURN, 0);
        RunNativeIASA(cpu);
        if (ft->jump.jumps_used > data->return_jumps[0]) {
            *phase = LC_RETURN_JUMP;
            NeutralCPU(cpu);
        }
        return;
    }
    float target = LedgeRefresh_Inside((hmn->phys.pos.X - data->ledge.X) * data->inward);
    if (!data->refresh_attacked) {
        QueueInput(cpu, 0, DriftTo(ft, data, target), 0);
        if (frame < plan->attack || ft->facing_direction * data->inward > 0) return;
        QueueInput(cpu, 0, 0, 0);
        ft->cpu.cstickX = data->inward * 127;
        ft->input.cstick = (Vec2){data->inward, 0};
        RunNativeIASA(cpu);
        if (ft->state_id == ASID_ATTACKAIRB) {
            data->refresh_attacked = 1;
            data->refresh_jumps = ft->jump.jumps_used;
            NeutralCPU(cpu);
        }
        return;
    }
    int attacking = state == ASID_ATTACKAIRB;
    if (attacking && ft->state.frame < LedgeAerials[FTKIND_JIGGLYPUFF][3].last) {
        QueueInput(cpu, 0, DriftTo(ft, data, target), 0);
        return;
    }
    int drift = DriftTo(ft, data, -LEDGE_REFRESH_OUT);
    QueueInput(cpu, 0, drift, 0);
    if ((attacking && !ft->flags.past_iasa) || (!attacking && !AirReady(ft))) return;
    int jumped = ft->jump.jumps_used > data->refresh_jumps, falling = ft->phys.self_vel.Y < 0;
    if (plan->back == LEDGE_BACK_JUMP ? jumped : jumped || plan->back == LEDGE_BACK_SING) {
        // Holding down would let go of the ledge, so she only falls to it.
        if (plan->back == LEDGE_BACK_JUMP || !falling || height > (jumped ? 4 : plan->height)) return;
        QueueInput(cpu, PAD_BUTTON_B, 0, 127);
        RunNativeIASA(cpu);
        if (ft->state_id != state) NeutralCPU(cpu);
    } else if (height > plan->height) {
        if (!falling) return;
        QueueInput(cpu, 0, drift, -127); // Under the ledge first, since the jump would go well over it.
        Fighter_PhysAir_CheckFastfall(ft);
    } else {
        // Toward the stage turns her to face it, and Sing doesn't need that.
        QueueInput(cpu, PAD_BUTTON_X, plan->back == LEDGE_BACK_JUMP ? data->inward * LEDGE_REFRESH_TURN : 0, 0);
        RunNativeIASA(cpu);
        if (ft->jump.jumps_used > data->refresh_jumps) QueueInput(cpu, 0, drift, 0);
    }
}
/* Press a move, and whether it came out. */
static int PressMove(GOBJ *cpu, int action, int inward) {
    FighterData *ft = cpu->userdata;
    int state = ft->state_id, facing = ft->facing_direction > 0 ? 127 : -127, cx = 0, cy = 0;
    switch (action) {
        case CPUACT_UPB: QueueInput(cpu, PAD_BUTTON_B, 0, 127); break;
        case CPUACT_DOWNB: QueueInput(cpu, PAD_BUTTON_B, 0, -127); break;
        case CPUACT_NEUTRALB: QueueInput(cpu, PAD_BUTTON_B, 0, 0); break;
        case CPUACT_SIDEBTOWARD: QueueInput(cpu, PAD_BUTTON_B, inward * 127, 0); break;
        case CPUACT_NAIR: QueueInput(cpu, PAD_BUTTON_A, 0, 0); break;
        case CPUACT_FAIR: cx = facing; break;
        case CPUACT_BAIR: cx = -facing; break;
        case CPUACT_UAIR: cy = 127; break;
        case CPUACT_DAIR: cy = -127; break;
    }
    if (cx || cy) {
        QueueInput(cpu, 0, 0, 0);
        ft->cpu.cstickX = cx;
        ft->cpu.cstickY = cy;
        ft->input.cstick = (Vec2){cx / 127.f, cy / 127.f};
    }
    RunNativeIASA(cpu);
    if (ft->state_id == state) return 0;
    NeutralCPU(cpu);
    return 1;
}
/* A delayed ledge hop's second jump, over the stage and once the first is nearly out of height. */
static int LateJump(GOBJ *cpu, LedgechaseData *data, int drift) {
    FighterData *ft = cpu->userdata;
    if (!data->late || data->air[ft->flags.ms].started || ft->jump.jumps_used != data->return_jumps[ft->flags.ms] + 1) return 0;
    if (ft->phys.self_vel.Y > .5f || (ft->phys.pos.X - data->ledge.X) * data->inward < 0) return 0;
    QueueInput(cpu, PAD_BUTTON_X, 0, 0);
    int jumps = ft->jump.jumps_used;
    RunNativeIASA(cpu);
    if (ft->jump.jumps_used > jumps) QueueInput(cpu, 0, drift, 0);
    return 1;
}
/* How much higher its next jump in the air takes it, or 0 if it has none. */
static float NextJumpRise(FighterData *ft) {
    if (ft->jump.jumps_used >= ft->attr.max_jumps) return 0;
    int used = ft->jump.jumps_used - 1;
    if (ft->flags.is_multijump && ft->multi_jump_desc && used > 0 && used < 5)
        return LC_JumpRise(ft->multi_jump_desc->jump_vel_y[used], ft->attr.gravity);
    return JumpRise(ft);
}
/* How many frames it takes to drift back to in front of the ledge. */
static int FramesBack(FighterData *ft, LedgechaseData *data) {
    return LedgeRetreat_FramesBack((data->ledge.X - ft->phys.pos.X) * data->inward, -ft->phys.self_vel.X * data->inward,
        ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base, ft->attr.aerial_drift_max);
}
/* A retreating aerial's drift: in to the ledge until it hits, then out as far as it picked, or as far as it can and
 * still fall onto the ledge. Returns 0 once it's time to go back. */
static int RunRetreat(GOBJ *cpu, LedgechaseData *data) {
    FighterData *ft = cpu->userdata;
    int ms = ft->flags.ms, index = AerialIndex(data->air[ms].action);
    float height = ft->phys.pos.Y - data->ledge.Y, out = (data->ledge.X - ft->phys.pos.X) * data->inward;
    if (data->air[ms].turned) return 0;
    if (!data->air[ms].started || (index >= 0 && !AirReady(ft) && ft->state.frame < LedgeAerials[ft->kind][index].first)) {
        QueueInput(cpu, 0, height < -LC_LIP_DEPTH ? StickUnderLip(ft, data, ft->coll_data.ecbCurr_right.X) : DriftTo(ft, data, 1), 0);
        return 1;
    }
    int left = LedgeRetreat_FramesLeft(height, ft->phys.self_vel.Y, ft->attr.gravity, ft->attr.terminal_velocity,
        LedgeReach_Of(&ft->coll_data).low);
    if (out >= LEDGE_RETREAT_OUT + data->air[ms].lead % LEDGE_RETREAT_ROLLS || FramesBack(ft, data) + LEDGE_RETREAT_SPARE >= left) {
        data->air[ms].turned = 1;
        return 0;
    }
    QueueInput(cpu, 0, -data->inward * 127, 0);
    return 1;
}
/* Fall back to the ledge, from in front of it, jumping again if it's too low. */
static void ReturnToLedge(GOBJ *cpu, LedgechaseData *data) {
    FighterData *ft = cpu->userdata;
    LedgeReach reach = LedgeReach_Of(&ft->coll_data);
    float height = ft->phys.pos.Y - data->ledge.Y, vy = ft->phys.self_vel.Y, fast = ft->attr.fastfall_velocity;
    int drift = DriftTo(ft, data, -LEDGE_REFRESH_OUT);
    if (ft->state_id >= FIRST_SPECIAL && !AirReady(ft)) return; // The stick would steer it: Dolphin Slash goes the other way.
    QueueInput(cpu, 0, drift, 0);
    if (!AirReady(ft) && !ft->flags.past_iasa) return;
    float rise = NextJumpRise(ft);
    if (vy <= .5f && rise > 0 && height + vy < reach.low) {
        // One jump gets a multijumper only part of the way, and anyone else waits until theirs just gets there.
        if (!ft->flags.is_multijump && height + rise > reach.high) return;
        QueueInput(cpu, PAD_BUTTON_X, 0, 0);
        int jumps = ft->jump.jumps_used;
        RunNativeIASA(cpu);
        if (ft->jump.jumps_used > jumps) QueueInput(cpu, 0, drift, 0);
    } else if (vy < 0 && !ft->flags.is_fastfall && height > reach.low + fast && ft->ledge_cooldown * fast < height - reach.low &&
        FramesBack(ft, data) * fast < height - reach.low) {
        QueueInput(cpu, 0, drift, -127); // Only this frame: holding down would let the ledge go by.
        Fighter_PhysAir_CheckFastfall(ft);
    }
}
/* One of LedgeRoutes, from the frame after it lets go. */
static void RunRoute(GOBJ *cpu, LedgechaseData *data) {
    FighterData *ft = cpu->userdata;
    int ms = ft->flags.ms, *phase = &data->return_phase[ms], frame = data->hop_frame[ms];
    const LedgeRoute *route = &data->route;
    int press = route->jump + route->press, onto = route->flags & LEDGE_ROUTE_STAGE;
    if (*phase == LC_RETURN_DROP && route->jump) {
        if (frame < route->jump || !CheckHasJump(cpu)) return;
        QueueInput(cpu, PAD_BUTTON_X, 0, 0);
        RunNativeIASA(cpu);
        if (ft->jump.jumps_used <= data->return_jumps[ms]) return;
        *phase = LC_RETURN_JUMP;
        NeutralCPU(cpu);
    } else if (!data->air[ms].started && route->action != CPUACT_NONE) {
        if (frame < press) {
            if (route->flags & LEDGE_ROUTE_FAST) {
                QueueInput(cpu, 0, 0, -127);
                Fighter_PhysAir_CheckFastfall(ft);
            } else if (route->flags & LEDGE_ROUTE_RETREAT) RunRetreat(cpu, data);
            else QueueInput(cpu, 0, onto ? HopDrift(ft, data) : DriftTo(ft, data, -LEDGE_REFRESH_OUT), 0);
        } else if (PressMove(cpu, route->action, data->inward)) {
            data->air[ms].started = 1;
            *phase = LC_RETURN_JUMP;
        }
    } else if (onto) {
        int drift = HopDrift(ft, data);
        QueueInput(cpu, 0, drift, 0);
        if (ft->phys.self_vel.Y < 0 && AirReady(ft) && (ft->phys.pos.X - data->ledge.X) * data->inward >= 3) {
            QueueInput(cpu, 0, drift, -127);
            Fighter_PhysAir_CheckFastfall(ft);
        }
    } else if (!(route->flags & LEDGE_ROUTE_RETREAT) || !RunRetreat(cpu, data)) ReturnToLedge(cpu, data);
}
/* A double jump up to the side platform, from the frame after it lets go. */
static void RunPlatform(GOBJ *cpu, LedgechaseData *data) {
    FighterData *ft = cpu->userdata;
    LedgePlatform platform;
    int ms = ft->flags.ms, *phase = &data->return_phase[ms];
    float height = ft->phys.pos.Y - data->ledge.Y;
    if (*phase == LC_RETURN_DROP) {
        if (data->hop_frame[ms] < data->platform_jump || !CheckHasJump(cpu)) return;
        // In with it, or Fox doesn't get far enough. Jigglypuff would only go under the stage.
        int in = ft->flags.is_multijump ? 0 : data->inward * 127;
        QueueInput(cpu, PAD_BUTTON_X, in, 0);
        RunNativeIASA(cpu);
        if (ft->jump.jumps_used <= data->return_jumps[ms]) return;
        *phase = LC_RETURN_JUMP;
        QueueInput(cpu, 0, in, 0);
        return;
    }
    if (!SidePlatform(data, &platform)) return;
    int drift = height < -LC_LIP_DEPTH && ft->flags.is_multijump ? StickUnderLip(ft, data, ft->coll_data.ecbCurr_right.X) :
        DriftTo(ft, data, LedgePlatform_Target(&platform));
    // Up beside the ledge with it, where it can hit you on the stage or on the platform.
    if (data->air[ms].action != CPUACT_NONE && !data->air[ms].started && height > -LC_LIP_DEPTH && AirReady(ft)) {
        data->air[ms].started = PressMove(cpu, data->air[ms].action, data->inward);
        return;
    }
    if (ft->flags.is_multijump && ft->phys.self_vel.Y <= .5f && height + ft->coll_data.ecbCurr_bot.Y < platform.height && CheckHasJump(cpu)) {
        int jumps = ft->jump.jumps_used;
        QueueInput(cpu, PAD_BUTTON_X, drift, 0);
        RunNativeIASA(cpu);
        if (ft->jump.jumps_used > jumps) QueueInput(cpu, 0, drift, 0);
        return;
    }
    QueueInput(cpu, 0, drift, 0);
    if (LCancel(ft, data)) ft->cpu.held = PAD_TRIGGER_R;
}
static int GroundReady(FighterData *ft);
/* Back down through the platform, attacking. 0 once there's nothing left of it to do. */
static int RunPlatformDrop(GOBJ *cpu, GOBJ *human, LedgechaseData *data) {
    FighterData *ft = cpu->userdata, *hmn = human->userdata;
    int ms = ft->flags.ms;
    float height = ft->phys.pos.Y - data->ledge.Y;
    if (data->option != LC_PLATFORM || data->platform == PLATFORM_AERIAL || data->platform_step == PLATFORM_DONE) return 0;
    if (!ft->phys.air_state) {
        if (data->platform_step == PLATFORM_FALL || height < LC_ON_PLATFORM) { // It's back on the stage, or missed.
            data->platform_step = PLATFORM_DONE;
            return 0;
        }
        // Only the raw stick: the game counts the crouch's frames itself, then drops through.
        if (GroundReady(ft) || ft->state_id == ASID_SQUAT) ft->cpu.lstickY = -127;
        return 1;
    }
    if (data->platform_step == PLATFORM_UP) {
        if (ft->state_id != ASID_PASS) return 0; // Still on its way up.
        data->platform_step = PLATFORM_FALL;
        float ahead = (hmn->phys.pos.X - ft->phys.pos.X) * ft->facing_direction;
        data->air[ms].action = data->platform == PLATFORM_LASER ? CPUACT_NEUTRALB :
            ahead < -4 ? CPUACT_BAIR : data->air[ms].lead & 1 ? CPUACT_NAIR : ft->kind == FTKIND_JIGGLYPUFF ? CPUACT_FAIR : CPUACT_DAIR;
        data->air[ms].lead = 3 + (data->air[ms].lead >> 1) % 4;
    }
    int action = data->air[ms].action;
    float vy = ft->phys.self_vel.Y, gravity = ft->attr.gravity;
    if (action == CPUACT_NEUTRALB) {
        const Blaster *blaster = BlasterOf(ft);
        if (data->air[ms].started) return 1;
        float shot = LedgeHop_HeightIn(height, vy, gravity, blaster->delay - 1) + blaster->air;
        if (shot <= PLATFORM_LASER_HEIGHT + data->air[ms].lead) data->air[ms].started = PressMove(cpu, action, data->inward);
        return 1;
    }
    LedgeAerial move = LedgeAerials[ft->kind][AerialIndex(action)];
    static const s8 past[] = {-6, -8, -2, 8, -2};
    float to = (hmn->phys.pos.X - data->ledge.X) * data->inward + past[AerialIndex(action)] * ft->facing_direction * data->inward;
    int drift = DriftTo(ft, data, to < PLATFORM_IN ? PLATFORM_IN : to); // Never back off the stage.
    if (!data->air[ms].started && LedgeHop_FramesToLand(height, vy, gravity, ft->attr.fastfall_velocity) <= move.first + data->air[ms].lead) {
        data->air[ms].started = PressMove(cpu, action, data->inward);
        return 1;
    }
    QueueInput(cpu, 0, drift, 0);
    if (data->air[ms].started && vy < 0) {
        QueueInput(cpu, 0, drift, -127);
        Fighter_PhysAir_CheckFastfall(ft);
    }
    if (LCancel(ft, data)) ft->cpu.held = PAD_TRIGGER_R;
    return 1;
}
/* A ledgedash on its own frames (LedgeDashes). 0 once it's late, for one that goes when it can. */
static int RunDash(GOBJ *cpu, LedgechaseData *data) {
    FighterData *ft = cpu->userdata;
    int ms = ft->flags.ms, frame = data->hop_frame[ms];
    LedgeDash dash = data->dash[ms];
    if (!dash.jump || frame > dash.dodge || ft->state_id == ASID_CLIFFCATCH || ft->state_id == ASID_CLIFFWAIT) return 0;
    if (frame < dash.jump) return 1;
    if (frame < dash.dodge) {
        int drift = ft->phys.pos.Y - data->ledge.Y < -LC_LIP_DEPTH ? StickUnderLip(ft, data, 1) : data->inward * 127;
        QueueInput(cpu, frame == dash.jump ? PAD_BUTTON_X : 0, drift, 0);
        if (frame > dash.jump) return 1;
        RunNativeIASA(cpu);
        if (ft->jump.jumps_used <= data->return_jumps[ms]) return 0;
        data->return_phase[ms] = LC_RETURN_JUMP;
        QueueInput(cpu, 0, drift, 0); // Let go of jump right away, as below.
        return 1;
    }
    for (unsigned i = 0; i < countof(LedgeDash_Stick); ++i) {
        if (LedgeDash_Stick[i][0] != dash.angle) continue;
        QueueInput(cpu, PAD_TRIGGER_R, data->inward * LedgeDash_Stick[i][1], -LedgeDash_Stick[i][2]);
        RunNativeIASA(cpu);
    }
    if (ft->state_id != ASID_ESCAPEAIR) return 0;
    data->return_phase[ms] = LC_RETURN_DODGE;
    NeutralCPU(cpu);
    return 1;
}
/* Observe native transitions, including ones consumed between event callbacks.
 * Never change velocity, collision, jump count, or protection to make a return
 * succeed. Each Ice Climber owns a separate sequence. */
static void RunLedgeReturn(GOBJ *cpu, LedgechaseData *data) {
    FighterData *ft = cpu->userdata;
    int *phase = &data->return_phase[ft->flags.ms];
    if (ft->state_id == ASID_CLIFFWAIT && *phase == LC_RETURN_LEDGE) {
        RunLedgeOption(cpu, data->option, data->inward);
        if (ft->state_id == ASID_FALL) {
            *phase = LC_RETURN_DROP;
            data->return_jumps[ft->flags.ms] = ft->jump.jumps_used;
            data->drop_target[ft->flags.ms] = HopDropTarget(ft, data);
            data->drop_frames[ft->flags.ms] = 0;
            data->hop_frame[ft->flags.ms] = 1;
            PlanHopAttack(ft, data);
            data->refresh = LedgeRefresh_Plan(HSD_Randi(LEDGE_REFRESH_ROLLS));
            if (data->option == LC_PLATFORM) { // Fountain's could have moved out of reach since it picked this.
                int last = LastPlatformJump(data, data->platform);
                if (last) data->platform_jump = 2 + data->air[ft->flags.ms].lead % (last - 1);
                else {
                    data->option = LC_HOP;
                    data->air[ft->flags.ms].action = CPUACT_NAIR;
                    data->name = "Ledge Hop Neutral Air";
                }
            }
            NeutralCPU(cpu); // Do not keep the outward release input for physics.
        }
        return; // Drop and jump must be separate simulation frames.
    }
    if (!ft->phys.air_state) {
        *phase = LC_RETURN_LANDED;
        return;
    }
    ++data->hop_frame[ft->flags.ms];
    if (IsRefresh(data, ft) && *phase <= LC_RETURN_JUMP) {
        if (ft->state_id != ASID_CLIFFCATCH && ft->state_id != ASID_CLIFFWAIT) RunRefresh(cpu, data);
        return;
    }
    if (data->option == LC_ROUTE) {
        if (*phase <= LC_RETURN_JUMP && ft->state_id != ASID_CLIFFCATCH && ft->state_id != ASID_CLIFFWAIT) RunRoute(cpu, data);
        return;
    }
    if (data->option == LC_PLATFORM) {
        if (*phase <= LC_RETURN_JUMP && ft->state_id != ASID_CLIFFCATCH && ft->state_id != ASID_CLIFFWAIT) RunPlatform(cpu, data);
        return;
    }
    if (data->option == LC_DASH && *phase <= LC_RETURN_JUMP && RunDash(cpu, data)) return;
    if (*phase == LC_RETURN_DROP) {
        int falling = HasLaserPlan(data, ft) ? data->hop_frame[ft->flags.ms] < data->air[ft->flags.ms].laser.jump :
            ft->phys.pos.Y - data->ledge.Y > data->drop_target[ft->flags.ms];
        if (ft->jump.jumps_used <= data->return_jumps[ft->flags.ms] && ft->state_id == ASID_FALL &&
            falling && ++data->drop_frames[ft->flags.ms] < 60) {
            // Fastfall to the chosen depth. Holding down also prevents an
            // accidental regrab if the native ledge cooldown expires.
            QueueInput(cpu, 0, 0, -127);
            Fighter_PhysAir_CheckFastfall(ft);
            return;
        }
        if (ft->jump.jumps_used <= data->return_jumps[ft->flags.ms] &&
            ft->state_id == ASID_FALL && CheckHasJump(cpu)) {
            QueueInput(cpu, PAD_BUTTON_X, HopDrift(ft, data), 0);
            RunNativeIASA(cpu);
        }
        // Multijump characters use character-specific action states. Observe
        // the consumed jump count instead of assuming JumpAerialF/B IDs.
        if (ft->jump.jumps_used > data->return_jumps[ft->flags.ms]) {
            *phase = LC_RETURN_JUMP;
            // Release immediately after acceptance. Held jump can float with
            // Peach or request another Kirby/Puff jump; animation-driven
            // double jumps do not need the button held to keep their rise.
            QueueInput(cpu, 0, HopDrift(ft, data), 0);
        }
        return;
    }
    if (*phase != LC_RETURN_JUMP) return;
    if (ft->state_id == ASID_CLIFFCATCH || ft->state_id == ASID_CLIFFWAIT) return;
    if (ft->state_id == ASID_ESCAPEAIR) {
        *phase = LC_RETURN_DODGE;
        return;
    }
    float inside = (ft->phys.pos.X - data->ledge.X) * data->inward;
    float height = ft->phys.pos.Y - data->ledge.Y;
    if (data->option == LC_DASH && LC_CanWaveland(inside, height, height + ft->coll_data.ecbCurr_bot.Y)) {
        QueueInput(cpu, PAD_TRIGGER_R, data->inward * 90, -90);
        RunNativeIASA(cpu);
        if (ft->state_id == ASID_ESCAPEAIR) {
            *phase = LC_RETURN_DODGE;
            NeutralCPU(cpu);
        }
    } else {
        int drift = HopDrift(ft, data);
        QueueInput(cpu, 0, drift, 0);
        if (LateJump(cpu, data, drift)) return;
        if (data->option == LC_HOP && ft->phys.self_vel.Y < 0 && inside >= 3 && !DelayLaserFastfall(data, ft)) {
            QueueInput(cpu, 0, drift, -127);
            Fighter_PhysAir_CheckFastfall(ft);
        }
        // Only the raw press: the game's own input check, next, has to see it as a new one.
        if (LCancel(ft, data)) ft->cpu.held = PAD_TRIGGER_R;
    }
}
static int GroundReady(FighterData *ft) {
    return ft->phys.air_state == 0 && (ft->state_id == ASID_WAIT ||
        (ft->state_id == ASID_LANDING && ft->state.frame >= ft->attr.normal_landing_lag));
}
static bool CheckHasJump(GOBJ *cpu) {
    FighterData *ft = cpu->userdata;
    return ft->jump.jumps_used < ft->attr.max_jumps;
}
static int FollowupMatches(FighterData *ft, int state) {
    int current = ft->state_id;
    if (state == ASID_ACTIONABLEGROUND || (state == ASID_ACTIONABLE && !ft->phys.air_state))
        return !ft->phys.air_state && (GroundReady(ft) || current == ASID_WALKSLOW ||
            current == ASID_WALKMIDDLE || current == ASID_WALKFAST || current == ASID_RUN ||
            current == ASID_SQUATWAIT || current == ASID_OTTOTTOWAIT ||
            current == ASID_GUARD || current == ASID_GUARDREFLECT);
    if (state == ASID_ACTIONABLEAIR || state == ASID_ACTIONABLE)
        return ft->phys.air_state && (current == ASID_JUMPF || current == ASID_JUMPB ||
            current == ASID_JUMPAERIALF || current == ASID_JUMPAERIALB ||
            current == ASID_FALL || (current >= ASID_FALLAERIAL && current <= ASID_FALLAERIALB));
    if (state == ASID_ACTIONABLESHIELD)
        return current == ASID_GUARDON || current == ASID_GUARD || current == ASID_GUARDREFLECT ||
            (ft->kind == FTKIND_YOSHI && ft->flags.shield_enable);
    return current == state;
}
static int RunFollowup(GOBJ *cpu, GOBJ *human, int action, int inward) {
    LedgechaseData *data = Data();
    FighterData *ft = cpu->userdata, *hmn = human->userdata;
    int ms = ft->flags.ms;
    // A terminal input can be consumed by the native IASA between event ticks.
    if (data->followup_pending[ms] && ft->state_id != data->followup_state[ms]) {
        NeutralCPU(cpu);
        return 1;
    }
    if (!data->followup_active[ms]) {
        if (!FollowupMatches(ft, ASID_ACTIONABLEGROUND) && ft->state_id != ASID_GUARDON) return 0;
        data->followup_active[ms] = 1;
    }
    if (action == CPUACT_NONE) return 1;
    CPUAction *commands = Lab_CPUActions[action];
    for (CPUAction *command = commands; command->state != 0xFFFF; ++command) {
        if (!FollowupMatches(ft, command->state) || ft->state.frame < command->frameLow ||
            (command->custom_check && !command->custom_check(cpu))) continue;
        int toward = hmn->phys.pos.X > ft->phys.pos.X ? 1 : hmn->phys.pos.X < ft->phys.pos.X ? -1 : inward;
        int dir = 1;
        switch (command->stickDir) {
            case STCKDIR_TOWARD: dir = toward; break;
            case STCKDIR_AWAY: dir = -toward; break;
            case STCKDIR_FRONT: dir = ft->facing_direction; break;
            case STCKDIR_BACK: dir = -ft->facing_direction; break;
            case STICKDIR_RDM: dir = HSD_Randi(2) ? -1 : 1; break;
        }
        QueueInput(cpu, command->input, dir * command->stickX, command->stickY);
        ft->cpu.cstickX = dir * command->cstickX;
        ft->cpu.cstickY = command->cstickY;
        ft->input.cstick = (Vec2){ft->cpu.cstickX / 127.f, ft->cpu.cstickY / 127.f};
        int state = ft->state_id;
        RunNativeIASA(cpu);
        // Some sequences finish by observing a state (for example Spotdodge).
        for (CPUAction *end = commands; end->state != 0xFFFF; ++end)
            if (end->isLast && !end->input && !end->stickX && !end->stickY &&
                !end->cstickX && !end->cstickY && FollowupMatches(ft, end->state) &&
                ft->state.frame >= end->frameLow) {
                NeutralCPU(cpu);
                return 1;
            }
        if (command->isLast) {
            if (ft->state_id != state || (!command->input && !command->stickX &&
                !command->stickY && !command->cstickX && !command->cstickY) ||
                (state == ASID_DASH && !command->input && !command->cstickX && !command->cstickY)) {
                NeutralCPU(cpu);
                return 1;
            }
            data->followup_pending[ms] = 1;
            data->followup_state[ms] = state;
        }
        return 0;
    }
    return 0;
}
static int AirReady(FighterData *ft) {
    return FollowupMatches(ft, ASID_ACTIONABLEAIR) || (ft->phys.air_state && ft->flags.is_multijump &&
        ft->state_id >= 341 && ft->state_id <= 345);
}
/* Whether a ledge hop is over the side platform, or about to be at the top of its jump, with the
 * bottom of its ECB `tuck` over its feet: they hang lower in an aerial. It holds down there to fall
 * through, since an aerial would land on it (ftCo_80096CC8 is only the jumps' and falls'). It's held from
 * the way up, or it'd be a fast fall. */
static int OverPlatform(LedgechaseData *data, FighterData *ft, float tuck) {
    LedgePlatform platform;
    if (data->option != LC_HOP || data->return_phase[ft->flags.ms] != LC_RETURN_JUMP || data->air[ft->flags.ms].started ||
        !ft->phys.air_state || !AirReady(ft) || !SidePlatform(data, &platform)) return 0;
    float inside = (ft->phys.pos.X - data->ledge.X) * data->inward, vy = ft->phys.self_vel.Y;
    float feet = ft->phys.pos.Y - data->ledge.Y + tuck;
    if (inside < platform.near - (vy > 0 ? LC_NEAR_PLATFORM : 0) || inside > platform.far) return 0;
    if (vy > 0) return vy <= ft->attr.gravity * LC_HOLD_DOWN && LedgeHop_Peak(feet, vy, ft->attr.gravity) > platform.height - 2;
    return feet > platform.height - 1;
}
static void RunAirAttack(GOBJ *cpu, GOBJ *human, LedgechaseData *data) {
    FighterData *ft = cpu->userdata, *hmn = human->userdata;
    int ms = ft->flags.ms, action = data->air[ms].action;
    if ((data->option != LC_JUMP && data->option != LC_HOP) || !ft->phys.air_state ||
        data->followup_active[ms] || action == CPUACT_NONE || IsLedgeOption(ft->state_id) ||
        ft->state_id == ASID_CLIFFWAIT || ft->state_id == ASID_CLIFFCATCH || IsRefresh(data, ft)) return;
    int blaster = (ft->kind == FTKIND_FOX || ft->kind == FTKIND_FALCO) && action == CPUACT_NEUTRALB;
    if (data->air[ms].pending && ft->state_id != data->air[ms].state && !AirReady(ft)) {
        data->air[ms].started = 1;
        data->air[ms].pending = 0;
    }
    if (blaster) {
        if (ft->state_id == LC_BLASTER_LOOP && (data->air[ms].last_state != LC_BLASTER_LOOP ||
            ft->state.frame < data->air[ms].last_frame)) ++data->air[ms].loops;
        data->air[ms].last_state = ft->state_id;
        data->air[ms].last_frame = ft->state.frame;
    }
    if (data->air[ms].started) {
        if (action != CPUACT_NEUTRALB) return;
        // Native blaster IASA accepts fresh B presses during its script's loop
        // window. Feed pulses throughout start/first loop; release in the
        // second loop so the native animation ends after two shots.
        if (blaster && (data->air[ms].loops >= 2 || ft->state_id == LC_BLASTER_END)) return;
        if (!blaster || ft->state_id == LC_BLASTER_START || ft->state_id == LC_BLASTER_LOOP || AirReady(ft)) {
            int press = !(data->air[ms].repeat_tick++ & 1);
            QueueInput(cpu, press ? PAD_BUTTON_B : 0, data->inward * 127, 0);
            // A fresh neutral special must keep a neutral stick for selection.
            if (AirReady(ft)) QueueInput(cpu, press ? PAD_BUTTON_B : 0, 0, 0);
            if (press) RunNativeIASA(cpu);
        }
        return;
    }
    if (!AirReady(ft)) return;
    if (action != CPUACT_NEUTRALB && ft->phys.self_vel.Y <= ft->attr.gravity * 2 && OverPlatform(data, ft, ft->flags.is_multijump ? 0 : PLATFORM_TUCK_NAIR)) return;
    float inside = (ft->phys.pos.X - data->ledge.X) * data->inward;
    float height = ft->phys.pos.Y - data->ledge.Y;
    // Cancelling an animation-driven jump below the lip can kill its rise.
    // Start hop attacks only when rising with the origin and ECB over stage.
    int index = AerialIndex(action);
    if (HasLaserPlan(data, ft)) {
        // Their jump goes on rising through the blaster, so it can go from under the ledge.
        if (data->return_phase[ms] != LC_RETURN_JUMP || data->hop_frame[ms] < data->air[ms].laser.press) return;
    } else if (data->option == LC_HOP && index >= 0 && HasAnimatedJump(ft)) {
        // These jumps speed up as they go, and an aerial cancels one at the speed it has. So it goes on the first
        // frame that still gets it onto the stage, with the hit out before it lands.
        LedgeAerial move = LedgeAerials[ft->kind][index];
        float vy = ft->phys.self_vel.Y, vx = ft->phys.self_vel.X * data->inward, gravity = ft->attr.gravity;
        float accel = ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base, most = ft->attr.aerial_drift_max;
        int lands = LedgeHop_FramesToLand(height, vy, gravity, ft->attr.fastfall_velocity), last = move.last < lands ? move.last : lands;
        if (data->return_phase[ms] != LC_RETURN_JUMP || vy <= 0 || LedgeHop_Peak(height, vy, gravity) < LC_CANCEL_PEAK ||
            lands < move.first + 1 + data->air[ms].lead % 3 || LedgeHop_HeightIn(height, vy, gravity, move.first) < LC_HIT_DEPTH ||
            LedgeHop_InsideIn(inside, vx, accel, most, last) < LC_HIT_OUTSIDE || LedgeHop_InsideIn(inside, vx, accel, most, lands) < LC_CANCEL_INSIDE) return;
    } else if (data->option == LC_HOP && index >= 0 && ft->kind <= FTKIND_ROY && JumpRise(ft) > 0) {
        if (data->late && ft->jump.jumps_used <= data->return_jumps[ms] + 1 && CheckHasJump(cpu)) return;
        // An aerial keeps the jump's speed too. It goes when what's left of the hop is its startup and then the
        // frames it should be out, once its first hit would be over the stage.
        LedgeAerial move = LedgeAerials[ft->kind][index];
        float vy = ft->phys.self_vel.Y, gravity = ft->attr.gravity;
        if (data->return_phase[ms] != LC_RETURN_JUMP) return;
        if (LedgeHop_FramesToLand(height, vy, gravity, ft->attr.fastfall_velocity) > move.first + data->air[ms].lead ||
            LedgeHop_HeightIn(height, vy, gravity, move.first) < LC_HIT_DEPTH ||
            LedgeHop_InsideIn(inside, ft->phys.self_vel.X * data->inward, ft->attr.aerial_drift_stick_mult + ft->attr.aerial_drift_base,
                ft->attr.aerial_drift_max, move.first) < 0) return;
    } else {
        if (inside < 1 || height < 0 || height + ft->coll_data.ecbCurr_bot.Y < 0) return;
        if (data->option == LC_HOP && (data->return_phase[ms] != LC_RETURN_JUMP || height < 4 || ft->phys.self_vel.Y <= 0)) return;
    }
    for (CPUAction *command = Lab_CPUActions[action]; command->state != 0xFFFF; ++command) {
        if (command->state != ASID_ACTIONABLEAIR && command->state != ASID_ACTIONABLE) continue;
        int toward = hmn->phys.pos.X > ft->phys.pos.X ? 1 : hmn->phys.pos.X < ft->phys.pos.X ? -1 : data->inward;
        int dir = command->stickDir == STCKDIR_TOWARD ? toward : command->stickDir == STCKDIR_AWAY ? -toward :
            command->stickDir == STCKDIR_FRONT ? ft->facing_direction : command->stickDir == STCKDIR_BACK ? -ft->facing_direction : 1;
        QueueInput(cpu, command->input, dir * command->stickX, command->stickY);
        ft->cpu.cstickX = dir * command->cstickX;
        ft->cpu.cstickY = command->cstickY;
        ft->input.cstick = (Vec2){ft->cpu.cstickX / 127.f, ft->cpu.cstickY / 127.f};
        int state = ft->state_id;
        RunNativeIASA(cpu);
        if (ft->state_id != state) {
            data->air[ms].started = 1;
            data->air[ms].pending = 0;
            QueueInput(cpu, 0, data->inward * 127, 0);
        } else {
            data->air[ms].pending = 1;
            data->air[ms].state = state;
        }
        return;
    }
}
/* Whether the CPU let go and took the ledge back, both of them for Ice Climbers. */
static int TookLedgeBack(LedgechaseData *data) {
    for (int ms = 0; ms < 2; ++ms) {
        GOBJ *fighter = FighterBody(1, ms);
        if (!fighter) continue;
        int state = ((FighterData *)fighter->userdata)->state_id;
        if (data->return_phase[ms] != LC_RETURN_JUMP || (state != ASID_CLIFFCATCH && state != ASID_CLIFFWAIT)) return 0;
    }
    return 1;
}
static void FastfallJump(GOBJ *cpu) {
    FighterData *ft = cpu->userdata;
    if (ft->flags.dead || ft->flags.freeze || ft->flags.hitlag || ft->dmg.hitlag_frames > 0) return;
    if (!ft->phys.air_state || ft->phys.self_vel.Y >= 0) return;
    QueueInput(cpu, 0, 0, -127);
    Fighter_PhysAir_CheckFastfall(ft);
}
static int WasHit(FighterData *ft) {
    return ft->flags.hitstun || (ft->dmg.hitlag_frames > 0 && ft->flags.hitlag_victim) ||
        (ft->state_id >= ASID_CAPTUREPULLEDHI && ft->state_id <= ASID_CAPTUREFOOT) ||
        (ft->state_id >= ASID_DAMAGEHI1 && ft->state_id <= ASID_DAMAGEFLYROLL);
}

/* With Recovery Punish Timing On, what a hit or a grab got the CPU out of. A recovery move already said it itself. */
static void ShowHit(LedgechaseData *data) {
    if (data->hit_shown || !TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH)) return;
    int ply = ((FighterData *)Fighter_GetGObj(0)->userdata)->ply;
    if (!data->option_started) event_vars->Message_Display(OSD_Miscellaneous, ply, MSGCOLOR_GREEN, "Hanging\non the Ledge");
    else if (!data->open) event_vars->Message_Display(OSD_Miscellaneous, ply, MSGCOLOR_GREEN, "%s\nFrame %d", data->name, data->acting);
    else event_vars->Message_Display(OSD_Miscellaneous, ply, MSGCOLOR_GREEN, "%s\nFrame %d: open for %d", data->name, data->acting, data->open);
}
static void Hits_After(GOBJ *gobj) { Data()->hit_shown = Hits_Show(); }

void Event_Init(GOBJ *gobj) {
    LedgechaseData *data = gobj->userdata;
    EventDesc *desc = data->desc;
    memset(data, 0, sizeof(*data));
    data->desc = desc;
    data->reset_timer = data->punish_timer = -1;
    LoadLedgeRows();
    static const unsigned fields[] = {TM_LEDGECHASE_SIDE, TM_LEDGECHASE_CPU_100,
        TM_LEDGECHASE_PLAYER_PERCENT, TM_LEDGECHASE_DISTANCE, TM_LEDGECHASE_CPU_COLOR, TM_LEDGECHASE_CPU_ACTION, TM_LEDGECHASE_AIR_ATTACK};
    for (int i = OPT_SIDE; i < OPT_SETUP; ++i) {
        Options_Main[i].val = TM_GetSetting(TM_SETTING_LEDGECHASE, fields[i - OPT_SIDE]);
        Options_Main[i].val_prev = Options_Main[i].val;
    }
    static const unsigned setup_fields[] = {TM_LEDGECHASE_ENTRY, TM_LEDGECHASE_HOP_HEIGHT};
    for (int i = 0; i < SETUP_ADJUST; ++i) {
        Options_Setup[i].val = TM_GetSetting(TM_SETTING_LEDGECHASE, setup_fields[i]);
        Options_Setup[i].val_prev = Options_Setup[i].val;
    }
    Options_Setup[SETUP_ADJUST].val = Options_Setup[SETUP_ADJUST].val_prev = 0;
    Options_Setup[SETUP_LASER].val = TM_GetSetting(TM_SETTING_LEDGECHASE, TM_LEDGECHASE_LASER);
    Options_Setup[SETUP_LASER].val_prev = Options_Setup[SETUP_LASER].val;
    Options_Setup[SETUP_REFRESHES].val = Options_Setup[SETUP_REFRESHES].val_prev =
        LoadMore(MORE_REFRESHES, MORE_REFRESHES_BITS) ^ LC_REFRESHES_DEFAULT;
    Options_Chances[CHANCE_PRESET].val = LoadMore(MORE_PLANKING, MORE_PLANKING_BITS) ? LC_PRESET_PLANKING :
        TM_GetSetting(TM_SETTING_LEDGECHASE, TM_LEDGECHASE_PRESET);
    ApplyPreset(Options_Chances[CHANCE_PRESET].val);
    for (unsigned i = 0; i < countof(Options_Chances); ++i) Options_Chances[i].val_prev = Options_Chances[i].val;
    Options_Main[OPT_PUNISH].val = Options_Main[OPT_PUNISH].val_prev = !!TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH);
    StageSwap_Init();
    GObj_AddProc(gobj, Hits_Before, HITS_BEFORE_STEP);
    GObj_AddProc(gobj, Hits_After, HITS_AFTER_STEP);
    event_vars->set_cpu_invincibility_overlay(&Options_Main[OPT_COLOR].val);
}
void Event_Think(GOBJ *gobj) {
    if (Pause_CheckStatus(1) == 2) return;
    LedgechaseData *data = gobj->userdata;
    if (!data->initialized) {
        event_vars->Savestate_Save_v1(event_vars->savestate, Savestate_Silent);
        data->initialized = 1;
        ResetAttempt(0);
    }
    GOBJ *human = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    FighterData *hmn = human->userdata, *ft = cpu->userdata;
    HSD_Pad *pad = PadGetMaster(hmn->pad_index);
    if (pad->down & HSD_BUTTON_DPAD_LEFT) { ResetAttempt(0); return; }
    int frozen = 0;
    for (int ms = 0; ms < 2; ++ms) {
        GOBJ *fighter = FighterBody(1, ms);
        if (fighter) {
            FighterData *body = fighter->userdata;
            NeutralCPU(fighter);
            if (body->flags.freeze || body->flags.hitlag || body->dmg.hitlag_frames > 0) frozen = 1;
        }
    }
    if (data->reset_timer >= 0) {
        if (!frozen && --data->reset_timer <= 0) ResetAttempt(data->success);
        return;
    }
    for (int ms = 0; ms < 2; ++ms) {
        GOBJ *fighter = FighterBody(1, ms);
        if (fighter && WasHit(fighter->userdata)) {
            data->success = 1;
            data->reset_timer = LC_HIT_RESET_DELAY;
            ShowHit(data);
            SFX_Play(0xAD);
            return;
        }
    }
    // Native procAnim/procIASA skip flags.freeze as well as hitlag. Keep the
    // attempt and feedback clocks frozen for either Ice Climber body.
    if (frozen) return;
    for (int player = 0; player < 2; ++player) {
        for (int ms = 0; ms < 2; ++ms) {
            GOBJ *fighter = FighterBody(player, ms);
            if (fighter && ((FighterData *)fighter->userdata)->flags.dead) { ResetAttempt(0); return; }
        }
    }
    if (!data->entry_complete) { RunEntry(data); return; }
    if (TookLedgeBack(data)) { ++data->refreshes; PickOption(data); }
    if (!data->option_started) {
        if (ft->state_id == ASID_CLIFFWAIT) {
            ft->state_var.state_var2 = 0x40000000; // Native float hang timeout = 2.0f.
            int manual_return = data->option >= LC_HOP;
            int legal = (data->option != LC_GETUP && !manual_return) || ft->state_var.state_var3;
            if (legal && LC_ReadyToAct(&data->legal_frames, &data->vulnerable_frames,
                                     event_vars->is_protected(cpu), data->act_frame)) {
                for (int ms = 0; ms < 2; ++ms) {
                    GOBJ *fighter = FighterBody(1, ms);
                    if (fighter) {
                        if (manual_return) RunLedgeReturn(fighter, data);
                        else RunLedgeOption(fighter, data->option, data->inward);
                    }
                }
            }
        }
        if (IsLedgeOption(ft->state_id) || data->return_phase[0] != LC_RETURN_LEDGE) data->option_started = data->acting = 1;
    } else {
        int all_finished = 1;
        ++data->acting;
        if (!event_vars->is_protected(cpu)) ++data->open;
        for (int ms = 0; ms < 2; ++ms) {
            GOBJ *fighter = FighterBody(1, ms);
            if (!fighter) continue;
            FighterData *sub = fighter->userdata;
            if (data->option >= LC_HOP && !data->followup_active[ms])
                RunLedgeReturn(fighter, data);
            else if (sub->state_id == ASID_CLIFFWAIT) RunLedgeOption(fighter, data->option, data->inward);
            if (data->option == LC_JUMP && !data->followup_active[ms] && !DelayLaserFastfall(data, sub)) FastfallJump(fighter);
            RunAirAttack(fighter, human, data);
            if (data->air[ms].action != CPUACT_NEUTRALB && OverPlatform(data, ft, ft->coll_data.ecbCurr_bot.Y))
                ft->cpu.lstickY = -127;
            if (RunPlatformDrop(fighter, human, data)) { all_finished = 0; continue; }
            if (!data->followup_started[ms])
                data->followup_started[ms] = RunFollowup(fighter, human, data->followup_action[ms], data->inward);
            if (!data->followup_started[ms] || !GroundReady(sub)) all_finished = 0;
        }
        if (all_finished && data->punish_timer < 0) data->punish_timer = LC_PUNISH_WINDOW;
        if (data->punish_timer >= 0 && --data->punish_timer <= 0) { ResetAttempt(0); return; }
    }
    if (++data->elapsed >= LC_ATTEMPT_LIMIT + (*stc_ftcommon)->cliff_invuln_time) ResetAttempt(0);
}

static void ChangePreference(unsigned field, int value, int reset) {
    TM_SetSetting(TM_SETTING_LEDGECHASE, field, value);
    if (reset) ResetAttempt(0);
}
static void ChangeSide(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_SIDE, value, 1); }
static void ChangeCPUPercent(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_CPU_100, value, 1); }
static void ChangePlayerPercent(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_PLAYER_PERCENT, value, 1); }
static void ChangeDistance(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_DISTANCE, value, 1); }
static void ChangeColor(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_CPU_COLOR, value, 0); }
static void ChangeFollowup(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_CPU_ACTION, value, 1); }
static void ChangeAirAttack(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_AIR_ATTACK, value, 1); }
static void ChangeEntry(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_ENTRY, value, 1); }
static void ChangeHopHeight(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_HOP_HEIGHT, value, 1); }
static void ChangeDropAdjust(GOBJ *menu, int value) { ResetAttempt(0); }
static void ChangeLedgeRow(GOBJ *menu, int value) { SaveLedgeRows(); ResetAttempt(0); }
static void ChangeLaser(GOBJ *menu, int value) { ChangePreference(TM_LEDGECHASE_LASER, value, 1); }
static void ChangeRefreshes(GOBJ *menu, int value) { SaveMore(MORE_REFRESHES, MORE_REFRESHES_BITS, value ^ LC_REFRESHES_DEFAULT); ResetAttempt(0); }
static void ChangePreset(GOBJ *menu, int value) {
    ApplyPreset(value);
    SaveMore(MORE_PLANKING, MORE_PLANKING_BITS, value == LC_PRESET_PLANKING);
    // An older T14 build reads Planking as Character Options Only.
    ChangePreference(TM_LEDGECHASE_PRESET, value < LC_PRESET_SAVED ? value : LC_PRESET_CHARACTER, 1);
}
/* The global setting: eventMenu.dat tints and draws it (recovery_punish_game.c). */
static void ChangeRecoveryPunish(GOBJ *menu, int value) { TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH, value); }
static void StageSwap_BeforeRestart(void) { event_vars->set_cpu_invincibility_overlay(0); }
static void Exit(GOBJ *menu) {
    event_vars->set_cpu_invincibility_overlay(0);
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}
