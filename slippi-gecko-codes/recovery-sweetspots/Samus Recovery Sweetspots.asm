    # To be inserted at 8016e920
    # Samus Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 13
    .set BEHIND, 1
    .set SHADES, 5

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0xBEE1FFFF, 0x6A7E8FFF
    .long 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0xFFD2DCFF, 0x8F767BFF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 6.0150, -56.1000
    point 6.0150, -53.1000
    shaded GX_POINTS, 42, 1, 0
    point 6.0150, -56.1000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 3.5150, -12.5000
    point 8.5150, -7.5000
    point 3.5150, -7.5000
    point 8.5150, -12.5000
    shaded GX_LINES, 12, 20, 1
    point 0.0000, -0.6000
    point 3.0000, -0.6000
    point 4.9111, -0.6000
    point 7.9111, -0.6000
    point 9.8222, -0.6000
    point 12.8222, -0.6000
    point 14.7333, -0.6000
    point 17.7333, -0.6000
    point 19.6444, -0.6000
    point 22.6444, -0.6000
    point 24.5555, -0.6000
    point 27.5555, -0.6000
    point 29.4667, -0.6000
    point 32.4667, -0.6000
    point 34.3778, -0.6000
    point 37.3778, -0.6000
    point 39.2889, -0.6000
    point 42.2889, -0.6000
    point 44.2000, -0.6000
    point 47.2000, -0.6000
    shaded GX_LINES, 12, 48, 2
    point 0.0000, -38.8000
    point 0.5000, -38.8000
    point 1.4957, -38.8000
    point 1.9957, -38.8000
    point 2.9913, -38.8000
    point 3.4913, -38.8000
    point 4.4870, -38.8000
    point 4.9870, -38.8000
    point 5.9826, -38.8000
    point 6.4826, -38.8000
    point 7.4783, -38.8000
    point 7.9783, -38.8000
    point 8.9739, -38.8000
    point 9.4739, -38.8000
    point 10.4696, -38.8000
    point 10.9696, -38.8000
    point 11.9652, -38.8000
    point 12.4652, -38.8000
    point 13.4609, -38.8000
    point 13.9609, -38.8000
    point 14.9565, -38.8000
    point 15.4565, -38.8000
    point 16.4522, -38.8000
    point 16.9522, -38.8000
    point 17.9478, -38.8000
    point 18.4478, -38.8000
    point 19.4435, -38.8000
    point 19.9435, -38.8000
    point 20.9391, -38.8000
    point 21.4391, -38.8000
    point 22.4348, -38.8000
    point 22.9348, -38.8000
    point 23.9304, -38.8000
    point 24.4304, -38.8000
    point 25.4261, -38.8000
    point 25.9261, -38.8000
    point 26.9217, -38.8000
    point 27.4217, -38.8000
    point 28.4174, -38.8000
    point 28.9174, -38.8000
    point 29.9130, -38.8000
    point 30.4130, -38.8000
    point 31.4087, -38.8000
    point 31.9087, -38.8000
    point 32.9043, -38.8000
    point 33.4043, -38.8000
    point 34.4000, -38.8000
    point 34.9000, -38.8000
    shaded GX_LINES, 12, 14, 2
    point 0.0000, -4.6000
    point 0.5000, -4.6000
    point 1.5833, -4.6000
    point 2.0833, -4.6000
    point 3.1667, -4.6000
    point 3.6667, -4.6000
    point 4.7500, -4.6000
    point 5.2500, -4.6000
    point 6.3333, -4.6000
    point 6.8333, -4.6000
    point 7.9167, -4.6000
    point 8.4167, -4.6000
    point 9.5000, -4.6000
    point 10.0000, -4.6000
    shaded GX_LINES, 8, 2, 3
    point 58.3000, -9.5000
    point 55.6000, -13.8000
    shaded GX_LINES, 8, 2, 4
    point 55.6000, -13.8000
    point 44.5000, -23.3000
    .long 0                          # end
    .endm

    .macro original_instruction
    lwz r31, 28(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
