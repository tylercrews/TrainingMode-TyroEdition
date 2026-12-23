#include "edgeguard.h"
#include "recovery.c"
#include "threat_lines.h"

// how far inland the cpu starts, and the hmn with Player Position on Close
#define DISTANCE_FROM_LEDGE 15
// how far inland the hmn starts with Player Position on At Ledge
#define AT_LEDGE_DISTANCE 5

// how far off the ledge a launch starts when it can't start on the stage
#define LAUNCH_OFF_LEDGE 2

// how many frames after a shine's hitlag the fastest waveland out of it lands:
// the shine can jump on its 4th frame, then Fox's 3 frame jumpsquat, and the air
// dodge lands on the frame it starts
#define SHINE_WAVELAND_FRAMES 6
// how far inland that waveland stops at the latest
#define WAVELAND_STOP 2

// how many frames it takes to reset after the cpu dies or successfully recovers
#define RESET_DELAY 30

static int reset_timer = -1;
static int edgeguard_timer = 0;
static u32 saved_recovery = 0;
EventMenu *Event_Menu = &Menu_Main;

// Saved settings ---------------------------------------

/* Saved field for each Custom Knockback row, in row order. */
static const u8 CustomKnockback_Prefs[OPT_CUSTOMKB_COUNT] = {
    TM_EG_KB_MIN, TM_EG_KB_MAX, TM_EG_ANGLE_MIN, TM_EG_ANGLE_MAX,
    TM_EG_CPU_PERCENT_MIN, TM_EG_CPU_PERCENT_MAX,
};

/* The saved value of each Side row, in row order. */
static const u8 Side_Saved[EG_SIDE_COUNT] = {
    [EG_SIDE_LEFT] = TM_EG_SIDE_LEFT,
    [EG_SIDE_RIGHT] = TM_EG_SIDE_RIGHT,
    [EG_SIDE_RANDOM] = TM_EG_SIDE_RANDOM,
};

/* A CPU with another's moves shares what's saved of its rows, which are the same
 * ones in the same order. */
static EventMenu *SavedAs(EventMenu *menu) {
    if (menu == &RecMenu_Pichu) return &RecMenu_Pikachu;
    if (menu == &RecMenu_Ganondorf) return &RecMenu_Falcon;
    if (menu == &RecMenu_Roy) return &RecMenu_Marth;
    if (menu == &RecMenu_Mario) return &RecMenu_DrMario;
    if (menu == &RecMenu_YoungLink) return &RecMenu_Link;
    return menu;
}

/* A menu with no mask of its own: every row is in Recovery_MoreRows. */
#define PREF_MORE_ROWS TM_EG_PREF_COUNT

static int RecoveryPref(EventMenu *menu) {
    menu = SavedAs(menu);
    if (menu == &RecMenu_Fox) return TM_EG_RECOVERY_FOX;
    if (menu == &RecMenu_Falco) return TM_EG_RECOVERY_FALCO;
    if (menu == &RecMenu_Sheik) return TM_EG_RECOVERY_SHEIK;
    if (menu == &RecMenu_Falcon) return TM_EG_RECOVERY_FALCON;
    if (menu == &RecMenu_Marth) return TM_EG_RECOVERY_MARTH;
    if (menu == &RecMenu_Yoshi) return TM_EG_RECOVERY_YOSHI;
    if (menu == &RecMenu_Peach) return TM_EG_RECOVERY_PEACH;
    if (menu == &RecMenu_Luigi) return TM_EG_RECOVERY_LUIGI;
    if (menu == &RecMenu_DrMario) return TM_EG_RECOVERY_DRMARIO;
    if (menu == &RecMenu_IceClimbers) return TM_EG_RECOVERY_ICECLIMBERS;
    if (menu == &RecMenu_Puff) return TM_EG_RECOVERY_PUFF;
    if (menu == &RecMenu_Samus) return TM_EG_RECOVERY_SAMUS;
    if (menu == &RecMenu_Pikachu) return TM_EG_RECOVERY_PIKACHU;
    if (menu == &RecMenu_GameWatch || menu == &RecMenu_Zelda || menu == &RecMenu_Mewtwo || menu == &RecMenu_DK
        || menu == &RecMenu_Link || menu == &RecMenu_Bowser
        || menu == &RecMenu_Kirby || menu == &RecMenu_Ness)
        return PREF_MORE_ROWS;
    return -1;
}

/* Fox's and Falco's first mask keeps the six bits it had before the side-B
 * rows: bit N there is row SpacieSavedRows[N], so the old Illusion bit is now
 * Instant. Their other side-B rows are a second mask, in row order, and Firefox
 * To Ledge, a row added later, has a bit of its own. */
static const u8 SpacieSavedRows[] = {
    OPT_SPACIES_FF_LOW, OPT_SPACIES_FF_MID, OPT_SPACIES_FF_HIGH, OPT_SPACIES_JUMP,
    OPT_SPACIES_SIDEB_INSTANT, OPT_SPACIES_FASTFALL,
};
#define SPACIE_SIDEB_FIRST OPT_SPACIES_SIDEB_SWEETSPOT
typedef char edgeguard_spacie_masks[(countof(SpacieSavedRows) + 1 == SPACIE_SIDEB_FIRST &&
    OPT_SPACIES_AIRDODGE - SPACIE_SIDEB_FIRST == 5) ? 1 : -1];

/* Luigi's first mask keeps its five bits, Fast Mashing still bit 4. The rows
 * added above that row are a second mask, in row order. */
#define LUIGI_ROWS2_FIRST OPT_LUIGI_UPB_SWEETSPOT
typedef char edgeguard_luigi_masks[(OPT_LUIGI_FAST_MASH == LUIGI_ROWS2_FIRST + 2 &&
    OPT_LUIGI_AIRDODGE == OPT_LUIGI_FAST_MASH + 1) ? 1 : -1];

/* The rows added since T14, in their saved bit order (TM_EG_RECOVERY_MORE, then
 * TM_EG_RECOVERY_MORE2): only ever add to the end. Pikachu's and Pichu's own mask has room for theirs. A bit
 * is what's different from the row's default, so they all start at 0. */
