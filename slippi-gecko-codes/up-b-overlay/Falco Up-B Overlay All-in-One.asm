    # To be inserted at 8016e778
    # Falco Up-B Overlay All-in-One for vanilla NTSC 1.02 Melee / Slippi.
    # While Falco is in the match on a legal stage, draws Falco's Up-B
    # Overlay and Landing Line in one at both ledges, and for each of them with
    # knockback left, the ring grayed out to a faint line and drawn again,
    # moved back against how far the knockback will still carry them, faded
    # out where the stage is in the way. Use it instead of those separate
    # codes; the B0XX code can go with it.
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
    shape GX_QUADS, 0, 96, 0x40000040    # the gaps, filled: no stick aims at the X from in them
    point 4.7619, 45.5670
    point 4.3431, 57.5597
    point 0.0742, 57.2721
    point 1.2680, 45.3316
    point 1.2680, 45.3316
    point 0.0742, 57.2721
    point -4.1672, 56.7089
    point -2.2034, 44.8706
    point -2.2034, 44.8706
    point -4.1672, 56.7089
    point -8.3632, 55.8724
    point -5.6377, 44.1861
    point -5.6377, 44.1861
    point -8.3632, 55.8724
    point -12.4964, 54.7663
    point -9.0205, 43.2807
    point 8.5381, 45.5670
    point 8.9569, 57.5597
    point 13.2258, 57.2721
    point 12.0320, 45.3316
    point 12.0320, 45.3316
    point 13.2258, 57.2721
    point 17.4672, 56.7089
    point 15.5034, 44.8706
    point 15.5034, 44.8706
    point 17.4672, 56.7089
    point 21.6632, 55.8724
    point 18.9377, 44.1861
    point 18.9377, 44.1861
    point 21.6632, 55.8724
    point 25.7964, 54.7663
    point 22.3205, 43.2807
    point 60.7170, -6.6119
    point 72.7097, -6.1931
    point 72.4221, -1.9242
    point 60.4816, -3.1180
    point 60.4816, -3.1180
    point 72.4221, -1.9242
    point 71.8589, 2.3172
    point 60.0206, 0.3534
    point 60.0206, 0.3534
    point 71.8589, 2.3172
    point 71.0224, 6.5132
    point 59.3361, 3.7877
    point 59.3361, 3.7877
    point 71.0224, 6.5132
    point 69.9163, 10.6464
    point 58.4307, 7.1705
    point 60.7170, -14.8881
    point 72.7097, -15.3069
    point 72.4221, -19.5758
    point 60.4816, -18.3820
    point 60.4816, -18.3820
    point 72.4221, -19.5758
    point 71.8589, -23.8172
    point 60.0206, -21.8534
    point 60.0206, -21.8534
    point 71.8589, -23.8172
    point 71.0224, -28.0132
    point 59.3361, -25.2877
    point 59.3361, -25.2877
    point 71.0224, -28.0132
    point 69.9163, -32.1464
    point 58.4307, -28.6705
    point 8.5381, -67.0670
    point 8.9569, -79.0597
    point 13.2258, -78.7721
    point 12.0320, -66.8316
    point 12.0320, -66.8316
    point 13.2258, -78.7721
    point 17.4672, -78.2089
    point 15.5034, -66.3706
    point 15.5034, -66.3706
    point 17.4672, -78.2089
    point 21.6632, -77.3724
    point 18.9377, -65.6861
    point 18.9377, -65.6861
    point 21.6632, -77.3724
    point 25.7964, -76.2663
    point 22.3205, -64.7807
    point 4.7619, -67.0670
    point 4.3431, -79.0597
    point 0.0742, -78.7721
    point 1.2680, -66.8316
    point 1.2680, -66.8316
    point 0.0742, -78.7721
    point -4.1672, -78.2089
    point -2.2034, -66.3706
    point -2.2034, -66.3706
    point -4.1672, -78.2089
    point -8.3632, -77.3724
    point -5.6377, -65.6861
    point -5.6377, -65.6861
    point -8.3632, -77.3724
    point -12.4964, -76.2663
    point -9.0205, -64.7807
    shape GX_LINESTRIP, 10, 8, 0x30C8FFFF    # ring at the full travel 60.10, 133.00 to 106.84 degrees, around the snap
    point -34.3381, 35.4543
    point -31.3857, 38.0327
    point -28.2716, 40.4131
    point -25.0089, 42.5854
    point -21.6115, 44.5405
    point -18.0939, 46.2699
    point -14.4711, 47.7664
    point -10.7584, 49.0235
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
    # the ring grayed, then the ring moved for each of them.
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
    shape GX_LINESTRIP, 10, 8, 0x28282828    # grayed out: ring at the full travel 60.10, 133.00 to 106.84 degrees, around the snap
    point -34.3381, 35.4543
    point -31.3857, 38.0327
    point -28.2716, 40.4131
    point -25.0089, 42.5854
    point -21.6115, 44.5405
    point -18.0939, 46.2699
    point -14.4711, 47.7664
    point -10.7584, 49.0235
    shape GX_LINESTRIP, 10, 16, 0x28282828    # grayed out: ring at the full travel 60.10, 73.16 to 16.84 degrees, around the snap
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
    shape GX_LINESTRIP, 10, 16, 0x28282828    # grayed out: ring at the full travel 60.10, -16.84 to -73.16 degrees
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
    shape GX_LINESTRIP, 10, 12, 0x28282828    # grayed out: ring at the full travel 60.10, -106.84 to -150.00 degrees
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
    shape GX_LINESTRIP, 10, 3, 0x28282828    # grayed out: ring through the 90 degree mark
    point 4.5525, 51.5634
    point 6.6500, 51.6000
    point 8.7475, 51.5634
    shape GX_LINESTRIP, 10, 3, 0x28282828    # grayed out: ring through the 0 degree mark
    point 66.7134, -10.9025
    point 66.7500, -13.0000
    point 66.7134, -15.0975
    shape GX_LINESTRIP, 10, 3, 0x28282828    # grayed out: ring through the -90 degree mark
    point 8.7475, -73.0634
    point 6.6500, -73.1000
    point 4.5525, -73.0634
    shape GX_LINES, 12, 6, 0x28282828    # grayed out: straight across, up and down: hold straight here
    point 6.6500, 45.6000
    point 6.6500, 57.6000
    point 60.7500, -13.0000
    point 72.7500, -13.0000
    point 6.6500, -67.1000
    point 6.6500, -79.1000
    shape GX_LINES, 12, 2, 0xFFFFFFFF    # the snap: coming down, the up-B grabs here
    point 4.1500, -8.5000
    point 9.1500, -8.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF    # the target X
    point 4.1500, -15.5000
    point 9.1500, -10.5000
    point 4.1500, -10.5000
    point 9.1500, -15.5000
    end_shapes
    shape GX_QUADS, 0, 96, 0x40000040, 1    # knockback ring: the gaps, filled: no stick aims at the X from in them
    point 4.7619, 45.5670
    point 4.3431, 57.5597
    point 0.0742, 57.2721
    point 1.2680, 45.3316
    point 1.2680, 45.3316
    point 0.0742, 57.2721
    point -4.1672, 56.7089
    point -2.2034, 44.8706
    point -2.2034, 44.8706
    point -4.1672, 56.7089
    point -8.3632, 55.8724
    point -5.6377, 44.1861
    point -5.6377, 44.1861
    point -8.3632, 55.8724
    point -12.4964, 54.7663
    point -9.0205, 43.2807
    point 8.5381, 45.5670
    point 8.9569, 57.5597
    point 13.2258, 57.2721
    point 12.0320, 45.3316
    point 12.0320, 45.3316
    point 13.2258, 57.2721
    point 17.4672, 56.7089
    point 15.5034, 44.8706
    point 15.5034, 44.8706
    point 17.4672, 56.7089
    point 21.6632, 55.8724
    point 18.9377, 44.1861
    point 18.9377, 44.1861
    point 21.6632, 55.8724
    point 25.7964, 54.7663
    point 22.3205, 43.2807
    point 60.7170, -6.6119
    point 72.7097, -6.1931
    point 72.4221, -1.9242
    point 60.4816, -3.1180
    point 60.4816, -3.1180
    point 72.4221, -1.9242
    point 71.8589, 2.3172
    point 60.0206, 0.3534
    point 60.0206, 0.3534
    point 71.8589, 2.3172
    point 71.0224, 6.5132
    point 59.3361, 3.7877
    point 59.3361, 3.7877
    point 71.0224, 6.5132
    point 69.9163, 10.6464
    point 58.4307, 7.1705
    point 60.7170, -14.8881
    point 72.7097, -15.3069
    point 72.4221, -19.5758
    point 60.4816, -18.3820
    point 60.4816, -18.3820
    point 72.4221, -19.5758
    point 71.8589, -23.8172
    point 60.0206, -21.8534
    point 60.0206, -21.8534
    point 71.8589, -23.8172
    point 71.0224, -28.0132
    point 59.3361, -25.2877
    point 59.3361, -25.2877
    point 71.0224, -28.0132
    point 69.9163, -32.1464
    point 58.4307, -28.6705
    point 8.5381, -67.0670
    point 8.9569, -79.0597
    point 13.2258, -78.7721
    point 12.0320, -66.8316
    point 12.0320, -66.8316
    point 13.2258, -78.7721
    point 17.4672, -78.2089
    point 15.5034, -66.3706
    point 15.5034, -66.3706
    point 17.4672, -78.2089
    point 21.6632, -77.3724
    point 18.9377, -65.6861
    point 18.9377, -65.6861
    point 21.6632, -77.3724
    point 25.7964, -76.2663
    point 22.3205, -64.7807
    point 4.7619, -67.0670
    point 4.3431, -79.0597
    point 0.0742, -78.7721
    point 1.2680, -66.8316
    point 1.2680, -66.8316
    point 0.0742, -78.7721
    point -4.1672, -78.2089
    point -2.2034, -66.3706
    point -2.2034, -66.3706
    point -4.1672, -78.2089
    point -8.3632, -77.3724
    point -5.6377, -65.6861
    point -5.6377, -65.6861
    point -8.3632, -77.3724
    point -12.4964, -76.2663
    point -9.0205, -64.7807
    shape GX_LINESTRIP, 10, 8, 0x30C8FFFF, 1    # knockback ring: ring at the full travel 60.10, 133.00 to 106.84 degrees, around the snap
    point -34.3381, 35.4543
    point -31.3857, 38.0327
    point -28.2716, 40.4131
    point -25.0089, 42.5854
    point -21.6115, 44.5405
    point -18.0939, 46.2699
    point -14.4711, 47.7664
    point -10.7584, 49.0235
    shape GX_LINESTRIP, 10, 16, 0x30C8FFFF, 1    # knockback ring: ring at the full travel 60.10, 73.16 to 16.84 degrees, around the snap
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
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the 90 degree mark
    point 4.5525, 51.5634
    point 6.6500, 51.6000
    point 8.7475, 51.5634
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the 0 degree mark
    point 66.7134, -10.9025
    point 66.7500, -13.0000
    point 66.7134, -15.0975
    shape GX_LINESTRIP, 10, 3, 0x30C8FFFF, 1    # knockback ring: ring through the -90 degree mark
    point 8.7475, -73.0634
    point 6.6500, -73.1000
    point 4.5525, -73.0634
    shape GX_LINES, 12, 6, 0xFFFFFFFF, 1    # knockback ring: straight across, up and down: hold straight here
    point 6.6500, 45.6000
    point 6.6500, 57.6000
    point 60.7500, -13.0000
    point 72.7500, -13.0000
    point 6.6500, -67.1000
    point 6.6500, -79.1000
    end_shapes
    end_characters
    .endm

    .macro original_instruction
    lis r3, -32768
    .endm

    .include "up-b-overlay.inc"
