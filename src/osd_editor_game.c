#include "events.h"
#include "osd_layout.h"

/* Labels by stable OSD/flag identity; TMSettings_EditorIDs places them on a page. */
static const char *line_names[TM_LINE_COUNT] = { TM_GLOBAL_LINE_COLOR_NAMES };
/* The line color rows are named by line_names: one per TMLine from
 * TM_GLOBAL_LINE_COLOR_ROW up to the drop's, the wavedash drift's (T14) at
 * TM_GLOBAL_DRIFT_COLOR_ROW, and the air dodge's (T14), the last line, at
 * TM_GLOBAL_AIR_DODGE_COLOR_ROW (row_line). */
typedef char editor_full_charge_row[(TM_GLOBAL_LINE_COLOR_ROW + TM_LINE_DROP + 1 == TM_GLOBAL_FULL_CHARGE_ROW &&
    TM_LINE_WAVEDASH_DRIFT == TM_LINE_DROP + 1 && TM_LINE_AIR_DODGE == TM_LINE_WAVEDASH_DRIFT + 1 &&
    TM_LINE_COUNT == TM_LINE_AIR_DODGE + 1 && TM_GLOBAL_AIR_DODGE_COLOR_ROW == TM_GLOBAL_EDGE_CANCEL_ROW + 1 &&
    TM_GLOBAL_DOUBLE_JUMP_ROW == TM_GLOBAL_AIR_DODGE_COLOR_ROW + 1) ? 1 : -1];
typedef char editor_you_rows[(TM_GLOBAL_HOP_LINES_YOU_ROW == TM_GLOBAL_FULL_CHARGE_ROW + 1 &&
    TM_GLOBAL_RECOVERY_SPOTS_ROW == TM_GLOBAL_HOP_LINES_YOU_ROW + 1 &&
    TM_GLOBAL_TECHCHASE_DISTANCES_ROW == TM_GLOBAL_RECOVERY_SPOTS_ROW + 1 &&
    TM_GLOBAL_THREAT_LINES_TEAM_ROW == TM_GLOBAL_TECHCHASE_DISTANCES_ROW + 1) ? 1 : -1];
/* The Threat Range Lines' On/Off rows, one per line, in TM_FLAG_THREAT_DASH's order. */
typedef char editor_threat_line_rows[(TM_GLOBAL_THREAT_DASH_ROW == TM_GLOBAL_THREAT_LINES_TEAM_ROW + 1 &&
    TM_GLOBAL_THREAT_DROP_ROW - TM_GLOBAL_THREAT_DASH_ROW == TM_FLAG_THREAT_DROP - TM_FLAG_THREAT_DASH) ? 1 : -1];
static const char *threat_line_names[] = { TM_GLOBAL_THREAT_LINE_NAMES };
typedef char editor_threat_line_names[(countof(threat_line_names) == TM_GLOBAL_THREAT_DROP_ROW - TM_GLOBAL_THREAT_DASH_ROW + 1) ? 1 : -1];
/* Knockback Trajectory (T13) came after the Threat Range Lines' rows. */
typedef char editor_kb_trajectory_row[(TM_GLOBAL_KB_TRAJECTORY_ROW == TM_GLOBAL_THREAT_DROP_ROW + 1) ? 1 : -1];
/* Recovery Punish Timing (T13) came after Knockback Trajectory, and DJ
 * Sweetspot (You) (T13), Smash Attack Timing (T14), the wavedash drift's
 * two (T14), Boost Grab Overlay (T14), Powershield Bubble (T14) and Edge
 * Cancel Overlay (T14) after it. */