static const struct { EventMenu *menu; u8 row, on; } Recovery_MoreRows[] = {
    { &RecMenu_Fox, OPT_SPACIES_AIRDODGE },
    { &RecMenu_Falco, OPT_SPACIES_AIRDODGE },
    { &RecMenu_Sheik, OPT_SHEIK_AIRDODGE },
    { &RecMenu_Falcon, OPT_FALCON_AIRDODGE },
    { &RecMenu_Marth, OPT_MARTH_AIRDODGE },
    { &RecMenu_Peach, OPT_PEACH_AIRDODGE },
    { &RecMenu_Luigi, OPT_LUIGI_AIRDODGE },
    { &RecMenu_DrMario, OPT_DRMARIO_AIRDODGE },
    { &RecMenu_IceClimbers, OPT_ICS_AIRDODGE },
    { &RecMenu_Puff, OPT_PUFF_AIRDODGE },
    { &RecMenu_Samus, OPT_SAMUS_AIRDODGE },
    { &RecMenu_Falcon, OPT_FALCON_SIDEB },
    { &RecMenu_GameWatch, OPT_GAW_JUMP, 1 },
    { &RecMenu_GameWatch, OPT_GAW_FIRE_EARLY },
    { &RecMenu_GameWatch, OPT_GAW_PANIC },
    { &RecMenu_GameWatch, OPT_GAW_AIRDODGE },
    { &RecMenu_Zelda, OPT_VANISH_LEDGE, 1 },
    { &RecMenu_Zelda, OPT_VANISH_STAGE, 1 },
    { &RecMenu_Zelda, OPT_VANISH_HIGH, 1 },
    { &RecMenu_Zelda, OPT_VANISH_JUMP, 1 },
    { &RecMenu_Zelda, OPT_VANISH_AIRDODGE },
    { &RecMenu_Mewtwo, OPT_VANISH_LEDGE, 1 },
    { &RecMenu_Mewtwo, OPT_VANISH_STAGE, 1 },
    { &RecMenu_Mewtwo, OPT_VANISH_HIGH, 1 },
    { &RecMenu_Mewtwo, OPT_VANISH_JUMP, 1 },
    { &RecMenu_Mewtwo, OPT_VANISH_AIRDODGE },
    { &RecMenu_DK, OPT_DK_JUMP, 1 },
    { &RecMenu_DK, OPT_DK_SPIN_EARLY },
    { &RecMenu_DK, OPT_DK_HEADBUTT },
    { &RecMenu_DK, OPT_DK_AIRDODGE },
    { &RecMenu_Link, OPT_LINK_JUMP, 1 },
    { &RecMenu_Link, OPT_LINK_GRAPPLE, 1 },
    { &RecMenu_Link, OPT_LINK_SPIN_EARLY },
    { &RecMenu_Link, OPT_LINK_AIRDODGE },
    { &RecMenu_Bowser, OPT_BOWSER_JUMP, 1 },
    { &RecMenu_Bowser, OPT_BOWSER_FORTRESS_EARLY },
    { &RecMenu_Bowser, OPT_BOWSER_BOMB },
    { &RecMenu_Bowser, OPT_BOWSER_AIRDODGE },
    { &RecMenu_Kirby, OPT_KIRBY_JUMP_HIGH, 1 },
    { &RecMenu_Kirby, OPT_KIRBY_JUMP_LOW, 1 },
    { &RecMenu_Kirby, OPT_KIRBY_CUTTER, 1 },
    { &RecMenu_Kirby, OPT_KIRBY_CUTTER_EARLY },
    { &RecMenu_Kirby, OPT_KIRBY_AERIALS, 1 },
    { &RecMenu_Kirby, OPT_KIRBY_AIRDODGE },
    { &RecMenu_Ness, OPT_NESS_JUMP, 1 },
    { &RecMenu_Ness, OPT_NESS_LEDGE, 1 },
    { &RecMenu_Ness, OPT_NESS_STAGE, 1 },
    { &RecMenu_Ness, OPT_NESS_AIRDODGE },
};
#define MORE_PREF(row) (TM_EG_RECOVERY_MORE + (row) / TM_EG_RECOVERY_MORE_ROWS)
#define MORE_BIT(row) (1u << (row) % TM_EG_RECOVERY_MORE_ROWS)
typedef char edgeguard_more_rows[(countof(Recovery_MoreRows) <= 2 * TM_EG_RECOVERY_MORE_ROWS &&
    TM_EG_RECOVERY_MORE2 == TM_EG_RECOVERY_MORE + 1 && 1u << TM_EG_RECOVERY_MORE_ROWS == TM_EG_RECOVERY_MORE_COUNT) ? 1 : -1];

static int RecoveryPrefSideB(EventMenu *menu) {
    if (menu == &RecMenu_Fox) return TM_EG_RECOVERY_FOX_SIDEB;
    if (menu == &RecMenu_Falco) return TM_EG_RECOVERY_FALCO_SIDEB;
    return -1;
}

static int RecoveryPrefUpB(EventMenu *menu) {
    return menu == &RecMenu_Fox ? TM_EG_RECOVERY_FOX_UPB : TM_EG_RECOVERY_FALCO_UPB;
}

/* A menu's rows from its own masks, without the ones in Recovery_MoreRows. */
static u32 LoadOwnRows(EventMenu *menu, int pref) {
    if (pref == PREF_MORE_ROWS)
        return 0;
    u32 mask = TM_GetSetting(TM_SETTING_EDGEGUARD, pref);
    if (menu == &RecMenu_Luigi)
        return (mask & 0xF) | (((mask >> 4) & 1) << OPT_LUIGI_FAST_MASH)
            | (TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_RECOVERY_LUIGI2) << LUIGI_ROWS2_FIRST);
    int sideb = RecoveryPrefSideB(menu);
    if (sideb < 0)
        return mask;
    u32 rows = TM_GetSetting(TM_SETTING_EDGEGUARD, sideb) << SPACIE_SIDEB_FIRST;
    rows |= TM_GetSetting(TM_SETTING_EDGEGUARD, RecoveryPrefUpB(menu)) << OPT_SPACIES_FF_LEDGE;
    for (u32 bit = 0; bit < countof(SpacieSavedRows); ++bit)
        rows |= ((mask >> bit) & 1) << SpacieSavedRows[bit];
    return rows;
}

/* The saved rows of a recovery menu: bit N is row N. */
static u32 LoadRecoveryRows(EventMenu *menu, int pref) {
    menu = SavedAs(menu);
    u32 rows = LoadOwnRows(menu, pref);
    for (u32 i = 0; i < countof(Recovery_MoreRows); ++i)
        if (Recovery_MoreRows[i].menu == menu) {
            bool changed = (TM_GetSetting(TM_SETTING_EDGEGUARD, MORE_PREF(i)) & MORE_BIT(i)) != 0;
            rows |= (changed ^ Recovery_MoreRows[i].on) << Recovery_MoreRows[i].row;
        }
    return rows;
}

static void SaveRecoveryRows(EventMenu *menu, int pref, u32 rows) {
    menu = SavedAs(menu);
    for (u32 i = 0; i < countof(Recovery_MoreRows); ++i) {
        if (Recovery_MoreRows[i].menu != menu)
            continue;
        u32 row = 1u << Recovery_MoreRows[i].row;
        u32 more = TM_GetSetting(TM_SETTING_EDGEGUARD, MORE_PREF(i)) & ~MORE_BIT(i);
        if (!!(rows & row) != Recovery_MoreRows[i].on)
            more |= MORE_BIT(i);
        TM_SetSetting(TM_SETTING_EDGEGUARD, MORE_PREF(i), more);
        rows &= ~row; // not in its own mask
    }
    if (pref == PREF_MORE_ROWS)
        return;

    int sideb = RecoveryPrefSideB(menu);
    if (menu == &RecMenu_Luigi) {
        TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_RECOVERY_LUIGI2, (rows >> LUIGI_ROWS2_FIRST) & 3);
        rows = (rows & 0xF) | (((rows >> OPT_LUIGI_FAST_MASH) & 1) << 4);
    } else if (sideb >= 0) {
        TM_SetSetting(TM_SETTING_EDGEGUARD, sideb, rows >> SPACIE_SIDEB_FIRST);
        TM_SetSetting(TM_SETTING_EDGEGUARD, RecoveryPrefUpB(menu), (rows >> OPT_SPACIES_FF_LEDGE) & 1);
        u32 mask = 0;
        for (u32 bit = 0; bit < countof(SpacieSavedRows); ++bit)
            mask |= ((rows >> SpacieSavedRows[bit]) & 1) << bit;
        rows = mask;
    }
    TM_SetSetting(TM_SETTING_EDGEGUARD, pref, rows);
}

/* Custom has its own distance, and a shine its own height. */
static void GreyKnockback(void) {
    bool custom = Options_Main[OPT_MAIN_KB_HEIGHT].val == KB_HEIGHT_CUSTOM;
    Options_Main[OPT_MAIN_KB_DISTANCE].disable = custom;
    Options_Main[OPT_MAIN_KB_HEIGHT].disable = !custom && Options_Main[OPT_MAIN_KB_DISTANCE].val == KB_DISTANCE_SHINE;
}

/* Height shares the field of the Hit Strength it replaced. Distance is stored
 * plus 1, so 0 is a save from before these rows, which only has Hit Strength:
 * each of its choices becomes the nearest spot. */
