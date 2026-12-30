    # To be inserted at 8016e89c
    # Falco Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 22
    .set BEHIND, 1
    .set SHADES, 5
    .set PLATFORMS, 1

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF, 0x276A8FFF, 0x46BEFFFF
    .long 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF, 0x8F4938FF, 0xFF8264FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shape GX_LINESTRIP, 10, 16, 0xFF60E0FF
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
    shape GX_LINESTRIP, 10, 3, 0xFF60E0FF
    point 60.0634, -0.4025
    point 60.1000, -2.5000
    point 60.0634, -4.5975
    shape GX_LINES, 12, 2, 0xFF60E0FF
    point 54.1000, -2.5000
    point 66.1000, -2.5000
    shape GX_QUADS, 0, 96, 0x40000040
    point 4.7619, 45.5672
    point 4.3431, 57.5599
    point 0.0742, 57.2722
    point 1.2680, 45.3317
    point 1.2680, 45.3317
    point 0.0742, 57.2722
    point -4.1672, 56.7089
    point -2.2034, 44.8707
    point -2.2034, 44.8707
    point -4.1672, 56.7089
    point -8.3633, 55.8725
    point -5.6377, 44.1861
    point -5.6377, 44.1861
    point -8.3633, 55.8725
    point -12.4964, 54.7663
    point -9.0205, 43.2807
    point 8.5380, 45.5672
    point 8.9568, 57.5599
    point 13.2258, 57.2722
    point 12.0320, 45.3317
    point 12.0320, 45.3317
    point 13.2258, 57.2722
    point 17.4671, 56.7089
    point 15.5034, 44.8707
    point 15.5034, 44.8707
    point 17.4671, 56.7089
    point 21.6632, 55.8725
    point 18.9377, 44.1861
    point 18.9377, 44.1861
    point 21.6632, 55.8725
    point 25.7963, 54.7663
    point 22.3205, 43.2808
    point 60.7172, -6.6119
    point 72.7099, -6.1931
    point 72.4222, -1.9242
    point 60.4817, -3.1180
    point 60.4817, -3.1180
    point 72.4222, -1.9242
    point 71.8589, 2.3172
    point 60.0207, 0.3534
    point 60.0207, 0.3534
    point 71.8589, 2.3172
    point 71.0225, 6.5132
    point 59.3361, 3.7877
    point 59.3361, 3.7877
    point 71.0225, 6.5132
    point 69.9163, 10.6464
    point 58.4308, 7.1705
    point 60.7172, -14.8881
    point 72.7099, -15.3069
    point 72.4222, -19.5758
    point 60.4817, -18.3820
    point 60.4817, -18.3820
    point 72.4222, -19.5758
    point 71.8589, -23.8172
    point 60.0207, -21.8534
    point 60.0207, -21.8534
    point 71.8589, -23.8172
    point 71.0225, -28.0132
    point 59.3361, -25.2877
    point 59.3361, -25.2877
    point 71.0225, -28.0132
    point 69.9163, -32.1464
    point 58.4308, -28.6705
    point 8.5380, -67.0672
    point 8.9568, -79.0599
    point 13.2258, -78.7722
    point 12.0320, -66.8317
    point 12.0320, -66.8317
    point 13.2258, -78.7722
    point 17.4671, -78.2089
    point 15.5033, -66.3707
    point 15.5033, -66.3707
    point 17.4671, -78.2089
    point 21.6632, -77.3725
    point 18.9376, -65.6861
    point 18.9376, -65.6861
    point 21.6632, -77.3725
    point 25.7963, -76.2663
    point 22.3204, -64.7808
    point 4.7619, -67.0672
    point 4.3431, -79.0599
    point 0.0742, -78.7722
    point 1.2680, -66.8317
    point 1.2680, -66.8317
    point 0.0742, -78.7722
    point -4.1672, -78.2089
    point -2.2034, -66.3707
    point -2.2034, -66.3707
    point -4.1672, -78.2089
    point -8.3633, -77.3725
    point -5.6377, -65.6861
    point -5.6377, -65.6861
    point -8.3633, -77.3725
    point -12.4964, -76.2663
    point -9.0205, -64.7807
    shaded GX_LINESTRIP, 10, 8, 0
    point -34.3381, 35.4543
    point -31.3858, 38.0327
    point -28.2716, 40.4131
    point -25.0089, 42.5854
    point -21.6115, 44.5405
    point -18.0940, 46.2699
    point -14.4711, 47.7664
    point -10.7585, 49.0235
    shaded GX_LINESTRIP, 10, 16, 0
    point 24.0584, 49.0235
    point 27.7882, 47.7600
    point 31.4274, 46.2548
    point 34.9601, 44.5146
    point 38.3712, 42.5467
    point 41.6462, 40.3597
    point 44.7709, 37.9629
    point 47.7320, 35.3666
    point 50.5166, 32.5820
    point 53.1129, 29.6209
    point 55.5097, 26.4962
    point 57.6967, 23.2213
    point 59.6646, 19.8101
    point 61.4048, 16.2774
    point 62.9100, 12.6383
    point 64.1735, 8.9084
    shaded GX_LINESTRIP, 10, 16, 0
    point 64.1735, -30.4084
    point 62.9100, -34.1383
    point 61.4048, -37.7774
    point 59.6646, -41.3101
    point 57.6967, -44.7213
    point 55.5097, -47.9962
    point 53.1129, -51.1209
    point 50.5166, -54.0820
    point 47.7320, -56.8666
    point 44.7709, -59.4629
    point 41.6462, -61.8597
    point 38.3712, -64.0468
    point 34.9601, -66.0146
    point 31.4274, -67.7548
    point 27.7883, -69.2600
    point 24.0584, -70.5235
    shaded GX_LINESTRIP, 10, 12, 0
    point -10.7585, -70.5235
    point -14.6540, -69.1974
    point -18.4497, -67.6078
    point -22.1278, -65.7622
    point -25.6709, -63.6692
    point -29.0624, -61.3387
    point -32.2866, -58.7815
    point -35.3282, -56.0098
    point -38.1730, -53.0363
    point -40.8076, -49.8752
    point -43.2198, -46.5412
    point -45.3981, -43.0499
    shaded GX_LINESTRIP, 10, 3, 0
    point 4.5525, 51.5635
    point 6.6500, 51.6002
    point 8.7474, 51.5635
    shaded GX_LINESTRIP, 10, 3, 0
    point 66.7135, -10.9025
    point 66.7502, -13.0000
    point 66.7135, -15.0975
    shaded GX_LINESTRIP, 10, 3, 0
    point 8.7474, -73.0635
    point 6.6500, -73.1002
    point 4.5525, -73.0635
    shape GX_LINES, 12, 6, 0xFFFFFFFF
    point 6.6500, 45.6002
    point 6.6500, 57.6002
    point 60.7502, -13.0000
    point 72.7502, -13.0000
    point 6.6500, -67.1002
    point 6.6500, -79.1002
    shape GX_LINES, 12, 2, 0xFFFFFFFF
    point 4.1500, -8.5000
    point 9.1500, -8.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.1500, -15.5000
    point 9.1500, -10.5000
    point 4.1500, -10.5000
    point 9.1500, -15.5000
    shaded GX_LINES, 12, 22, 1
    point 0.0000, 17.8000
    point 3.0000, 17.8000
    point 4.9000, 17.8000
    point 7.9000, 17.8000
    point 9.8000, 17.8000
    point 12.8000, 17.8000
    point 14.7000, 17.8000
    point 17.7000, 17.8000
    point 19.6000, 17.8000
    point 22.6000, 17.8000
    point 24.5000, 17.8000
    point 27.5000, 17.8000
    point 29.4000, 17.8000
    point 32.4000, 17.8000
    point 34.3000, 17.8000
    point 37.3000, 17.8000
    point 39.2000, 17.8000
    point 42.2000, 17.8000
    point 44.1000, 17.8000
    point 47.1000, 17.8000
    point 49.0000, 17.8000
    point 52.0000, 17.8000
    shaded GX_LINES, 12, 40, 2
    point 0.0000, -55.6000
    point 0.5000, -55.6000
    point 1.5210, -55.6000
    point 2.0210, -55.6000
    point 3.0421, -55.6000
    point 3.5421, -55.6000
    point 4.5631, -55.6000
    point 5.0631, -55.6000
    point 6.0842, -55.6000
    point 6.5842, -55.6000
    point 7.6052, -55.6000
    point 8.1052, -55.6000
    point 9.1263, -55.6000
    point 9.6263, -55.6000
    point 10.6473, -55.6000
    point 11.1473, -55.6000
    point 12.1684, -55.6000
    point 12.6684, -55.6000
    point 13.6894, -55.6000
    point 14.1894, -55.6000
    point 15.2105, -55.6000
    point 15.7105, -55.6000
    point 16.7315, -55.6000
    point 17.2315, -55.6000
    point 18.2526, -55.6000
    point 18.7526, -55.6000
    point 19.7736, -55.6000
    point 20.2736, -55.6000
    point 21.2947, -55.6000
    point 21.7947, -55.6000
    point 22.8157, -55.6000
    point 23.3157, -55.6000
    point 24.3368, -55.6000
    point 24.8368, -55.6000
    point 25.8578, -55.6000
    point 26.3578, -55.6000
    point 27.3789, -55.6000
    point 27.8789, -55.6000
    point 28.8999, -55.6000
    point 29.3999, -55.6000
    shaded GX_LINES, 12, 16, 2
    point 0.0000, -8.2000
    point 0.5000, -8.2000
    point 1.5000, -8.2000
    point 2.0000, -8.2000
    point 3.0000, -8.2000
    point 3.5000, -8.2000
    point 4.5000, -8.2000
    point 5.0000, -8.2000
    point 6.0000, -8.2000
    point 6.5000, -8.2000
    point 7.5000, -8.2000
    point 8.0000, -8.2000
    point 9.0000, -8.2000
    point 9.5000, -8.2000
    point 10.5000, -8.2000
    point 11.0000, -8.2000
    shaded GX_LINES, 24, 2, 3
    point 10.5000, -17.5000
    point 23.8000, -17.5000
    shaded GX_LINES, 24, 2, 3
    point 27.0000, -17.5000
    point 40.3000, -17.5000
    shaded GX_LINES, 24, 2, 3
    point 43.5000, -17.5000
    point 56.8000, -17.5000
    shaded GX_LINES, 24, 2, 4
    point 60.0000, -17.5000
    point 73.3000, -17.5000
    shaded GX_POINTS, 42, 1, 0
    point 87.9000, 0.0000
    shaded GX_LINES, 12, 2, 0
    point 87.9000, 0.0000
    point 59.4000, 9.5000
    shaded GX_LINES, 12, 2, 0
    point 59.4000, 9.5000
    point 66.0408, 10.4487
    shaded GX_LINES, 12, 2, 0
    point 59.4000, 9.5000
    point 64.1434, 4.7566
    .long 0                          # end
    .endm

    # Xs where it's too late to up-B, over the bottom blast zone, in this one of the
    # shades: big ones, then a row of tiny ones along the line over them.
    .set KILL_LINE, 0
    .macro kill_line_data
    .float 8.0, 24.0, 8.0000, 0.0000
    .long 24
    .float 1.6, 3.2, 0.8000, 10.0400
    .long 8
    .endm

    # Platform edge cancels (src/edge_cancels.h): out from a platform's right
    # edge, up from it.
    .macro platform_data
    shaded GX_LINESTRIP, 10, 45, 4
    point -56.8000, -5.6000
    point -58.5000, -5.5000
    point -60.0000, -5.4000
    point -61.5000, -5.2000
    point -63.0000, -4.9000
    point -64.3000, -4.6000
    point -65.6000, -4.2000
    point -66.9000, -3.7000
    point -68.0000, -3.1000
    point -69.1000, -2.5000
    point -70.1000, -1.7000
    point -71.1000, -0.9000
    point -72.0000, 0.0000
    point -72.8000, 1.0000
    point -73.5000, 2.1000
    point -74.2000, 3.3000
    point -74.8000, 4.6000
    point -75.3000, 6.0000
    point -75.8000, 7.4000
    point -76.2000, 8.9000
    point -76.5000, 10.5000
    point -76.7000, 12.2000
    point -77.0000, 12.2000
    point -76.9000, 10.5000
    point -76.9000, 8.9000
    point -76.8000, 7.4000
    point -76.8000, 6.0000
    point -76.7000, 4.6000
    point -76.6000, 3.3000
    point -76.5000, 2.1000
    point -76.4000, 1.0000
    point -76.3000, 0.0000
    point -76.1000, -0.9000
    point -76.0000, -1.7000
    point -75.9000, -2.5000
    point -75.7000, -3.1000
    point -75.6000, -3.7000
    point -75.4000, -4.2000
    point -73.9000, -4.6000
    point -73.6000, -4.9000
    point -72.0000, -5.2000
    point -71.7000, -5.4000
    point -70.0000, -5.5000
    point -70.0000, -5.6000
    point -56.8000, -5.6000
    .long 0                          # end
    .endm

    .macro original_instruction
    addi r3, r3, -18784
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
