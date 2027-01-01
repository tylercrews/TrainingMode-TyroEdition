    # Shared body of the Up-B Overlay B0XX codes and the per-character Recovery
    # Sweetspots codes (../recovery-sweetspots). Each one's .asm sets
    # FIGHTER_KIND, defines character_data (its shapes) and
    # original_instruction (the instruction its hook replaces), then includes
    # this file. scripts/upb_overlay_numbers.py writes the B0XX codes' .asm
    # files, and scripts/build_recovery_sweetspots_gecko.py the others.
    #
    # Match start (StartMelee) creates one GObj with a GX link 5 callback, or
    # with BEHIND, one on link 4 that draws on its first pass, behind the
    # fighters (src/laser_lines.h's LINES_GX_LINK and LINES_GX_PASS). Each
    # frame, while a fighter of FIGHTER_KIND is in the match on a legal stage,
    # the callback finds the two ledges with the line IDs Tyro's events use and
    # draws the character's shapes at each one. Every point is stored for the
    # right ledge as (out from the ledge, up from it) and mirrored for the left.
    # A code that sets PLATFORMS defines platform_data too: shapes drawn the same
    # way at both edges of every platform (src/edge_cancels.h's), their points
    # out from the right edge. One that sets KILL_LINE, to which of whose_shades'
    # colors it's in, defines kill_line_data and gets Xs over the bottom blast zone too.
    # One that sets ONLY_ON has an only_on in its character_data: the shapes after
    # it are for just that stage.
    # Depth testing is off (HSD_StateSetZMode keeps HSD's state cache in sync).
    # Visual only: it never writes game state, so it cannot desync.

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

    .set GX_LINES, 0xA8
    .set GX_LINESTRIP, 0xB0
    .set GX_POINTS, 0xB8
    .set GX_QUADS, 0x80

    # character_data: shape records, each followed by its points, then a zero word.
    .macro shape kind, width, count, color
    .byte \kind, \width, \count, 0        # GX shape, line width / point size, points
    .long \color
    .endm

    # The same in a color for whose it is: `shade` is which of whose_shades'
    # colors. A code that uses it sets SHADES, how many colors each of
    # whose_shades' rows has: a row for yours, then one for an opponent's.
    .macro shaded kind, width, count, shade
    .byte \kind, \width, \count, 1
    .long 4 * \shade
    .endm

    .macro point x, y
    .float \x, \y
    .endm

    # The shapes after this are only drawn on one stage, by its external ID.
    .macro only_on stage
    .byte ONLY_ON_RECORD, 0, 0, \stage
    .endm
    .set ONLY_ON_RECORD, 1           # where a shape has its GX shape

    # For the platforms (src/edge_cancels.h's EdgeCancel_Platforms).
    .set GrColl_CheckIfLineEnabled, 0x80054ED8
    .set OFST_R13_COLL_STAGE, -0x51EC   # CollDataStage
    .set OFST_R13_COLL_LINES, -0x51E4   # CollLine array, 8 bytes each: its CollLineDesc
    .set OFST_R13_COLL_VERTS, -0x51E8   # CollVert array, 0x18 bytes each: where it is now at 0x8

    # For the kill line.
    .set Stage_GetBlastzoneRight, 0x80224B38  # in f1
    .set Stage_GetBlastzoneLeft, 0x80224B50
    .set Stage_GetBlastzoneBottom, 0x80224B80

    # kill_line_data: KILL_ROWS rows of Xs, each how big they are, from one to the
    # next, half of what's between them, how far over the blast zone and line width.
    .set KILL_ROWS, 2
    .set KILL_SIZE, 0x0
    .set KILL_STEP, 0x4
    .set KILL_SPACE, 0x8
    .set KILL_UP, 0xC
    .set KILL_WIDTH, 0x10
    .set KILL_ROW_SIZE, 0x14

    .macro kill_point x, y
    stfs \x, 0(r26)
    stfs \y, 0(r26)
    stfs f0, 0(r26)
    stw r4, 0(r26)
    .endm

    .set PLAYER_COUNT, 6
    .set STAGE_COUNT, 6
    .set SHADE_ROWS, 2

    # For whose it is.
    .set PlayerBlock_LoadSlotType, 0x8003241C  # 0 human, 1 CPU
    .set PLAYER_BLOCKS, 0x80453080
    .set PLAYER_BLOCK_SIZE, 0xE90
    .set PLAYER_TEAM, 0x47
    .set TEAMS_MATCH, 0x8046DB70     # the match's teams flag
    .set SCENE, 0x80479D30           # major, pending, previous, minor
    .set SCENE_ONLINE_IN_GAME, 0x0208  # Slippi's online match: major 8, minor 2
    .set OFST_R13_ODB_ADDR, -0x49E4  # Slippi's online data buffer, its first byte the local port

    # Data table offsets
    .set D_ZERO, 0x00
    .set D_LEFT, 0x04                # outward from the left ledge
    .set D_RIGHT, 0x08               # and from the right one
    .set D_KIND, 0x0C
    .set D_STAGES, 0x10              # STAGE_COUNT x (external ID, left line, right line, pad)
    .ifdef SHADES
    .set D_SHADES, 0x28              # whose_shades
    .set D_SHAPES, D_SHADES + (SHADE_ROWS * 4 * SHADES)  # character_data
    .else
    .set D_SHAPES, 0x28              # character_data
    .endif

    # Draw's frame: each ledge's (x, y, z), then which way is out from it.
    .set LEDGES, 0x10
    .set LEDGE_SIZE, 0x10
    .set LEDGE_OUT, 0xC
    .set SHADE_ROW, 0x30             # whose row of whose_shades
    .set EDGE_SHAPES, 0x34           # with PLATFORMS, the shapes for these two edges

