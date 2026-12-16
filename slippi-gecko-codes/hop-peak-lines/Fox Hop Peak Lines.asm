    # To be inserted at 8016e740
    # Fox Hop Peak Lines for vanilla NTSC 1.02 Melee / Slippi. While Fox
    # is in the match on a legal stage, draws a sky blue line in short
    # dashes where the highest laser of Fox's short hop flies, and a
    # gray one in long dashes for a full hop, over the main floor and
    # each platform as far past its ends as Fox drifts by the hop's
    # peak, then a light red dotted one where the highest double jump's
    # laser flies, from a full hop's apex off the highest floor, as far
    # past its ends as Fox can drift by then. Written by
    # scripts/hop_peak_lines.py from the ISO; the drawing is shared in
    # hop-peak-lines.inc.

    .set FIGHTER_KIND, 1
    .set HIGHESTS, 1

    .macro character_data
    .float 20.197140                # short hop: B on frame 2 shoots from 10.6500 up, laser 9.5471 over TopN
    .float 40.827142                # full hop: B on frame 8 shoots from 31.2800 up
    .float 81.031146                # highest double jump: from the full hop's 31.2800 apex, rises 40.2040
    .float 8.160000                 # how far the short hop's lines go past each floor's ends: its drift by its peak
    .float 13.139999                # the full hop's
    .float 29.000000                # how far it goes past the highest floor's ends: a full hop's drift, then the double jump's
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
    mr r31, r3
    .endm

    .include "hop-peak-lines.inc"
