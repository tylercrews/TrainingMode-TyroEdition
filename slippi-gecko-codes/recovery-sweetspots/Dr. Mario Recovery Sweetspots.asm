    # To be inserted at 8016e92c
    # Dr. Mario Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 21
    .set BEHIND, 1
    .set SHADES, 5

    # The shades each player's are drawn in: ports 1 to 4, then any other.
    .macro port_shades
    .long 0x8F2727FF, 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0xD2285AFF
    .long 0x27498FFF, 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x0096C8FF
    .long 0x8F7000FF, 0xFFC800FF, 0xFFFF9BFF, 0xE6BE64FF, 0xD29B00FF
    .long 0x1C7027FF, 0x32C846FF, 0xB4FFAAFF, 0x64DCA0FF, 0x1E963CFF
    .long 0x5A5A5AFF, 0xA0A0A0FF, 0xE6E6E6FF, 0xAAAABEFF, 0x828282FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 33.9700, -43.5000
    point 35.8700, -37.1000
    shaded GX_POINTS, 42, 1, 0
    point 33.9700, -43.5000
    shaded GX_LINES, 12, 2, 1
    point 23.7700, -50.4000
    point 26.7700, -44.8000
    shaded GX_POINTS, 42, 1, 1
    point 23.7700, -50.4000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5700, -17.5000
    point 9.5700, -12.5000
    point 4.5700, -12.5000
    point 9.5700, -17.5000
    shaded GX_LINES, 12, 22, 2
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
    shaded GX_LINES, 12, 46, 3
    point 0.0000, -44.5000
    point 0.5000, -44.5000
    point 1.5045, -44.5000
    point 2.0045, -44.5000
    point 3.0091, -44.5000
    point 3.5091, -44.5000
    point 4.5136, -44.5000
    point 5.0136, -44.5000
    point 6.0182, -44.5000
    point 6.5182, -44.5000
    point 7.5227, -44.5000
    point 8.0227, -44.5000
    point 9.0273, -44.5000
    point 9.5273, -44.5000
    point 10.5318, -44.5000
    point 11.0318, -44.5000
    point 12.0364, -44.5000
    point 12.5364, -44.5000
    point 13.5409, -44.5000
    point 14.0409, -44.5000
    point 15.0455, -44.5000
    point 15.5455, -44.5000
    point 16.5500, -44.5000
    point 17.0500, -44.5000
    point 18.0546, -44.5000
    point 18.5546, -44.5000
    point 19.5591, -44.5000
    point 20.0591, -44.5000
    point 21.0637, -44.5000
    point 21.5637, -44.5000
    point 22.5682, -44.5000
    point 23.0682, -44.5000
    point 24.0728, -44.5000
    point 24.5728, -44.5000
    point 25.5773, -44.5000
    point 26.0773, -44.5000
    point 27.0818, -44.5000
    point 27.5818, -44.5000
    point 28.5864, -44.5000
    point 29.0864, -44.5000
    point 30.0909, -44.5000
    point 30.5909, -44.5000
    point 31.5955, -44.5000
    point 32.0955, -44.5000
    point 33.1000, -44.5000
    point 33.6000, -44.5000
    shaded GX_LINES, 8, 2, 4
    point 17.2000, -27.8000
    point 31.3000, -27.8000
    shaded GX_LINES, 8, 2, 4
    point 17.2000, -26.8000
    point 31.3000, -26.8000
    .long 0                          # end
    .endm

    .macro original_instruction
    mtlr r0
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
