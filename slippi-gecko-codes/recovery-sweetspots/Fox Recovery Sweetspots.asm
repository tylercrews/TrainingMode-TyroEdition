    # To be inserted at 8016e898
    # Fox Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 1
    .set BEHIND, 1
    .set SHADES, 5
    .set PLATFORMS, 1
    .set ONLY_ON, 1

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x276A8FFF, 0x46BEFFFF
    .long 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0x8F4938FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shape GX_LINESTRIP, 10, 16, 0xFF60E0FF
    point 78.0061, -25.8071
    point 76.2926, -30.8651
    point 74.2516, -35.8000
    point 71.8917, -40.5906
    point 69.2231, -45.2164
    point 66.2574, -49.6575
    point 63.0071, -53.8948
    point 59.4864, -57.9102
    point 55.7102, -61.6864
    point 51.6948, -65.2071
    point 47.4575, -68.4574
    point 43.0164, -71.4231
    point 38.3906, -74.0917
    point 33.6000, -76.4516
    point 28.6651, -77.7696
    point 23.6071, -78.1974
    shape GX_LINESTRIP, 10, 3, 0xFF60E0FF
    point 81.4504, 0.6443
    point 81.5000, -2.2000
    point 81.4504, -5.0443
    shape GX_LINES, 12, 2, 0xFF60E0FF
    point 75.5000, -2.2000
    point 87.5000, -2.2000
    shape GX_QUADS, 0, 96, 0x40000040
    point 3.8651, 66.9542
    point 3.4463, 78.9470
    point -2.2048, 78.5661
    point -1.0110, 66.6256
    point -1.0110, 66.6256
    point -2.2048, 78.5661
    point -7.8193, 77.8205
    point -5.8555, 65.9823
    point -5.8555, 65.9823
    point -7.8193, 77.8205
    point -13.3738, 76.7132
    point -10.6483, 65.0268
    point -10.6483, 65.0268
    point -13.3738, 76.7132
    point -18.8451, 75.2489
    point -15.3692, 63.7634
    point 9.1349, 66.9542
    point 9.5537, 78.9470
    point 15.2047, 78.5661
    point 14.0109, 66.6256
    point 14.0109, 66.6256
    point 15.2047, 78.5661
    point 20.8192, 77.8205
    point 18.8554, 65.9823
    point 18.8554, 65.9823
    point 20.8192, 77.8205
    point 26.3737, 76.7133
    point 23.6482, 65.0269
    point 23.6482, 65.0269
    point 26.3737, 76.7133
    point 31.8450, 75.2490
    point 28.3691, 63.7634
    point 81.9542, -5.8651
    point 93.9470, -5.4463
    point 93.5661, 0.2047
    point 81.6256, -0.9891
    point 81.6256, -0.9891
    point 93.5661, 0.2047
    point 92.8205, 5.8193
    point 80.9823, 3.8555
    point 80.9823, 3.8555
    point 92.8205, 5.8193
    point 91.7132, 11.3738
    point 80.0269, 8.6482
    point 80.0269, 8.6482
    point 91.7132, 11.3738
    point 90.2490, 16.8451
    point 78.7634, 13.3692
    point 81.9542, -15.6349
    point 93.9470, -16.0537
    point 93.5661, -21.7047
    point 81.6256, -20.5109
    point 81.6256, -20.5109
    point 93.5661, -21.7047
    point 92.8205, -27.3193
    point 80.9823, -25.3555
    point 80.9823, -25.3555
    point 92.8205, -27.3193
    point 91.7132, -32.8738
    point 80.0269, -30.1482
    point 80.0269, -30.1482
    point 91.7132, -32.8738
    point 90.2490, -38.3451
    point 78.7634, -34.8692
    point 9.1349, -88.4542
    point 9.5537, -100.4470
    point 15.2047, -100.0661
    point 14.0109, -88.1256
    point 14.0109, -88.1256
    point 15.2047, -100.0661
    point 20.8192, -99.3205
    point 18.8554, -87.4823
    point 18.8554, -87.4823
    point 20.8192, -99.3205
    point 26.3737, -98.2133
    point 23.6482, -86.5269
    point 23.6482, -86.5269
    point 26.3737, -98.2133
    point 31.8450, -96.7490
    point 28.3691, -85.2634
    point 3.8650, -88.4542
    point 3.4462, -100.4470
    point -2.2048, -100.0661
    point -1.0110, -88.1256
    point -1.0110, -88.1256
    point -2.2048, -100.0661
    point -7.8193, -99.3205
    point -5.8555, -87.4823
    point -5.8555, -87.4823
    point -7.8193, -99.3205
    point -13.3738, -98.2132
    point -10.6483, -86.5268
    point -10.6483, -86.5268
    point -13.3738, -98.2132
    point -18.8451, -96.7489
    point -15.3692, -85.2634
    shaded GX_LINESTRIP, 10, 8, 0
    point -49.0829, 51.1053
    point -45.0793, 54.6017
    point -40.8563, 57.8298
    point -36.4318, 60.7756
    point -31.8247, 63.4268
    point -27.0546, 65.7721
    point -22.1418, 67.8014
    point -17.1072, 69.5061
    shaded GX_LINESTRIP, 10, 16, 0
    point 30.1071, 69.5062
    point 35.1650, 67.7927
    point 40.0999, 65.7516
    point 44.8905, 63.3917
    point 49.5164, 60.7232
    point 53.9575, 57.7574
    point 58.1948, 54.5072
    point 62.2102, 50.9864
    point 65.9864, 47.2102
    point 69.5071, 43.1948
    point 72.7574, 38.9575
    point 75.7231, 34.5164
    point 78.3917, 29.8906
    point 80.7516, 25.1000
    point 82.7927, 20.1651
    point 84.5062, 15.1071
    shaded GX_LINESTRIP, 10, 16, 0
    point 84.5062, -36.6071
    point 82.7927, -41.6651
    point 80.7516, -46.6000
    point 78.3917, -51.3906
    point 75.7231, -56.0164
    point 72.7574, -60.4575
    point 69.5071, -64.6948
    point 65.9864, -68.7102
    point 62.2102, -72.4864
    point 58.1948, -76.0072
    point 53.9575, -79.2574
    point 49.5164, -82.2232
    point 44.8905, -84.8917
    point 40.0999, -87.2516
    point 35.1650, -89.2927
    point 30.1071, -91.0062
    shaded GX_LINESTRIP, 10, 12, 0
    point -17.1072, -91.0061
    point -22.3899, -89.2078
    point -27.5371, -87.0522
    point -32.5248, -84.5494
    point -37.3295, -81.7112
    point -41.9287, -78.5508
    point -46.3009, -75.0832
    point -50.4255, -71.3244
    point -54.2833, -67.2922
    point -57.8561, -63.0055
    point -61.1271, -58.4843
    point -64.0811, -53.7499
    shaded GX_LINESTRIP, 10, 3, 0
    point 3.6556, 72.9506
    point 6.4999, 73.0003
    point 9.3443, 72.9506
    shaded GX_LINESTRIP, 10, 3, 0
    point 87.9506, -10.1557
    point 88.0003, -13.0000
    point 87.9506, -15.8443
    shaded GX_LINESTRIP, 10, 3, 0
    point 9.3443, -94.4506
    point 6.5000, -94.5003
    point 3.6556, -94.4506
    shape GX_LINES, 12, 6, 0xFFFFFFFF
    point 6.4999, 67.0003
    point 6.4999, 79.0003
    point 82.0003, -13.0000
    point 94.0003, -13.0000
    point 6.5000, -88.5003
    point 6.4999, -100.5003
    shape GX_LINES, 12, 2, 0xFFFFFFFF
    point 4.0000, -8.5000
    point 9.0000, -8.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.0000, -15.5000
    point 9.0000, -10.5000
    point 4.0000, -10.5000
    point 9.0000, -15.5000
    shaded GX_LINES, 12, 22, 1
    point 0.0000, 22.8000
    point 3.0000, 22.8000
    point 4.9400, 22.8000
    point 7.9400, 22.8000
    point 9.8800, 22.8000
    point 12.8800, 22.8000
    point 14.8200, 22.8000
    point 17.8200, 22.8000
    point 19.7600, 22.8000
    point 22.7600, 22.8000
    point 24.7000, 22.8000
    point 27.7000, 22.8000
    point 29.6400, 22.8000
    point 32.6400, 22.8000
    point 34.5800, 22.8000
    point 37.5800, 22.8000
    point 39.5200, 22.8000
    point 42.5200, 22.8000
    point 44.4600, 22.8000
    point 47.4600, 22.8000
    point 49.4000, 22.8000
    point 52.4000, 22.8000
    shaded GX_LINES, 12, 38, 2
    point 0.0000, -53.5000
    point 0.5000, -53.5000
    point 1.4611, -53.5000
    point 1.9611, -53.5000
    point 2.9222, -53.5000
    point 3.4222, -53.5000
    point 4.3833, -53.5000
    point 4.8833, -53.5000
    point 5.8445, -53.5000
    point 6.3445, -53.5000
    point 7.3056, -53.5000
    point 7.8056, -53.5000
    point 8.7667, -53.5000
    point 9.2667, -53.5000
    point 10.2278, -53.5000
    point 10.7278, -53.5000
    point 11.6889, -53.5000
    point 12.1889, -53.5000
    point 13.1500, -53.5000
    point 13.6500, -53.5000
    point 14.6111, -53.5000
    point 15.1111, -53.5000
    point 16.0722, -53.5000
    point 16.5722, -53.5000
    point 17.5334, -53.5000
    point 18.0334, -53.5000
    point 18.9945, -53.5000
    point 19.4945, -53.5000
    point 20.4556, -53.5000
    point 20.9556, -53.5000
    point 21.9167, -53.5000
    point 22.4167, -53.5000
    point 23.3778, -53.5000
    point 23.8778, -53.5000
    point 24.8389, -53.5000
    point 25.3389, -53.5000
    point 26.3000, -53.5000
    point 26.8000, -53.5000
    shaded GX_LINES, 12, 16, 2
    point 0.0000, -8.0000
    point 0.5000, -8.0000
    point 1.5000, -8.0000
    point 2.0000, -8.0000
    point 3.0000, -8.0000
    point 3.5000, -8.0000
    point 4.5000, -8.0000
    point 5.0000, -8.0000
    point 6.0000, -8.0000
    point 6.5000, -8.0000
    point 7.5000, -8.0000
    point 8.0000, -8.0000
    point 9.0000, -8.0000
    point 9.5000, -8.0000
    point 10.5000, -8.0000
    point 11.0000, -8.0000
    shaded GX_LINES, 24, 2, 3
    point 10.5000, -17.3000
    point 23.5000, -17.3000
    shaded GX_LINES, 24, 2, 3
    point 29.3000, -17.3000
    point 42.3000, -17.3000
    shaded GX_LINES, 24, 2, 3
    point 48.0000, -17.3000
    point 61.0000, -17.3000
    shaded GX_LINES, 24, 2, 4
    point 66.7000, -17.3000
    point 79.7000, -17.3000
    shaded GX_POINTS, 42, 1, 0
    point 112.1000, 0.0000
    shaded GX_LINES, 12, 2, 0
    point 112.1000, 0.0000
    point 83.5000, 9.0000
    shaded GX_LINES, 12, 2, 0
    point 83.5000, 9.0000
    point 90.1238, 10.0606
    shaded GX_LINES, 12, 2, 0
    point 83.5000, 9.0000
    point 88.3228, 4.3373
    # The rest are only on Yoshi's Story: the up-B that rides its wall.
    only_on 8
    shaded GX_POINTS, 42, 1, 0
    point 10.0000, -74.2000
    shaded GX_LINES, 12, 2, 0
    point 10.0000, -74.2000
    point 0.3000, -56.7000
    shaded GX_LINES, 12, 2, 0
    point 0.3000, -56.7000
    point 5.8326, -60.4934
    shaded GX_LINES, 12, 2, 0
    point 0.3000, -56.7000
    point 0.5849, -63.4022
    .long 0                          # end
    .endm

    # Xs where it's too late to up-B, over the bottom blast zone, in this one of the
    # shades: big ones, then a row of tiny ones along the line over them.
    .set KILL_LINE, 0
    .macro kill_line_data
    .float 8.0, 24.0, 8.0000, 0.0000
    .long 24
    .float 1.6, 3.2, 0.8000, 9.6700
    .long 8
    .endm

    # Platform edge cancels (src/edge_cancels.h): out from a platform's right
    # edge, up from it.
    .macro platform_data
    shaded GX_LINESTRIP, 10, 45, 4
    point -63.5000, -4.7000
    point -65.1000, -4.6000
    point -66.7000, -4.5000
    point -68.2000, -4.3000
    point -69.6000, -4.1000
    point -71.0000, -3.8000
    point -72.3000, -3.4000
    point -73.5000, -2.9000
    point -74.7000, -2.3000
    point -75.8000, -1.7000
    point -76.8000, -1.0000
    point -77.8000, -0.2000
    point -78.6000, 0.7000
    point -79.4000, 1.7000
    point -80.2000, 2.8000
    point -80.9000, 4.0000
    point -81.5000, 5.2000
    point -82.0000, 6.6000
    point -82.4000, 8.0000
    point -82.8000, 9.5000
    point -83.2000, 11.1000
    point -83.4000, 12.7000
    point -83.6000, 12.7000
    point -83.6000, 11.1000
    point -83.5000, 9.5000
    point -83.5000, 8.0000
    point -83.4000, 6.6000
    point -83.3000, 5.2000
    point -83.2000, 4.0000
    point -83.1000, 2.8000
    point -83.0000, 1.7000
    point -82.9000, 0.7000
    point -82.8000, -0.2000
    point -82.7000, -1.0000
    point -82.5000, -1.7000
    point -82.4000, -2.3000
    point -82.2000, -2.9000
    point -82.1000, -3.4000
    point -81.9000, -3.8000
    point -81.7000, -4.1000
    point -81.5000, -4.3000
    point -79.7000, -4.5000
    point -79.5000, -4.6000
    point -79.5000, -4.7000
    point -63.5000, -4.7000
    .long 0                          # end
    .endm

    .macro original_instruction
    lis r3, -32697
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
