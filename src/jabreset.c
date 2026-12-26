/* Jab Reset Training: you're knocked down, the CPU jabs you, and you DI up to
 * get out of the reset. Fox can shine you down first (Thunders combo).
 * docs/JAB-RESET-TRAINING.md, and notes/JAB-RESETS.md for the game's rules. */
#include "../MexTK/mex.h"
#include "events.h"
#include "stage_points.h"
#include "match_swap.h"
#include "jab_reset_hits.h"

#define WAIT_LEAST 50     // Frames before the CPU attacks, 26 of them the bounce when you start lying down,
#define WAIT_RANDOM 70    // and up to this many more. The game stands you up after 220.
#define UP_LEAST .5f      // How far up a push has to be to count as one, out of 1.
#define SDI_LEAST 3.5f    // An SDI moves you 6 times the stick, and an ASDI only 3.
#define MISS_FRAMES 12    // A jab that's been out this long isn't going to hit.
#define GIVE_UP 90        // Nor is a combo.
#define RESET_FRAMES 60   // The result stays this long before the next attempt.
#define MOST_PERCENT 999
#define LEEWAY 5          // Over the least percent that a push works at, to start with.

// Thunders combo (scripts/thunders_combo.py).
#define COMBO_BACK 30.f   // The CPU starts this far from the middle, since the shine sends you 40,
#define COMBO_APART 7.f   // and you're this far from it.
#define SHINE_DAMAGE 5
#define COMBO_JAB 22      // It jabs this many frames after the shine,
#define COMBO_RANDOM 4    // or up to this many more. Any later and SDIing the shine away gets you out of reach.
#define SHINE_LOOP 361    // The first state it can jump out of.
#define DODGE_X 121       // The wavedash's air dodge: 17 degrees under level.
#define DODGE_Y -37
#define FACE_UP 2         // In jr_spots: how the shine lands you.

#define DPAD_BUTTONS (HSD_BUTTON_DPAD_LEFT | HSD_BUTTON_DPAD_RIGHT | HSD_BUTTON_DPAD_DOWN | HSD_BUTTON_DPAD_UP)

static struct {
    int hmn_kind, cpu_kind; // FTKIND_*, or -1 before the first attempt.
    int percent;            // Yours.
    int side;               // 1: you're to the right of the CPU.
    int changed;            // A menu pick to start over with.
} setup = {.hmn_kind = -1, .cpu_kind = -1, .side = 1};

enum { PHASE_WAIT, PHASE_COMBO, PHASE_JAB, PHASE_RESET, PHASE_DONE, PHASE_CANT };
static struct {
    int phase, now;
    int combo;
    int way;        // Which of jr_spots' ways you're lying.
    int ready;      // You've let go of everything since it set up.
    int attack_at;  // When the CPU shines or jabs,
    int jab_after;  // how long after the shine it jabs,
    int hits_at;    // and when the jab will hit.
    int timer;      // Left of the result.
    int percent;    // What you're at when the jab hits.
    // The stick. A think sees what the frame before it read.
    int up, up_at;  // It's up, and the frame it went up on.
    int down_at;    // When you hit the floor.
    // The reset:
    int hit_at;     // The frame it hit you on.
    int frozen;     // Whether the last frame was hitlag.
    Vec3 from, last;
    int (*iasa)(GOBJ *);  // What lets you get up while you lie there, and
    void (*anim)(GOBJ *); // at the end of the bounce, while that's off.
} attempt;

// What the last attempt came to, which stays up until the next attack.
enum { UP_NONE, UP_ON_TIME, UP_EARLY, UP_LATE };
enum { END_NOTHING, END_OUT, END_RESET, END_DOWN, END_GOT_UP, END_ATTACKED, END_ROLLED, END_TECHED, END_IN_AIR, END_MISSED };
static struct {
    int end;
    int push;    // UP_*, and which frame it was, or how many too early or late.
    int frame;
    int window;  // How many frames a push works on.
    int sdis;
    float rose;  // What the stick lifted you.
    int needs;   // The least percent a push up works at.
    int percent;
} result;