static void LoadKnockback(void) {
    static const u8 from_hit_strength[TM_EG_KB_HEIGHT_COUNT][2] = {
        { KB_HEIGHT_LOW, KB_DISTANCE_CLOSE },      // Weak
        { KB_HEIGHT_LOW, KB_DISTANCE_NEAR },       // Normal
        { KB_HEIGHT_HIGH, KB_DISTANCE_MEDIUM },    // Hard
        { KB_HEIGHT_VERY_LOW, KB_DISTANCE_FAR },   // Shallow
        { KB_HEIGHT_CUSTOM, KB_DISTANCE_NEAR },    // Custom
    };
    int height = TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_KB_HEIGHT);
    int distance = TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_KB_DISTANCE);
    if (distance == 0) {
        distance = from_hit_strength[height][1] + 1;
        height = from_hit_strength[height][0];
    }
    Options_Main[OPT_MAIN_KB_HEIGHT].val = height;
    Options_Main[OPT_MAIN_KB_DISTANCE].val = distance - 1;
    GreyKnockback();
}

static void SaveSettings(void) {
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_SIDE, Side_Saved[Options_Main[OPT_MAIN_SIDE].val]);
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_PLAYER_PERCENT, Options_Main[OPT_MAIN_PERCENT].val);
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_PLAYER_POSITION, Options_Main[OPT_MAIN_POSITION].val);
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_KB_HEIGHT, Options_Main[OPT_MAIN_KB_HEIGHT].val);
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_KB_DISTANCE, Options_Main[OPT_MAIN_KB_DISTANCE].val + 1);
    for (int i = 0; i < OPT_CUSTOMKB_COUNT; ++i)
        TM_SetSetting(TM_SETTING_EDGEGUARD, CustomKnockback_Prefs[i], Options_CustomKnockback[i].val);
}

static void LoadSettings(EventMenu *recovery_menu) {
    int side = TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_SIDE);
    for (int row = 0; row < EG_SIDE_COUNT; ++row)
        if (Side_Saved[row] == side)
            Options_Main[OPT_MAIN_SIDE].val = row;
    Options_Main[OPT_MAIN_PERCENT].val = TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_PLAYER_PERCENT);
    Options_Main[OPT_MAIN_POSITION].val = TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_PLAYER_POSITION);
    LoadKnockback();
    for (int i = 0; i < OPT_CUSTOMKB_COUNT; ++i)
        Options_CustomKnockback[i].val = TM_GetSetting(TM_SETTING_EDGEGUARD, CustomKnockback_Prefs[i]);
    Options_Main[OPT_MAIN_KB_TRAJECTORY].val = Options_Main[OPT_MAIN_KB_TRAJECTORY].val_prev =
        !!TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_KB_TRAJECTORY);
    Options_Main[OPT_MAIN_BLAST_ZONES].val = Options_Main[OPT_MAIN_BLAST_ZONES].val_prev =
        !!TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_BLAST_ZONES);
    Options_Main[OPT_MAIN_RECOVERY_PUNISH].val = Options_Main[OPT_MAIN_RECOVERY_PUNISH].val_prev =
        !!TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH);
    Options_Main[OPT_MAIN_CAMERA].val = Options_Main[OPT_MAIN_CAMERA].val_prev =
        TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_CAMERA);
    Options_Main[OPT_MAIN_SPOTS_PLAYER].val = Options_Main[OPT_MAIN_SPOTS_PLAYER].val_prev =
        TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_SPOTS_PLAYER);
    Options_Main[OPT_MAIN_SPOTS_CPU].val = Options_Main[OPT_MAIN_SPOTS_CPU].val_prev =
        TM_GetSetting(TM_SETTING_EDGEGUARD, TM_EG_SPOTS_CPU);

    int pref = RecoveryPref(recovery_menu);
    if (pref < 0)
        return;
    u32 rows = LoadRecoveryRows(recovery_menu, pref);
    for (int opt = 0; opt < recovery_menu->option_num; ++opt)
        recovery_menu->options[opt].val = (rows >> opt) & 1;
}

/* The recovery toggles are shared with the Lab, so they have no OnChange.
 * Save them whenever the CPU's flags change instead. */
static void SaveRecovery(GOBJ *cpu, u32 opt_flags) {
    if (opt_flags == saved_recovery)
        return;
    saved_recovery = opt_flags;
    FighterData *cpu_data = cpu->userdata;
    EventMenu *menu = RecoveryMenus[cpu_data->kind];
    int pref = RecoveryPref(menu);
    if (pref >= 0)
        SaveRecoveryRows(menu, pref, opt_flags);
}

/* Toggles changed in the pause menu before any Think frame. */
static void FlushRecovery(void) {
    GOBJ *cpu = Fighter_GetGObj(1);
    SaveRecovery(cpu, RecoveryMenuOptFlags(cpu));
}

// Event ------------------------------------------------

static void UpdatePosition(GOBJ *fighter) {
    FighterData *data = fighter->userdata;

    Vec3 pos = data->phys.pos;
    data->coll_data.topN_Curr = pos;
    data->coll_data.topN_CurrCorrect = pos;
    data->coll_data.topN_Prev = pos;
    data->coll_data.topN_Proj = pos;
    data->coll_data.coll_test = *stc_colltest;
}

static void UpdateCameraBox(GOBJ *fighter) {
    Fighter_UpdateCameraBox(fighter);

    FighterData *data = fighter->userdata;
    CmSubject *subject = data->camera_subject;
    subject->boundleft_curr = subject->boundleft_proj;
    subject->boundright_curr = subject->boundright_proj;

    Match_CorrectCamera();
}

static bool IsGroundActionable(GOBJ *fighter) {
    FighterData *data = fighter->userdata;

    // ensure grounded
    if (data->phys.air_state == 1)
        return false;

    int state = data->state_id;

    if (InHitstunAnim(state) && HitstunEnded(fighter))
        return true;

    if (state == ASID_LANDING && data->state.frame >= data->attr.normal_landing_lag)
        return true;
        
    return state == ASID_WAIT
        || state == ASID_WALKSLOW
        || state == ASID_WALKMIDDLE
        || state == ASID_WALKFAST
        || state == ASID_RUN
        || state == ASID_SQUATWAIT
        || state == ASID_OTTOTTOWAIT
        || state == ASID_GUARD;
}

static void Exit(GOBJ *menu) {
    FlushRecovery();
    Memcard_SaveIfChanged();
    stc_match->state = 3;
    Match_EndVS();
}

static void Reset_Subchar(GOBJ *sub, GOBJ *main) {
    // Every subchar has a force that attracts them to the main char's position a few frames ago.
    // When the main character teleports during a reset,
    // we need to reset the past position data of the subchar so that 
    // they aren't attracted to the main char's previous position across the stage.

    FighterData *main_data = main->userdata;
    FighterData *sub_data = sub->userdata;
    Vec3 pos = main_data->phys.pos;
    float facing = main_data->facing_direction;
    for (u32 i = 0; i < countof(sub_data->cpu.leader_log); ++i) {
        CPULeaderLog *log = &sub_data->cpu.leader_log[i];
        log->pos = pos;
        log->facing_direction = facing;
    }
}

/* How far inland the hmn starts. Halfway and Mid Stage scale with the stage:
 * half of, and all of, the distance from this ledge to the stage's center. */
static float PlayerDistance(int side_idx) {
    int position = Options_Main[OPT_MAIN_POSITION].val;
    if (position == TM_EG_POSITION_AT_LEDGE)
        return AT_LEDGE_DISTANCE;
    if (position != TM_EG_POSITION_HALFWAY && position != TM_EG_POSITION_MID_STAGE)
        return DISTANCE_FROM_LEDGE;
    float center = (ledge_positions[0].X + ledge_positions[1].X) * 0.5f;
    float distance = fabs(ledge_positions[side_idx].X - center);
    if (position == TM_EG_POSITION_HALFWAY)
        distance *= 0.5f;
    return distance > DISTANCE_FROM_LEDGE ? distance : DISTANCE_FROM_LEDGE;
}

