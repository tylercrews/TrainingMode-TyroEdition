"""Knockback Trajectory: a launched fighter's flight from the end of hitlag to where its knockback
runs out, magenta while it can't act and red after, with an X where a tumble lands.

python tests/test_kb_trajectory.py -v
Builds tests/kb_trajectory_probe.c, which includes the production src/kb_trajectory_game.c (and
through it src/kb_trajectory.h), and runs it as PowerPC code. The fighters, the stage's lines
(through a stand-in for the game's line check, mpCheckMultiple), the blast zones, the common data
and the setting are fixtures, and the GX FIFO writes are recorded, so this checks what the overlay
asks the GPU to draw, not the picture. Each flight is checked against a Python model of the game's
frames (fly() below, from the decomp's ftCo_Damage.c, ftCo_FlyReflect.c and fighter.c). With
melee.iso at the repo root, the common data's values are checked against PlCo.dat's. It needs
build/Start.dol.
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

ELF = ROOT / "build/kb-trajectory-test.elf"
ISO = ROOT / "melee.iso"
FIFO = 0xCC008000
(LINKS, LINK, CREATES, LINES_GX_LINK, LINES_GX_PASS, GX_LINES, LINE_WIDTH, LINE_ALPHA, MAGENTA, RED,
 NANA_KIND, FRAMES, X_SIZE, PATH_SIZE, CHECK_FLOOR, CHECK_CEILING, CHECK_WALLS, DAMAGEHI1, DAMAGEFLYHI,
 DAMAGEFLYROLL, DAMAGEFALL, FLYREFLECTWALL, FLYREFLECTCEIL, FLAG, DAMAGEAIR3, FALL, FALLAERIALB, OFF_BOUNCE,
 OFF_KEEP, OFF_DECAY, OFF_HITSTUN, OFF_SURFACE, OFF_GRAVITY, OFF_FALL, OFF_FRICTION, OFF_HITLAG, OFF_SELF_VEL,
 OFF_KB, OFF_POS, WAIT, OFF_ECB_TOP, OFF_ECB_BOTTOM, OFF_ECB_LEFT, OFF_ECB_RIGHT, FIGHTER_SIZE) = range(45)
FOX, POPO, NANA = 1, 10, 11
FLOOR, CEILING, WALL = 1, 2, 4  # LINECHECK_ kinds; walls are 0xC.
NONE, LEFT_WALL, RIGHT_WALL, CEILING_SURFACE = range(4)  # The damage state's last bounce.
DECAY, BOUNCE, KEEP = 0.051, 1.0, 0.8  # PlCo 0x204, 0x1B0 and 0x1BC, as the probe sets them.
BLAST = (-250.0, 250.0, 200.0, -150.0)  # Left, right, top, bottom.
# Fox's air: gravity, terminal velocity and air friction.
FOX_AIR = (0.23, 2.8, 0.02)
# An ECB from the position: the top, the bottom, the left and the right.
ECB = ((0.0, 12.0), (0.0, 2.0), (-4.0, 7.0), (4.0, 7.0))
# A floor from -100 to 100 at 0, crossed going down.
GROUND = [(FLOOR, (-100.0, 0.0, 100.0, 0.0), (0.0, 1.0))]


def build():
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/kb_trajectory_probe.c", "-o", str(ELF)
    ], cwd=ROOT, check=True)


def bits(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def f32(word):
    return struct.unpack(">f", struct.pack(">I", word & 0xFFFFFFFF))[0]


def single(value):
    """value in single precision, as the game keeps it."""
    return struct.unpack(">f", struct.pack(">f", value))[0]


class Fighter:
    """A launched fighter: its state, position, own speed and knockback, air, ECB, hitstun (and
    whether its flag is on) and the surface it last bounced off."""

    def __init__(self, state, pos, kb, speed=(0.0, 0.0), air=FOX_AIR, ecb=ECB, hitstun=0.0, stunned=None,
                 surface=NONE, kind=FOX):
        self.state, self.pos, self.kb, self.speed, self.air, self.ecb = state, pos, kb, speed, air, ecb
        self.hitstun, self.surface, self.kind = hitstun, surface, kind
        self.stunned = hitstun > 0 if stunned is None else stunned


def crossing(lines, x0, y0, x1, y1, checks):
    """The probe's line check: the nearest line of the kinds in checks that the move crosses from
    its normal's side, as (x, y, nx, ny), or None."""
    best, best_t = None, 2.0
    for kind, (ax, ay, bx, by), (nx, ny) in lines:
        if not kind & checks:
            continue
        start, end = (x0 - ax) * nx + (y0 - ay) * ny, (x1 - ax) * nx + (y1 - ay) * ny
        if start < 0 or end >= 0:
            continue
        t = start / (start - end)
        hx, hy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        dx, dy = bx - ax, by - ay
        along = ((hx - ax) * dx + (hy - ay) * dy) / (dx * dx + dy * dy)
        if 0 <= along <= 1 and t < best_t:
            best, best_t = (hx, hy, nx, ny), t
    return best


