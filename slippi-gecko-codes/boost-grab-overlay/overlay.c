/* Standalone Slippi NTSC 1.02 Boost Grab Overlay. No Training Mode exports or heap use. */
#include "../../MexTK/mex.h"
#include "../../src/boost_grab.h"

/* Four ports, two fighters each. Slippi rolls back up to 7 frames, and a frame
 * needs the one before it, so 16 kept frames cover it. */
enum { HISTORY = 16, SLOTS = 8 };
typedef struct Sample {
    GOBJ *object;
    unsigned tick;
    u16 spawn;
    BoostGrab boost;
} Sample;
typedef char sample_size[(sizeof(Sample) == 16) ? 1 : -1];
static Sample history[SLOTS][HISTORY];

/* This counter is maintained by Slippi Recording, including offline VS.
 * Its containing data region is restored during online rollback. */
static unsigned tick(void) {
    unsigned result;
    __asm__("lwz %0,-0x49ac(13)" : "=r"(result));
    return result;
}
static unsigned slot(FighterData *ft) { return (unsigned)(u8)ft->ply * 2 + !!ft->flags.ms; }

void gecko_tick(GOBJ *obj) {
    if (!obj || !obj->userdata) return;
    FighterData *ft = obj->userdata;
    unsigned index = slot(ft), now = tick();
    if (index >= SLOTS) return;
    /* Always from the frame before, even when a rollback simulates a frame
     * already in the ring again. Never from a discarded future. */
    Sample *before = &history[index][(now - 1) % HISTORY];
    Sample next = {.object = obj, .tick = now, .spawn = (u16)ft->spawn_num};
    if (!ft->flags.dead && !ft->flags.sleep) {
        if (now != (unsigned)-123 && before->object == obj && before->spawn == next.spawn &&
            before->tick == now - 1) next.boost = before->boost;
        BoostGrab_Step(&next.boost, ft, BoostGrab_Pad(ft));
    }
    history[index][now % HISTORY] = next;
}

extern void native_draw(GOBJ *, int);
void gecko_draw(GOBJ *obj, int pass) {
    FighterData *ft = obj->userdata;
    Sample *sample = 0;
    if (ft && slot(ft) < SLOTS && !ft->flags.dead && !ft->flags.sleep) {
        sample = &history[slot(ft)][tick() % HISTORY];
        if (sample->object != obj || sample->tick != tick() || sample->spawn != (u16)ft->spawn_num) sample = 0;
    }
    if (!sample || !sample->boost.color) { native_draw(obj, pass); return; }
    /* Same composition as Training Mode: replace the selected tint for this
     * draw only, then restore all three native color structures. */
    ColorOverlay saved[3];
    __builtin_memcpy(saved, ft->color, sizeof(saved));
    unsigned selected = ft->color[0].colanim ? 0 : 1;
    for (unsigned i = 0; i < 3; ++i) ft->color[i].color_enable = 0;
    ft->color[selected].hex = BoostGrab_Tint(&sample->boost);
    ft->color[selected].color_enable = 1;
    native_draw(obj, pass);
    __builtin_memcpy(ft->color, saved, sizeof(saved));
}

/* Freestanding GCC may emit these for structure copies. */
void memcpy(void *to, const void *from, int size) {
    unsigned char *d = to; const unsigned char *s = from;
    while (size--) *d++ = *s++;
}
void memset(void *to, int value, int size) {
    unsigned char *d = to;
    while (size--) *d++ = value;
}
