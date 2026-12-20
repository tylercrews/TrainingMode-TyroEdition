"""Where the Hop Peak Lines go: each hop's reach (how far it drifts out by its peak), the
floors and the lines over them, and their dashes, from src/hop_reach.h.

python tests/test_hop_reach.py -v
Builds tests/hop_reach_probe.c, which includes the production src/hop_reach.h, and runs it as
PowerPC code. The fighter (with its attributes from melee.iso), the stage's collision lines
and its ID are fixtures, and the GX FIFO writes are recorded, so this checks what the lines
ask the GPU to draw. tests/hop_reach.py mirrors the header in Python: the hand-written tests
check what the lines mean on small stages, and every legal stage and Pokémon Stadium form from
the ISO is checked against the mirror. It needs melee.iso at the repo root.
"""
from pathlib import Path
import math
import re
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from unicorn import UC_HOOK_MEM_WRITE  # noqa: E402
from test_score_storage import NativeMachine  # noqa: E402
import hop_reach as hr  # noqa: E402
import peak_dashes as pd  # noqa: E402
from hop_reach import BASE, CEIL, DARK, FLOOR, LEFT, LIGHT, RIGHT  # noqa: E402

ELF = ROOT / "build/hop-reach-test.elf"
FIFO = 0xCC008000
GX_LINES = 0xA8
DISABLED, PLATFORM, OFF = 0x10, 0x100, 0x200  # TestLine's how, past the kinds.
GRKINDEXT_FD, GRKINDEXT_BATTLE, GRKINDEXT_OLDPU = 32, 31, 28
GRKINDEXT_STORY, GRKINDEXT_IZUMI, GRKINDEXT_PSTAD = 8, 2, 3
LEGAL_IDS = (GRKINDEXT_FD, GRKINDEXT_BATTLE, GRKINDEXT_OLDPU, GRKINDEXT_STORY, GRKINDEXT_IZUMI, GRKINDEXT_PSTAD)
STAGES = [('GrNLa.dat', GRKINDEXT_FD, None), ('GrNBa.dat', GRKINDEXT_BATTLE, None),
          ('GrOp.dat', GRKINDEXT_OLDPU, None), ('GrSt.dat', GRKINDEXT_STORY, None),
          ('GrIz.dat', GRKINDEXT_IZUMI, None)] + \
         [('GrPs.dat', GRKINDEXT_PSTAD, form) for form in hr.STADIUM_FORMS]
MARIO, FOX, FALCON, DK, PEACH, POPO, YOSHI, JIGGLYPUFF, MARTH, FALCO, GAW, GANONDORF = \
    0, 1, 2, 3, 9, 10, 14, 15, 18, 22, 24, 25
SH_COLOR, FH_COLOR = 13, 12  # Sky Blue and Gray, the rows' defaults.
# The OSD palette's White..Lavender, the line colors (laser_lines.h's LineColors).
LINE_COLORS = [0xFFFFFF, 0xFF4646, 0x8DFF6E, 0x4691FF, 0xFFF000, 0x00FFFF, 0xFF50FF, 0xFF9628, 0xFF8CC8,
               0x000000, 0x00B4A0, 0xC8FF32, 0xA0A0A0, 0x78C8FF, 0xC8A0FF]
PATTERNS = ((3.0, 5.0), (6.0, 12.0))  # PeakShortHop's and PeakFullHop's (dash, every).
WALL = LEFT  # A wall's kind, for the stages by hand: upright, so never solid either way.
# Battlefield by hand: the main floor in two halves, its walls and its underside, the side
# platforms and the top one.
BATTLEFIELD = [
    (-68.4, 0, 0, 0, FLOOR, False),
    (0, 0, 68.4, 0, FLOOR, False),
    (-68.4, -30, -68.4, 0, WALL, False),
    (68.4, 0, 68.4, -30, RIGHT, False),
    (68.4, -30, -68.4, -30, CEIL, False),
    (-57.6, 27.2, -20, 27.2, FLOOR, True),
    (20, 27.2, 57.6, 27.2, FLOOR, True),
    (-18.8, 54.4, 18.8, 54.4, FLOOR, True),
]


def block(x0, y0, x1, y1):
    """A solid box: its top a floor, its sides walls, its bottom a ceiling."""
    return [(x0, y1, x1, y1, FLOOR, False), (x1, y1, x1, y0, RIGHT, False), (x1, y0, x0, y0, CEIL, False),
            (x0, y0, x0, y1, LEFT, False)]


def build():
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/hop_reach_probe.c", "-o", str(ELF)
    ], cwd=ROOT, check=True)


