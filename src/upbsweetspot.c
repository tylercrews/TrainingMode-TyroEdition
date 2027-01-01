#include "events.h"
#include "stage_swap.h"
#include "upb_guides.h"
#include "quick_attack.h"
#include "wallride.h"
#include "zoom_camera.h"

/* Up-B Sweetspot: start on an angel platform off one ledge and grab the ledge
 * with your up-B. Marth swings his forward smash or down-tilt as each attempt
 * starts and freezes with the tipper out, so its hitboxes are simply there
 * whenever you arrive and overshooting onto the stage gets you hit. The guides
 * and every number behind them are in notes/UPB-SWEETSPOT-RESEARCH.md; each
 * fighter's up-B and the guides Edgeguard's overlays share are in
 * upb_guides.h, and Fox's and Falco's angles up the stage's side in wallride.h.
 * The guides are drawn for a standstill and never move. Knockback
 * that's left keeps carrying you through an up-B and moves where it starts
 * ("Knockback" below), which the live lines show while you aim. The Knockback
 * rows send you off the platform with some, to practice that, and Start: Midair
 * skips the platform: each attempt starts in the air where it would be, as that
 * knockback's hitstun ends. */

// The angel platform's spot, out from the ledge and up from it, for anyone
// Start_Spots leaves out: Ness and the Ice Climbers.
#define PLATFORM_OUT 40
#define PLATFORM_UP 15
// The platform stays at least this far above the bottom blast zone (Game &
// Watch's spot is under Yoshi's Story's) and this far inside the side one
// (Bowser's is 10 short of Yoshi's Story's).
#define PLATFORM_BLAST_MARGIN 35
#define PLATFORM_SIDE_MARGIN 20
// Nana's platform, beside Popo's on the stage side.
#define NANA_PLATFORM_GAP 8

/* Where each fighter's angel platform sits, out from the ledge and up from it
 * (where their feet are), so the spot their up-B sweetspots from is in easy
 * reach. Worked out from the ISO's numbers; see "Start spots" in
 * notes/UPB-SWEETSPOT-RESEARCH.md.
 * - Paths: 20 above the blue dot, and at least 15 out so the platform clears
 *   the stage's wall.
 * - Aimed: 20 above the white X, the full travel out. Fall a little, up-B, and
 *   hold straight toward the stage. Fox's and Falco's charge drops about 6.
 * - Donkey Kong, Bowser, Link and Young Link: their up-Bs go a long way
 *   sideways, farther still with the drift you carry into them. The spots
 *   that sweetspot form a narrow band, farther out the higher you are, so
 *   they start just beyond it: fall holding toward the stage and up-B
 *   (Bowser, who keeps all his drift, after about 10 frames of it). Starting
 *   inside the band, as they did at first, drifting in overshoots. */
typedef struct StartSpot {
    s8 out, up;
} StartSpot;

static const StartSpot Start_Spots[FTKIND_ROY + 1] = {
    [FTKIND_MARIO]     = { 25, -35 },
    [FTKIND_DRMARIO]   = { 25, -35 },
    [FTKIND_LUIGI]     = { 15, -41 },
    [FTKIND_MARTH]     = { 17, -44 },
    [FTKIND_ROY]       = { 19, -42 },
    [FTKIND_FALCON]    = { 18, -35 },
    [FTKIND_GANONDORF] = { 21, -39 },
    [FTKIND_PEACH]     = { 15, -32 },
    [FTKIND_KIRBY]     = { 15, -41 },
    [FTKIND_SAMUS]     = { 15, -37 },
    [FTKIND_GAW]       = { 16, -71 },
    [FTKIND_FOX]       = { 88, 7 },
    [FTKIND_FALCO]     = { 67, 7 },
    [FTKIND_SHEIK]     = { 47, 5 },
    [FTKIND_ZELDA]     = { 91, 10 },
    [FTKIND_MEWTWO]    = { 57, 6 },
    [FTKIND_PIKACHU]   = { 55, 9 },
    [FTKIND_PICHU]     = { 41, 14 },
    [FTKIND_DK]        = { 105, 35 },
    [FTKIND_BOWSER]    = { 110, 15 },
    [FTKIND_LINK]      = { 85, 35 },
    [FTKIND_YOUNGLINK] = { 100, 35 },
};

// Marth's forward smash is out on frames 10 to 13 and his down-tilt from frame
// 7, each with the tipper as hitbox 3 (20% and 10%). He freezes with the whole
// attack out: the forward smash on its last frame, the sword all the way down
// (its script clears the hitboxes at 14), and the down-tilt on its first, as
// Side-B does. The forward smash's tipper is centered this far inland of the
// ledge, 0 being right over it. The down-tilt stands where Side-B's does, so its
// tip reaches past the ledge the same way.
#define MARTH_TIPPER_HITBOX 3
#define MARTH_FSMASH_FRAME 13
#define MARTH_DTILT_FRAME 7
#define MARTH_TIPPER_INLAND 0
#define MARTH_DTILT_INLAND 15

// How far an animated up-B has to rise before its angle is taken. Any closer and
// a frame of drift swings it a long way.
#define PATH_ANGLE_RISE 6

#define RESET_SUCCESS 60
#define RESET_FAILURE 30

// Fox and Falco's charge animation (SpecialHiHoldAir) is 43 frames; the stick
// is read as it ends.
#define SPACIES_CHARGE_FRAMES 43

// B0XX Angles' dots, and how close two spots are to be one dot: holding B
// moves Fox's and Falco's under half a degree.
#define B0XX_DOT_SIZE 30
#define B0XX_SAME_SPOT 1.0f

// The side, the totals and the Start and Knockback rows survive Change
// Stage's restart; the rest of the menu is saved.
#define UPB_CARRY_TAG 0x55704273 /* "UpBs" */

/* The Knockback rows: you leave the platform with the speed a hit of this much
 * knockback has left on the first frame you can act after its hitstun, sent
 * this many degrees above level, away from the ledge. Hitstun is floor(0.4 K)
 * frames (x154 in ftCommonData), each taking kb_frameDecay off the 0.03 K
 * (x100) it starts at, so that's 0.03 K - 0.051 (floor(0.4 K) - 1): 1.01 a
 * frame at 100, carrying you 9.5 farther, and 1.97 at 200, 37. Up to 200, all
 * of it is spent during Fox's and Falco's charge (under 2.14 a frame). See
 * "Knockback" in notes/UPB-SWEETSPOT-RESEARCH.md. */
static const short Knockback_Amounts[] = { 0, 50, 75, 100, 125, 150, 175, 200 };
static const char *Values_Knockback[] = { "Off", "50", "75", "100", "125", "150", "175", "200" };
static const short Knockback_Angles[] = { -90, -45, 0, 45, 90 };
static const char *Values_KnockbackAngle[] = { "Down", "Down and Away", "Away", "Up and Away", "Up" };

// The Start row.
enum start { START_PLATFORM, START_MIDAIR };
static const char *Values_Start[] = { "Platform", "Midair" };

static Vec2 ledge_positions[2];

static void GetLedgePositions(Vec2 coords_out[2]) {
    static char ledge_ids[34][2] = {
        { 0xFF, 0xFF }, { 0xFF, 0xFF }, { 0x03, 0x07 }, { 0x33, 0x36 },
        { 0x03, 0x0D }, { 0x29, 0x45 }, { 0x05, 0x11 }, { 0x09, 0x1A },
        { 0x02, 0x06 }, { 0x15, 0x17 }, { 0x00, 0x00 }, { 0x43, 0x4C },
        { 0x00, 0x00 }, { 0x00, 0x00 }, { 0x0E, 0x0D }, { 0x00, 0x00 },
        { 0x00, 0x05 }, { 0x1E, 0x2E }, { 0x0C, 0x0E }, { 0x02, 0x04 },
        { 0x03, 0x05 }, { 0x00, 0x00 }, { 0x06, 0x12 }, { 0x00, 0x00 },
        { 0xD7, 0xE2 }, { 0x00, 0x00 }, { 0x00, 0x00 }, { 0x00, 0x00 },
        { 0x03, 0x05 }, { 0x03, 0x0B }, { 0x06, 0x10 }, { 0x00, 0x05 },
        { 0x00, 0x02 }, { 0x01, 0x01 },
    };

    int stage_id = Stage_GetExternalID();
    char left_id = ledge_ids[stage_id][0];
    char right_id = ledge_ids[stage_id][1];

    Vec3 pos;
    Stage_GetLeftOfLineCoordinates(left_id, &pos);
    coords_out[0] = (Vec2) { pos.X, pos.Y };
    Stage_GetRightOfLineCoordinates(right_id, &pos);
    coords_out[1] = (Vec2) { pos.X, pos.Y };
}

static bool IsLegalStage(void) {
    int stage = Stage_GetExternalID();
    for (int i = 0; i < STAGE_SWAP_COUNT; i++)
        if (StageSwap_Stages[i] == stage)
            return true;
    return false;
}

// Fighter helpers -------------------------------------------------------

