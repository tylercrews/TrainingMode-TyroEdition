"""What Fox can do after an up throw, on everyone at every percent: Fox Up Throw Followups' numbers.

Everything comes from the ISO, with the game's rules (the Melee decomp's names), and `REPLAYS` checks them against real
matches:

- The throw's script lets go on its frame 8, and is 39 long. It plays at 100 / your weight (ftCo_800DD4B0), so a heavy
  character holds Fox in it longer.
- It's 2%, angle 90, growth 110 and base 75, worked out with every weight as 100, so everyone takes the same knockback. The
  hitstun is .4 of that. The three lasers after it only do damage.
- DI turns the launch up to 18 degrees on the frame it lets go (ftCo_8008E5A4). There's no hitlag, so there's no SDI.
- Fox is player 1 in the event, so he lets go before the CPU's own animation runs, and that frame already counts down one
  frame of its hitstun.

Frames count from Fox's first free one, on 0, which is the frame a jump or a grab can be pressed. The event says them from 1.
The window is every frame from there on that a hit would still be true on: up to when they can act, or touch the floor.

The followup that decides the End Percent is a full hop, a double jump and an up air, with the double jump and the up air on
whichever frames work best. Fox's jumps are the game's own code (scripts/special_flight.py), with the stick anywhere from
full left to full right, and his up air's hitboxes are posed against the victim's body.

Run from the repository root, with melee.iso there (it takes about a minute):
    python scripts/uthrow_followups.py            the table
    python scripts/uthrow_followups.py --write    src/uthrow_data.h, and notes/fox-uthrow/'s spreadsheet and data file
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
import math
import os
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import ic_handoffs as ics  # noqa: E402  Sets up the paths, so it's first.
import jab_resets as j  # noqa: E402
import numpy as np  # noqa: E402
import crouch_cancel as cc  # noqa: E402
import crouch_cancel_spacing as spacing  # noqa: E402
import fighter_ecb_pose as ecb  # noqa: E402
import recovery_sim as game  # noqa: E402
import move_sim as sim  # noqa: E402
import thunders_combo as combo  # noqa: E402

FOX, NAMES, KINDS = 1, ics.NAMES, ics.KINDS
THROW = cc.Hit(2, 90, 110, 75, 0)
LETS_GO, LENGTH, ACT, AFTER = 8, 39, 'DamageFlyTop', 'DamageFall'
PERCENTS = range(0, 221)
UP_AIR = 71  # Its action.
SQUAT = 3
LONGEST = 48       # The most frames anyone's followed for, from Fox's first free one.
POSED = 2          # Their pose's frame at the end of the frame he lets go on.
LAST_DOUBLE = 36   # The latest the double jump's tried.
MOST_DI = 18.
UP_AIR_OUT = 8, 9, 11, 12, 13, 14
REACH_X = np.arange(-12., 12.1, 2.)  # How far they can be from Fox's feet for his up air to hit, and then some.
REACH_Y = np.arange(-12., 32.1, .25)
HEADER, NOTES = j.ROOT / 'src/uthrow_data.h', j.ROOT / 'notes/fox-uthrow'
# Real matches: {kind: (the frame it lets go on, Fox's first free one, how far ahead of him and up they are)}, both from the
# throw's first. The user's own replays have 6,742 of Fox's up throws, and these never vary.
REPLAYS = {2: (8, 40, .4, 8.5), 3: (9, 44, -.1, 8.9), 1: (5, 29, 0., 13.9), 24: (4, 23, 0., 16.1), 4: (5, 27, -.1, 17.3),
           5: (9, 45, -.1, 6.8), 6: (8, 40, -.3, 13.8), 17: (7, 38, 0., 16.5), 0: (7, 38, 0., 16.5), 18: (6, 33, -.5, 12.4),
           8: (7, 36, -.1, 17.3), 9: (7, 35, -.1, 12.9), 12: (6, 31, -.1, 16.5), 10: (7, 34, -.1, 17.4), 15: (4, 23, 0., 17.3),
           13: (8, 42, .4, 8.4), 14: (8, 42, 0., 16.7), 19: (7, 35, -.1, 12.9), 7: (7, 35, -.4, 14.1), 22: (6, 31, -.1, 14.0),
           20: (6, 33, -.3, 13.7), 21: (7, 38, 0., 16.5), 26: (6, 33, -.5, 12.4), 23: (4, 21, -.1, 17.8), 25: (8, 42, .4, 8.4)}


def tumbling(kind, frame):
    """(the animation, its frame) they're in. The tumble plays once, then falling out of it goes around."""
    length = ics.fighter(kind).frames(ACT)
    return (ACT, frame) if frame < length else (AFTER, (frame - length) % ics.fighter(kind).frames(AFTER))


