"""The fastest up air Fox can land after an up throw, on everyone, by percent and DI, for the event's OSDs, and the buttons
for it, for its Show Best Uair.

notes/FOX-UPTHROW-FASTEST-UP-AIR.md says what it shows. It's scripts/uthrow_followups.py's throw, flight
and hitboxes, with more of what Fox can do to get there: a dash ahead, or a turnaround and a dash back, for any number of frames, or none, then a short
hop or a full hop, and a double jump on any frame after or none. The stick's held full left, full right or neutral from the
frame after the jump on, and anywhere between the farthest those get counts as reachable.

Frames count from 1 on Fox's first free one. Launches are by how far the DI turned them, in degrees: positive is the way
Fox faces. No stage: the floor's flat and endless, and nothing's in the way.

For the event to play one, it steers Fox to where he should be on the frame it hits. Whichever double jump, hop and up air
hit on that frame will do, so it's the ones that work for the most percents in a row.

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
ACROSS = np.arange(-12., 12.1, 1.)
INSIDE = .15  # How far in a hit has to be: by any less, the game's own numbers can miss it.
SWINGING = {16: (21, 23)}  # Mewtwo's tail swings by itself, so where it'll be isn't known.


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


def touches(kind, facing, poses):
    return u.touches(kind, boxes(facing), poses, ACROSS, INSIDE, SWINGING.get(kind, ()))


def reach(x, least, most):
    """The first and last of ACROSS they can be at, from Fox anywhere from `least` to `most`: the ones he's sure to get to, or
    the nearest if there's none between."""
    step = ACROSS[1] - ACROSS[0]
    low, high = (x - most - ACROSS[0]) / step, (x - least - ACROSS[0]) / step
    first, last = np.ceil(low), np.floor(high)
    none = first > last
    return np.where(none, np.round(low), first).astype(int), np.where(none, np.round(high), last).astype(int)


