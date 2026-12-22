#ifndef TM_RECOVERY_PUNISH_H
#define TM_RECOVERY_PUNISH_H
/* Recovery Punish Timing (T13): when you can hit a character out of its
 * recovery without its recovery hitting you back. The character is green while
 * it can be hit, magenta while its hitboxes would hit back, and cyan while it
 * can't be hit (invincible or intangible, T14). Hitting back wins over
 * invulnerable, since that's when to stay away. A fuse over the character's
 * head burns through the move's windows, so you can see the next one coming.
 * The moves are in the tables below. notes/RECOVERY-PUNISH-TODO.md has how each
 * was worked out, and what's left out.
 *
 * Every character also has an invincibility fuse (T14), cyan, just above where
 * the recovery's goes: what's left of the invincibility the game counts down
 * after grabbing the ledge or respawning.
 *
 * Training Mode's global setting (TM_FLAG_RECOVERY_PUNISH: the tint in
 * action_cues_game.c's Cue_Draw, the fuses in recovery_punish_game.c) and the
 * Recovery Punish Timing Gecko code (slippi-gecko-codes/recovery-punish-timing)
 * both include this, so they show the same windows and draw the same fuses.
 * The Fox Up-B Fuse code (slippi-gecko-codes/fox-up-b-fuse) is Fox's charge
 * alone, from a copy of its own. Every fighter in the match, humans' and CPUs'.
 *
 * It only reads the fighter as the game has it, so it keeps nothing between
 * frames: hitlag freezes it, and a savestate or a rollback needs nothing done.
 *
 * Define RECOVERY_SHOW_VANISHED before including this to keep the fuse on a
 * character that's vanished in the middle of its move, like Sheik. Training
 * Mode does. The Gecko code doesn't, since online that would show where your
 * opponent is going, which the game hides.
 *
 * It calls GrColl_RaycastMultiple, which the Gecko code defines by address.
 *
 * To draw the fuse, define FUSE_BEGIN(count) before including this: it starts
 * a batch of count GX_QUADS vertices with no depth test, in world space. */

/* A window of a move that isn't just safe to hit: the move's frames start to
 * end - 1. Everything outside its windows is safe. */
enum { RECOVERY_SAFE, RECOVERY_HIT, RECOVERY_INVULNERABLE };
typedef struct RecoveryWindow { u8 start, end, what; } RecoveryWindow;

/* A move, or as much of one as shares a fuse: its frames and its windows in
 * order, the unused ones empty. Hits with gaps under RECOVERY_GAP frames
 * between them are one window, since the gaps are too short to time. A move of
 * 0 frames has no set end, so it tints the character without a fuse. It's on
 * frame 0 while the character's first hitbox is out and 1 while it isn't, so
 * a window of 0 to 1 is for a hit its code turns on and off. */