#############################
## Match start: create GObj
#############################
    stwu r1, -0x90(r1)
    stw r0, 0x8(r1)                  # Keep r0, LR and r3-r31 for the native code:
    mflr r0                          # some hooks sit where r0 is live.
    stw r0, 0xC(r1)
    stmw r3, 0x10(r1)

    li r3, 0
    li r4, 7
    li r5, 0
    branchl r12, GObj_Create
    cmpwi r3, 0
    beq StartExit
    bl GetDraw                       # LR = Draw; GetDraw continues to StartExit.

#########################################
## GX callback: void Draw(GOBJ *, int pass)
#########################################
Draw:
    .ifdef BEHIND
    cmpwi r4, 0
    .else
    cmpwi r4, 2
    .endif
    bnelr
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -0x50(r1)
    stmw r26, 0x38(r1)

    bl DataTable
    mflr r31

    .ifdef SHADES
    # r29 = you: online the local player's port, or else the human player's on
    # the lowest port (PLAYER_COUNT with none).
    lis r3, SCENE @ha
    lwz r3, SCENE @l(r3)
    rlwinm r3, r3, 8, 16, 31         # minor << 8 | major
    cmpwi r3, SCENE_ONLINE_IN_GAME
    bne Offline
    lwz r3, OFST_R13_ODB_ADDR(r13)
    cmpwi r3, 0
    beq Offline
    lbz r29, 0x0(r3)
    b HaveYou
Offline:
    li r29, 0
FindYou:
    mr r3, r29
    branchl r12, PlayerBlock_LoadSlotType
    cmpwi r3, 0
    beq HaveYou
    addi r29, r29, 1
    cmpwi r29, PLAYER_COUNT
    blt FindYou
HaveYou:
    li r28, -1                       # r28 = whose row, once someone's found
    .endif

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
    .ifdef SHADES
    bne NextPlayer
    # Yours, or your teammate's: that's whose it is. An opponent's may still
    # turn out to be yours too, on a later port.
    cmpw r30, r29
    beq Yours
    li r28, 1
    cmpwi r29, PLAYER_COUNT
    bge NextPlayer
    lis r3, TEAMS_MATCH @ha
    lbz r3, TEAMS_MATCH @l(r3)
    cmpwi r3, 0
    beq NextPlayer
    lis r5, (PLAYER_BLOCKS + PLAYER_TEAM) @h
    ori r5, r5, (PLAYER_BLOCKS + PLAYER_TEAM) @l
    mulli r3, r30, PLAYER_BLOCK_SIZE
    lbzx r3, r3, r5
    mulli r4, r29, PLAYER_BLOCK_SIZE
    lbzx r4, r4, r5
    cmpw r3, r4
    bne NextPlayer