def timing(kind):
    """(the frame of the throw it lets go on, the animation's frame then, Fox's first free one), stepped in floats."""
    rate = np.float32(1 / np.float32(np.float32(ics.attribute(ics.fighter(kind), ics.WEIGHT)) * np.float32(.01)))
    frame, count, lets_go = rate, 0, None  # The first frame steps it once as it starts.
    while frame < LENGTH:
        if lets_go is None and frame >= LETS_GO:
            lets_go = count, float(frame)
        frame, count = np.float32(frame + rate), count + 1
    return *lets_go, count


@lru_cache(None)
def held_at(kind):
    """How far ahead of Fox and up they are as he lets go: his TransN2 joint, between two of the animation's frames, and their
    own feet from their hips (x1A70). The game measures that one before the model has its scale."""
    fox, frame = ics.fighter(FOX), timing(kind)[1]
    before, after = (np.array(fox.world('ThrowHi', int(frame) + n)[ics.part(fox, ics.TRANSN2)])[:3, 3] for n in (0, 1))
    hold = before + (after - before) * (frame - int(frame))
    ahead, up = (v / ics.fighter(kind).scale for v in ics.feet_from_hips(kind))
    return float(hold[2] + ahead), float(max(hold[1] + up, 0.))


def stun(percent):
    return int(cc.knockback(spacing.COMMON, THROW, percent, 100) * spacing.HITSTUN)


def flight(kind, percent, turn=0., frames=LONGEST + 60):
    """[(x, y)] at the end of every frame from the one he lets go on. `turn` is the DI in degrees, positive to the right."""
    ft, common = ics.fighter(kind), spacing.COMMON
    speed = cc.knockback(common, THROW, percent, 100) * common.speed
    gravity, terminal = ics.attribute(ft, ics.GRAVITY), ics.attribute(ft, ics.TERMINAL)
    (x, y), fall, out, angle = held_at(kind), 0., [], math.radians(90 - turn)
    for _ in range(frames):
        fall, speed = max(fall - gravity, -terminal), max(speed - common.decay, 0.)
        x, y = x + speed * math.cos(angle), y + speed * math.sin(angle) + fall
        out.append((x, y))
    return out


@lru_cache(None)
def lows(kind):
    """How far the bottom of their collision box is over their feet at the end of each frame from the one he lets go on. The
    pose is a frame on by then, and the last one holds."""
    pose = ecb.Pose(spacing.open_iso(str(j.ROOT / 'melee.iso'))[0], spacing.jt.CAST[kind])
    action = pose.names[ACT]
    return [pose.ecb(action, min(n + POSED, pose.anim(action)[0]))[2] for n in range(LONGEST + 60)]


def lands(kind, path):
    """The frame from the one he lets go on that they're on the floor, or None."""
    return next((n for n, (_, y) in enumerate(path) if n and y < path[n - 1][1] and y + lows(kind)[n] <= 0), None)


def window(kind, percent, turn=0.):
    """(how many frames a followup is true for, whether it's the floor that ends it)."""
    lets_go, _, free = timing(kind)
    acts, floor = lets_go + stun(percent) - 1, lands(kind, flight(kind, percent, turn))
    ends = acts if floor is None else min(acts, lets_go + floor)
    return max(ends - free, 0), ends < acts


# Fox's jumps ----------------------------------------------------------------

def follow(climber, inputs, frames):
    """[(state, x, y)] at the end of every frame from the first press."""
    climber.stand()
    out = []
    for n in range(frames):
        if n:
            climber.animate()
        held, stick = inputs(n)
        climber.press(held, *stick)
        climber.call(game.INPUT, sim.GOBJ)
        climber.move()
        out.append((climber.state, climber.get(game.POS), climber.get(game.POS + 4)))
    return out


def jump(way):
    """[(x, y)] by frame for a full hop pressed on 0, double jumping on a frame (or None), with the stick held a way."""
    double, stick = way
    return [(x, y) for _, x, y in follow(fox(), lambda n: (combo.X if n < SQUAT or n == double else 0, (stick, 0)), LONGEST)]


