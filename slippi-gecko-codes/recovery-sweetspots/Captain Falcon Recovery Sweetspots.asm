    # To be inserted at 8016e8cc
    # Captain Falcon Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 2
    .set BEHIND, 1
    .set SHADES, 4

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x46BEFFFF
    .long 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 2, 0
    point 18.4350, -54.6000
    point 26.3350, -31.4000
    shaded GX_POINTS, 42, 1, 0
    point 18.4350, -54.6000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.0350, -19.5000
    point 9.0350, -14.5000
    point 4.0350, -14.5000
    point 9.0350, -19.5000
    shaded GX_LINES, 12, 22, 1
    point 0.0000, 4.8000
    point 3.0000, 4.8000
    point 4.8700, 4.8000
    point 7.8700, 4.8000
    point 9.7400, 4.8000
    point 12.7400, 4.8000
    point 14.6100, 4.8000
    point 17.6100, 4.8000
    point 19.4800, 4.8000
    point 22.4800, 4.8000
    point 24.3500, 4.8000
    point 27.3500, 4.8000
    point 29.2200, 4.8000
    point 32.2200, 4.8000
    point 34.0900, 4.8000
    point 37.0900, 4.8000
    point 38.9600, 4.8000
    point 41.9600, 4.8000
    point 43.8300, 4.8000
    point 46.8300, 4.8000
    point 48.7000, 4.8000
    point 51.7000, 4.8000
    shaded GX_LINES, 12, 42, 2
    point 0.0000, -43.5000
    point 0.5000, -43.5000
    point 1.4900, -43.5000
    point 1.9900, -43.5000
    point 2.9800, -43.5000
    point 3.4800, -43.5000
    point 4.4700, -43.5000
    point 4.9700, -43.5000
    point 5.9600, -43.5000
    point 6.4600, -43.5000
    point 7.4500, -43.5000
    point 7.9500, -43.5000
    point 8.9400, -43.5000
    point 9.4400, -43.5000
    point 10.4300, -43.5000
    point 10.9300, -43.5000
    point 11.9200, -43.5000
    point 12.4200, -43.5000
    point 13.4100, -43.5000
    point 13.9100, -43.5000
    point 14.9000, -43.5000
    point 15.4000, -43.5000
    point 16.3900, -43.5000
    point 16.8900, -43.5000
    point 17.8800, -43.5000
    point 18.3800, -43.5000
    point 19.3700, -43.5000
    point 19.8700, -43.5000
    point 20.8600, -43.5000
    point 21.3600, -43.5000
    point 22.3500, -43.5000
    point 22.8500, -43.5000
    point 23.8400, -43.5000
    point 24.3400, -43.5000
    point 25.3300, -43.5000
    point 25.8300, -43.5000
    point 26.8200, -43.5000
    point 27.3200, -43.5000
    point 28.3100, -43.5000
    point 28.8100, -43.5000
    point 29.8000, -43.5000
    point 30.3000, -43.5000
    shaded GX_LINES, 12, 14, 2
    point 0.0000, -8.7000
    point 0.5000, -8.7000
    point 1.4167, -8.7000
    point 1.9167, -8.7000
    point 2.8333, -8.7000
    point 3.3333, -8.7000
    point 4.2500, -8.7000
    point 4.7500, -8.7000
    point 5.6667, -8.7000
    point 6.1667, -8.7000
    point 7.0833, -8.7000
    point 7.5833, -8.7000
    point 8.5000, -8.7000
    point 9.0000, -8.7000
    shaded GX_LINES, 24, 2, 3
    point 58.2000, 41.2000
    point 71.3000, 41.2000
    .long 0                          # end
    .endm

    .macro original_instruction
    cmplwi r12, 0
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