static void UpdatePosition(GOBJ *fighter) {
    FighterData *data = fighter->userdata;

    Vec3 pos = data->phys.pos;
    data->coll_data.topN_Curr = pos;
    data->coll_data.topN_CurrCorrect = pos;
    data->coll_data.topN_Prev = pos;
    data->coll_data.topN_Proj = pos;
    data->coll_data.coll_test = *stc_colltest;

    JOBJ *jobj = fighter->hsd_object;
    jobj->trans = data->phys.pos;
    JOBJ_SetMtxDirtySub(jobj);

    // Update static hmn block coords
    Fighter_SetPosition(data->ply, data->flags.ms, &data->phys.pos);
}

static void PlacePlayerOnGround(GOBJ *fighter) {
    FighterData *data = fighter->userdata;

    Vec3 pos, line_unk;
    int line_idx, line_kind;
    if (GrColl_RaycastGround(&pos, &line_idx, &line_kind, &line_unk, -1, -1, -1, 0,
            data->phys.pos.X, data->phys.pos.Y + 10, data->phys.pos.X, data->phys.pos.Y - 100, 0)) {
        data->phys.pos.X = pos.X;
        data->phys.pos.Y = pos.Y;
        data->coll_data.ground_index = line_idx;
    }
    UpdatePosition(fighter);
    EnvironmentCollision_WaitLanding(fighter);
    Fighter_SetGrounded(data);
}

static void UpdateCameraBox(GOBJ *fighter) {
    Fighter_UpdateCameraBox(fighter);

    FighterData *data = fighter->userdata;
    CmSubject *subject = data->camera_subject;
    subject->boundleft_curr = subject->boundleft_proj;
    subject->boundright_curr = subject->boundright_proj;

    Match_CorrectCamera();
}

static void ClearVelocity(FighterData *ft) {
    ft->phys.self_vel = (Vec3){0, 0, 0};
    ft->phys.kb_vel = (Vec3){0, 0, 0};
    ft->phys.self_vel_ground = (Vec3){0, 0, 0};
    ft->phys.nudge_vel = (Vec2){0, 0};
}

// Nana follows where Popo was a few frames ago; point that history at him.
static void SeedFollower(GOBJ *sub, GOBJ *leader) {
    FighterData *main_data = leader->userdata;
    FighterData *sub_data = sub->userdata;
    for (u32 i = 0; i < countof(sub_data->cpu.leader_log); ++i) {
        CPULeaderLog *log = &sub_data->cpu.leader_log[i];
        log->pos = main_data->phys.pos;
        log->facing_direction = main_data->facing_direction;
    }
}

// RebirthWait counts this down and drops you off at 0; keep it from getting there.
static void RebirthWait_Phys(GOBJ *fighter) {
    FighterData *ft = fighter->userdata;
    ft->state_var.state_var1 = 2;
}

/* The game's own RebirthWait still decides when you leave the platform, so
 * you can jump, fall or up-B straight off it. */
static void PlaceOnPlatform(GOBJ *fighter, float x, float y, float facing) {
    FighterData *ft = fighter->userdata;
    Fighter_EnterSleep(fighter, ft->flags.ms);
    Fighter_EnterRebirth(fighter);
    ft->facing_direction = facing;
    ClearVelocity(ft);
    ft->phys.pos.X = x;
    ft->phys.pos.Y = y;
    UpdatePosition(fighter);
    Fighter_EnterRebirthWait(fighter);
    ft->cb.Phys = RebirthWait_Phys;
    Fighter_UpdateRebirthPlatformPos(fighter);
    ft->jump.jumps_used = 1; // The double jump is still there after the platform.
    UpdateCameraBox(fighter);
}

// Where the fighter's platform goes, from the ledge on this side.
static Vec2 PlatformSpot(FighterData *ft, Vec2 ledge, float outward) {
    StartSpot spot = { PLATFORM_OUT, PLATFORM_UP };
    if (ft->kind >= 0 && ft->kind <= FTKIND_ROY && Start_Spots[ft->kind].out)
        spot = Start_Spots[ft->kind];
    Vec2 at = { ledge.X + outward * spot.out, ledge.Y + spot.up };
    float lowest = Stage_GetBlastzoneBottom() + PLATFORM_BLAST_MARGIN;
    if (at.Y < lowest)
        at.Y = lowest;
    float side = outward > 0 ? Stage_GetBlastzoneRight() - PLATFORM_SIDE_MARGIN
                             : Stage_GetBlastzoneLeft() + PLATFORM_SIDE_MARGIN;
    if (outward * (at.X - side) > 0)
        at.X = side;
    return at;
}

/* Start: Midair. In the air where the platform would be, facing the stage, as
 * the Knockback rows' hitstun ends (the knockback itself goes on as the
 * attempt starts, in Event_Think): tumbling if the hit was big enough to, else
 * falling, and falling as fast as that much hitstun leaves you, gravity having
 * pulled you down the whole time with no drift. */
static void PlaceInAir(GOBJ *fighter, float x, float y, float facing, int hitstun, bool tumble) {
    FighterData *ft = fighter->userdata;
    ft->facing_direction = facing;
    ClearVelocity(ft);
    ft->phys.pos.X = x;
    ft->phys.pos.Y = y;
    UpdatePosition(fighter);
    if (tumble)
        Fighter_EnterDamageFall(fighter);
    else
        Fighter_EnterFall(fighter);
    float fall = hitstun * ft->attr.gravity;
    ft->phys.self_vel.Y = fall > ft->attr.terminal_velocity ? -ft->attr.terminal_velocity : -fall;
    ft->jump.jumps_used = 1; // The double jump is still there, as after the platform.
    UpdateCameraBox(fighter);
}

/* Leaving the platform gives respawn invincibility, which Marth's tipper
 * couldn't hit through. At 1 the game ends it next frame, flashing included. */
static void EndRespawnInvincibility(FighterData *ft) {
    if (ft->hurt.intang_frames.respawn > 1)
        ft->hurt.intang_frames.respawn = 1;
}

// Event state -----------------------------------------------------------

static void Exit(GOBJ *menu);
static void ChangeGuides(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_GUIDES, value);
}
static void ChangeB0XX(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_B0XX, value);
}
static void ChangeLanding(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_LANDING, value);
}
static void ChangeMarth(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_MARTH, value);
}
static void ChangeCamera(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_CAMERA, value);
    ZoomCamera_Apply(value);
}
static void ChangeKnockback(GOBJ *menu, int value);

enum menu_options {
    OPT_GUIDES,
    OPT_B0XX,
    OPT_LANDING,
    OPT_MARTH,
    OPT_CAMERA,
    // Not saved (the save is nearly full): kept through Change Stage instead.
    OPT_START,
    OPT_KNOCKBACK,
    OPT_KNOCKBACK_ANGLE,
};

static const char *Values_Marth[] = {"Forward Smash", "Down Tilt", "Off"};

