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
 LINE_WIDTH, LINE_ALPHA, CURRENT, FAINT, SEE_THRU_CURRENT, SEE_THRU_FAINT, TICK, MARK_GAP, MARK_WIDTH,
 MARK_HEIGHT, COLOR_COUNT, DAMAGEFALL, ROY, TRAIL_HISTORY, SEE_THRU_TRAIL_HISTORY) = range(25)
MARIO, FOX, FALCON, POPO, NANA, PIKACHU, MEWTWO, FALCO = 0, 1, 2, 10, 11, 12, 16, 22
RED, BLUE = 2, 4
FLOOR = 1
FLAT = [(-200, 0, 200, 0, FLOOR, -1, -1)]
# The Down states from DownBoundU (the face down ones are 8 later), and the techs from Passive.
BOUND, DOWN_WAIT, DAMAGE, STAND, ATTACK, FORWARD, BACK, SPOT = range(8)
IN_PLACE, TECH_F, TECH_B = range(3)
# Knockback slides from Slippi replays, as the game ran them: a missed tech's bounce frame by frame
# (its state frame, x, knockback x and y, and whether the game called it airborne), and where the
# slide stopped, on a flat floor. Falco lands face up (airborne on frames 3 to 21), Fox face down
# (2 to 21).
BOUNCES = [
    (FALCO, 0, 27.9334, [
        (0, -19.0456, 2.40233302, 0), (1, -16.7232, 2.3223331, 0), (2, -14.4809, 2.24233317, 0),
        (3, -12.2896, 2.19133329, 1), (4, -10.1492, 2.14033318, 1), (5, -8.0599, 2.08933306, 1),
        (6, -6.0216, 2.03833294, 1), (7, -4.0342, 1.98733294, 1), (8, -2.0979, 1.93633294, 1),
        (9, -0.2126, 1.88533294, 1), (10, 1.6218, 1.83433294, 1), (11, 3.4051, 1.78333294, 1),
        (12, 5.1374, 1.73233294, 1), (13, 6.8188, 1.68133295, 1), (14, 8.4491, 1.63033295, 1),
        (15, 10.0284, 1.57933295, 1), (16, 11.5568, 1.52833295, 1), (17, 13.0341, 1.47733295, 1),
        (18, 14.4604, 1.42633295, 1), (19, 15.8358, 1.37533295, 1), (20, 17.1601, 1.32433295, 1),
        (21, 18.4334, 1.27333295, 1), (22, 19.6268, 1.19333279, 0), (23, 20.7401, 1.11333275, 0),
        (24, 21.7734, 1.03333271, 0), (25, 22.7268, 0.953332782, 0)]),
    (FOX, 1, -83.0918, [
        (0, -63.88, -1.47207093, 0), (1, -65.2721, -1.39207089, 0), (2, -66.6131, -1.34107089, 1),
        (3, -67.9032, -1.29007089, 1), (4, -69.1423, -1.23907089, 1), (5, -70.3303, -1.18807089, 1),
        (6, -71.4674, -1.13707089, 1), (7, -72.5535, -1.0860709, 1), (8, -73.5886, -1.0350709, 1),
        (9, -74.5726, -0.984070897, 1), (10, -75.5057, -0.933070898, 1), (11, -76.3878, -0.882070899, 1),
        (12, -77.2188, -0.8310709, 1), (13, -77.9989, -0.780070901, 1), (14, -78.728, -0.729070902, 1),
        (15, -79.406, -0.678070903, 1), (16, -80.0331, -0.627070904, 1), (17, -80.6092, -0.576070905, 1),
        (18, -81.1343, -0.525070906, 1), (19, -81.6083, -0.474070907, 1), (20, -82.0314, -0.423070908, 1),
        (21, -82.4035, -0.372070909, 1), (22, -82.6955, -0.292070895, 0), (23, -82.9076, -0.212070912, 0),
        (24, -83.0397, -0.132070914, 0), (25, -83.0918, -0.0520709269, 0)]),
]
# Fox teching in place with knockback still on (a replay's): where it landed, the knockback, and
# where it slid to.
TECH_SLIDE = (FOX, -53.4276, -2.05579543, -78.8225)


COMMON = None
FRICTION = {}


