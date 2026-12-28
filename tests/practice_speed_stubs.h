/* practice_speed.h's boundary, for the probes of the events with a Game Speed
 * row. After the event's own source, and TestStart sets the two carries. */
static float speed;
static u32 carry_tag;
static int carried;
void HSD_SetSpeedEasy(float mult) { speed = mult; }
static void *CarryStore(u32 tag, u32 size) { carry_tag = tag; return &carried; }
static const void *CarryTake(u32 tag, u32 size) {
    if (!tag || carry_tag != tag) return 0;
    carry_tag = 0;
    return &carried;
}
/* The row at a value: the speed the event asks for (x1000) after an update, paused or not. */
int TestSpeed(int value) {
    Options_Main[OPT_SPEED].val = value;
    Event_Update();
    return speed * 1000 + .5f;
}
/* Change Characters/Stage, then the event again: the row's value, or -1 if it stopped slowing the game down late. */
int TestSpeedCarried(void) {
    MatchSwap_BeforeRestart();
    if (speed != 1) return -1;
    Event_Update();
    if (speed != 1) return -1;
    Options_Main[OPT_SPEED].val = 0;
    Event_Init(&event);
    return Options_Main[OPT_SPEED].val;
}
