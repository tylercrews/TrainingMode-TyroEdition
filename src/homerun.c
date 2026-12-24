/* Home Run Contest Field Play: free play on the Home Run Contest's field, with
 * room to do things one way, over and over. docs/HOME-RUN-FIELD.md */
#include "../MexTK/mex.h"
#include "events.h"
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
    Memcard_SaveIfChanged();
    stc_match->end_kind = MATCHENDKIND_RETRY;
    stc_match->state = 3;
    Match_EndVS();
}
static void Exit(GOBJ *menu) {
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

static EventOption Options_Main[] = {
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
    .option_num = countof(Options_Main),
    .options = Options_Main,
};
EventMenu *Event_Menu = &Menu_Main;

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
    stc_match->end_kind = MATCHENDKIND_NONE;
}
void Event_Think(GOBJ *event) {
    if (Pause_CheckStatus(1) == 2) return;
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
