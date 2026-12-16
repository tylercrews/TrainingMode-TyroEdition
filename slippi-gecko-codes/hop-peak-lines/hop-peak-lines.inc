    # Shared body of the Hop Peak Lines codes, one for each character. Each
    # character's .asm sets FIGHTER_KIND and HIGHESTS (its jumps in the air's
    # lines: 1, or Kirby's and Jigglypuff's 5), defines character_data (its
    # heights: the short hop's, the full hop's, then each jump in the air's;
    # then how far each of those goes past its floor's ends: the hops' past
    # each floor's, the jumps in the air's past the highest floor's),
    # stage_data (the legal stages) and original_instruction (the instruction
    # its hook replaces), then includes this file. scripts/hop_peak_lines.py
    # writes the .asm files from the ISO.
    #
    # Match start creates one GObj with a GX link 5 callback. Each frame,
    # while a fighter of FIGHTER_KIND is in the match on a legal stage, the
    # callback draws two dashed lines over the main floor and over each
    # platform: sky blue at a short hop's height, in short dashes close
    # together, and gray at a full hop's, in long dashes far apart. That's the
    # top of the character at the hop's peak (src/jump_lines.h's JumpTops), or
    # for Fox and Falco, where the highest laser the hop can shoot flies. Each
    # goes only as far past its floor's ends as the character drifts by the
    # hop's peak (T12: the events' HopReach, which scripts/hop_peak_lines.py
    # works out), flat at the floor's height (the events follow Yoshi's
    # Story's ramps and Fountain's lips, and stop at walls; these don't).
    # Lines of one hop and shade that meet, less than D_MERGE apart in height,
    # are one, as src/hop_reach.h's Hop_Merge draws them: side platforms'
    # lines meeting in the middle, for a character that drifts far. Each is
    # fitted to its ends, so a dash starts and ends it (src/peak_dashes.h's
    # PeakFit, PeakFitted). Each is darker over the main floor and lighter over
    # the top platform, Target Practice's shades (ShadedColor in
    # src/laser_lines.h). Above them all, a light red dotted
    # line at the highest double jump: from a full hop's apex off the highest
    # floor there is now (the top platform, Stadium's side ones, or the main
    # floor), as src/jump_lines.h's JumpLines_DrawHops draws it. It goes only
    # as far past that floor's ends (and past both of Stadium's side
    # platforms, which are as high) as the full hop and then the double jump
    # drift out by their peaks (T12: the character's reach, which
    # scripts/hop_peak_lines.py works out), cut to the blast zones. Kirby and
    # Jigglypuff get one for each of their five jumps in the air, each from
    # the last one's apex, each wider by its jump's drift, a V, and each in
    # its jump's dots (PeakDots), sparser and in groups for each next jump,
    # fitted to its ends so a dot or group marks each (PeakFit, PeakFitted).
    # The main floor's ends are the stage's (its base layout's on Stadium,
    # which only count while it's transformed and its platforms are off).
    # Platforms come from their live collision lines, so Fountain's lines
    # follow its side platforms and go while one is sunk into the stage, and a
    # platform whose line the game has turned off (Stadium's, during a
    # transformation) has none. The lines are depth tested without writing
    # depth (HSD_StateSetZMode keeps HSD's state cache in sync), as the Up-B
    # Overlay's gap fill is: fighters, items and anything else solid in front
    # of the plane they move in draw over them. Visual only: it never writes
    # game state, so it cannot desync. The same drawing as Target Practice's
    # and Grabs-ercise's Hop Peak Lines (src/targets.c, src/jump_lines.h).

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
    .set Stage_GetBlastzoneLeft, 0x80224B50
    .set Stage_GetBlastzoneRight, 0x80224B38
    .set GrColl_CheckIfLineEnabled, 0x80054ED8  # enabled and not hidden
    .set HSD_ClearVtxDesc, 0x8036C244
    .set GXSetCurrentMtx, 0x80341510
    .set COBJ_GetCurrent, 0x8036A288
    .set COBJ_GetViewingMtx, 0x803695F0
    .set GXLoadPosMtxImm, 0x80341494
    .set HSD_StateSetLineWidth, 0x80361A74
    .set HSD_SetupRenderMode, 0x8036199C
    .set HSD_StateSetZMode, 0x80361BB8
    .set GXSetVtxAttrFmt, 0x8033C414
    .set GXSetVtxDesc, 0x8033BF00
    .set HSD_StateSetCullMode, 0x80361AD8
    .set GXBegin, 0x8033D0DC

    .set CollLines, -0x51E4          # r13: CollLine[] (8 bytes each, its CollLineDesc first)
    .set CollVerts, -0x51E8          # r13: CollVert[] (0x18 bytes each, pos_curr at +8)
    .set GX_LINES, 0xA8
    .set LINE_WIDTH, 12              # 2 pixels, in sixths
    .set PLAYER_COUNT, 6
    .set STAGE_COUNT, 6
    .set STAGE_SIZE, 0x10
    .set PLATFORMS, 3
    .set NO_LINE, 0xFF

    # stage_data: external ID, PLATFORMS platform line IDs, main floor y, and
    # its ends.
    .macro stage id, first, second, third, main, left, right
    .byte \id, \first, \second, \third
    .float \main
    .float \left
    .float \right
    .endm

    # A PeakPattern (src/peak_dashes.h): each dash's length, how far apart
    # they (or their groups) start, how many in each group, and how far apart
    # those start.
    .macro pattern dash, every, group, apart
    .float \dash
    .float \every
    .long \group
    .float \apart
    .endm
    .set P_DASH, 0x0
    .set P_EVERY, 0x4
    .set P_GROUP, 0x8
    .set P_APART, 0xC
    .set P_SIZE, 0x10

    .if HIGHESTS != 1 && HIGHESTS != 5
    .error "HIGHESTS is 1, or Kirby's and Jigglypuff's 5"
    .endif

    # Data table offsets
    .set D_ZERO, 0x00
    .set D_HALF, 0x04
    .set D_MERGE, D_HALF             # .5, hop_reach.h's HOP_MERGE: lines and floors this close in height are as high
    .set D_SUNK, 0x08                # a platform closer than this to the main floor is sunk
    .set D_ONE, D_SUNK               # 1.0
    .set D_JOIN, 0x0C                # .05, hop_reach.h's HOP_JOIN: lines' ends this close meet
    .set D_KIND, 0x10
    .set D_COLORS, 0x14              # each shade's short hop line, then its full hop's
    .set D_DJ_COLOR, 0x2C            # the jumps in the air's lines
    .set D_PATTERNS, 0x30            # the short hop's dashes, then the full hop's,
    .set D_DOTS, D_PATTERNS + 2 * P_SIZE  # then each jump in the air's dots,
    .set D_HEIGHTS, D_DOTS + HIGHESTS * P_SIZE  # character_data, in the same order: the short hop's, the full hop's,
    .set D_HIGHEST, D_HEIGHTS + 8    # then each jump in the air's,
    .set D_REACHES, D_HIGHEST + HIGHESTS * 4  # then how far each of those goes past its floor's ends: the hops' past each floor's,
    .set D_REACH, D_REACHES + 8      # the jumps in the air's past the highest floor's
    .set D_STAGES, D_REACH + HIGHESTS * 4  # stage_data

    # A floor's shade: its colors' offset from D_COLORS.
    .set SHADE_DARK, 0x0             # the main floor
    .set SHADE_BASE, 0x8             # a side platform
    .set SHADE_LIGHT, 0x10           # the top platform

    # Draw's frame: each floor, its two lines, then the blast zones and the
    # main floor.
    .set FLOORS, 0x10                # 1 + PLATFORMS x (y, shade, left end x, right end x)
    .set FLOOR_SIZE, 0x10
    .set LINES, 0x50                 # two a floor x (left x, right x, y, its colors' offset from D_COLORS:
    .set LINE_SIZE, 0x10             # its floor's shade, plus 4 for the full hop's; -1 once merged into another)
    .set LEFT, 0xD0
    .set RIGHT, 0xD4
    .set MAIN_Y, 0xD8
    .set TOP_Y, 0xDC                 # the highest floor's y
    .set X0, 0xE0                    # and the leftmost and rightmost ends of the floors as high
    .set X1, 0xE4
    .set DRAW_SAVED, 0xE8            # r24 to r31
    .set DRAW_FRAME, 0x108