typedef char editor_recovery_punish_row[(TM_GLOBAL_RECOVERY_PUNISH_ROW == TM_GLOBAL_KB_TRAJECTORY_ROW + 1 &&
    TM_GLOBAL_DJ_SWEETSPOT_ROW == TM_GLOBAL_RECOVERY_PUNISH_ROW + 1 &&
    TM_GLOBAL_SMASH_TIMING_ROW == TM_GLOBAL_DJ_SWEETSPOT_ROW + 1 &&
    TM_GLOBAL_DRIFT_COLOR_ROW == TM_GLOBAL_SMASH_TIMING_ROW + 1 &&
    TM_GLOBAL_THREAT_DRIFT_ROW == TM_GLOBAL_DRIFT_COLOR_ROW + 1 &&
    TM_GLOBAL_BOOST_GRAB_ROW == TM_GLOBAL_THREAT_DRIFT_ROW + 1 &&
    TM_GLOBAL_PS_BUBBLE_ROW == TM_GLOBAL_BOOST_GRAB_ROW + 1 &&
    TM_GLOBAL_EDGE_CANCEL_ROW == TM_GLOBAL_PS_BUBBLE_ROW + 1) ? 1 : -1];
static const char *row_names[TM_GLOBAL_DOUBLE_JUMP_ROW + 1] = {
    [0] = "Wavedash Info", [1] = "L-Cancel", [3] = "Act OoShield", [5] = "Dashback",
    [8] = "Fighter-specific Tech", [9] = "Powershield Frame", [10] = "SDI Inputs",
    [12] = "Lockout Timers", [13] = "Item Throw Interrupts", [14] = "Boost Grab",
    [16] = "Act OoWait", [18] = "Act OoJump", [19] = "Jump Cancel Timing",
    [20] = "Fastfall Timing", [21] = "Frame Advantage", [22] = "Combo Counter",
    [24] = "Grab Breakout", [26] = "Ledgedash Info", [28] = "Act OoHitstun",
    [TM_GLOBAL_ASMASH_RELEASE_ID] = TM_GLOBAL_ASMASH_RELEASE_NAME,
    [TM_GLOBAL_ACT_OO_ATTACK_ID] = TM_GLOBAL_ACT_OO_ATTACK_NAME,
    [TM_GLOBAL_CPU_OSDS_OFF_ROW] = TM_GLOBAL_CPU_OSDS_OFF_NAME,
    [TM_GLOBAL_OSDS_OFF_ROW] = TM_GLOBAL_OSDS_OFF_NAME,
    [TM_GLOBAL_TRAIL_VERY_FAST_ROW] = TM_GLOBAL_TRAIL_VERY_FAST_NAME,
    [TM_GLOBAL_TRAIL_INSTANT_ROW] = TM_GLOBAL_TRAIL_INSTANT_NAME,
    [TM_GLOBAL_TRAIL_TRANSLUCENT_ROW] = TM_GLOBAL_TRAIL_TRANSLUCENT_NAME,
    [TM_GLOBAL_TRAIL_BEHIND_ROW] = TM_GLOBAL_TRAIL_BEHIND_NAME,
    [TM_GLOBAL_MISSED_LCANCEL_ROW] = TM_GLOBAL_MISSED_LCANCEL_NAME,
    [TM_GLOBAL_RUN_TURN_ROW] = TM_GLOBAL_RUN_TURN_NAME,
    [TM_GLOBAL_ACTION_CUES_ROW] = TM_GLOBAL_ACTION_CUES_NAME,
    [TM_GLOBAL_INFINITE_SHIELDS_ROW] = TM_GLOBAL_INFINITE_SHIELDS_NAME,
    [TM_GLOBAL_FULL_CHARGE_ROW] = TM_GLOBAL_FULL_CHARGE_NAME,
    [TM_GLOBAL_INVINCIBILITY_ROW] = TM_GLOBAL_INVINCIBILITY_NAME,
    [TM_GLOBAL_RANDALL_ROW] = TM_GLOBAL_RANDALL_NAME,
    [TM_GLOBAL_DONT_RESET_TIMERS_ROW] = TM_GLOBAL_DONT_RESET_TIMERS_NAME,
    [TM_GLOBAL_BLAST_ZONES_ROW] = TM_GLOBAL_BLAST_ZONES_NAME,
    [TM_GLOBAL_INVINCIBILITY_ENDING_ROW] = TM_GLOBAL_INVINCIBILITY_ENDING_NAME,
    [TM_GLOBAL_DEBUG_CONSOLE_OFF_ROW] = TM_GLOBAL_DEBUG_CONSOLE_OFF_NAME,
    [TM_GLOBAL_RANDALL_TIMER_ROW] = TM_GLOBAL_RANDALL_TIMER_NAME,
    [TM_GLOBAL_THREAT_LINES_ROW] = TM_GLOBAL_THREAT_LINES_NAME,
    [TM_GLOBAL_THREAT_LINES_YOU_ROW] = TM_GLOBAL_THREAT_LINES_YOU_NAME,
    [TM_GLOBAL_THREAT_LINES_TEAM_ROW] = TM_GLOBAL_THREAT_LINES_TEAM_NAME,
    [TM_GLOBAL_HOP_LINES_YOU_ROW] = TM_GLOBAL_HOP_LINES_YOU_NAME,
    [TM_GLOBAL_RECOVERY_SPOTS_ROW] = TM_GLOBAL_RECOVERY_SPOTS_NAME,
    [TM_GLOBAL_TECHCHASE_DISTANCES_ROW] = TM_GLOBAL_TECHCHASE_DISTANCES_NAME,
    [TM_GLOBAL_KB_TRAJECTORY_ROW] = TM_GLOBAL_KB_TRAJECTORY_NAME,
    [TM_GLOBAL_RECOVERY_PUNISH_ROW] = TM_GLOBAL_RECOVERY_PUNISH_NAME,
    [TM_GLOBAL_DJ_SWEETSPOT_ROW] = TM_GLOBAL_DJ_SWEETSPOT_NAME,
    [TM_GLOBAL_SMASH_TIMING_ROW] = TM_GLOBAL_SMASH_TIMING_NAME,
    [TM_GLOBAL_THREAT_DRIFT_ROW] = TM_GLOBAL_THREAT_DRIFT_NAME,
    [TM_GLOBAL_BOOST_GRAB_ROW] = TM_GLOBAL_BOOST_GRAB_NAME,
    [TM_GLOBAL_PS_BUBBLE_ROW] = TM_GLOBAL_PS_BUBBLE_NAME,
    [TM_GLOBAL_EDGE_CANCEL_ROW] = TM_GLOBAL_EDGE_CANCEL_NAME,
    [TM_GLOBAL_DOUBLE_JUMP_ROW] = TM_GLOBAL_DOUBLE_JUMP_NAME,
    [TM_GRID_JC_SHINE_ROW] = "JC Shine (Fox/Falco)",
    [TM_GRID_RESET_ROW] = "Reset All to Auto",
};
static const char *page_titles[TM_EDITOR_PAGES] = {
    "Global OSDs (1/4)", "Global Overlays & Gameplay (2/4)", "Line Colors & Threat Lines (3/4)",
    "Fixed Grid OSD Positions (4/4)",
};
static const char *color_names[] = { TM_OSD_COLOR_NAMES };
static const char *display_names[] = { TM_OSD_DISPLAY_NAMES };
/* Native RSS state shared with the ASM hooks (see "Toggle UI"). */
#define RSS_CURSOR (*(volatile u16 *)0x804A04F2)
#define RSS_SELECTED (*(volatile u8 *)0x804A04F4) /* Cursor row's live Boolean. */
#define RSS_BUSY R13_U8(-0x4AAC)                  /* Think ignores input while set. */
#define RSS_ENTER_END (*(float *)0x803ED498)      /* Entry animation's final frame. */
#define RSS_CHECKBOX_FRAMES ((float *)R13_OFFSET(-0x6AE8)) /* Off/On frames, as in 0x802368DC. */
#define RSS_TITLE_SUBTEXT 16
/* RSS think receives remapped menu bits, not raw pad bits. Start also sets
 * 0x10 (confirm) but exits first via "Start Exits Custom RSS". */
