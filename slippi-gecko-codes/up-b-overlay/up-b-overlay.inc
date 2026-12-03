    # Shared body of the Up-B Overlay codes. Each character's .asm sets
    # FIGHTER_KIND, defines character_data (its shapes) and
    # original_instruction (the instruction its hook replaces), then includes
    # this file. scripts/upb_overlay_numbers.py writes the .asm files.
    #
    # Match start (StartMelee) creates one GObj with a GX link 5 callback. Each
    # frame, while a fighter of FIGHTER_KIND is in the match on a legal stage,
    # the callback finds the two ledges with the line IDs Tyro's events use and
    # draws the character's shapes at each one. Every point is stored for the
    # right ledge as (out from the ledge, up from it) and mirrored for the left.
    # Depth testing is off (HSD_StateSetZMode keeps HSD's state cache in sync).
    # Visual only: it never writes game state, so it cannot desync.
    #
    # The All-in-One codes set COMBINED. Their character_data is a list of
    # characters, each its kind and then its shapes, ending in -1, then a list
    # of knockback ring entries, each a kind, its up-B's first and last action
    # states, the guide to draw instead while any of that kind has knockback
    # left (the ring grayed out to a faint line, with no gap fill), and the ring
    # to draw moved, ending in -1. Each frame they work out your knockback
    # ring: how far the knockback left will still carry you if you up-B as soon
    # as you can (Carry below, UpB_KnockbackAtUpB and UpB_DrawRings in
    # src/upb_guides.h). Only yours: a human port's, or in a Slippi online
    # match the local player's (IsPlayer), so hitting a CPU or your opponent
    # doesn't move it. They draw the guide of every character in the match (or
    # its grayed one), then each knockback ring,
    # whose shapes have their `moved` byte set: moved back against the carry,
    # and each point drawn clear where the stage is in the way of it (Blocked,
    # CarryBlocked in src/upb_guides.h).

    .macro branchl reg, address
    lis \reg, \address @h
    ori \reg, \reg, \address @l
    mtctr \reg
    bctrl
    .endm

    .set GObj_Create, 0x803901F0
    .set GObj_AddGXLink, 0x8039069C
    .set Player_GetEntity, 0x80034110  # the slot's active fighter GObj, or 0
    .set Stage_GetExternalID, 0x80225194
    .set Stage_GetLeftOfLineCoordinates, 0x80053ECC
    .set Stage_GetRightOfLineCoordinates, 0x80053DA4
    .set HSD_ClearVtxDesc, 0x8036C244
    .set GXSetCurrentMtx, 0x80341510
    .set COBJ_GetCurrent, 0x8036A288
    .set COBJ_GetViewingMtx, 0x803695F0
    .set GXLoadPosMtxImm, 0x80341494
    .set HSD_StateSetLineWidth, 0x80361A74
    .set HSD_StateSetPointSize, 0x80361C60
    .set HSD_SetupRenderMode, 0x8036199C
    .set HSD_StateSetZMode, 0x80361BB8
    .set GXSetVtxAttrFmt, 0x8033C414
    .set GXSetVtxDesc, 0x8033BF00
    .set HSD_StateSetCullMode, 0x80361AD8
    .set GXBegin, 0x8033D0DC
    .set GrColl_RaycastMultiple, 0x80051EC8  # mpCheckMultiple: a line against the stage's lines
    .set PlayerBlock_LoadSlotType, 0x8003241C  # the slot's type: 0 human, 1 CPU

    .set GX_LINES, 0xA8
    .set GX_LINESTRIP, 0xB0
    .set GX_POINTS, 0xB8
    .set GX_QUADS, 0x80

    # character_data: shape records, each followed by its points, then a zero word.
    # moved: a knockback ring's shapes, which move with the carry.
    .macro shape kind, width, count, color, moved=0
    .byte \kind, \width, \count, \moved   # GX shape, line width / point size, points
    .long \color
    .endm

    .macro point x, y
    .float \x, \y
    .endm

    # The All-in-One codes' lists (COMBINED).
    .macro character kind
    .long \kind
    .endm
    .macro knockback_of kind, first, last
    .long \kind, \first, \last
    .endm
    .macro end_shapes
    .long 0
    .endm
    .macro end_characters
    .long -1
    .endm

    .set PLAYER_COUNT, 6
    .set STAGE_COUNT, 6

    # Data table offsets
    .set D_ZERO, 0x00
    .set D_LEFT, 0x04                # outward from the left ledge
    .set D_RIGHT, 0x08               # and from the right one
    .set D_KIND, 0x0C
    .set D_STAGES, 0x10              # STAGE_COUNT x (external ID, left line, right line, pad)
    .set D_SHAPES, 0x28              # character_data

    # Draw's frame: each ledge's (x, y, z), then which way is out from it.
    .set LEDGES, 0x10
    .set LEDGE_SIZE, 0x10
    .set LEDGE_OUT, 0xC