#############################
## Match start: create GObj
#############################
    stwu r1, -0x90(r1)
    stw r0, 0x8(r1)                  # Keep every register for the native code,
    mflr r0                          # r0, LR and CR included: one hook is the
    stw r0, 0xC(r1)                  # function's last blr.
    mfcr r0
    stw r0, 0x10(r1)
    stmw r3, 0x14(r1)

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
    cmpwi r4, 2
    bnelr
    mflr r0
    stw r0, 0x4(r1)
    stwu r1, -DRAW_FRAME(r1)
    stmw r24, DRAW_SAVED(r1)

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
    addi r30, r30, STAGE_SIZE
    subic. r4, r4, 1
    bgt FindStage
    b DrawExit
FoundStage:

    branchl r12, Stage_GetBlastzoneLeft
    stfs f1, LEFT(r1)
    branchl r12, Stage_GetBlastzoneRight
    stfs f1, RIGHT(r1)

    # The main floor first, darker, between the stage's ends for it.
    addi r29, r1, FLOORS             # r29 = the next floor
    li r25, 1                        # r25 = floors
    lfs f3, 0x4(r30)
    stfs f3, MAIN_Y(r1)
    stfs f3, TOP_Y(r1)
    stfs f3, 0x0(r29)
    li r3, SHADE_DARK
    stw r3, 0x4(r29)
    lfs f1, 0x8(r30)                 # its ends
    lfs f2, 0xC(r30)
    stfs f1, 0x8(r29)
    stfs f2, 0xC(r29)
    addi r29, r29, FLOOR_SIZE

    # Then each platform whose line is on, from its live vertices.
    li r28, 1                        # r28 = its byte in the stage's entry
