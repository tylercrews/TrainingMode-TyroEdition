#ifndef TM_RECOVERY_READOUT_H
#define TM_RECOVERY_READOUT_H
/* What you hit a recovering CPU out of, and on what frame: a message with
 * Recovery Punish Timing On. Edgeguard and Ledgechase Training add
 * Hits_Before and a proc that calls Hits_Show at the steps below. The include
 * defines RECOVERY_SHOW_VANISHED first if it wants vanished moves. */
#include "events.h"
#include "osds.h"
#include "recovery_punish.h"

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
 * stop the move, like Fox's laser, says nothing, unless armor took it. Whether
 * it said anything. */
static bool Hits_Show(void) {
    RecoveryNow now = hit_watch.now;
    if (!now.move || !TM_GetSetting(TM_SETTING_FLAG, TM_FLAG_RECOVERY_PUNISH))
        return false;
    FighterData *hmn = Fighter_GetGObj(0)->userdata, *cpu = Fighter_GetGObj(1)->userdata;
    int window = RecoveryWindowAt(now);
    bool stopped = Recovery_Now(cpu).move != now.move;
    bool hit_cpu = cpu->dmg.percent > hit_watch.cpu_percent && (stopped || window == RECOVERY_INVULNERABLE);
    bool hit_you = hmn->dmg.percent > hit_watch.hmn_percent && !hit_watch.hmn_hit
        && BeingHit(hmn) && hmn->dmg.source_ply == cpu->ply;
    if (!hit_cpu && !hit_you)
        return false;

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
    return true;
}

#endif
