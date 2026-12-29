    # To be inserted at 8016e7f8
    # Roy Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 26
    .set BEHIND, 1
    .set SHADES, 5

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x27498FFF, 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x46BEFFFF
    .long 0x8F2727FF, 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 45.7050, -43.0000
    point 50.7050, -31.3000
    shaded GX_POINTS, 42, 1, 0
    point 45.7050, -43.0000
    shaded GX_LINES, 12, 2, 1
    point 17.3050, -60.8000
    point 19.2050, -50.8000
    shaded GX_POINTS, 42, 1, 1
    point 17.3050, -60.8000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.6050, -19.5000
    point 9.6050, -14.5000
    point 4.6050, -14.5000
    point 9.6050, -19.5000
    shaded GX_LINES, 12, 22, 2
    point 0.0000, 1.4000
    point 3.0000, 1.4000
    point 4.9200, 1.4000
    point 7.9200, 1.4000
    point 9.8400, 1.4000
    point 12.8400, 1.4000
    point 14.7600, 1.4000
    point 17.7600, 1.4000
    point 19.6800, 1.4000
    point 22.6800, 1.4000
    point 24.6000, 1.4000
    point 27.6000, 1.4000
    point 29.5200, 1.4000
    point 32.5200, 1.4000
    point 34.4400, 1.4000
    point 37.4400, 1.4000
    point 39.3600, 1.4000
    point 42.3600, 1.4000
    point 44.2800, 1.4000
    point 47.2800, 1.4000
    point 49.2000, 1.4000
    point 52.2000, 1.4000
    shaded GX_LINES, 12, 42, 3
    point 0.0000, -42.1000
    point 0.5000, -42.1000
    point 1.5200, -42.1000
    point 2.0200, -42.1000
    point 3.0400, -42.1000
    point 3.5400, -42.1000
    point 4.5600, -42.1000
    point 5.0600, -42.1000
    point 6.0800, -42.1000
    point 6.5800, -42.1000
    point 7.6000, -42.1000
    point 8.1000, -42.1000
    point 9.1200, -42.1000
    point 9.6200, -42.1000
    point 10.6400, -42.1000
    point 11.1400, -42.1000
    point 12.1600, -42.1000
    point 12.6600, -42.1000
    point 13.6800, -42.1000
    point 14.1800, -42.1000
    point 15.2000, -42.1000
    point 15.7000, -42.1000
    point 16.7200, -42.1000
    point 17.2200, -42.1000
    point 18.2400, -42.1000
    point 18.7400, -42.1000
    point 19.7600, -42.1000
    point 20.2600, -42.1000
    point 21.2800, -42.1000
    point 21.7800, -42.1000
    point 22.7999, -42.1000
    point 23.2999, -42.1000
    point 24.3199, -42.1000
    point 24.8199, -42.1000
    point 25.8399, -42.1000
    point 26.3399, -42.1000
    point 27.3599, -42.1000
    point 27.8599, -42.1000
    point 28.8799, -42.1000
    point 29.3799, -42.1000
    point 30.3999, -42.1000
    point 30.8999, -42.1000
    shaded GX_LINES, 12, 18, 3
    point 0.0000, -9.6000
    point 0.5000, -9.6000
    point 1.4375, -9.6000
    point 1.9375, -9.6000
    point 2.8750, -9.6000
    point 3.3750, -9.6000
    point 4.3125, -9.6000
    point 4.8125, -9.6000
    point 5.7500, -9.6000
    point 6.2500, -9.6000
    point 7.1875, -9.6000
    point 7.6875, -9.6000
    point 8.6250, -9.6000
    point 9.1250, -9.6000
    point 10.0625, -9.6000
    point 10.5625, -9.6000
    point 11.5000, -9.6000
    point 12.0000, -9.6000
    shaded GX_LINES, 24, 2, 4
    point 0.0000, -22.5000
    point 14.2000, -22.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    li r4, 0
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
