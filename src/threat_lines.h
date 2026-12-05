#ifndef THREAT_LINES_H
#define THREAT_LINES_H
/* Threat Range Lines (T11), a global overlay: colored lines at each fighter's
 * feet, as far each way as its burst movement goes. Yellow is its dash, blue
 * and cyan a short hop out of a dash drifting back and forward, red and magenta
 * a full hop out of a dash drifting back and forward. The lines are drawn
 * longest first, so each shorter one covers the longer ones' middles and every
 * color shows, each line's ends marked with a short tick. They're mirrored
 * behind the fighter: a dash back covers the same ground.
 *
 * On the ground they're at the fighter's feet. In the air they stay where it
 * left the ground, and sit on the floor under the fighter (a platform it's
 * over, or the main floor once it's past one), until it lands.
 *
 * The distances are scripts/threat_ranges.py's, from the ISO (see
 * docs/THREAT-RANGE-LINES.md): from standing, the dash up to the frame it
 * becomes a run, and each hop out of a dash on the earliest dash frame that
 * leaves the ground the fastest, drifting from its first airborne frame that
 * moves, to where it lands. A drift back can land behind where it started; the
 * line is that distance's size, the mirrored burst's landing.
 *
 * The Threat Range Lines Gecko codes (slippi-gecko-codes/threat-range-lines)
 * include it too, so it uses no Training Mode globals, and calls only
 * GrColl_RaycastGround, which they define as its address. Include MexTK
 * first. */

enum ThreatLine {
    THREAT_DASH, THREAT_SH_BACK, THREAT_SH_FORWARD, THREAT_FH_BACK, THREAT_FH_FORWARD,
    THREAT_LINE_COUNT,
};
/* scripts/threat_ranges.py prints this table, by internal kind (FTKIND_*), in
 * ThreatLine's order; Nana's row is Popo's. tests/test_threat_lines.py checks
 * it against the script on melee.iso. */
static const float ThreatRanges[FTKIND_ROY + 1][THREAT_LINE_COUNT] = {
    {13.5000f, 30.5400f, 45.8520f, 22.2900f, 63.5000f}, // Mario
    {21.7600f, 23.7400f, 37.6000f, 16.2200f, 53.4200f}, // Fox
    {32.0600f, 49.5000f, 74.3000f, 43.5600f, 96.4100f}, // Captain Falcon
    {22.4000f, 37.5200f, 48.1400f, 33.8400f, 71.1400f}, // Donkey Kong
    {15.4000f, 13.5200f, 43.5800f, 3.3800f, 53.7200f}, // Kirby
    {16.1600f, 13.6800f, 29.0800f, -0.5200f, 45.0800f}, // Bowser
    {14.3000f, 13.0200f, 42.0600f, -4.4600f, 59.2000f}, // Link
    {10.8000f, 14.3800f, 40.1400f, 3.9800f, 49.7400f}, // Sheik
    {16.7600f, 13.8000f, 39.0200f, -8.3100f, 61.3400f}, // Ness
    {18.2000f, -9.6000f, 50.8500f, -28.3000f, 69.5500f}, // Peach
    {16.8000f, 25.3250f, 35.0200f, 10.4500f, 53.9200f}, // Popo
    {16.8000f, 25.3250f, 35.0200f, 10.4500f, 53.9200f}, // Nana
    {21.6000f, 37.5700f, 61.3700f, 32.3700f, 80.5200f}, // Pikachu
    {11.3400f, 27.6100f, 63.3000f, 16.5550f, 75.7600f}, // Samus
    {18.9600f, 27.3500f, 58.0220f, 14.1020f, 77.2220f}, // Yoshi
    {12.4600f, -27.7100f, 50.2300f, -52.0100f, 74.5300f}, // Jigglypuff
    {23.8000f, 24.7000f, 50.3520f, 0.3000f, 80.3520f}, // Mewtwo
    {12.0600f, 0.3800f, 35.5800f, -22.0600f, 57.3400f}, // Luigi
    {24.6000f, 15.1500f, 48.4950f, -3.4500f, 67.9500f}, // Marth
    {15.4000f, -8.3240f, 48.4140f, -22.5740f, 63.6140f}, // Zelda
    {17.7600f, 14.2400f, 41.5200f, -4.9600f, 61.7000f}, // Young Link
    {13.5000f, 31.0680f, 45.8520f, 23.6680f, 64.0520f}, // Dr. Mario
    {15.8000f, 28.6300f, 44.8800f, 10.1800f, 69.5400f}, // Falco
    {20.6400f, 35.9900f, 58.4300f, 30.2100f, 78.6000f}, // Pichu
    {10.5000f, 28.0500f, 43.8600f, 16.5500f, 64.8640f}, // Mr. Game & Watch
    {18.9000f, 18.3100f, 41.0800f, 10.6000f, 48.1000f}, // Ganondorf
    {22.3300f, 19.8100f, 39.3850f, 6.6100f, 58.2100f}, // Roy
};
/* The OSD palette's Yellow, Blue, Cyan, Red and Magenta (OSD_PaletteColor),
 * premultiplied at THREAT_LINE_ALPHA as GFX_AddVtx expects. */
