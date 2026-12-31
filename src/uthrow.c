/* Fox Upthrow Followup Practice: grab the CPU next to you, up throw it, and hit it or
 * regrab it before it can act. Its percent goes up through a range you pick.
 * docs/FOX-UPTHROW-FOLLOWUPS.md. */
#include "../MexTK/mex.h"
#include "events.h"
#include "stage_points.h"
#include "event_osds.h"
#include "practice_clock.h"
#include "uthrow_data.h"
#include "uthrow_best.h"

static void OfferFox(void);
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
#define LONGEST 900        // It should have landed or died by now.
#define THROW_DAMAGE 2.f
#define COMBO_FRAMES 4     // Up can come this long after left or right, for both together.
#define REPEAT_AFTER 14    // Held, the angle keeps going from here,
#define REPEAT_EVERY 2
#define EDGE_ROOM 4.f
#define DPAD_SIDES (HSD_BUTTON_DPAD_LEFT | HSD_BUTTON_DPAD_RIGHT)
#define DPAD_BUTTONS (DPAD_SIDES | HSD_BUTTON_DPAD_DOWN | HSD_BUTTON_DPAD_UP)
#define UTHROW_CARRY_TAG 0x55746872 /* "Uthr" */

static void Exit(GOBJ *menu);
static void ResetStats(GOBJ *menu);
static void ChangeStart(GOBJ *menu, int value);
static void ChangeEnd(GOBJ *menu, int value);
static void ChangeCap(GOBJ *menu, int value);
static void ChangeRepeat(GOBJ *menu, int value);
static void ChangePosition(GOBJ *menu, int value);
static void ChangeDI(GOBJ *menu, int value);
static void ChangeAngle(GOBJ *menu, int value);
static void ChangeDisplay(GOBJ *menu, int value);
static void ChangeCPU(GOBJ *menu, int value);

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
static const char *cpu_names[TM_UT_CPU_COUNT] = {"None", "Jump", "Air Dodge", "Neutral Air", "Forward Air", "Back Air", "Up Air", "Down Air", "Down B"};
enum {
    OPT_SWAP, OPT_START, OPT_END, OPT_CAP, OPT_REPEAT, OPT_POSITION, OPT_DI, OPT_ANGLE, OPT_CPU, OPT_DISPLAY, OPT_OSDS,
    OPT_RESET, OPT_HELP, OPT_EXIT, OPT_COUNT
};
static EventOption Options_Help[] = {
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
        .name = "Jump",
        .desc = {"The frame you jumped on, from the first one Fox can act",
                 "on. 1f is cyan, 2f green, 3f yellow, then red. If the best",
                 "up air dashes or turns around first, the frame it jumps",
                 "on is in brackets, and the color goes by that."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Punish and Connected",
        .desc = {"Punish: frames from the first one Fox can act on to",
                 "the last one before the CPU can act, or lands.",
                 "Connected: the frame you hit it on last time. Cyan is in",
                 "time, green up to 4f late, yellow up to 8f, then red."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Best Uair",
        .desc = {"The soonest a simulated perfect up air hits that throw,",
                 "with its DI, to compare Connected to. It's yellow when",
                 "even that's too late. It doesn't know about platforms,",
                 "or what the CPU's Behavior does."},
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
        .kind = OPTKIND_INT,
        .name = "Start Percent",
        .value_num = MOST_PERCENT + 1,
        .val = 1,
        .format = "%d%%",
        .OnChange = ChangeStart,
        .desc = {"The CPU's percent on the first throw. D-pad/C-stick:",
                 "10 at a time. This isn't saved."},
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
        .desc = {"Show how many frames you have to punish the throw,",
                 "which ones you jumped and hit it on last time, and the",
                 "best you could have done. This setting is saved."},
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
    int since;      // Frames since it let go.
    int late;       // Frames it could have acted,
    int did;        // and whether it's done its CPU Behavior.
} attempt;
static struct { int percent, rep, di; } next; // The throw you're on, or about to do. rep counts from 0.
static struct { int frames, floor; } window;  // For the throw you're on.
static struct { int done, hit, frame, window, jump; const UThrowBest *best; } result; // The last one's. jump is 0 for none.
static struct { int hits, attempts; } stats;
static struct { int left, side, held, moved; } dpad; // left: frames a lone left or right still waits for up.
static struct { Text *score, *di; } hud;
static PracticeClock practice_clock;
static int restarting, start_over, place_again;

typedef struct UThrowCarry { int start, end, repeat, di, angle; } UThrowCarry;

static int On(int row) { return Options_Main[row].val; }
static void SetRow(int row, int value) { Options_Main[row].val = Options_Main[row].val_prev = value; }

static void MatchSwap_BeforeRestart(void) {
    UThrowCarry *carry = event_vars->carry_store(UTHROW_CARRY_TAG, sizeof(UThrowCarry));
    restarting = 1;
    if (!carry) return;
    carry->start = On(OPT_START);
    carry->end = On(OPT_END);
    carry->repeat = On(OPT_REPEAT);
    carry->di = On(OPT_DI);
    carry->angle = On(OPT_ANGLE);
}
static void Exit(GOBJ *menu) {
    restarting = 1;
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
/* Moving one past the other takes the other with it. */
static void ChangeStart(GOBJ *menu, int value) {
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
}
static void ChangeCPU(GOBJ *menu, int value) { TM_SetSetting(TM_SETTING_UTHROW, TM_UT_CPU, value); }
static void PickDI(void) {
    next.di = On(OPT_DI) == DI_RANDOM ? HSD_Randi(MOST_ANGLE * 2 + 1) - MOST_ANGLE : On(OPT_ANGLE);
}
static void ChangeDI(GOBJ *menu, int value) { PickDI(); }
/* Picking an angle turns Random off. */
static void ChangeAngle(GOBJ *menu, int value) {
    PutAngle(value);
    SetRow(OPT_DI, DI_ANGLE);
    PickDI();
}
static void LoadSettings(void) {
    const UThrowCarry *carry = event_vars->carry_take(UTHROW_CARRY_TAG, sizeof(UThrowCarry));
    SetRow(OPT_START, carry ? carry->start : 1);
    PutEnd(carry ? carry->end : NO_END);
    SetRow(OPT_REPEAT, carry ? carry->repeat : 1);
    SetRow(OPT_DI, carry ? carry->di : DI_ANGLE);
    PutAngle(carry ? carry->angle : 0);
    SetRow(OPT_CAP, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_CAP));
    SetRow(OPT_POSITION, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_POSITION));
    SetRow(OPT_CPU, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_CPU));
    SetRow(OPT_DISPLAY, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_DI_DISPLAY));
    SetRow(OPT_OSDS, TM_GetSetting(TM_SETTING_UTHROW, TM_UT_OSDS));
    if (On(OPT_CAP)) ApplyCap();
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
 * scripts/uthrow_followups.py has the same sums, checked against real matches. */
