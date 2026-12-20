    # To be inserted at 8024d470
    .include "../../../../Globals.s"
    .include "../../../../m-ex/Header.s"

# r24 = text struct
# r27 = Event ID

CustomEvent:
    .set text, 24

    # Create Text
    li r3, 0
    li r4, 0
    branchl r12, Text_CreateTextStruct
    mr text, r3

    # Store pointer to text so it can be removed by the game
    stw text, 0x0(r23)

    # Set Text Values
    lfs f1, 0x0030(r31)
    lfs f4, 0x007C(sp)
    fadds f1, f4, f1
    lfs f0, 0x0034(r31)
    fadds f2, f31, f0
    lfs f3, -0x3874(rtoc)
    lfs f4, -0x386C(rtoc)
    lfs f5, -0x3868(rtoc)
    stfs f1, 0x00(text)
    stfs f2, 0x04(text)
    stfs f3, 0x08(text)
    stfs f4, 0x0C(text)
    stfs f5, 0x10(text)
    lfs f0, -0x3878(rtoc)
    stfs f0, 0x0024(text)
    stfs f0, 0x0028(text)
    li r3, 1
    stb r3, 0x48(text)
    li r3, 1
    stb r3, 0x49(text)

    backup

    # Get Event Name
    lwz r3, MemcardData(r13)
    SettingsRead SettingsField_Page, 3
    mr r4, r27
    rtocbl r12, TM_GetEventName
    mr r25, r3                  # its name

    # A favorite (T13, Z + up) has * before its name, on every page it's on:
    # the font has no star. The name is the format otherwise, as it always was.
    SettingsReadIndexed SettingsField_EventFavorite, 27, 3
    mr r4, r25
    mr r5, r25
    cmpwi r3, 0
    beq AddName
    bl FavoriteName
    .string "* %s"
    .align 2
FavoriteName:
    mflr r4

AddName:
    # Add subtext
    mr r3, text
    lfs f1, -0x3870(rtoc)
    lfs f2, -0x3870(rtoc)
    crclr 6                     # No float in its varargs.
    branchl r12, Text_InitializeSubtext

    # The name's color (Events_NameColor): the one saved for this event with
    # Z + D-pad left/right, or else the screen's own, muted cyan, cyan or gray
    # by what Tyro changed. 0 keeps the native white.
    SettingsReadIndexed SettingsField_EventNameColor, 27, 3
    cmpwi r3, 0
    beq NativeColor
    stw r3, 0x40(sp)            # RGBA; the color command takes its RGB
    mr r3, text
    li r4, 0
    addi r5, sp, 0x40
    branchl r12, Text_ChangeTextColor

NativeColor:
    # Exit
    restore
    branch r12, 0x8024d4c8

VanillaEvent:

Original:
    lfs f0, 0x0034(r31)