def fly(m, f, lines=(), blast=BLAST):
    """The game's frames with no input, from the fighter as it is (kb_trajectory.h's comment):
    (points of the ECB bottom, stun segments, whether it ends in a knockdown)."""
    tumbles = m.info(DAMAGEFLYHI) <= f.state <= m.info(DAMAGEFLYROLL) or f.state in (
        m.info(DAMAGEFALL), m.info(FLYREFLECTWALL), m.info(FLYREFLECTCEIL))
    bounces = tumbles and f.state != m.info(DAMAGEFALL)
    damage = m.info(DAMAGEHI1) <= f.state <= m.info(DAMAGEFLYROLL) or f.state in (
        m.info(FLYREFLECTWALL), m.info(FLYREFLECTCEIL))
    act = math.ceil(single(f.hitstun)) if f.stunned and damage and f.hitstun > 0 else 0
    stun = max(act - 1, 0)
    surface = f.surface if damage else NONE
    gravity, fall, friction = f.air
    top, bottom, left, right = f.ecb
    (px, py), (vx, vy), (kx, ky) = f.pos, f.speed, f.kb
    points = [(px + bottom[0], py + bottom[1])]
    knockdown = False
    for _ in range(m.info(FRAMES)):
        vy = max(vy - gravity, -fall)
        vx = 0.0 if abs(vx) <= friction else vx - math.copysign(friction, vx)
        speed = math.hypot(kx, ky)
        if speed <= 0 or speed < DECAY:
            break
        kx, ky = kx - DECAY * kx / speed, ky - DECAY * ky / speed
        dx, dy = vx + kx, vy + ky
        length = math.hypot(dx, dy)
        if length <= 0:
            points.append(points[-1])
            continue
        t, hit, floor, normal = 2.0, NONE, False, (0.0, 0.0)

        def cast(point, checks):
            x0, y0 = px + point[0], py + point[1]
            c = crossing(lines, x0, y0, x0 + dx, y0 + dy, checks)
            return None if c is None else (min(math.hypot(c[0] - x0, c[1] - y0) / length, 1.0), (c[2], c[3]))
        if dy < 0 and (c := cast(bottom, FLOOR)) and c[0] < t:
            t, floor, normal = c[0], True, c[1]
        if dy > 0 and (c := cast(top, CEILING)) and c[0] < t:
            t, floor, hit, normal = c[0], False, CEILING_SURFACE, c[1]
        if dx != 0 and (c := cast(left if dx < 0 else right, 0xC)) and c[0] < t:
            t, floor, normal, hit = c[0], False, c[1], LEFT_WALL if dx < 0 else RIGHT_WALL
        out = 2.0
        for edge, start, by, past in ((blast[0], px, dx, lambda a, b: a < b), (blast[1], px, dx, lambda a, b: a > b),
                                      (blast[3], py, dy, lambda a, b: a < b), (blast[2], py, dy, lambda a, b: a > b)):
            if past(start + by, edge) and by != 0:
                out = min(out, max((edge - start) / by, 0.0))
        ko = out <= 1 and out < t
        if ko:
            t = out
        t = min(t, 1.0)
        px, py = px + dx * t, py + dy * t
        points.append((px + bottom[0], py + bottom[1]))
        if ko:
            break
        if floor:
            knockdown = tumbles
            break
        if hit == NONE:
            continue
        into = ky > BOUNCE if hit == CEILING_SURFACE else kx < -BOUNCE if hit == LEFT_WALL else kx > BOUNCE
        if not bounces or not into or surface == hit:
            break
        sx, sy = vx + kx, vy + ky
        mirror = -2 * (normal[0] * sx + normal[1] * sy)
        kx, ky = (sx + normal[0] * mirror) * KEEP, (sy + normal[1] * mirror) * KEEP
        vx = vy = 0.0
        surface = hit
    return points, stun, knockdown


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

    def fn(self, name, *args):
        return self.call(self.symbols[name], *args, count=200000000)

    def info(self, what):
        return self.fn("TestInfo", what)

    def lines(self, stage):
        for i, (kind, (x0, y0, x1, y1), (nx, ny)) in enumerate(stage):
            self.fn("TestLine", i, kind, *(bits(v) for v in (x0, y0, x1, y1, nx, ny)))
        self.fn("TestSet", 1, len(stage))

    def blast(self, left, right, top, bottom):
        for what, value in zip((3, 4, 5, 6), (left, right, top, bottom)):
            self.fn("TestSet", what, bits(value))

    def fighter(self, f, ply=0, ms=0, present=True, air=True, dead=False, invisible=False, freeze=False,
                hitlag=False, hitlag_frames=0.0):
        how = (int(present) | int(air) << 1 | int(dead) << 2 | int(invisible) << 3 | int(freeze) << 4 |
               int(hitlag) << 5 | int(f.stunned) << 6)
        self.fn("TestFighter", ply, ms, f.kind, f.state, how, bits(f.pos[0]), bits(f.pos[1]))
        self.fn("TestFighterSpeed", ply, ms, *(bits(v) for v in (*f.speed, *f.kb)))
        self.fn("TestFighterMore", ply, ms, *(bits(v) for v in f.air), bits(f.hitstun), f.surface,
                bits(hitlag_frames))
        for which, (x, y) in enumerate(f.ecb):
            self.fn("TestFighterECB", ply, ms, which, bits(x), bits(y))

    def plan(self, ply=0, ms=0):
        """The probe's KBT_Plan: (points, stun segments, knockdown), or None."""
        if not self.fn("TestPlan", ply, ms, -1):
            return None
        count = self.fn("TestPlan", ply, ms, -2)
        points = [(f32(self.fn("TestPlan", ply, ms, 2 * i)), f32(self.fn("TestPlan", ply, ms, 2 * i + 1)))
                  for i in range(count)]
        return points, self.fn("TestPlan", ply, ms, -3), bool(self.fn("TestPlan", ply, ms, -4))

    def draw(self, render_pass=None):
        """[(vertex count, shape, size, no_depth, [(x, y, z, rgba)])] of one GX callback."""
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
        return batches

    def color(self, value):
        rgba, alpha = self.fn("TestPalette", value), self.info(LINE_ALPHA)
        return tuple(c * alpha // 255 for c in (rgba >> 24, rgba >> 16 & 255, rgba >> 8 & 255)) + (alpha,)


class KnockbackTrajectoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def tumble(self, **kw):
        return Fighter(self.m.info(DAMAGEFLYHI) + 1, **kw)  # DamageFlyN.

    def assertPath(self, got, want, places=2):
        points, stun, knockdown = got
        self.assertEqual((len(points), stun, knockdown), (len(want[0]), want[1], want[2]))
        for (x, y), (wx, wy) in zip(points, want[0]):
            self.assertAlmostEqual(x, wx, places=places)
            self.assertAlmostEqual(y, wy, places=places)

    def assertDrawn(self, batch, path):
        """The batch is the path: each frame's move, magenta while it can't act and red after, then
        the X, at the line's width and alpha, with no depth test, behind the fighters."""
        points, stun, knockdown = path
        m = self.m
        count, shape, size, no_depth, vertices = batch
        self.assertEqual((shape, size, no_depth), (m.info(GX_LINES), m.info(LINE_WIDTH), 1))
        self.assertEqual(count, 2 * (len(points) - 1) + 4 * knockdown)
        magenta, red = m.color(m.info(MAGENTA)), m.color(m.info(RED))
        for i in range(len(points) - 1):
            for end, (x, y, z, rgba) in enumerate(vertices[2 * i:2 * i + 2]):
                self.assertEqual((x, y, z), (*points[i + end], 0.0))
                self.assertEqual(rgba, magenta if i < stun else red, f"segment {i}")
        if knockdown:
            x, y = points[-1]
            r = f32(m.info(X_SIZE))
            color = magenta if len(points) - 2 < stun else red
            corners = [(single(x + a), single(y + b)) for a, b in ((-r, -r), (r, r), (-r, r), (r, -r))]
            self.assertEqual([v[:2] for v in vertices[-4:]], corners)
            self.assertEqual({v[3] for v in vertices[-4:]}, {color})

    def test_the_colors_are_the_palettes_magenta_and_red(self):
        m = self.m
        self.assertEqual(m.fn("TestPalette", m.info(MAGENTA)), 0xFF50FFFF)
        self.assertEqual(m.fn("TestPalette", m.info(RED)), 0xFF4646FF)

    def test_it_reads_the_fighter_where_the_game_keeps_it(self):
        # The decomp's offsets: ftCommonData's x1B0, x1BC and x204; Fighter's mv.co.damage.x0
        # (hitstun) and x19 (the last bounce's surface), co_attrs' gravity, terminal velocity and
        # air friction, dmg's hitlag frames, self_vel, x8C_kb_vel and cur_pos.
        m = self.m
        self.assertEqual([m.info(w) for w in range(OFF_BOUNCE, OFF_POS + 1)],
                         [0x1B0, 0x1BC, 0x204, 0x2340, 0x2359, 0x16C, 0x170, 0x180, 0x195C, 0x80, 0x8C, 0xB0])
        self.assertEqual(m.info(FLAG), 33)  # TM_FLAG_KB_TRAJECTORY, the second global word's.
        self.assertLessEqual(m.info(PATH_SIZE), 2500)  # On the stack, under the Gecko code's budget.

    @unittest.skipUnless(ISO.exists(), "needs melee.iso")
    def test_the_common_data_is_plco_dats(self):
        import techchase_distances as tcd
        with open(ISO, "rb") as iso:
            body, roots = tcd.f.archive(tcd.f.read_file(iso, "PlCo.dat"))
        at = tcd.f.u32(body, roots["ftLoadCommonData"])
        self.assertEqual([round(tcd.f.f32(body, at + o), 6) for o in (0x204, 0x1B0, 0x1BC)], [DECAY, BOUNCE, KEEP])

    def test_the_drawer_is_made_once_a_match_behind_the_fighters(self):
        m = self.m
        self.assertEqual((m.info(CREATES), m.info(LINKS), m.info(LINK)), (1, 1, m.info(LINES_GX_LINK)))
        m.fn("KnockbackTrajectory_MatchStart")
        self.assertEqual(m.info(CREATES), 1)
        m.fn("KnockbackTrajectory_SceneChange")
        m.fn("KnockbackTrajectory_MatchStart")
        self.assertEqual(m.info(CREATES), 2)

    def test_a_tumble_in_the_air_flies_until_its_knockback_runs_out(self):
        m = self.m
        f = self.tumble(pos=(0.0, 50.0), kb=(2.0, 2.5), speed=(0.5, 0.3), hitstun=30.0)
        m.fighter(f)
        want = fly(m, f)
        # The knockback, 3.2 fast, lasts until it's under the decay: 62 frames.
        self.assertEqual(len(want[0]) - 1, 62)
        self.assertEqual(want[1], 29)  # It can act on frame 30.
        self.assertPath(m.plan(), want)
        batches = m.draw()
        self.assertEqual(len(batches), 1)
        self.assertDrawn(batches[0], m.plan())

    def test_it_can_act_on_the_frame_its_hitstun_runs_out(self):
        m = self.m
        # Hitstun counts down before the stick is read, so h left means acting on frame ceil(h).
        for hitstun, stunned, stun in ((30.0, True, 29), (29.5, True, 29), (29.0, True, 28), (1.0, True, 0),
                                       (0.5, True, 0), (2.0, True, 1), (30.0, False, 0)):
            with self.subTest(hitstun=hitstun, stunned=stunned):
                f = self.tumble(pos=(0.0, 50.0), kb=(2.0, 2.5), hitstun=hitstun, stunned=stunned)
                m.fighter(f)
                self.assertEqual(m.plan()[1], stun)
                self.assertPath(m.plan(), fly(m, f))
        # Fall and DamageFall come only after hitstun: whatever their variables hold, it's all red.
        for state in (m.info(DAMAGEFALL), m.info(FALL)):
            f = Fighter(state, pos=(0.0, 50.0), kb=(2.0, 2.5), hitstun=30.0)
            m.fighter(f)
            self.assertEqual(m.plan()[1], 0)

    def test_a_tumble_that_meets_the_floor_lands_in_a_knockdown_under_an_x(self):
        m = self.m
        m.lines(GROUND)
        f = self.tumble(pos=(-20.0, 30.0), kb=(1.5, -1.0), speed=(0.0, 0.0), hitstun=20.0)
        m.fighter(f)
        want = fly(m, f, GROUND)
        self.assertTrue(want[2])
        self.assertAlmostEqual(want[0][-1][1], 0.0, places=4)  # On the floor.
        self.assertPath(m.plan(), want)
        self.assertDrawn(m.draw()[0], m.plan())
        # Landing in hitstun, the X is magenta.
        f = self.tumble(pos=(-20.0, 30.0), kb=(1.5, -1.0), hitstun=40.0)
        m.fighter(f)
        self.assertLess(len(m.plan()[0]) - 2, m.plan()[1])
        self.assertDrawn(m.draw()[0], m.plan())
        # DamageFall and the bounces land in knockdowns too.
        for state in (m.info(DAMAGEFALL), m.info(FLYREFLECTWALL), m.info(FLYREFLECTCEIL), m.info(DAMAGEFLYROLL)):
            f = Fighter(state, pos=(-20.0, 30.0), kb=(1.5, -1.0))
            m.fighter(f)
            self.assertTrue(m.plan()[2])

    def test_a_hit_too_weak_to_tumble_lands_without_an_x(self):
        m = self.m
        m.lines(GROUND)
        # DamageN2 and Fall, under 80 knockback: they only land.
        for state in (m.info(DAMAGEHI1) + 4, m.info(DAMAGEAIR3), m.info(FALL), m.info(FALLAERIALB)):
            with self.subTest(state=state):
                f = Fighter(state, pos=(0.0, 10.0), kb=(1.0, -0.5), hitstun=8.0)
                m.fighter(f)
                want = fly(m, f, GROUND)
                self.assertFalse(want[2])
                self.assertAlmostEqual(want[0][-1][1], 0.0, places=4)
                self.assertPath(m.plan(), want)
                self.assertDrawn(m.draw()[0], m.plan())

    def test_a_tumble_bounces_off_a_wall_it_hits_hard_enough(self):
        m = self.m
        # A wall at x -60 facing right: the fighter's left side meets it going left.
        wall = [(WALL, (-60.0, -50.0, -60.0, 100.0), (1.0, 0.0))]
        m.lines(wall)
        f = self.tumble(pos=(-40.0, 20.0), kb=(-3.0, 0.5), hitstun=30.0)
        m.fighter(f)
        want = fly(m, f, wall)
        xs = [x for x, _ in want[0]]
        turn = xs.index(min(xs))
        self.assertAlmostEqual(min(xs), -56.0, places=3)  # The ECB's left, 4 to the side, on the wall.
        self.assertGreater(xs[-1], min(xs) + 10)  # Back off it.
        self.assertGreater(len(xs) - turn, 5)
        self.assertPath(m.plan(), want)
        self.assertDrawn(m.draw()[0], m.plan())
        # Not off the kind of surface it last bounced off: it stops against it.
        f = self.tumble(pos=(-40.0, 20.0), kb=(-3.0, 0.5), surface=LEFT_WALL)
        m.fighter(f)
        stopped = m.plan()
        self.assertAlmostEqual(stopped[0][-1][0], -56.0, places=3)
        self.assertFalse(stopped[2])
        self.assertPath(stopped, fly(m, f, wall))
        # Off a right wall it last bounced off, it still bounces off a left one.
        f = self.tumble(pos=(-40.0, 20.0), kb=(-3.0, 0.5), surface=RIGHT_WALL)
        m.fighter(f)
        self.assertGreater(len(m.plan()[0]), len(stopped[0]))
        # DamageFall doesn't bounce, and a damage state that doesn't tumble doesn't either.
        for state in (m.info(DAMAGEFALL), m.info(DAMAGEAIR3)):
            f = Fighter(state, pos=(-40.0, 20.0), kb=(-3.0, 0.5))
            m.fighter(f)
            self.assertEqual(len(m.plan()[0]), len(stopped[0]))
        # Its knockback going into the wall at 1.0 or less doesn't bounce.
        f = self.tumble(pos=(-52.0, 20.0), kb=(-1.04, 0.0), speed=(-0.5, 0.0))
        m.fighter(f)
        want = fly(m, f, wall)
        self.assertAlmostEqual(want[0][-1][0], -56.0, places=3)
        self.assertPath(m.plan(), want)
        # And a right wall, going right.
        right = [(WALL, (60.0, -50.0, 60.0, 100.0), (-1.0, 0.0))]
        m.lines(right)
        f = self.tumble(pos=(40.0, 20.0), kb=(3.0, 0.5))
        m.fighter(f)
        want = fly(m, f, right)
        self.assertAlmostEqual(max(x for x, _ in want[0]), 56.0, places=3)
        self.assertPath(m.plan(), want)

    def test_a_tumble_bounces_off_a_ceiling(self):
        m = self.m
        ceiling = [(CEILING, (-100.0, 60.0, 100.0, 60.0), (0.0, -1.0))] + GROUND
        m.lines(ceiling)
        f = self.tumble(pos=(0.0, 40.0), kb=(0.5, 3.0), hitstun=30.0)
        m.fighter(f)
        want = fly(m, f, ceiling)
        self.assertTrue(want[2])  # Down to the floor after it.
        ys = [y for _, y in want[0]]
        self.assertAlmostEqual(max(ys), 60.0 - 10.0, places=3)  # The ECB's top on it, 10 over the bottom.
        self.assertLess(ys[-1], max(ys) - 10)
        self.assertPath(m.plan(), want)
        self.assertDrawn(m.draw()[0], m.plan())

    def test_the_line_ends_at_a_blast_zone(self):
        m = self.m
        m.blast(-250.0, 250.0, 100.0, -150.0)
        f = self.tumble(pos=(0.0, 60.0), kb=(0.0, 5.0))
        m.fighter(f)
        want = fly(m, f, blast=(-250.0, 250.0, 100.0, -150.0))
        self.assertAlmostEqual(want[0][-1][1], 102.0, places=3)  # The position on it, the ECB bottom 2 over.
        self.assertFalse(want[2])
        self.assertPath(m.plan(), want)
        m.blast(-30.0, 250.0, 200.0, -150.0)
        f = self.tumble(pos=(0.0, 60.0), kb=(-4.0, 0.0))
        m.fighter(f)
        self.assertAlmostEqual(m.plan()[0][-1][0], -30.0, places=3)

    def test_it_follows_a_long_flight_to_its_end(self):
        m = self.m
        far = (-5000.0, 5000.0, 5000.0, -5000.0)
        m.blast(*far[:2], *far[2:])
        f = self.tumble(pos=(0.0, 0.0), kb=(9.0, 9.0), air=(0.0, 3.0, 0.0))
        m.fighter(f)
        want = fly(m, f, blast=far)
        # 12.7 fast lasts 249 frames, all of them kept.
        self.assertEqual(len(want[0]) - 1, 249)
        self.assertPath(m.plan(), want, places=1)
        self.assertDrawn(m.draw()[0], m.plan())

    def test_no_line_before_the_di_or_without_a_launch(self):
        m = self.m
        f = self.tumble(pos=(0.0, 50.0), kb=(2.0, 2.5), hitstun=30.0)
        for kw in ({"hitlag": True}, {"freeze": True}, {"hitlag_frames": 3.0}, {"air": False}, {"dead": True},
                   {"invisible": True}, {"present": False}):
            with self.subTest(**kw):
                m.fighter(f, **kw)
                self.assertEqual(m.draw(), [])
        m.fighter(self.tumble(pos=(0.0, 50.0), kb=(0.0, 0.0)))
        self.assertEqual(m.draw(), [])
        m.fighter(Fighter(m.info(WAIT), pos=(0.0, 50.0), kb=(2.0, 2.5)))  # Not launched.
        self.assertEqual(m.draw(), [])
        m.fighter(Fighter(m.info(FALL), pos=(0.0, 50.0), kb=(0.04, 0.0)))  # Already under the decay.
        self.assertEqual(m.draw(), [])
        m.fighter(f)
        m.fn("TestSet", 2, 0)  # No common data yet.
        self.assertEqual(m.draw(), [])
        m.fn("TestSet", 2, 1)
        self.assertEqual(len(m.draw()), 1)
        self.assertEqual(m.draw(m.info(LINES_GX_PASS) + 1), [])
        m.fn("TestSet", 0, 0)  # Off.
        self.assertEqual(m.draw(), [])

    def test_everyones_line_is_drawn(self):
        m = self.m
        for ply in range(6):
            m.fighter(self.tumble(pos=(ply * 10.0, 50.0), kb=(2.0, 2.5)), ply=ply)
        # Nana, but not a second fighter that isn't one.
        m.fighter(self.tumble(pos=(0.0, 80.0), kb=(-2.0, 2.5), kind=NANA), ply=1, ms=1)
        m.fighter(self.tumble(pos=(0.0, 80.0), kb=(-2.0, 2.5), kind=FOX), ply=2, ms=1)
        batches = m.draw()
        self.assertEqual(len(batches), 7)
        self.assertEqual([b[4][0][0] for b in batches], [0.0, 10.0, 0.0, 20.0, 30.0, 40.0, 50.0])

    def test_the_line_checks_look_for_the_right_lines(self):
        m = self.m
        m.lines(GROUND)
        f = self.tumble(pos=(-20.0, 30.0), kb=(1.5, -1.0))
        m.fighter(f)
        moves = len(m.plan()[0]) - 1
        m.draw()
        # Each frame going down and sideways: the floor from the bottom and a wall from the side,
        # every line of the stage (no joint left out).
        self.assertEqual([m.fn("TestCasts", w) for w in (-1, 0, 1, 2, 3, 4)],
                         [2 * moves, moves, 0, moves, moves, 2 * moves])


if __name__ == "__main__":
    unittest.main()