#############################
## Match start: create GObj
#############################
    stwu r1, -0x90(r1)
    stw r0, 0x8(r1)                  # Keep r0, LR and r3-r31 for the native code:
    mflr r0                          # some hooks sit where r0 is live.
    stw r0, 0xC(r1)
    stmw r3, 0x10(r1)
    .ifdef KEEP_F1
    stfd f1, 0x88(r1)                # live across the hook: the calls below may clobber it
    .endif

    li r3, 0
    li r4, 7
    li r5, 0
    branchl r12, GObj_Create
    cmpwi r3, 0
    beq StartExit
    bl GetDraw                       # LR = Draw; GetDraw continues to StartExit.

    # CARRY: the code works out knockback rings (Carry below).
    .ifdef COMBINED
    .set CARRY, 1
    .endif

    .ifdef CARRY
    .set D_ONE, D_RIGHT              # 1.0
    .set OFFSET, 0x30                # Draw's frame: the ring's (x, y) offset
    .set ASID_DAMAGEHI1, 75          # the damage states, where hitstun runs
    .set ASID_DAMAGEFLYROLL, 91
    .set KNOCKBACK_FRAMES, 400       # KNOCKBACK_FRAMES_MAX: longer than any knockback lasts
    .endif

    .ifdef COMBINED
    .set KBLIST, 0x38                # Draw's frame: the knockback entries
    .set MASK, 0x3C                  # a bit for each kind in the match
    .set KNOCKED, 0x40               # a bit for each kind with a knockback ring to draw
    .set PORTS, 0x44                 # each port's knockback entry (0 for none) and ring offset
    .set PORT_SIZE, 12
    .set SAVES, 0x8C                 # r23-r31
    .set FRAME, 0xB0

###############################################################
## GX callback: void Draw(GOBJ *, int pass), the All-in-One codes
###############################################################
Draw:
    cmpwi r4, 2
    bnelr
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -FRAME(r1)
    stmw r23, SAVES(r1)

    bl DataTable
    mflr r31
    lis r26, 0xCC00
    ori r26, r26, 0x8000             # GX FIFO
    mr r24, r1                       # r24 = this frame, for DrawShapes and FindEntry

    # A bit for each kind in the match.
    li r29, 0
    li r30, 0
Port:
    mr r3, r30
    branchl r12, Player_GetEntity
    cmpwi r3, 0
    beq NextPort
    lwz r3, 0x2C(r3)                 # FighterData
    cmpwi r3, 0
    beq NextPort
    lwz r4, 0x4(r3)                  # kind
    cmplwi r4, 32
    bge NextPort
    li r5, 1
    slw r5, r5, r4
    or r29, r29, r5
NextPort:
    addi r30, r30, 1
    cmpwi r30, PLAYER_COUNT
    blt Port
    cmpwi r29, 0
    beq CombinedExit
    stw r29, MASK(r1)

    # The stage, if it's legal, and its ledges.
    branchl r12, Stage_GetExternalID
    addi r25, r31, D_STAGES
    li r4, STAGE_COUNT
