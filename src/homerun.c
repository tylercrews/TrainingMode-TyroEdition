/* Home Run Contest Field Play: free play on the Home Run Contest's field, with
 * room to do things one way, over and over. docs/HOME-RUN-FIELD.md */
#include "../MexTK/mex.h"
#include "events.h"
#include "osd_timing.h"
#include "stage_points.h"

enum { SPOT_LEFT, SPOT_CENTER, SPOT_RIGHT };

#define START_X 66.67f     // The contest's 0 line, just past the pillar's overhang.
#define END_INSET 10.f     // How far from the course's end the right spot is.
#define FOLLOWER_GAP 6.f   // Nana starts this far behind Popo.
/* Out of bounds: at the invisible wall past the pillar, or off the course's
 * end, where nothing stops you. The wall holds a fighter off by its ECB. */
#define WALL_REACH 20.f
#define FALL_DEPTH 30.f
#define PAST_END 60.f

/* The field's map GObj, whose first stage variable is its 64 floor pieces, left
 * to right. Each frame (8021D680, priority 4) it adds or drops at most one at
 * each end, for what the camera sees. */
#define FIELD_MAP_GOBJ 10
#define FIELD_PIECES 64
#define PIECE_LENGTH 160.f
#define PIECE_VIEW 2400.f
#define AFTER_STAGE_PRIORITY 5

static int spot;

static void Retry(GOBJ *menu) {
    event_vars->set_powershield_observer(0, 0, 0);
    Memcard_SaveIfChanged();
    stc_match->end_kind = MATCHENDKIND_RETRY;
    stc_match->state = 3;
    Match_EndVS();
}
static void Exit(GOBJ *menu) {
    event_vars->set_powershield_observer(0, 0, 0);
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

static void ChangeDashOSDs(GOBJ *menu, int value);

enum { OPT_DASH_OSDS, OPT_HELP, OPT_RETRY, OPT_EXIT, OPT_COUNT };
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Max Dash Dance OSDs",
        .desc = {"Dash, dash back, then forward again to see how",
                 "long you dashed each way. Forward is cyan at",
                 "your character's longest dash before a run, and",
                 "back at 1f. Defaults Off. This setting is saved."},
        .OnChange = ChangeDashOSDs,
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Help",
        .desc = {"D-pad left: the start of the field, past the pillar.",
                 "D-pad right: the far right end. D-pad down: the center.",
                 "Go off either end and you're back at the last one",
                 "you picked. The timer never stops counting up."},
    },
    {
        .kind = OPTKIND_FUNC,
        .name = "Retry",
        .desc = {"Start over with the timer at 0:00.",
                 "Z while paused does the same."},
        .OnSelect = Retry,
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
    .name = "Home Run Contest Field Play",
    .option_num = OPT_COUNT,
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;

/* Max Dash Dance OSDs (T14): the longest dash forward and the shortest back,
 * the way a dash dance covers ground. Both show as you dash forward again:
 * Dash Forward is how long the dash before last went until you turned back,
 * and Dash Back how long the last one did.
 *
 * They follow the player through TM's timing observer, whose phase 2 comes on
 * each state change (ShiftStates.asm) with the state being left in state_id and
 * its frames in TM.state_frame. A dash back is Dash, one frame of Turn, which
 * turns you around, then Dash the other way (ftCo_Turn_IASA). A dash out of
 * that can dash back on its 1st frame, unlike one from standing (PlCo's 0x44).
 *
 * The longest dash is until it would run. Holding forward, a dash runs on the
 * frame its script sets command variable 0 (ftCo_Dash_IASA), which checks for a
 * dashback first, so that's the last frame you can dash back on. Let go of the
 * stick and the dash coasts on past it, so later is off too, by as much. */
static const u8 longest_dash[FTKIND_ROY + 1] = {
    /* Mario, Fox, Falcon, DK, Kirby, Bowser, Link, Sheik, Ness, Peach, Popo, Nana, Pikachu, Samus */
    10, 11, 15, 15, 12, 13, 12, 7, 13, 15, 13, 13, 13, 8,
    /* Yoshi, Jigglypuff, Mewtwo, Luigi, Marth, Zelda, Young Link, Dr. Mario, Falco, Pichu, G&W, Ganon, Roy */
    13, 12, 18, 10, 15, 15, 12, 10, 11, 13, 8, 15, 15,
};
#define SHORTEST_DASH 1
#define DASH_OSD_OFFSET_X 85 /* Slalom's spots: each OSD's center, either side of the screen's. */
enum { DASH_FORWARD, DASH_BACK, DASH_OSD_COUNT };
static Text *dash_text[DASH_OSD_COUNT];
static struct {
    /* The dash dance in progress. */
    float way;   /* The way forward is, or 0 when you're not in one. */
    int turning; /* In the turn out of a dash, which went `length` frames. */
    int length;
    int forward; /* The last dash forward's frames, or 0 with none yet. */
    /* What the OSDs show, 0 for nothing yet, and how far off each is. */
    int frames[DASH_OSD_COUNT], off[DASH_OSD_COUNT];
} dash;

/* osd_style.c's timing colors, which only eventMenu.dat has, by OSDTimingRank. */
static GXColor dash_colors[] = {{0, 255, 255, 255}, {141, 255, 110, 255}, {255, 240, 0, 255}, {255, 162, 186, 255}};
static GXColor text_white = {255, 255, 255, 255};

/* What's in progress, not what's shown: a restore isn't a state change. */
static void Dash_Clear(void) {
    dash.way = 0;
    dash.turning = dash.forward = 0;
}
static void Dash_Reset(void) { memset(&dash, 0, sizeof(dash)); }
static void ChangeDashOSDs(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_MAX_DASH_DANCE, value);
    Dash_Reset();
}

