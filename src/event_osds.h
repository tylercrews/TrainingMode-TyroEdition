#ifndef TM_EVENT_OSDS_H
#define TM_EVENT_OSDS_H
/* An event's own OSDs, laid out like the regular ones: a name, a short value in
 * its timing color, and a note under it, side by side in the middle of the
 * screen. Over them are up to two lines about the setup. Keep a value to a few
 * characters and a note to a few words: anything longer belongs in the doc.
 *
 * Call EventOSDs_Create once from Event_Init, then EventOSDs_Header and
 * EventOSD_Set every frame, or EventOSDs_Hide(1) while paused. An OSD with
 * nothing to say yet is "-" (EventOSD_Clear). */
#include "events.h"
#include "osd_timing.h"

#define EVENT_OSDS_MOST 6
#define EVENT_OSDS_HEADER_Y 34
#define EVENT_OSDS_Y 88
#define EVENT_OSDS_SPACING 145
enum { EVENT_OSD_NAME, EVENT_OSD_VALUE, EVENT_OSD_NOTE, EVENT_OSD_LINES };

/* osd_style.c's timing colors, which only eventMenu.dat has: cyan is the best
 * there is, then green, then yellow, and red didn't work. */
static const GXColor OSD_Cyan = {0, 255, 255, 255}, OSD_Green = {141, 255, 110, 255}, OSD_Yellow = {255, 240, 0, 255},
                     OSD_Red = {255, 162, 186, 255}, OSD_White = {255, 255, 255, 255};
/* For something that worked, `late` frames after the first that could: cyan,
 * green, then yellow however late it was. Red is only for what didn't work. */
static inline const GXColor *OSD_MadeColor(int late) {
    return late <= 0 ? &OSD_Cyan : late == 1 ? &OSD_Green : &OSD_Yellow;
}

static struct {
    Text *header, *osd[EVENT_OSDS_MOST];
    int count;
} event_osds;

static Text *EventOSDs_Text(int canvas, float x, float y) {
    Text *text = Text_CreateText(2, canvas);
    if (!text) return 0;
    text->kerning = text->align = 1;
    text->trans = (Vec3){x, y, 0};
    text->viewport_scale.X = text->viewport_scale.Y = 1;
    text->scale.X = text->scale.Y = .45f;
    text->hidden = 1;
    return text;
}
static void EventOSDs_Create(int count) {
    int canvas = Text_CreateCanvas(2, 0, 0, 0, 0, GXLINK_HUD, 81, 19);
    event_osds.count = count;
    Text *header = event_osds.header = EventOSDs_Text(canvas, 320, EVENT_OSDS_HEADER_Y);
    for (int i = 0; header && i < 2; ++i) Text_AddSubtext(header, 0, i * 20, "");
    for (int i = 0; i < count; ++i) {
        Text *text = event_osds.osd[i] = EventOSDs_Text(canvas, 320 + EVENT_OSDS_SPACING * (i - (count - 1) * .5f), EVENT_OSDS_Y);
        for (int line = 0; text && line < EVENT_OSD_LINES; ++line) Text_AddSubtext(text, 0, line * 22, "");
    }
}
static void EventOSDs_Hide(int hidden) {
    if (event_osds.header) event_osds.header->hidden = hidden;
    for (int i = 0; i < event_osds.count; ++i)
        if (event_osds.osd[i]) event_osds.osd[i]->hidden = hidden;
}
static void EventOSDs_Header(const char *first, const char *second) {
    if (!event_osds.header) return;
    Text_SetText(event_osds.header, 0, "%s", first);
    Text_SetText(event_osds.header, 1, "%s", second);
}
static void EventOSD_Set(int i, const char *name, const GXColor *color, const char *value, const char *note) {
    Text *text = event_osds.osd[i];
    if (!text) return;
    Text_SetText(text, EVENT_OSD_NAME, "%s", name);
    Text_SetText(text, EVENT_OSD_VALUE, "%s", value);
    Text_SetText(text, EVENT_OSD_NOTE, "%s", note);
    Text_SetColor(text, EVENT_OSD_VALUE, (GXColor *)color);
}
static inline void EventOSD_Clear(int i, const char *name) { EventOSD_Set(i, name, &OSD_White, "-", ""); }

#endif