Platform:
    lbzx r27, r30, r28               # r27 = its line
    cmpwi r27, NO_LINE
    beq NextPlatform
    mr r3, r27
    branchl r12, GrColl_CheckIfLineEnabled
    cmpwi r3, 0
    beq NextPlatform
    lwz r3, CollLines(r13)
    lwz r4, CollVerts(r13)
    cmpwi r3, 0
    beq NextPlatform
    cmpwi r4, 0
    beq NextPlatform
    slwi r5, r27, 3
    lwzx r5, r3, r5                  # CollLineDesc *
    cmpwi r5, 0
    beq NextPlatform
    lha r6, 0x0(r5)                  # its two vertices
    lha r7, 0x2(r5)
    mulli r6, r6, 0x18
    mulli r7, r7, 0x18
    add r6, r6, r4
    add r7, r7, r4
    lfs f1, 0x8(r6)                  # each end's x and y, where it is now
    lfs f2, 0xC(r6)
    lfs f3, 0x8(r7)
    lfs f4, 0xC(r7)
    fadds f5, f2, f4
    lfs f0, D_HALF(r31)
    fmuls f5, f5, f0                 # y at its middle
    lfs f0, MAIN_Y(r1)
    lfs f6, D_SUNK(r31)
    fadds f0, f0, f6
    fcmpo cr0, f5, f0
    blt NextPlatform                 # Sunk into the stage (Fountain's, hidden).
    lfs f0, D_ZERO(r31)
    li r26, SHADE_LIGHT              # r26 = its shade: lighter across the middle (the top platform),
    fcmpo cr0, f1, f0
    fcmpo cr1, f3, f0
    bge cr0, 0f
    blt cr1, SideFloor               # but with both ends left of the middle,
    b StoreFloor
0:  ble cr0, StoreFloor
    ble cr1, StoreFloor              # or both right of it, a side platform's.
