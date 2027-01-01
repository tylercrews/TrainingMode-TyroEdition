/* Crouch Cancel Training: the CPU hits you with one hitbox of one move, or with
 * every hit of a move that has several, at the last percent a crouch cancel
 * holds up against it, and you punish it before it can shield.
 * docs/CROUCH-CANCEL-TRAINING.md */
#include "../MexTK/mex.h"
#include "events.h"
#include "stage_points.h"
#include "match_swap.h"
#include "crouch_cancel.h"
#include "crouch_cancel_hits.h"
#include "event_osds.h"

#define FOLLOWER_GAP 6.f    // Your Nana starts this far behind Popo.
#define WAIT_LEAST 45       // Frames before the CPU attacks,
#define WAIT_RANDOM 65      // and up to this many more.
#define SHIELD_EARLY 8      // It holds L this many frames ahead, so it shields without powershielding.
#define PUNISH_WINDOW 60    // Frames of its shield before the attempt ends with no punish.
#define RESET_FRAMES 50     // The result stays this long before the next attempt.
#define HITS_LATE 10        // How long after it should have hit a projectile's given.
#define NEVER_PERCENT 100   // Where a hit that never knocks you down starts.
#define MOST_PERCENT 999
#define LEVEL_REACH 1.f     // How far off the CPU's floor you can be.
#define WRONG_DAMAGE .5f    // Another hitbox did this much more or less.
#define CENTER_FARTHEST 60  // An aerial or a special goes this far off the center to stay clear of a platform,
#define HEADROOM 8.f        // which it could land on from this far under it.
#define STAGE_ROOM 5.f      // How far from the edge of the stage you both are, at least,
#define END_ROOM 2.f        // and the CPU still is once its move has taken it wherever it goes.
#define MOVING_TOP 30.f     // Fountain of Dreams' side platforms never get this high.
#define FIRST_SPECIAL 341   // The states from here on are the character's own.
#define GAW_JAB_START 342   // Mr. Game & Watch's rapid jab, which gets his spray out.

#define DPAD_BUTTONS (HSD_BUTTON_DPAD_LEFT | HSD_BUTTON_DPAD_RIGHT | HSD_BUTTON_DPAD_DOWN | HSD_BUTTON_DPAD_UP)

// The setup: whose hits, against whom, and what the game's knockback makes of each.
static struct {
    int hmn_kind, cpu_kind; // FTKIND_*, or -1 before the first attempt.
    int first, count;       // The CPU's hits in cc_hits.
    int pick;               // The one in use, from `first`.
    int offset;             // The percent's distance from the limit, from the D-pad.
    int side;               // 1: you're on the right.
    int changed;            // A menu pick to start over with.
} setup = {.hmn_kind = -1, .cpu_kind = -1, .side = -1};
static CCLimits limits[CC_MOST_HITS];
// The ones Move Selection Table lists: all but the parts of a whole move.
static u8 listed[CC_MOST_HITS];
static int listed_count;

enum { PHASE_WAIT, PHASE_ATTACK, PHASE_DONE };
enum { TOOK_NOTHING, TOOK_STANDING, TOOK_TECHED, TOOK_DOWN, TOOK_POPPED, TOOK_SHIELDED, TOOK_OTHER };
enum { PUNISH_NONE, PUNISH_EARLY, PUNISH_HIT, PUNISH_LATE, PUNISH_IMPOSSIBLE, PUNISH_MISSED };
static struct {
    int phase, timer, now;
    int misplaced;   // The CPU can't stand its distance from where you are.
    int crowded;     // There's a platform over everywhere it could, so it doesn't matter.
    int percent;     // Yours, before the hit.
    int free_at;     // The first frame the CPU can have a shield up.
    int shielding;   // It has had one.
    int hit;         // You've been hit,
    float dealt;     // for this much so far,
    int judged;      // and what the last one did is known.
    int out;         // The first think you were out of the hitlag, or 0.
    int acted;       // The first think you could act again, or 0.
    int began;       // The frame it pressed jump or B for an aerial or a special,
    int swung;       // whether it has pressed the attack itself yet,
    int going;       // and how many frames a special or a rapid jab has been going, outside its hitlag.
    int shield;      // The one of those a special can shield on, which can change when it hits you.
    int provoked;    // Its Counter or Toad has gone off.
    int caught;      // It came down on a platform, or up on one.
    // An aerial's: its frames in the air and since it landed, and how fast it was going up, which only goes up itself
    // when it bounces off you.
    int air, landed, bounced;
    float rise, floor;
} attempt;

// What the last attempt came to, which stays up until the next attack.
static struct {
    int took, crouched, hits, dealt; // How many hits, and the first one's damage.
    int punish, frames;
    int has_stick, has_lead, lead;
    const char *act; // The first thing you did once you could act,
    int act_frame;   // and on which frame, 1 at best.
    Vec2 stick, cstick;
} result;

static const CCHit *Hit(int index) { return &cc_hits[setup.first + index]; }
static int Spacing(int index) {
    const CCHit *hit = Hit(index);
    return hit->spacing < 0 ? CC_NO_REACH : cc_spacing[hit->spacing][setup.hmn_kind];
}
// How the CPU does a hit, or 0 if it's not a special.
static const CCSpecial *SpecialOf(const CCHit *hit) {
    return (hit->kind == CC_SPECIAL || hit->kind == CC_PROJECTILE) && hit->spacing >= 0 ? &cc_specials[hit->spacing - CC_SPECIAL_ROWS] : 0;
}
// Whether the stage has room for the two of you that far apart, and for wherever the CPU goes.
static int Fits(int index) {
    const CCSpecial *special = SpecialOf(Hit(index));
    float left, right, distance = Spacing(index) * CC_SPACING_UNIT;
    float ahead = STAGE_ROOM + fmax(distance, 0), behind = STAGE_ROOM - fmin(distance, 0);
    if (special) ahead = fmax(ahead, END_ROOM + special->far), behind = fmax(behind, END_ROOM - special->back);
    GroundEdges(&left, &right);
    return ahead + behind <= right - left;
}
static int Ready(int index) { return Spacing(index) < CC_NO_REACH && Fits(index); }
// Whether it's every hit of its move, and not just one with its percents worked out ahead of time.
static int Several(int index) { return Hit(index)->whole && Hit(index)->whole <= CC_SEVERAL; }
// How the CPU does the one in use, or 0 if it's not an aerial.
static const CCAerial *Aerial(void) {
    const CCHit *hit = Hit(setup.pick);
    return hit->kind == CC_AERIAL && hit->spacing >= 0 ? &cc_aerials[hit->spacing - CC_GROUND_ROWS] : 0;
}
// The same for a special, whether it's the special or its projectile that hits you.
static const CCSpecial *Special(void) { return SpecialOf(Hit(setup.pick)); }

// A rapid jab goes through states of its own once it starts, so it's counted like a special.
static int RapidJab(void) {
    int state = Hit(setup.pick)->state;
    return state == ASID_ATTACK100LOOP || (setup.cpu_kind == FTKIND_GAW && state == GAW_JAB_START);
}

// Menu -----------------------------------------------------------------------

static void OpenMoves(GOBJ *menu);
static void ChangePercent(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_CROUCH_CANCEL, TM_CC_PERCENT, value);
    setup.offset = 0;
    setup.changed = 1;
}
static void Exit(GOBJ *menu) {
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}
static void MatchSwap_BeforeRestart(void) {}

