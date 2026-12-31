"""The fastest up air Fox can land after an up throw, on everyone, by percent and DI, for the event's Best and Jump OSDs.

notes/FOX-UPTHROW-FASTEST-UP-AIR.md says what it shows. It's scripts/uthrow_followups.py's throw, flight
and hitboxes, with more of what Fox can do to get there: a dash ahead, or a turnaround and a dash back, for any number of frames, or none, then a short
hop or a full hop, and a double jump on any frame after or none. The stick's held full left, full right or neutral from the
frame after the jump on, and anywhere between the farthest those get counts as reachable.

Frames count from 1 on Fox's first free one. Launches are by how far the DI turned them, in degrees: positive is the way
Fox faces. No stage: the floor's flat and endless, and nothing's in the way.

Run from the repository root, with melee.iso there (about a minute either way):
    python scripts/uthrow_fastest_uair.py            what it finds, without writing anything
    python scripts/uthrow_fastest_uair.py --write    src/uthrow_best.h at every percent and degree, and notes/fox-uthrow/'s
                                                     fastest-up-air spreadsheet and data file at every 5% and 3 degrees
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
import sys

import uthrow_followups as u  # Sets up the paths, so it's first.
import numpy as np
import crouch_cancel_spacing as spacing
import ic_handoffs as ics
import move_sim as sim
import recovery_sim as game

JUMP, OTHER_JUMP = 0x400, 0x800
KNEE_BEND, DOUBLE_JUMPS, GROUNDED = 24, (27, 28), (14, 42, 43)
NOWHERE = 0., -999.  # He's landed.
TURNS = range(-18, 19)
MOST = 200  # The highest percent.
SHOWN_TURNS, SHOWN_PERCENTS = range(-18, 19, 3), range(0, MOST + 1, 5)  # The spreadsheet's.
# Frames before the jump, and frames in the air the double jump's on. Ahead they're all dash. Back, the first turns around.
LEADS, DOUBLES = range(-13, 13), range(1, 25)
HEADER = u.HEADER.with_name('uthrow_best.h')
SPAN = u.LONGEST
STICKS = -127, 0, 127


def path(job):
    """[(x, y)] by frame, up to where he lands. `lead` is negative for the other way."""
    lead, full, double, stick = job
    fox, out = u.fox(), []
    fox.stand()
    for n in range(SPAN):
        if n:
            fox.animate()
        since = n - abs(lead)
        held = 0
        if 0 <= since < (u.SQUAT if full else 1):
            held = JUMP
        elif double and since == u.SQUAT + double - 1:
            held = OTHER_JUMP
        if n == 0 and lead:
            fox.uc.mem_write(sim.FIGHTER + 0x670, bytes(1))  # The stick was just pushed.
        # The dash is held through the press: turning the stick around right on it is a dash dance, and no jump.
        fox.press(held, stick if since > 0 or not lead else 127 if lead > 0 else -127, 0)
        fox.call(game.INPUT, sim.GOBJ)
        fox.move()
        if since >= u.SQUAT and fox.state in GROUNDED:
            return out + [NOWHERE] * (SPAN - n)
        if 0 <= since < u.SQUAT and fox.state != KNEE_BEND or double and since == u.SQUAT + double - 1 and fox.state not in DOUBLE_JUMPS:
            raise SystemExit(f'No jump on frame {n + 1} of {job}')
        out.append((fox.get(game.POS), fox.get(game.POS + 4)))
    return out


def ways(pool):
    """[(lead, full hop, double jump, the first frame an up air can be pressed on, (least x, most x, y) by frame)], simplest
    first: the least lead, then no double jump or the earliest, then a full hop."""
    kinds = [(lead, full, double) for lead in LEADS for full in (True, False) for double in (None, *DOUBLES)]
    kinds.sort(key=lambda way: (abs(way[0]), way[2] or 0, not way[1], way[0] < 0))
    jobs = [(*kind, stick) for kind in kinds for stick in STICKS]
    paths = dict(zip(jobs, pool.map(path, jobs, chunksize=32)))
    out = []
    for lead, full, double in kinds:
        ran = np.array([paths[lead, full, double, stick] for stick in STICKS])
        off = abs(lead) + u.SQUAT  # His first frame in the air, from 0.
        out.append((lead, full, double, off if double is None else off + double, np.stack((ran[..., 0].min(0), ran[..., 0].max(0), ran[1, :, 1]))))
    return out


def boxes(facing):
    return {n: [(spacing.turned(np.asarray(o.start), facing), spacing.turned(np.asarray(o.end), facing), o.box.radius) for o in some]
            for n, some in spacing.frames_out(ics.fighter(u.FOX), u.UP_AIR)}


class Chase:
    """One character, with everything Fox can do."""

    def __init__(self, kind, every):
        self.kind, self.every, (lets_go, _, free) = kind, every, u.timing(kind)
        self.waits, self.sides = free - lets_go, []
        poses = range(self.waits + u.POSED, self.waits + u.POSED + SPAN)
        for facing in (1, -1):
            mine = np.array([i for i, way in enumerate(every) if (way[0] >= 0) == (facing > 0)])
            hits = u.touches(kind, boxes(facing), poses)
            table = np.array([[hits[pose, frame] for frame in u.UP_AIR_OUT] for pose in poses])
            # Whether anything from one place across to another hits: running totals across.
            self.sides.append((mine, np.array([every[i][3] for i in mine]), np.array([every[i][4] for i in mine]),
                               np.concatenate((np.zeros_like(table[:, :, :1], int), table.cumsum(2)), 2)))

    def fastest(self, percents, turn):
        """For each percent, (the frame it hits on, from 1, and how: lead, full hop, double jump, and the most lead that's
        still as fast), the simplest way there is, or None. They're on the floor from `lands`."""
        flights, last = [], []
        for percent in percents:
            flight = u.flight(self.kind, percent, turn, self.waits + SPAN + 2)
            floor = u.lands(self.kind, flight)
            flights.append(flight[self.waits:self.waits + SPAN])
            last.append(SPAN if floor is None else min(SPAN, floor - self.waits))
        flights, last, out = np.array(flights), np.array(last), [None] * len(last)
        left, none, leads = np.arange(len(last)), len(self.every), np.array([abs(way[0]) for way in self.every])
        step_x, step_y = u.REACH_X[1] - u.REACH_X[0], u.REACH_Y[1] - u.REACH_Y[0]
        for n in range(u.SQUAT + u.UP_AIR_OUT[0] - 1, SPAN):
            left = left[last[left] > n]
            if not len(left):
                break
            x, y, best = flights[left, n, 0][:, None], flights[left, n, 1][:, None], np.full(len(left), none)
            most = np.zeros(len(left), int)
            for mine, first, paths, totals in self.sides:
                can = np.nonzero(first <= n - u.UP_AIR_OUT[0] + 1)[0]
                if not len(can):
                    continue
                rows = np.round((y - paths[can, 2, n] - u.REACH_Y[0]) / step_y).astype(int)
                low = np.clip(np.round((x - paths[can, 1, n] - u.REACH_X[0]) / step_x).astype(int), 0, len(u.REACH_X))
                high = np.clip(np.round((x - paths[can, 0, n] - u.REACH_X[0]) / step_x).astype(int) + 1, 0, len(u.REACH_X))
                fits = (rows >= 0) & (rows < len(u.REACH_Y)) & (low < high)
                at, way = np.nonzero(fits)
                rows, low, high = rows[at, way], low[at, way], high[at, way]
                hit = np.zeros(len(at), bool)
                for which, frame in enumerate(u.UP_AIR_OUT):
                    total = totals[n, which]
                    hit |= (n - frame + 1 >= first[can][way]) & (total[high, rows] > total[low, rows])
                np.minimum.at(best, at[hit], mine[can][way[hit]])  # They're in order, simplest first.
                np.maximum.at(most, at[hit], leads[mine[can][way[hit]]])
            for i in np.nonzero(best < none)[0]:
                out[left[i]] = (n + 1, *self.every[best[i]][:3], int(most[i]))
            left = left[best == none]
        return out


