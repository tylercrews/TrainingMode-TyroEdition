"""Search for what each character can do off the ledge: its ledgedashes, and the specials that take the ledge back or
get onto the stage. It's all flown by the game's own code (tests/ledgechase_sim.py): the ledgedashes by the
event's, the specials from raw presses. src/ledge_hop.h's LedgeRoutes and LedgeDashes come from what it finds.

Frames count from letting go, which is 1, so 2 is the first it can jump or press anything on.

Run: python scripts/ledge_routes.py dashes [character ...]     the earliest six for each
     python scripts/ledge_routes.py moves [character ...]      every special, from Final Destination's right ledge
     python scripts/ledge_routes.py stalls [character ...]     the frames each special always takes the ledge back from
"""
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'scripts')]
import ledgechase_sim as sim
import recovery_sim as base

A, B, X, R = 0x100, 0x200, 0x400, 0x20
SOON = 3  # How many frames after its air dodge a ledgedash can land.
DASHES = 6
INSIDE = 1  # The least it can land in from the edge.
FLAT = 'Final Destination'
NUDGES = (0, 0), (0, .4), (0, -.4), (.4, 0), (-.4, 0)
AIR_DODGE, WORKERS = 236, max(2, min(14, (os.cpu_count() or 4) // 2))
SPECIALS = {'Neutral B': (B, 0, 0), 'Side B': (B, 127, 0), 'Up B': (B, 0, 127), 'Down B': (B, 0, -127)}
ANGLES = 17, 30, 45, 60  # Down from flat.


class Player(sim.Climber):
    """A character on the ledge with raw inputs: `drive(self, frame)` is (buttons, stick x, stick y, c x, c y), where
    x is toward the stage."""
    def think(self, rows=None):
        flags, found = self.get(0x2218, '>B'), self.hitting() is not None and self.windows[self.action(self.state)]
        early = bool(found) and found['iasa'] is not None and self.frame >= found['iasa']
        self.put(0x2218, flags | 0x80 if early else flags & 0x7F, '>B')
        if self.state == sim.CLIFF_WAIT:
            self.waited += 1
            self.put(0x2230, 0x40000000, '>I')  # It can hang there as long as it likes.
            self.press(0, 0 if self.waited < 3 else 127 * self.side)
            return
        self.n += 1
        held, x, y, cx, cy = (*(self.drive(self, self.n) or (0, 0, 0)), 0, 0)[:5]
        self.press(held, int(-x * self.side), int(y), int(-cx * self.side), int(cy))

    def ask(self, *_): return 0

    def play(self, drive, frames=200):
        self.waited, self.n, self.drive = 0, 1, drive
        return self.climb(frames=frames)


players = {}


def player(name, stage='Final Destination', side=1):
    if name not in players:
        players[name] = Player(name)
    return players[name].place(stage, side)


def dash(name, jump, dodge, angle):
    """The event's own ledgedash (RunDash) on these frames: the frame it lands on and how far in, or None. It has to
    land on every stage, and wherever it hangs from to within a bit, since the game isn't this simulator to the last tenth."""
    first = None
    for stage, nudge in [(FLAT, nudge) for nudge in NUDGES] + [(stage, NUDGES[0]) for stage in base.STAGES if stage != FLAT]:
        hop = sim.climber(name, stage).climb(sim.DASH, frames=dodge + SOON + 4, after=('SimDashSet', jump, dodge, angle), nudge=nudge)
        dodged = any(f.state == AIR_DODGE for f in hop.frames)
        if hop.result != 'stage' or not dodged or hop.last.n > dodge + SOON or hop.last.inside < INSIDE:
            return None
        first = first or (hop.last.n, round(hop.last.inside, 1))
    return first


def dashes_of(name):
    """Its earliest ledgedashes, one for each frame it can land on: [(lands, inside, jump, dodge, angle)]. How far in
    the most is, since that's the one with the longest slide."""
    best = {}
    for jump in range(2, 7):
        for dodge in range(jump + 2, jump + 35):
            if len(best) >= DASHES and dodge > sorted(best)[DASHES - 1]:
                break
            for angle in ANGLES:
                end = dash(name, jump, dodge, angle)
                if end and end[1] > best.get(end[0], (0,))[0]:
                    best[end[0]] = end[1], jump, dodge, angle
    return [(lands, *best[lands]) for lands in sorted(best)[:DASHES]]


def dashes(names):
    """The rows of src/ledge_hop.h's LedgeDashes, by internal kind. A jump of 0 is none."""
    with ProcessPoolExecutor(WORKERS) as pool:
        found = {kind_of(base.CPUS[name]): (name, each) for name, each in zip(names, pool.map(dashes_of, names))}
    for kind in sorted(found):
        name, each = found[kind]
        cells = ', '.join(f'{{{jump}, {dodge}, {angle}}}' for _, _, jump, dodge, angle in each)
        print(f'    [{kind}] = {{{cells}}}, // {name}, lands on ' + ', '.join(str(e[0]) for e in each)
              + ' ' + '/'.join(f'{e[1]:.0f}' for e in each) + ' in', flush=True)


def kind_of(prefix):
    cast = sim.sim.r.CAST
    return next(k for k, (p, _) in (cast.items() if isinstance(cast, dict) else enumerate(cast)) if p == prefix)


def moves_of(name):
    """Each special pressed on each frame, as runs of frames that end the same way."""
    cpu, out = player(name), []
    for label, press in SPECIALS.items():
        for way in ('drop', 'fast', 'jump'):
            ends = []
            for frame in range(3 if way == 'jump' else 2, 27):
                def drive(c, n, frame=frame):
                    if n == frame:
                        return press
                    if way == 'jump' and n == 2:
                        return X, 0, 0
                    return (0, 0, -127) if way == 'fast' and n < frame else None
                hop = cpu.play(drive, 150)
                came = any(f.state >= 341 and f.state not in range(341, 346) or f.state > 345 for f in hop.frames)
                ends.append((frame, hop.result if came else 'no', hop.last.n, bool(hop.hits), round(hop.peak)))
            for result, run in groupby(ends, lambda e: e[1]):
                run = list(run)
                if result in ('ledge', 'stage'):
                    out.append(f'{name:16} {label:9} {way:4} {run[0][0]}-{run[-1][0]}: {result} {min(e[2] for e in run)}-{max(e[2] for e in run)}'
                               f'{" hits" if run[0][3] else ""}, peak {run[0][4]} to {run[-1][4]}')
    return out


def moves(names):
    with ProcessPoolExecutor(WORKERS) as pool:
        for lines in pool.map(moves_of, names):
            print(*lines, sep='\n', flush=True)


STALLS = {'Up B': 4, 'Side B': 5, 'Down B': 7, 'Neutral B': 8}  # CPUACT
FAST = 2  # LEDGE_ROUTE_FAST


def stalls_of(name):
    """The frames each special can go on and always take the ledge back, flown by the event's own RunRoute on every stage
    and hanging a bit off, as runs of frames: [(special, how it starts, first, last, when it has the ledge)]."""
    out = []
    for label, action in STALLS.items():
        for way, jump, flags in (('drop', 0, 0), ('fast', 0, FAST), ('jump', 2, 0)):
            ends = []
            for press in range(1 if jump else 2, 25):
                lands = []
                for stage, nudge in [(FLAT, nudge) for nudge in NUDGES] + [(stage, NUDGES[0]) for stage in base.STAGES if stage != FLAT]:
                    hop = sim.climber(name, stage).climb(frames=110, after=('SimRouteSet', action, jump, press, flags), nudge=nudge)
                    if hop.result != 'ledge' or not any(f.state > 345 or name != 'Jigglypuff' and f.state >= 341 for f in hop.frames):
                        lands = None
                        break
                    lands.append((hop.last.n, bool(hop.hits), round(hop.peak)))
                ends.append((press, lands))
            for good, run in groupby(ends, lambda e: bool(e[1])):
                run = list(run)
                if good:
                    all_ = [land for _, lands in run for land in lands]
                    out.append(f'{name:16} {label:9} {way:4} {run[0][0]}-{run[-1][0]}: ledge {min(e[0] for e in all_)}-{max(e[0] for e in all_)}'
                               f'{" hits" if any(e[1] for e in all_) else ""}, peak {run[0][1][0][2]} to {run[-1][1][0][2]}, at '
                               + ' '.join(f'{press}:{lands[0][0]}' for press, lands in run[-6:]))
    return out


def stalls(names):
    with ProcessPoolExecutor(WORKERS) as pool:
        for lines in pool.map(stalls_of, names):
            print(*lines, sep='\n', flush=True)


if __name__ == '__main__':
    sim.build()
    {'dashes': dashes, 'moves': moves, 'stalls': stalls}[sys.argv[1]](sys.argv[2:] or list(base.CPUS))
