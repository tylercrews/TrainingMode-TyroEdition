    # To be inserted at 8016e8a0
    # Marth Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 18
    .set BEHIND, 1
    .set SHADES, 5

    # The shades each player's are drawn in: ports 1 to 4, then any other.
    .macro port_shades
    .long 0x8F2727FF, 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0xFF8264FF
    .long 0x27498FFF, 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x46BEFFFF
    .long 0x8F7000FF, 0xFFC800FF, 0xFFFF9BFF, 0xE6BE64FF, 0xFFEB32FF
    .long 0x1C7027FF, 0x32C846FF, 0xB4FFAAFF, 0x64DCA0FF, 0x82EB46FF
    .long 0x5A5A5AFF, 0xA0A0A0FF, 0xE6E6E6FF, 0xAAAABEFF, 0xBEBEBEFF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 31.8000, -62.0000
    point 37.5000, -51.4000
    shaded GX_POINTS, 42, 1, 0
    point 31.8000, -62.0000
    shaded GX_LINES, 12, 2, 1
    point 14.7000, -67.7000
    point 17.9000, -58.5000
    shaded GX_POINTS, 42, 1, 1
    point 14.7000, -67.7000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5000, -19.5000
    point 9.5000, -14.5000
    point 4.5000, -14.5000
    point 9.5000, -19.5000
    shaded GX_LINES, 12, 22, 2
    point 0.0000, -4.7000
    point 3.0000, -4.7000
    point 4.9200, -4.7000
    point 7.9200, -4.7000
    point 9.8400, -4.7000
    point 12.8400, -4.7000
    point 14.7600, -4.7000
    point 17.7600, -4.7000
    point 19.6800, -4.7000
    point 22.6800, -4.7000
    point 24.6000, -4.7000
    point 27.6000, -4.7000
    point 29.5200, -4.7000
    point 32.5200, -4.7000
    point 34.4400, -4.7000
    point 37.4400, -4.7000
    point 39.3600, -4.7000
    point 42.3600, -4.7000
    point 44.2800, -4.7000
    point 47.2800, -4.7000
    point 49.2000, -4.7000
    point 52.2000, -4.7000
    shaded GX_LINES, 12, 48, 3
    point 0.0000, -45.7000
    point 0.5000, -45.7000
    point 1.4783, -45.7000
    point 1.9783, -45.7000
    point 2.9565, -45.7000
    point 3.4565, -45.7000
    point 4.4348, -45.7000
    point 4.9348, -45.7000
    point 5.9131, -45.7000
    point 6.4131, -45.7000
    point 7.3913, -45.7000
    point 7.8913, -45.7000
    point 8.8696, -45.7000
    point 9.3696, -45.7000
    point 10.3478, -45.7000
    point 10.8478, -45.7000
    point 11.8261, -45.7000
    point 12.3261, -45.7000
    point 13.3044, -45.7000
    point 13.8044, -45.7000
    point 14.7826, -45.7000
    point 15.2826, -45.7000
    point 16.2609, -45.7000
    point 16.7609, -45.7000
    point 17.7392, -45.7000
    point 18.2392, -45.7000
    point 19.2174, -45.7000
    point 19.7174, -45.7000
    point 20.6957, -45.7000
    point 21.1957, -45.7000
    point 22.1740, -45.7000
    point 22.6740, -45.7000
    point 23.6522, -45.7000
    point 24.1522, -45.7000
    point 25.1305, -45.7000
    point 25.6305, -45.7000
    point 26.6087, -45.7000
    point 27.1087, -45.7000
    point 28.0870, -45.7000
    point 28.5870, -45.7000
    point 29.5653, -45.7000
    point 30.0653, -45.7000
    point 31.0435, -45.7000
    point 31.5435, -45.7000
    point 32.5218, -45.7000
    point 33.0218, -45.7000
    point 34.0000, -45.7000
    point 34.5000, -45.7000
    shaded GX_LINES, 24, 2, 4
    point 0.0000, -25.4000
    point 14.0000, -25.4000
    .long 0                          # end
    .endm

    .macro original_instruction
    lwz r12, 9472(r3)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
