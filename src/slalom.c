#include "../MexTK/mex.h"
#include "events.h"

#define Pole_MaxDistance 30.f
#define Pole_MinDistance 10.f
#define Pole_Scale (Vec3) {0.15f, 1.0f, 0.15f}
#define Pole_ScaleQueued (Vec3) {0.1f, 0.2f, 0.1f}
#define PoleJOBJ_Aura 3

static Text *hud_score_text, *hud_best_text;
int high_score, pole_counter;
static int reset_clock;

static GXColor text_gold = {255, 211, 0, 255};
static GXColor text_white = {255, 255, 255, 255};

static GOBJ *active_pole_gobj;
static GOBJ *next_pole_gobj;

static void Pole_ChangeState(GOBJ *pole_gobj, int state);
static void Pole_Think(GOBJ *pole_gobj);
static GOBJ *Pole_Spawn(void);
static void Pole_QueueNext(void);

static void StartFreePractice(GOBJ *menu);
static void ChangeOSDs(GOBJ *menu, int value);
static void Slalom_ResetSettings(GOBJ *menu);

static void Exit(GOBJ *menu) {
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

static void Retry(GOBJ *menu) {
    Memcard_SaveIfChanged();
    stc_match->end_kind = MATCHENDKIND_RETRY;
    stc_match->state = 3;
    Match_EndVS();
}

enum PoleState {
    PoleState_Spawn,
    PoleState_Wait,
    PoleState_Despawn,
};

typedef struct PoleData {
    int state;
    Vec3 pos;
    float side;
    int line_index;
    CmSubject *cam;
} PoleData;

static struct WavedashAssets {
    JOBJDesc *hud;
    void **hudmatanim;
    JOBJDesc *pole_jobj;
    void **pole_jointanim;
    void **pole_matanim;
} *assets;

enum options_main {
    OPT_RETRY,
    OPT_FREEPRACTICE,
    OPT_OSDS,
    OPT_DEFAULTS,
    OPT_EXIT,

    OPT_COUNT
};

static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_FUNC,
        .name = "Retry",
        .desc = { "Retry this event. Or, press Z while paused." },
        .OnSelect = Retry
    },
    {
        .kind = OPTKIND_FUNC,
        .name = "Enable Free Practice",
        .desc = { "Start Free Practice mode: no time limit, the",
                  "clock counts up and no high score is saved." },
        .OnSelect = StartFreePractice
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Run-Crouch-Dash-Turn OSDs",
        .desc = { "Crouch Frames counts your crouch until you",
                  "dash forward, and Dashback Frames that dash",
                  "until you dash back. Cyan is the earliest:",
                  "8f and 5f. Defaults Off. This setting is saved." },
        .OnChange = ChangeOSDs,
    },
    {
        .kind = OPTKIND_FUNC, .name = "Reset Event Settings",
        .desc = {"Restore defaults and restart in timed mode.", "Global Settings and other events are unchanged."},
        .OnSelect = Slalom_ResetSettings,
    },
    {
        .kind = OPTKIND_FUNC,
        .name = "Exit",
        .desc = { "Return to the Event Select Screen." },
        .OnSelect = Exit,
    },
};

static EventMenu Menu_Main = {
    .on_exit = Exit,
    .name = "Slalom",
    .option_num = countof(Options_Main),
    .options = Options_Main,
};

/* Free Practice is saved, so a retry or the next visit keeps it. Reset Event
 * Settings turns it off. */
static void EnterFreePractice(void) {
    reset_clock = 1;
    Options_Main[OPT_FREEPRACTICE].disable = 1;
    stc_match->match.timer = MATCH_TIMER_COUNTUP;
}

static void StartFreePractice(GOBJ *menu) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_FREE_PRACTICE, 1);
    /* Switching mid-run restarts so the HUD clock drops its final 5-4-3-2-1
     * display. Event_Init enters Free Practice from the saved setting. */
    Retry(menu);
}

static void ChangeOSDs(GOBJ *menu, int value) { TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_RCDT_OSDS, value); }

