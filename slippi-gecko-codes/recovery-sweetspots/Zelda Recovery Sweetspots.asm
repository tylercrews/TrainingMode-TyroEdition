    # To be inserted at 8016e800
    # Zelda Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 19
    .set BEHIND, 1
    .set SHADES, 4

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x27498FFF, 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF
    .long 0x8F2727FF, 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINESTRIP, 10, 31, 0
    point 30.7363, 75.5853
    point 31.9844, 70.7258
    point 33.2187, 66.6125
    point 34.4379, 63.0484
    point 35.6408, 59.8974
    point 36.8259, 57.0626
    point 37.9920, 54.4732
    point 39.1379, 52.0762
    point 40.2623, 49.8313
    point 41.3641, 47.7074
    point 42.6026, 45.9044
    point 44.2346, 44.6945
    point 45.8261, 43.4318
    point 47.3754, 42.1177
    point 48.8807, 40.7534
    point 50.3406, 39.3406
    point 51.7534, 37.8808
    point 53.1176, 36.3754
    point 54.4318, 34.8261
    point 55.6945, 33.2346
    point 56.9044, 31.6026
    point 58.7074, 30.3641
    point 60.8313, 29.2623
    point 63.0761, 28.1379
    point 65.4731, 26.9920
    point 68.0626, 25.8259
    point 70.8973, 24.6408
    point 74.0483, 23.4380
    point 77.6125, 22.2188
    point 81.7258, 20.9844
    point 86.5853, 19.7363
    shaded GX_LINESTRIP, 10, 31, 0
    point 86.5853, -34.2363
    point 81.7258, -35.4844
    point 77.6124, -36.7188
    point 74.0483, -37.9380
    point 70.8973, -39.1408
    point 68.0626, -40.3259
    point 65.4731, -41.4920
    point 63.0761, -42.6379
    point 60.8313, -43.7623
    point 58.7074, -44.8641
    point 56.9044, -46.1026
    point 55.6945, -47.7346
    point 54.4318, -49.3261
    point 53.1176, -50.8754
    point 51.7534, -52.3808
    point 50.3406, -53.8406
    point 48.8807, -55.2534
    point 47.3754, -56.6177
    point 45.8261, -57.9318
    point 44.2346, -59.1945
    point 42.6026, -60.4044
    point 41.3641, -62.2074
    point 40.2623, -64.3313
    point 39.1379, -66.5762
    point 37.9920, -68.9732
    point 36.8259, -71.5626
    point 35.6408, -74.3974
    point 34.4379, -77.5484
    point 33.2187, -81.1125
    point 31.9844, -85.2258
    point 30.7363, -90.0854
    shaded GX_LINESTRIP, 10, 3, 0
    point 4.3362, 57.4624
    point 6.5000, 57.5002
    point 8.6637, 57.4624
    shaded GX_LINESTRIP, 10, 3, 0
    point 68.4624, -7.8362
    point 68.5002, -10.0000
    point 68.4624, -12.1638
    shaded GX_LINESTRIP, 10, 3, 0
    point 8.6637, -71.9624
    point 6.5000, -72.0002
    point 4.3362, -71.9624
    shaded GX_LINESTRIP, 10, 16, 1
    point 30.8312, 75.8990
    point 36.0443, 74.1329
    point 41.1306, 72.0292
    point 46.0682, 69.5970
    point 50.8359, 66.8466
    point 55.4132, 63.7898
    point 59.7805, 60.4399
    point 63.9191, 56.8111
    point 67.8111, 52.9191
    point 71.4398, 48.7805
    point 74.7898, 44.4132
    point 77.8465, 39.8359
    point 80.5969, 35.0682
    point 83.0292, 30.1306
    point 85.1329, 25.0444
    point 86.8990, 19.8313
    shaded GX_LINESTRIP, 10, 16, 1
    point 86.8990, -34.3313
    point 85.1329, -39.5444
    point 83.0292, -44.6306
    point 80.5969, -49.5682
    point 77.8465, -54.3359
    point 74.7898, -58.9132
    point 71.4398, -63.2805
    point 67.8111, -67.4191
    point 63.9191, -71.3111
    point 59.7805, -74.9399
    point 55.4132, -78.2898
    point 50.8359, -81.3466
    point 46.0682, -84.0970
    point 41.1306, -86.5292
    point 36.0443, -88.6329
    point 30.8312, -90.3990
    shaded GX_LINESTRIP, 10, 3, 1
    point 3.5684, 79.4491
    point 6.4999, 79.5003
    point 9.4315, 79.4491
    shaded GX_LINESTRIP, 10, 3, 1
    point 90.4491, -7.0684
    point 90.5003, -10.0000
    point 90.4491, -12.9316
    shaded GX_LINESTRIP, 10, 3, 1
    point 9.4315, -93.9491
    point 6.4999, -94.0003
    point 3.5684, -93.9491
    shape GX_LINES, 12, 6, 0xFFFFFFFF
    point 6.5000, 57.5002
    point 6.4999, 79.5003
    point 68.5002, -10.0000
    point 90.5003, -10.0000
    point 6.5000, -72.0002
    point 6.4999, -94.0003
    shape GX_LINES, 12, 2, 0xFFFFFFFF
    point 4.0000, -4.5000
    point 9.0000, -4.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.0000, -12.5000
    point 9.0000, -7.5000
    point 4.0000, -7.5000
    point 9.0000, -12.5000
    shaded GX_LINES, 12, 26, 2
    point 0.0000, 13.8000
    point 3.0000, 13.8000
    point 4.9083, 13.8000
    point 7.9083, 13.8000
    point 9.8167, 13.8000
    point 12.8167, 13.8000
    point 14.7250, 13.8000
    point 17.7250, 13.8000
    point 19.6333, 13.8000
    point 22.6333, 13.8000
    point 24.5417, 13.8000
    point 27.5417, 13.8000
    point 29.4500, 13.8000
    point 32.4500, 13.8000
    point 34.3583, 13.8000
    point 37.3583, 13.8000
    point 39.2667, 13.8000
    point 42.2667, 13.8000
    point 44.1750, 13.8000
    point 47.1750, 13.8000
    point 49.0833, 13.8000
    point 52.0833, 13.8000
    point 53.9916, 13.8000
    point 56.9916, 13.8000
    point 58.9000, 13.8000
    point 61.9000, 13.8000
    shaded GX_LINES, 12, 44, 3
    point 0.0000, -32.0000
    point 0.5000, -32.0000
    point 1.4952, -32.0000
    point 1.9952, -32.0000
    point 2.9905, -32.0000
    point 3.4905, -32.0000
    point 4.4857, -32.0000
    point 4.9857, -32.0000
    point 5.9810, -32.0000
    point 6.4810, -32.0000
    point 7.4762, -32.0000
    point 7.9762, -32.0000
    point 8.9714, -32.0000
    point 9.4714, -32.0000
    point 10.4667, -32.0000
    point 10.9667, -32.0000
    point 11.9619, -32.0000
    point 12.4619, -32.0000
    point 13.4572, -32.0000
    point 13.9572, -32.0000
    point 14.9524, -32.0000
    point 15.4524, -32.0000
    point 16.4476, -32.0000
    point 16.9476, -32.0000
    point 17.9429, -32.0000
    point 18.4429, -32.0000
    point 19.4381, -32.0000
    point 19.9381, -32.0000
    point 20.9333, -32.0000
    point 21.4333, -32.0000
    point 22.4286, -32.0000
    point 22.9286, -32.0000
    point 23.9238, -32.0000
    point 24.4238, -32.0000
    point 25.4191, -32.0000
    point 25.9191, -32.0000
    point 26.9143, -32.0000
    point 27.4143, -32.0000
    point 28.4095, -32.0000
    point 28.9095, -32.0000
    point 29.9048, -32.0000
    point 30.4048, -32.0000
    point 31.4000, -32.0000
    point 31.9000, -32.0000
    shaded GX_LINES, 12, 16, 3
    point 0.0000, -2.9000
    point 0.5000, -2.9000
    point 1.5000, -2.9000
    point 2.0000, -2.9000
    point 3.0000, -2.9000
    point 3.5000, -2.9000
    point 4.5000, -2.9000
    point 5.0000, -2.9000
    point 6.0000, -2.9000
    point 6.5000, -2.9000
    point 7.5000, -2.9000
    point 8.0000, -2.9000
    point 9.0000, -2.9000
    point 9.5000, -2.9000
    point 10.5000, -2.9000
    point 11.0000, -2.9000
    .long 0                          # end
    .endm

    .macro original_instruction
    lis r3, -32697
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