@lru_cache(None)
def fox():
    return ics.Climber(FOX)


def sinks(frames):
    """How much lower he is some frames into a jump, from 1, if the up air came out on the first. An attack has gravity on it
    from its first frame, and a jump doesn't."""
    return float(ics.attribute(ics.fighter(FOX), ics.GRAVITY)) * frames


def jumps(pool):
    """{the double jump's frame, or None for a full hop alone: [(least x, most x, y)] by frame}"""
    sticks, doubles = (-127, 0, 127), (None, *range(SQUAT, LAST_DOUBLE))
    jobs = [(double, stick) for double in doubles for stick in sticks]
    paths = dict(zip(jobs, pool.map(jump, jobs, chunksize=4)))
    return {double: [(min(paths[double, s][n][0] for s in sticks), max(paths[double, s][n][0] for s in sticks), paths[double, 0][n][1])
                     for n in range(LONGEST)] for double in doubles}


# Hitting them ---------------------------------------------------------------

def up_air():
    """{its frame: [(start, end, radius)]} from Fox's feet."""
    return {n: [(spacing.turned(np.asarray(o.start), 1), spacing.turned(np.asarray(o.end), 1), o.box.radius) for o in some]
            for n, some in spacing.frames_out(ics.fighter(FOX), UP_AIR)}


def touches(kind, boxes, frames, across=REACH_X, inside=0., swinging=(), posed=None, facing=-1):
    """{(the pose's frame, the up air's): whether it hits by (how far ahead of Fox they are, how far up)}. The distances
    are worked out at every other height, and the ones between them are halfway. `inside` is how far in it has to be, and
    `swinging` the bones to leave out. `posed` is the animation and its frame, if it isn't the tumble, and
    `facing` the way they face."""
    ft, out = ics.fighter(kind), {}
    solid = [bone not in swinging for bone, *_ in ft.hurtboxes]
    shift = np.zeros((len(across), len(REACH_Y[::2]), 1, 3), np.float32)
    shift[..., 0], shift[..., 1] = across[:, None, None], REACH_Y[None, ::2, None]
    single = lambda v: np.asarray(v, np.float32)  # noqa: E731
    for frame in frames:
        a, b, r = (single(v)[solid] for v in j.capsules(ft, *(posed(frame) if posed else tumbling(kind, frame)), facing))
        for n, some in boxes.items():
            gap = np.min([(spacing.segment_gap(single(p), single(q), a + shift, b + shift) - r - radius).min(-1) for p, q, radius in some], 0)
            full = np.empty((len(across), len(REACH_Y)), np.float32)
            full[:, ::2], full[:, 1::2] = gap, (gap[:, 1:] + gap[:, :-1]) / 2
            out[frame, n] = full < -inside
    return out


def longest(kind):
    """The most frames a window can be. Nothing's looked for past it."""
    lets_go, _, free = timing(kind)
    return min(lets_go + stun(PERCENTS[-1]) - 1 - free, LONGEST)


def first_hit(kind, percent, turn, ways, hits):
    """The first frame one of these jumps' up airs can hit on, or None."""
    lets_go, _, free = timing(kind)
    path, (step_x, step_y) = flight(kind, percent, turn), (REACH_X[1] - REACH_X[0], REACH_Y[1] - REACH_Y[0])
    after, least, most, up = ways  # By jump: the last press before the up air's, then by frame too.
    for n in range(SQUAT + UP_AIR_OUT[0] - 1, longest(kind)):
        since = free - lets_go + n
        x, y = path[since]
        rows = np.round((y - up[:, n] - REACH_Y[0]) / step_y).astype(int)
        sunk = np.round((y - up[:, n] + sinks(n - SQUAT + 1) - REACH_Y[0]) / step_y).astype(int).clip(max=len(REACH_Y) - 1)  # Nothing reaches that high.
        for way in np.nonzero((rows >= 0) & (rows < len(REACH_Y)) & (n - UP_AIR_OUT[0] + 1 > after))[0]:
            low, high = (int(round((x - at[way, n] - REACH_X[0]) / step_x)) for at in (most, least))
            low, high = max(low, 0), min(high, len(REACH_X) - 1)
            if low <= high and any(hits[since + POSED, frame][low:high + 1, sunk[way] if n - frame + 1 == SQUAT else rows[way]].any()
                                   for frame in UP_AIR_OUT if n - frame + 1 > after[way]):
                return n
    return None