static void Slalom_ResetSettings(GOBJ *menu) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_FREE_PRACTICE, 0);
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_RCDT_OSDS, 0);
    /* Restart to bring back the 60 second run. Scores are unchanged. */
    Retry(menu);
}

static int FreePractice(void) { return stc_match->match.timer == MATCH_TIMER_COUNTUP; }

/* Run-Crouch-Dash-Turn OSDs (T13): Crouch Frames, how long a crouch lasted
 * before you dashed forward out of it, and Dashback Frames, how long that dash
 * lasted before you dashed back. Running on out of the dash shows nothing.
 *
 * Both come from TM's state history (FighterData.TM), so they don't depend on
 * when this think runs among the fighter's procs: a state's count starts at 0
 * when it's entered and goes up once a frame in the animation pass, after its
 * Anim callback and before its IASA (IncFrameCounts.asm), and the states left
 * and their counts are kept in state_prev and state_prev_frames.
 *
 * Down out of a run stops it in RunBrake first (Run's IASA brakes once the
 * stick's x is under PlCo's 0x58, 0.625; it has no crouch check of its own),
 * and RunBrake's IASA crouches when the stick is under 0x90, -0.6875, so a
 * crouch out of a run starts there, at the earliest 1 frame. A dash has no
 * crouch check at all: down does nothing until it ends into Wait or a run.
 * Squat, the crouch's startup, can't dash either: only SquatWait's IASA checks
 * for one (ftCo_Dash_CheckInput), and RunBrake's only jumps, turns or crouches.
 * Squat's animation, 8 frames for every character, moves to SquatWait in the
 * Anim callback when it ends, so the earliest dash is in SquatWait's first
 * count: Squat's 7 and 1, 8 frames, and 9 with RunBrake's 1. A dash out of a
 * crouch is a smash dash, whose IASA can't dash back while its frame is at
 * most PlCo's 0x44 (4.0), so the earliest dashback is at the dash's 5th count.
 * A dash back out of the crouch is a smash turn, not a dash, so it shows
 * neither. */
#define RCDT_OFFSET_X 85 /* Each OSD's center, either side of the screen's. */
enum { RCDT_CROUCH, RCDT_DASHBACK, RCDT_COUNT };
static Text *rcdt_text[RCDT_COUNT];
static struct {
    int state, frame; /* The state the think last saw, and its count. */
    int dash;         /* In the dash out of a crouch, until it ends. */
    int result[RCDT_COUNT], best[RCDT_COUNT]; /* Frames, or -1 for none yet. */
    unsigned restore_serial;
} rcdt;

/* osd_style.c's timing colors (OSD_TimingColorFor, which only eventMenu.dat
 * has): the earliest cyan, then green and yellow, and red for later. */
static GXColor rcdt_colors[] = {{0, 255, 255, 255}, {141, 255, 110, 255}, {255, 240, 0, 255}, {255, 162, 186, 255}};

/* The crouch just left, from the newest state back to the RunBrake that
 * started it out of a run, if one did: its frames, and the earliest it could
 * have dashed, SquatWait's first count after Squat and RunBrake's first. */
static int CrouchFrames(FighterData *ft, int *best) {
    int n = countof(ft->TM.state_prev), i = 0, total = 0;
    *best = 1;
    while (i < n && ft->TM.state_prev[i] == ASID_SQUATWAIT) total += ft->TM.state_prev_frames[i++];
    if (i < n && ft->TM.state_prev[i] == ASID_SQUAT) {
        total += ft->TM.state_prev_frames[i];
        *best += ft->TM.state_prev_frames[i++];
        if (i < n && ft->TM.state_prev[i] == ASID_RUNBRAKE) {
            total += ft->TM.state_prev_frames[i];
            *best += 1;
        }
    }
    return total;
}

#if TM_DEBUG
/* Logs the states a dash came out of, newest first, with their counts, so a
 * crouch-dash that shows nothing can be checked in the console. */
