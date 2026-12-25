#ifndef TM_BOOST_GRAB_H
#define TM_BOOST_GRAB_H
/* Boost Grab Overlay (T14): flashes a fighter by how its boost grab went.
 * Shared by Training Mode's global setting (TM_FLAG_BOOST_GRAB, Cue_Think and
 * Cue_Draw in action_cues_game.c) and its Slippi Gecko code
 * (slippi-gecko-codes/boost-grab-overlay). Include mex.h first.
 *
 * Dash attack's start sets the window timer at 0x2340 to PlCo 0x68, 3
 * (8008B584), after that frame's check. Each unfrozen frame after it, its IASA
 * (800D8AE0) boost grabs, entering CatchDash, if shield is held (the LR bit,
 * which L, R, a light press and Z all set) and the timer isn't 0, or else
 * counts it down. So the timer left at the end of the frame before says which
 * frame the boost grab was on: 3 is 1f, 2 is 2f and 1 is 3f, the best.
 *
 * Too late is a fresh shield press in a dash attack with the timer at 0. Too
 * early never becomes a dash attack: shield and A on the same frame of a dash
 * or run (800D8A38), or A within PlCo 0x68 frames of shielding out of one
 * (800D8B9C, GuardOn's IASA), is a plain dash grab, so that grab flashes. Z is
 * a dash grab all by itself, so a Z grab is only early if the A button goes
 * down too, with it or up to 3 frames after it. */
#include "action_cues.h"

enum { BOOST_NONE, BOOST_MISSED, BOOST_1F, BOOST_2F, BOOST_3F, BOOST_COLORS };
enum { BOOST_UNSEEN, BOOST_ELSEWHERE, BOOST_DASH_ATTACK, BOOST_DASH_GRAB };
#define BOOST_WINDOW 3
#define BOOST_PAD_LR 0x80000000u
#define BOOST_PAD_A 0x100u
#define BOOST_PAD_Z 0x10u

/* Last frame's state, all 0 for a fighter not seen yet. */
typedef struct BoostGrab {
    uint8_t place, timer; /* Where it was, and dash attack's window timer. */
    uint8_t color, phase; /* What flashes, and its place in the pulse. */
    uint8_t early;        /* Frames left for an A press to make a Z grab early. */
    uint8_t a;            /* The A button itself was held; Z sets the game's A bit too. */
} BoostGrab;

static int BoostGrab_Place(const FighterData *ft) {
    /* Kirby's dash attack is his own state, 352 once it slides off an edge. */
    if (ft->state_id == ASID_ATTACKDASH ||
        (ft->kind == FTKIND_KIRBY && (ft->state_id == 351 || ft->state_id == 352))) return BOOST_DASH_ATTACK;
    return ft->state_id == ASID_CATCHDASH ? BOOST_DASH_GRAB : BOOST_ELSEWHERE;
}
/* The buttons on the fighter's own controller, which its inputs came from. The
 * second Ice Climber copies the first late, so the controller says nothing. */
static unsigned BoostGrab_Pad(const FighterData *ft) {
    unsigned port = (u8)ft->pad_index;
    return port < 4 && !ft->flags.ms ? stc_engine_pads->pad[port].held : 0;
}
/* Once per simulated frame, after the fighter's interrupts have run. */
static void BoostGrab_Step(BoostGrab *b, const FighterData *ft, unsigned pad) {
    BoostGrab was = *b;
    int frozen = ft->flags.hitlag || ft->flags.freeze;
    int a = !!(pad & BOOST_PAD_A);
    b->place = BoostGrab_Place(ft);
    b->timer = 0;
    b->a = a;
    if (b->place != was.place) { b->color = BOOST_NONE; b->early = 0; }
    if (b->place == BOOST_DASH_ATTACK) {
        unsigned timer = ft->state_var.state_var1;
        b->timer = timer <= BOOST_WINDOW ? timer : 0;
        /* A press during the hit's freeze counts too, though the game drops it. */
        if (!timer && ((unsigned)ft->input.down & BOOST_PAD_LR) && !ft->phys.air_state) b->color = BOOST_MISSED;
    } else if (b->place == BOOST_DASH_GRAB) {
        if (was.place == BOOST_DASH_ATTACK) {
            if (was.timer) b->color = BOOST_1F + BOOST_WINDOW - was.timer;
        } else if (was.place == BOOST_ELSEWHERE) {
            if ((unsigned)ft->input.held & BOOST_PAD_Z) b->early = BOOST_WINDOW + 1;
            else b->color = BOOST_MISSED;
        }
        if (b->early && a && !was.a) { b->color = BOOST_MISSED; b->early = 0; }
        if (b->early && !frozen) b->early--;
    }
    if (b->color != was.color || b->place != was.place) b->phase = 0;
    else if (!frozen) b->phase = (b->phase + 1) % TM_CUE_PULSE_FRAMES;
}
/* The tint: Run Turnaround's red pulse, in the result's color. */
static GXColor BoostGrab_Tint(const BoostGrab *b) {
    static const GXColor colors[BOOST_COLORS] = {
        {0,0,0,0}, TM_CUE_RED_COLOR, TM_CUE_YELLOW_COLOR, TM_CUE_GREEN_COLOR, {0,255,255,220},
    };
    static const uint8_t pulse[TM_CUE_PULSE_FRAMES] = TM_CUE_RED_PULSE;
    GXColor color = colors[b->color < BOOST_COLORS ? b->color : BOOST_NONE];
    color.a = pulse[b->phase % TM_CUE_PULSE_FRAMES];
    return color;
}
#endif