CombinedStage:
    lbz r5, 0x0(r25)
    cmpw r5, r3
    beq CombinedLedges
    addi r25, r25, 4
    subic. r4, r4, 1
    bgt CombinedStage
    b CombinedExit
CombinedLedges:
    lbz r3, 0x1(r25)
    addi r4, r1, LEDGES
    branchl r12, Stage_GetLeftOfLineCoordinates
    lbz r3, 0x2(r25)
    addi r4, r1, LEDGES + LEDGE_SIZE
    branchl r12, Stage_GetRightOfLineCoordinates
    lfs f0, D_LEFT(r31)
    stfs f0, LEDGES + LEDGE_OUT(r1)
    lfs f0, D_RIGHT(r31)
    stfs f0, LEDGES + LEDGE_SIZE + LEDGE_OUT(r1)

    # The knockback entries come after the characters.
    addi r28, r31, D_SHAPES
FindList:
    lwz r3, 0x0(r28)                 # kind, or -1 after the last
    addi r28, r28, 4
    cmpwi r3, -1
    beq FoundList
    bl SkipShapes
    b FindList
FoundList:
    stw r28, KBLIST(r1)

    # Each of your ports with a knockback entry and knockback left: its entry
    # and the ring's offset, and its kind's bit.
    li r29, 0
    li r30, 0
    addi r25, r1, PORTS              # r25 = this port's
KnockbackPort:
    li r0, 0
    stw r0, 0x0(r25)
    mr r3, r30
    branchl r12, Player_GetEntity
    cmpwi r3, 0
    beq NextKnockbackPort
    lwz r3, 0x2C(r3)                 # FighterData
    cmpwi r3, 0
    beq NextKnockbackPort
    lwz r27, 0x4(r3)                 # r27 = kind
    mr r4, r27
    bl FindEntry
    cmpwi r28, 0
    beq NextKnockbackPort
    mr r23, r3                       # the FighterData, past IsPlayer
    bl IsPlayer                      # only yours
    cmpwi r3, 0
    beq NextKnockbackPort
    mr r3, r23
    lwz r10, 0x4(r28)                # its up-B's first and last action states
    lwz r11, 0x8(r28)
    bl Carry
    cmpwi r3, 0
    beq NextKnockbackPort
    stw r28, 0x0(r25)
    lfs f0, OFFSET(r1)
    stfs f0, 0x4(r25)
    lfs f0, OFFSET + 4(r1)
    stfs f0, 0x8(r25)
    li r5, 1
    slw r5, r5, r27
    or r29, r29, r5
NextKnockbackPort:
    addi r25, r25, PORT_SIZE
    addi r30, r30, 1
    cmpwi r30, PLAYER_COUNT
    blt KnockbackPort
    stw r29, KNOCKED(r1)

    # Each character in the match: its guide, or with knockback left, its
    # entry's guide with the ring grayed.
    addi r25, r31, D_SHAPES          # r25 = this character
Character:
    lwz r3, 0x0(r25)                 # kind, or -1 after the last
    addi r25, r25, 4
    cmpwi r3, -1
    beq Knocked
    lwz r4, MASK(r1)
    srw r4, r4, r3
    andi. r4, r4, 1
    beq SkipCharacter
    lwz r4, KNOCKED(r1)
    srw r4, r4, r3
    andi. r4, r4, 1
    beq DrawGuide
    mr r4, r3
    bl FindEntry
    addi r28, r28, 12                # the grayed guide
    bl DrawShapes
    b SkipCharacter
DrawGuide:
    mr r28, r25
    bl DrawShapes
    mr r25, r28
    b Character
SkipCharacter:
    mr r28, r25
    bl SkipShapes
    mr r25, r28
    b Character

    # Each port with knockback left: the ring, moved.
Knocked:
    li r30, 0
    addi r25, r1, PORTS
KnockedPort:
    lwz r28, 0x0(r25)                # its entry
    cmpwi r28, 0
    beq NextKnockedPort
    lfs f0, 0x4(r25)
    stfs f0, OFFSET(r1)
    lfs f0, 0x8(r25)
    stfs f0, OFFSET + 4(r1)
    addi r28, r28, 12
    bl SkipShapes                    # past the grayed guide
    bl DrawShapes