/* The bair starts 5 units above the ground, or above y = 0 like before when
 * the ground is lower. Mid stage can be higher than the ledges on some stages. */
static float PlayerHeight(float x, int side_idx) {
    Vec3 ground, slope;
    int line, kind;
    float y = ledge_positions[side_idx].Y;
    if (GrColl_RaycastGround(&ground, &line, &kind, &slope, -1, -1, -1, 0, x, y + 10, x, y - 20, 0)
        && ground.Y > 0.f)
        return ground.Y + 5.f;
    return 5.f;
}

/* This attempt's launch is Fox's shine. It doesn't put the heavier CPUs in
 * tumble, so they can do anything as soon as hitstun's over, like after the real
 * one. By the time Fox could be out of the shine and in a waveland the CPU's
 * been flying for launch_frames, so that's where the attempt starts. */
static bool launch_shined;
static int launch_frames;

/* How fast a waveland `inland` of the ledge starts sliding at it: as fast as the
 * shallowest air dodge lands, or if that would go too far, like a steeper one,
 * so it stops on the stage. */
static float WavelandSpeed(FighterData *ft, float inland) {
    ftCommonData *common = *stc_ftcommon;
    float speed = fmin(common->escapeair_vel * THREAT_WD_COS * common->escapeair_veldecaymult,
                       ft->attr.grounded_max_horizontal_velocity);
    for (; speed > 0.f; speed -= 0.02f) {
        float left = speed;
        if (ThreatLines_Slide(ft, &left, 60) <= inland - WAVELAND_STOP)
            return speed;
    }
    return 0.f;
}

/* Fox Shine's start: the waveland out of the shine, facing and sliding at the
 * ledge, with all its landing lag to go. */
static void Reset_HMNWaveland(GOBJ *hmn, int side, float distance) {
    FighterData *ft = hmn->userdata;
    Vec3 ground, slope;
    int line, kind;
    float x = ft->phys.pos.X, y = ledge_positions[side > 0].Y;
    ft->facing_direction = side;
    if (GrColl_RaycastGround(&ground, &line, &kind, &slope, -1, -1, -1, 0, x, y + 10, x, y - 20, 0)) {
        ft->phys.pos = ground;
        ft->coll_data.ground_index = line;
    }
    UpdatePosition(hmn);
    EnvironmentCollision_WaitLanding(hmn);
    Fighter_SetGrounded(ft);
    Fighter_EnterSpecialLanding(hmn, 0, (*stc_ftcommon)->x344);
    ft->phys.self_vel.X = ft->phys.self_vel_ground.X = WavelandSpeed(ft, distance) * side;
    Fighter_UpdateStateFrameInfo(hmn);
}

static void Reset_HMN(GOBJ *hmn, int side_idx, int dmg, float distance) {
    FighterData *hmn_data = hmn->userdata;

    int side = side_idx * 2 - 1;
    hmn_data->facing_direction = -side;
    float ledge_x = ledge_positions[side_idx].X - distance * side;

    // set phys
    hmn_data->phys.kb_vel.X = 0.f;
    hmn_data->phys.kb_vel.Y = 0.f;
    hmn_data->phys.self_vel.X = 0.f;
    hmn_data->phys.self_vel.Y = 0.f;
    hmn_data->phys.pos.X = ledge_x;
    hmn_data->phys.pos.Y = PlayerHeight(ledge_x, side_idx);
    UpdatePosition(hmn);
    
    // set hmn action state
    if (launch_shined) {
        Reset_HMNWaveland(hmn, side, distance);
    } else {
        hmn_data->jump.jumps_used = 1;
        Fighter_EnterAerial(hmn, ASID_ATTACKAIRB);
        Fighter_ApplyAnimation(hmn, 7, 1, 0);
        hmn_data->state.frame = 7;
        hmn_data->script.script_event_timer = 0;
        Fighter_SubactionFastForward(hmn);

        Fighter_UpdateStateFrameInfo(hmn);
        Fighter_HitboxDisableAll(hmn);
        hmn_data->script.script_current = 0;
    }
    
    // fix camera
    UpdateCameraBox(hmn);

    // give hitlag
    hmn_data->dmg.hitlag_frames = 7;
    hmn_data->flags.hitlag = 1;
    hmn_data->flags.hitlag_unk = 1;
    
    // percent
    hmn_data->dmg.percent = dmg;
    Fighter_SetHUDDamage(hmn_data->ply, dmg);
}

/* A launch `frames` after it leaves hitlag: how far along the knockback it is,
 * how far it's fallen, and the speed left of both (as SolveLaunch has them). */
typedef struct LaunchFlight {
    float along, speed, fallen, fall_speed;
} LaunchFlight;
static LaunchFlight FlyKnockback(FighterData *ft, float kb_mag, int frames) {
    LaunchFlight f = { .speed = kb_mag * (*stc_ftcommon)->force_applied_to_kb_mag_multiplier };
    for (int i = 0; i < frames; ++i) {
        f.speed -= (*stc_ftcommon)->kb_frameDecay;
        f.along += f.speed;
        f.fall_speed = fmin(f.fall_speed + ft->attr.gravity, ft->attr.terminal_velocity);
        f.fallen += f.fall_speed;
    }
    return f;
}

/* This attempt's hitstun state. */
static int LaunchState(float kb_mag) {
    if (launch_shined && kb_mag * (*stc_ftcommon)->x154 < (*stc_ftcommon)->x160)
        return ASID_DAMAGEAIR3;
    return kb_mag > 130.f ? ASID_DAMAGEFLYHI : ASID_DAMAGEFLYN;
}

static void Reset_CPU(GOBJ *cpu, int side_idx, int dmg, float kb_mag, float kb_angle, float distance) {
    FighterData *cpu_data = cpu->userdata;
    // Nana keeps the game's own AI, which follows Popo's inputs.
    if (!cpu_data->flags.ms)
        cpu_data->cpu.ai = 15;

    int side = side_idx * 2 - 1;
    cpu_data->facing_direction = -side;
    float ledge_x = ledge_positions[side_idx].X - distance * side;
    float angle_rad = kb_angle * M_1DEGREE;
    LaunchFlight flight = FlyKnockback(cpu_data, kb_mag, launch_frames);
    
    // set phys
    cpu_data->phys.kb_vel.X = 0.f;
    cpu_data->phys.kb_vel.Y = 0.f;
    cpu_data->phys.self_vel.X = 0.f;
    cpu_data->phys.self_vel.Y = 0.f;
    cpu_data->phys.pos.X = ledge_x + cos(angle_rad) * flight.along * side;
    cpu_data->phys.pos.Y = sin(angle_rad) * flight.along - flight.fallen;
    UpdatePosition(cpu);
    
    cpu_data->jump.jumps_used = 1;
    
    // set cpu action state
    int state = LaunchState(kb_mag);
    Fighter_EnterFall(cpu);
    ActionStateChange(launch_frames, 1, 0, cpu, state, 0x40, 0);
    Fighter_UpdateStateFrameInfo(cpu);
    
    // fix camera
    UpdateCameraBox(cpu);
    
    // give cpu knockback
    cpu_data->phys.kb_vel.X = cos(angle_rad) * flight.speed * (float)side;
    cpu_data->phys.kb_vel.Y = sin(angle_rad) * flight.speed;
    cpu_data->phys.self_vel.Y = -flight.fall_speed;

    float kb_frames = (float)((int)((*stc_ftcommon)->x154 * kb_mag) - launch_frames);
    memcpy(&cpu_data->state_var.state_var1, &kb_frames, sizeof(float));
    cpu_data->flags.hitstun = 1;
    Fighter_EnableCollUpdate(cpu_data);

    // give hitlag
    cpu_data->dmg.hitlag_frames = 7;
    cpu_data->flags.hitlag = 1;
    cpu_data->flags.hitlag_unk = 1;

    // The savestate brings back whatever the flag was on the first frame.
    Recovery_RefreshCyclone(cpu_data);

    // percent
    cpu_data->dmg.percent = dmg;
    Fighter_SetHUDDamage(cpu_data->ply, dmg);
}

