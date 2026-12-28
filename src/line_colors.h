#ifndef TM_LINE_COLORS_H
#define TM_LINE_COLORS_H
/* The line colors by themselves, for a module that draws in one without
 * laser_lines.h's floors (Edgeguard Training). */
#include "events.h"

/* The line colors: the OSD palette's (osd_style.c) White to Lavender,
 * TM_COLOR_WHITE + the index, and each one's RGB. Black was Purple until T13. */
static const u8 LineColors[TM_TARGETS_COLOR_COUNT][3] = {
    {255, 255, 255}, {255, 70, 70}, {141, 255, 110}, {70, 145, 255}, {255, 240, 0}, {0, 255, 255},
    {255, 80, 255}, {255, 150, 40}, {255, 140, 200}, {0, 0, 0}, {0, 180, 160}, {200, 255, 50},
    {160, 160, 160}, {120, 200, 255}, {200, 160, 255},
};

/* Line color `value` as it is, opaque: Recovery Sweetspots' air dodge line, unless it's Auto. */
static inline GXColor SolidLineColor(int value) {
    return (GXColor){LineColors[value][0], LineColors[value][1], LineColors[value][2], 255};
}

#endif