NextKnockedPort:
    addi r25, r25, PORT_SIZE
    addi r30, r30, 1
    cmpwi r30, PLAYER_COUNT
    blt KnockedPort

CombinedExit:
    lmw r23, SAVES(r1)
    lwz r0, FRAME + 4(r1)
    addi r1, r1, FRAME
    mtlr r0
    blr

########################################################
## IsPlayer(r30 port): r3 = 1 when the port is yours: in a Slippi online
## match, the local player's (Slippi's online data buffer holds its
## port), and otherwise a human's, not a CPU's. Calls the game offline,
## so it leaves the volatile registers as the game does.
########################################################
    .set SCENE_ONLINE_IN_GAME, 0x0208  # Slippi's online match: major 8, minor 2
    .set OFST_R13_ODB_ADDR, -0x49E4  # Slippi's online data buffer, its first byte the local port
IsPlayer:
    lis r3, 0x8048
    lwz r3, -0x62D0(r3)              # the scene controller, 0x80479D30: major, pending, previous, minor
    rlwinm r3, r3, 8, 16, 31         # minor << 8 | major
    cmpwi r3, SCENE_ONLINE_IN_GAME
    bne IsPlayerOffline
    lwz r3, OFST_R13_ODB_ADDR(r13)
    cmpwi r3, 0
    beq IsPlayerOffline
    lbz r3, 0x0(r3)                  # the local player's port
    xor r3, r3, r30
    cntlzw r3, r3
    srwi r3, r3, 5                   # 1 when it's this one
    blr
IsPlayerOffline:
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -0x10(r1)
    mr r3, r30
    branchl r12, PlayerBlock_LoadSlotType
    cntlzw r3, r3
    srwi r3, r3, 5                   # 1 for a human (0)
    lwz r0, 0x14(r1)
    addi r1, r1, 0x10
    mtlr r0
    blr

########################################################
## FindEntry(r4 kind, r24 Draw's frame): r28 = that kind's knockback
## entry, or 0. Leaf: r5-r7.
########################################################
FindEntry:
    lwz r28, KBLIST(r24)
FindNext:
    lwz r5, 0x0(r28)                 # kind, or -1 after the last
    cmpwi r5, -1
    beq FindNone
    cmpw r5, r4
    beqlr
    addi r28, r28, 12
    li r5, 2                         # past its two shape lists
FindSkip:
    lbz r6, 0x0(r28)
    cmpwi r6, 0
    beq FindListEnd
    lbz r7, 0x2(r28)                 # points
    slwi r7, r7, 3
    addi r28, r28, 8
    add r28, r28, r7
    b FindSkip
FindListEnd:
    addi r28, r28, 4
    subic. r5, r5, 1
    bgt FindSkip
    b FindNext
FindNone:
    li r28, 0
    blr

########################################################
## DrawShapes(r28 shapes, r24 Draw's frame): the shapes at both
## ledges, the moved ones moved by Draw's OFFSET, each of their points
## clear where the stage is in the way (Blocked). Returns r28 past their
## zero word. Uses r23 and r27-r29.
########################################################
    .set SH_COLOR, 0x8               # DrawShapes' frame: this shape's color,
    .set SH_MOVED, 0xC               # whether it's moved,
    .set SH_POINT, 0x10              # this point (x, y),
    .set SH_LEDGE, 0x18              # and the ledge (x, y), moved or not, and outward
    .set SH_FRAME, 0x28
DrawShapes:
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -SH_FRAME(r1)
    mr r23, r28                      # the shapes, again for each ledge
    addi r29, r24, LEDGES            # r29 = this ledge
ShapesLedge:
    mr r28, r23