/* You dashed back out of a dash that went dash.length frames, and face the new way. */
static void Dash_Back(FighterData *ft) {
    int length = dash.length, longest = longest_dash[ft->kind];
    if (ft->facing_direction * dash.way < 0) {
        dash.forward = length;
        return;
    }
    if (length > dash.forward && length >= longest - 2) {
        /* You started with a short dash the other way: this long one is forward. */
        dash.way = -dash.way;
        dash.forward = length;
        return;
    }
    int off = longest - dash.forward;
    dash.frames[DASH_FORWARD] = dash.forward;
    dash.off[DASH_FORWARD] = off < 0 ? -off : off;
    dash.frames[DASH_BACK] = length;
    dash.off[DASH_BACK] = length - SHORTEST_DASH;
}
static void Dash_Timing(FighterData *ft, int phase, int next) {
    GOBJ *you = Fighter_GetGObj(0);
    if (phase != 2 || !Options_Main[OPT_DASH_OSDS].val || !you || ft != you->userdata || ft->kind > FTKIND_ROY) return;
    int turning = dash.turning;
    dash.turning = 0;
    if (ft->state_id == ASID_DASH && next == ASID_TURN && dash.way) {
        dash.turning = 1;
        dash.length = ft->TM.state_frame;
    }
    else if (turning && next == ASID_DASH) Dash_Back(ft);
    else {
        Dash_Clear(); /* Running, standing, a jump: the next dash starts over. */
        if (next == ASID_DASH) dash.way = ft->facing_direction;
    }
}
static void Dash_CreateOSDs(void) {
    int canvas = Text_CreateCanvas(2, 0, 0, 0, 0, GXLINK_HUD, 81, 19);
    for (int i = 0; i < DASH_OSD_COUNT; ++i) {
        Text *text = dash_text[i] = Text_CreateText(2, canvas);
        if (!text) continue;
        text->kerning = text->align = 1;
        text->trans = (Vec3){320 + (i ? DASH_OSD_OFFSET_X : -DASH_OSD_OFFSET_X), 100, 0};
        text->viewport_scale.X = text->viewport_scale.Y = 1;
        text->scale.X = text->scale.Y = .45f;
        text->hidden = 1;
        Text_AddSubtext(text, 0, 0, i ? "Dash Back" : "Dash Forward");
        Text_AddSubtext(text, 0, 22, "-");
        Text_AddSubtext(text, 0, 44, "");
        for (int line = 0; line < 3; ++line) Text_SetColor(text, line, &text_white);
    }
}
static void Dash_Show(int hidden) {
    GOBJ *you = Fighter_GetGObj(0);
    int kind = you ? ((FighterData *)you->userdata)->kind : FTKIND_ROY + 1;
    for (int i = 0; i < DASH_OSD_COUNT; ++i) {
        Text *text = dash_text[i];
        if (!text) continue;
        text->hidden = hidden || !Options_Main[OPT_DASH_OSDS].val;
        if (text->hidden) continue;
        if (dash.frames[i]) Text_SetText(text, 1, "%df", dash.frames[i]);
        else Text_SetText(text, 1, "-");
        Text_SetColor(text, 1, dash.frames[i] ? &dash_colors[OSD_TimingRank(OSD_1F_PER_COLOR, dash.off[i])] : &text_white);
        /* The one that depends on your character. */
        if (i == DASH_FORWARD && kind <= FTKIND_ROY) Text_SetText(text, 2, "Max %df", longest_dash[kind]);
    }
}

/* The stage takes the camera off you every frame, since the contest follows the
 * Sandbag. This runs right after it, and before the camera's own update. */
static void FollowPlayer(GOBJ *gobj) {
    GOBJ *you = Fighter_GetGObj(0);
    if (!you) return;
    FighterData *ft = you->userdata;
    if (ft->flags.dead) return;
    ft->camera_subject->kind = 0;
    ft->camera_subject->is_disable = 0;
}

