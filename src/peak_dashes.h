#ifndef TM_PEAK_DASHES_H
#define TM_PEAK_DASHES_H
/* Lines in the air are broken up (T11), so they read apart from Threat Range
 * Lines, which are solid on the floors: Hop Peak Lines are dashed, the short
 * hop's short and close together and the full hop's long and far apart, and
 * Double Jump Height's line is densely dotted. (The events' lowest laser
 * and missile lines are dash-dotted, by laser_lines.h's LowDashDots.) Lines
 * across the stage put each dash (or group of them) at a multiple of its
 * pattern's every in x, cut to the line (PeakDashes), so the dashes line up
 * from floor to floor and stay put as the camera moves; lines that stop short
 * are fitted to their ends instead (PeakFit, below). Shared
 * by src/laser_lines.h, src/jump_lines.h and the Whole Cast Hop Peak Lines
 * Gecko code; the Hop Peak Lines codes (hop-peak-lines.inc) and the Double
 * Jump Height code (double-jump-height.inc) do the same in assembly. It includes nothing, since the Gecko code is freestanding. */
typedef struct PeakPattern {
    float dash, every; /* Each dash's length, and how far apart they (or their groups) start. */
    int group;         /* How many dashes from each multiple of every, */
    float apart;       /* and how far apart those start. */
} PeakPattern;
#define PEAK_SH_DASH 3.f
#define PEAK_SH_EVERY 5.f
#define PEAK_FH_DASH 6.f
#define PEAK_FH_EVERY 12.f
#define PEAK_DOT .5f
#define PEAK_DOT_EVERY 1.5f
static const PeakPattern PeakShortHop = {PEAK_SH_DASH, PEAK_SH_EVERY, 1, 0};
static const PeakPattern PeakFullHop = {PEAK_FH_DASH, PEAK_FH_EVERY, 1, 0};
/* The jumps in the air's dots, by which jump it is: the first (everyone's
 * double jump) densely dotted, and Kirby's and Jigglypuff's next four sparser,
 * in groups of 2 to 5 dots PEAK_DOT_EVERY apart, every 6, 10, 15 and 20, so
 * the gap after each group is about twice its width, as a lone dot's is. Every
 * line of them is fitted to its ends (PeakFit, below); the Double Jump Height
 * and Hop Peak Lines Gecko codes fit them the same way in assembly. */
#define PEAK_JUMPS 5
static const PeakPattern PeakDots[PEAK_JUMPS] = {
    {PEAK_DOT, PEAK_DOT_EVERY, 1, 0},
    {PEAK_DOT, 6.f, 2, PEAK_DOT_EVERY},
    {PEAK_DOT, 10.f, 3, PEAK_DOT_EVERY},
    {PEAK_DOT, 15.f, 4, PEAK_DOT_EVERY},
    {PEAK_DOT, 20.f, 5, PEAK_DOT_EVERY},
};

/* One dash `dash` long from x, cut to the line from left to right at y: its
 * two ends to vertex(x, y, rgba) if there is one, left first. Returns how many
 * vertices. */
static inline int PeakDash(float x, float dash, float left, float right, float y, unsigned rgba,
                           void (*vertex)(float x, float y, unsigned rgba)) {
    float s = x < left ? left : x, e = x + dash > right ? right : x + dash;
    if (s >= e) return 0;
    if (vertex) {
        vertex(s, y, rgba);
        vertex(e, y, rgba);
    }
    return 2;
}
/* The dashes of the line from left to right at y, in pattern p, each one's two
 * ends to vertex(x, y, rgba) if there is one, left first. Returns how many
 * vertices. A group ends before the next one starts, so none from before the
 * multiple at or before left reach the line. Lone dashes, nearly every line's,
 * get a loop of their own, without a group's counting. */
static inline int PeakDashes(float left, float right, float y, const PeakPattern *p, unsigned rgba,
                             void (*vertex)(float x, float y, unsigned rgba)) {
    const float dash = p->dash, every = p->every, apart = p->apart;
    const int group = p->group;
    int k = (int)(left / every), count = 0;
    if (k * every > left) --k; /* The multiple at or before left. */
    if (group == 1) {
        for (float x = k * every; x < right; x += every) count += PeakDash(x, dash, left, right, y, rgba, vertex);
    } else {
        for (float x = k * every; x < right; x += every) {
            float d = x;
            for (int i = 0; i < group; ++i, d += apart) count += PeakDash(d, dash, left, right, y, rgba, vertex);
        }
    }
    return count;
}

/* Lines with ends that matter (T12: the Hop Peak Lines, the lowest laser's and
 * the double jumps') are fitted instead, so a dash (or a group) starts at the
 * line's start and one ends at its end, marking both whatever its length. The
 * dashes keep their length and a group its dots' spacing; the gaps between them
 * stretch or shrink from the pattern's by at most half of every, shared out
 * over the line, but never to under half the pattern's gap (there's one fewer
 * then), so they never run together. Returns how many gaps there are (the
 * dashes or groups are one more), each one's start space after the last's in
 * *space. With none, the one dash, or group, is stretched over the whole line
 * (PeakFitted). */
static inline int PeakFit(float total, const PeakPattern *p, float *space) {
    float unit = p->dash + (p->group - 1) * p->apart, gap = p->every - unit;
    int gaps = total > unit ? (int)((total - unit) / p->every + .5f) : 0;
    if (gaps > 0 && (total - unit) / gaps - unit < gap * .5f) --gaps;
    *space = gaps > 0 ? (total - unit) / gaps : 0;
    return gaps;
}
/* A lone dash or group's stretch over a whole line `total` long (PeakFit gave
 * no gaps): a dash as long as the line, or the group's dots spread from one
 * end to the other. Into *dash and *apart. */
static inline void PeakStretch(float total, const PeakPattern *p, float *dash, float *apart) {
    *dash = p->dash;
    *apart = p->apart;
    if (p->group < 2 || total <= p->dash) *dash = total;
    else *apart = (total - p->dash) / (p->group - 1);
}
/* The line from left to right at y in pattern p, fitted (PeakFit's gaps and
 * space): each dash or group from left, space after the last, each dash cut at
 * right. Vertices as PeakDashes gives them. */
static inline int PeakFitted(float left, float right, float y, const PeakPattern *p, int gaps, float space,
                             unsigned rgba, void (*vertex)(float x, float y, unsigned rgba)) {
    float dash = p->dash, apart = p->apart, s = left;
    int group = p->group, count = 0;
    if (!gaps) {
        PeakStretch(right - left, p, &dash, &apart);
        if (dash >= right - left) group = 1;
    }
    for (int d = 0; d <= gaps; ++d, s += space) {
        float x = s;
        for (int i = 0; i < group; ++i, x += apart) count += PeakDash(x, dash, left, right, y, rgba, vertex);
    }
    return count;
}

#endif
