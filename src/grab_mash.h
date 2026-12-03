#ifndef TM_GRAB_MASH_H
#define TM_GRAB_MASH_H

#include "events.h"

/* CPU Mashing: how fast a held CPU mashes. 2v1 Grab Punish's enemy and
 * Grabs-ercise's Hit mode CPU mash the same way, from the same saved value
 * (TM_SETTING_GRAB_PUNISH's TM_GP_MASH). The game takes each input in
 * ftCommon_GrabMash (Fighter_CheckGrabBreakout, 8007DC08): 6 frames off the
 * grab timer for a fresh press of A, B, X or Y, and 6 more when the stick moves
 * into a new direction (past half tilt, either axis, at most once a frame), on
 * top of the 1 a frame that CapturePulled and CaptureWait take (800DB8A4,
 * 800DB908). Each setting is a number of mash inputs a second, so the timer
 * drops 1 + inputs a second / 10 a frame:
 *              inputs/s  a frame
 *   No Mash         0       1   nothing but the frame
 *   Light          10       2   a button every 6 frames
 *   Medium         20       3   a button every 3 frames (Grab Punish's default)
 *   Heavy          30       4   a button and a new stick direction, each
 *                               every 4 frames
 *   Extreme        40       5   a button and a new stick direction, each
 *                               every 3 frames
 *   Inhuman        50       6   a button every 2 frames and a new stick
 *                               direction every 3
 * The rates come from the event author's own mash practice (T10): 20 a second
 * comes easily, 25 is about average, 35 is a really solid stretch, and 40 was
 * the peak, reached only after practicing for a while. So Extreme is about the
 * best a practiced human does, and Inhuman is just past it. The game would
 * count up to 120 a second (a new button and stick direction every frame,
 * which Grab Punish's Inhuman used to be), but no one mashes that fast. Before
 * T10 the fourth setting was Very Heavy at 60 a second; Extreme keeps its saved
 * value, and Inhuman keeps Inhuman's.
 *
 * Which release it mashes out into. The stick only goes left and right, so
 * with A and B the grab ends in the ground release (CaptureCut). The air
 * release (CaptureJump, 800DC070) takes an X or Y press while CaptureWait's
 * frame count is under PlCo 0x3AC (16) (800DC014, its interrupt check), or the
 * stick up at least PlCo 0x70 (0.6625) on the frame the timer runs out
 * (800DC044). So for the air release every A becomes X and every B Y: the game
 * counts them the same, so the hold doesn't change, and even Light presses
 * every 6 frames, so a press always lands in those 16 frames, however long the
 * pull before CaptureWait. No Mash presses nothing, so it holds the stick up
 * (GrabMash_StickUpToRelease). Grab Punish's Mash Out Release picks which;
 * Grabs-ercise's CPU always takes the ground release. */

// Saved by position: Extreme took Very Heavy's value and Inhuman kept its own.
enum grab_mash { MASH_NONE, MASH_LIGHT, MASH_MEDIUM, MASH_HEAVY, MASH_EXTREME, MASH_INHUMAN, MASH_COUNT };
static const char *GrabMash_Text[MASH_COUNT] = {
    "No Mash", "Light Mash", "Medium Mash", "Heavy Mash", "Extreme Mash", "Inhuman Mash",
};
// Frames taken off the grab timer a frame by each setting, on average:
// 1 + inputs a second / 10, for 0, 10, 20, 30, 40 and 50 inputs a second.
static const int GrabMash_Rate[MASH_COUNT] = { 1, 2, 3, 4, 5, 6 };
typedef char grab_mash_choices[(int)MASH_COUNT == TM_GP_MASH_COUNT ? 1 : -1];

/* A grab sets the held player's timer as it connects (800DA944): 30 + 1.6 x
 * percent + 8 x (9 - handicap) + 15 x (3 - placing), with handicap 9 when it's
 * off and placing 0 for first. Taking the placing and handicap terms back out
 * holds every grab as if the match were tied with handicap off, 75 + 1.6 x
 * percent frames without mashing, which is what each setting's breakout times
 * are worked out from. Once a hold, on its first frame. */
static inline void GrabMash_EvenHold(FighterData *held, int ply) {
    ftCommonData *common = *stc_ftcommon;
    held->grab.grab_timer += common->grab_placing_mult * Fighter_GetCurrentPlacing(ply)
        - common->grab_mash_per_handicap * (common->grab_max_handicap - Fighter_GetHandicap(ply));
}

/* The CPU's inputs this frame for a setting; frame counts from the grab. They
 * go on top of zeroed CPU inputs. With air, its buttons are X and Y instead of
 * A and B, for the air release (see the top of this file). */
static inline void GrabMash_Inputs(FighterData *cpu, int mash, int frame, int air) {
    int a = air ? PAD_BUTTON_X : PAD_BUTTON_A, b = air ? PAD_BUTTON_Y : PAD_BUTTON_B;
    switch (mash) {
        case MASH_LIGHT:
            if (frame % 6 < 3) cpu->cpu.held = a;
            break;
        case MASH_MEDIUM:
            if (frame % 3 == 0) cpu->cpu.held = a;
            break;
        case MASH_HEAVY:
            if (frame % 4 < 2) cpu->cpu.held = frame / 4 % 2 ? b : a;
            cpu->cpu.lstickX = (frame + 2) / 4 % 2 ? 127 : -127;
            break;
        case MASH_EXTREME:
            // A (or X) on frames 0, 3, 6..., the stick flipping on 2, 5, 8...
            if (frame % 3 == 0) cpu->cpu.held = a;
            cpu->cpu.lstickX = (frame + 1) / 3 % 2 ? 127 : -127;
            break;
        case MASH_INHUMAN:
            // A (or X) on even frames, the stick flipping on 1, 4, 7...
            if (frame % 2 == 0) cpu->cpu.held = a;
            cpu->cpu.lstickX = (frame + 2) / 3 % 2 ? 127 : -127;
            break;
    }
}

/* The stick up for the air release, on the frame the grab runs out anyway.
 * CaptureWait's animation callback (s_link 1) reads the stick of the last input
 * proc as it takes the frame's 1 off the timer and lets go at 0, and a stick
 * newly up is also a new direction, 6 more off the timer: a frame early, it
 * would end the hold early. So it goes up only once this frame's think (before
 * the input proc) sees a timer the next frame's 1 empties. Called after
 * GrabMash_Inputs, and harmless with any setting: the hold ends next frame
 * whatever the stick does. */
static inline void GrabMash_StickUpToRelease(FighterData *cpu) {
    ftCommonData *common = *stc_ftcommon;
    if (cpu->grab.grab_timer <= common->grab_mash_per_frame) cpu->cpu.lstickY = 127;
}

#endif