#define MENU_A 0x200
#define MENU_B 0x20
#define MENU_L 0x40
#define MENU_R 0x80
static int editor_armed, editor_switching;
static int reset_armed; /* Reset All to Auto waits for a second A on its row. */
static char cell_names[TM_EDITOR_ROWS][6]; /* "r6 c5"; the row Text keeps the pointer. */

static unsigned editor_page(void) { return Settings_Get(TM_SETTING_EDITOR_PAGE, 0); }
static unsigned row_id(unsigned row) {
    return row < TM_EDITOR_ROWS ? TMSettings_EditorIDs[editor_page()][row] : 255;
}
/* A line color row's line (TMLine), or -1 for any other row. */
static int row_line(unsigned row) {
    unsigned id = row_id(row);
    if (id == TM_GLOBAL_DRIFT_COLOR_ROW) return TM_LINE_WAVEDASH_DRIFT;
    if (id == TM_GLOBAL_AIR_DODGE_COLOR_ROW) return TM_LINE_AIR_DODGE;
    return id >= TM_GLOBAL_LINE_COLOR_ROW && id <= TM_GLOBAL_LINE_COLOR_ROW + TM_LINE_DROP ?
        (int)(id - TM_GLOBAL_LINE_COLOR_ROW) : -1;
}
/* A color overlay's row, Techchase Distances' or Powershield Bubble's (T14): Off
 * or a color, like an OSD's, but its own setting. Its field, or -1 for any
 * other row. */
