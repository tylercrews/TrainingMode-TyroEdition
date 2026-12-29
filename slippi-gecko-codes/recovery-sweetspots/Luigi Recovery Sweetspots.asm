    # To be inserted at 8016e924
    # Luigi Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 17
    .set BEHIND, 1
    .set SHADES, 6

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x0096C8FF, 0x276A8FFF, 0x46BEFFFF
    .long 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0xD2285AFF, 0x8F4938FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 7.1800, -56.8000
    point 7.1800, -50.5000
    shaded GX_POINTS, 42, 1, 0
    point 7.1800, -56.8000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.6800, -17.5000
    point 9.6800, -12.5000
    point 4.6800, -12.5000
    point 9.6800, -17.5000
    shaded GX_LINES, 12, 20, 1
    point 0.0000, -6.9000
    point 3.0000, -6.9000
    point 5.1000, -6.9000
    point 8.1000, -6.9000
    point 10.2000, -6.9000
    point 13.2000, -6.9000
    point 15.3000, -6.9000
    point 18.3000, -6.9000
    point 20.4000, -6.9000
    point 23.4000, -6.9000
    point 25.5000, -6.9000
    point 28.5000, -6.9000
    point 30.6000, -6.9000
    point 33.6000, -6.9000
    point 35.7000, -6.9000
    point 38.7000, -6.9000
    point 40.8000, -6.9000
    point 43.8000, -6.9000
    point 45.9000, -6.9000
    point 48.9000, -6.9000
    shaded GX_LINES, 12, 48, 2
    point 0.0000, -50.6000
    point 0.5000, -50.6000
    point 1.5087, -50.6000
    point 2.0087, -50.6000
    point 3.0174, -50.6000
    point 3.5174, -50.6000
    point 4.5261, -50.6000
    point 5.0261, -50.6000
    point 6.0348, -50.6000
    point 6.5348, -50.6000
    point 7.5435, -50.6000
    point 8.0435, -50.6000
    point 9.0522, -50.6000
    point 9.5522, -50.6000
    point 10.5609, -50.6000
    point 11.0609, -50.6000
    point 12.0696, -50.6000
    point 12.5696, -50.6000
    point 13.5783, -50.6000
    point 14.0783, -50.6000
    point 15.0870, -50.6000
    point 15.5870, -50.6000
    point 16.5957, -50.6000
    point 17.0957, -50.6000
    point 18.1044, -50.6000
    point 18.6044, -50.6000
    point 19.6131, -50.6000
    point 20.1131, -50.6000
    point 21.1218, -50.6000
    point 21.6218, -50.6000
    point 22.6305, -50.6000
    point 23.1305, -50.6000
    point 24.1392, -50.6000
    point 24.6392, -50.6000
    point 25.6479, -50.6000
    point 26.1479, -50.6000
    point 27.1566, -50.6000
    point 27.6566, -50.6000
    point 28.6653, -50.6000
    point 29.1653, -50.6000
    point 30.1740, -50.6000
    point 30.6740, -50.6000
    point 31.6826, -50.6000
    point 32.1826, -50.6000
    point 33.1913, -50.6000
    point 33.6913, -50.6000
    point 34.7000, -50.6000
    point 35.2000, -50.6000
    shaded GX_LINES, 12, 18, 2
    point 0.0000, -5.5000
    point 0.5000, -5.5000
    point 1.4375, -5.5000
    point 1.9375, -5.5000
    point 2.8750, -5.5000
    point 3.3750, -5.5000
    point 4.3125, -5.5000
    point 4.8125, -5.5000
    point 5.7500, -5.5000
    point 6.2500, -5.5000
    point 7.1875, -5.5000
    point 7.6875, -5.5000
    point 8.6250, -5.5000
    point 9.1250, -5.5000
    point 10.0625, -5.5000
    point 10.5625, -5.5000
    point 11.5000, -5.5000
    point 12.0000, -5.5000
    shaded GX_LINES, 8, 2, 3
    point 30.9000, -31.6000
    point 45.3000, -31.6000
    shaded GX_LINES, 8, 2, 3
    point 30.9000, -30.6000
    point 45.3000, -30.6000
    shaded GX_LINES, 24, 2, 4
    point 46.1000, 37.1000
    point 60.4000, 37.1000
    shaded GX_LINES, 24, 2, 5
    point 61.0000, 34.1000
    point 75.3000, 34.1000
    .long 0                          # end
    .endm

    .macro original_instruction
    lwz r30, 24(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
