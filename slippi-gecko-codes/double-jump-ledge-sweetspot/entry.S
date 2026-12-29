/* One relocatable C2 body at InitializePause's first instruction (0x801A1134).
 * Only StartMelee calls it (0x8016E890), once per match, after the stage and
 * players are loaded. It takes no arguments. It runs the whole native function
 * (whose later instructions the per-character Hop Peak Lines codes hook, which
 * run as they would without this), then creates the lines' GObj, and returns
 * to StartMelee, whose next call takes no arguments either, so nothing uses
 * the return value. Only GOT/data pointers need relocating. */
.section .entry,"ax"
.global blob_start, reloc_done, reloc_offset, reloc_count
blob_start:
    b start_entry
reloc_done: .long 0
reloc_offset: .long 0
reloc_count: .long 0

start_entry:
    mflr r0
    stw r0,4(r1)
    stwu r1,-16(r1)
    bl native_initialize_pause
    bl relocate
    bl gecko_match_start
    lwz r0,20(r1)
    addi r1,r1,16
    mtlr r0
    blr

relocate:
    mflr r12
    bl 1f
1:  mflr r11
    addi r11,r11,-(1b-blob_start)
    lwz r10,reloc_done-blob_start(r11) /* Where the pointers are for: 0 as built. Slippi saves */
    subf. r0,r10,r11                   /* this memory into replays, and playback puts it somewhere else. */
    beq 3f
    stw r11,reloc_done-blob_start(r11)
    lwz r10,reloc_offset-blob_start(r11)
    add r10,r10,r11
    lwz r9,reloc_count-blob_start(r11)
    cmpwi r9,0
    beq 3f
    mtctr r9
0:  lwz r9,0(r10)
    add r9,r9,r11
    lwz r8,0(r9)
    add r8,r8,r0
    stw r8,0(r9)
    addi r10,r10,4
    bdnz 0b
3:  mtlr r12
    blr

/* The displaced mflr, then the unmodified InitializePause from its second
 * instruction. */
native_initialize_pause:
    mflr r0
    lis r12,0x801A
    ori r12,r12,0x1138
    mtctr r12
    bctr
