/* Exercise the shared production input handler with native side effects stubbed. */
#include "../src/events.h"

static EventVars vars;
static GOBJ menu_gobj;
static MenuData data;
static EventMenu root, submenu;
static int exits, saves, destroyed, custom_thinks;
static int native_exits, develop_updates;
static int func_runs;
static EventOption func_row, toggle_row;
static GOBJ osd_gobj;
void StartOSDs(void);
static uint32_t GetSetting(unsigned field, unsigned index) { return 0; }
static const TMSettingsAPI settings = {.get = GetSetting};
static void Exit(GOBJ *gobj) { if (gobj == &menu_gobj) ++exits; }
static void Destroy(GOBJ *gobj) { ++destroyed; }
static int CustomThink(GOBJ *gobj) { ++custom_thinks; return 0; }
static void FuncRow(GOBJ *gobj) { ++func_runs; }
static void ToggleRow(GOBJ *gobj, int value) { }

void Memcard_SaveIfChanged(void) { ++saves; }
void Match_UnfreezeGame(int kind) {}
void Match_FreezeGame(int kind) {}
void Match_ShowHUD(void) {}
void Match_HideHUD(void) {}
void Match_AdjustSoundOnPause(int paused) {}
int SFX_PlayCommon(int id) { return 0; }
void Match_EndVS(void) { ++native_exits; }
void Develop_UpdateMatchHotkeys(void) { ++develop_updates; }
GOBJ *GObj_Create(int kind, int link, int priority) { return &osd_gobj; }
GOBJProc *GObj_AddProc(GOBJ *gobj, void *callback, int priority) { return 0; }

int TestMenuExitInit(void) {
    *event_vars_ptr_loc = &vars;
    vars.settings = &settings;
    vars.game_timer = 10;
    menu_gobj.userdata = &data;
    root.on_exit = Exit;
    data.curr_menu = data.root_menu = &root;
    return 1;
}
void TestMenuExitState(int paused, int nested, int custom, int timer) {
    data.mode = paused;
    data.curr_menu = nested ? &submenu : &root;
    data.custom_gobj_think = custom ? CustomThink : 0;
    data.custom_gobj_destroy = custom ? Destroy : 0;
    data.custom_gobj = custom ? &menu_gobj : 0;
    vars.game_timer = timer;
}
void TestMenuExitPad(int port, int held, int down, int triggers) {
    HSD_Pad *pad = PadGetMaster(port);
    pad->held = held;
    pad->down = down;
    pad->triggerLeft = triggers >> 8;
    pad->triggerRight = triggers;
}
void TestMenuExitUpdate(void) { EventMenu_Update(&menu_gobj); }
void TestMenuExitNoExitOption(void) { root.on_exit = 0; }
/* What the menus do with A on a function row. */
void TestMenuExitSelect(void) {
    func_row.kind = OPTKIND_FUNC;
    func_row.OnSelect = FuncRow;
    EventMenu_SelectOption(&menu_gobj, &func_row);
}
/* And A on a toggle, the row that changes a saved setting. */
void TestMenuExitToggle(void) {
    toggle_row.kind = OPTKIND_TOGGLE;
    toggle_row.OnChange = ToggleRow;
    EventMenu_SelectOption(&menu_gobj, &toggle_row);
}
void TestMenuExitLegacyInit(int paused) {
    stc_match->state = 0;
    stc_hsd_update->pause_kind = paused;
    StartOSDs();
}
void TestMenuExitLegacyUpdate(void) { stc_hsd_update->onFrame(); }
int TestMenuExitResult(int which) {
    switch (which) {
    case 0: return exits;
    case 1: return saves;
    case 2: return destroyed;
    case 3: return custom_thinks;
    case 4: return data.mode;
    case 5: return data.controller_index;
    case 6: return native_exits;
    case 7: return stc_match->state;
    case 8: return develop_updates;
    case 9: return func_runs;
    case 10: return toggle_row.val;
    default: return 0;
    }
}

