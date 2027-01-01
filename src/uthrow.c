/* Fox Upthrow Followup Practice: grab the CPU next to you, up throw it, and hit it or
 * regrab it before it can act. Its percent goes up through a range you pick. Or the CPU
 * plays Fox, and shows you the fastest up air there is.
 * docs/FOX-UPTHROW-FOLLOWUPS.md. */
#include "../MexTK/mex.h"
#include "events.h"
#include "stage_points.h"
#include "event_osds.h"
#include "practice_clock.h"
#include "input_display.h"
#include "jump_lines.h"
#include "action_cues.h"
#include "recovery_punish.h" // The fuse's size and colors.
#include "uthrow_data.h"
#include "uthrow_best.h"
#include "uthrow_reach.h"

static void OfferFox(void);
static int FirstTrue(int angle);
#include "match_swap.h"

#define MOST_PERCENT 200
#define NO_END (MOST_PERCENT + 1)
#define MOST_LIVE 999      // With no End Percent it stops going up here.
#define MOST_ANGLE 90      // The stick all the way sideways. Past it, DI goes back down.
#define MOST_TURN 18.f     // What that turns the launch by, in degrees.
#define DEADZONE .2875f    // The game reads less stick than this as none.
#define STICK 127
#define PAD_LR 0x80000000u // Either trigger, as the game reads them.
#define LATE_FRAMES 30     // It's over once the CPU could have acted for this long, as in Grabs-ercise's Hit mode,
#define DONE_FRAMES 15     // or this long after it lands or dies, if that's sooner.
#define SPOILED_FRAMES 30  // Or after you hit it, or threw it another way.
#define LATE_GREEN 4       // Connected's colors, by frames after the CPU could act.
#define LATE_YELLOW 8
#define WEAK_UNTIL 10      // The up air's frames up to here are its weak first hit.
#define LONGEST 900        // It should have landed or died by now.
#define THROW_DAMAGE 2.f
#define PLATFORM_ABOVE 5.f // A landing this far over where you threw it goes on.
#define TECH_PRESS_AGO 10  // As in Grabs-ercise's TechInputs, and so are these. This stick
#define TECH_STICK 40      // rolls, but doesn't wiggle it out of its tumble.
#define LAND_FRAMES 4
#define LAND_BELOW 10.f
#define COMBO_FRAMES 4     // Up can come this long after left or right, for both together.
#define REPEAT_AFTER 14    // Held, the angle keeps going from here,
#define REPEAT_EVERY 2
#define EDGE_ROOM 4.f
#define EARLY_FRAMES 10    // A jump or an attack pressed this long before you can act counts as trying to.
#define TAP_JUMP .6625f    // How far up the stick jumps, and the C-stick attacks.
#define SHOW_WAIT 30       // Before the CPU, playing Fox, grabs.
#define YELLOW_FRAMES 4    // Before you can act. It's the last of the fuse too.
#define GREEN_FRAMES 2     // As long as Actionable Yellow>Green's.
#define FUSE_DROP 5.f        // The fuse is under his feet: his lasers and the CPU would cover it over him.
#define FADE_FRAMES 20     // The up air's glow is gone this long after its first frame.
#define UPAIR_UNIT .8f     // Its fuse's frames are twice as wide as the throw's, since there are fewer.
#define SHOW_HOLD 6        // It holds what it presses this long, or you'd never see it.
#define DPAD_SIDES (HSD_BUTTON_DPAD_LEFT | HSD_BUTTON_DPAD_RIGHT)
#define DPAD_BUTTONS (DPAD_SIDES | HSD_BUTTON_DPAD_DOWN | HSD_BUTTON_DPAD_UP)
#define UTHROW_CARRY_TAG 0x55746872 /* "Uthr" */

static void Exit(GOBJ *menu);
static void ResetStats(GOBJ *menu);
static void ChangeStart(GOBJ *menu, int value);
static void ChangeFirst(GOBJ *menu, int value);
static void ChangeEnd(GOBJ *menu, int value);
static void ChangeCap(GOBJ *menu, int value);
static void ChangeRepeat(GOBJ *menu, int value);
static void ChangePosition(GOBJ *menu, int value);
static void ChangeDI(GOBJ *menu, int value);
static void ChangeAngle(GOBJ *menu, int value);
static void ChangeDisplay(GOBJ *menu, int value);
static void ChangeCPU(GOBJ *menu, int value);
static void ChangeTech(GOBJ *menu, int value);
static void ChangeShow(GOBJ *menu, int value);
static void ShowOverlay(void);

// Menu -----------------------------------------------------------------------

