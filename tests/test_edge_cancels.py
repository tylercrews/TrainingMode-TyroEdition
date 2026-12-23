"""Platform edge cancels: where Fox's and Falco's side-B and Pikachu's and Pichu's zips land and slide off.

python tests/test_edge_cancels.py -v
Checks that src/edge_cancels.h's rows are what scripts/edge_cancels.py measures now, then lands and slides each move
frame by frame with the game's own side-B and friction, from inside the marks and from just outside them.
tests/edge_cancels_probe.c draws them with the production code, as PowerPC. It needs melee.iso at the repo root,
build/Start.dol, and unicorn in build/test-deps.
"""
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts')]
import edge_cancels as edges  # noqa: E402
import move_sim as sim  # noqa: E402
import test_recovery_spots as training  # noqa: E402
from unicorn.ppc_const import UC_PPC_REG_FPR0, UC_PPC_REG_LR, UC_PPC_REG_PC  # noqa: E402

training.ELF = ROOT / 'build/edge-cancels-test.elf'  # Its own, since the suites run side by side.
FRICTION, STAGE_FRICTION = 0x80084F3C, 0x80084A40  # Physics_Friction, and the floor's multiplier.
FOX, MARIO, PIKACHU, FALCO, PICHU = 1, 0, 12, 22, 23
YELLOW, BLUE, PORT = 0xFFE000FF, 0x30C8FFFF, 0x508CFFFF
BATTLEFIELD = [(-576, 272, -200, 272), (-188, 544, 188, 544), (200, 272, 576, 272)]
MEASURED = []


def measured():
    if not MEASURED:
        MEASURED.append(edges.measure())
    return MEASURED[0]


