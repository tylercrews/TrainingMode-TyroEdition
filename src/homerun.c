/* Home Run Contest Field Play: free play on the Home Run Contest's field, with
 * room to do things one way, over and over. docs/HOME-RUN-FIELD.md */
#include "../MexTK/mex.h"
#include "events.h"
#include "event_fuse.h"
#include "fighter_swap.h"
#include "input_display.h"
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

static void ChangeOSDs(GOBJ *menu, int value);
static void ChangeShow(GOBJ *menu, int value);
static void ChangeFuse(GOBJ *menu, int value);

/* The OSDs row's choices, like Slalom's: Off or one of two sets, saved as one
 * flag each (the event writes both, so at most one is On). */
enum { OSDS_OFF, OSDS_DASH, OSDS_PIVOT, OSDS_COUNT };
static const char *osds_values[OSDS_COUNT] = {"Off", "Max Dash Dance", "Pivot Fsmash"};

static EventOption Options_Help[] = {
    {
        .kind = OPTKIND_INFO,
        .name = "D-Pad",
        .desc = {"D-pad left: the start of the field, past the pillar.",
                 "D-pad right: the far right end. D-pad down: the center.",
                 "Go off either end and you're back at the last one",
                 "you picked. The timer never stops counting up."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Parts of a Dash",
        .desc = {"From standing, frames 1-4 can't dash back. After that",
                 "you can, up to your max. Still holding forward a",
                 "frame later, you run. Let go and you never run: the",
                 "dash coasts to its end, 18 to 31 frames in all."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Max Dash Dance",
        .desc = {"Covers ground without running. Dash forward up to your",
                 "max, the last frame before you'd run, then back for",
                 "1 frame, then forward again. The OSDs show both, and",
                 "Dash Back is cyan at 1f, green to 3f, yellow to 6f."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Show Max Dash Dance",
        .desc = {"The CPU plays your character, and max dash dances down",
                 "the field until you turn it off. A controller shows its",
                 "stick. It starts over at the end. The D-pad still moves",
                 "you, and from the right end it goes left."},
    },
    {
        .kind = OPTKIND_INFO,
        .name = "Pivot Fsmash",
        .desc = {"Dash, flick the stick back, and fsmash on the next",
                 "frame, before you dash back. Easier: let the stick go",
                 "after 1 frame. You stay turned around, so a late",
                 "C-stick still fsmashes."},
    },
};
static EventMenu Menu_Help = {
    .name = "Home Run Field Help",
    .option_num = countof(Options_Help),
    .options = Options_Help,
};

enum { OPT_SHOW, OPT_OSDS, OPT_FUSE, OPT_HELP, OPT_RETRY, OPT_EXIT, OPT_COUNT };
static EventOption Options_Main[OPT_COUNT] = {
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Show Max Dash Dance",
        .desc = {"Let the CPU play your character, to show you a perfect",
                 "max dash dance: forward until the last frame before",
                 "you'd run, back for 1 frame, over and over. The OSDs",
                 "count it too, if they're on. This isn't saved."},
        .OnChange = ChangeShow,
    },
    {
        .kind = OPTKIND_STRING,
        .name = "OSDs",
        .value_num = OSDS_COUNT,
        .values = osds_values,
        .desc = {"Max Dash Dance: how long you dashed each way.",
                 "Pivot Fsmash: how early or late you pressed it,",
                 "and how long you held the stick back.",
                 "Defaults Off. This setting is saved."},
        .OnChange = ChangeOSDs,
    },
    {
        .kind = OPTKIND_TOGGLE,
        .name = "Dash Forward Fuse",
        .desc = {"A fuse under you burns down as you dash forward. Cyan",
                 "is the perfect frame to dash back on, and the rest are",
                 "the Dash Forward OSD's colors for that frame.",
                 "Defaults Off. This setting is saved."},
        .OnChange = ChangeFuse,
    },
    {
        .kind = OPTKIND_MENU,
        .name = "Help",
        .desc = {"The D-pad, the parts of a dash, max dash dancing and",
                 "pivot fsmashes."},
        .menu = &Menu_Help,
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
/* fighter_swap.h's row, right on this menu: with no CPU or stage to change, it doesn't need its own. */
static EventMenuRow Rows_Main[] = {
    {.option = &FighterSwap_Options[0]},
    {.option = &Options_Main[OPT_SHOW]},
    {.option = &Options_Main[OPT_OSDS]},
    {.option = &Options_Main[OPT_FUSE]},
    {.option = &Options_Main[OPT_HELP]},
    {.option = &Options_Main[OPT_RETRY]},
    {.option = &Options_Main[OPT_EXIT]},
};
static EventMenu Menu_Main = {
    .on_exit = Exit,
    .name = "Home Run Contest Field Play",
    .option_num = countof(Rows_Main),
    .rows = Rows_Main,
    .row_hooks = &FighterSwap_RowHooks,
};
EventMenu *Event_Menu = &Menu_Main;

/* Either set is two OSDs of three lines, at Slalom's spots. The think only draws
 * them: they follow the player through TM's timing observer (OSD_Timing). */
#define OSD_OFFSET_X 85 /* Each OSD's center, either side of the screen's. */
enum { OSD_LEFT, OSD_RIGHT, OSD_SPOTS };
static Text *osd_text[OSD_SPOTS];
/* osd_style.c's timing colors, which only eventMenu.dat has, by OSDTimingRank. */
static GXColor osd_colors[] = {{0, 255, 255, 255}, {141, 255, 110, 255}, {255, 240, 0, 255}, {255, 162, 186, 255}};
static GXColor text_white = {255, 255, 255, 255};
static void OSD_Name(int spot, char *name, char *note) {
    Text_SetText(osd_text[spot], 0, name);
    Text_SetText(osd_text[spot], 2, note);
}

/* Max Dash Dance OSDs (T14): the longest dash forward and the shortest back,
 * the way a dash dance covers ground. Both show as you dash forward again:
 * Dash Forward is how long the dash before last went until you turned back,
 * and Dash Back how long the last one did.
 *
 * The observer's phase 2 comes on each state change (ShiftStates.asm) with the
 * state being left in state_id and its frames in TM.state_frame. A dash back is Dash, one frame of Turn, which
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
/* The last frame you can dash back on with the stick let go, before you stand. The fuse goes this far. */
static const u8 coasting_dash[FTKIND_ROY + 1] = {
    20, 20, 27, 29, 22, 28, 29, 20, 24, 20, 20, 20, 21, 21,
    25, 22, 28, 20, 26, 21, 29, 20, 20, 21, 16, 27, 26,
};
enum { DASH_FORWARD, DASH_BACK, DASH_OSD_COUNT };
static struct {
    /* The dash dance in progress. */
    float way;   /* The way forward is, or 0 when you're not in one. */
    int turning; /* In the turn out of a dash, which went `length` frames. */
    int length;
    int forward; /* The last dash forward's frames, or 0 with none yet. */
    int burnt;   /* And what the fuse keeps until the next one. */
    /* What the OSDs show, 0 for nothing yet, and how far off each is. */
    int frames[DASH_OSD_COUNT], off[DASH_OSD_COUNT];
} dash;

/* What's in progress, not what's shown: a restore isn't a state change. */
static void Dash_Clear(void) {
    dash.way = 0;
    dash.turning = dash.forward = 0;
}
/* How far off a dash forward this long is. */
static int Dash_Off(int kind, int frames) {
    int off = longest_dash[kind] - frames;
    return off < 0 ? -off : off;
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
    dash.frames[DASH_FORWARD] = dash.forward;
    dash.off[DASH_FORWARD] = Dash_Off(ft->kind, dash.forward);
    dash.frames[DASH_BACK] = length;
    dash.off[DASH_BACK] = length - SHORTEST_DASH;
}
/* Whether the fuse is for the dash you're in, this far along: one forward, or too long to be a dash back. */
#define LONGEST_BACK 6 /* Dash Back's last yellow frame. */
static int Dash_Burns(FighterData *ft) {
    return ft->facing_direction * dash.way > 0 || ft->TM.state_frame > LONGEST_BACK;
}
static void Dash_Left(FighterData *ft, int next) {
    int turning = dash.turning;
    dash.turning = 0;
    if (ft->state_id == ASID_DASH && next == ASID_TURN && dash.way) {
        dash.turning = 1;
        dash.length = ft->TM.state_frame;
        if (Dash_Burns(ft)) dash.burnt = dash.length;
    }
    else if (turning && next == ASID_DASH) Dash_Back(ft);
    else {
        Dash_Clear(); /* Running, standing, a jump: the next dash starts over. */
        if (next == ASID_DASH) dash.way = ft->facing_direction;
    }
}
/* Getting back to 1f every time is hard, so Dash Back gets the looser colors. */
static void Dash_Show(int kind) {
    OSD_Name(OSD_LEFT, "Dash Forward", "");
    OSD_Name(OSD_RIGHT, "Dash Back", "");
    for (int i = 0; i < DASH_OSD_COUNT; ++i) {
        if (dash.frames[i]) Text_SetText(osd_text[i], 1, "%df", dash.frames[i]);
        else Text_SetText(osd_text[i], 1, "-");
        Text_SetColor(osd_text[i], 1, dash.frames[i] ? &osd_colors[OSD_TimingRank(i == DASH_BACK ? OSD_MORE_FORGIVING : OSD_1F_PER_COLOR, dash.off[i])] : &text_white);
    }
    /* The one that depends on your character. */
    if (kind <= FTKIND_ROY) Text_SetText(osd_text[OSD_LEFT], 2, "Max %df", longest_dash[kind]);
}

/* Dash Forward Fuse (T14): a dash forward's frames in the colors Dash Forward has for turning back on each, burning down
 * as you dash. It stops where you turned back, and stays there until you dash forward again. */
#define FUSE_FRAME 2.f /* Bigger than the other fuses: the camera's far back here, and it's the 1 cyan frame that matters. */
#define FUSE_SIZE 2.f
#define FUSE_PARTS 7   /* Red, yellow, green, cyan, and back. */
static int Fuse_Parts(int kind, FusePart *parts) {
    GXColor colors[] = {fuse_invulnerable_color, fuse_safe_color, fuse_yellow, fuse_red}; /* By OSDTimingRank. */
    int count = 0, last = -1;
    for (int frame = 1; frame <= coasting_dash[kind]; ++frame) {
        int rank = OSD_TimingRank(OSD_1F_PER_COLOR, Dash_Off(kind, frame));
        if (rank != last) parts[count++] = (FusePart){0, 0, colors[rank]};
        parts[count - 1].end = frame;
        last = rank;
    }
    return count;
}
/* The frame it's burnt to, or -1 with no dash to show. */
static int Fuse_Frame(FighterData *ft) {
    if (!Options_Main[OPT_FUSE].val || !dash.way || ft->kind > FTKIND_ROY) return -1;
    if (ft->state_id == ASID_DASH) return Dash_Burns(ft) ? ft->TM.state_frame : dash.burnt;
    return ft->state_id == ASID_TURN ? dash.burnt : -1;
}
static void Fuse_Draw(GOBJ *gobj, int pass) {
    GOBJ *you = Fighter_GetGObj(0);
    if (pass != LINES_GX_PASS || !you || FUSE_CameraFlag()) return;
    FighterData *ft = you->userdata;
    FusePart parts[FUSE_PARTS];
    int frame = Fuse_Frame(ft);
    if (frame < 0) return;
    /* In the middle of its frame, so it stops inside the color you turned back on. */
    DrawFuse(ft, parts, Fuse_Parts(ft->kind, parts), frame ? frame - .5f : 0, FUSE_FRAME, FUSE_SIZE);
}

/* Pivot Fsmash OSDs (T14): how far your fsmash press was from the pivot frame,
 * and how long you held the flick back that made it. docs/HOME-RUN-FIELD.md
 *
 * Frame 0 is the flick: the stick at PlCo's 0x3C (0.8) or more back, within 0x40
 * (2) frames of crossing 0x08 (0.25), makes a dash a smash turn. Frame 1 is the
 * pivot frame: the turn faces you around, then its IASA (ftCo_Turn_IASA) looks
 * for an fsmash before it dashes back with a stick that's still held. So:
 *
 * - Held back past frame 0, frame 1 is the only one that works. Earlier, the dash
 *   drops the C-stick and dash attacks with A; later, so does the dash back.
 * - Let go by frame 1, you stay in the turn (an empty pivot), then stand, and the
 *   C-stick still fsmashes, only later.
 * - A needs the stick held on that frame, and still a smash input: a flick that
 *   took a frame on its way is an ftilt.
 *
 * Phase 0 comes once a frame, right before the IASA, so it sees the inputs the
 * game is about to, and phase 2 then says what it did with them. */
#define PIVOT_FOLLOW 20 /* How far from the pivot frame a C-stick press still counts. A dash has no other use for it. */
#define PIVOT_NEAR 5    /* And A, which is a dash attack of its own, or either one when there was no pivot. */
/* What the last flick back did: turned you, or why it didn't. */
enum { FLICK_TURN, FLICK_SLOW, FLICK_SHORT, FLICK_RUN };
/* What an attempt was: nothing yet, an fsmash, a press that didn't make one,
 * another attack on the pivot frame, or no pivot to press it on. */
enum { SHOW_NONE, SHOW_FSMASH, SHOW_MISSED, SHOW_ATTACK, SHOW_NO_PIVOT };
static struct {
    int clock;    /* Your frames, 1 on. The times below are on it, with 0 for none. */
    int standing; /* The dash is one from standing, whose first frames can't dash back. */
    int flick, kind;
    int press, a; /* The last press that hasn't made an fsmash, and whether it was A. */
    int away;     /* How far off it was from the nearest flick so far. */
    float back;   /* The way the flick went, */
    int held_from, holding, held; /* when, whether it's still held, and its frames so far. */
    /* What the OSDs show: the attempt, its frames after the pivot frame (or before, under 0), */
    int show, off, with_a, from; /* its button, and the flick it was from. */
    char *what, *note;           /* The other attack, and the third line. */
    int stick;                   /* That flick's frames held. */
} pivot;

/* What's in progress, not what's shown. */
static void Pivot_Clear(void) { pivot.flick = pivot.press = pivot.holding = 0; }

/* ftCo_AttackS4_CheckInput's states: everyone's, the bat's, and Ness's, Peach's and Mr. Game & Watch's own. */
static int IsFsmash(int kind, int state) {
    if (state >= ASID_ATTACKS4HI && state <= ASID_ATTACKS4LW) return 1;
    if (state == ASID_BATSWING4) return 1;
    if (kind == FTKIND_NESS) return state == 341;
    if (kind == FTKIND_PEACH) return state >= 349 && state <= 351;
    return kind == FTKIND_GAW && state == 346;
}
/* What A does on the pivot frame or in the turn when it isn't an fsmash. */
static char *OtherAttack(int state) {
    if (state == ASID_ATTACK11 || state == ASID_BATSWING1) return "Jab";
    return (state >= ASID_ATTACKS3HI && state <= ASID_ATTACKS3LW) || state == ASID_BATSWING3 ? "Ftilt" : 0;
}

static void Pivot_Set(int show, int off, int a, char *note) {
    pivot.show = show;
    pivot.off = off;
    pivot.with_a = a;
    pivot.note = note;
    pivot.from = pivot.flick;
    pivot.stick = pivot.held;
}
/* A press that made no fsmash, by the flick nearest to it: a dash dance has one
 * before it and one after. */
static void Pivot_Judge(void) {
    static char *why[] = {"", "Flick Too Slow", "Dash Too Short", "Already Running"};
    if (!pivot.flick || !pivot.press) return;
    int off = pivot.press - pivot.flick - 1, away = off < 0 ? -off : off;
    if (away > (pivot.a || pivot.kind != FLICK_TURN ? PIVOT_NEAR : PIVOT_FOLLOW) || away >= pivot.away) return;
    pivot.away = away;
    if (pivot.kind != FLICK_TURN) {
        Pivot_Set(SHOW_NO_PIVOT, 0, pivot.a, why[pivot.kind]);
        pivot.away = PIVOT_FOLLOW + 1; /* A flick that turns you is a better match. */
    }
    else Pivot_Set(SHOW_MISSED, off, pivot.a, pivot.a ? "Dash Attack" : off > 0 ? "Dashed Back" : "");
}
static void Pivot_Press(int a) {
    pivot.press = pivot.clock;
    pivot.a = a;
    pivot.away = PIVOT_FOLLOW + 1;
    Pivot_Judge();
}
static void Pivot_Flick(int kind, float back) {
    pivot.flick = pivot.held_from = pivot.clock;
    pivot.kind = kind;
    pivot.back = back;
    pivot.holding = pivot.held = 1;
    Pivot_Judge();
}
static void Pivot_Frame(FighterData *ft) {
    ftCommonData *common = *stc_ftcommon;
    float smash = common->dash_min_stick, back = -ft->facing_direction;
    int state = ft->state_id;
    ++pivot.clock;
    if (pivot.holding) {
        if (ft->input.lstick.X * pivot.back >= smash) ++pivot.held;
        else pivot.holding = 0;
        if (pivot.from == pivot.held_from) pivot.stick = pivot.held;
    }
    if ((state == ASID_DASH || state == ASID_ATTACKDASH || state == ASID_BATSWINGDASH) && ft->input.lstick.X * back >= smash) {
        int reached = ft->input.lstick_prev.X * back < smash;
        if (state != ASID_DASH) {
            if (reached) Pivot_Flick(FLICK_TURN, back); /* It would have, without the A before it. */
        }
        else if ((u8)ft->input.timer_lstick_tilt_x < common->dash_min_stick_tilt)
            /* The dash's frame is its count + 1: its entry runs the first. */
            Pivot_Flick(pivot.standing && ft->TM.state_frame + 1 <= common->x44 ? FLICK_SHORT : FLICK_TURN, back);
        else if (reached) Pivot_Flick(FLICK_SLOW, back);
    }
    /* The C-stick counts on the frame it gets there, either way (ftCo_800DF1C8). In a
     * turn or standing that's an fsmash, which phase 2 sees. */
    float c = ft->input.cstick.X, before = ft->input.cstick_prev.X;
    if ((c >= smash || c <= -smash) && before < smash && before > -smash &&
        (state == ASID_DASH || state == ASID_RUN || state == ASID_RUNBRAKE || state == ASID_TURNRUN)) Pivot_Press(0);
}
static void Pivot_Left(FighterData *ft, int next) {
    int state = ft->state_id, a = !!(ft->input.down & HSD_BUTTON_A);
    int off = pivot.clock - pivot.flick - 1, turned = pivot.flick && pivot.kind == FLICK_TURN;
    char *other = OtherAttack(next);
    if (turned && (state == ASID_TURN || state == ASID_WAIT) && off <= PIVOT_FOLLOW && IsFsmash(ft->kind, next))
        Pivot_Set(SHOW_FSMASH, off, a, !a && ft->input.cstick.X * pivot.back < 0 ? "Faced Forward" : "");
    else if (turned && state == ASID_TURN && a && other && off <= PIVOT_NEAR) {
        /* On time, it's the stick: let go, or no longer a smash input. */
        int held = ft->input.lstick.X * pivot.back >= (*stc_ftcommon)->dash_min_stick;
        Pivot_Set(off ? SHOW_MISSED : SHOW_ATTACK, off, 1, off ? other : held ? "Flick Too Slow" : "Stick Let Go");
        pivot.what = other;
    }
    if (next == ASID_TURN && state == ASID_DASH) return; /* The flick, from phase 0. */
    if (next == ASID_WAIT && state == ASID_TURN) return; /* An empty pivot, that far along. */
    if (next == ASID_DASH) {
        pivot.standing = state != ASID_TURN;
        pivot.press = 0;
        if (pivot.standing) pivot.flick = 0;
        else if (turned && pivot.show == SHOW_MISSED && pivot.from == pivot.flick && !pivot.with_a) pivot.note = "Dashed Back";
        return;
    }
    if ((next == ASID_ATTACKDASH || next == ASID_BATSWINGDASH) && state == ASID_DASH) {
        Pivot_Press(1); /* The flick may still come. */
        return;
    }
    if (next == ASID_TURNRUN) {
        Pivot_Flick(FLICK_RUN, -ft->facing_direction);
        return;
    }
    pivot.flick = 0;
    if (next != ASID_RUN && next != ASID_RUNBRAKE) pivot.press = 0;
}
static void Pivot_Show(void) {
    int show = pivot.show, off = pivot.off, held = show == SHOW_NO_PIVOT ? 0 : pivot.stick;
    OSD_Name(OSD_LEFT, "Fsmash Timing", show ? pivot.note : "");
    /* Red is one that didn't come out. */
    GXColor *color = &osd_colors[OSD_RANK_RED];
    if (show == SHOW_FSMASH) color = &osd_colors[off > 1 ? OSD_RANK_YELLOW : OSD_TimingRank(OSD_1F_PER_COLOR, off)];
    if (show == SHOW_NONE) color = &text_white;
    if (show == SHOW_NONE) Text_SetText(osd_text[OSD_LEFT], 1, "-");
    else if (show == SHOW_NO_PIVOT) Text_SetText(osd_text[OSD_LEFT], 1, "No Pivot");
    else if (show == SHOW_ATTACK) Text_SetText(osd_text[OSD_LEFT], 1, pivot.what);
    else if (!off) Text_SetText(osd_text[OSD_LEFT], 1, "Perfect");
    else Text_SetText(osd_text[OSD_LEFT], 1, off < 0 ? "%df Early" : "%df Late", off < 0 ? -off : off);
    Text_SetColor(osd_text[OSD_LEFT], 1, color);
    /* 1f is an empty pivot, with time to spare for the C-stick, but A needs it held. */
    color = held != 1 ? &text_white : &osd_colors[pivot.with_a ? OSD_RANK_RED : OSD_RANK_CYAN];
    OSD_Name(OSD_RIGHT, "Stick Back", !held ? "" : held > 1 ? "1f Window" : pivot.with_a ? "Too Short for A" : "Empty Pivot");
    if (held) Text_SetText(osd_text[OSD_RIGHT], 1, "%df", held);
    else Text_SetText(osd_text[OSD_RIGHT], 1, "-");
    Text_SetColor(osd_text[OSD_RIGHT], 1, color);
}

/* TM's timing observer: phase 0 before the IASA, phase 2 on a state change. */
static void OSD_Timing(FighterData *ft, int phase, int next) {
    GOBJ *you = Fighter_GetGObj(0);
    int osds = Options_Main[OPT_OSDS].val;
    if (!you || ft != you->userdata || ft->kind > FTKIND_ROY) return;
    if ((osds == OSDS_DASH || Options_Main[OPT_FUSE].val) && phase == 2) Dash_Left(ft, next);
    if (osds == OSDS_PIVOT && phase == 0) Pivot_Frame(ft);
    if (osds == OSDS_PIVOT && phase == 2) Pivot_Left(ft, next);
}
/* A restore isn't a state change: drop what's in progress, keep what's shown. */
static void OSD_Clear(void) {
    Dash_Clear();
    Pivot_Clear();
}
static void OSD_Reset(void) {
    memset(&dash, 0, sizeof(dash));
    memset(&pivot, 0, sizeof(pivot));
}
static int SavedOSDs(void) {
    if (TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_MAX_DASH_DANCE)) return OSDS_DASH;
    return TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_PIVOT_FSMASH) ? OSDS_PIVOT : OSDS_OFF;
}
static void ChangeOSDs(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_MAX_DASH_DANCE, value == OSDS_DASH);
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_PIVOT_FSMASH, value == OSDS_PIVOT);
    OSD_Reset();
}
static void ChangeFuse(GOBJ *menu, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_DASH_FUSE, value);
    Dash_Clear(); /* It may not have been followed until now. */
}
static void OSD_Create(void) {
    int canvas = Text_CreateCanvas(2, 0, 0, 0, 0, GXLINK_HUD, 81, 19);
    for (int i = 0; i < OSD_SPOTS; ++i) {
        Text *text = osd_text[i] = Text_CreateText(2, canvas);
        if (!text) continue;
        text->kerning = text->align = 1;
        text->trans = (Vec3){320 + (i == OSD_RIGHT ? OSD_OFFSET_X : -OSD_OFFSET_X), 100, 0};
        text->viewport_scale.X = text->viewport_scale.Y = 1;
        text->scale.X = text->scale.Y = .45f;
        text->hidden = 1;
        for (int line = 0; line < 3; ++line) {
            Text_AddSubtext(text, 0, line * 22, "");
            Text_SetColor(text, line, &text_white);
        }
    }
}
static void OSD_Show(int paused) {
    GOBJ *you = Fighter_GetGObj(0);
    int osds = Options_Main[OPT_OSDS].val;
    if (!osd_text[OSD_LEFT] || !osd_text[OSD_RIGHT]) return;
    osd_text[OSD_LEFT]->hidden = osd_text[OSD_RIGHT]->hidden = paused || !osds;
    if (paused) return;
    if (osds == OSDS_DASH) Dash_Show(you ? ((FighterData *)you->userdata)->kind : FTKIND_ROY + 1);
    if (osds == OSDS_PIVOT) Pivot_Show();
}