enum { POS_CENTER, POS_FAR_LEFT, POS_LEFT, POS_RIGHT, POS_FAR_RIGHT, POS_ON_LEFT, POS_ON_TOP, POS_ON_RIGHT, POS_UNDER_LEFT, POS_UNDER_RIGHT };
static const char *const position_names[TM_UT_POSITION_COUNT][2] = {
    {"Center", "Center"}, {"Far Left", "Far Left"}, {"Center Left", "Center Left"}, {"Center Right", "Center Right"},
    {"Far Right", "Far Right"}, {"On Left Plat", "On Left Plat (N/A)"}, {"On Top Plat", "On Top Plat (N/A)"},
    {"On Right Plat", "On Right Plat (N/A)"}, {"Under Left Plat", "Under Left Plat (N/A)"}, {"Under Right Plat", "Under Right Plat (N/A)"},
};
static const char *positions_shown[TM_UT_POSITION_COUNT];
static const float ground_x[] = {0, -70, -35, 35, 70};
enum { DI_ANGLE, DI_RANDOM };
static const char *di_names[] = {"Set Angle", "Random"};
static const char *cpu_names[TM_UT_CPU_COUNT] = {"None", "Jump", "Air Dodge", "Neutral Air", "Forward Air", "Back Air", "Up Air", "Down Air", "Down B", "Up B"};
static const char *tech_names[TM_UT_TECH_COUNT] = {"Mix", "Tech in Place", "Tech Left", "Tech Right", "Missed Tech", "Miss > Attack"};
enum {
    OPT_SWAP, OPT_SHOW, OPT_START, OPT_FIRST, OPT_END, OPT_CAP, OPT_REPEAT, OPT_POSITION, OPT_DI, OPT_ANGLE, OPT_CPU, OPT_TECH, OPT_DISPLAY, OPT_OSDS,
    OPT_THROW_OVERLAY, OPT_UPAIR_OVERLAY, OPT_DOUBLE_JUMP, OPT_SUPPRESS, OPT_RESET, OPT_HELP, OPT_EXIT, OPT_COUNT
};
static EventOption Options_Help[] = {
    {
        .kind = OPTKIND_INFO,
        .name = "How Long the Up Throw Lasts",
        .desc = {"It goes by the weight of who you throw: 21 frames on",
                 "Pichu, 29 on Fox, 38 on Mario and 45 on Bowser. Their",
                 "percent doesn't change it. It only keeps them in hitstun",
                 "longer, about 1 more frame for every 8%."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "D-Pad",
        .desc = {"Down: start over from the Start Percent.",
                 "Left/Right: next position.",
                 "Hold Up and press Left/Right: turn the CPU's DI.",
                 "If it was Random, it's that angle from then on."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "The Table",
        .desc = {"Every frame counts from 1 on the first one you can act on",
                 "after the throw, so you can see where you lose time. Both",
                 "rows are for the same throw, your last one. CPU Actionable",
                 "is how long you have until it can act or lands."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Simulated Best Upair",
        .desc = {"When a perfect up air jumps, double jumps, starts and",
                 "lands its strong hit. With a - there, it doesn't do that.",
                 "Connected is yellow if even that's too late, and None if",
                 "nothing can hit."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Your Attempt's Colors",
        .desc = {"Cyan is as good as the best one's, green up to 2f off,",
                 "yellow up to 5f, and red. Jump/Attack is your jump or an",
                 "attack on the ground, and under it is which attack, or how",
                 "early you pressed it if that was before you could act."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Connected",
        .desc = {"The frame you hit it on, by the up air's strong second",
                 "hit. Cyan is before the CPU can act, green up to 4f",
                 "after, yellow up to 8f, then red. Weak means only the",
                 "first hit landed, which doesn't count."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Show Best Uair",
        .desc = {"The CPU plays Fox and does the best up air on every",
                 "percent in your range. The D-pad and menu still work.",
                 "It's worked out for flat ground, so platforms and the",
                 "CPU's Behavior can get in its way."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "DI",
        .desc = {"The angle is where it holds the stick: 0 is straight",
                 "up, which is no DI, and 90 is all the way sideways,",
                 "the most there is. That turns the throw 18 degrees.",
                 "Under 17 the game doesn't read any DI."},
    },
};
static EventMenu Menu_Help = {
    .name = "Fox Upthrow Followup Practice Help",
    .option_num = countof(Options_Help),
    .options = Options_Help,
};
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_MENU,
        .name = "Change Characters/Stage",
        .desc = {"Pick the CPU's character and a legal stage, then",
                 "restart once with both. You're always Fox."},
        .menu = &MatchSwap_Menu,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Show Best Uair",
        .OnChange = ChangeShow,
        .desc = {"Let the CPU play Fox, to show you the fastest up air",
                 "there is on each percent and DI. None of it counts for",
                 "your score. This isn't saved."},
    },
    {
        .kind = OPTKIND_INT,
        .name = "Start Percent",
        .value_num = MOST_PERCENT + 1,
        .format = "%d%%",
        .OnChange = ChangeStart,
        .desc = {"The CPU's percent on the first throw. D-pad/C-stick:",
                 "10 at a time. Changing it turns Start at First True Upair",
                 "off. This isn't saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Start at First True Upair",
        .OnChange = ChangeFirst,
        .desc = {"Set the Start Percent to this character's first one where",
                 "a perfect up air's strong hit lands before the CPU can",
                 "act, by your DI Angle. With none, like Mario, it's 0%.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_INT,
        .name = "End Percent",
        .value_num = NO_END + 1,
        .val = NO_END,
        .format = "No End",
        .OnChange = ChangeEnd,
        .desc = {"After this percent it goes back to the Start Percent.",
                 "Past 200% is No End. Changing it turns End at Last",
                 "Followup off. This isn't saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "End at Last Followup",
        .val = 1,
        .OnChange = ChangeCap,
        .desc = {"Set the End Percent to this character's first one where",
                 "a perfect full hop, double jump up air can't hit in time.",
                 "Off: there's no end, unless you set one.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_INT,
        .name = "Repeat",
        .value_min = 1,
        .value_num = 100,
        .val = 1,
        .format = "%d",
        .OnChange = ChangeRepeat,
        .desc = {"How many throws at each percent before the next one.",
                 "This isn't saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Position",
        .value_num = TM_UT_POSITION_COUNT,
        .values = positions_shown,
        .OnChange = ChangePosition,
        .desc = {"Where you both stand. D-pad left/right changes it too.",
                 "A stage without that platform uses the ground.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "CPU DI",
        .value_num = countof(di_names),
        .values = di_names,
        .OnChange = ChangeDI,
        .desc = {"Set Angle: it DIs by the DI Angle every time.",
                 "Random: a new angle each throw, which the DI Display",
                 "shows before you grab. This isn't saved."},
    },
    {
        .kind = OPTKIND_INT,
        .name = "DI Angle",
        .value_min = -MOST_ANGLE,
        .value_num = MOST_ANGLE * 2 + 1,
        .format = "%d (No DI)",
        .OnChange = ChangeAngle,
        .desc = {"Where it holds the stick, from straight up at 0 to 90",
                 "left (negative) or right, the most DI there is. In game,",
                 "hold D-pad up and press left/right. This isn't saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "CPU Behavior",
        .value_num = TM_UT_CPU_COUNT,
        .values = cpu_names,
        .OnChange = ChangeCPU,
        .desc = {"What the CPU does as soon as it can act after the throw",
                 "or a hit. An air dodge comes a frame later, since it has",
                 "to wiggle out of its tumble. This setting is saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "CPU Platform Tech",
        .value_num = TM_UT_TECH_COUNT,
        .values = tech_names,
        .OnChange = ChangeTech,
        .desc = {"What the CPU does when it lands on a platform over you.",
                 "The throw goes on until it can act again, so you can go",
                 "up and punish it. Mix is any of the others.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "DI Display",
        .val = 1,
        .OnChange = ChangeDisplay,
        .desc = {"Show the stick the CPU will DI the next throw with,",
                 "at the top of the screen. This setting is saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Event OSDs",
        .val = 1,
        .OnChange = ChangeDisplay,
        .desc = {"Show how many frames you have to punish the throw, and a",
                 "table of the frames you jumped, double jumped, up aired",
                 "and hit it on next to the best there is. It's saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Upthrow Overlay",
        .val = 1,
        .OnChange = ChangeDisplay,
        .desc = {"Fox turns yellow for the last 4 frames of his up throw,",
                 "then green when you can act. The fuse under him burns",
                 "down to that frame. This setting is saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Upair Overlay",
        .val = 1,
        .OnChange = ChangeDisplay,
        .desc = {"Once you jump, Fox bursts magenta on the first frame an",
                 "up air would land its strong hit, and fades the longer",
                 "you take. The fuse under him burns down to that frame,",
                 "then through your up air's hits. It's saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump Height",
        .val = 1,
        .OnChange = ChangeDisplay,
        .desc = {"In the air, a line where your double jump would peak.",
                 "Once you jump, it stays there until you land. It goes",
                 "by this row here, not the global one. It's saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Suppress Global OSDs",
        .OnChange = ChangeDisplay,
        .desc = {"Hide global OSDs during this event only.",
                 "Event OSDs keep their own On/Off setting.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_FUNC,
        .name = "Reset Stats",
        .desc = {"Start the score and the timer over."},
        .OnSelect = ResetStats,
    },
    {
        .kind = OPTKIND_MENU,
        .name = "Help",
        .desc = {"The D-pad, the OSDs and how the DI works."},
        .menu = &Menu_Help,
    },
    {
        .kind = OPTKIND_FUNC,
        .name = "Exit",
        .desc = {"Return to the Event Select Screen."},
        .OnSelect = Exit,
    },
};
static EventMenu Menu_Main = {
    .on_exit = Exit,
    .name = "Fox Upthrow Followup Practice",
    .option_num = OPT_COUNT,
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;

// State ----------------------------------------------------------------------

enum { PHASE_NONE, PHASE_READY, PHASE_THROWN, PHASE_FOLLOW, PHASE_DONE };
static struct {
    int phase, timer;
    int spoiled;    // Frames since something other than your up throw got it.
    int held;       // It was in your grab last frame.
    float percent;  // Its percent last frame: before the throw's own damage as it lets go.
    int instance;   // The move that last hit it.
    int di;         // The angle this throw got.
    int free;       // Frames since you could act, and
    int acted;      // whether that's started.
    int squat;      // You were about to leave the ground last frame, or
    int doubled;    // double jumping. leapt is the first frame an up air could
    int leapt;      // come out of your last jump, by free, or 0 with none.
    int since;      // Frames since it let go.
    int tried;      // Frames since you last pressed jump or an attack during the throw.
    int late;       // Frames it could have acted,
    int did;        // and whether it's done its CPU Behavior.
    int throwing;   // Frames of your up throw so far,
    int left;       // how many until you can act, and
    int green;      // how many you've been green for since.
    int faced;      // The way you threw it,
    float floor;    // and how high you stood.
    int tech;       // What it does when it lands (TMUpthrowTech), or 0 until it needs one.
    int wait;       // How many frames until an up air would work, or -1, and
    int waited;     // the most there were since you jumped.
    int burst;      // The first one it would have worked on, by free from 1.
    int glow;       // The frames of the glow you have left, FADE_FRAMES at its brightest.
    int aired;      // You've started an up air.
} attempt;
static struct { int percent, rep, di; } next; // The throw you're on, or about to do. rep counts from 0.
static struct { int frames, floor; } window;  // For the throw you're on.
static const UThrowBest *best;                // The fastest up air for it, or 0 past the percents that have one.
/* The last one's, by attempt.free, so from 1 on the first frame you could act on, or 0 if you never did. frame is when
 * the hit that counts landed, and first is when the first did: the up air's weak hit, if that landed. weak means it's the
 * only one so far. jump is when you jumped, or attacked on the ground, and attack is that attack's state, or 0. early is how
 * many frames too early you pressed it. double_jump and start are when you pressed those, start being the up air.
 * given is how long the throw gave you, and window that too until it techs on a platform. thrown means there's been one. */
static struct { int thrown, done, hit, frame, first, weak, given, window, jump, attack, early, double_jump, start; const UThrowBest *best; } result;
static struct { int hits, attempts; } stats;
static struct { int left, side, held, moved; } dpad; // left: frames a lone left or right still waits for up.
static struct { Text *score, *di; } hud;
static PracticeClock practice_clock;
static int restarting, start_over, place_again;
/* Playing Fox. goal is where he should be as he first hits, with the CPU `across` from him. held is what it last
 * pressed to grab and throw, for `left` more frames. */
static struct { int waited, stick, held, left; float across, goal; } show;

typedef struct UThrowCarry { int start, end, repeat, di, angle, show; } UThrowCarry;

static int On(int row) { return Options_Main[row].val; }
static void SetRow(int row, int value) { Options_Main[row].val = Options_Main[row].val_prev = value; }

static void MatchSwap_BeforeRestart(void) {
    UThrowCarry *carry = event_vars->carry_store(UTHROW_CARRY_TAG, sizeof(UThrowCarry));
    restarting = 1;
    event_vars->set_osd_suppression(0); // The row's in this .dat, which loads again.
    if (!carry) return;
    carry->start = On(OPT_START);
    carry->end = On(OPT_END);
    carry->repeat = On(OPT_REPEAT);
    carry->di = On(OPT_DI);
    carry->angle = On(OPT_ANGLE);
    carry->show = On(OPT_SHOW);
}
static void Exit(GOBJ *menu) {
    restarting = 1;
    event_vars->set_osd_suppression(0);
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}
static void ResetStats(GOBJ *menu) {
    memset(&stats, 0, sizeof(stats));
    practice_clock.seconds = practice_clock.ticks = 0;
}

// Settings -------------------------------------------------------------------

static const UThrowCPU *Numbers(void) {
    int kind = ((FighterData *)Fighter_GetGObj(1)->userdata)->kind;
    return &UThrow_CPUs[kind >= 0 && kind <= FTKIND_ROY && UThrow_CPUs[kind].free ? kind : FTKIND_FOX];
}
static void PutEnd(int value) {
    SetRow(OPT_END, value);
    Options_Main[OPT_END].format = value == NO_END ? "No End" : "%d%%";
}
static void PutAngle(int value) {
    SetRow(OPT_ANGLE, value);
    Options_Main[OPT_ANGLE].format = value < 0 ? "%d Left" : value ? "%d Right" : "%d (No DI)";
}
static void SaveCap(int value) {
    SetRow(OPT_CAP, value);
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_CAP, value);
}
static void SaveFirst(int value) {
    SetRow(OPT_FIRST, value);
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_FIRST, value);
}
/* The Start Percent, which goes by the character, the DI and the way you face with this on. */
static int StartPercent(void) {
    if (On(OPT_FIRST)) {
        int first = FirstTrue(On(OPT_DI) == DI_RANDOM ? 0 : On(OPT_ANGLE));
        SetRow(OPT_START, first < On(OPT_END) ? first : On(OPT_END));
    }
    return On(OPT_START);
}
static void ChangeFirst(GOBJ *menu, int value) {
    SaveFirst(value);
    if (value) StartPercent();
    else SetRow(OPT_START, 0);
    start_over = 1;
}
/* Moving one past the other takes the other with it. */
static void ChangeStart(GOBJ *menu, int value) {
    if (On(OPT_FIRST)) SaveFirst(0);
    if (On(OPT_END) < value) {
        SaveCap(0);
        PutEnd(value);
    }
    start_over = 1;
}
static void ChangeEnd(GOBJ *menu, int value) {
    SaveCap(0);
    PutEnd(value);
    if (On(OPT_START) > value) SetRow(OPT_START, value);
    start_over = 1;
}
static void ApplyCap(void) {
    int cap = Numbers()->cap;
    PutEnd(cap);
    if (On(OPT_START) > cap) SetRow(OPT_START, cap);
}
static void ChangeCap(GOBJ *menu, int value) {
    SaveCap(value);
    if (value) ApplyCap();
    else PutEnd(NO_END);
    start_over = 1;
}
static void ChangeRepeat(GOBJ *menu, int value) {
    if (next.rep >= value) next.rep = value - 1;
}
static void ChangeDisplay(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_DI_DISPLAY, On(OPT_DISPLAY));
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_OSDS, On(OPT_OSDS));
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_SUPPRESS, On(OPT_SUPPRESS));
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_DOUBLE_JUMP, On(OPT_DOUBLE_JUMP));
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_THROW_OVERLAY, On(OPT_THROW_OVERLAY));
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_UPAIR_OVERLAY, On(OPT_UPAIR_OVERLAY));
    ShowOverlay(); // The game's paused.
}
static void ChangeTech(GOBJ *menu, int value) { TM_SetSetting(TM_SETTING_UTHROW, TM_UT_TECH, value); }
static void ChangeCPU(GOBJ *menu, int value) { TM_SetSetting(TM_SETTING_UTHROW, TM_UT_CPU, value); }
static void ChangeShow(GOBJ *menu, int value) { place_again = 1; }
static void PickDI(void) {
    next.di = On(OPT_DI) == DI_RANDOM ? HSD_Randi(MOST_ANGLE * 2 + 1) - MOST_ANGLE : On(OPT_ANGLE);
}
/* The table's for the throw you're about to do again, and not the last one. */
static void ForgetLast(void) { memset(&result, 0, sizeof(result)); }
static void ChangeDI(GOBJ *menu, int value) {
    PickDI();
    if (attempt.phase == PHASE_READY) ForgetLast();
    StartPercent();
}
/* Picking an angle turns Random off. */
static void ChangeAngle(GOBJ *menu, int value) {
    PutAngle(value);
    SetRow(OPT_DI, DI_ANGLE);
    PickDI();
    if (attempt.phase == PHASE_READY) ForgetLast();
    StartPercent(); // For the next time it starts over.
}
static void LoadSettings(void) {
    const UThrowCarry *carry = event_vars->carry_take(UTHROW_CARRY_TAG, sizeof(UThrowCarry));
    SetRow(OPT_START, carry ? carry->start : 0);
    PutEnd(carry ? carry->end : NO_END);
    SetRow(OPT_REPEAT, carry ? carry->repeat : 1);
    SetRow(OPT_DI, carry ? carry->di : DI_ANGLE);
    PutAngle(carry ? carry->angle : 0);
    SetRow(OPT_CAP, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_CAP));
    SetRow(OPT_POSITION, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_POSITION));
    SetRow(OPT_CPU, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_CPU));
    SetRow(OPT_TECH, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_TECH));
    SetRow(OPT_DISPLAY, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_DI_DISPLAY));
    SetRow(OPT_OSDS, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_OSDS));
    SetRow(OPT_SUPPRESS, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_SUPPRESS));
    SetRow(OPT_DOUBLE_JUMP, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_DOUBLE_JUMP));
    SetRow(OPT_THROW_OVERLAY, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_THROW_OVERLAY));
    SetRow(OPT_UPAIR_OVERLAY, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_UPAIR_OVERLAY));
    SetRow(OPT_SHOW, carry && carry->show);
    event_vars->set_osd_suppression(&Options_Main[OPT_SUPPRESS].val);
    if (On(OPT_CAP)) ApplyCap();
    SetRow(OPT_FIRST, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_FIRST));
    StartPercent();
}
static void OfferFox(void) {
    static const u8 fox[] = {CKIND_FOX};
    FighterSwap_Restrict(0, fox, 1);
}

// Positions ------------------------------------------------------------------

static int ResolvePosition(int choice, Vec3 *position, int *line) {
    static const s8 sides[] = {-1, 0, 1, -1, 1};
    Vec3 platform;
    int platform_line;
    if (choice < POS_ON_LEFT) {
        float left, right, x = ground_x[choice];
        GroundEdges(&left, &right);
        GroundPoint(x * ((x < 0 ? -left : right) / FD_EDGE), position, line);
        return 1;
    }
    if (!FindPlatform(sides[choice - POS_ON_LEFT], &platform, &platform_line)) return 0;
    if (choice <= POS_ON_RIGHT) {
        *position = platform;
        *line = platform_line;
        return 1;
    }
    return FindSolidGround(platform.X, position, line) && position->Y < platform.Y - 4;
}
static int Available(int choice) {
    Vec3 position;
    int line;
    return ResolvePosition(choice, &position, &line);
}
static void NamePositions(void) {
    for (int i = 0; i < TM_UT_POSITION_COUNT; ++i) positions_shown[i] = position_names[i][!Available(i)];
}
static void ChangePosition(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_UTHROW, TM_UT_POSITION, value);
    place_again = 1;
}
/* The D-pad skips what this stage doesn't have, and wraps around. */
static void NextPosition(int step) {
    int choice = On(OPT_POSITION);
    do choice = (choice + step + TM_UT_POSITION_COUNT) % TM_UT_POSITION_COUNT;
    while (!Available(choice)); // Center always is.
    SetRow(OPT_POSITION, choice);
    ChangePosition(0, choice);
}

// Fighters -------------------------------------------------------------------

static void SetPercent(FighterData *ft, int percent) {
    ft->dmg.percent = percent;
    ft->dmg.percent_temp = 0; // Pending damage, not a copy of the percent.
    Fighter_SetHUDDamage(ft->ply, percent);
}
static void SnapCamera(GOBJ *fighter) {
    Fighter_UpdateCameraBox(fighter);
    CmSubject *subject = ((FighterData *)fighter->userdata)->camera_subject;
    subject->boundtop_curr = subject->boundtop_proj;
    subject->boundbottom_curr = subject->boundbottom_proj;
    subject->boundleft_curr = subject->boundleft_proj;
    subject->boundright_curr = subject->boundright_proj;
}
/* Rebirth clears a KO, and what's left of a hit, a grab or a throw. */
static void Stand(GOBJ *fighter, Vec3 at, int line, int facing, int percent) {
    FighterData *ft = fighter->userdata;
    // A KO's percent flies off the screen, and only a real respawn brings it back.
    if (stc_matchhud->element_data[ft->ply].is_removed) Match_CreateHUD(ft->ply);
    LineY(line, at.X, &at.Y);
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
    ft->flags.hitstun = 0;
    ft->dmg.hitlag_frames = 0;
    ft->shield.health = (*stc_ftcommon)->x260;
    GroundAt(fighter, at, line);
    ft->facing_direction = ft->facing_direction_prev = facing;
    Fighter_EnterWait(fighter);
    ft->hurt.kind_game = ft->hurt.kind_script = 0;
    ft->hurt.intang_frames.ledge = ft->hurt.intang_frames.respawn = 0;
    Fighter_SetAllHurtboxState(fighter, 0);
    SetPercent(ft, percent);
    SnapCamera(fighter);
}
// A CPU Nana sits out: only Popo gets thrown.
static void BenchFollower(void) {
    GOBJ *leader = Fighter_GetGObj(1);
    // Zelda and Sheik's second GObj is a sleeping form.
    if (!((FighterData *)leader->userdata)->flags.has_follower) return;
    GOBJ *nana = Fighter_GetSubcharGObj(1, 1);
    if (!nana) return;
    FighterData *ft = nana->userdata;
    if (ft->state_id != ASID_SLEEP) Fighter_EnterSleep(nana, 1);
    ft->phys.pos.X = 999.f;
    ft->phys.pos.Y = -999.f;
}

static int Frozen(FighterData *ft) { return ft->flags.freeze || ft->flags.hitlag || ft->dmg.hitlag_frames > 0; }
/* In any of Fox's grabs, or thrown out of one. */
static int Held(int state) {
    return (state >= ASID_CAPTUREPULLEDHI && state <= ASID_CAPTUREFOOT) || (state >= ASID_THROWNF && state <= ASID_THROWNLWWOMEN);
}
static int KnockedBack(int state) {
    return (state >= ASID_DAMAGEHI1 && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL;
}

// How long you have ----------------------------------------------------------

/* The launch a DI angle gets: how many degrees it turns, positive to the right. */
static float Turned(int angle) {
    float across = sin(angle * M_1DEGREE);
    if (fabs(across) < DEADZONE) return 0;
    return MOST_TURN * across * across * (angle < 0 ? -1 : 1);
}
/* The bottom of its collision box, over its feet. */
static float Low(const u16 *lows, int frame) { return lows[frame < UTHROW_LOWS ? frame : UTHROW_LOWS - 1] / 256.f; }
/* The floor it comes down through between two heights, platforms too. */
static int CrossesFloor(float x, float from, float to) {
    float y;
    for (int i = 0; i < LineCount(); ++i)
        if (LineY(i, x, &y) && from > y && to <= y) return 1;
    return 0;
}
/* From the first frame Fox can act to the last one before it can, or lands. Every
 * weight counts as 100 in a throw, so only its gravity and how fast it falls differ.
 * scripts/uthrow_followups.py has the same sums, checked against real matches. With no floor to say whether it
 * landed, it's over flat ground at 0. */
static int Window(FighterData *ft, float x, float y, int facing, int angle, float percent, int *floor) {
    const UThrowCPU *cpu = Numbers();
    const u16 *lows = UThrow_Lows[cpu - UThrow_CPUs];
    float knockback = ((percent + THROW_DAMAGE) * .2f * 1.4f + 18) * 1.1f + 75;
    float speed = knockback * .03f, fall = 0, turn = Turned(angle) * M_1DEGREE;
    float across = sin(turn), rise = cos(turn);
    int waits = cpu->free - cpu->lets_go, last = (int)(knockback * .4f) - 1, flat = !floor;
    x += facing * cpu->ahead;
    y += cpu->up;
    if (floor) *floor = 0;
    for (int i = 0; i < last; ++i) {
        float before = y;
        fall -= ft->attr.gravity;
        if (fall < -ft->attr.terminal_velocity) fall = -ft->attr.terminal_velocity;
        speed = speed > .051f ? speed - .051f : 0;
        x += across * speed;
        y += rise * speed + fall;
        float from = before + Low(lows, i - 1), to = y + Low(lows, i);
        if (i && y < before && (flat ? from > 0 && to <= 0 : CrossesFloor(x, from, to))) {
            last = i;
            if (floor) *floor = 1;
        }
    }
    return last > waits ? last - waits : 0;
}
static void WorkOutWindow(FighterData *you, FighterData *ft, float percent) {
    window.frames = Window(ft, you->phys.pos.X, you->phys.pos.Y, you->facing_direction, attempt.phase == PHASE_READY ? next.di : attempt.di,
        percent, &window.floor);
}

/* How far across it's flown by a frame, from 1 on the first one Fox can act on. */
static float FlownTo(FighterData *you, int angle, float percent, int frame) {
    const UThrowCPU *cpu = Numbers();
    float speed = (((percent + THROW_DAMAGE) * .2f * 1.4f + 18) * 1.1f + 75) * .03f, x = you->phys.pos.X + you->facing_direction * cpu->ahead;
    float across = sin(Turned(angle) * M_1DEGREE);
    for (int i = cpu->free - cpu->lets_go + frame; i > 0; --i) {
        speed = speed > .051f ? speed - .051f : 0;
        x += across * speed;
    }
    return x;
}

/* The fastest up air there is on flat ground, or 0 past the percents it was worked out for. */
static const UThrowBest *BestUpAir(int facing, int angle, float percent) {
    int kind = Numbers() - UThrow_CPUs, turn = (int)(Turned(angle) * facing + UTHROW_BEST_TURN + .5f);
    if (percent >= UTHROW_BEST_PERCENT + 1) return 0;
    const u32 *start = &UThrow_BestStarts[kind * (UTHROW_BEST_TURN * 2 + 1) + turn];
    const UThrowBest *run = &UThrow_Bests[start[0]], *end = &UThrow_Bests[start[1]];
    while (run + 1 < end && run[1].percent <= percent) ++run;
    return run;
}
/* The frames it jumps, double jumps, or 0 if it doesn't, and presses the up air on. */
static int DoubleJumpOn(FighterData *you, const UThrowWay *way) { return way->double_jump ? way->jump + (int)you->attr.jump_startup_time + way->double_jump - 1 : 0; }
static int UpAirOn(int hit, const UThrowWay *way) { return UTHROW_LAST_PRESS(hit) - way->press; }
/* You face the middle of the stage. */
static int Faces(void) {
    Vec3 middle;
    int line;
    if (!ResolvePosition(On(OPT_POSITION), &middle, &line)) ResolvePosition(POS_CENTER, &middle, &line);
    return middle.X > 1 ? -1 : 1;
}
/* The first percent whose best up air lands its strong hit before the CPU can act, or 0 with none. Like the best up
 * airs, it's over flat ground, so a platform doesn't change it. */
static int FirstTrue(int angle) {
    FighterData *ft = Fighter_GetGObj(1)->userdata;
    int facing = Faces();
    for (int percent = 0; percent <= MOST_PERCENT; ++percent) {
        const UThrowBest *run = BestUpAir(facing, angle, percent);
        if (run && run->hit && run->hit <= Window(ft, 0, 0, facing, angle, percent, 0)) return percent;
    }
    return 0;
}
static void WorkOut(FighterData *you, FighterData *ft, int angle, float percent) {
    WorkOutWindow(you, ft, percent);
    best = BestUpAir(you->facing_direction < 0 ? -1 : 1, angle, percent);
}

// A throw --------------------------------------------------------------------

/* A bomb its down B left, in its hand or not. From the first one each time, since some
 * take others with them. */
static void ClearItems(void) {
    GOBJ *last = 0, *item;
    while ((item = (*stc_gobj_lookup)[MATCHPLINK_ITEM]) && item != last) {
        last = item;
        Item_Destroy(item);
    }
}

static void Place(void) {
    GOBJ *hmn = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    Vec3 middle;
    int line, platform;
    Vec2 left, right;
    float half = Numbers()->apart * .5f;
    if (!ResolvePosition(On(OPT_POSITION), &middle, &line)) ResolvePosition(POS_CENTER, &middle, &line);
    // You face the middle of the stage, and it's in front of you.
    int facing = middle.X > 1 ? -1 : 1;
    if (FloorLine(line, &left, &right, &platform) && right.X - left.X > 2 * (half + EDGE_ROOM)) {
        if (middle.X < left.X + half + EDGE_ROOM) middle.X = left.X + half + EDGE_ROOM;
        if (middle.X > right.X - half - EDGE_ROOM) middle.X = right.X - half - EDGE_ROOM;
    }
    memset(&attempt, 0, sizeof(attempt));
    PickDI();
    Vec3 yours = middle, its = middle;
    yours.X -= facing * half;
    its.X += facing * half;
    Stand(hmn, yours, line, facing, 0);
    Stand(cpu, its, line, -facing, next.percent);
    ClearItems(); // After Stand, which has Fox put away the blaster he throws with: he'd still be holding it.
    attempt.phase = PHASE_READY;
    attempt.percent = next.percent;
    attempt.instance = ((FighterData *)cpu->userdata)->dmg.atk_instance_hurtby;
    memset(&show, 0, sizeof(show));
    Match_CorrectCamera();
}
static void StartOver(void) {
    next.percent = StartPercent();
    next.rep = 0;
}
/* The same percent until it's been repeated, then the next one, then back to the first. */
static void Advance(void) {
    if (++next.rep < On(OPT_REPEAT)) return;
    next.rep = 0;
    int end = On(OPT_END);
    if (end != NO_END && next.percent >= end) next.percent = StartPercent();
    else if (next.percent < MOST_LIVE) ++next.percent;
}
static void Finish(int wait) {
    if (!On(OPT_SHOW)) ++stats.attempts;
    result.done = 1;
    attempt.phase = PHASE_DONE;
    attempt.timer = wait;
    Advance();
}
/* It's the up air's strong hit that counts, not the weak one before it. */
static void Connected(int weak) {
    if (result.hit) return;
    if (!result.first) result.first = attempt.free;
    result.weak = weak;
    if (weak) return;
    result.hit = 1;
    result.frame = attempt.free;
    if (!On(OPT_SHOW)) ++stats.hits;
}
/* A hit is damage with hitlag from a new move: the throw's lasers have none. */
static int GotHit(FighterData *ft) {
    return ft->dmg.percent > attempt.percent && Frozen(ft) && ft->dmg.atk_instance_hurtby != attempt.instance;
}
/* Pressing either before you can act does nothing. It's this frame's buttons, which the game
 * reads after this. */
static void WatchPress(FighterData *you) {
    HSD_Pad *pad = PadGetEngine(you->pad_index);
    static int was_up, was_out;
    int up = pad->fstickY >= TAP_JUMP, out = fabs(pad->fsubstickX) >= TAP_JUMP || fabs(pad->fsubstickY) >= TAP_JUMP;
    int pressed = (pad->down & (HSD_BUTTON_X | HSD_BUTTON_Y | HSD_BUTTON_A)) || (up && !was_up) || (out && !was_out);
    was_up = up;
    was_out = out;
    if (attempt.tried) ++attempt.tried;
    if (pressed && you->state_id == ASID_THROWHI && attempt.phase == PHASE_FOLLOW && !On(OPT_SHOW)) attempt.tried = 1;
}
static void Follow(FighterData *you, FighterData *ft) {
    int state = ft->state_id, held = Held(state);
    ++attempt.since;
    if (!attempt.acted && you->state_id != ASID_THROWHI) {
        attempt.acted = 1;
        if (attempt.tried && attempt.tried - 1 <= EARLY_FRAMES) result.early = attempt.tried - 1;
    }
    if (attempt.acted) ++attempt.free;
    // Like a hit, either comes after the think in its frame, so it's seen on the next with the count at its own.
    int attack = you->state_id >= ASID_ATTACK11 && you->state_id <= ASID_ATTACKLW4;
    if (attack && result.jump && !result.attack && !attempt.leapt && !result.hit) result.attack = you->state_id; // An up smash out of the jump.
    if (!result.jump && !result.hit && (attack || you->state_id == ASID_KNEEBEND)) {
        result.jump = attempt.free;
        result.attack = attack ? you->state_id : 0;
        if (result.jump == 1) result.early = 0; // You got it anyway.
    }
    /* An up air can come on the frame you leave the ground, which is seen on it, since the animation's done before
     * the think, and on the one after a double jump, which is seen on the next like any press. */
    int doubled = you->state_id == ASID_JUMPAERIALF || you->state_id == ASID_JUMPAERIALB;
    if ((attempt.squat && you->state_id != ASID_KNEEBEND) || (doubled && !attempt.doubled)) attempt.leapt = attempt.free + 1;
    if (doubled && !attempt.doubled && !result.double_jump && !result.hit) result.double_jump = attempt.free;
    attempt.squat = you->state_id == ASID_KNEEBEND;
    if (doubled || attempt.squat) attempt.doubled = doubled;
    if (!result.start && !result.hit && you->state_id == ASID_ATTACKAIRHI) result.start = attempt.free;
    if (held || GotHit(ft)) Connected(!held && you->state_id == ASID_ATTACKAIRHI && you->state.frame <= WEAK_UNTIL);
    int dead = ft->flags.dead || state <= ASID_DEADUPFALLHITCAMERAICE;
    // On a platform over you, it's only over once it can act. Lying there, it can. It goes by the states alone, since
    // a missed tech's bounce counts as in the air.
    int down = state >= ASID_DOWNBOUNDU && state <= ASID_PASSIVESTANDB, teching = down && ft->phys.pos.Y > attempt.floor + PLATFORM_ABOVE;
    int lying = state == ASID_DOWNWAITU || state == ASID_DOWNWAITD;
    int landed = !held && !Frozen(ft) && (down || !ft->phys.air_state) && !teching;
    int ledge = state >= ASID_CLIFFCATCH && state <= ASID_CLIFFWAIT;
    // Another hit or a regrab starts the count over. Hitlag from its own attack only holds it up.
    if (held || GotHit(ft)) attempt.tech = 0;
    if (teching && !lying) {
        attempt.late = 0;
        if (!result.hit) result.window = attempt.free + 1; // Connected goes by this one. CPU Actionable's is still the throw's.
    }
    else if (held || ft->flags.hitstun) attempt.late = attempt.did = 0;
    else if (!Frozen(ft)) {
        ++attempt.late;
        if (!result.hit) result.first = 0; // It could have gotten away, so the next hit's a new start.
    }
    int left = LATE_FRAMES - attempt.late;
    if (dead || landed || ledge) Finish(left < DONE_FRAMES ? left : DONE_FRAMES);
    else if (left <= 0 || attempt.since > LONGEST) Finish(0);
}
static void Watch(FighterData *you, FighterData *ft) {
    int state = ft->state_id, held = Held(state);
    if (attempt.phase == PHASE_READY && state == ASID_THROWNHI) {
        attempt.phase = PHASE_THROWN;
        attempt.di = next.di;
        attempt.spoiled = 0;
    }
    if (attempt.phase == PHASE_THROWN && state != ASID_THROWNHI) {
        if (!KnockedBack(state)) attempt.phase = PHASE_READY; // It never got thrown.
        else {
            ForgetLast();
            result.thrown = 1;
            attempt.phase = PHASE_FOLLOW;
            attempt.faced = you->facing_direction < 0 ? -1 : 1;
            attempt.floor = you->phys.pos.Y;
            attempt.instance = ft->dmg.atk_instance_hurtby;
            WorkOut(you, ft, attempt.di, attempt.percent);
            result.given = result.window = window.frames;
            result.best = best;
            if (best && best->hit) {
                const UThrowWay *way = &UThrow_Ways[best->way];
                show.across = you->facing_direction * UTHROW_ACROSS(way->across);
                show.goal = FlownTo(you, attempt.di, attempt.percent, UTHROW_FIRST_HIT(best->hit, way)) - show.across;
            }
            attempt.free = -1; // It's 0 on the first frame you can act, before anything's hit.
        }
    }
    else if (attempt.phase == PHASE_FOLLOW) Follow(you, ft);
    // Hit first, let go of, or thrown another way: the same one again.
    if (attempt.phase == PHASE_READY && !attempt.spoiled &&
        ((!held && (attempt.held || ft->phys.air_state || ft->dmg.percent > attempt.percent)) || KnockedBack(state))) attempt.spoiled = 1;
    attempt.percent = ft->dmg.percent;
    attempt.held = held;
}

/* It holds its DI through the whole throw, since the game reads it on the frame it lets
 * go. Otherwise it stands there, doesn't mash, and just falls. */
static void SetCPUInputs(FighterData *ft) {
    ft->cpu.ai = 15;
    Fighter_ZeroCPUInputs(ft);
    if (ft->state_id != ASID_THROWNHI || !attempt.di) return;
    ft->cpu.lstickX = STICK * sin(attempt.di * M_1DEGREE);
    ft->cpu.lstickY = STICK * cos(attempt.di * M_1DEGREE);
}

/* Tumbling, out of which it can attack, jump and use specials, but not air dodge until it
 * wiggles out (ftCo_DamageFall_IASA). */
static int Tumbling(int state) {
    return (state >= ASID_DAMAGEFLYHI && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL;
}
/* Buttons for this frame alone, which the state it's in takes or not. Letting go at once
 * keeps the next frame from pressing them again. */
static void Press(GOBJ *cpu, unsigned buttons, int x, int y, int cx, int cy) {
    FighterData *ft = cpu->userdata;
    ft->input.held = ft->input.down = buttons & PAD_TRIGGER_L ? buttons | PAD_LR : buttons;
    ft->input.lstick = (Vec2){x / (float)STICK, y / (float)STICK};
    ft->input.cstick = (Vec2){cx / (float)STICK, cy / (float)STICK};
    ft->input.timer_lstick_tilt_x = ft->input.timer_lstick_tilt_y = 0;
    if (buttons & PAD_TRIGGER_L) {
        ft->input.trigger = 1;
        ft->input.timer_trigger_analog = ft->input.timer_trigger_digital = 0;
    }
    if (ft->cb.IASA) ft->cb.IASA(cpu);
    ft->input.held = ft->input.down = 0;
    ft->input.lstick = ft->input.cstick = (Vec2){0, 0};
    ft->input.trigger = 0;
}
/* Falling onto a floor within LAND_FRAMES frames at the speed it has now. */
static int LandingSoon(FighterData *ft) {
    float fall = -(ft->phys.self_vel.Y + ft->phys.kb_vel.Y), y;
    for (int i = 0; fall > 0 && i < LineCount(); ++i) {
        if (!LineY(i, ft->phys.pos.X, &y)) continue;
        float above = ft->phys.pos.Y - y;
        if (above >= -LAND_BELOW && above <= fall * LAND_FRAMES) return 1;
    }
    return 0;
}
/* CPU Platform Tech. A tech is an L/R press that always reads as a few frames ago, so it's never early or late, and
 * a roll's stick is only held as it's about to land, so it isn't DI and hardly drifts. */
static void Tech(FighterData *ft) {
    int state = ft->state_id, option = On(OPT_TECH);
    if (attempt.phase != PHASE_FOLLOW) return;
    if (!attempt.tech) attempt.tech = option == TM_UT_TECH_MIX ? HSD_Randi(TM_UT_TECH_COUNT - 1) + 1 : option;
    int missing = attempt.tech >= TM_UT_TECH_MISS;
    if (ft->phys.air_state && Tumbling(state)) {
        ft->input.timer_LR = missing ? 255 : TECH_PRESS_AGO;
        if (missing) return;
        ft->input.since_rapid_lr = 255;
        if (attempt.tech != TM_UT_TECH_IN_PLACE && !Frozen(ft) && LandingSoon(ft))
            ft->cpu.lstickX = attempt.tech == TM_UT_TECH_LEFT ? -TECH_STICK : TECH_STICK;
    }
    // Lying there takes only a new press.
    else if (attempt.tech == TM_UT_TECH_MISS_ATTACK && !(ft->input.held & PAD_BUTTON_A) &&
        (state == ASID_DOWNBOUNDU || state == ASID_DOWNBOUNDD || state == ASID_DOWNWAITU || state == ASID_DOWNWAITD)) ft->cpu.held = PAD_BUTTON_A;
}
/* CPU Behavior, once each time it can act again. */
static void Behave(GOBJ *cpu) {
    FighterData *ft = cpu->userdata;
    int option = On(OPT_CPU), ahead = ft->facing_direction < 0 ? -STICK : STICK;
    if (option == TM_UT_CPU_NONE || attempt.phase != PHASE_FOLLOW || !attempt.late || attempt.did || Frozen(ft) || !ft->phys.air_state) return;
    if (option == TM_UT_CPU_DODGE && Tumbling(ft->state_id)) {
        Press(cpu, 0, ahead, 0, 0, 0); // The dodge is next frame's.
        return;
    }
    attempt.did = 1;
    switch (option) {
        case TM_UT_CPU_JUMP: Press(cpu, PAD_BUTTON_X, 0, 0, 0, 0); break;
        case TM_UT_CPU_DODGE: Press(cpu, PAD_TRIGGER_L, 0, 0, 0, 0); break;
        case TM_UT_CPU_NAIR: Press(cpu, PAD_BUTTON_A, 0, 0, 0, 0); break;
        case TM_UT_CPU_FAIR: Press(cpu, 0, 0, 0, ahead, 0); break;
        case TM_UT_CPU_BAIR: Press(cpu, 0, 0, 0, -ahead, 0); break;
        case TM_UT_CPU_UAIR: Press(cpu, 0, 0, 0, 0, STICK); break;
        case TM_UT_CPU_DAIR: Press(cpu, 0, 0, 0, 0, -STICK); break;
        case TM_UT_CPU_DOWN_B: Press(cpu, PAD_BUTTON_B, 0, -STICK, 0, 0); break;
        case TM_UT_CPU_UP_B: Press(cpu, PAD_BUTTON_B, 0, STICK, 0, 0); break;
    }
}

// Showing you -----------------------------------------------------------------

/* How far he goes in some frames in the air with the stick let go. */
static float Coast(FighterData *you, float speed, int frames) {
    float slows = you->attr.aerial_friction, gone = 0;
    for (; frames > 0; --frames) {
        gone += speed;
        speed = speed > slows ? speed - slows : speed < -slows ? speed + slows : 0;
    }
    return gone;
}
/* His speed after a frame of a stick in the air, in tenths. Past what it's good for, he only
 * slows down to that (8007D174). */
static float Drift(FighterData *you, float speed, int tenths) {
    float slows = you->attr.aerial_friction, most = tenths * .1f * you->attr.aerial_drift_max;
    float push = tenths * .1f * you->attr.aerial_drift_stick_mult + (tenths > 0 ? 1 : tenths < 0 ? -1 : 0) * you->attr.aerial_drift_base;
    float sign = tenths ? tenths > 0 ? 1 : -1 : speed < 0 ? -1 : 1;
    if (tenths && speed * sign < 0) return speed + push;
    if (tenths && (speed + push) * sign <= most * sign) return speed + push;
    speed -= sign * slows;
    return (speed - most) * sign < 0 ? most : speed;
}
/* How far off the goal he'd be, past what he can still make up. */
static float Off(float off, float room) { return off > room ? off - room : off < -room ? off + room : 0; }
/* The stick that gets Fox closest to the goal if he lets go of it after this frame. A jump sets
 * his speed by it. After a double jump he can go nearly as fast as ever, so before it only
 * what's too far for that counts. */
static int Steer(FighterData *you, int now, int leaves, int doubles, int hit) {
    int before = doubles && now < doubles, until = before ? doubles : hit + 1, squat = now < leaves, best_stick = 0;
    float room = before ? (hit - doubles + 1) * you->attr.aerial_drift_max * .95f : 0, most = you->attr.jump_h_max_velocity;
    float off = show.goal - you->phys.pos.X, going = you->phys.self_vel.X, least = 0;
    for (int i = -1; i <= 20; ++i) {
        // All the way there, then from none out, either way.
        int tenths = i < 0 ? off > 0 ? 10 : -10 : i & 1 ? (i + 1) / 2 : -i / 2;
        if (tenths && fabs(tenths) < 3) continue; // The game reads less as none.
        float speed = Drift(you, going, tenths);
        if (squat) {
            speed = tenths * .1f * you->attr.jump_h_initial_velocity + going * you->attr.ground_to_air_jump_momentum_multiplier;
            speed = speed > most ? most : speed < -most ? -most : speed;
        }
        if (now == doubles) speed = tenths * .1f * you->attr.air_jump_h_multiplier;
        float left = Off(off - Coast(you, speed, until - (squat ? leaves : now)), room), would = fabs(left);
        if (i < 0 && left * tenths > 0) return STICK * tenths / 10; // Not even that's enough.
        if (i >= 0 && would >= least - .01f) continue;
        least = would;
        best_stick = tenths;
    }
    return STICK * best_stick / 10;
}
/* The CPU plays Fox: it grabs, up throws, and does the fastest up air there is, by the
 * frame. This is before the game reads this frame's stick and buttons. */
static void ShowBest(FighterData *you, FighterData *ft) {
    Fighter_SetSlotType(you->ply, On(OPT_SHOW));
    if (!On(OPT_SHOW)) return;
    you->cpu.ai = 15;
    Fighter_ZeroCPUInputs(you);
    int up = attempt.phase == PHASE_READY && you->state_id == ASID_CATCHWAIT;
    if (up || (attempt.phase == PHASE_READY && you->state_id == ASID_WAIT && ++show.waited > SHOW_WAIT)) {
        show.held = up ? 0 : PAD_TRIGGER_Z;
        show.waited = 0; // Again after that long if it doesn't come out.
        show.left = SHOW_HOLD;
    }
    if (show.left > 0) { // The throw's stick, or the grab.
        --show.left;
        if (show.held) you->cpu.held = show.held;
        else you->cpu.lstickY = STICK;
    }
    if (attempt.phase != PHASE_FOLLOW || !attempt.acted || result.hit || !result.best || !result.best->hit) return;
    const UThrowWay *way = &UThrow_Ways[result.best->way];
    int hit = result.best->hit, squat = you->attr.jump_startup_time, now = attempt.free + 1, jump = way->jump;
    int doubles = DoubleJumpOn(you, way);
    if (result.first) { // The weak hit's launched it, so he follows it for the strong one.
        show.goal = ft->phys.pos.X - show.across;
        you->cpu.lstickX = Steer(you, now, 0, 0, hit > now ? hit : now + 1);
    }
    else if (now > hit) return;
    else if (now <= jump) { // It dashes until then, or turns around and dashes, and that's still held as it jumps.
        if (now == 1) show.stick = jump == 1 ? 0 : you->facing_direction * (way->back ? -STICK : STICK);
        you->cpu.lstickX = show.stick;
    }
    else you->cpu.lstickX = Steer(you, now, jump + squat, doubles, UTHROW_FIRST_HIT(hit, way));
    int press = UpAirOn(hit, way);
    if (now >= jump && now < jump + (way->full ? SHOW_HOLD : squat - 1)) you->cpu.held |= PAD_BUTTON_X;
    if (doubles && now >= doubles && now < doubles + SHOW_HOLD) you->cpu.held |= PAD_BUTTON_Y;
    if (now >= press && now < press + SHOW_HOLD) you->cpu.cstickY = STICK;
}

// Fox's overlays --------------------------------------------------------------

/* Where you and the CPU will be on the next frames, [0] being the end of this one: you with the stick all the
 * way left or right from now on, and it until it lands. */
#define LOOK_AHEAD 24
#define WEAK_ROOM .35f // The weak hit might land from this far out of its reach.
#define FLIGHT (LOOK_AHEAD + UTHROW_STRONG + 3)
static struct {
    const UThrowReach *reach;
    Vec2 cpu[FLIGHT];
    float rise[FLIGHT]; // How fast the throw still has it going up.
    float left[FLIGHT], right[FLIGHT], up[FLIGHT];
    float sinks;        // How much lower an up air on this frame has you, each frame.
    int frames, pose, side;
} ahead;
static void LookAhead(FighterData *you, FighterData *ft) {
    const UThrowCPU *cpu = Numbers();
    const u16 *lows = UThrow_Lows[cpu - UThrow_CPUs];
    float speed = sqrtf(ft->phys.kb_vel.X * ft->phys.kb_vel.X + ft->phys.kb_vel.Y * ft->phys.kb_vel.Y);
    float across = speed > 0 ? ft->phys.kb_vel.X / speed : 0, rise = speed > 0 ? ft->phys.kb_vel.Y / speed : 0;
    float x = ft->phys.pos.X, y = ft->phys.pos.Y, fall = ft->phys.self_vel.Y;
    ahead.reach = &UThrow_Reaches[cpu - UThrow_CPUs];
    ahead.side = you->facing_direction * attempt.faced < 0;
    ahead.pose = attempt.free;
    for (ahead.frames = 0; ahead.frames < FLIGHT && ahead.pose + ahead.frames < UTHROW_POSES; ++ahead.frames) {
        float before = y;
        int since = cpu->free - cpu->lets_go + ahead.pose + ahead.frames;
        fall -= ft->attr.gravity;
        if (fall < -ft->attr.terminal_velocity) fall = -ft->attr.terminal_velocity;
        speed = speed > .051f ? speed - .051f : 0;
        x += across * speed;
        y += rise * speed + fall;
        if (y < before && CrossesFloor(x, before + Low(lows, since - 1), y + Low(lows, since))) break;
        ahead.cpu[ahead.frames] = (Vec2){x, y};
        ahead.rise[ahead.frames] = rise * speed;
    }
    // An attack has gravity on it from its first frame, and a jump doesn't.
    int leaving = attempt.free + 1 == attempt.leapt && !attempt.doubled;
    float left = you->phys.pos.X, right = left, up = you->phys.pos.Y;
    float left_speed = you->phys.self_vel.X, right_speed = left_speed, up_speed = you->phys.self_vel.Y;
    ahead.sinks = leaving ? you->attr.gravity : 0;
    for (int i = 0; i < ahead.frames; ++i) {
        left += left_speed = Drift(you, left_speed, -10);
        right += right_speed = Drift(you, right_speed, 10);
        // Fast falling, he's already going faster than that.
        if ((i || !leaving) && up_speed > -you->attr.terminal_velocity) {
            up_speed -= you->attr.gravity;
            if (up_speed < -you->attr.terminal_velocity) up_speed = -you->attr.terminal_velocity;
        }
        up += up_speed;
        ahead.left[i] = left;
        ahead.right[i] = right;
        ahead.up[i] = up;
    }
}
/* How far up it's hit from this far across, between the two columns it's between. */
static int Edges(const UThrowSpan *row, float across, float *low, float *high) {
    float at = (across + UTHROW_FARTHEST) / UTHROW_COLUMN;
    if (at < 0 || at > UTHROW_COLUMNS - 1) return 0;
    int i = at < UTHROW_COLUMNS - 1 ? (int)at : UTHROW_COLUMNS - 2;
    const UThrowSpan *a = &row[i], *b = a + 1;
    float past = at - i;
    if (a->low > a->high) { if (past <= .5f) return 0; a = b; }
    if (b->low > b->high) { if (past > .5f) return 0; b = a; }
    *low = UTHROW_HEIGHT(a->low + (b->low - a->low) * past);
    *high = UTHROW_HEIGHT(a->high + (b->high - a->high) * past);
    return 1;
}
/* Whether it's hit from there, or within some room of it, with you going up this fast. */
static int Reaches(const UThrowRow row, float across, float up, float speed, float room) {
    float low, high, rising_low, rising_high;
    if (!Edges(row[0], across, &low, &high)) return 0;
    if (Edges(row[1], across, &rising_low, &rising_high)) {
        low += (rising_low - low) * speed / UTHROW_RISING;
        high += (rising_high - high) * speed / UTHROW_RISING;
    }
    return up >= low - room && up <= high + room;
}
/* Whether it's anywhere near being hit from this far up, which it isn't on most frames. */
static int InReach(const UThrowSpan *row, float up) {
    int least = 255, most = 0;
    for (int i = 0; i < UTHROW_COLUMNS; ++i) {
        if (row[i].low > row[i].high) continue;
        if (row[i].low < least) least = row[i].low;
        if (row[i].high > most) most = row[i].high;
    }
    return up >= UTHROW_HEIGHT(least) - 4 && up <= UTHROW_HEIGHT(most) + 4;
}
/* How far over your feet its feet are on a frame, with an up air pressed on another. */
static float Over(float y, int frame, int press) { return y - ahead.up[frame] + (press ? 0 : ahead.sinks * (frame + 1)); }
/* How fast up you're going then. */
static float Going(int frame, int press) { return ahead.up[frame] - ahead.up[frame - 1] - (press ? 0 : ahead.sinks); }
/* As close to this far across, by the way you threw it, as you can have it on a frame by steering. */
static float Steered(int frame, float across) {
    float a = (ahead.cpu[frame].X - ahead.right[frame]) * attempt.faced, b = (ahead.cpu[frame].X - ahead.left[frame]) * attempt.faced;
    float least = a < b ? a : b, most = a < b ? b : a;
    return across < least ? least : across > most ? most : across;
}
/* Whether the strong hit lands after this weak one does. */
static int Follows(FighterData *ft, int press, int weak, float across) {
    int first = press + UTHROW_WEAK - 1 + weak;
    float rise = ahead.rise[first] > ahead.reach->launch ? ahead.rise[first] : ahead.reach->launch, y = ahead.cpu[first].Y, fall = 0;
    for (int link = 1; first + link < ahead.frames; ++link) {
        int strong = UTHROW_WEAK + weak + link - UTHROW_STRONG;
        if (strong >= REACH_WEAK) break;
        rise = rise > .051f ? rise - .051f : 0;
        fall -= ft->attr.gravity;
        if (fall < -ft->attr.terminal_velocity) fall = -ft->attr.terminal_velocity;
        y += rise + fall;
        if (strong >= 0 && Reaches(ahead.reach->linked[ahead.side][strong][link - UTHROW_FIRST_LINK], 
                Steered(first + link, across), Over(y, first + link, press), Going(first + link, press), 0)) return 1;
    }
    return 0;
}
/* Whether an up air pressed this many frames from now lands its strong hit, if you steer for it. When the weak one only
 * might hit, it has to land either way. */
static int UpAirLands(FighterData *ft, int press) {
    const UThrowRow (*poses)[REACH_ROWS] = ahead.reach->alone[ahead.side] + ahead.pose;
    int near = 0;
    for (int row = 0; row < REACH_ROWS && !near; ++row) {
        int frame = press + (row < REACH_WEAK ? UTHROW_STRONG + row : UTHROW_WEAK + row - REACH_WEAK) - 1;
        near = frame < ahead.frames && InReach(poses[frame][row][0], Over(ahead.cpu[frame].Y, frame, press));
    }
    if (!near) return 0;
    int last = press + UTHROW_STRONG - 1;
    if (last >= ahead.frames) return 0;
    float most = Steered(last, UTHROW_FARTHEST);
    for (float across = Steered(last, -UTHROW_FARTHEST); across <= most; ++across) {
        int lost = 0;
        for (int weak = 0; weak < REACH_ROWS - REACH_WEAK && !lost; ++weak) {
            int frame = press + UTHROW_WEAK - 1 + weak, might = 0;
            float at = Steered(frame, across), up = Over(ahead.cpu[frame].Y, frame, press), speed = Going(frame, press);
            for (int off = -2; off <= 2; off += 2) might |= Reaches(poses[frame][REACH_WEAK + weak], at + off, up, speed, WEAK_ROOM);
            if (!might) continue;
            lost = !Follows(ft, press, weak, at);
            if (!lost && Reaches(poses[frame][REACH_WEAK + weak], at, up, speed, 0)) return 1;
        }
        for (int strong = 0; strong < REACH_WEAK && !lost; ++strong) {
            int frame = last + strong;
            if (frame < ahead.frames && Reaches(poses[frame][REACH_STRONG + strong], Steered(frame, across), Over(ahead.cpu[frame].Y, frame, press), Going(frame, press), 0)) return 1;
        }
    }
    return 0;
}

/* When you can act, then when to up air, on the frame you'd press it: this frame's buttons are
 * read after the think, and it's drawn after both. */
static void TrackOverlay(FighterData *you, FighterData *ft) {
    int following = attempt.phase == PHASE_FOLLOW, now = attempt.free + 1;
    attempt.left = attempt.glow = 0;
    attempt.wait = -1;
    if (you->state_id == ASID_THROWHI && (attempt.phase == PHASE_THROWN || attempt.throwing)) {
        attempt.left = Numbers()->free - ++attempt.throwing;
        if (attempt.left < 1) attempt.left = 1;
    }
    else if (attempt.throwing && attempt.green <= GREEN_FRAMES) ++attempt.green;
    if (following && you->state_id == ASID_ATTACKAIRHI) attempt.aired = 1;
    if (!following || !attempt.acted || attempt.aired || result.hit || !attempt.leapt) return;
    if (!attempt.burst) { // From the jump you did, however late it was.
        if (you->state_id < ASID_JUMPF || you->state_id > ASID_FALLAERIALB || !KnockedBack(ft->state_id)) return;
        LookAhead(you, ft);
        for (int i = 0; i < LOOK_AHEAD && attempt.wait < 0; ++i) if (UpAirLands(ft, i)) attempt.wait = i;
        if (attempt.wait > attempt.waited) attempt.waited = attempt.wait;
        if (attempt.wait) return;
        attempt.burst = now;
    }
    if (now - attempt.burst < FADE_FRAMES) attempt.glow = FADE_FRAMES - (now - attempt.burst);
    if (attempt.glow) attempt.wait = 0;
}
/* It goes over the global ones. He's his own color for the rest of the throw, or Invincibility Stoplight
 * would turn him yellow near the start of it. */
static void ShowOverlay(void) {
    static const GXColor yellow = TM_CUE_YELLOW_COLOR, green = TM_CUE_GREEN_COLOR, none = {0, 0, 0, 0};
    GOBJ *hmn = Fighter_GetGObj(0);
    GXColor glow = {255, 80, 255, 255 * attempt.glow / FADE_FRAMES};
    const GXColor *color = 0;
    if (!hmn) return;
    if (On(OPT_UPAIR_OVERLAY) && attempt.glow) color = &glow;
    if (On(OPT_THROW_OVERLAY)) {
        if (attempt.left) color = attempt.left <= YELLOW_FRAMES ? &yellow : &none;
        else if (attempt.green && attempt.green <= GREEN_FRAMES) color = &green;
    }
    event_vars->set_timing_overlay(hmn, color);
}

/* A fuse like Recovery Punish Timing's, under his feet. Each part ends on a frame, and it's burnt up to `at`. */
typedef struct FusePart { int end, hit; GXColor color; } FusePart;
static const GXColor fuse_red = {230, 50, 50, 230}, fuse_yellow = {230, 216, 0, 230};
static void FuseBar(float x0, float x1, float y, float half, float z, GXColor color) {
    GFX_AddVtx(x0, y - half, z, color);
    GFX_AddVtx(x1, y - half, z, color);
    GFX_AddVtx(x1, y + half, z, color);
    GFX_AddVtx(x0, y + half, z, color);
}
static void DrawFuse(FighterData *you, const FusePart *parts, int count, int at, float unit) {
    float start = you->phys.pos.X - parts[count - 1].end * unit / 2, y = you->phys.pos.Y - FUSE_DROP, z = you->phys.pos.Z, spark = start + at * unit;
    event_vars->GFX_Start((count * 2 + 1) * 4, (GFX_Params){.shape = GX_QUADS, .no_depth = true});
    for (int lit = 0; lit < 2; ++lit)
        for (int i = 0; i < count; ++i) {
            float from = start + (i ? parts[i - 1].end : 0) * unit, to = start + parts[i].end * unit, half = parts[i].hit ? FUSE_FIRE_HALF : FUSE_SAFE_HALF;
            if (!lit) FuseBar(i ? from : from - FUSE_PAD, i < count - 1 ? to : to + FUSE_PAD, y, half + FUSE_PAD, z, fuse_backing);
            else FuseBar(from > spark ? from : spark < to ? spark : to, to, y, half, z, parts[i].color);
        }
    FuseBar(spark - FUSE_SPARK_HALF_W, spark + FUSE_SPARK_HALF_W, y, FUSE_SPARK_HALF_H, z, fuse_spark);
}
/* How much of the up throw's left, yellow for as long as he is. Then, in the air, how long until an up air works, and
 * the up air itself, whose thick parts are its weak and strong hits. */
static void DrawFuses(FighterData *you) {
    if (attempt.left && On(OPT_THROW_OVERLAY)) {
        int whole = Numbers()->free - 1;
        FusePart parts[] = {{whole - YELLOW_FRAMES, 0, fuse_red}, {whole, 0, fuse_yellow}};
        DrawFuse(you, parts, 2, whole - attempt.left, FUSE_UNIT);
    }
    int attacking = attempt.phase >= PHASE_FOLLOW && you->state_id == ASID_ATTACKAIRHI, frame = attacking ? (int)you->state.frame - 1 : 0;
    int start = attempt.waited, strong = start + UTHROW_STRONG - 1, over = strong + REACH_WEAK;
    if (!On(OPT_UPAIR_OVERLAY) || start + frame >= over || (!attacking && (attempt.phase != PHASE_FOLLOW || attempt.wait < 0))) return;
    if (frame < 0) frame = 0;
    FusePart parts[] = {{start, 0, fuse_red}, {start + UTHROW_WEAK - 1, 0, fuse_safe_color}, {start + UTHROW_WEAK + 1, 1, fuse_fire_color},
        {strong, 0, fuse_safe_color}, {over, 1, fuse_fire_color}};
    DrawFuse(you, parts, 5, attacking ? start + frame : start - attempt.wait, UPAIR_UNIT);
}

// The D-pad ------------------------------------------------------------------

/* What's held counts as already held, so up never taunts and a restart isn't a new press. */
static void KeepDPadHeld(FighterData *ft) {
    int held = PadGetEngine(ft->pad_index)->held & DPAD_BUTTONS;
    ft->input.held |= held;
    ft->input.x664 |= held;
}
/* From the angle on screen, so a Random one stays, a degree over. */
static void Turn(int step) {
    int angle = next.di + step;
    if (angle < -MOST_ANGLE) angle = -MOST_ANGLE;
    if (angle > MOST_ANGLE) angle = MOST_ANGLE;
    ChangeAngle(0, angle);
}
static void ReadDPad(FighterData *you) {
    HSD_Pad *pad = PadGetEngine(you->pad_index);
    int down = pad->down, held = pad->held, up = held & HSD_BUTTON_DPAD_UP, sides = held & DPAD_SIDES;
    int pressed = down & HSD_BUTTON_DPAD_LEFT ? -1 : down & HSD_BUTTON_DPAD_RIGHT ? 1 : 0;
    if (down & HSD_BUTTON_DPAD_DOWN && !up) {
        start_over = 1;
        dpad.left = 0;
        return;
    }
    // Left or right alone waits a moment, in case up's on its way.
    if (pressed) {
        dpad.side = pressed;
        dpad.left = COMBO_FRAMES;
        dpad.held = dpad.moved = 0;
    }
    if (up && sides) {
        dpad.side = sides & HSD_BUTTON_DPAD_LEFT ? -1 : 1;
        if (!dpad.moved || (++dpad.held >= REPEAT_AFTER && (dpad.held - REPEAT_AFTER) % REPEAT_EVERY == 0)) Turn(dpad.side);
        dpad.moved = 1;
        dpad.left = 0;
        return;
    }
    dpad.held = dpad.moved = 0;
    if (dpad.left && !--dpad.left) NextPosition(dpad.side);
}

// HUD ------------------------------------------------------------------------

/* CPU Actionable, beside the DI Display, then the table's columns. Each of those is one text, whose lines are its
 * header, the best up air's frame, yours, and a note under yours. */
enum { SPOT_ACTIONABLE, SPOT_NAMES, SPOT_JUMP, SPOT_DOUBLE, SPOT_START, SPOT_CONNECTED, SPOTS };
enum { ROW_HEADER, ROW_BEST, ROW_YOURS, ROW_NOTE, ROWS };
static const char *const headers[SPOTS] = {"", "", "Jump/Attack", "Double Jump", "Upair Start", "Connected"};
static void Cell(int spot, int row, const GXColor *color, const char *value) {
    Text *text = event_osds.osd[spot];
    if (!text) return;
    Text_SetText(text, row, "%s", value);
    Text_SetColor(text, row, (GXColor *)color);
}
static void FrameCell(int spot, int row, const GXColor *color, int frame) {
    char value[16];
    if (frame) sprintf(value, "%df", frame);
    else sprintf(value, "-");
    Cell(spot, row, frame ? color : &OSD_White, value);
}
/* The more forgiving colors, by how far yours was from the frames the best up air can do it on. White with none. */
static const GXColor *Compared(int frame, int first, int last) {
    static const GXColor *const colors[] = {&OSD_Cyan, &OSD_Green, &OSD_Yellow, &OSD_Red};
    int off = frame < first ? first - frame : frame > last ? frame - last : 0;
    return first ? colors[OSD_TimingRank(OSD_MORE_FORGIVING, off)] : &OSD_White;
}
/* The best one's for the throw yours is, so they compare. With none of yours up it's for the one you're about to do. */
static void Table(FighterData *you) {
    const UThrowBest *run = result.thrown ? result.best : best;
    const UThrowWay *way = run && run->hit ? &UThrow_Ways[run->way] : 0;
    int hit = way ? run->hit : 0, doubles = way ? DoubleJumpOn(you, way) : 0, given = result.thrown ? result.given : window.frames;
    FrameCell(SPOT_JUMP, ROW_BEST, &OSD_White, way ? way->jump : 0);
    FrameCell(SPOT_DOUBLE, ROW_BEST, &OSD_White, doubles);
    FrameCell(SPOT_START, ROW_BEST, &OSD_White, way ? UpAirOn(hit, way) : 0);
    if (run && !hit) Cell(SPOT_CONNECTED, ROW_BEST, &OSD_Yellow, "None");
    else FrameCell(SPOT_CONNECTED, ROW_BEST, hit <= given ? &OSD_White : &OSD_Yellow, hit);

    // An attack's best on 1, and so is a jump with no best one.
    int timed = way && !result.attack;
    FrameCell(SPOT_JUMP, ROW_YOURS, Compared(result.jump, timed ? way->jump : 1, timed ? way->jump_last : 1), result.jump);
    FrameCell(SPOT_DOUBLE, ROW_YOURS, Compared(result.double_jump, doubles, doubles), result.double_jump);
    FrameCell(SPOT_START, ROW_YOURS, way ? Compared(result.start, UTHROW_LAST_PRESS(hit) - way->start, UTHROW_LAST_PRESS(hit) - way->start_last) : &OSD_White,
        result.start);
    // Cyan's before the CPU could act, then green, yellow and red by how far past it.
    int late = result.frame - result.window;
    if (result.hit) FrameCell(SPOT_CONNECTED, ROW_YOURS, late <= 0 ? &OSD_Cyan : late <= LATE_GREEN ? &OSD_Green : late <= LATE_YELLOW ? &OSD_Yellow : &OSD_Red, result.frame);
    else if (result.done) Cell(SPOT_CONNECTED, ROW_YOURS, &OSD_Red, result.weak ? "Weak" : "MISS");
    else FrameCell(SPOT_CONNECTED, ROW_YOURS, &OSD_White, 0);

    char note[16];
    if (result.early) {
        sprintf(note, "%df Early", result.early);
        Cell(SPOT_JUMP, ROW_NOTE, &OSD_Red, note);
    }
    else Cell(SPOT_JUMP, ROW_NOTE, &OSD_White, result.attack == ASID_ATTACKHI3 ? "Up Tilt" : result.attack == ASID_ATTACKHI4 ? "Up Smash" : result.attack ? "Attack" : "");
}
static void ActionableOSD(void) {
    char value[16];
    sprintf(value, "%df", window.frames);
    EventOSD_Set(SPOT_ACTIONABLE, "CPU Actionable", window.frames ? &OSD_White : &OSD_Yellow, value, "");
}
static void UpdateHUD(int hidden) {
    char line[24];
    int osds = !hidden && On(OPT_OSDS), display = !hidden && On(OPT_DISPLAY);
    EventOSDs_Hide(!osds);
    GOBJ *hmn = Fighter_GetGObj(0);
    if (osds) {
        ActionableOSD();
        if (hmn) Table(hmn->userdata);
    }
    if (hud.di) {
        hud.di->hidden = !display;
        if (next.di) sprintf(line, "%d %s", next.di < 0 ? -next.di : next.di, next.di < 0 ? "Left" : "Right");
        else sprintf(line, "No DI");
        Text_SetText(hud.di, 0, "%s", line);
    }
    if (hud.score) {
        hud.score->hidden = hidden;
        Text_SetText(hud.score, 0, "%d/%d", stats.hits, stats.attempts);
    }
}

#define CENTER_X 320
#define ACTIONABLE_X 484  // The top row's center right.
#define OSDS_Y 30
#define TABLE_Y 94        // Between the OSD grid's second and third rows.
#define TABLE_ROW 17
#define TABLE_SCALE .37f  // As big as its headers fit side by side. The frames are as big as other OSDs'.
#define FRAME_SCALE .45f
#define DISPLAY_X 0       // In the HUD camera's units, 10 pixels each from the middle of the screen.
#define DISPLAY_Y 16.8f
#define DISPLAY_R 2.f
#define DISPLAY_TEXT_Y 63 // Right under it.
#define INPUTS_X 22       // Off to the side of the throw, in the same units as DISPLAY_X.
#define INPUTS_Y -4
static const s16 column_x[SPOTS] = {ACTIONABLE_X, 32, 246, 354, 462, 570};
/* The top half of the stick's gate with the stick in it, like the Wavedash OSD's bottom
 * half: DI never points down here. It's see-through, and between the OSD grid's rows. */
static void DrawDisplay(GOBJ *gobj, int pass) {
    static const float gate[5][2] = {{1, 0}, {.70710678f, .70710678f}, {0, 1}, {-.70710678f, .70710678f}, {-1, 0}};
    if (pass != 2 || restarting || !attempt.phase || !On(OPT_DISPLAY) || Pause_CheckStatus(1) == 2) return;
    COBJ *before = COBJ_GetCurrent();
    CObj_SetCurrent(event_vars->hudcam_gobj->hsd_object);
    GXColor edge = {180, 190, 205, 130}, stick = {255, 255, 255, 200};
    event_vars->GFX_Start(10, (GFX_Params){.shape = GX_LINES, .size = 6, .no_depth = true});
    for (int i = 0; i < 5; ++i) {
        const float *a = gate[i], *b = gate[(i + 1) % 5];
        GFX_AddVtx(DISPLAY_X + a[0] * DISPLAY_R, DISPLAY_Y + a[1] * DISPLAY_R, 0, edge);
        GFX_AddVtx(DISPLAY_X + b[0] * DISPLAY_R, DISPLAY_Y + b[1] * DISPLAY_R, 0, edge);
    }
    float x = sin(next.di * M_1DEGREE), y = cos(next.di * M_1DEGREE);
    event_vars->GFX_Start(2, (GFX_Params){.shape = GX_LINES, .size = 12, .no_depth = true});
    GFX_AddVtx(DISPLAY_X, DISPLAY_Y, 0, stick);
    GFX_AddVtx(DISPLAY_X + x * DISPLAY_R, DISPLAY_Y + y * DISPLAY_R, 0, stick);
    CObj_SetCurrent(before);
}
static void CreateHUD(GOBJ *gobj) {
    int canvas = Text_CreateCanvas(2, 0, 0, 0, 0, GXLINK_HUD, 81, 19);
    EventOSDs_Create(SPOTS);
    for (int i = 0; i < SPOTS; ++i) {
        Text *osd = event_osds.osd[i];
        if (!osd) continue;
        osd->trans.X = column_x[i];
        osd->trans.Y = i == SPOT_ACTIONABLE ? OSDS_Y : TABLE_Y;
        if (i == SPOT_ACTIONABLE) continue;
        Text_AddSubtext(osd, 0, 0, "");
        for (int row = 0; row < ROWS; ++row) {
            float scale = i != SPOT_NAMES && (row == ROW_BEST || row == ROW_YOURS) ? FRAME_SCALE : TABLE_SCALE;
            Text_SetPosition(osd, row, 0, row * TABLE_ROW);
            Text_SetScale(osd, row, scale, scale);
        }
        Text_SetText(osd, ROW_HEADER, "%s", headers[i]);
    }
    Text *names = event_osds.osd[SPOT_NAMES];
    if (names) {
        names->align = 0;
        Text_SetText(names, ROW_BEST, "Simulated Best Upair");
        Text_SetText(names, ROW_YOURS, "Your Attempt");
    }
    PracticeClock_Start(&practice_clock, canvas, 0, 0);
    Text *score = hud.score = Text_CreateText(2, canvas);
    if (score) { // Right over the timer.
        score->kerning = 1;
        score->trans = (Vec3){50, 405, 0};
        score->viewport_scale.X = score->viewport_scale.Y = 1;
        Text_AddSubtext(score, 0, 0, "0/0");
    }
    Text *di = hud.di = EventOSDs_Text(canvas, CENTER_X, DISPLAY_TEXT_Y);
    if (di) {
        di->scale.X = di->scale.Y = .34f;
        Text_AddSubtext(di, 0, 0, "");
    }
    GObj_AddGXLink(gobj, DrawDisplay, GXLINK_HUD, 80);
}

/* While the CPU plays Fox, a controller with what it's pressing. */
static void ThinkInputs(GOBJ *gobj) {
    GOBJ *hmn = Fighter_GetGObj(0);
    int shown = On(OPT_SHOW) && hmn && attempt.phase && Pause_CheckStatus(1) != 2;
    InputDisplay_Update(gobj->userdata, shown ? hmn->userdata : 0);
}
static void CreateInputs(void) {
    Arch_LabData *assets = Archive_GetPublicAddress(event_vars->event_archive, "lab");
    if (!assets) return;
    GOBJ *gobj = GObj_Create(0, 0, 0);
    Controller *controller = calloc(sizeof(Controller));
    GObj_AddUserData(gobj, 4, HSD_Free, controller);
    GObj_AddProc(gobj, ThinkInputs, 4); // After the event's.
    JOBJ *root = InputDisplay_Root();
    InputDisplay_Load(controller, assets->controller, root, (Vec2){INPUTS_X, INPUTS_Y});
    GObj_AddObject(gobj, 3, root);
    GObj_AddGXLink(gobj, GXLink_Common, INPUT_GXLINK, INPUT_GXPRI);
}

/* What's drawn behind the fighters: the fuse, and Double Jump Height, where your jump in the
 * air peaks, as Grabs-ercise has it. The jump's followed once the fighters have moved, which this event's think runs before. */
static JumpLines jump_lines;
static void TrackLines(GOBJ *gobj) {
    GOBJ *hmn = Fighter_GetGObj(0);
    if (!hmn || Pause_CheckStatus(1) == 2) return;
    JumpLines_Measure(&jump_lines, hmn->userdata);
    JumpLines_Track(&jump_lines, hmn->userdata);
}
static void DrawLines(GOBJ *gobj, int pass) {
    GOBJ *hmn = Fighter_GetGObj(0);
    if (pass != LINES_GX_PASS || !hmn) return;
    if (!FUSE_CameraFlag()) DrawFuses(hmn->userdata); // The camera draws this pass twice, and it's see-through.
    if (jump_lines.kind < 0 || !On(OPT_DOUBLE_JUMP)) return;
    JumpLines_DrawDoubleJump(&jump_lines, hmn->userdata, TM_GetSetting(TM_SETTING_LINE_COLOR, TM_LINE_DOUBLE_JUMP));
}
static void CreateLines(void) {
    JumpLines_Reset(&jump_lines);
    GOBJ *lines = GObj_Create(0, 7, 0);
    GObj_AddProc(lines, TrackLines, 15);
    GObj_AddGXLink(lines, DrawLines, LINES_GX_LINK, 255);
}

// The event ------------------------------------------------------------------

void Event_Init(GOBJ *gobj) {
    memset(&attempt, 0, sizeof(attempt));
    memset(&result, 0, sizeof(result));
    memset(&stats, 0, sizeof(stats));
    memset(&dpad, 0, sizeof(dpad));
    memset(&show, 0, sizeof(show));
    best = 0;
    restarting = start_over = place_again = 0;
    Menu_Main.cursor = Menu_Main.scroll = Menu_Help.cursor = Menu_Help.scroll = 0;
    LoadSettings();
    NamePositions();
    OfferFox();
    MatchSwap_Init();
    StartOver();
    CreateHUD(gobj);
    CreateInputs();
    CreateLines();
    stc_match->end_kind = MATCHENDKIND_NONE;
}
static void Step(void) {
    GOBJ *hmn = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    if (!hmn || !cpu) return;
    FighterData *you = hmn->userdata, *ft = cpu->userdata;
    // Fresh moves: a stale throw would launch it less.
    for (int i = 0; i < 2; ++i) memset(Fighter_GetStaleMoveTable(i), 0, 0x2C);
    BenchFollower();
    ReadDPad(you);
    WatchPress(you);
    if (start_over) StartOver();
    if (start_over || place_again) ForgetLast();
    if (!attempt.phase || start_over || place_again || you->flags.dead) Place(); // One you died during doesn't count.
    else if (attempt.phase == PHASE_DONE) {
        if (--attempt.timer <= 0) Place();
    }
    else {
        Watch(you, ft);
        if (attempt.spoiled && ++attempt.spoiled > SPOILED_FRAMES && attempt.phase == PHASE_READY) Place();
    }
    start_over = place_again = 0;
    if (attempt.phase == PHASE_READY) WorkOut(you, ft, next.di, attempt.percent);
    TrackOverlay(you, ft);
    ShowOverlay();
    ShowBest(you, ft);
    SetCPUInputs(ft);
    Tech(ft);
    Behave(cpu);
    KeepDPadHeld(you);
}
void Event_Think(GOBJ *event) {
    if (restarting) return;
    int paused = Pause_CheckStatus(1) == 2;
    if (!paused) Step();
    UpdateHUD(paused);
}
void Event_Update(void) {
    if (!restarting) PracticeClock_Update(&practice_clock, Pause_CheckStatus(1) == 2);
}