static EventOption Options_Help[] = {
    {
        .kind = OPTKIND_INFO,
        .name = "Recovering",
        .desc = {"Recover with your up-B, from the platform or midair.",
                 "Coming down, aim at the bar over the X: you grab there.",
                 "D-Pad left/right resets on that ledge.",
                 "A D-Pad reset doesn't count as an attempt."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Pikachu and Pichu: Both Zips",
        .desc = {"The second zip can't go the same way as the first. Far",
                 "out, the white line bends: hold along it, then along",
                 "the second part before the first zip ends. Let go of",
                 "down after that, or you won't grab the ledge."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Wallriding: Myth",
        .desc = {"Up-B into a wall doesn't take you any higher than",
                 "the same angle in open air. You rise just as far and",
                 "only lose the sideways part. An underside, like",
                 "Battlefield's, does cut you short."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Wallriding: Fox and Falco",
        .desc = {"Inside the ring, aim into the wall and ride it up.",
                 "Numbers by the wall: the angle to hold as the travel",
                 "starts at that height, however far out you are.",
                 "Up-B about 6 higher: the charge drops you that far."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Wallriding: Yoshi's Story",
        .desc = {"Fox can't up-B straight up to the ledge here: he'd",
                 "start under the blast zone. Get beside the wall and",
                 "hold the angle at your height, up to about 70.",
                 "Held / Need shows it as you charge."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Wallriding: Teleports",
        .desc = {"A wall ends Sheik's, Zelda's and Mewtwo's teleports",
                 "and Quick Attack if you hit it too head-on: aim 45",
                 "degrees up or steeper (Pichu 40) to slide up it.",
                 "Everyone else's up-B rises as usual on a wall."},
    },
};
static EventMenu Menu_Help = {
    .name = "Up-B Sweetspot Help",
    .option_num = countof(Options_Help),
    .options = Options_Help,
};

static EventOption Options_Main[] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Enable Line Guides",
        .val = 1,
        .val_prev = 1,
        .OnChange = ChangeGuides,
        .desc = {"Fox, Falco, Sheik, Zelda, Mewtwo, Pikachu, Pichu:",
                 "up-B on the blue ring, then hold the white line. A",
                 "gap (faint red: Fox, Falco) only aims straight, at",
                 "its tick. Others: the blue dot (dim: stick inward)."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "B0XX Angles",
        .OnChange = ChangeB0XX,
        .desc = {"Aimed up-Bs: dots where the B0XX's angles sweetspot",
                 "instead of the ring. White: no modifier. Blue: Mod",
                 "X or Mod Y, any C-button. Dim: teleports and Quick",
                 "Attack without B held, which don't go as far."},
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Landing Line",
        .OnChange = ChangeLanding,
        .desc = {"Fox and Falco: a pink line for the lowest you can",
                 "up-B from and still land on the stage. From above",
                 "it, aim just over the ledge to land. Below it, only",
                 "the ledge is in reach."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Marth",
        .values = Values_Marth,
        .value_num = countof(Values_Marth),
        .OnChange = ChangeMarth,
        .desc = {"Marth swings as each attempt starts and freezes",
                 "with the tipper right over the ledge, so",
                 "overshooting onto the stage gets you hit.",
                 "Takes effect on the next reset."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Camera",
        .value_num = 2,
        .values = (const char *[]) { ZOOM_CAMERA_VALUES },
        .OnChange = ChangeCamera,
        .desc = {"Zoom out to see farther offstage,",
                 "down to the bottom blast zone."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Start",
        .values = Values_Start,
        .value_num = countof(Values_Start),
        .desc = {"Platform: leave it when you like. Midair: start",
                 "where it would be as the Knockback's hitstun ends,",
                 "already moving with it (tumbling from 100 up),",
                 "so act right away. Takes effect on the next reset."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Knockback",
        .values = Values_Knockback,
        .value_num = countof(Values_Knockback),
        .OnChange = ChangeKnockback,
        .desc = {"Leave the platform, or start midair, with this much",
                 "knockback left, as hitstun ends. It carries you on",
                 "through the up-B (100: 9 units, 200: 37), and the",
                 "guides don't move for it, so you make up for it."},
    },
    {
        .kind = OPTKIND_STRING,
        .name = "Knockback Angle",
        .values = Values_KnockbackAngle,
        .value_num = countof(Values_KnockbackAngle),
        .disable = 1, // While Knockback is Off.
        .desc = {"Which way the knockback sends you, from the ledge",
                 "you recover to. Up-B that much the other way from",
                 "the guide: sent down, higher, so from below you",
                 "have to be closer."},
    },
    {
        .kind = OPTKIND_MENU,
        .name = "Change Stage",
        .desc = {"Restart on another tournament-legal stage.",
                 "Your settings and success rate are kept."},
        .menu = &StageSwap_Menu,
    },
    {
        .kind = OPTKIND_MENU,
        .name = "Help",
        .menu = &Menu_Help,
        .desc = {"How to recover, the D-Pad resets, and what riding up",
                 "the stage's side does to your up-B."},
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
    .name = "Up-B Sweetspot",
    .option_num = sizeof(Options_Main) / sizeof(EventOption),
    .options = Options_Main,
};

enum attempt_result {
    RESULT_NONE,
    RESULT_SWEETSPOT,
    RESULT_HIT,
    RESULT_FELL,
    RESULT_LANDED,
    RESULT_NO_UPB,
};
static const char *Result_Text[] = {
    "-", "Sweetspot", "Got Hit", "Fell", "Landed", "No Up-B",
};

static int side_idx = 0;     // 0 is the left ledge, 1 the right.
static int reset_timer = 0;  // Counts down to a reset; 0 when off.
static bool restarting = false;

// This attempt. A D-pad reset starts a new one without counting it.
static struct attempt {
    bool counted;
    bool done;               // Counted; waiting for the reset.
    bool has_target;
    Vec2 target;             // Where your position grabs the ledge.
    Vec2 snap;               // Where coming down onto the ledge first grabs it.
    float reach;             // The grab box's reach out from the ledge.
    bool launched;           // Off the platform, with the Knockback rows' knockback.
    bool midair;             // Started in the air (Start: Midair), with no platform.
} attempt = { 0 };

static struct upb {
    bool used;
    int frames;              // Since it started.
    Vec2 start;
    // GUIDE_PATH: where the angle it set out at leads, at the path's full length.
    bool path_set;
    Vec2 path_end;
    // GUIDE_AIMED: where the travel starts and where the stick sends it.
    bool aiming, locked;
    Vec2 launch, aim;
    float distance;
    // Fox and Falco (wallride.h): whether the stick rides up the stage's side,
    // and whether the ledge needs a ride, and which way, with where each meets it.
    bool rides, needs_ride;
    Vec2 contact, need, need_contact;
    // Pikachu and Pichu (quick_attack.h): which zip you're aiming, when one isn't enough, and then whether the
    // second came out. The launch, the aim and the tilt are that zip's. need is the way it has to go, if there's
    // one that works (with one zip, only where the stick can't aim straight at the ledge). bend is where the
    // first one ends: the first to take while you're choosing it, and the one you took after that.
    enum { ZIP_ONLY, ZIP_FIRST, ZIP_SECOND, ZIP_OUT, ZIP_MISSED } zip;
    int first_frames;        // upb.frames as the first one started.
    bool has_need, no_aim;   // no_aim: the stick's let go, so there'd be no second zip.
    float tilt;
    Vec2 first_launch, first_aim, bend, need_end; // need_end: where the white line's second zip grabs or stops.
    GXColor first_color;
} upb = { 0 };

// The stage's side on this ledge, and the angles up it, for each of B0XX Angles'
// choices. Fox and Falco only; set each reset.
static WallRun wall = { 0 };
static WallMarks wall_marks[2] = { 0 };

static struct marth {
    bool swinging, frozen, measured;
    bool dtilt;              // This swing's attack; the menu waits for a reset.
} marth = { 0 };
// How far in front of Marth the tipper is on its first frame. A guess until
// the first swing measures it; later resets place him with the measured value.
static float tipper_reach = 24;

// This session's totals and the last counted attempt.
typedef struct Stats {
    int total, successes;
    int last, last_frames;
} Stats;
static Stats stats = { 0 };

typedef struct UpBCarry {
    int side;
    float tipper_reach;
    Stats stats;
    short start, knockback, knockback_angle;
} UpBCarry;

static float Outward(void) { return side_idx * 2 - 1; }

static void ChangeKnockback(GOBJ *menu, int value) {
    Options_Main[OPT_KNOCKBACK_ANGLE].disable = value == 0;
}

// The Knockback rows' hitstun: floor(0.4 K) frames (x154 in ftCommonData).
static int ChosenHitstun(void) {
    return (int)(Knockback_Amounts[Options_Main[OPT_KNOCKBACK].val] * (*stc_ftcommon)->x154);
}

/* Whether the Knockback rows' hit tumbles: the game picks the DamageFly states,
 * which end in tumble (DamageFall), once 0.4 K reaches x160 in ftCommonData,
 * 32 frames of hitstun at 80 knockback (ftCo_8008DCE0's kb_level 3). Lighter
 * hits end in a plain fall. */
static bool ChosenTumbles(void) {
    int amount = Knockback_Amounts[Options_Main[OPT_KNOCKBACK].val];
    return amount && amount * (*stc_ftcommon)->x154 >= (*stc_ftcommon)->x160;
}

/* The knockback the Knockback rows send you off the platform with: the speed
 * left as hitstun ends (see Knockback_Amounts), at their angle. */
static Vec2 ChosenKnockback(void) {
    int amount = Knockback_Amounts[Options_Main[OPT_KNOCKBACK].val];
    if (!amount)
        return (Vec2) { 0, 0 };
    ftCommonData *common = *stc_ftcommon;
    int hitstun = ChosenHitstun();
    float speed = amount * common->force_applied_to_kb_mag_multiplier - common->kb_frameDecay * (hitstun - 1);
    if (speed <= 0)
        return (Vec2) { 0, 0 };
    float a = Knockback_Angles[Options_Main[OPT_KNOCKBACK_ANGLE].val] * M_1DEGREE;
    return (Vec2) { Outward() * cos(a) * speed, sin(a) * speed };
}

// Sets the knockback that's left, for the fighter's next frame of movement.
static void SetKnockback(FighterData *ft, Vec2 kb) {
    ft->phys.kb_vel.X = kb.X;
    ft->phys.kb_vel.Y = kb.Y;
}

static void CountAttempt(int result) {
    if (attempt.counted)
        return;
    attempt.counted = true;
    stats.last = result;
    stats.last_frames = upb.frames;
    if (stats.total < 999999) {
        stats.total++;
        if (result == RESULT_SWEETSPOT)
            stats.successes++;
    }
}

/* The X, the snap over it and the grab box's reach (UpB_GetTargets), from the
 * ECB's side toward the ledge, the side the fighter faces: the live one on the
 * platform, or starting in midair, where it's tumbling, the standing one
 * (UpB_StandingECBFront), what the platform's comes to. */
static void SetTargets(FighterData *ft) {
    float front = ft->facing_direction > 0 ? ft->coll_data.ecbCurr_right.X : -ft->coll_data.ecbCurr_left.X;
    if (attempt.midair)
        front = UpB_StandingECBFront(ft);
    UpBTargets t = UpB_GetTargets(ft, ledge_positions[side_idx], Outward(), front);
    attempt.target = t.target;
    attempt.snap = t.snap;
    attempt.reach = t.reach;
    attempt.has_target = true;
}

/* Whether a travel from `from` to `to` goes through the grab box's positions
 * (SetTargets). It only counts moving down, the only time the box is checked. */
static bool CrossesGrabBox(FighterData *ft, Vec2 from, Vec2 to) {
    Vec2 ledge = ledge_positions[side_idx];
    float outward = Outward(), half = ft->coll_data.cliffgrab_height * 0.5f;
    float bottom = attempt.target.Y - half, top = attempt.target.Y + half;
    // Liang-Barsky, out from the ledge and up: where the segment is inside.
    float x = (from.X - ledge.X) * outward, dx = (to.X - from.X) * outward, dy = to.Y - from.Y;
    float p[4] = { -dx, dx, -dy, dy };
    float q[4] = { x, attempt.reach - x, from.Y - bottom, top - from.Y };
    float enter = 0, leave = 1;
    if (dy >= 0)
        return false;
    for (int i = 0; i < 4; i++) {
        if (p[i] == 0) {
            if (q[i] < 0)
                return false;
            continue;
        }
        float t = q[i] / p[i];
        if (p[i] < 0 && t > enter)
            enter = t;
        else if (p[i] > 0 && t < leave)
            leave = t;
    }
    return enter <= leave;
}

// Marth -----------------------------------------------------------------

static void PlaceMarth(GOBJ *cpu) {
    FighterData *cpu_data = cpu->userdata;
    Vec2 ledge = ledge_positions[side_idx];
    float outward = Outward();
    cpu_data->facing_direction = outward;
    ClearVelocity(cpu_data);
    int dtilt = Options_Main[OPT_MARTH].val == TM_UPB_MARTH_DTILT;
    cpu_data->phys.pos.X = ledge.X - outward * (dtilt ? MARTH_DTILT_INLAND : MARTH_TIPPER_INLAND + tipper_reach);
    cpu_data->phys.pos.Y = ledge.Y;
    UpdatePosition(cpu);
    PlacePlayerOnGround(cpu);
    Fighter_EnterWait(cpu);
    UpdateCameraBox(cpu);
}

// Swing as the attempt starts: nothing about hitting you depends on your timing.
static void StartMarth(GOBJ *cpu) {
    FighterData *cpu_data = cpu->userdata;
    int attack = Options_Main[OPT_MARTH].val;
    if (attack == TM_UPB_MARTH_OFF || marth.swinging || cpu_data->state_id != ASID_WAIT)
        return;
    marth.dtilt = attack == TM_UPB_MARTH_DTILT;
    if (marth.dtilt) {
        ActionStateChange(0, 1, 0, cpu, ASID_ATTACKLW3, 0, 0);
        Fighter_AdvanceScript(cpu);
    } else {
        FSmash_GetASForAnalogAngle(cpu);
    }
    marth.swinging = true;
}

static bool MarthIsAttacking(FighterData *cpu_data) {
    int state = cpu_data->state_id;
    return marth.dtilt ? state == ASID_ATTACKLW3 : state >= ASID_ATTACKS4HI && state <= ASID_ATTACKS4LW;
}

/* Hold the attack so its hitboxes linger, setting the freeze every frame the way
 * Side-B does. The forward smash's first freeze measures how far in front of
 * Marth the tipper is and moves him so it sits MARTH_TIPPER_INLAND in. */
static void MarthThink(GOBJ *cpu) {
    FighterData *cpu_data = cpu->userdata;
    int freeze_frame = marth.dtilt ? MARTH_DTILT_FRAME : MARTH_FSMASH_FRAME;
    // After the result, let the swing finish instead.
    if (!marth.swinging || !MarthIsAttacking(cpu_data) || attempt.done
        || cpu_data->state.frame < freeze_frame)
        return;
    FrameSpeedChange(cpu, 0);
    marth.frozen = true;
    ftHit *tipper = &cpu_data->hitbox[MARTH_TIPPER_HITBOX];
    if (marth.dtilt || marth.measured || !tipper->active)
        return;
    marth.measured = true;
    float reach = (tipper->pos.X - cpu_data->phys.pos.X) * cpu_data->facing_direction;
    if (reach < 5 || reach > 60) // Not a believable sword; keep the last placement.
        return;
    tipper_reach = reach;
    float wanted = ledge_positions[side_idx].X - Outward() * MARTH_TIPPER_INLAND;
    float shift = wanted - tipper->pos.X;
    if (fabs(shift) > 0.5f) {
        cpu_data->phys.pos.X += shift;
        UpdatePosition(cpu);
        // Move the hitboxes too, so they don't sweep across the gap next frame.
        for (int i = 0; i < (int)countof(cpu_data->hitbox); i++) {
            cpu_data->hitbox[i].pos.X += shift;
            cpu_data->hitbox[i].pos_prev.X += shift;
        }
    }
}

// Ends the attempt: a reset follows after `delay` frames.
static void Finish(GOBJ *cpu, int result, int delay) {
    CountAttempt(result);
    SFX_Play(result == RESULT_SWEETSPOT ? 0xAD : 0xAF);
    if (marth.frozen)
        FrameSpeedChange(cpu, 1.0);
    attempt.done = true;
    reset_timer = delay;
}

// Aim -------------------------------------------------------------------

/* Knockback that's left keeps carrying you through an up-B.
 * - The up-Bs only ever set self_vel. Firefox's charge zeroes its Y and divides
 *   its X by 1.25 (ftFx_SpecialAirHiStart_Enter), and the travel replaces it.
 *   None of them touch kb_vel: only landing, a respawn and a meteor cancel do.
 * - Every frame in the air, in any state, Fighter_procUpdate takes kb_frameDecay
 *   (0.051) off kb_vel along its own direction, or zeroes it once it's less than
 *   that, then moves you by self_vel + kb_vel.
 * From speed v it carries you about v^2 / 0.102 farther along its direction: 1 a
 * frame is 9 units, 2 is 38. Fox's and Falco's charge (42 frames of physics)
 * outlasts anything under 2.14 a frame, so all of it lands before the travel
 * starts. See "Knockback" in notes/UPB-SWEETSPOT-RESEARCH.md. */

// One frame of knockback decay, as Fighter_procUpdate does it in the air.
static Vec2 KnockbackStep(Vec2 kb) {
    float decay = (*stc_ftcommon)->kb_frameDecay;
    float speed = sqrtf(kb.X * kb.X + kb.Y * kb.Y);
    if (speed <= 0 || speed < decay)
        return (Vec2) { 0, 0 };
    return (Vec2) { kb.X - decay * kb.X / speed, kb.Y - decay * kb.Y / speed };
}

/* Fox and Falco can't drift while charging, so where the travel starts is
 * known: Y speed starts at 0, gravity (x60) waits x54 frames, and X speed
 * slows by x5C a frame. Knockback that's left carries on as well
 * (KnockbackStep). The others start where they are. */
static Vec2 PredictLaunch(FighterData *ft) {
    Vec2 pos = { ft->phys.pos.X, ft->phys.pos.Y };
    if (!IsSpacie(ft))
        return pos;
    float delay = ATTR_F(ft, 0x54), slow = ATTR_F(ft, 0x5C), fall = ATTR_F(ft, 0x60);
    float vx = ft->phys.self_vel.X, vy = ft->phys.self_vel.Y;
    Vec2 kb = { ft->phys.kb_vel.X, ft->phys.kb_vel.Y };
    for (int f = ft->TM.state_frame + 1; f < SPACIES_CHARGE_FRAMES; f++) {
        if (f > delay) {
            vy -= fall;
            if (vy < -ft->attr.terminal_velocity)
                vy = -ft->attr.terminal_velocity;
        }
        vx = vx > slow ? vx - slow : vx < -slow ? vx + slow : 0;
        kb = KnockbackStep(kb);
        pos.X += vx + kb.X;
        pos.Y += vy + kb.Y;
    }
    return pos;
}

/* Where the stick would send the up-B if it locked now, by the move's own
 * rule: along the stick, or straight up at full distance below the threshold. */
static void AimFromStick(FighterData *ft) {
    float x = ft->input.lstick.X, y = ft->input.lstick.Y;
    float length = sqrtf(x * x + y * y);
    float tilt = length > 1 ? 1 : length;
    bool aimed = IsSpacie(ft) ? fabs(x) + fabs(y) >= AimedThreshold(ft) : tilt > AimedThreshold(ft);
    if (aimed && length > 0) {
        upb.aim = (Vec2) { x / length, y / length };
        upb.distance = AimedDistance(ft, tilt);
        upb.tilt = tilt;
    } else {
        upb.aim = (Vec2) { 0, 1 };
        upb.distance = AimedDistance(ft, 1);
        upb.tilt = 1;
    }
    upb.no_aim = !aimed;
}

/* Fox and Falco: whether the stick sends the travel up the stage's side, and
 * whether the ledge needs that. From on the ring, the travel ends at the X. From
 * closer than the grab box has room for, it would go past it, into the wall. */
static void TrackWall(FighterData *ft) {
    upb.rides = upb.needs_ride = false;
    if (!IsSpacie(ft))
        return;
    upb.rides = Wall_Rides(&wall, ft, upb.launch, upb.aim, &upb.contact);
    float x = attempt.target.X - upb.launch.X, y = attempt.target.Y - upb.launch.Y;
    if (upb.distance - sqrtf(x * x + y * y) > ft->coll_data.cliffgrab_height * 0.5f)
        upb.needs_ride = Wall_Way(&wall, ft, upb.launch.Y, attempt.target.Y, &upb.need)
                         && Wall_Rides(&wall, ft, upb.launch, upb.need, &upb.need_contact);
}

static ZipLedge Zip_Ledge(FighterData *ft) {
    float x = attempt.reach * 0.5f;
    return (ZipLedge) { attempt.target, attempt.snap, x - ZIP_FRONT, ft->coll_data.cliffgrab_width - ATTR_F(ft, 0xE8) - x,
                        ft->coll_data.cliffgrab_height * 0.5f, Outward() };
}

// As the first zip's aimed: whether it takes both, and if so, the first to take.
static void TrackFirstZip(FighterData *ft) {
    if (!UpB_HasTwoZips(ft))
        return;
    ZipLedge ledge = Zip_Ledge(ft);
    Stick stick = GetStick();
    bool planned = upb.zip == ZIP_FIRST && upb.has_need, far;
    upb.has_need = false;
    upb.zip = ZIP_ONLY;
    ZipAim beside;
    if (Zip_OneMakesIt(ft, &stick, &ledge, upb.launch, &far, &beside)) {
        upb.has_need = beside.miss <= 1;
        upb.need = beside.aim;
        upb.need_end = beside.at;
        return;
    }
    upb.has_need = Zip_Plan(ft, &ledge, upb.launch, planned, &upb.need);
    if (far || upb.has_need)
        upb.zip = ZIP_FIRST;
    if (!upb.has_need)
        return;
    upb.bend = Zip_Bend(ft, upb.launch, upb.need, 1);
    upb.need_end = Zip_Second(ft, &stick, &ledge, upb.bend, upb.need, 0).at;
}

// The second zip, from where the first ends: the way it has to go, and where the stick would send it.
static void AimSecondZip(FighterData *ft, Vec2 from) {
    ZipLedge ledge = Zip_Ledge(ft);
    upb.launch = upb.bend = from;
    Stick stick = GetStick();
    ZipAim second = Zip_Second(ft, &stick, &ledge, from, upb.first_aim, 0);
    upb.has_need = second.miss <= 1;
    upb.need = second.aim;
    upb.need_end = second.at;
}

// The tilt a zip at this speed came from.
static float ZipTilt(FighterData *ft, float speed) {
    float tilt = (speed - ATTR_F(ft, 0x94)) / ATTR_F(ft, 0x90);
    return tilt < 0 ? 0 : tilt > 1 ? 1 : tilt;
}

static GXColor AimColor(FighterData *ft);
/* From the first zip on. A first zip that gets there by itself is an attempt at that, so it gets no second. */
static void TrackSecondZip(FighterData *ft) {
    Vec2 pos = { ft->phys.pos.X, ft->phys.pos.Y }, vel = { ft->phys.self_vel.X, ft->phys.self_vel.Y };
    int left = ZIP_COAST + 1 - ft->TM.state_frame; // Its first frame is still where the zip ended.
    if (upb.zip != ZIP_SECOND)
        return;
    if (ft->state_id == ZIP_END_STATE && left >= 0)
        AimSecondZip(ft, Zip_Coast(ft, pos, vel, left));
    else if (ft->state_id == ZIP_STATE && ft->TM.state_frame < upb.frames - upb.first_frames) {
        float speed = sqrtf(vel.X * vel.X + vel.Y * vel.Y);
        upb.zip = ZIP_OUT;
        if (speed < 0.01f)
            return;
        upb.launch = (Vec2) { ft->phys.pos_prev.X, ft->phys.pos_prev.Y };
        upb.aim = (Vec2) { vel.X / speed, vel.Y / speed };
        upb.tilt = ZipTilt(ft, speed / ATTR_F(ft, 0x98));
        return;
    } else if (ft->state_id != ZIP_STATE) {
        upb.zip = ZIP_MISSED;
        return;
    }
    AimFromStick(ft);
}

static void TrackAim(FighterData *ft, const UpBInfo *info) {
    if (info->guide == GUIDE_AIMED && upb.locked && UpB_HasTwoZips(ft))
        TrackSecondZip(ft);
    if (info->guide != GUIDE_AIMED || upb.locked)
        return;
    int state = ft->state_id;
    if (state == info->charge) {
        upb.aiming = true;
        upb.launch = PredictLaunch(ft);
        AimFromStick(ft);
        TrackWall(ft);
        TrackFirstZip(ft);
        return;
    }
    // The charge has ended: the travel's velocity is the direction it took.
    Vec3 vel = ft->phys.self_vel;
    float speed = sqrtf(vel.X * vel.X + vel.Y * vel.Y);
    if (!upb.aiming || state < info->first || state > info->last || speed < 0.01f)
        return;
    upb.locked = true;
    upb.launch = (Vec2) { ft->phys.pos_prev.X, ft->phys.pos_prev.Y };
    upb.aim = (Vec2) { vel.X / speed, vel.Y / speed };
    upb.distance = IsSpacie(ft) ? AimedDistance(ft, 1) : TravelFrames(ft) * speed;
    TrackWall(ft);
    if (!UpB_HasTwoZips(ft))
        return;
    upb.tilt = ZipTilt(ft, speed);
    // One that gets there by itself is green, or its coast stops in the grab box.
    ZipLedge ledge = Zip_Ledge(ft);
    GXColor color = AimColor(ft);
    if (upb.zip == ZIP_ONLY && ((color.g == 0xff && !color.r)
                                || Zip_Off(&ledge, Zip_Stop(ft, upb.launch, upb.aim, upb.tilt, false)) <= 1))
        return;
    upb.zip = ZIP_FIRST;
    upb.first_color = AimColor(ft);
    upb.zip = ZIP_SECOND;
    upb.first_launch = upb.launch;
    upb.first_aim = upb.aim;
    upb.first_frames = upb.frames;
    float coast = ATTR_F(ft, 0xA4);
    AimSecondZip(ft, Zip_Coast(ft, (Vec2) { upb.launch.X + upb.aim.X * upb.distance, upb.launch.Y + upb.aim.Y * upb.distance },
                               (Vec2) { vel.X * coast, vel.Y * coast }, ZIP_COAST));
    AimFromStick(ft);
}

/* The angle the up-B set out at, taken once from where it started, and then left
 * alone however the rest of the path curves or drifts. It's measured because a
 * stick tilt in between locks early in lstick_angle, and drift, all that steers
 * Falcon and Ganondorf, can't be known ahead of time. Mario and Peach drop before they rise,
 * so only rising counts. */
static void TrackPathAngle(FighterData *ft, const UpBInfo *info) {
    int state = ft->state_id;
    if (!info || info->guide != GUIDE_PATH || upb.path_set || state < info->first || state > info->last)
        return;
    float x = ft->phys.pos.X - upb.start.X, y = ft->phys.pos.Y - upb.start.Y;
    if (y < PATH_ANGLE_RISE)
        return;
    float travelled = sqrtf(x * x + y * y);
    float length = sqrtf(info->path.rise * info->path.rise + info->path.forward * info->path.forward) * ft->scale.Y;
    upb.path_set = true;
    upb.path_end = (Vec2) { upb.start.X + x / travelled * length, upb.start.Y + y / travelled * length };
}

// Degrees above level, toward the stage.
static int Degrees(Vec2 v) {
    float degrees = atan2(v.Y, -v.X * Outward()) / M_1DEGREE;
    return (int)(degrees + (degrees < 0 ? -0.5f : 0.5f));
}

// Drawing ---------------------------------------------------------------

static const GXColor Green = { 0x00, 0xff, 0x00, 0xff };
static const GXColor Yellow = { 0xff, 0xe0, 0x00, 0xff };
static const GXColor Red = { 0xff, 0x00, 0x00, 0xff };
static const GXColor Pink = { 0xff, 0x60, 0xe0, 0xff };

/* The B0XX's sticks for the up-B angles in one quadrant, in 80ths toward the
 * stage and up, as HayBox's Melee mode gives them, "up to date with B0XX V3
 * specifications" (src/modes/Melee20Button.cpp). Mod X and Mod Y on a diagonal,
 * alone or with C-Down, C-Left, C-Up or C-Right, step from 23 degrees to 67,
 * 4.4 apart, and B held too gives the same angles longer: the extended up-B
 * angles, for the up-Bs that go farther with more tilt. Mod Y with B across
 * is a full tilt. scripts/upb_overlay_numbers.py has the same tables. */
static const s8 B0XX_Plain[][2] = { {80, 0}, {0, 80}, {56, 56} };
static const s8 B0XX_ModB[][2] = {
    {53, 0}, {0, 43}, {73, 31}, {70, 36}, {68, 42}, {59, 43}, {51, 43}, // Mod X
    {80, 0}, {0, 59}, {31, 73}, {36, 70}, {42, 68}, {47, 64}, {47, 57}, // Mod Y
};
static const s8 B0XX_Mod[][2] = {
    {53, 0}, {0, 43}, {59, 25}, {56, 29}, {63, 39}, {56, 41}, {49, 42}, // Mod X
    {27, 0}, {0, 59}, {25, 59}, {29, 56}, {39, 63}, {41, 56}, {51, 61}, // Mod Y
};
#define B0XX_SPOTS ((countof(B0XX_Plain) + countof(B0XX_ModB) + countof(B0XX_Mod)) * 4)

/* Where up-B with the stick at (x, y) 80ths, toward the stage and up, has to
 * start to end at the X, or coming down, at the snap, by the move's own rule
 * (as AimFromStick has it). False if that's outside the ring's span. */
static bool B0XXSpot(FighterData *ft, const Stick *stick, Vec2 target, Vec2 snap, float x, float y,
                     const RingSpan *ring, Vec2 *spot) {
    if (fabs(x) < stick->least_x)
        x = 0;
    if (fabs(y) < stick->least_y)
        y = 0;
    float length = sqrtf(x * x + y * y), tilt = length / STICK_UNITS;
    if (tilt > 1)
        tilt = 1;
    bool aimed = IsSpacie(ft) ? (fabs(x) + fabs(y)) / STICK_UNITS >= AimedThreshold(ft)
                              : tilt > AimedThreshold(ft);
    if (!aimed) {
        x = 0, y = 1, length = 1, tilt = 1;
    }
    float out = x / length, up = -y / length; // From center back to the start.
    float angle = atan2(up, out) / M_1DEGREE;
    if (angle > ring->top + 0.5f || angle < ring->bottom - 0.5f)
        return false;
    float distance = AimedDistance(ft, tilt);
    Vec2 center = up > 0 ? snap : target;
    *spot = (Vec2) { center.X + Outward() * out * distance, center.Y + up * distance };
    return true;
}

/* The wall's marks (wallride.h) at the B0XX's angles, up and toward the stage. */
static WallMarks WallB0XXMarks(FighterData *ft, float target_y) {
    static const struct { const s8 (*sticks)[2]; int count; } sets[] = {
        { B0XX_Plain, countof(B0XX_Plain) },
        { B0XX_ModB, countof(B0XX_ModB) },
    };
    WallMarks marks = { .count = 0 };
    // In order up the wall, so every other one can be staggered.
    float last = 0;
    for (;;) {
        Vec2 next = { 0, 0 };
        float least = 90;
        bool plain = false;
        for (int set = 0; set < (int)countof(sets); set++)
            for (int i = 0; i < sets[set].count; i++) {
                float x = sets[set].sticks[i][0], y = sets[set].sticks[i][1];
                float angle = x && y ? atan2(y, x) / M_1DEGREE : 0;
                if (angle <= last + 0.5f || angle >= least)
                    continue;
                float length = sqrtf(x * x + y * y);
                least = angle;
                next = (Vec2) { x / length, y / length };
                plain = set == 0;
            }
        if (least == 90)
            return marks;
        Wall_AddMark(&marks, &wall, ft, target_y, next, plain);
        last = least;
    }
}

static void FindWall(FighterData *ft) {
    wall = (WallRun) { 0 };
    wall_marks[0].count = wall_marks[1].count = 0;
    if (!IsSpacie(ft))
        return;
    Vec2 ledge = ledge_positions[side_idx];
    float target_y = ledge.Y - ft->coll_data.cliffgrab_y_offset;
    wall = Wall_Find(ledge, Outward());
    if (!wall.count)
        return;
    wall_marks[0] = Wall_StickMarks(&wall, ft, target_y);
    wall_marks[1] = WallB0XXMarks(ft, target_y);
}

static bool IsDrawn(Vec2 spot, const Vec2 *spots, int count) {
    for (int i = 0; i < count; i++) {
        float x = spot.X - spots[i].X, y = spot.Y - spots[i].Y;
        if (x * x + y * y < B0XX_SAME_SPOT * B0XX_SAME_SPOT)
            return true;
    }
    return false;
}

/* B0XX Angles: instead of the ring, a dot where each B0XX up-B angle has to
 * start: white with no modifier, blue with Mod X or Mod Y and B, and dim
 * without B where that's somewhere else (the teleports and Quick Attack go
 * less far). Spots that close together are one dot. */
static void DrawB0XXGuide(FighterData *ft, Vec2 target, Vec2 snap, const RingSpan *ring, bool on_top) {
    static const struct { const s8 (*sticks)[2]; int count; } sets[] = {
        { B0XX_Plain, countof(B0XX_Plain) },
        { B0XX_ModB, countof(B0XX_ModB) },
        { B0XX_Mod, countof(B0XX_Mod) },
    };
    const GXColor colors[] = { White, Blue, DimBlue };
    static Vec2 spots[B0XX_SPOTS];
    static u8 kinds[B0XX_SPOTS];
    Stick stick = GetStick();
    int count = 0;
    for (int set = 0; set < (int)countof(sets); set++)
        for (int i = 0; i < sets[set].count; i++)
            for (int sx = 1; sx >= -1; sx -= 2)
                for (int sy = 1; sy >= -1; sy -= 2) {
                    Vec2 spot;
                    float x = sx * sets[set].sticks[i][0], y = sy * sets[set].sticks[i][1];
                    if (!B0XXSpot(ft, &stick, target, snap, x, y, ring, &spot) || IsDrawn(spot, spots, count))
                        continue;
                    spots[count] = spot;
                    kinds[count++] = set;
                }
    // Dim first, so the brighter dots draw over it.
    for (int set = countof(sets) - 1; set >= 0; set--) {
        int dots = 0;
        for (int i = 0; i < count; i++)
            dots += kinds[i] == set;
        if (!dots)
            continue;
        event_vars->GFX_Start(dots, (GFX_Params) { .shape = GX_POINTS, .size = B0XX_DOT_SIZE, .no_depth = on_top });
        for (int i = 0; i < count; i++)
            if (kinds[i] == set)
                GFX_AddVtx(spots[i].X, spots[i].Y, 0, colors[set]);
    }
}

/* What to aim at from the launch: the snap when coming down onto the ledge from
 * above it, else the X. */
static Vec2 AimTarget(void) {
    return upb.launch.Y > attempt.snap.Y ? attempt.snap : attempt.target;
}

static GXColor ZipColor(float miss) { return miss <= 1 ? Green : miss <= ZIP_CLOSE ? Yellow : Red; }

/* A first zip that needs another: how close the best second one from its end gets, and that one. */
static GXColor FirstZipColor(FighterData *ft, Vec2 *end, ZipAim *second) {
    ZipLedge ledge = Zip_Ledge(ft);
    Stick stick = GetStick();
    *end = Zip_Bend(ft, upb.launch, upb.aim, upb.tilt);
    *second = Zip_Second(ft, &stick, &ledge, *end, upb.aim, 0);
    return ZipColor(second->miss);
}

// The second zip along the stick, or the one that came out. Red if the game won't take it.
static GXColor SecondZipColor(FighterData *ft, Vec2 *end) {
    ZipLedge ledge = Zip_Ledge(ft);
    Vec2 at;
    *end = Zip_Stop(ft, upb.launch, upb.aim, upb.tilt, true);
    if (upb.zip == ZIP_SECOND && (upb.no_aim || !Zip_Turns(ft, upb.first_aim, upb.aim, 0)))
        return Red;
    return ZipColor(Zip_Misses(ft, &ledge, upb.launch, upb.aim, upb.tilt, true, &at));
}

/* Green when the travel crosses the grab box on its way down, or, level or
 * rising, ends with the ledge in reach; yellow when close (coming down, that
 * includes ending just above the box and falling into it); red otherwise. Up
 * the stage's side, only the height it ends at matters. */
static GXColor AimColor(FighterData *ft) {
    Vec2 zip_end;
    ZipAim second;
    if (upb.zip == ZIP_FIRST)
        return FirstZipColor(ft, &zip_end, &second);
    if (upb.rides) {
        float over = upb.launch.Y + upb.aim.Y * upb.distance - Wall_AimY(attempt.target.Y);
        return fabs(over) <= WALL_AIM_ROOM ? Green : over > -WALL_AIM_LOWEST && over <= WALL_AIM_ROOM * 2 ? Yellow : Red;
    }
    Vec2 end = { upb.launch.X + upb.aim.X * upb.distance, upb.launch.Y + upb.aim.Y * upb.distance };
    bool down = upb.aim.Y < 0;
    if (down && CrossesGrabBox(ft, upb.launch, end))
        return Green;
    // Coming down, from what the white line aims at; else from the X.
    Vec2 target = down ? AimTarget() : attempt.target;
    Vec2 to_target = { target.X - upb.launch.X, target.Y - upb.launch.Y };
    float along = upb.distance;
    if (down) {
        along = to_target.X * upb.aim.X + to_target.Y * upb.aim.Y;
        if (along < 0) along = 0;
        if (along > upb.distance) along = upb.distance;
    }
    float miss_x = upb.launch.X + upb.aim.X * along - target.X;
    float miss_y = upb.launch.Y + upb.aim.Y * along - target.Y;
    float miss = sqrtf(miss_x * miss_x + miss_y * miss_y);
    float tolerance = ft->coll_data.cliffgrab_height * 0.5f;
    if (tolerance < 3) tolerance = 3;
    return !down && miss <= tolerance ? Green : miss <= tolerance * 3 ? Yellow : Red;
}

/* Fox's and Falco's ECB at the end of the Firefox and Firebird travel, from
 * posing SpecialHi pitched to the travel angle, as ftFox_SpecialHi_RotateModel
 * turns XRotN: its bottom, above their position, and the height of its sides,
 * which are at the game's 2-unit minimum from about 60 degrees up, where they
 * start to matter. The line they give is within 0.3 (Fox) and 0.6 (Falco) of
 * every angle's own ECB. See "The landing line" in
 * notes/UPB-SWEETSPOT-RESEARCH.md. */
#define ECB_MIN_SIDE 2
typedef struct LandingECB {
    float bottom, side_y;
} LandingECB;

static const LandingECB *GetLandingECB(FighterData *ft) {
    static const LandingECB fox = { 2.2f, 6.8f }, falco = { 2.5f, 7.6f };
    return ft->kind == FTKIND_FOX ? &fox : ft->kind == FTKIND_FALCO ? &falco : 0;
}

/* How high above the ledge your position has to be as the travel crosses the
 * ledge's x, `rise` degrees above level toward the stage, for it to carry you
 * over the corner without touching it: the ECB's bottom clears it, and on steep
 * angles its side, which reaches the wall first, has to as well. */
static float LandingClearance(const LandingECB *ecb, float rise) {
    float clearance = -ecb->bottom;
    if (rise > 0) {
        float a = rise * M_1DEGREE;
        float side = ECB_MIN_SIDE * sin(a) / cos(a) - ecb->side_y;
        if (side > clearance)
            clearance = side;
    }
    return clearance;
}

/* The landing line from ring angle `from` down to `to` (ring angles as for the
 * ring): where up-B has to start for the travel, aimed back the other way, to
 * cross the ledge's x just high enough to clear it. */
static void DrawLandingArc(FighterData *ft, const LandingECB *ecb, float from, float to) {
    Vec2 ledge = ledge_positions[side_idx];
    float travel = AimedDistance(ft, 1), outward = Outward();
    int steps = (int)((from - to) / ARC_STEP) + 1;
    event_vars->GFX_Start(steps + 1, (GFX_Params) { .shape = GX_LINESTRIP, .size = 10, .no_depth = true });
    for (int i = 0; i <= steps; i++) {
        float angle = from - (from - to) * i / steps, a = angle * M_1DEGREE;
        float y = ledge.Y + LandingClearance(ecb, -angle);
        GFX_AddVtx(ledge.X + outward * cos(a) * travel, y + sin(a) * travel, 0, Pink);
    }
}

/* Landing Line, for Fox and Falco: the lowest you can up-B from and still land
 * on the stage, for each angle the stick can aim up toward it, and straight
 * across, with a tick. Above it, aim just over the ledge and the travel itself
 * carries you over. That leaves out what's left of your speed after it and
 * wallriding up the stage's side, so it's the safe line. */
static void DrawLandingLine(FighterData *ft) {
    const LandingECB *ecb = GetLandingECB(ft);
    if (!ecb || !Options_Main[OPT_LANDING].val)
        return;
    Stick stick = GetStick();
    RingSpan quarter = { 0, -90 }; // Up toward the stage, from below to level.
    float from, to;
    if (Quarter(&stick, 0, &quarter, &from, &to))
        DrawLandingArc(ft, ecb, from, to);
    DrawLandingArc(ft, ecb, STRAIGHT_ARC, -STRAIGHT_ARC);
    Vec2 ledge = ledge_positions[side_idx];
    float travel = AimedDistance(ft, 1), outward = Outward(), y = ledge.Y + LandingClearance(ecb, 0);
    event_vars->GFX_Start(2, (GFX_Params) { .shape = GX_LINES, .size = 12, .no_depth = true });
    GFX_AddVtx(ledge.X + outward * (travel - LEVEL_TICK), y, 0, Pink);
    GFX_AddVtx(ledge.X + outward * (travel + LEVEL_TICK), y, 0, Pink);
}

// From the launch to the stage's side, and up it.
static void DrawRide(Vec2 contact, Vec2 end, GXColor color, int width) {
    DrawLine(upb.launch, contact, color, width, true);
    DrawLine(contact, end, color, width, true);
}

/* Quick Attack when it takes both zips. In white, the way to go: the first zip, the bend and the second, and nothing if
 * none makes it. Along the stick, the zip you're aiming, and as you aim the first, a thin line for the second it would
 * need. The first one you took stays. */
static void DrawZips(FighterData *ft) {
    Vec2 end;
    ZipAim second;
    if (upb.zip == ZIP_FIRST) {
        if (upb.has_need) {
            DrawLine(upb.launch, upb.bend, White, 8, false);
            DrawLine(upb.bend, upb.need_end, White, 8, false);
            DrawDot(upb.bend, White, false);
        }
        GXColor color = FirstZipColor(ft, &end, &second);
        if (color.g)
            DrawLine(end, second.at, color, 6, false);
        DrawLine(upb.launch, end, color, 12, false);
        DrawDot(end, color, false);
        return;
    }
    DrawLine(upb.first_launch, upb.bend, upb.first_color, 12, false);
    DrawDot(upb.bend, upb.first_color, false);
    if (upb.zip == ZIP_MISSED)
        return;
    if (upb.has_need)
        DrawLine(upb.bend, upb.need_end, White, 8, false);
    if (upb.zip == ZIP_SECOND && upb.no_aim)
        return;
    GXColor color = SecondZipColor(ft, &end);
    DrawLine(upb.launch, end, color, 12, false);
    DrawDot(end, color, false);
}

static void DrawAimedGuide(FighterData *ft) {
    // Fox and Falco can recover from under the stage, so their marks carry on
    // under it, drawn over the stage. The rest get the offstage half.
    bool spacie = IsSpacie(ft);
    RingSpan ring = UpB_Span(ft);
    Vec2 target = attempt.target, snap = attempt.snap;
    DrawLandingLine(ft);
    if (Options_Main[OPT_B0XX].val)
        DrawB0XXGuide(ft, target, snap, &ring, spacie);
    else
        UpB_DrawRing(ft, target, snap, Outward(), &UpB_Colors);
    DrawSnapBar(snap, White);
    int b0xx = Options_Main[OPT_B0XX].val != 0;
    Wall_DrawMarks(&wall_marks[b0xx], &wall, b0xx);
    if (!upb.aiming)
        return;
    if (upb.zip != ZIP_ONLY) {
        DrawZips(ft);
        return;
    }
    if (upb.needs_ride)
        DrawRide(upb.need_contact, Wall_At(&wall, upb.need_contact, Wall_AimY(target.Y)), White, 8);
    else
        DrawLine(upb.launch, upb.has_need ? upb.need_end : AimTarget(), White, 8, spacie);
    Vec2 end = { upb.launch.X + upb.aim.X * upb.distance, upb.launch.Y + upb.aim.Y * upb.distance };
    GXColor color = AimColor(ft);
    if (upb.rides) {
        end = Wall_At(&wall, upb.contact, end.Y);
        DrawRide(upb.contact, end, color, 12);
    } else {
        DrawLine(upb.launch, end, color, 12, spacie);
    }
    DrawDot(end, color, spacie);
}

static void DrawPathGuide(FighterData *ft, const UpBInfo *info, Vec2 target) {
    DrawPathStarts(ft, info, target, Outward(), &UpB_Colors);
    if (!upb.used)
        return;
    if (upb.path_set) {
        DrawLine(upb.start, upb.path_end, Yellow, 12, false);
        DrawDot(upb.path_end, Yellow, false);
    }
    DrawCross(upb.start, TARGET_SIZE, Yellow);
}

// Once a frame: the match camera renders every GX link in passes 0, 1 and 2,
// and the gap fill is translucent, so drawing it in each would stack it.
static void Draw_Guides(GOBJ *gobj, int pass) {
    if (pass != 2 || !Options_Main[OPT_GUIDES].val || !attempt.has_target)
        return;
    GOBJ *hmn = Fighter_GetGObj(0);
    FighterData *ft = hmn->userdata;
    const UpBInfo *info = GetUpBInfo(ft);

    COBJ *cur_cam = COBJ_GetCurrent();
    CObj_SetCurrent(*stc_matchcam_cobj);

    // A line out from each ledge, like Side-B's.
    event_vars->GFX_Start(4, (GFX_Params) { .shape = GX_LINES, .size = 16 });
    GFX_AddVtx(ledge_positions[0].X, ledge_positions[0].Y, 0, White);
    GFX_AddVtx(ledge_positions[0].X - 100, ledge_positions[0].Y, 0, White);
    GFX_AddVtx(ledge_positions[1].X, ledge_positions[1].Y, 0, White);
    GFX_AddVtx(ledge_positions[1].X + 100, ledge_positions[1].Y, 0, White);

    if (info && info->guide == GUIDE_AIMED)
        DrawAimedGuide(ft);
    else if (info && info->guide == GUIDE_PATH)
        DrawPathGuide(ft, info, attempt.target);
    DrawCross(attempt.target, TARGET_SIZE, White);

    CObj_SetCurrent(cur_cam);
}

static void DrawHUD(GOBJ *gobj, int pass) {
    if (pass != 2)
        return;
    static char last_text[24], rate_text[24], angle_text[24];
    if (stats.last == RESULT_SWEETSPOT)
        sprintf(last_text, "Sweetspot %df", stats.last_frames);
    else
        sprintf(last_text, "%s", Result_Text[stats.last]);
    if (stats.total)
        sprintf(rate_text, "%d/%d (%.1f%%)", stats.successes, stats.total,
                100.f * stats.successes / stats.total);
    else
        sprintf(rate_text, "-");
    static const char *labels[] = {"Last Attempt", "Success Rate", "Held / Need"};
    const char *info[] = { last_text, rate_text, angle_text };

    // Aimed up-Bs add the angle you're holding and the one the ledge needs.
    FighterData *ft = Fighter_GetGObj(0)->userdata;
    const UpBInfo *upb_info = GetUpBInfo(ft);
    int rows = upb_info && upb_info->guide == GUIDE_AIMED ? 3 : 2;
    if (upb.aiming && attempt.has_target) {
        Vec2 at = AimTarget();
        Vec2 need = upb.needs_ride ? upb.need : (Vec2) { at.X - upb.launch.X, at.Y - upb.launch.Y };
        if (upb.has_need)
            need = upb.need;
        if (upb.zip == ZIP_ONLY || upb.has_need)
            sprintf(angle_text, "%d / %d", Degrees(upb.aim), Degrees(need));
        else
            sprintf(angle_text, "%d / -", Degrees(upb.aim));
    } else {
        sprintf(angle_text, "-");
    }
    event_vars->HUD_DrawInfoPanel(labels, info, rows);
}

// Reset -----------------------------------------------------------------

static void Reset(int new_side) {
    side_idx = new_side;
    event_vars->Savestate_Load_v1(event_vars->savestate, Savestate_Silent);
    attempt = (struct attempt) { 0 };
    upb = (struct upb) { 0 };
    marth = (struct marth) { 0 };
    reset_timer = 0;

    GOBJ *hmn = Fighter_GetGObj(0);
    FighterData *hmn_data = hmn->userdata;
    Options_Main[OPT_LANDING].disable = !GetLandingECB(hmn_data); // Fox and Falco only.
    FindWall(hmn_data);

    float outward = Outward();
    Vec2 spot = PlatformSpot(hmn_data, ledge_positions[side_idx], outward);
    float x = spot.X, y = spot.Y;
    attempt.midair = Options_Main[OPT_START].val == START_MIDAIR;
    int hitstun = ChosenHitstun();
    bool tumble = ChosenTumbles();
    if (attempt.midair)
        PlaceInAir(hmn, x, y, -outward, hitstun, tumble);
    else
        PlaceOnPlatform(hmn, x, y, -outward);
    GOBJ *hmn_sub = Fighter_GetSubcharGObj(0, 1);
    if (hmn_sub && hmn_data->flags.has_follower) {
        float nana_x = x - outward * NANA_PLATFORM_GAP;
        if (attempt.midair)
            PlaceInAir(hmn_sub, nana_x, y, -outward, hitstun, tumble);
        else
            PlaceOnPlatform(hmn_sub, nana_x, y, -outward);
        SeedFollower(hmn_sub, hmn);
    }

    float dmg = 50 * HSD_Randf() + 50;
    hmn_data->dmg.percent = dmg;
    Fighter_SetHUDDamage(hmn_data->ply, dmg);

    GOBJ *cpu = Fighter_GetGObj(1);
    PlaceMarth(cpu);
    StartMarth(cpu);
}

// Event -----------------------------------------------------------------

static void Exit(GOBJ *menu) {
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

static void StageSwap_BeforeRestart(void) {
    UpBCarry *carry = event_vars->carry_store(UPB_CARRY_TAG, sizeof(UpBCarry));
    if (!carry)
        return;
    carry->side = side_idx;
    carry->tipper_reach = tipper_reach;
    carry->stats = stats;
    carry->start = Options_Main[OPT_START].val;
    carry->knockback = Options_Main[OPT_KNOCKBACK].val;
    carry->knockback_angle = Options_Main[OPT_KNOCKBACK_ANGLE].val;
}

void Event_Init(GOBJ *gobj) {
    restarting = false;
    Options_Main[OPT_GUIDES].val = Options_Main[OPT_GUIDES].val_prev =
        TM_GetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_GUIDES);
    Options_Main[OPT_B0XX].val = Options_Main[OPT_B0XX].val_prev =
        TM_GetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_B0XX);
    Options_Main[OPT_LANDING].val = Options_Main[OPT_LANDING].val_prev =
        TM_GetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_LANDING);
    Options_Main[OPT_MARTH].val = Options_Main[OPT_MARTH].val_prev =
        TM_GetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_MARTH);
    Options_Main[OPT_CAMERA].val = Options_Main[OPT_CAMERA].val_prev =
        TM_GetSetting(TM_SETTING_UPB_SWEETSPOT, TM_UPB_CAMERA);
    const UpBCarry *carry = event_vars->carry_take(UPB_CARRY_TAG, sizeof(UpBCarry));
    if (carry) {
        side_idx = carry->side;
        tipper_reach = carry->tipper_reach;
        stats = carry->stats;
        Options_Main[OPT_START].val = Options_Main[OPT_START].val_prev = carry->start;
        Options_Main[OPT_KNOCKBACK].val = Options_Main[OPT_KNOCKBACK].val_prev = carry->knockback;
        Options_Main[OPT_KNOCKBACK_ANGLE].val = Options_Main[OPT_KNOCKBACK_ANGLE].val_prev = carry->knockback_angle;
    }
    ChangeKnockback(0, Options_Main[OPT_KNOCKBACK].val);
    GetLedgePositions(ledge_positions);
    StageSwap_Init();
    // Fighters fall far below the stage here, so Zoomed Out also keeps the
    // bottom blast zone in view, as in Edgeguard. The draw GObj's cleanup
    // restores the stage's camera when the match ends.
    ZoomCamera_Init(Options_Main[OPT_CAMERA].val, 1);
    GObj_AddGXLink(gobj, DrawHUD, GXLINK_HUD, 80);
    GOBJ *draw_gobj = GObj_Create(0, 0, 0);
    GObj_AddUserData(draw_gobj, 0, ZoomCamera_Restore, &ZoomCamera_Normal);
    // After the stage and fighters, or they'd paint over what's drawn on top.
    GObj_AddGXLink(draw_gobj, Draw_Guides, MATCHGX_EFFECT, 255);
}

void Event_Think(GOBJ *menu) {
    if (restarting)
        return;
    if (event_vars->game_timer == 1) {
        // Only the six legal stages: anything else restarts on Battlefield.
        if (!IsLegalStage()) {
            restarting = true;
            event_vars->restart_on_stage(GRKINDEXT_BATTLE);
            return;
        }
        event_vars->Savestate_Save_v1(event_vars->savestate, Savestate_Silent);
        Reset(side_idx);
    }

    if (reset_timer == 1)
        Reset(side_idx);
    else if (reset_timer > 1)
        reset_timer--;

    GOBJ *hmn = Fighter_GetGObj(0);
    FighterData *hmn_data = hmn->userdata;
    GOBJ *cpu = Fighter_GetGObj(1);
    FighterData *cpu_data = cpu->userdata;

    // D-pad left/right resets on that ledge, without counting the attempt.
    if (hmn_data->input.down & HSD_BUTTON_DPAD_LEFT)
        Reset(0);
    else if (hmn_data->input.down & HSD_BUTTON_DPAD_RIGHT)
        Reset(1);

    if (hmn_data->flags.dead) {
        CountAttempt(RESULT_FELL);
        Reset(side_idx);
    }

    Fighter_ZeroCPUInputs(cpu_data);
    ZoomCamera_Follow((hmn_data->phys.pos.X + cpu_data->phys.pos.X) * 0.5f);
    MarthThink(cpu);

    // The target settles while you stand on the platform, then stays put.
    // Starting in midair, it's set once.
    int state = hmn_data->state_id;
    if (state == ASID_REBIRTH || state == ASID_REBIRTHWAIT || !attempt.has_target)
        SetTargets(hmn_data);
    if (state == ASID_REBIRTH || state == ASID_REBIRTHWAIT)
        return;
    EndRespawnInvincibility(hmn_data);
    GOBJ *hmn_sub = Fighter_GetSubcharGObj(0, 1);
    bool follower = hmn_sub && hmn_data->flags.has_follower;
    if (follower)
        EndRespawnInvincibility(hmn_sub->userdata);
    // Off the platform, with the Knockback rows' knockback, whatever you left
    // it with, or as a midair start begins. Nana gets it too, so she stays
    // with Popo.
    if (!attempt.launched) {
        attempt.launched = true;
        Vec2 kb = ChosenKnockback();
        if (kb.X || kb.Y) {
            SetKnockback(hmn_data, kb);
            if (follower)
                SetKnockback(hmn_sub->userdata, kb);
        }
    }

    const UpBInfo *info = GetUpBInfo(hmn_data);
    if (info && !upb.used && state >= info->first && state <= info->last) {
        upb.used = true;
        upb.start = (Vec2) { hmn_data->phys.pos.X, hmn_data->phys.pos.Y };
    }
    if (upb.used) {
        upb.frames++;
        if (info)
            TrackAim(hmn_data, info);
    }

    if (attempt.done)
        return;
    if (upb.used)
        TrackPathAngle(hmn_data, info);
    if (state == ASID_CLIFFCATCH) {
        Finish(cpu, upb.used ? RESULT_SWEETSPOT : RESULT_NO_UPB,
               upb.used ? RESET_SUCCESS : RESET_FAILURE);
    } else if (state >= ASID_DAMAGEHI1 && state <= ASID_DAMAGEFLYROLL) {
        Finish(cpu, RESULT_HIT, RESET_FAILURE);
    } else if (hmn_data->phys.air_state == 0) {
        Finish(cpu, upb.used ? RESULT_LANDED : RESULT_NO_UPB, RESET_FAILURE);
    }
}

EventMenu *Event_Menu = &Menu_Main;