ShapesShape:
    lbz r3, 0x0(r28)
    cmpwi r3, 0
    beq ShapesNextLedge
    lbz r27, 0x2(r28)                # r27 = points left
    mr r4, r27
    lbz r5, 0x1(r28)
    bl Begin
    lwz r4, 0x4(r28)                 # color
    stw r4, SH_COLOR(r1)
    lbz r6, 0x3(r28)                 # moved
    stw r6, SH_MOVED(r1)
    addi r28, r28, 8
    lfs f3, 0x0(r29)
    lfs f4, 0x4(r29)
    cmpwi r6, 0
    beq ShapesUnmoved
    lfs f6, OFFSET(r24)
    fadds f3, f3, f6                 # the ledge, moved back against the carry
    lfs f6, OFFSET + 4(r24)
    fadds f4, f4, f6
ShapesUnmoved:
    stfs f3, SH_LEDGE(r1)
    stfs f4, SH_LEDGE + 4(r1)
    lfs f5, LEDGE_OUT(r29)
    stfs f5, SH_LEDGE + 8(r1)
ShapesPoint:
    lfs f3, SH_LEDGE(r1)
    lfs f4, SH_LEDGE + 4(r1)
    lfs f5, SH_LEDGE + 8(r1)
    lfs f1, 0x0(r28)
    lfs f2, 0x4(r28)
    fmadds f1, f1, f5, f3            # x + out * outward
    fadds f2, f2, f4                 # y + up
    lwz r4, SH_COLOR(r1)
    lwz r6, SH_MOVED(r1)
    cmpwi r6, 0
    beq ShapesWrite
    stfs f1, SH_POINT(r1)
    stfs f2, SH_POINT + 4(r1)
    bl Blocked
    lfs f1, SH_POINT(r1)
    lfs f2, SH_POINT + 4(r1)
    lwz r4, SH_COLOR(r1)
    cmpwi r3, 0
    beq ShapesWrite
    li r4, 0                         # the stage is in the way: clear
ShapesWrite:
    lfs f0, D_ZERO(r31)
    stfs f1, 0(r26)
    stfs f2, 0(r26)
    stfs f0, 0(r26)
    stw r4, 0(r26)
    addi r28, r28, 8
    subic. r27, r27, 1
    bgt ShapesPoint
    b ShapesShape
ShapesNextLedge:
    addi r29, r29, LEDGE_SIZE
    addi r3, r24, LEDGES + 2 * LEDGE_SIZE
    cmpw r29, r3
    blt ShapesLedge
    addi r28, r28, 4                 # past the zero word
    lwz r0, SH_FRAME + 4(r1)
    addi r1, r1, SH_FRAME
    mtlr r0
    blr

########################################################
## Blocked(f1, f2 a knockback ring's point, r24 Draw's frame): r3 = 1
## when up-B from there runs into the stage before the travel starts, as
## CarryBlocked in src/upb_guides.h: the line the knockback carries them
## along, from the point back onto the regular ring (Draw's OFFSET back),
## hits a floor, ceiling or wall going that way, or a ceiling or wall
## coming back (the point is inside the stage). Calls the game, so it
## leaves the volatile registers as the game does.
########################################################
Blocked:
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -0x20(r1)
    lfs f5, OFFSET(r24)
    lfs f6, OFFSET + 4(r24)
    fsubs f3, f1, f5                 # where the carry takes them
    fsubs f4, f2, f6
    stfs f1, 0x8(r1)
    stfs f2, 0xC(r1)
    stfs f3, 0x10(r1)
    stfs f4, 0x14(r1)
    li r3, 0                         # no line, where or normal back
    li r4, 0
    li r5, 0
    li r6, 0
    li r7, 0xF                       # floors, ceilings and walls
    li r8, -1                        # every line group
    li r9, -1
    branchl r12, GrColl_RaycastMultiple
    cmpwi r3, 0
    bne BlockedExit
    lfs f1, 0x10(r1)                 # coming back
    lfs f2, 0x14(r1)
    lfs f3, 0x8(r1)
    lfs f4, 0xC(r1)
    li r3, 0
    li r4, 0
    li r5, 0
    li r6, 0
    li r7, 0xE                       # ceilings and walls
    li r8, -1
    li r9, -1
    branchl r12, GrColl_RaycastMultiple
