/* One relocatable C2 body at the fighter GX callback's fifth instruction
 * (0x80080E28, mr r28,r3), wrapping the rest of the fighter draw, one
 * instruction after Smash Attack Timing's (0x80080E24). The callback has made
 * its 160-byte frame and saved r27-r31 in it by then, whether the game called
 * it or another code's wrapper did. It hasn't changed those registers yet, so
 * this gives the frame back as it is, and native_draw makes it again. The
 * simulation hook (tick.S) calls entry + 4. Only GOT/data pointers need
 * relocating. */
.section .entry,"ax"
.global blob_start, reloc_done, reloc_offset, reloc_count, native_draw
blob_start:
    b draw_entry
    b tick_entry
reloc_done: .long 0
reloc_offset: .long 0
reloc_count: .long 0

draw_entry:
    addi r1,r1,160 /* The caller's frame, with the return address at 4(r1). */
    stwu r1,-16(r1)
    bl relocate
    bl gecko_draw /* r3 and r4 pass straight through */
    lwz r0,20(r1)
    addi r1,r1,16
    mtlr r0
    blr

tick_entry:
    mflr r0
    stw r0,4(r1)
    stwu r1,-16(r1)
    bl relocate
    bl gecko_tick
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

/* The callback's prologue up to the hook, its displaced mr, then the
 * unmodified rest of it from 0x80080E2C, which returns here. */
native_draw:
    mflr r0
    stw r0,4(r1)
    stwu r1,-160(r1)
    stmw r27,140(r1)
    mr r28,r3
    lis r12,0x8008
    ori r12,r12,0x0e2c
    mtctr r12
    bctr
