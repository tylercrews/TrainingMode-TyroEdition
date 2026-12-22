#include "../MexTK/mex.h"
#include "events.h"
#include "osd_timing.h"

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
static void ChangeSquatCue(GOBJ *menu, int value);
static void Slalom_ResetSettings(GOBJ *menu);

static void Exit(GOBJ *menu) {
    event_vars->set_powershield_observer(0, 0, 0);
    event_vars->set_squat_cue(0);
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

static void Retry(GOBJ *menu) {
    event_vars->set_powershield_observer(0, 0, 0);
    event_vars->set_squat_cue(0);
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

/* The OSDs row's choices: Off or one of two sets, saved as one flag each
 * (the event writes both, so at most one is On). */
enum { OSDS_OFF, OSDS_RCDT, OSDS_DASHBACK, OSDS_COUNT };
static const char *osds_values[OSDS_COUNT] = {"Off", "Run-Crouch-Dash-Turnaround", "Crouch Dashback"};

enum options_main {
    OPT_RETRY,
    OPT_FREEPRACTICE,
    OPT_OSDS,
    OPT_SQUATCUE,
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
        .kind = OPTKIND_STRING,
        .name = "OSDs",
        .value_num = OSDS_COUNT,
        .values = osds_values,
        .desc = { "Run-Crouch-Dash-Turnaround: frames to a dash",
                  "back. Crouch Dashback: why one failed.",
                  "8cw -> 1f: crouchwait came on frame 8, and",
                  "you acted on its 1st. Saved." },
        .OnChange = ChangeOSDs,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "SquatWait Yellow>Green",
        .desc = { "Flash yellow as your crouch's startup ends,",
                  "then green as SquatWait starts, the first",
                  "frame you can dash back out of a crouch.",
                  "Defaults Off. This setting is saved." },
        .OnChange = ChangeSquatCue,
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

static void Crouch_Reset(void);

static int SavedOSDs(void) {
    if (TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_RCDT_OSDS)) return OSDS_RCDT;
    if (TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_CROUCH_DASHBACK)) return OSDS_DASHBACK;
    return OSDS_OFF;
}

static void ChangeOSDs(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_RCDT_OSDS, value == OSDS_RCDT);
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_CROUCH_DASHBACK, value == OSDS_DASHBACK);
    Crouch_Reset(); /* The other set's results don't carry over. */
}

/* SquatWait Yellow>Green: TM's cue reads the row itself (Event_Init lends it
 * with set_squat_cue), so a change shows at once, paused too. */
static void ChangeSquatCue(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_SQUAT_CUE, value);
}

static void Slalom_ResetSettings(GOBJ *menu) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_FREE_PRACTICE, 0);
    ChangeOSDs(menu, OSDS_OFF);
    Options_Main[OPT_SQUATCUE].val = 0;
    ChangeSquatCue(menu, 0);
    /* Restart to bring back the 60 second run. Scores are unchanged. */
    Retry(menu);
}

static int FreePractice(void) { return stc_match->match.timer == MATCH_TIMER_COUNTUP; }

