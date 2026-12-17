    # To be inserted at 801a12c0
    # Roy Hop Peak Lines for vanilla NTSC 1.02 Melee / Slippi. While Roy
    # is in the match on a legal stage, draws a sky blue line in short
    # dashes at the top of Roy at a short hop's peak, and a gray one in
    # long dashes at a full hop's, over the main floor and each platform
    # as far past its ends as Roy drifts by the hop's peak, then a light
    # red dotted one at the top of Roy at the highest double jump's
    # peak, from a full hop's apex off the highest floor, as far past
    # its ends as Roy can drift by then. Written by
    # scripts/hop_peak_lines.py from the ISO; the drawing is shared in
    # hop-peak-lines.inc.

    .set FIGHTER_KIND, 26
    .set HIGHESTS, 1

    .macro character_data
    .float 26.941976                # short hop: the top of the character at its peak
    .float 47.268138                # full hop
    .float 65.647390                # highest double jump: from the full hop's apex
    .float 13.545001                # how far the short hop's lines go past each floor's ends: its drift by its peak
    .float 21.750002                # the full hop's
    .float 40.700005                # how far it goes past the highest floor's ends: a full hop's drift, then the double jump's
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
    blr
    .endm

    .include "hop-peak-lines.inc"
