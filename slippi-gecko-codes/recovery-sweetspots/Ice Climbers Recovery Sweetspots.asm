    # To be inserted at 800306a4
    # Ice Climbers Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 10
    .set BEHIND, 1
    .set SHADES, 4

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x50FFFFFF, 0x9BB4FFFF, 0x46BEFFFF, 0x4682FFFF
    .long 0xFFB9AFFF, 0xFF82A5FF, 0xFF8264FF, 0xFF4646FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 20, 0
    point 0.0000, 0.4000
    point 3.0000, 0.4000
    point 5.1778, 0.4000
    point 8.1778, 0.4000
    point 10.3556, 0.4000
    point 13.3556, 0.4000
    point 15.5333, 0.4000
    point 18.5333, 0.4000
    point 20.7111, 0.4000
    point 23.7111, 0.4000
    point 25.8889, 0.4000
    point 28.8889, 0.4000
    point 31.0667, 0.4000
    point 34.0667, 0.4000
    point 36.2445, 0.4000
    point 39.2445, 0.4000
    point 41.4222, 0.4000
    point 44.4222, 0.4000
    point 46.6000, 0.4000
    point 49.6000, 0.4000
    shaded GX_LINES, 12, 42, 1
    point 0.0000, -48.0000
    point 0.5000, -48.0000
    point 1.5200, -48.0000
    point 2.0200, -48.0000
    point 3.0400, -48.0000
    point 3.5400, -48.0000
    point 4.5600, -48.0000
    point 5.0600, -48.0000
    point 6.0800, -48.0000
    point 6.5800, -48.0000
    point 7.6000, -48.0000
    point 8.1000, -48.0000
    point 9.1200, -48.0000
    point 9.6200, -48.0000
    point 10.6400, -48.0000
    point 11.1400, -48.0000
    point 12.1600, -48.0000
    point 12.6600, -48.0000
    point 13.6800, -48.0000
    point 14.1800, -48.0000
    point 15.2000, -48.0000
    point 15.7000, -48.0000
    point 16.7200, -48.0000
    point 17.2200, -48.0000
    point 18.2400, -48.0000
    point 18.7400, -48.0000
    point 19.7600, -48.0000
    point 20.2600, -48.0000
    point 21.2800, -48.0000
    point 21.7800, -48.0000
    point 22.7999, -48.0000
    point 23.2999, -48.0000
    point 24.3199, -48.0000
    point 24.8199, -48.0000
    point 25.8399, -48.0000
    point 26.3399, -48.0000
    point 27.3599, -48.0000
    point 27.8599, -48.0000
    point 28.8799, -48.0000
    point 29.3799, -48.0000
    point 30.3999, -48.0000
    point 30.8999, -48.0000
    shaded GX_LINES, 12, 18, 1
    point 0.0000, -7.4000
    point 0.5000, -7.4000
    point 1.4375, -7.4000
    point 1.9375, -7.4000
    point 2.8750, -7.4000
    point 3.3750, -7.4000
    point 4.3125, -7.4000
    point 4.8125, -7.4000
    point 5.7500, -7.4000
    point 6.2500, -7.4000
    point 7.1875, -7.4000
    point 7.6875, -7.4000
    point 8.6250, -7.4000
    point 9.1250, -7.4000
    point 10.0625, -7.4000
    point 10.5625, -7.4000
    point 11.5000, -7.4000
    point 12.0000, -7.4000
    shaded GX_LINES, 24, 2, 2
    point 96.7000, -9.4000
    point 110.7000, -9.4000
    shaded GX_LINES, 12, 2, 3
    point 7.0000, -27.8000
    point 7.0000, 15.7000
    shaded GX_POINTS, 42, 1, 3
    point 7.0000, -27.8000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5000, -15.5000
    point 9.5000, -10.5000
    point 4.5000, -10.5000
    point 9.5000, -15.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    stw r30, 16(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