/* Slalom's OSDs (T13), Off or one of two sets, in Low Laser's middle spots.
 *
 * Crouch Frames, in both, reads 8cw -> 1f: SquatWait (crouchwait) started on
 * the 8th frame from the run's brake (or the crouch, out of standing), and you
 * acted on the 1st frame you could. Only the second number is timed, since
 * nothing before SquatWait can act. Letting go of the crouch before SquatWait
 * came reads Early Release and the frame you let go on instead, always red.
 *
 * Run-Crouch-Dash-Turnaround: Crouch Frames, until you moved again, by a dash
 * or a walk, and Dashback Frames, from the end of the crouch until you started
 * to dash back, whatever you did in between. Each has what you did over its
 * count: To what ended Crouch Frames, and From the state you dashed back out of.
 * Standing up first counts in both. Each crouch replaces the last one's
 * results, so an old count never stays up. Running on ends it.
 *
 * Crouch Dashback: Crouch Frames, until you dashed back out of the crouch, and
 * Dashback, Success or Fail and why.
 *
 * Both follow the player through TM's timing observer (TM_EventTiming, set
 * with set_powershield_observer), which the game calls at fixed points of the
 * fighter's frame, so neither depends on when this event's think runs:
 * phase 0 right before the IASA, once procInput has read the stick (Generic
 * Per Frame.asm), and phase 2 on each state change, before TM's history
 * shifts (ShiftStates.asm), with the state being left still in state_id and
 * its count in TM.state_frame. A state's count starts at 0 when it's entered
 * and goes up once a frame in the animation pass, after its Anim callback
 * (IncFrameCounts.asm).
 *
 * Down out of a run stops it in RunBrake first (Run's IASA brakes once the
 * stick's x is under PlCo's 0x58, 0.625; it has no crouch check of its own),
 * and RunBrake's IASA crouches when the stick is under 0x90, -0.6875, so a
 * crouch out of a run starts there, at the earliest 1 frame. A dash has no
 * crouch check: down does nothing until it ends. Neither RunBrake nor Squat,
 * the crouch's startup, can dash or turn. Only SquatWait's IASA checks for a
 * smash input (ftCo_Dash_CheckInput): the stick at PlCo's 0x3C (0.8) or more
 * within 0x40 (2) frames of crossing 0x08 (0.25). Forward dashes, and back
 * smash turns, which dashes the next frame if the stick is still back that
 * far. Squat's 8-frame animation ends into SquatWait on its 7th count, in the
 * Anim callback, before TM counts it, so Squat keeps 6 and SquatWait's first
 * count is the crouch's 7th frame, its 8th out of a run: the earliest dash or
 * turn. A smash input before then is dropped. A dash out of a crouch is a
 * smash dash, whose IASA can't dash back while its frame is at most PlCo's
 * 0x44 (4.0). Its entry runs its first frame, as Squat's does, so its frame
 * is its count + 1 and its earliest dashback is at its 4th count.
 *
 * A stick that isn't a smash as it leaves the crouch stands up (SquatRv),
 * which can't dash or turn but walks. Walk and Wait smash turn as SquatWait
 * does, with no wait. Back that isn't a smash is a slow turn out of Wait, the
 * same Turn state: it dashes on the frame it turns if back was smashed by
 * then. UCF's dashback makes one a smash turn on its 1st count, when a smash
 * turn dashes too, so a Turn that dashes on its 1st count is a dash back out
 * of the state before it. */
#define CROUCH_OFFSET_X 85 /* Each OSD's center, either side of the screen's. */
enum { CROUCH_OSD, DASHBACK_OSD, CROUCH_OSD_COUNT };
/* What an OSD shows: nothing yet, frames against the earliest, frames in
 * white, Early Release and its frame, or Success or Fail. */
enum { SHOW_NONE, SHOW_TIMED, SHOW_PLAIN, SHOW_EARLY, SHOW_SUCCESS, SHOW_FAIL };
/* Why a crouch dashback failed, under Fail. */
enum { WHY_NONE, WHY_EARLY, WHY_STOOD_UP, WHY_NOT_SMASH, WHY_LET_GO };
static const char *why_text[] = {"", "Too Early", "Stood Up First", "Not a Smash", "Let Go of Back"};
static Text *crouch_text[CROUCH_OSD_COUNT];
static struct {
    /* The crouch in progress, from its RunBrake out of a run or its Squat. */
    int in;     /* In one. */
    int before; /* Its frames in the states already left: in SquatWait, all before it. */
    int early;  /* The frame you let go of it on before SquatWait, or 0 if you're holding it. */
    int flicked; /* With a dash input since, which it dropped. */
    int turned; /* Crouch Dashback: in the smash turn out of it, before its dash. */
    /* Run-Crouch-Dash-Turnaround: following you out of it, to a dash back. */
    int out;       /* Following. */
    int ended;     /* The crouch's frames in SquatWait. */
    int since;     /* The frames since, in the states already left. */
    int moved;     /* You've moved, which ends Crouch Frames. */
    float facing;  /* The way you crouched. */
    int turn_at, turn_from; /* The last Turn's `since` and the state before it. */
    /* What the OSDs show. */
    int wait; /* The frame SquatWait started on, Crouch Frames' cw. */
    int to;   /* What ended Crouch Frames: a dash or a walk, ASID_TURN for a dash back, or 0. */
    int from; /* And the state you dashed back from. */
    int show[CROUCH_OSD_COUNT], frames[CROUCH_OSD_COUNT], best_frames[CROUCH_OSD_COUNT], why;
} crouch;