def packed(ways):
    paths = np.array([way for _, way in ways])
    return np.array([after for after, _ in ways]), *(paths[..., i] for i in range(3))


def measure(job):
    """One character's rows: for each percent, (the window, whether the floor ends it, the first frame a full hop up air hits
    on, and a full hop, double jump up air with no DI, and with the most DI each way)."""
    kind, ways = job
    lets_go, _, free = timing(kind)
    hits = touches(kind, up_air(), range(free - lets_go + POSED, free - lets_go + POSED + longest(kind)))
    single, double = (packed([(SQUAT - 1 if d is None else d, way) for d, way in ways.items() if (d is None) == alone]) for alone in (True, False))
    out = []
    for percent in PERCENTS:
        out.append((*window(kind, percent), first_hit(kind, percent, 0., single, hits),
                    *(first_hit(kind, percent, turn, double, hits) for turn in (0., -MOST_DI, MOST_DI)),
                    *(window(kind, percent, turn)[0] for turn in (-MOST_DI, MOST_DI))))
    return out


def works(row, which=3, least=0):
    return row[which] is not None and row[which] < row[least]


def cap(rows):
    """(the End Percent, whether it's ever true): the first percent past the last one where a full hop, double jump up air
    is true. On the six it never quite is, it's the first one past where that's the fewest frames late. None is past them all."""
    late = {percent: row[3] + 1 - row[0] for percent, row in zip(PERCENTS, rows) if row[3] is not None}
    least = max(min(late.values()), 0)
    last = max(percent for percent, frames in late.items() if frames <= least)
    return None if last == PERCENTS[-1] else last + 1, least


def everyone():
    with ProcessPoolExecutor(max(1, min(20, (os.cpu_count() or 2) - 4))) as pool:
        ways = jumps(pool)
        return dict(zip(KINDS, pool.map(measure, [(kind, ways) for kind in KINDS])))


def check():
    """What differs from real matches."""
    out = []
    for kind, (lets_go, free, ahead, up) in REPLAYS.items():
        mine = timing(kind)[0], timing(kind)[2], *held_at(kind)
        if mine[:2] != (lets_go, free) or abs(mine[2] - ahead) > .1 or abs(mine[3] - up) > .1:
            out.append((NAMES[kind], mine, REPLAYS[kind]))
    return out


MOST = 200  # The highest percent in the menu.
LOWS = 64
APART = 1.5  # How far past touching they stand. Fox's grab reaches everyone's idle there, at every frame of it.


def header(rows):
    lines = ['#ifndef TM_UTHROW_DATA_H', '#define TM_UTHROW_DATA_H',
             '/* Fox\'s up throw on everyone, by internal kind (notes/FOX-UPTHROW-FOLLOWUPS.md).',
             ' * Made by scripts/uthrow_followups.py --write. Don\'t edit it. */',
             'typedef struct UThrowCPU {',
             '    u8 lets_go, free; // The throw\'s frame it lets go on, and the first one Fox can act on.',
             '    u8 cap;           // The last percent before it starts over.',
             '    float ahead, up;  // Where they are from Fox as it lets go,',
             '    float apart;      // and how far from him they stand.',
             '} UThrowCPU;', f'#define UTHROW_LOWS {LOWS}', 'static const UThrowCPU UThrow_CPUs[FTKIND_ROY + 1] = {']
    fox = ics.fighter(FOX)
    for kind in sorted(KINDS):
        (lets_go, _, free), (ahead, up) = timing(kind), held_at(kind)
        lines.append(f'    [{kind}] = {{{lets_go}, {free}, {min(cap(rows[kind])[0] or MOST, MOST)}, {ahead:.4f}f, {up:.4f}f, '
                     f'{fox.push + ics.fighter(kind).push + APART:.2f}f}}, // {NAMES[kind]}')
    lines += ['};', '/* How far the bottom of their collision box is over their feet as they fly up, in 256ths, by frame from',
              ' * the one it lets go on. The last goes on. */', 'static const u16 UThrow_Lows[FTKIND_ROY + 1][UTHROW_LOWS] = {']
    for kind in sorted(KINDS):
        lines.append(f'    [{kind}] = {{{", ".join(str(round(low * 256)) for low in lows(kind)[:LOWS])}}}, // {NAMES[kind]}')
    return '\n'.join([*lines, '};', '#endif', ''])


