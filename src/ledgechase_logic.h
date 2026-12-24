#ifndef TM_LEDGECHASE_LOGIC_H
#define TM_LEDGECHASE_LOGIC_H

enum LCSide { LC_SIDE_LEFT, LC_SIDE_RIGHT, LC_SIDE_SWAP, LC_SIDE_RANDOM, LC_SIDE_COUNT };
/* The first four are the game's own, and Character is whichever of its CPU's Ledge Options rows are On. */
enum LCOption { LC_GETUP, LC_JUMP, LC_ROLL, LC_ATTACK, LC_HOP, LC_DASH, LC_CHARACTER, LC_OPTION_COUNT,
    LC_NATIVE_COUNT = LC_HOP, LC_SHARED_COUNT = LC_CHARACTER,
    /* Only from a row: one of LedgeRoutes, or a ledge hop that jumps again over the stage before it attacks. */
    LC_ROUTE = LC_OPTION_COUNT, LC_LATE_HOP,
    LC_PLATFORM }; // A double jump up to the side platform, then one of LedgePlatformMove.
enum LCPreset { LC_PRESET_EVEN, LC_PRESET_GETUP, LC_PRESET_JUMP, LC_PRESET_ROLL, LC_PRESET_ATTACK,
    LC_PRESET_TYRO, LC_PRESET_GETUP_ROLL, LC_PRESET_HOP, LC_PRESET_DASH,
    LC_PRESET_REGULAR_HOP, LC_PRESET_REGULAR_DASH, LC_PRESET_ALL,
    LC_PRESET_DASH_JUMP, LC_PRESET_HOP_DASH, LC_PRESET_DASH_MIX, LC_PRESET_CHARACTER,
    LC_PRESET_PLANKING, // Only the CPU's own options that go back to the ledge.
    LC_PRESET_COUNT, LC_PRESET_SAVED = LC_PRESET_PLANKING }; // The first 16 are saved in 4 bits, and Planking's is with the event's other settings.
enum LCEntry { LC_ENTRY_SPAWN, LC_ENTRY_FALL, LC_ENTRY_JUMP, LC_ENTRY_COUNT };
enum LCHopHeight { LC_HOP_LOW, LC_HOP_MEDIUM, LC_HOP_ORIGINAL, LC_HOP_HEIGHT_COUNT };
/* Max Refreshes' choices, saved as what's different from the default's place. */
enum { LC_REFRESHES_DEFAULT = 2, LC_REFRESHES_NO_LIMIT = 7, LC_REFRESHES_COUNT };
/* Player Distance. The last is on the side platform by the ledge, or Close where there isn't one. */
enum { LC_DISTANCE_CLOSE = 1, LC_DISTANCE_PLATFORM = 5, LC_DISTANCE_COUNT };
enum { LC_PUNISH_WINDOW = 30, LC_HIT_RESET_DELAY = 15, LC_ATTEMPT_LIMIT = 300 };

static int LC_PresetChance(int preset, int option) {
    static const unsigned char chances[LC_PRESET_COUNT][LC_OPTION_COUNT] = {
        {25, 25, 25, 25}, {100, 0, 0, 0}, {0, 100, 0, 0},
        {0, 0, 100, 0}, {0, 0, 0, 100}, {60, 10, 15, 15}, {50, 0, 50, 0},
        {0, 0, 0, 0, 100, 0}, {0, 0, 0, 0, 0, 100},
        {20, 20, 20, 20, 20, 0}, {20, 20, 20, 20, 0, 20},
        {17, 17, 17, 17, 16, 16}, // Display only; unedited All Six samples 1/6 each.
        {0, 25, 0, 0, 0, 75}, {0, 0, 0, 0, 50, 50}, {10, 10, 10, 10, 10, 50},
        {0, 0, 0, 0, 0, 0, 100}, {0, 0, 0, 0, 0, 0, 100}
    };
    if (preset < 0 || preset >= LC_PRESET_COUNT) preset = LC_PRESET_EVEN;
    return option >= 0 && option < LC_OPTION_COUNT ? chances[preset][option] : 0;
}

/* Native aerial jumps apply gravity on their first physics tick. This bounded
 * prediction sets an input timing target; it never edits the actual velocity. */