static int row_overlay_color(unsigned row) {
    unsigned id = row_id(row);
    return id == TM_GLOBAL_TECHCHASE_DISTANCES_ROW ? TM_SETTING_TECHCHASE_DISTANCES :
        id == TM_GLOBAL_PS_BUBBLE_ROW ? TM_SETTING_POWERSHIELD_BUBBLE : -1;
}
/* Recovery Sweetspots' row (T14): Off, You or Everyone, from its two flags. */
static int row_spots(unsigned row) { return row_id(row) == TM_GLOBAL_RECOVERY_SPOTS_ROW; }
static const char *spots_names[TM_RECOVERY_SPOTS_COUNT] = { TM_RECOVERY_SPOTS_CHOICES };
static unsigned spots_choice(void) {
    return !Settings_Get(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS) ? 0 :
        Settings_Get(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS_ALL) ? 2 : 1;
}
static const char *row_name(unsigned row) {
    unsigned id = row_id(row);
    if (row_line(row) >= 0) return line_names[row_line(row)];
    if (id >= TM_GLOBAL_THREAT_DASH_ROW && id <= TM_GLOBAL_THREAT_DROP_ROW) return threat_line_names[id - TM_GLOBAL_THREAT_DASH_ROW];
    return id < countof(row_names) ? row_names[id] : 0;
}
static int grid_page(void) { return editor_page() == TM_EDITOR_GRID_PAGE; }
/* The OSD whose On/Off and color a positions-page row shows; JC Shine shares
 * Fighter-specific Tech's setting. */