/* osd_style.c's timing colors (OSD_TimingColorFor, which only eventMenu.dat
 * has), by OSDTimingRank. Crouch_Show picks each OSD's scheme. */
static GXColor crouch_colors[] = {{0, 255, 255, 255}, {141, 255, 110, 255}, {255, 240, 0, 255}, {255, 162, 186, 255}};

static void Crouch_Reset(void) { memset(&crouch, 0, sizeof(crouch)); }

/* A restore isn't a transition: drop what's in progress, keep what's shown. */
static void Crouch_Clear(void) { crouch.in = crouch.turned = crouch.out = 0; }

static void Crouch_Set(int osd, int show, int frames, int best) {
    crouch.show[osd] = show;
    crouch.frames[osd] = frames;
    crouch.best_frames[osd] = best;
}

/* You acted on SquatWait's frame `frames`, its 1st the earliest. */
static void Crouch_Acted(int show, int frames) {
    Crouch_Set(CROUCH_OSD, show, frames, 1);
    crouch.wait = crouch.before + 1;
}

static void Crouch_Fail(int why) {
    Crouch_Set(DASHBACK_OSD, SHOW_FAIL, 0, 0);
    crouch.why = why;
}

/* The player's stick x toward where they face, as the IASA reads it. */
static float StickForward(FighterData *ft) { return ft->input.lstick.X * ft->facing_direction; }

/* ftCo_Dash_CheckInput's smash input, forward or back. */
static int DashInput(FighterData *ft, int back) {
    ftCommonData *common = *stc_ftcommon;
    float x = StickForward(ft);
    if ((back ? -x : x) < common->dash_min_stick) return 0;
    return (int)(u8)ft->input.timer_lstick_tilt_x < common->dash_min_stick_tilt;
}

/* The stick is out of the crouch, where SquatWait would stand up. */
static int LetGo(FighterData *ft) { return ft->input.lstick.Y > -(*stc_ftcommon)->x94; }

static int IsWalk(int state) { return state >= ASID_WALKSLOW && state <= ASID_WALKFAST; }

/* Crouch Frames' middle line. */
static const char *ToText(int state) {
    return !state ? "" : state == ASID_TURN ? "To Dashback" : state == ASID_DASH ? "To Dash" : "To Walk";
}

/* Dashback Frames' middle line. SquatRv can't dash or turn. */
static const char *FromText(int state) {
    if (state == ASID_DASH) return "From Dash";
    if (IsWalk(state)) return "From Walk";
    if (state == ASID_TURN) return "From Slow Turn";
    if (state == ASID_SQUATWAIT) return "From Crouch";
    return "From Standing";
}

/* You moved, `since` frames after the crouch: that ends Crouch Frames, unless
 * it's showing this crouch's Early Release. */
static void Out_Moved(int since, int to) {
    if (crouch.moved) return;
    crouch.moved = 1;
    crouch.to = to;
    if (crouch.show[CROUCH_OSD] != SHOW_EARLY) Crouch_Acted(SHOW_TIMED, crouch.ended + since);
}

/* You started to dash back out of `from`, `since` frames after the crouch.
 * Cyan is a dash's earliest dashback or sooner, whatever you did. */
