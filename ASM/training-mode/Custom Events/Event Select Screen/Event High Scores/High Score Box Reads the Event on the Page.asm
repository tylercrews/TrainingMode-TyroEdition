    # To be inserted at 8024d624
    .include "../../../../Globals.s"

    # The high score routine (8024d5b0) read the score through EventMatch_
    # GetInternalEventID (801bebc0), the game's event order, which swaps 1 and
    # 17, 14 and 36, 22 and 26, and 34 and 47. The getter's hook (Load Event
    # High Scores.asm) takes the event on the page shown, the one a match
    # passes it (0x535 of the memcard data), so Slalom read the 18th event's
    # slot. This replaces the lookup: r27 is the event on the page shown.
    clrlwi r3, r27, 24