def measure(job):
    kind, every = job
    chase = Chase(kind, every)
    return kind, {turn: chase.fastest(range(MOST + 1), turn) for turn in TURNS}


def everyone():
    with ProcessPoolExecutor(max(1, min(26, (os.cpu_count() or 2) - 4))) as pool:
        every = ways(pool)
        return dict(pool.map(measure, [(kind, every) for kind in u.KINDS]))


def says(found):
    """How, in words."""
    if not found:
        return ''
    _, lead, full, double, _ = found
    before = f'dash ahead {lead}f, ' if lead > 0 else 'turn around, ' if lead == -1 else f'dash back {-lead - 1}f, ' if lead else ''
    return before + ('full hop' if full else 'short hop') + (f', double jump on {double}' if double else '')


def runs(found):
    """[(the first percent, the fastest up air's frame, the first and last ones to jump on for it)] for as long as they stay the
    same. 0 is none. When frame 1 works it's the only one: there's nothing to do before it, so any later is late."""
    out = []
    for percent, best in enumerate(found):
        now = (best[0], abs(best[1]) + 1, best[4] + 1 if best[1] else 1) if best else (0, 0, 0)
        if not out or out[-1][1:] != now:
            out.append((percent, *now))
    return out


def header(found):
    """One long list of runs, and where each character's and degree's starts in it."""
    entries, starts = [], {}
    for kind in range(max(u.KINDS) + 1):
        starts[kind] = []
        for turn in TURNS:
            starts[kind].append(len(entries))
            if kind in found:
                entries += runs(found[kind][turn])
    lines = ['#ifndef TM_UTHROW_BEST_H', '#define TM_UTHROW_BEST_H',
             "/* The fastest up air there is after Fox's up throw, by the CPU's internal kind, how many degrees DI turned",
             ' * the launch (from -18, + is the way Fox faces) and its percent (notes/FOX-UPTHROW-FASTEST-UP-AIR.md).',
             " * Made by scripts/uthrow_fastest_uair.py --write. Don't edit it. */",
             'typedef struct UThrowBest {', '    u8 percent;   // From this one to the next run\'s, or to the last there is.',
             "    u8 hit;       // The frame it hits on, from 1 on his first free one, or 0 if none can.",
             "    u8 jump;      // The first one to jump on for it, times 16, and the last.", '} UThrowBest;',
             f'#define UTHROW_BEST_TURN {TURNS[-1]}', f'#define UTHROW_BEST_PERCENT {MOST}',
             f'static const u16 UThrow_BestStarts[{len(starts)} * {len(TURNS)} + 1] = {{']
    lines += [f'    {", ".join(map(str, row))}, // {u.NAMES[kind]}' for kind, row in starts.items()]
    lines += [f'    {len(entries)}', '};', 'static const UThrowBest UThrow_Bests[] = {']
    words = ['{%d,%d,%d}' % (percent, hit, jump << 4 | last) for percent, hit, jump, last in entries]
    lines += ['    ' + ','.join(words[i:i + 14]) + ',' for i in range(0, len(words), 14)]
    return '\n'.join([*lines, '};', '#endif', ''])