static char move_value[80], move_desc[3][80];
static const char *Options_Percent[TM_CC_PERCENT_COUNT] = {"Last Standing", "Last Knockdown"};
enum { OPT_SWAP, OPT_MOVE, OPT_PERCENT, OPT_HELP, OPT_EXIT, OPT_COUNT };
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_MENU,
        .name = "Change Characters/Stage",
        .desc = {"Pick your character, the CPU's and a legal",
                 "stage, then restart once with all of them."},
        .menu = &MatchSwap_Menu,
    },
    {
        .kind = OPTKIND_FUNC,
        .name = "Move Selection Table",
        .desc = {move_desc[0], move_desc[1], move_desc[2],
                 "A: see every hit. This setting is saved."},
        .value_string = move_value,
        .OnSelect = OpenMoves,
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Percent",
        .value_num = TM_CC_PERCENT_COUNT,
        .values = Options_Percent,
        .OnChange = ChangePercent,
        .desc = {"Last Standing: the last percent a crouch cancel",
                 "keeps you standing. Last Knockdown: the last one",
                 "that only knocks you down, so tech and punish.",
                 "Both are DIing straight down. This setting is saved."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Help",
        .desc = {"Crouch, take the hit, then hit or grab the CPU before",
                 "it can shield. Hold down and the C-stick down.",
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
    .name = "Crouch Cancel Training",
    .option_num = OPT_COUNT,
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;

static const char *FighterName(int slot) {
    int kind = Fighter_GetExternalID(slot), index = FighterSwap_Index(kind);
    return index < 0 ? (slot ? "the CPU" : "you") : FighterSwap_Names[index];
}
// The menus print these as formats, so a percent sign is doubled.
static void PercentText(char *out, int percent) {
    if (percent < 0) sprintf(out, "Never");
    else if (percent >= CC_NEVER - 1) sprintf(out, "Always");
    else sprintf(out, "%d%%%%", percent);
}
static void CopyFormat(char *out, const char *text) {
    while (*text) {
        if (*text == '%') *out++ = '%';
        *out++ = *text++;
    }
    *out = 0;
}
static void DescribePick(void) {
    char good[12], bad[12], down[12];
    const CCLimits *limit = &limits[setup.pick];
    CopyFormat(move_value, Hit(setup.pick)->name);
    PercentText(good, CC_LastStanding(limit, 0));
    PercentText(bad, CC_LastStanding(limit, 1));
    PercentText(down, CC_LastKnockdown(limit));
    sprintf(move_desc[0], "The last percent %s leaves you standing at:", Several(setup.pick) ? "all of it" : "it");
    sprintf(move_desc[1], "%s DIing down, or %s with the worst DI.", good, bad);
    sprintf(move_desc[2], "The last it only knocks you down at: %s.", down);
}

// Setup ----------------------------------------------------------------------

static int StartPercent(void) {
    const CCLimits *limit = &limits[setup.pick];
    int last = Options_Main[OPT_PERCENT].val == TM_CC_LAST_KNOCKDOWN ? CC_LastKnockdown(limit) : CC_LastStanding(limit, 0);
    if (last >= CC_NEVER - 1) // It never gets that far. A knockdown needs one that does.
        last = limit->down < CC_NEVER && limit->down > NEVER_PERCENT ? limit->down : NEVER_PERCENT;
    return last < 0 ? 0 : last;
}
static int Percent(void) {
    int percent = StartPercent() + setup.offset;
    return percent < 0 ? 0 : percent > MOST_PERCENT ? MOST_PERCENT : percent;
}
static void UsePick(int pick) {
    setup.pick = pick;
    DescribePick();
}
/* Work everything out for the two fighters playing now. A saved hit that's part
 * of a whole move is that move's, and one that isn't ready against you gives way
 * to the first that is, but both stay saved. */
static void Refresh(void) {
    FighterData *you = Fighter_GetGObj(0)->userdata, *cpu = Fighter_GetGObj(1)->userdata;
    if (you->kind == setup.hmn_kind && cpu->kind == setup.cpu_kind) return;
    setup.hmn_kind = you->kind;
    setup.cpu_kind = cpu->kind;
    setup.first = cc_first[cpu->kind];
    setup.count = cc_first[cpu->kind + 1] - setup.first;
    setup.offset = 0;
    CC_MeasureAll(you, &cc_hits[setup.first], setup.count, limits);
    listed_count = 0;
    for (int i = 0; i < setup.count; ++i) {
        if (Hit(i)->spacing != CC_PART) listed[listed_count++] = i;
        if (!Hit(i)->whole) continue;
        // What the hits after the first do depends on where each leaves you, and a long hitlag lets go of your feet, so
        // these are worked out ahead of time.
        const s16 *last = cc_whole[Hit(i)->whole - 1][you->kind];
        limits[i] = (CCLimits){.down = last[0] + 1, .up = last[2] + 1, .up_bad = last[1] + 1};
    }
    int pick = 0;
    if (TM_GetSetting(TM_SETTING_CROUCH_CANCEL, TM_CC_CPU) == cpu->kind)
        pick = TM_GetSetting(TM_SETTING_CROUCH_CANCEL, TM_CC_HIT);
    if (pick < setup.count && Hit(pick)->spacing == CC_PART) {
        int whole = Hit(pick)->whole;
        for (pick = 0; Hit(pick)->whole != whole; ++pick); // The first of them is the move's.
    }
    if (pick >= setup.count || !Ready(pick))
        for (pick = 0; pick < setup.count - 1 && !Ready(pick); ++pick);
    UsePick(pick);
}

static void SetPercent(FighterData *ft, int percent) {
    ft->dmg.percent = percent;
    ft->dmg.percent_temp = 0; // Pending damage, not a copy of the percent.
    Fighter_SetHUDDamage(ft->ply, percent);
}
static void PlaceFighter(GOBJ *fighter, float x, int facing) {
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
    Fighter_UpdateCameraBox(fighter);
    CmSubject *subject = ft->camera_subject;
    subject->boundtop_curr = subject->boundtop_proj;
    subject->boundbottom_curr = subject->boundbottom_proj;
    subject->boundleft_curr = subject->boundleft_proj;
    subject->boundright_curr = subject->boundright_proj;
}
// Zelda and Sheik's second GObj is a sleeping form; only Nana follows along.
static GOBJ *Follower(int ply) {
    GOBJ *leader = Fighter_GetGObj(ply);
    return leader && ((FighterData *)leader->userdata)->flags.has_follower ? Fighter_GetSubcharGObj(ply, 1) : 0;
}
// Nana follows where Popo was a few frames ago; point that history at him.
static void SeedFollower(GOBJ *sub, GOBJ *leader) {
    FighterData *ft = sub->userdata, *main = leader->userdata;
    for (unsigned i = 0; i < countof(ft->cpu.leader_log); ++i) {
        ft->cpu.leader_log[i].pos = main->phys.pos;
        ft->cpu.leader_log[i].facing_direction = main->facing_direction;
    }
}
// The CPU's Nana sits out, so only Popo's hits reach you.
static void BenchFollower(void) {
    GOBJ *nana = Follower(1);
    if (!nana) return;
    FighterData *ft = nana->userdata;
    if (ft->state_id != ASID_SLEEP) Fighter_EnterSleep(nana, 1);
    ft->phys.pos.X = 999.f;
    ft->phys.pos.Y = -999.f;
}
static float Distance(void) { return Spacing(setup.pick) * CC_SPACING_UNIT; }

/* Whether a platform between these heights is in a special's way down, from x
 * on, `ahead` being the way it faces. */
static int FallsOn(const CCSpecial *special, float x, float ahead, float left, float right, float low, float high) {
    const s8 (*fall)[2] = cc_falls[special->fall - 1];
    for (int i = 0; i < CC_FALL_BANDS; ++i) {
        float bottom = CC_FALL_LOW + i * CC_FALL_STEP, a = x + ahead * fall[i][0], b = x + ahead * fall[i][1];
        if (fall[i][0] > fall[i][1] || high < bottom || low > bottom + CC_FALL_STEP) continue;
        if (right >= fmin(a, b) && left <= fmax(a, b)) return 1;
    }
    return 0;
}
/* Whether the CPU can do its move here: without a platform it might land on,
 * or an edge it would run off. */
static int Clear(float x, float floor) {
    const CCAerial *aerial = Aerial();
    const CCSpecial *special = Special();
    float top, ahead = Distance() < 0 ? -setup.side : setup.side; // How high it goes, and which way.
    if (aerial) {
        FighterData *cpu = Fighter_GetGObj(1)->userdata;
        float v = aerial->full ? cpu->attr.jump_v_initial_velocity : cpu->attr.hop_v_initial_velocity;
        top = v * v / (2 * cpu->attr.gravity) + v + HEADROOM;
    }
    else if (special) {
        float back = x + ahead * special->back, far = x + ahead * special->far, left, right;
        Vec3 ground;
        int line;
        GroundEdges(&left, &right);
        if (fmin(back, far) < left + END_ROOM || fmax(back, far) > right - END_ROOM) return 0;
        if (!special->top) return 1;
        // Lower or higher ground would change when it lands.
        if (!FindSolidGround(far, &ground, &line) || fabs(ground.Y - floor) > LEVEL_REACH) return 0;
        top = special->top;
    }
    else return 1;
    for (int i = 0; i < LineCount(); ++i) {
        Vec2 a, b;
        int platform;
        if (!FloorLine(i, &a, &b, &platform) || !platform) continue;
        float left = fmin(a.X, b.X), right = fmax(a.X, b.X), low = fmin(a.Y, b.Y) - floor, high = fmax(a.Y, b.Y) - floor;
        if (high <= LEVEL_REACH) continue;
        // Fountain's side platforms could be anywhere by then.
        if (special && high < MOVING_TOP && Stage_GetExternalID() == GRKINDEXT_IZUMI) low = LEVEL_REACH, high = MOVING_TOP;
        if (low < top && (special ? FallsOn(special, x, ahead, left, right, low, high) : left <= x && x <= right)) return 0;
    }
    return 1;
}
/* The middle of the two of you: the center of the stage, or the nearest spot to
 * it where the CPU's move has room. */
static float Center(float x) {
    float left, right;
    GroundEdges(&left, &right);
    for (int i = 0; i <= 2 * CENTER_FARTHEST; ++i) {
        float at = (i & 1 ? 1 : -1) * ((i + 1) / 2);
        Vec3 you, cpu;
        int line;
        if (at - fabs(x) < left + STAGE_ROOM || at + fabs(x) > right - STAGE_ROOM) continue;
        if (FindSolidGround(at + x, &you, &line) && FindSolidGround(at - x, &cpu, &line) &&
            fabs(you.Y - cpu.Y) <= LEVEL_REACH && Clear(at - x, cpu.Y)) return at;
    }
    attempt.crowded = 1;
    return 0;
}

/* Whatever the last attempt left: a bomb in hand, a boomerang on its way back,
 * a turnip on the floor. */
static void ClearItems(void) {
    GOBJ *last = 0, *item;
    // From the first one each time, since some take others with them.
    while ((item = (*stc_gobj_lookup)[MATCHPLINK_ITEM]) && item != last) {
        last = item;
        Item_Destroy(item);
    }
}

/* A new attempt: the two of you around the center, as far apart as the hit
 * needs. A distance under 0 puts the CPU's back to you. */
static void Place(void) {
    GOBJ *you = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    Refresh();
    memset(&attempt, 0, sizeof(attempt));
    float distance = Distance(), x = setup.side * fabs(distance) * .5f, center = Center(x);
    PlaceFighter(you, center + x, -setup.side);
    PlaceFighter(cpu, center - x, distance < 0 ? -setup.side : setup.side);
    GOBJ *nana = Follower(0);
    if (nana) {
        PlaceFighter(nana, center + x + setup.side * FOLLOWER_GAP, -setup.side);
        SeedFollower(nana, you);
        SetPercent(nana->userdata, 0);
    }
    BenchFollower();
    ClearItems(); // After PlaceFighter, which has Fox and Falco put away a blaster: they'd still be holding it.
    attempt.percent = Percent();
    attempt.timer = WAIT_LEAST + HSD_Randi(WAIT_RANDOM + 1);
    SetPercent(you->userdata, attempt.percent);
    SetPercent(cpu->userdata, 0);
    setup.changed = 0;
    Match_CorrectCamera();
}
static void StartOver(void) {
    memset(&result, 0, sizeof(result));
    Place();
}

// The CPU --------------------------------------------------------------------

/* Some moves need their own code to start: Ness's bat, Mr. Game & Watch's
 * weapons, and the second hit of the Links' forward smash. The rest only
 * change state, which is all their own code does with nothing in hand. */
static void EnterAttack(GOBJ *cpu, int state) {
    FighterData *ft = cpu->userdata;
    void (*enter)(GOBJ *) = 0;
    if (ft->kind == FTKIND_NESS && state == 341) enter = (void *)0x80114C24;
    else if (ft->kind == FTKIND_GAW && state == 341) enter = (void *)0x8014C07C;
    else if (ft->kind == FTKIND_GAW && state == GAW_JAB_START) enter = (void *)0x8014C1E8;
    else if (ft->kind == FTKIND_GAW && state == 345) enter = (void *)0x8014ADB8;
    else if (ft->kind == FTKIND_GAW && state == 346) enter = (void *)0x8014AA10;
    else if (ft->kind == FTKIND_KIRBY && state == 351) enter = (void *)0x800F1F68;
    else if ((ft->kind == FTKIND_LINK || ft->kind == FTKIND_YOUNGLINK) && state == 341) enter = (void *)0x800CED30;
    if (enter) {
        enter(cpu);
        return;
    }
    ft->flags.past_iasa = 0;
    ft->state_var.state_var1 = ft->state_var.state_var2 = ft->state_var.state_var3 = 0;
    ActionStateChange(0, 1, 0, cpu, state, 0, 0);
    Fighter_AdvanceScript(cpu);
}
/* Jab 1, jab 2 and down tilt can be interrupted by a crouch before a shield. */
static int CantShieldOut(FighterData *ft) {
    int state = ft->state_id;
    return state == ASID_ATTACK11 || state == ASID_ATTACK12 || state == ASID_ATTACKLW3 ||
        (ft->kind == FTKIND_GAW && (state == 341 || state == 345));
}
static int Guarding(int state) { return state >= ASID_GUARDON && state <= ASID_GUARDREFLECT; }
static int Down(int state) { return state >= ASID_DOWNBOUNDU && state <= ASID_DOWNSPOTD; }
static int Teched(int state) { return state >= ASID_PASSIVE && state <= ASID_PASSIVESTANDB; }
static int Damaged(int state) {
    return (state >= ASID_DAMAGEHI1 && state <= ASID_DAMAGEFLYROLL) || state == ASID_DAMAGEFALL;
}
// Hit or grabbed, by anything.
static int Struck(int state) {
    return Damaged(state) || Down(state) || (state >= ASID_CAPTUREPULLEDHI && state <= ASID_CAPTUREFOOT) ||
        (state >= ASID_THROWNF && state <= ASID_THROWNLWWOMEN) ||
        (state >= ASID_SHOULDEREDWAIT && state < ASID_ENTRY) || (state > ASID_ENTRYEND && state <= ASID_THROWNCRAZYHAND);
}
/* Count an aerial's, a special's or a rapid jab's frames, which its hitlag
 * doesn't move. The think runs after the frame's animation, so the first one is
 * already 1. */
static void CountFrames(FighterData *cpu) {
    float rise = cpu->phys.self_vel.Y;
    if (!attempt.began || Struck(cpu->state_id)) return;
    if (attempt.air > 1 && cpu->phys.air_state && rise > attempt.rise) attempt.bounced = 1;
    attempt.rise = rise;
    if (cpu->flags.hitlag) return;
    if (Special() || RapidJab()) ++attempt.going;
    else if (cpu->phys.air_state) ++attempt.air;
    else if (attempt.air) ++attempt.landed;
}
/* Link's and Young Link's down airs bounce off you, so where they are is all
 * there is to go by. */
static int FallsIn(FighterData *cpu) {
    float y = cpu->phys.pos.Y + cpu->coll_data.ecbCurr_bot.Y - attempt.floor, v = cpu->phys.self_vel.Y;
    int frames = 0;
    do {
        v -= cpu->attr.gravity;
        if (v < -cpu->attr.terminal_velocity) v = -cpu->attr.terminal_velocity;
        y += v;
    } while (y > 0 && ++frames < 200);
    return frames;
}
/* Whether the CPU's still in its move: an aerial's from its jump to the end of
 * its landing, and a special's or a rapid jab's whatever states it goes
 * through. */
static int Attacking(FighterData *cpu) {
    const CCHit *hit = Hit(setup.pick);
    if (Struck(cpu->state_id)) return 0;
    if (Special() || RapidJab())
        return attempt.going < attempt.shield && !Guarding(cpu->state_id); // Or it landed early.
    return Aerial() ? attempt.landed < hit->shield : cpu->state_id == hit->state;
}
/* Frames until the CPU can have a shield up, 0 for this one. Its hitlag holds
 * the animation, which moves again on the frame that ends. */
static int ShieldIn(FighterData *cpu) {
    const CCAerial *aerial = Aerial();
    int left = Hit(setup.pick)->shield;
    if (Special() || RapidJab()) left = attempt.shield - attempt.going;
    else if (!aerial) left -= (int)cpu->state.frame;
    else if (attempt.landed) left -= attempt.landed;
    else if (attempt.bounced) left += FallsIn(cpu);
    else if (attempt.air) left += aerial->land - attempt.air;
    else left += aerial->land - 1 + (int)cpu->attr.jump_startup_time - (attempt.now - attempt.began);
    if (cpu->flags.hitlag) {
        int held = cpu->dmg.hitlag_frames;
        if (held < cpu->dmg.hitlag_frames) ++held;
        if (held > 0) left += held - 1;
    }
    return left > 0 ? left : 0;
}

/* While it waits, the CPU keeps its distance as you move, so the hit still
 * lands where it should. */
static void KeepDistance(FighterData *you, GOBJ *cpu) {
    FighterData *ft = cpu->userdata;
    float x = you->phys.pos.X - setup.side * fabs(Distance());
    Vec3 ground;
    int line;
    attempt.misplaced = !FindSolidGround(x, &ground, &line) || fabs(ground.Y - you->phys.pos.Y) > LEVEL_REACH ||
        (!attempt.crowded && !Clear(x, ground.Y));
    if (attempt.misplaced || fabs(ft->phys.pos.X - x) < .01f) return;
    GroundAt(cpu, ground, line);
}

// The attempt ----------------------------------------------------------------

static void Finish(int punish, int frames) {
    result.punish = punish;
    result.frames = frames;
    attempt.phase = PHASE_DONE;
    attempt.timer = RESET_FRAMES;
}
/* A stored charge would make a neutral B another move, so it's only what the
 * hit needs: a punch or a shot charged some or all of the way, or nothing. */
#define GIANT_PUNCH_MAX 10
#define SHOT_MAX 7 // Samus's and Mewtwo's.
static void SetCharge(FighterData *cpu, const CCSpecial *special) {
    int *stored = cpu->kind == FTKIND_DK ? &cpu->fighter_var.ft_var1 : cpu->kind == FTKIND_SAMUS ? &cpu->fighter_var.ft_var2 :
        cpu->kind == FTKIND_MEWTWO ? &cpu->fighter_var.ft_var3 : 0;
    if (!stored) return;
    *stored = 0;
    for (int i = 0; i < special->inputs; ++i) {
        const CCInput *input = &cc_inputs[special->input + i];
        if (input->press == CC_CHARGED) *stored = input->at ? input->at : cpu->kind == FTKIND_DK ? GIANT_PUNCH_MAX : SHOT_MAX;
    }
}
static void Attack(GOBJ *cpu) {
    memset(&result, 0, sizeof(result));
    attempt.phase = PHASE_ATTACK;
    attempt.shield = Hit(setup.pick)->shield;
    if (Aerial() || Special()) {
        attempt.began = attempt.now; // SetCPUInputs does the rest.
        attempt.floor = ((FighterData *)cpu->userdata)->phys.pos.Y;
        if (Special()) SetCharge(cpu->userdata, Special());
    }
    else {
        EnterAttack(cpu, Hit(setup.pick)->state);
        if (RapidJab()) {
            attempt.began = attempt.now;
            attempt.swung = attempt.going = 1; // It starts on its first frame, as state.frame says.
        }
    }
    attempt.free_at = attempt.now + ShieldIn(cpu->userdata);
}
static void Wait(FighterData *you, GOBJ *cpu) {
    FighterData *ft = cpu->userdata;
    if (Struck(ft->state_id)) {
        memset(&result, 0, sizeof(result));
        Finish(PUNISH_EARLY, 0);
        return;
    }
    if (attempt.timer > 0) --attempt.timer;
    if (you->phys.air_state) return; // The CPU waits for you to land.
    KeepDistance(you, cpu);
    if (attempt.timer) return;
    // Off to a side or up on a platform: back to the center.
    if (attempt.misplaced || you->kind != setup.hmn_kind) Place();
    else if (ft->state_id == ASID_WAIT) Attack(cpu);
}

/* What the hits did to you. The sticks count as the hitlag ends, and where you
 * are a frame later is how it ended up, until the next one. */
static void WatchHit(FighterData *you) {
    int state = you->state_id;
    float dealt = you->dmg.percent - attempt.percent;
    if (dealt > attempt.dealt && (Damaged(state) || (attempt.hit && Down(state)))) {
        if (!attempt.hit) {
            int before = you->TM.state_prev[0];
            result.dealt = dealt + .5f;
            result.crouched = before == ASID_SQUAT || before == ASID_SQUATWAIT;
        }
        attempt.hit = 1;
        attempt.dealt = dealt;
        ++result.hits;
        attempt.out = attempt.acted = attempt.judged = result.has_lead = 0;
        result.act = 0;
    }
    if (!attempt.hit) {
        if (state == ASID_GUARDSETOFF) result.took = TOOK_SHIELDED;
        return;
    }
    if (!attempt.out) {
        if (you->flags.hitlag) return;
        attempt.out = attempt.now;
        result.has_stick = 1;
        result.stick = you->input.lstick;
        result.cstick = you->input.cstick;
        return;
    }
    if (!attempt.judged && result.took != TOOK_OTHER) {
        attempt.judged = 1;
        float off = result.dealt - Hit(setup.pick)->damage;
        if (fabs(off) > WRONG_DAMAGE && !Several(setup.pick)) result.took = TOOK_OTHER;
        else if (Teched(state)) result.took = TOOK_TECHED;
        else if (Down(state)) result.took = TOOK_DOWN;
        else result.took = you->phys.air_state ? TOOK_POPPED : TOOK_STANDING;
    }
}
/* When you can act again, and how long before its shield that is. */
static void WatchLead(FighterData *you) {
    int state = you->state_id;
    if (!attempt.out || attempt.out == attempt.now) return;
    // You can already grab or attack in Squat, which the cue counts to the end of.
    if (attempt.acted || you->flags.hitlag || you->flags.hitstun ||
        (!Damaged(state) && state != ASID_SQUAT && event_vars->cue_remaining(you->fighter) != 0)) return;
    attempt.acted = attempt.now;
    result.has_lead = 1;
    result.lead = attempt.free_at - attempt.now;
}
/* What you're doing, or 0 while it's nothing yet: standing, crouching, walking
 * and falling don't count. */
static const char *ActName(const FighterData *you) {
    static const char *const attacks[] = {
        [ATKKIND_JAB1] = "Jab", [ATKKIND_JAB2] = "Jab", [ATKKIND_JAB3] = "Jab", [ATKKIND_JAB4] = "Jab",
        [ATKKIND_DASH] = "Dash Attack", [ATKKIND_FTILT] = "Ftilt", [ATKKIND_UTILT] = "Utilt", [ATKKIND_DTILT] = "Dtilt",
        [ATKKIND_FSMASH] = "Fsmash", [ATKKIND_USMASH] = "Usmash", [ATKKIND_DSMASH] = "Dsmash",
        [ATKKIND_NAIR] = "Nair", [ATKKIND_FAIR] = "Fair", [ATKKIND_BAIR] = "Bair", [ATKKIND_UAIR] = "Uair", [ATKKIND_DAIR] = "Dair",
        [ATKKIND_SPECIALN] = "Neutral-B", [ATKKIND_SPECIALS] = "Side-B", [ATKKIND_SPECIALHI] = "Up-B", [ATKKIND_SPECIALLW] = "Down-B",
    };
    switch (you->state_id) {
        case ASID_KNEEBEND: case ASID_JUMPF: case ASID_JUMPB: return "Jump";
        case ASID_JUMPAERIALF: case ASID_JUMPAERIALB: return "Double Jump";
        case ASID_DASH: case ASID_RUN: return "Dash";
        case ASID_CATCH: case ASID_CATCHPULL: case ASID_CATCHDASH: case ASID_CATCHDASHPULL: return "Grab";
        case ASID_GUARDON: case ASID_GUARDREFLECT: return "Shield";
        case ASID_ESCAPEF: case ASID_ESCAPEB: return "Roll";
        case ASID_ESCAPE: return "Spotdodge";
        case ASID_ESCAPEAIR: return "Air Dodge";
        case ASID_PASS: return "Drop";
        case ASID_DOWNSTANDU: case ASID_DOWNSTANDD: return "Getup";
        case ASID_DOWNFOWARDU: case ASID_DOWNFOWARDD: case ASID_DOWNBACKU: case ASID_DOWNBACKD: return "Getup Roll";
        case ASID_DOWNATTACKU: case ASID_DOWNATTACKD: return "Getup Attack";
        case ASID_APPEALR: case ASID_APPEALL: return "Taunt";
    }
    if (you->state_id < ASID_ATTACK11 || (you->state_id > ASID_ATTACKAIRLW && you->state_id < FIRST_SPECIAL)) return 0;
    return (unsigned)you->atk_kind < countof(attacks) ? attacks[you->atk_kind] : 0;
}
/* A state shows up a frame after the input for it, and `acted` is the think
 * right before the first frame your input counts. */
static void WatchAct(const FighterData *you) {
    if (!attempt.acted || result.act || attempt.now <= attempt.acted) return;
    result.act = ActName(you);
    result.act_frame = attempt.now - attempt.acted;
}
/* Peach's last spin reaches no farther than the ones before it, so those don't
 * count when it's the one you're after. */
static void HoldHitboxes(FighterData *cpu) {
    const CCHit *hit = Hit(setup.pick);
    if (cpu->state_id != hit->state || cpu->state.frame >= hit->from) return;
    for (unsigned i = 0; i < countof(cpu->hitbox); ++i) cpu->hitbox[i].active = 0;
}
/* Some specials stop or bounce when they hit you, so they're over sooner. */
static void Turn(FighterData *cpu) {
    const CCSpecial *special = Special();
    if (!special || !special->turn) return;
    const CCTurn *turn = &cc_turns[special->turn - 1];
    // The hit was last frame, and only hitlag would have kept the count where it was.
    int frame = attempt.going - !cpu->flags.hitlag - turn->from;
    if (frame >= 0 && frame < turn->count) attempt.shield = cc_turn_shields[turn->shield + frame];
}
static void Watch(FighterData *you, FighterData *cpu) {
    int state = cpu->state_id, hit = attempt.hit;
    WatchHit(you);
    if (attempt.hit && !hit) Turn(cpu);
    if (Special() && !cpu->phys.air_state && fabs(cpu->phys.pos.Y - attempt.floor) > LEVEL_REACH) attempt.caught = 1;
    if (Attacking(cpu)) attempt.free_at = attempt.now + ShieldIn(cpu);
    else if (Guarding(state) && !attempt.shielding) {
        attempt.shielding = 1;
        // It went up last frame, whatever the count said.
        if (state == ASID_GUARDON) attempt.free_at = attempt.now - 1;
    }
    WatchLead(you);
    WatchAct(you);
    if (Struck(state) && attempt.began && !attempt.swung) { // On its way up.
        Finish(PUNISH_EARLY, 0);
        return;
    }
    if (Struck(state) || state == ASID_GUARDSETOFF) {
        int spare = attempt.free_at - attempt.now;
        if (spare >= 0) Finish(PUNISH_HIT, spare);
        else Finish(PUNISH_LATE, -spare);
        return;
    }
    if (attempt.acted && result.lead <= 0) Finish(PUNISH_IMPOSSIBLE, 0);
    else if (!attempt.hit && Special() && attempt.going <= Special()->hits + HITS_LATE) return; // It's still on its way.
    else if (attempt.hit && (!attempt.out || attempt.now <= attempt.out + 1)) return; // It just did, and how you came out of it's next.
    else if (attempt.now > attempt.free_at + PUNISH_WINDOW) Finish(attempt.hit && !attempt.acted ? PUNISH_IMPOSSIBLE : PUNISH_MISSED, 0);
}
/* An aerial's buttons, the ones a person would press: a jump, the aerial, a fast
 * fall and an L-cancel. The game's own checks do the rest. */
#define GAW_AIR_N 347 // Mr. Game & Watch's own neutral air, back air and up air.
#define GAW_AIR_B 348
#define GAW_AIR_HI 349
static void SetAerialInputs(FighterData *cpu, const CCAerial *aerial) {
    int state = Hit(setup.pick)->state, ahead = cpu->facing_direction < 0 ? -127 : 127;
    if (!attempt.air) {
        // Letting go of X before it leaves the ground makes it a short hop.
        if (attempt.now == attempt.began || aerial->full) cpu->cpu.held = PAD_BUTTON_X;
    }
    else if (attempt.air == aerial->start && !attempt.swung && attempt.phase == PHASE_ATTACK) {
        attempt.swung = 1;
        if (state == ASID_ATTACKAIRF) cpu->cpu.cstickX = ahead;
        else if (state == ASID_ATTACKAIRB || state == GAW_AIR_B) cpu->cpu.cstickX = -ahead;
        else if (state == ASID_ATTACKAIRHI || state == GAW_AIR_HI) cpu->cpu.cstickY = 127;
        else if (state == ASID_ATTACKAIRLW) cpu->cpu.cstickY = -127;
        else cpu->cpu.held = PAD_BUTTON_A;
    }
    else if (attempt.air == aerial->fast && !cpu->flags.hitlag && !attempt.bounced) cpu->cpu.lstickY = -127;
    // Any L in the last 7 frames L-cancels. Once it can interrupt the aerial, an L would air dodge instead.
    else if (cpu->state_id == state && !cpu->flags.past_iasa && attempt.now & 1) cpu->cpu.held = PAD_TRIGGER_L;
}
/* A Counter's or a Toad's: what it does when something hits it, as if you had. */
#define ON_STRUCK(ft) (*(void (**)(GOBJ *))((u8 *)(ft) + 0x21C4))
static void Provoke(FighterData *cpu) {
    if (attempt.provoked || !cpu->flags.shield_enable || !ON_STRUCK(cpu)) return;
    attempt.provoked = 1;
    cpu->shield.dmg_taken2 = 0; // So it does the least it can.
    cpu->shield.hit_direction = cpu->facing_direction;
    ON_STRUCK(cpu)(cpu->fighter);
}
/* A special's: what cc_inputs has held on this frame. After the last of them L
 * does nothing until it's over, so it shields as soon as it can even if it
 * lands somewhere else. */
#define GAW_CHEF 353
static void SetSpecialInputs(FighterData *cpu, const CCSpecial *special) {
    int ahead = cpu->facing_direction < 0 ? -127 : 127, more = 0, roll = 0;
    for (int i = 0; i < special->inputs; ++i) {
        const CCInput *input = &cc_inputs[special->input + i];
        if (input->press == CC_ROLL) roll = input->at;
        if (input->press == CC_STRUCK && attempt.going == input->at) Provoke(cpu);
        if (attempt.going > input->until || input->press >= CC_CHARGED) continue;
        more = 1;
        if (attempt.going < input->at) continue;
        if (input->press == CC_JUMP) cpu->cpu.held = PAD_BUTTON_X;
        else if (input->press <= CC_EASED) {
            cpu->cpu.held = PAD_BUTTON_B;
            attempt.swung = 1;
        }
        switch (input->press) {
            case CC_EASED: // It's been there too long to be a smash input.
                cpu->input.lstick.X = ahead / 127;
            case CC_SIDE:
            case CC_AHEAD: cpu->cpu.lstickX = ahead; break;
            case CC_BACK: cpu->cpu.lstickX = -ahead; break;
            case CC_UP:
            case CC_ABOVE: cpu->cpu.lstickY = 127; break;
            case CC_DOWN:
            case CC_BELOW: cpu->cpu.lstickY = -127; break;
        }
    }
    if (!more) cpu->cpu.held = PAD_TRIGGER_L;
    if (cpu->kind == FTKIND_PEACH) event_vars->rng->peach_item = more ? roll : 0; // She pulls it a while after the B.
    else if (cpu->state_id == GAW_CHEF) event_vars->rng->gnw_chef = roll; // So does a sausage.
    else if (cpu->cpu.held == PAD_BUTTON_B) event_vars->rng->gnw_hammer = event_vars->rng->luigi_misfire = roll;
}
static void SetCPUInputs(FighterData *cpu) {
    const CCAerial *aerial = Aerial();
    const CCSpecial *special = Special();
    cpu->cpu.ai = 15;
    Fighter_ZeroCPUInputs(cpu);
    // Only for the frame of its B, so they're random for you and for the next event.
    event_vars->rng->gnw_hammer = event_vars->rng->luigi_misfire = event_vars->rng->peach_item = event_vars->rng->gnw_chef = 0;
    if (attempt.phase == PHASE_WAIT || Struck(cpu->state_id)) return;
    if (aerial && attempt.began && !attempt.landed) {
        SetAerialInputs(cpu, aerial);
        return;
    }
    if (special && attempt.began) {
        SetSpecialInputs(cpu, special);
        return;
    }
    int attacking = Attacking(cpu);
    if (!attacking || ShieldIn(cpu) <= SHIELD_EARLY) cpu->cpu.held = PAD_TRIGGER_L;
    if (attacking && cpu->flags.past_iasa && CantShieldOut(cpu)) cpu->cpu.lstickY = -127;
}

// HUD ------------------------------------------------------------------------

// The percent you're at, and how far that is from the limit it started on.
static void PercentLine(char *out) {
    const CCLimits *limit = &limits[setup.pick];
    int knockdown = Options_Main[OPT_PERCENT].val == TM_CC_LAST_KNOCKDOWN;
    int last = knockdown ? CC_LastKnockdown(limit) : CC_LastStanding(limit, 0), off = Percent() - StartPercent();
    const char *name = last >= CC_NEVER - 1 ? (knockdown ? "Never Pops You Up" : "Always Leaves You Standing") :
        last < 0 ? (knockdown ? "Always Pops You Up" : "Never Leaves You Standing") : Options_Percent[knockdown];
    if (off) sprintf(out, "%d%% (%s %s%d)", Percent(), name, off > 0 ? "+" : "", off);
    else sprintf(out, "%d%% (%s)", Percent(), name);
}
/* What it did to you. The note's why, or how many hits it took. */
static void TookOSD(void) {
    static const char *const names[] = {
        [TOOK_NOTHING] = "Missed You", [TOOK_STANDING] = "Stood", [TOOK_TECHED] = "Teched", [TOOK_DOWN] = "Missed Tech",
        [TOOK_POPPED] = "Popped Up", [TOOK_SHIELDED] = "Shielded", [TOOK_OTHER] = "Wrong Hit",
    };
    const char *name = "Crouch Cancel";
    char note[24];
    *note = 0;
    if (result.punish == PUNISH_EARLY || (result.took == TOOK_NOTHING && !result.punish && !result.hits)) {
        EventOSD_Clear(0, name);
        return;
    }
    const GXColor *color = result.took == TOOK_STANDING ? &OSD_Green :
        result.took == TOOK_TECHED ? (Options_Main[OPT_PERCENT].val == TM_CC_LAST_KNOCKDOWN ? &OSD_Green : &OSD_Yellow) :
        result.took == TOOK_DOWN || result.took == TOOK_POPPED ? &OSD_Red : &OSD_White;
    if (result.took == TOOK_OTHER) sprintf(note, "%d%%", result.dealt);
    else if (!result.hits && result.took == TOOK_NOTHING && attempt.caught) sprintf(note, "On a Platform");
    else if (result.hits && !result.crouched) sprintf(note, "Not Crouching");
    else if (result.hits && (Several(setup.pick) || result.hits > 1)) sprintf(note, "%d %s", result.hits, result.hits == 1 ? "Hit" : "Hits");
    // A hit that isn't judged yet, or the hitlag of the next one.
    EventOSD_Set(0, name, color, result.hits && result.took == TOOK_NOTHING ? "Hit" : names[result.took], note);
}
/* What you did first, and how many frames after you could. */
static void ActOSD(void) {
    const char *name = "First Act";
    char value[16];
    if (!result.act) {
        EventOSD_Clear(1, name);
        return;
    }
    sprintf(value, "%df", result.act_frame);
    EventOSD_Set(1, name, OSD_MadeColor(result.act_frame - 1), value, result.act);
}
/* Whether that got there before the CPU's shield. */
static void PunishOSD(void) {
    const char *name = "Punish";
    char value[16];
    switch (result.punish) {
        case PUNISH_EARLY: EventOSD_Set(2, name, &OSD_White, "Too Early", "Before It Hit"); return;
        case PUNISH_HIT:
            sprintf(value, "%df Left", result.frames);
            EventOSD_Set(2, name, &OSD_Green, value, "");
            return;
        case PUNISH_LATE:
            sprintf(value, "%df Late", result.frames);
            EventOSD_Set(2, name, &OSD_Red, value, "");
            return;
        case PUNISH_IMPOSSIBLE: EventOSD_Set(2, name, &OSD_Red, "Can't", "CPU Acts First"); return;
        case PUNISH_MISSED: EventOSD_Set(2, name, &OSD_Red, "None", ""); return;
    }
    EventOSD_Clear(2, name);
}
static void UpdateHUD(int hidden) {
    char line[64];
    hidden |= setup.cpu_kind < 0;
    EventOSDs_Hide(hidden);
    if (hidden) return;
    PercentLine(line);
    EventOSDs_Header(Hit(setup.pick)->name, line);
    TookOSD();
    ActOSD();
    PunishOSD();
}

// Where a stick was, in degrees off straight down.
static void StickText(char *out, Vec2 stick) {
    if (stick.X * stick.X + stick.Y * stick.Y < .08f) {
        sprintf(out, "None");
        return;
    }
    int off = fabs(atan2(stick.X, -stick.Y)) / CC_DEGREE + .5f;
    if (off) sprintf(out, "%d off", off);
    else sprintf(out, "Down");
}
/* What you were holding as the hitlag ended, when the DI and the pull down
 * count, and how long before the CPU you could act. */
static void DrawPanel(GOBJ *gobj, int pass) {
    static const char *labels[] = {"Crouching", "Stick", "C-Stick", "Head Start"};
    static char info[countof(labels)][16];
    static const char *shown[countof(labels)] = {info[0], info[1], info[2], info[3]};
    if (pass != 2 || !result.has_stick || Pause_CheckStatus(1) == 2) return;
    sprintf(info[0], result.crouched ? "Yes" : "No");
    StickText(info[1], result.stick);
    StickText(info[2], result.cstick);
    if (result.has_lead) sprintf(info[3], "%df", result.lead);
    else sprintf(info[3], "-");
    event_vars->HUD_DrawInfoPanelWithStick(labels, shown, countof(labels), 1, &result.stick);
}
static void CreateHUD(GOBJ *gobj) {
    EventOSDs_Create(3);
    GObj_AddGXLink(gobj, DrawPanel, GXLINK_HUD, 80);
}

// Move Selection Table -------------------------------------------------------

/* Every hit the CPU has, with its percents against you: a screen of its own,
 * since a menu row has one value. */
#define TABLE_HEADER_Y -272
#define TABLE_NAME_ASPECT 470
#define TABLE_VALUE_ASPECT 110
enum { COLUMN_GOOD, COLUMN_BAD, COLUMN_KNOCKDOWN, COLUMNS };
static const s16 column_x[COLUMNS] = {115, 235, 360};
static const char *const column_names[COLUMNS] = {"Good DI", "Bad DI", "Knockdown"};
static struct {
    GOBJ *gobj;
    Text *title, *names, *values[COLUMNS], *desc;
    JOBJ *highlight, *scroll_top, *scroll_bot;
    int cursor, scroll; // The row on screen, and which of the listed hits the first one is.
} table;

static const char *WhyNot(int index) {
    const CCHit *hit = Hit(index);
    switch (hit->spacing) {
        case CC_TOO_LONG: return "It always lands before this comes out.";
        case CC_NANA: return "It needs the CPU's Nana, who sits this out.";
        case CC_CLEARED: return "The game turns this off before it can hit.";
        case CC_FOLLOWS: return "It only comes out once the spark has hit you.";
        case CC_FRONT: return "The front of the egg always hits you first.";
        case CC_NOT_YET:
            if (hit->state == ASID_APPEALR) return "Not ready yet: his taunt comes later.";
            if (hit->kind == CC_CODED) return "Not ready yet: the yo-yo needs its own spacing.";
            if (hit->state && hit->state < FIRST_SPECIAL) return "Not ready yet: getup and ledge attacks come later.";
            return "Not ready yet.";
    }
    switch (Spacing(index)) {
        case CC_NO_REACH: return "It can't reach your crouch.";
        case CC_BEHIND: return "Another part of the move always hits you first.";
        case CC_AGAIN: return "The move hits you again after this one.";
    }
    if (!Fits(index)) return "This stage is too small for it.";
    return "A: practice this hit. B: back.";
}
static void UpdateTable(void) {
    static const GXColor gray = {128, 128, 128, 255};
    int count = listed_count;
    for (int row = 0; row < MENU_MAXOPTION; ++row) {
        int shown = table.scroll + row < count, index = shown ? listed[table.scroll + row] : 0;
        char value[COLUMNS][12] = {"", "", ""};
        const GXColor *color = shown && Ready(index) ? index == setup.pick ? &OSD_Green : &OSD_White : &gray;
        if (shown) {
            PercentText(value[COLUMN_GOOD], CC_LastStanding(&limits[index], 0));
            PercentText(value[COLUMN_BAD], CC_LastStanding(&limits[index], 1));
            PercentText(value[COLUMN_KNOCKDOWN], CC_LastKnockdown(&limits[index]));
        }
        Text_SetText(table.names, row, "%s", shown ? Hit(index)->name : "");
        Text_SetColor(table.names, row, (GXColor *)color);
        for (int i = 0; i < COLUMNS; ++i) {
            Text_SetText(table.values[i], row, value[i]);
            Text_SetColor(table.values[i], row, (GXColor *)color);
        }
    }
    Text_SetText(table.desc, 0, "%s", WhyNot(listed[table.scroll + table.cursor]));
    table.highlight->trans.Y = table.cursor * MENUHIGHLIGHT_YOFFSET;
    // Everyone has more hits than rows. The bar grows and moves down, hence the minus.
    float length = (float)MENU_MAXOPTION / count * MENUSCROLL_MAXLENGTH;
    table.scroll_top->trans.Y = -(MENUSCROLL_MAXLENGTH - length) * table.scroll / (count - MENU_MAXOPTION);
    table.scroll_bot->trans.Y = -length;
    JOBJ_SetMtxDirtySub(table.gobj->hsd_object);
}
static void MoveCursor(int by) {
    int index = table.scroll + table.cursor + by;
    if (index < 0) index = 0;
    if (index >= listed_count) index = listed_count - 1;
    // Keep a couple of rows past the cursor in view, like the pause menu.
    int most = listed_count - MENU_MAXOPTION, scroll = table.scroll;
    if (index - scroll < MENU_SCROLLOFF) scroll = index - MENU_SCROLLOFF;
    if (index - scroll >= MENU_MAXOPTION - MENU_SCROLLOFF) scroll = index - MENU_MAXOPTION + MENU_SCROLLOFF + 1;
    table.scroll = scroll < 0 ? 0 : scroll > most ? most : scroll;
    table.cursor = index - table.scroll;
}
static Text *TableText(MenuData *menu, float aspect, int centered) {
    Text *text = Text_CreateText(2, menu->canvas_menu);
    text->kerning = text->use_aspect = 1;
    text->align = centered;
    text->aspect.X = aspect;
    text->viewport_scale.X = text->viewport_scale.Y = MENU_CANVASSCALE;
    return text;
}
static void CloseMoves(GOBJ *gobj) {
    MenuData *menu = event_vars->menu_gobj->userdata;
    Text_Destroy(table.title);
    Text_Destroy(table.names);
    for (int i = 0; i < COLUMNS; ++i) Text_Destroy(table.values[i]);
    Text_Destroy(table.desc);
    GObj_Destroy(gobj);
    memset(&table, 0, sizeof(table));
    menu->custom_gobj = 0;
    menu->custom_gobj_think = 0;
    menu->custom_gobj_destroy = 0;
}
static int ThinkMoves(GOBJ *gobj) {
    MenuData *menu = event_vars->menu_gobj->userdata;
    HSD_Pad *pad = PadGetMaster(menu->controller_index);
    int at = table.scroll + table.cursor, index = listed[at], by = 0;
    if ((pad->held & HSD_TRIGGER_R || pad->triggerRight >= ANALOG_TRIGGER_THRESHOLD) && pad->repeat_timer > MENU_RAPID_R)
        pad->repeat_timer = MENU_RAPID_R; // Faster, like the pause menu.
    if (pad->repeat & (HSD_BUTTON_DOWN | HSD_BUTTON_DPAD_DOWN)) by = 1;
    else if (pad->repeat & (HSD_BUTTON_UP | HSD_BUTTON_DPAD_UP)) by = -1;
    else if (pad->repeat & (HSD_BUTTON_RIGHT | HSD_BUTTON_DPAD_RIGHT)) by = MENU_MAXOPTION;
    else if (pad->repeat & (HSD_BUTTON_LEFT | HSD_BUTTON_DPAD_LEFT)) by = -MENU_MAXOPTION;
    if (by) {
        MoveCursor(by);
        if (table.scroll + table.cursor == at) return 1;
        SFX_PlayCommon(2);
        UpdateTable();
    }
    else if (pad->down & HSD_BUTTON_B) {
        SFX_PlayCommon(0);
        CloseMoves(gobj);
    }
    else if (pad->down & HSD_BUTTON_A) {
        if (!Ready(index)) {
            SFX_PlayCommon(4);
            return 1;
        }
        SFX_PlayCommon(1);
        TM_SetSetting(TM_SETTING_CROUCH_CANCEL, TM_CC_CPU, setup.cpu_kind);
        TM_SetSetting(TM_SETTING_CROUCH_CANCEL, TM_CC_HIT, index);
        UsePick(index);
        setup.offset = 0;
        setup.changed = 1;
        CloseMoves(gobj);
    }
    return 1;
}
static void OpenMoves(GOBJ *menu_gobj) {
    static const char *const help[] = {
        "Good DI and Bad DI: the last percent it leaves you standing at.",
        "Knockdown: the last percent it only knocks you down at.",
        "Left/Right: a page at a time. Hold R: scroll faster.",
    };
    MenuData *menu = menu_gobj->userdata;
    evMenu *assets = event_vars->menu_assets;
    JOBJ *corners[4];
    if (setup.cpu_kind < 0) return;
    // The pause menu's own panel, highlight and scroll bar (EventMenu_CreateModel).
    GOBJ *gobj = table.gobj = GObj_Create(0, 0, 0);
    JOBJ *panel = JOBJ_LoadJoint(assets->menu);
    GObj_AddObject(gobj, 3, panel);
    GObj_AddGXLink(gobj, GXLink_Common, GXLINK_MENUMODEL, GXPRI_MENUMODEL);
    JOBJ *highlight = table.highlight = JOBJ_LoadJoint(assets->popup);
    JOBJ_AddChild(panel, highlight);
    DOBJ_SetFlags(highlight->dobj, DOBJ_HIDDEN); // Its outline.
    JOBJ_GetChild(highlight, corners, 2, 3, 4, 5, -1);
    for (int i = 0; i < 4; ++i) {
        corners[i]->trans.X = MENUHIGHLIGHT_X + (i & 1 ? .5f : -.5f) * MENUHIGHLIGHT_WIDTH;
        corners[i]->trans.Y = MENUHIGHLIGHT_Y + (i & 2 ? -.5f : .5f) * MENUHIGHLIGHT_HEIGHT;
    }
    highlight->dobj->next->mobj->mat->alpha = .4f;
    highlight->dobj->next->mobj->mat->diffuse = (GXColor)MENUHIGHLIGHT_COLOR;
    JOBJ *bar = JOBJ_LoadJoint(assets->scroll);
    JOBJ_AddChild(panel, bar);
    JOBJ_GetChild(bar, corners, 2, 3, -1);
    table.scroll_top = corners[0];
    table.scroll_bot = corners[1];
    bar->scale.X = MENUSCROLL_SCALE;
    bar->scale.Y = MENUSCROLL_SCALEY;
    bar->trans.X = MENUSCROLL_X;
    bar->trans.Y = MENUSCROLL_Y;
    bar->dobj->next->mobj->mat->alpha = .6f;
    bar->dobj->next->mobj->mat->diffuse = (GXColor)MENUSCROLL_COLOR;

    table.title = TableText(menu, MENU_TITLEASPECT, 0);
    Text_AddSubtext(table.title, MENU_TITLEXPOS, MENU_TITLEYPOS, "%s's Hits vs %s", FighterName(1), FighterName(0));
    Text_SetScale(table.title, 0, MENU_TITLESCALE, MENU_TITLESCALE);
    table.names = TableText(menu, TABLE_NAME_ASPECT, 0);
    for (int row = 0; row < MENU_MAXOPTION; ++row)
        Text_AddSubtext(table.names, MENU_OPTIONNAMEXPOS, MENU_OPTIONNAMEYPOS + row * MENU_TEXTYOFFSET, "");
    for (int i = 0; i < COLUMNS; ++i) {
        table.values[i] = TableText(menu, TABLE_VALUE_ASPECT, 1);
        for (int row = 0; row < MENU_MAXOPTION; ++row)
            Text_AddSubtext(table.values[i], column_x[i], MENU_OPTIONVALYPOS + row * MENU_TEXTYOFFSET, "");
        Text_AddSubtext(table.values[i], column_x[i], TABLE_HEADER_Y, (char *)column_names[i]);
        Text_SetScale(table.values[i], MENU_MAXOPTION, .8f, .8f);
        Text_SetColor(table.values[i], MENU_MAXOPTION, (GXColor *)&OSD_Yellow);
    }
    table.desc = TableText(menu, MENU_DESCTXTASPECT, 0);
    table.desc->trans.X = MENU_DESCXPOS;
    table.desc->trans.Y = MENU_DESCYPOS;
    Text_AddSubtext(table.desc, 0, 0, "");
    for (unsigned i = 0; i < countof(help); ++i)
        Text_AddSubtext(table.desc, 0, (i + 1) * MENU_DESCYOFFSET, (char *)help[i]);

    int at = 0;
    while (at < listed_count - 1 && listed[at] != setup.pick) ++at;
    MoveCursor(at);
    UpdateTable();
    menu->custom_gobj = gobj;
    menu->custom_gobj_think = ThinkMoves;
    menu->custom_gobj_destroy = CloseMoves;
    menu->hide_menu = 1;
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
        int percent = Percent() + (repeat & HSD_BUTTON_DPAD_UP ? 1 : -1);
        if (percent >= 0 && percent <= MOST_PERCENT) setup.offset = percent - StartPercent();
    }
    else return 0;
    StartOver();
    KeepDPadHeld(you);
    return 1;
}

void Event_Init(GOBJ *gobj) {
    setup.hmn_kind = setup.cpu_kind = -1;
    setup.side = -1;
    setup.offset = 0;
    memset(&result, 0, sizeof(result));
    memset(&attempt, 0, sizeof(attempt));
    Menu_Main.cursor = Menu_Main.scroll = 0;
    MatchSwap_Init();
    Options_Main[OPT_PERCENT].val = Options_Main[OPT_PERCENT].val_prev =
        TM_GetSetting(TM_SETTING_CROUCH_CANCEL, TM_CC_PERCENT);
    CreateHUD(gobj);
    stc_match->end_kind = MATCHENDKIND_NONE;
}
static void Step(void) {
    GOBJ *hmn = Fighter_GetGObj(0), *cpu = Fighter_GetGObj(1);
    if (!hmn || !cpu) return;
    FighterData *you = hmn->userdata, *ft = cpu->userdata;
    // Fresh moves: every attempt does the table's damage.
    for (int i = 0; i < 2; ++i) memset(Fighter_GetStaleMoveTable(i), 0, 0x2C);
    if (event_vars->game_timer == 1 || setup.changed || you->flags.dead || ft->flags.dead) {
        StartOver();
        return;
    }
    if (ReadDPad(you)) return;
    ++attempt.now;
    BenchFollower();
    CountFrames(ft);
    switch (attempt.phase) {
        case PHASE_WAIT: Wait(you, cpu); break;
        case PHASE_ATTACK: Watch(you, ft); break;
        case PHASE_DONE:
            WatchHit(you);
            WatchLead(you);
            WatchAct(you);
            if (--attempt.timer <= 0) {
                Place();
                return;
            }
            break;
    }
    HoldHitboxes(ft);
    SetCPUInputs(ft);
    // They don't push each other off the spot until the hit lands.
    if (attempt.phase != PHASE_DONE && !attempt.hit) you->flags.nudge_disable = ft->flags.nudge_disable = 1;
}
void Event_Think(GOBJ *event) {
    int paused = Pause_CheckStatus(1) == 2;
    if (!paused) Step();
    UpdateHUD(paused);
}