static int restarting;

// Menu -----------------------------------------------------------------------

static void MatchSwap_BeforeRestart(void) { restarting = 1; }
static void Exit(GOBJ *menu) {
    restarting = 1;
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}
static void ChangeStart(GOBJ *menu, int value);
static const char *start_names[] = {"Lying Down", "Thunders Combo"};
enum { OPT_SWAP, OPT_START, OPT_HELP, OPT_EXIT, OPT_COUNT };
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_MENU,
        .name = "Change Characters/Stage",
        .desc = {"Pick your character, the CPU's and a legal stage,",
                 "then restart once with all of them. The CPU's",
                 "list only has the characters whose jab can hit",
                 "yours lying down."},
        .menu = &MatchSwap_Menu,
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Knockdown",
        .value_num = TM_JR_START_COUNT,
        .values = start_names,
        .OnChange = ChangeStart,
        .desc = {"Lying Down: you start on the floor.",
                 "Thunders Combo: Fox shines you down, wavedashes",
                 "in and jabs. Only for a CPU Fox against Fox or",
                 "Falco. This setting is saved."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Help",
        .desc = {"Push up right after the jab hits, while you're",
                 "both frozen. Any sooner is a regular getup.",
                 "D-pad left/right: switch sides.",
                 "D-pad up/down: change your percent."},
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
    .name = "Jab Reset Training",
    .option_num = OPT_COUNT,
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;

// Setup ----------------------------------------------------------------------

/* Every CPU with a jab that can do it, in the menu's order. */
static const u8 cpu_kinds[][2] = {
    {CKIND_FOX, FTKIND_FOX}, {CKIND_MARTH, FTKIND_MARTH}, {CKIND_JIGGLYPUFF, FTKIND_JIGGLYPUFF}, {CKIND_FALCO, FTKIND_FALCO},
    {CKIND_PEACH, FTKIND_PEACH}, {CKIND_SHEIK, FTKIND_SHEIK}, {CKIND_FALCON, FTKIND_FALCON},
    {CKIND_ICECLIMBERS, FTKIND_POPO}, {CKIND_LUIGI, FTKIND_LUIGI}, {CKIND_YOSHI, FTKIND_YOSHI},
    {CKIND_PIKACHU, FTKIND_PIKACHU}, {CKIND_SAMUS, FTKIND_SAMUS}, {CKIND_DK, FTKIND_DK}, {CKIND_DRMARIO, FTKIND_DRMARIO},
    {CKIND_GAW, FTKIND_GAW}, {CKIND_LINK, FTKIND_LINK}, {CKIND_YOUNGLINK, FTKIND_YOUNGLINK}, {CKIND_MARIO, FTKIND_MARIO},
    {CKIND_ROY, FTKIND_ROY}, {CKIND_NESS, FTKIND_NESS}, {CKIND_MEWTWO, FTKIND_MEWTWO}, {CKIND_PICHU, FTKIND_PICHU},
    {CKIND_KIRBY, FTKIND_KIRBY}, {CKIND_BOWSER, FTKIND_BOWSER},
};
static int CanJab(int kind) { return kind >= 0 && kind < JR_KINDS && jr_frame[kind]; }
static const JRSpot *Spots(int cpu, int you) { return jr_spots[cpu][you < JR_KINDS ? you : 0]; }
static int Reaches(int cpu, int you) {
    for (int i = 0; i < JR_WAYS; ++i)
        if (Spots(cpu, you)[i].apart) return 1;
    return 0;
}
/* The menu only offers a CPU that reaches you, and the one that's playing. A
 * new character for you restarts the match, so this comes around again. */
static void OfferCPUs(void) {
    u8 kinds[countof(cpu_kinds)];
    int you = -1, count = 0;
    for (int i = 0; i < (int)countof(cpu_kinds); ++i)
        if (cpu_kinds[i][0] == Fighter_GetExternalID(0)) you = cpu_kinds[i][1];
    if (Fighter_GetExternalID(0) == CKIND_ZELDA) you = FTKIND_ZELDA;
    if (Fighter_GetExternalID(0) == CKIND_GANONDORF) you = FTKIND_GANONDORF;
    for (int i = 0; i < (int)countof(cpu_kinds); ++i)
        if (you < 0 || Reaches(cpu_kinds[i][1], you) || cpu_kinds[i][0] == Fighter_GetExternalID(1)) kinds[count++] = cpu_kinds[i][0];
    FighterSwap_Restrict(1, kinds, count);
}

static int CanCombo(void) {
    return setup.cpu_kind == FTKIND_FOX && (setup.hmn_kind == FTKIND_FOX || setup.hmn_kind == FTKIND_FALCO);
}
static int Combo(void) { return CanCombo() && Options_Main[OPT_START].val == TM_JR_THUNDERS; }
/* How you'll be lying: one of the ways the jab reaches you, at random. */
static int PickWay(void) {
    int ways[JR_WAYS], count = 0;
    if (Combo()) return FACE_UP;
    for (int i = 0; i < JR_WAYS; ++i)
        if (Spots(setup.cpu_kind, setup.hmn_kind)[i].apart) ways[count++] = i;
    return count ? ways[HSD_Randi(count)] : -1;
}
/* A percent where pushing up gets you out however you're lying, but only just
 * if it takes one. */
static int StartPercent(void) {
    const JRSpot *spots = Spots(setup.cpu_kind, setup.hmn_kind);
    int needs = 0;
    for (int i = 0; i < JR_WAYS; ++i)
        if ((Combo() ? i == FACE_UP : spots[i].apart > 0) && spots[i].percent > needs) needs = spots[i].percent;
    if (!needs || needs == JR_NEVER) return 0;
    needs += LEEWAY - (Combo() ? SHINE_DAMAGE : 0);
    return needs > 0 ? needs : 0;
}
static void ChangeStart(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_JAB_RESET, TM_JR_START, value);
    setup.percent = StartPercent();
    setup.changed = 1;
}
/* The two fighters playing now. The combo stays saved while they can't do it. */
static void Refresh(void) {
    FighterData *you = Fighter_GetGObj(0)->userdata, *cpu = Fighter_GetGObj(1)->userdata;
    if (you->kind == setup.hmn_kind && cpu->kind == setup.cpu_kind) return;
    EventOption *start = &Options_Main[OPT_START];
    setup.hmn_kind = you->kind;
    setup.cpu_kind = cpu->kind;
    start->disable = !CanCombo();
    start->val = start->val_prev = CanCombo() ? TM_GetSetting(TM_SETTING_JAB_RESET, TM_JR_START) : TM_JR_LYING;
    setup.percent = StartPercent();
}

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
static void StandAt(GOBJ *fighter, float x, int facing) {
    FighterData *ft = fighter->userdata;
    Vec3 ground;
    int line;
    GroundPoint(x, &ground, &line);
    // Rebirth also clears a KO, and both what's left of a hit or a throw.
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
    ft->flags.hitstun = 0;
    ft->dmg.hitlag_frames = 0;
    ft->shield.health = (*stc_ftcommon)->x260;
    GroundAt(fighter, ground, line);
    ft->facing_direction = ft->facing_direction_prev = facing;
    Fighter_EnterWait(fighter);
    ft->hurt.kind_game = ft->hurt.kind_script = 0;
    ft->hurt.intang_frames.ledge = ft->hurt.intang_frames.respawn = 0;
    Fighter_SetAllHurtboxState(fighter, 0);
    SnapCamera(fighter);
}
/* The bounce of a missed tech, which ends in lying there. It's the game's own
 * state from here on. */