BlockedExit:
    lwz r0, 0x24(r1)
    addi r1, r1, 0x20
    mtlr r0
    blr

########################################################
## SkipShapes(r28 shapes): r28 past their zero word. Leaf: r6, r7.
########################################################
SkipShapes:
    lbz r6, 0x0(r28)
    cmpwi r6, 0
    beq SkipDone
    lbz r7, 0x2(r28)                 # points
    slwi r7, r7, 3
    addi r28, r28, 8
    add r28, r28, r7
    b SkipShapes
SkipDone:
    addi r28, r28, 4
    blr

    .else

#########################################
## GX callback: void Draw(GOBJ *, int pass)
#########################################
Draw:
    cmpwi r4, 2
    bnelr
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -0x50(r1)
    stmw r26, 0x38(r1)

    bl DataTable
    mflr r31

    # Only while this character is in the match.
    li r30, 0
FindFighter:
    mr r3, r30
    branchl r12, Player_GetEntity
    cmpwi r3, 0
    beq NextPlayer
    lwz r3, 0x2C(r3)                 # FighterData
    cmpwi r3, 0
    beq NextPlayer
    lwz r3, 0x4(r3)                  # kind
    lwz r4, D_KIND(r31)
    cmpw r3, r4
    beq FoundFighter
NextPlayer:
    addi r30, r30, 1
    cmpwi r30, PLAYER_COUNT
    blt FindFighter
    b DrawExit
FoundFighter:

    # r30 = this stage's entry, or nothing to draw.
    branchl r12, Stage_GetExternalID
    addi r30, r31, D_STAGES
    li r4, STAGE_COUNT
FindStage:
    lbz r5, 0x0(r30)
    cmpw r5, r3
    beq FoundStage
    addi r30, r30, 4
    subic. r4, r4, 1
    bgt FindStage
    b DrawExit
FoundStage:

    lbz r3, 0x1(r30)
    addi r4, r1, LEDGES
    branchl r12, Stage_GetLeftOfLineCoordinates
    lbz r3, 0x2(r30)
    addi r4, r1, LEDGES + LEDGE_SIZE
    branchl r12, Stage_GetRightOfLineCoordinates
    lfs f0, D_LEFT(r31)
    stfs f0, LEDGES + LEDGE_OUT(r1)
    lfs f0, D_RIGHT(r31)
    stfs f0, LEDGES + LEDGE_SIZE + LEDGE_OUT(r1)

    lis r26, 0xCC00
    ori r26, r26, 0x8000             # GX FIFO
    addi r29, r1, LEDGES             # r29 = this ledge
Ledge:
    addi r28, r31, D_SHAPES          # r28 = this shape
Shape:
    lbz r3, 0x0(r28)
    cmpwi r3, 0
    beq NextLedge
    lbz r27, 0x2(r28)                # r27 = points left
    mr r4, r27
    lbz r5, 0x1(r28)
    bl Begin
    lwz r4, 0x4(r28)                 # color
    addi r28, r28, 8
    lfs f0, D_ZERO(r31)
    lfs f3, 0x0(r29)
    lfs f4, 0x4(r29)
    lfs f5, LEDGE_OUT(r29)
Point:
    lfs f1, 0x0(r28)
    lfs f2, 0x4(r28)
    fmadds f1, f1, f5, f3            # ledge x + out * outward
    fadds f2, f2, f4                 # ledge y + up
    stfs f1, 0(r26)
    stfs f2, 0(r26)
    stfs f0, 0(r26)
    stw r4, 0(r26)
    addi r28, r28, 8
    subic. r27, r27, 1
    bgt Point
    b Shape
NextLedge:
    addi r29, r29, LEDGE_SIZE
    addi r3, r1, LEDGES + 2 * LEDGE_SIZE
    cmpw r29, r3
    blt Ledge

DrawExit:
    lmw r26, 0x38(r1)
    lwz r0, 0x54(r1)
    addi r1, r1, 0x50
    mtlr r0
    blr
    .endif

    .ifdef CARRY