COLUMNS = (('Character', 18), ('Percent', 9), ('Launch turned (18 is full DI, + is the way Fox faces)', 22), ('Frames to punish', 11),
           ('Fastest up air', 10), ('In time?', 12), ('How', 48))


def write(found):
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    with open(HEADER, 'w', encoding='utf-8', newline='\n') as file:
        file.write(header(found))
    percents, book, data = SHOWN_PERCENTS, openpyxl.Workbook(), []
    sheet = book.active
    sheet.title = 'Fastest up air'
    sheet.append([name for name, _ in COLUMNS])
    for kind, all_of_them in found.items():
        some = {turn: [all_of_them[turn][percent] for percent in percents] for turn in SHOWN_TURNS}
        windows = {turn: [u.window(kind, percent, turn)[0] for percent in percents] for turn in SHOWN_TURNS}
        data.append({'character': u.NAMES[kind], 'kind': kind, 'by_turn': {str(turn): {
            'window': windows[turn], 'fastest': [f[0] if f else None for f in some[turn]], 'how': [f[1:4] if f else None for f in some[turn]]}
            for turn in SHOWN_TURNS}})
        for i, percent in enumerate(percents):
            for turn in SHOWN_TURNS:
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
             '[frames before the jump, full hop, the frame in the air of the double jump]. Before the jump is all dash if it\'s ahead, and - '
             'is back, with the first of them turning around.')
    with open(u.NOTES / 'fastest-up-air.json', 'w', encoding='utf-8', newline='\n') as file:
        file.write('{"about": ' + json.dumps(about) + ',\n"percents": ' + json.dumps(list(percents)) + ',\n"rows": [\n' +
                   ',\n'.join(json.dumps(d) for d in data) + '\n]}\n')


def main():
    found = everyone()
    if sys.argv[1:] == ['--write']:
        write(found)
    for kind, some in found.items():
        print(u.NAMES[kind])
        for turn in (-18, -9, 0, 9, 18):
            print(f'  {turn:4}', ' '.join(f'{p}:{some[turn][p][0] if some[turn][p] else "-"}' for p in range(0, MOST + 1, 20)))


if __name__ == '__main__':
    main()