static unsigned shown_id(unsigned id) { return id == TM_GRID_JC_SHINE_ROW ? 8 : id; }
static int grid_slot(unsigned id) {
    return id == TM_GRID_JC_SHINE_ROW ? TM_OSD_CATEGORIES : TMSettings_OSDCategorySlot(id);
}
/* Step to the next cell no other OSD holds, through Auto (0), wrapping both ways. */
static unsigned next_cell(unsigned slot, unsigned cell, int forward) {
    uint32_t taken = 0;
    for (unsigned other = 0; other < TM_OSD_GRID_SLOTS; ++other)
        if (other != slot) taken |= 1u << Settings_Get(TM_SETTING_OSD_GRID_CELL, other);
    for (unsigned i = 0; i <= TM_OSD_GRID_POSITIONS; ++i) {
        cell = forward ? (cell + 1) % (TM_OSD_GRID_POSITIONS + 1) : (cell + TM_OSD_GRID_POSITIONS) % (TM_OSD_GRID_POSITIONS + 1);
        if (!cell || !(taken & (1u << cell))) return cell;
    }
    return 0;
}
static const char *cell_name(unsigned row, unsigned cell) {
    if (!cell) return "Auto";
    char *name = cell_names[row];
    name[0] = 'r'; name[1] = '1' + (cell - 1) / TM_OSD_GRID_COLUMNS;
    name[2] = ' '; name[3] = 'c'; name[4] = '1' + (cell - 1) % TM_OSD_GRID_COLUMNS; name[5] = 0;
    return name;
}
static void refresh_display(void *data) {
    Text *text = *(Text **)((uint8_t *)data + 0x40);
    unsigned subtext = ((uint8_t *)data)[0x48];
    Text_SetText(text, subtext, "OSD Display: %s", display_names[Settings_Get(TM_SETTING_OSD_DISPLAY, 0)]);
}
static void refresh_title(void *data) {
    Text *text = *(Text **)((uint8_t *)data + 0x40);
    unsigned page = editor_page();
    Text_SetText(text, RSS_TITLE_SUBTEXT, "%s", page_titles[page]);
    /* The longer second title must not reach the left-aligned display line. */
    float scale = page ? 0.8f : 1.0f;
    Text_SetScale(text, RSS_TITLE_SUBTEXT, scale, scale);
}
static void hide_tree(JOBJ *joint) {
    joint->flags |= JOBJ_HIDDEN;
    for (JOBJ *child = joint->child; child; child = child->sibling) hide_tree(child);
}
/* Same column-root/child/sibling layout as native RSS at 0x802364A0. */
static JOBJ *row_joint(void *data, unsigned row) {
    JOBJ *root = *(JOBJ **)((uint8_t *)data + (row < 15 ? 0x2C : 0x34));
    JOBJ *joint = root ? root->child : 0;
    unsigned index = row < 15 ? row : row - 15;
    while (index-- && joint) joint = joint->sibling;
    return joint;
}
static void hide_gaps(void *data) {
    /* Do not follow a row's next sibling when hiding its subtree. */
    for (unsigned row = 0; row < TM_EDITOR_ROWS; ++row) {
        JOBJ *joint = row_joint(data, row), *box = 0;
        if (!row_name(row)) { if (joint) hide_tree(joint); continue; }
        /* Reset All is an action, a line color row, Techchase Distances and
         * Powershield Bubble a color, and Recovery Sweetspots three choices, not
         * an On/Off row: hide only its checkbox. */
        if (joint && (row_id(row) == TM_GRID_RESET_ROW || row_line(row) >= 0 || row_overlay_color(row) >= 0 || row_spots(row))) {
            JOBJ_GetChild(joint, &box, 2, -1);
            if (box) hide_tree(box);
        }
    }
}
/* Pose a row's checkbox (child 2) for its Boolean, exactly as the native toggle
 * path does for the cursor row. Native RSS never re-poses other rows, so a page
 * switch would otherwise keep the previous page's ON/OFF boxes. */
static void pose_checkbox(void *data, unsigned row, unsigned on) {
    JOBJ *joint = row_joint(data, row), *box = 0;
    if (!joint) return;
    JOBJ_GetChild(joint, &box, 2, -1);
    if (!box) return;
    JOBJ_ReqAnimAll(box, RSS_CHECKBOX_FRAMES[!!on]);
    JOBJ_AnimAll(box);
}

static int flag_for(unsigned id) {
    return TMSettings_NativeFlag(id);
}

/* A row's text in its color, but Black (T13) in dark gray: black text
 * wouldn't show on the menu's dark panels. */