static void LogDash(FighterData *ft) {
    static const struct { int state; const char *name; } names[] = {
        {ASID_WAIT, "Wait"},   {ASID_TURN, "Turn"},           {ASID_TURNRUN, "TurnRun"},
        {ASID_DASH, "Dash"},   {ASID_RUN, "Run"},             {ASID_RUNBRAKE, "RunBrake"},
        {ASID_SQUAT, "Squat"}, {ASID_SQUATWAIT, "SquatWait"}, {ASID_SQUATRV, "SquatRv"},
    };
    char line[128], *at = line;
    at += sprintf(at, "Slalom: Dash");
    for (int i = 0; i < 4; ++i) {
        int state = ft->TM.state_prev[i], n = 0;
        while (n < (int)countof(names) && names[n].state != state) ++n;
        if (n < (int)countof(names)) at += sprintf(at, " < %s %d", names[n].name, ft->TM.state_prev_frames[i]);
        else at += sprintf(at, " < state %d %d", state, ft->TM.state_prev_frames[i]);
    }
    TMLOG("%s\n", line);
}
#endif

static void RCDT_Track(FighterData *ft) {
    int state = ft->state_id, frame = ft->TM.state_frame;
    /* A new state, or the same one entered again (a dash's count starts over). */
    int entered = state != rcdt.state || frame < rcdt.frame;
    rcdt.state = state;
    rcdt.frame = frame;
    /* A restored state isn't a transition. */
    unsigned serial = event_vars->get_restore_serial();
    if (serial != rcdt.restore_serial) {
        rcdt.restore_serial = serial;
        rcdt.dash = 0;
        return;
    }
    if (!entered) return;
#if TM_DEBUG
    if (state == ASID_DASH && ft->TM.state_prev[0] != ASID_TURN) LogDash(ft);
#endif
    if (state == ASID_DASH && ft->TM.state_prev[0] == ASID_SQUATWAIT) {
        rcdt.result[RCDT_CROUCH] = CrouchFrames(ft, &rcdt.best[RCDT_CROUCH]);
        rcdt.result[RCDT_DASHBACK] = -1;
        rcdt.dash = 1;
        return;
    }
    if (!rcdt.dash) return;
    rcdt.dash = 0;
    /* A dashback is the smash turn out of the dash, which the think sees in
     * Turn or, if it has already dashed, just before. Anything else ends the
     * dash with no result. */
    int i = state == ASID_TURN ? 0 : ft->TM.state_prev[0] == ASID_TURN ? 1 : -1;
    if (i >= 0 && ft->TM.state_prev[i] == ASID_DASH) {
        rcdt.result[RCDT_DASHBACK] = ft->TM.state_prev_frames[i];
        rcdt.best[RCDT_DASHBACK] = (int)(*stc_ftcommon)->x44 + 1;
    }
}

static void RCDT_Show(int hidden) {
    for (int i = 0; i < RCDT_COUNT; ++i) {
        Text *text = rcdt_text[i];
        if (!text) continue;
        text->hidden = hidden || !Options_Main[OPT_OSDS].val;
        int frames = rcdt.result[i], late = frames - rcdt.best[i];
        if (frames < 0) Text_SetText(text, 1, "-");
        else Text_SetText(text, 1, "%df", frames);
        Text_SetColor(text, 1, frames < 0 ? &text_white : &rcdt_colors[late >= 0 && late < 3 ? late : 3]);
    }
}

// Pole functions

static int Pole_CheckArea(int line, Vec3 *pos, float x_offset, int *ret_line, Vec3 *ret_pos, Vec3 *ret_slope) {
    return GrColl_CrawlGround(line, pos, ret_line, ret_pos, 0, ret_slope, x_offset, 0);
}

static void Pole_QueueNext(void) {
    if (active_pole_gobj)
        Pole_ChangeState(active_pole_gobj, PoleState_Despawn);

    if (next_pole_gobj) {
        JOBJ *pole_jobj = next_pole_gobj->hsd_object;
        pole_jobj->scale = Pole_Scale;
    }

    active_pole_gobj = next_pole_gobj;
    next_pole_gobj = Pole_Spawn();
}

