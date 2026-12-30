/* Injected in ifStatus_802F6EA4 (0x802F6F74), which makes the big messages, on
 * the instruction that gets a message's model just before HSD_JObjLoadJoint
 * loads it. r27 is the message's entry in ifStatus_803F9628 and r4 its model.
 * Everything volatile is free: the call is next, and only r3 goes into it.
 *
 * Ready is message 3 and GO! message 4. This sets the opacity of each of their
 * materials. GO!'s texture and one of Ready's take their alpha from the texture
 * alone (TEX_ALPHAMAP_BLEND, all the way), so theirs become
 * TEX_ALPHAMAP_MODULATE, which multiplies the two, like the rest already are.
 * Everything in them is drawn with blending as it is. Running it again on the
 * same model changes nothing. */
.text
.global _start
_start:
    lwz r3,0(r4) /* original instruction: the root joint */
    lis r5,0x803f
    ori r5,r5,0x96a0 /* message 3's entry */
    subf r5,r5,r27
    cmplwi r5,40 /* or the one after it */
    beq 0f
    cmplwi r5,0
    bne 9f
0:  lis r10,OPACITY@h
    ori r10,r10,OPACITY@l
    li r11,3
    lwz r5,8(r3) /* The pieces are the root's children, with none of their own. */
1:  cmplwi r5,0
    beq 9f
    lwz r6,16(r5) /* Its display objects. */
2:  cmplwi r6,0
    beq 5f
    lwz r7,8(r6) /* The material object: its textures at 8, its material at 12. */
    lwz r8,12(r7)
    stw r10,12(r8)
    lwz r8,8(r7)
3:  cmplwi r8,0
    beq 4f
    lwz r9,64(r8)
    rlwimi r9,r11,20,8,11
    stw r9,64(r8)
    lwz r8,4(r8)
    b 3b
4:  lwz r6,4(r6)
    b 2b
5:  lwz r5,12(r5)
    b 1b
9:
