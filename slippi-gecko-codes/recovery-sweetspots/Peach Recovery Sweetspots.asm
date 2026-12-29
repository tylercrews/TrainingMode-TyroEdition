    # To be inserted at 8016e908
    # Peach Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 9
    .set BEHIND, 1
    .set SHADES, 6

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x27498FFF, 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x276A8FFF, 0x46BEFFFF
    .long 0x8F2727FF, 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0x8F4938FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 19.9000, -41.2000
    point 19.9000, -38.9000
    shaded GX_POINTS, 42, 1, 0
    point 19.9000, -41.2000
    shaded GX_LINES, 12, 2, 1
    point 9.3000, -44.0000
    point 9.9000, -41.7000
    shaded GX_POINTS, 42, 1, 1
    point 9.3000, -44.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 3.5000, -17.5000
    point 8.5000, -12.5000
    point 3.5000, -12.5000
    point 8.5000, -17.5000
    shaded GX_LINES, 12, 26, 2
    point 0.0000, 11.2000
    point 3.0000, 11.2000
    point 5.1833, 11.2000
    point 8.1833, 11.2000
    point 10.3667, 11.2000
    point 13.3667, 11.2000
    point 15.5500, 11.2000
    point 18.5500, 11.2000
    point 20.7333, 11.2000
    point 23.7333, 11.2000
    point 25.9167, 11.2000
    point 28.9167, 11.2000
    point 31.1000, 11.2000
    point 34.1000, 11.2000
    point 36.2833, 11.2000
    point 39.2833, 11.2000
    point 41.4667, 11.2000
    point 44.4667, 11.2000
    point 46.6500, 11.2000
    point 49.6500, 11.2000
    point 51.8333, 11.2000
    point 54.8333, 11.2000
    point 57.0167, 11.2000
    point 60.0167, 11.2000
    point 62.2000, 11.2000
    point 65.2000, 11.2000
    shaded GX_LINES, 12, 86, 3
    point 0.0000, -55.2000
    point 0.5000, -55.2000
    point 1.5095, -55.2000
    point 2.0095, -55.2000
    point 3.0190, -55.2000
    point 3.5190, -55.2000
    point 4.5286, -55.2000
    point 5.0286, -55.2000
    point 6.0381, -55.2000
    point 6.5381, -55.2000
    point 7.5476, -55.2000
    point 8.0476, -55.2000
    point 9.0571, -55.2000
    point 9.5571, -55.2000
    point 10.5667, -55.2000
    point 11.0667, -55.2000
    point 12.0762, -55.2000
    point 12.5762, -55.2000
    point 13.5857, -55.2000
    point 14.0857, -55.2000
    point 15.0952, -55.2000
    point 15.5952, -55.2000
    point 16.6047, -55.2000
    point 17.1047, -55.2000
    point 18.1143, -55.2000
    point 18.6143, -55.2000
    point 19.6238, -55.2000
    point 20.1238, -55.2000
    point 21.1333, -55.2000
    point 21.6333, -55.2000
    point 22.6428, -55.2000
    point 23.1428, -55.2000
    point 24.1523, -55.2000
    point 24.6523, -55.2000
    point 25.6619, -55.2000
    point 26.1619, -55.2000
    point 27.1714, -55.2000
    point 27.6714, -55.2000
    point 28.6809, -55.2000
    point 29.1809, -55.2000
    point 30.1904, -55.2000
    point 30.6904, -55.2000
    point 31.7000, -55.2000
    point 32.2000, -55.2000
    point 33.2095, -55.2000
    point 33.7095, -55.2000
    point 34.7190, -55.2000
    point 35.2190, -55.2000
    point 36.2285, -55.2000
    point 36.7285, -55.2000
    point 37.7380, -55.2000
    point 38.2380, -55.2000
    point 39.2476, -55.2000
    point 39.7476, -55.2000
    point 40.7571, -55.2000
    point 41.2571, -55.2000
    point 42.2666, -55.2000
    point 42.7666, -55.2000
    point 43.7761, -55.2000
    point 44.2761, -55.2000
    point 45.2856, -55.2000
    point 45.7856, -55.2000
    point 46.7952, -55.2000
    point 47.2952, -55.2000
    point 48.3047, -55.2000
    point 48.8047, -55.2000
    point 49.8142, -55.2000
    point 50.3142, -55.2000
    point 51.3237, -55.2000
    point 51.8237, -55.2000
    point 52.8333, -55.2000
    point 53.3333, -55.2000
    point 54.3428, -55.2000
    point 54.8428, -55.2000
    point 55.8523, -55.2000
    point 56.3523, -55.2000
    point 57.3618, -55.2000
    point 57.8618, -55.2000
    point 58.8713, -55.2000
    point 59.3713, -55.2000
    point 60.3809, -55.2000
    point 60.8809, -55.2000
    point 61.8904, -55.2000
    point 62.3904, -55.2000
    point 63.3999, -55.2000
    point 63.8999, -55.2000
    shaded GX_LINES, 12, 14, 3
    point 0.0000, -8.7000
    point 0.5000, -8.7000
    point 1.5833, -8.7000
    point 2.0833, -8.7000
    point 3.1667, -8.7000
    point 3.6667, -8.7000
    point 4.7500, -8.7000
    point 5.2500, -8.7000
    point 6.3333, -8.7000
    point 6.8333, -8.7000
    point 7.9167, -8.7000
    point 8.4167, -8.7000
    point 9.5000, -8.7000
    point 10.0000, -8.7000
    shaded GX_LINES, 24, 2, 4
    point 23.8000, 32.8000
    point 35.8000, 32.8000
    shaded GX_LINES, 24, 2, 5
    point 30.3000, 32.8000
    point 42.3000, 32.8000
    .long 0                          # end
    .endm

    .macro original_instruction
    rlwinm. r0, r0, 29, 31, 31
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