/* Show Max Dash Dance: the CPU plays your character, and dashes forward for longest_dash, back for SHORTEST_DASH, and
 * forward again. Nothing covers ground faster without running, for anyone (scripts/dash_dance.py). */
#define SHOW_WAIT 30 // It stands there this long first.
#define STICK_RIGHT 127 // All the way: the game divides a CPU's stick by 127 on this side
#define STICK_LEFT -128 // and 128 on this one, and -127 makes a slower dash.
#define INPUTS_X 22  // The controller, off to the side, in the HUD camera's units.
#define INPUTS_Y -4
static struct { int changed, waited, way, stick; } show; // way: the way it's going.
static void ChangeShow(GOBJ *menu, int value) { show.changed = value; }
static int Showing(FighterData *ft) { return Options_Main[OPT_SHOW].val && ft->kind <= FTKIND_ROY; }
/* This is after the frame's animation and before its input, so a dash's count is already this frame's, and so is the
 * stick. Turning takes a flick right from one side to the other, and holding it there dashes out of the turn. */
static void Show_Think(FighterData *ft) {
    int showing = Showing(ft), state = ft->state_id, facing = ft->facing_direction < 0 ? -1 : 1;
    Fighter_SetSlotType(ft->ply, showing);
    if (!showing) return;
    ft->cpu.ai = 15;
    Fighter_ZeroCPUInputs(ft);
    show.waited = state == ASID_WAIT ? show.waited + 1 : 0;
    if (state == ASID_DASH) show.stick = ft->TM.state_frame >= (facing == show.way ? longest_dash[ft->kind] : SHORTEST_DASH) ? -facing : facing;
    else if (state != ASID_TURN) show.stick = show.waited > SHOW_WAIT ? show.way : 0;
    ft->cpu.lstickX = show.stick > 0 ? STICK_RIGHT : show.stick ? STICK_LEFT : 0;
}
static void ThinkInputs(GOBJ *gobj) {
    GOBJ *you = Fighter_GetGObj(0);
    int shown = you && Showing(you->userdata) && Pause_CheckStatus(1) != 2;
    InputDisplay_Update(gobj->userdata, shown ? you->userdata : 0);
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
/* The camera would frame 99 units ahead of you and 40 behind, so it swung to
 * the other side each time you turned: 49 units back and forth in a max dash
 * dance. So it frames the same on both sides, and follows a point that barely
 * moves while you're near it, and as fast as you by STEADY_REACH away. That's
 * 2 units, and running still keeps you in the middle half. This runs after your
 * own camera update and before the camera's (both priority 18, in GObj order). */
#define STEADY_LINK 17 // The GObj's p_link: past the fighters' (8), before the camera's (18).
#define STEADY_PRIORITY 18
#define STEADY_REACH 20.f
#define STEADY_NEAR .01f // How much of the way it goes each frame, right on you
#define STEADY_FAR .1f   // and at STEADY_REACH.
#define STEADY_MOST 40.f
#define STEADY_JUMP 60.f // You were put somewhere else, like by a savestate.
static float steady_x;
static void SteadyCamera(GOBJ *gobj) {
    GOBJ *you = Fighter_GetGObj(0);
    if (!you) return;
    FighterData *ft = you->userdata;
    CmSubject *subject = ft->camera_subject;
    if (ft->flags.dead) return;
    float off = ft->phys.pos.X - steady_x, near = fabs(off) / STEADY_REACH;
    if (fabs(off) > STEADY_JUMP) steady_x = ft->phys.pos.X;
    else {
        if (near > 1) near = 1;
        steady_x += off * (STEADY_NEAR + (STEADY_FAR - STEADY_NEAR) * near * near);
        off = ft->phys.pos.X - steady_x;
        if (off > STEADY_MOST) steady_x = ft->phys.pos.X - STEADY_MOST;
        if (off < -STEADY_MOST) steady_x = ft->phys.pos.X + STEADY_MOST;
    }
    float side = (subject->boundright_proj - subject->boundleft_proj) * .5f;
    subject->cam_pos.X = steady_x;
    subject->boundleft_curr = subject->boundleft_proj = -side;
    subject->boundright_curr = subject->boundright_proj = side;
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
    show.way = facing;
    show.waited = show.stick = 0;
    Place(you, x, facing);
    // Zelda and Sheik's second GObj is a sleeping form; only Nana follows along.
    GOBJ *nana = ft->flags.has_follower ? Fighter_GetSubcharGObj(0, 1) : 0;
    if (nana) {
        Place(nana, x - facing * FOLLOWER_GAP, facing);
        SeedFollower(nana, you);
    }
    FollowPlayer(0);
    steady_x = x;
    SteadyCamera(0);
    Match_CorrectCamera();
    BuildFloor();
}
static bool OutOfBounds(FighterData *ft) {
    float left, right;
    Vec3 pos = ft->phys.pos;
    GroundEdges(&left, &right);
    return ft->flags.dead || pos.X < left + WALL_REACH || pos.X > right + PAST_END || pos.Y < -FALL_DEPTH;
}

/* The CPU's dash danced as far as there's room to, either way. */
static bool ShownItAll(FighterData *ft) {
    float x = ft->phys.pos.X;
    return Showing(ft) && (show.way > 0 ? x > SpotX(SPOT_RIGHT) : x < SpotX(SPOT_LEFT));
}

/* A new character restarts the match, which reloads this .dat. Show Max Dash Dance isn't saved, so it's carried over, to
 * go from one character's to the next. */
#define HOMERUN_CARRY_TAG 0x48724631 /* "HrF1" */
static void FighterSwap_BeforeRestart(void) {
    event_vars->set_powershield_observer(0, 0, 0);
    int *showing = event_vars->carry_store(HOMERUN_CARRY_TAG, sizeof(int));
    if (showing) *showing = Options_Main[OPT_SHOW].val;
}

void Event_Init(GOBJ *gobj) {
    const int *showing = event_vars->carry_take(HOMERUN_CARRY_TAG, sizeof(int));
    spot = SPOT_LEFT;
    Menu_Main.cursor = Menu_Main.scroll = 0;
    GObj_AddProc(GObj_Create(0, 7, 0), FollowPlayer, AFTER_STAGE_PRIORITY);
    GObj_AddProc(GObj_Create(0, STEADY_LINK, 0), SteadyCamera, STEADY_PRIORITY);
    memset(&show, 0, sizeof(show));
    Options_Main[OPT_SHOW].val = Options_Main[OPT_SHOW].val_prev = showing ? *showing : 0;
    FighterSwap_Init();
    FighterSwap_Options[0].desc[2] = "Left/Right: character. X/Y: costume color. A: restart the match.";
    InputDisplay_Create(event_vars->event_archive, (Vec2){INPUTS_X, INPUTS_Y}, ThinkInputs);
    OSD_Reset();
    OSD_Create();
    Options_Main[OPT_OSDS].val = Options_Main[OPT_OSDS].val_prev = SavedOSDs();
    Options_Main[OPT_FUSE].val = Options_Main[OPT_FUSE].val_prev = TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_DASH_FUSE);
    GObj_AddGXLink(GObj_Create(0, 7, 0), Fuse_Draw, LINES_GX_LINK, 255);
    event_vars->set_powershield_observer(0, OSD_Timing, OSD_Clear);
    stc_match->end_kind = MATCHENDKIND_NONE;
}
void Event_Think(GOBJ *event) {
    int paused = Pause_CheckStatus(1) == 2;
    OSD_Show(paused);
    if (paused) return;
    GOBJ *you = Fighter_GetGObj(0);
    if (!you) return;
    // The stage's own spawn is on top of the pillar.
    if (event_vars->game_timer == 1) {
        GoTo(SPOT_LEFT);
        return;
    }
    FighterData *ft = you->userdata;
    // The CPU's buttons aren't yours.
    int down = Showing(ft) ? PadGetEngine(ft->pad_index)->down : ft->input.down;
    if (down & HSD_BUTTON_DPAD_LEFT) GoTo(SPOT_LEFT);
    else if (down & HSD_BUTTON_DPAD_RIGHT) GoTo(SPOT_RIGHT);
    else if (down & HSD_BUTTON_DPAD_DOWN) GoTo(SPOT_CENTER);
    else if (show.changed || OutOfBounds(ft) || ShownItAll(ft)) GoTo(spot);
    show.changed = 0;
    Show_Think(ft);
}