/* A plain (non-tabbed) menu that lists options from two arrays through rows,
 * as match_swap.h's does, run through the real navigation and drawing. The
 * drawing's text and model calls only record what they're given. */
static EventOption rows_a[2], rows_b[1];
static EventMenuRow plain_rows[3] = { { .option = &rows_a[0] }, { .option = &rows_b[0] }, { .option = &rows_a[1] } };
static EventMenu rows_menu;
static const char *row_values[] = { "Zero", "One", "Two" };
static const char *drawn_names[MENU_MAXOPTION], *drawn_values[MENU_MAXOPTION];
static Text text_name, text_value, text_title, text_desc;
static JOBJ rowbox, highlight, scrollbar;
static DOBJ rowbox_dobj[2];
static MOBJ rowbox_mobj;
static HSD_Material rowbox_mat;
void Text_SetText(Text *text, int subtext, const char *string, ...) {
    if (subtext < 0 || subtext >= MENU_MAXOPTION) return;
    if (text == &text_name) drawn_names[subtext] = string;
    else if (text == &text_value) drawn_values[subtext] = string;
}
void Text_SetColor(Text *text, int subtext, GXColor *color) {}
void JOBJ_SetFlags(JOBJ *joint, int flags) {}
void JOBJ_ClearFlags(JOBJ *joint, int flags) {}
void JOBJ_SetMtxDirtySub(JOBJ *jobj) {}
void TestMenuExitRowsInit(void) {
    // Field by field: a struct copy would call memcpy, which isn't linked here.
    rows_a[0].kind = rows_a[1].kind = OPTKIND_STRING;
    rows_a[0].values = rows_a[1].values = row_values;
    rows_a[0].value_num = rows_a[1].value_num = 3;
    rows_a[0].name = "First";
    rows_a[1].name = "Third";
    rows_a[1].val = 2;
    rows_b[0].kind = OPTKIND_TOGGLE;
    rows_b[0].name = "Skipped";
    rows_b[0].disable = 1;
    rows_menu.name = "Rows";
    rows_menu.option_num = 3;
    rows_menu.rows = plain_rows;
    root.tab_num = 0;
    data.curr_menu = &rows_menu;
    data.root_menu = &root;
    data.text_name = &text_name; data.text_value = &text_value;
    data.text_title = &text_title; data.text_desc = &text_desc;
    rowbox.dobj = &rowbox_dobj[0];
    rowbox_dobj[0].next = &rowbox_dobj[1];
    rowbox_dobj[1].mobj = &rowbox_mobj;
    rowbox_mobj.mat = &rowbox_mat;
    for (int i = 0; i < MENU_MAXOPTION; ++i) data.rowboxes[i] = &rowbox;
    data.highlight_menu = &highlight;
    data.scrollbar = &scrollbar;
    menu_gobj.hsd_object = &highlight;
}
// One frame of the menu with these buttons newly pressed or repeating.
void TestMenuExitRowsThink(int buttons) {
    HSD_Pad *pad = PadGetMaster(data.controller_index);
    pad->held = 0; pad->down = buttons; pad->repeat = buttons;
    pad->triggerLeft = pad->triggerRight = 0;
    EventMenu_MenuThink(&menu_gobj, data.curr_menu);
}
void TestMenuExitRowsDraw(void) { EventMenu_UpdateText(&menu_gobj); }
unsigned TestMenuExitRowsInfo(int key) {
    switch (key) {
    case 0: return rows_menu.cursor;
    case 1: return rows_a[0].val;
    case 2: return rows_a[1].val;
    case 3: return rows_b[0].val;
    }
    if (key >= 10 && key < 10 + MENU_MAXOPTION) return (unsigned)drawn_names[key - 10];
    if (key >= 20 && key < 20 + MENU_MAXOPTION) return (unsigned)drawn_values[key - 20];
    return 0xFFFFFFFF;
}