#define EDITOR_BLACK_TEXT 0x606060FFu
static uint32_t row_color(unsigned color) {
    return color == TM_COLOR_BLACK ? EDITOR_BLACK_TEXT : OSD_PaletteColor(color);
}

/* A line color row: its line's name in its color, the legend for the lines
 * drawn in it, at the usual size in the left column (T13; 0.9 times it in the
 * narrower right column before). */
static void refresh_line(void *data, unsigned row) {
    Text *text = *(Text **)((uint8_t *)data + (row < 15 ? 0x40 : 0x44));
    int subtext = (row < 15 ? row : row - 15) + 1;
    unsigned value = Settings_Get(TM_SETTING_LINE_COLOR, row_line(row)); /* The air dodge's can be Auto. */
    unsigned color = value < TM_TARGETS_COLOR_COUNT ? TM_COLOR_WHITE + value : TM_COLOR_WHITE;
    Text_SetText(text, subtext, "%s: %s", row_name(row), value == TM_LINE_AUTO ? "Auto" : color_names[color]);
    Text_SetScale(text, subtext, 0.78f, 1.0f);
    uint32_t rgba = row_color(color);
    GXColor c = {rgba >> 24, rgba >> 16, rgba >> 8, rgba};
    Text_SetColor(text, subtext, &c);
}
static void refresh_row(void *data, unsigned row) {
    if (row_line(row) >= 0) { refresh_line(data, row); return; }
    unsigned id = row_id(row);
    int flag = grid_page() ? -1 : flag_for(id);
    int overlay = row_overlay_color(row);
    unsigned value = overlay >= 0 ? Settings_Get(overlay, 0) :
        Settings_Get(flag < 0 ? TM_SETTING_OSD_COLOR : TM_SETTING_FLAG, flag < 0 ? shown_id(id) : (unsigned)flag);
    Text *text = *(Text **)((uint8_t *)data + (row < 15 ? 0x40 : 0x44));
    int subtext = (row < 15 ? row : row - 15) + 1;
    const char *choice = flag < 0 ? color_names[value < TM_COLOR_COUNT ? value : 0] : (value ? "On" : "Off");
    if (row_spots(row)) choice = spots_names[spots_choice()];
    uint32_t rgba = value ? (flag < 0 ? row_color(value) : 0x8DFF6EFF) : 0xB4B4B4FF;
    if (grid_page()) {
        /* Positions page: the row keeps its OSD's color (grey when Off) and shows its cell. */
        if (id == TM_GRID_RESET_ROW) { choice = reset_armed ? "Press A Again" : "Press A"; rgba = 0xFFFFFFFF; }
        else choice = cell_name(row, Settings_Get(TM_SETTING_OSD_GRID_CELL, grid_slot(id)));
    }
    Text_SetText(text, subtext, "%s: %s", row_name(row), choice);
    /* Fit long names plus the palette value into the existing two-column layout.
     * The debug menu's row sits in the narrower right column, so it is 0.9 times
     * the usual size both ways; even so, "Disable Dev Debug Menu L/R+Z: On" ran
     * past the box, which is why the name drops "L/R+Z". The longest name at
     * the usual size is "Hitbox Trails Very Fast"; T11's "Threat Lines
     * (Opponents): Off" ran past its row. */
    if (id == TM_GLOBAL_DEBUG_CONSOLE_OFF_ROW) Text_SetScale(text, subtext, 0.7f, 0.9f);
    else Text_SetScale(text, subtext, 0.78f, 1.0f);
    GXColor color = {rgba >> 24, rgba >> 16, rgba >> 8, rgba};
    Text_SetColor(text, subtext, &color);
}