SideFloor:
    li r26, SHADE_BASE
StoreFloor:
    fcmpo cr0, f1, f3                # Its ends, left first.
    ble 0f
    fmr f0, f1
    fmr f1, f3
    fmr f3, f0
0:  stfs f5, 0x0(r29)
    stw r26, 0x4(r29)
    stfs f1, 0x8(r29)
    stfs f3, 0xC(r29)
    addi r29, r29, FLOOR_SIZE
    addi r25, r25, 1
    lfs f0, TOP_Y(r1)
    fcmpo cr0, f5, f0
    ble NextPlatform
    stfs f5, TOP_Y(r1)               # The highest floor yet.
NextPlatform:
    addi r28, r28, 1
    cmpwi r28, PLATFORMS
    ble Platform

    # The leftmost and rightmost ends of the floors as high as the highest
    # (within D_MERGE: both of Stadium's side platforms), for the jumps in the
    # air's lines.
    lfs f1, RIGHT(r1)                # f1 = X0, f2 = X1
    lfs f2, LEFT(r1)
    lfs f3, TOP_Y(r1)
    lfs f0, D_MERGE(r31)
    fsubs f3, f3, f0
    mr r27, r25
    addi r29, r1, FLOORS
HighFloor:
    lfs f0, 0x0(r29)
    fcmpo cr0, f0, f3
    ble NextHighFloor
    lfs f0, 0x8(r29)
    fcmpo cr0, f0, f1
    bge 0f
    fmr f1, f0
0:  lfs f0, 0xC(r29)
    fcmpo cr0, f0, f2
    ble NextHighFloor
    fmr f2, f0
NextHighFloor:
    addi r29, r29, FLOOR_SIZE
    subic. r27, r27, 1
    bgt HighFloor
    stfs f1, X0(r1)
    stfs f2, X1(r1)

    # Each floor's two lines, the short hop's then the full hop's: at its
    # height plus the hop's, from its left end out as far as the hop drifts by
    # its peak to its right end out as far, in its shade.
    addi r29, r1, FLOORS
    addi r28, r1, LINES              # r28 = the next line
    mr r27, r25
LineFloor:
    li r3, 0                         # 0 the short hop's, 4 the full hop's
LineHop:
    addi r4, r3, D_REACHES
    lfsx f0, r31, r4                 # its drift
    lfs f1, 0x8(r29)
    fsubs f1, f1, f0
    lfs f2, 0xC(r29)
    fadds f2, f2, f0
    addi r4, r3, D_HEIGHTS
    lfsx f0, r31, r4
    lfs f3, 0x0(r29)
    fadds f3, f3, f0
    lwz r4, 0x4(r29)
    add r4, r4, r3                   # its colors' offset
    stfs f1, 0x0(r28)
    stfs f2, 0x4(r28)
    stfs f3, 0x8(r28)
    stw r4, 0xC(r28)
    addi r28, r28, LINE_SIZE
    addi r3, r3, 4
    cmpwi r3, 8
    blt LineHop
    addi r29, r29, FLOOR_SIZE
    subic. r27, r27, 1
    bgt LineFloor
    slwi r25, r25, 1                 # r25 = lines

    # Lines of one hop and shade less than D_MERGE apart in height that
    # overlap or meet (within D_JOIN) are one, from the leftmost end to the
    # rightmost, halfway between, until none are: src/hop_reach.h's Hop_Merge,
    # so side platforms' lines that meet in the middle are drawn as one.
Merge:
    li r9, 0                         # r9 = whether any were
    addi r29, r1, LINES              # r29 = each line,
    mr r27, r25
MergeA:
    lwz r3, 0xC(r29)
    cmpwi r3, 0
    blt NextA                        # (but one merged into another),
    addi r28, r29, LINE_SIZE         # r28 = each after it
    subi r8, r27, 1
