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
    shape GX_QUADS, 0, 48, 0x40000040, 1    # knockback ring: the gaps, filled: no stick aims at the X from in them
    point 30.9351, -13.8533
    point 87.9504, -15.8443
    point 87.5957, -21.1078
    point 30.8287, -15.4323
    point 30.8287, -15.4323
    point 87.5957, -21.1078
    point 86.9013, -26.3374
    point 30.6204, -17.0012
    point 30.6204, -17.0012
    point 86.9013, -26.3374
    point 85.8700, -31.5110
    point 30.3110, -18.5533
    point 30.3110, -18.5533
    point 85.8700, -31.5110
    point 84.5061, -36.6071
    point 29.9018, -20.0821
    point 7.3533, -37.4351
    point 9.3443, -94.4504
    point 14.6078, -94.0957
    point 8.9323, -37.3287
    point 8.9323, -37.3287
    point 14.6078, -94.0957
    point 19.8374, -93.4013
    point 10.5012, -37.1204
    point 10.5012, -37.1204
    point 19.8374, -93.4013
    point 25.0110, -92.3700
    point 12.0533, -36.8110
    point 12.0533, -36.8110
    point 25.0110, -92.3700
    point 30.1071, -91.0061
    point 13.5821, -36.4018
    point 5.6467, -37.4351
    point 3.6557, -94.4504
    point -1.6078, -94.0957
    point 4.0677, -37.3287
    point 4.0677, -37.3287
    point -1.6078, -94.0957
    point -6.8374, -93.4013
    point 2.4988, -37.1204
    point 2.4988, -37.1204
    point -6.8374, -93.4013
    point -12.0110, -92.3700
    point 0.9467, -36.8110
    point 0.9467, -36.8110
    point -12.0110, -92.3700
    point -17.1071, -91.0061
    point -0.5821, -36.4018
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
