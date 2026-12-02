    # To be inserted at 8016e738
    # Fox Up-B Overlay All-in-One for vanilla NTSC 1.02 Melee / Slippi.
    # While Fox is in the match on a legal stage, draws all of Fox's
    # Up-B Overlay codes in one at both ledges: the regular code, the B0XX dots
    # and the Landing Line, then for each Fox with knockback left, the
    # Knockback Ring. Use it instead of Fox's separate codes.
    # Written by scripts/upb_overlay_numbers.py from the ISO; the drawing is
    # shared in up-b-overlay.inc.

    .set FIGHTER_KIND, 1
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
    shape GX_LINES, 8, 10, 0xFF0000FF    # the gaps' edges: no stick aims at the X from between them
    point 30.1071, 69.5061
    point 8.8173, -0.8430
    point 84.5061, 15.1071
    point 14.1570, -6.1827
    point 84.5061, -36.6071
    point 14.1570, -15.3173
    point 30.1071, -91.0061
    point 8.8173, -20.6570
    point -17.1071, -91.0061
    point 4.1827, -20.6570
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
    end_characters

    # Knockback rings: kind, the up-B's first and last action states, then
    # the lower half of the ring and dots, grayed and then moved.
    knockback_of 1, 353, 359    # Fox
    shape GX_LINES, 8, 6, 0x787878FF    # grayed out: the gaps' edges: no stick aims at the X from between them
    point 84.5061, -36.6071
    point 14.1570, -15.3173
    point 30.1071, -91.0061
    point 8.8173, -20.6570
    point -17.1071, -91.0061
    point 4.1827, -20.6570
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
    shape GX_LINES, 8, 6, 0xFF0000FF, 1    # knockback ring: the gaps' edges: no stick aims at the X from between them
    point 84.5061, -36.6071
    point 14.1570, -15.3173
    point 30.1071, -91.0061
    point 8.8173, -20.6570
    point -17.1071, -91.0061
    point 4.1827, -20.6570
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
    end_characters
    .endm

    .macro original_instruction
    stwu r1, -32(r1)
    .endm

    .include "up-b-overlay.inc"