static void LieDown(GOBJ *fighter, int face_up) {
    FighterData *ft = fighter->userdata;
    ft->state_var.state_var1 = ft->state_var.state_var2 = 0;
    ActionStateChange(0, 1, 0, fighter, face_up ? ASID_DOWNBOUNDU : ASID_DOWNBOUNDD, 0, 0);
}
// Nana sits out on either side: only Popo jabs, and only Popo gets jabbed.
static void BenchFollower(int ply) {
    GOBJ *leader = Fighter_GetGObj(ply);
    // Zelda and Sheik's second GObj is a sleeping form.
    if (!leader || !((FighterData *)leader->userdata)->flags.has_follower) return;
    GOBJ *nana = Fighter_GetSubcharGObj(ply, 1);
    if (!nana) return;
    FighterData *ft = nana->userdata;
    if (ft->state_id != ASID_SLEEP) Fighter_EnterSleep(nana, 1);
    ft->phys.pos.X = 999.f;
    ft->phys.pos.Y = -999.f;
}

/* A new attempt, around the middle of the stage. */
static void Place(void) {
    GOBJ *you = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    int side = setup.side;
    Refresh();
    memset(&attempt, 0, sizeof(attempt));
    attempt.combo = Combo();
    attempt.way = PickWay();
    if (attempt.way < 0) attempt.phase = PHASE_CANT;
    if (attempt.combo) {
        StandAt(cpu, -side * COMBO_BACK, side);
        StandAt(you, -side * (COMBO_BACK - COMBO_APART), -side);
    }
    else {
        float apart = attempt.way < 0 ? 30.f : Spots(setup.cpu_kind, setup.hmn_kind)[attempt.way].apart * .5f;
        // The ways go away from the CPU, then toward it.
        StandAt(cpu, -side * apart * .5f, side);
        StandAt(you, side * apart * .5f, attempt.way >= 0 && !(attempt.way & 1) ? side : -side);
        if (attempt.way >= 0) LieDown(you, attempt.way >= FACE_UP);
    }
    BenchFollower(0);
    BenchFollower(1);
    attempt.attack_at = WAIT_LEAST + HSD_Randi(WAIT_RANDOM + 1);
    attempt.jab_after = attempt.combo ? COMBO_JAB + HSD_Randi(COMBO_RANDOM + 1) : 0;
    attempt.hits_at = attempt.attack_at + attempt.jab_after + jr_frame[setup.cpu_kind] - 1;
    attempt.percent = setup.percent + (attempt.combo ? SHINE_DAMAGE : 0);
    SetPercent(you->userdata, setup.percent);
    SetPercent(cpu->userdata, 0);
    setup.changed = 0;
    Match_CorrectCamera();
}
static void StartOver(void) {
    memset(&result, 0, sizeof(result));
    Place();
}