static GOBJ *Pole_Spawn(void) {
    GOBJ *hmn = Fighter_GetGObj(0);
    FighterData *hmn_data = hmn->userdata;

    Vec3 ray_angle;
    Vec3 ray_pos;
    int ray_index;
    
    if (hmn_data->coll_data.ground_index == -1)
        return 0;


    Vec3 source_pos;
    float check_direction;
    if (active_pole_gobj) {
        PoleData *active_data = active_pole_gobj->userdata;
        source_pos = active_data->pos;
        check_direction = -active_data->side;
        
        // move away from sides
        if (source_pos.X >  60.f) source_pos.X -= 10.f;
        if (source_pos.X < -60.f) source_pos.X += 10.f;
    } else {
        source_pos = hmn_data->phys.pos;
        check_direction = HSD_Randi(2) ? -1.f : 1.f;
    }

    // begin looking for valid ground at a random distance
    for (;;)
    {
        // random distance
        float max = Pole_MaxDistance;
        float min = Pole_MinDistance;
        float distance = HSD_Randf() * (max - min) + min;
        float x = distance * check_direction;

        // check if valid
        int ok = Pole_CheckArea(hmn_data->coll_data.ground_index, &source_pos, x, &ray_index, &ray_pos, &ray_angle);
        if (ok) break;

        check_direction = -check_direction;
    }

    // create pole gobj
    GOBJ *pole_gobj = GObj_Create(10, 11, 0);

    // pole data
    PoleData *pole_data = calloc(sizeof(PoleData));
    pole_data->side = check_direction;
    GObj_AddUserData(pole_gobj, 4, HSD_Free, pole_data);

    // add proc
    GObj_AddProc(pole_gobj, Pole_Think, 16);

    // create jobj
    JOBJ *pole_jobj = JOBJ_LoadJoint(assets->pole_jobj);
    GObj_AddObject(pole_gobj, 3, pole_jobj);
    GObj_AddGXLink(pole_gobj, GXLink_Common, 5, 0);

    // scale pole
    pole_jobj->scale = Pole_ScaleQueued;

    // move pole
    pole_jobj->trans.X = ray_pos.X;
    pole_jobj->trans.Y = ray_pos.Y;
    pole_jobj->trans.Z = ray_pos.Z;

    // adjust rotation based on line slope
    JOBJ *aura_jobj;
    JOBJ_GetChild(pole_jobj, &aura_jobj, PoleJOBJ_Aura, -1);
    aura_jobj->rot.Z = -atan2(ray_angle.X, ray_angle.Y);

    // create camera box
    CmSubject *cam = CameraSubject_Alloc();
    cam->boundleft_proj = -10;
    cam->boundright_proj = 10;
    cam->boundtop_proj = 10;
    cam->boundbottom_proj = -10;

    // update camerabox position
    cam->cam_pos.X = pole_jobj->trans.X;
    cam->cam_pos.Y = pole_jobj->trans.Y + 15;
    cam->cam_pos.Z = pole_jobj->trans.Z;

    // init pole data
    Pole_ChangeState(pole_gobj, PoleState_Spawn); // enter spawn state
    pole_data->cam = cam;                          // save camera
    pole_data->line_index = ray_index;             // save line index
    pole_data->pos = ray_pos;                      // save position

    return pole_gobj;
}

