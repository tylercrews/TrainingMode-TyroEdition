    # To be inserted at 8003068c
    # Donkey Kong Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 3
    .set BEHIND, 1
    .set SHADES, 3

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x50FFFFFF, 0x9BB4FFFF, 0x4682FFFF
    .long 0xFFB9AFFF, 0xFF82A5FF, 0xFF4646FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 22, 0
    point 0.0000, 1.0000
    point 3.0000, 1.0000
    point 5.0900, 1.0000
    point 8.0900, 1.0000
    point 10.1800, 1.0000
    point 13.1800, 1.0000
    point 15.2700, 1.0000
    point 18.2700, 1.0000
    point 20.3600, 1.0000
    point 23.3600, 1.0000
    point 25.4500, 1.0000
    point 28.4500, 1.0000
    point 30.5400, 1.0000
    point 33.5400, 1.0000
    point 35.6300, 1.0000
    point 38.6300, 1.0000
    point 40.7200, 1.0000
    point 43.7200, 1.0000
    point 45.8100, 1.0000
    point 48.8100, 1.0000
    point 50.9000, 1.0000
    point 53.9000, 1.0000
    shaded GX_LINES, 12, 54, 1
    point 0.0000, -46.6000
    point 0.5000, -46.6000
    point 1.4808, -46.6000
    point 1.9808, -46.6000
    point 2.9615, -46.6000
    point 3.4615, -46.6000
    point 4.4423, -46.6000
    point 4.9423, -46.6000
    point 5.9231, -46.6000
    point 6.4231, -46.6000
    point 7.4038, -46.6000
    point 7.9038, -46.6000
    point 8.8846, -46.6000
    point 9.3846, -46.6000
    point 10.3654, -46.6000
    point 10.8654, -46.6000
    point 11.8461, -46.6000
    point 12.3461, -46.6000
    point 13.3269, -46.6000
    point 13.8269, -46.6000
    point 14.8077, -46.6000
    point 15.3077, -46.6000
    point 16.2884, -46.6000
    point 16.7884, -46.6000
    point 17.7692, -46.6000
    point 18.2692, -46.6000
    point 19.2500, -46.6000
    point 19.7500, -46.6000
    point 20.7307, -46.6000
    point 21.2307, -46.6000
    point 22.2115, -46.6000
    point 22.7115, -46.6000
    point 23.6923, -46.6000
    point 24.1923, -46.6000
    point 25.1730, -46.6000
    point 25.6730, -46.6000
    point 26.6538, -46.6000
    point 27.1538, -46.6000
    point 28.1346, -46.6000
    point 28.6346, -46.6000
    point 29.6153, -46.6000
    point 30.1153, -46.6000
    point 31.0961, -46.6000
    point 31.5961, -46.6000
    point 32.5769, -46.6000
    point 33.0769, -46.6000
    point 34.0577, -46.6000
    point 34.5577, -46.6000
    point 35.5384, -46.6000
    point 36.0384, -46.6000
    point 37.0192, -46.6000
    point 37.5192, -46.6000
    point 38.5000, -46.6000
    point 39.0000, -46.6000
    shaded GX_LINES, 12, 22, 1
    point 0.0000, -0.2000
    point 0.5000, -0.2000
    point 1.4500, -0.2000
    point 1.9500, -0.2000
    point 2.9000, -0.2000
    point 3.4000, -0.2000
    point 4.3500, -0.2000
    point 4.8500, -0.2000
    point 5.8000, -0.2000
    point 6.3000, -0.2000
    point 7.2500, -0.2000
    point 7.7500, -0.2000
    point 8.7000, -0.2000
    point 9.2000, -0.2000
    point 10.1500, -0.2000
    point 10.6500, -0.2000
    point 11.6000, -0.2000
    point 12.1000, -0.2000
    point 13.0500, -0.2000
    point 13.5500, -0.2000
    point 14.5000, -0.2000
    point 15.0000, -0.2000
    shaded GX_LINES, 12, 2, 2
    point 63.8000, -40.2000
    point 75.0000, -36.8000
    shaded GX_POINTS, 42, 1, 2
    point 63.8000, -40.2000
    shaded GX_LINES, 12, 2, 2
    point 75.0000, -36.8000
    point 86.2000, -27.0000
    shaded GX_LINES, 12, 2, 2
    point 86.2000, -27.0000
    point 96.0000, -13.2000
    shaded GX_LINES, 12, 2, 2
    point 96.0000, -13.2000
    point 107.2000, 6.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 6.0000, -17.5000
    point 11.0000, -12.5000
    point 6.0000, -12.5000
    point 11.0000, -17.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    li r3, 16
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
