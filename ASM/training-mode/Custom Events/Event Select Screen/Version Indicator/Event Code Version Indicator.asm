    # To be inserted at 8024e568
    .include "../../../../Globals.s"
    .include "../../../../m-ex/Header.s"

    .set text, 31
    .set textproperties, 30

    .set MainTextOffset, -0x4EB4
    .set LeftArrowTextOffset, -0x4EB0
    .set RightArrowTextOffset, -0x4EAC
    .set MenuBackgroundPointer, -0x4EA4
    .set MenuTextPointer, -0x4EA0
    .set ColorTipEntrySize, 0x14        # A ColorTip subtext's entry

    backup

    # GET PROPERTIES TABLE
    bl TEXTPROPERTIES
    mflr textproperties

    # Init background pointer
    li r3, 0
    stw r3, MenuBackgroundPointer(r13)

########################
## Create Text Object ##
########################

    # CREATE TEXT OBJECT, RETURN POINTER TO STRUCT IN r3
    li r3, 0
    li r4, 0
    branchl r12, Text_CreateTextStruct
    # BACKUP STRUCT POINTER
    mr text, r3
    # STORE POINTER
    stw text, MainTextOffset(r13)
    # SET TEXT SPACING TO TIGHT
    li r4, 0x1
    stb r4, 0x49(text)
    # SET TEXT TO CENTER AROUND X LOCATION
    li r4, 0x1
    stb r4, 0x4A(text)
    # Store Base Z Offset
    lfs f1, ZOffset(textproperties)     # Z offset
    stfs f1, 0x8(text)
    # Scale Canvas Down
    lfs f1, CanvasScaling(textproperties)
    stfs f1, 0x24(text)
    stfs f1, 0x28(text)

###############
## Page Name ##
###############

    # Get Current Page
    lwz r3, MemcardData(r13)
    SettingsRead SettingsField_Page, 3
    rtocbl r12, TM_GetPageName
    # Initialize Subtext
    mr r4, r3
    lfs f1, PageX(textproperties)       # X offset of text
    lfs f2, PageY(textproperties)       # Y offset of text
    mr r3, text                         # struct pointer
    branchl r12, Text_InitializeSubtext

#############
## L = OSD ##
#############

    # Initialize Subtext
    lfs f1, LX(textproperties)          # X offset of text
    lfs f2, LY(textproperties)          # Y offset of text
    mr r3, text                         # struct pointer
    bl LText
    mflr r4                             # pointer to ASCII
    branchl r12, Text_InitializeSubtext
    # Change scale
    mr r4, r3
    mr r3, text
    lfs f1, RScale(textproperties)
    lfs f2, RScale(textproperties)
    branchl r12, Text_UpdateSubtextSize

##############
## R = HELP ##
##############

    lfs f1, RX(textproperties) # X offset of text
    lfs f2, RY(textproperties) # Y offset of text
    mr r3, text # struct pointer
    bl RText
    mflr r4 # pointer to ASCII
    branchl r12, Text_InitializeSubtext

    # Change scale
    mr r4, r3
    mr r3, text
    lfs f1, RScale(textproperties)
    lfs f2, RScale(textproperties)
    branchl r12, Text_UpdateSubtextSize

##############################
## Z + D-pad = Edit / Event ##
##############################

    # Above R = Help, how to edit an event, its name's color and whether it's
    # a favorite (Custom ESS Button Actions.asm): Z, a D-pad and =, level with
    # Edit over Event. Each ColorTip entry is a subtext.
    bl ColorTip
    mflr r21
ColorTip_Next:
    lfs f1, 0x0(r21)                    # X offset of text
    lfs f2, 0x4(r21)                    # Y offset of text
    mr r3, text                         # struct pointer
    addi r4, r21, 0xC                   # pointer to ASCII
    branchl r12, Text_InitializeSubtext
    # Change scale
    mr r4, r3
    mr r3, text
    lfs f1, 0x8(r21)
    fmr f2, f1
    branchl r12, Text_UpdateSubtextSize
    addi r21, r21, ColorTipEntrySize
    lwz r3, 0x0(r21)
    cmpwi r3, 0
    bne ColorTip_Next

##################
## Version Text ##
##################

    # Get version string
    rtocbl r12, TM_GetTMVersLong
    mr r4, r3
    # Initialize Subtext
    lfs f1, VersionX(textproperties)    # X offset of text
    lfs f2, VersionY(textproperties)    # Y offset of text
    mr r3, text                         # struct pointer
    branchl r12, Text_InitializeSubtext
    # Temp remember subtext ID
    mr r20, r3
    # Change scale
    mr r4, r20
    mr r3, text
    lfs f1, VersionScale(textproperties)
    lfs f2, VersionScale(textproperties)
    branchl r12, Text_UpdateSubtextSize

    # Change Color
    mr r4, r20                          # subtext id
    mr r3, text                         # text pointer
    load r5, 0x8dff6eff
    stw r5, 0xF0(sp)
    addi r5, sp, 0xF0
    branchl r12, Text_ChangeTextColor

