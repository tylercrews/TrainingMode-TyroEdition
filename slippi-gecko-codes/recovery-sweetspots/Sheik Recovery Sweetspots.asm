    # To be inserted at 8016e8a4
    # Sheik Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to
    # start every recovery from, at both ledges, while they're in the match on a
    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the
    # shapes from src/recovery_spots.h.

    .set FIGHTER_KIND, 7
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
    point 18.5781, 28.6427
    point 19.2022, 26.4156
    point 19.8194, 24.5259
    point 20.4290, 22.8840
    point 21.0304, 21.4280
    point 21.6229, 20.1140
    point 22.2060, 18.9098
    point 22.7789, 17.7914
    point 23.3412, 16.7403
    point 23.8920, 15.7427
    point 24.5040, 14.8892
    point 25.2937, 14.3038
    point 26.0638, 13.6928
    point 26.8134, 13.0569
    point 27.5418, 12.3968
    point 28.2482, 11.7132
    point 28.9318, 11.0068
    point 29.5919, 10.2784
    point 30.2278, 9.5288
    point 30.8388, 8.7587
    point 31.4242, 7.9690
    point 32.2777, 7.3571
    point 33.2753, 6.8062
    point 34.3263, 6.2440
    point 35.4448, 5.6710
    point 36.6490, 5.0879
    point 37.9630, 4.4954
    point 39.4189, 3.8940
    point 41.0609, 3.2844
    point 42.9506, 2.6672
    point 45.1776, 2.0432
    shaded GX_LINESTRIP, 10, 31, 0
    point 45.1776, -26.5432
    point 42.9506, -27.1672
    point 41.0609, -27.7844
    point 39.4189, -28.3940
    point 37.9630, -28.9954
    point 36.6490, -29.5879
    point 35.4448, -30.1710
    point 34.3263, -30.7440
    point 33.2753, -31.3062
    point 32.2777, -31.8571
    point 31.4242, -32.4690
    point 30.8388, -33.2587
    point 30.2278, -34.0288
    point 29.5919, -34.7784
    point 28.9318, -35.5068
    point 28.2482, -36.2132
    point 27.5418, -36.8968
    point 26.8134, -37.5569
    point 26.0638, -38.1928
    point 25.2937, -38.8038
    point 24.5040, -39.3892
    point 23.8920, -40.2427
    point 23.3412, -41.2403
    point 22.7789, -42.2914
    point 22.2060, -43.4098
    point 21.6229, -44.6140
    point 21.0304, -45.9280
    point 20.4290, -47.3840
    point 19.8194, -49.0259
    point 19.2022, -50.9156
    point 18.5781, -53.1427
    shaded GX_LINESTRIP, 10, 3, 0
    point 5.9880, 20.4818
    point 7.0350, 20.5001
    point 8.0820, 20.4818
    shaded GX_LINESTRIP, 10, 3, 0
    point 37.0168, -13.9530
    point 37.0351, -15.0000
    point 37.0168, -16.0470
    shaded GX_LINESTRIP, 10, 3, 0
    point 8.0820, -44.9818
    point 7.0350, -45.0001
    point 5.9880, -44.9818
    shaded GX_LINESTRIP, 10, 16, 1
    point 18.6213, 28.7852
    point 21.1037, 27.9442
    point 23.5258, 26.9425
    point 25.8770, 25.7843
    point 28.1473, 24.4746
    point 30.3270, 23.0190
    point 32.4067, 21.4238
    point 34.3774, 19.6958
    point 36.2308, 17.8424
    point 37.9587, 15.8717
    point 39.5540, 13.7920
    point 41.0095, 11.6123
    point 42.3193, 9.3420
    point 43.4775, 6.9908
    point 44.4792, 4.5688
    point 45.3202, 2.0863
    shaded GX_LINESTRIP, 10, 16, 1
    point 45.3202, -26.5863
    point 44.4792, -29.0688
    point 43.4775, -31.4908
    point 42.3193, -33.8420
    point 41.0095, -36.1123
    point 39.5540, -38.2920
    point 37.9587, -40.3717
    point 36.2308, -42.3424
    point 34.3774, -44.1958
    point 32.4067, -45.9238
    point 30.3270, -47.5190
    point 28.1473, -48.9746
    point 25.8770, -50.2843
    point 23.5258, -51.4425
    point 21.1037, -52.4442
    point 18.6213, -53.2852
    shaded GX_LINESTRIP, 10, 3, 1
    point 5.6390, 30.4757
    point 7.0350, 30.5001
    point 8.4310, 30.4757
    shaded GX_LINESTRIP, 10, 3, 1
    point 47.0107, -13.6040
    point 47.0351, -15.0000
    point 47.0107, -16.3960
    shaded GX_LINESTRIP, 10, 3, 1
    point 8.4310, -54.9757
    point 7.0350, -55.0001
    point 5.6390, -54.9757
    shape GX_LINES, 12, 6, 0xFFFFFFFF
    point 7.0350, 20.5001
    point 7.0350, 30.5001
    point 37.0351, -15.0000
    point 47.0351, -15.0000
    point 7.0350, -45.0001
    point 7.0350, -55.0001
    shape GX_LINES, 12, 2, 0xFFFFFFFF
    point 4.5350, -9.5000
    point 9.5350, -9.5000
    shape GX_LINES, 12, 4, 0xFFFFFFFF
    point 4.5350, -17.5000
    point 9.5350, -12.5000
    point 4.5350, -12.5000
    point 9.5350, -17.5000
    shaded GX_LINES, 12, 22, 2
    point 0.0000, 4.2000
    point 3.0000, 4.2000
    point 4.8100, 4.2000
    point 7.8100, 4.2000
    point 9.6200, 4.2000
    point 12.6200, 4.2000
    point 14.4300, 4.2000
    point 17.4300, 4.2000
    point 19.2400, 4.2000
    point 22.2400, 4.2000
    point 24.0500, 4.2000
    point 27.0500, 4.2000
    point 28.8600, 4.2000
    point 31.8600, 4.2000
    point 33.6700, 4.2000
    point 36.6700, 4.2000
    point 38.4800, 4.2000
    point 41.4800, 4.2000
    point 43.2900, 4.2000
    point 46.2900, 4.2000
    point 48.1000, 4.2000
    point 51.1000, 4.2000
    shaded GX_LINES, 12, 42, 3
    point 0.0000, -55.5000
    point 0.5000, -55.5000
    point 1.5350, -55.5000
    point 2.0350, -55.5000
    point 3.0700, -55.5000
    point 3.5700, -55.5000
    point 4.6050, -55.5000
    point 5.1050, -55.5000
    point 6.1400, -55.5000
    point 6.6400, -55.5000
    point 7.6750, -55.5000
    point 8.1750, -55.5000
    point 9.2100, -55.5000
    point 9.7100, -55.5000
    point 10.7450, -55.5000
    point 11.2450, -55.5000
    point 12.2800, -55.5000
    point 12.7800, -55.5000
    point 13.8150, -55.5000
    point 14.3150, -55.5000
    point 15.3500, -55.5000
    point 15.8500, -55.5000
    point 16.8850, -55.5000
    point 17.3850, -55.5000
    point 18.4200, -55.5000
    point 18.9200, -55.5000
    point 19.9550, -55.5000
    point 20.4550, -55.5000
    point 21.4901, -55.5000
    point 21.9901, -55.5000
    point 23.0251, -55.5000
    point 23.5251, -55.5000
    point 24.5601, -55.5000
    point 25.0601, -55.5000
    point 26.0951, -55.5000
    point 26.5951, -55.5000
    point 27.6301, -55.5000
    point 28.1301, -55.5000
    point 29.1651, -55.5000
    point 29.6651, -55.5000
    point 30.7001, -55.5000
    point 31.2000, -55.5000
    shaded GX_LINES, 12, 16, 3
    point 0.0000, -7.7000
    point 0.5000, -7.7000
    point 1.5000, -7.7000
    point 2.0000, -7.7000
    point 3.0000, -7.7000
    point 3.5000, -7.7000
    point 4.5000, -7.7000
    point 5.0000, -7.7000
    point 6.0000, -7.7000
    point 6.5000, -7.7000
    point 7.5000, -7.7000
    point 8.0000, -7.7000
    point 9.0000, -7.7000
    point 9.5000, -7.7000
    point 10.5000, -7.7000
    point 11.0000, -7.7000
    .long 0                          # end
    .endm

    .macro original_instruction
    cmplwi r12, 0
    .endm

    .include "../up-b-overlay/up-b-overlay.inc"
