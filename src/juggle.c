/* Juggle Training: the CPU falls from the top of the screen and mixes up how it
 * gets down, and you keep hitting it back up. docs/JUGGLE-TRAINING.md. */
#include "../MexTK/mex.h"
#include "events.h"
#include "stage_points.h"
#include "match_swap.h"
#include "aerial_frames.h"

#define START_HEIGHT .6f   // Of the top blast zone, over the stage.
#define NEAR_MOST 15.f     // Start Distance: how far to your side it starts.
#define FAR_LEAST 40.f
#define FAR_MOST 65.f
#define EDGE_INSET 8.f     // It never aims closer than this to the stage's edge.
#define BELOW 5.f          // Off the side and this far under the stage, it's gone.
#define DONE_FRAMES 60     // The result stays this long before the next one falls.
#define SAME_MOVE_FRAMES 30 // A move that hits again this soon is still one hit.
#define GROUND_LONGEST 300 // It should have shielded by now.
#define STICK 127
#define STICK_DIAGONAL 90
#define DODGE_INVINCIBLE 4 // The first frame of an air dodge that can't be hit.
#define DODGE_FAR 45.f     // About how far one to the side goes, with the fall after it.
#define UNDER_IT 40.f      // You're below it if you're within this of it.
#define REACH_LEAST 14     // "As it reaches you": its feet this far over yours,
#define REACH_RANDOM 14    // or up to this much more.
#define NOW_RANDOM 7       // "Right away" waits up to this many frames, less one.
#define TECH_PRESS_AGO 10  // As in Grabs-ercise's TechInputs.
#define GAW_AIR_FIRST 347  // Mr. Game & Watch's own neutral, back and up airs.
#define GAW_AIR_LAST 349
#define FIRST_SPECIAL 341  // Every state from here is the character's own.

static void Exit(GOBJ *menu);
static void ResetStats(GOBJ *menu);
static void ChangeSetting(GOBJ *menu, int value);
static void ChangePercentMin(GOBJ *menu, int value);
static void ChangePercentMax(GOBJ *menu, int value);

// Menu -----------------------------------------------------------------------

