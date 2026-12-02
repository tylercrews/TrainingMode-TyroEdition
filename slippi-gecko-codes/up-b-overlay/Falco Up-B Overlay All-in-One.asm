    # To be inserted at 8016e778
    # Falco Up-B Overlay All-in-One for vanilla NTSC 1.02 Melee / Slippi.
    # While Falco is in the match on a legal stage, draws all of Falco's
    # Up-B Overlay codes in one at both ledges: the regular code, the B0XX dots
    # and the Landing Line, then for each Falco with knockback left, the
    # Knockback Ring. Use it instead of Falco's separate codes.
    # Written by scripts/upb_overlay_numbers.py from the ISO; the drawing is
    # shared in up-b-overlay.inc.

    .set FIGHTER_KIND, 22
    .set COMBINED, 1
    .set KEEP_F1, 1                  # StartMelee divides by f1 after the hook

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them. Each character: its kind, then its shapes.
    .macro character_data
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
    end_characters

    # Knockback rings: kind, the up-B's first and last action states, then the
    # guide to draw instead while any of that kind has knockback left, with
    # the ring's lower half grayed, then that half moved for each of them.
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
    lis r3, -32768
    .endm

    .include "up-b-overlay.inc"
