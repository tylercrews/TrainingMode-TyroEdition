"""The fastest up air Fox can land after an up throw, on everyone, by percent and DI: preliminary research.

notes/FOX-UPTHROW-FASTEST-UP-AIR.md says what it shows and what's undecided. It's scripts/uthrow_followups.py's throw, flight
and hitboxes, with more of what Fox can do to get there: a dash either way for any number of frames, or none, then a short
hop or a full hop, and a double jump on any frame after or none. The stick's held full left, full right or neutral from the
jump on, and anywhere between the farthest those get counts as reachable.

Frames count from 1 on Fox's first free one. Launches are by how far the DI turned them, in degrees: positive is the way
Fox faces. No stage: the floor's flat and endless, and nothing's in the way.

Run from the repository root, with melee.iso there:
    python scripts/uthrow_fastest_uair.py            every 10%
    python scripts/uthrow_fastest_uair.py --write    every 5%, into notes/fox-uthrow/'s fastest-up-air spreadsheet and data file
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
import sys

import uthrow_followups as u  # Sets up the paths, so it's first.
import numpy as np
import crouch_cancel_spacing as spacing
import ic_handoffs as ics
import jab_resets as j
import move_sim as sim
import recovery_sim as game

JUMP, OTHER_JUMP = 0x400, 0x800
TURNS = range(-18, 19, 3)
DASHES, DOUBLES = range(1, 13), range(1, 25)  # Frames of dash before the jump, and frames in the air the double jump's on.
SPAN = u.LONGEST
STICKS = -127, 0, 127


def path(job):
    """[(x, y)] by frame, None until he's off the ground. `dash` is negative for one the other way."""
    dash, full, double, stick = job
    fox, out = u.fox(), []
    fox.stand()
    leaves = None
    for n in range(SPAN):
        if n:
            fox.animate()
        if leaves is None and n > abs(dash) and fox.state not in (18, 20, 21, 24):
            leaves = n
        jumping = n >= abs(dash) + (dash < 0)  # Turning around takes a frame.
        since = n - abs(dash) - (dash < 0)
        held = 0
        if jumping and since < (u.SQUAT if full else 1):
            held = JUMP
        elif double and since == u.SQUAT + double - 1:
            held = OTHER_JUMP
        if n == 0 and dash:
            fox.uc.mem_write(sim.FIGHTER + 0x670, bytes(1))  # The stick was just pushed.
        fox.press(held, stick if jumping else 127 if dash > 0 else -127, 0)
        fox.call(game.INPUT, sim.GOBJ)
        fox.move()
        out.append((fox.get(game.POS), fox.get(game.POS + 4)))
    return out


def ways(pool):
    """[(dash, full hop, double jump, the first frame an up air can be pressed on, (least x, most x, y) by frame)]"""
    kinds = [(dash, full, double) for dash in (0, *DASHES, *(-d for d in DASHES)) for full in (True, False) for double in (None, *DOUBLES)]
    jobs = [(*kind, stick) for kind in kinds for stick in STICKS]
    paths = dict(zip(jobs, pool.map(path, jobs, chunksize=32)))
    out = []
    for dash, full, double in kinds:
        ran = np.array([paths[dash, full, double, stick] for stick in STICKS])
        off = abs(dash) + (dash < 0) + u.SQUAT  # His first frame in the air, from 0.
        out.append((dash, full, double, off if double is None else off + double, np.stack((ran[..., 0].min(0), ran[..., 0].max(0), ran[1, :, 1]))))
    return out


def boxes(facing):
    return {n: [(spacing.turned(np.asarray(o.start), facing), spacing.turned(np.asarray(o.end), facing), o.box.radius) for o in some]
            for n, some in spacing.frames_out(ics.fighter(u.FOX), u.UP_AIR)}


class Chase:
    """One character, with everything Fox can do."""

    def __init__(self, kind, every):
        self.kind, (lets_go, _, free) = kind, u.timing(kind)
        self.waits, self.sides = free - lets_go, []
        poses = range(self.waits + u.POSED, self.waits + u.POSED + SPAN)
        for facing in (1, -1):
            mine = [way for way in every if (way[0] >= 0) == (facing > 0)]
            hits = u.touches(kind, boxes(facing), poses)
            table = np.array([[hits[pose, frame] for frame in u.UP_AIR_OUT] for pose in poses])
            # Whether anything from one place across to another hits: running totals across.
            self.sides.append((mine, np.array([way[3] for way in mine]), np.array([way[4] for way in mine]),
                               np.concatenate((np.zeros_like(table[:, :, :1], int), table.cumsum(2)), 2)))

    def fastest(self, percent, turn):
        """(the frame it hits on, from 1, and how: dash, full hop, double jump), or None. They're on the floor from `lands`."""
        flight = u.flight(self.kind, percent, turn, self.waits + SPAN + 2)
        floor = u.lands(self.kind, flight)
        last = SPAN if floor is None else min(SPAN, floor - self.waits)
        step_x, step_y = u.REACH_X[1] - u.REACH_X[0], u.REACH_Y[1] - u.REACH_Y[0]
        for n in range(u.SQUAT + u.UP_AIR_OUT[0] - 1, last):
            x, y = flight[self.waits + n]
            found = None
            for mine, first, paths, totals in self.sides:
                rows = np.round((y - paths[:, 2, n] - u.REACH_Y[0]) / step_y).astype(int)
                low = np.clip(np.round((x - paths[:, 1, n] - u.REACH_X[0]) / step_x).astype(int), 0, len(u.REACH_X))
                high = np.clip(np.round((x - paths[:, 0, n] - u.REACH_X[0]) / step_x).astype(int) + 1, 0, len(u.REACH_X))
                fits = (rows >= 0) & (rows < len(u.REACH_Y)) & (low < high)
                rows = np.where(fits, rows, 0)
                for which, frame in enumerate(u.UP_AIR_OUT):
                    good = fits & (n - frame + 1 >= first)
                    if not good.any():
                        continue
                    total = totals[n, which]
                    for i in np.nonzero(good & (total[high, rows] > total[np.minimum(low, high), rows]))[0]:
                        dash, full, double = mine[i][:3]
                        # The simplest of the ones that tie: no dash, then no double jump, then a full hop.
                        plain = abs(dash), double or 0, not full
                        if found is None or plain < found[0]:
                            found = plain, (n + 1, dash, full, double)
            if found:
                return found[1]
        return None