/* The floor around the camera, all at once: one piece a frame, the stage would
 * take seconds to catch up with a D-pad jump, with nothing drawn under you. The
 * range is the stage's own, so it carries on from here. */
static void BuildFloor(void) {
    GOBJ *map = Stage_GetMapGObj(FIELD_MAP_GOBJ);
    if (!map) return;
    GOBJ **pieces = (GOBJ **)((MapData *)map->userdata)->xc4;
    if (!pieces || !pieces[0]) return;
    float length = PIECE_LENGTH * stc_stage->grGroundParam->scale, x = stc_matchcam->x14_current.X;
    int first = (x - PIECE_VIEW) / length - 1, last = 1 + (x + PIECE_VIEW) / length;
    if (first < 0) first = 0;
    if (last > first + FIELD_PIECES - 1) last = first + FIELD_PIECES - 1;
    // A piece's own index is its first stage variable's high half.
    int shown = ((MapData *)pieces[0]->userdata)->xc4 >> 16;
    if (shown - first <= 1 && first - shown <= 1) return;
    for (int i = 0; i < FIELD_PIECES; ++i) {
        if (pieces[i]) Stage_DestroyMapGObj(pieces[i]);
        pieces[i] = 0;
    }
    for (int i = first; i <= last; ++i) pieces[i - first] = HomeRun_CreateFloorPiece(i);
}

// Nana follows where Popo was a few frames ago; point that history at him.
static void SeedFollower(GOBJ *sub, GOBJ *leader) {
    FighterData *ft = sub->userdata, *main = leader->userdata;
    for (unsigned i = 0; i < countof(ft->cpu.leader_log); ++i) {
        ft->cpu.leader_log[i].pos = main->phys.pos;
        ft->cpu.leader_log[i].facing_direction = main->facing_direction;
    }
}
static void Place(GOBJ *fighter, float x, int facing) {
    FighterData *ft = fighter->userdata;
    Vec3 ground;
    int line;
    GroundPoint(x, &ground, &line);
    // Rebirth also clears a KO.
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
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
static float SpotX(int at) {
    float left, right;
    if (at == SPOT_LEFT) return START_X;
    GroundEdges(&left, &right);
    right -= END_INSET;
    return at == SPOT_RIGHT ? right : (START_X + right) * .5f;
}
/* Either end faces you into the field. The center keeps the way you face. */
static void GoTo(int at) {
    GOBJ *you = Fighter_GetGObj(0);
    FighterData *ft = you->userdata;
    int facing = at == SPOT_LEFT ? 1 : at == SPOT_RIGHT ? -1 : ft->facing_direction < 0 ? -1 : 1;
    float x = SpotX(at);
    spot = at;
    Place(you, x, facing);
    // Zelda and Sheik's second GObj is a sleeping form; only Nana follows along.
    GOBJ *nana = ft->flags.has_follower ? Fighter_GetSubcharGObj(0, 1) : 0;
    if (nana) {
        Place(nana, x - facing * FOLLOWER_GAP, facing);
        SeedFollower(nana, you);
    }
    FollowPlayer(0);
    Match_CorrectCamera();
    BuildFloor();
}
static bool OutOfBounds(FighterData *ft) {
    float left, right;
    Vec3 pos = ft->phys.pos;
    GroundEdges(&left, &right);
    return ft->flags.dead || pos.X < left + WALL_REACH || pos.X > right + PAST_END || pos.Y < -FALL_DEPTH;
}

void Event_Init(GOBJ *gobj) {
    spot = SPOT_LEFT;
    Menu_Main.cursor = Menu_Main.scroll = 0;
    GObj_AddProc(GObj_Create(0, 7, 0), FollowPlayer, AFTER_STAGE_PRIORITY);
    Dash_Reset();
    Dash_CreateOSDs();
    Options_Main[OPT_DASH_OSDS].val = Options_Main[OPT_DASH_OSDS].val_prev =
        !!TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_MAX_DASH_DANCE);
    event_vars->set_powershield_observer(0, Dash_Timing, Dash_Clear);
    stc_match->end_kind = MATCHENDKIND_NONE;
}
void Event_Think(GOBJ *event) {
    int paused = Pause_CheckStatus(1) == 2;
    Dash_Show(paused);
    if (paused) return;
    GOBJ *you = Fighter_GetGObj(0);
    if (!you) return;
    // The stage's own spawn is on top of the pillar.
    if (event_vars->game_timer == 1) {
        GoTo(SPOT_LEFT);
        return;
    }
    FighterData *ft = you->userdata;
    int down = ft->input.down;
    if (down & HSD_BUTTON_DPAD_LEFT) GoTo(SPOT_LEFT);
    else if (down & HSD_BUTTON_DPAD_RIGHT) GoTo(SPOT_RIGHT);
    else if (down & HSD_BUTTON_DPAD_DOWN) GoTo(SPOT_CENTER);
    else if (OutOfBounds(ft)) GoTo(spot);
}