#define THREAT_LINE_ALPHA 230
#define THREAT_COLOR(rgb) {(u8)(((rgb) >> 16 & 255) * THREAT_LINE_ALPHA / 255),     (u8)(((rgb) >> 8 & 255) * THREAT_LINE_ALPHA / 255), (u8)(((rgb) & 255) * THREAT_LINE_ALPHA / 255), THREAT_LINE_ALPHA}
static const GXColor ThreatColors[THREAT_LINE_COUNT] = {
    THREAT_COLOR(0xFFF000), THREAT_COLOR(0x4691FF), THREAT_COLOR(0x00FFFF), THREAT_COLOR(0xFF4646), THREAT_COLOR(0xFF50FF),
};
/* The ray for the floor under a fighter in the air starts this far above its
 * feet, so a platform it's level with counts. */
#define THREAT_RAY_LIFT 1.f

/* Where one fighter's lines go. */
typedef struct ThreatAnchor {
    GOBJ *fighter;   /* Whose: another fighter in the slot starts over. */
    unsigned serial; /* The savestate restore serial it was placed under. */
    float x, y;      /* The lines' middle. */
    bool live;       /* x and y are placed. */
} ThreatAnchor;

static inline bool ThreatLines_Cast(int kind) { return kind >= 0 && kind <= FTKIND_ROY; }
/* Dead, asleep (a player who isn't in), or on the revival platform. */
static inline bool ThreatLines_Hidden(const FighterData *ft) {
    return ft->flags.dead || ft->state_id <= ASID_REBIRTHWAIT;
}
/* The floor under (x, y): the nearest one a ray from just above it straight
 * down to the bottom blast zone crosses. GrColl_RaycastGround (mpCheckFloor,
 * 0x8004F008) keeps the floor line crossed nearest the ray's start, platforms
 * and moving floors included. */
static inline bool ThreatLines_FloorUnder(float x, float y, float bottom, float *floor) {
    Vec3 pos, normal;
    int line, kind;
    if (!GrColl_RaycastGround(&pos, &line, &kind, &normal, -1, -1, -1, 0, x, y + THREAT_RAY_LIFT, x, bottom, 0))
        return false;
    *floor = pos.Y;
    return true;
}
/* Each frame: place a fighter's lines, and say whether they show. On the
 * ground they're at its feet. In the air they keep the x it left the ground
 * at and move to the floor under it, or stay where they were with none.
 * Starting in the air (after a revival, a savestate load, or turning the lines
 * on), they're placed where it is once there's a floor under it. It only reads
 * the fighter as it is, so running it twice in a frame, or while paused,
 * changes nothing. */
static inline bool ThreatLines_Track(ThreatAnchor *a, GOBJ *fighter, unsigned serial, float bottom) {
    FighterData *ft = fighter->userdata;
    if (a->fighter != fighter || a->serial != serial) a->live = false;
    a->fighter = fighter;
    a->serial = serial;
    if (!ThreatLines_Cast(ft->kind) || ThreatLines_Hidden(ft)) return a->live = false;
    float x = ft->phys.pos.X, y = ft->phys.pos.Y, floor;
    if (!ft->phys.air_state) {
        a->x = x;
        a->y = y;
        return a->live = true;
    }
    if (ThreatLines_FloorUnder(x, y, bottom, &floor)) {
        if (!a->live) a->x = x;
        a->y = floor;
        a->live = true;
    }
    return a->live;
}
static inline void ThreatLines_Clear(ThreatAnchor *a) {
    a->fighter = 0;
    a->live = false;
}
static inline float ThreatLines_Size(float distance) { return distance < 0 ? -distance : distance; }
/* The lines longest first, a tie in ThreatLine's order, so each shorter line
 * draws over the longer ones. */
static inline void ThreatLines_Order(int kind, u8 order[THREAT_LINE_COUNT]) {
    const float *ranges = ThreatRanges[kind];
    for (int i = 0; i < THREAT_LINE_COUNT; ++i) {
        int j = i;
        for (; j > 0 && ThreatLines_Size(ranges[order[j - 1]]) < ThreatLines_Size(ranges[i]); --j)
            order[j] = order[j - 1];
        order[j] = i;
    }
}
#define THREAT_LINE_WIDTH 18 /* 3 pixels, in sixths. */
#define THREAT_TICK 3.f      /* How far each line's ends rise above it. */
#define THREAT_VERTICES (THREAT_LINE_COUNT * 6) /* One GX_LINES batch per fighter. */
/* A placed fighter's lines, as THREAT_VERTICES GX_LINES vertices to
 * vertex(x, y, color): the lines from the longest, then each line's two end
 * ticks in the same order, so a tick shows over every line. */
static inline void ThreatLines_Emit(const ThreatAnchor *a, int kind, void (*vertex)(float x, float y, GXColor color)) {
    const float *ranges = ThreatRanges[kind];
    u8 order[THREAT_LINE_COUNT];
    ThreatLines_Order(kind, order);
    for (int i = 0; i < THREAT_LINE_COUNT; ++i) {
        float d = ThreatLines_Size(ranges[order[i]]);
        vertex(a->x - d, a->y, ThreatColors[order[i]]);
        vertex(a->x + d, a->y, ThreatColors[order[i]]);
    }
    for (int i = 0; i < THREAT_LINE_COUNT; ++i) {
        float d = ThreatLines_Size(ranges[order[i]]);
        for (int side = -1; side <= 1; side += 2) {
            vertex(a->x + side * d, a->y, ThreatColors[order[i]]);
            vertex(a->x + side * d, a->y + THREAT_TICK, ThreatColors[order[i]]);
        }
    }
}

#endif
