    # To be inserted at 8016e774
    # Fox Up-B Overlay Knockback Ring for vanilla NTSC 1.02 Melee / Slippi.
    # On a legal stage, for each Fox in the match with knockback left,
    # draws the Up-B Sweetspot event's knockback ring at both ledges: the
    # regular code's ring in gray over it, then the ring again in its colors
    # (`moved` shapes), moved back against how far the knockback will still
    # carry them. Written by scripts/upb_overlay_numbers.py from the ISO;
    # the drawing is shared in up-b-overlay.inc.

    .set FIGHTER_KIND, 1
    .set KNOCKBACK, 1
    .set UPB_FIRST, 353
    .set UPB_LAST, 359

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    # Target: the ledge mid-grab-box, 6.50 out (ECB front 2.00 + snap
    # 11, halved) and 13 down.
    # Snap: the top of the box, 4.5 above that.
    shape GX_LINES, 8, 40, 0x787878FF    # grayed out: the gaps: no stick aims at the X from here
    point 11.2873, 72.8593
    point 6.9699, -0.5138
    point 16.0581, 72.4376
    point 7.4382, -0.5552
    point 20.7959, 71.7364
    point 7.9033, -0.6240
    point 25.4843, 70.7581
    point 8.3635, -0.7201
    point 87.8593, -3.7127
    point 14.4862, -8.0301
    point 87.4376, 1.0581
    point 14.4448, -7.5618
    point 86.7364, 5.7959
    point 14.3760, -7.0967
    point 85.7581, 10.4843
    point 14.2799, -6.6365
    point 87.8593, -17.7873
    point 14.4862, -13.4699
    point 87.4376, -22.5581
    point 14.4448, -13.9382
    point 86.7364, -27.2959
    point 14.3760, -14.4033
    point 85.7581, -31.9843
    point 14.2799, -14.8635
    point 11.2873, -94.3593
    point 6.9699, -20.9862
    point 16.0581, -93.9376
    point 7.4382, -20.9448
    point 20.7959, -93.2364
    point 7.9033, -20.8760
    point 25.4843, -92.2581
    point 8.3635, -20.7799
    point 1.7127, -94.3593
    point 6.0301, -20.9862
    point -3.0581, -93.9376
    point 5.5618, -20.9448
    point -7.7959, -93.2364
    point 5.0967, -20.8760
    point -12.4843, -92.2581
    point 4.6365, -20.7799
    shape GX_LINESTRIP, 10, 16, 0x787878FF    # grayed out: ring at the full travel 81.50, 73.16 to 16.84 degrees, around the snap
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
    shape GX_LINESTRIP, 10, 3, 0x787878FF    # grayed out: ring through the 90 degree mark
    point 3.6557, 72.9504
    point 6.5000, 73.0000
    point 9.3443, 72.9504
    shape GX_LINESTRIP, 10, 3, 0x787878FF    # grayed out: ring through the 0 degree mark
    point 87.9504, -10.1557
    point 88.0000, -13.0000
    point 87.9504, -15.8443
    shape GX_LINESTRIP, 10, 3, 0x787878FF    # grayed out: ring through the -90 degree mark
    point 9.3443, -94.4504
    point 6.5000, -94.5000
    point 3.6557, -94.4504
    shape GX_LINES, 12, 6, 0x787878FF    # grayed out: straight across, up and down: hold straight here
    point 6.5000, 67.0000
    point 6.5000, 79.0000
    point 82.0000, -13.0000
    point 94.0000, -13.0000
    point 6.5000, -88.5000
    point 6.5000, -100.5000
    shape GX_LINES, 8, 40, 0xFF0000FF, 1    # knockback ring: the gaps: no stick aims at the X from here
    point 11.2873, 72.8593
    point 6.9699, -0.5138
    point 16.0581, 72.4376
    point 7.4382, -0.5552
    point 20.7959, 71.7364
    point 7.9033, -0.6240
    point 25.4843, 70.7581
    point 8.3635, -0.7201
    point 87.8593, -3.7127
    point 14.4862, -8.0301
    point 87.4376, 1.0581
    point 14.4448, -7.5618
    point 86.7364, 5.7959
    point 14.3760, -7.0967
    point 85.7581, 10.4843
    point 14.2799, -6.6365
    point 87.8593, -17.7873
    point 14.4862, -13.4699
    point 87.4376, -22.5581
    point 14.4448, -13.9382
    point 86.7364, -27.2959
    point 14.3760, -14.4033
    point 85.7581, -31.9843
    point 14.2799, -14.8635
    point 11.2873, -94.3593
    point 6.9699, -20.9862
    point 16.0581, -93.9376
    point 7.4382, -20.9448
    point 20.7959, -93.2364
    point 7.9033, -20.8760
    point 25.4843, -92.2581
    point 8.3635, -20.7799
    point 1.7127, -94.3593
    point 6.0301, -20.9862
    point -3.0581, -93.9376
    point 5.5618, -20.9448
    point -7.7959, -93.2364
    point 5.0967, -20.8760
    point -12.4843, -92.2581
    point 4.6365, -20.7799
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF, 1    # knockback ring: ring at the full travel 81.50, 73.16 to 16.84 degrees, around the snap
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
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the 90 degree mark
    point 3.6557, 72.9504
    point 6.5000, 73.0000
    point 9.3443, 72.9504
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the 0 degree mark
    point 87.9504, -10.1557
    point 88.0000, -13.0000
    point 87.9504, -15.8443
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the -90 degree mark
    point 9.3443, -94.4504
    point 6.5000, -94.5000
    point 3.6557, -94.4504
    shape GX_LINES, 12, 6, 0xFFFFFFFF, 1    # knockback ring: straight across, up and down: hold straight here
    point 6.5000, 67.0000
    point 6.5000, 79.0000
    point 82.0000, -13.0000
    point 94.0000, -13.0000
    point 6.5000, -88.5000
    point 6.5000, -100.5000
    .long 0                          # end
    .endm

    .macro original_instruction
    lfs f1, -22328(r2)
    .endm

    .include "up-b-overlay.inc"
