    # To be inserted at 8016e7ec
    # Kirby Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 4
    .set BEHIND, 1
    .set SHADES, 3

    # The shades each player's are drawn in: ports 1 to 4, then any other.
    .macro port_shades
    .long 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF
    .long 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF
    .long 0xFFC800FF, 0xFFFF9BFF, 0xE6BE64FF
    .long 0x32C846FF, 0xB4FFAAFF, 0x64DCA0FF
    .long 0xA0A0A0FF, 0xE6E6E6FF, 0xAAAABEFF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 6.0000, -54.0000
    point 6.0000, -5.8000
    shaded GX_POINTS, 42, 1, 0
    point 6.0000, -54.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 3.5000, -11.0000
    point 8.5000, -6.0000
    point 3.5000, -6.0000
    point 8.5000, -11.0000
    shaded GX_LINES, 12, 20, 1
    point 0.0000, 4.3000
    point 3.0000, 4.3000
    point 5.2111, 4.3000
    point 8.2111, 4.3000
    point 10.4222, 4.3000
    point 13.4222, 4.3000
    point 15.6333, 4.3000
    point 18.6333, 4.3000
    point 20.8445, 4.3000
    point 23.8445, 4.3000
    point 26.0556, 4.3000
    point 29.0556, 4.3000
    point 31.2667, 4.3000
    point 34.2667, 4.3000
    point 36.4778, 4.3000
    point 39.4778, 4.3000
    point 41.6889, 4.3000
    point 44.6889, 4.3000
    point 46.9000, 4.3000
    point 49.9000, 4.3000
    shaded GX_LINES, 12, 36, 2
    point 0.0000, -36.5000
    point 0.5000, -36.5000
    point 1.5000, -36.5000
    point 2.0000, -36.5000
    point 3.0000, -36.5000
    point 3.5000, -36.5000
    point 4.5000, -36.5000
    point 5.0000, -36.5000
    point 6.0000, -36.5000
    point 6.5000, -36.5000
    point 7.5000, -36.5000
    point 8.0000, -36.5000
    point 9.0000, -36.5000
    point 9.5000, -36.5000
    point 10.5000, -36.5000
    point 11.0000, -36.5000
    point 12.0000, -36.5000
    point 12.5000, -36.5000
    point 13.5000, -36.5000
    point 14.0000, -36.5000
    point 15.0000, -36.5000
    point 15.5000, -36.5000
    point 16.5000, -36.5000
    point 17.0000, -36.5000
    point 18.0000, -36.5000
    point 18.5000, -36.5000
    point 19.5000, -36.5000
    point 20.0000, -36.5000
    point 21.0000, -36.5000
    point 21.5000, -36.5000
    point 22.5000, -36.5000
    point 23.0000, -36.5000
    point 24.0000, -36.5000
    point 24.5000, -36.5000
    point 25.5000, -36.5000
    point 26.0000, -36.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    li r3, 64
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
