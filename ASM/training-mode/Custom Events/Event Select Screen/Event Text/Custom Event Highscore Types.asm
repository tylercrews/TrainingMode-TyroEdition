    # To be inserted at 801beb8c
    .include "../../../../Globals.s"

    .set EventOrder, 0x803df918     # the game's event order, 51 bytes

    backup

    # The Event Select Screen, its only caller, passes the highlighted event
    # through EventMatch_GetInternalEventID (801bebc0): the place in the
    # game's event order that holds it. The order is the vanilla one, which
    # swaps 1 and 17, 14 and 36, 22 and 26, and 34 and 47, so the byte at that
    # place gives the event on the page shown back. Until T13 the 2nd event of
    # a page asked for the 18th: past the end of every page but All Events,
    # and on Favorites a null entry. 51, none, stays past every page, which
    # GetScoreType refuses.
    cmplwi r3, 51
    bge PageEvent
    load r4, EventOrder
    lbzx r3, r4, r3
PageEvent:
    mr r4, r3
    lwz r3, MemcardData(r13)
    SettingsRead SettingsField_Page, 3
    rtocbl r12, TM_GetScoreType

    restore
    blr
