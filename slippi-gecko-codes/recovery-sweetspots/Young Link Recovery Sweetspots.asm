    # To be inserted at 80030698
    # Young Link Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 20
    .set BEHIND, 1
    .set SHADES, 5

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x50FFFFFF, 0x9BB4FFFF, 0xBEE1FFFF, 0x6A7E8FFF, 0x4682FFFF
    .long 0xFFB9AFFF, 0xFF82A5FF, 0xFFD2DCFF, 0x8F767BFF, 0xFF4646FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 22, 0
    point 0.0000, 3.0000
    point 3.0000, 3.0000
    point 4.9900, 3.0000
    point 7.9900, 3.0000
    point 9.9800, 3.0000
    point 12.9800, 3.0000
    point 14.9700, 3.0000
    point 17.9700, 3.0000
    point 19.9600, 3.0000
    point 22.9600, 3.0000
    point 24.9500, 3.0000
    point 27.9500, 3.0000
    point 29.9400, 3.0000
    point 32.9400, 3.0000
    point 34.9300, 3.0000
    point 37.9300, 3.0000
    point 39.9200, 3.0000
    point 42.9200, 3.0000
    point 44.9100, 3.0000
    point 47.9100, 3.0000
    point 49.9000, 3.0000
    point 52.9000, 3.0000
    shaded GX_LINES, 12, 42, 1
    point 0.0000, -40.8000
    point 0.5000, -40.8000
    point 1.5250, -40.8000
    point 2.0250, -40.8000
    point 3.0500, -40.8000
    point 3.5500, -40.8000
    point 4.5750, -40.8000
    point 5.0750, -40.8000
    point 6.1000, -40.8000
    point 6.6000, -40.8000
    point 7.6250, -40.8000
    point 8.1250, -40.8000
    point 9.1500, -40.8000
    point 9.6500, -40.8000
    point 10.6750, -40.8000
    point 11.1750, -40.8000
    point 12.2000, -40.8000
    point 12.7000, -40.8000
    point 13.7250, -40.8000
    point 14.2250, -40.8000
    point 15.2500, -40.8000
    point 15.7500, -40.8000
    point 16.7750, -40.8000
    point 17.2750, -40.8000
    point 18.3000, -40.8000
    point 18.8000, -40.8000
    point 19.8250, -40.8000
    point 20.3250, -40.8000
    point 21.3500, -40.8000
    point 21.8500, -40.8000
    point 22.8750, -40.8000
    point 23.3750, -40.8000
    point 24.4000, -40.8000
    point 24.9000, -40.8000
    point 25.9250, -40.8000
    point 26.4250, -40.8000
    point 27.4500, -40.8000
    point 27.9500, -40.8000
    point 28.9750, -40.8000
    point 29.4750, -40.8000
    point 30.5000, -40.8000
    point 31.0000, -40.8000
    shaded GX_LINES, 12, 16, 1
    point 0.0000, -6.6000
    point 0.5000, -6.6000
    point 1.5000, -6.6000
    point 2.0000, -6.6000
    point 3.0000, -6.6000
    point 3.5000, -6.6000
    point 4.5000, -6.6000
    point 5.0000, -6.6000
    point 6.0000, -6.6000
    point 6.5000, -6.6000
    point 7.5000, -6.6000
    point 8.0000, -6.6000
    point 9.0000, -6.6000
    point 9.5000, -6.6000
    point 10.5000, -6.6000
    point 11.0000, -6.6000
    shaded GX_LINES, 8, 2, 2
    point 44.1000, -6.7000
    point 41.4000, -11.0000
    shaded GX_LINES, 8, 2, 3
    point 41.4000, -11.0000
    point 30.3000, -20.5000
    shaded GX_LINES, 12, 2, 4
    point 32.5000, -62.4000
    point 39.7000, -59.9000
    shaded GX_POINTS, 42, 1, 4
    point 32.5000, -62.4000
    shaded GX_LINES, 12, 2, 4
    point 39.7000, -59.9000
    point 47.7000, -51.9000
    shaded GX_LINES, 12, 2, 4
    point 47.7000, -51.9000
    point 54.9000, -40.0000
    shaded GX_LINES, 12, 2, 4
    point 54.9000, -40.0000
    point 62.1000, -23.7000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.0000, -17.5000
    point 9.0000, -12.5000
    point 4.0000, -12.5000
    point 9.0000, -17.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    li r5, 0
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