// The CPU --------------------------------------------------------------------

/* The think is right before the game reads the CPU's buttons, so these count
 * this frame, and its own checks do the rest. */
static void Jab(FighterData *cpu) {
    cpu->cpu.held = PAD_BUTTON_A;
    attempt.phase = PHASE_JAB;
    attempt.hits_at = attempt.now + jr_frame[cpu->kind] - 1;
}
static void DoCombo(FighterData *cpu) {
    if (cpu->flags.freeze) return;
    if (cpu->state_id == SHINE_LOOP) cpu->cpu.held = PAD_BUTTON_X;
    else if (cpu->state_id == ASID_JUMPF || cpu->state_id == ASID_JUMPB) {
        cpu->cpu.held = PAD_TRIGGER_L;
        cpu->cpu.lstickX = cpu->facing_direction < 0 ? -DODGE_X : DODGE_X;
        cpu->cpu.lstickY = DODGE_Y;
    }
    else if (cpu->state_id == ASID_WAIT && attempt.now - attempt.attack_at >= attempt.jab_after) Jab(cpu);
}
static void SetCPUInputs(FighterData *cpu) {
    cpu->cpu.ai = 15;
    Fighter_ZeroCPUInputs(cpu);
    if (attempt.phase == PHASE_COMBO) DoCombo(cpu);
    if (attempt.phase != PHASE_WAIT || attempt.now < attempt.attack_at || cpu->state_id != ASID_WAIT) return;
    memset(&result, 0, sizeof(result));
    if (!attempt.combo) {
        Jab(cpu);
        return;
    }
    attempt.phase = PHASE_COMBO;
    attempt.attack_at = attempt.now;
    attempt.hits_at = attempt.now + attempt.jab_after + jr_frame[cpu->kind] - 1;
    cpu->cpu.held = PAD_BUTTON_B;
    cpu->cpu.lstickY = -127;
}

