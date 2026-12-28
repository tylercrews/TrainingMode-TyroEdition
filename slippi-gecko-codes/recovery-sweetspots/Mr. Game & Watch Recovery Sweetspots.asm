    # To be inserted at 800306a0
    # Mr. Game & Watch Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 24
    .set BEHIND, 1
    .set SHADES, 4

    # The shades each player's are drawn in: ports 1 to 4, then any other.
    .macro port_shades
    .long 0x8F2727FF, 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF
    .long 0x27498FFF, 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF
    .long 0x8F7000FF, 0xFFC800FF, 0xFFFF9BFF, 0xE6BE64FF
    .long 0x1C7027FF, 0x32C846FF, 0xB4FFAAFF, 0x64DCA0FF
    .long 0x5A5A5AFF, 0xA0A0A0FF, 0xE6E6E6FF, 0xAAAABEFF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 44.4900, -81.3000
    point 43.2900, -71.2000
    shaded GX_POINTS, 42, 1, 0
    point 44.4900, -81.3000
    shaded GX_LINES, 12, 2, 1
    point 16.1900, -90.6000
    point 18.9900, -80.8000
    shaded GX_POINTS, 42, 1, 1
    point 16.1900, -90.6000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5900, -17.5000
    point 9.5900, -12.5000
    point 4.5900, -12.5000
    point 9.5900, -17.5000
    shaded GX_LINES, 12, 22, 2
    point 0.0000, -0.4000
    point 3.0000, -0.4000
    point 4.9700, -0.4000
    point 7.9700, -0.4000
    point 9.9400, -0.4000
    point 12.9400, -0.4000
    point 14.9100, -0.4000
    point 17.9100, -0.4000
    point 19.8800, -0.4000
    point 22.8800, -0.4000
    point 24.8500, -0.4000
    point 27.8500, -0.4000
    point 29.8200, -0.4000
    point 32.8200, -0.4000
    point 34.7900, -0.4000
    point 37.7900, -0.4000
    point 39.7600, -0.4000
    point 42.7600, -0.4000
    point 44.7300, -0.4000
    point 47.7300, -0.4000
    point 49.7000, -0.4000
    point 52.7000, -0.4000
    shaded GX_LINES, 12, 50, 3
    point 0.0000, -44.5000
    point 0.5000, -44.5000
    point 1.4792, -44.5000
    point 1.9792, -44.5000
    point 2.9583, -44.5000
    point 3.4583, -44.5000
    point 4.4375, -44.5000
    point 4.9375, -44.5000
    point 5.9167, -44.5000
    point 6.4167, -44.5000
    point 7.3958, -44.5000
    point 7.8958, -44.5000
    point 8.8750, -44.5000
    point 9.3750, -44.5000
    point 10.3541, -44.5000
    point 10.8541, -44.5000
    point 11.8333, -44.5000
    point 12.3333, -44.5000
    point 13.3125, -44.5000
    point 13.8125, -44.5000
    point 14.7916, -44.5000
    point 15.2916, -44.5000
    point 16.2708, -44.5000
    point 16.7708, -44.5000
    point 17.7500, -44.5000
    point 18.2500, -44.5000
    point 19.2291, -44.5000
    point 19.7291, -44.5000
    point 20.7083, -44.5000
    point 21.2083, -44.5000
    point 22.1875, -44.5000
    point 22.6875, -44.5000
    point 23.6666, -44.5000
    point 24.1666, -44.5000
    point 25.1458, -44.5000
    point 25.6458, -44.5000
    point 26.6250, -44.5000
    point 27.1250, -44.5000
    point 28.1041, -44.5000
    point 28.6041, -44.5000
    point 29.5833, -44.5000
    point 30.0833, -44.5000
    point 31.0625, -44.5000
    point 31.5625, -44.5000
    point 32.5416, -44.5000
    point 33.0416, -44.5000
    point 34.0208, -44.5000
    point 34.5208, -44.5000
    point 35.5000, -44.5000
    point 36.0000, -44.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    stw r31, 20(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
