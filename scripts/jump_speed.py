"""How fast a full hop reaches every height, against double jumping out of it, for everyone.

notes/frame-curiosities/JUMP-SPEED.md says what it shows. Every jump is the game's own code (scripts/special_flight.py's
fighter), from standing still with a neutral stick: jump held through the squat, then the other jump button for the double
jump. The height is how far their feet (TopN) have gone up.

Frames count from 1 on the one jump's pressed on, so a jump squat of 3 is in the air on frame 4. The double jump's frame is
counted in the air: 1 is the first frame off the ground, which is the earliest there is.

Run from the repository root, with melee.iso there (a few seconds):
    python scripts/jump_speed.py            a line for each character
    python scripts/jump_speed.py --write    notes/frame-curiosities/jump-speed/'s spreadsheet and data file, and the note's tables
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
import struct
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import ic_handoffs as ics  # noqa: E402  Sets up the paths, so it's first.
import jab_resets as j  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402

NAMES, KINDS = ics.NAMES, ics.KINDS
sim.ROOT_JOINT = {**sim.ROOT_JOINT, 'Mt': 2}  # Mewtwo's double jump moves him by his third joint. move_sim.py has him on the second.
JUMP, OTHER_JUMP = 0x400, 0x800  # X and Y.
FRAMES, LATEST = 100, 40         # How long a jump's followed, and the last frame in the air the double jump's tried on.
STEP = 1                         # Between heights.
NOTES = j.ROOT / 'notes/frame-curiosities/jump-speed'
GROUNDED = 42, 43, 14            # Landing, its helpless one, and standing.


def rise(climber, squat, double=None):
    """[their height at the end of each frame], from the press, to where they land."""
    climber.stand()
    out = []
    for n in range(FRAMES):
        if n:
            climber.animate()
        climber.press(JUMP if n < squat else OTHER_JUMP if double and n == squat + double - 1 else 0, 0, 0)
        climber.call(game.INPUT, sim.GOBJ)
        climber.move()
        if n >= squat and climber.state in GROUNDED:
            break
        out.append(climber.get(game.POS + 4))
    return out


def when(path, height):
    """The first frame at least this high, from 1, or None."""
    return next((n for n, y in enumerate(path, 1) if y >= height), None)


def measure(kind):
    """(jump squat, the full hop's heights, {the double jump's frame: heights})."""
    climber = ics.Climber(kind)
    squat = int(struct.unpack_from('>f', climber.attributes, 0x38)[0])
    return squat, rise(climber, squat), {d: rise(climber, squat, d) for d in range(1, LATEST + 1)}


def earliest(doubles):
    """The first double jump that leaves the ground. Peach's and Yoshi's dip first, right back onto it."""
    return next(d for d, path in doubles.items() if len(path) == FRAMES or len(path) - path.index(max(path)) > 10 < path.index(max(path)))


def helps(squat, full, doubles):
    """The first frame in the air a double jump goes up more than the full hop would have."""
    return next(d for d, path in doubles.items() if len(path) > squat + d and path[squat + d - 1] > full[squat + d - 1] + 1e-4)


def rows(squat, full, doubles):
    """[(height, the full hop's frame, the earliest double jump's, the best one's, when that one double jumps)]"""
    out, first, height = [], doubles[earliest(doubles)], STEP
    while True:
        ways = [(when(path, height), d) for d, path in doubles.items() if when(path, height)]
        alone = when(full, height)
        if not ways and not alone:
            return out
        best = min(ways, default=(None, None))
        # Without the double jump, if it doesn't help.
        out.append((height, alone, when(first, height), *((alone, None) if alone and (not ways or alone <= best[0]) else best)))
        height += STEP


def everyone():
    with ProcessPoolExecutor(max(1, min(20, (os.cpu_count() or 2) - 4))) as pool:
        return dict(zip(KINDS, pool.map(measure, KINDS)))


COLUMNS = (('Character', 18), ('Height', 9), ('Full hop', 10), ('Earliest double jump', 13), ('Double jump is', 15), ('Fastest', 10),
           ('Fastest: double jump on this frame in the air', 22), ('Fastest saves over a full hop', 16))


def against(full, double):
    if double is None:
        return "Doesn't reach" if full else ''
    if full is None:
        return 'Only it reaches'
    return 'Same' if full == double else f'{full - double} faster' if double < full else f'{double - full} slower'


def write(cast):
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    book = openpyxl.Workbook()
    sheet, data = book.active, []
    sheet.title = 'Jump speed'
    sheet.append([name for name, _ in COLUMNS])
    for kind, (squat, full, doubles) in cast.items():
        table = rows(squat, full, doubles)
        data.append({'character': NAMES[kind], 'kind': kind, 'squat': squat, 'full_hop_top': round(max(full), 2), 'earliest': earliest(doubles),
                     'earliest_top': round(max(doubles[earliest(doubles)]), 2), 'heights': [row[0] for row in table],
                     **{key: [row[i] for row in table] for i, key in enumerate(('full_hop', 'earliest_double_jump', 'fastest', 'fastest_double_jump_on'), 1)}})
        for height, alone, soon, best, on in table:
            told = against(alone, soon)
            sheet.append([NAMES[kind], height, alone, soon, told, best, on or 'No double jump', alone - best if alone else 'Only it reaches'])
            color = 'C6EFCE' if 'faster' in told or 'Only' in told else 'FFC7CE' if 'slower' in told or 'reach' in told else None
            if color:
                sheet.cell(sheet.max_row, 5).fill = PatternFill('solid', fgColor=color)
    for i, (_, width) in enumerate(COLUMNS, 1):
        sheet.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
        sheet.cell(1, i).font, sheet.cell(1, i).alignment = Font(bold=True), Alignment(wrap_text=True)
    sheet.freeze_panes, sheet.auto_filter.ref = 'C2', sheet.dimensions
    NOTES.mkdir(parents=True, exist_ok=True)
    book.save(NOTES / 'jump-speed.xlsx')
    about = ('Made by scripts/jump_speed.py --write. notes/frame-curiosities/JUMP-SPEED.md says what it means. Frames count from 1 on the '
             'jump press; null never reaches. fastest_double_jump_on and earliest count from 1 on the first frame in the air; null is no double jump.')
    with open(NOTES / 'jump-speed.json', 'w', encoding='utf-8', newline='\n') as file:
        file.write('{"about": ' + json.dumps(about) + ',\n"rows": [\n' + ',\n'.join(json.dumps(d) for d in data) + '\n]}\n')


def summary(cast):
    """The note's tables: everyone, then Fox by height, with every double jump that's a frame off the fastest or less."""
    for kind, (squat, full, doubles) in cast.items():
        soon = earliest(doubles)
        gaps = [(row[1] - row[2], row[0]) for row in rows(squat, full, doubles) if row[1] and row[2]]
        most, least = max(gaps)[0], min(gaps)[0]
        told = ' and '.join(t for t in (f'up to {most} faster' if most > 0 else '', f'up to {-least} slower' if least < 0 else '') if t)
        print(f'| {NAMES[kind]} | {max(full):.0f} | {max(doubles[soon]):.0f} | {told or "the same"} | {helps(squat, full, doubles)} |')
    squat, full, doubles = cast[1]
    print()
    for height, alone, soon, best, on in rows(squat, full, doubles):
        if height % 5 == 0:
            near = [d for d, path in doubles.items() if (when(path, height) or 999) <= best + 1]
            print(f'| {height} | {alone or "-"} | {soon or "-"} | {best} | {on or "None"} | {near[0]} to {near[-1]} |')


def main():
    cast = everyone()
    if sys.argv[1:] == ['--write']:
        write(cast)
    summary(cast)


if __name__ == '__main__':
    main()
