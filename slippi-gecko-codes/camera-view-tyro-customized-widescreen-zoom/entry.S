/* One relocatable C2 body at 8002A74C, the shared end of the game's 8002A4AC,
 * where ../widescreen-zoomed-out/zoom.S hooks too. The match camera's draw
 * callback runs that function to copy the camera the game worked out into the
 * CObj it draws with, place and FOV included, so changing those never compounds.
 * r30 is the CObj. Only the replaced instruction and the function's epilogue
 * follow, which restore LR and every saved register from the stack, so nothing
 * here has to be kept. Only GOT/data pointers need relocating. */
.section .entry,"ax"
.global blob_start, reloc_done, reloc_offset, reloc_count
blob_start:
    b start_entry
reloc_done: .long 0
reloc_offset: .long 0
reloc_count: .long 0

start_entry:
    stwu r1,-16(r1)
    bl relocate
    mr r3,r30
    lwz r4,76(r1)               /* Who called 8002A4AC: 60(r1) before the stwu, */
    addis r4,r4,0x7FE3
    addi r4,r4,0x3128           /* and 801CCED8 is Fountain of Dreams' reflection, */
    cntlzw r4,r4                /* which draws the frame an extra time. */
    srwi r4,r4,5
    bl custom_zoom
    addi r1,r1,16
    lis r12,0x8002
    ori r12,r12,0xA750
    mtctr r12
    lwz r0,60(r1)               /* Replaced instruction */
    bctr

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
