/* Production event, with fixtures only at native engine boundaries. */
#include "../src/slalom.c"
static EventVars vars;
static GOBJ event, fighter, menu;
static FighterData ft;
static Text texts[2];
static GXColor *label_color;
static const char *label_format;
static int text_count, free_practice, flag_writes, saves, retries, ended, stored = -1, played = -1, best;
void memset(void *dest, int value, int size) { u8 *p = dest; while (size--) *p++ = value; }
void memcpy(void *dest, const void *src, int size) { u8 *d = dest; const u8 *s = src; while (size--) *d++ = *s++; }
static u32 Read(unsigned field, unsigned index) {
    return field == TM_SETTING_FLAG && index == TM_FLAG_SLALOM_FREE_PRACTICE ? free_practice : 0;
}
static void Write(unsigned field, unsigned index, u32 value) {
    if (field == TM_SETTING_FLAG && index == TM_FLAG_SLALOM_FREE_PRACTICE) { free_practice = value; ++flag_writes; }
}
static const TMSettingsAPI api = {Read, Write, 0};
GOBJ *Fighter_GetGObj(int player) { return player ? 0 : &fighter; }
void *Archive_GetPublicAddress(HSD_Archive *archive, char *symbol) { return 0; }
int Events_GetSavedScore(int event) { return best; }
void Events_StoreEventScore(int event, int score) { stored = score; }
void Events_SetEventAsPlayed(int event) { played = event; }
void Match_SetEndGraphic(int graphic) { }
void MatchInfo_0x0010_store(int unk) { }
void Match_SetPostMatchSFX(int sfx) { }
void Match_EndImmediate(void) { ++ended; }
int Pause_CheckStatus(int kind) { return 0; }
void Memcard_SaveIfChanged(void) { ++saves; }
void Match_EndVS(void) { ++retries; }
int Text_CreateCanvas(int sis, GOBJ *cam, int entity, int plink, int priority, int gxlink, int gxpri, int cobjpri) { return 1; }
Text *Text_CreateText(int sis, int canvas) { return &texts[text_count++ % 2]; }
int Text_AddSubtext(Text *text, float x, float y, char *fmt, ...) { return 0; }
void Text_SetColor(Text *text, int row, GXColor *color) { if (text == &texts[1]) label_color = color; }
void Text_SetText(Text *text, int row, const char *fmt, ...) { if (text == &texts[1]) label_format = fmt; }
void TestSlalomLoaded(void) { }
/* A run starting, as the match sets it up: the 60 second countdown loaded. */
void TestSlalomInit(int saved, int high_score) {
    *event_vars_ptr_loc = &vars;
    vars.settings = &api;
    vars.game_timer = 2;
    fighter.userdata = &ft;
    ft.coll_data.ground_index = -1; /* No ground under the player: no poles to place. */
    free_practice = saved;
    best = high_score;
    flag_writes = saves = retries = ended = 0;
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
void TestSlalomSelect(int row) { Options_Main[row].OnSelect(&menu); }
int TestSlalomRow(int name) {
    switch (name) {
    case 0: return OPT_RETRY;
    case 1: return OPT_FREEPRACTICE;
    case 2: return OPT_DEFAULTS;
    case 3: return OPT_EXIT;
    case 4: return OPT_COUNT;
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
    }
    return -1;
}
unsigned TestSlalomName(int row) { return (unsigned)Options_Main[row].name; }
unsigned TestSlalomLabel(void) { return (unsigned)label_format; }
