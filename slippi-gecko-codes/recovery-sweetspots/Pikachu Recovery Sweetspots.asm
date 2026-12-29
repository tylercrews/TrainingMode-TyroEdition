    # To be inserted at 8016e91c
    # Pikachu Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 12
    .set BEHIND, 1
    .set SHADES, 6
    .set PLATFORMS, 1

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x4682FFFF, 0x27498FFF, 0x50FFFFFF, 0x9BB4FFFF, 0x276A8FFF, 0x46BEFFFF
    .long 0xFF4646FF, 0x8F2727FF, 0xFFB9AFFF, 0xFF82A5FF, 0x8F4938FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINESTRIP, 10, 46, 0
    point 5.4999, 91.4004
    point 12.6639, 91.4501
    point 19.6956, 90.0075
    point 26.1456, 86.1301
    point 33.1740, 85.5107
    point 40.9675, 86.4462
    point 48.1666, 84.8310
    point 53.4800, 79.2373
    point 57.9090, 72.8720
    point 66.8647, 73.4614
    point 74.7925, 71.5796
    point 80.9399, 67.1203
    point 86.7257, 62.1360
    point 91.7084, 56.3534
    point 96.7770, 50.5672
    point 97.0389, 41.8500
    point 99.1543, 34.6783
    point 105.9140, 29.5699
    point 110.7820, 23.2082
    point 110.7771, 15.2485
    point 112.3517, 7.8408
    point 115.9916, 0.6131
    point 117.1323, -7.1017
    point 117.1323, -14.8983
    point 115.4943, -22.5609
    point 111.3669, -29.6672
    point 111.8445, -37.5146
    point 111.8282, -45.5481
    point 106.7485, -51.9071
    point 99.9633, -57.0728
    point 98.3379, -64.6000
    point 97.3574, -72.9586
    point 92.5752, -79.0306
    point 86.8743, -84.2698
    point 81.0788, -89.2642
    point 75.3067, -94.1925
    point 66.6884, -95.2187
    point 59.4987, -97.4161
    point 54.3250, -102.8266
    point 48.3700, -107.2877
    point 40.9332, -108.3522
    point 32.4022, -104.8192
    point 26.3327, -109.0105
    point 19.7513, -112.4036
    point 12.6639, -113.4501
    point 5.4999, -113.4004
    shaded GX_LINESTRIP, 10, 31, 1
    point 19.7949, 41.2354
    point 20.7154, 38.9133
    point 21.6257, 36.9189
    point 22.5249, 35.1627
    point 23.4119, 33.5831
    point 24.2859, 32.1362
    point 25.1460, 30.7898
    point 25.9911, 29.5203
    point 26.8203, 28.3093
    point 27.6329, 27.1430
    point 28.5009, 26.1125
    point 29.5406, 25.3417
    point 30.5545, 24.5372
    point 31.5416, 23.7000
    point 32.5006, 22.8308
    point 33.4307, 21.9307
    point 34.3308, 21.0006
    point 35.2000, 20.0416
    point 36.0372, 19.0545
    point 36.8416, 18.0406
    point 37.6125, 17.0009
    point 38.6430, 16.1329
    point 39.8093, 15.3203
    point 41.0202, 14.4911
    point 42.2898, 13.6460
    point 43.6361, 12.7860
    point 45.0831, 11.9120
    point 46.6627, 11.0249
    point 48.4189, 10.1257
    point 50.4133, 9.2154
    point 52.7354, 8.2949
    shaded GX_LINESTRIP, 10, 31, 1
    point 52.7354, -25.2949
    point 50.4133, -26.2154
    point 48.4189, -27.1257
    point 46.6627, -28.0249
    point 45.0831, -28.9120
    point 43.6361, -29.7860
    point 42.2898, -30.6460
    point 41.0202, -31.4911
    point 39.8093, -32.3203
    point 38.6430, -33.1329
    point 37.6125, -34.0009
    point 36.8416, -35.0406
    point 36.0372, -36.0545
    point 35.1999, -37.0416
    point 34.3308, -38.0006
    point 33.4307, -38.9307
    point 32.5006, -39.8308
    point 31.5416, -40.7000
    point 30.5545, -41.5372
    point 29.5406, -42.3417
    point 28.5008, -43.1125
    point 27.6329, -44.1430
    point 26.8203, -45.3093
    point 25.9911, -46.5203
    point 25.1460, -47.7898
    point 24.2859, -49.1362
    point 23.4119, -50.5831
    point 22.5249, -52.1627
    point 21.6257, -53.9189
    point 20.7154, -55.9133
    point 19.7949, -58.2354
    shaded GX_LINESTRIP, 10, 3, 1
    point 4.1215, 33.4760
    point 5.5000, 33.5001
    point 6.8785, 33.4760
    shaded GX_LINESTRIP, 10, 3, 1
    point 44.9760, -9.6215
    point 45.0001, -11.0000
    point 44.9760, -12.3785
    shaded GX_LINESTRIP, 10, 3, 1
    point 6.8785, -50.4760
    point 5.5000, -50.5001
    point 4.1214, -50.4760
    shaded GX_LINESTRIP, 10, 16, 0
    point 19.8380, 41.3780
    point 22.9100, 40.3373
    point 25.9073, 39.0976
    point 28.8170, 37.6643
    point 31.6265, 36.0435
    point 34.3239, 34.2422
    point 36.8974, 32.2681
    point 39.3362, 30.1298
    point 41.6297, 27.8363
    point 43.7681, 25.3975
    point 45.7422, 22.8239
    point 47.5435, 20.1265
    point 49.1643, 17.3170
    point 50.5976, 14.4073
    point 51.8372, 11.4101
    point 52.8780, 8.3381
    shaded GX_LINESTRIP, 10, 16, 0
    point 52.8780, -25.3381
    point 51.8372, -28.4101
    point 50.5976, -31.4073
    point 49.1643, -34.3170
    point 47.5435, -37.1265
    point 45.7422, -39.8239
    point 43.7681, -42.3975
    point 41.6297, -44.8363
    point 39.3362, -47.1298
    point 36.8974, -49.2681
    point 34.3238, -51.2422
    point 31.6265, -53.0435
    point 28.8170, -54.6643
    point 25.9073, -56.0976
    point 22.9100, -57.3373
    point 19.8380, -58.3780
    shaded GX_LINESTRIP, 10, 3, 0
    point 3.7724, 43.4700
    point 5.5000, 43.5002
    point 7.2275, 43.4700
    shaded GX_LINESTRIP, 10, 3, 0
    point 54.9700, -9.2725
    point 55.0002, -11.0000
    point 54.9700, -12.7275
    shaded GX_LINESTRIP, 10, 3, 0
    point 7.2275, -60.4700
    point 5.5000, -60.5002
    point 3.7724, -60.4700
    shape GX_LINES, 12, 6, 0xFFFFFFFF
    point 5.5000, 33.5001
    point 5.5000, 43.5002
    point 45.0001, -11.0000
    point 55.0002, -11.0000
    point 5.5000, -50.5001
    point 5.5000, -60.5002
    shape GX_LINES, 12, 2, 0xFFFFFFFF
    point 3.0000, -6.0000
    point 8.0000, -6.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 3.0000, -13.5000
    point 8.0000, -8.5000
    point 3.0000, -8.5000
    point 8.0000, -13.5000
    shaded GX_LINES, 12, 20, 2
    point 0.0000, 6.5000
    point 3.0000, 6.5000
    point 5.0889, 6.5000
    point 8.0889, 6.5000
    point 10.1778, 6.5000
    point 13.1778, 6.5000
    point 15.2667, 6.5000
    point 18.2667, 6.5000
    point 20.3556, 6.5000
    point 23.3556, 6.5000
    point 25.4445, 6.5000
    point 28.4445, 6.5000
    point 30.5333, 6.5000
    point 33.5333, 6.5000
    point 35.6222, 6.5000
    point 38.6222, 6.5000
    point 40.7111, 6.5000
    point 43.7111, 6.5000
    point 45.8000, 6.5000
    point 48.8000, 6.5000
    shaded GX_LINES, 12, 40, 3
    point 0.0000, -43.0000
    point 0.5000, -43.0000
    point 1.4790, -43.0000
    point 1.9790, -43.0000
    point 2.9579, -43.0000
    point 3.4579, -43.0000
    point 4.4369, -43.0000
    point 4.9369, -43.0000
    point 5.9158, -43.0000
    point 6.4158, -43.0000
    point 7.3948, -43.0000
    point 7.8948, -43.0000
    point 8.8737, -43.0000
    point 9.3737, -43.0000
    point 10.3527, -43.0000
    point 10.8527, -43.0000
    point 11.8316, -43.0000
    point 12.3316, -43.0000
    point 13.3106, -43.0000
    point 13.8106, -43.0000
    point 14.7895, -43.0000
    point 15.2895, -43.0000
    point 16.2685, -43.0000
    point 16.7685, -43.0000
    point 17.7474, -43.0000
    point 18.2474, -43.0000
    point 19.2264, -43.0000
    point 19.7264, -43.0000
    point 20.7053, -43.0000
    point 21.2053, -43.0000
    point 22.1843, -43.0000
    point 22.6843, -43.0000
    point 23.6632, -43.0000
    point 24.1632, -43.0000
    point 25.1422, -43.0000
    point 25.6422, -43.0000
    point 26.6211, -43.0000
    point 27.1211, -43.0000
    point 28.1001, -43.0000
    point 28.6000, -43.0000
    shaded GX_LINES, 12, 14, 3
    point 0.0000, -4.1000
    point 0.5000, -4.1000
    point 1.4167, -4.1000
    point 1.9167, -4.1000
    point 2.8333, -4.1000
    point 3.3333, -4.1000
    point 4.2500, -4.1000
    point 4.7500, -4.1000
    point 5.6667, -4.1000
    point 6.1667, -4.1000
    point 7.0833, -4.1000
    point 7.5833, -4.1000
    point 8.5000, -4.1000
    point 9.0000, -4.1000
    shaded GX_LINES, 24, 2, 4
    point 45.0000, 42.0000
    point 56.0000, 42.0000
    shaded GX_LINES, 24, 2, 5
    point 59.2000, 39.2000
    point 70.2000, 39.2000
    .long 0                          # end
    .endm

    # Platform edge cancels (src/edge_cancels.h): out from a platform's right
    # edge, up from it.
    .macro platform_data
    shaded GX_LINES, 24, 2, 0
    point -4.4000, 0.0000
    point 0.0000, 0.0000
    .long 0                          # end
    .endm

    .macro original_instruction
    lwz r0, 36(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