// You ------------------------------------------------------------------------

static int BeingReset(int state) { return state == ASID_DOWNDAMAGEU || state == ASID_DOWNDAMAGED; }
static int Bouncing(int state) { return state == ASID_DOWNBOUNDU || state == ASID_DOWNBOUNDD; }
static int LyingStill(int state) { return state == ASID_DOWNWAITU || state == ASID_DOWNWAITD; }
static int Teched(int state) { return state >= ASID_PASSIVE && state <= ASID_PASSIVESTANDB; }
static int GotUp(int state) {
    switch (state) {
        case ASID_DOWNSTANDU: case ASID_DOWNSTANDD: return END_GOT_UP;
        case ASID_DOWNATTACKU: case ASID_DOWNATTACKD: return END_ATTACKED;
        case ASID_DOWNFOWARDU: case ASID_DOWNFOWARDD: case ASID_DOWNBACKU: case ASID_DOWNBACKD: return END_ROLLED;
    }
    return END_NOTHING;
}
static float Length2(Vec2 stick) { return stick.X * stick.X + stick.Y * stick.Y; }
/* The stick last frame. It has to be as far as an SDI needs, and mostly up. */
static void WatchStick(FighterData *you) {
    float least = (*stc_ftcommon)->asdi_mag;
    int up = you->input.lstick.Y >= UP_LEAST && Length2(you->input.lstick) >= least * least;
    if (up && !attempt.up) attempt.up_at = attempt.now - 1;
    attempt.up = up;
}
static int LetGo(FighterData *you) {
    float least = (*stc_ftcommon)->x244; // Where a regular getup starts.
    return Length2(you->input.lstick) < least * least && Length2(you->input.cstick) < least * least;
}
/* Whatever you were still holding from the last attempt doesn't count: you
 * can't get up, and the CPU waits, until you let go. Before Fox's shine you
 * can't do anything at all. */
static void HoldStill(FighterData *you) {
    if (attempt.phase != PHASE_WAIT) return;
    if (!attempt.ready) {
        attempt.ready = LetGo(you);
        ++attempt.attack_at;
        ++attempt.hits_at;
    }
    if (attempt.combo) {
        if (you->state_id == ASID_WAIT) you->cb.IASA = 0;
    }
    else if (!attempt.ready) {
        if (LyingStill(you->state_id) && you->cb.IASA) {
            attempt.iasa = you->cb.IASA;
            you->cb.IASA = 0;
        }
        if (Bouncing(you->state_id) && you->cb.Anim) {
            attempt.anim = you->cb.Anim;
            you->cb.Anim = 0;
        }
    }
    else {
        if (attempt.iasa) you->cb.IASA = attempt.iasa;
        if (attempt.anim) you->cb.Anim = attempt.anim;
        attempt.iasa = 0;
        attempt.anim = 0;
    }
}

static void Finish(int end) {
    result.end = end;
    attempt.phase = PHASE_DONE;
    attempt.timer = RESET_FRAMES;
}
static void SetPush(int push, int frame) {
    result.push = push;
    result.frame = frame;
}
/* You're up before the jab could hit you. This is the frame after you started. */
static void TooEarly(int end) {
    int early = 2 - attempt.now + attempt.hits_at;
    memset(&result, 0, sizeof(result));
    if (early > 0) SetPush(UP_EARLY, early);
    Finish(early > 0 ? end : END_MISSED); // It should have hit you by now.
}
static void StartReset(FighterData *you) {
    memset(&result, 0, sizeof(result));
    attempt.phase = PHASE_RESET;
    attempt.hit_at = attempt.now - 1;
    attempt.from = attempt.last = you->phys.pos;
    result.needs = Spots(setup.cpu_kind, setup.hmn_kind)[attempt.way].percent;
    result.percent = attempt.percent;
    // Up since before the hit, or a push since you hit the floor that you've let go of.
    if (attempt.up || (attempt.up_at && attempt.up_at >= attempt.down_at))
        SetPush(UP_EARLY, attempt.hit_at + 1 - attempt.up_at);
}
/* A push counts on any frame of the freeze but the last, whose stick isn't read
 * until it's over. So that's every one this sees frozen. */
