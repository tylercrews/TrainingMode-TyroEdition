"""Techchase Distances: a knocked down fighter's line along the floor to where its rolls stop,
the ticks at each option's spot, and after a missed tech its getup attack's spheres, the first
hit bright, with a ^ or v for the way it lies.

python tests/test_techchase_distances.py -v
Builds tests/techchase_distances_probe.c, which includes the production
src/techchase_distances_game.c, and runs it as PowerPC code. The fighters, the stage's floor
lines, the settings and the savestate restore serial are fixtures, and the GX FIFO writes and
Develop_DrawSphere calls are recorded, so this checks what the overlay asks the GPU to draw,
not the picture. It also checks src/techchase_distances_data.h and
docs/TECHCHASE-DISTANCES.md's table against scripts/techchase_distances.py, which reads
melee.iso at the repo root. It needs build/Start.dol.
"""
from pathlib import Path
import math
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
sys.path.insert(0, str(ROOT / "scripts"))
from unicorn import UC_HOOK_MEM_WRITE
from test_score_storage import NativeMachine
import techchase_distances as tcd

ELF = ROOT / "build/techchase-distances-test.elf"
ISO = ROOT / "melee.iso"
DOC = ROOT / "docs/TECHCHASE-DISTANCES.md"
FIFO = 0xCC008000
(LINKS, LINK, CREATES, LINES_GX_LINK, LINES_GX_PASS, DOWNBOUNDU, PASSIVE, WAIT, NANA_KIND, GX_LINES,
 LINE_WIDTH, LINE_ALPHA, CURRENT, HISTORY, SEE_THRU_CURRENT, SEE_THRU_HISTORY, TICK, MARK_GAP, MARK_WIDTH,
 MARK_HEIGHT, COLOR_COUNT, DAMAGEFALL, ROY) = range(23)
MARIO, FOX, FALCON, POPO, NANA, MEWTWO = 0, 1, 2, 10, 11, 16
RED, BLUE = 2, 4
FLOOR = 1
FLAT = [(-200, 0, 200, 0, FLOOR, -1, -1)]
# The Down states from DownBoundU (the face down ones are 8 later), and the techs from Passive.
BOUND, DOWN_WAIT, DAMAGE, STAND, ATTACK, FORWARD, BACK, SPOT = range(8)
IN_PLACE, TECH_F, TECH_B = range(3)


def build():
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/techchase_distances_probe.c", "-o", str(ELF)
    ], cwd=ROOT, check=True)