static void WorkOutWindow(FighterData *you, FighterData *ft, float percent) {
    const UThrowCPU *cpu = Numbers();
    const u16 *lows = UThrow_Lows[cpu - UThrow_CPUs];
    float knockback = ((percent + THROW_DAMAGE) * .2f * 1.4f + 18) * 1.1f + 75;
    float speed = knockback * .03f, fall = 0, turn = Turned(attempt.phase == PHASE_READY ? next.di : attempt.di) * M_1DEGREE;
    float across = sin(turn), rise = cos(turn);
    float x = you->phys.pos.X + you->facing_direction * cpu->ahead, y = you->phys.pos.Y + cpu->up;
    int waits = cpu->free - cpu->lets_go, last = (int)(knockback * .4f) - 1;
    window.floor = 0;
    for (int i = 0; i < last; ++i) {
        float before = y;
        fall -= ft->attr.gravity;
        if (fall < -ft->attr.terminal_velocity) fall = -ft->attr.terminal_velocity;
        speed = speed > .051f ? speed - .051f : 0;
        x += across * speed;
        y += rise * speed + fall;
        if (i && y < before && CrossesFloor(x, before + Low(lows, i - 1), y + Low(lows, i))) {
            last = i;
            window.floor = 1;
        }
    }
    window.frames = last > waits ? last - waits : 0;
}

