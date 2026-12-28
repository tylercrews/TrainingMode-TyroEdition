/* Edge Cancel Training: land close enough to an edge that you slide off it,
 * which skips the rest of the landing lag. The Edge Cancel Overlay
 * (edge_cancel_overlay.h) shows how close that is at the speed you're going, and
 * the text how close you were.
 * docs/EDGE-CANCEL-TRAINING.md, and notes/EDGE-CANCELS.md for the game's rules. */
#include "../MexTK/mex.h"
#include "events.h"
#include "stage_points.h"
#include "match_swap.h"
#include "laser_lines.h"
#include "edge_cancel_overlay.h"
#include "event_osds.h"
#include "goal_marker.h"

#define NEAR 25.f         // Free Play says nothing about a landing farther from the edge than this,
#define NEAR_EMPTY 5.f    // or an empty one this far short.
#define FELL_FRAMES 3     // The main stage can land you again right after you slide off it: that isn't a new landing.
#define START_BACK 32.f   // Reset mode starts you this far from the edge,
#define START_IN 4.f      // but at least this far onto the platform.
#define RESET_FRAMES 50   // The result stays this long before the next one,
#define LEDGE_FRAMES 100  // or this long after a landing by the ledge, so you can go for it.
#define PAST_MOST 40.f    // Farther past the edge than this, you weren't going for it.

#define DPAD_BUTTONS (HSD_BUTTON_DPAD_LEFT | HSD_BUTTON_DPAD_RIGHT | HSD_BUTTON_DPAD_DOWN | HSD_BUTTON_DPAD_UP)

// The main stage is the first, and the rest are platforms.
static EdgeFloor floors[EDGE_FLOORS];
static int floor_count;

// Where a floor is. No legal stage has two in the same place.
enum { PLACE_MAIN, PLACE_LEFT, PLACE_TOP, PLACE_RIGHT };
enum { AERIALS = EDGE_AERIALS, WAVELAND = EDGE_WAVELAND, EMPTY };
static struct {
    int place, side;  // Reset mode's edge: a PLACE_*, and 1 for its right one or -1.
    int floor;        // Which of the floors that is now.
    int move;         // The overlay's: an aerial or an air dodge.
    int made, tries;
    int changed;      // The mode did, so start over.
} setup;

static struct {
    int done, timer;
    int air;          // Your frames in the air, or 0.
    float height, top; // How high your feet were last frame, and the highest since you left the ground.
    // The landing being watched:
    int landing;      // Its state, or 0.
    int frame, lag;   // Frames since the one you landed on, and how many it lasts.
    int floor, side, move, canceled;
    float distance, reach, speed;
    // Since the last landing by a main stage ledge:
    int to_ledge;     // Frames, or 0.
} attempt;

enum { NOTHING, SLID_OFF, TEETERED, SHORT, NOT_MOVING, WENT_PAST, WRONG_EDGE };
static struct {
    int kind;
    int saved, most;  // Frames.
    int early;        // How many frames too soon you landed, going that fast.
    int aerial, canceled;
    float distance, reach, past;
    int ledge;        // How many frames after the landing you grabbed the ledge, or 0.
} result;

static int restarting;

// Menu -----------------------------------------------------------------------

static void Detach(void) { restarting = 1; }
static void MatchSwap_BeforeRestart(void) { Detach(); }
static void Exit(GOBJ *menu) {
    Detach();
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}
static void ChangeMode(GOBJ *menu, int value);
static void ChangeTarget(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_EDGE_CANCEL, TM_EC_TARGET, value);
    setup.changed = 1;
}