class Chase:
    """One character, with everything Fox can do."""

    def __init__(self, kind, every):
        self.kind, self.every, (lets_go, _, free) = kind, every, u.timing(kind)
        self.waits, self.sides, self.alone = free - lets_go, [], np.array([way[2] is None for way in every])
        poses = range(self.waits + u.POSED, self.waits + u.POSED + SPAN)
        for facing in (1, -1):
            mine = np.array([i for i, way in enumerate(every) if (way[0] >= 0) == (facing > 0)])
            hits = touches(kind, facing, poses)
            table = np.array([[hits[pose, frame] for frame in u.UP_AIR_OUT] for pose in poses])
            # Whether anything from one place across to another hits: running totals across.
            self.sides.append((mine, np.array([every[i][3] for i in mine]), np.array([every[i][4] for i in mine]),
                               np.concatenate((np.zeros_like(table[:, :, :1], int), table.cumsum(2)), 2)))

    def fastest(self, percents, turn):
        """For each percent, (the frame it hits on, from 1, and how: lead, full hop, double jump, and the most lead that's
        still as fast, then the first and last frames to press the up air on for it), the simplest way there is, or None.
        They're on the floor from `lands`."""
        flights, last = [], []
        for percent in percents:
            flight = u.flight(self.kind, percent, turn, self.waits + SPAN + 2)
            floor = u.lands(self.kind, flight)
            flights.append(flight[self.waits:self.waits + SPAN])
            last.append(SPAN if floor is None else min(SPAN, floor - self.waits))
        flights, last, out = np.array(flights), np.array(last), [None] * len(last)
        left, none, leads = np.arange(len(last)), len(self.every), np.array([abs(way[0]) for way in self.every])
        step_y = u.REACH_Y[1] - u.REACH_Y[0]
        for n in range(u.SQUAT + u.UP_AIR_OUT[0] - 1, SPAN):
            left = left[last[left] > n]
            if not len(left):
                break
            x, y, best = flights[left, n, 0][:, None], flights[left, n, 1][:, None], np.full(len(left), none)
            most, soonest, latest = np.zeros(len(left), int), np.full(len(left), SPAN), np.zeros(len(left), int)
            for mine, first, paths, totals in self.sides:
                can = np.nonzero(first <= n - u.UP_AIR_OUT[0] + 1)[0]
                if not len(can):
                    continue
                off, rows = first[can], np.round((y - paths[can, 2, n] - u.REACH_Y[0]) / step_y).astype(int)
                sunk = np.round((y - paths[can, 2, n] + u.sinks(n - off + 1) - u.REACH_Y[0]) / step_y).astype(int).clip(max=len(u.REACH_Y) - 1)
                low, high = reach(x, paths[can, 0, n], paths[can, 1, n])
                low, high = np.clip(low, 0, len(ACROSS)), np.clip(high + 1, 0, len(ACROSS))
                fits = (rows >= 0) & (rows < len(u.REACH_Y)) & (low < high)
                at, way = np.nonzero(fits)
                rows, sunk, low, high = rows[at, way], sunk[at, way], low[at, way], high[at, way]
                off, alone = off[way], self.alone[mine[can][way]]
                hit = np.zeros(len(at), bool)
                for which, frame in enumerate(u.UP_AIR_OUT):
                    total = totals[n, which]
                    row = np.where(alone & (n - frame + 1 == off), sunk, rows)
                    now = (n - frame + 1 >= off) & (total[high, row] > total[low, row])
                    np.minimum.at(soonest, at[now], n - frame + 2)
                    np.maximum.at(latest, at[now], n - frame + 2)
                    hit |= now
                np.minimum.at(best, at[hit], mine[can][way[hit]])  # They're in order, simplest first.
                np.maximum.at(most, at[hit], leads[mine[can][way[hit]]])
            for i in np.nonzero(best < none)[0]:
                out[left[i]] = (n + 1, *self.every[best[i]][:3], int(most[i]), int(soonest[i]), int(latest[i]))
            left = left[best == none]
        return out


    def plays(self, where, best, paths):
        """[full hop, double jump, where they are across from Fox, up air's frame] that hit on `best`'s frame with its jump, if
        he can get there, with room on both sides if any have it. `paths` are its lead's."""
        n, side = best[0] - 1, self.sides[best[1] < 0]
        first = abs(best[1]) + u.SQUAT + np.array([0, *DOUBLES])[None, :, None]
        over = where[1] - paths[..., 2, n]
        rows, sunk = (np.round((o - u.REACH_Y[0]) / (u.REACH_Y[1] - u.REACH_Y[0])).astype(int) for o in (over, over + u.sinks(n - first[0, 0] + 1)))
        low, high = (end[..., None] for end in reach(where[0], paths[..., 0, n], paths[..., 1, n]))
        up = (rows >= 0) & (rows < len(u.REACH_Y))
        rows, sunk, across = np.where(up, rows, 0), np.where(up, sunk.clip(max=len(u.REACH_Y) - 1), 0), np.arange(len(ACROSS))
        sunk[:, 1:] = rows[:, 1:]  # Only without a double jump.
        there = up[..., None] & (across >= low) & (across <= high)
        out = np.zeros((2, *there.shape, len(u.UP_AIR_OUT)), bool)
        for which, frame in enumerate(u.UP_AIR_OUT):
            works = np.moveaxis((np.diff(side[3][n, which], axis=0) > 0)[:, sunk if n - frame + 1 == first[0, 0] else rows], 0, -1)
            out[0, ..., which] = works & there & (n - frame + 1 >= first)
            out[1, ..., 1:-1, which] = out[0, ..., 1:-1, which] & works[..., :-2] & works[..., 2:]
        return out[int(out[1].any())]


def measure(job):
    kind, every = job
    chase = Chase(kind, every)
    return kind, {turn: chase.fastest(range(MOST + 1), turn) for turn in TURNS}


