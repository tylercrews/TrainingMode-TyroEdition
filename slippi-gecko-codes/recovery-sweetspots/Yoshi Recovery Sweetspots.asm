    # To be inserted at 800306a8
    # Yoshi Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 14
    .set BEHIND, 1
    .set SHADES, 2

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x50FFFFFF, 0x9BB4FFFF
    .long 0xFFB9AFFF, 0xFF82A5FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 22, 0
    point 0.0000, 4.0000
    point 3.0000, 4.0000
    point 5.0700, 4.0000
    point 8.0700, 4.0000
    point 10.1400, 4.0000
    point 13.1400, 4.0000
    point 15.2100, 4.0000
    point 18.2100, 4.0000
    point 20.2800, 4.0000
    point 23.2800, 4.0000
    point 25.3500, 4.0000
    point 28.3500, 4.0000
    point 30.4200, 4.0000
    point 33.4200, 4.0000
    point 35.4900, 4.0000
    point 38.4900, 4.0000
    point 40.5600, 4.0000
    point 43.5600, 4.0000
    point 45.6300, 4.0000
    point 48.6300, 4.0000
    point 50.7000, 4.0000
    point 53.7000, 4.0000
    shaded GX_LINES, 12, 100, 1
    point 0.0000, -69.4000
    point 0.5000, -69.4000
    point 1.5041, -69.4000
    point 2.0041, -69.4000
    point 3.0082, -69.4000
    point 3.5082, -69.4000
    point 4.5122, -69.4000
    point 5.0122, -69.4000
    point 6.0163, -69.4000
    point 6.5163, -69.4000
    point 7.5204, -69.4000
    point 8.0204, -69.4000
    point 9.0245, -69.4000
    point 9.5245, -69.4000
    point 10.5286, -69.4000
    point 11.0286, -69.4000
    point 12.0327, -69.4000
    point 12.5327, -69.4000
    point 13.5367, -69.4000
    point 14.0367, -69.4000
    point 15.0408, -69.4000
    point 15.5408, -69.4000
    point 16.5449, -69.4000
    point 17.0449, -69.4000
    point 18.0490, -69.4000
    point 18.5490, -69.4000
    point 19.5531, -69.4000
    point 20.0531, -69.4000
    point 21.0571, -69.4000
    point 21.5571, -69.4000
    point 22.5612, -69.4000
    point 23.0612, -69.4000
    point 24.0653, -69.4000
    point 24.5653, -69.4000
    point 25.5694, -69.4000
    point 26.0694, -69.4000
    point 27.0735, -69.4000
    point 27.5735, -69.4000
    point 28.5775, -69.4000
    point 29.0775, -69.4000
    point 30.0816, -69.4000
    point 30.5816, -69.4000
    point 31.5857, -69.4000
    point 32.0857, -69.4000
    point 33.0898, -69.4000
    point 33.5898, -69.4000
    point 34.5938, -69.4000
    point 35.0938, -69.4000
    point 36.0979, -69.4000
    point 36.5979, -69.4000
    point 37.6020, -69.4000
    point 38.1020, -69.4000
    point 39.1061, -69.4000
    point 39.6061, -69.4000
    point 40.6101, -69.4000
    point 41.1101, -69.4000
    point 42.1142, -69.4000
    point 42.6142, -69.4000
    point 43.6183, -69.4000
    point 44.1183, -69.4000
    point 45.1224, -69.4000
    point 45.6224, -69.4000
    point 46.6264, -69.4000
    point 47.1264, -69.4000
    point 48.1305, -69.4000
    point 48.6305, -69.4000
    point 49.6346, -69.4000
    point 50.1346, -69.4000
    point 51.1387, -69.4000
    point 51.6387, -69.4000
    point 52.6427, -69.4000
    point 53.1427, -69.4000
    point 54.1468, -69.4000
    point 54.6468, -69.4000
    point 55.6509, -69.4000
    point 56.1509, -69.4000
    point 57.1550, -69.4000
    point 57.6550, -69.4000
    point 58.6590, -69.4000
    point 59.1590, -69.4000
    point 60.1631, -69.4000
    point 60.6631, -69.4000
    point 61.6672, -69.4000
    point 62.1672, -69.4000
    point 63.1712, -69.4000
    point 63.6712, -69.4000
    point 64.6753, -69.4000
    point 65.1753, -69.4000
    point 66.1794, -69.4000
    point 66.6794, -69.4000
    point 67.6835, -69.4000
    point 68.1835, -69.4000
    point 69.1875, -69.4000
    point 69.6875, -69.4000
    point 70.6916, -69.4000
    point 71.1916, -69.4000
    point 72.1957, -69.4000
    point 72.6957, -69.4000
    point 73.6998, -69.4000
    point 74.1998, -69.4000
    shaded GX_LINES, 12, 18, 1
    point 0.0000, 5.3000
    point 0.5000, 5.3000
    point 1.5625, 5.3000
    point 2.0625, 5.3000
    point 3.1250, 5.3000
    point 3.6250, 5.3000
    point 4.6875, 5.3000
    point 5.1875, 5.3000
    point 6.2500, 5.3000
    point 6.7500, 5.3000
    point 7.8125, 5.3000
    point 8.3125, 5.3000
    point 9.3750, 5.3000
    point 9.8750, 5.3000
    point 10.9375, 5.3000
    point 11.4375, 5.3000
    point 12.5000, 5.3000
    point 13.0000, 5.3000
    .long 0                          # end
    .endm

    .macro original_instruction
    stw r29, 12(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
