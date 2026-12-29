    # To be inserted at 8016e7f4
    # Pichu Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 23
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
    point 5.4999, 89.1003
    point 12.1129, 88.5693
    point 19.1528, 91.1454
    point 26.1664, 91.2280
    point 32.7881, 89.1650
    point 39.1548, 86.4658
    point 47.0685, 87.3644
    point 54.1842, 85.5617
    point 60.9295, 82.7059
    point 67.5701, 79.4322
    point 74.1497, 75.8136
    point 80.5925, 71.7607
    point 86.9487, 67.3367
    point 92.4964, 61.9691
    point 98.1864, 56.5178
    point 103.4475, 50.5500
    point 108.0524, 44.0182
    point 112.2189, 37.1172
    point 115.9177, 29.8769
    point 114.8524, 21.2646
    point 119.1469, 14.0390
    point 120.3675, 6.0730
    point 118.8312, -2.0424
    point 119.3309, -9.9751
    point 121.9587, -18.2403
    point 121.1165, -26.3863
    point 117.3752, -33.8936
    point 117.5345, -42.4022
    point 114.7223, -50.1287
    point 110.7488, -57.3333
    point 106.2188, -64.1500
    point 101.2538, -70.5868
    point 95.6484, -76.4317
    point 89.9955, -82.0802
    point 83.6490, -86.9258
    point 77.2351, -91.4906
    point 70.3915, -95.3155
    point 63.4731, -98.7765
    point 56.3437, -101.6233
    point 48.6547, -102.9272
    point 40.7964, -102.9763
    point 34.1387, -105.8751
    point 26.9980, -107.1406
    point 19.7234, -107.2055
    point 12.3988, -104.6593
    point 5.4999, -104.2004
    shaded GX_LINESTRIP, 10, 31, 1
    point 15.6580, 30.5655
    point 16.2071, 28.6057
    point 16.7502, 26.9428
    point 17.2867, 25.4979
    point 17.8159, 24.2167
    point 18.3374, 23.0604
    point 18.8505, 22.0006
    point 19.3547, 21.0164
    point 19.8494, 20.0915
    point 20.3342, 19.2136
    point 20.8727, 18.4625
    point 21.5676, 17.9473
    point 22.2453, 17.4097
    point 22.9050, 16.8501
    point 23.5460, 16.2692
    point 24.1676, 15.6676
    point 24.7692, 15.0460
    point 25.3501, 14.4050
    point 25.9097, 13.7453
    point 26.4473, 13.0676
    point 26.9625, 12.3727
    point 27.7135, 11.8342
    point 28.5915, 11.3494
    point 29.5164, 10.8547
    point 30.5006, 10.3505
    point 31.5603, 9.8374
    point 32.7166, 9.3159
    point 33.9979, 8.7867
    point 35.4427, 8.2503
    point 37.1057, 7.7071
    point 39.0655, 7.1580
    shaded GX_LINESTRIP, 10, 31, 1
    point 39.0655, -16.1580
    point 37.1057, -16.7071
    point 35.4427, -17.2502
    point 33.9979, -17.7867
    point 32.7166, -18.3159
    point 31.5603, -18.8374
    point 30.5006, -19.3505
    point 29.5164, -19.8547
    point 28.5915, -20.3494
    point 27.7135, -20.8342
    point 26.9625, -21.3727
    point 26.4473, -22.0676
    point 25.9097, -22.7453
    point 25.3501, -23.4050
    point 24.7692, -24.0460
    point 24.1676, -24.6676
    point 23.5460, -25.2692
    point 22.9050, -25.8501
    point 22.2453, -26.4097
    point 21.5676, -26.9473
    point 20.8727, -27.4625
    point 20.3342, -28.2136
    point 19.8494, -29.0915
    point 19.3547, -30.0164
    point 18.8505, -31.0006
    point 18.3374, -32.0604
    point 17.8159, -33.2167
    point 17.2867, -34.4979
    point 16.7502, -35.9428
    point 16.2071, -37.6057
    point 15.6580, -39.5655
    shaded GX_LINESTRIP, 10, 3, 1
    point 4.5786, 23.3840
    point 5.5000, 23.4001
    point 6.4213, 23.3840
    shaded GX_LINESTRIP, 10, 3, 1
    point 31.8840, -5.0787
    point 31.9001, -6.0000
    point 31.8840, -6.9213
    shaded GX_LINESTRIP, 10, 3, 1
    point 6.4213, -32.3840
    point 5.5000, -32.4001
    point 4.5786, -32.3840
    shaded GX_LINESTRIP, 10, 16, 0
    point 15.6959, 30.6910
    point 17.8805, 29.9509
    point 20.0119, 29.0694
    point 22.0809, 28.0502
    point 24.0788, 26.8976
    point 25.9970, 25.6167
    point 27.8271, 24.2129
    point 29.5613, 22.6923
    point 31.1923, 21.0613
    point 32.7129, 19.3271
    point 34.1167, 17.4970
    point 35.3976, 15.5789
    point 36.5502, 13.5810
    point 37.5694, 11.5119
    point 38.4509, 9.3805
    point 39.1910, 7.1960
    shaded GX_LINESTRIP, 10, 16, 0
    point 39.1910, -16.1960
    point 38.4509, -18.3805
    point 37.5694, -20.5119
    point 36.5502, -22.5810
    point 35.3976, -24.5789
    point 34.1167, -26.4970
    point 32.7129, -28.3271
    point 31.1923, -30.0613
    point 29.5613, -31.6923
    point 27.8271, -33.2129
    point 25.9970, -34.6167
    point 24.0788, -35.8976
    point 22.0809, -37.0502
    point 20.0119, -38.0694
    point 17.8805, -38.9509
    point 15.6959, -39.6910
    shaded GX_LINESTRIP, 10, 3, 0
    point 4.2715, 32.1787
    point 5.5000, 32.2001
    point 6.7284, 32.1787
    shaded GX_LINESTRIP, 10, 3, 0
    point 40.6786, -4.7715
    point 40.7001, -6.0000
    point 40.6786, -7.2285
    shaded GX_LINESTRIP, 10, 3, 0
    point 6.7284, -41.1787
    point 5.5000, -41.2001
    point 4.2715, -41.1787
    shape GX_LINES, 12, 6, 0xFFFFFFFF
    point 5.5000, 23.4001
    point 5.5000, 32.2001
    point 31.9001, -6.0000
    point 40.7001, -6.0000
    point 5.5000, -32.4001
    point 5.5000, -41.2001
    shape GX_LINES, 12, 2, 0xFFFFFFFF
    point 3.0000, -3.0000
    point 8.0000, -3.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 3.0000, -8.5000
    point 8.0000, -3.5000
    point 3.0000, -3.5000
    point 8.0000, -8.5000
    shaded GX_LINES, 12, 20, 2
    point 0.0000, 13.5000
    point 3.0000, 13.5000
    point 5.0889, 13.5000
    point 8.0889, 13.5000
    point 10.1778, 13.5000
    point 13.1778, 13.5000
    point 15.2667, 13.5000
    point 18.2667, 13.5000
    point 20.3556, 13.5000
    point 23.3556, 13.5000
    point 25.4445, 13.5000
    point 28.4445, 13.5000
    point 30.5333, 13.5000
    point 33.5333, 13.5000
    point 35.6222, 13.5000
    point 38.6222, 13.5000
    point 40.7111, 13.5000
    point 43.7111, 13.5000
    point 45.8000, 13.5000
    point 48.8000, 13.5000
    shaded GX_LINES, 12, 40, 3
    point 0.0000, -36.0000
    point 0.5000, -36.0000
    point 1.4790, -36.0000
    point 1.9790, -36.0000
    point 2.9579, -36.0000
    point 3.4579, -36.0000
    point 4.4369, -36.0000
    point 4.9369, -36.0000
    point 5.9158, -36.0000
    point 6.4158, -36.0000
    point 7.3948, -36.0000
    point 7.8948, -36.0000
    point 8.8737, -36.0000
    point 9.3737, -36.0000
    point 10.3527, -36.0000
    point 10.8527, -36.0000
    point 11.8316, -36.0000
    point 12.3316, -36.0000
    point 13.3106, -36.0000
    point 13.8106, -36.0000
    point 14.7895, -36.0000
    point 15.2895, -36.0000
    point 16.2685, -36.0000
    point 16.7685, -36.0000
    point 17.7474, -36.0000
    point 18.2474, -36.0000
    point 19.2264, -36.0000
    point 19.7264, -36.0000
    point 20.7053, -36.0000
    point 21.2053, -36.0000
    point 22.1843, -36.0000
    point 22.6843, -36.0000
    point 23.6632, -36.0000
    point 24.1632, -36.0000
    point 25.1422, -36.0000
    point 25.6422, -36.0000
    point 26.6211, -36.0000
    point 27.1211, -36.0000
    point 28.1001, -36.0000
    point 28.6000, -36.0000
    shaded GX_LINES, 12, 14, 3
    point 0.0000, 4.8000
    point 0.5000, 4.8000
    point 1.4167, 4.8000
    point 1.9167, 4.8000
    point 2.8333, 4.8000
    point 3.3333, 4.8000
    point 4.2500, 4.8000
    point 4.7500, 4.8000
    point 5.6667, 4.8000
    point 6.1667, 4.8000
    point 7.0833, 4.8000
    point 7.5833, 4.8000
    point 8.5000, 4.8000
    point 9.0000, 4.8000
    shaded GX_LINES, 24, 2, 4
    point 45.0000, 49.2000
    point 56.0000, 49.2000
    shaded GX_LINES, 24, 2, 5
    point 59.2000, 48.4000
    point 70.2000, 48.4000
    .long 0                          # end
    .endm

    # Platform edge cancels (src/edge_cancels.h): out from a platform's right
    # edge, up from it.
    .macro platform_data
    shaded GX_LINES, 24, 2, 0
    point -16.1000, 0.0000
    point 0.0000, 0.0000
    .long 0                          # end
    .endm

    .macro original_instruction
    lhz r3, 14(r31)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