static void Out_Dashback(int since, int from) {
    Out_Moved(since, ASID_TURN);
    Crouch_Set(DASHBACK_OSD, SHOW_TIMED, since, (int)(*stc_ftcommon)->x44);
    crouch.from = from;
    crouch.out = 0;
}

/* Run-Crouch-Dash-Turnaround's crouch ended in `next`. */
static void Out_Start(FighterData *ft, int state, int next, int count, int early) {
    Crouch_Set(CROUCH_OSD, early ? SHOW_EARLY : SHOW_NONE, early, 0); /* The count waits until you move. */
    Crouch_Set(DASHBACK_OSD, SHOW_NONE, 0, 0);
    crouch.to = 0;
    if (state != ASID_SQUATWAIT) return;
    crouch.ended = count;
    crouch.since = crouch.moved = 0;
    crouch.facing = ft->facing_direction;
    if (next == ASID_DASH) Out_Moved(0, next);
    if (next == ASID_TURN) Out_Dashback(0, state); /* Straight back: a smash turn. */
    else crouch.out = next == ASID_DASH || next == ASID_SQUATRV;
}

/* A state change since: a dash back, moving forward, or something that ends it. */
static void Out_Left(FighterData *ft, int state, int next, int count) {
    int since = crouch.since + count;
    int back = ft->facing_direction * crouch.facing < 0; /* Turned around already. */
    if (next == ASID_TURN) {
        if (!back && DashInput(ft, 1)) {
            Out_Dashback(since, state);
            return;
        }
        crouch.turn_at = since;
        crouch.turn_from = state;
    }
    else if (next == ASID_DASH && back) {
        if (state == ASID_TURN && count <= 1) Out_Dashback(crouch.turn_at, crouch.turn_from);
        else Out_Dashback(since, state);
        return;
    }
    else if (next == ASID_DASH || IsWalk(next)) {
        if (!back) Out_Moved(since, next);
    }
    else if (next != ASID_WAIT) crouch.out = 0; /* Running on, a new crouch, an attack... */
    crouch.since = since;
}

/* The frame you let go of the crouch too early on, or 0. Not if you were holding
 * it in SquatWait after all, or your dash or turn came out on its first frame.
 * Without a dash input it's only one if it stood you up, not a jump or attack. */
static int EarlyRelease(int state, int next, int count) {
    if (state == ASID_SQUATWAIT && (count > 1 || next == ASID_DASH || next == ASID_TURN)) return 0;
    return crouch.flicked || (state == ASID_SQUATWAIT && next == ASID_SQUATRV) ? crouch.early : 0;
}

/* The crouch ended in `next`, `count` frames into `state`: a dash or turn out of
 * SquatWait, or not. */
static void Crouch_Left(FighterData *ft, int mode, int state, int next, int count) {
    int early = EarlyRelease(state, next, count);
    if (mode == OSDS_RCDT) {
        Out_Start(ft, state, next, count, early);
        return;
    }
    if (state == ASID_SQUATWAIT && next == ASID_DASH) return; /* A dash forward isn't a dashback. */
    if (state == ASID_SQUATWAIT && next == ASID_TURN) {
        Crouch_Acted(SHOW_TIMED, count);
        Crouch_Set(DASHBACK_OSD, SHOW_NONE, 0, 0);
        crouch.turned = 1;
        return;
    }
    float back = -StickForward(ft);
    ftCommonData *common = *stc_ftcommon;
    int heading = back >= common->x8; /* If not, you're just standing up. */
    if (early && (crouch.flicked || heading)) {
        Crouch_Set(CROUCH_OSD, SHOW_EARLY, early, 0);
        Crouch_Fail(WHY_EARLY);
        return;
    }
    /* Standing up out of SquatWait while the stick heads back: all the way
     * back it wasn't a smash, or it hadn't got there when the crouch ended. */
    if (state != ASID_SQUATWAIT || next != ASID_SQUATRV || !heading) return;
    Crouch_Acted(SHOW_PLAIN, count);
    Crouch_Fail(back >= common->dash_min_stick ? WHY_NOT_SMASH : WHY_STOOD_UP);
}

