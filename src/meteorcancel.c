/* Meteor Cancel Training: you're out past the ledge, the CPU hits you down with
 * a meteor, and you cancel it with a double jump or an up-B and get back.
 * docs/METEOR-CANCEL-TRAINING.md */
#include "../MexTK/mex.h"
#include "events.h"
#include "stage_points.h"
#include "match_swap.h"
#include "meteor_hits.h"
#include "event_osds.h"
#include "practice_speed.h"

#define OUT 26.f          // Where you hang for a move in the air: how far from the ledge,
#define UP 5.f            // and how high over it. scripts/meteor_hits.py has these four too.
#define START_IN 10.f     // Where the CPU jumps from, in from the ledge,
#define RISE 12.f         // and how far over a straight line it goes.
#define LEAST_GLIDE 26    // Frames, for a move that comes out sooner than that.
#define BEFORE_ATTACK 8   // At least this many of them are before it attacks.
#define HOME_IN 35.f      // Where it goes back to once it's done, out of your way,
#define HOME_FRAMES 45
#define HOME_OVER 1.f     // letting go this far over the floor, so it lands.
#define ON_EDGE .5f       // Where the floor by the ledge is measured.
#define WAIT_LEAST 45     // Frames before the CPU attacks,
#define WAIT_RANDOM 65    // and up to this many more.
#define SETTLE 20         // Your hip's put back on its spot this long, as you settle into the pose.
#define GIVE_UP 120       // An attack that hasn't hit you by now isn't going to.
#define RESET_FRAMES 50   // The result stays this long before the next attempt.
#define MOST_PERCENT 999
#define SEARCH_ELEMENT 11 // A hitbox that only looks for someone.
#define METEOR_CANCELED 0x08 // In flags_2227: what the game sets on a meteor cancel (x2227_b4), until your next state.

#define DPAD_BUTTONS (HSD_BUTTON_DPAD_LEFT | HSD_BUTTON_DPAD_RIGHT | HSD_BUTTON_DPAD_DOWN | HSD_BUTTON_DPAD_UP)

static struct {
    int hmn_kind, cpu_kind; // FTKIND_*, or -1 before the first attempt.
    int first, count;       // The CPU's hits in mc_hits.
    int pick;               // The one in use, from `first`.
    int percent;            // Yours.
    int side;               // 1: you're off the right side.
    int changed;            // A menu pick to start over with.
} setup = {.hmn_kind = -1, .cpu_kind = -1, .side = 1};

enum { PHASE_WAIT, PHASE_ATTACK, PHASE_DONE };
enum { JUMP, UP_B, WAYS };
static struct {
    int phase, timer, now;
    Vec2 hip;        // Where yours hangs,
    Vec3 you;        // and where that puts your feet.
    float edge;      // The ledge you're off of,
    Vec2 home;       // and where the CPU goes once it's done.
    // The CPU:
    int began;       // When it started.
    int air;         // Its frames in the air.
    int swung;       // It has pressed the attack.
    int homing;      // Its frames on the way back, and
    int landed;      // whether it's there.
    int off;         // The hitboxes that are being kept off until their frame.
    Vec2 speed;      // Its next frame's.
    // You:
    int hit, over;   // You've been hit, and you're out of the hitstun or have canceled it.
    float from;      // How high you were.
    int ran;         // Your input was read last frame, which hitlag stops.
    int clock;       // How many times it has been. The game's lockout goes by the same count.
    int pressed[WAYS]; // When you last pressed each before you could cancel, or 0,
    int counted[WAYS]; // and the last frame it counted: a stick up is a new jump for a few in a row.
    int open;        // The first frame you could,
    int can;         // whether the frame coming up is one,
    int passed;      // and how many went by.
} attempt;

// What the last attempt came to, which stays up until the next attack.
enum { CANCEL_NOTHING, CANCEL_YES, CANCEL_EARLY, CANCEL_NONE, CANCEL_NEVER, CANCEL_MISSED };
static struct {
    int cancel, by;  // By a jump or an up-B.
    int late;        // How many frames,
    int early[WAYS]; // or how many too early each was, if that locked it out.
    int window;      // How many you had, or 0 if it never opened.
    int hit, hitstun; // The hit's hitstun.
    float fell;
} result;