def bits(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def f32(word):
    return struct.unpack(">f", struct.pack(">I", word & 0xFFFFFFFF))[0]


def single(line):
    """A stage line with its ends in single precision, as the probe holds them."""
    return None if line is None else (*(f32(bits(v)) for v in line[:4]), *line[4:])


def shaded(value, shade):
    """ShadedColor, premultiplied: 3/5 of each channel dark, halfway to white light."""
    rgb = [LINE_COLORS[value] >> shift & 0xFF for shift in (16, 8, 0)]
    rgb = [v * 3 // 5 if shade == DARK else v + (255 - v) // 2 if shade == LIGHT else v for v in rgb]
    return tuple(v * 230 // 255 for v in rgb) + (230,)


def jump_tops():
    """src/jump_lines.h's JumpTops: each kind's short hop's and full hop's height."""
    text = (ROOT / "src/jump_lines.h").read_text(encoding="utf-8")
    rows = re.findall(r'\{([\d.]+)f, ([\d.]+)f, [\d.]+f\}, //', text)
    return [(float(sh), float(fh)) for sh, fh in rows]


ISO_DATA = None


def iso_data():
    global ISO_DATA
    if ISO_DATA is None:
        import test_threat_lines
        ISO_DATA = test_threat_lines.iso_data()[0]
    return ISO_DATA


def reaches(kind):
    """The mirror's reach for a kind's short hop and full hop."""
    a = iso_data()[kind]['attrs']
    return hr.reach(a, a['hop_v_init']), hr.reach(a, a['jump_v_init'])


def legal_top(lines, stage_id):
    """FindPlatform(0)'s line, only found on the legal stages."""
    return hr.top_platform(lines) if stage_id in LEGAL_IDS else -1


class Machine(NativeMachine):
    def __init__(self):
        super().__init__()
        elf = ELF.read_bytes()
        offset = struct.unpack_from(">I", elf, 0x20)[0]
        stride, count = struct.unpack_from(">HH", elf, 0x2E)
        sections = [struct.unpack_from(">10I", elf, offset + i * stride) for i in range(count)]
        self.symbols = {}
        for _, kind, flags, address, at, size, link, _, _, entry in sections:
            if flags & 2 and size and kind != 8:
                self.cpu.mem_write(address, elf[at:at + size])
            if kind == 2:
                strings = sections[link]
                names = elf[strings[4]:strings[4] + strings[5]]
                for index in range(0, size, entry):
                    name, value, *_ = struct.unpack_from(">IIIBBH", elf, at + index)
                    self.symbols[names[name:].split(b"\0", 1)[0].decode()] = value
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.fifo = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.fn("TestInit")

    def write(self, uc, access, address, size, value, data):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def fn(self, name, *args, count=100000000):
        return self.call(self.symbols[name], *args, count=count)

    def stage(self, lines, stage_id=GRKINDEXT_BATTLE):
        """The stage's lines, (x0, y0, x1, y1, kinds, platform) or None for one that's off."""
        self.lines, self.stage_id = [single(l) for l in lines], stage_id
        for i, line in enumerate(lines):
            if line is None:
                self.fn("TestLine", i, 0, 0, 0, 0, OFF)
            else:
                x0, y0, x1, y1, kinds, platform = line
                self.fn("TestLine", i, bits(x0), bits(y0), bits(x1), bits(y1), kinds | PLATFORM * platform)
        self.fn("TestStage", stage_id, len(lines))

    def fighter(self, kind):
        import threat_ranges as tr
        self.fn("TestFighter", kind)
        attrs = iso_data()[kind]["attrs"]
        for index, name in enumerate(tr.ATTRS):
            self.fn("TestAttr", index, attrs[name] if name == "max_jumps" else bits(attrs[name]))

    def find(self, heights, reaches, count=100000000):
        return self.fn("TestFind", *(bits(v) for v in (*heights, *reaches)), count=count)

    def work(self, what, i=0, n=0):
        return self.fn("TestWork", what, i, n)

    def found(self):
        """The last find's lines, as the mirror's find() gives them: [(points, shade, hop)]."""
        out = []
        for i in range(self.work(3)):
            points = [(f32(self.work(12, i, n)), f32(self.work(13, i, n))) for n in range(self.work(7, i))]
            out.append((points, self.work(8, i), self.work(9, i)))
        return out

    def floors(self):
        """The last find's floors: [(points, shade)]."""
        return [([(f32(self.work(10, i, n)), f32(self.work(11, i, n))) for n in range(self.work(5, i))],
                 self.work(6, i)) for i in range(self.work(2))]

    def draw(self, sh=SH_COLOR, fh=FH_COLOR):
        """The last find's lines drawn: (the GFX_Start calls, the last one's (count, shape,
        size, no depth)), and its vertices, each (x, y, z, color)."""
        self.fifo.clear()
        starts = self.fn("TestDraw", sh, fh)
        start = tuple(self.fn("TestStart", i) for i in range(4))
        vertices = []
        for at in range(0, len(self.fifo), 7):
            sizes, values = zip(*self.fifo[at:at + 7])
            assert sizes == (4, 4, 4, 1, 1, 1, 1), sizes
            vertices.append((*struct.unpack('>3f', struct.pack('>3I', *values[:3])), tuple(values[3:])))
        return (starts, start), vertices

    def mirror(self, heights, reaches):
        """The mirror's lines for this stage."""
        return hr.find(self.lines, [f32(bits(v)) for v in heights], [f32(bits(v)) for v in reaches],
                       legal_top(self.lines, self.stage_id), 0 if self.stage_id == GRKINDEXT_STORY else -1)


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def assertPoints(self, got, wanted, delta=.002):
        self.assertEqual(len(got), len(wanted), (got, wanted))
        for g, w in zip(got, wanted):
            self.assertAlmostEqual(g[0], w[0], delta=delta, msg=(got, wanted))
            self.assertAlmostEqual(g[1], w[1], delta=delta, msg=(got, wanted))

    def assertFound(self, got, wanted, delta=.002):
        """Lines [(points, shade, hop)] alike."""
        self.assertEqual([(len(p), s, h) for p, s, h in got], [(len(p), s, h) for p, s, h in wanted])
        for (g, _, _), (w, _, _) in zip(got, wanted):
            self.assertPoints(g, w, delta)

    def assertMirror(self, heights, reaches, delta=.002):
        """The probe's lines and their drawing are the mirror's."""
        got, wanted = self.m.found(), self.m.mirror(heights, reaches)
        self.assertFound(got, wanted, delta)
        (starts, start), vertices = self.m.draw()
        pairs = hr.vertices(wanted, PATTERNS)
        self.assertEqual(start[0] if starts else 0, 2 * len(pairs))
        self.assertEqual(len(vertices), 2 * len(pairs))
        for (a, b), (wa, wb, shade, hop) in zip(zip(vertices[::2], vertices[1::2]), pairs):
            color = shaded((SH_COLOR, FH_COLOR)[hop], shade)
            self.assertEqual((a[3], b[3]), (color, color))
            self.assertPoints([a[:2], b[:2]], [wa, wb], delta)
        return got

    def dashes(self, vertices):
        """GX_LINES vertex pairs as [((x, y), (x, y), color)]."""
        return [(a[:2], b[:2], a[3]) for a, b in zip(vertices[::2], vertices[1::2])]


class ReachTests(Case):
    def test_the_build_s_constants(self):
        self.assertEqual([f32(self.m.fn("TestConstant", i)) for i in range(6)],
                         [f32(bits(v)) for v in (hr.TINY, hr.JOIN, hr.ABOVE, hr.SHORTEST, hr.MERGE, hr.SUNK)])
        self.assertEqual([f32(self.m.fn("TestConstant", i)) for i in range(6, 10)], [3, 5, 6, 12])
        self.assertEqual([self.m.fn("TestInfo", i) for i in range(9, 14)],
                         [GRKINDEXT_STORY, GRKINDEXT_IZUMI, GRKINDEXT_PSTAD, GRKINDEXT_OLDPU, GRKINDEXT_FD])
        self.assertEqual((self.m.fn("TestInfo", 7), self.m.fn("TestInfo", 8)), (0, 12))  # Randall's line; 2 px.
        # The work is on the draw's stack: notes/STACK-MEMORY.md counts it at about 6 KB.
        self.assertLess(self.m.fn("TestInfo", 6), 6 * 1024)

    def test_a_reach_is_how_far_a_standing_hop_drifts_out_by_its_peak(self):
        # By hand, Fox: he leaves the ground at jump_h_initial_velocity 0.72 (under his
        # jump_h_max_velocity 1.7). The first frame skips physics, so it moves 0.72. Then each
        # frame takes gravity 0.23 and drifts: 0.06 + 0.02 toward aerial_drift_max 0.83, so 0.80,
        # then 0.83 (held there). A short hop rises at 2.1, 1.87, ... 0.03 for 10 frames: 0.72 +
        # 0.80 + 8 x 0.83 = 8.16. A full hop at 3.68 rises 16: 0.72 + 0.80 + 14 x 0.83 = 13.14.
        self.m.fighter(FOX)
        attrs = iso_data()[FOX]["attrs"]
        got = [f32(self.m.fn("TestReach", bits(attrs[v]))) for v in ("hop_v_init", "jump_v_init")]
        self.assertAlmostEqual(got[0], 0.72 + 0.80 + 8 * 0.83, delta=1e-4)
        self.assertAlmostEqual(got[1], 0.72 + 0.80 + 14 * 0.83, delta=1e-4)

    def test_everyones_reach_is_the_mirrors_bit_for_bit(self):
        rows = iso_data()
        for kind in sorted(rows):
            with self.subTest(kind=kind):
                self.m.fighter(kind)
                attrs = rows[kind]["attrs"]
                got = [f32(self.m.fn("TestReach", bits(attrs[v]))) for v in ("hop_v_init", "jump_v_init")]
                self.assertEqual(got, list(reaches(kind)))
                self.assertTrue(0 < got[0] < got[1], got)
        # Jigglypuff drifts farthest: her full hop goes past Fox's by 2.5 times.
        self.assertGreater(reaches(JIGGLYPUFF)[1], 2.4 * reaches(FOX)[1])

    def test_jumpf_s_end_never_changes_a_reach(self):
        # The game holds the speed to aerial_drift_max when JumpF's animation ends
        # (threat_ranges.py's clamp). HopReach leaves that out, which is right as long as no
        # one is faster than that when it ends before the peak.
        import threat_ranges as tr
        for kind, row in sorted(iso_data().items()):
            a = row['attrs']
            for v in ('hop_v_init', 'jump_v_init'):
                with self.subTest(kind=kind, hop=v):
                    l = tr.launch(0.0, min(a['jump_h_init'], a['jump_h_max']), a[v], 1.0, False, True, True,
                                  row['jump_frames'], 0.0)
                    b, out = tr.body(l), 0.0
                    while True:
                        tr.step(a, {'ecb_fall': 0.0}, l, b)
                        if not b['vy'] > 0:
                            break
                        out = b['x']
                    self.assertEqual(out, hr.reach(a, a[v]))


class LineTests(Case):
    HEIGHTS, REACHES = (10, 30), (5, 12)

    def find(self, lines, stage_id=GRKINDEXT_BATTLE, heights=HEIGHTS, reaches=REACHES):
        self.m.stage(lines, stage_id)
        self.m.find(heights, reaches)
        return self.assertMirror(heights, reaches)

    def flat(self, found):
        """Flat lines as (left, right, y, shade, hop)."""
        for points, _, _ in found:
            self.assertEqual(len(points), 2)
            self.assertAlmostEqual(points[0][1], points[1][1], delta=1e-4)
        return [(round(p[0][0], 3), round(p[1][0], 3), round(p[0][1], 3), shade, hop) for p, shade, hop in found]

    def test_battlefield_by_hand(self):
        # Each floor's lines go a reach past its ends: 5 for the short hop, 12 for the full hop.
        # The platforms don't block: the main floor's full hop line goes through the side
        # platforms' height. The main floor (two lines, one floor) is dark, the side platforms
        # as picked, the top one light.
        got = self.flat(self.find(BATTLEFIELD))
        self.assertEqual(got, [
            (-73.4, 73.4, 10, DARK, 0), (-80.4, 80.4, 30, DARK, 1),
            (-62.6, -15, 37.2, BASE, 0), (-69.6, -8, 57.2, BASE, 1),
            (15, 62.6, 37.2, BASE, 0), (8, 69.6, 57.2, BASE, 1),
            (-23.8, 23.8, 64.4, LIGHT, 0), (-30.8, 30.8, 84.4, LIGHT, 1)])
        # In one GX_LINES batch, 2 pixels wide, with no depth test.
        (starts, start), vertices = self.m.draw()
        self.assertEqual((starts, start[1:]), (1, (GX_LINES, 12, 1)))
        self.assertTrue(all(v[2] == 0 for v in vertices))
        colors = []
        for _, _, color in self.dashes(vertices):
            if not colors or colors[-1] != color:
                colors.append(color)
        self.assertEqual(colors, [shaded(c, s) for s in (DARK, BASE, BASE, LIGHT) for c in (SH_COLOR, FH_COLOR)])

    def test_each_line_starts_and_ends_on_a_dash(self):
        # A floor of every width from 0.5 to 60, a reach of 0: each line is the floor's width,
        # once at least 2 (HOP_SHORTEST).
        for tenths in range(5, 600, 7):
            width = tenths / 10
            with self.subTest(width=width):
                self.m.stage([(-width / 2, 0, width / 2, 0, FLOOR, False)], GRKINDEXT_FD)
                self.m.find((10, 30), (0, 0))
                found = self.m.found()
                if width < hr.SHORTEST:
                    self.assertEqual(found, [])
                    continue
                self.assertEqual(len(found), 2)
                _, vertices = self.m.draw()
                pieces = self.dashes(vertices)
                # The short hop's dashes, then the full hop's.
                for (points, _, hop), (dash, every) in zip(found, PATTERNS):
                    gap = every - dash
                    count = len(hr.dashes(points, PATTERNS[hop]))
                    mine, pieces = pieces[:count], pieces[count:]
                    self.assertAlmostEqual(mine[0][0][0], -width / 2, delta=1e-3)
                    self.assertAlmostEqual(mine[-1][1][0], width / 2, delta=1e-3)
                    if len(mine) == 1:
                        # Too short for two dashes half a gap apart: one, the whole line.
                        self.assertLess(width, 2 * dash + gap / 2 + 1e-3)
                        continue
                    self.assertGreater(width, 2 * dash + gap / 2 - 1e-3)
                    for a, b, _ in mine:
                        self.assertAlmostEqual(b[0] - a[0], dash, delta=1e-3)
                    # Even gaps, never under half the pattern's. Over the whole line they stretch
                    # or shrink by at most half of every, or with a dash fewer (two dashes
                    # that would be too close), at most every and a half.
                    gaps = [n[0][0] - p[1][0] for p, n in zip(mine, mine[1:])]
                    self.assertLess(max(gaps) - min(gaps), 1e-3)
                    self.assertGreaterEqual(gaps[0], gap / 2 - 1e-3)
                    limit = every / 2 if len(gaps) > 1 else every * 1.5
                    self.assertLessEqual(abs(gaps[0] - gap) * len(gaps), limit + 1e-3)
                self.assertEqual(pieces, [])

    def test_lines_follow_ramps_and_their_dashes_bend_with_them(self):
        # Yoshi's Story's way: ramps down at each end of a flat middle. The lines follow the
        # floor up the reach's flat run past each end, then the ramps, then the middle.
        stage = [(-60, -5, -40, 0, FLOOR, False), (-40, 0, 40, 0, FLOOR, False), (40, 0, 60, -5, FLOOR, False),
                 (-60, -40, -60, -5, LEFT, False), (60, -5, 60, -40, RIGHT, False),
                 (60, -40, -60, -40, CEIL, False)]
        found = self.find(stage)
        self.assertEqual([(s, h) for _, s, h in found], [(DARK, 0), (DARK, 1)])
        self.assertPoints(found[0][0], [(-65, 5), (-60, 5), (-40, 10), (40, 10), (60, 5), (65, 5)])
        self.assertPoints(found[1][0], [(-72, 25), (-60, 25), (-40, 30), (40, 30), (60, 25), (72, 25)])
        # A dash over a corner is cut there: two pieces that meet at it.
        _, vertices = self.m.draw()
        pieces = self.dashes(vertices)
        corners = [(-60, 5), (-40, 10), (40, 10), (60, 5)]
        for corner in corners:
            ending = [p for p in pieces if math.dist(p[1], corner) < 1e-3]
            starting = [p for p in pieces if math.dist(p[0], corner) < 1e-3]
            self.assertEqual(len(ending), len(starting), corner)

    def test_fountains_lips_by_hand(self):
        # Fountain of Dreams' main floor from the ISO: the outer floor 0.624 up, short slopes
        # down to the middle at 0.003. The reach's flat run past each end is in line with the
        # outer floor, so it's one segment.
        lines = hr.stage_lines('GrIz.dat')
        h = (10, 30)
        found = self.find(lines, GRKINDEXT_IZUMI, h)
        main = [f for f in found if f[1] == DARK]
        self.assertEqual(len(main), 2)
        for (points, _, hop), up, reach in zip(main, h, self.REACHES):
            self.assertPoints(points, [(-63.348 - reach, .624 + up), (-53.584, .624 + up), (-51.261, .003 + up),
                                       (51.261, .003 + up), (53.584, .624 + up), (63.348 + reach, .624 + up)],
                              delta=.002)

    def test_walls_stop_the_drift(self):
        # A pillar from the floor up to 40, from x 30 to 35: the floor under it is inside, so the
        # floor is two, and neither one's lines go into the pillar.
        stage = [(-50, 0, 50, 0, FLOOR, False)] + block(30, 0, 35, 40)
        got = self.flat(self.find(stage, GRKINDEXT_FD))
        self.assertEqual(got, [(-55, 30, 10, DARK, 0), (-62, 30, 30, DARK, 1),
                               (35, 55, 10, DARK, 0), (35, 62, 30, DARK, 1),
                               (25, 40, 50, DARK, 0), (18, 47, 70, DARK, 1)])

    def test_something_overhead_cuts_the_line_under_it(self):
        # A block from y 5 to 8 over the middle: the hops from the floor under it bump it, so
        # the floor's lines stop at its sides; its own top gets lines.
        stage = [(-50, 0, 50, 0, FLOOR, False)] + block(-10, 5, 10, 8)
        got = self.flat(self.find(stage, GRKINDEXT_FD))
        self.assertEqual(got, [(-55, -10, 10, DARK, 0), (10, 55, 10, DARK, 0), (-62, -10, 30, DARK, 1),
                               (10, 62, 30, DARK, 1), (-15, 15, 18, DARK, 0), (-22, 22, 38, DARK, 1)])

    def test_a_floor_buried_in_the_stage_gets_no_lines(self):
        # A slab on the left of the floor (Pokémon Stadium's Grass and Rock put their ground
        # over the base stage's): the floor under it can't be stood on.
        stage = [(-50, 0, 50, 0, FLOOR, False)] + block(-50, -1, -30, 5)
        found = self.find(stage, GRKINDEXT_FD)
        floors = self.m.floors()
        self.assertEqual(len(floors), 2)
        self.assertPoints(floors[0][0], [(-30, 0), (50, 0)])  # Only the part out from under it.
        self.assertPoints(floors[1][0], [(-50, 5), (-30, 5)])
        self.assertEqual(self.flat(found), [(-30, 55, 10, DARK, 0), (-30, 62, 30, DARK, 1),
                                            (-55, -25, 15, DARK, 0), (-62, -18, 35, DARK, 1)])

    def test_side_platforms_lines_that_meet_are_one(self):
        # Dream Land's side platforms are 0.1 apart in height. Lines of one hop over them that
        # meet are drawn as one, halfway between, as Jigglypuff's do.
        stage = [(-80, 0, 80, 0, FLOOR, False), (-57.6, 27.2, -20, 27.2, FLOOR, True),
                 (20, 27.3, 57.6, 27.3, FLOOR, True)]
        got = self.flat(self.find(stage, GRKINDEXT_FD, reaches=(21, 32)))
        self.assertEqual(got, [(-101, 101, 10, DARK, 0), (-112, 112, 30, DARK, 1),
                               (-78.6, 78.6, 37.25, BASE, 0), (-89.6, 89.6, 57.25, BASE, 1)])
        # A reach that doesn't get them to meet leaves them two.
        got = self.flat(self.find(stage, GRKINDEXT_FD))
        self.assertEqual(got[2:], [(-62.6, -15, 37.2, BASE, 0), (-69.6, -8, 57.2, BASE, 1),
                                   (15, 62.6, 37.3, BASE, 0), (8, 69.6, 57.3, BASE, 1)])

    def test_randall_and_sunk_platforms_get_no_lines(self):
        # Yoshi's Story's line 0 is Randall, the cloud that circles the stage.
        stage = [(-30, 10, -10, 10, FLOOR, True), (-80, 0, 80, 0, FLOOR, False)]
        self.assertEqual(len(self.find(stage, GRKINDEXT_STORY)), 2)
        self.assertEqual(len(self.find(stage, GRKINDEXT_FD)), 4)
        # A platform less than SUNK_PLATFORM over the floor is inside the stage: Fountain's while
        # they're hidden. Not solid ground, so the floor's lines go through it.
        for y, count in ((.375, 2), (.99, 2), (1.5, 4)):
            with self.subTest(y=y):
                stage = [(-80, 0, 80, 0, FLOOR, False), (-80, -20, 80, -20, CEIL, False),
                         (-30, y, -10, y, FLOOR, True)]
                self.assertEqual(len(self.find(stage, GRKINDEXT_FD)), count)

    def test_lines_switched_off_count_for_nothing(self):
        # Pokémon Stadium's transformations switch their lines on and off: a block off, or
        # disabled in its flags, neither stands nor blocks.
        for off in (True, False):
            with self.subTest(off=off):
                stage = [(-50, 0, 50, 0, FLOOR, False)] + block(-10, 5, 10, 8)
                self.m.stage(stage, GRKINDEXT_FD)
                for i in range(1, 5):
                    x0, y0, x1, y1, kinds, _ = stage[i]
                    self.m.fn("TestLine", i, bits(x0), bits(y0), bits(x1), bits(y1), OFF if off else kinds | DISABLED)
                self.m.find(self.HEIGHTS, self.REACHES)
                self.assertEqual(self.flat(self.m.found()), [(-55, 55, 10, DARK, 0), (-62, 62, 30, DARK, 1)])


class PatternTests(Case):
    """Hop_Dashes in every pattern (T12): the hops' dashes, the double jumps' dots and groups,
    and the lowest laser's dash-dots, fitted to each line's ends."""
    # TestPattern's patterns: the hops', PeakDots' five, the lowest laser's (dot after each dash).
    PATTERNS = (pd.SHORT_HOP, pd.FULL_HOP, *pd.JUMP_DOTS, pd.LOWEST)
    POINTS = 0x80700000

    def pattern(self, points, which):
        """TestPattern's pieces for a line through points: [((x, y), (x, y))]."""
        self.m.cpu.mem_write(self.POINTS, struct.pack(f'>{2 * len(points)}f', *(v for p in points for v in p)))
        self.m.fifo.clear()
        count = self.m.fn("TestPattern", self.POINTS, len(points), which)
        vertices = []
        for at in range(0, len(self.m.fifo), 7):
            values = [v for _, v in self.m.fifo[at:at + 7]]
            vertices.append(struct.unpack('>2f', struct.pack('>2I', *values[:2])))
        self.assertEqual(len(vertices), count)
        return list(zip(vertices[::2], vertices[1::2]))

    def test_every_pattern_is_the_mirrors_and_marks_both_ends(self):
        for which, pattern in enumerate(self.PATTERNS):
            dot = pd.DOTS[0] if which == 7 else 0.0
            for tenths in range(3, 900, 13):
                width = tenths / 10
                for points in ([(-width / 2, 4.0), (width / 2, 4.0)],
                               [(0.0, 0.0), (width / 2, width / 4), (width, width / 4 - 1)]):
                    with self.subTest(pattern=which, width=width, bent=len(points)):
                        got = self.pattern(points, which)
                        wanted = hr.dashes(points, pattern, dot)
                        self.assertEqual(len(got), len(wanted))
                        for (a, b), (wa, wb) in zip(got, wanted):
                            self.assertPoints([a, b], [wa, wb], 2e-3)
                        self.assertPoints([got[0][0], got[-1][1]], [points[0], points[-1]], 2e-3)

    def test_groups_keep_their_dots_spacing_and_stretch_only_the_gaps(self):
        # Kirby's and Jigglypuff's later jumps: 2 to 5 dots 1.5 apart in each group, on a line
        # long enough for several groups.
        for which in range(3, 7):
            dash, every, group, apart = self.PATTERNS[which]
            with self.subTest(group=group):
                got = self.pattern([(0.0, 0.0), (97.3, 0.0)], which)
                self.assertEqual(len(got) % group, 0)
                starts = [a[0] for a, _ in got]
                for g in range(0, len(starts), group):
                    for i in range(1, group):
                        self.assertAlmostEqual(starts[g + i] - starts[g + i - 1], apart, delta=1e-3)
                self.assertAlmostEqual(got[-1][1][0], 97.3, delta=1e-3)
                for a, b in got:
                    self.assertAlmostEqual(b[0] - a[0], dash, delta=1e-3)
                firsts = starts[::group]
                spaces = [b - a for a, b in zip(firsts, firsts[1:])]
                self.assertLess(max(spaces) - min(spaces), 1e-3)
                self.assertLessEqual(abs(spaces[0] - every), every / 2)

    def test_a_line_too_short_for_two_groups_spreads_one_over_it(self):
        # Five dots over 12 units: one group, its dots spread from end to end.
        got = self.pattern([(0.0, 0.0), (12.0, 0.0)], 6)
        self.assertEqual([round(a[0], 3) for a, _ in got], [0, 2.875, 5.75, 8.625, 11.5])
        self.assertAlmostEqual(got[-1][1][0], 12, delta=1e-4)
        # A dash over a line shorter than it is the whole line.
        self.assertPoints(self.pattern([(0.0, 0.0), (2.0, 0.0)], 0)[0], [(0, 0), (2, 0)], 1e-4)

    def test_the_lowest_laser_s_dots_sit_halfway_across_each_gap(self):
        got = self.pattern([(0.0, 0.0), (100.0, 0.0)], 7)
        dashes, dots = got[0::2], got[1::2]
        self.assertEqual(len(dashes), len(dots) + 1)
        for (a, b), (c, d), (e, _) in zip(dashes, dots, dashes[1:]):
            self.assertAlmostEqual(b[0] - a[0], 8, delta=1e-3)
            self.assertAlmostEqual(d[0] - c[0], .5, delta=1e-3)
            self.assertAlmostEqual(c[0] - b[0], e[0] - d[0], delta=1e-3)
        self.assertAlmostEqual(dashes[-1][1][0], 100, delta=1e-3)


class LowestTests(Case):
    """HopLines_DrawLowest (T12): the lowest laser's lines only over each floor."""
    HEIGHT, COLOR = 5.1149, 2  # Fox's lowest laser, in Green (the color plus one is the row's).

    def lowest(self, height=HEIGHT, color=COLOR):
        self.m.fifo.clear()
        starts = self.m.fn("TestDrawLowest", bits(height), color)
        vertices = []
        for at in range(0, len(self.m.fifo), 7):
            values = [v for _, v in self.m.fifo[at:at + 7]]
            vertices.append((*struct.unpack('>2f', struct.pack('>2I', *values[:2])), tuple(values[3:])))
        return starts, vertices

    def test_every_legal_stage_s_lines_are_the_mirror_s(self):
        for filename, stage_id, form in STAGES:
            lines = hr.stage_lines(filename, hr.STADIUM_FORMS.get(form))
            with self.subTest(stage=filename, form=form):
                self.m.stage(lines, stage_id)
                starts, vertices = self.lowest()
                found = self.m.mirror((self.HEIGHT,), (0,))
                pairs = hr.vertices(found, (pd.LOWEST,), pd.DOTS[0])
                self.assertEqual((starts, len(vertices)), (1, 2 * len(pairs)))
                for (a, b), (wa, wb, shade, _) in zip(zip(vertices[::2], vertices[1::2]), pairs):
                    self.assertEqual((a[2], b[2]), (shaded(self.COLOR, shade),) * 2)
                    self.assertPoints([a[:2], b[:2]], [wa, wb])

    def test_on_battlefield_each_line_is_its_floor_s_width(self):
        self.m.stage(BATTLEFIELD, GRKINDEXT_BATTLE)
        _, vertices = self.lowest()
        ends = {}
        for x, y, _ in vertices:
            lo, hi = ends.get(round(y, 3), (x, x))
            ends[round(y, 3)] = (min(lo, x), max(hi, x))
        h = round(self.HEIGHT, 3)
        self.assertEqual({y: (round(lo, 3), round(hi, 3)) for y, (lo, hi) in ends.items()}, {
            h: (-68.4, 68.4), round(27.2 + self.HEIGHT, 3): (-57.6, 57.6), round(54.4 + self.HEIGHT, 3): (-18.8, 18.8)})

    def test_off_the_legal_stages_they_go_across(self):
        # As they did before T12 (DrawLowestLines): the main floor's, from blast zone to blast
        # zone (the probe's are at 240).
        self.m.stage(BATTLEFIELD, 0)
        starts, vertices = self.lowest()
        wanted = pd.dash_dots(-240, 240)
        self.assertEqual((starts, len(vertices)), (1, 2 * len(wanted)))
        self.assertEqual([round(x, 3) for x, _, _ in vertices], [round(v, 3) for d in wanted for v in d])
        self.assertTrue(all(abs(y - self.HEIGHT) < 1e-4 for _, y, _ in vertices))


class StageTests(Case):
    """Every legal stage, and each of Pokémon Stadium's forms, from the ISO."""
    KINDS = (FOX, FALCON, DK, PEACH, POPO, JIGGLYPUFF, MARTH, GAW, GANONDORF)

    def setUp(self):
        super().setUp()
        self.tops = jump_tops()

    def stages(self):
        for filename, stage_id, form in STAGES:
            yield filename, stage_id, form, hr.stage_lines(filename, hr.STADIUM_FORMS.get(form))

    def test_every_legal_stage_and_stadium_form_draws_the_mirrors_lines(self):
        for filename, stage_id, form, lines in self.stages():
            self.m.stage(lines, stage_id)
            for kind in self.KINDS:
                with self.subTest(stage=filename, form=form, kind=kind):
                    self.m.find(self.tops[kind], reaches(kind))
                    found = self.assertMirror(self.tops[kind], reaches(kind))
                    self.assertTrue(found)

    def test_no_line_goes_inside_the_stage_or_through_anything_solid(self):
        # Along every line, every quarter: the point isn't inside the stage, and nothing
        # solid crosses the way up to it from the floor its hop is from.
        for filename, stage_id, form, lines in self.stages():
            self.m.stage(lines, stage_id)
            mirror = hr.Hop([single(l) for l in lines], (0, 0), (0, 0))
            for kind in self.KINDS:
                heights = self.tops[kind]
                with self.subTest(stage=filename, form=form, kind=kind):
                    self.m.find(heights, reaches(kind))
                    for points, _, hop in self.m.found():
                        h = f32(bits(heights[hop]))
                        for (ax, ay), (bx, by) in zip(points, points[1:]):
                            steps = max(1, int((bx - ax) / .25))
                            for k in range(1, steps):
                                x = ax + (bx - ax) * k / steps
                                y = ay + (by - ay) * k / steps
                                self.assertFalse(mirror.inside(x, y), (x, y))
                                self.assertFalse(mirror.blocked(x, y - h + hr.ABOVE + .01, y - .01), (x, y))
            # And every floor can be stood on.
            for points, _ in self.m.floors():
                for (ax, ay), (bx, by) in zip(points, points[1:]):
                    m = ((ax + bx) / 2, (ay + by) / 2)
                    self.assertFalse(mirror.inside(m[0], m[1] + hr.ABOVE), (filename, form, m))

    def test_the_limits_are_twice_what_any_legal_stage_needs(self):
        limits = [self.m.fn("TestInfo", i) for i in range(5)]  # Solids, pieces, floors, lines, points.
        most = [0] * 5
        for filename, stage_id, form, lines in self.stages():
            self.m.stage(lines, stage_id)
            for kind in sorted(iso_data()):
                self.m.find(self.tops[kind], reaches(kind))
                counts = [self.m.work(i) for i in range(5)]
                most = [max(a, b) for a, b in zip(most, counts)]
        for limit, need in zip(limits, most):
            self.assertLessEqual(2 * need, limit, (limits, most))

    def test_fox_on_battlefield_by_hand(self):
        # Fox's short hop (25.07, 8.16 out) and full hop (46.15, 13.14 out) on Battlefield. Its
        # main floor runs to its ledges at 68.4, its platforms are 27.2 up from 57.6 to 20 out,
        # and the top one's 54.4 up and 18.8 out each way. All flat, nothing in the way. In
        # the order of the stage's lines: the main floor, the left, top and right platforms.
        lines = hr.stage_lines('GrNBa.dat')
        self.m.stage(lines, GRKINDEXT_BATTLE)
        self.m.find(self.tops[FOX], reaches(FOX))
        got = [(round(p[0][0], 2), round(p[-1][0], 2), round(p[0][1], 2), s, h) for p, s, h in self.m.found()]
        sh, fh = self.tops[FOX]
        self.assertEqual(got, [
            (-76.56, 76.56, round(sh, 2), DARK, 0), (-81.54, 81.54, round(fh, 2), DARK, 1),
            (-65.76, -11.84, round(27.2 + sh, 2), BASE, 0), (-70.74, -6.86, round(27.2 + fh, 2), BASE, 1),
            (-26.96, 26.96, round(54.4 + sh, 2), LIGHT, 0), (-31.94, 31.94, round(54.4 + fh, 2), LIGHT, 1),
            (11.84, 65.76, round(27.2 + sh, 2), BASE, 0), (6.86, 70.74, round(27.2 + fh, 2), BASE, 1)])

    def test_the_heaviest_stage_takes_little_time(self):
        # Pokémon Stadium's Fire form has the most lines in the way. Finding Jigglypuff's lines
        # there (she reaches farthest) takes under 150,000 instructions and drawing them under
        # 50,000 (this probe's sqrtf is slower than the game's): about 0.4 ms of the GameCube's
        # 486 MHz, once a frame for each fighter whose lines show. Battlefield's take a fifth.
        self.m.stage(hr.stage_lines('GrPs.dat', hr.STADIUM_FORMS['fire']), GRKINDEXT_PSTAD)
        self.m.find(self.tops[JIGGLYPUFF], reaches(JIGGLYPUFF), count=150000)
        self.m.fn("TestDraw", SH_COLOR, FH_COLOR, count=50000)
        self.m.stage(hr.stage_lines('GrNBa.dat'), GRKINDEXT_BATTLE)
        self.m.find(self.tops[JIGGLYPUFF], reaches(JIGGLYPUFF), count=20000)
        self.m.fn("TestDraw", SH_COLOR, FH_COLOR, count=25000)


if __name__ == "__main__":
    unittest.main()
