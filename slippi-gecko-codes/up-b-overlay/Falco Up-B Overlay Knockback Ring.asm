    # To be inserted at 8016e73c
    # Falco Up-B Overlay Knockback Ring for vanilla NTSC 1.02 Melee / Slippi.
    # On a legal stage, for each Falco in the match with knockback left,
    # draws the Up-B Sweetspot event's knockback ring at both ledges: the
    # regular code's ring in gray over it, then the ring again in its colors
    # (`moved` shapes), moved back against how far the knockback will still
    # carry them. Written by scripts/upb_overlay_numbers.py from the ISO;
    # the drawing is shared in up-b-overlay.inc.

    .set FIGHTER_KIND, 22
    .set KNOCKBACK, 1
    .set UPB_FIRST, 353
    .set UPB_LAST, 359

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    # Target: the ledge mid-grab-box, 6.65 out (ECB front 2.30 + snap
    # 11, halved) and 13 down.
    # Snap: the top of the box, 4.5 above that.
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
    shape GX_QUADS, 0, 48, 0x40000040, 1    # knockback ring: the gaps, filled: no stick aims at the X from in them
    point 24.6690, -13.6292
    point 66.7134, -15.0975
    point 66.4518, -18.9789
    point 24.5906, -14.7937
    point 24.5906, -14.7937
    point 66.4518, -18.9789
    point 65.9398, -22.8353
    point 24.4369, -15.9506
    point 24.4369, -15.9506
    point 65.9398, -22.8353
    point 65.1792, -26.6505
    point 24.2088, -17.0951
    point 24.2088, -17.0951
    point 65.1792, -26.6505
    point 64.1735, -30.4084
    point 23.9071, -18.2225
    point 7.2792, -31.0190
    point 8.7475, -73.0634
    point 12.6289, -72.8018
    point 8.4437, -30.9406
    point 8.4437, -30.9406
    point 12.6289, -72.8018
    point 16.4853, -72.2898
    point 9.6006, -30.7869
    point 9.6006, -30.7869
    point 16.4853, -72.2898
    point 20.3005, -71.5292
    point 10.7451, -30.5588
    point 10.7451, -30.5588
    point 20.3005, -71.5292
    point 24.0584, -70.5235
    point 11.8725, -30.2571
    point 6.0208, -31.0190
    point 4.5525, -73.0634
    point 0.6711, -72.8018
    point 4.8563, -30.9406
    point 4.8563, -30.9406
    point 0.6711, -72.8018
    point -3.1853, -72.2898
    point 3.6994, -30.7869
    point 3.6994, -30.7869
    point -3.1853, -72.2898
    point -7.0005, -71.5292
    point 2.5549, -30.5588
    point 2.5549, -30.5588
    point -7.0005, -71.5292
    point -10.7584, -70.5235
    point 1.4275, -30.2571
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
    .long 0                          # end
    .endm

    .macro original_instruction
    stw r31, 28(r1)
    .endm

    .include "up-b-overlay.inc"
