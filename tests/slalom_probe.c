/* Production event, with fixtures only at native engine boundaries. */
#include "../src/slalom.c"
#include <stdarg.h>
static EventVars vars;
static GOBJ event, fighter, menu;
static FighterData ft;
static ftCommonData common;
/* The pole count, the best label, then Crouch Frames and Dashback. */
static Text texts[4];
static GXColor *label_color;
static const char *label_format;
static int text_count, free_practice, flag_writes, saves, retries, ended, stored = -1, played = -1, best;
/* The OSDs' two saved flags, and each OSD row's last text: its format and first number. */
static int rcdt, crouch_dashback, osd_writes, paused, osd_values[2][4];
/* SquatWait Yellow>Green's saved flag, its writes, and the option lent to TM's cue. */
static int squat_cue, squat_cue_writes, squat_cue_sets;
static const s16 *squat_cue_option;
static const char *osd_formats[2][4];
static u32 osd_colors[2][4];
/* The line an OSD's count is on, under the state in Run-Crouch-Dash-Turnaround. */
#define VALUE_ROW (rcdt ? 2 : 1)
static unsigned serial;
/* TM's timing observer, as the event sets it. */
static void (*observer_timing)(FighterData *, int, int);
static void (*observer_clear)(void);
static int observer_sets;
void memset(void *dest, int value, int size) { u8 *p = dest; while (size--) *p++ = value; }
void memcpy(void *dest, const void *src, int size) { u8 *d = dest; const u8 *s = src; while (size--) *d++ = *s++; }
static u32 Read(unsigned field, unsigned index) {
    if (field != TM_SETTING_FLAG) return 0;
    return index == TM_FLAG_SLALOM_FREE_PRACTICE ? free_practice : index == TM_FLAG_SLALOM_RCDT_OSDS ? rcdt :
        index == TM_FLAG_SLALOM_CROUCH_DASHBACK ? crouch_dashback : index == TM_FLAG_SLALOM_SQUAT_CUE ? squat_cue : 0;
}
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_FLAG && index == TM_FLAG_SLALOM_FREE_PRACTICE) { free_practice = value; ++flag_writes; }
    if (field == TM_SETTING_FLAG && index == TM_FLAG_SLALOM_RCDT_OSDS) { rcdt = value; ++osd_writes; }
    if (field == TM_SETTING_FLAG && index == TM_FLAG_SLALOM_CROUCH_DASHBACK) { crouch_dashback = value; ++osd_writes; }
    if (field == TM_SETTING_FLAG && index == TM_FLAG_SLALOM_SQUAT_CUE) { squat_cue = value; ++squat_cue_writes; }
}
static const TMSettingsAPI api = {Read, Write, 0};
static unsigned Serial(void) { return serial; }
static void SetObserver(void (*contact)(FighterData *, int, int, int, int), void (*timing)(FighterData *, int, int),
                        void (*clear)(void)) {
    observer_timing = timing;
    observer_clear = clear;
    ++observer_sets;
}
static void SetSquatCue(const s16 *option) { squat_cue_option = option; ++squat_cue_sets; }
GOBJ *Fighter_GetGObj(int player) { return player ? 0 : &fighter; }
void *Archive_GetPublicAddress(HSD_Archive *archive, char *symbol) { return 0; }
int Events_GetSavedScore(int event) { return best; }
void Events_StoreEventScore(int event, int score) { stored = score; }
void Events_SetEventAsPlayed(int event) { played = event; }
void Match_SetEndGraphic(int graphic) { }
void MatchInfo_0x0010_store(int unk) { }
void Match_SetPostMatchSFX(int sfx) { }
void Match_EndImmediate(void) { ++ended; }
int Pause_CheckStatus(int kind) { return paused ? 2 : 0; }
void Memcard_SaveIfChanged(void) { ++saves; }
void Match_EndVS(void) { ++retries; }
int Text_CreateCanvas(int sis, GOBJ *cam, int entity, int plink, int priority, int gxlink, int gxpri, int cobjpri) { return 1; }
Text *Text_CreateText(int sis, int canvas) { return &texts[text_count++ % 4]; }
int Text_AddSubtext(Text *text, float x, float y, char *fmt, ...) { return 0; }
void Text_SetColor(Text *text, int row, GXColor *color) {
    if (text == &texts[1]) label_color = color;
    if (text >= &texts[2] && row <= 3) osd_colors[text - &texts[2]][row] = *(u32 *)color;
}
void Text_SetText(Text *text, int row, const char *fmt, ...) {
    if (text == &texts[1]) label_format = fmt;
    if (text >= &texts[2] && row <= 3) {
        va_list args; va_start(args, fmt);
        int osd = text - &texts[2], number = 0;
        for (const char *c = fmt; *c; ++c)
            if (c[0] == '%' && c[1] == 'd') number = va_arg(args, int);
        osd_formats[osd][row] = fmt;
        osd_values[osd][row] = number;
        va_end(args);
    }
}
void TestSlalomLoaded(void) { }
/* A run starting, as the match sets it up: the 60 second countdown loaded. */
void TestSlalomInit(int saved, int high_score) {
    *event_vars_ptr_loc = &vars;
    vars.settings = &api;
    vars.get_restore_serial = Serial;
    vars.set_powershield_observer = SetObserver;
    vars.set_squat_cue = SetSquatCue;
    *stc_ftcommon = &common;
    vars.game_timer = 2;
    fighter.userdata = &ft;
    ft.coll_data.ground_index = -1; /* No ground under the player: no poles to place. */
    free_practice = saved & 1;
    rcdt = saved >> 1 & 1;
    crouch_dashback = saved >> 2 & 1;
    squat_cue = saved >> 3 & 1;
    squat_cue_writes = squat_cue_sets = 0;
    best = high_score;
    flag_writes = osd_writes = saves = retries = ended = paused = observer_sets = 0;
    stored = played = -1;
    label_color = 0;
    label_format = 0;
    stc_match->match.timer = MATCH_TIMER_COUNTDOWN;
    stc_match->time_seconds = 60;
    stc_match->time_ms = 0;
    stc_match->time_frames = 0;
    stc_match->end_kind = MATCHENDKIND_NONE;
    Event_Init(&event);
}
/* The think on a frame of the match, with the clock where the HUD has it. */
void TestSlalomThink(int frames, int seconds) {
    stc_match->time_frames = frames;
    stc_match->time_seconds = seconds;
    Event_Think(&event);
}
void TestSlalomPoles(int poles) { pole_counter = poles; }
/* The fighter, for the test to step its state and TM's history the way the game does. */
FighterData *TestSlalomFighter(void) { return &ft; }
void TestSlalomPause(int on) { paused = on; }
void TestSlalomRestore(void) { ++serial; }
/* TM's timing observer at one of its phases, for the player. */
void TestSlalomTiming(int phase, int next) { if (observer_timing) observer_timing(&ft, phase, next); }
/* A savestate restore clears the observer's episode (ActionCues_Clear). */
void TestSlalomClear(void) { if (observer_clear) observer_clear(); }
unsigned TestSlalomValue(int value) { return (unsigned)osds_values[value]; }
/* Another fighter in SquatWait, which the OSDs mustn't follow. */
static FighterData other;
FighterData *TestSlalomOther(void) { return &other; }
void TestSlalomOtherTiming(int phase, int next) {
    other.state_id = ASID_SQUATWAIT;
    if (observer_timing) observer_timing(&other, phase, next);
}
void TestSlalomSelect(int row) { Options_Main[row].OnSelect(&menu); }
int TestSlalomRow(int name) {
    switch (name) {
    case 0: return OPT_RETRY;
    case 1: return OPT_FREEPRACTICE;
    case 2: return OPT_OSDS;
    case 3: return OPT_SQUATCUE;
    case 4: return OPT_DEFAULTS;
    case 5: return OPT_EXIT;
    case 6: return OPT_COUNT;
    }
    return -1;
}
int TestSlalomInfo(int key) {
    switch (key) {
    case 0: return free_practice;
    case 1: return flag_writes;
    case 2: return stc_match->match.timer;
    case 3: return stc_match->time_seconds;
    case 4: return stc_match->time_ms;
    case 5: return Options_Main[OPT_FREEPRACTICE].disable;
    case 6: return retries;
    case 7: return stc_match->end_kind == MATCHENDKIND_RETRY;
    case 8: return saves;
    case 9: return ended;
    case 10: return stored;
    case 11: return played;
    case 12: return label_color == &text_gold;
    case 13: return label_color == &text_white;
    case 14: return Options_Main[OPT_FREEPRACTICE].kind == OPTKIND_FUNC;
    case 15: return Options_Main[OPT_DEFAULTS].kind == OPTKIND_FUNC;
    case 16: return rcdt ? 1 : crouch_dashback ? 2 : 0;
    case 17: return osd_writes;
    case 18: return Options_Main[OPT_OSDS].kind == OPTKIND_STRING;
    case 19: return Options_Main[OPT_OSDS].val;
    case 20: return Options_Main[OPT_OSDS].val_prev;
    case 21: return (int)osd_formats[0][VALUE_ROW];
    case 22: return (int)osd_formats[1][VALUE_ROW];
    case 23: return osd_colors[0][VALUE_ROW];
    case 24: return osd_colors[1][VALUE_ROW];
    case 25: return texts[2].hidden;
    case 26: return texts[3].hidden;
    case 27: return (int)texts[2].trans.X;
    case 28: return (int)texts[3].trans.X;
    case 29: return (int)texts[2].trans.Y;
    case 30: return (int)(texts[2].scale.X * 100 + .5f);
    case 31: return osd_values[0][VALUE_ROW];
    case 32: return osd_values[1][VALUE_ROW];
    case 33: return (int)osd_formats[1][3 - VALUE_ROW];
    case 34: return (int)osd_formats[1][0];
    case 35: return rcdt;
    case 36: return crouch_dashback;
    case 37: return Options_Main[OPT_OSDS].value_num;
    case 38: return observer_timing != 0;
    case 39: return observer_sets;
    case 40: return squat_cue;
    case 41: return squat_cue_writes;
    case 42: return squat_cue_sets;
    /* What TM's cue reads: 1 the row's value, 0 nothing (the global setting's). */
    case 43: return squat_cue_option == &Options_Main[OPT_SQUATCUE].val ? 1 : squat_cue_option ? 2 : 0;
    case 44: return Options_Main[OPT_SQUATCUE].val;
    case 45: return Options_Main[OPT_SQUATCUE].val_prev;
    case 46: return Options_Main[OPT_SQUATCUE].kind == OPTKIND_TOGGLE;
    case 47: return (int)osd_formats[0][3];
    case 48: return osd_values[0][3];
    case 49: return osd_colors[0][3];
    case 50: return (int)osd_formats[0][3 - VALUE_ROW];
    case 51: return osd_colors[0][3 - VALUE_ROW];
    case 52: return osd_colors[1][3 - VALUE_ROW];
    /* The score's and its label's spots. */
    case 53: return (int)texts[0].trans.X;
    case 54: return (int)texts[0].trans.Y;
    case 55: return (int)texts[1].trans.X;
    case 56: return (int)texts[1].trans.Y;
    case 57: return texts[0].align | texts[1].align;
    }
    return -1;
}
unsigned TestSlalomName(int row) { return (unsigned)Options_Main[row].name; }
/* An OSD's line as drawn, whichever set is on. */
unsigned TestSlalomLine(int osd, int row) { return (unsigned)osd_formats[osd][row]; }
unsigned TestSlalomLabel(void) { return (unsigned)label_format; }
void TestSlalomChange(int row, int value) { Options_Main[row].val = value; Options_Main[row].OnChange(&menu, value); }