static void WatchPush(FighterData *you) {
    int frame = attempt.now - 1 - attempt.hit_at;
    if (frame > 0 && attempt.up && attempt.up_at == attempt.now - 1 && result.push != UP_ON_TIME) {
        if (attempt.frozen) SetPush(UP_ON_TIME, frame);
        else if (!result.push) SetPush(UP_LATE, frame - result.window);
    }
    if (attempt.frozen) {
        Vec2 moved = {you->phys.pos.X - attempt.last.X, you->phys.pos.Y - attempt.last.Y};
        if (Length2(moved) >= SDI_LEAST * SDI_LEAST) ++result.sdis;
        result.rose = you->phys.pos.Y - attempt.from.Y;
    }
    attempt.last = you->phys.pos;
    attempt.frozen = you->flags.freeze;
    result.window += attempt.frozen;
}
static void WatchReset(FighterData *you) {
    WatchPush(you);
    if (BeingReset(you->state_id)) return;
    if (you->phys.air_state) {
        Finish(END_OUT);
        return;
    }
    // A harder hit leaves you lying there for the rest of its hitstun. You can
    // attack or roll by then, or it gets you up anyway.
    if (LyingStill(you->state_id)) return;
    Finish(GotUp(you->state_id) == END_GOT_UP ? END_RESET : END_DOWN);
}
/* Until the jab hits you. */
static void WatchYou(FighterData *you) {
    int state = you->state_id, up = GotUp(state);
    if (Bouncing(state) && !attempt.down_at) attempt.down_at = attempt.now - 1;
    if (attempt.phase == PHASE_JAB && BeingReset(state)) {
        StartReset(you);
        WatchPush(you);
    }
    else if (up) TooEarly(up);
    else if (attempt.phase != PHASE_WAIT && Teched(state)) {
        memset(&result, 0, sizeof(result));
        Finish(END_TECHED);
    }
    else if (attempt.phase == PHASE_JAB && you->dmg.percent > attempt.percent + .5f) Finish(END_IN_AIR);
    else if ((attempt.phase == PHASE_JAB && attempt.now - attempt.hits_at > MISS_FRAMES) ||
             (attempt.phase == PHASE_COMBO && attempt.now - attempt.attack_at > GIVE_UP)) Finish(END_MISSED);
}

// HUD ------------------------------------------------------------------------

#define HUD_TOP 34    // How it starts and your percent, at the top.
#define HUD_RESULT 84 // How the last attempt went, under them.
enum { HUD_HEADER, HUD_OUTCOME, HUD_TEXTS };
static Text *hud[HUD_TEXTS];
static const GXColor White = {255, 255, 255, 255}, Yellow = {255, 240, 0, 255}, Green = {80, 255, 90, 255},
                     Red = {255, 70, 70, 255};