####################################################################
## Carry(r3 FighterData, r10 and r11 the up-B's first and last action
## states): r3 = 1, with Draw's OFFSET the ring's move,
## when the knockback left will still carry them at all if they
## up-B as soon as they can; else r3 = 0. Leaf: r3-r9, f0-f12.
## As UpB_KnockbackAtUpB and UpB_KnockbackRingCarry in src/upb_guides.h:
## - none on the ground, or once the up-B has started;
## - each frame the speed loses kb_frameDecay, or stops under it
##   (Fighter_procUpdate), along the knockback's own direction;
## - in hitstun, it's from the frame hitstun ends, ceil(hitstun) - 1
##   frames of decay away;
## - none in a meteor's hitstun once up-B can cancel it: the meteor's
##   countdown done before hitstun ends, still going down, and up-B not
##   pressed in the 40 frames (meteor_lockout) before.
####################################################################
Carry:
    lwz r4, 0xE0(r3)                 # in the air
    cmpwi r4, 0
    beq NoRing
    lwz r9, 0x10(r3)                 # r9 = action state
    cmpw r9, r10
    blt NotUpB
    cmpw r9, r11
    ble NoRing
NotUpB:
    lfs f1, 0x8C(r3)                 # knockback (x, y)
    lfs f2, 0x90(r3)
    fmuls f3, f1, f1
    fmadds f3, f2, f2, f3            # its speed, squared
    lfs f0, D_ZERO(r31)
    fcmpu cr0, f3, f0
    ble NoRing
    lfs f4, D_ONE(r31)
    fadds f7, f4, f4                 # 2
    fmr f12, f3                      # the speed by Newton's method, from max(squared, 1)
    fcmpu cr0, f12, f4
    bge SquareRoot
    fmr f12, f4
SquareRoot:
    li r4, 12
    mtctr r4
SquareRootStep:
    fdivs f6, f3, f12
    fadds f6, f12, f6
    fdivs f12, f6, f7
    bdnz SquareRootStep
    fmr f5, f12                      # f5 = speed left, f12 = speed now
    lwz r7, -0x514C(r13)             # ftCommonData
    lfs f8, 0x204(r7)                # kb_frameDecay
    li r8, 0                         # r8 = frames of decay before the up-B can start

    lbz r4, 0x221C(r3)
    andi. r4, r4, 0x2                # hitstun
    beq Sum
    cmpwi r9, ASID_DAMAGEHI1
    blt Sum
    cmpwi r9, ASID_DAMAGEFLYROLL
    bgt Sum
    lfs f9, 0x2340(r3)               # hitstun left
    fmr f10, f4
CountFrame:                          # every whole frame under it
    fcmpu cr0, f10, f9
    bge Counted
    fadds f10, f10, f4
    addi r8, r8, 1
    cmpwi r8, 255
    blt CountFrame
Counted:
    lbz r4, 0x235A(r3)               # a meteor
    cmpwi r4, 0
    beq Decay
    fcmpu cr0, f2, f0                # still taking them down
    bge Decay
    lbz r4, 0x235B(r3)               # frames to its first cancel, at least 1
    cmpwi r4, 1
    bge HaveCancel
    li r4, 1
HaveCancel:
    cmpw r4, r8                      # hitstun ends first
    bgt Decay
    lbz r5, 0x686(r3)                # frames since up-B was pressed, by then
    add r5, r5, r4
    addi r5, r5, -1
    lwz r6, 0x1C(r7)                 # meteor_lockout
    cmpw r5, r6
    bge NoRing                       # an up-B then cancels it all

Decay:
    cmpwi r8, 0
    beq Sum
    mtctr r8
DecayFrame:
    fcmpu cr0, f5, f8
    blt NoRing
    fsubs f5, f5, f8
    bdnz DecayFrame
Sum:
    fmr f11, f0                      # f11 = how far it carries them
    li r4, KNOCKBACK_FRAMES
    mtctr r4
SumFrame:
    fcmpu cr0, f5, f8
    blt Summed
    fsubs f5, f5, f8
    fadds f11, f11, f5
    bdnz SumFrame