static void Crouch_Start(void) {
    crouch.in = 1;
    crouch.before = crouch.early = crouch.flicked = 0;
}

/* TM's timing observer: phase 0 before the IASA, phase 2 on a state change. */
static void Crouch_Timing(FighterData *ft, int phase, int next) {
    int mode = Options_Main[OPT_OSDS].val;
    GOBJ *player = Fighter_GetGObj(0);
    if (!mode || !player || ft != player->userdata) return;
    int state = ft->state_id, count = ft->TM.state_frame, frame = crouch.before + count;
    if (phase == 0) {
        if (!crouch.in || (state != ASID_RUNBRAKE && state != ASID_SQUAT)) return;
        if (state == ASID_SQUAT && !LetGo(ft)) { /* Holding it, maybe again. */
            crouch.early = crouch.flicked = 0;
            return;
        }
        /* RunBrake isn't a crouch yet, so only a dash input lets go of it. */
        int flick = DashInput(ft, mode == OSDS_DASHBACK);
        if (flick) crouch.flicked = 1;
        if ((flick || state == ASID_SQUAT) && !crouch.early) crouch.early = frame;
        return;
    }
    if (phase != 2) return;
    if (crouch.out) Out_Left(ft, state, next, count); /* `next` may start a new crouch, below. */
    if (crouch.turned) { /* Leaving the smash turn: its dash is the dashback. */
        crouch.turned = 0;
        if (next == ASID_DASH) Crouch_Set(DASHBACK_OSD, SHOW_SUCCESS, 0, 0);
        else Crouch_Fail(WHY_LET_GO);
        return;
    }
    if (crouch.in && (state == ASID_RUNBRAKE || state == ASID_SQUAT || state == ASID_SQUATWAIT)) {
        if (state == ASID_RUNBRAKE && next == ASID_SQUAT) {
            crouch.before = frame;
            crouch.early = crouch.flicked = 0; /* Down now. */
            return;
        }
        if (state == ASID_SQUAT && next == ASID_SQUATWAIT) {
            crouch.before = frame;
            return;
        }
        crouch.in = 0;
        Crouch_Left(ft, mode, state, next, count);
        return;
    }
    /* A crouch starts at its RunBrake (only Run's IASA brakes), its Squat or a
     * landing's SquatWait. One a restore cut into isn't counted. */
    if (state == ASID_RUNBRAKE || state == ASID_SQUAT) return;
    if (next == ASID_RUNBRAKE || next == ASID_SQUAT || next == ASID_SQUATWAIT) Crouch_Start();
}

/* Run-Crouch-Dash-Turnaround puts the state on the middle line and the count on
 * the third. Crouch Dashback has the count or result on the middle line and why
 * it failed on the third. */
