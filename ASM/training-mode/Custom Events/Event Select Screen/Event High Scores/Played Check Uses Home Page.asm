    # To be inserted at 8024d644
    .include "../../../../Globals.s"

    .set EventOrder, 0x803df918     # the game's event order, 51 bytes

    # The high score routine (8024d5b0) shows a score only if the event's
    # played bit is set, and r27 is the event on the page shown. The score and
    # its type are already read. On All Events, check the bit the event has on
    # its own page, as that page does (Played Flag Uses Home Page.asm).
    SettingsReadIndexed SettingsField_EventHome, 27, 27
    # Both of its played checks, KOs (8024d774) and time (8024d64c), look r27
    # up in the game's event order first (EventMatch_GetInternalEventID,
    # 801bebc0), which swaps 1 and 17, 14 and 36, 22 and 26, and 34 and 47:
    # until T13 Slalom checked the 18th event's bit and never showed its
    # score. The byte at r27's place is the event that lookup gives r27 back
    # for.
    addis r27, r27, EventOrder@ha
    lbz r27, EventOrder@l(r27)
    clrlwi. r0, r3, 24