class Ground(sim.Sim):
    """A fighter sliding on a flat floor with nothing special about its friction."""

    def block(self, uc, address, size, data):
        if address == STAGE_FRICTION:
            uc.reg_write(UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', 1.0))[0])
            uc.reg_write(UC_PPC_REG_PC, uc.reg_read(UC_PPC_REG_LR))
        else:
            super().block(uc, address, size, data)

    def slide(self, speed, lag):
        """How far it's gone after each frame of the landing."""
        self.state = 0
        self.put(0xE0, 0, '>I')
        self.put(0xEC, speed)
        self.put(0x6F0 + 0x14C + 0xC, 1.0)
        gone, out = 0, []
        for _ in range(int(lag)):
            self.call(FRICTION, sim.GOBJ)
            self.put(0xEC, self.get(0xEC) + self.get(0xE4))
            gone += self.get(0xEC)
            out.append(gone)
        return out


def ground(prefix):
    with open(ROOT / 'melee.iso', 'rb') as iso:
        fighter = Ground(iso, prefix)
    fighter.path = fighter.fly('S' if prefix in edges.SPACIES else 'N', 100)
    return fighter


class SlideTest(unittest.TestCase):
    def test_header_is_current(self):
        self.assertIn(edges.table(measured()), edges.HEADER.read_text(encoding='utf-8'),
                      'run python scripts/edge_cancels.py --write')

    def test_slides_match_the_games_friction(self):
        for prefix in (*edges.SPACIES, *edges.PIKAS):
            fighter = ground(prefix)
            slide = edges.Slide(fighter, edges.SIDE_B_LAG if prefix in edges.SPACIES else edges.UP_B_LAG)
            for speed in (.1, .5, .98, 1.3, 1.58, 2.5):  # Under and over the walk speed.
                with self.subTest(prefix=prefix, speed=speed):
                    self.assertAlmostEqual(slide(speed), fighter.slide(speed, slide.lag)[-1], places=2)

    def lands(self, fighter, bottom, lag, up, ahead):
        """Whether a side-B from `up` over a platform, with its edge `ahead`, lands on it and slides off."""
        path = fighter.path
        end = next(n for n, at in enumerate(path) if at[2] == edges.SIDE_B_END)
        for k in range(1, min(len(bottom), len(path) - end)):
            (x0, y0, _), (x, y, _) = path[end + k - 1], path[end + k]
            if up + y0 + bottom[k - 1] >= 0 > up + y + bottom[k]:
                return x < ahead <= x + fighter.slide(x - x0, lag)[-1]
        return False

    def test_side_bs_from_inside_the_outline_slide_off_and_from_outside_dont(self):
        for prefix in edges.SPACIES:
            fighter, bottom = ground(prefix), edges.bottoms(prefix)
            lag = edges.Slide(fighter, edges.SIDE_B_LAG).lag
            rows = measured()[0][prefix]
            self.assertGreater(len(rows), 15)
            for (up0, near0, far0), (up1, near1, far1) in zip(rows, rows[1:]):
                up, near, far = (up0 + up1) / 2, (near0 + near1) / 2, (far0 + far1) / 2
                with self.subTest(prefix=prefix, up=up):
                    for part in (.05, .5, .95):
                        self.assertTrue(self.lands(fighter, bottom, lag, up, near + (far - near) * part))
                    self.assertFalse(self.lands(fighter, bottom, lag, up, near - 2))
                    self.assertFalse(self.lands(fighter, bottom, lag, up, far + 2.5))
            self.assertFalse(self.lands(fighter, bottom, lag, rows[0][0] - .5, rows[0][1] + 3))  # Under the platform.

    def test_a_level_side_b_edge_cancels_from_most_of_its_length(self):
        for prefix, near, far in (('Fx', 77, 83), ('Fc', 71, 77)):
            up, low, high = min(measured()[0][prefix], key=lambda row: abs(row[0]))
            self.assertLess(near, low + 1)
            self.assertAlmostEqual(low, near, delta=2)
            self.assertAlmostEqual(high, far, delta=1)

    def test_a_zip_only_slides_a_little(self):
        lands = measured()[1]
        self.assertAlmostEqual(lands['Pk'], 4.4, delta=.2)
        self.assertGreater(lands['Pc'], 3 * lands['Pk'])  # His ending keeps far more of the zip's speed.


class Machine(training.Machine):
    def stage(self, lines, **kinds):
        for i, line in enumerate(lines):
            self.fn('TestLine', i, *(v & 0xFFFFFFFF for v in line))
            self.fn('TestLineKind', i, *kinds.get(f'line{i}', (1, 1, 0, 0)))
        self.fn('TestLines', len(lines))

    def edges(self, kind, one=False):
        self.writes.clear()
        batches, at = [], 0
        for i in range(self.fn('TestDrawEdgeCancels', kind, one)):
            size, shape, width, on_top = (self.fn('TestStart', i, what) for what in range(4))
            vertices = []
            for _ in range(size):
                x, y, _, *color = self.writes[at:at + 7]
                vertices.append((*(struct.unpack('>f', struct.pack('>I', v))[0] for v in (x, y)),
                                 int.from_bytes(bytes(color), 'big')))
                at += 7
            batches.append((vertices, shape, width, on_top))
        assert at == len(self.writes), 'a batch had more or fewer vertices than it said'
        return batches


class DrawTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        training.build('tests/edge_cancels_probe.c')

    def setUp(self):
        self.m = Machine()

    def bars(self, kind, **options):
        return [tuple(round(v, 1) for at in b[0] for v in at[:2]) for b in self.m.edges(kind, **options) if len(b[0]) == 2]

    def test_a_bar_at_each_edge_of_each_platform(self):
        self.m.stage(BATTLEFIELD)
        for kind, prefix in ((FOX, 'Fx'), (FALCO, 'Fc'), (PIKACHU, 'Pk'), (PICHU, 'Pc')):
            lands = round(measured()[1][prefix], 1)
            expected = []
            for x0, y, x1, _ in BATTLEFIELD:
                expected += [(x0 / 10 + lands, y / 10, x0 / 10, y / 10), (x1 / 10 - lands, y / 10, x1 / 10, y / 10)]
            for got, want in zip(self.bars(kind), expected, strict=True):
                for a, b in zip(got, want):
                    self.assertAlmostEqual(a, b, delta=.11)

    def test_spacies_get_an_outline_of_where_to_start_for_each_edge(self):
        self.m.stage(BATTLEFIELD[2:])
        for kind, prefix in ((FOX, 'Fx'), (FALCO, 'Fc')):
            rows = measured()[0][prefix]
            outlines = [b[0] for b in self.m.edges(kind) if len(b[0]) > 2]
            self.assertEqual(len(outlines), 2)
            for outline, edge, side in zip(outlines, (20, 57.6), (-1, 1)):
                self.assertEqual(outline[0], outline[-1])
                around = [(near, up) for up, near, _ in rows] + [(far, up) for up, _, far in reversed(rows)]
                for (x, y, color), (ahead, up) in zip(outline, around):
                    self.assertAlmostEqual(x, edge - side * ahead, delta=.06)
                    self.assertAlmostEqual(y, 27.2 + up, delta=.06)
                    self.assertEqual(color, YELLOW)
        for kind in PIKACHU, PICHU:
            self.assertFalse([b for b in self.m.edges(kind) if len(b[0]) > 2])
            self.assertEqual({at[2] for b in self.m.edges(kind) for at in b[0]}, {BLUE})

    def test_a_port_color_and_nobody_else(self):
        self.m.stage(BATTLEFIELD)
        for kind in FOX, PIKACHU:
            self.assertEqual({at[2] for b in self.m.edges(kind, one=True) for at in b[0]}, {PORT})
        for kind in set(range(27)) - {FOX, FALCO, PIKACHU, PICHU}:
            self.assertEqual(self.m.edges(kind), [], kind)

    def test_only_platforms_that_are_there(self):
        self.m.stage([*BATTLEFIELD, (-684, 0, 684, 0), (0, 300, 119, 300), (0, 100, 300, 200)],
                     line0=(1, 1, 1, 0), line1=(1, 1, 0, 1), line3=(1, 0, 0, 0))  # Off, not enabled, the main floor,
        self.assertEqual(len(self.bars(PIKACHU)), 2)  # then Randall's width and a slope: just the right platform.
        self.m.stage([(-576, 272, -200, 272)], line0=(0, 1, 0, 0))
        self.assertEqual(self.m.edges(FOX), [])
        self.m.fn('TestNoStage')
        self.assertEqual(self.m.edges(FOX), [])

    def test_it_follows_a_platform_as_it_moves(self):
        for y in 123, 273:
            self.m.stage([(-495, y, -210, y)])
            self.assertEqual({round(bar[1], 1) for bar in self.bars(FOX)}, {y / 10})


if __name__ == '__main__':
    unittest.main()