COLUMNS = (('Character', 17), ('Percent', 9), ('Hitstun', 9), ('Frames to punish', 17), ('Ends with', 11), ('Full hop up air', 16),
           ('Full hop, double jump up air', 27), ('Works', 13), ('Frames to punish, full DI left', 28), ('Frames to punish, full DI right', 29),
           ('FHDJ up air, full DI left', 24), ('FHDJ up air, full DI right', 25), ('End Percent', 12))


def frame(n):
    return None if n is None else n + 1  # The event counts from 1.


def write():
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    rows, book = everyone(), openpyxl.Workbook()
    sheet, fills = book.active, {'Yes': 'C6EFCE', 'No': 'FFC7CE'}
    sheet.title = 'Fox up throw followups'
    sheet.append([name for name, _ in COLUMNS])
    data = []
    for kind, table in rows.items():
        end, least = cap(table)
        data.append({'character': NAMES[kind], 'kind': kind, 'lets_go': timing(kind)[0], 'free': timing(kind)[2],
                     'end_percent': end, 'least_late': least, 'window': [row[0] for row in table], 'floor': [int(row[1]) for row in table],
                     'window_di_left': [row[6] for row in table], 'window_di_right': [row[7] for row in table],
                     **{key: [frame(row[i]) for row in table] for key, i in (('full_hop', 2), ('double_jump', 3), ('double_jump_di_left', 4),
                                                                              ('double_jump_di_right', 5))}})
        for percent, row in zip(PERCENTS, table):
            late = None if row[3] is None else row[3] + 1 - row[0]
            told = 'No' if late is None else 'Yes' if late <= 0 else f'{late} late'
            sheet.append([NAMES[kind], percent, stun(percent), row[0], 'Floor' if row[1] else 'Hitstun', frame(row[2]), frame(row[3]), told,
                          row[6], row[7], frame(row[4]), frame(row[5]), end or f'Past {PERCENTS[-1]}'])
            sheet.cell(sheet.max_row, 8).fill = PatternFill('solid', fgColor=fills.get(told, 'FFEB9C'))
    for i, (_, width) in enumerate(COLUMNS, 1):
        sheet.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
        sheet.cell(1, i).font, sheet.cell(1, i).alignment = Font(bold=True), Alignment(wrap_text=True)
    sheet.freeze_panes, sheet.auto_filter.ref = 'C2', sheet.dimensions
    NOTES.mkdir(parents=True, exist_ok=True)
    book.save(NOTES / 'fox-uthrow.xlsx')
    about = ('Made by scripts/uthrow_followups.py --write. notes/FOX-UPTHROW-FOLLOWUPS.md says what it means. Lists are by percent before '
             'the throw, from 0. Followup frames count from 1 on the first frame Fox can act; null never reaches. lets_go and free count '
             'from 0 on the throw\'s first frame.')
    with open(NOTES / 'fox-uthrow.json', 'w', encoding='utf-8', newline='\n') as file:
        file.write('{"about": ' + json.dumps(about) + ',\n"rows": [\n' + ',\n'.join(json.dumps(d) for d in data) + '\n]}\n')
    with open(HEADER, 'w', encoding='utf-8', newline='\n') as file:
        file.write(header(rows))
    for kind, table in rows.items():
        end, least = cap(table)
        first = next((p for p, r in zip(PERCENTS, table) if works(r)), None)
        print(f'| {NAMES[kind]} | {timing(kind)[2] - timing(kind)[0]} | {table[0][0]} | {table[50][0]} | {table[100][0]} | {table[150][0]} | '
              f'{"Never" if first is None else str(first) + "%"} | {f"{end - 1}%" if end else "Past 200%"} | {min(end or MOST, MOST)}% | {least or ""} |')


def main():
    if sys.argv[1:] == ['--write']:
        return write()
    print('Against real matches:', check() or 'the same')
    rows = everyone()
    for kind, row in rows.items():
        good = [p for p, r in zip(PERCENTS, row) if works(r)]
        spans = [(a, b) for a, b in zip([p for p in good if p - 1 not in good], [p for p in good if p + 1 not in good])]
        print(f'{NAMES[kind]:16} lets go {timing(kind)[0]}, free {timing(kind)[2]}, FHDJ uair {spans}, windows',
              ' '.join(f'{p}%:{row[p][0]}{"f" if row[p][1] else ""}/{row[p][2]}/{row[p][3]}' for p in range(0, 201, 25)))


if __name__ == '__main__':
    main()