static void SetLine(int text, int line, const char *string, const GXColor *color) {
    if (!hud[text]) return;
    Text_SetText(hud[text], line, "%s", string);
    Text_SetColor(hud[text], line, (GXColor *)color);
}
static const char *Frames(int count) { return count == 1 ? "frame" : "frames"; }
/* When you pushed up. */
static const GXColor *PushLine(char *out) {
    *out = 0;
    switch (result.end) {
        case END_NOTHING: return &White;
        case END_TECHED: sprintf(out, "You teched the shine"); return &White;
        case END_IN_AIR: sprintf(out, "It hit you in the air, so it's not a reset"); return &White;
        case END_MISSED: sprintf(out, "The jab missed you"); return &White;
        case END_ATTACKED: case END_ROLLED:
            sprintf(out, "%s %d %s too early", result.end == END_ROLLED ? "Rolled" : "Getup attack", result.frame, Frames(result.frame));
            return &Red;
    }
    switch (result.push) {
        case UP_ON_TIME: sprintf(out, "DI'd up on time, frame %d of %d", result.frame, result.window); return &Green;
        case UP_EARLY: sprintf(out, "DI'd up %d %s early", result.frame, Frames(result.frame)); return &Red;
        case UP_LATE: sprintf(out, "DI'd up %d %s late", result.frame, Frames(result.frame)); return &Yellow;
    }
    sprintf(out, "Didn't DI up");
    return &Red;
}
/* What came of it. */
static const GXColor *EndLine(char *out) {
    *out = 0;
    switch (result.end) {
        case END_OUT: sprintf(out, "Got out!"); return &Green;
        case END_GOT_UP: sprintf(out, "Regular getup, before the jab hit"); return &Red;
        case END_DOWN: sprintf(out, "Jab reset, but you picked your getup"); return &White;
        case END_RESET:
            if (result.push != UP_ON_TIME) sprintf(out, "Jab reset");
            else if (result.needs == JR_NEVER) sprintf(out, "Jab reset: one push can't get out of this jab");
            else if (result.percent < result.needs) sprintf(out, "Jab reset: a push only works from %d%%", result.needs);
            else sprintf(out, "Jab reset: push straight up, and hold it");
            return &Red;
    }
    return &White;
}
static void UpdateHUD(int hidden) {
    char line[64];
    hidden |= setup.cpu_kind < 0;
    for (int i = 0; i < HUD_TEXTS; ++i)
        if (hud[i]) hud[i]->hidden = hidden;
    if (hidden) return;
    SetLine(HUD_HEADER, 0, attempt.combo ? "Thunders Combo" : "Jab Reset", &White);
    if (attempt.combo) sprintf(line, "You start at %d%%, and the shine does %d%%", setup.percent, SHINE_DAMAGE);
    else sprintf(line, "You start at %d%%", setup.percent);
    SetLine(HUD_HEADER, 1, line, &White);
    if (attempt.phase == PHASE_CANT) {
        SetLine(HUD_OUTCOME, 0, "This CPU's jab goes over you lying down", &Yellow);
        SetLine(HUD_OUTCOME, 1, "Pick another one in the menu", &White);
        return;
    }
    const GXColor *color = PushLine(line);
    SetLine(HUD_OUTCOME, 0, line, color);
    color = EndLine(line);
    SetLine(HUD_OUTCOME, 1, line, color);
}
static void Tenths(char *out, float value) {
    int tenths = value < 0 ? 0 : value * 10 + .5f;
    sprintf(out, "%d.%d", tenths / 10, tenths % 10);
}
/* When you pushed up, how long you had to, and what it got you. */
static void DrawPanel(GOBJ *gobj, int pass) {
    static const char *labels[] = {"Up DI", "Window", "SDIs", "Rose", "Works From"};
    static char info[countof(labels)][16];
    static const char *shown[countof(labels)] = {info[0], info[1], info[2], info[3], info[4]};
    if (pass != 2 || !result.end || Pause_CheckStatus(1) == 2) return;
    if (result.push == UP_ON_TIME) sprintf(info[0], "On time");
    else if (result.push) sprintf(info[0], "%df %s", result.frame, result.push == UP_EARLY ? "early" : "late");
    else sprintf(info[0], "-");
    if (result.window) {
        sprintf(info[1], "%df", result.window);
        sprintf(info[2], "%d", result.sdis);
        Tenths(info[3], result.rose);
        if (!result.needs) sprintf(info[4], "Always");
        else if (result.needs == JR_NEVER) sprintf(info[4], "Never");
        else sprintf(info[4], "%d%%", result.needs);
    }
    else for (int i = 1; i < (int)countof(labels); ++i) sprintf(info[i], "-");
    event_vars->HUD_DrawInfoPanel(labels, shown, countof(labels));
}
static void CreateHUD(GOBJ *gobj) {
    int canvas = Text_CreateCanvas(2, 0, 0, 0, 0, GXLINK_HUD, 81, 19);
    for (int i = 0; i < HUD_TEXTS; ++i) {
        Text *text = hud[i] = Text_CreateText(2, canvas);
        if (!text) continue;
        text->kerning = text->align = 1;
        text->trans = (Vec3){320, i == HUD_HEADER ? HUD_TOP : HUD_RESULT, 0};
        text->viewport_scale.X = text->viewport_scale.Y = 1;
        text->scale.X = text->scale.Y = i == HUD_HEADER ? .45f : .6f;
        text->hidden = 1;
        Text_AddSubtext(text, 0, 0, "");
        Text_AddSubtext(text, 0, i == HUD_HEADER ? 20 : 26, "");
    }
    GObj_AddGXLink(gobj, DrawPanel, GXLINK_HUD, 80);
}