MergeB:
    cmpwi r8, 0
    ble NextA
    lwz r4, 0xC(r28)
    cmpw r4, r3
    bne NextB                        # Another hop or shade, or merged.
    lfs f3, 0x8(r29)
    lfs f4, 0x8(r28)
    fsubs f0, f3, f4
    fabs f0, f0
    lfs f5, D_MERGE(r31)
    fcmpo cr0, f0, f5
    bge NextB                        # Too far apart in height.
    lfs f1, 0x0(r29)
    lfs f2, 0x4(r29)
    lfs f6, 0x0(r28)
    lfs f7, 0x4(r28)
    lfs f5, D_JOIN(r31)
    fadds f0, f7, f5
    fcmpo cr0, f1, f0
    bgt NextB                        # The first right of the other,
    fadds f0, f2, f5
    fcmpo cr0, f6, f0
    bgt NextB                        # or the other right of it.
    fcmpo cr0, f6, f1
    bge 0f
    stfs f6, 0x0(r29)
0:  fcmpo cr0, f7, f2
    ble 0f
    stfs f7, 0x4(r29)
0:  fadds f0, f3, f4
    lfs f5, D_HALF(r31)
    fmuls f0, f0, f5
    stfs f0, 0x8(r29)
    li r4, -1
    stw r4, 0xC(r28)
    li r9, 1
NextB:
    addi r28, r28, LINE_SIZE
    subi r8, r8, 1
    b MergeB
NextA:
    addi r29, r29, LINE_SIZE
    subic. r27, r27, 1
    bgt MergeA
    cmpwi r9, 0
    bne Merge

    # Count each line's dashes and each jump in the air's dots, for GXBegin.
    li r24, 0                        # r24 = vertices
    addi r29, r1, LINES
    mr r27, r25
CountLine:
    lwz r3, 0xC(r29)
    cmpwi r3, 0
    blt 0f
    bl Line
    li r5, 0
    bl Fitted
    add r24, r24, r3
0:  addi r29, r29, LINE_SIZE
    subic. r27, r27, 1
    bgt CountLine
    li r27, 0                        # r27 = each jump in the air's pattern's offset.
CountJump:
    addi r7, r27, D_DOTS
    add r7, r7, r31
    bl Span
    li r5, 0
    bl Fitted
    add r24, r24, r3
    addi r27, r27, P_SIZE
    cmpwi r27, HIGHESTS * P_SIZE
    blt CountJump
    mr r4, r24
    li r3, GX_LINES
    li r5, LINE_WIDTH
    bl Begin
    lis r26, 0xCC00
    ori r26, r26, 0x8000             # GX FIFO
    addi r29, r1, LINES
DrawLine:
    lwz r3, 0xC(r29)
    cmpwi r3, 0
    blt 0f
    addi r3, r3, D_COLORS
    lwzx r4, r31, r3                 # its color
    lfs f3, 0x8(r29)                 # its y
    bl Line
    li r5, 1
    bl Fitted
0:  addi r29, r29, LINE_SIZE
    subic. r25, r25, 1
    bgt DrawLine

    # Then each jump in the air's dotted line over the highest floor, as far
    # past its ends as the character drifts, in its jump's dots, fitted.
    li r27, 0                        # r27 = its pattern's offset from D_DOTS
    addi r28, r31, D_HIGHEST         # r28 = its height
Jump:
    addi r7, r27, D_DOTS
    add r7, r7, r31
    bl Span
    lfs f3, TOP_Y(r1)
    lfs f0, 0x0(r28)
    fadds f3, f3, f0
    lwz r4, D_DJ_COLOR(r31)
    li r5, 1
    bl Fitted
    addi r28, r28, 4
    addi r27, r27, P_SIZE
    cmpwi r27, HIGHESTS * P_SIZE
    blt Jump

DrawExit:
    lmw r24, DRAW_SAVED(r1)
    lwz r0, DRAW_FRAME + 4(r1)
    addi r1, r1, DRAW_FRAME
    mtlr r0
    blr