def measure(job):
    kind, percents, turns, every = job
    chase = Chase(kind, every)
    return kind, {turn: [chase.fastest(percent, turn) for percent in percents] for turn in turns}


def everyone(percents):
    with ProcessPoolExecutor(max(1, min(20, (os.cpu_count() or 2) - 4))) as pool:
        every = ways(pool)
        return dict(pool.map(measure, [(kind, percents, TURNS, every) for kind in u.KINDS]))


def says(found):
    """How, in words."""
    if not found:
        return ''
    _, dash, full, double = found
    return (f'dash {"ahead" if dash > 0 else "back"} {abs(dash)}f, ' if dash else '') + ('full hop' if full else 'short hop') + \
        (f', double jump on {double}' if double else '')


COLUMNS = (('Character', 18), ('Percent', 9), ('Launch turned (18 is full DI, + is the way Fox faces)', 22), ('Frames to punish', 11),
           ('Fastest up air', 10), ('In time?', 12), ('How', 48))


def write(found, percents):
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    book, data = openpyxl.Workbook(), []
    sheet = book.active
    sheet.title = 'Fastest up air'
    sheet.append([name for name, _ in COLUMNS])
    for kind, some in found.items():
        windows = {turn: [u.window(kind, percent, turn)[0] for percent in percents] for turn in TURNS}
        data.append({'character': u.NAMES[kind], 'kind': kind, 'by_turn': {str(turn): {
            'window': windows[turn], 'fastest': [f[0] if f else None for f in some[turn]], 'how': [f[1:] if f else None for f in some[turn]]}
            for turn in TURNS}})
        for i, percent in enumerate(percents):
            for turn in TURNS:
                got, window = some[turn][i], windows[turn][i]
                late = got and got[0] - window
                told = "Can't hit" if not got else 'Yes' if late <= 0 else f'{late} late'
                sheet.append([u.NAMES[kind], percent, turn, window, got and got[0], told, says(got)])
                sheet.cell(sheet.max_row, 6).fill = PatternFill('solid', fgColor={'Yes': 'C6EFCE', "Can't hit": 'FFC7CE'}.get(told, 'FFEB9C'))
    for i, (_, width) in enumerate(COLUMNS, 1):
        sheet.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
        sheet.cell(1, i).font, sheet.cell(1, i).alignment = Font(bold=True), Alignment(wrap_text=True)
    sheet.freeze_panes, sheet.auto_filter.ref = 'D2', sheet.dimensions
    book.save(u.NOTES / 'fastest-up-air.xlsx')
    about = ('Made by scripts/uthrow_fastest_uair.py --write. notes/FOX-UPTHROW-FASTEST-UP-AIR.md says what it means. by_turn is how many '
             'degrees DI turned the launch, + the way Fox faces. Frames count from 1 on the first one Fox can act; null never hits. how is '
             '[frames of dash (- is back), full hop, the frame in the air of the double jump].')
    with open(u.NOTES / 'fastest-up-air.json', 'w', encoding='utf-8', newline='\n') as file:
        file.write('{"about": ' + json.dumps(about) + ',\n"percents": ' + json.dumps(list(percents)) + ',\n"rows": [\n' +
                   ',\n'.join(json.dumps(d) for d in data) + '\n]}\n')


def main():
    percents = range(0, 201, 5 if sys.argv[1:] == ['--write'] else 10)
    found = everyone(percents)
    if sys.argv[1:] == ['--write']:
        write(found, percents)
    for kind, some in found.items():
        print(u.NAMES[kind])
        for turn in (-18, -9, 0, 9, 18):
            print(f'  {turn:4}', ' '.join(f'{p}:{f[0] if f else "-"}' for p, f in zip(percents, some[turn]) if p % 20 == 0))


if __name__ == '__main__':
    main()
