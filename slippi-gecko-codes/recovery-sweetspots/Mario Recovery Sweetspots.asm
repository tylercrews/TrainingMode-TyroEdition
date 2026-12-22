    # To be inserted at 8016e928
    # Mario Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 0
    .set BEHIND, 1

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shape GX_LINES, 12, 2, 0x1C6C94FF
    point 33.9750, -38.4000
    point 35.9750, -32.0000
    shape GX_POINTS, 42, 1, 0x1C6C94FF
    point 33.9750, -38.4000
    shape GX_LINES, 12, 2, 0x30C8FFFF
    point 23.7750, -45.3000
    point 26.7750, -39.7000
    shape GX_POINTS, 42, 1, 0x30C8FFFF
    point 23.7750, -45.3000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5750, -17.5000
    point 9.5750, -12.5000
    point 4.5750, -12.5000
    point 9.5750, -17.5000
    shape GX_LINES, 12, 22, 0x8DFF6EFF
    point 0.0000, -2.1000
    point 3.0000, -2.1000
    point 4.7500, -2.1000
    point 7.7500, -2.1000
    point 9.5000, -2.1000
    point 12.5000, -2.1000
    point 14.2500, -2.1000
    point 17.2500, -2.1000
    point 19.0000, -2.1000
    point 22.0000, -2.1000
    point 23.7500, -2.1000
    point 26.7500, -2.1000
    point 28.5000, -2.1000
    point 31.5000, -2.1000
    point 33.2500, -2.1000
    point 36.2500, -2.1000
    point 38.0000, -2.1000
    point 41.0000, -2.1000
    point 42.7500, -2.1000
    point 45.7500, -2.1000
    point 47.5000, -2.1000
    point 50.5000, -2.1000
    shape GX_LINES, 12, 44, 0xFF8C8CFF
    point 0.0000, -44.5000
    point 0.5000, -44.5000
    point 1.5286, -44.5000
    point 2.0286, -44.5000
    point 3.0571, -44.5000
    point 3.5571, -44.5000
    point 4.5857, -44.5000
    point 5.0857, -44.5000
    point 6.1143, -44.5000
    point 6.6143, -44.5000
    point 7.6429, -44.5000
    point 8.1429, -44.5000
    point 9.1714, -44.5000
    point 9.6714, -44.5000
    point 10.7000, -44.5000
    point 11.2000, -44.5000
    point 12.2286, -44.5000
    point 12.7286, -44.5000
    point 13.7571, -44.5000
    point 14.2571, -44.5000
    point 15.2857, -44.5000
    point 15.7857, -44.5000
    point 16.8143, -44.5000
    point 17.3143, -44.5000
    point 18.3429, -44.5000
    point 18.8429, -44.5000
    point 19.8714, -44.5000
    point 20.3714, -44.5000
    point 21.4000, -44.5000
    point 21.9000, -44.5000
    point 22.9286, -44.5000
    point 23.4286, -44.5000
    point 24.4572, -44.5000
    point 24.9572, -44.5000
    point 25.9857, -44.5000
    point 26.4857, -44.5000
    point 27.5143, -44.5000
    point 28.0143, -44.5000
    point 29.0429, -44.5000
    point 29.5429, -44.5000
    point 30.5714, -44.5000
    point 31.0714, -44.5000
    point 32.1000, -44.5000
    point 32.6000, -44.5000
    shape GX_LINES, 8, 2, 0xFF8C00FF
    point 17.2000, -27.8000
    point 31.3000, -27.8000
    shape GX_LINES, 8, 2, 0xFF8C00FF
    point 17.2000, -26.8000
    point 31.3000, -26.8000
    shape GX_LINES, 24, 2, 0xFFE000FF
    point 0.0000, -23.9000
    point 14.2000, -23.9000
    .long 0                          # end
    .endm

    .macro original_instruction
    addi r1, r1, 32
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