########################################################
## Line(r29 a line): its left end (f1), its right (f2)
## and its hop's dashes (r7), then Fit for them. A leaf,
## as Fit is: it uses only r7 to r9, f0 to f2, f4 and f10
## to f13.
########################################################
Line:
    lfs f1, 0x0(r29)
    lfs f2, 0x4(r29)
    lwz r7, 0xC(r29)
    rlwinm r7, r7, 2, 27, 27         # The full hop's 4 to P_SIZE, its shade dropped.
    addi r7, r7, D_PATTERNS
    add r7, r7, r31
    b Fit

########################################################
## Span(r27 jump, r7 its pattern): jump r27's line (its
## pattern's offset from D_DOTS, P_SIZE each), as
## src/jump_lines.h's JumpLines_DrawHops spans it: from
## the highest floors' ends (X0, X1) out as far as its
## reach (D_REACH), cut to the blast zones, then Fit for
## it. A leaf, as Fit is.
########################################################
Span:
    srwi r8, r27, 2                  # its reach's offset: P_SIZE is 0x10
    addi r8, r8, D_REACH
    lfsx f0, r31, r8
    lfs f1, X0(r1)
    fsubs f1, f1, f0                 # left: X0 - reach, no further than the blast zone
    lfs f4, LEFT(r1)
    fcmpo cr0, f1, f4
    bge 0f
    fmr f1, f4
0:  lfs f2, X1(r1)
    fadds f2, f2, f0                 # right: X1 + reach, the same
    lfs f4, RIGHT(r1)
    fcmpo cr0, f2, f4
    ble Fit
    fmr f2, f4

########################################################
## Fit(f1 left, f2 right, r7 pattern): src/peak_dashes.h's
## PeakFit for the line from left to right. Returns r9
## its gaps and f10 the space from one group's start to
## the next. Every line here is long enough for gaps, so
## PeakFit's stretch is never needed: each hop's line is
## at least a platform long, and each highest one more
## than two full hops' drift. A leaf: it uses only r8,
## r9, f0, f4 and f10 to f13.
########################################################
Fit:
    lfs f11, P_DASH(r7)              # f11 = unit: the dash, and each next one's start in a group
    lfs f0, P_APART(r7)
    lwz r8, P_GROUP(r7)
1:  subic. r8, r8, 1
    ble 2f
    fadds f11, f11, f0
    b 1b
2:  fsubs f12, f2, f1
    fsubs f12, f12, f11              # f12 = total - unit
    li r9, 0                         # r9 = gaps,
    lfs f10, D_ZERO(r31)             # f10 = the same, as a float
    fcmpo cr0, f12, f10
    ble FitDone                      # None unless total > unit.
    lfs f0, P_EVERY(r7)
    fdivs f13, f12, f0
    lfs f0, D_HALF(r31)
    fadds f13, f13, f0               # f13 = (total - unit) / every + .5,
    lfs f0, D_ONE(r31)
3:  fadds f4, f10, f0                # gaps = its whole part: the most that are
    fcmpo cr0, f4, f13               # no more than it.
    bgt 4f
    fmr f10, f4
    addi r9, r9, 1
    b 3b
4:  cmpwi r9, 0
    ble FitDone
    fdivs f13, f12, f10              # One fewer if each gap would be under half
    fsubs f13, f13, f11              # the pattern's (every - unit).
    lfs f4, P_EVERY(r7)
    fsubs f4, f4, f11
    lfs f0, D_HALF(r31)
    fmuls f4, f4, f0
    fcmpo cr0, f13, f4
    bge 5f
    lfs f0, D_ONE(r31)
    fsubs f10, f10, f0
    subi r9, r9, 1
5:  cmpwi r9, 0
    ble FitDone
    fdivs f10, f12, f10              # space = (total - unit) / gaps
    blr
FitDone:
    lfs f10, D_ZERO(r31)
    blr

