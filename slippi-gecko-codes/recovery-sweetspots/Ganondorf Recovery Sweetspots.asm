    # To be inserted at 8016e80c
    # Ganondorf Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 25
    .set BEHIND, 1
    .set SHADES, 4

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x46BEFFFF
    .long 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 20.5350, -58.9000
    point 29.4350, -33.0000
    shaded GX_POINTS, 42, 1, 0
    point 20.5350, -58.9000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.8350, -19.5000
    point 9.8350, -14.5000
    point 4.8350, -14.5000
    point 9.8350, -19.5000
    shaded GX_LINES, 12, 20, 1
    point 0.0000, 3.1000
    point 3.0000, 3.1000
    point 5.1000, 3.1000
    point 8.1000, 3.1000
    point 10.2000, 3.1000
    point 13.2000, 3.1000
    point 15.3000, 3.1000
    point 18.3000, 3.1000
    point 20.4000, 3.1000
    point 23.4000, 3.1000
    point 25.5000, 3.1000
    point 28.5000, 3.1000
    point 30.6000, 3.1000
    point 33.6000, 3.1000
    point 35.7000, 3.1000
    point 38.7000, 3.1000
    point 40.8000, 3.1000
    point 43.8000, 3.1000
    point 45.9000, 3.1000
    point 48.9000, 3.1000
    shaded GX_LINES, 12, 32, 2
    point 0.0000, -38.1000
    point 0.5000, -38.1000
    point 1.4867, -38.1000
    point 1.9867, -38.1000
    point 2.9733, -38.1000
    point 3.4733, -38.1000
    point 4.4600, -38.1000
    point 4.9600, -38.1000
    point 5.9467, -38.1000
    point 6.4467, -38.1000
    point 7.4333, -38.1000
    point 7.9333, -38.1000
    point 8.9200, -38.1000
    point 9.4200, -38.1000
    point 10.4066, -38.1000
    point 10.9066, -38.1000
    point 11.8933, -38.1000
    point 12.3933, -38.1000
    point 13.3800, -38.1000
    point 13.8800, -38.1000
    point 14.8666, -38.1000
    point 15.3666, -38.1000
    point 16.3533, -38.1000
    point 16.8533, -38.1000
    point 17.8400, -38.1000
    point 18.3400, -38.1000
    point 19.3266, -38.1000
    point 19.8266, -38.1000
    point 20.8133, -38.1000
    point 21.3133, -38.1000
    point 22.3000, -38.1000
    point 22.8000, -38.1000
    shaded GX_LINES, 12, 14, 2
    point 0.0000, -7.3000
    point 0.5000, -7.3000
    point 1.4167, -7.3000
    point 1.9167, -7.3000
    point 2.8333, -7.3000
    point 3.3333, -7.3000
    point 4.2500, -7.3000
    point 4.7500, -7.3000
    point 5.6667, -7.3000
    point 6.1667, -7.3000
    point 7.0833, -7.3000
    point 7.5833, -7.3000
    point 8.5000, -7.3000
    point 9.0000, -7.3000
    shaded GX_LINES, 24, 2, 3
    point 48.6000, 41.2000
    point 63.3000, 41.2000
    .long 0                          # end
    .endm

    .macro original_instruction
    cmpwi r3, 0
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
