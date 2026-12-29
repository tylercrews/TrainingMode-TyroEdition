    # To be inserted at 8016e804
    # Mewtwo Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 16
    .set BEHIND, 1
    .set SHADES, 4

    # The shades they're drawn in: yours, then an opponent's.
    .macro whose_shades
    .long 0x27498FFF, 0x4682FFFF, 0x50FFFFFF, 0x9BB4FFFF
    .long 0x8F2727FF, 0xFF4646FF, 0xFFB9AFFF, 0xFF82A5FF
    .endm

    # Points are (out from the right ledge, up from it); the left ledge
    # mirrors them.
    .macro character_data
    shaded GX_LINESTRIP, 10, 31, 0
    point 21.5097, 39.7140
    point 22.4458, 37.3869
    point 23.3715, 35.3870
    point 24.2860, 33.6248
    point 25.1881, 32.0386
    point 26.0769, 30.5847
    point 26.9515, 29.2309
    point 27.8109, 27.9534
    point 28.6542, 26.7340
    point 29.4806, 25.5588
    point 30.3620, 24.5190
    point 31.4149, 23.7384
    point 32.4417, 22.9238
    point 33.4412, 22.0759
    point 34.4124, 21.1958
    point 35.3543, 20.2843
    point 36.2657, 19.3424
    point 37.1459, 18.3712
    point 37.9937, 17.3717
    point 38.8084, 16.3449
    point 39.5889, 15.2920
    point 40.6288, 14.4106
    point 41.8040, 13.5843
    point 43.0233, 12.7409
    point 44.3009, 11.8815
    point 45.6547, 11.0069
    point 47.1086, 10.1181
    point 48.6947, 9.2160
    point 50.4569, 8.3016
    point 52.4568, 7.3758
    point 54.7839, 6.4397
    shaded GX_LINESTRIP, 10, 31, 0
    point 54.7839, -28.4397
    point 52.4568, -29.3758
    point 50.4569, -30.3016
    point 48.6947, -31.2160
    point 47.1086, -32.1181
    point 45.6547, -33.0069
    point 44.3009, -33.8815
    point 43.0233, -34.7409
    point 41.8040, -35.5843
    point 40.6288, -36.4106
    point 39.5889, -37.2920
    point 38.8084, -38.3449
    point 37.9937, -39.3717
    point 37.1459, -40.3712
    point 36.2657, -41.3424
    point 35.3543, -42.2843
    point 34.4124, -43.1958
    point 33.4412, -44.0759
    point 32.4417, -44.9238
    point 31.4149, -45.7384
    point 30.3620, -46.5190
    point 29.4806, -47.5588
    point 28.6542, -48.7340
    point 27.8109, -49.9534
    point 26.9515, -51.2309
    point 26.0769, -52.5847
    point 25.1881, -54.0386
    point 24.2860, -55.6248
    point 23.3715, -57.3869
    point 22.4458, -59.3869
    point 21.5097, -61.7140
    shaded GX_LINESTRIP, 10, 3, 0
    point 5.6740, 31.9757
    point 7.0700, 32.0001
    point 8.4660, 31.9757
    shaded GX_LINESTRIP, 10, 3, 0
    point 47.0457, -12.6040
    point 47.0701, -14.0000
    point 47.0457, -15.3960
    shaded GX_LINESTRIP, 10, 3, 0
    point 8.4660, -53.9757
    point 7.0700, -54.0001
    point 5.6740, -53.9757
    shaded GX_LINESTRIP, 10, 16, 1
    point 21.5529, 39.8565
    point 24.6559, 38.8053
    point 27.6834, 37.5531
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
    shaded GX_LINESTRIP, 10, 16, 1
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
    point 27.6834, -59.5531
    point 24.6559, -60.8053
    point 21.5529, -61.8565
    shaded GX_LINESTRIP, 10, 3, 1
    point 5.3250, 41.9697
    point 7.0700, 42.0002
    point 8.8149, 41.9697
    shaded GX_LINESTRIP, 10, 3, 1
    point 57.0397, -12.2550
    point 57.0702, -14.0000
    point 57.0397, -15.7450
    shaded GX_LINESTRIP, 10, 3, 1
    point 8.8149, -63.9697
    point 7.0700, -64.0002
    point 5.3250, -63.9697
    shape GX_LINES, 12, 6, 0xFFFFFFFF
    point 7.0700, 32.0001
    point 7.0700, 42.0002
    point 47.0701, -14.0000
    point 57.0702, -14.0000
    point 7.0700, -54.0001
    point 7.0700, -64.0002
    shape GX_LINES, 12, 2, 0xFFFFFFFF
    point 4.5700, -8.0000
    point 9.5700, -8.0000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5700, -16.5000
    point 9.5700, -11.5000
    point 4.5700, -11.5000
    point 9.5700, -16.5000
    shaded GX_LINES, 12, 18, 2
    point 0.0000, -15.5000
    point 3.0000, -15.5000
    point 4.9375, -15.5000
    point 7.9375, -15.5000
    point 9.8750, -15.5000
    point 12.8750, -15.5000
    point 14.8125, -15.5000
    point 17.8125, -15.5000
    point 19.7500, -15.5000
    point 22.7500, -15.5000
    point 24.6875, -15.5000
    point 27.6875, -15.5000
    point 29.6250, -15.5000
    point 32.6250, -15.5000
    point 34.5625, -15.5000
    point 37.5625, -15.5000
    point 39.5000, -15.5000
    point 42.5000, -15.5000
    shaded GX_LINES, 12, 84, 3
    point 0.0000, -79.0000
    point 0.5000, -79.0000
    point 1.5024, -79.0000
    point 2.0024, -79.0000
    point 3.0049, -79.0000
    point 3.5049, -79.0000
    point 4.5073, -79.0000
    point 5.0073, -79.0000
    point 6.0098, -79.0000
    point 6.5098, -79.0000
    point 7.5122, -79.0000
    point 8.0122, -79.0000
    point 9.0146, -79.0000
    point 9.5146, -79.0000
    point 10.5171, -79.0000
    point 11.0171, -79.0000
    point 12.0195, -79.0000
    point 12.5195, -79.0000
    point 13.5220, -79.0000
    point 14.0220, -79.0000
    point 15.0244, -79.0000
    point 15.5244, -79.0000
    point 16.5269, -79.0000
    point 17.0269, -79.0000
    point 18.0293, -79.0000
    point 18.5293, -79.0000
    point 19.5317, -79.0000
    point 20.0317, -79.0000
    point 21.0342, -79.0000
    point 21.5342, -79.0000
    point 22.5366, -79.0000
    point 23.0366, -79.0000
    point 24.0391, -79.0000
    point 24.5391, -79.0000
    point 25.5415, -79.0000
    point 26.0415, -79.0000
    point 27.0439, -79.0000
    point 27.5439, -79.0000
    point 28.5464, -79.0000
    point 29.0464, -79.0000
    point 30.0488, -79.0000
    point 30.5488, -79.0000
    point 31.5513, -79.0000
    point 32.0513, -79.0000
    point 33.0537, -79.0000
    point 33.5537, -79.0000
    point 34.5562, -79.0000
    point 35.0562, -79.0000
    point 36.0586, -79.0000
    point 36.5586, -79.0000
    point 37.5610, -79.0000
    point 38.0610, -79.0000
    point 39.0635, -79.0000
    point 39.5635, -79.0000
    point 40.5659, -79.0000
    point 41.0659, -79.0000
    point 42.0684, -79.0000
    point 42.5684, -79.0000
    point 43.5708, -79.0000
    point 44.0708, -79.0000
    point 45.0732, -79.0000
    point 45.5732, -79.0000
    point 46.5757, -79.0000
    point 47.0757, -79.0000
    point 48.0781, -79.0000
    point 48.5781, -79.0000
    point 49.5806, -79.0000
    point 50.0806, -79.0000
    point 51.0830, -79.0000
    point 51.5830, -79.0000
    point 52.5854, -79.0000
    point 53.0854, -79.0000
    point 54.0879, -79.0000
    point 54.5879, -79.0000
    point 55.5903, -79.0000
    point 56.0903, -79.0000
    point 57.0928, -79.0000
    point 57.5928, -79.0000
    point 58.5952, -79.0000
    point 59.0952, -79.0000
    point 60.0977, -79.0000
    point 60.5977, -79.0000
    point 61.6001, -79.0000
    point 62.1000, -79.0000
    shaded GX_LINES, 12, 16, 3
    point 0.0000, -4.0000
    point 0.5000, -4.0000
    point 1.5000, -4.0000
    point 2.0000, -4.0000
    point 3.0000, -4.0000
    point 3.5000, -4.0000
    point 4.5000, -4.0000
    point 5.0000, -4.0000
    point 6.0000, -4.0000
    point 6.5000, -4.0000
    point 7.5000, -4.0000
    point 8.0000, -4.0000
    point 9.0000, -4.0000
    point 9.5000, -4.0000
    point 10.5000, -4.0000
    point 11.0000, -4.0000
    .long 0                          # end
    .endm

    .macro original_instruction
    addi r30, r3, -18784
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