/* The knockback and angle that end this CPU's hitstun (x, y) from where it's
 * launched. Hitstun lasts floor(0.4 * knockback) frames. Every frame the
 * knockback speed, 0.03 * knockback less 0.051 a frame, carries the CPU along
 * the angle and it falls by its own speed (Fighter_procUpdate), so each length
 * of hitstun has one knockback that covers the distance. The right length is
 * the first that knockback doesn't outlast. */
static void SolveLaunch(FighterData *ft, float x, float y, float *mag, float *angle) {
    float speed = (*stc_ftcommon)->force_applied_to_kb_mag_multiplier;
    float rate = (*stc_ftcommon)->x154;
    float decay = (*stc_ftcommon)->kb_frameDecay;
    float fall = 0.f, fall_speed = 0.f, rise = y;
    for (int frames = 1; frames < 300; ++frames) {
        fall_speed = fmin(fall_speed + ft->attr.gravity, ft->attr.terminal_velocity);
        fall += fall_speed;
        rise = y + fall;
        float distance = sqrtf(x * x + rise * rise);
        *mag = (distance / frames + decay * (frames + 1) * 0.5f) / speed;
        if ((int)(rate * *mag) <= frames) {
            *mag = fmax(*mag, (frames + 0.01f) / rate); // exactly `frames` of hitstun
            break;
        }
    }
    *angle = atan2(rise, x) / M_1DEGREE;
}

/* Whether a launch from `inland` of the ledge stays off the stage. Landing in
 * hitstun would be a knockdown, not a recovery. */
static bool LaunchClearsStage(FighterData *ft, float inland, float mag, float angle) {
    float speed = mag * (*stc_ftcommon)->force_applied_to_kb_mag_multiplier;
    float cos_angle = cos(angle * M_1DEGREE), sin_angle = sin(angle * M_1DEGREE);
    float out = -inland, height = 0.f, fall_speed = 0.f;
    while (out < 0.f) {
        speed -= (*stc_ftcommon)->kb_frameDecay;
        if (speed <= 0.f)
            return false;
        fall_speed = fmin(fall_speed + ft->attr.gravity, ft->attr.terminal_velocity);
        out += speed * cos_angle;
        height += speed * sin_angle - fall_speed;
        if (height < 1.f)
            return false;
    }
    return true;
}

#include "edgeguard_sweetspot.h"

/* Fox's shine (PlFx.dat): straight out, from just off the edge. Its set knockback
 * goes by weight and not percent, so it's the same every time. */
static void ShineLaunch(FighterData *ft, float *distance, float *mag, float *angle) {
    ftHit shine = { .angle = 0, .kb_growth = 100, .wdsk = 80, .kb = 0 };
    *mag = Fighter_KnockbackCalculate(1.f, 1.f, 1.f, ft->attr.weight, ft, &shine, 5);
    *angle = shine.angle;
    *distance = -LAUNCH_OFF_LEDGE;
}

/* This attempt's knockback and angle, from `distance` inland of the ledge or,
 * if that launch would touch the stage, from just off it. Floaty CPUs need that
 * to end low: they fall too little in hitstun for an upward launch to get
 * there. Returns the CPU's percent. */
static int ChooseLaunch(FighterData *ft, u32 opt_flags, int side_idx, float *distance, float *mag, float *angle) {
    int height = Options_Main[OPT_MAIN_KB_HEIGHT].val;
    sweet_move = SWEET_NONE;
    launch_shined = false;
    launch_frames = 0;
    if (height == KB_HEIGHT_CUSTOM) {
        EventOption *custom = Options_CustomKnockback;
        int mag_min = custom[OPT_CUSTOMKB_MAGMIN].val, mag_max = custom[OPT_CUSTOMKB_MAGMAX].val;
        int ang_min = custom[OPT_CUSTOMKB_ANGMIN].val, ang_max = custom[OPT_CUSTOMKB_ANGMAX].val;
        int dmg_min = custom[OPT_CUSTOMKB_DMGMIN].val, dmg_max = custom[OPT_CUSTOMKB_DMGMAX].val;
        *mag = mag_min + (mag_max - mag_min) * HSD_Randf();
        *angle = ang_min + (ang_max - ang_min) * HSD_Randf();
        return dmg_min + HSD_Randi(dmg_max - dmg_min);
    }
    if (height == KB_HEIGHT_RANDOM)
        height = KB_HEIGHT_VERY_HIGH + HSD_Randi(KB_HEIGHT_CUSTOM - KB_HEIGHT_VERY_HIGH);
    int spot = Options_Main[OPT_MAIN_KB_DISTANCE].val;
    int percent = KB_PERCENT_MIN + HSD_Randi(KB_PERCENT_MAX - KB_PERCENT_MIN);
    if (spot == KB_DISTANCE_SHINE) {
        launch_shined = true;
        launch_frames = SHINE_WAVELAND_FRAMES;
        ShineLaunch(ft, distance, mag, angle);
        return percent;
    }
    if (height == KB_HEIGHT_SWEETSPOT) {
        float start = *distance;
        sweet_percent = percent;
        if (Sweet_Choose(ft, opt_flags, side_idx, spot, distance, mag, angle))
            return percent;
        *distance = start;
        height = KB_HEIGHT_LOW;
    }
    if (spot == KB_DISTANCE_RANDOM)
        spot = KB_DISTANCE_CLOSE + HSD_Randi(KB_DISTANCE_RANGES - KB_DISTANCE_CLOSE);

    KBRange ups = Knockback_Heights[height], outs = Knockback_Distances[spot];
    float up = ups.min + (ups.max - ups.min) * HSD_Randf();
    float out = outs.min + (outs.max - outs.min) * HSD_Randf();
    float y = ledge_positions[side_idx].Y + up; // launches start at y = 0
    SolveLaunch(ft, out + *distance, y, mag, angle);
    if (!LaunchClearsStage(ft, *distance, *mag, *angle)) {
        *distance = -LAUNCH_OFF_LEDGE;
        SolveLaunch(ft, out + *distance, y, mag, angle);
    }
    return percent;
}

/* This attempt's ledge index: Left and Right are rows 0 and 1. */
static int ChooseSide(void) {
    int side = Options_Main[OPT_MAIN_SIDE].val;
    return side == EG_SIDE_RANDOM ? HSD_Randi(2) : side;
}

