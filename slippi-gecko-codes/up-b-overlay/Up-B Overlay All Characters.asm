    # To be inserted at 8016e734
    # Up-B Overlay All Characters for vanilla NTSC 1.02 Melee / Slippi.
    # On a legal stage, draws the Up-B Sweetspot event's guide at both ledges
    # for every character in the match: the regular codes, the B0XX dots and
    # Fox's and Falco's Landing Line in one, then for each Fox and Falco with
    # knockback left, the Knockback Ring. Use it instead of the separate codes.
    # Written by scripts/upb_overlay_numbers.py from the ISO; the drawing is
    # shared in up-b-overlay.inc.

    .set FIGHTER_KIND, -1
    .set COMBINED, 1

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them. Each character: its kind, then its shapes.
    .macro character_data
    character 1    # Fox
    shape GX_LINESTRIP, 10, 16, 0xFF60E0FF    # Landing Line, -16.84 to -73.16 degrees: up-B from above it to land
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
    shape GX_LINESTRIP, 10, 3, 0xFF60E0FF    # Landing Line through level
    point 81.4504, 0.6443
    point 81.5000, -2.2000
    point 81.4504, -5.0443
    shape GX_LINES, 12, 2, 0xFF60E0FF    # straight across: from this high, hold straight to land
    point 75.5000, -2.2000
    point 87.5000, -2.2000
    shape GX_QUADS, 0, 100, 0x40000040    # the gaps, filled: no stick aims at the X from in them
    point 6.5000, 32.2500
    point 6.5000, 73.0000
    point 11.2873, 72.8593
    point 8.8937, 32.1796
    point 8.8937, 32.1796
    point 11.2873, 72.8593
    point 16.0581, 72.4376
    point 11.2790, 31.9688
    point 11.2790, 31.9688
    point 16.0581, 72.4376
    point 20.7959, 71.7364
    point 13.6479, 31.6182
    point 13.6479, 31.6182
    point 20.7959, 71.7364
    point 25.4843, 70.7581
    point 15.9921, 31.1291
    point 15.9921, 31.1291
    point 25.4843, 70.7581
    point 30.1071, 69.5061
    point 18.3036, 30.5031
    point 47.2500, -8.5000
    point 88.0000, -8.5000
    point 87.8593, -3.7127
    point 47.1796, -6.1063
    point 47.1796, -6.1063
    point 87.8593, -3.7127
    point 87.4376, 1.0581
    point 46.9688, -3.7210
    point 46.9688, -3.7210
    point 87.4376, 1.0581
    point 86.7364, 5.7959
    point 46.6182, -1.3521
    point 46.6182, -1.3521
    point 86.7364, 5.7959
    point 85.7581, 10.4843
    point 46.1291, 0.9921
    point 46.1291, 0.9921
    point 85.7581, 10.4843
    point 84.5061, 15.1071
    point 45.5031, 3.3036
    point 47.2500, -13.0000
    point 88.0000, -13.0000
    point 87.8593, -17.7873
    point 47.1796, -15.3937
    point 47.1796, -15.3937
    point 87.8593, -17.7873
    point 87.4376, -22.5581
    point 46.9688, -17.7790
    point 46.9688, -17.7790
    point 87.4376, -22.5581
    point 86.7364, -27.2959
    point 46.6182, -20.1479
    point 46.6182, -20.1479
    point 86.7364, -27.2959
    point 85.7581, -31.9843
    point 46.1291, -22.4921
    point 46.1291, -22.4921
    point 85.7581, -31.9843
    point 84.5061, -36.6071
    point 45.5031, -24.8036
    point 6.5000, -53.7500
    point 6.5000, -94.5000
    point 11.2873, -94.3593
    point 8.8937, -53.6796
    point 8.8937, -53.6796
    point 11.2873, -94.3593
    point 16.0581, -93.9376
    point 11.2790, -53.4688
    point 11.2790, -53.4688
    point 16.0581, -93.9376
    point 20.7959, -93.2364
    point 13.6479, -53.1182
    point 13.6479, -53.1182
    point 20.7959, -93.2364
    point 25.4843, -92.2581
    point 15.9921, -52.6291
    point 15.9921, -52.6291
    point 25.4843, -92.2581
    point 30.1071, -91.0061
    point 18.3036, -52.0031
    point 6.5000, -53.7500
    point 6.5000, -94.5000
    point 1.7127, -94.3593
    point 4.1063, -53.6796
    point 4.1063, -53.6796
    point 1.7127, -94.3593
    point -3.0581, -93.9376
    point 1.7210, -53.4688
    point 1.7210, -53.4688
    point -3.0581, -93.9376
    point -7.7959, -93.2364
    point -0.6479, -53.1182
    point -0.6479, -53.1182
    point -7.7959, -93.2364
    point -12.4843, -92.2581
    point -2.9921, -52.6291
    point -2.9921, -52.6291
    point -12.4843, -92.2581
    point -17.1071, -91.0061
    point -5.3036, -52.0031
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 81.50, 73.16 to 16.84 degrees, around the snap
    point 30.1071, 69.5061
    point 35.1651, 67.7926
    point 40.1000, 65.7516
    point 44.8906, 63.3917
    point 49.5164, 60.7231
    point 53.9575, 57.7574
    point 58.1948, 54.5071
    point 62.2102, 50.9864
    point 65.9864, 47.2102
    point 69.5071, 43.1948
    point 72.7574, 38.9575
    point 75.7231, 34.5164
    point 78.3917, 29.8906
    point 80.7516, 25.1000
    point 82.7926, 20.1651
    point 84.5061, 15.1071
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 81.50, -16.84 to -73.16 degrees
    point 84.5061, -36.6071
    point 82.7926, -41.6651
    point 80.7516, -46.6000
    point 78.3917, -51.3906
    point 75.7231, -56.0164
    point 72.7574, -60.4575
    point 69.5071, -64.6948
    point 65.9864, -68.7102
    point 62.2102, -72.4864
    point 58.1948, -76.0071
    point 53.9575, -79.2574
    point 49.5164, -82.2231
    point 44.8906, -84.8917
    point 40.1000, -87.2516
    point 35.1651, -89.2926
    point 30.1071, -91.0061
    shape GX_LINESTRIP, 10, 12, 0x30C8FFFF    # ring at the full travel 81.50, -106.84 to -150.00 degrees
    point -17.1071, -91.0061
    point -22.3898, -89.2078
    point -27.5371, -87.0522
    point -32.5247, -84.5495
    point -37.3294, -81.7112
    point -41.9287, -78.5509
    point -46.3008, -75.0832
    point -50.4255, -71.3245
    point -54.2832, -67.2923
    point -57.8560, -63.0056
    point -61.1271, -58.4844
    point -64.0811, -53.7500
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 3.6557, 72.9504
    point 6.5000, 73.0000
    point 9.3443, 72.9504
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 0 degree mark
    point 87.9504, -10.1557
    point 88.0000, -13.0000
    point 87.9504, -15.8443
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the -90 degree mark
    point 9.3443, -94.4504
    point 6.5000, -94.5000
    point 3.6557, -94.4504
    shape GX_LINES, 12, 6, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 6.5000, 67.0000
    point 6.5000, 79.0000
    point 82.0000, -13.0000
    point 94.0000, -13.0000
    point 6.5000, -88.5000
    point 6.5000, -100.5000
    shape GX_POINTS, 30, 28, 0x30C8FFFF    # B0XX: Mod X or Mod Y, B held or not
    point 81.5162, -44.8562
    point 81.5162, 23.3562
    point 78.9770, -50.2739
    point 78.9770, 28.7739
    point 75.8401, -55.8277
    point 75.8401, 34.3277
    point -62.8401, -55.8277
    point 72.3637, -61.0024
    point 72.3637, 39.5024
    point -59.3637, -61.0024
    point 68.8086, -65.5347
    point 68.8086, 44.0347
    point -55.8086, -65.5347
    point 38.3562, -88.0162
    point 38.3562, 66.5162
    point -25.3562, -88.0162
    point 43.7739, -85.4770
    point 43.7739, 63.9770
    point -30.7739, -85.4770
    point 49.3277, -82.3401
    point 49.3277, 60.8401
    point -36.3277, -82.3401
    point 54.7406, -78.6894
    point 54.7406, 57.1894
    point -41.7406, -78.6894
    point 58.3488, -75.8805
    point 58.3488, 54.3805
    point -45.3488, -75.8805
    shape GX_POINTS, 30, 6, 0xFFFFFFFF    # B0XX: no modifier
    point 88.0000, -13.0000
    point 6.5000, -94.5000
    point 6.5000, 73.0000
    point 64.1292, -70.6292
    point 64.1292, 49.1292
    point -51.1292, -70.6292
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.0000, -8.5000
    point 9.0000, -8.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.0000, -15.5000
    point 9.0000, -10.5000
    point 4.0000, -10.5000
    point 9.0000, -15.5000
    end_shapes
    character 22    # Falco
    shape GX_LINESTRIP, 10, 16, 0xFF60E0FF    # Landing Line, -16.84 to -73.16 degrees: up-B from above it to land
    point 57.5235, -19.9084
    point 56.2599, -23.6383
    point 54.7548, -27.2774
    point 53.0146, -30.8101
    point 51.0467, -34.2213
    point 48.8597, -37.4962
    point 46.4629, -40.6209
    point 43.8666, -43.5820
    point 41.0820, -46.3666
    point 38.1209, -48.9629
    point 34.9962, -51.3597
    point 31.7213, -53.5467
    point 28.3101, -55.5146
    point 24.7774, -57.2548
    point 21.1383, -58.5369
    point 17.4084, -58.5148
    shape GX_LINESTRIP, 10, 3, 0xFF60E0FF    # Landing Line through level
    point 60.0634, -0.4025
    point 60.1000, -2.5000
    point 60.0634, -4.5975
    shape GX_LINES, 12, 2, 0xFF60E0FF    # straight across: from this high, hold straight to land
    point 54.1000, -2.5000
    point 66.1000, -2.5000
    shape GX_QUADS, 0, 100, 0x40000040    # the gaps, filled: no stick aims at the X from in them
    point 6.6500, 21.5500
    point 6.6500, 51.6000
    point 10.1803, 51.4962
    point 8.4151, 21.4981
    point 8.4151, 21.4981
    point 10.1803, 51.4962
    point 13.6984, 51.1852
    point 10.1742, 21.3426
    point 10.1742, 21.3426
    point 13.6984, 51.1852
    point 17.1921, 50.6682
    point 11.9211, 21.0841
    point 11.9211, 21.0841
    point 17.1921, 50.6682
    point 20.6494, 49.9468
    point 13.6497, 20.7234
    point 13.6497, 20.7234
    point 20.6494, 49.9468
    point 24.0584, 49.0235
    point 15.3542, 20.2618
    point 36.7000, -8.5000
    point 66.7500, -8.5000
    point 66.6462, -4.9697
    point 36.6481, -6.7349
    point 36.6481, -6.7349
    point 66.6462, -4.9697
    point 66.3352, -1.4516
    point 36.4926, -4.9758
    point 36.4926, -4.9758
    point 66.3352, -1.4516
    point 65.8182, 2.0421
    point 36.2341, -3.2289
    point 36.2341, -3.2289
    point 65.8182, 2.0421
    point 65.0968, 5.4994
    point 35.8734, -1.5003
    point 35.8734, -1.5003
    point 65.0968, 5.4994
    point 64.1735, 8.9084
    point 35.4118, 0.2042
    point 36.7000, -13.0000
    point 66.7500, -13.0000
    point 66.6462, -16.5303
    point 36.6481, -14.7651
    point 36.6481, -14.7651
    point 66.6462, -16.5303
    point 66.3352, -20.0484
    point 36.4926, -16.5242
    point 36.4926, -16.5242
    point 66.3352, -20.0484
    point 65.8182, -23.5421
    point 36.2341, -18.2711
    point 36.2341, -18.2711
    point 65.8182, -23.5421
    point 65.0968, -26.9994
    point 35.8734, -19.9997
    point 35.8734, -19.9997
    point 65.0968, -26.9994
    point 64.1735, -30.4084
    point 35.4118, -21.7042
    point 6.6500, -43.0500
    point 6.6500, -73.1000
    point 10.1803, -72.9962
    point 8.4151, -42.9981
    point 8.4151, -42.9981
    point 10.1803, -72.9962
    point 13.6984, -72.6852
    point 10.1742, -42.8426
    point 10.1742, -42.8426
    point 13.6984, -72.6852
    point 17.1921, -72.1682
    point 11.9211, -42.5841
    point 11.9211, -42.5841
    point 17.1921, -72.1682
    point 20.6494, -71.4468
    point 13.6497, -42.2234
    point 13.6497, -42.2234
    point 20.6494, -71.4468
    point 24.0584, -70.5235
    point 15.3542, -41.7618
    point 6.6500, -43.0500
    point 6.6500, -73.1000
    point 3.1197, -72.9962
    point 4.8849, -42.9981
    point 4.8849, -42.9981
    point 3.1197, -72.9962
    point -0.3984, -72.6852
    point 3.1258, -42.8426
    point 3.1258, -42.8426
    point -0.3984, -72.6852
    point -3.8921, -72.1682
    point 1.3789, -42.5841
    point 1.3789, -42.5841
    point -3.8921, -72.1682
    point -7.3494, -71.4468
    point -0.3497, -42.2234
    point -0.3497, -42.2234
    point -7.3494, -71.4468
    point -10.7584, -70.5235
    point -2.0542, -41.7618
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 60.10, 73.16 to 16.84 degrees, around the snap
    point 24.0584, 49.0235
    point 27.7883, 47.7599
    point 31.4274, 46.2548
    point 34.9601, 44.5146
    point 38.3713, 42.5467
    point 41.6462, 40.3597
    point 44.7709, 37.9629
    point 47.7320, 35.3666
    point 50.5166, 32.5820
    point 53.1129, 29.6209
    point 55.5097, 26.4962
    point 57.6967, 23.2213
    point 59.6646, 19.8101
    point 61.4048, 16.2774
    point 62.9099, 12.6383
    point 64.1735, 8.9084
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 60.10, -16.84 to -73.16 degrees
    point 64.1735, -30.4084
    point 62.9099, -34.1383
    point 61.4048, -37.7774
    point 59.6646, -41.3101
    point 57.6967, -44.7213
    point 55.5097, -47.9962
    point 53.1129, -51.1209
    point 50.5166, -54.0820
    point 47.7320, -56.8666
    point 44.7709, -59.4629
    point 41.6462, -61.8597
    point 38.3713, -64.0467
    point 34.9601, -66.0146
    point 31.4274, -67.7548
    point 27.7883, -69.2599
    point 24.0584, -70.5235
    shape GX_LINESTRIP, 10, 12, 0x30C8FFFF    # ring at the full travel 60.10, -106.84 to -150.00 degrees
    point -10.7584, -70.5235
    point -14.6540, -69.1974
    point -18.4497, -67.6078
    point -22.1277, -65.7622
    point -25.6708, -63.6692
    point -29.0624, -61.3387
    point -32.2865, -58.7816
    point -35.3281, -56.0098
    point -38.1729, -53.0364
    point -40.8076, -49.8753
    point -43.2198, -46.5412
    point -45.3981, -43.0500
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 4.5525, 51.5634
    point 6.6500, 51.6000
    point 8.7475, 51.5634
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 0 degree mark
    point 66.7134, -10.9025
    point 66.7500, -13.0000
    point 66.7134, -15.0975
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the -90 degree mark
    point 8.7475, -73.0634
    point 6.6500, -73.1000
    point 4.5525, -73.0634
    shape GX_LINES, 12, 6, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 6.6500, 45.6000
    point 6.6500, 57.6000
    point 60.7500, -13.0000
    point 72.7500, -13.0000
    point 6.6500, -67.1000
    point 6.6500, -79.1000
    shape GX_POINTS, 30, 28, 0x30C8FFFF    # B0XX: Mod X or Mod Y, B held or not
    point 61.9687, -36.4915
    point 61.9687, 14.9915
    point 60.0962, -40.4866
    point 60.0962, 18.9866
    point 57.7829, -44.5821
    point 57.7829, 23.0821
    point -44.4829, -44.5821
    point 55.2194, -48.3980
    point 55.2194, 26.8980
    point -41.9194, -48.3980
    point 52.5978, -51.7403
    point 52.5978, 30.2403
    point -39.2978, -51.7403
    point 30.1415, -68.3187
    point 30.1415, 46.8187
    point -16.8415, -68.3187
    point 34.1366, -66.4462
    point 34.1366, 44.9462
    point -20.8366, -66.4462
    point 38.2321, -64.1329
    point 38.2321, 42.6329
    point -24.9321, -64.1329
    point 42.2237, -61.4408
    point 42.2237, 39.9408
    point -28.9237, -61.4408
    point 44.8845, -59.3695
    point 44.8845, 37.8695
    point -31.5845, -59.3695
    shape GX_POINTS, 30, 6, 0xFFFFFFFF    # B0XX: no modifier
    point 66.7500, -13.0000
    point 6.6500, -73.1000
    point 6.6500, 51.6000
    point 49.1471, -55.4971
    point 49.1471, 33.9971
    point -35.8471, -55.4971
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.1500, -8.5000
    point 9.1500, -8.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.1500, -15.5000
    point 9.1500, -10.5000
    point 4.1500, -10.5000
    point 9.1500, -15.5000
    end_shapes
    character 18    # Marth
    shape GX_LINES, 12, 2, 0x1C6C94FF    # stick toward the stage (20 degrees): fastest grab to slowest
    point 32.7624, -57.9589
    point 29.6062, -45.4862
    shape GX_POINTS, 42, 1, 0x1C6C94FF    # stick toward the stage (20 degrees): up-B here
    point 32.7624, -57.9589
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 17.2000, -64.3000
    point 18.5000, -51.5000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 17.2000, -64.3000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.5000, -19.5000
    point 9.5000, -14.5000
    point 4.5000, -14.5000
    point 9.5000, -19.5000
    end_shapes
    character 7    # Sheik
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, 73.16 to 16.84 degrees
    point 18.5782, 28.6426
    point 19.2022, 26.4156
    point 19.8194, 24.5258
    point 20.4290, 22.8839
    point 21.0304, 21.4280
    point 21.6229, 20.1140
    point 22.2060, 18.9098
    point 22.7789, 17.7913
    point 23.3412, 16.7403
    point 23.8920, 15.7427
    point 24.5040, 14.8892
    point 25.2937, 14.3038
    point 26.0638, 13.6928
    point 26.8134, 13.0569
    point 27.5418, 12.3968
    point 28.2482, 11.7132
    point 28.9318, 11.0068
    point 29.5919, 10.2784
    point 30.2278, 9.5288
    point 30.8388, 8.7587
    point 31.4242, 7.9690
    point 32.2777, 7.3570
    point 33.2753, 6.8062
    point 34.3263, 6.2439
    point 35.4448, 5.6710
    point 36.6490, 5.0879
    point 37.9630, 4.4954
    point 39.4189, 3.8940
    point 41.0608, 3.2844
    point 42.9506, 2.6672
    point 45.1776, 2.0432
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, -16.84 to -73.16 degrees
    point 45.1776, -26.5432
    point 42.9506, -27.1672
    point 41.0608, -27.7844
    point 39.4189, -28.3940
    point 37.9630, -28.9954
    point 36.6490, -29.5879
    point 35.4448, -30.1710
    point 34.3263, -30.7439
    point 33.2753, -31.3062
    point 32.2777, -31.8570
    point 31.4242, -32.4690
    point 30.8388, -33.2587
    point 30.2278, -34.0288
    point 29.5919, -34.7784
    point 28.9318, -35.5068
    point 28.2482, -36.2132
    point 27.5418, -36.8968
    point 26.8134, -37.5569
    point 26.0638, -38.1928
    point 25.2937, -38.8038
    point 24.5040, -39.3892
    point 23.8920, -40.2427
    point 23.3412, -41.2403
    point 22.7789, -42.2913
    point 22.2060, -43.4098
    point 21.6229, -44.6140
    point 21.0304, -45.9280
    point 20.4290, -47.3839
    point 19.8194, -49.0258
    point 19.2022, -50.9156
    point 18.5782, -53.1426
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 90 degree mark
    point 5.9880, 20.4817
    point 7.0350, 20.5000
    point 8.0820, 20.4817
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 0 degree mark
    point 37.0167, -13.9530
    point 37.0350, -15.0000
    point 37.0167, -16.0470
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the -90 degree mark
    point 8.0820, -44.9817
    point 7.0350, -45.0000
    point 5.9880, -44.9817
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 40.00, 73.16 to 16.84 degrees, around the snap
    point 18.6213, 28.7852
    point 21.1037, 27.9442
    point 23.5258, 26.9425
    point 25.8770, 25.7843
    point 28.1473, 24.4745
    point 30.3270, 23.0190
    point 32.4067, 21.4237
    point 34.3774, 19.6958
    point 36.2308, 17.8424
    point 37.9587, 15.8717
    point 39.5540, 13.7920
    point 41.0095, 11.6123
    point 42.3193, 9.3420
    point 43.4775, 6.9908
    point 44.4792, 4.5687
    point 45.3202, 2.0863
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 40.00, -16.84 to -73.16 degrees
    point 45.3202, -26.5863
    point 44.4792, -29.0687
    point 43.4775, -31.4908
    point 42.3193, -33.8420
    point 41.0095, -36.1123
    point 39.5540, -38.2920
    point 37.9587, -40.3717
    point 36.2308, -42.3424
    point 34.3774, -44.1958
    point 32.4067, -45.9237
    point 30.3270, -47.5190
    point 28.1473, -48.9745
    point 25.8770, -50.2843
    point 23.5258, -51.4425
    point 21.1037, -52.4442
    point 18.6213, -53.2852
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 5.6390, 30.4756
    point 7.0350, 30.5000
    point 8.4310, 30.4756
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 0 degree mark
    point 47.0106, -13.6040
    point 47.0350, -15.0000
    point 47.0106, -16.3960
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the -90 degree mark
    point 8.4310, -54.9756
    point 7.0350, -55.0000
    point 5.6390, -54.9756
    shape GX_LINES, 12, 6, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 7.0350, 20.5000
    point 7.0350, 30.5000
    point 37.0350, -15.0000
    point 47.0350, -15.0000
    point 7.0350, -45.0000
    point 7.0350, -55.0000
    shape GX_POINTS, 30, 16, 0x1C6C94FF    # B0XX: Mod X or Mod Y without B
    point 40.2000, -29.0530
    point 40.2000, 4.5530
    point 38.7949, -31.4471
    point 38.7949, 6.9471
    point 39.7903, -35.2771
    point 39.7903, 10.7771
    point 21.0880, -48.1650
    point 21.0880, 23.6650
    point 23.4821, -46.7599
    point 23.4821, 22.2599
    point 27.3121, -47.7553
    point 27.3121, 23.2553
    point 29.0998, -45.1373
    point 29.0998, 20.6373
    point 32.6134, -45.5938
    point 32.6134, 21.0938
    shape GX_POINTS, 30, 25, 0x30C8FFFF    # B0XX: Mod X or Mod Y, with B
    point 40.2850, -15.0000
    point 7.0350, -45.7500
    point 7.0350, 21.2500
    point 43.6939, -30.5675
    point 43.6939, 6.0675
    point 42.3208, -33.1470
    point 42.3208, 8.6470
    point 41.0510, -36.0099
    point 41.0510, 11.5099
    point 37.9479, -37.5297
    point 37.9479, 13.0297
    point 35.0754, -38.6419
    point 35.0754, 14.1419
    point 7.0350, -49.7500
    point 7.0350, 25.2500
    point 22.6025, -51.6589
    point 22.6025, 27.1589
    point 25.1820, -50.2858
    point 25.1820, 25.7858
    point 28.0449, -49.0160
    point 28.0449, 24.5160
    point 30.6232, -47.1201
    point 30.6232, 22.6201
    point 31.5086, -44.6808
    point 31.5086, 20.1808
    shape GX_POINTS, 30, 5, 0xFFFFFFFF    # B0XX: no modifier
    point 47.0350, -15.0000
    point 7.0350, -55.0000
    point 7.0350, 30.5000
    point 35.1771, -43.1421
    point 35.1771, 18.6421
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.5350, -9.5000
    point 9.5350, -9.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.5350, -17.5000
    point 9.5350, -12.5000
    point 4.5350, -12.5000
    point 9.5350, -17.5000
    end_shapes
    character 2    # Captain Falcon
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 18.4350, -54.6000
    point 26.7350, -30.1000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 18.4350, -54.6000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.0350, -19.5000
    point 9.0350, -14.5000
    point 4.0350, -14.5000
    point 9.0350, -19.5000
    end_shapes
    character 9    # Peach
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 9.4000, -51.8000
    point 10.1000, -49.4000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 9.4000, -51.8000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 3.5000, -17.5000
    point 8.5000, -12.5000
    point 3.5000, -12.5000
    point 8.5000, -17.5000
    end_shapes
    character 12    # Pikachu
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, 73.16 to 16.84 degrees
    point 19.7949, 41.2353
    point 20.7154, 38.9133
    point 21.6257, 36.9189
    point 22.5249, 35.1627
    point 23.4120, 33.5831
    point 24.2860, 32.1361
    point 25.1460, 30.7898
    point 25.9911, 29.5202
    point 26.8203, 28.3093
    point 27.6329, 27.1430
    point 28.5009, 26.1125
    point 29.5406, 25.3417
    point 30.5545, 24.5372
    point 31.5416, 23.6999
    point 32.5006, 22.8308
    point 33.4307, 21.9307
    point 34.3308, 21.0006
    point 35.1999, 20.0416
    point 36.0372, 19.0545
    point 36.8417, 18.0406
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
    point 52.7353, 8.2949
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, -16.84 to -73.16 degrees
    point 52.7353, -25.2949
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
    point 36.8417, -35.0406
    point 36.0372, -36.0545
    point 35.1999, -37.0416
    point 34.3308, -38.0006
    point 33.4307, -38.9307
    point 32.5006, -39.8308
    point 31.5416, -40.6999
    point 30.5545, -41.5372
    point 29.5406, -42.3417
    point 28.5009, -43.1125
    point 27.6329, -44.1430
    point 26.8203, -45.3093
    point 25.9911, -46.5202
    point 25.1460, -47.7898
    point 24.2860, -49.1361
    point 23.4120, -50.5831
    point 22.5249, -52.1627
    point 21.6257, -53.9189
    point 20.7154, -55.9133
    point 19.7949, -58.2353
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 90 degree mark
    point 4.1215, 33.4759
    point 5.5000, 33.5000
    point 6.8785, 33.4759
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 0 degree mark
    point 44.9759, -9.6215
    point 45.0000, -11.0000
    point 44.9759, -12.3785
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the -90 degree mark
    point 6.8785, -50.4759
    point 5.5000, -50.5000
    point 4.1215, -50.4759
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 49.50, 73.16 to 16.84 degrees, around the snap
    point 19.8381, 41.3779
    point 22.9101, 40.3372
    point 25.9073, 39.0976
    point 28.8170, 37.6643
    point 31.6265, 36.0435
    point 34.3239, 34.2422
    point 36.8975, 32.2681
    point 39.3362, 30.1297
    point 41.6297, 27.8362
    point 43.7681, 25.3975
    point 45.7422, 22.8239
    point 47.5435, 20.1265
    point 49.1643, 17.3170
    point 50.5976, 14.4073
    point 51.8372, 11.4101
    point 52.8779, 8.3381
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 49.50, -16.84 to -73.16 degrees
    point 52.8779, -25.3381
    point 51.8372, -28.4101
    point 50.5976, -31.4073
    point 49.1643, -34.3170
    point 47.5435, -37.1265
    point 45.7422, -39.8239
    point 43.7681, -42.3975
    point 41.6297, -44.8362
    point 39.3362, -47.1297
    point 36.8975, -49.2681
    point 34.3239, -51.2422
    point 31.6265, -53.0435
    point 28.8170, -54.6643
    point 25.9073, -56.0976
    point 22.9101, -57.3372
    point 19.8381, -58.3779
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 3.7725, 43.4698
    point 5.5000, 43.5000
    point 7.2275, 43.4698
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 0 degree mark
    point 54.9698, -9.2725
    point 55.0000, -11.0000
    point 54.9698, -12.7275
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the -90 degree mark
    point 7.2275, -60.4698
    point 5.5000, -60.5000
    point 3.7725, -60.4698
    shape GX_LINES, 12, 6, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 5.5000, 33.5000
    point 5.5000, 43.5000
    point 45.0000, -11.0000
    point 55.0000, -11.0000
    point 5.5000, -50.5000
    point 5.5000, -60.5000
    shape GX_POINTS, 30, 16, 0x1C6C94FF    # B0XX: Mod X or Mod Y without B
    point 47.4122, -28.7594
    point 47.4122, 11.7594
    point 45.6958, -31.8157
    point 45.6958, 14.8157
    point 46.3328, -36.2775
    point 46.3328, 19.2775
    point 23.2594, -52.9122
    point 23.2594, 35.9122
    point 26.3157, -51.1958
    point 26.3157, 34.1958
    point 30.7775, -51.8328
    point 30.7775, 34.8328
    point 33.1768, -48.8025
    point 33.1768, 31.8025
    point 37.1719, -48.8821
    point 37.1719, 31.8821
    shape GX_POINTS, 30, 25, 0x30C8FFFF    # B0XX: Mod X or Mod Y, with B
    point 48.2500, -11.0000
    point 5.5000, -51.2500
    point 5.5000, 34.2500
    point 50.9031, -30.2808
    point 50.9031, 13.2808
    point 49.2340, -33.4918
    point 49.2340, 16.4918
    point 47.5985, -37.0020
    point 47.5985, 20.0020
    point 44.0902, -39.1251
    point 44.0902, 22.1251
    point 40.8034, -40.7656
    point 40.8034, 23.7656
    point 5.5000, -55.2500
    point 5.5000, 38.2500
    point 24.7808, -56.4031
    point 24.7808, 39.4031
    point 27.9918, -54.7340
    point 27.9918, 37.7340
    point 31.5020, -53.0985
    point 31.5020, 36.0985
    point 34.7113, -50.7771
    point 34.7113, 33.7771
    point 36.0174, -48.0104
    point 36.0174, 31.0104
    shape GX_POINTS, 30, 5, 0xFFFFFFFF    # B0XX: no modifier
    point 55.0000, -11.0000
    point 5.5000, -60.5000
    point 5.5000, 43.5000
    point 40.3597, -45.8597
    point 40.3597, 28.8597
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 3.0000, -6.0000
    point 8.0000, -6.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 3.0000, -13.5000
    point 8.0000, -8.5000
    point 3.0000, -8.5000
    point 8.0000, -13.5000
    end_shapes
    character 13    # Samus
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 6.0150, -57.3000
    point 6.0150, -54.0000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 6.0150, -57.3000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 3.5150, -12.5000
    point 8.5150, -7.5000
    point 3.5150, -7.5000
    point 8.5150, -12.5000
    end_shapes
    character 17    # Luigi
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 7.1800, -60.9000
    point 7.1800, -52.9000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 7.1800, -60.9000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.6800, -17.5000
    point 9.6800, -12.5000
    point 4.6800, -12.5000
    point 9.6800, -17.5000
    end_shapes
    character 0    # Mario
    shape GX_LINES, 12, 2, 0x1C6C94FF    # stick toward the stage (18 degrees): fastest grab to slowest
    point 36.2979, -47.9840
    point 37.2423, -40.2117
    shape GX_POINTS, 42, 1, 0x1C6C94FF    # stick toward the stage (18 degrees): up-B here
    point 36.2979, -47.9840
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 24.6750, -55.4000
    point 27.9750, -48.3000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 24.6750, -55.4000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.5750, -17.5000
    point 9.5750, -12.5000
    point 4.5750, -12.5000
    point 9.5750, -17.5000
    end_shapes
    character 21    # Dr. Mario
    shape GX_LINES, 12, 2, 0x1C6C94FF    # stick toward the stage (18 degrees): fastest grab to slowest
    point 36.2929, -47.9840
    point 37.2373, -40.2117
    shape GX_POINTS, 42, 1, 0x1C6C94FF    # stick toward the stage (18 degrees): up-B here
    point 36.2929, -47.9840
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 24.6700, -55.4000
    point 27.9700, -48.3000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 24.6700, -55.4000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.5700, -17.5000
    point 9.5700, -12.5000
    point 4.5700, -12.5000
    point 9.5700, -17.5000
    end_shapes
    character 25    # Ganondorf
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 20.5350, -58.9000
    point 29.8350, -31.6000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 20.5350, -58.9000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.8350, -19.5000
    point 9.8350, -14.5000
    point 4.8350, -14.5000
    point 9.8350, -19.5000
    end_shapes
    character 16    # Mewtwo
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, 73.16 to 16.84 degrees
    point 21.5097, 39.7139
    point 22.4458, 37.3868
    point 23.3716, 35.3869
    point 24.2860, 33.6247
    point 25.1881, 32.0386
    point 26.0769, 30.5847
    point 26.9515, 29.2309
    point 27.8109, 27.9533
    point 28.6542, 26.7340
    point 29.4806, 25.5588
    point 30.3620, 24.5190
    point 31.4149, 23.7384
    point 32.4417, 22.9237
    point 33.4412, 22.0759
    point 34.4124, 21.1958
    point 35.3543, 20.2843
    point 36.2658, 19.3424
    point 37.1459, 18.3712
    point 37.9937, 17.3717
    point 38.8084, 16.3449
    point 39.5890, 15.2920
    point 40.6288, 14.4106
    point 41.8040, 13.5842
    point 43.0233, 12.7409
    point 44.3009, 11.8815
    point 45.6547, 11.0069
    point 47.1086, 10.1181
    point 48.6947, 9.2160
    point 50.4569, 8.3016
    point 52.4568, 7.3758
    point 54.7839, 6.4397
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, -16.84 to -73.16 degrees
    point 54.7839, -28.4397
    point 52.4568, -29.3758
    point 50.4569, -30.3016
    point 48.6947, -31.2160
    point 47.1086, -32.1181
    point 45.6547, -33.0069
    point 44.3009, -33.8815
    point 43.0233, -34.7409
    point 41.8040, -35.5842
    point 40.6288, -36.4106
    point 39.5890, -37.2920
    point 38.8084, -38.3449
    point 37.9937, -39.3717
    point 37.1459, -40.3712
    point 36.2658, -41.3424
    point 35.3543, -42.2843
    point 34.4124, -43.1958
    point 33.4412, -44.0759
    point 32.4417, -44.9237
    point 31.4149, -45.7384
    point 30.3620, -46.5190
    point 29.4806, -47.5588
    point 28.6542, -48.7340
    point 27.8109, -49.9533
    point 26.9515, -51.2309
    point 26.0769, -52.5847
    point 25.1881, -54.0386
    point 24.2860, -55.6247
    point 23.3716, -57.3869
    point 22.4458, -59.3868
    point 21.5097, -61.7139
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 90 degree mark
    point 5.6740, 31.9756
    point 7.0700, 32.0000
    point 8.4660, 31.9756
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 0 degree mark
    point 47.0456, -12.6040
    point 47.0700, -14.0000
    point 47.0456, -15.3960
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the -90 degree mark
    point 8.4660, -53.9756
    point 7.0700, -54.0000
    point 5.6740, -53.9756
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 50.00, 73.16 to 16.84 degrees, around the snap
    point 21.5529, 39.8565
    point 24.6559, 38.8053
    point 27.6835, 37.5531
    point 30.6225, 36.1053
    point 33.4604, 34.4682
    point 36.1850, 32.6487
    point 38.7846, 30.6547
    point 41.2480, 28.4947
    point 43.5647, 26.1780
    point 45.7247, 23.7146
    point 47.7187, 21.1150
    point 49.5382, 18.3904
    point 51.1753, 15.5525
    point 52.6231, 12.6135
    point 53.8753, 9.5859
    point 54.9265, 6.4829
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 50.00, -16.84 to -73.16 degrees
    point 54.9265, -28.4829
    point 53.8753, -31.5859
    point 52.6231, -34.6135
    point 51.1753, -37.5525
    point 49.5382, -40.3904
    point 47.7187, -43.1150
    point 45.7247, -45.7146
    point 43.5647, -48.1780
    point 41.2480, -50.4947
    point 38.7846, -52.6547
    point 36.1850, -54.6487
    point 33.4604, -56.4682
    point 30.6225, -58.1053
    point 27.6835, -59.5531
    point 24.6559, -60.8053
    point 21.5529, -61.8565
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 5.3250, 41.9695
    point 7.0700, 42.0000
    point 8.8150, 41.9695
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 0 degree mark
    point 57.0395, -12.2550
    point 57.0700, -14.0000
    point 57.0395, -15.7450
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the -90 degree mark
    point 8.8150, -63.9695
    point 7.0700, -64.0000
    point 5.3250, -63.9695
    shape GX_LINES, 12, 6, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 7.0700, 32.0000
    point 7.0700, 42.0000
    point 47.0700, -14.0000
    point 57.0700, -14.0000
    point 7.0700, -54.0000
    point 7.0700, -64.0000
    shape GX_POINTS, 30, 16, 0x1C6C94FF    # B0XX: Mod X or Mod Y without B
    point 49.4426, -31.9545
    point 49.4426, 9.9545
    point 47.7098, -35.0456
    point 47.7098, 13.0456
    point 48.3280, -39.5406
    point 48.3280, 17.5406
    point 25.0245, -56.3726
    point 25.0245, 34.3726
    point 28.1156, -54.6398
    point 28.1156, 32.6398
    point 32.6106, -55.2580
    point 32.6106, 33.2580
    point 35.0422, -52.2059
    point 35.0422, 30.2059
    point 39.0626, -52.2657
    point 39.0626, 30.2657
    shape GX_POINTS, 30, 25, 0x30C8FFFF    # B0XX: Mod X or Mod Y, with B
    point 50.3200, -14.0000
    point 7.0700, -54.7500
    point 7.0700, 32.7500
    point 52.9333, -33.4762
    point 52.9333, 11.4762
    point 51.2486, -36.7204
    point 51.2486, 14.7204
    point 49.5939, -40.2648
    point 49.5939, 18.2648
    point 46.0643, -42.4196
    point 46.0643, 20.4196
    point 42.7557, -44.0879
    point 42.7557, 22.0879
    point 7.0700, -58.7500
    point 7.0700, 36.7500
    point 26.5462, -59.8633
    point 26.5462, 37.8633
    point 29.7904, -58.1786
    point 29.7904, 36.1786
    point 33.3348, -56.5239
    point 33.3348, 34.5239
    point 36.5773, -54.1801
    point 36.5773, 32.1801
    point 37.9054, -51.3962
    point 37.9054, 29.3962
    shape GX_POINTS, 30, 5, 0xFFFFFFFF    # B0XX: no modifier
    point 57.0700, -14.0000
    point 7.0700, -64.0000
    point 7.0700, 42.0000
    point 42.2832, -49.2132
    point 42.2832, 27.2132
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.5700, -8.0000
    point 9.5700, -8.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.5700, -16.5000
    point 9.5700, -11.5000
    point 4.5700, -11.5000
    point 9.5700, -16.5000
    end_shapes
    character 19    # Zelda
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, 73.16 to 16.84 degrees
    point 30.7363, 75.5852
    point 31.9844, 70.7257
    point 33.2187, 66.6124
    point 34.4380, 63.0483
    point 35.6408, 59.8973
    point 36.8259, 57.0626
    point 37.9920, 54.4731
    point 39.1379, 52.0761
    point 40.2623, 49.8313
    point 41.3641, 47.7074
    point 42.6026, 45.9044
    point 44.2346, 44.6945
    point 45.8261, 43.4318
    point 47.3754, 42.1176
    point 48.8807, 40.7534
    point 50.3406, 39.3406
    point 51.7534, 37.8807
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
    point 77.6124, 22.2187
    point 81.7257, 20.9844
    point 86.5852, 19.7363
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, -16.84 to -73.16 degrees
    point 86.5852, -34.2363
    point 81.7257, -35.4844
    point 77.6124, -36.7187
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
    point 51.7534, -52.3807
    point 50.3406, -53.8406
    point 48.8807, -55.2534
    point 47.3754, -56.6176
    point 45.8261, -57.9318
    point 44.2346, -59.1945
    point 42.6026, -60.4044
    point 41.3641, -62.2074
    point 40.2623, -64.3313
    point 39.1379, -66.5761
    point 37.9920, -68.9731
    point 36.8259, -71.5626
    point 35.6408, -74.3973
    point 34.4380, -77.5483
    point 33.2187, -81.1124
    point 31.9844, -85.2257
    point 30.7363, -90.0852
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 90 degree mark
    point 4.3362, 57.4622
    point 6.5000, 57.5000
    point 8.6638, 57.4622
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 0 degree mark
    point 68.4622, -7.8362
    point 68.5000, -10.0000
    point 68.4622, -12.1638
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the -90 degree mark
    point 8.6638, -71.9622
    point 6.5000, -72.0000
    point 4.3362, -71.9622
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 84.00, 73.16 to 16.84 degrees, around the snap
    point 30.8313, 75.8989
    point 36.0444, 74.1329
    point 41.1306, 72.0292
    point 46.0682, 69.5969
    point 50.8359, 66.8465
    point 55.4132, 63.7898
    point 59.7805, 60.4399
    point 63.9191, 56.8111
    point 67.8111, 52.9191
    point 71.4399, 48.7805
    point 74.7898, 44.4132
    point 77.8465, 39.8359
    point 80.5969, 35.0682
    point 83.0292, 30.1306
    point 85.1329, 25.0444
    point 86.8989, 19.8313
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 84.00, -16.84 to -73.16 degrees
    point 86.8989, -34.3313
    point 85.1329, -39.5444
    point 83.0292, -44.6306
    point 80.5969, -49.5682
    point 77.8465, -54.3359
    point 74.7898, -58.9132
    point 71.4399, -63.2805
    point 67.8111, -67.4191
    point 63.9191, -71.3111
    point 59.7805, -74.9399
    point 55.4132, -78.2898
    point 50.8359, -81.3465
    point 46.0682, -84.0969
    point 41.1306, -86.5292
    point 36.0444, -88.6329
    point 30.8313, -90.3989
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 3.5684, 79.4488
    point 6.5000, 79.5000
    point 9.4316, 79.4488
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 0 degree mark
    point 90.4488, -7.0684
    point 90.5000, -10.0000
    point 90.4488, -12.9316
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the -90 degree mark
    point 9.4316, -93.9488
    point 6.5000, -94.0000
    point 3.5684, -93.9488
    shape GX_LINES, 12, 6, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 6.5000, 57.5000
    point 6.5000, 79.5000
    point 68.5000, -10.0000
    point 90.5000, -10.0000
    point 6.5000, -72.0000
    point 6.5000, -94.0000
    shape GX_POINTS, 30, 20, 0x1C6C94FF    # B0XX: Mod X or Mod Y without B
    point 75.7801, -39.3560
    point 75.7801, 24.8560
    point 72.8198, -44.3442
    point 72.8198, 29.8442
    point 75.1606, -52.5042
    point 75.1606, 38.0042
    point 69.5745, -56.1796
    point 69.5745, 41.6796
    point 63.8203, -59.1317
    point 63.8203, 44.6317
    point 35.8560, -79.2801
    point 35.8560, 64.7801
    point 40.8442, -76.3198
    point 40.8442, 61.8198
    point 49.0042, -78.6606
    point 49.0042, 64.1606
    point 52.6796, -73.0745
    point 52.6796, 58.5745
    point 60.2068, -74.2376
    point 60.2068, 59.7376
    shape GX_POINTS, 30, 25, 0x30C8FFFF    # B0XX: Mod X or Mod Y, with B
    point 75.6500, -10.0000
    point 6.5000, -73.6500
    point 6.5000, 59.1500
    point 83.4678, -42.6849
    point 83.4678, 28.1849
    point 80.5715, -48.0939
    point 80.5715, 33.5939
    point 77.9319, -54.1197
    point 77.9319, 39.6197
    point 71.2757, -57.2094
    point 71.2757, 42.7094
    point 65.1309, -59.4339
    point 65.1309, 44.9339
    point 6.5000, -82.4500
    point 6.5000, 67.9500
    point 39.1849, -86.9678
    point 39.1849, 72.4678
    point 44.5939, -84.0715
    point 44.5939, 69.5715
    point 50.6197, -81.4319
    point 50.6197, 66.9319
    point 56.0264, -77.4402
    point 56.0264, 62.9402
    point 57.7973, -72.2116
    point 57.7973, 57.7116
    shape GX_POINTS, 30, 5, 0xFFFFFFFF    # B0XX: no modifier
    point 90.5000, -10.0000
    point 6.5000, -94.0000
    point 6.5000, 79.5000
    point 65.5843, -69.0843
    point 65.5843, 54.5843
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.0000, -4.5000
    point 9.0000, -4.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.0000, -12.5000
    point 9.0000, -7.5000
    point 4.0000, -7.5000
    point 9.0000, -12.5000
    end_shapes
    character 26    # Roy
    shape GX_LINES, 12, 2, 0x1C6C94FF    # stick toward the stage (40 degrees): fastest grab to slowest
    point 45.1314, -43.1827
    point 37.8899, -33.4636
    shape GX_POINTS, 42, 1, 0x1C6C94FF    # stick toward the stage (40 degrees): up-B here
    point 45.1314, -43.1827
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 19.4050, -61.5000
    point 20.1050, -49.4000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 19.4050, -61.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.6050, -19.5000
    point 9.6050, -14.5000
    point 4.6050, -14.5000
    point 9.6050, -19.5000
    end_shapes
    character 23    # Pichu
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, 73.16 to 16.84 degrees
    point 15.6580, 30.5655
    point 16.2071, 28.6057
    point 16.7502, 26.9427
    point 17.2867, 25.4979
    point 17.8159, 24.2166
    point 18.3374, 23.0603
    point 18.8505, 22.0006
    point 19.3547, 21.0164
    point 19.8494, 20.0915
    point 20.3342, 19.2135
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
    point 35.4427, 8.2502
    point 37.1057, 7.7071
    point 39.0655, 7.1580
    shape GX_LINESTRIP, 10, 31, 0x1C6C94FF    # least tilt that aims, -16.84 to -73.16 degrees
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
    point 20.3342, -28.2135
    point 19.8494, -29.0915
    point 19.3547, -30.0164
    point 18.8505, -31.0006
    point 18.3374, -32.0603
    point 17.8159, -33.2166
    point 17.2867, -34.4979
    point 16.7502, -35.9427
    point 16.2071, -37.6057
    point 15.6580, -39.5655
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 90 degree mark
    point 4.5787, 23.3839
    point 5.5000, 23.4000
    point 6.4213, 23.3839
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the 0 degree mark
    point 31.8839, -5.0787
    point 31.9000, -6.0000
    point 31.8839, -6.9213
    shape GX_LINESTRIP, 10, 3, 0x1C6C94FF    # least tilt through the -90 degree mark
    point 6.4213, -32.3839
    point 5.5000, -32.4000
    point 4.5787, -32.3839
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 35.20, 73.16 to 16.84 degrees, around the snap
    point 15.6960, 30.6910
    point 17.8805, 29.9509
    point 20.0119, 29.0694
    point 22.0810, 28.0501
    point 24.0789, 26.8976
    point 25.9970, 25.6167
    point 27.8271, 24.2129
    point 29.5613, 22.6923
    point 31.1923, 21.0613
    point 32.7129, 19.3271
    point 34.1167, 17.4970
    point 35.3976, 15.5789
    point 36.5501, 13.5810
    point 37.5694, 11.5119
    point 38.4509, 9.3805
    point 39.1910, 7.1960
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 35.20, -16.84 to -73.16 degrees
    point 39.1910, -16.1960
    point 38.4509, -18.3805
    point 37.5694, -20.5119
    point 36.5501, -22.5810
    point 35.3976, -24.5789
    point 34.1167, -26.4970
    point 32.7129, -28.3271
    point 31.1923, -30.0613
    point 29.5613, -31.6923
    point 27.8271, -33.2129
    point 25.9970, -34.6167
    point 24.0789, -35.8976
    point 22.0810, -37.0501
    point 20.0119, -38.0694
    point 17.8805, -38.9509
    point 15.6960, -39.6910
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 4.2715, 32.1786
    point 5.5000, 32.2000
    point 6.7285, 32.1786
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 0 degree mark
    point 40.6786, -4.7715
    point 40.7000, -6.0000
    point 40.6786, -7.2285
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the -90 degree mark
    point 6.7285, -41.1786
    point 5.5000, -41.2000
    point 4.2715, -41.1786
    shape GX_LINES, 12, 6, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 5.5000, 23.4000
    point 5.5000, 32.2000
    point 31.9000, -6.0000
    point 40.7000, -6.0000
    point 5.5000, -32.4000
    point 5.5000, -41.2000
    shape GX_POINTS, 30, 16, 0x1C6C94FF    # B0XX: Mod X or Mod Y without B
    point 34.6852, -18.3666
    point 34.6852, 9.3666
    point 33.4487, -20.4734
    point 33.4487, 11.4734
    point 34.3247, -23.8438
    point 34.3247, 14.8438
    point 17.8666, -35.1852
    point 17.8666, 26.1852
    point 19.9734, -33.9487
    point 19.9734, 24.9487
    point 23.3438, -34.8247
    point 23.3438, 25.8247
    point 24.9170, -32.5208
    point 24.9170, 23.5208
    point 28.0090, -32.9225
    point 28.0090, 23.9225
    shape GX_POINTS, 30, 25, 0x30C8FFFF    # B0XX: Mod X or Mod Y, with B
    point 34.7600, -6.0000
    point 5.5000, -33.0600
    point 5.5000, 24.0600
    point 37.7598, -19.6994
    point 37.7598, 10.6994
    point 36.5515, -21.9693
    point 36.5515, 12.9693
    point 35.4340, -24.4887
    point 35.4340, 15.4887
    point 32.7033, -25.8262
    point 32.7033, 16.8262
    point 30.1756, -26.8049
    point 30.1756, 17.8049
    point 5.5000, -36.5800
    point 5.5000, 27.5800
    point 19.1994, -38.2598
    point 19.1994, 29.2598
    point 21.4693, -37.0515
    point 21.4693, 28.0515
    point 23.9887, -35.9340
    point 23.9887, 26.9340
    point 26.2576, -34.2657
    point 26.2576, 25.2657
    point 27.0368, -32.1191
    point 27.0368, 23.1191
    shape GX_POINTS, 30, 5, 0xFFFFFFFF    # B0XX: no modifier
    point 40.7000, -6.0000
    point 5.5000, -41.2000
    point 5.5000, 32.2000
    point 30.2651, -30.7651
    point 30.2651, 21.7651
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 3.0000, -3.0000
    point 8.0000, -3.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 3.0000, -8.5000
    point 8.0000, -3.5000
    point 3.0000, -3.5000
    point 8.0000, -8.5000
    end_shapes
    character 4    # Kirby
    shape GX_LINES, 12, 2, 0x30C8FFFF    # stick held up: fastest grab to slowest
    point 6.0000, -60.7000
    point 6.0000, -8.8000
    shape GX_POINTS, 42, 1, 0x30C8FFFF    # stick held up: up-B here
    point 6.0000, -60.7000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 3.5000, -11.0000
    point 8.5000, -6.0000
    point 3.5000, -6.0000
    point 8.5000, -11.0000
    end_shapes
    end_characters

    # Knockback rings: kind, the up-B's first and last action states, then the
    # guide to draw instead while any of that kind has knockback left, with
    # the ring's lower half grayed, then that half moved for each of them.
    knockback_of 1, 353, 359    # Fox
    shape GX_LINESTRIP, 10, 16, 0xFF60E0FF    # Landing Line, -16.84 to -73.16 degrees: up-B from above it to land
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
    shape GX_LINESTRIP, 10, 3, 0xFF60E0FF    # Landing Line through level
    point 81.4504, 0.6443
    point 81.5000, -2.2000
    point 81.4504, -5.0443
    shape GX_LINES, 12, 2, 0xFF60E0FF    # straight across: from this high, hold straight to land
    point 75.5000, -2.2000
    point 87.5000, -2.2000
    shape GX_QUADS, 0, 40, 0x40000040    # the gaps, filled: no stick aims at the X from in them
    point 6.5000, 32.2500
    point 6.5000, 73.0000
    point 11.2873, 72.8593
    point 8.8937, 32.1796
    point 8.8937, 32.1796
    point 11.2873, 72.8593
    point 16.0581, 72.4376
    point 11.2790, 31.9688
    point 11.2790, 31.9688
    point 16.0581, 72.4376
    point 20.7959, 71.7364
    point 13.6479, 31.6182
    point 13.6479, 31.6182
    point 20.7959, 71.7364
    point 25.4843, 70.7581
    point 15.9921, 31.1291
    point 15.9921, 31.1291
    point 25.4843, 70.7581
    point 30.1071, 69.5061
    point 18.3036, 30.5031
    point 47.2500, -8.5000
    point 88.0000, -8.5000
    point 87.8593, -3.7127
    point 47.1796, -6.1063
    point 47.1796, -6.1063
    point 87.8593, -3.7127
    point 87.4376, 1.0581
    point 46.9688, -3.7210
    point 46.9688, -3.7210
    point 87.4376, 1.0581
    point 86.7364, 5.7959
    point 46.6182, -1.3521
    point 46.6182, -1.3521
    point 86.7364, 5.7959
    point 85.7581, 10.4843
    point 46.1291, 0.9921
    point 46.1291, 0.9921
    point 85.7581, 10.4843
    point 84.5061, 15.1071
    point 45.5031, 3.3036
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 81.50, 73.16 to 16.84 degrees, around the snap
    point 30.1071, 69.5061
    point 35.1651, 67.7926
    point 40.1000, 65.7516
    point 44.8906, 63.3917
    point 49.5164, 60.7231
    point 53.9575, 57.7574
    point 58.1948, 54.5071
    point 62.2102, 50.9864
    point 65.9864, 47.2102
    point 69.5071, 43.1948
    point 72.7574, 38.9575
    point 75.7231, 34.5164
    point 78.3917, 29.8906
    point 80.7516, 25.1000
    point 82.7926, 20.1651
    point 84.5061, 15.1071
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 3.6557, 72.9504
    point 6.5000, 73.0000
    point 9.3443, 72.9504
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 6.5000, 67.0000
    point 6.5000, 79.0000
    shape GX_LINESTRIP, 10, 16, 0x787878FF    # grayed out: ring at the full travel 81.50, -16.84 to -73.16 degrees
    point 84.5061, -36.6071
    point 82.7926, -41.6651
    point 80.7516, -46.6000
    point 78.3917, -51.3906
    point 75.7231, -56.0164
    point 72.7574, -60.4575
    point 69.5071, -64.6948
    point 65.9864, -68.7102
    point 62.2102, -72.4864
    point 58.1948, -76.0071
    point 53.9575, -79.2574
    point 49.5164, -82.2231
    point 44.8906, -84.8917
    point 40.1000, -87.2516
    point 35.1651, -89.2926
    point 30.1071, -91.0061
    shape GX_LINESTRIP, 10, 12, 0x787878FF    # grayed out: ring at the full travel 81.50, -106.84 to -150.00 degrees
    point -17.1071, -91.0061
    point -22.3898, -89.2078
    point -27.5371, -87.0522
    point -32.5247, -84.5495
    point -37.3294, -81.7112
    point -41.9287, -78.5509
    point -46.3008, -75.0832
    point -50.4255, -71.3245
    point -54.2832, -67.2923
    point -57.8560, -63.0056
    point -61.1271, -58.4844
    point -64.0811, -53.7500
    shape GX_LINESTRIP, 10, 3, 0x787878FF    # grayed out: ring through the 0 degree mark
    point 87.9504, -10.1557
    point 88.0000, -13.0000
    point 87.9504, -15.8443
    shape GX_LINESTRIP, 10, 3, 0x787878FF    # grayed out: ring through the -90 degree mark
    point 9.3443, -94.4504
    point 6.5000, -94.5000
    point 3.6557, -94.4504
    shape GX_LINES, 12, 4, 0x787878FF    # grayed out: straight across, up and down: hold straight here
    point 82.0000, -13.0000
    point 94.0000, -13.0000
    point 6.5000, -88.5000
    point 6.5000, -100.5000
    shape GX_POINTS, 30, 10, 0x30C8FFFF    # B0XX: Mod X or Mod Y, B held or not
    point 81.5162, 23.3562
    point 78.9770, 28.7739
    point 75.8401, 34.3277
    point 72.3637, 39.5024
    point 68.8086, 44.0347
    point 38.3562, 66.5162
    point 43.7739, 63.9770
    point 49.3277, 60.8401
    point 54.7406, 57.1894
    point 58.3488, 54.3805
    shape GX_POINTS, 30, 2, 0xFFFFFFFF    # B0XX: no modifier
    point 6.5000, 73.0000
    point 64.1292, 49.1292
    shape GX_POINTS, 30, 18, 0x787878FF    # grayed out: B0XX: Mod X or Mod Y, B held or not
    point 81.5162, -44.8562
    point 78.9770, -50.2739
    point 75.8401, -55.8277
    point -62.8401, -55.8277
    point 72.3637, -61.0024
    point -59.3637, -61.0024
    point 68.8086, -65.5347
    point -55.8086, -65.5347
    point 38.3562, -88.0162
    point -25.3562, -88.0162
    point 43.7739, -85.4770
    point -30.7739, -85.4770
    point 49.3277, -82.3401
    point -36.3277, -82.3401
    point 54.7406, -78.6894
    point -41.7406, -78.6894
    point 58.3488, -75.8805
    point -45.3488, -75.8805
    shape GX_POINTS, 30, 4, 0x787878FF    # grayed out: B0XX: no modifier
    point 88.0000, -13.0000
    point 6.5000, -94.5000
    point 64.1292, -70.6292
    point -51.1292, -70.6292
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.0000, -8.5000
    point 9.0000, -8.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.0000, -15.5000
    point 9.0000, -10.5000
    point 4.0000, -10.5000
    point 9.0000, -15.5000
    end_shapes
    shape GX_QUADS, 0, 60, 0x40000040, 1    # knockback ring: the gaps, filled: no stick aims at the X from in them
    point 47.2500, -13.0000
    point 88.0000, -13.0000
    point 87.8593, -17.7873
    point 47.1796, -15.3937
    point 47.1796, -15.3937
    point 87.8593, -17.7873
    point 87.4376, -22.5581
    point 46.9688, -17.7790
    point 46.9688, -17.7790
    point 87.4376, -22.5581
    point 86.7364, -27.2959
    point 46.6182, -20.1479
    point 46.6182, -20.1479
    point 86.7364, -27.2959
    point 85.7581, -31.9843
    point 46.1291, -22.4921
    point 46.1291, -22.4921
    point 85.7581, -31.9843
    point 84.5061, -36.6071
    point 45.5031, -24.8036
    point 6.5000, -53.7500
    point 6.5000, -94.5000
    point 11.2873, -94.3593
    point 8.8937, -53.6796
    point 8.8937, -53.6796
    point 11.2873, -94.3593
    point 16.0581, -93.9376
    point 11.2790, -53.4688
    point 11.2790, -53.4688
    point 16.0581, -93.9376
    point 20.7959, -93.2364
    point 13.6479, -53.1182
    point 13.6479, -53.1182
    point 20.7959, -93.2364
    point 25.4843, -92.2581
    point 15.9921, -52.6291
    point 15.9921, -52.6291
    point 25.4843, -92.2581
    point 30.1071, -91.0061
    point 18.3036, -52.0031
    point 6.5000, -53.7500
    point 6.5000, -94.5000
    point 1.7127, -94.3593
    point 4.1063, -53.6796
    point 4.1063, -53.6796
    point 1.7127, -94.3593
    point -3.0581, -93.9376
    point 1.7210, -53.4688
    point 1.7210, -53.4688
    point -3.0581, -93.9376
    point -7.7959, -93.2364
    point -0.6479, -53.1182
    point -0.6479, -53.1182
    point -7.7959, -93.2364
    point -12.4843, -92.2581
    point -2.9921, -52.6291
    point -2.9921, -52.6291
    point -12.4843, -92.2581
    point -17.1071, -91.0061
    point -5.3036, -52.0031
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF, 1    # knockback ring: ring at the full travel 81.50, -16.84 to -73.16 degrees
    point 84.5061, -36.6071
    point 82.7926, -41.6651
    point 80.7516, -46.6000
    point 78.3917, -51.3906
    point 75.7231, -56.0164
    point 72.7574, -60.4575
    point 69.5071, -64.6948
    point 65.9864, -68.7102
    point 62.2102, -72.4864
    point 58.1948, -76.0071
    point 53.9575, -79.2574
    point 49.5164, -82.2231
    point 44.8906, -84.8917
    point 40.1000, -87.2516
    point 35.1651, -89.2926
    point 30.1071, -91.0061
    shape GX_LINESTRIP, 10, 12, 0x30C8FFFF, 1    # knockback ring: ring at the full travel 81.50, -106.84 to -150.00 degrees
    point -17.1071, -91.0061
    point -22.3898, -89.2078
    point -27.5371, -87.0522
    point -32.5247, -84.5495
    point -37.3294, -81.7112
    point -41.9287, -78.5509
    point -46.3008, -75.0832
    point -50.4255, -71.3245
    point -54.2832, -67.2923
    point -57.8560, -63.0056
    point -61.1271, -58.4844
    point -64.0811, -53.7500
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the 0 degree mark
    point 87.9504, -10.1557
    point 88.0000, -13.0000
    point 87.9504, -15.8443
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the -90 degree mark
    point 9.3443, -94.4504
    point 6.5000, -94.5000
    point 3.6557, -94.4504
    shape GX_LINES, 12, 4, 0xFFFFFFFF, 1    # knockback ring: straight across, up and down: hold straight here
    point 82.0000, -13.0000
    point 94.0000, -13.0000
    point 6.5000, -88.5000
    point 6.5000, -100.5000
    shape GX_POINTS, 30, 18, 0x30C8FFFF, 1    # knockback ring: B0XX: Mod X or Mod Y, B held or not
    point 81.5162, -44.8562
    point 78.9770, -50.2739
    point 75.8401, -55.8277
    point -62.8401, -55.8277
    point 72.3637, -61.0024
    point -59.3637, -61.0024
    point 68.8086, -65.5347
    point -55.8086, -65.5347
    point 38.3562, -88.0162
    point -25.3562, -88.0162
    point 43.7739, -85.4770
    point -30.7739, -85.4770
    point 49.3277, -82.3401
    point -36.3277, -82.3401
    point 54.7406, -78.6894
    point -41.7406, -78.6894
    point 58.3488, -75.8805
    point -45.3488, -75.8805
    shape GX_POINTS, 30, 4, 0xFFFFFFFF, 1    # knockback ring: B0XX: no modifier
    point 88.0000, -13.0000
    point 6.5000, -94.5000
    point 64.1292, -70.6292
    point -51.1292, -70.6292
    end_shapes
    knockback_of 22, 353, 359    # Falco
    shape GX_LINESTRIP, 10, 16, 0xFF60E0FF    # Landing Line, -16.84 to -73.16 degrees: up-B from above it to land
    point 57.5235, -19.9084
    point 56.2599, -23.6383
    point 54.7548, -27.2774
    point 53.0146, -30.8101
    point 51.0467, -34.2213
    point 48.8597, -37.4962
    point 46.4629, -40.6209
    point 43.8666, -43.5820
    point 41.0820, -46.3666
    point 38.1209, -48.9629
    point 34.9962, -51.3597
    point 31.7213, -53.5467
    point 28.3101, -55.5146
    point 24.7774, -57.2548
    point 21.1383, -58.5369
    point 17.4084, -58.5148
    shape GX_LINESTRIP, 10, 3, 0xFF60E0FF    # Landing Line through level
    point 60.0634, -0.4025
    point 60.1000, -2.5000
    point 60.0634, -4.5975
    shape GX_LINES, 12, 2, 0xFF60E0FF    # straight across: from this high, hold straight to land
    point 54.1000, -2.5000
    point 66.1000, -2.5000
    shape GX_QUADS, 0, 40, 0x40000040    # the gaps, filled: no stick aims at the X from in them
    point 6.6500, 21.5500
    point 6.6500, 51.6000
    point 10.1803, 51.4962
    point 8.4151, 21.4981
    point 8.4151, 21.4981
    point 10.1803, 51.4962
    point 13.6984, 51.1852
    point 10.1742, 21.3426
    point 10.1742, 21.3426
    point 13.6984, 51.1852
    point 17.1921, 50.6682
    point 11.9211, 21.0841
    point 11.9211, 21.0841
    point 17.1921, 50.6682
    point 20.6494, 49.9468
    point 13.6497, 20.7234
    point 13.6497, 20.7234
    point 20.6494, 49.9468
    point 24.0584, 49.0235
    point 15.3542, 20.2618
    point 36.7000, -8.5000
    point 66.7500, -8.5000
    point 66.6462, -4.9697
    point 36.6481, -6.7349
    point 36.6481, -6.7349
    point 66.6462, -4.9697
    point 66.3352, -1.4516
    point 36.4926, -4.9758
    point 36.4926, -4.9758
    point 66.3352, -1.4516
    point 65.8182, 2.0421
    point 36.2341, -3.2289
    point 36.2341, -3.2289
    point 65.8182, 2.0421
    point 65.0968, 5.4994
    point 35.8734, -1.5003
    point 35.8734, -1.5003
    point 65.0968, 5.4994
    point 64.1735, 8.9084
    point 35.4118, 0.2042
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF    # ring at the full travel 60.10, 73.16 to 16.84 degrees, around the snap
    point 24.0584, 49.0235
    point 27.7883, 47.7599
    point 31.4274, 46.2548
    point 34.9601, 44.5146
    point 38.3713, 42.5467
    point 41.6462, 40.3597
    point 44.7709, 37.9629
    point 47.7320, 35.3666
    point 50.5166, 32.5820
    point 53.1129, 29.6209
    point 55.5097, 26.4962
    point 57.6967, 23.2213
    point 59.6646, 19.8101
    point 61.4048, 16.2774
    point 62.9099, 12.6383
    point 64.1735, 8.9084
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF    # ring through the 90 degree mark
    point 4.5525, 51.5634
    point 6.6500, 51.6000
    point 8.7475, 51.5634
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # straight across, up and down: hold straight here
    point 6.6500, 45.6000
    point 6.6500, 57.6000
    shape GX_LINESTRIP, 10, 16, 0x787878FF    # grayed out: ring at the full travel 60.10, -16.84 to -73.16 degrees
    point 64.1735, -30.4084
    point 62.9099, -34.1383
    point 61.4048, -37.7774
    point 59.6646, -41.3101
    point 57.6967, -44.7213
    point 55.5097, -47.9962
    point 53.1129, -51.1209
    point 50.5166, -54.0820
    point 47.7320, -56.8666
    point 44.7709, -59.4629
    point 41.6462, -61.8597
    point 38.3713, -64.0467
    point 34.9601, -66.0146
    point 31.4274, -67.7548
    point 27.7883, -69.2599
    point 24.0584, -70.5235
    shape GX_LINESTRIP, 10, 12, 0x787878FF    # grayed out: ring at the full travel 60.10, -106.84 to -150.00 degrees
    point -10.7584, -70.5235
    point -14.6540, -69.1974
    point -18.4497, -67.6078
    point -22.1277, -65.7622
    point -25.6708, -63.6692
    point -29.0624, -61.3387
    point -32.2865, -58.7816
    point -35.3281, -56.0098
    point -38.1729, -53.0364
    point -40.8076, -49.8753
    point -43.2198, -46.5412
    point -45.3981, -43.0500
    shape GX_LINESTRIP, 10, 3, 0x787878FF    # grayed out: ring through the 0 degree mark
    point 66.7134, -10.9025
    point 66.7500, -13.0000
    point 66.7134, -15.0975
    shape GX_LINESTRIP, 10, 3, 0x787878FF    # grayed out: ring through the -90 degree mark
    point 8.7475, -73.0634
    point 6.6500, -73.1000
    point 4.5525, -73.0634
    shape GX_LINES, 12, 4, 0x787878FF    # grayed out: straight across, up and down: hold straight here
    point 60.7500, -13.0000
    point 72.7500, -13.0000
    point 6.6500, -67.1000
    point 6.6500, -79.1000
    shape GX_POINTS, 30, 10, 0x30C8FFFF    # B0XX: Mod X or Mod Y, B held or not
    point 61.9687, 14.9915
    point 60.0962, 18.9866
    point 57.7829, 23.0821
    point 55.2194, 26.8980
    point 52.5978, 30.2403
    point 30.1415, 46.8187
    point 34.1366, 44.9462
    point 38.2321, 42.6329
    point 42.2237, 39.9408
    point 44.8845, 37.8695
    shape GX_POINTS, 30, 2, 0xFFFFFFFF    # B0XX: no modifier
    point 6.6500, 51.6000
    point 49.1471, 33.9971
    shape GX_POINTS, 30, 18, 0x787878FF    # grayed out: B0XX: Mod X or Mod Y, B held or not
    point 61.9687, -36.4915
    point 60.0962, -40.4866
    point 57.7829, -44.5821
    point -44.4829, -44.5821
    point 55.2194, -48.3980
    point -41.9194, -48.3980
    point 52.5978, -51.7403
    point -39.2978, -51.7403
    point 30.1415, -68.3187
    point -16.8415, -68.3187
    point 34.1366, -66.4462
    point -20.8366, -66.4462
    point 38.2321, -64.1329
    point -24.9321, -64.1329
    point 42.2237, -61.4408
    point -28.9237, -61.4408
    point 44.8845, -59.3695
    point -31.5845, -59.3695
    shape GX_POINTS, 30, 4, 0x787878FF    # grayed out: B0XX: no modifier
    point 66.7500, -13.0000
    point 6.6500, -73.1000
    point 49.1471, -55.4971
    point -35.8471, -55.4971
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.1500, -8.5000
    point 9.1500, -8.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.1500, -15.5000
    point 9.1500, -10.5000
    point 4.1500, -10.5000
    point 9.1500, -15.5000
    end_shapes
    shape GX_QUADS, 0, 60, 0x40000040, 1    # knockback ring: the gaps, filled: no stick aims at the X from in them
    point 36.7000, -13.0000
    point 66.7500, -13.0000
    point 66.6462, -16.5303
    point 36.6481, -14.7651
    point 36.6481, -14.7651
    point 66.6462, -16.5303
    point 66.3352, -20.0484
    point 36.4926, -16.5242
    point 36.4926, -16.5242
    point 66.3352, -20.0484
    point 65.8182, -23.5421
    point 36.2341, -18.2711
    point 36.2341, -18.2711
    point 65.8182, -23.5421
    point 65.0968, -26.9994
    point 35.8734, -19.9997
    point 35.8734, -19.9997
    point 65.0968, -26.9994
    point 64.1735, -30.4084
    point 35.4118, -21.7042
    point 6.6500, -43.0500
    point 6.6500, -73.1000
    point 10.1803, -72.9962
    point 8.4151, -42.9981
    point 8.4151, -42.9981
    point 10.1803, -72.9962
    point 13.6984, -72.6852
    point 10.1742, -42.8426
    point 10.1742, -42.8426
    point 13.6984, -72.6852
    point 17.1921, -72.1682
    point 11.9211, -42.5841
    point 11.9211, -42.5841
    point 17.1921, -72.1682
    point 20.6494, -71.4468
    point 13.6497, -42.2234
    point 13.6497, -42.2234
    point 20.6494, -71.4468
    point 24.0584, -70.5235
    point 15.3542, -41.7618
    point 6.6500, -43.0500
    point 6.6500, -73.1000
    point 3.1197, -72.9962
    point 4.8849, -42.9981
    point 4.8849, -42.9981
    point 3.1197, -72.9962
    point -0.3984, -72.6852
    point 3.1258, -42.8426
    point 3.1258, -42.8426
    point -0.3984, -72.6852
    point -3.8921, -72.1682
    point 1.3789, -42.5841
    point 1.3789, -42.5841
    point -3.8921, -72.1682
    point -7.3494, -71.4468
    point -0.3497, -42.2234
    point -0.3497, -42.2234
    point -7.3494, -71.4468
    point -10.7584, -70.5235
    point -2.0542, -41.7618
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF, 1    # knockback ring: ring at the full travel 60.10, -16.84 to -73.16 degrees
    point 64.1735, -30.4084
    point 62.9099, -34.1383
    point 61.4048, -37.7774
    point 59.6646, -41.3101
    point 57.6967, -44.7213
    point 55.5097, -47.9962
    point 53.1129, -51.1209
    point 50.5166, -54.0820
    point 47.7320, -56.8666
    point 44.7709, -59.4629
    point 41.6462, -61.8597
    point 38.3713, -64.0467
    point 34.9601, -66.0146
    point 31.4274, -67.7548
    point 27.7883, -69.2599
    point 24.0584, -70.5235
    shape GX_LINESTRIP, 10, 12, 0x30C8FFFF, 1    # knockback ring: ring at the full travel 60.10, -106.84 to -150.00 degrees
    point -10.7584, -70.5235
    point -14.6540, -69.1974
    point -18.4497, -67.6078
    point -22.1277, -65.7622
    point -25.6708, -63.6692
    point -29.0624, -61.3387
    point -32.2865, -58.7816
    point -35.3281, -56.0098
    point -38.1729, -53.0364
    point -40.8076, -49.8753
    point -43.2198, -46.5412
    point -45.3981, -43.0500
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the 0 degree mark
    point 66.7134, -10.9025
    point 66.7500, -13.0000
    point 66.7134, -15.0975
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the -90 degree mark
    point 8.7475, -73.0634
    point 6.6500, -73.1000
    point 4.5525, -73.0634
    shape GX_LINES, 12, 4, 0xFFFFFFFF, 1    # knockback ring: straight across, up and down: hold straight here
    point 60.7500, -13.0000
    point 72.7500, -13.0000
    point 6.6500, -67.1000
    point 6.6500, -79.1000
    shape GX_POINTS, 30, 18, 0x30C8FFFF, 1    # knockback ring: B0XX: Mod X or Mod Y, B held or not
    point 61.9687, -36.4915
    point 60.0962, -40.4866
    point 57.7829, -44.5821
    point -44.4829, -44.5821
    point 55.2194, -48.3980
    point -41.9194, -48.3980
    point 52.5978, -51.7403
    point -39.2978, -51.7403
    point 30.1415, -68.3187
    point -16.8415, -68.3187
    point 34.1366, -66.4462
    point -20.8366, -66.4462
    point 38.2321, -64.1329
    point -24.9321, -64.1329
    point 42.2237, -61.4408
    point -28.9237, -61.4408
    point 44.8845, -59.3695
    point -31.5845, -59.3695
    shape GX_POINTS, 30, 4, 0xFFFFFFFF, 1    # knockback ring: B0XX: no modifier
    point 66.7500, -13.0000
    point 6.6500, -73.1000
    point 49.1471, -55.4971
    point -35.8471, -55.4971
    end_shapes
    end_characters
    .endm

    .macro original_instruction
    stw r0, 4(r1)
    .endm

    .include "up-b-overlay.inc"