static float LC_JumpRise(float velocity, float gravity) {
    if (!(velocity > 0 && velocity < 20 && gravity > 0.001f && gravity < 2)) return 0;
    float rise = 0;
    for (int frame = 0; frame < 180; ++frame) {
        velocity -= gravity;
        if (velocity <= 0) break;
        rise += velocity;
    }
    return rise;
}
static float LC_LowDropTarget(float hang_height, float rise, float peak) {
    float target = peak - rise;
    if (target < -70) target = -70;
    return target < hang_height ? target : hang_height;
}

static int LC_SelectOption(const int chances[LC_OPTION_COUNT], unsigned roll) {
    int value = roll % 100;
    for (int i = 0; i < LC_OPTION_COUNT - 1; ++i) {
        value -= chances[i];
        if (value < 0) return i;
    }
    return LC_OPTION_COUNT - 1;
}

/* The options every character has, for a CPU with no Character Options: by their own chances, or the game's four
 * if they're all 0. */
static int LC_SelectShared(const int chances[LC_OPTION_COUNT], unsigned roll) {
    int total = 0;
    for (int i = 0; i < LC_SHARED_COUNT; ++i) total += chances[i];
    if (total <= 0) return roll % LC_NATIVE_COUNT;
    int value = roll % 100 * total / 100;
    for (int i = 0; i < LC_SHARED_COUNT; ++i) {
        value -= chances[i];
        if (value < 0) return i;
    }
    return LC_GETUP;
}

/* A conservative 45-degree waveland: clear the stage with both the current
 * collision bottom and the origin (the bottom can reset on air-dodge entry).
 * Leave two units of inward travel before crossing floor height. This is a
 * safe-height heuristic, not an optimal-GALINT character timing table. */
static int LC_CanWaveland(float inside, float origin_height, float bottom_height) {
    float height = origin_height < bottom_height ? origin_height : bottom_height;
    return inside >= -10 && height >= 2 + (inside < 0 ? -inside : 0);
}

/* Among the first `count`, since only some CPUs have a Character Options chance. */
static void LC_Rebound(int chances[LC_OPTION_COUNT], int changed, int count) {
    int delta = 100;
    for (int i = 0; i < count; ++i) delta -= chances[i];
    while (delta) {
        changed = (changed + 1) % count;
        int value = chances[changed] + delta;
        if (value < 0) { chances[changed] = 0; delta = value; }
        else if (value > 100) { chances[changed] = 100; delta = value - 100; }
        else { chances[changed] = value; delta = 0; }
    }
}

/* 70% choose the first legal action frame. The other 30% span the remaining
 * ledge protection and at most five vulnerable frames. Native readiness and
 * the independent vulnerability cap still apply if protection expires early. */
static int LC_ActFrame(unsigned preference_roll, unsigned delay_roll, int invuln_frames) {
    if (preference_roll % 100 < 70) return 1;
    unsigned span = invuln_frames > 0 ? invuln_frames + 4 : 4;
    return 2 + delay_roll % span;
}
static int LC_ReadyToAct(int *legal_frames, int *vulnerable_frames, int protected, int act_frame) {
    ++*legal_frames;
    if (protected) *vulnerable_frames = 0;
    else if (*vulnerable_frames < 5) ++*vulnerable_frames;
    return *legal_frames >= act_frame || *vulnerable_frames >= 5;
}

static int LC_NextSide(int setting, int current, int success, unsigned random) {
    if (setting == LC_SIDE_LEFT) return 0;
    if (setting == LC_SIDE_RIGHT) return 1;
    if (setting == LC_SIDE_RANDOM) return random & 1;
    return success ? !current : !!current;
}

/* Whether the CPU can still go back to the ledge, having done it `refreshes` times. */
static int LC_CanRefresh(int setting, int refreshes) {
    static const unsigned char most[LC_REFRESHES_NO_LIMIT] = {1, 2, 3, 4, 5, 7, 10};
    if (setting < 0 || setting >= LC_REFRESHES_COUNT) setting = LC_REFRESHES_DEFAULT;
    return setting == LC_REFRESHES_NO_LIMIT || refreshes < most[setting];
}

static float LC_Distance(int option) {
    static const unsigned char distances[LC_DISTANCE_PLATFORM] = {4, 12, 24, 40, 80};
    if (option < 0 || option >= LC_DISTANCE_PLATFORM) option = LC_DISTANCE_CLOSE;
    return distances[option];
}

#endif
