#ifndef TM_OSD_TIMING_H
#define TM_OSD_TIMING_H
/* The two ways an OSD's frame count is colored, for events that color their
 * own OSDs. Both are cyan on the earliest frame the game allows:
 *
 *                        cyan   green   yellow   red
 *     1f per color       1f     2f      3f       4f on
 *     More forgiving     1f     2-3f    4-6f     7f on
 *
 * 1f per color is the normal one, and the global OSDs' (OSD_TimingColorFor in
 * osd_style.c). More forgiving is for timings that are hard to get right every
 * time, so getting close still looks good. */
typedef enum OSDTimingScheme { OSD_1F_PER_COLOR, OSD_MORE_FORGIVING } OSDTimingScheme;
typedef enum OSDTimingRank { OSD_RANK_CYAN, OSD_RANK_GREEN, OSD_RANK_YELLOW, OSD_RANK_RED } OSDTimingRank;

/* The color for acting `late` frames after the earliest (0 for 1f, or sooner). */
static inline OSDTimingRank OSD_TimingRank(OSDTimingScheme scheme, int late) {
    int green = scheme == OSD_MORE_FORGIVING ? 2 : 1, yellow = scheme == OSD_MORE_FORGIVING ? 5 : 2;
    return late <= 0 ? OSD_RANK_CYAN : late <= green ? OSD_RANK_GREEN :
        late <= yellow ? OSD_RANK_YELLOW : OSD_RANK_RED;
}
#endif
