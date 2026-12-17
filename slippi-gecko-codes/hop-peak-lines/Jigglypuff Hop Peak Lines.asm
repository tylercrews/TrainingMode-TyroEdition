    # To be inserted at 801a116c
    # Jigglypuff Hop Peak Lines for vanilla NTSC 1.02 Melee / Slippi.
    # While Jigglypuff is in the match on a legal stage, draws a sky
    # blue line in short dashes at the top of Jigglypuff at a short
    # hop's peak, and a gray one in long dashes at a full hop's, over
    # the main floor and each platform as far past its ends as
    # Jigglypuff drifts by the hop's peak, then five light red dotted
    # ones at the top of Jigglypuff at the peak of each jump in the air,
    # the first from a full hop's apex off the highest floor and each
    # next from the last one's, sparser each time, each as far past that
    # floor's ends as Jigglypuff can drift by its peak. Written by
    # scripts/hop_peak_lines.py from the ISO; the drawing is shared in
    # hop-peak-lines.inc.

    .set FIGHTER_KIND, 15
    .set HIGHESTS, 5

    .macro character_data
    .float 20.515985                # short hop: the top of the character at its peak
    .float 31.865353                # full hop
    .float 56.032991                # jump 1 in the air: from the full hop's apex
    .float 74.343481                # jump 2: from jump 1's apex
    .float 89.858506                # jump 3: from jump 2's apex
    .float 102.975794               # jump 4: from jump 3's apex
    .float 113.927094               # jump 5: from jump 4's apex
    .float 21.840004                # how far the short hop's lines go past each floor's ends: its drift by its peak
    .float 32.640007                # the full hop's
    .float 57.592007                # how far jump 1's goes past the highest floor's ends: a full hop's drift, then its
    .float 81.464005                # jump 2's: and its drift too
    .float 103.176003               # jump 3's: and its drift too
    .float 123.807999               # jump 4's: and its drift too
    .float 142.279999               # jump 5's: and its drift too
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
    stw r28, 16(r1)
    .endm

    .include "hop-peak-lines.inc"
