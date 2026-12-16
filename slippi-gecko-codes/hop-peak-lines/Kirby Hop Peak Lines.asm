    # To be inserted at 801a1144
    # Kirby Hop Peak Lines for vanilla NTSC 1.02 Melee / Slippi. While
    # Kirby is in the match on a legal stage, draws a sky blue line in
    # short dashes at the top of Kirby at a short hop's peak, and a gray
    # one in long dashes at a full hop's, over the main floor and each
    # platform as far past its ends as Kirby drifts by the hop's peak,
    # then five light red dotted ones at the top of Kirby at the peak of
    # each jump in the air, the first from a full hop's apex off the
    # highest floor and each next from the last one's, sparser each
    # time, each as far past that floor's ends as Kirby can drift by its
    # peak. Written by scripts/hop_peak_lines.py from the ISO; the
    # drawing is shared in hop-peak-lines.inc.

    .set FIGHTER_KIND, 4
    .set HIGHESTS, 5

    .macro character_data
    .float 25.359091                # short hop: the top of the character at its peak
    .float 38.859091                # full hop
    .float 62.526153                # jump 1 in the air: from the full hop's apex
    .float 85.997550                # jump 2: from jump 1's apex
    .float 103.319037               # jump 3: from jump 2's apex
    .float 117.230265               # jump 4: from jump 3's apex
    .float 127.097839               # jump 5: from jump 4's apex
    .float 15.239998                # how far the short hop's lines go past each floor's ends: its drift by its peak
    .float 19.920002                # the full hop's
    .float 34.716003                # how far jump 1's goes past the highest floor's ends: a full hop's drift, then its
    .float 49.512001                # jump 2's: and its drift too
    .float 62.436001                # jump 3's: and its drift too
    .float 74.112000                # jump 4's: and its drift too
    .float 83.916000                # jump 5's: and its drift too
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
    lis r3, -32696
    .endm

    .include "hop-peak-lines.inc"