void OSD_EditorInit(void *data) {
    /* Opening the menu always starts on Global OSDs; a page switch re-enters
     * here through the native end-of-entry path with its page already chosen. */
    if (!editor_switching) { Settings_Set(TM_SETTING_EDITOR_PAGE, 0, 0); editor_armed = 0; }
    editor_switching = 0; reset_armed = 0;
    for (unsigned row = 0; row < TM_EDITOR_ROWS; ++row)
        if (row_name(row)) {
            refresh_row(data, row);
            /* Positions rows mirror their OSD's On/Off, so the native exit save
             * writes back the same value (JC Shine and Reset All are no-ops). */
            ((uint8_t *)data)[row + 2] = !!Settings_Get(TM_SETTING_NATIVE_ROW, grid_page() ? shown_id(row_id(row)) : row_id(row));
        } else {
            Text *text = *(Text **)((uint8_t *)data + (row < 15 ? 0x40 : 0x44));
            Text_SetText(text, (row < 15 ? row : row - 15) + 1, "");
            ((uint8_t *)data)[row + 2] = 0;
        }
    /* Native think animates the cursor row whenever its snapshot differs from
     * the live Boolean; match them so a new page does not fake a toggle. */
    if (RSS_CURSOR < TM_EDITOR_ROWS) RSS_SELECTED = ((uint8_t *)data)[RSS_CURSOR + 2];
    for (unsigned row = 0; row < TM_EDITOR_ROWS; ++row) pose_checkbox(data, row, ((uint8_t *)data)[row + 2]);
    hide_gaps(data);
    refresh_display(data);
    refresh_title(data);
}

static void switch_page(void *data, int forward) {
    /* Save this page exactly as the native exit pass would, including the
     * cursor row's not-yet-animated Boolean, before its rows are rebound. */
    for (unsigned row = 0; row < TM_EDITOR_ROWS; ++row) {
        if (!row_name(row)) continue;
        unsigned value = row == RSS_CURSOR ? RSS_SELECTED : ((uint8_t *)data)[row + 2];
        Settings_Set(TM_SETTING_NATIVE_ROW, row_id(row), !!value);
    }
    Settings_Set(TM_SETTING_EDITOR_PAGE, 0, (editor_page() + (forward ? 1 : TM_EDITOR_PAGES - 1)) % TM_EDITOR_PAGES);
    /* Re-run the native "entry finished" step (state 1 at its last frame): it
     * recreates both Texts through the Load Alt Text hook, which calls
     * OSD_EditorInit, then redraws every checkbox from the new row snapshot. */
    for (unsigned column = 0; column < 2; ++column) {
        Text **text = (Text **)((uint8_t *)data + 0x40 + column * 4);
        if (*text) Text_Destroy(*text);
        *text = 0;
    }
    editor_switching = 1;
    ((uint8_t *)data)[0x1F] = 1;
    JOBJ *menu = *(JOBJ **)((uint8_t *)data + 0x24);
    if (menu) JOBJ_ReqAnimAll(menu, RSS_ENTER_END);
    RSS_BUSY = 1;
}

/* Positions page: A moves the row's OSD to the next free cell and B to the
 * previous one. Reset All needs a second A on its row; B or leaving it cancels. */
static int grid_input(void *data, unsigned buttons, unsigned row) {
    unsigned id = row_id(row);
    if (reset_armed && id != TM_GRID_RESET_ROW) {
        reset_armed = 0;
        for (unsigned r = 0; r < TM_EDITOR_ROWS; ++r) if (row_id(r) == TM_GRID_RESET_ROW) refresh_row(data, r);
    }
    if (!(buttons & (MENU_A | MENU_B))) return 0;
    if (row >= TM_EDITOR_ROWS || !row_name(row)) return 1;
    if (id == TM_GRID_RESET_ROW) {
        int reset = (buttons & MENU_A) && reset_armed;
        reset_armed = (buttons & MENU_A) && !reset;
        /* Every slot has a row on this page; only rows with a cell change. */
        for (unsigned r = 0; reset && r < TM_EDITOR_ROWS; ++r) {
            int slot = row_name(r) ? grid_slot(row_id(r)) : -1;
            if (slot < 0 || !Settings_Get(TM_SETTING_OSD_GRID_CELL, slot)) continue;
            Settings_Set(TM_SETTING_OSD_GRID_CELL, slot, 0);
            refresh_row(data, r);
        }
        refresh_row(data, row);
    } else {
        unsigned slot = grid_slot(id);
        unsigned cell = Settings_Get(TM_SETTING_OSD_GRID_CELL, slot);
        Settings_Set(TM_SETTING_OSD_GRID_CELL, slot, next_cell(slot, cell, buttons & MENU_A));
        refresh_row(data, row);
    }
    /* Positions never toggle the On/Off box: keep the native Boolean unchanged. */
    RSS_SELECTED = ((uint8_t *)data)[row + 2];
    return 1;
}