static int restarting;
static const s16 no_overlay; // The CPU can't be hit, which the Invincibility Overlay would show the whole time.

static const MeteorHit *Hit(void) { return &mc_hits[setup.first + setup.pick]; }

// Menu -----------------------------------------------------------------------

static void Detach(void) {
    restarting = 1;
    PracticeSpeed_Stop();
    event_vars->set_cpu_invincibility_overlay(0);
}
static void MatchSwap_BeforeRestart(void);
static void Exit(GOBJ *menu) {
    Detach();
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

static EventOption Options_Help[] = {
    {
        .kind = OPTKIND_INFO,
        .name = "Timing",
        .desc = {"Double jump or up-B on the 8th frame after hitlag",
                 "(the freeze when you're hit). That's 1f, in cyan.",
                 "Pressing early locks that button out for 40 frames.",
                 "Each has its own lockout, so try the other one."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Hitlag and Percent",
        .desc = {"Hitlag only depends on the hit's damage, so your",
                 "percent never changes when you can first cancel.",
                 "A higher percent is more hitstun: you get longer",
                 "to cancel, but you fall faster."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "D-Pad",
        .desc = {"D-pad left/right: switch sides.",
                 "D-pad up/down: change your percent."},
    },
};
static EventMenu Menu_Help = {
    .name = "Meteor Cancel Training Help",
    .option_num = countof(Options_Help),
    .options = Options_Help,
};

static void ChangeMove(GOBJ *menu, int value);
static const char *move_names[MC_MOST_HITS];
static char move_desc[2][80];
enum { OPT_SWAP, OPT_MOVE, OPT_SPEED, OPT_HELP, OPT_EXIT, OPT_COUNT };
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_MENU,
        .name = "Change Characters/Stage",
        .desc = {"Pick your character, the CPU's and a legal stage,",
                 "then restart once with all of them. The CPU's",
                 "list only has the characters with a meteor",
                 "you can cancel."},
        .menu = &MatchSwap_Menu,
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Move",
        .value_num = 1,
        .values = move_names,
        .OnChange = ChangeMove,
        .desc = {"Which of the CPU's meteors hits you.", move_desc[0], move_desc[1], "This setting is saved."},
    },
    PRACTICE_SPEED_OPTION,
    {
        .kind = OPTKIND_MENU,
        .name = "Help",
        .desc = {"The timing, what your percent changes, and the D-pad."},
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
    .name = "Meteor Cancel Training",
    .option_num = OPT_COUNT,
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;
static void MatchSwap_BeforeRestart(void) {
    PracticeSpeed_Carry(&Options_Main[OPT_SPEED]);
    Detach();
}

static void UsePick(int pick) {
    setup.pick = pick;
    setup.percent = Hit()->percent;
    Options_Main[OPT_MOVE].val = Options_Main[OPT_MOVE].val_prev = pick;
    // The menu prints these as formats, so a percent sign is doubled twice here.
    sprintf(move_desc[0], "This one does %d%%%%, and you start at %d%%%%.", Hit()->damage, Hit()->percent);
    if (setup.count > 1) sprintf(move_desc[1], "This CPU has %d to pick from.", setup.count);
    else sprintf(move_desc[1], "It's the only one this CPU has.");
}
static void ChangeMove(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_METEOR_CANCEL, TM_MC_MOVE, value);
    UsePick(value);
    setup.changed = 1;
}

// Setup ----------------------------------------------------------------------

/* Every CPU the menu offers, in its order: the ones in mc_hits. */
static const u8 cpu_kinds[] = {
    CKIND_MARTH, CKIND_FALCO, CKIND_PEACH, CKIND_FALCON, CKIND_ICECLIMBERS, CKIND_LUIGI, CKIND_YOSHI,
    CKIND_SAMUS, CKIND_DK, CKIND_GANONDORF, CKIND_GAW, CKIND_LINK, CKIND_YOUNGLINK, CKIND_MARIO, CKIND_ROY,
    CKIND_NESS, CKIND_MEWTWO, CKIND_ZELDA, CKIND_KIRBY,
};
static int HasMeteor(int kind) { return kind >= 0 && kind < (int)countof(mc_first) - 1 && mc_first[kind + 1] > mc_first[kind]; }

/* The two fighters playing now. A saved move past the CPU's last is its first,
 * but stays saved. */
static void Refresh(void) {
    FighterData *you = Fighter_GetGObj(0)->userdata, *cpu = Fighter_GetGObj(1)->userdata;
    if (you->kind == setup.hmn_kind && cpu->kind == setup.cpu_kind) return;
    setup.hmn_kind = you->kind;
    setup.cpu_kind = cpu->kind;
    setup.first = mc_first[cpu->kind];
    setup.count = mc_first[cpu->kind + 1] - setup.first;
    for (int i = 0; i < setup.count; ++i) move_names[i] = mc_hits[setup.first + i].name;
    Options_Main[OPT_MOVE].value_num = setup.count;
    int pick = TM_GetSetting(TM_SETTING_METEOR_CANCEL, TM_MC_MOVE);
    UsePick(pick < setup.count ? pick : 0);
}

static void SetPercent(FighterData *ft, int percent) {
    ft->dmg.percent = percent;
    ft->dmg.percent_temp = 0; // Pending damage, not a copy of the percent.
    Fighter_SetHUDDamage(ft->ply, percent);
}
// Rebirth also clears a KO, and both what's left of a hit or a throw.
static void Revive(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
    ft->flags.hitstun = 0;
    ft->dmg.hitlag_frames = 0;
    ft->shield.health = (*stc_ftcommon)->x260;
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
    Revive(fighter);
    GroundAt(fighter, ground, line);
    ft->facing_direction = ft->facing_direction_prev = facing;
    Fighter_EnterWait(fighter);
    SnapCamera(fighter);
}

/* You hang in Fall, like Escape Samus' Up-B's float: this physics callback pins
 * you, the empty collision one keeps you off the stage, and without an
 * interrupt you can't act, though the game still counts what you press. The
 * hit's damage state replaces all of them. */
static void HoldInAir(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    ft->phys.pos = attempt.you;
    ClearVelocity(ft);
}
static void NoCollision(GOBJ *fighter) {}
static int Hanging(FighterData *you) { return you->state_id == ASID_FALL && you->cb.Phys == HoldInAir; }
static Vec2 HipOf(FighterData *ft) {
    Vec3 hip;
    JOBJ_GetWorldPosition(ft->bones[Fighter_BoneLookup(ft, HipN)].joint, 0, &hip);
    return (Vec2){hip.X, hip.Y};
}
/* Everyone's hip is well inside a hurtbox, so that's what has a spot. */
static void HangByHip(GOBJ *fighter) {
    Vec2 hip = HipOf(fighter->userdata);
    attempt.you.X += attempt.hip.X - hip.X;
    attempt.you.Y += attempt.hip.Y - hip.Y;
}
static void HangYou(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    Revive(fighter);
    ft->phys.pos = attempt.you = (Vec3){attempt.hip.X, attempt.hip.Y, 0};
    ClearVelocity(ft);
    ft->facing_direction = ft->facing_direction_prev = -setup.side;
    Fighter_SetAirborne(ft);
    ActionStateChange(0, 1, -1, fighter, ASID_FALL, 0, 0);
    ft->cb.Anim = 0;
    ft->cb.IASA = 0;
    ft->cb.Phys = HoldInAir;
    ft->cb.Coll = NoCollision;
    ft->jump.jumps_used = 1; // As after a jump: the double jump is still there.
    UpdatePosition(fighter);
    HangByHip(fighter);
    ft->phys.pos = attempt.you;
    UpdatePosition(fighter);
    ft->hurt.kind_game = ft->hurt.kind_script = 0;
    ft->hurt.intang_frames.ledge = ft->hurt.intang_frames.respawn = 0;
    Fighter_SetAllHurtboxState(fighter, 0);
    SnapCamera(fighter);
}

// Nana sits out on either side: only Popo hits, and only Popo has to get back.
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
static void ClearItems(void) {
    GOBJ *last = 0, *item;
    // From the first one each time, since some take others with them.
    while ((item = (*stc_gobj_lookup)[MATCHPLINK_ITEM]) && item != last) {
        last = item;
        Item_Destroy(item);
    }
}

// The wave Final Cutter ends in would hit you on your way back.
static void ClearWave(GOBJ *cpu) {
    GOBJ *item = (*stc_gobj_lookup)[MATCHPLINK_ITEM], *next;
    for (; item; item = next) {
        next = item->next;
        if (((ItemData *)item->userdata)->fighter_gobj == cpu) {
            Item_Destroy(item);
            return;
        }
    }
}

/* A new attempt: you off this side of the stage, and the CPU on it, in from the
 * ledge if its move goes through the air and as close as the move needs if not. */
static void Place(void) {
    GOBJ *you = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    float left, right;
    Vec3 floor;
    int line;
    Refresh();
    memset(&attempt, 0, sizeof(attempt));
    const MeteorHit *hit = Hit();
    GroundEdges(&left, &right);
    attempt.edge = setup.side < 0 ? left : right;
    float start = attempt.edge - setup.side * (MC_ON_GROUND(hit->how) ? hit->back : START_IN);
    GroundPoint(attempt.edge - setup.side * ON_EDGE, &floor, &line);
    if (MC_ON_GROUND(hit->how)) attempt.hip = (Vec2){start + setup.side * hit->ahead, floor.Y + hit->up};
    else attempt.hip = (Vec2){attempt.edge + setup.side * OUT, floor.Y + UP};
    GroundPoint(attempt.edge - setup.side * HOME_IN, &floor, &line);
    attempt.home = (Vec2){floor.X, floor.Y + HOME_OVER};
    StandAt(cpu, start, setup.side);
    HangYou(you);
    BenchFollower(0);
    BenchFollower(1);
    ClearItems(); // After they're placed, which has Fox and Falco put away a blaster: they'd still be holding it.
    attempt.timer = WAIT_LEAST + HSD_Randi(WAIT_RANDOM + 1);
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

static int Damaged(int state) {
    return (state >= ASID_DAMAGEHI1 && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL;
}
static int GlideFrames(const MeteorHit *hit) {
    return hit->reach + BEFORE_ATTACK > LEAST_GLIDE ? hit->reach + BEFORE_ATTACK : LEAST_GLIDE;
}
/* The CPU's physics and collision on its way out to you and back: the speed Fly
 * has worked out, through anything. Its own collision takes up where this one
 * leaves it. */
static void Glide(GOBJ *fighter) {
    ((FighterData *)fighter->userdata)->phys.self_vel = (Vec3){attempt.speed.X, attempt.speed.Y, 0};
}
static void GlideCollision(GOBJ *fighter) { UpdatePosition(fighter); }
/* Each frame's speed to be there in `left` of them, the last of `whole`, along
 * an arc as high over the straight line as RISE. */
static void Toward(FighterData *cpu, Vec2 to, int left, int whole) {
    float fall = 8 * RISE / (whole * whole);
    if (left < 1) left = 1;
    attempt.speed.X = (to.X - cpu->phys.pos.X) / left;
    attempt.speed.Y = (to.Y - cpu->phys.pos.Y) / left + fall * (left - 1) / 2;
    cpu->cb.Phys = Glide;
    cpu->cb.Coll = GlideCollision;
}
static void Fly(GOBJ *fighter, FighterData *you) {
    FighterData *cpu = fighter->userdata;
    const MeteorHit *hit = Hit();
    if (!attempt.air || attempt.landed || Damaged(cpu->state_id)) return;
    if (attempt.homing) {
        if (attempt.homing <= HOME_FRAMES) {
            Toward(cpu, attempt.home, HOME_FRAMES - attempt.homing + 1, HOME_FRAMES);
            return;
        }
        // It's over the floor: let it fall and land.
        attempt.landed = 1;
        ClearVelocity(cpu);
        UpdatePosition(fighter);
        Fighter_EnterFall(fighter);
        return;
    }
    if (attempt.swung && hit->how == MC_DASH) return; // It goes by you by itself.
    Vec2 hip = HipOf(you);
    Toward(cpu, (Vec2){hip.X - setup.side * hit->ahead, hip.Y - hit->up}, GlideFrames(hit) - attempt.air + 1, GlideFrames(hit));
}
/* Whether one of the CPU's hitboxes is the one you're here for. */
static int Counts(FighterData *cpu, int box) {
    const MeteorHit *hit = Hit();
    if (attempt.hit || attempt.phase != PHASE_ATTACK) return 0;
    if (cpu->hitbox[box].attribute == SEARCH_ELEMENT) return 1;
    return cpu->state_id == hit->state && hit->boxes >> box & 1 && cpu->state.frame >= hit->first && cpu->state.frame <= hit->last;
}
/* The rest stay off. One that's the right one but too early, like the first of
 * Young Link's down air, comes back on for its frame. */
static void HoldHitboxes(FighterData *cpu) {
    for (unsigned i = 0; i < countof(cpu->hitbox); ++i) {
        if (Counts(cpu, i)) {
            if (!cpu->hitbox[i].active && attempt.off >> i & 1) cpu->hitbox[i].active = 1;
            attempt.off &= ~(1 << i);
        }
        else if (cpu->hitbox[i].active) {
            cpu->hitbox[i].active = 0;
            if (cpu->state_id == Hit()->state) attempt.off |= 1 << i;
        }
    }
}

/* Its attack from standing: the state change is all their own code does with
 * nothing in hand. */
static void EnterAttack(GOBJ *cpu, int state) {
    FighterData *ft = cpu->userdata;
    ft->flags.past_iasa = 0;
    ft->state_var.state_var1 = ft->state_var.state_var2 = ft->state_var.state_var3 = 0;
    ActionStateChange(0, 1, 0, cpu, state, 0, 0);
    Fighter_AdvanceScript(cpu);
}
static void Attack(GOBJ *cpu) {
    memset(&result, 0, sizeof(result));
    attempt.phase = PHASE_ATTACK;
    attempt.began = attempt.now; // SetCPUInputs does the rest.
    if (Hit()->how == MC_GROUND) EnterAttack(cpu, Hit()->state);
}
/* The buttons a person would press. The game's own checks do the rest. */
static void PressB(FighterData *cpu, char stick) {
    cpu->cpu.held = PAD_BUTTON_B;
    if (stick == 'S') cpu->cpu.lstickX = cpu->facing_direction < 0 ? -127 : 127;
    else if (stick == 'U') cpu->cpu.lstickY = 127;
    else if (stick == 'D') cpu->cpu.lstickY = -127;
}
static void PressAttack(FighterData *cpu) {
    const MeteorHit *hit = Hit();
    // One that goes by itself starts from a stop, once it's there.
    if (GlideFrames(hit) - attempt.air + 1 != (hit->how == MC_DASH ? 0 : hit->reach)) return;
    attempt.swung = 1;
    if (hit->how != MC_AIR) PressB(cpu, 'S');
    else if (hit->state == ASID_ATTACKAIRLW) cpu->cpu.cstickY = -127;
    else cpu->cpu.cstickX = cpu->facing_direction < 0 ? -127 : 127;
    if (hit->how != MC_DASH) return;
    attempt.speed = (Vec2){0, 0};
    ClearVelocity(cpu);
}
static void SetCPUInputs(FighterData *cpu) {
    const MeteorHit *hit = Hit();
    int frame = attempt.now - attempt.began;
    cpu->cpu.ai = 15;
    Fighter_ZeroCPUInputs(cpu);
    if (attempt.phase != PHASE_ATTACK || attempt.hit || Damaged(cpu->state_id)) return;
    if (hit->how == MC_TAUNT) {
        if (!frame) cpu->cpu.held = PAD_BUTTON_DPAD_UP;
    }
    else if (hit->how == MC_PRESSES) {
        for (int i = 0; hit->presses[i]; ++i)
            if (frame == mc_press_at[i]) PressB(cpu, hit->presses[i]);
    }
    else if (hit->how != MC_GROUND) {
        if (!frame) cpu->cpu.held = PAD_BUTTON_X;
        else if (attempt.air && !attempt.swung) PressAttack(cpu);
    }
}
/* The think is after the frame's animation, so the CPU's first frame in the air
 * counts already. Hitlag stops it. */
static void CountFrames(FighterData *cpu) {
    if (attempt.phase == PHASE_WAIT || MC_ON_GROUND(Hit()->how) || cpu->flags.hitlag) return;
    if (attempt.air || cpu->phys.air_state) ++attempt.air;
    if (attempt.air && (attempt.hit || attempt.phase == PHASE_DONE)) ++attempt.homing;
}

// You ------------------------------------------------------------------------

/* What you pressed last frame: the game's own counters since the last jump and
 * up-B go back to 0, and don't move in hitlag. */
static void WatchPresses(FighterData *you) {
    if (!attempt.ran) return;
    int pressed[WAYS] = {you->input.timer_jump == 0, you->input.timer_specialhi == 0};
    ++attempt.clock;
    for (int i = 0; i < WAYS; ++i) {
        if (!pressed[i] || attempt.over) continue;
        int again = attempt.counted[i] && attempt.counted[i] == attempt.clock - 1;
        attempt.counted[i] = attempt.clock;
        if (again) continue;
        if (!attempt.open || attempt.clock < attempt.open) attempt.pressed[i] = attempt.clock;
        else if (result.early[i] && !(you->flags.flags_2227 & METEOR_CANCELED)) { // Refused.
            result.cancel = CANCEL_EARLY;
            result.by = i;
        }
    }
}
/* The first frame you can cancel on is coming up. A press too soon before it
 * still has that button locked out. */
static void Open(float hitstun) {
    int lockout = (*stc_ftcommon)->meteor_lockout;
    attempt.open = attempt.clock + 1;
    result.window = hitstun;
    if (result.window < hitstun) ++result.window;
    for (int i = 0; i < WAYS; ++i)
        if (attempt.pressed[i] && attempt.open - attempt.pressed[i] <= lockout)
            result.early[i] = attempt.open - attempt.pressed[i];
}
static void Over(int cancel) {
    attempt.over = 1;
    attempt.can = 0;
    result.cancel = cancel;
}
/* You're out of time, and didn't cancel it. */
static void TooLate(void) {
    if (attempt.over) return;
    if (!attempt.open) Over(CANCEL_NEVER);
    else if (result.early[JUMP] || result.early[UP_B]) {
        // The one that was refused, or the last you pressed. An up-B's stick up can be a jump too.
        if (result.cancel != CANCEL_EARLY)
            result.by = result.early[UP_B] && attempt.pressed[UP_B] >= attempt.pressed[JUMP] ? UP_B : JUMP;
        Over(CANCEL_EARLY);
    }
    else Over(CANCEL_NONE);
}
/* The game tries your up-B and then your double jump on every frame of the
 * hitstun past the first 7 out of the hitlag, while the hit still has you going
 * down (doIasa in ftCo_Damage.c). */
static void WatchCancel(FighterData *you) {
    FtDamage *damage = (FtDamage *)&you->state_var;
    float fell = attempt.from - you->phys.pos.Y;
    if (attempt.over) return;
    if (fell > result.fell) result.fell = fell;
    if (attempt.can) {
        if (you->flags.flags_2227 & METEOR_CANCELED) {
            // It looks for an up-B first, but one that's locked out can have its stick up be a jump.
            result.by = you->input.timer_specialhi == 0 &&
                (u8)you->input.timer_specialhi_lockout >= (*stc_ftcommon)->meteor_lockout ? UP_B : JUMP;
            result.late = attempt.passed;
            Over(CANCEL_YES);
            return;
        }
        ++attempt.passed;
    }
    attempt.can = 0;
    if (!result.hitstun && you->flags.hitstun) result.hitstun = damage->hitstun; // It counts down after the hitlag.
    if (you->flags.freeze) return;
    if (!Damaged(you->state_id) || !you->flags.hitstun) {
        TooLate();
        return;
    }
    // It counts down before it looks.
    attempt.can = damage->is_meteor && damage->meteor_lockout <= 1 && you->phys.air_state && you->phys.kb_vel.Y < 0;
    if (attempt.can && !attempt.open) Open(damage->hitstun);
}
static int Back(FighterData *you) {
    return !you->phys.air_state || (you->state_id >= ASID_CLIFFCATCH && you->state_id <= ASID_CLIFFJUMPQUICK2);
}
// About to be KO'd, so the next attempt can start without one.
static int Gone(FighterData *you) {
    float x = you->phys.pos.X + 2 * (you->phys.self_vel.X + you->phys.kb_vel.X);
    float y = you->phys.pos.Y + 2 * (you->phys.self_vel.Y + you->phys.kb_vel.Y);
    return y < Stage_GetBlastzoneBottom() || x < Stage_GetBlastzoneLeft() || x > Stage_GetBlastzoneRight();
}

// The attempt ----------------------------------------------------------------

static void Finish(void) {
    attempt.phase = PHASE_DONE;
    attempt.timer = RESET_FRAMES;
}
static void Wait(GOBJ *cpu) {
    if (attempt.timer > 0) --attempt.timer;
    if (!attempt.timer && ((FighterData *)cpu->userdata)->state_id == ASID_WAIT) Attack(cpu);
}
/* Returns whether the attempt ended with a new one. */
static int Watch(FighterData *you) {
    if (!attempt.hit) {
        if (Damaged(you->state_id)) {
            attempt.hit = result.hit = 1;
            attempt.from = you->phys.pos.Y;
        }
        else {
            if (attempt.now - attempt.began > GIVE_UP) {
                result.cancel = CANCEL_MISSED;
                Finish();
            }
            return 0;
        }
    }
    WatchCancel(you);
    if (you->flags.freeze) return 0;
    if (Back(you)) Finish();
    else if (Gone(you)) {
        if (attempt.open) TooLate();
        Place();
        return 1;
    }
    return 0;
}

// HUD ------------------------------------------------------------------------


/* The game's own (ftCo_CalcHitlag): none of these are electric, and you aren't crouching. */
static int Hitlag(int damage) { return fmin(damage * (*stc_ftcommon)->x198 + (*stc_ftcommon)->x19c, (*stc_ftcommon)->hitlag_max); }

/* How you canceled it, on frame 1 at best, or why you didn't. */
static void CancelOSD(void) {
    char value[24];
    const char *by = result.by == UP_B ? "Up-B" : "Jump", *name = "Meteor Cancel";
    switch (result.cancel) {
        case CANCEL_YES:
            sprintf(value, "%s %df", by, result.late + 1);
            EventOSD_Set(0, name, OSD_MadeColor(result.late), value, "");
            break;
        case CANCEL_EARLY:
            sprintf(value, "%s %df Early", by, result.early[result.by]);
            EventOSD_Set(0, name, &OSD_Red, value, "Locked Out");
            break;
        case CANCEL_NONE: EventOSD_Set(0, name, &OSD_Red, "None", ""); break;
        case CANCEL_NEVER: EventOSD_Set(0, name, &OSD_White, "No Window", "Hitstun Ended"); break;
        case CANCEL_MISSED: EventOSD_Set(0, name, &OSD_White, "Missed You", ""); break;
        default: EventOSD_Clear(0, name);
    }
}
static void UpdateHUD(int hidden) {
    char line[64], value[24];
    hidden |= setup.cpu_kind < 0;
    EventOSDs_Hide(hidden);
    if (hidden) return;
    int hitlag = Hitlag(Hit()->damage);
    sprintf(line, "%s: %d%%, %df Hitlag", Hit()->name, Hit()->damage, hitlag);
    char you[32];
    sprintf(you, "You: %d%%", setup.percent);
    EventOSDs_Header(line, you);
    CancelOSD();
    if (result.window) {
        sprintf(value, "%df", result.window);
        EventOSD_Set(1, "Window", &OSD_White, value, "");
    }
    else EventOSD_Clear(1, "Window");
}

static void PressText(char *out, int way) {
    if (result.cancel == CANCEL_YES && result.by == way) sprintf(out, "%df", result.late + 1);
    else if (result.early[way]) sprintf(out, "%df early", result.early[way]);
    else sprintf(out, "-");
}
/* When you pressed each, how long the hit held you, and how far down it took you. */
static void DrawPanel(GOBJ *gobj, int pass) {
    static const char *labels[] = {"Jump", "Up-B", "Hitlag", "Hitstun", "Fell"};
    static char info[countof(labels)][16];
    static const char *shown[countof(labels)] = {info[0], info[1], info[2], info[3], info[4]};
    if (pass != 2 || !result.hit || Pause_CheckStatus(1) == 2) return;
    PressText(info[0], JUMP);
    PressText(info[1], UP_B);
    sprintf(info[2], "%df", Hitlag(Hit()->damage));
    if (result.hitstun) sprintf(info[3], "%df", result.hitstun);
    else sprintf(info[3], "-");
    sprintf(info[4], "%d", (int)(result.fell + .5f));
    event_vars->HUD_DrawInfoPanel(labels, shown, countof(labels));
}
static void CreateHUD(GOBJ *gobj) {
    EventOSDs_Create(2);
    GObj_AddGXLink(gobj, DrawPanel, GXLINK_HUD, 80);
}

// Input ----------------------------------------------------------------------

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
    FighterSwap_Restrict(1, cpu_kinds, countof(cpu_kinds));
    Menu_Help.cursor = Menu_Help.scroll = 0;
    MatchSwap_Init();
    PracticeSpeed_Init(&Options_Main[OPT_SPEED]);
    CreateHUD(gobj);
    event_vars->set_cpu_invincibility_overlay(&no_overlay);
    stc_match->end_kind = MATCHENDKIND_NONE;
}
static void Step(void) {
    GOBJ *hmn = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    if (!hmn || !cpu) return;
    FighterData *you = hmn->userdata, *ft = cpu->userdata;
    if (!HasMeteor(ft->kind)) {
        // Zelda's icon is Sheik unless Z picked Zelda, and only Zelda has a meteor.
        int sheik = ft->kind == FTKIND_SHEIK, costume = sheik ? Fighter_GetCostumeID(1) : 0;
        Detach();
        event_vars->restart_on_fighters(-1, 0, sheik ? CKIND_ZELDA : CKIND_FALCON, costume);
        return;
    }
    // Fresh moves: every hit does the damage it says.
    for (int i = 0; i < 2; ++i) memset(Fighter_GetStaleMoveTable(i), 0, 0x2C);
    if (event_vars->game_timer == 1 || setup.changed || ft->flags.dead) {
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
    WatchPresses(you);
    if (!attempt.hit && Hanging(you) && attempt.now <= SETTLE) HangByHip(hmn);
    switch (attempt.phase) {
        case PHASE_WAIT: Wait(cpu); break;
        case PHASE_ATTACK: if (Watch(you)) return; break;
        case PHASE_DONE:
            if (--attempt.timer <= 0) {
                Place();
                return;
            }
            break;
    }
    CountFrames(ft);
    HoldHitboxes(ft);
    SetCPUInputs(ft);
    Fly(cpu, you);
    if (attempt.hit && MC_ON_GROUND(Hit()->how)) ClearWave(cpu);
    // It can't be in your way: you go through it, and nothing you do hits it.
    ft->hurt.kind_game = 2;
    you->flags.nudge_disable = ft->flags.nudge_disable = 1;
    attempt.ran = !you->flags.freeze;
}
void Event_Think(GOBJ *event) {
    if (restarting) return;
    int paused = Pause_CheckStatus(1) == 2;
    if (!paused) Step();
    UpdateHUD(paused);
}
void Event_Update(void) {
    if (!restarting) PracticeSpeed_Update(&Options_Main[OPT_SPEED]);
}