static EventOption Options_Help[] = {
    {
        .kind = OPTKIND_INFO,
        .name = "Edge Canceling",
        .desc = {"Land on the dots by an edge, moving toward the",
                 "edge. You slide off, and can act on the next frame",
                 "instead of waiting out the landing lag. Every aerial,",
                 "waveland and empty landing can do it."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Facing the Edge",
        .desc = {"Facing away from the edge, you always slide off.",
                 "Facing it, hold all the way toward it, or you teeter.",
                 "A teeter ends the lag on the same frame, but you",
                 "stop on the edge. The arrow is up while you face it."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "L-Canceling",
        .desc = {"It never hurts. The edge cancel works either way, and",
                 "you'll want it for when you miss the edge. Press it",
                 "before you land: L after you've slid off is an air",
                 "dodge. The dots go by the L-canceled lag."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "The Dots",
        .desc = {"Land on any of the big ones. Your speed decides how",
                 "far they go, and they're only there going toward",
                 "the edge. Cyan saves the most frames, then green,",
                 "then yellow. Small ones: your top drift speed."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Teeter to the Ledge",
        .desc = {"From a teeter on the main stage: tap back to turn",
                 "around, jump right away, then air dodge out and a",
                 "little down. You fall facing the stage, so fast fall",
                 "to the ledge. That takes 9 to 15 frames at best."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "D-Pad",
        .desc = {"In Reset mode:",
                 "D-pad left/right: the next edge that way.",
                 "D-pad up/down: the same edge again."},
    },
};
static EventMenu Menu_Help = {
    .name = "Edge Cancel Training Help",
    .option_num = countof(Options_Help),
    .options = Options_Help,
};

static const char *mode_names[] = {"Reset", "Free Play"};
static const char *target_names[TM_EC_TARGET_COUNT] = {
    "Main Stage, Left", "Left Platform, Left", "Left Platform, Right", "Top Platform, Left", "Top Platform, Right",
    "Right Platform, Left", "Right Platform, Right", "Main Stage, Right", "Random",
};
enum { OPT_SWAP, OPT_MODE, OPT_TARGET, OPT_HELP, OPT_EXIT, OPT_COUNT };
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_MENU,
        .name = "Change Character/Stage",
        .desc = {"Pick your character and a legal stage, then restart",
                 "once with both."},
        .menu = &MatchSwap_Menu,
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Mode",
        .value_num = countof(mode_names),
        .values = mode_names,
        .OnChange = ChangeMode,
        .desc = {"Reset: you go for the target edge, and get put back",
                 "after each try.",
                 "Free Play: go anywhere, and every edge counts.",
                 "This setting is saved."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Target Edge",
        .value_num = TM_EC_TARGET_COUNT,
        .values = target_names,
        .OnChange = ChangeTarget,
        .desc = {"The edge with the gold ! in Reset mode. You get the",
                 "same one every time. Random: another one each time",
                 "you make it. A stage without that platform uses the",
                 "main stage. This setting is saved."},
    },
    {
        .kind = OPTKIND_MENU,
        .name = "Help",
        .desc = {"How edge canceling works, L-canceling, the dots, and how",
                 "to get to the ledge from a teeter."},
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
    .name = "Edge Cancel Training",
    .option_num = OPT_COUNT,
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;

static void ChangeMode(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_EDGE_CANCEL, TM_EC_MODE, value);
    Options_Main[OPT_TARGET].disable = value != TM_EC_RESET;
    setup.changed = 1;
}
static int Resets(void) { return Options_Main[OPT_MODE].val == TM_EC_RESET; }

// The edges ------------------------------------------------------------------

/* The one you're standing on, or -1. */
static int FloorUnder(FighterData *ft) {
    float y;
    for (int i = floor_count - 1; i >= 0; --i)
        if (ft->phys.pos.X >= floors[i].left - 1 && ft->phys.pos.X <= floors[i].right + 1 &&
            EdgeFloor_Height(&floors[i], fclamp(ft->phys.pos.X, floors[i].left, floors[i].right), &y) &&
            fabs(y - ft->phys.pos.Y) < 1) return i;
    return -1;
}

static int PlaceOf(int i) {
    if (!i) return PLACE_MAIN;
    float middle = (floors[i].left + floors[i].right) / 2;
    return middle < -10 ? PLACE_LEFT : middle > 10 ? PLACE_RIGHT : PLACE_TOP;
}
/* The floor in a place, or the main stage without one: Final Destination has no
 * platforms, and Fountain's sink. */
static int FloorAt(int place) {
    for (int i = floor_count - 1; i > 0; --i)
        if (PlaceOf(i) == place) return i;
    return 0;
}
// TMEdgeCancelTarget's, from left to right.
static const struct { s8 place, side; } targets[TM_EC_RANDOM] = {
    {PLACE_MAIN, -1}, {PLACE_LEFT, -1}, {PLACE_LEFT, 1}, {PLACE_TOP, -1}, {PLACE_TOP, 1}, {PLACE_RIGHT, -1}, {PLACE_RIGHT, 1}, {PLACE_MAIN, 1},
};
static int IsRandom(void) { return Options_Main[OPT_TARGET].val == TM_EC_RANDOM; }

// The landing ----------------------------------------------------------------

static int IsAerialLanding(int state) { return state >= ASID_LANDINGAIRN && state <= ASID_LANDINGAIRLW; }
static int IsLanding(int state) { return IsAerialLanding(state) || state == ASID_LANDING || state == ASID_LANDINGFALLSPECIAL; }

/* The landing you're in. LandingFallSpecial plays at whatever speed gets its
 * lag out of its animation, so a helpless fall's comes back out of that. */
static int LandingLag(FighterData *ft, int *canceled) {
    *canceled = 0;
    if (IsAerialLanding(ft->state_id)) {
        *canceled = (u8)ft->input.timer_trigger_any_ignore_hitlag < (*stc_ftcommon)->lcancel_input_window;
        return EdgeOverlay_AerialLag(ft, ft->state_id - ASID_LANDINGAIRN, *canceled);
    }
    if (ft->state_id == ASID_LANDING) return ft->attr.normal_landing_lag;
    return ft->state.rate > 0 ? (int)((ft->anim_length_lookup.landing + .1f) / ft->state.rate + .5f) : EDGE_WAVELAND_LAG;
}

static int Made(void) { return result.kind == SLID_OFF || result.kind == TEETERED; }
static void Finish(int kind) {
    result.kind = kind;
    result.ledge = 0;
    ++setup.tries;
    setup.made += Made();
    attempt.landing = 0;
    if (!Resets()) return;
    attempt.done = 1;
    attempt.timer = Made() && attempt.to_ledge ? LEDGE_FRAMES : RESET_FRAMES;
}
// Not one to talk about, so neither is getting to the ledge after it.
static void Ignore(void) { attempt.landing = attempt.to_ledge = 0; }
static void Land(FighterData *ft) {
    int under = FloorUnder(ft);
    // A wavedash back from the edge is on your way to the ledge.
    if (under < 0 || (!under && attempt.to_ledge && Made() && ft->state_id == ASID_LANDINGFALLSPECIAL)) return;
    const EdgeFloor *floor = &floors[under];
    float x = ft->phys.pos.X, speed = ft->phys.self_vel_ground.X;
    int side = speed > EDGE_MOVING ? 1 : speed < -EDGE_MOVING ? -1 : 0;
    attempt.speed = fabs(speed);
    attempt.side = side ? side : Resets() ? setup.side : x < (floor->left + floor->right) / 2 ? -1 : 1;
    if (!side) attempt.speed = 0;
    attempt.landing = ft->state_id;
    attempt.frame = 0;
    attempt.floor = under;
    attempt.lag = LandingLag(ft, &attempt.canceled);
    attempt.move = IsAerialLanding(ft->state_id) ? ft->state_id - ASID_LANDINGAIRN : ft->state_id == ASID_LANDING ? EMPTY : WAVELAND;
    attempt.distance = attempt.side * (EdgeFloor_Edge(floor, attempt.side) - x);
    if (attempt.distance < 0) attempt.distance = 0;
    attempt.reach = EdgeOverlay_Reach(ft, attempt.speed, attempt.lag, EdgeFloor_Level(floor, attempt.side));
    attempt.to_ledge = !under && attempt.distance < NEAR;
}
/* Whether a landing that stood its lag out is one to talk about. */
static int WasTry(void) {
    if (attempt.move == EMPTY) return !Resets() && attempt.speed && attempt.distance - attempt.reach < NEAR_EMPTY;
    return Resets() || attempt.distance < NEAR;
}
static void WatchLanding(FighterData *ft) {
    int off = ft->state_id == ASID_FALL, teeter = ft->state_id == ASID_OTTOTTO;
    ++attempt.frame;
    int saved = attempt.lag - 1 - attempt.frame;
    if (saved > 0 && ft->state_id == attempt.landing) return;
    if (saved <= 0 || !(off || teeter)) {
        off = teeter = 0;
        if (!WasTry()) {
            Ignore();
            return;
        }
    }
    int wrong = Resets() && (attempt.floor != setup.floor || attempt.side != setup.side);
    // Landing somewhere else on your way there isn't a try.
    if (wrong && !off && !teeter) {
        Ignore();
        return;
    }
    result.saved = saved;
    result.most = attempt.lag - 2;
    result.aerial = attempt.move < AERIALS;
    result.canceled = attempt.canceled;
    result.distance = attempt.distance;
    result.reach = attempt.reach;
    float gap = attempt.distance - attempt.reach;
    result.early = attempt.speed && gap > 0 ? (int)(gap / attempt.speed) + 1 : 0;
    Finish(wrong ? WRONG_EDGE : off ? SLID_OFF : teeter ? TEETERED : attempt.speed ? SHORT : NOT_MOVING);
}
/* In Reset mode, coming down past the edge is a miss. Going off it without
 * having jumped isn't, since that's a way under the platform. */
static void WatchPast(FighterData *ft) {
    const EdgeFloor *floor = &floors[setup.floor];
    float edge = EdgeFloor_Edge(floor, setup.side), past = setup.side * (ft->phys.pos.X - edge), y;
    if (!Resets() || !EdgeFloor_Height(floor, edge - setup.side * .05f, &y)) return;
    if (attempt.height < y || ft->phys.pos.Y >= y || attempt.top < y + 1 || past <= 0 || past > PAST_MOST) return;
    result.past = past;
    Finish(WENT_PAST);
}
static void WatchLedge(FighterData *ft) {
    if (!attempt.to_ledge) return;
    if (ft->state_id == ASID_CLIFFCATCH) {
        if (result.kind) result.ledge = attempt.to_ledge;
        attempt.to_ledge = 0;
        if (attempt.done) attempt.timer = RESET_FRAMES;
    }
    else if (++attempt.to_ledge > LEDGE_FRAMES) attempt.to_ledge = 0;
}

// Your place -----------------------------------------------------------------

// Rebirth also clears a KO.
static void Revive(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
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
static void SetEdge(int target) {
    setup.place = targets[target].place;
    setup.side = targets[target].side;
    setup.floor = FloorAt(setup.place);
}
/* Another edge than the last, out of every floor's two. */
static void PickEdge(void) {
    int count = 2 * floor_count, last = 2 * setup.floor + (setup.side > 0);
    int pick = last < count ? (last + 1 + HSD_Randi(count - 1)) % count : HSD_Randi(count);
    setup.floor = pick / 2;
    setup.place = PlaceOf(setup.floor);
    setup.side = pick % 2 ? 1 : -1;
}
/* The next one that way that this stage has, around to the other end after the
 * last. That's the new Target Edge. */
static void StepTarget(int by) {
    EventOption *option = &Options_Main[OPT_TARGET];
    int target = option->val;
    do target = (target + by + TM_EC_RANDOM) % TM_EC_RANDOM;
    while (targets[target].place != PLACE_MAIN && !FloorAt(targets[target].place));
    option->val = option->val_prev = target;
    TM_SetSetting(TM_SETTING_EDGE_CANCEL, TM_EC_TARGET, target);
    SetEdge(target);
}
/* On the edge's own floor, facing it, with room to jump. */
static void Place(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    memset(&attempt, 0, sizeof(attempt));
    const EdgeFloor *floor = &floors[setup.floor];
    float back = fmin(START_BACK, floor->right - floor->left - START_IN);
    Vec3 ground = {EdgeFloor_Edge(floor, setup.side) - setup.side * back, 0, 0};
    int line = floor->line;
    if (line < 0) GroundPoint(ground.X, &ground, &line);
    else EdgeFloor_Height(floor, ground.X, &ground.Y);
    Revive(fighter);
    GroundAt(fighter, ground, line);
    ft->facing_direction = ft->facing_direction_prev = setup.side;
    Fighter_EnterWait(fighter);
    SnapCamera(fighter);
    Match_CorrectCamera();
}
// The same edge again, or with Random, a new one once you've made it.
static void Next(GOBJ *fighter) {
    if (attempt.done && Made() && IsRandom()) PickEdge();
    Place(fighter);
}
static void StartOver(GOBJ *fighter) {
    memset(&result, 0, sizeof(result));
    memset(&attempt, 0, sizeof(attempt));
    setup.made = setup.tries = setup.changed = 0;
    if (!Resets()) return;
    if (IsRandom()) PickEdge();
    else SetEdge(Options_Main[OPT_TARGET].val);
    Place(fighter);
}
// About to be KO'd.
static int Gone(FighterData *ft) {
    float x = ft->phys.pos.X + 2 * ft->phys.self_vel.X, y = ft->phys.pos.Y + 2 * ft->phys.self_vel.Y;
    return y < Stage_GetBlastzoneBottom() || x < Stage_GetBlastzoneLeft() || x > Stage_GetBlastzoneRight();
}

// The overlay ----------------------------------------------------------------

#define ARROW_UP 4.f      // How far over the edge's floor the arrow is,
#define ARROW_START 3.f   // and past the edge.
#define ARROW_SHAFT 5.f
#define ARROW_HEAD 4.5f
#define ARROW_HALF 1.f
#define ARROW_HEAD_HALF 2.8f
#define MARKER_OUTLINE .5f
static const GXColor Marker_Gold = {255, 225, 65, 255}, Arrow_Color = {255, 240, 0, 255}, Marker_Black = {0, 0, 0, 255};

/* A shaft, then a head whose last two corners are the tip. */
static void AddArrow(Vec2 at, int side, float outline, GXColor color) {
    float x = at.X + side * ARROW_START, y = at.Y + ARROW_UP, half = ARROW_HALF + outline, head = ARROW_HEAD_HALF + 1.6f * outline;
    float neck = x + side * (ARROW_SHAFT - outline), tip = x + side * (ARROW_SHAFT + ARROW_HEAD + 1.6f * outline);
    GFX_AddVtx(x - side * outline, y - half, 0, color);
    GFX_AddVtx(neck + side * 2 * outline, y - half, 0, color);
    GFX_AddVtx(neck + side * 2 * outline, y + half, 0, color);
    GFX_AddVtx(x - side * outline, y + half, 0, color);
    GFX_AddVtx(neck, y - head, 0, color);
    GFX_AddVtx(tip, y, 0, color);
    GFX_AddVtx(tip, y, 0, color);
    GFX_AddVtx(neck, y + head, 0, color);
}
static int Over(const FighterData *ft, const EdgeFloor *floor, float y) {
    return ft->phys.pos.X > floor->left && ft->phys.pos.X < floor->right && ft->phys.pos.Y > y - 1;
}
/* Behind the fighters and items (LINES_GX_LINK, in laser_lines.h). Free Play has
 * every edge, and Reset mode the one to land by, with a gold ! over it. In the
 * air and facing that edge, or one of a floor you're over, an arrow says to hold
 * that way, or you'd teeter. */
static void DrawOverlay(GOBJ *gobj, int pass) {
    GOBJ *you = Fighter_GetGObj(0);
    if (pass != LINES_GX_PASS || !you || restarting) return;
    FighterData *ft = you->userdata;
    if (ft->flags.dead) return;
    for (int i = 0; i < floor_count; ++i)
        for (int side = -1; side <= 1; side += 2) {
            if (Resets() && (i != setup.floor || side != setup.side)) continue;
            Vec2 edge = {EdgeFloor_Edge(&floors[i], side), 0};
            EdgeOverlay_Draw(ft, &floors[i], side, setup.move);
            if (!EdgeFloor_Height(&floors[i], edge.X - side * .01f, &edge.Y)) continue;
            int arrow = ft->phys.air_state && ft->facing_direction == side && (Resets() || Over(ft, &floors[i], edge.Y));
            if (!arrow && !Resets()) continue;
            event_vars->GFX_Start(BANG_VERTICES * 2 * (arrow + Resets()), (GFX_Params) { .shape = GX_QUADS, .no_depth = true });
            if (Resets()) {
                GoalMarker_Add(edge, MARKER_OUTLINE, Marker_Black);
                GoalMarker_Add(edge, 0, Marker_Gold);
            }
            if (!arrow) continue;
            AddArrow(edge, side, MARKER_OUTLINE, Marker_Black);
            AddArrow(edge, side, 0, Arrow_Color);
        }
}

// HUD ------------------------------------------------------------------------

// To the nearest tenth, but a miss is never 0.0.
static const char *Tenths(float value, int least) {
    static char text[4][12];
    static int used;
    int tenths = value * 10 + .5f;
    char *out = text[used = (used + 1) % countof(text)];
    if (tenths < least) tenths = least;
    sprintf(out, "%d.%d", tenths / 10, tenths % 10);
    return out;
}
/* Which way it ended, and why it didn't make it. */
static void ResultOSD(void) {
    const char *name = "Edge Cancel";
    const GXColor *made = OSD_MadeColor(result.most - result.saved);
    char note[24];
    *note = 0;
    switch (result.kind) {
        case SLID_OFF: EventOSD_Set(0, name, made, "Slid Off", ""); return;
        case TEETERED: EventOSD_Set(0, name, made, "Teetered", "Hold Toward It"); return;
        case SHORT:
            if (result.aerial && !result.canceled) sprintf(note, "No L-Cancel");
            else sprintf(note, "%df Early", result.early > 0 ? result.early : 1);
            EventOSD_Set(0, name, &OSD_Red, "Too Far", note);
            return;
        case NOT_MOVING: EventOSD_Set(0, name, &OSD_Red, "Not Moving", ""); return;
        case WENT_PAST: EventOSD_Set(0, name, &OSD_Red, "Past Edge", ""); return;
        case WRONG_EDGE: EventOSD_Set(0, name, &OSD_Red, "Wrong Edge", ""); return;
    }
    EventOSD_Clear(0, name);
}
/* The lag you skipped, out of all there was. */
static void SavedOSD(void) {
    const char *name = "Saved";
    char value[16], note[16];
    if (!result.kind || result.kind == WENT_PAST) {
        EventOSD_Clear(1, name);
        return;
    }
    int made = Made() || result.kind == WRONG_EDGE;
    sprintf(value, "%df", made ? result.saved : 0);
    sprintf(note, "of %df", result.most);
    EventOSD_Set(1, name, made ? OSD_MadeColor(result.most - result.saved) : &OSD_Red, value, note);
}
/* How far from the edge you landed, and how far you could have. */
static void DistanceOSD(void) {
    const char *name = "Distance";
    char note[16];
    if (!result.kind) EventOSD_Clear(2, name);
    else if (result.kind == WENT_PAST) EventOSD_Set(2, name, &OSD_White, Tenths(result.past, 1), "Past");
    else {
        sprintf(note, "Max %s", Tenths(result.reach, 0));
        EventOSD_Set(2, name, &OSD_White, Tenths(result.distance, 0), note);
    }
}
static void UpdateHUD(FighterData *you, int hidden) {
    static const char *const moves[] = {"Neutral Air", "Forward Air", "Back Air", "Up Air", "Down Air", "Waveland"};
    static const char *const places[] = {"Main Stage", "Left Platform", "Top Platform", "Right Platform"};
    char edge[40], line[40];
    EventOSDs_Hide(hidden);
    if (hidden) return;
    if (Resets()) sprintf(edge, "%s, %s Edge", places[PlaceOf(setup.floor)], setup.side < 0 ? "Left" : "Right");
    else sprintf(edge, "Free Play");
    sprintf(line, "Dots: %s", moves[setup.move]);
    EventOSDs_Header(edge, line);
    ResultOSD();
    SavedOSD();
    DistanceOSD();
}
static void DrawPanel(GOBJ *gobj, int pass) {
    static const char *labels[] = {"L-Cancel", "Ledge", "Made"};
    static char info[countof(labels)][16];
    static const char *shown[countof(labels)] = {info[0], info[1], info[2]};
    if (pass != 2 || !result.kind || Pause_CheckStatus(1) == 2) return;
    sprintf(info[0], "%s", result.kind == WENT_PAST || !result.aerial ? "-" : result.canceled ? "Yes" : "No");
    if (result.ledge) sprintf(info[1], "%df", result.ledge);
    else sprintf(info[1], "-");
    sprintf(info[2], "%d/%d", setup.made, setup.tries);
    event_vars->HUD_DrawInfoPanel(labels, shown, countof(labels));
}
static void CreateHUD(GOBJ *gobj) {
    EventOSDs_Create(3);
    GObj_AddGXLink(gobj, DrawPanel, GXLINK_HUD, 80);
    GObj_AddGXLink(GObj_Create(0, 7, 0), DrawOverlay, LINES_GX_LINK, 255);
}

// The event ------------------------------------------------------------------

/* Moving you clears your buttons, so a held D-pad would taunt next frame. */
static void KeepDPadHeld(FighterData *ft) {
    int dpad = PadGetEngine(ft->pad_index)->held & DPAD_BUTTONS;
    ft->input.held |= dpad;
    ft->input.x664 |= dpad;
}
static int ReadDPad(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    int down = PadGetEngine(ft->pad_index)->down & DPAD_BUTTONS, sideways = down & (HSD_BUTTON_DPAD_LEFT | HSD_BUTTON_DPAD_RIGHT);
    if (!Resets() || !down) return 0;
    if (sideways && IsRandom()) PickEdge();
    else if (sideways) StepTarget(down & HSD_BUTTON_DPAD_RIGHT ? 1 : -1);
    Place(fighter);
    KeepDPadHeld(ft);
    return 1;
}

void Event_Init(GOBJ *gobj) {
    memset(&setup, 0, sizeof(setup));
    memset(&attempt, 0, sizeof(attempt));
    memset(&result, 0, sizeof(result));
    setup.side = 1;
    restarting = floor_count = 0;
    Menu_Main.cursor = Menu_Main.scroll = Menu_Help.cursor = Menu_Help.scroll = 0;
    Options_Main[OPT_MODE].val = Options_Main[OPT_MODE].val_prev = TM_GetSetting(TM_SETTING_EDGE_CANCEL, TM_EC_MODE);
    Options_Main[OPT_TARGET].val = Options_Main[OPT_TARGET].val_prev = TM_GetSetting(TM_SETTING_EDGE_CANCEL, TM_EC_TARGET);
    Options_Main[OPT_TARGET].disable = !Resets();
    MatchSwap_Init();
    // There's no CPU, so its row goes.
    MatchSwap_Rows[1].option = &MatchSwap_StageOption;
    MatchSwap_Menu.option_num = 2;
    MatchSwap_Menu.cursor = 0;
    MatchSwap_Menu.name = "Change Character/Stage";
    MatchSwap_Menu.purpose = "Pick your character and a tournament-legal stage, then restart.";
    CreateHUD(gobj);
    stc_match->end_kind = MATCHENDKIND_NONE;
}
static void Step(GOBJ *you) {
    FighterData *ft = you->userdata;
    floor_count = EdgeFloors_Find(floors);
    setup.floor = FloorAt(setup.place); // Fountain's platforms come and go.
    if (event_vars->game_timer == 1 || setup.changed) {
        StartOver(you);
        return;
    }
    if (Resets() && (ft->flags.dead || Gone(ft))) {
        Next(you);
        return;
    }
    if (ReadDPad(you)) return;
    setup.move = EdgeOverlay_Move(ft, setup.move);
    WatchLedge(ft);
    if (attempt.done) {
        if (--attempt.timer <= 0) Next(you);
        return;
    }
    if (attempt.landing) WatchLanding(ft);
    else if (attempt.air >= FELL_FRAMES && !ft->phys.air_state && IsLanding(ft->state_id)) Land(ft);
    else if (attempt.air && ft->phys.air_state) WatchPast(ft);
    if (ft->phys.air_state) {
        ++attempt.air;
        if (attempt.air == 1 || ft->phys.pos.Y > attempt.top) attempt.top = ft->phys.pos.Y;
    }
    else attempt.air = 0;
    attempt.height = ft->phys.pos.Y;
}
void Event_Think(GOBJ *event) {
    GOBJ *you = Fighter_GetGObj(0);
    if (restarting || !you) return;
    int paused = Pause_CheckStatus(1) == 2;
    if (!paused) Step(you);
    UpdateHUD(you->userdata, paused);
}