#define RECOVERY_WINDOWS 6
#define RECOVERY_GAP 4
typedef struct RecoveryMove { u8 frames; RecoveryWindow windows[RECOVERY_WINDOWS]; } RecoveryMove;
enum {
    MOVE_FOX_FIREFOX_CHARGE, MOVE_FOX_FIREFOX, MOVE_FOX_FIREFOX_BOUNCE, MOVE_FOX_ILLUSION,
    MOVE_FALCO_FIREBIRD_CHARGE, MOVE_FALCO_FIREBIRD, MOVE_FALCO_PHANTASM,
    MOVE_SHEIK_VANISH,
    MOVE_ZELDA_FARORE, MOVE_ZELDA_FARORE_AIR,
    MOVE_MEWTWO_TELEPORT, MOVE_MEWTWO_TELEPORT_AIR,
    MOVE_MARIO_UPB, MOVE_DRMARIO_UPB, MOVE_LUIGI_UPB, MOVE_MARTH_UPB,
    MOVE_ROY_UPB, MOVE_SAMUS_UPB, MOVE_SAMUS_UPB_AIR, MOVE_GAW_UPB,
    MOVE_BOWSER_UPB, MOVE_BOWSER_UPB_AIR, MOVE_DK_UPB, MOVE_DK_UPB_AIR,
    MOVE_LINK_UPB, MOVE_YOUNGLINK_UPB, MOVE_LINKS_UPB_AIR, MOVE_FALCON_UPB,
    MOVE_PEACH_PARASOL,
    MOVE_NESS_THUNDER, MOVE_NESS_THUNDER_END, MOVE_NESS_THUNDER_2, MOVE_NESS_THUNDER_2_BOUNCE,
    MOVE_PIKACHU_QUICK_ATTACK, MOVE_PICHU_AGILITY,
    MOVE_KIRBY_FINAL_CUTTER, MOVE_KIRBY_FINAL_CUTTER_DROP, MOVE_KIRBY_FINAL_CUTTER_LANDING,
    MOVE_POPO_BELAY, MOVE_POPO_BELAY_ALONE, MOVE_NANA_BELAY,
    MOVE_MARTH_ROY_SIDE_B, MOVE_JIGGLYPUFF_POUND, MOVE_DK_HEADBUTT, MOVE_MARIOS_CAPE, MOVE_KIRBY_HAMMER,
    MOVE_LUIGI_MISSILE_CHARGE, MOVE_LUIGI_MISSILE, MOVE_LUIGI_MISSILE_LANDING,
    MOVE_SQUALL_ALONE, MOVE_SQUALL, MOVE_SQUALL_AIR,
    MOVE_JIGGLYPUFF_ROLLOUT, MOVE_JIGGLYPUFF_ROLLOUT_END,
    MOVE_FALCON_SIDE_B, MOVE_FALCON_SIDE_B_PUNCH,
    MOVE_SKULL_BASH_CHARGE, MOVE_SKULL_BASH, MOVE_PIKACHU_SKULL_BASH_LANDING, MOVE_PICHU_SKULL_BASH_LANDING,
    MOVE_PEACH_BOMBER, MOVE_PEACH_BOMBER_HIT, MOVE_PEACH_BOMBER_LANDING,
    MOVE_YOSHI_EGG_ROLL, MOVE_YOSHI_EGG_ROLL_END,
    MOVE_AIR_DODGE, MOVE_AIR_DODGE_49, MOVE_AIR_DODGE_SHORT, MOVE_AIR_DODGE_BOWSER, MOVE_AIR_DODGE_MEWTWO,
    MOVE_YOSHI_DOUBLE_JUMP,
    MOVE_MARIO_TORNADO, MOVE_DRMARIO_TORNADO, MOVE_LUIGI_CYCLONE, MOVE_FALCON_KICK, MOVE_FALCON_KICK_LANDING,
    MOVE_LINKS_GRAPPLE, MOVE_SAMUS_GRAPPLE, MOVE_GRAPPLE_LATCHED, MOVE_GRAPPLE_HANG,
};
static const RecoveryMove recovery_moves[] = {
    /* Seven one-frame hits, on every other frame, then he launches on 43. */
    [MOVE_FOX_FIREFOX_CHARGE] = {43, {{20, 33, RECOVERY_HIT}}},
    /* The travel has a fuse of its own, so the charge's ends on the launch. It
     * hits all the way, then the ending doesn't. The bounce is off a floor. */
    [MOVE_FOX_FIREFOX] = {50, {{0, 30, RECOVERY_HIT}}},
    [MOVE_FOX_FIREFOX_BOUNCE] = {15, {{0}}},
    [MOVE_FALCO_FIREBIRD_CHARGE] = {43, {{0}}}, /* His has no fire that hits. */
    [MOVE_FALCO_FIREBIRD] = {42, {{0, 22, RECOVERY_HIT}}},
    /* Side-B hits with the illusion, an item the dash makes on its frame 2 with
     * a hitbox out for 4 frames, so it's still hitting as the ending starts. */
    [MOVE_FOX_ILLUSION] = {64, {{22, 26, RECOVERY_HIT}}},
    [MOVE_FALCO_PHANTASM] = {60, {{18, 22, RECOVERY_HIT}}},
    /* The teleports: starting up, gone (20 frames, Mewtwo's 10) and back. Being
     * gone is invulnerable. Zelda's and Mewtwo's ends are shorter on the ground.
     * Sheik leaves an explosion where she vanished, an item whose hitbox is out
     * for its first 14 frames. */
    [MOVE_SHEIK_VANISH] = {95, {{18, 36, RECOVERY_INVULNERABLE}, {36, 50, RECOVERY_HIT}, {50, 56, RECOVERY_INVULNERABLE}}},
    [MOVE_ZELDA_FARORE] = {75, {{10, 12, RECOVERY_HIT}, {33, 54, RECOVERY_INVULNERABLE}, {54, 55, RECOVERY_HIT}}},
    [MOVE_ZELDA_FARORE_AIR] = {115, {{10, 12, RECOVERY_HIT}, {33, 54, RECOVERY_INVULNERABLE}, {54, 55, RECOVERY_HIT}}},
    [MOVE_MEWTWO_TELEPORT] = {47, {{8, 18, RECOVERY_INVULNERABLE}}},
    [MOVE_MEWTWO_TELEPORT_AIR] = {33, {{8, 18, RECOVERY_INVULNERABLE}}},
    /* Up-Bs that are one state. An invulnerable frame that hits too is a hit.
     * They're the same on the ground and in the air, but for the _AIR ones. */
    [MOVE_MARIO_UPB] = {38, {{3, 25, RECOVERY_HIT}}},
    [MOVE_DRMARIO_UPB] = {38, {{3, 22, RECOVERY_HIT}}},
    [MOVE_LUIGI_UPB] = {40, {{5, 24, RECOVERY_HIT}}},
    [MOVE_MARTH_UPB] = {40, {{5, 11, RECOVERY_HIT}}},
    [MOVE_ROY_UPB] = {49, {{9, 22, RECOVERY_HIT}}},
    [MOVE_SAMUS_UPB] = {50, {{0, 4, RECOVERY_INVULNERABLE}, {4, 30, RECOVERY_HIT}}},
    [MOVE_SAMUS_UPB_AIR] = {48, {{0, 4, RECOVERY_INVULNERABLE}, {4, 28, RECOVERY_HIT}}},
    [MOVE_GAW_UPB] = {40, {{0, 38, RECOVERY_HIT}}},
    [MOVE_BOWSER_UPB] = {80, {{0, 5, RECOVERY_INVULNERABLE}, {5, 47, RECOVERY_HIT}}},
    /* His code drops him into the fall on frame 50, not at the animation's end. */
    [MOVE_BOWSER_UPB_AIR] = {50, {{5, 47, RECOVERY_HIT}}},
    [MOVE_DK_UPB] = {85, {{3, 6, RECOVERY_HIT}, {19, 59, RECOVERY_HIT}}},
    [MOVE_DK_UPB_AIR] = {85, {{3, 6, RECOVERY_HIT}, {11, 67, RECOVERY_HIT}}},
    [MOVE_LINK_UPB] = {80, {{8, 42, RECOVERY_HIT}}},
    [MOVE_YOUNGLINK_UPB] = {80, {{8, 45, RECOVERY_HIT}}},
    [MOVE_LINKS_UPB_AIR] = {80, {{8, 38, RECOVERY_HIT}, {46, 51, RECOVERY_HIT}}},
    /* Ganondorf's too. The grab counts as a hit: touch him and you're caught. */
    [MOVE_FALCON_UPB] = {65, {{13, 34, RECOVERY_HIT}}},
    /* The rise, then the parasol opening, which hits too. She can put it down
     * on frame 56, so it ends there, without the float. */
    [MOVE_PEACH_PARASOL] = {56, {{3, 4, RECOVERY_INVULNERABLE}, {6, 30, RECOVERY_HIT}, {50, 56, RECOVERY_HIT}}},
    /* Steering PK Thunder lasts until it hits something, then either it was
     * him (PK Thunder 2, invulnerable up to 9 but hitting) or it ends. */
    [MOVE_NESS_THUNDER] = {0, {{0}}},
    [MOVE_NESS_THUNDER_END] = {30, {{0}}},
    [MOVE_NESS_THUNDER_2] = {70, {{0, 37, RECOVERY_HIT}}},
    [MOVE_NESS_THUNDER_2_BOUNCE] = {25, {{0}}}, /* Off a wall, floor or ceiling. */
    /* Startup, a zip (5 frames, Pichu's 8) and the ending. The startup's last
     * frame makes the hitbox and the zip keeps it. A second zip comes 9 frames
     * into the ending, so the fuse goes back to the zip and burns again.
     * Pichu's never hits. */
    [MOVE_PIKACHU_QUICK_ATTACK] = {69, {{13, 19, RECOVERY_HIT}}},
    [MOVE_PICHU_AGILITY] = {72, {{0}}},
    /* Startup and the rise, then he drops until he lands. The wave he lands
     * with is a projectile that leaves him, so it doesn't count. */
    [MOVE_KIRBY_FINAL_CUTTER] = {58, {{23, 25, RECOVERY_HIT}, {47, 57, RECOVERY_HIT}}},
    [MOVE_KIRBY_FINAL_CUTTER_DROP] = {0, {{0}}},
    [MOVE_KIRBY_FINAL_CUTTER_LANDING] = {34, {{0}}},
    /* Each Ice Climber shows their own. Popo winds up, throws Nana and gets
     * pulled up after her, with nothing to hit you. Nana can't be hit from
     * the windup until her throw ends, and hits for all of the throw. */
    [MOVE_POPO_BELAY] = {89, {{0}}},
    [MOVE_POPO_BELAY_ALONE] = {60, {{0}}},
    [MOVE_NANA_BELAY] = {56, {{0, 13, RECOVERY_INVULNERABLE}, {13, 56, RECOVERY_HIT}}},
    /* Side-Bs that drift or stall, in the air. Of Marth's and Roy's dance,
     * only the first hit, the one they recover with. */
    [MOVE_MARTH_ROY_SIDE_B] = {30, {{6, 9, RECOVERY_HIT}}},
    [MOVE_JIGGLYPUFF_POUND] = {46, {{12, 28, RECOVERY_HIT}}},
    [MOVE_DK_HEADBUTT] = {60, {{20, 22, RECOVERY_HIT}}},
    [MOVE_MARIOS_CAPE] = {36, {{12, 15, RECOVERY_HIT}}},
    [MOVE_KIRBY_HAMMER] = {70, {{7, 47, RECOVERY_HIT}}},
    /* He charges for as long as B is held, so the fuse starts as he launches,
     * misfire or not. Hitting something or a wall cuts the flight short, and
     * the fuse jumps to the ending. Landing has a longer one of its own. */
    [MOVE_LUIGI_MISSILE_CHARGE] = {0, {{0}}},
    [MOVE_LUIGI_MISSILE] = {74, {{4, 44, RECOVERY_HIT}}},
    [MOVE_LUIGI_MISSILE_LANDING] = {41, {{0}}},
    /* The Ice Climbers' side-B hits for a frame a swing, and the swings slow
     * down, so there's time to hit them between the later ones. */
    [MOVE_SQUALL_ALONE] = {90, {{12, 36, RECOVERY_HIT}, {41, 42, RECOVERY_HIT}, {47, 48, RECOVERY_HIT},
                                {55, 56, RECOVERY_HIT}}},
    [MOVE_SQUALL] = {70, {{10, 19, RECOVERY_HIT}, {23, 24, RECOVERY_HIT}, {28, 29, RECOVERY_HIT},
                          {34, 35, RECOVERY_HIT}, {41, 42, RECOVERY_HIT}, {52, 53, RECOVERY_HIT}}},
    [MOVE_SQUALL_AIR] = {70, {{10, 19, RECOVERY_HIT}, {23, 24, RECOVERY_HIT}, {28, 29, RECOVERY_HIT},
                              {35, 36, RECOVERY_HIT}, {42, 43, RECOVERY_HIT}, {52, 53, RECOVERY_HIT}}},
    /* She charges and rolls for as long as she likes, and under a speed of 2
     * her code turns the roll's hitbox off (8013D8E4). */
    [MOVE_JIGGLYPUFF_ROLLOUT] = {0, {{0, 1, RECOVERY_HIT}}},
    [MOVE_JIGGLYPUFF_ROLLOUT_END] = {32, {{0}}},
    /* Falcon's and Ganondorf's in the air. Running into you while the script
     * has flag 0 on starts the punch, which has a fuse of its own. */
    [MOVE_FALCON_SIDE_B] = {80, {{18, 35, RECOVERY_HIT}}},
    [MOVE_FALCON_SIDE_B_PUNCH] = {45, {{3, 8, RECOVERY_HIT}}},
    /* Pikachu's and Pichu's, the same way as Luigi's. The launch's script turns
     * Pikachu's hitbox off on 30, but the flight has a script of its own by
     * then, which never does. */
    [MOVE_SKULL_BASH_CHARGE] = {0, {{0}}},
    [MOVE_SKULL_BASH] = {70, {{4, 40, RECOVERY_HIT}}},
    [MOVE_PIKACHU_SKULL_BASH_LANDING] = {45, {{0}}},
    [MOVE_PICHU_SKULL_BASH_LANDING] = {30, {{0}}},
    /* Peach's. Touching you in the first 10 frames of the flight, or a wall at
     * any point in it, sets off an explosion on her that hits for 2 frames. */
    [MOVE_PEACH_BOMBER] = {85, {{32, 42, RECOVERY_HIT}}},
    [MOVE_PEACH_BOMBER_HIT] = {28, {{0, 2, RECOVERY_HIT}}},
    [MOVE_PEACH_BOMBER_LANDING] = {33, {{0}}},
    /* Yoshi's, like Rollout: he ends it with B whenever he likes after 50
     * frames, up to 360, and only the roll and its bounces have a hitbox. */
    [MOVE_YOSHI_EGG_ROLL] = {0, {{0, 1, RECOVERY_HIT}}},
    [MOVE_YOSHI_EGG_ROLL_END] = {40, {{0}}},
    /* Everyone's air dodge, up to falling helpless. Only with no floor under
     * them: see Recovery_OverFloor. */
    [MOVE_AIR_DODGE] = {50, {{4, 30, RECOVERY_INVULNERABLE}}},
    [MOVE_AIR_DODGE_49] = {49, {{4, 30, RECOVERY_INVULNERABLE}}},
    [MOVE_AIR_DODGE_SHORT] = {50, {{4, 20, RECOVERY_INVULNERABLE}}},
    [MOVE_AIR_DODGE_BOWSER] = {50, {{3, 30, RECOVERY_INVULNERABLE}}},
    [MOVE_AIR_DODGE_MEWTWO] = {40, {{4, 30, RECOVERY_INVULNERABLE}}},
    /* Knockback armor (0x18B4, 120 units) rather than invincibility, but shown
     * the same. The jump's code sets it, and any change of state clears it, so
     * an attack out of the jump ends both. Over the stage too. */
    [MOVE_YOSHI_DOUBLE_JUMP] = {70, {{0, 70, RECOVERY_INVULNERABLE}}},
    /* Down-Bs that recover, in the air like the side-Bs above. Dr. Mario's
     * swings are far enough apart to hit him between, Mario's aren't until the
     * last. Falcon's and Ganondorf's landing hits too, whenever it comes, so
     * it has a fuse of its own. */
    [MOVE_MARIO_TORNADO] = {80, {{8, 29, RECOVERY_HIT}, {38, 40, RECOVERY_HIT}}},
    [MOVE_DRMARIO_TORNADO] = {80, {{8, 9, RECOVERY_HIT}, {14, 15, RECOVERY_HIT}, {21, 22, RECOVERY_HIT},
                                   {28, 30, RECOVERY_HIT}, {38, 40, RECOVERY_HIT}}},
    [MOVE_LUIGI_CYCLONE] = {80, {{6, 30, RECOVERY_HIT}, {43, 44, RECOVERY_HIT}}},
    [MOVE_FALCON_KICK] = {59, {{15, 30, RECOVERY_HIT}}},
    [MOVE_FALCON_KICK_LANDING] = {45, {{1, 3, RECOVERY_HIT}}},
    /* Samus's and the Links' grapples: firing one, which ends helpless on a
     * miss, then latched onto a wall. Latched, they can be hit the whole time.
     * They swing out until the chain is taut, hang, and get pulled in when A is
     * pressed. Only the hang has a set end, and so a fuse: Grapple_HangLeft. */
    [MOVE_LINKS_GRAPPLE] = {60, {{10, 18, RECOVERY_HIT}}},
    [MOVE_SAMUS_GRAPPLE] = {60, {{9, 28, RECOVERY_HIT}}},
    [MOVE_GRAPPLE_LATCHED] = {0, {{0}}},
    [MOVE_GRAPPLE_HANG] = {180, {{0}}},
};

