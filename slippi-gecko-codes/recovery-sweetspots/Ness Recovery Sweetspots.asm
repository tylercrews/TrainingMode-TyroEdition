    # To be inserted at 8003069c
    # Ness Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 8
    .set BEHIND, 1
    .set SHADES, 3

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x50FFFFFF, 0x9BB4FFFF, 0x4682FFFF
    .long 0xFFB9AFFF, 0xFF82A5FF, 0xFF4646FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINES, 12, 22, 0
    point 0.0000, 0.1000
    point 3.0000, 0.1000
    point 4.9500, 0.1000
    point 7.9500, 0.1000
    point 9.9000, 0.1000
    point 12.9000, 0.1000
    point 14.8500, 0.1000
    point 17.8500, 0.1000
    point 19.8000, 0.1000
    point 22.8000, 0.1000
    point 24.7500, 0.1000
    point 27.7500, 0.1000
    point 29.7000, 0.1000
    point 32.7000, 0.1000
    point 34.6500, 0.1000
    point 37.6500, 0.1000
    point 39.6000, 0.1000
    point 42.6000, 0.1000
    point 44.5500, 0.1000
    point 47.5500, 0.1000
    point 49.5000, 0.1000
    point 52.5000, 0.1000
    shaded GX_LINES, 12, 78, 1
    point 0.0000, -64.9000
    point 0.5000, -64.9000
    point 1.5079, -64.9000
    point 2.0079, -64.9000
    point 3.0158, -64.9000
    point 3.5158, -64.9000
    point 4.5237, -64.9000
    point 5.0237, -64.9000
    point 6.0316, -64.9000
    point 6.5316, -64.9000
    point 7.5395, -64.9000
    point 8.0395, -64.9000
    point 9.0474, -64.9000
    point 9.5474, -64.9000
    point 10.5553, -64.9000
    point 11.0553, -64.9000
    point 12.0632, -64.9000
    point 12.5632, -64.9000
    point 13.5711, -64.9000
    point 14.0711, -64.9000
    point 15.0790, -64.9000
    point 15.5790, -64.9000
    point 16.5869, -64.9000
    point 17.0869, -64.9000
    point 18.0948, -64.9000
    point 18.5948, -64.9000
    point 19.6027, -64.9000
    point 20.1027, -64.9000
    point 21.1105, -64.9000
    point 21.6105, -64.9000
    point 22.6184, -64.9000
    point 23.1184, -64.9000
    point 24.1263, -64.9000
    point 24.6263, -64.9000
    point 25.6342, -64.9000
    point 26.1342, -64.9000
    point 27.1421, -64.9000
    point 27.6421, -64.9000
    point 28.6500, -64.9000
    point 29.1500, -64.9000
    point 30.1579, -64.9000
    point 30.6579, -64.9000
    point 31.6658, -64.9000
    point 32.1658, -64.9000
    point 33.1737, -64.9000
    point 33.6737, -64.9000
    point 34.6816, -64.9000
    point 35.1816, -64.9000
    point 36.1895, -64.9000
    point 36.6895, -64.9000
    point 37.6974, -64.9000
    point 38.1974, -64.9000
    point 39.2052, -64.9000
    point 39.7052, -64.9000
    point 40.7131, -64.9000
    point 41.2131, -64.9000
    point 42.2210, -64.9000
    point 42.7210, -64.9000
    point 43.7289, -64.9000
    point 44.2289, -64.9000
    point 45.2368, -64.9000
    point 45.7368, -64.9000
    point 46.7447, -64.9000
    point 47.2447, -64.9000
    point 48.2526, -64.9000
    point 48.7526, -64.9000
    point 49.7605, -64.9000
    point 50.2605, -64.9000
    point 51.2684, -64.9000
    point 51.7684, -64.9000
    point 52.7762, -64.9000
    point 53.2762, -64.9000
    point 54.2841, -64.9000
    point 54.7841, -64.9000
    point 55.7920, -64.9000
    point 56.2920, -64.9000
    point 57.2999, -64.9000
    point 57.7999, -64.9000
    shaded GX_LINES, 12, 18, 1
    point 0.0000, -6.6000
    point 0.5000, -6.6000
    point 1.4375, -6.6000
    point 1.9375, -6.6000
    point 2.8750, -6.6000
    point 3.3750, -6.6000
    point 4.3125, -6.6000
    point 4.8125, -6.6000
    point 5.7500, -6.6000
    point 6.2500, -6.6000
    point 7.1875, -6.6000
    point 7.6875, -6.6000
    point 8.6250, -6.6000
    point 9.1250, -6.6000
    point 10.0625, -6.6000
    point 10.5625, -6.6000
    point 11.5000, -6.6000
    point 12.0000, -6.6000
    shaded GX_LINESTRIP, 10, 39, 2
    point 95.2003, 2.6000
    point 94.9910, -3.4717
    point 94.3642, -9.5146
    point 93.3229, -15.5000
    point 91.8721, -21.3995
    point 90.0186, -27.1852
    point 87.7712, -32.8296
    point 85.1406, -38.3058
    point 82.1393, -43.5880
    point 78.7814, -48.6510
    point 75.0830, -53.4709
    point 71.0616, -58.0247
    point 66.7362, -62.2909
    point 62.1274, -66.2492
    point 57.2570, -69.8808
    point 52.1482, -73.1686
    point 46.8252, -76.0968
    point 41.3132, -78.6517
    point 35.6384, -80.8211
    point 29.8278, -82.5947
    point 23.9088, -83.9641
    point 17.9096, -84.9228
    point 11.8587, -85.4663
    point 5.7847, -85.5919
    point -0.2836, -85.2989
    point -6.3172, -84.5889
    point -12.2877, -83.4653
    point -18.1667, -81.9333
    point -23.9263, -80.0003
    point -29.5392, -77.6754
    point -34.9786, -74.9696
    point -40.2189, -71.8957
    point -45.2352, -68.4684
    point -50.0037, -64.7040
    point -54.5016, -60.6202
    point -58.7078, -56.2364
    point -62.6023, -51.5735
    point -66.1664, -46.6535
    point -69.3835, -41.4999
    shaded GX_LINESTRIP, 10, 35, 2
    point -53.1523, 72.1054
    point -48.6116, 76.0587
    point -43.8118, 79.6930
    point -38.7752, 82.9914
    point -33.5253, 85.9386
    point -28.0867, 88.5208
    point -22.4845, 90.7259
    point -16.7449, 92.5437
    point -10.8948, 93.9657
    point -4.9612, 94.9853
    point 1.0281, 95.5978
    point 7.0452, 95.8003
    point 13.0621, 95.5916
    point 19.0508, 94.9730
    point 24.9833, 93.9473
    point 30.8320, 92.5193
    point 36.5697, 90.6956
    point 42.1696, 88.4847
    point 47.6057, 85.8970
    point 52.8525, 82.9445
    point 57.8857, 79.6409
    point 62.6818, 76.0016
    point 67.2184, 72.0436
    point 71.4745, 67.7854
    point 75.4301, 63.2467
    point 79.0670, 58.4487
    point 82.3680, 53.4139
    point 85.3178, 48.1655
    point 87.9028, 42.7282
    point 90.1107, 37.1271
    point 91.9315, 31.3885
    point 93.3565, 25.5390
    point 94.3792, 19.6060
    point 94.9947, 13.6170
    point 95.2003, 7.6000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5000, -14.5000
    point 9.5000, -9.5000
    point 4.5000, -9.5000
    point 9.5000, -14.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    stwu r1, -24(r1)
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