Summed:
    fcmpu cr0, f11, f0               # none at all: no ring
    ble NoRing
    fdivs f12, f11, f12
    fneg f12, f12                    # back against it
    fmuls f1, f1, f12
    stfs f1, OFFSET(r1)
    fmuls f2, f2, f12
    stfs f2, OFFSET + 4(r1)
    li r3, 1
    blr
NoRing:
    li r3, 0
    blr
    .endif

########################################################
## Begin(r3 shape, r4 count, r5 line width and point size):
## GFX_Start with depth testing off, or for the gap fill (GX_QUADS),
## on without writing depth: fighters, items and the stage's front
## hide it, as the event's DrawGapFill does.
########################################################
Begin:
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -0x60(r1)
    stmw r29, 0x54(r1)
    mr r31, r3
    mr r30, r4
    mr r29, r5
    branchl r12, HSD_ClearVtxDesc
    li r3, 0
    branchl r12, GXSetCurrentMtx
    branchl r12, COBJ_GetCurrent
    addi r4, r1, 0x20
    branchl r12, COBJ_GetViewingMtx
    addi r3, r1, 0x20
    li r4, 0
    branchl r12, GXLoadPosMtxImm
    mr r3, r29
    li r4, 5
    branchl r12, HSD_StateSetLineWidth
    mr r3, r29
    li r4, 5
    branchl r12, HSD_StateSetPointSize
    lis r3, 0x6800
    ori r3, r3, 0x0002
    branchl r12, HSD_SetupRenderMode
    li r3, 0                         # compare off
    li r4, 7                         # GX_ALWAYS
    cmpwi r31, GX_QUADS
    bne SetZMode
    li r3, 1                         # the gap fill: compare on,
    li r4, 3                         # GX_LEQUAL
SetZMode:
    li r5, 0                         # no depth update
    branchl r12, HSD_StateSetZMode
    li r3, 0
    li r4, 9                         # GX_VA_POS
    li r5, 1                         # GX_POS_XYZ
    li r6, 4                         # GX_F32
    li r7, 0
    branchl r12, GXSetVtxAttrFmt
    li r3, 0
    li r4, 11                        # GX_VA_CLR0
    li r5, 1                         # GX_CLR_RGBA
    li r6, 5                         # GX_RGBA8
    li r7, 0
    branchl r12, GXSetVtxAttrFmt
    li r3, 9
    li r4, 1                         # GX_DIRECT
    branchl r12, GXSetVtxDesc
    li r3, 11
    li r4, 1
    branchl r12, GXSetVtxDesc
    li r3, 0
    branchl r12, HSD_StateSetCullMode
    mr r3, r31
    li r4, 0                         # GX_VTXFMT0
    mr r5, r30
    branchl r12, GXBegin
    lmw r29, 0x54(r1)
    lwz r0, 0x64(r1)
    addi r1, r1, 0x60
    mtlr r0
    blr

DataTable:
    blrl
    .float 0.0
    .float -1.0
    .float 1.0
    .long FIGHTER_KIND
    .byte 2, 0x03, 0x07, 0           # Fountain of Dreams
    .byte 3, 0x33, 0x36, 0           # Pokemon Stadium
    .byte 8, 0x02, 0x06, 0           # Yoshi's Story
    .byte 28, 0x03, 0x05, 0          # Dream Land
    .byte 31, 0x00, 0x05, 0          # Battlefield
    .byte 32, 0x00, 0x02, 0          # Final Destination
    character_data

GetDraw:
    mflr r4                          # Draw
    li r5, 5                         # GX link 5: world overlays
    li r6, 0
    branchl r12, GObj_AddGXLink      # r3 still holds the new GObj

StartExit:
    lmw r3, 0x10(r1)
    .ifdef KEEP_F1
    lfd f1, 0x88(r1)
    .endif
    lwz r0, 0xC(r1)
    mtlr r0
    lwz r0, 0x8(r1)
    addi r1, r1, 0x90
    original_instruction
