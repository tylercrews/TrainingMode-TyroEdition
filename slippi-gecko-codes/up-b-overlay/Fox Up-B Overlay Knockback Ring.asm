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
    .long 0                          # end
    .endm

    .macro original_instruction
    lfs f1, -22328(r2)
    .endm

    .include "up-b-overlay.inc"