def bits(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def f32(word):
    return struct.unpack(">f", struct.pack(">I", word & 0xFFFFFFFF))[0]


def signed(word):
    return word - (1 << 32) if word >> 31 else word


ROWS = None


def rows():
    """scripts/techchase_distances.py's measure() of melee.iso, once."""
    global ROWS
    if ROWS is None:
        with open(ISO, "rb") as iso:
            ROWS = tcd.measure(iso)
    return ROWS


def capsules(kind, face, x, y, facing):
    """The spheres the overlay should draw for a missed tech's getup attack, as the header holds
    them: [(faint, radius, (x0, y0), (x1, y1))], each hitbox's frames joined into capsules."""
    samples = sorted(rows()[kind]["attack"][face], key=lambda s: (s[1], s[0]))
    first = tcd.hits(samples)[0]
    fixed = [(frame, hid, tcd.fixed(z), tcd.fixed(sy), tcd.fixed(r)) for frame, hid, z, sy, r in samples]
    out = []

    def at(s):
        return (x + facing * s[2] / tcd.UNIT, y + s[3] / tcd.UNIT)

    def joined(a, b):
        return a[1] == b[1] and b[0] == a[0] + 1
    for i, s in enumerate(fixed):
        faint = not first[0] <= s[0] <= first[1]
        if i + 1 < len(fixed) and joined(s, fixed[i + 1]):
            n = fixed[i + 1]
            out.append((faint, max(s[4], n[4]) / tcd.UNIT, at(s), at(n)))
        elif not (i > 0 and joined(fixed[i - 1], s)):
            out.append((faint, s[4] / tcd.UNIT, at(s), at(s)))
    return out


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
        self.lines(FLAT)

    def write(self, uc, access, address, size, value, data):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def fn(self, name, *args):
        return self.call(self.symbols[name], *args, count=100000000)

    def info(self, what):
        return signed(self.fn("TestInfo", what))

    def number(self, what):
        """A TestInfo float."""
        return f32(self.fn("TestInfo", what))

    def lines(self, stage):
        for i, (x0, y0, x1, y1, how, prev, nxt) in enumerate(stage):
            self.fn("TestLine", i, bits(x0), bits(y0), bits(x1), bits(y1), how, prev, nxt)
        self.fn("TestSet", 3, len(stage))

    def fighter(self, kind, x, y, state, frame=0, facing=1, ground=0, ply=0, ms=0, air=False, dead=False,
                invisible=False, present=True):
        self.fn("TestFighter", ply, ms, kind, bits(x), bits(y), state,
                int(present) | int(air) << 1 | int(dead) << 2 | int(invisible) << 3)
        self.fn("TestFighterMore", ply, ms, bits(facing), frame, ground)

    def down(self, sub, face=0):
        return self.info(DOWNBOUNDU) + face * 8 + sub

    def tech(self, which):
        return self.info(PASSIVE) + which

    def anchor(self, ply=0, ms=0):
        """(x, y, live, down, face, facing, line)."""
        a = [self.fn("TestAnchor", ply, ms, what) for what in range(7)]
        return f32(a[0]), f32(a[1]), a[2], a[3], a[4], signed(a[5]), signed(a[6])

    def draw(self, render_pass=None):
        """([(vertex count, shape, size, no_depth, [(x, y, z, rgba)])], [(radius, (x0, y0, z0),
        (x1, y1, z1), diffuse, ambient)]) of one GX callback."""
        self.fifo = []
        self.fn("TestGX", self.info(LINES_GX_PASS) if render_pass is None else render_pass)
        stream, batches = list(self.fifo), []
        for i in range(self.fn("TestBegins")):
            count, shape, size, no_depth = (self.fn("TestBegin", i, w) for w in range(4))
            vertices = []
            for _ in range(count):
                (s0, x), (s1, y), (s2, z) = stream[:3]
                rgba = tuple(value for _, value in stream[3:7])
                assert (s0, s1, s2) == (4, 4, 4) and all(s == 1 for s, _ in stream[3:7])
                vertices.append((f32(x), f32(y), f32(z), rgba))
                stream = stream[7:]
            batches.append((count, shape, size, no_depth, vertices))
        assert not stream, "every vertex belongs to a GFX_Start"
        spheres = []
        for i in range(self.fn("TestSpheres")):
            s = [f32(self.fn("TestSphere", i, w)) for w in range(7)]
            spheres.append((s[0], tuple(s[1:4]), tuple(s[4:7]), self.fn("TestSphere", i, 7),
                            self.fn("TestSphere", i, 8)))
        return batches, spheres

    def color(self, value, alpha):
        rgba = self.fn("TestPalette", value)
        return tuple(c * alpha // 255 for c in (rgba >> 24, rgba >> 16 & 255, rgba >> 8 & 255)) + (alpha,)

    def rgb(self, value):
        return self.fn("TestPalette", value) & 0xFFFFFF00


def pairs(vertices):
    """GX_LINES vertices' (x, y) as segments, rounded."""
    xy = [(round(v[0], 3), round(v[1], 3)) for v in vertices]
    return [(xy[i], xy[i + 1]) for i in range(0, len(xy), 2)]


class TechchaseDistancesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def lines(self, ends, x, y=0.0):
        """The segments a flat floor's line should be: the left walk, the right walk, then the
        ticks at the left end, the start and the right end."""
        left, right = ends
        t = self.m.number(TICK)
        segments = [((x, y), (left, y)), ((x, y), (right, y))]
        segments += [((p, y - t), (p, y + t)) for p in (left, x, right)]
        return [tuple((round(a, 3), round(b, 3)) for a, b in seg) for seg in segments]

    def assert_segments(self, got, want):
        self.assertEqual(len(got), len(want))
        for g, w in zip(got, want):
            for gp, wp in zip(g, w):
                for gv, wv in zip(gp, wp):
                    self.assertAlmostEqual(gv, wv, places=2)

    def test_header_and_doc_match_the_script(self):
        self.assertEqual((ROOT / "src/techchase_distances_data.h").read_text(encoding="utf-8"), tcd.header(rows()))
        doc = DOC.read_text(encoding="utf-8")
        for line in tcd.markdown(rows()):
            self.assertIn(line, doc)

    def test_it_draws_behind_the_fighters_from_one_gx_link_made_once_a_match(self):
        m = self.m
        self.assertEqual((m.info(LINKS), m.info(LINK), m.info(CREATES)), (1, m.info(LINES_GX_LINK), 1))
        m.fn("TestMatchStart")  # Again in the same match: nothing new.
        self.assertEqual(m.info(CREATES), 1)
        m.fn("TestSceneChange")
        m.fn("TestMatchStart")
        self.assertEqual(m.info(CREATES), 2)
        m.fighter(MARIO, 10, 0, m.tech(TECH_F))
        self.assertEqual(m.draw(m.info(LINES_GX_PASS) + 1), ([], []))  # Only its pass.
        self.assertEqual(len(m.draw()[0]), 1)

    def test_a_tech_draws_the_tech_rolls_and_in_place_from_where_it_landed(self):
        m = self.m
        m.fighter(FALCON, 10, 0, m.tech(TECH_F))
        batches, spheres = m.draw()
        forward, back = rows()[FALCON]["tech"]
        self.assertEqual(spheres, [])
        (count, shape, size, no_depth, vertices), = batches
        self.assertEqual((count, shape, size, no_depth), (len(vertices), m.info(GX_LINES), m.info(LINE_WIDTH), 1))
        self.assert_segments(pairs(vertices), self.lines((10 - back, 10 + forward), 10))
        self.assertEqual({v[3] for v in vertices}, {m.color(RED, m.info(LINE_ALPHA))})
        self.assertEqual({v[2] for v in vertices}, {0.0})
        # The roll moves it; the lines stay where it landed, through the whole roll.
        for frame, x in ((1, 10.5), (20, 30)):
            m.fighter(FALCON, x, 0, m.tech(TECH_F), frame=frame)
            self.assert_segments(pairs(m.draw()[0][0][4]), self.lines((10 - back, 10 + forward), 10))
        m.fighter(FALCON, 52, 0, m.info(WAIT))  # The roll's over.
        self.assertEqual(m.draw(), ([], []))
        self.assertFalse(m.anchor()[2])

    def test_facing_left_mirrors_the_rolls(self):
        m = self.m
        m.fighter(FALCON, 10, 0, m.tech(IN_PLACE), facing=-1)
        forward, back = rows()[FALCON]["tech"]
        self.assertNotAlmostEqual(forward, back, places=1)
        self.assert_segments(pairs(m.draw()[0][0][4]), self.lines((10 - forward, 10 + back), 10))

    def test_a_tech_seen_after_its_first_frame_isnt_drawn(self):
        m = self.m
        m.fighter(MARIO, 10, 0, m.tech(TECH_B), frame=3)  # Turned on mid-roll.
        self.assertEqual(m.draw(), ([], []))
        m.fighter(MARIO, 0, 0, m.tech(TECH_B), frame=4)
        self.assertEqual(m.draw(), ([], []))
        # A new tech that starts while it's on is drawn.
        m.fighter(MARIO, 0, 0, m.info(DAMAGEFALL), air=True)
        m.draw()
        m.fighter(MARIO, -3, 0, m.tech(TECH_B))
        m.draw()
        self.assertEqual(m.anchor()[:3], (-3, 0, 1))
        # The same state with a lower frame is a new one: placed again at frame 0, else gone.
        m.fighter(MARIO, -20, 0, m.tech(TECH_B), frame=10)
        m.draw()
        m.fighter(MARIO, 5, 0, m.tech(TECH_B), frame=2)
        self.assertEqual(m.draw(), ([], []))

    def test_drawing_twice_in_a_frame_or_paused_changes_nothing(self):
        m = self.m
        m.fighter(MARIO, 10, 0, m.tech(TECH_F))
        first = m.draw()
        self.assertEqual(m.draw(), first)
        m.fighter(MARIO, 14, 0, m.tech(TECH_F), frame=6)
        self.assertEqual(m.draw()[0][0][4], first[0][0][4])
        self.assertEqual(m.draw()[0][0][4], first[0][0][4])

    def test_a_savestate_load_or_another_fighter_starts_over(self):
        m = self.m
        m.fighter(MARIO, 10, 0, m.tech(TECH_F))
        m.draw()
        m.fn("TestSet", 2, 1)  # A savestate restore.
        m.fighter(MARIO, 14, 0, m.tech(TECH_F), frame=6)
        self.assertEqual(m.draw(), ([], []))

    def test_a_missed_tech_draws_the_getup_rolls_and_the_getup_attack(self):
        m = self.m
        for face in (0, 1):
            m.fighter(FOX, 10, 0, m.down(BOUND, face), facing=-1)
            batches, spheres = m.draw()
            forward, back = rows()[FOX]["getup"][face]
            (count, shape, size, no_depth, vertices), = batches
            segments = pairs(vertices)
            self.assert_segments(segments[:5], self.lines((10 - forward, 10 + back), 10))
            # The ^ (face up) or v (face down) above the spheres.
            top = max(tcd.fixed(y) + tcd.fixed(r) for _, _, _, y, r in rows()[FOX]["attack"][face]) / tcd.UNIT
            gap, width, height = (m.number(w) for w in (MARK_GAP, MARK_WIDTH, MARK_HEIGHT))
            low = top + gap
            tip, ends = (low + height, low) if face == 0 else (low, low + height)
            self.assert_segments(segments[5:], [((10 - width, ends), (10, tip)), ((10, tip), (10 + width, ends))])
            want = capsules(FOX, face, 10, 0, -1)
            self.assertEqual(len(spheres), len(want))
            # The later hits' faint ones first, then the first hit's bright over them.
            ordered = sorted(want, key=lambda c: not c[0])
            for got, (faint, radius, a, b) in zip(spheres, ordered):
                self.assertAlmostEqual(got[0], radius, places=4)
                for g, w in zip(got[1][:2] + got[2][:2], a + b):
                    self.assertAlmostEqual(g, w, places=3)
                self.assertEqual((got[1][2], got[2][2]), (0, 0))
                alpha = m.info(HISTORY) if faint else m.info(CURRENT)
                self.assertEqual(got[3], m.rgb(RED) | alpha)
                self.assertEqual(got[4], 0)
            self.assertTrue(any(c[0] for c in want) and any(not c[0] for c in want))

    def test_see_thru_draws_the_spheres_at_the_translucent_trails_alphas(self):
        m = self.m
        m.fn("TestSet", 1, 1)
        m.fighter(MARIO, 0, 0, m.down(DOWN_WAIT))
        alphas = {s[3] & 0xFF for s in m.draw()[1]}
        self.assertEqual(alphas, {m.info(SEE_THRU_CURRENT), m.info(SEE_THRU_HISTORY)})

    def test_mewtwos_one_long_hit_is_all_bright(self):
        m = self.m
        m.fighter(MEWTWO, 0, 0, m.down(DOWN_WAIT, 1))
        spheres = m.draw()[1]
        self.assertEqual(len(spheres), len(capsules(MEWTWO, 1, 0, 0, 1)))
        self.assertEqual({s[3] & 0xFF for s in spheres}, {m.info(CURRENT)})

    def test_lying_follows_the_fighter_and_the_getup_stays_where_it_got_up(self):
        m = self.m
        m.fighter(MARIO, 10, 0, m.down(BOUND, 1))
        m.draw()
        m.fighter(MARIO, 14, 0, m.down(DAMAGE, 1), facing=-1)  # Hit while down: pushed and turned.
        m.draw()
        self.assertEqual(m.anchor(), (14, 0, 1, 1, 1, -1, 0))
        m.fighter(MARIO, 15, 0, m.down(FORWARD, 1), facing=-1)  # The getup roll.
        m.draw()
        self.assertEqual(m.anchor()[:3], (14, 0, 1))
        m.fighter(MARIO, 30, 0, m.down(FORWARD, 1), frame=20, facing=-1)
        batches, spheres = m.draw()
        forward, back = rows()[MARIO]["getup"][1]
        self.assert_segments(pairs(batches[0][4])[:5], self.lines((14 - forward, 14 + back), 14))
        self.assertEqual(len(spheres), len(capsules(MARIO, 1, 14, 0, -1)))
        m.fighter(MARIO, 52, 0, m.info(WAIT), facing=-1)
        self.assertEqual(m.draw(), ([], []))

    def test_a_getup_without_the_knockdown_before_it_isnt_drawn(self):
        m = self.m
        m.fighter(MARIO, 10, 0, m.down(ATTACK))
        self.assertEqual(m.draw(), ([], []))
        # A tech's anchor doesn't carry into a getup either.
        m.fighter(MARIO, 10, 0, m.tech(IN_PLACE))
        m.draw()
        m.fighter(MARIO, 10, 0, m.down(STAND))
        self.assertEqual(m.draw(), ([], []))

    def test_the_rolls_stop_at_the_floors_end_and_follow_its_slopes(self):
        m = self.m
        # A platform alone: both rolls stop at its ends.
        m.lines([(-20, 30, 20, 30, FLOOR, -1, -1)])
        m.fighter(MARIO, 0, 30, m.tech(IN_PLACE))
        self.assert_segments(pairs(m.draw()[0][0][4]), self.lines((-20, 20), 0, 30))
        # Flat floor then a slope up to the right (3, 4, 5) and a wall: the right roll walks 10 to
        # the slope's foot, then the rest of its 44 up the slope, and the left one goes 44 back.
        m.lines([(-100, 0, 0, 0, FLOOR, -1, 1), (0, 0, 30, 40, FLOOR, 0, 2), (30, 40, 30, 100, 0, 1, -1)])
        m.fighter(MARIO, -10, 0, m.tech(TECH_F))
        t = m.number(TICK)
        end = (34 * 0.6, 34 * 0.8)
        want = [((-10, 0), (-54, 0)), ((-10, 0), (0, 0)), ((0, 0), end),
                ((-54, -t), (-54, t)), ((-10, -t), (-10, t)), ((end[0], end[1] - t), (end[0], end[1] + t))]
        self.assert_segments(pairs(m.draw()[0][0][4]), want)
        # The slope's top is a wall's foot, not a floor: a longer roll stops there.
        m.fighter(MARIO, 0, 0, m.down(DOWN_WAIT), facing=1, ground=1)
        m.lines([(-100, 0, 0, 0, FLOOR, -1, 1), (0, 0, 3, 4, FLOOR, 0, 2), (3, 4, 3, 100, 0, 1, -1)])
        segments = pairs(m.draw()[0][0][4])
        self.assertEqual(segments[:2], [((0, 0), (-38.5, 0)), ((0, 0), (3, 4))])  # No corner at the start.
        # Off any floor line (a line that's gone): flat at the fighter's height.
        m.fighter(MARIO, 5, 7, m.tech(IN_PLACE), ground=-1)
        m.draw()
        m.fighter(MARIO, 5, 7, m.down(BOUND), ground=-1)
        forward, back = rows()[MARIO]["getup"][0]
        self.assert_segments(pairs(m.draw()[0][0][4])[:5], self.lines((5 - back, 5 + forward), 5, 7))

    def test_off_invisible_dead_or_in_the_air_draws_nothing(self):
        m = self.m
        m.fighter(MARIO, 10, 0, m.down(DOWN_WAIT))
        self.assertEqual(len(m.draw()[0]), 1)
        m.fighter(MARIO, 10, 0, m.down(DOWN_WAIT), invisible=True)  # Techchase's Tech Invisibility.
        self.assertEqual(m.draw(), ([], []))
        self.assertTrue(m.anchor()[2])  # Still followed, so it shows once it's visible.
        for how in (dict(dead=True), dict(air=True)):
            m.fighter(MARIO, 10, 0, m.down(DOWN_WAIT), **how)
            self.assertEqual(m.draw(), ([], []))
        m.fighter(MARIO, 10, 0, m.down(DOWN_WAIT))
        m.fn("TestSet", 0, 0)  # Off forgets it.
        self.assertEqual(m.draw(), ([], []))
        self.assertFalse(m.anchor()[2])
        m.fn("TestSet", 0, BLUE)
        batches, spheres = m.draw()
        self.assertEqual(batches[0][4][0][3], m.color(BLUE, m.info(LINE_ALPHA)))
        self.assertEqual({s[3] & 0xFFFFFF00 for s in spheres}, {m.rgb(BLUE)})
        m.fn("TestSet", 0, m.info(COLOR_COUNT))  # Not a color.
        self.assertEqual(m.draw(), ([], []))

    def test_a_missed_techs_bounce_is_drawn_though_the_game_flags_it_airborne(self):
        """DownBound's bounce is flagged airborne from frame 1 to 4 until frame 21 (Slippi replays),
        but the fighter stays on the floor, sliding along it: the lines follow it all the way."""
        m = self.m
        forward, back = rows()[FOX]["getup"][0]
        for frame, x, air in ((0, 10, False), (3, 12, False), (4, 14, True), (21, 30, True), (22, 31, False)):
            m.fighter(FOX, x, 0, m.down(BOUND), frame=frame, air=air)
            batches, spheres = m.draw()
            self.assert_segments(pairs(batches[0][4])[:5], self.lines((x - back, x + forward), x))
            self.assertEqual(len(spheres), len(capsules(FOX, 0, x, 0, 1)))
            self.assertEqual(m.anchor()[:4], (x, 0, 1, 1))
        # Face down too, and the getup after it is still drawn from where it lay.
        m.fighter(FOX, 40, 0, m.down(BOUND, 1), frame=10, air=True)
        self.assertEqual(len(m.draw()[0]), 1)
        m.fighter(FOX, 41, 0, m.down(ATTACK, 1))
        m.draw()
        self.assertEqual(m.anchor()[:5], (40, 0, 1, 1, 1))
        # Knocked off the floor while down (DownDamage), or anything else in the air: nothing.
        for sub in (DAMAGE, DOWN_WAIT):
            m.fighter(FOX, 40, 0, m.down(sub), frame=5, air=True)
            self.assertEqual(m.draw(), ([], []))
            self.assertFalse(m.anchor()[2])

    def test_every_port_and_nana_get_theirs(self):
        m = self.m
        m.fighter(POPO, -30, 0, m.down(DOWN_WAIT), ply=3)
        m.fighter(NANA, 30, 0, m.tech(IN_PLACE), ply=3, ms=1)
        batches, spheres = m.draw()
        self.assertEqual(len(batches), 2)
        self.assertEqual(len(spheres), len(capsules(POPO, 0, -30, 0, 1)))
        self.assertEqual(m.anchor(3, 1)[:4], (30, 0, 1, 0))
        # A second fighter that isn't Nana (Zelda's or Sheik's other form) is skipped.
        m.fighter(MARIO, 30, 0, m.tech(IN_PLACE), ply=3, ms=1)
        self.assertEqual(len(m.draw()[0]), 1)
        self.assertFalse(m.anchor(3, 1)[2])

    def test_every_character_has_a_row_and_nana_shares_popos(self):
        table = rows()
        self.assertEqual(sorted(table), list(range(self.m.info(ROY) + 1)))
        self.assertIs(table[NANA], table[POPO])
        for kind, row in table.items():
            self.assertTrue(all(d > 10 for d in row["tech"]), kind)
            self.assertTrue(all(d > 10 for pair in row["getup"] for d in pair), kind)
            self.assertTrue(all(row["attack"]), kind)


if __name__ == "__main__":
    unittest.main()