/* The fastest up air there is on flat ground, or 0 past the percents it was worked out for. */
static const UThrowBest *BestUpAir(int facing, int angle, float percent) {
    int kind = Numbers() - UThrow_CPUs, turn = (int)(Turned(angle) * facing + UTHROW_BEST_TURN + .5f);
    if (percent >= UTHROW_BEST_PERCENT + 1) return 0;
    const u16 *start = &UThrow_BestStarts[kind * (UTHROW_BEST_TURN * 2 + 1) + turn];
    const UThrowBest *best = &UThrow_Bests[start[0]], *end = &UThrow_Bests[start[1]];
    while (best + 1 < end && best[1].percent <= percent) ++best;
    return best;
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
    ClearItems();
    PickDI();
    Vec3 yours = middle, its = middle;
    yours.X -= facing * half;
    its.X += facing * half;
    Stand(hmn, yours, line, facing, 0);
    Stand(cpu, its, line, -facing, next.percent);
    attempt.phase = PHASE_READY;
    attempt.percent = next.percent;
    attempt.instance = ((FighterData *)cpu->userdata)->dmg.atk_instance_hurtby;
    Match_CorrectCamera();
}
static void StartOver(void) {
    next.percent = On(OPT_START);
    next.rep = 0;
}
/* The same percent until it's been repeated, then the next one, then back to the first. */
static void Advance(void) {
    if (++next.rep < On(OPT_REPEAT)) return;
    next.rep = 0;
    int end = On(OPT_END);
    if (end != NO_END && next.percent >= end) next.percent = On(OPT_START);
    else if (next.percent < MOST_LIVE) ++next.percent;
}
static void Finish(int wait) {
    ++stats.attempts;
    result.done = 1;
    if (!result.hit) result.window = window.frames;
    attempt.phase = PHASE_DONE;
    attempt.timer = wait;
    Advance();
}
static void Connected(void) {
    if (result.hit) return;
    result.hit = 1;
    result.frame = attempt.free;
    result.window = window.frames;
    ++stats.hits;
}
/* A hit is damage with hitlag from a new move: the throw's lasers have none. */
static int GotHit(FighterData *ft) {
    return ft->dmg.percent > attempt.percent && Frozen(ft) && ft->dmg.atk_instance_hurtby != attempt.instance;
}
static void Follow(FighterData *you, FighterData *ft) {
    int state = ft->state_id, held = Held(state);
    ++attempt.since;
    if (you->state_id != ASID_THROWHI) attempt.acted = 1;
    if (attempt.acted) ++attempt.free;
    // Like a hit, a jump comes after the think in its frame, so it's seen on the next with the count at its own.
    if (!result.jump && !result.hit && you->state_id == ASID_KNEEBEND) result.jump = attempt.free;
    if (held || GotHit(ft)) Connected();
    int dead = ft->flags.dead || state <= ASID_DEADUPFALLHITCAMERAICE;
    int landed = !held && !Frozen(ft) && !ft->phys.air_state;
    int ledge = state >= ASID_CLIFFCATCH && state <= ASID_CLIFFWAIT;
    // Another hit or a regrab starts the count over. Hitlag from its own attack only holds it up.
    if (held || ft->flags.hitstun) attempt.late = attempt.did = 0;
    else if (!Frozen(ft)) ++attempt.late;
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
            memset(&result, 0, sizeof(result));
            attempt.phase = PHASE_FOLLOW;
            attempt.instance = ft->dmg.atk_instance_hurtby;
            WorkOutWindow(you, ft, attempt.percent);
            result.window = window.frames;
            result.best = BestUpAir(you->facing_direction < 0 ? -1 : 1, attempt.di, attempt.percent);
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
    }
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

/* A name and a value each, so they fit between the OSD grid's top rows, over the throw.
 * The DI Display's place is the first. */
enum { SPOT_DI, SPOT_JUMP, SPOT_PUNISH, SPOT_CONNECTED, SPOT_BEST, SPOTS };
/* The usual colors, by how far it was from when you should have: frame 1, unless the best
 * up air needs a dash or a turnaround first. */
static void JumpOSD(void) {
    char value[24];
    if (!result.jump) {
        EventOSD_Clear(SPOT_JUMP, "Jump");
        return;
    }
    int first = result.best && result.best->hit ? result.best->jump >> 4 : 1, last = first > 1 ? result.best->jump & 15 : 1;
    int off = result.jump < first ? first - result.jump : result.jump > last ? result.jump - last : 0;
    if (first > 1) sprintf(value, "%df (%df)", result.jump, first);
    else sprintf(value, "%df", result.jump);
    EventOSD_Set(SPOT_JUMP, "Jump", !off ? &OSD_Cyan : off == 1 ? &OSD_Green : off == 2 ? &OSD_Yellow : &OSD_Red, value, "");
}
/* For the same throw as Connected, so you can compare them. */
static void BestOSD(void) {
    char value[16];
    if (!result.best) {
        EventOSD_Clear(SPOT_BEST, "Best Uair");
        return;
    }
    if (result.best->hit) sprintf(value, "%df", result.best->hit);
    else sprintf(value, "None");
    EventOSD_Set(SPOT_BEST, "Best Uair", result.best->hit && result.best->hit <= result.window ? &OSD_White : &OSD_Yellow, value, "");
}
static void PunishOSD(void) {
    char value[16];
    sprintf(value, "%df", window.frames);
    EventOSD_Set(SPOT_PUNISH, "Punish", window.frames ? &OSD_White : &OSD_Yellow, value, "");
}
/* The last one's, until the next throw: cyan's before the CPU could act, then green, yellow
 * and red by how late it was. */