/* The action states that show a move, and the move's frame each starts on: a
 * state's animation frame counts from there. A script event at frame F is in
 * effect from animation frame F. In a move's first state that's the move's
 * frame too, since the state runs its first animation frame as it starts.
 *
 * A later state starts where the one before it ended, or a frame sooner if its
 * code advances the animation on entering it (ftAnim_8006EBA4), since then its
 * frame 0 is never drawn.
 *
 * Some states hold their animation still and end when their code has counted
 * down instead. For those, timer is what they count from and var is which of
 * the move's own variables (from 0x2340) counts: it's timer on the state's
 * first frame and 1 on its last.
 *
 * tests/test_recovery_punish.py checks every row against the disc's scripts. */
#define FTKIND_ANY 0xFF /* A row for every kind without one of its own before it. */
typedef struct RecoveryState { u16 state; u8 kind, move, start, timer, var; } RecoveryState;
static const RecoveryState recovery_states[] = {
    {353, FTKIND_FOX, MOVE_FOX_FIREFOX_CHARGE, 0}, /* SpecialHiHold */
    {354, FTKIND_FOX, MOVE_FOX_FIREFOX_CHARGE, 0}, /* SpecialHiHoldAir */
    /* Fox: SpecialHi (the travel), its endings SpecialHiLanding and SpecialHiFall, and
     * SpecialHiBound, then side-B's SpecialSStart, SpecialS and SpecialSEnd. */
    {355, FTKIND_FOX, MOVE_FOX_FIREFOX, 0, 30, 2},
    {356, FTKIND_FOX, MOVE_FOX_FIREFOX, 0, 30, 2},
    {357, FTKIND_FOX, MOVE_FOX_FIREFOX, 30},
    {358, FTKIND_FOX, MOVE_FOX_FIREFOX, 30},
    {359, FTKIND_FOX, MOVE_FOX_FIREFOX_BOUNCE, 0},
    {347, FTKIND_FOX, MOVE_FOX_ILLUSION, 0},
    {348, FTKIND_FOX, MOVE_FOX_ILLUSION, 20},
    {349, FTKIND_FOX, MOVE_FOX_ILLUSION, 24},
    {350, FTKIND_FOX, MOVE_FOX_ILLUSION, 0},
    {351, FTKIND_FOX, MOVE_FOX_ILLUSION, 20},
    {352, FTKIND_FOX, MOVE_FOX_ILLUSION, 24},
    /* Falco: SpecialHi (the travel), its endings SpecialHiLanding and SpecialHiFall, and
     * SpecialHiBound, then side-B's SpecialSStart, SpecialS and SpecialSEnd. */
    {353, FTKIND_FALCO, MOVE_FALCO_FIREBIRD_CHARGE, 0},
    {354, FTKIND_FALCO, MOVE_FALCO_FIREBIRD_CHARGE, 0},
    {355, FTKIND_FALCO, MOVE_FALCO_FIREBIRD, 0, 22, 2},
    {356, FTKIND_FALCO, MOVE_FALCO_FIREBIRD, 0, 22, 2},
    {357, FTKIND_FALCO, MOVE_FALCO_FIREBIRD, 22},
    {358, FTKIND_FALCO, MOVE_FALCO_FIREBIRD, 22},
    {359, FTKIND_FALCO, MOVE_FOX_FIREFOX_BOUNCE, 0},
    {347, FTKIND_FALCO, MOVE_FALCO_PHANTASM, 0},
    {348, FTKIND_FALCO, MOVE_FALCO_PHANTASM, 16},
    {349, FTKIND_FALCO, MOVE_FALCO_PHANTASM, 20},
    {350, FTKIND_FALCO, MOVE_FALCO_PHANTASM, 0},
    {351, FTKIND_FALCO, MOVE_FALCO_PHANTASM, 16},
    {352, FTKIND_FALCO, MOVE_FALCO_PHANTASM, 20},
    /* SpecialHiStart_0, SpecialHiStart_1 (gone) and SpecialHi, then in the air. */
    {355, FTKIND_SHEIK, MOVE_SHEIK_VANISH, 0},
    {356, FTKIND_SHEIK, MOVE_SHEIK_VANISH, 36, 20, 0},
    {357, FTKIND_SHEIK, MOVE_SHEIK_VANISH, 55},
    {358, FTKIND_SHEIK, MOVE_SHEIK_VANISH, 0},
    {359, FTKIND_SHEIK, MOVE_SHEIK_VANISH, 36, 20, 0},
    {360, FTKIND_SHEIK, MOVE_SHEIK_VANISH, 55},
    {349, FTKIND_ZELDA, MOVE_ZELDA_FARORE, 0},
    {350, FTKIND_ZELDA, MOVE_ZELDA_FARORE, 34, 20, 0},
    {351, FTKIND_ZELDA, MOVE_ZELDA_FARORE, 53},
    {352, FTKIND_ZELDA, MOVE_ZELDA_FARORE_AIR, 0},
    {353, FTKIND_ZELDA, MOVE_ZELDA_FARORE_AIR, 34, 20, 0},
    {354, FTKIND_ZELDA, MOVE_ZELDA_FARORE_AIR, 53},
    /* SpecialHiStart, SpecialHiLost (gone) and SpecialHi, then in the air. */
    {353, FTKIND_MEWTWO, MOVE_MEWTWO_TELEPORT, 0},
    {354, FTKIND_MEWTWO, MOVE_MEWTWO_TELEPORT, 8, 10, 0},
    {355, FTKIND_MEWTWO, MOVE_MEWTWO_TELEPORT, 17},
    {356, FTKIND_MEWTWO, MOVE_MEWTWO_TELEPORT_AIR, 0},
    {357, FTKIND_MEWTWO, MOVE_MEWTWO_TELEPORT_AIR, 8, 10, 0},
    {358, FTKIND_MEWTWO, MOVE_MEWTWO_TELEPORT_AIR, 17},
    /* Up-Bs that are one state: SpecialHi, then SpecialAirHi. */
    {347, FTKIND_MARIO, MOVE_MARIO_UPB, 0},
    {348, FTKIND_MARIO, MOVE_MARIO_UPB, 0},
    {347, FTKIND_DRMARIO, MOVE_DRMARIO_UPB, 0},
    {348, FTKIND_DRMARIO, MOVE_DRMARIO_UPB, 0},
    {355, FTKIND_LUIGI, MOVE_LUIGI_UPB, 0},
    {356, FTKIND_LUIGI, MOVE_LUIGI_UPB, 0},
    {367, FTKIND_MARTH, MOVE_MARTH_UPB, 0},
    {368, FTKIND_MARTH, MOVE_MARTH_UPB, 0},
    {367, FTKIND_ROY, MOVE_ROY_UPB, 0},
    {368, FTKIND_ROY, MOVE_ROY_UPB, 0},
    {353, FTKIND_SAMUS, MOVE_SAMUS_UPB, 0},
    {354, FTKIND_SAMUS, MOVE_SAMUS_UPB_AIR, 0},
    {373, FTKIND_GAW, MOVE_GAW_UPB, 0},
    {374, FTKIND_GAW, MOVE_GAW_UPB, 0},
    {359, FTKIND_BOWSER, MOVE_BOWSER_UPB, 0},
    {360, FTKIND_BOWSER, MOVE_BOWSER_UPB_AIR, 0},
    {381, FTKIND_DK, MOVE_DK_UPB, 0},
    {382, FTKIND_DK, MOVE_DK_UPB_AIR, 0},
    {356, FTKIND_LINK, MOVE_LINK_UPB, 0},
    {356, FTKIND_YOUNGLINK, MOVE_YOUNGLINK_UPB, 0},
    {357, FTKIND_LINK, MOVE_LINKS_UPB_AIR, 0},
    {357, FTKIND_YOUNGLINK, MOVE_LINKS_UPB_AIR, 0},
    {353, FTKIND_FALCON, MOVE_FALCON_UPB, 0},
    {354, FTKIND_FALCON, MOVE_FALCON_UPB, 0},
    {353, FTKIND_GANONDORF, MOVE_FALCON_UPB, 0},
    {354, FTKIND_GANONDORF, MOVE_FALCON_UPB, 0},
    /* SpecialHiStart, SpecialAirHiStart and her own ItemParasolOpen. */
    {361, FTKIND_PEACH, MOVE_PEACH_PARASOL, 0},
    {363, FTKIND_PEACH, MOVE_PEACH_PARASOL, 0},
    {369, FTKIND_PEACH, MOVE_PEACH_PARASOL, 40},
    /* SpecialHiStart, SpecialHiHold, SpecialHiEnd and SpecialHi (PK Thunder 2),
     * then in the air, and SpecialAirHiRebound. */
    {358, FTKIND_NESS, MOVE_NESS_THUNDER, 0},
    {359, FTKIND_NESS, MOVE_NESS_THUNDER, 0},
    {360, FTKIND_NESS, MOVE_NESS_THUNDER_END, 0},
    {361, FTKIND_NESS, MOVE_NESS_THUNDER_2, 0},
    {362, FTKIND_NESS, MOVE_NESS_THUNDER, 0},
    {363, FTKIND_NESS, MOVE_NESS_THUNDER, 0},
    {364, FTKIND_NESS, MOVE_NESS_THUNDER_END, 0},
    {365, FTKIND_NESS, MOVE_NESS_THUNDER_2, 0},
    {366, FTKIND_NESS, MOVE_NESS_THUNDER_2_BOUNCE, 0},
    /* SpecialHiStart0, SpecialHiStart1 (the zip) and SpecialHiEnd, then in the air. */
    {353, FTKIND_PIKACHU, MOVE_PIKACHU_QUICK_ATTACK, 0},
    {354, FTKIND_PIKACHU, MOVE_PIKACHU_QUICK_ATTACK, 14, 5, 1},
    {355, FTKIND_PIKACHU, MOVE_PIKACHU_QUICK_ATTACK, 19},
    {356, FTKIND_PIKACHU, MOVE_PIKACHU_QUICK_ATTACK, 0},
    {357, FTKIND_PIKACHU, MOVE_PIKACHU_QUICK_ATTACK, 14, 5, 1},
    {358, FTKIND_PIKACHU, MOVE_PIKACHU_QUICK_ATTACK, 19},
    {353, FTKIND_PICHU, MOVE_PICHU_AGILITY, 0},
    {354, FTKIND_PICHU, MOVE_PICHU_AGILITY, 14, 8, 1},
    {355, FTKIND_PICHU, MOVE_PICHU_AGILITY, 22},
    {356, FTKIND_PICHU, MOVE_PICHU_AGILITY, 0},
    {357, FTKIND_PICHU, MOVE_PICHU_AGILITY, 14, 8, 1},
    {358, FTKIND_PICHU, MOVE_PICHU_AGILITY, 22},
    /* SpecialHi1 to 4, then in the air. */
    {385, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER, 0},
    {386, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER, 23},
    {387, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER_DROP, 0},
    {388, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER_LANDING, 0},
    {389, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER, 0},
    {390, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER, 23},
    {391, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER_DROP, 0},
    {392, FTKIND_KIRBY, MOVE_KIRBY_FINAL_CUTTER_LANDING, 0},
    /* Popo's SpecialHiStart_0 and Throw_0, on the ground and in the air, then
     * SpecialAirHiThrow2 once Nana pulls him up, on the throw's frame 12.
     * Without her in reach, his code goes to Start_1 on frame 5. */
    {347, FTKIND_POPO, MOVE_POPO_BELAY, 0},
    {348, FTKIND_POPO, MOVE_POPO_BELAY, 17},
    {352, FTKIND_POPO, MOVE_POPO_BELAY, 0},
    {353, FTKIND_POPO, MOVE_POPO_BELAY, 17},
    {354, FTKIND_POPO, MOVE_POPO_BELAY, 29},
    {350, FTKIND_POPO, MOVE_POPO_BELAY_ALONE, 0},
    {351, FTKIND_POPO, MOVE_POPO_BELAY_ALONE, 17},
    {355, FTKIND_POPO, MOVE_POPO_BELAY_ALONE, 0},
    {356, FTKIND_POPO, MOVE_POPO_BELAY_ALONE, 17},
    /* Nana's windup in Popo's hands, then thrown: landed and in the air. */
    {361, FTKIND_NANA, MOVE_NANA_BELAY, 0},
    {362, FTKIND_NANA, MOVE_NANA_BELAY, 13},
    {365, FTKIND_NANA, MOVE_NANA_BELAY, 13},
    /* SpecialAirS. Their ground versions are ordinary attacks, so they're
     * left out. */
    {358, FTKIND_MARTH, MOVE_MARTH_ROY_SIDE_B, 0},
    {358, FTKIND_ROY, MOVE_MARTH_ROY_SIDE_B, 0},
    {364, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_POUND, 0},
    {380, FTKIND_DK, MOVE_DK_HEADBUTT, 0},
    {346, FTKIND_MARIO, MOVE_MARIOS_CAPE, 0},
    {346, FTKIND_DRMARIO, MOVE_MARIOS_CAPE, 0},
    {384, FTKIND_KIRBY, MOVE_KIRBY_HAMMER, 0},
    /* SpecialSStart, Hold, S (the launch) and Misfire, on the ground and in the
     * air, then AirS2 (the flight, from the launch's frame 4 with its hitbox),
     * AirSEnd and SEnd. */
    {343, FTKIND_LUIGI, MOVE_LUIGI_MISSILE_CHARGE, 0},
    {344, FTKIND_LUIGI, MOVE_LUIGI_MISSILE_CHARGE, 0},
    {349, FTKIND_LUIGI, MOVE_LUIGI_MISSILE_CHARGE, 0},
    {350, FTKIND_LUIGI, MOVE_LUIGI_MISSILE_CHARGE, 0},
    {347, FTKIND_LUIGI, MOVE_LUIGI_MISSILE, 0},
    {348, FTKIND_LUIGI, MOVE_LUIGI_MISSILE, 0},
    {353, FTKIND_LUIGI, MOVE_LUIGI_MISSILE, 0},
    {354, FTKIND_LUIGI, MOVE_LUIGI_MISSILE, 0},
    {351, FTKIND_LUIGI, MOVE_LUIGI_MISSILE, 0},
    {352, FTKIND_LUIGI, MOVE_LUIGI_MISSILE, 44},
    {346, FTKIND_LUIGI, MOVE_LUIGI_MISSILE_LANDING, 0},
    /* Popo's SpecialS1 (alone) and S2 (with Nana), on the ground and in the
     * air, and Nana's own two, which follow his frame. On the ground too, since
     * landing in the middle of one goes on with it. */
    {343, FTKIND_POPO, MOVE_SQUALL_ALONE, 0},
    {345, FTKIND_POPO, MOVE_SQUALL_ALONE, 0},
    {344, FTKIND_POPO, MOVE_SQUALL, 0},
    {346, FTKIND_POPO, MOVE_SQUALL_AIR, 0},
    {359, FTKIND_NANA, MOVE_SQUALL, 0},
    {360, FTKIND_NANA, MOVE_SQUALL_AIR, 0},
    /* SpecialNStartR and L, Loop, Full, Release (the roll) and Turn, on the
     * ground and in the air, then NHit (bouncing off what she hit) and the
     * four endings. */
    {346, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {347, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {348, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {349, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {350, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {351, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {354, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {355, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {356, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {357, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {358, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {359, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {362, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT, 0},
    {352, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT_END, 0},
    {353, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT_END, 0},
    {360, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT_END, 0},
    {361, FTKIND_JIGGLYPUFF, MOVE_JIGGLYPUFF_ROLLOUT_END, 0},
    /* SpecialAirSStart and SpecialAirS. */
    {351, FTKIND_FALCON, MOVE_FALCON_SIDE_B, 0},
    {352, FTKIND_FALCON, MOVE_FALCON_SIDE_B_PUNCH, 0},
    {351, FTKIND_GANONDORF, MOVE_FALCON_SIDE_B, 0},
    {352, FTKIND_GANONDORF, MOVE_FALCON_SIDE_B_PUNCH, 0},
    /* SpecialSStart and Hold, on the ground and in the air, S0 (the launch) on
     * both, then AirS1 (the flight, from the launch's frame 4 with its hitbox),
     * AirSEnd and SEnd. */
    {343, FTKIND_PIKACHU, MOVE_SKULL_BASH_CHARGE, 0},
    {344, FTKIND_PIKACHU, MOVE_SKULL_BASH_CHARGE, 0},
    {348, FTKIND_PIKACHU, MOVE_SKULL_BASH_CHARGE, 0},
    {349, FTKIND_PIKACHU, MOVE_SKULL_BASH_CHARGE, 0},
    {347, FTKIND_PIKACHU, MOVE_SKULL_BASH, 0},
    {352, FTKIND_PIKACHU, MOVE_SKULL_BASH, 0},
    {350, FTKIND_PIKACHU, MOVE_SKULL_BASH, 0},
    {351, FTKIND_PIKACHU, MOVE_SKULL_BASH, 40},
    {346, FTKIND_PIKACHU, MOVE_PIKACHU_SKULL_BASH_LANDING, 0},
    {343, FTKIND_PICHU, MOVE_SKULL_BASH_CHARGE, 0},
    {344, FTKIND_PICHU, MOVE_SKULL_BASH_CHARGE, 0},
    {348, FTKIND_PICHU, MOVE_SKULL_BASH_CHARGE, 0},
    {349, FTKIND_PICHU, MOVE_SKULL_BASH_CHARGE, 0},
    {347, FTKIND_PICHU, MOVE_SKULL_BASH, 0},
    {352, FTKIND_PICHU, MOVE_SKULL_BASH, 0},
    {350, FTKIND_PICHU, MOVE_SKULL_BASH, 0},
    {351, FTKIND_PICHU, MOVE_SKULL_BASH, 40},
    {346, FTKIND_PICHU, MOVE_PICHU_SKULL_BASH_LANDING, 0},
    /* SpecialAirSStart, then SpecialSStart, which is 10 frames shorter and so
     * joins the fuse 10 in, AirSJump (the flight), AirSEnd_0 (a miss),
     * AirSEnd_1 (the explosion) and SEnd. */
    {357, FTKIND_PEACH, MOVE_PEACH_BOMBER, 0},
    {354, FTKIND_PEACH, MOVE_PEACH_BOMBER, 10},
    {360, FTKIND_PEACH, MOVE_PEACH_BOMBER, 32},
    {358, FTKIND_PEACH, MOVE_PEACH_BOMBER, 57},
    {359, FTKIND_PEACH, MOVE_PEACH_BOMBER_HIT, 0},
    {355, FTKIND_PEACH, MOVE_PEACH_BOMBER_LANDING, 0},
    /* On the ground, SpecialAirSStart_0, Loop_0 (rolling) and Loop_1 (turning),
     * in the air Start_1, Loop_2 (the drop) and Loop_3 (a bounce or a roll off
     * an edge), then End and Landing, which are the endings on the ground and
     * in the air. */
    {356, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL, 0},
    {357, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL, 0},
    {358, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL, 0},
    {360, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL, 0},
    {361, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL, 0},
    {362, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL, 0},
    {359, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL_END, 0},
    {363, FTKIND_YOSHI, MOVE_YOSHI_EGG_ROLL_END, 0},
    /* EscapeAir (AIR_DODGE_STATE), a state everyone has. The first row that
     * fits counts, so everyone else's is last. */
    {236, FTKIND_MARIO, MOVE_AIR_DODGE_49, 0},
    {236, FTKIND_NESS, MOVE_AIR_DODGE_49, 0},
    {236, FTKIND_POPO, MOVE_AIR_DODGE_49, 0},
    {236, FTKIND_NANA, MOVE_AIR_DODGE_49, 0},
    {236, FTKIND_LUIGI, MOVE_AIR_DODGE_49, 0},
    {236, FTKIND_DRMARIO, MOVE_AIR_DODGE_49, 0},
    {236, FTKIND_PEACH, MOVE_AIR_DODGE_SHORT, 0},
    {236, FTKIND_ZELDA, MOVE_AIR_DODGE_SHORT, 0},
    {236, FTKIND_BOWSER, MOVE_AIR_DODGE_BOWSER, 0},
    {236, FTKIND_MEWTWO, MOVE_AIR_DODGE_MEWTWO, 0},
    {236, FTKIND_ANY, MOVE_AIR_DODGE, 0},
    /* JumpAerialF. He never uses JumpAerialB. */
    {27, FTKIND_YOSHI, MOVE_YOSHI_DOUBLE_JUMP, 0},
    /* SpecialAirLw. Falcon's and Ganondorf's goes to EndAir if they don't land,
     * and to End, the landing, whenever they do. Ganondorf's landing plays at
     * 0.8 speed (his attribute 0x80), so his fuse burns that much slower. */
    {350, FTKIND_MARIO, MOVE_MARIO_TORNADO, 0},
    {350, FTKIND_DRMARIO, MOVE_DRMARIO_TORNADO, 0},
    {358, FTKIND_LUIGI, MOVE_LUIGI_CYCLONE, 0},
    {359, FTKIND_FALCON, MOVE_FALCON_KICK, 0},
    {361, FTKIND_FALCON, MOVE_FALCON_KICK, 30},
    {360, FTKIND_FALCON, MOVE_FALCON_KICK_LANDING, 0},
    {359, FTKIND_GANONDORF, MOVE_FALCON_KICK, 0},
    {361, FTKIND_GANONDORF, MOVE_FALCON_KICK, 30},
    {360, FTKIND_GANONDORF, MOVE_FALCON_KICK_LANDING, 0},
    /* AirCatch and AirCatchHit. No state shows the hang by itself: Recovery_Now
     * goes from latched to it. */
    {360, FTKIND_LINK, MOVE_LINKS_GRAPPLE, 0},
    {361, FTKIND_LINK, MOVE_GRAPPLE_LATCHED, 0},
    {360, FTKIND_YOUNGLINK, MOVE_LINKS_GRAPPLE, 0},
    {361, FTKIND_YOUNGLINK, MOVE_GRAPPLE_LATCHED, 0},
    {357, FTKIND_SAMUS, MOVE_SAMUS_GRAPPLE, 0},
    {358, FTKIND_SAMUS, MOVE_GRAPPLE_LATCHED, 0},
};

/* The fuse, in world units: 0.4 a frame (17.2 across for Fox's charge),
 * centered over the character, FUSE_LIFT above its feet, clear of Fox's
 * flames. A hitbox's part is twice as thick as the rest, so the windows read
 * without their colors. A dark backing shows the whole move, burnt part
 * included, and the spark is where it's burning now. */
#define FUSE_UNIT 0.4f
/* A move over FUSE_LONG frames, the grapples' 3-second hang, gets a third of
 * that a frame: 24 across instead of 72, burning slower. */
#define FUSE_LONG 120
#define FUSE_LONG_UNIT (FUSE_UNIT / 3)
#define FUSE_LIFT 18.f
#define FUSE_SAFE_HALF 0.5f
#define FUSE_FIRE_HALF 1.f
#define FUSE_PAD 0.3f
#define FUSE_SPARK_HALF_W 0.3f
#define FUSE_SPARK_HALF_H 1.6f
/* Once a frame: the match camera calls each GX link for passes 0 and 1 twice,
 * with its flag (0x80031060) at 1 and then 0, and pass 2 with it at 0. */
#define FUSE_GX_PASS 0
#define FUSE_CameraFlag ((int (*)(void))0x80031060)
/* A move's windows and the safe parts around them. */
#define FUSE_MAX_SEGMENTS (RECOVERY_WINDOWS * 2 + 1)
/* Four vertices a quad: the backing's segments, what's left of each, and the
 * spark. */
#define FUSE_MAX_VERTICES ((FUSE_MAX_SEGMENTS * 2 + 1) * 4)

/* The invincibility fuse: the same units a frame, its spark clear of the
 * recovery fuse's. The ledge's 30 frames (PlCo 0x49C) fit INV_LEDGE_FRAMES.
 * The respawn's 120 (PlCo 0x5D8) burn through INV_FRAMES twice. */
#define INV_LIFT 21.f
#define INV_SPARK_HALF_H 1.f
#define INV_LEDGE_FRAMES 30
#define INV_FRAMES 60
/* A throw gives its thrower 8 frames (PlCo 0x348) on the respawn timer. */
#define INV_THROW_FRAMES 8
#define INV_THROW_FIRST 219 /* ThrowF, ThrowB, ThrowHi, ThrowLw */
#define INV_THROW_LAST 222
/* The backing, the fuse and the spark. */
#define INV_MAX_VERTICES (3 * 4)

/* The line colors' Green (141 255 110) and Magenta (255 80 255), and the
 * timing colors' cyan (0 255 255): the tint at the Invincibility Stoplight's
 * alpha, and the fuses at the lines' alpha 230, premultiplied like theirs. */
#define FUSE_TINT_ALPHA 150
static const GXColor fuse_safe_tint = {141, 255, 110, FUSE_TINT_ALPHA};
static const GXColor fuse_fire_tint = {255, 80, 255, FUSE_TINT_ALPHA};
static const GXColor fuse_invulnerable_tint = {0, 255, 255, FUSE_TINT_ALPHA};
static const GXColor fuse_safe_color = {127, 230, 99, 230};
static const GXColor fuse_fire_color = {230, 72, 230, 230};
static const GXColor fuse_invulnerable_color = {0, 230, 230, 230};
static const GXColor fuse_backing = {14, 14, 14, 180};
static const GXColor fuse_spark = {255, 250, 200, 255};

/* Every wavedash and waveland is an air dodge, and over the stage a grapple is
 * an ordinary attack, so those only count as a recovery with no floor under the
 * character: the game's own line check (mpCheckMultiple) straight down from the
 * bottom of its ECB, which is what lands. Its feet can already be under the
 * floor just before that. Platforms and Randall count. */
#define AIR_DODGE_STATE 236
#define RECOVERY_DROP 500.f
static inline int Recovery_OverFloor(FighterData *ft) {
    float x = ft->phys.pos.X, y = ft->phys.pos.Y + ft->coll_data.ecbCurr_bot.Y + 1;
    return GrColl_RaycastMultiple(x, y, x, y - RECOVERY_DROP, 0, 0, 0, 0, LINECHECK_FLOOR, -1, -1);
}

/* The frames a latched grapple has left to hang, or -1 while it isn't hanging.
 * The chain is an item (Samus's at 0x223C, the Links' at 0x2238) that moves the
 * fighter: state 6 is swinging out, 8 is hanging and 7 is being pulled in.
 *
 * Starting to hang puts 180 in the float at 0x2344 (802A7A04 and 802BABB8, from
 * the Links' attribute 0xB8 and Samus's 0xD0). It loses 1 a frame, and the frame
 * after it's 0 the chain lets go and they tumble (DamageFall). Samus's extended
 * grapple, the one from the button code, adds the 1 back while L is held. */
#define GRAPPLE_HANGING 8
static inline int Grapple_HangLeft(FighterData *ft) {
    const GOBJ *chain = (const GOBJ *)(ft->kind == FTKIND_SAMUS ? ft->fighter_var.ft_var5 : ft->fighter_var.ft_var4);
    if (!chain || !chain->userdata || ((ItemData *)chain->userdata)->state != GRAPPLE_HANGING) return -1;
    float left = *(float *)&ft->state_var.state_var2;
    return left > 0 ? (int)left : 0;
}

/* The recovery a fighter is in and the move's frame, or no move. A dead,
 * sleeping or invisible one (Techchase Training's Tech Invisibility) shows
 * nothing, but see RECOVERY_SHOW_VANISHED. */
typedef struct RecoveryNow { const RecoveryMove *move; int frame; } RecoveryNow;
static inline RecoveryNow Recovery_Now(FighterData *ft) {
    RecoveryNow none = {0, 0};
    if (ft->flags.dead || ft->flags.sleep) return none;
    for (unsigned i = 0; i < countof(recovery_states); ++i) {
        const RecoveryState *row = &recovery_states[i];
        if (row->state != ft->state_id || (row->kind != ft->kind && row->kind != FTKIND_ANY)) continue;
        const RecoveryMove *move = &recovery_moves[row->move];
        float frame = ft->state.frame;
        if (row->timer) {
            int left = (&ft->state_var.state_var1)[row->var];
            frame = left < 1 ? row->timer - 1 : left < row->timer ? row->timer - left : 0;
        }
        if (!(frame >= 0)) return none;
#ifdef RECOVERY_SHOW_VANISHED
        if (ft->flags.invisible && !row->timer) return none;
#else
        if (ft->flags.invisible) return none;
#endif
        int grapple = row->move == MOVE_LINKS_GRAPPLE || row->move == MOVE_SAMUS_GRAPPLE;
        if ((row->state == AIR_DODGE_STATE || grapple) && Recovery_OverFloor(ft)) return none;
        if (row->move == MOVE_GRAPPLE_LATCHED) {
            int left = Grapple_HangLeft(ft);
            if (left >= 0) {
                move = &recovery_moves[MOVE_GRAPPLE_HANG];
                frame = left < move->frames ? move->frames - left : 0;
            }
        }
        if (!move->frames) return (RecoveryNow){move, !ft->hitbox[0].active};
        frame += row->start;
        return (RecoveryNow){move, frame < move->frames ? (int)frame : move->frames - 1};
    }
    return none;
}
/* The character's tint. A move's own invulnerability is a window, but the
 * caller's test covers it too, with what the ledge or a respawn left. */
static inline GXColor Recovery_Tint(RecoveryNow now, int invulnerable) {
    for (int i = 0; i < RECOVERY_WINDOWS; ++i) {
        const RecoveryWindow *window = &now.move->windows[i];
        if (now.frame < window->start || now.frame >= window->end) continue;
        if (window->what == RECOVERY_HIT) return fuse_fire_tint;
        invulnerable |= window->what == RECOVERY_INVULNERABLE;
    }
    return invulnerable ? fuse_invulnerable_tint : fuse_safe_tint;
}

/* What's left of the invincibility the game counts down, counting this frame,
 * and how many frames wide its fuse is by itself. */
typedef struct InvFuse { int left, width; } InvFuse;
/* The longer of the ledge's timer (0x1990) and the respawn's (0x1994). They
 * run every frame, hitlag included, and other things set them too, like a
 * walljump (14, the ledge's). Without a countdown (standing on the respawn
 * platform), left is 0. A move's own invincibility isn't on either: that's the
 * recovery fuse's.
 *
 * A throw's 8 frames don't count, but a longer timer running through a throw
 * does. The throw starts its 8 on its first frame, so by its nth it can't have
 * put more than 8 - n there. */
static inline InvFuse InvFuse_Left(FighterData *ft, RecoveryNow now) {
    int ledge = ft->hurt.intang_frames.ledge, respawn = ft->hurt.intang_frames.respawn;
    /* An invisible fighter shows it only when Recovery_Now shows its move. */
    if (ft->flags.dead || ft->flags.sleep || (ft->flags.invisible && !now.move)) return (InvFuse){0, 0};
    if (ft->state_id >= INV_THROW_FIRST && ft->state_id <= INV_THROW_LAST) {
        float rate = ft->state.rate, frame = ft->state.frame;
        int since = rate > 0 && frame > 0 ? (int)(frame / rate + 0.5f) : 0;
        if (respawn <= INV_THROW_FRAMES - since) respawn = 0;
    }
    if (ledge > 0 && ledge >= respawn)
        return (InvFuse){ledge, ledge > INV_LEDGE_FRAMES ? INV_FRAMES : INV_LEDGE_FRAMES};
    return respawn > 0 ? (InvFuse){respawn, INV_FRAMES} : (InvFuse){0, 0};
}

#ifdef FUSE_BEGIN
static void Fuse_Vertex(float x, float y, float z, GXColor color) {
    gx_pipe->d.F32 = x;
    gx_pipe->d.F32 = y;
    gx_pipe->d.F32 = z;
    gx_pipe->d.U8 = color.r;
    gx_pipe->d.U8 = color.g;
    gx_pipe->d.U8 = color.b;
    gx_pipe->d.U8 = color.a;
}

static void Fuse_Quad(float x0, float y0, float x1, float y1, float z, GXColor color) {
    Fuse_Vertex(x0, y0, z, color);
    Fuse_Vertex(x1, y0, z, color);
    Fuse_Vertex(x1, y1, z, color);
    Fuse_Vertex(x0, y1, z, color);
}

/* A move as segments end to end, the safe parts included. Returns how many. */
static int RecoveryFuse_Segments(const RecoveryMove *move, RecoveryWindow *out) {
    int count = 0, at = 0;
    for (int i = 0; i < RECOVERY_WINDOWS; ++i) {
        const RecoveryWindow *window = &move->windows[i];
        if (window->end <= window->start) break;
        if (window->start > at) out[count++] = (RecoveryWindow){at, window->start, RECOVERY_SAFE};
        out[count++] = *window;
        at = window->end;
    }
    if (at < move->frames) out[count++] = (RecoveryWindow){at, move->frames, RECOVERY_SAFE};
    return count;
}
static float RecoveryFuse_Unit(RecoveryNow now) {
    return now.move->frames > FUSE_LONG ? FUSE_LONG_UNIT : FUSE_UNIT;
}
/* Where the fuse is burning: its left end, then a frame at a time. */
static float RecoveryFuse_SparkX(FighterData *ft, RecoveryNow now) {
    float unit = RecoveryFuse_Unit(now);
    return ft->phys.pos.X - now.move->frames * unit / 2 + now.frame * unit;
}

/* The backing for the whole move, the unburnt part of each segment in its
 * color, then the spark: one batch of quads. */
static void RecoveryFuse_Draw(FighterData *ft, RecoveryNow now) {
    if (!now.move->frames) return;
    RecoveryWindow segments[FUSE_MAX_SEGMENTS];
    int count = RecoveryFuse_Segments(now.move, segments), lit = 0;
    float unit = RecoveryFuse_Unit(now), left = ft->phys.pos.X - now.move->frames * unit / 2;
    float y = ft->phys.pos.Y + FUSE_LIFT, z = ft->phys.pos.Z;
    for (int i = 0; i < count; ++i) lit += now.frame < segments[i].end;
    FUSE_BEGIN((count + lit + 1) * 4);
    for (int i = 0; i < count; ++i) {
        float half = (segments[i].what == RECOVERY_HIT ? FUSE_FIRE_HALF : FUSE_SAFE_HALF) + FUSE_PAD;
        float x0 = left + segments[i].start * unit - (i == 0 ? FUSE_PAD : 0);
        float x1 = left + segments[i].end * unit + (i == count - 1 ? FUSE_PAD : 0);
        Fuse_Quad(x0, y - half, x1, y + half, z, fuse_backing);
    }
    for (int i = 0; i < count; ++i) {
        if (now.frame >= segments[i].end) continue;
        int from = now.frame > segments[i].start ? now.frame : segments[i].start;
        float half = segments[i].what == RECOVERY_HIT ? FUSE_FIRE_HALF : FUSE_SAFE_HALF;
        Fuse_Quad(left + from * unit, y - half, left + segments[i].end * unit, y + half, z,
                  segments[i].what == RECOVERY_HIT ? fuse_fire_color :
                  segments[i].what == RECOVERY_INVULNERABLE ? fuse_invulnerable_color : fuse_safe_color);
    }
    float x = RecoveryFuse_SparkX(ft, now);
    Fuse_Quad(x - FUSE_SPARK_HALF_W, y - FUSE_SPARK_HALF_H, x + FUSE_SPARK_HALF_W, y + FUSE_SPARK_HALF_H, z,
              fuse_spark);
}

/* The invincibility fuse, one batch: its backing, what's left of it, and its
 * spark. now is Recovery_Now's.
 *
 * By itself it's centered over the character and burns to its right end.
 * During a recovery it starts at the recovery fuse's spark instead, so its end
 * is over the frame of the move they can be hit again on.
 *
 * With more than INV_FRAMES left, only the spark crosses it and it stays full:
 * there's another pass after this one. */
static void InvFuse_Draw(FighterData *ft, InvFuse inv, RecoveryNow now) {
    int more = inv.left > INV_FRAMES;
    int pass = (inv.left - 1) % INV_FRAMES + 1; /* What's left of this pass. */
    float x = ft->phys.pos.X, y = ft->phys.pos.Y + INV_LIFT, z = ft->phys.pos.Z;
    float unit = FUSE_UNIT, start = x - inv.width * unit / 2, end = x + inv.width * unit / 2;
    if (now.move && now.move->frames) {
        unit = RecoveryFuse_Unit(now);
        start = RecoveryFuse_SparkX(ft, now);
        end = start + (more ? INV_FRAMES : pass) * unit;
    }
    float spark = end - pass * unit;
    FUSE_BEGIN(INV_MAX_VERTICES);
    Fuse_Quad(start - FUSE_PAD, y - FUSE_SAFE_HALF - FUSE_PAD, end + FUSE_PAD, y + FUSE_SAFE_HALF + FUSE_PAD, z,
              fuse_backing);
    Fuse_Quad(more ? start : spark, y - FUSE_SAFE_HALF, end, y + FUSE_SAFE_HALF, z, fuse_invulnerable_color);
    Fuse_Quad(spark - FUSE_SPARK_HALF_W, y - INV_SPARK_HALF_H, spark + FUSE_SPARK_HALF_W, y + INV_SPARK_HALF_H, z,
              fuse_spark);
}
#endif
#endif