static void Reset(void) {
    event_vars->Savestate_Load_v1(event_vars->savestate, Savestate_Silent);
    edgeguard_timer = 0;

    for (int ply = 0; ply < 2; ++ply) {
        MatchHUDElement *hud = &stc_matchhud->element_data[ply];
        if (hud->is_removed == 1)
            Match_CreateHUD(ply);
    }

    // 0 is the left ledge: the fighters start inland of it and the cpu is
    // launched leftward. 1 is the right.
    int side_idx = ChooseSide();
    int hmn_dmg = Options_Main[OPT_MAIN_PERCENT].val;

    // The cpu keeps its usual launch spot, unless the hmn starts closer to the
    // ledge: then the cpu is launched from the hmn's spot, so the bair still
    // sends it out from in front of the hmn.
    float hmn_distance = PlayerDistance(side_idx);
    float cpu_distance = hmn_distance < DISTANCE_FROM_LEDGE ? hmn_distance : DISTANCE_FROM_LEDGE;

    GOBJ *hmn = Fighter_GetSubcharGObj(0, 0);
    GOBJ *cpu = Fighter_GetSubcharGObj(1, 0);
    float kb_mag, kb_angle;
    int cpu_dmg = ChooseLaunch(cpu->userdata, RecoveryMenuOptFlags(cpu), side_idx, &cpu_distance, &kb_mag, &kb_angle);
    Reset_HMN(hmn, side_idx, hmn_dmg, hmn_distance);
    Reset_CPU(cpu, side_idx, cpu_dmg, kb_mag, kb_angle, cpu_distance);
    
    GOBJ *hmn_sub = Fighter_GetSubcharGObj(0, 1);
    GOBJ *cpu_sub = Fighter_GetSubcharGObj(1, 1);
    FighterData *hmn_data = hmn->userdata;
    FighterData *cpu_data = cpu->userdata;
    if (hmn_sub && hmn_data->flags.has_follower) {
        Reset_HMN(hmn_sub, side_idx, hmn_dmg, hmn_distance);
        Reset_Subchar(hmn_sub, hmn);
    }
    if (cpu_sub && cpu_data->flags.has_follower) {
        Reset_CPU(cpu_sub, side_idx, cpu_dmg, kb_mag, kb_angle, cpu_distance);
        Reset_Subchar(cpu_sub, cpu);
    }
}

static void ChangePlayerPercent(GOBJ *menu_gobj, int dmg) {
    GOBJ *hmn = Fighter_GetGObj(0);
    FighterData *hmn_data = hmn->userdata;

    hmn_data->dmg.percent = dmg;
    Fighter_SetHUDDamage(hmn_data->ply, dmg);
    SaveSettings();
}

static void ChangeSide(GOBJ *menu_gobj, int value) {
    SaveSettings();
}

static void ChangePlayerPosition(GOBJ *menu_gobj, int value) {
    SaveSettings();
}

static void ChangeKnockbackHeight(GOBJ *menu_gobj, int value) {
    GreyKnockback();
    SaveSettings();
}

static void ChangeKnockbackDistance(GOBJ *menu_gobj, int value) {
    GreyKnockback();
    SaveSettings();
}

/* The global Knockback Trajectory: eventMenu.dat draws it (kb_trajectory_game.c). */
static void ChangeKBTrajectory(GOBJ *menu_gobj, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_KB_TRAJECTORY, value);
}

static void ChangeBlastZones(GOBJ *menu_gobj, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_BLAST_ZONES, value);
}

static void ChangeCamera(GOBJ *menu_gobj, int value) {
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_CAMERA, value);
    ZoomCamera_Apply(ZOOM_CAMERA_HALF_ZOOM(value));
}

static void ChangePlayerSpots(GOBJ *menu_gobj, int value) {
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_SPOTS_PLAYER, value);
}

static void ChangeCPUSpots(GOBJ *menu_gobj, int value) {
    TM_SetSetting(TM_SETTING_EDGEGUARD, TM_EG_SPOTS_CPU, value);
}

/* The global Recovery Punish Timing: eventMenu.dat tints and draws it
 * (recovery_punish_game.c), so this row only sets the shared flag. */
static void ChangeRecoveryPunish(GOBJ *menu_gobj, int value) {
    TM_SetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH, value);
}

// Recovery Sweetspots ----------------------------------

/* The CPU's marks are all orange (the Change Characters Orange), so they read
 * apart from yours where the two overlap. */
static const GXColor CPU_SpotColor = { 0xff, 0x96, 0x32, 0xff };

/* Where a fighter starts every recovery from to grab the ledge, at both ledges,
 * and its edge cancels on the stage's platforms, as the global Recovery
 * Sweetspots draws them (player_overlays_game.c): a color for each move, or all
 * in one, without the dim marks and the X. */
static void DrawRecoverySpots(GOBJ *fighter, const GXColor *one, int skip) {
    if (!fighter)
        return;
    FighterData *ft = fighter->userdata;
    for (int side = 0; side < 2; ++side)
        RecoverySpots_Draw(ft, ledge_positions[side], side * 2 - 1, one, skip);
    EdgeCancels_Draw(ft, one, Recovery_Colors[SPOT_SIDE_B], Recovery_Colors[SPOT_UP_B]);
}

/* The Player and CPU Recovery Sweetspots rows, in world space with the match
 * camera, the CPU's first so yours draws over it. Shown behind the pause menu
 * too. A fighter the global setting is drawing for isn't drawn twice, and your
 * double jump's line is left to DJ Sweetspot (You), which is the same line. */
static void Draw_RecoverySpots(GOBJ *gobj, int pass) {
    if (pass != 2)
        return;
    bool global = TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS);
    bool player = Options_Main[OPT_MAIN_SPOTS_PLAYER].val && !global;
    bool cpu = Options_Main[OPT_MAIN_SPOTS_CPU].val && !(global && TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_SPOTS_ALL));
    if (!player && !cpu)
        return;
    COBJ *cur_cam = COBJ_GetCurrent();
    CObj_SetCurrent(*stc_matchcam_cobj);
    if (cpu)
        DrawRecoverySpots(Fighter_GetGObj(1), &CPU_SpotColor, 0);
    if (player)
        DrawRecoverySpots(Fighter_GetGObj(0), 0, TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_DJ_SWEETSPOT) ? 1 << SPOT_DOUBLE_JUMP : 0);
    CObj_SetCurrent(cur_cam);
}

// What you hit them out of -----------------------------