def common():
    """PlCo.dat's ftCommonData 0x200 (the ground friction's multiplier) and 0x204 (the knockback
    decay), from melee.iso."""
    global COMMON
    if COMMON is None:
        with open(ISO, "rb") as iso:
            body, roots = tcd.f.archive(tcd.f.read_file(iso, "PlCo.dat"))
        at = tcd.f.u32(body, roots["ftLoadCommonData"])
        COMMON = (tcd.f.f32(body, at + 0x200), tcd.f.f32(body, at + 0x204))
    return COMMON


def friction(kind):
    """A character's ground friction, from melee.iso."""
    if kind not in FRICTION:
        with open(ISO, "rb") as iso:
            co = tcd.f.archive(tcd.f.read_file(iso, "PlCo.dat"))
            FRICTION[kind] = tcd.tr.Fighter(iso, tcd.jt.CAST[kind], kind, co).a["ground_friction"]
    return FRICTION[kind]


def ground_slide(speed, friction_now):
    """How far a ground speed slides before friction stops it, as the game slows it: friction off
    each frame, moving at what's left."""
    total = 0.0
    while True:
        speed = f32(bits(speed - friction_now))  # In single precision, as the game's.
        if speed <= 0:
            return total
        total += speed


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
                invisible=False, present=True, kb=(0, 0), ground_kb=0, friction=0):
        """kb is the knockback, ground_kb the ground speed it's kept as on the ground (0 just
        landed, or in the air) and friction the character's ground friction."""
        self.fn("TestFighter", ply, ms, kind, bits(x), bits(y), state,
                int(present) | int(air) << 1 | int(dead) << 2 | int(invisible) << 3)
        self.fn("TestFighterMore", ply, ms, bits(facing), frame, ground)
        self.fn("TestFighterSlide", ply, ms, bits(kb[0]), bits(kb[1]), bits(ground_kb), bits(friction))

    def down(self, sub, face=0):
        return self.info(DOWNBOUNDU) + face * 8 + sub

    def tech(self, which):
        return self.info(PASSIVE) + which

    def anchor(self, ply=0, ms=0):
        """(x, y, live, down, face, facing, line)."""
        a = [self.fn("TestAnchor", ply, ms, what) for what in range(7)]
        return f32(a[0]), f32(a[1]), a[2], a[3], a[4], signed(a[5]), signed(a[6])

    def rolls(self, ply=0, ms=0):
        """Whose getup rolls the anchor draws: 0 face up's, 1 face down's."""
        return self.fn("TestAnchor", ply, ms, 7)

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
            forward, back = rows()[FOX]["getup"][1]  # A roll out of the bounce is the face-down one.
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
                alpha = m.info(FAINT) if faint else m.info(CURRENT)
                self.assertEqual(got[3], m.rgb(RED) | alpha)
                self.assertEqual(got[4], 0)
            self.assertTrue(any(c[0] for c in want) and any(not c[0] for c in want))

    def test_see_thru_draws_the_spheres_at_the_translucent_trails_alphas(self):
        m = self.m
        m.fn("TestSet", 1, 1)
        m.fighter(MARIO, 0, 0, m.down(DOWN_WAIT))
        alphas = {s[3] & 0xFF for s in m.draw()[1]}
        self.assertEqual(alphas, {m.info(SEE_THRU_CURRENT), m.info(SEE_THRU_FAINT)})

    def test_its_alphas(self):
        """The line almost solid, and the later hits a little more opaque than the trails'
        history, which was a little too faint to read; the first hit is the trails' own."""
        m = self.m
        self.assertGreaterEqual(m.info(LINE_ALPHA), 230)
        self.assertLess(m.info(LINE_ALPHA), 255)
        for faint, history in ((FAINT, TRAIL_HISTORY), (SEE_THRU_FAINT, SEE_THRU_TRAIL_HISTORY)):
            self.assertGreater(m.info(faint), m.info(history))
            self.assertLessEqual(m.info(faint), m.info(history) + 20)  # Just a little.
        self.assertLess(m.info(FAINT), m.info(CURRENT))
        self.assertLess(m.info(SEE_THRU_FAINT), m.info(SEE_THRU_CURRENT))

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
        # Rolling, so no getup attack or mark: just the line and ticks.
        self.assert_segments(pairs(batches[0][4]), self.lines((14 - forward, 14 + back), 14))
        self.assertEqual(spheres, [])
        m.fighter(MARIO, 52, 0, m.info(WAIT), facing=-1)
        self.assertEqual(m.draw(), ([], []))

    def test_getting_up_some_other_way_drops_the_getup_attack(self):
        """Once it stands or rolls, the getup attack's spheres and the ^ or v above them go, since
        they'd only be in the way; the line and ticks stay. The getup attack keeps them all."""
        m = self.m
        forward, back = rows()[MARIO]["getup"][0]
        lying = len(capsules(MARIO, 0, 10, 0, 1))
        for sub in (STAND, FORWARD, BACK, ATTACK):
            with self.subTest(sub=sub):
                m.fighter(MARIO, 10, 0, m.down(DOWN_WAIT))
                batches, spheres = m.draw()
                self.assertEqual((len(pairs(batches[0][4])), len(spheres)), (7, lying))  # The mark too.
                for frame in (0, 5):
                    m.fighter(MARIO, 10, 0, m.down(sub), frame=frame)
                    batches, spheres = m.draw()
                    segments = pairs(batches[0][4])
                    self.assert_segments(segments[:5], self.lines((10 - back, 10 + forward), 10))
                    want = (7, lying) if sub == ATTACK else (5, 0)
                    self.assertEqual((len(segments), len(spheres)), want)
                m.fighter(MARIO, 10, 0, m.info(WAIT))
                self.assertEqual(m.draw(), ([], []))
        # A jab reset's stand, face down, too.
        m.fighter(MARIO, 10, 0, m.down(SPOT, 1))
        self.assertTrue(m.draw()[1])
        m.fighter(MARIO, 10, 0, m.down(STAND, 1))
        batches, spheres = m.draw()
        self.assertEqual((len(pairs(batches[0][4])), spheres), (5, []))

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

    def test_a_roll_out_of_the_bounce_is_the_face_down_roll(self):
        """ftCo_Down_CheckInput takes the face-up rolls only from DownWaitU, so a roll held
        through a face-up bounce is the face-down one; once it lies there they're face up's."""
        m = self.m
        up, down = rows()[PIKACHU]["getup"]
        self.assertGreater(up[0] - down[0], 5)
        m.fighter(PIKACHU, 0, 0, m.down(BOUND))
        batches, spheres = m.draw()
        self.assert_segments(pairs(batches[0][4])[:5], self.lines((-down[1], down[0]), 0))
        self.assertEqual(len(spheres), len(capsules(PIKACHU, 0, 0, 0, 1)))  # Its getup attack's face up's.
        self.assertEqual((m.anchor()[4], m.rolls()), (0, 1))
        m.fighter(PIKACHU, 1, 0, m.down(FORWARD, 1))  # Rolling out of it: DownFowardD.
        self.assert_segments(pairs(m.draw()[0][0][4])[:5], self.lines((-down[1], down[0]), 0))
        # Lying there, then rolling from it: the face-up rolls.
        m.fighter(PIKACHU, 0, 0, m.down(BOUND))
        m.draw()
        m.fighter(PIKACHU, 0, 0, m.down(DOWN_WAIT))
        self.assert_segments(pairs(m.draw()[0][0][4])[:5], self.lines((-up[1], up[0]), 0))
        m.fighter(PIKACHU, -1, 0, m.down(BACK))
        self.assert_segments(pairs(m.draw()[0][0][4])[:5], self.lines((-up[1], up[0]), 0))
        self.assertEqual(m.rolls(), 0)
        # Pushed on the frame the bounce ends, it goes through DownWaitU into the face-up roll at
        # once: drawn as the roll it's doing.
        m.fighter(PIKACHU, 0, 0, m.down(BOUND))
        m.draw()
        m.fighter(PIKACHU, 1, 0, m.down(FORWARD))
        self.assert_segments(pairs(m.draw()[0][0][4])[:5], self.lines((-up[1], up[0]), 0))
        # Face down, they're all face down's.
        for sub in (BOUND, DOWN_WAIT, BACK):
            m.fighter(PIKACHU, 0, 0, m.down(sub, 1))
            m.draw()
            self.assertEqual(m.rolls(), 1)

    def test_the_lines_go_where_the_knockback_slide_stops(self):
        """Replays' missed techs: from every frame of the bounce (airborne or not), the anchor is
        where the slide really stopped. A tech's slide carries on through it too."""
        m = self.m
        x200, decay = common()
        m.fn("TestSet", 5, bits(x200))
        m.fn("TestSet", 6, bits(decay))
        for kind, face, rest, frames in BOUNCES:
            for frame, x, kb, air in frames:
                m.fighter(kind, x, 0, m.down(BOUND, face), frame=frame, air=bool(air), kb=(kb, 0),
                          ground_kb=0 if air else kb, friction=friction(kind))
                batches, spheres = m.draw()
                self.assertAlmostEqual(m.anchor()[0], rest, delta=0.01, msg=(kind, frame))
                # The getup in place is there, and the getup attack around it.
                self.assertIn(round(rest, 1), {round(v[0], 1) for v in batches[0][4]})
                want = capsules(kind, face, m.anchor()[0], 0, 1)
                self.assertAlmostEqual(spheres[0][1][0], sorted(want, key=lambda c: not c[0])[0][2][0], places=3)
        kind, x, kb, rest = TECH_SLIDE
        forward, back = rows()[kind]["tech"]
        m.fighter(kind, x, 0, m.tech(IN_PLACE), kb=(kb, -0.5), friction=friction(kind))  # Just landed: kb's x.
        m.draw()
        self.assertAlmostEqual(m.anchor()[0], rest, delta=0.01)
        for frame in (1, 10):  # Kept there as it slides.
            m.fighter(kind, x - 2 * frame, 0, m.tech(IN_PLACE), frame=frame, kb=(kb / 2, 0), ground_kb=kb / 2,
                      friction=friction(kind))
            self.assert_segments(pairs(m.draw()[0][0][4]), self.lines((rest - back, rest + forward), rest))

    def test_the_slide_stops_at_the_floors_end_and_takes_the_floors_friction(self):
        m = self.m
        f = friction(FOX)
        m.fighter(FOX, 0, 0, m.down(DOWN_WAIT), kb=(1.5, 0), ground_kb=1.5, friction=f)
        m.draw()
        self.assertAlmostEqual(m.anchor()[0], ground_slide(1.5, f), delta=0.01)
        m.fighter(FOX, 0, 0, m.down(DOWN_WAIT), kb=(-1.5, 0), ground_kb=-1.5, friction=f)  # Going left.
        m.draw()
        self.assertAlmostEqual(m.anchor()[0], -ground_slide(1.5, f), delta=0.01)
        m.fn("TestSet", 4, bits(0.5))  # A slippery floor, or ftCommonData's multiplier: half the friction.
        m.draw()
        self.assertAlmostEqual(m.anchor()[0], -ground_slide(1.5, f * 0.5), delta=0.02)
        m.fn("TestSet", 4, bits(1))
        m.fn("TestSet", 5, bits(0.5))
        m.draw()
        self.assertAlmostEqual(m.anchor()[0], -ground_slide(1.5, f * 0.5), delta=0.02)
        m.fn("TestSet", 5, bits(1))
        # A platform: it slides off its end, so it's drawn from the end, its rolls stopping there.
        m.lines([(-20, 30, 20, 30, FLOOR, -1, -1)])
        m.fighter(FOX, 10, 30, m.down(DOWN_WAIT), kb=(1.5, 0), ground_kb=1.5, friction=f)
        segments = pairs(m.draw()[0][0][4])[:4]  # Then the face mark.
        back = rows()[FOX]["getup"][0][1]
        self.assertEqual(m.anchor()[:3], (20, 30, 1))
        t = m.number(TICK)
        # No walk right from the end, so there's only the left one and the ticks.
        self.assert_segments(segments, [((20, 30), (20 - back, 30)), ((20 - back, 30 - t), (20 - back, 30 + t)),
                                        ((20, 30 - t), (20, 30 + t)), ((20, 30 - t), (20, 30 + t))])
        # No slide: where it lies.
        m.fighter(FOX, 4, 30, m.down(DOWN_WAIT), friction=f)
        m.draw()
        self.assertEqual(m.anchor()[:2], (4, 30))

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
