    # To be inserted at 8024d288
    .include "../../../Globals.s"

    # Each row (8024d15c) shows the red dot the game marks a cleared event with,
    # left of its Lv., when Events_CheckIfEventWasPlayedYet says r27, the event
    # on the page shown, was played. Tyro's events never showed it (this was
    # li r3, 0, Spoof All Events as Not Played), and since T13 it marks a
    # favorite instead (Z + up, Custom ESS Button Actions.asm), on every page
    # the event is on. Scores still go by the played bits (Played Check Uses
    # Home Page.asm).
    SettingsReadIndexed SettingsField_EventFavorite, 27, 3