/* Each CPU's recoveries, as the hit message calls them (MSG_CHARMAX, 32). */
static const char *const Recovery_Names[] = {
    [MOVE_FOX_FIREFOX_CHARGE] = "Firefox Charge",
    [MOVE_FOX_FIREFOX] = "Firefox",
    [MOVE_FOX_FIREFOX_BOUNCE] = "Firefox Bounce",
    [MOVE_FOX_ILLUSION] = "Illusion",
    [MOVE_FALCO_FIREBIRD_CHARGE] = "Firebird Charge",
    [MOVE_FALCO_FIREBIRD] = "Firebird",
    [MOVE_FALCO_PHANTASM] = "Phantasm",
    [MOVE_SHEIK_VANISH] = "Vanish",
    [MOVE_ZELDA_FARORE] = "Farore's Wind",
    [MOVE_ZELDA_FARORE_AIR] = "Farore's Wind",
    [MOVE_MEWTWO_TELEPORT] = "Teleport",
    [MOVE_MEWTWO_TELEPORT_AIR] = "Teleport",
    [MOVE_DRMARIO_UPB] = "Super Jump Punch",
    [MOVE_MARIO_UPB] = "Super Jump Punch",
    [MOVE_LUIGI_UPB] = "Super Jump Punch",
    [MOVE_MARTH_UPB] = "Dolphin Slash",
    [MOVE_ROY_UPB] = "Blazer",
    [MOVE_SAMUS_UPB] = "Screw Attack",
    [MOVE_SAMUS_UPB_AIR] = "Screw Attack",
    [MOVE_GAW_UPB] = "Fire",
    [MOVE_DK_UPB] = "Spinning Kong",
    [MOVE_DK_UPB_AIR] = "Spinning Kong",
    [MOVE_LINK_UPB] = "Spin Attack",
    [MOVE_YOUNGLINK_UPB] = "Spin Attack",
    [MOVE_LINKS_UPB_AIR] = "Spin Attack",
    [MOVE_NESS_THUNDER] = "PK Thunder",
    [MOVE_NESS_THUNDER_END] = "PK Thunder",
    [MOVE_NESS_THUNDER_2] = "PK Thunder 2",
    [MOVE_NESS_THUNDER_2_BOUNCE] = "PK Thunder 2",
    [MOVE_KIRBY_HAMMER] = "Hammer",
    [MOVE_KIRBY_FINAL_CUTTER] = "Final Cutter",
    [MOVE_KIRBY_FINAL_CUTTER_DROP] = "Final Cutter",
    [MOVE_KIRBY_FINAL_CUTTER_LANDING] = "Final Cutter",
    [MOVE_BOWSER_UPB] = "Whirling Fortress",
    [MOVE_BOWSER_UPB_AIR] = "Whirling Fortress",
    [MOVE_FALCON_UPB] = "Falcon Dive",
    [MOVE_PEACH_PARASOL] = "Parasol",
    [MOVE_PIKACHU_QUICK_ATTACK] = "Quick Attack",
    [MOVE_PICHU_AGILITY] = "Agility",
    [MOVE_POPO_BELAY] = "Belay",
    [MOVE_POPO_BELAY_ALONE] = "Belay",
    [MOVE_MARTH_ROY_SIDE_B] = "Dancing Blade",
    [MOVE_JIGGLYPUFF_POUND] = "Pound",
    [MOVE_DK_HEADBUTT] = "Headbutt",
    [MOVE_MARIOS_CAPE] = "Cape",
    [MOVE_LUIGI_MISSILE_CHARGE] = "Green Missile Charge",
    [MOVE_LUIGI_MISSILE] = "Green Missile",
    [MOVE_LUIGI_MISSILE_LANDING] = "Green Missile Landing",
    [MOVE_SQUALL_ALONE] = "Squall Hammer",
    [MOVE_SQUALL] = "Squall Hammer",
    [MOVE_SQUALL_AIR] = "Squall Hammer",
    [MOVE_JIGGLYPUFF_ROLLOUT] = "Rollout",
    [MOVE_JIGGLYPUFF_ROLLOUT_END] = "Rollout End",
    [MOVE_FALCON_SIDE_B] = "Raptor Boost",
    [MOVE_FALCON_SIDE_B_PUNCH] = "Raptor Boost Punch",
    [MOVE_SKULL_BASH_CHARGE] = "Skull Bash Charge",
    [MOVE_SKULL_BASH] = "Skull Bash",
    [MOVE_PIKACHU_SKULL_BASH_LANDING] = "Skull Bash Landing",
    [MOVE_PICHU_SKULL_BASH_LANDING] = "Skull Bash Landing",
    [MOVE_PEACH_BOMBER] = "Peach Bomber",
    [MOVE_PEACH_BOMBER_HIT] = "Peach Bomber Hit",
    [MOVE_PEACH_BOMBER_LANDING] = "Peach Bomber Landing",
    [MOVE_YOSHI_EGG_ROLL] = "Egg Roll",
    [MOVE_YOSHI_EGG_ROLL_END] = "Egg Roll End",
    [MOVE_AIR_DODGE] = "Air Dodge",
    [MOVE_AIR_DODGE_49] = "Air Dodge",
    [MOVE_AIR_DODGE_SHORT] = "Air Dodge",
    [MOVE_AIR_DODGE_BOWSER] = "Air Dodge",
    [MOVE_AIR_DODGE_MEWTWO] = "Air Dodge",
    [MOVE_YOSHI_DOUBLE_JUMP] = "Double Jump",
    [MOVE_DRMARIO_TORNADO] = "Dr. Tornado",
    [MOVE_MARIO_TORNADO] = "Mario Tornado",
    [MOVE_LUIGI_CYCLONE] = "Luigi Cyclone",
    [MOVE_FALCON_KICK] = "Falcon Kick",
    [MOVE_FALCON_KICK_LANDING] = "Falcon Kick Landing",
    [MOVE_LINKS_GRAPPLE] = "Grapple",
    [MOVE_SAMUS_GRAPPLE] = "Grapple",
    [MOVE_GRAPPLE_LATCHED] = "Grapple",
    [MOVE_GRAPPLE_HANG] = "Grapple Hang",
};
/* Ganondorf's have the same frames as Captain Falcon's, so they're the same moves. */
static const char *const Ganondorf_Names[] = {
    [MOVE_FALCON_UPB] = "Dark Dive",
    [MOVE_FALCON_SIDE_B] = "Gerudo Dragon",
    [MOVE_FALCON_SIDE_B_PUNCH] = "Gerudo Dragon Hit",
    [MOVE_FALCON_KICK] = "Wizard's Foot",
    [MOVE_FALCON_KICK_LANDING] = "Wizard's Foot Landing",
};
static const char *RecoveryName(int kind, const RecoveryMove *move) {
    u32 id = move - recovery_moves;
    if (kind == FTKIND_GANONDORF && id < countof(Ganondorf_Names) && Ganondorf_Names[id])
        return Ganondorf_Names[id];
    if (kind == FTKIND_ROY && id == MOVE_MARTH_ROY_SIDE_B)
        return "Double-Edge Dance";
    return id < countof(Recovery_Names) && Recovery_Names[id] ? Recovery_Names[id] : "Recovery";
}

/* Which of Recovery Punish Timing's colors the CPU was: its window. */
static int RecoveryWindowAt(RecoveryNow now) {
    for (int i = 0; i < RECOVERY_WINDOWS; ++i) {
        const RecoveryWindow *window = &now.move->windows[i];
        if (now.frame >= window->start && now.frame < window->end)
            return window->what;
    }
    return RECOVERY_SAFE;
}

/* The CPU's recovery on the frame the game's about to check for hits, both
 * percents, and whether you were already being hit. */
static struct HitWatch {
    RecoveryNow now;
    float hmn_percent, cpu_percent;
    bool hmn_hit;
} hit_watch;

/* A fighter's own frame runs in steps: it moves by step 6 (Fighter_procMap),
 * hits are found in step 13 and dealt in 14, where the move becomes hitstun.
 * Event_Think is step 3, so a reset's new percents are in before either. */
#define HITS_BEFORE_STEP 10
#define HITS_AFTER_STEP 20

static bool BeingHit(FighterData *ft) {
    return ft->flags.hitstun || (ft->flags.hitlag && ft->flags.hitlag_victim);
}

static void Hits_Before(GOBJ *gobj) {
    FighterData *hmn = Fighter_GetGObj(0)->userdata, *cpu = Fighter_GetGObj(1)->userdata;
    hit_watch = (struct HitWatch) {
        .now = Recovery_Now(cpu),
        .hmn_percent = hmn->dmg.percent,
        .cpu_percent = cpu->dmg.percent,
        .hmn_hit = BeingHit(hmn),
    };
}

/* With Recovery Punish Timing On, a hit on a CPU that's recovering, or one it
 * lands on you, shows the move, its frame and how it went. A hit that doesn't
 * stop the move, like Fox's laser, says nothing, unless armor took it. */
static void Hits_After(GOBJ *gobj) {
    RecoveryNow now = hit_watch.now;
    if (!now.move || !TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH))
        return;
    FighterData *hmn = Fighter_GetGObj(0)->userdata, *cpu = Fighter_GetGObj(1)->userdata;
    int window = RecoveryWindowAt(now);
    bool stopped = Recovery_Now(cpu).move != now.move;
    bool hit_cpu = cpu->dmg.percent > hit_watch.cpu_percent && (stopped || window == RECOVERY_INVULNERABLE);
    bool hit_you = hmn->dmg.percent > hit_watch.hmn_percent && !hit_watch.hmn_hit
        && BeingHit(hmn) && hmn->dmg.source_ply == cpu->ply;
    if (!hit_cpu && !hit_you)
        return;

    int color = MSGCOLOR_YELLOW;
    const char *how;
    if (hit_cpu && hit_you) {
        how = "trade";
    } else if (hit_you) {
        how = "hit you";
        color = MSGCOLOR_RED;
    } else if (window == RECOVERY_HIT) {
        how = "beat its hit";
    } else if (!stopped) {
        how = "armor";
    } else {
        how = window == RECOVERY_INVULNERABLE ? "broke its armor" : "open";
        color = MSGCOLOR_GREEN;
    }
    // A move with no set end has no frame to show.
    if (now.move->frames)
        event_vars->Message_Display(OSD_Miscellaneous, hmn->ply, color, "%s\nFrame %d: %s", RecoveryName(cpu->kind, now.move), now.frame, how);
    else
        event_vars->Message_Display(OSD_Miscellaneous, hmn->ply, color, "%s\n%s", RecoveryName(cpu->kind, now.move), how);
}