static const char *distance_names[] = {"Random", "Near", "Far"};
static const char *fall_names[] = {"Mix", "Always", "Never"};
static const char *di_names[] = {"Random", "None", "Toward You", "Away"};
enum {
    OPT_SWAP, OPT_PERCENT_MIN, OPT_PERCENT_MAX, OPT_DISTANCE, OPT_AERIAL, OPT_NOTHING, OPT_DODGE, OPT_JUMP,
    OPT_FALL, OPT_DI, OPT_RESET, OPT_HELP, OPT_EXIT, OPT_COUNT
};
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_MENU,
        .name = "Change Characters/Stage",
        .desc = {"Pick your character, the CPU's and a legal stage,",
                 "then restart once with all of them."},
        .menu = &MatchSwap_Menu,
    },
    {
        .kind = OPTKIND_INT,
        .name = "CPU Percent Min",
        .value_num = TM_JUGGLE_PERCENT_COUNT,
        .format = "%d%%",
        .OnChange = ChangePercentMin,
        .desc = {"The lowest percent the CPU starts at. Each new one",
                 "picks a percent from Min to Max. Set both the same",
                 "for one percent. This setting is saved."},
    },
    {
        .kind = OPTKIND_INT,
        .name = "CPU Percent Max",
        .value_num = TM_JUGGLE_PERCENT_COUNT,
        .format = "%d%%",
        .OnChange = ChangePercentMax,
        .desc = {"The highest percent the CPU starts at.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Start Distance",
        .value_num = TM_JUGGLE_DISTANCE_COUNT,
        .values = distance_names,
        .OnChange = ChangeSetting,
        .desc = {"How far to your side the CPU starts falling.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Aerials",
        .OnChange = ChangeSetting,
        .desc = {"It can come down with any of its aerials: right",
                 "away, partway down, or timed to be out as it",
                 "reaches you. This setting is saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Do Nothing",
        .OnChange = ChangeSetting,
        .desc = {"It can come down without doing anything. It still",
                 "drifts and fast falls. This setting is saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Air Dodge",
        .OnChange = ChangeSetting,
        .desc = {"It can air dodge in place, to the side or down.",
                 "Then it can't do anything until it lands.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Double Jump",
        .OnChange = ChangeSetting,
        .desc = {"It can double jump, then pick again. It doesn't",
                 "get the jump back until it lands.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Fast Fall",
        .value_num = TM_JUGGLE_FALL_COUNT,
        .values = fall_names,
        .OnChange = ChangeSetting,
        .desc = {"Mix: right away, partway down or not at all.",
                 "Always: as soon as it can.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "CPU DI",
        .value_num = TM_JUGGLE_DI_COUNT,
        .values = di_names,
        .OnChange = ChangeSetting,
        .desc = {"How it DIs each hit. Random is one of eight ways",
                 "or no DI. This setting is saved."},
    },
    {
        .kind = OPTKIND_FUNC,
        .name = "Reset Stats",
        .desc = {"Start the counts and the timer over."},
        .OnSelect = ResetStats,
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Help",
        .desc = {"Keep hitting it until it's KO'd. It got down once",
                 "it lands, platforms too, and can act again, so you",
                 "can still hit its landing lag. It's also over if",
                 "it grabs the ledge or goes below the stage."},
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
    .name = "Juggle Training",
    .option_num = OPT_COUNT,
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;

// State ----------------------------------------------------------------------

enum { PHASE_NONE, PHASE_JUGGLE, PHASE_DONE };
enum { END_NONE, END_KO, END_DOWN, END_BELOW, END_LEDGE };
/* What it did since you last hit it. */
typedef struct Did {
    int option, aerial; // ACT_* and its place in aerials.
    int jumped, fast;
} Did;
static struct {
    int phase, timer;
    int hits;
    float started, percent; // Its percent as it appeared, and last frame.
    int instance;   // The move that last hit it,
    int since;      // and how long ago.
    int held;       // You had it in a grab last frame.
    int grounded;   // Frames on the ground.
    s8 di[2];       // Its stick for this hit.
    Did did;
} attempt;
static struct {
    int end, hits;
    Did did;
} result;
static struct { int attempts, hits, best, kos; } stats;

/* How it means to come down, picked when it can act, without looking at what
 * you're pressing. */
enum { ACT_NOTHING, ACT_AERIAL, ACT_DODGE, ACT_JUMP };
enum { WHEN_NOW, WHEN_PARTWAY, WHEN_REACH };
enum { FAST_NONE, FAST_NOW, FAST_LATE };
enum { DRIFT_NONE, DRIFT_TOWARD, DRIFT_AWAY, DRIFT_PLATFORM };
enum { DODGE_IN_PLACE, DODGE_SIDE, DODGE_DOWN, DODGE_COUNT };
static struct {
    int made, started;
    int option, aerial;
    int when, wait; // WHEN_NOW's frames left.
    float at;       // WHEN_PARTWAY's height.
    float reach;    // WHEN_REACH's.
    int fast;
    float fast_at;  // FAST_LATE's height.
    int drift;
    float x;        // Where it's drifting to.
    int dodge, side;
    int jumps;      // How many it had used.
    int pressed;    // Last frame, so this one lets go.
} plan;

static int restarting;

/* Its aerials, in LedgeAerials' order, and the C-stick for each: forward is the
 * way it faces. A neutral air is A. */
static const struct { const char *name; s8 ahead, up; } aerials[] = {
    {"neutral air", 0, 0}, {"forward air", 1, 0}, {"down air", 0, -1}, {"back air", -1, 0}, {"up air", 0, 1},
};

static void MatchSwap_BeforeRestart(void) { restarting = 1; }
static void Exit(GOBJ *menu) {
    restarting = 1;
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

// Settings -------------------------------------------------------------------

static const struct { u8 row, id; } saved[] = {
    {OPT_PERCENT_MIN, TM_JUGGLE_PERCENT_MIN}, {OPT_PERCENT_MAX, TM_JUGGLE_PERCENT_MAX},
    {OPT_DISTANCE, TM_JUGGLE_DISTANCE}, {OPT_AERIAL, TM_JUGGLE_AERIAL}, {OPT_NOTHING, TM_JUGGLE_NOTHING},
    {OPT_DODGE, TM_JUGGLE_DODGE}, {OPT_JUMP, TM_JUGGLE_JUMP}, {OPT_FALL, TM_JUGGLE_FALL}, {OPT_DI, TM_JUGGLE_DI},
};
typedef char juggle_saves_every_setting[countof(saved) == TM_JUGGLE_PREF_COUNT ? 1 : -1];
static void LoadSettings(void) {
    for (int i = 0; i < (int)countof(saved); ++i) {
        EventOption *option = &Options_Main[saved[i].row];
        option->val = option->val_prev = TM_GetSetting(TM_SETTING_JUGGLE, saved[i].id);
    }
}
/* Every row's as it is now: only the one that changed is different. */
static void ChangeSetting(GOBJ *menu, int value) {
    for (int i = 0; i < (int)countof(saved); ++i)
        TM_SetSetting(TM_SETTING_JUGGLE, saved[i].id, Options_Main[saved[i].row].val);
}
/* Moving one past the other takes the other with it. */
static void ChangePercentMin(GOBJ *menu, int value) {
    EventOption *max = &Options_Main[OPT_PERCENT_MAX];
    if (max->val < value) max->val = max->val_prev = value;
    ChangeSetting(menu, value);
}
static void ChangePercentMax(GOBJ *menu, int value) {
    EventOption *min = &Options_Main[OPT_PERCENT_MIN];
    if (min->val > value) min->val = min->val_prev = value;
    ChangeSetting(menu, value);
}
static int On(int row) { return Options_Main[row].val; }
static void ResetStats(GOBJ *menu) {
    memset(&stats, 0, sizeof(stats));
    stc_match->time_seconds = 0;
    stc_match->time_ms = 0;
}

// The stage ------------------------------------------------------------------

static int StageLow(float *low) {
    int found = 0;
    for (int i = 0; i < LineCount(); ++i) {
        Vec2 a, b;
        int platform;
        if (!FloorLine(i, &a, &b, &platform) || platform) continue;
        float y = a.Y < b.Y ? a.Y : b.Y;
        if (!found || y < *low) *low = y;
        found = 1;
    }
    return found;
}
/* The floor it'd land on from here, or the stage's level if it's off the side. */
static float FloorUnder(float x, float y) {
    float best = 0, at;
    int found = 0;
    for (int i = 0; i < LineCount(); ++i)
        if (LineY(i, x, &at) && at <= y && (!found || at > best)) { best = at; found = 1; }
    if (!found) StageLow(&best);
    return best;
}
static float OnStage(float x) {
    float left, right;
    GroundEdges(&left, &right);
    if (x < left + EDGE_INSET) return left + EDGE_INSET;
    return x > right - EDGE_INSET ? right - EDGE_INSET : x;
}
static int OffStage(float x) {
    float left, right;
    GroundEdges(&left, &right);
    return x < left || x > right;
}
/* The middle of a platform under it, at random. */
static int PickPlatform(float y, float *x) {
    int count = 0;
    for (int i = 0; i < LineCount(); ++i) {
        Vec2 a, b;
        int platform;
        if (!FloorLine(i, &a, &b, &platform) || !platform || a.Y > y || b.X - a.X < 10) continue;
        if (HSD_Randi(++count) == 0) *x = (a.X + b.X) * .5f;
    }
    return count;
}

// Fighters -------------------------------------------------------------------

static float RandomRange(float low, float high) { return low + (high - low) * HSD_Randf(); }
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
// Rebirth also clears a KO, and both what's left of a hit or a throw.
static void Refresh(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
    ft->flags.hitstun = 0;
    ft->dmg.hitlag_frames = 0;
    ft->shield.health = (*stc_ftcommon)->x260;
}
static void MakeHittable(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    ft->hurt.kind_game = ft->hurt.kind_script = 0;
    ft->hurt.intang_frames.ledge = ft->hurt.intang_frames.respawn = 0;
    Fighter_SetAllHurtboxState(fighter, 0);
}
static void PlaceYou(void) {
    GOBJ *you = Fighter_GetGObj(0);
    FighterData *ft = you->userdata;
    Vec3 ground;
    int line;
    GroundPoint(0, &ground, &line);
    Refresh(you);
    GroundAt(you, ground, line);
    ft->facing_direction = ft->facing_direction_prev = 1;
    Fighter_EnterWait(you);
    MakeHittable(you);
    SetPercent(ft, 0);
    SnapCamera(you);
}
// A CPU Nana sits out: only Popo falls.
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

/* The next one: at the top of the screen, to one side of you, already falling. */
static void Drop(void) {
    GOBJ *cpu = Fighter_GetGObj(1);
    FighterData *ft = cpu->userdata, *you = Fighter_GetGObj(0)->userdata;
    int distance = On(OPT_DISTANCE), low = On(OPT_PERCENT_MIN), high = On(OPT_PERCENT_MAX);
    float apart = distance == TM_JUGGLE_DISTANCE_NEAR ? RandomRange(0, NEAR_MOST) :
        distance == TM_JUGGLE_DISTANCE_FAR ? RandomRange(FAR_LEAST, FAR_MOST) : RandomRange(0, FAR_MOST);
    int side = HSD_Randi(2) ? 1 : -1;
    float from = OnStage(you->phys.pos.X), x = from + side * apart;
    if (OnStage(x) != x) x = OnStage(from - side * apart); // There's more room on your other side.
    float ground = 0;
    StageLow(&ground);
    memset(&attempt, 0, sizeof(attempt));
    memset(&plan, 0, sizeof(plan));
    Refresh(cpu);
    ft->phys.pos = (Vec3){x, ground + START_HEIGHT * Stage_GetBlastzoneTop(), 0};
    ClearVelocity(ft);
    ft->facing_direction = ft->facing_direction_prev = x > you->phys.pos.X ? -1 : 1;
    Fighter_SetAirborne(ft);
    Fighter_EnterFall(cpu);
    ft->jump.jumps_used = 1; // As after a jump: the double jump is still there.
    UpdatePosition(cpu);
    MakeHittable(cpu);
    SetPercent(ft, low < high ? low + HSD_Randi(high - low + 1) : low);
    SetPercent(you, 0); // Its aerials don't add up on you.
    SnapCamera(cpu);
    ft->cpu.ai = 15;
    attempt.phase = PHASE_JUGGLE;
    attempt.started = attempt.percent = ft->dmg.percent;
    attempt.instance = ft->dmg.atk_instance_hurtby;
}

static int Frozen(FighterData *ft) { return ft->flags.freeze || ft->flags.hitlag || ft->dmg.hitlag_frames > 0; }
/* Held, thrown or carried, by any grab or command grab. */
static int Held(int state) {
    return (state >= ASID_CAPTUREPULLEDHI && state <= ASID_CAPTUREFOOT) ||
        (state >= ASID_THROWNF && state <= ASID_THROWNLWWOMEN) ||
        (state >= ASID_SHOULDEREDWAIT && state <= ASID_SHOULDEREDTURN) ||
        (state >= ASID_THROWNFF && state <= ASID_THROWNFLW) ||
        (state >= ASID_CAPTURECAPTAIN && state <= ASID_THROWNKIRBY) ||
        (state >= ASID_CAPTUREMEWTWO && state <= ASID_THROWNMEWTWOAIR);
}
static int KnockedBack(int state) {
    return (state >= ASID_DAMAGEHI1 && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL;
}
/* Tumbling, out of which it can attack and double jump, but not air dodge
 * until it wiggles out (ftCo_DamageFall_IASA). */
static int Tumbling(int state) {
    return (state >= ASID_DAMAGEFLYHI && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL;
}
static int Attacking(FighterData *ft) {
    return (ft->state_id >= ASID_ATTACKAIRN && ft->state_id <= ASID_ATTACKAIRLW) ||
        (ft->kind == FTKIND_GAW && ft->state_id >= GAW_AIR_FIRST && ft->state_id <= GAW_AIR_LAST);
}
/* In the air and able to act. A character's own state that isn't an aerial is
 * its double jump, since it never does a special. */
static int Free(FighterData *ft) {
    int state = ft->state_id;
    return (state >= ASID_JUMPF && state <= ASID_FALLAERIALB) || (KnockedBack(state) && !ft->flags.hitstun) ||
        (state >= FIRST_SPECIAL && !Attacking(ft));
}
static float Rising(FighterData *ft) { return ft->phys.self_vel.Y + ft->phys.kb_vel.Y; }
/* How far it falls in this many frames. */
static float FallBy(FighterData *ft, int frames) {
    float vy = ft->phys.self_vel.Y, fallen = 0;
    for (int i = 0; i < frames; ++i) {
        if (!ft->flags.is_fastfall) {
            vy -= ft->attr.gravity;
            if (vy < -ft->attr.terminal_velocity) vy = -ft->attr.terminal_velocity;
        }
        fallen -= vy;
    }
    return fallen;
}

// The plan -------------------------------------------------------------------

static void PickDrift(FighterData *ft, FighterData *you) {
    float x = ft->phys.pos.X, platform = x;
    plan.drift = HSD_Randi(PickPlatform(ft->phys.pos.Y, &platform) ? DRIFT_PLATFORM + 1 : DRIFT_PLATFORM);
    plan.side = x < you->phys.pos.X ? -1 : 1;
    plan.x = plan.drift == DRIFT_PLATFORM ? platform : plan.drift == DRIFT_AWAY ? x + plan.side * 100 : x;
}
static void MakePlan(FighterData *ft, FighterData *you) {
    float x = ft->phys.pos.X, y = ft->phys.pos.Y, floor = FloorUnder(x, y), over = y - floor;
    int jump = On(OPT_JUMP) && ft->jump.jumps_used < ft->attr.max_jumps;
    int options[3], count = 0;
    memset(&plan, 0, sizeof(plan));
    plan.made = 1;
    plan.jumps = ft->jump.jumps_used;
    PickDrift(ft, you);
    if (On(OPT_AERIAL)) options[count++] = ACT_AERIAL;
    if (On(OPT_NOTHING)) options[count++] = ACT_NOTHING;
    if (On(OPT_DODGE)) options[count++] = ACT_DODGE;
    plan.option = count ? options[HSD_Randi(count)] : ACT_NOTHING;
    plan.aerial = HSD_Randi(countof(aerials));
    plan.dodge = HSD_Randi(DODGE_COUNT);
    if (jump && HSD_Randi(4) == 0) plan.option = ACT_JUMP;
    // Half the time as it reaches you. There's no point right as the first fall starts.
    int when = HSD_Randi(4);
    plan.when = when < 2 ? WHEN_REACH : when == 2 || !(attempt.hits || attempt.did.jumped) ? WHEN_PARTWAY : WHEN_NOW;
    plan.wait = HSD_Randi(NOW_RANDOM);
    plan.at = floor + over * RandomRange(.35f, .75f);
    plan.reach = REACH_LEAST + HSD_Randi(REACH_RANDOM + 1);
    int fall = On(OPT_FALL);
    plan.fast = fall == TM_JUGGLE_FALL_ALWAYS ? FAST_NOW : fall == TM_JUGGLE_FALL_NEVER ? FAST_NONE : HSD_Randi(3);
    plan.fast_at = floor + over * RandomRange(.25f, .75f);
    if (OffStage(x)) { // It only tries to get back over the stage.
        plan.option = jump ? ACT_JUMP : ACT_NOTHING;
        plan.when = over > 20 ? WHEN_REACH : WHEN_NOW;
        plan.fast = FAST_NONE;
        plan.wait = 0;
    }
}

/* Whether it's time. "As it reaches you" starts an aerial early enough to be
 * out by then, however slow it is. */
static int Ready(FighterData *ft, FighterData *you) {
    float x = ft->phys.pos.X, y = ft->phys.pos.Y, floor = FloorUnder(x, y);
    int lead = plan.option == ACT_AERIAL ? LedgeAerials[ft->kind][plan.aerial].first :
        plan.option == ACT_DODGE ? DODGE_INVINCIBLE : 1;
    float then = y - FallBy(ft, lead);
    float ahead = FloorUnder(x + ft->phys.self_vel.X * lead, y); // It can be drifting over a platform.
    if (ahead > floor) floor = ahead;
    if (plan.option == ACT_AERIAL && then <= floor) return 0; // It'd land before it could hit.
    if (plan.when == WHEN_NOW) return plan.wait-- <= 0;
    if (Rising(ft) >= 0) return 0;
    if (plan.when == WHEN_PARTWAY) return y <= plan.at;
    float meet = floor, feet = you->phys.pos.Y;
    // You, or a platform over you that it'd land on first.
    if (fabs(x - you->phys.pos.X) < UNDER_IT && feet < y && feet > meet) meet = feet;
    return then <= meet + plan.reach;
}

/* The stick toward where it's drifting, or against it if it'd coast past. */
static int DriftStick(FighterData *ft, FighterData *you) {
    float x = ft->phys.pos.X, to = plan.drift == DRIFT_TOWARD ? you->phys.pos.X : plan.x;
    if (plan.drift == DRIFT_NONE && !OffStage(x)) return 0;
    float vx = ft->phys.self_vel.X, friction = ft->attr.aerial_friction;
    float left = OnStage(to) - x - (friction > 0 ? vx * fabs(vx) / (2 * friction) : 0);
    if (fabs(left) < 3) return 0;
    return left > 0 ? STICK : -STICK;
}

/* This frame's buttons for the plan. The game reads them right after this, and
 * decides what they do. */
static void Press(FighterData *ft) {
    int side = plan.side;
    plan.pressed = 1;
    switch (plan.option) {
        case ACT_JUMP: ft->cpu.held = PAD_BUTTON_X; break;
        case ACT_DODGE:
            if (OffStage(ft->phys.pos.X + side * DODGE_FAR)) side = -side;
            ft->cpu.held = PAD_TRIGGER_L;
            ft->cpu.lstickX = plan.dodge == DODGE_SIDE ? side * STICK : plan.dodge == DODGE_DOWN ? side * STICK_DIAGONAL : 0;
            ft->cpu.lstickY = plan.dodge == DODGE_DOWN ? -STICK_DIAGONAL : 0;
            break;
        case ACT_AERIAL:
            if (aerials[plan.aerial].ahead || aerials[plan.aerial].up) {
                ft->cpu.cstickX = aerials[plan.aerial].ahead * (ft->facing_direction < 0 ? -STICK : STICK);
                ft->cpu.cstickY = aerials[plan.aerial].up * STICK;
                return;
            }
            ft->cpu.held = PAD_BUTTON_A;
            ft->cpu.lstickX = 0;
            break;
    }
}
/* What it pressed for came out. */
static int CameOut(FighterData *ft) {
    switch (plan.option) {
        case ACT_JUMP: return ft->jump.jumps_used > plan.jumps;
        case ACT_DODGE: return ft->state_id == ASID_ESCAPEAIR;
        case ACT_AERIAL: return Attacking(ft);
    }
    return 0;
}
static void ComeDown(FighterData *ft, FighterData *you) {
    if (ft->flags.is_fastfall) attempt.did.fast = 1;
    if (plan.made && !plan.started && CameOut(ft)) {
        plan.started = 1;
        if (plan.option == ACT_JUMP) attempt.did.jumped = 1;
        else {
            attempt.did.option = plan.option;
            attempt.did.aerial = plan.aerial;
        }
    }
    int fresh = !plan.pressed;
    plan.pressed = 0;
    if (Free(ft)) {
        // After an aerial or a jump, it picks again.
        if (!plan.made || plan.started) MakePlan(ft, you);
        if (plan.option != ACT_NOTHING && Ready(ft, you) && !(plan.option == ACT_DODGE && Tumbling(ft->state_id))) {
            ft->cpu.lstickX = DriftStick(ft, you);
            if (fresh) Press(ft);
            return;
        }
        if (Tumbling(ft->state_id)) { // A flick to the side wiggles out.
            if (fresh) ft->cpu.lstickX = DriftStick(ft, you) < 0 ? -STICK : STICK;
            plan.pressed = fresh;
            return;
        }
    }
    ft->cpu.lstickX = DriftStick(ft, you);
    int fast = plan.fast == FAST_NOW || (plan.fast == FAST_LATE && ft->phys.pos.Y <= plan.fast_at);
    // Not while an aerial's starting up: it was timed without one.
    int starting = Attacking(ft) && ft->state.frame < LedgeAerials[ft->kind][plan.aerial].first;
    if (fast && fresh && !starting && !ft->flags.is_fastfall && ft->phys.self_vel.Y < 0 && ft->state_id != ASID_ESCAPEAIR) {
        ft->cpu.lstickX = 0;
        ft->cpu.lstickY = -STICK;
        plan.pressed = 1;
    }
}

// Hits -----------------------------------------------------------------------

static void PickDI(FighterData *ft, FighterData *you) {
    static const s8 ways[][2] = {
        {0, 0}, {STICK, 0}, {-STICK, 0}, {0, STICK}, {0, -STICK}, {STICK_DIAGONAL, STICK_DIAGONAL},
        {-STICK_DIAGONAL, STICK_DIAGONAL}, {STICK_DIAGONAL, -STICK_DIAGONAL}, {-STICK_DIAGONAL, -STICK_DIAGONAL},
    };
    int choice = On(OPT_DI), away = ft->phys.pos.X < you->phys.pos.X ? -1 : 1;
    int way = choice == TM_JUGGLE_DI_RANDOM ? HSD_Randi(countof(ways)) : 0;
    attempt.di[0] = choice == TM_JUGGLE_DI_TOWARD ? -away * STICK : choice == TM_JUGGLE_DI_AWAY ? away * STICK : ways[way][0];
    attempt.di[1] = ways[way][1];
}
/* Its stick through a hit's hitlag, as if it had been there all along, so it's
 * DI and never a Smash DI (Grabs-ercise's DIInputs). */
static void HoldDI(FighterData *ft) {
    if (!attempt.di[0] && !attempt.di[1]) return;
    ft->cpu.lstickX = attempt.di[0];
    ft->cpu.lstickY = attempt.di[1];
    ft->input.lstick = (Vec2){attempt.di[0] / 127.f, attempt.di[1] / 127.f};
    ft->input.timer_lstick_tilt_x = ft->input.timer_lstick_tilt_y = 254;
}
static void GotHit(FighterData *ft, FighterData *you) {
    if (!attempt.hits) memset(&result, 0, sizeof(result)); // The last one's stays up until now.
    ++attempt.hits;
    memset(&attempt.did, 0, sizeof(attempt.did));
    plan.made = 0;
    PickDI(ft, you);
}
/* A move counts once however many times it hits, and so does a grab, when it
 * lets go. Being off the screen does damage too, which isn't a hit. */
static void WatchHits(FighterData *ft, FighterData *you) {
    int held = Held(ft->state_id), instance = ft->dmg.atk_instance_hurtby;
    float percent = ft->dmg.percent;
    ++attempt.since;
    if (attempt.held && !held && KnockedBack(ft->state_id)) {
        GotHit(ft, you);
        attempt.since = 0;
    }
    else if (!held && percent > attempt.percent && Frozen(ft) && KnockedBack(ft->state_id)) {
        if (instance != attempt.instance || attempt.since > SAME_MOVE_FRAMES) GotHit(ft, you);
        attempt.since = 0;
    }
    if (percent > attempt.percent) attempt.instance = instance;
    attempt.percent = percent;
    attempt.held = held;
}

static void Finish(int end) {
    result.end = end;
    result.hits = attempt.hits;
    result.did = attempt.did;
    ++stats.attempts;
    stats.hits += attempt.hits;
    if (attempt.hits > stats.best) stats.best = attempt.hits;
    if (end == END_KO) ++stats.kos;
    attempt.phase = PHASE_DONE;
    attempt.timer = DONE_FRAMES;
}
/* On the ground it holds shield, so the game says when it can act: whatever lag
 * it landed with is still yours to hit. */
static int ActsOnGround(FighterData *ft) {
    int state = ft->state_id;
    return (state >= ASID_GUARDON && state <= ASID_GUARDREFLECT) || state == ASID_DOWNWAITU || state == ASID_DOWNWAITD ||
        attempt.grounded > GROUND_LONGEST;
}
static int Ended(FighterData *ft) {
    int state = ft->state_id;
    float low = 0;
    if (ft->flags.dead || state <= ASID_DEADUPFALLHITCAMERAICE) return END_KO;
    if (Held(state) || Frozen(ft)) return END_NONE;
    StageLow(&low);
    if (state >= ASID_CLIFFCATCH && state <= ASID_CLIFFWAIT) return END_LEDGE;
    // Over the stage, its feet can dip well under the floor in the frame before it lands.
    if (ft->phys.pos.Y < low - BELOW && OffStage(ft->phys.pos.X)) return END_BELOW;
    attempt.grounded = ft->phys.air_state ? 0 : attempt.grounded + 1;
    return !ft->phys.air_state && ActsOnGround(ft) ? END_DOWN : END_NONE;
}

static void SetCPUInputs(FighterData *ft, FighterData *you) {
    ft->cpu.ai = 15;
    Fighter_ZeroCPUInputs(ft);
    if (Held(ft->state_id)) return;
    if (Frozen(ft)) {
        if (attempt.phase == PHASE_JUGGLE && KnockedBack(ft->state_id)) HoldDI(ft);
        return;
    }
    if (!ft->phys.air_state) {
        ft->cpu.held = PAD_TRIGGER_L;
        plan.made = 0;
        return;
    }
    if (attempt.phase != PHASE_JUGGLE) return;
    if (KnockedBack(ft->state_id)) { // It techs in place, whenever it lands.
        ft->input.timer_LR = TECH_PRESS_AGO;
        ft->input.since_rapid_lr = 255;
        if (ft->flags.hitstun) return;
    }
    ComeDown(ft, you);
}

// HUD ------------------------------------------------------------------------

#define HUD_Y 84 // Under the timer.
static Text *hud;
static const GXColor White = {255, 255, 255, 255}, Green = {80, 255, 90, 255}, Yellow = {255, 240, 0, 255};

static const char *Hits(int count) { return count == 1 ? "hit" : "hits"; }
static const GXColor *EndLine(char *out) {
    *out = 0;
    switch (result.end) {
        case END_KO: sprintf(out, "KO! %d %s", result.hits, Hits(result.hits)); return &Green;
        case END_DOWN: sprintf(out, "It got down after %d %s", result.hits, Hits(result.hits)); return &Yellow;
        case END_LEDGE: sprintf(out, "It got the ledge after %d %s", result.hits, Hits(result.hits)); return &Yellow;
        case END_BELOW: sprintf(out, "Below the stage after %d %s", result.hits, Hits(result.hits)); return &Yellow;
    }
    return &White;
}
/* How it got down. */
static void DidLine(char *out) {
    const Did *did = &result.did;
    const char *act = did->option == ACT_AERIAL ? aerials[did->aerial].name : did->option == ACT_DODGE ? "air dodge" : 0;
    *out = 0;
    if (result.end == END_NONE || result.end == END_KO) return;
    if (!act && !did->jumped) sprintf(out, did->fast ? "Just a fast fall" : "It did nothing");
    else sprintf(out, "%s%s%s%s", did->jumped ? "Double jump" : "", did->jumped && act ? ", " : "", act ? act : "",
                 did->fast ? ", fast fall" : "");
    if (*out >= 'a') *out -= 'a' - 'A';
}
static void UpdateHUD(int hidden) {
    char line[64];
    if (!hud) return;
    hud->hidden = hidden;
    if (hidden) return;
    const GXColor *color = EndLine(line);
    Text_SetText(hud, 0, "%s", line);
    Text_SetColor(hud, 0, (GXColor *)color);
    DidLine(line);
    Text_SetText(hud, 1, "%s", line);
}
/* This juggle, then the session. The average is of the ones that are over. */
static void DrawPanel(GOBJ *gobj, int pass) {
    static const char *labels[] = {"Hits", "Damage", "Hits/Attempt", "Best", "KOs"};
    static char info[countof(labels)][16];
    static const char *shown[countof(labels)] = {info[0], info[1], info[2], info[3], info[4]};
    if (pass != 2 || !attempt.phase || Pause_CheckStatus(1) == 2) return;
    int tenths = stats.attempts ? (stats.hits * 10 + stats.attempts / 2) / stats.attempts : 0;
    int best = attempt.phase == PHASE_JUGGLE && attempt.hits > stats.best ? attempt.hits : stats.best;
    sprintf(info[0], "%d", attempt.hits);
    sprintf(info[1], "%d%%", (int)(attempt.percent - attempt.started));
    if (stats.attempts) sprintf(info[2], "%d.%d", tenths / 10, tenths % 10);
    else sprintf(info[2], "-");
    sprintf(info[3], "%d", best);
    sprintf(info[4], "%d/%d", stats.kos, stats.attempts);
    event_vars->HUD_DrawInfoPanel(labels, shown, countof(labels));
}
static void CreateHUD(GOBJ *gobj) {
    int canvas = Text_CreateCanvas(2, 0, 0, 0, 0, GXLINK_HUD, 81, 19);
    hud = Text_CreateText(2, canvas);
    if (hud) {
        hud->kerning = hud->align = 1;
        hud->trans = (Vec3){320, HUD_Y, 0};
        hud->viewport_scale.X = hud->viewport_scale.Y = 1;
        hud->scale.X = hud->scale.Y = .6f;
        hud->hidden = 1;
        Text_AddSubtext(hud, 0, 0, "");
        Text_AddSubtext(hud, 0, 26, "");
    }
    GObj_AddGXLink(gobj, DrawPanel, GXLINK_HUD, 80);
}

// The event ------------------------------------------------------------------

void Event_Init(GOBJ *gobj) {
    memset(&attempt, 0, sizeof(attempt));
    memset(&plan, 0, sizeof(plan));
    memset(&result, 0, sizeof(result));
    memset(&stats, 0, sizeof(stats));
    restarting = 0;
    Menu_Main.cursor = Menu_Main.scroll = 0;
    LoadSettings();
    MatchSwap_Init();
    CreateHUD(gobj);
    stc_match->end_kind = MATCHENDKIND_NONE;
}
static void Step(void) {
    GOBJ *hmn = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    if (!hmn || !cpu) return;
    FighterData *you = hmn->userdata, *ft = cpu->userdata;
    // Fresh moves: every hit does the damage it says.
    for (int i = 0; i < 2; ++i) memset(Fighter_GetStaleMoveTable(i), 0, 0x2C);
    BenchFollower();
    if (!attempt.phase || you->flags.dead) { // One you died during doesn't count.
        PlaceYou();
        Drop();
        Match_CorrectCamera();
    }
    else if (attempt.phase == PHASE_DONE) {
        if (--attempt.timer <= 0) Drop();
    }
    else {
        WatchHits(ft, you);
        int end = Ended(ft);
        if (end) Finish(end);
    }
    SetCPUInputs(ft, you);
}
void Event_Think(GOBJ *event) {
    if (restarting) return;
    int paused = Pause_CheckStatus(1) == 2;
    if (!paused) Step();
    UpdateHUD(paused);
}
