/* Standalone Slippi NTSC 1.02 Run Turnaround. No Training Mode exports or heap use. */
#include "../../MexTK/mex.h"
#include "../../src/action_cues.h"

/* Where each fighter's pulse is: the frame it started on, and the last one drawn. It's only for the draw, so a
 * rollback can't do more than move the pulse. Four ports, two fighters each. */
enum { SLOTS = 8, SKIPPED = 8 };
typedef struct Turn {
    GOBJ *object; /* 0 when it isn't turning around. */
    int start, last;
} Turn;
static Turn turns[SLOTS];

/* Slippi Recording's frame counter, which stops while the game is paused. */
static int tick(void) {
    int result;
    __asm__("lwz %0,-0x49ac(13)" : "=r"(result));
    return result;
}

extern void native_draw(GOBJ *, int);
void gecko_draw(GOBJ *obj, int pass) {
    FighterData *ft = obj->userdata;
    unsigned slot = ft ? (unsigned)(u8)ft->ply * 2 + !!ft->flags.ms : SLOTS;
    if (slot >= SLOTS) { native_draw(obj, pass); return; }
    Turn *turn = &turns[slot];
    if (ft->state_id != ASID_TURNRUN || ft->flags.dead || ft->flags.sleep) {
        turn->object = 0;
        native_draw(obj, pass);
        return;
    }
    int now = tick();
    if (turn->object != obj || now < turn->last || now > turn->last + SKIPPED) {
        turn->object = obj;
        turn->start = now;
    }
    turn->last = now;
    /* Training Mode's red pulse and composition: replace the selected tint for
     * this draw only, then restore all three native color structures. */
    static const uint8_t pulse[TM_CUE_PULSE_FRAMES] = TM_CUE_RED_PULSE;
    static const GXColor red = TM_CUE_RED_COLOR;
    ColorOverlay saved[3];
    __builtin_memcpy(saved, ft->color, sizeof(saved));
    unsigned selected = ft->color[0].colanim ? 0 : 1;
    for (unsigned i = 0; i < 3; ++i) ft->color[i].color_enable = 0;
    ft->color[selected].hex = red;
    ft->color[selected].hex.a = pulse[(now - turn->start) % TM_CUE_PULSE_FRAMES];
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