static void Crouch_Show(int hidden) {
    int mode = Options_Main[OPT_OSDS].val;
    int value = mode == OSDS_RCDT ? 2 : 1, note = 3 - value;
    for (int i = 0; i < CROUCH_OSD_COUNT; ++i) {
        Text *text = crouch_text[i];
        if (!text) continue;
        text->hidden = hidden || !mode;
        Text_SetText(text, 0, i == CROUCH_OSD ? "Crouch Frames" : mode == OSDS_DASHBACK ? "Dashback" : "Dashback Frames");
        int show = crouch.show[i], frames = crouch.frames[i], late = frames - crouch.best_frames[i];
        /* The dashbacks are more forgiving: Dashback Frames, and Crouch Dashback's Crouch Frames. */
        OSDTimingScheme scheme = mode == OSDS_RCDT && i == CROUCH_OSD ? OSD_1F_PER_COLOR : OSD_MORE_FORGIVING;
        GXColor *color = &text_white;
        if (show == SHOW_TIMED) color = &crouch_colors[OSD_TimingRank(scheme, late)];
        else if (show == SHOW_EARLY || show == SHOW_FAIL) color = &crouch_colors[OSD_RANK_RED];
        else if (show == SHOW_SUCCESS) color = &crouch_colors[OSD_RANK_GREEN];
        if (show == SHOW_TIMED || show == SHOW_PLAIN) {
            if (i == CROUCH_OSD) Text_SetText(text, value, "%dcw -> %df", crouch.wait, frames);
            else Text_SetText(text, value, "%df", frames);
        }
        else if (show == SHOW_EARLY) Text_SetText(text, value, "Early Release %df", frames);
        else if (show == SHOW_SUCCESS) Text_SetText(text, value, "Success");
        else if (show == SHOW_FAIL) Text_SetText(text, value, "Fail");
        else Text_SetText(text, value, "-");
        Text_SetColor(text, value, color);
        const char *line = "";
        if (show == SHOW_FAIL) line = why_text[crouch.why];
        else if (mode == OSDS_RCDT && (show == SHOW_TIMED || show == SHOW_EARLY)) line = i == CROUCH_OSD ? ToText(crouch.to) : FromText(crouch.from);
        Text_SetText(text, note, line);
        Text_SetColor(text, note, &text_white);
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

    /* The score, in the bottom left corner: Eggs-ercise's Bottom Left counter
     * spot, with the label 15 under the count. */
    hud_score_text = Text_CreateText(2, canvas);
    hud_score_text->kerning = 1;
    hud_score_text->align = 0;
    hud_score_text->use_aspect = 1;
    hud_score_text->trans.X = 50;
    hud_score_text->trans.Y = 408;
    hud_score_text->viewport_scale.X = 1;
    hud_score_text->viewport_scale.Y = 1;
    
    hud_best_text = Text_CreateText(2, canvas);
    hud_best_text->kerning = 1;
    hud_best_text->align = 0;
    hud_best_text->use_aspect = 1;
    hud_best_text->trans.X = 50;
    hud_best_text->trans.Y = 408 + 15;
    hud_best_text->scale.X = 0.35;
    hud_best_text->scale.Y = 0.35;
    hud_best_text->viewport_scale.X = 1;
    hud_best_text->viewport_scale.Y = 1;

    // dummy text
    Text_AddSubtext(hud_score_text, 0, 0, "-");
    Text_AddSubtext(hud_best_text, 0, 0, "-");

    /* The OSDs: Low Laser's middle spots, at its size and height, a little
     * farther apart for their longer names. Crouch_Show picks what goes on
     * the two lines under the name. */
    for (int i = 0; i < CROUCH_OSD_COUNT; ++i) {
        Text *text = crouch_text[i] = Text_CreateText(2, canvas);
        if (!text) continue;
        text->kerning = text->align = 1;
        text->trans = (Vec3){320 + (i ? CROUCH_OFFSET_X : -CROUCH_OFFSET_X), 100, 0};
        text->viewport_scale.X = text->viewport_scale.Y = 1;
        text->scale.X = text->scale.Y = .45f;
        text->hidden = 1;
        Text_AddSubtext(text, 0, 0, i == CROUCH_OSD ? "Crouch Frames" : "Dashback Frames");
        Text_AddSubtext(text, 0, 22, "");
        Text_AddSubtext(text, 0, 44, "");
        Text_SetColor(text, 0, &text_white);
    }
    Crouch_Reset();
    Options_Main[OPT_OSDS].val = Options_Main[OPT_OSDS].val_prev = SavedOSDs();
    event_vars->set_powershield_observer(0, Crouch_Timing, Crouch_Clear);
    Options_Main[OPT_SQUATCUE].val = Options_Main[OPT_SQUATCUE].val_prev =
        !!TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_SLALOM_SQUAT_CUE);
    event_vars->set_squat_cue(&Options_Main[OPT_SQUATCUE].val);
    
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
    Crouch_Show(paused);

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