/* Return whether input was consumed, including on unused rows. A steps a row's
 * choice forward and B backward; R goes to the next page and L to the previous
 * one; Start exits and saves (native, before this hook). D-pad/stick still
 * navigate and X/Y choose the display. */
int OSD_EditorInput(void *data, unsigned buttons, unsigned row) {
    hide_gaps(data); /* Native initialization can clear the model's hidden flags. */
    int armed = editor_armed; editor_armed = 1;
    if (buttons & (MENU_L | MENU_R)) {
        if (!armed) return 1; /* Do not treat the L press that opened this menu as paging. */
        switch_page(data, !!(buttons & MENU_R));
        return 1;
    }
    if (grid_page()) return grid_input(data, buttons, row);
    if (!(buttons & (MENU_A | MENU_B))) return 0;
    if (row >= TM_EDITOR_ROWS || !row_name(row)) return 1;
    int overlay = row_overlay_color(row);
    if (overlay >= 0) {
        /* Off and the colors, like an OSD's, without toggling the hidden box. */
        unsigned value = Settings_Get(overlay, 0);
        value = (value + ((buttons & MENU_A) ? 1 : TM_COLOR_COUNT - 1)) % TM_COLOR_COUNT;
        Settings_Set(overlay, 0, value);
        refresh_row(data, row);
        RSS_SELECTED = ((uint8_t *)data)[row + 2];
        return 1;
    }
    if (row_spots(row)) {
        /* The row's Boolean, which leaving the page saves as the On flag, goes
         * with it, and the checkbox it would animate is hidden. */
        unsigned value = (spots_choice() + ((buttons & MENU_A) ? 1 : TM_RECOVERY_SPOTS_COUNT - 1)) % TM_RECOVERY_SPOTS_COUNT;
        Settings_Set(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS, value > 0);
        Settings_Set(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS_ALL, value > 1);
        refresh_row(data, row);
        RSS_SELECTED = ((uint8_t *)data)[row + 2] = value > 0;
        return 1;
    }
    int line = row_line(row);
    if (line >= 0) {
        /* A line color steps through the colors, with no Off, and never
         * toggles the hidden On/Off box. */
        unsigned color = Settings_Get(TM_SETTING_LINE_COLOR, line);
        color = (color + ((buttons & MENU_A) ? 1 : TM_LineCount(line) - 1)) % TM_LineCount(line);
        Settings_Set(TM_SETTING_LINE_COLOR, line, color);
        refresh_row(data, row);
        RSS_SELECTED = ((uint8_t *)data)[row + 2];
        return 1;
    }
    unsigned id = row_id(row);
    int flag = flag_for(id);
    unsigned field = flag < 0 ? TM_SETTING_OSD_COLOR : TM_SETTING_FLAG;
    unsigned index = flag < 0 ? id : (unsigned)flag;
    unsigned value = Settings_Get(field, index);
    value = flag < 0 ? (value + ((buttons & MENU_A) ? 1 : TM_COLOR_COUNT - 1)) % TM_COLOR_COUNT : !value;
    Settings_Set(field, index, value);
    refresh_row(data, row);
    /* Leave the row byte at its old value: native think detects this difference,
     * animates the checkbox, then copies the selected Boolean into that byte. */
    RSS_SELECTED = !!value;
    return 1;
}
