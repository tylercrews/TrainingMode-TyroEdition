    # To be inserted at 80030718
    # Jigglypuff Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 15
    .set BEHIND, 1
    .set SHADES, 3

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x50FFFFFF, 0x9BB4FFFF, 0x46BEFFFF
    .long 0xFFB9AFFF, 0xFF82A5FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 26, 0
    point 0.0000, -1.1000
    point 3.0000, -1.1000
    point 4.9083, -1.1000
    point 7.9083, -1.1000
    point 9.8167, -1.1000
    point 12.8167, -1.1000
    point 14.7250, -1.1000
    point 17.7250, -1.1000
    point 19.6333, -1.1000
    point 22.6333, -1.1000
    point 24.5417, -1.1000
    point 27.5417, -1.1000
    point 29.4500, -1.1000
    point 32.4500, -1.1000
    point 34.3583, -1.1000
    point 37.3583, -1.1000
    point 39.2667, -1.1000
    point 42.2667, -1.1000
    point 44.1750, -1.1000
    point 47.1750, -1.1000
    point 49.0833, -1.1000
    point 52.0833, -1.1000
    point 53.9916, -1.1000
    point 56.9916, -1.1000
    point 58.9000, -1.1000
    point 61.9000, -1.1000
    shaded GX_LINES, 12, 48, 1
    point 0.0000, -34.9000
    point 0.5000, -34.9000
    point 1.5000, -34.9000
    point 2.0000, -34.9000
    point 3.0000, -34.9000
    point 3.5000, -34.9000
    point 4.5000, -34.9000
    point 5.0000, -34.9000
    point 6.0000, -34.9000
    point 6.5000, -34.9000
    point 7.5000, -34.9000
    point 8.0000, -34.9000
    point 9.0000, -34.9000
    point 9.5000, -34.9000
    point 10.5000, -34.9000
    point 11.0000, -34.9000
    point 12.0000, -34.9000
    point 12.5000, -34.9000
    point 13.5000, -34.9000
    point 14.0000, -34.9000
    point 15.0000, -34.9000
    point 15.5000, -34.9000
    point 16.5000, -34.9000
    point 17.0000, -34.9000
    point 18.0000, -34.9000
    point 18.5000, -34.9000
    point 19.5000, -34.9000
    point 20.0000, -34.9000
    point 21.0000, -34.9000
    point 21.5000, -34.9000
    point 22.5000, -34.9000
    point 23.0000, -34.9000
    point 24.0000, -34.9000
    point 24.5000, -34.9000
    point 25.5000, -34.9000
    point 26.0000, -34.9000
    point 27.0000, -34.9000
    point 27.5000, -34.9000
    point 28.5000, -34.9000
    point 29.0000, -34.9000
    point 30.0000, -34.9000
    point 30.5000, -34.9000
    point 31.5000, -34.9000
    point 32.0000, -34.9000
    point 33.0000, -34.9000
    point 33.5000, -34.9000
    point 34.5000, -34.9000
    point 35.0000, -34.9000
    shaded GX_LINES, 12, 14, 1
    point 0.0000, 0.3000
    point 0.5000, 0.3000
    point 1.4167, 0.3000
    point 1.9167, 0.3000
    point 2.8333, 0.3000
    point 3.3333, 0.3000
    point 4.2500, 0.3000
    point 4.7500, 0.3000
    point 5.6667, 0.3000
    point 6.1667, 0.3000
    point 7.0833, 0.3000
    point 7.5833, 0.3000
    point 8.5000, 0.3000
    point 9.0000, 0.3000
    shaded GX_LINES, 24, 2, 2
    point 29.1000, -17.2000
    point 40.1000, -17.2000
    .long 0                          # end
    .endm

    .macro original_instruction
    lwz r31, 20(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
