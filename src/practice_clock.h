#ifndef TM_PRACTICE_CLOCK_H
#define TM_PRACTICE_CLOCK_H
/* Practice clock: how long you've practiced since the event started, in the
 * bottom left corner (Techchase, Ledgegrab Speedrun). It adds up real time on
 * the console's time base, which runs at a quarter of the bus clock whatever
 * the game speed, so slow motion still counts real seconds. The pause menu
 * doesn't count, and hides it. Keep it in a static: an event that loads a
 * savestate for each reset would rewind it in the userdata, as it rewinds the
 * match timer. */
#include "events.h"

typedef struct PracticeClock {
    Text *text;
    unsigned seconds, ticks; // Whole seconds, and the time base ticks toward the next.
    int tick;                // The time base at the last frame.
    unsigned shown;          // The seconds on screen, so a frame only rewrites a new second.
} PracticeClock;

/* `delta` is the ticks since the last frame; whole seconds go to `seconds` and
 * the rest stays in `ticks`. */
static void PracticeClock_Add(PracticeClock *clock, unsigned delta, unsigned ticks_per_second) {
    if (!ticks_per_second) return;
    clock->seconds += delta / ticks_per_second;
    clock->ticks += delta % ticks_per_second;
    if (clock->ticks >= ticks_per_second) {
        clock->ticks -= ticks_per_second;
        ++clock->seconds;
    }
}

/* From `seconds` and `ticks`, for an event that carries them through a restart;
 * the restart's own loading doesn't count. Low Laser Puff Practice's clock:
 * Eggs-ercise's Bottom Left counter spot and size. Full-size digits sit 4 to 22
 * into their 32 tall line, so at 433 they end 25 above the bottom edge, the
 * corner counters' margin. */
static void PracticeClock_Start(PracticeClock *clock, int canvas, unsigned seconds, unsigned ticks) {
    clock->seconds = seconds;
    clock->ticks = ticks;
    clock->tick = OSGetTick();
    clock->shown = -1;
    Text *text = clock->text = Text_CreateText(2, canvas);
    if (!text) return;
    GXColor white = {255, 255, 255, 255};
    text->kerning = 1;
    text->trans = (Vec3){50, 433, 0};
    text->viewport_scale.X = text->viewport_scale.Y = 1;
    Text_AddSubtext(text, 0, 0, "00:00");
    Text_SetColor(text, 0, &white);
}

/* `now` is this frame's time base tick. A paused frame only moves the mark.
 * Unsigned, so the time base wrapping around still gives the right difference. */
static void PracticeClock_Advance(PracticeClock *clock, int now, bool paused) {
    if (!paused) PracticeClock_Add(clock, (unsigned)now - (unsigned)clock->tick, os_info->bus_clock / 4);
    clock->tick = now;
}

// `MM:SS`, then `H:MM:SS` from an hour on.
static void PracticeClock_Show(PracticeClock *clock, bool paused) {
    Text *text = clock->text;
    if (!text) return;
    text->hidden = paused;
    unsigned s = clock->seconds;
    if (s == clock->shown) return;
    clock->shown = s;
    if (s < 3600) Text_SetText(text, 0, "%02d:%02d", s / 60, s % 60);
    else Text_SetText(text, 0, "%d:%02d:%02d", s / 3600, s / 60 % 60, s % 60);
}

// Once a frame, from Event_Update.
static void PracticeClock_Update(PracticeClock *clock, bool paused) {
    PracticeClock_Advance(clock, OSGetTick(), paused);
    PracticeClock_Show(clock, paused);
}

#endif
