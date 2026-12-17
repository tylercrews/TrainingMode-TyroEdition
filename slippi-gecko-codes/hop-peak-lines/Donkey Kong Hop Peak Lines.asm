    # To be inserted at 801a1140
    # Donkey Kong Hop Peak Lines for vanilla NTSC 1.02 Melee / Slippi.
    # While Donkey Kong is in the match on a legal stage, draws a sky
    # blue line in short dashes at the top of Donkey Kong at a short
    # hop's peak, and a gray one in long dashes at a full hop's, over
    # the main floor and each platform as far past its ends as Donkey
    # Kong drifts by the hop's peak, then a light red dotted one at the
    # top of Donkey Kong at the highest double jump's peak, from a full
    # hop's apex off the highest floor, as far past its ends as Donkey
    # Kong can drift by then. Written by scripts/hop_peak_lines.py from
    # the ISO; the drawing is shared in hop-peak-lines.inc.

    .set FIGHTER_KIND, 3
    .set HIGHESTS, 1

    .macro character_data
    .float 42.289614                # short hop: the top of the character at its peak
    .float 64.471550                # full hop
    .float 86.542303                # highest double jump: from the full hop's apex
    .float 16.000000                # how far the short hop's lines go past each floor's ends: its drift by its peak
    .float 28.000000                # the full hop's
    .float 52.000000                # how far it goes past the highest floor's ends: a full hop's drift, then the double jump's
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
    addi r5, r3, -23336
    .endm

    .include "hop-peak-lines.inc"