static void Pole_Think(GOBJ *pole_gobj) {
    JOBJ *pole_jobj = pole_gobj->hsd_object;
    PoleData *pole_data = pole_gobj->userdata;

    // update anim
    JOBJ_AnimAll(pole_jobj);

    // ensure line still exists
    if (GrColl_CheckIfLineEnabled(pole_data->line_index) == 0) {
        // enter exit state
        Pole_ChangeState(pole_gobj, PoleState_Despawn);
    }

    // update pole position (look into how fighters are rooted on ground)
    Vec3 pos_diff;
    GrColl_GetPosDifference(pole_data->line_index, &pole_data->pos, &pos_diff);
    VECAdd(&pole_data->pos, &pos_diff, &pole_data->pos);

    // update pole orientation
    Vec3 slope;
    GrColl_GetLineSlope(pole_data->line_index, &slope);
    JOBJ *aura_jobj;
    JOBJ_GetChild(pole_jobj, &aura_jobj, PoleJOBJ_Aura, -1);
    aura_jobj->rot.Z = -1 * atan2(slope.X, slope.Y);

    // update camerabox position
    CmSubject *cam = pole_data->cam;
    cam->cam_pos.X = pole_data->pos.X;
    cam->cam_pos.Y = pole_data->pos.Y + 15;
    cam->cam_pos.Z = pole_data->pos.Z;

    // update position
    pole_jobj->trans = pole_data->pos;
    JOBJ_SetMtxDirtySub(pole_jobj);

    // state based logic
    switch (pole_data->state) {
        case (PoleState_Spawn): {
            // check if ended
            if (JOBJ_CheckAObjEnd(pole_jobj) == 0)
                Pole_ChangeState(pole_gobj, PoleState_Wait);
        
            break;
        }
        case (PoleState_Wait): {
            if (pole_gobj == active_pole_gobj) {
                FighterData *hmn_data = Fighter_GetGObj(0)->userdata;
                if ((pole_data->pos.X < hmn_data->phys.pos.X) != (pole_data->pos.X < hmn_data->phys.pos_prev.X)) {
                    // decent: 105, 157, 182, 230, 249, 287, 354, 355, 356, 357, 358
                    SFX_Play(249);
                    pole_counter++;
                    Pole_QueueNext();
                }
            }
        
            break;
        }
        case (PoleState_Despawn): {
            // check if ended
            if (JOBJ_CheckAObjEnd(pole_jobj) == 0)
            {
                CameraSubject_Destroy(pole_data->cam);
                GObj_Destroy(pole_gobj);
            }
        
            break;
        }
    }
}

static void Pole_ChangeState(GOBJ *pole_gobj, int state) {
    PoleData *pole_data = pole_gobj->userdata;
    JOBJ *pole_jobj = pole_gobj->hsd_object;

    // update state
    pole_data->state = state;

    // add anim
    JOBJ_AddAnimAll(pole_jobj, assets->pole_jointanim[state], assets->pole_matanim[state], 0);
    JOBJ_ReqAnimAll(pole_jobj, 0); // req anim
}

void Event_Init(GOBJ *gobj) {
    // use wavedash pole as slalom pole
    assets = Archive_GetPublicAddress(event_vars->event_archive, "wavedash");

    int canvas = Text_CreateCanvas(2, 0, 0, 0, 0, GXLINK_HUD, 81, 19);

    // Create text objects
    hud_score_text = Text_CreateText(2, canvas);
    hud_score_text->kerning = 1;
    hud_score_text->align = 0;
    hud_score_text->use_aspect = 1;
    hud_score_text->trans.X = 50;
    hud_score_text->trans.Y = 25;
    hud_score_text->viewport_scale.X = 1;
    hud_score_text->viewport_scale.Y = 1;
    
    hud_best_text = Text_CreateText(2, canvas);
    hud_best_text->kerning = 1;
    hud_best_text->align = 0;
    hud_best_text->use_aspect = 1;
    hud_best_text->trans.X = 50;
    hud_best_text->trans.Y = 40;
    hud_best_text->scale.X = 0.35;
    hud_best_text->scale.Y = 0.35;
    hud_best_text->viewport_scale.X = 1;
    hud_best_text->viewport_scale.Y = 1;

    // dummy text
    Text_AddSubtext(hud_score_text, 0, 0, "-");
    Text_AddSubtext(hud_best_text, 0, 0, "-");

    /* The Run-Crouch-Dash-Turn OSDs: Low Laser's middle spots, at its size
     * and height, a little farther apart for their longer names. */
    for (int i = 0; i < RCDT_COUNT; ++i) {
        Text *text = rcdt_text[i] = Text_CreateText(2, canvas);
        if (!text) continue;
        text->kerning = text->align = 1;
        text->trans = (Vec3){320 + (i ? RCDT_OFFSET_X : -RCDT_OFFSET_X), 100, 0};
        text->viewport_scale.X = text->viewport_scale.Y = 1;
        text->scale.X = text->scale.Y = .45f;
        text->hidden = 1;
        Text_AddSubtext(text, 0, 0, i == RCDT_CROUCH ? "Crouch Frames" : "Dashback Frames");
        Text_AddSubtext(text, 0, 22, "-");
        Text_SetColor(text, 0, &text_white);
        Text_SetColor(text, 1, &text_white);
    }
    rcdt.state = -1;
    rcdt.frame = rcdt.dash = 0;
    rcdt.result[RCDT_CROUCH] = rcdt.result[RCDT_DASHBACK] = -1;
    rcdt.restore_serial = event_vars->get_restore_serial();
    Options_Main[OPT_OSDS].val = Options_Main[OPT_OSDS].val_prev =
        TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_RCDT_OSDS);
    
    high_score = Events_GetSavedScore(stc_memcard->EventBackup.event);

    /* A retry may reuse the event module, so start from the saved mode, not
     * from what the last run left. */
    reset_clock = 0;
    Options_Main[OPT_FREEPRACTICE].disable = 0;
    if (TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_FREE_PRACTICE)) EnterFreePractice();

    stc_match->end_kind = MATCHENDKIND_NONE;
}