###############################
## Left Page Arrow Indicator ##
###############################

    # CREATE TEXT OBJECT, RETURN POINTER TO STRUCT IN r3
    li r3, 0
    li r4, 0
    branchl r12, Text_CreateTextStruct
    # BACKUP STRUCT POINTER
    mr text, r3
    # STORE POINTER
    stw text, LeftArrowTextOffset(r13)
    # SET TEXT SPACING TO TIGHT
    li r4, 0x1
    stb r4, 0x49(text)
    # SET TEXT TO CENTER AROUND X LOCATION
    li r4, 0x1
    stb r4, 0x4A(text)
    # Store Base Z Offset
    lfs f1, ZOffset(textproperties)     # Z offset
    stfs f1, 0x8(text)
    # Scale Canvas Down
    lfs f1, CanvasScaling(textproperties)
    stfs f1, 0x24(text)
    stfs f1, 0x28(text)

    # Initialize Subtext
    lfs f1, LeftArrowX(textproperties)  # X offset of text
    lfs f2, ArrowY(textproperties)      # Y offset of text
    mr r3, text                         # struct pointer
    bl PageArrowLeft
    mflr r4
    branchl r12, Text_InitializeSubtext
    # Change scale
    mr r4, r3
    mr r3, text
    lfs f1, ArrowScale(textproperties)
    lfs f2, ArrowScale(textproperties)
    branchl r12, Text_UpdateSubtextSize

###############################
## Right Page Arrow Indicator ##
###############################

    # CREATE TEXT OBJECT, RETURN POINTER TO STRUCT IN r3
    li r3, 0
    li r4, 0
    branchl r12, Text_CreateTextStruct
    # BACKUP STRUCT POINTER
    mr text, r3
    # STORE POINTER
    stw text, RightArrowTextOffset(r13)
    # SET TEXT SPACING TO TIGHT
    li r4, 0x1
    stb r4, 0x49(text)
    # SET TEXT TO CENTER AROUND X LOCATION
    li r4, 0x1
    stb r4, 0x4A(text)
    # Store Base Z Offset
    lfs f1, ZOffset(textproperties)     # Z offset
    stfs f1, 0x8(text)
    # Scale Canvas Down
    lfs f1, CanvasScaling(textproperties)
    stfs f1, 0x24(text)
    stfs f1, 0x28(text)

    # Initialize Subtext
    lfs f1, RightArrowX(textproperties) # X offset of text
    lfs f2, ArrowY(textproperties)      # Y offset of text
    mr r3, text                         # struct pointer
    bl PageArrowRight
    mflr r4
    branchl r12, Text_InitializeSubtext

    # Change scale
    mr r4, r3
    mr r3, text
    lfs f1, ArrowScale(textproperties)
    lfs f2, ArrowScale(textproperties)
    branchl r12, Text_UpdateSubtextSize

    b end

# **************************************************#
TEXTPROPERTIES:
    blrl
    .set PageX, 0x0
    .set PageY, 0x4
    .set ZOffset, 0x8
    .set RX, 0xC
    .set RY, 0x10
    .set RScale, 0x14
    .set LX, 0x18
    .set LY, 0x1C
    .set VersionX, 0x20
    .set VersionY, 0x24
    .set VersionScale, 0x28
    .set CanvasScaling, 0x2C
    .set ArrowY, 0x30
    .set LeftArrowX, 0x34
    .set RightArrowX, 0x38
    .set ArrowScale, 0x3C
    .set OptionsX, 0x40
    .set OptionsY, 0x44
    .set OptionsScale, 0x48

    # Page
    .float 0                            # text X pos
    .float -240                         # text Y pos
    .float 17                           # Z offset

    # Press R
    .float 310                          # text X pos
    .float -230                         # text Y pos
    .float 0.8                          # scale

    # Press L
    .float -310                         # text X pos
    .float -230                         # text Y pos

    # Version
    .float 0                            # text X pos
    .float -212                         # text Y pos
    .float 0.6                          # text scale

    .float 0.035                        # Canvas Scaling

    # Arrows
    .float -215                         # Y coordinate
    .float -210                         # left X
    .float 210                          # Right X
    .float 0.7                          # Scale

    # Options
    .float 299                          # text X pos
    .float -282                         # text Y pos
    .float 0.8                          # text scale

NullString:
    blrl
    .string "Null"
    .align 2

PageArrowLeft:
    blrl
    .string "<"
    .align 2

PageArrowRight:
    blrl
    .string ">"
    .align 2

LText:
    blrl
    .string "L = OSD"
    .align 2

RText:
    blrl
    .string "R = Help"
    .align 2

    # One subtext: X, Y (its line's bottom; it's centered on X), scale and up
    # to 7 letters.
    .macro ColorTipText x, y, scale, string
0:
    .float \x, \y, \scale
    .string "\string"
    .org 0b + ColorTipEntrySize
    .endm

ColorTip:
    blrl
    # Centered over R = Help, at 0.65 of a line: the D-pad, =, then Edit
    # and Event are 32, 32 and 53 to the right of Z, and the two lines are 26
    # apart, centered on the row. Event over Color until favorites came (T13).
    ColorTipText 239, -276, 0.65, "Z"
    ColorTipText 303, -277, 0.65, "="
    ColorTipText 356, -289, 0.65, "Edit"
    ColorTipText 356, -263, 0.65, "Event"
    # The font has no D-pad, so its + drawn nine times, 1.8 apart in a 3x3
    # grid around (271, -275), fills out into a thick cross.
    ColorTipText 269.2, -276.8, 0.75, "+"
    ColorTipText 271.0, -276.8, 0.75, "+"
    ColorTipText 272.8, -276.8, 0.75, "+"
    ColorTipText 269.2, -275.0, 0.75, "+"
    ColorTipText 271.0, -275.0, 0.75, "+"
    ColorTipText 272.8, -275.0, 0.75, "+"
    ColorTipText 269.2, -273.2, 0.75, "+"
    ColorTipText 271.0, -273.2, 0.75, "+"
    ColorTipText 272.8, -273.2, 0.75, "+"
    .long 0                             # No X: the end.

# **************************************************#
end:
    restore
    lwz r3, 0(r30)