// The event ------------------------------------------------------------------

/* Moving you clears your buttons, so a held D-pad would taunt next frame. */
static void KeepDPadHeld(FighterData *ft) {
    int dpad = PadGetEngine(ft->pad_index)->held & DPAD_BUTTONS;
    ft->input.held |= dpad;
    ft->input.x664 |= dpad;
}
static int ReadDPad(FighterData *you) {
    HSD_Pad *pad = PadGetEngine(you->pad_index);
    int down = pad->down, repeat = down | pad->repeat;
    if (down & HSD_BUTTON_DPAD_LEFT) setup.side = -1;
    else if (down & HSD_BUTTON_DPAD_RIGHT) setup.side = 1;
    else if (repeat & (HSD_BUTTON_DPAD_UP | HSD_BUTTON_DPAD_DOWN)) {
        int percent = setup.percent + (repeat & HSD_BUTTON_DPAD_UP ? 1 : -1);
        if (percent >= 0 && percent <= MOST_PERCENT) setup.percent = percent;
    }
    else return 0;
    StartOver();
    KeepDPadHeld(you);
    return 1;
}

void Event_Init(GOBJ *gobj) {
    setup.hmn_kind = setup.cpu_kind = -1;
    setup.side = 1;
    setup.changed = restarting = 0;
    memset(&result, 0, sizeof(result));
    memset(&attempt, 0, sizeof(attempt));
    Menu_Main.cursor = Menu_Main.scroll = 0;
    Options_Main[OPT_START].val = Options_Main[OPT_START].val_prev = TM_GetSetting(TM_SETTING_JAB_RESET, TM_JR_START);
    OfferCPUs();
    MatchSwap_Init();
    CreateHUD(gobj);
    stc_match->end_kind = MATCHENDKIND_NONE;
}
static void Step(void) {
    GOBJ *hmn = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    if (!hmn || !cpu) return;
    FighterData *you = hmn->userdata, *ft = cpu->userdata;
    if (!CanJab(ft->kind)) {
        // Z on Zelda's icon picks Zelda, whose jab is three hits. Sheik's is one.
        int zelda = ft->kind == FTKIND_ZELDA, costume = zelda ? Fighter_GetCostumeID(1) : 0;
        restarting = 1;
        event_vars->restart_on_fighters(-1, 0, zelda ? CKIND_SHEIK : CKIND_FOX, costume);
        return;
    }
    // Fresh moves: every hit does the damage it says.
    for (int i = 0; i < 2; ++i) memset(Fighter_GetStaleMoveTable(i), 0, 0x2C);
    if (event_vars->game_timer == 1 || setup.changed || ft->flags.dead || you->kind != setup.hmn_kind) {
        StartOver();
        return;
    }
    if (you->flags.dead) {
        Place();
        return;
    }
    if (ReadDPad(you)) return;
    ++attempt.now;
    BenchFollower(0);
    BenchFollower(1);
    WatchStick(you);
    HoldStill(you);
    switch (attempt.phase) {
        case PHASE_WAIT: case PHASE_COMBO: case PHASE_JAB: WatchYou(you); break;
        case PHASE_RESET: WatchReset(you); break;
        case PHASE_DONE:
            if (--attempt.timer <= 0) {
                Place();
                return;
            }
            break;
    }
    SetCPUInputs(ft);
}
void Event_Think(GOBJ *event) {
    if (restarting) return;
    int paused = Pause_CheckStatus(1) == 2;
    if (!paused) Step();
    UpdateHUD(paused);
}
