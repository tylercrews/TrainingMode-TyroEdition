"""Recovery Sweetspots' numbers: the special moves flown with the game's own code, and the table made from them.

python tests/test_recovery_spots.py -v
Runs scripts/move_sim.py against moves whose path is known another way (root motion read from the disc, and
arithmetic on the special attributes), then checks that src/recovery_spots.h's table is what
scripts/recovery_spots.py measures now. It needs melee.iso at the repo root and unicorn in build/test-deps.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/test-deps'))
sys.path.insert(0, str(ROOT / 'scripts'))
import fighter_move_data as f  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_spots as spots  # noqa: E402

ISO = ROOT / 'melee.iso'
CENTER = lambda n: (0, 0)  # noqa: E731


def fighter(prefix):
    with open(ISO, 'rb') as iso:
        return sim.Sim(iso, prefix)


def peak(path):
    x, y, _ = max(path, key=lambda at: at[1])
    return x, y


@unittest.skipUnless(ISO.exists(), 'needs melee.iso')
class SimTest(unittest.TestCase):
    def test_root_motion_up_bs(self):
        """Falcon's, Ganondorf's and Game & Watch's up-Bs move with their animation from frame 1, unscaled."""
        for prefix, forward, rise in (('Ca', 11.9, 37.6), ('Gn', 13.2, 41.9), ('Gw', 9.1, 75.6)):
            with self.subTest(prefix):
                x, y = peak(fighter(prefix).fly('Hi', 250, CENTER))
                self.assertAlmostEqual(x, forward, delta=.06)
                self.assertAlmostEqual(y, rise, delta=.06)

    def test_screw_attack(self):
        """Samus's is physics alone: a launch speed against her gravity, so its rise is their arithmetic."""
        path = fighter('Ss').fly('Hi', 250, CENTER)
        speeds = [b[1] - a[1] for a, b in zip(path, path[1:])]
        rising = [v for v in speeds if v > 0]
        steps = {round(a - b, 3) for a, b in zip(rising[8:], rising[9:])}
        self.assertEqual(steps, {.066})

    def test_illusions(self):
        """Fox's side-B: 3 dash frames at its speed, then what the ending carries on (56.16 + 27.58)."""
        path = fighter('Fx').fly('S', 250, spots.TOWARD)
        self.assertAlmostEqual(path[-1][0], 83.7, delta=.3)

    def test_script_timing(self):
        """Donkey Kong's script loops before it lets go of his fall, and Luigi's uncharged flight has its own."""
        flags = lambda p, state: sim.script_flags(p.ft.body, p.ft.actions[p.ft.states[state]][2])  # noqa: E731
        self.assertEqual(flags(fighter('Dk'), 382)[0], (51, 0, 1))
        luigi = fighter('Lg')
        self.assertEqual(flags(luigi, 351), [(24, 0, 1)])
        self.assertEqual(flags(luigi, 353), [(4, 0, 1)])

    def test_ness(self):
        """PK Thunder 2 slows from 3.6 by 0.072 a frame, so it goes 3.6 * 49 / 2."""
        travel, drop = spots.ness()
        self.assertAlmostEqual(travel, 88.2, delta=.01)
        self.assertGreater(drop, 0)


@unittest.skipUnless(ISO.exists(), 'needs melee.iso')
class TableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.marks = spots.measure(ISO)

    def test_header_is_current(self):
        text = spots.HEADER.read_text(encoding='utf-8')
        self.assertIn(spots.table(self.marks), text, 'run python scripts/recovery_spots.py --write')

    def test_everyone_but_nana(self):
        self.assertEqual(sorted(self.marks), [k for k in range(27) if k != 11])
        for kind, rows in self.marks.items():
            moves = [m[0] for m in rows]
            self.assertEqual((moves.count('AIR_DODGE'), moves.count('DOUBLE_JUMP')), (1, 1), kind)

    def test_marks_are_offstage(self):
        """None starts under the stage, and none is higher than an air dodge could still save."""
        for kind, rows in self.marks.items():
            for move, _, x0, y0, x1, y1 in rows:
                with self.subTest(kind=kind, move=move):
                    self.assertGreaterEqual(min(x0, x1), 0)
                    self.assertLess(max(y0, y1), 60)
                    self.assertGreater(min(y0, y1), -100)

    def test_side_b_shortens_evenly(self):
        for kind in (1, 22):  # Fox and Falco.
            bars = [m for m in self.marks[kind] if m[0] == 'SIDE_B']
            self.assertEqual([m[1] for m in bars], [1, 1, 1, 0])
            steps = [b[2] - a[2] for a, b in zip(bars, bars[1:])]
            for step in steps:
                self.assertAlmostEqual(step, steps[0], places=3)
            self.assertEqual(len({m[3] for m in bars}), 1)


if __name__ == '__main__':
    unittest.main()
