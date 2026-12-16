    # To be inserted at 801a1164
    # Samus Hop Peak Lines for vanilla NTSC 1.02 Melee / Slippi. While
    # Samus is in the match on a legal stage, draws a sky blue line in
    # short dashes where the highest super missile of Samus's short hop
    # flies, from its apex, and a gray one in long dashes for a full
    # hop, over the main floor and each platform as far past its ends as
    # Samus drifts by the hop's peak, then a light red dotted one where
    # the highest double jump's super missile flies, from a full hop's
    # apex off the highest floor, as far past its ends as Samus can
    # drift by then. Written by scripts/hop_peak_lines.py from the ISO;
    # the drawing is shared in hop-peak-lines.inc.

    .set FIGHTER_KIND, 13
    .set HIGHESTS, 1

    .macro character_data
    .float 32.668604                # short hop: a super missile from its 22.7500 apex, 9.9186 over TopN
    .float 44.382600                # full hop: from its 34.4640 apex
    .float 70.506596                # highest double jump: from the full hop's apex, rises 26.1240
    .float 23.799997                # how far the short hop's lines go past each floor's ends: its drift by its peak
    .float 29.139994                # the full hop's
    .float 54.059994                # how far it goes past the highest floor's ends: a full hop's drift, then the double jump's
    .endm

    # External stage ID, platform lines (NO_LINE: none), main floor y at x = 0, its ends.
    .macro stage_data
    stage 2, 0x00, 0x01, 0x02, 0.002775, -63.347551, 63.347551          # Fountain of Dreams
    stage 3, 0x23, 0x24, 0xFF, 0.000000, -87.750000, 87.750000          # Pokemon Stadium
    stage 8, 0x01, 0x04, 0x05, 0.000000, -55.999999, 55.999999          # Yoshi's Story
    stage 28, 0x00, 0x01, 0x02, 0.008800, -77.271301, 77.271301         # Dream Land
    stage 31, 0x02, 0x03, 0x04, 0.000000, -68.400001, 68.400001         # Battlefield
    stage 32, 0xFF, 0xFF, 0xFF, 0.000000, -85.565697, 85.565697         # Final Destination
    .endm

    .macro original_instruction
    addi r3, r13, -29816
    .endm

    .include "hop-peak-lines.inc"