Yours:
    li r28, 0
    b FoundFighter
    .else
    beq FoundFighter
    .endif
NextPlayer:
    addi r30, r30, 1
    cmpwi r30, PLAYER_COUNT
    blt FindFighter
    .ifdef SHADES
    cmpwi r28, 0
    blt DrawExit
    .else
    b DrawExit
    .endif
FoundFighter:
    .ifdef SHADES
    mulli r3, r28, 4 * SHADES
    addi r3, r3, D_SHADES
    add r3, r3, r31
    stw r3, SHADE_ROW(r1)
    .endif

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
    .ifdef PLATFORMS
    li r30, 0                        # r30 = the next floor line to look at
    addi r3, r31, D_SHAPES
BothEdges:
    stw r3, EDGE_SHAPES(r1)
    .endif
    addi r29, r1, LEDGES             # r29 = this ledge
Ledge:
    .ifdef PLATFORMS
    lwz r28, EDGE_SHAPES(r1)
    .else
    addi r28, r31, D_SHAPES          # r28 = this shape
    .endif
Shape:
    lbz r3, 0x0(r28)
    cmpwi r3, 0
    beq NextLedge
    .ifdef ONLY_ON
    cmpwi r3, ONLY_ON_RECORD
    bne AnyStage
    branchl r12, Stage_GetExternalID
    lbz r4, 0x3(r28)
    addi r28, r28, 4
    cmpw r3, r4
    beq Shape
    b NextLedge
AnyStage:
    .endif
    lbz r27, 0x2(r28)                # r27 = points left
    mr r4, r27
    lbz r5, 0x1(r28)
    bl Begin
    lwz r4, 0x4(r28)                 # color
    .ifdef SHADES
    lbz r3, 0x3(r28)
    cmpwi r3, 0
    beq HaveColor
    lwz r3, SHADE_ROW(r1)            # or the offset of its shade
    lwzx r4, r3, r4
HaveColor:
    .endif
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

    .ifdef PLATFORMS
    # Then the same at the next platform's edges: every level one-way platform
    # that's there now, where it is now (Fountain of Dreams' move), but Randall,
    # who's narrower.
NextPlatform:
    lwz r3, OFST_R13_COLL_STAGE(r13)
    cmpwi r3, 0
    beq EndPlatforms
    lwz r3, 0xC(r3)                  # how many lines
    cmpw r30, r3
    bge EndPlatforms
    mr r28, r30
    addi r30, r30, 1
    lwz r3, OFST_R13_COLL_LINES(r13)
    cmpwi r3, 0
    beq EndPlatforms
    slwi r4, r28, 3
    lwzx r27, r3, r4                 # r27 = its CollLineDesc
    cmpwi r27, 0
    beq NextPlatform
    lbz r3, 0xD(r27)
    andi. r3, r3, 0x11               # disabled, floor
    cmpwi r3, 0x01
    bne NextPlatform
    lbz r3, 0xE(r27)
    andi. r3, r3, 0x01               # one-way
    beq NextPlatform
    mr r3, r28
    branchl r12, GrColl_CheckIfLineEnabled
    cmpwi r3, 0
    beq NextPlatform
    lwz r5, OFST_R13_COLL_STAGE(r13)
    lwz r5, 0x4(r5)                  # how many vertices
    lwz r6, OFST_R13_COLL_VERTS(r13)
    cmpwi r6, 0
    beq EndPlatforms
    lha r3, 0x0(r27)
    lha r4, 0x2(r27)
    cmplw r3, r5
    bge NextPlatform
    cmplw r4, r5
    bge NextPlatform
    mulli r3, r3, 0x18
    mulli r4, r4, 0x18
    add r3, r3, r6
    add r4, r4, r6
    lfs f1, 0x8(r3)                  # its left end,
    lfs f2, 0xC(r3)
    lfs f3, 0x8(r4)                  # and its right one
    lfs f4, 0xC(r4)
    fcmpo cr0, f1, f3
    ble InOrder
    fmr f0, f1
    fmr f1, f3
    fmr f3, f0