def simplest(works, best):
    """(full hop, double jump, the up air's frame, where they are across from Fox): no double jump if there needn't be, then
    the last up air there is and a full hop, in the middle of where it works."""
    options = [tuple(map(int, option)) for option in np.argwhere(works)]
    hop, double, _, which = min(options, key=lambda o: (o[1] > 0, o[3], o[0], o[1]))
    across = [o[2] for o in options if (o[0], o[1], o[3]) == (hop, double, which)]
    return not hop, double, best[0] - u.UP_AIR_OUT[which] + 1, int(ACROSS[across[len(across) // 2]])


def played(job):
    """{turn: [simplest() by percent, or None]}: the same one for as many percents in a row as it works for."""
    kind, every, found = job
    chase, out, paths = Chase(kind, every), {}, {lead: np.zeros((2, len(DOUBLES) + 1, 3, SPAN)) for lead in LEADS}
    for lead, full, double, _, way in every:
        paths[lead][int(not full), double or 0] = way
    for turn in TURNS:
        out[turn], run, works = [None] * (MOST + 1), [], None
        for percent, best in enumerate((*found[turn], None)):
            can = None
            if best:
                can = chase.plays(u.flight(kind, percent, turn, chase.waits + best[0])[-1], best, paths[best[1]])
                can = can if can.any() else None
            both = works & can if run and can is not None and found[turn][run[-1]] == best else None
            if both is not None and both.any():
                works = both
                run.append(percent)
                continue
            for one in run:
                out[turn][one] = simplest(works, found[turn][one])
            run, works = ([percent], can) if can is not None else ([], None)
    return kind, out


def everyone():
    """({kind: {turn: fastest()'s by percent}}, {kind: {turn: played()'s}})"""
    with ProcessPoolExecutor(max(1, min(26, (os.cpu_count() or 2) - 4))) as pool:
        every = ways(pool)
        found = dict(pool.map(measure, [(kind, every) for kind in u.KINDS]))
        return found, dict(pool.map(played, [(kind, every, found[kind]) for kind in u.KINDS]))


def says(found):
    """How, in words."""
    if not found:
        return ''
    lead, full, double = found[1:4]
    before = f'dash ahead {lead}f, ' if lead > 0 else 'turn around, ' if lead == -1 else f'dash back {-lead - 1}f, ' if lead else ''
    return before + ('full hop' if full else 'short hop') + (f', double jump on {double}' if double else '')


def way_of(best, play):
    """What the event has of one: (the first and last frames to jump on for it, the first and last to press the up air on, the
    double jump's or 0, whether it's a full hop, whether it turns around, its up air's press and where they are across from him
    when it hits). Presses are how many frames before the latest one there could be, so they stay the same as the hit moves.
    When jumping on frame 1 works it's the only one: there's nothing to do before it, so any later is late."""
    hit, lead, _, _, most, soonest, latest = best
    full, double, press, across = play
    after = hit - u.UP_AIR_OUT[0] + 1
    return (abs(lead) + 1, most + 1 if lead else 1, after - soonest, after - latest, double, int(full), int(lead < 0), after - press,
            list(ACROSS).index(across))


def runs(found, plays):
    """[(the first percent, the fastest up air's frame, way_of())] for as long as they stay the same. 0 is none."""
    out = []
    for percent, (best, play) in enumerate(zip(found, plays)):
        now = (best[0], way_of(best, play)) if best else (0, (0,) * 9)
        if not out or out[-1][1:] != now:
            out.append((percent, *now))
    return out


def header(found, plays):
    """One long list of runs, where each character's and degree's starts in it, and the ways they use."""
    entries, starts, ways = [], {}, {}
    for kind in range(max(u.KINDS) + 1):
        starts[kind] = []
        for turn in TURNS:
            starts[kind].append(len(entries))
            if kind in found:
                entries += [(percent, hit, ways.setdefault(way, len(ways))) for percent, hit, way in runs(found[kind][turn], plays[kind][turn])]
    assert len(ways) < 65536
    lines = ['#ifndef TM_UTHROW_BEST_H', '#define TM_UTHROW_BEST_H',
             "/* The fastest up air there is after Fox's up throw, by the CPU's internal kind, how many degrees DI turned",
             ' * the launch (from -18, + is the way Fox faces) and its percent (notes/FOX-UPTHROW-FASTEST-UP-AIR.md).',
             ' * Frames count from 1 on his first free one.',
             " * Made by scripts/uthrow_fastest_uair.py --write. Don't edit it. */",
             'typedef struct UThrowBest {', "    u8 percent; // From this one to the next run's, or to the last there is.",
             '    u8 hit;     // The frame it hits on, or 0 if none can.', '    u16 way;    // Its place in UThrow_Ways.', '} UThrowBest;',
             '/* The up air\'s presses are how many frames before the latest there could be, UTHROW_LAST_PRESS. */',
             'typedef struct UThrowWay {',
             '    u32 jump : 4, jump_last : 4;   // The first frame to jump on for it, and the last.',
             "    u32 start : 3, start_last : 3; // The up air's.",
             "    u32 double_jump : 5;           // How to do it: the double jump's frame in the air, or 0,",
             "    u32 full : 1, back : 1;        // a full hop, and turning around first. It dashes the frames before the jump,",
             "    u32 press : 3;                 // then the up air's.",
             '    u32 across : 5;                // Where it is from him as it hits, + the way he faced, in UTHROW_ACROSS.',
             '} UThrowWay;', f'#define UTHROW_LAST_PRESS(hit) ((hit) - {u.UP_AIR_OUT[0] - 1})',
             f'#define UTHROW_ACROSS(across) ((int)(across) - {-ACROSS[0]:.0f})',
             f'#define UTHROW_BEST_TURN {TURNS[-1]}', f'#define UTHROW_BEST_PERCENT {MOST}',
             f'static const u32 UThrow_BestStarts[{len(starts)} * {len(TURNS)} + 1] = {{']
    lines += [f'    {", ".join(map(str, row))}, // {u.NAMES[kind]}' for kind, row in starts.items()]
    lines += [f'    {len(entries)}', '};', 'static const UThrowWay UThrow_Ways[] = {']
    words = ['{%s}' % ','.join(map(str, way)) for way in ways]
    lines += ['    ' + ','.join(words[i:i + 7]) + ',' for i in range(0, len(words), 7)]
    lines += ['};', 'static const UThrowBest UThrow_Bests[] = {']
    words = ['{%d,%d,%d}' % entry for entry in entries]
    lines += ['    ' + ','.join(words[i:i + 12]) + ',' for i in range(0, len(words), 12)]
    return '\n'.join([*lines, '};', '#endif', ''])


COLUMNS = (('Character', 18), ('Percent', 9), ('Launch turned (18 is full DI, + is the way Fox faces)', 22), ('Frames to punish', 11),
           ('Fastest up air', 10), ('In time?', 12), ('How', 48))


def write(found, plays):
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    with open(HEADER, 'w', encoding='utf-8', newline='\n') as file:
        file.write(header(found, plays))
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
    found, plays = everyone()
    if sys.argv[1:] == ['--write']:
        write(found, plays)
    without = [(u.NAMES[kind], turn, percent) for kind, some in found.items() for turn, bests in some.items()
               for percent, best in enumerate(bests) if best and not plays[kind][turn][percent]]
    print(len(without), 'of', sum(best is not None for some in found.values() for bests in some.values() for best in bests),
          "can't be played:", without[:40])
    for kind, some in found.items():
        print(u.NAMES[kind])
        for turn in (-18, -9, 0, 9, 18):
            print(f'  {turn:4}', ' '.join(f'{p}:{some[turn][p][0] if some[turn][p] else "-"}' for p in range(0, MOST + 1, 20)))


if __name__ == '__main__':
    main()
