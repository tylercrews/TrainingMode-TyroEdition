    # To be inserted at 80030690
    # Bowser Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 5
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
    point 0.0000, 7.0000
    point 3.0000, 7.0000
    point 4.9400, 7.0000
    point 7.9400, 7.0000
    point 9.8800, 7.0000
    point 12.8800, 7.0000
    point 14.8200, 7.0000
    point 17.8200, 7.0000
    point 19.7600, 7.0000
    point 22.7600, 7.0000
    point 24.7000, 7.0000
    point 27.7000, 7.0000
    point 29.6400, 7.0000
    point 32.6400, 7.0000
    point 34.5800, 7.0000
    point 37.5800, 7.0000
    point 39.5200, 7.0000
    point 42.5200, 7.0000
    point 44.4600, 7.0000
    point 47.4600, 7.0000
    point 49.4000, 7.0000
    point 52.4000, 7.0000
    shaded GX_LINES, 12, 42, 1
    point 0.0000, -44.1000
    point 0.5000, -44.1000
    point 1.4850, -44.1000
    point 1.9850, -44.1000
    point 2.9700, -44.1000
    point 3.4700, -44.1000
    point 4.4550, -44.1000
    point 4.9550, -44.1000
    point 5.9400, -44.1000
    point 6.4400, -44.1000
    point 7.4250, -44.1000
    point 7.9250, -44.1000
    point 8.9100, -44.1000
    point 9.4100, -44.1000
    point 10.3950, -44.1000
    point 10.8950, -44.1000
    point 11.8800, -44.1000
    point 12.3800, -44.1000
    point 13.3650, -44.1000
    point 13.8650, -44.1000
    point 14.8500, -44.1000
    point 15.3500, -44.1000
    point 16.3350, -44.1000
    point 16.8350, -44.1000
    point 17.8200, -44.1000
    point 18.3200, -44.1000
    point 19.3050, -44.1000
    point 19.8050, -44.1000
    point 20.7900, -44.1000
    point 21.2900, -44.1000
    point 22.2750, -44.1000
    point 22.7750, -44.1000
    point 23.7600, -44.1000
    point 24.2600, -44.1000
    point 25.2450, -44.1000
    point 25.7450, -44.1000
    point 26.7300, -44.1000
    point 27.2300, -44.1000
    point 28.2150, -44.1000
    point 28.7150, -44.1000
    point 29.7000, -44.1000
    point 30.2000, -44.1000
    shaded GX_LINES, 12, 18, 1
    point 0.0000, 2.8000
    point 0.5000, 2.8000
    point 1.5625, 2.8000
    point 2.0625, 2.8000
    point 3.1250, 2.8000
    point 3.6250, 2.8000
    point 4.6875, 2.8000
    point 5.1875, 2.8000
    point 6.2500, 2.8000
    point 6.7500, 2.8000
    point 7.8125, 2.8000
    point 8.3125, 2.8000
    point 9.3750, 2.8000
    point 9.8750, 2.8000
    point 10.9375, 2.8000
    point 11.4375, 2.8000
    point 12.5000, 2.8000
    point 13.0000, 2.8000
    shaded GX_LINES, 12, 2, 2
    point 20.1000, -42.8000
    point 23.1000, -42.4000
    shaded GX_POINTS, 42, 1, 2
    point 20.1000, -42.8000
    shaded GX_LINES, 12, 2, 2
    point 23.1000, -42.4000
    point 25.6000, -41.6000
    shaded GX_LINES, 12, 2, 2
    point 25.6000, -41.6000
    point 28.2000, -40.4000
    shaded GX_LINES, 12, 2, 2
    point 28.2000, -40.4000
    point 32.0000, -38.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 5.0000, -14.5000
    point 10.0000, -9.5000
    point 5.0000, -9.5000
    point 10.0000, -14.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    stw r0, 4(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
