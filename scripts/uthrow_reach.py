"""Where Fox's up air reaches everyone as they tumble out of his up throw, for the event's Upair Overlay.

The event works out live, on each frame Fox is in the air, whether an up air pressed then would land its strong hit
(`UpAirLands` in src/uthrow.c). It knows where the two of them are going, but not how they're posed, so this is that: for
each frame of their tumble and of the up air, how far over Fox's feet theirs can be for it to hit, by how far across they
are. The hits are scripts/uthrow_fastest_uair.py's, and so are the links after a weak hit.

The hitboxes sweep from where they were a frame ago, and so was he, so rising lowers how high they reach and falling raises
it. Each one's here for standing still and for going up at SPEED, and the event goes by his own between them, or past them.

Across is by the way Fox threw them, since that's how they're posed. Fox can have turned around since, so there's one for
facing each way.

Run from the repository root, with melee.iso there (about a minute):
    python scripts/uthrow_reach.py --write    src/uthrow_reach.h
"""
from concurrent.futures import ProcessPoolExecutor
import os
import sys

import uthrow_fastest_uair as f  # Sets up the paths, so it's first.
import numpy as np
import uthrow_followups as u

POSES = 72  # Frames from Fox's first free one.
ACROSS = np.arange(-12., 12.1, 2.)
SPEED = 2
INSIDE = .05  # How far in a hit has to be. The fastest one's .15 would make the first frame a later one.
LINKS = range(2, 7)  # How long after the weak hit the strong one can land.
NONE = 255, 0
HEADER = u.HEADER.with_name('uthrow_reach.h')
FRAMES = f.STRONG + f.WEAK  # What each row is.


def span(row):
    """The first and last of REACH_Y that hit, for the longest stretch of them."""
    at = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(int), [0]))))
    if not len(at):
        return NONE
    first, after = max(zip(at[::2], at[1::2]), key=lambda run: run[1] - run[0])
    return int(first), int(after - 1)


def reach(kind):
    """([side][pose][FRAMES][speed][across] and [side][strong][link][speed][across] spans, how fast up the weak hit sends
    them)."""
    lets_go, _, free = u.timing(kind)
    poses, swinging = range(free - lets_go + u.POSED, free - lets_go + u.POSED + POSES), f.SWINGING.get(kind, ())
    speed, launched = f.weak_hit(kind)
    alone, linked = [], []
    for facing in (1, -1):
        still, rising = f.boxes(facing), f.boxes(facing, (0, SPEED))

        def table(some, frames, *more):
            """By speed. The first frame of each hit doesn't sweep."""
            slow = u.touches(kind, {n: still[n] for n in some}, frames, ACROSS, INSIDE, swinging, *more)
            fast = u.touches(kind, {n: rising[n] for n in some if n not in (f.STRONG[0], f.WEAK[0])}, frames, ACROSS, INSIDE, swinging, *more)
            return slow, {**slow, **fast}
        out = table(FRAMES, poses)
        alone.append([[[[span(row) for row in by[pose, n]] for by in out] for n in FRAMES] for pose in poses])
        ways = [table(f.STRONG, LINKS, lambda n: (launched, n + 1), way) for way in (1, -1)]  # It turns them toward him.
        linked.append([[[[span(left[n, s][i] if x < 0 else right[n, s][i] if x > 0 else left[n, s][i] & right[n, s][i]) for i, x in enumerate(ACROSS)]
                         for left, right in zip(*ways)] for n in LINKS] for s in f.STRONG])
    return alone, linked, float(speed)


def nested(value):
    if isinstance(value, (list, tuple)):
        return '{' + ','.join(map(nested, value)) + '}'
    return str(value)


def header(found):
    kinds, strong, across = max(u.KINDS) + 1, len(f.STRONG), len(ACROSS)
    lines = ['#ifndef TM_UTHROW_REACH_H', '#define TM_UTHROW_REACH_H',
             "/* Where Fox's up air reaches everyone as they tumble out of his up throw, by internal kind",
             ' * (notes/FOX-UPTHROW-FASTEST-UP-AIR.md). Made by scripts/uthrow_reach.py --write. Don\'t edit it. */',
             f'#define UTHROW_HEIGHT(at) ((at) * {u.REACH_Y[1] - u.REACH_Y[0]:.2f}f - {-u.REACH_Y[0]:.0f})',
             f'#define UTHROW_POSES {POSES}    // From the first frame Fox can act on.',
             f'#define UTHROW_COLUMNS {across}  // How far across they are, the way he threw them:',
             f'#define UTHROW_COLUMN {ACROSS[1] - ACROSS[0]:.0f}   // this far apart,',
             f'#define UTHROW_FARTHEST {ACROSS[-1]:.0f} // to this far each way.',
             f'#define UTHROW_RISING {SPEED:.0f}   // How fast up he\'s going in the second of each pair. It\'s 0 in the first.',
             f'#define UTHROW_FIRST_LINK {LINKS[0]}', f'#define UTHROW_LINKS {len(LINKS)}',
             f'#define UTHROW_STRONG {f.STRONG[0]} // The up air\'s first strong frame of {strong}.', f'#define UTHROW_WEAK {f.WEAK[0]}   // And its weak ones, {len(f.WEAK)}.',
             f'enum {{ REACH_STRONG, REACH_WEAK = {strong}, REACH_ROWS = {len(FRAMES)} }};',
             'typedef struct UThrowSpan { u8 low, high; } UThrowSpan; // How far over his feet theirs are, by UTHROW_HEIGHT. None has low over high.',
             'typedef UThrowSpan UThrowRow[2][UTHROW_COLUMNS];',
             '/* [0] is facing the way he threw them, and [1] the other way. */',
             'typedef struct UThrowReach {', '    UThrowRow alone[2][UTHROW_POSES][REACH_ROWS];',
             f'    UThrowRow linked[2][{strong}][UTHROW_LINKS]; // The strong hit after the weak one.',
             '    float launch;                         // How fast up the weak one sends them.', '} UThrowReach;',
             f'static const UThrowReach UThrow_Reaches[{kinds}] = {{']
    for kind, (alone, linked, speed) in sorted(found.items()):
        lines.append(f'    [{kind}] = {{{{ // {u.NAMES[kind]}')
        for side in alone:
            lines += ['        {', *(f'            {nested(pose)},' for pose in side), '        },']
        lines += ['    }, {', *(f'        {nested(side)},' for side in linked), f'    }}, {speed:.4f}f}},']
    return '\n'.join([*lines, '};', '#endif', ''])


def everyone():
    with ProcessPoolExecutor(max(1, min(26, (os.cpu_count() or 2) - 4))) as pool:
        return dict(zip(u.KINDS, pool.map(reach, u.KINDS)))


if __name__ == '__main__':
    text = header(everyone())
    if sys.argv[1:] == ['--write']:
        with open(HEADER, 'w', encoding='utf-8', newline='\n') as file:
            file.write(text)
    print(len(text), 'characters')
