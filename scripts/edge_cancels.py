"""Where Fox and Falco start a side-B to edge cancel on a platform.

It lands from the move's ending (LandingFallSpecial) still moving, and slides. Off the edge he falls, free to
act (ftCo_Fall_Enter), instead of standing out the landing lag. Facing the edge he teeters on it, free to act too,
unless the stick is held at least 0.75 that way (mpColl_8004A678_Floor). So an edge cancel only takes landing within a slide of the edge.

- The slide: the ground friction each frame, times a common multiplier over the walk speed (Physics_Friction), for as
  long as the landing lag lasts.
- The side-B goes level, then falls, so how far over the platform it starts says where it lands and how fast. The
  spots are your feet's, from a standstill. It lands when the ECB's bottom gets there (fighter_ecb_pose.py).

Checks: tests/test_edge_cancels.py lands and slides them with the game's own friction.

Run: python scripts/edge_cancels.py [--write] (--write updates src/edge_cancels.h)
"""
import contextlib
import io
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import fighter_ecb_pose as pose  # noqa: E402
import move_sim as sim  # noqa: E402

HEADER = ROOT / 'src/edge_cancels.h'
BEGIN, END = '// The rows are scripts/edge_cancels.py --write\'s.\n', '// End of the rows.\n'
SPACIES = {'Fx': 'Fox', 'Fc': 'Falco'}
SIDE_B_END = 352
WALK_SPEED, FRICTION, FAST = 0x08, 0x18, 0x6C  # Attributes, and the common data's multiplier.
SIDE_B_LAG = 0x50


class Slide:
    """A character's landing out of a move: how far it slides from a speed."""

    def __init__(self, fighter, lag):
        self.walk, self.friction = (struct.unpack_from('>f', fighter.attributes, o)[0] for o in (WALK_SPEED, FRICTION))
        self.fast = fighter.get(FAST, base=sim.COMMON)
        self.lag = int(struct.unpack_from('>f', fighter.special, lag)[0])

    def __call__(self, speed):
        gone = 0
        for _ in range(self.lag):
            speed = max(speed - self.friction * (self.fast if speed > self.walk else 1), 0)
            gone += speed
        return gone


def bottoms(prefix, move='SpecialAirSEnd'):
    """The ECB's bottom on each frame of a move, over the feet."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        pose.run(f'Pl{prefix}', f'Pl{prefix}Nr.dat', [move])
    return [float(v) for v in re.findall(r'^ *f *\d+ bottom +([\d.]+)', out.getvalue(), re.M)]


def side_b(fighter):
    """[(feet over the platform, the nearest its edge can be ahead, the farthest)], lowest first: from between two
    rows, anything between their lines works."""
    slide, bottom = Slide(fighter, SIDE_B_LAG), bottoms(fighter.prefix)
    path = fighter.fly('S', 100)
    end = next(n for n, at in enumerate(path) if at[2] == SIDE_B_END)
    feet = [path[end + k][1] + bottom[k] for k in range(min(len(bottom), len(path) - end))]
    first = next(k for k in range(2, len(feet)) if feet[k] < feet[k - 1])
    rows, last = [], None
    for k in range(first, len(feet)):
        if feet[k] >= feet[k - 1]:
            break  # The box comes up as fast as he falls.
        x, speed = path[end + k][0], path[end + k][0] - path[end + k - 1][0]
        far = x + slide(speed)
        # Down to here it's the frame before's landing, so the row keeps the tighter of the two.
        rows.append((-feet[k - 1], x, min(far, last or far)))
        last = far
        if rows[-1][2] - x < .3:
            break
    return rows


def measure(path=ROOT / 'melee.iso'):
    """{prefix: side_b()'s rows}."""
    with open(path, 'rb') as iso:
        return {prefix: side_b(sim.Sim(iso, prefix)) for prefix in SPACIES}


def table(rows):
    tenths = lambda v: round(v * 10)  # noqa: E731
    lines = []
    for prefix, name in SPACIES.items():
        lines.append(f'static const EdgeCancelRow EdgeCancel_{name}[] = {{\n')
        lines += [f'    {{{tenths(up)}, {tenths(near)}, {tenths(far)}}},\n' for up, near, far in rows[prefix]]
        lines.append('};\n')
    return ''.join(lines)


def main():
    rows = measure()
    if '--write' in sys.argv:
        text = HEADER.read_text(encoding='utf-8')
        start, end = text.index(BEGIN) + len(BEGIN), text.index(END)
        HEADER.write_text(text[:start] + table(rows) + text[end:], encoding='utf-8', newline='\n')
        print('wrote', HEADER.relative_to(ROOT))
        return
    for prefix, name in SPACIES.items():
        print(f'{name}: side-B from this far over the platform, with its edge this far ahead')
        for up, near, far in rows[prefix]:
            print(f'  {up:6.1f}  {near:5.1f} to {far:5.1f}')


if __name__ == '__main__':
    main()