static void WriteCustomKBValues(void) {
    Options_Main[OPT_MAIN_KB_HEIGHT].val = KB_HEIGHT_CUSTOM;
    GreyKnockback();
    SaveSettings();
}

static void ChangeCustomKB_MagMin(GOBJ *menu_gobj, int value) {
    s16 *min = &Options_CustomKnockback[OPT_CUSTOMKB_MAGMIN].val;
    s16 *max = &Options_CustomKnockback[OPT_CUSTOMKB_MAGMAX].val;
    if (*min > *max) *max = *min;
    WriteCustomKBValues();
}
static void ChangeCustomKB_MagMax(GOBJ *menu_gobj, int value) {
    s16 *min = &Options_CustomKnockback[OPT_CUSTOMKB_MAGMIN].val;
    s16 *max = &Options_CustomKnockback[OPT_CUSTOMKB_MAGMAX].val;
    if (*min > *max) *min = *max;
    WriteCustomKBValues();
}
static void ChangeCustomKB_AngMin(GOBJ *menu_gobj, int value) {
    s16 *min = &Options_CustomKnockback[OPT_CUSTOMKB_ANGMIN].val;
    s16 *max = &Options_CustomKnockback[OPT_CUSTOMKB_ANGMAX].val;
    if (*min > *max) *max = *min;
    WriteCustomKBValues();
}
static void ChangeCustomKB_AngMax(GOBJ *menu_gobj, int value) {
    s16 *min = &Options_CustomKnockback[OPT_CUSTOMKB_ANGMIN].val;
    s16 *max = &Options_CustomKnockback[OPT_CUSTOMKB_ANGMAX].val;
    if (*min > *max) *min = *max;
    WriteCustomKBValues();
}
static void ChangeCustomKB_DmgMin(GOBJ *menu_gobj, int value) {
    s16 *min = &Options_CustomKnockback[OPT_CUSTOMKB_DMGMIN].val;
    s16 *max = &Options_CustomKnockback[OPT_CUSTOMKB_DMGMAX].val;
    if (*min > *max) *max = *min;
    WriteCustomKBValues();
}
static void ChangeCustomKB_DmgMax(GOBJ *menu_gobj, int value) {
    s16 *min = &Options_CustomKnockback[OPT_CUSTOMKB_DMGMIN].val;
    s16 *max = &Options_CustomKnockback[OPT_CUSTOMKB_DMGMAX].val;
    if (*min > *max) *min = *max;
    WriteCustomKBValues();
}

void Event_Init(GOBJ *gobj) {
    GOBJ *hmn = Fighter_GetGObj(0);
    GOBJ *cpu = Fighter_GetGObj(1);
    FighterData *hmn_data = hmn->userdata;
    FighterData *cpu_data = cpu->userdata;
    
    // change team - homing missiles don't move towards characters on same team
    hmn_data->team = 0;
    cpu_data->team = 1;

    EventMenu *recovery_menu = RecoveryMenus[cpu_data->kind];
    if (recovery_menu == 0)
        assert("unimplemented character in edgeguard training");
    Options_Main[OPT_MAIN_RECOVERY].menu = recovery_menu;
    LoadSettings(recovery_menu);
    saved_recovery = RecoveryMenuOptFlags(cpu);

    FighterSwap_Restrict(1, Edgeguard_CPUKinds, countof(Edgeguard_CPUKinds));
    FighterSwap_Init();
    StageSwap_Init();

    GetLedgePositions(ledge_positions);

    GObj_AddProc(gobj, Hits_Before, HITS_BEFORE_STEP);
    GObj_AddProc(gobj, Hits_After, HITS_AFTER_STEP);

    // Fighters fall far below the stage here, so Zoomed Out also keeps the
    // bottom blast zone in view, and Half Zoomed Out halfway down to it. The
    // GObj's cleanup restores the stage's camera when the match ends.
    ZoomCamera_Init(ZOOM_CAMERA_HALF_ZOOM(Options_Main[OPT_MAIN_CAMERA].val), 1);
    GOBJ *camera_gobj = GObj_Create(0, 0, 0);
    GObj_AddUserData(camera_gobj, 0, ZoomCamera_Restore, &ZoomCamera_Normal);
    // After the stage and fighters, as Up-B Sweetspot draws its guides.
    GObj_AddGXLink(camera_gobj, Draw_RecoverySpots, MATCHGX_EFFECT, 255);
}

/* D-pad left/right picks that ledge, like the Side row, and restarts. Pressing
 * the side already chosen only restarts, as D-pad left always has. */
static void ReadDPad(int down) {
    int side = down & HSD_BUTTON_DPAD_LEFT ? EG_SIDE_LEFT
        : down & HSD_BUTTON_DPAD_RIGHT ? EG_SIDE_RIGHT : -1;
    if (side < 0)
        return;
    Options_Main[OPT_MAIN_SIDE].val = Options_Main[OPT_MAIN_SIDE].val_prev = side;
    SaveSettings();
    reset_timer = 0;
}

/* The restart saves the card. */
static void FighterSwap_BeforeRestart(void) { FlushRecovery(); }
static void StageSwap_BeforeRestart(void) { FlushRecovery(); }

void Event_Think(GOBJ *menu) {
    // For some reason, Savestate_Save crashes in Event_Init.
    // So we need to init on first think frame.
    if (event_vars->game_timer == 1) {
        event_vars->Savestate_Save_v1(event_vars->savestate, Savestate_Silent);
        Reset();
    }
    
    GOBJ *hmn = Fighter_GetGObj(0);
    GOBJ *cpu = Fighter_GetGObj(1);
    FighterData *hmn_data = hmn->userdata;
    FighterData *cpu_data = cpu->userdata;

    if (reset_timer > 0) 
        reset_timer--;

    if (reset_timer == 0) {
        reset_timer = -1;
        Reset();
    }
    
    if (edgeguard_timer < 10 && !launch_shined) {
        // Ensure the player L-cancels the initial bair.
        //
        // We can't set this in reset because most characters need to L-Cancel later than the reset frame.
        // Not really a good solution other than a timer.
        hmn_data->flags.is_fastfall = 1;
        hmn_data->input.timer_trigger_any_ignore_hitlag = 0;
    }
    edgeguard_timer++;
    
    Vec2 cpu_pos = { cpu_data->phys.pos.X, cpu_data->phys.pos.Y };
    ZoomCamera_Follow((hmn_data->phys.pos.X + cpu_pos.X) * 0.5f);
    
    if (
        reset_timer == -1
        && (
            cpu_data->flags.dead
            || hmn_data->flags.dead
            || cpu_data->state_id == ASID_CLIFFCATCH
            || cpu_data->state_id == ASID_DOWNWAITU
            || cpu_data->state_id == ASID_DOWNWAITD
            || IsGroundActionable(cpu)
            
            // if the CPU is actionable high above the stage, just reset early.
            || (cpu_pos.Y > 100.f 
                && fabs(cpu_pos.X) < ledge_positions[1].X 
                && IsAirActionable(cpu))
        )
    ) {
        reset_timer = RESET_DELAY;
    }
    
    ReadDPad(PadGetMaster(hmn_data->pad_index)->down);

    u32 opt_flags = RecoveryMenuOptFlags(cpu);
    SaveRecovery(cpu, opt_flags);
    if (!Sweet_Think(cpu, opt_flags))
        Recovery_Think(cpu, opt_flags);
}