InOrder:
    fsubs f5, f3, f1
    lfs f6, (PlatformLimits - DataTable - 4)(r31)
    fcmpo cr0, f5, f6
    blt NextPlatform
    fsubs f5, f2, f4
    fabs f5, f5
    lfs f6, (PlatformLimits - DataTable)(r31)
    fcmpo cr0, f5, f6
    bgt NextPlatform
    stfs f1, LEDGES(r1)
    stfs f2, LEDGES + 4(r1)
    stfs f3, LEDGES + LEDGE_SIZE(r1)
    stfs f2, LEDGES + LEDGE_SIZE + 4(r1)
    addi r3, r31, PlatformLimits - DataTable + 4
    b BothEdges
EndPlatforms:
    .endif

    .ifdef KILL_LINE
    # Then Xs all along the bottom blast zone, where it's too late to up-B: big
    # ones, and a row of tiny ones for the line over them
    # (src/recovery_spots.h's RecoverySpots_DrawKillLine).
    addi r28, r31, KillLine - DataTable - 4  # r28 = this row
    li r30, KILL_ROWS
KillRow:
    branchl r12, Stage_GetBlastzoneLeft
    stfs f1, LEDGES(r1)
    branchl r12, Stage_GetBlastzoneBottom
    stfs f1, LEDGES + 4(r1)
    branchl r12, Stage_GetBlastzoneRight
    lfs f0, LEDGES(r1)
    fsubs f1, f1, f0
    lfs f0, KILL_STEP(r28)
    fdivs f1, f1, f0
    fctiwz f1, f1
    stfd f1, LEDGES + 8(r1)
    lwz r27, LEDGES + 0xC(r1)        # how many
    cmpwi r27, 0
    ble NextKillRow
    li r3, GX_LINES
    slwi r4, r27, 2
    lwz r5, KILL_WIDTH(r28)
    bl Begin
    lwz r4, SHADE_ROW(r1)
    lwz r4, 4 * KILL_LINE(r4)        # color
    lfs f0, D_ZERO(r31)
    lfs f1, LEDGES(r1)
    lfs f2, LEDGES + 4(r1)
    lfs f3, KILL_SIZE(r28)
    lfs f5, KILL_STEP(r28)
    lfs f6, KILL_SPACE(r28)
    lfs f7, KILL_UP(r28)
    fadds f1, f1, f6                 # its left,
    fadds f2, f2, f7                 # its bottom
    fadds f4, f2, f3                 # and its top
Kill:
    fadds f6, f1, f3
    kill_point f1, f2
    kill_point f6, f4
    kill_point f1, f4
    kill_point f6, f2
    fadds f1, f1, f5
    subic. r27, r27, 1
    bgt Kill
NextKillRow:
    addi r28, r28, KILL_ROW_SIZE
    subic. r30, r30, 1
    bgt KillRow
    .endif

DrawExit:
    lmw r26, 0x38(r1)
    lwz r0, 0x54(r1)
    addi r1, r1, 0x50
    mtlr r0
    blr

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
    .ifdef SHADES
    whose_shades
    .endif
    character_data
    .ifdef PLATFORMS
PlatformLimits:
    .float 20.0                      # EDGE_CANCEL_WIDTH: at least this wide,
    .float 0.5                       # and this level
    platform_data
    .endif
    .ifdef KILL_LINE
KillLine:
    kill_line_data
    .endif

GetDraw:
    mflr r4                          # Draw
    .ifdef BEHIND
    li r5, 4                         # GX link 4: before the fighters
    .else
    li r5, 5                         # GX link 5: world overlays
    .endif
    li r6, 0
    branchl r12, GObj_AddGXLink      # r3 still holds the new GObj

StartExit:
    lmw r3, 0x10(r1)
    lwz r0, 0xC(r1)
    mtlr r0
    lwz r0, 0x8(r1)
    addi r1, r1, 0x90
    original_instruction
