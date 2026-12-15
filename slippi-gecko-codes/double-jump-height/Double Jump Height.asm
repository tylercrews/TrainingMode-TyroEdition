    # To be inserted at 80171ad8
    # Double Jump Height for vanilla NTSC 1.02 Melee / Slippi, for the whole cast.
    # While your fighter can jump in the air, a dotted red line where its
    # next jump in the air peaks from where it is now, as far each way as it
    # drifts by then; once it jumps, that line holds there in dark red until
    # it lands, grabs the ledge or dies. Kirby's and Jigglypuff's next jump's
    # line stays live beside the last one they used, sparser each jump.
    # Written by scripts/double_jump_height.py from the ISO; the code is
    # double-jump-height.inc.

    # The line over the feet, by internal kind: the top of the character at its
    # double jump's peak, or for Fox and Falco a laser shot there and for Samus a
    # super missile; then Kirby's and Jigglypuff's for each of their five jumps in
    # the air.
    .macro height_data
    .float 38.920337                # Mario
    .float 49.751145                # Fox: rise 40.2040, laser 9.5471 over TopN
    .float 42.408294                # Captain Falcon
    .float 48.742302                # Donkey Kong
    .float 36.526152                # Kirby: its first jump in the air
    .float 49.557779                # Bowser
    .float 37.746979                # Link
    .float 50.824869                # Sheik
    .float 58.295263                # Ness
    .float 45.041935                # Peach
    .float 43.127005                # Popo
    .float 43.127005                # Nana: Popo's
    .float 41.365643                # Pikachu
    .float 36.042599                # Samus: rise 26.1240, missile 9.9186 over TopN
    .float 73.257109                # Yoshi
    .float 35.232992                # Jigglypuff: its first jump in the air
    .float 75.078069                # Mewtwo
    .float 47.199832                # Luigi
    .float 41.669896                # Marth
    .float 34.010997                # Zelda
    .float 36.382789                # Young Link
    .float 38.920368                # Dr. Mario
    .float 51.098107                # Falco: rise 41.7780, laser 9.3201 over TopN
    .float 43.263889                # Pichu
    .float 37.011486                # Mr. Game & Watch
    .float 37.393875                # Ganondorf
    .float 34.689393                # Roy
    .float 36.526152, 35.997548, 29.319036, 25.380262, 20.807837  # Kirby
    .float 35.232992, 33.093483, 29.648508, 26.617796, 23.793097  # Jigglypuff
    .endm

    # Each line's span (T12): how far each way its jump drifts out by its peak, then
    # its dots fitted to a line twice that long: their groups' spacing, the dots'
    # spacing in a group, how many gaps and how many dots in each group. Each
    # kind's double jump (Kirby's and Jigglypuff's first in the air), then Kirby's
    # and Jigglypuff's five.
    .macro span_data
    .float 20.6720009, 1.51274085, 0        # Mario
    .short 27, 1
    .float 15.8599997, 1.48666668, 0        # Fox
    .short 21, 1
    .float 23.2199993, 1.48193538, 0        # Captain Falcon
    .short 31, 1
    .float 24, 1.484375, 0                  # Donkey Kong
    .short 32, 1
    .float 14.7959995, 1.53115785, 0        # Kirby
    .short 19, 1
    .float 17.25, 1.47826087, 0             # Bowser
    .short 23, 1
    .float 19, 1.5, 0                       # Link
    .short 25, 1
    .float 20.3999996, 1.49259257, 0        # Sheik
    .short 27, 1
    .float 45.9886017, 1.49962628, 0        # Ness
    .short 61, 1
    .float 55.9099998, 1.50432432, 0        # Peach
    .short 74, 1
    .float 19.1000004, 1.50800002, 0        # Popo
    .short 25, 1
    .float 19.1000004, 1.50800002, 0        # Nana
    .short 25, 1
    .float 19.5499992, 1.48461533, 0        # Pikachu
    .short 26, 1
    .float 24.9200001, 1.49515152, 0        # Samus
    .short 33, 1
    .float 63.5999985, 1.50833333, 0        # Yoshi
    .short 84, 1
    .float 24.9519997, 1.49709094, 0        # Jigglypuff
    .short 33, 1
    .float 50.8499985, 1.51044774, 0        # Mewtwo
    .short 67, 1
    .float 23.3899994, 1.49290323, 0        # Luigi
    .short 31, 1
    .float 22.5499992, 1.48666656, 0        # Marth
    .short 30, 1
    .float 22.7980003, 1.50320005, 0        # Zelda
    .short 30, 1
    .float 20, 1.51923072, 0                # Young Link
    .short 26, 1
    .float 21.6000004, 1.52499998, 0        # Dr. Mario
    .short 28, 1
    .float 18.5100002, 1.52166665, 0        # Falco
    .short 24, 1
    .float 19.5499992, 1.48461533, 0        # Pichu
    .short 26, 1
    .float 23.9500008, 1.48125005, 0        # Mr. Game & Watch
    .short 32, 1
    .float 15.1400003, 1.48900008, 0        # Ganondorf
    .short 20, 1
    .float 18.9500008, 1.49600005, 0        # Roy
    .short 25, 1
    .float 14.7959995, 1.53115785, 0        # Kirby 1
    .short 19, 1
    .float 14.7959995, 5.51839972, 1.5      # Kirby 2
    .short 5, 2
    .float 12.9239998, 11.1739998, 1.5      # Kirby 3
    .short 2, 3
    .float 11.6759996, 18.3519993, 1.5      # Kirby 4
    .short 1, 4
    .float 9.8039999, 0, 4.77699995         # Kirby 5
    .short 0, 5
    .float 24.9519997, 1.49709094, 0        # Jigglypuff 1
    .short 33, 1
    .float 23.8719997, 5.71799994, 1.5      # Jigglypuff 2
    .short 8, 2
    .float 21.7119999, 9.98099995, 1.5      # Jigglypuff 3
    .short 4, 3
    .float 20.632, 18.132, 1.5              # Jigglypuff 4
    .short 2, 4
    .float 18.4720001, 15.2220001, 1.5      # Jigglypuff 5
    .short 2, 5
    .endm

    .macro original_instruction
    lis r3, 0x8047
    .endm

    .include "double-jump-height.inc"
