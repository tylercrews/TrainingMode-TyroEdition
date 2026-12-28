#ifndef TM_PRACTICE_SPEED_H
#define TM_PRACTICE_SPEED_H
/* A Game Speed row like Techchase's, for events with a timing to learn. The
 * event has PRACTICE_SPEED_OPTION in its menu, and calls PracticeSpeed_Init
 * from Event_Init, PracticeSpeed_Update from Event_Update (which runs in the
 * pause menu too, at full speed) until it ends or restarts the match, then
 * PracticeSpeed_Stop. Like Techchase's it isn't saved, but PracticeSpeed_Carry
 * before Change Characters/Stage's restart keeps it. */
#include "events.h"

#define PRACTICE_SPEED_TAG 0x53706564 /* "Sped" */
static float PracticeSpeeds[] = {1.f, 5.f / 6.f, 2.f / 3.f, 1.f / 2.f, 1.f / 4.f};
static const char *PracticeSpeed_Names[] = {"1", "5/6", "2/3", "1/2", "1/4"};
#define PRACTICE_SPEED_OPTION { \
        .kind = OPTKIND_STRING, \
        .name = "Game Speed", \
        .value_num = countof(PracticeSpeeds), \
        .values = PracticeSpeed_Names, \
        .desc = {"Slow the game down while you learn the timing."}, \
    }

static void PracticeSpeed_Update(const EventOption *option) {
    HSD_SetSpeedEasy(Pause_CheckStatus(1) == 2 ? 1.f : PracticeSpeeds[option->val]);
}
static void PracticeSpeed_Stop(void) { HSD_SetSpeedEasy(1.f); }
static void PracticeSpeed_Carry(const EventOption *option) {
    int *carry = event_vars->carry_store(PRACTICE_SPEED_TAG, sizeof(int));
    if (carry) *carry = option->val;
}
static void PracticeSpeed_Init(EventOption *option) {
    const int *carry = event_vars->carry_take(PRACTICE_SPEED_TAG, sizeof(int));
    option->val = option->val_prev = carry && *carry >= 0 && *carry < (int)countof(PracticeSpeeds) ? *carry : 0;
}

#endif