void Event_Think(GOBJ *event) {
    /* The match starts with the run's 60 second countdown loaded. Zero it
     * here, after match setup, so Free Practice counts up from 0:00. */
    if (reset_clock) {
        stc_match->time_seconds = 0;
        stc_match->time_ms = 0;
        reset_clock = 0;
    }

    if (event_vars->game_timer == 1) {
        GOBJ *hmn = Fighter_GetGObj(0);
        FighterData *hmn_data = hmn->userdata;
        hmn_data->phys.pos.X = 0.f;
        Fighter_UpdateCameraBox(hmn);

        CmSubject *subject = hmn_data->camera_subject;
        subject->boundleft_curr = subject->boundleft_proj;
        subject->boundright_curr = subject->boundright_proj;

        Match_CorrectCamera();
    }

    if (!active_pole_gobj)
        Pole_QueueNext();

    int paused = Pause_CheckStatus(1) == 2;
    if (!paused) RCDT_Track(Fighter_GetGObj(0)->userdata);
    RCDT_Show(paused);

    // Update pole count, hide when paused
    if (!paused) {
        Text_SetText(hud_score_text, 0, "%d", pole_counter);

        if (FreePractice()) {
            Text_SetText(hud_best_text, 0, "Free Practice");
            Text_SetColor(hud_best_text, 0, &text_gold);
        }
        else if (high_score > 0) {
            Text_SetText(hud_best_text, 0, "Best: %d", high_score);
            Text_SetColor(hud_best_text, 0, &text_white);
        }
        else {
            Text_SetText(hud_best_text, 0, "");
        }
    } 
    else {
        Text_SetText(hud_score_text, 0, "");
        Text_SetText(hud_best_text, 0, "");
    }

    // After 1 minute and not in free practice
    if (stc_match->time_frames == 3600 && !FreePractice()) {
        int event_id = stc_memcard->EventBackup.event;
        Events_SetEventAsPlayed(event_id);
        Match_SetEndGraphic(MATCHENDKIND_VSGAME);

        // high score logic
        int high_score = Events_GetSavedScore(event_id);
        if (pole_counter > high_score) {
            MatchInfo_0x0010_store(0x9c40); // Makes "new record" audio happen, IDK why
            Match_SetPostMatchSFX(325);
            Events_StoreEventScore(event_id, pole_counter);
        }
        else {
            Match_SetPostMatchSFX(324);
        }

        Match_EndImmediate();
    }
}

EventMenu *Event_Menu = &Menu_Main;