static void ConnectedOSD(void) {
    char value[16];
    if (result.hit) {
        int late = result.frame - result.window;
        sprintf(value, "%df", result.frame);
        EventOSD_Set(SPOT_CONNECTED, "Connected", late <= 0 ? &OSD_Cyan : late <= LATE_GREEN ? &OSD_Green : late <= LATE_YELLOW ? &OSD_Yellow : &OSD_Red, value, "");
    }
    else if (result.done) EventOSD_Set(SPOT_CONNECTED, "Connected", &OSD_Red, "MISS", "");
    else EventOSD_Clear(SPOT_CONNECTED, "Connected");
}
static void UpdateHUD(int hidden) {
    char line[24];
    int osds = !hidden && On(OPT_OSDS), display = !hidden && On(OPT_DISPLAY);
    EventOSDs_Hide(!osds);
    if (osds) {
        EventOSDs_Header("", "");
        JumpOSD();
        PunishOSD();
        ConnectedOSD();
        BestOSD();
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

#define SPOT_X(i) (320 + SPOT_SPACING * ((i) - (SPOTS - 1) * .5f))
#define SPOT_SPACING 102
#define DISPLAY_X -18.7f  // Over SPOT_X(SPOT_DI).
#define DISPLAY_Y 16.8f   // In the HUD camera's units, 10 pixels each from the middle of the screen.
#define DISPLAY_R 2.f
#define DISPLAY_TEXT_Y 63 // Right under it.
#define OSDS_Y 30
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
        osd->trans.X = SPOT_X(i);
        osd->trans.Y = OSDS_Y;
        osd->scale.X = osd->scale.Y = .42f;
    }
    PracticeClock_Start(&practice_clock, canvas, 0, 0);
    Text *score = hud.score = Text_CreateText(2, canvas);
    if (score) { // Right over the timer.
        score->kerning = 1;
        score->trans = (Vec3){50, 405, 0};
        score->viewport_scale.X = score->viewport_scale.Y = 1;
        Text_AddSubtext(score, 0, 0, "0/0");
    }
    Text *di = hud.di = EventOSDs_Text(canvas, SPOT_X(SPOT_DI), DISPLAY_TEXT_Y);
    if (di) {
        di->scale.X = di->scale.Y = .34f;
        Text_AddSubtext(di, 0, 0, "");
    }
    GObj_AddGXLink(gobj, DrawDisplay, GXLINK_HUD, 80);
}

// The event ------------------------------------------------------------------

void Event_Init(GOBJ *gobj) {
    memset(&attempt, 0, sizeof(attempt));
    memset(&result, 0, sizeof(result));
    memset(&stats, 0, sizeof(stats));
    memset(&dpad, 0, sizeof(dpad));
    restarting = start_over = place_again = 0;
    Menu_Main.cursor = Menu_Main.scroll = Menu_Help.cursor = Menu_Help.scroll = 0;
    LoadSettings();
    NamePositions();
    OfferFox();
    MatchSwap_Init();
    StartOver();
    CreateHUD(gobj);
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
    if (start_over) StartOver();
    if (!attempt.phase || start_over || place_again || you->flags.dead) Place(); // One you died during doesn't count.
    else if (attempt.phase == PHASE_DONE) {
        if (--attempt.timer <= 0) Place();
    }
    else {
        Watch(you, ft);
        if (attempt.spoiled && ++attempt.spoiled > SPOILED_FRAMES && attempt.phase == PHASE_READY) Place();
    }
    start_over = place_again = 0;
    if (attempt.phase == PHASE_READY) WorkOutWindow(you, ft, attempt.percent);
    SetCPUInputs(ft);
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