########################################################
## Fitted(f1 left, f2 right, f3 y, r4 color, r5 draw,
## r7 pattern, r9 gaps, f10 space): src/peak_dashes.h's
## PeakFitted, with gaps. The pattern's group of dashes
## from left and from each space after it, gaps + 1 of
## them, each dash cut to the line, to the GX FIFO (r26)
## unless r5 is 0. Returns r3, how many vertices. A
## leaf: it uses only r3, r6, r8, r9, f0, f4, f5 and f7
## to f9.
########################################################
Fitted:
    li r3, 0
    li r6, 0                         # z: 0.0's bits
    fmr f4, f1                       # f4 = each group's start
    lfs f5, P_DASH(r7)
    lfs f9, P_APART(r7)
FitGroup:
    lwz r8, P_GROUP(r7)
    fmr f8, f4                       # f8 = each dash's start
FitDash:
    fmr f7, f8
    fcmpo cr0, f8, f1
    bge 0f
    fmr f7, f1
0:  fadds f0, f8, f5
    fcmpo cr0, f0, f2
    ble 0f
    fmr f0, f2
0:  fcmpo cr0, f7, f0
    bge SkipFitDash
    addi r3, r3, 2
    cmpwi r5, 0
    beq SkipFitDash
    stfs f7, 0(r26)
    stfs f3, 0(r26)
    stw r6, 0(r26)
    stw r4, 0(r26)
    stfs f0, 0(r26)
    stfs f3, 0(r26)
    stw r6, 0(r26)
    stw r4, 0(r26)
SkipFitDash:
    fadds f8, f8, f9
    subic. r8, r8, 1
    bgt FitDash
    fadds f4, f4, f10
    subic. r9, r9, 1
    bge FitGroup
    blr

########################################################
## Begin(r3 shape, r4 count, r5 line width): GFX_Start,
## depth tested without writing depth, as the Up-B
## Overlay's gap fill is: fighters, items and the stage's
## front hide the lines, and the background doesn't.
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
    lis r3, 0x6800
    ori r3, r3, 0x0002
    branchl r12, HSD_SetupRenderMode
    li r3, 1                         # compare on,
    li r4, 3                         # GX_LEQUAL,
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
    .float 0.5
    .float 1.0                       # SUNK_PLATFORM in src/targets.c
    .float 0.05                      # D_JOIN: HOP_JOIN in src/hop_reach.h
    .long FIGHTER_KIND
    # Training Mode's Sky Blue (78C8FF) and Gray (A0A0A0) at alpha 230,
    # premultiplied, in ShadedColor's shades: 3/5 of each channel over the
    # main floor, as they are over a side platform, then halfway to white
    # over the top platform.
    .long 0x406C8AE6                 # SHADE_DARK: sky blue
    .long 0x565656E6                 # gray
    .long 0x6CB4E6E6                 # SHADE_BASE: sky blue
    .long 0x909090E6                 # gray
    .long 0xA8CCE6E6                 # SHADE_LIGHT: sky blue
    .long 0xBABABAE6                 # gray
    .long 0xE69292E6                 # D_DJ_COLOR: red (FF4646, the Double Jump Lines default), SHADE_LIGHT
    pattern 3.0, 5.0, 1, 0.0         # PeakShortHop in src/peak_dashes.h
    pattern 6.0, 12.0, 1, 0.0        # PeakFullHop
    pattern 0.5, 1.5, 1, 0.0         # PeakDots: the first jump in the air's,
    .if HIGHESTS > 1
    pattern 0.5, 6.0, 2, 1.5         # then Kirby's and Jigglypuff's next four
    pattern 0.5, 10.0, 3, 1.5
    pattern 0.5, 15.0, 4, 1.5
    pattern 0.5, 20.0, 5, 1.5
    .endif
    character_data
    stage_data

GetDraw:
    mflr r4                          # Draw
    li r5, 5                         # GX link 5: world overlays
    li r6, 0
    branchl r12, GObj_AddGXLink      # r3 still holds the new GObj

StartExit:
    lmw r3, 0x14(r1)
    lwz r0, 0x10(r1)
    mtcr r0
    lwz r0, 0xC(r1)
    mtlr r0
    lwz r0, 0x8(r1)
    addi r1, r1, 0x90
    original_instruction
