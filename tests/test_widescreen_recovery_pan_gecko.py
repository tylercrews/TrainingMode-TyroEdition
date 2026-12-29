"""Run the Widescreen 16:9 Recovery Pan Gecko codes over the game's own camera code.

python tests/test_widescreen_recovery_pan_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported), build/Start.dol and melee.iso. The game's match
camera (CameraType_Normal) frames two players where a test puts them, with each legal stage's camera numbers and blast
zones from the disc, and the code moves it. It checks what's in view, not the picture.
"""
import math
import re
import struct
import sys
import unittest

import test_widescreen_zoomed_out_gecko as wide  # Puts build/test-deps on sys.path first.
from unicorn import UC_HOOK_MEM_WRITE

ROOT = wide.ROOT
sys.path.insert(0, str(ROOT / 'scripts'))
import fighter_move_data as moves  # noqa: E402

ISO = ROOT / 'melee.iso'
CODES = {percent: wide.parse((wide.build.PAN / text).read_text(encoding='utf-8').splitlines())
         for percent, text in wide.build.PAN_CODES.items()}
NORMAL_CAMERA, SUBJECT, FIRST_SUBJECT, GLOBALS = 0x8002B3D4, 0x81610000, 0x804D6468, 0x803BCCA0
PLAYER, STAGE_ID, LINE_LEFT, LINE_RIGHT = 0x80034110, 0x80225194, 0x80053ECC, 0x80053DA4
FIGHTERS, WAIT, SLEEP = 0x81620000, 14, 11
REFLECTION = 0x801CCED8  # Where Fountain of Dreams' reflection goes back to from the camera's update.
WIDE = 16 / 9
# Its file, external ID, and right ledge (tests/recovery_sim.py's, and the left mirrors it).
STAGES = {'Battlefield': ('GrNBa.dat', 31, (68.4, 0.0)), 'Final Destination': ('GrNLa.dat', 32, (85.57, 0.0)),
          "Yoshi's Story": ('GrSt.dat', 8, (56.0, -3.5)), 'Pokemon Stadium': ('GrPs.usd', 3, (87.75, 0.0)),
          'Fountain of Dreams': ('GrIz.dat', 2, (63.35, 0.62)), 'Dream Land': ('GrOp.dat', 28, (77.27, 0.01))}
CAMERA_LIMITS, BLAST_ZONES = (0x95, 0x96), (0x97, 0x98)  # The stage's general points: top left, bottom right.


def stage(filename):
    """(the camera's numbers for StageInfo, its blast zones as left, right, top, bottom, its FOV)."""
    with open(ISO, 'rb') as iso:
        body, roots = moves.archive(moves.read_file(iso, filename))
    word = lambda at: struct.unpack_from('>I', body, at)[0]  # noqa: E731
    real = lambda at: struct.unpack_from('>f', body, at)[0]  # noqa: E731
    param, head, points = roots['grGroundParam'], roots['map_head'], {}
    for entry in range(word(head), word(head) + 12 * word(head + 4), 12):
        joint, info, count = struct.unpack_from('>3I', body, entry)
        places = []

        def walk(at, x, y, sx=1, sy=1):
            while at:
                here = x + real(at + 0x2C) * sx, y + real(at + 0x30) * sy
                places.append(here)
                if word(at + 8):
                    walk(word(at + 8), *here, sx * real(at + 0x20), sy * real(at + 0x24))
                at = word(at + 0xC)
        walk(joint, 0, 0)
        for i in range(count):
            index, kind = struct.unpack_from('>2h', body, info + 4 * i)
            points[kind] = [v * real(param) for v in places[index]] if index < len(places) else None
    (left, top), (right, bottom) = (points[k] for k in CAMERA_LIMITS)
    whole = lambda at: struct.unpack_from('>i', body, param + at)[0]  # noqa: E731
    camera = [left, right, top, bottom, 0, 0, 30, whole(0x14), real(param + 0x1C), real(param + 0x18),
              real(param + 0x20), real(param + 0x24), 1, whole(0xC), whole(0x10)]
    (left, top), (right, bottom) = (points[k] for k in BLAST_ZONES)
    return camera, (left, right, top, bottom), struct.unpack_from('>H', body, param + 8)[0]


def between(*points):
    """Each frame's place along (frame, x, y) points."""
    path = []
    for (f0, x0, y0), (f1, x1, y1) in zip(points, points[1:]):
        path += [(x0 + (x1 - x0) * (f - f0) / (f1 - f0), y0 + (y1 - y0) * (f - f0) / (f1 - f0)) for f in range(f0, f1)]
    return path


def turns(zooms, least=.04):
    """How many times it changes direction, not counting wobbles smaller than least."""
    count, way, furthest = 0, 0, zooms[0]
    for zoom in zooms:
        if not way:
            way = (zoom - furthest > least) - (furthest - zoom > least)
        if way:
            if (zoom - furthest) * way > 0:
                furthest = zoom
            elif (furthest - zoom) * way > least:
                count, way, furthest = count + 1, -way, zoom
    return count


class Machine(wide.Machine):
    def __init__(self, name, codes):
        self.id, self.ledge, self.players = STAGES[name][1], STAGES[name][2], {}
        super().__init__(codes)
        camera, self.blast, self.fov = stage(STAGES[name][0])
        self.floats(wide.STAGE, *camera)
        self.floats(wide.STAGE + 0x74, *self.blast)
        self.floats(wide.CAMERA + 0x2BC, 1.0)
        self.floats(GLOBALS + 0x40, self.fov)
        self.fixed = camera[11]

    def native(self, cpu, address, size, data):
        out = None
        if address == PLAYER:
            slot = cpu.reg_read(wide.gpr(3))
            out = FIGHTERS + 0x1000 * slot if slot in self.players else 0
        elif address == STAGE_ID:
            out = self.id
        elif address in (LINE_LEFT, LINE_RIGHT):
            x, y = self.ledge
            self.floats(cpu.reg_read(wide.gpr(4)), x if address == LINE_RIGHT else -x, y, 0)
            out = 0
        if out is None:
            return super().native(cpu, address, size, data)
        cpu.reg_write(wide.gpr(3), out)
        cpu.reg_write(wide.reg.UC_PPC_REG_PC, cpu.reg_read(wide.reg.UC_PPC_REG_LR))

    def put(self, *places, state=WAIT):
        """The players' feet, in ports 1 on."""
        self.players = dict(enumerate(places))
        for slot, (x, y) in self.players.items():
            gobj = FIGHTERS + 0x1000 * slot
            self.cpu.mem_write(gobj + 0x2C, struct.pack('>I', gobj + 0x100))
            self.cpu.mem_write(gobj + 0x110, struct.pack('>I', state))
            self.floats(gobj + 0x1B0, x, y, 0)

    def fly(self, speed, gravity, again=0.0, hit=0.0, x=20):
        """Port 2 jumps, or is hit straight up with that much knockback, while the game's camera and the zoom follow, a frame at a time, until they're back down
        or KO'd: (height, zoom, where their head is on the screen, where the top blast zone is) for each."""
        self.put((-20, 0), (x, 0))
        self.frame_them(100)
        self.zoom(40)
        seen, y = [], 0
        while True:
            y += speed + hit
            speed, hit = max(speed - gravity, -2.8), max(hit - .051, 0)
            if speed + hit < 0 and again:
                speed, again = again, 0
            if not 0 <= y <= self.blast[2]:
                return seen
            self.put((-20, 0), (x, y))
            self.floats(FIGHTERS + 0x1180, 0, speed, 0, 0, hit, 0)
            self.floats(FIGHTERS + 0x126C, gravity, 2.8)
            self.floats(SUBJECT + 0x110, x, y + 10, 0)
            self.call(NORMAL_CAMERA, 0)
            seen.append((y, self.zoom(), self.where(x, y + 16)[1], self.where(x, self.blast[2])[1]))

    def play(self, path, other):
        """Port 2 goes along a path, a frame at a time, with the game's camera and the zoom following: (zoom, the most
        across or up or down the screen either player is) for each."""
        self.put(other, path[0])
        self.frame_them(60)
        self.zoom(5)
        seen, self.moved, self.views = [], [], []  # And how far it's moved from the game's camera, and both views' edges.
        for (_, before), (x, y) in zip([path[0], *path], path):
            self.put(other, (x, y))
            self.floats(FIGHTERS + 0x1180, 0, y - before, 0, 0, 0, 0)
            self.floats(SUBJECT + 0x110, x, y + 10, 0)
            self.call(NORMAL_CAMERA, 0)
            zoom, places = self.zoom(), [self.where(*at) for at in ((x, y), (x, y + 16), other)]
            seen.append((zoom, max(abs(v) for place in places for v in place)))
            self.moved.append([a - b for a, b in zip(self.points[wide.COBJ, wide.SET_EYE], self.read(wide.CAMERA + 0x2C, 3))])
            self.views.append((self.edges(), self.edges(drawn=False)))
        return seen

    def frame_them(self, frames=150):
        """The game's own camera, settled on the players."""
        for slot, (x, y) in self.players.items():
            at = SUBJECT + 0x100 * slot
            self.cpu.mem_write(at, bytes(0x80))
            self.cpu.mem_write(at + 4, struct.pack('>I', at + 0x100 if slot + 1 < len(self.players) else 0))
            sides = (-9, 22 * self.fixed) if x < 0 else (-22 * self.fixed, 9)
            self.floats(at + 0x10, x, y + 10, 0)
            self.floats(at + 0x2C, *sides, 16, -9, 0, *sides, 16, -9, 0)
        self.cpu.mem_write(FIRST_SUBJECT, struct.pack('>I', SUBJECT))
        for at in 0x14, 0x4C:
            self.floats(wide.CAMERA + at, 0, 20, 0, 0, 20, 0, 0, 40, 200, 0, 40, 200, self.fov, self.fov)
        for _ in range(frames):
            self.call(NORMAL_CAMERA, 0)

    def zoom(self, draws=1, kind=0):
        """What's in view, in multiples of the game's own, after some drawn frames."""
        for _ in range(draws):
            fov, _ = self.draw(kind)
        return math.tan(math.radians(fov / 2)) / math.tan(math.radians(self.read(wide.CAMERA + 0x44)[0] / 2))

    def draw_from(self, caller):
        """The camera's update, called from somewhere else in the game."""
        self.cpu.mem_write(wide.CAMERA + 4, struct.pack('>I', 0))
        for n, value in (1, wide.STACK), (2, wide.R2), (13, wide.R13), (3, wide.GOBJ):
            self.cpu.reg_write(wide.gpr(n), value)
        self.cpu.reg_write(wide.reg.UC_PPC_REG_LR, caller)
        self.cpu.emu_start(wide.UPDATE, caller, count=200000)

    def where(self, x, y):
        """Where a point is on the screen as drawn: -1 to 1 across and up."""
        interest, eye = (self.points[wide.COBJ, at] for at in (wide.SET_INTEREST, wide.SET_EYE))
        f = [(a - b) / math.dist(interest, eye) for a, b in zip(interest, eye)]
        level = math.hypot(f[0], f[2])
        r = -f[2] / level, 0, f[0] / level
        u = r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]
        d = [a - b for a, b in zip((x, y, 0), eye)]
        across, up, depth = (sum(a * b for a, b in zip(d, axis)) for axis in (r, u, f))
        t = math.tan(math.radians(self.read(wide.COBJ + 0x40)[0] / 2))
        return across / depth / t / WIDE, up / depth / t

    def edges(self, drawn=True):
        """How far out the view reaches where the players are: left, right, down and up. Its middle's, not the corners'."""
        if drawn:
            (at, eye), fov = (self.points[wide.COBJ, point] for point in (wide.SET_INTEREST, wide.SET_EYE)), self.read(wide.COBJ + 0x40)[0]
        else:
            at, eye, fov = self.read(wide.CAMERA + 0x14, 3), self.read(wide.CAMERA + 0x2C, 3), self.read(wide.CAMERA + 0x44)[0]
        away = -eye[2] / (at[2] - eye[2])
        x, y = (eye[i] + (at[i] - eye[i]) * away for i in (0, 1))
        up = math.tan(math.radians(fov / 2)) * away * math.dist(at, eye)
        return up * WIDE - x, x + up * WIDE, up - y, y + up


@unittest.skipUnless(wide.DOL.exists() and ISO.exists(), 'needs build/Start.dol and melee.iso')
class PanTests:
    """What each version has to do, whatever it shows normally."""

    percent = None

    @property
    def base(self):
        return 1 + self.percent / 100

    def machine(self, name):
        return Machine(name, CODES[self.percent])

    def settled(self, name, *places, frames=60):
        """That view, once it's done moving: a new machine takes a second and a half to get there."""
        m = self.machine(name)
        m.put(*places)
        m.frame_them(100)
        m.zoom(frames)
        return m

    def moved(self, m):
        """How far it is from the game's camera: across, up and in depth."""
        return [a - b for a, b in zip(m.points[wide.COBJ, wide.SET_EYE], m.read(wide.CAMERA + 0x2C, 3))]

    def on_the_stage(self, name):
        """At its percent, and right where the game's camera is, by the ledges too."""
        edge = STAGES[name][2][0]
        for places in (((20, 0), (-20, 0)), ((-50, 0), (50, 30)), ((0, 55), (40, 0)), ((edge - 3, 0), (edge - 20, 0)),
                       ((3 - edge, 0), (edge - 3, 0))):
            with self.subTest(places=places):
                m = self.settled(name, *places, frames=20)
                self.assertAlmostEqual(m.zoom(), self.base, places=2)
                self.assertLess(math.hypot(*self.moved(m)), .01)

    def off_the_side(self, name):
        """Whoever's off the side is in view with the player on the stage, and so is their side's blast zone once they're
        near it, but never the other side's: that edge is where the game's own is."""
        left, right, top, bottom = self.machine(name).blast
        edge = STAGES[name][2][0]
        for x, y in (edge + 45, 5), (right - 30, 10), (edge + 25, -20):
            for side in -1, 1:
                with self.subTest(at=(x * side, y)):
                    m = self.settled(name, ((edge - 15) * side, 0), (x * side, y), frames=90)
                    drawn, own = m.edges(), m.edges(drawn=False)
                    more = [(a - b) / (own[i & 2] + own[i | 1]) for i, (a, b) in enumerate(zip(drawn, own))]
                    self.assertAlmostEqual(more[side < 0], self.percent / 200, delta=.04 + self.percent / 200)
                    self.assertGreater(more[side > 0], .03)
                    self.assertLess(m.zoom(), 1.75)
                    self.assertGreater(m.where(left if side > 0 else right, y)[0] * -side, 1.2)
                    for at in (x * side, y), (x * side, y + 16), ((edge - 15) * side, 0), ((edge - 15) * side, 16):
                        self.assertLess(max(map(abs, m.where(*at))), 1)
                    if x > right - 40:
                        self.assertLess(abs(m.where(right if side > 0 else left, y)[0]), 1)
                    if y > 0:
                        self.assertLess(m.where(x * side, bottom)[1], -1.2)

    def zooms_like_the_games(self, name):
        """What was wrong with the ones that slid over: going out there and back, over and over, the view never loses
        anything the game shows, so its middle only moves as one side opens up. Launched right after a recovery, it
        doesn't back up any more for having been open already."""
        edge = STAGES[name][2][0]
        for side in -1, 1:
            with self.subTest(side=side):
                m = self.machine(name)
                path = between((0, edge - 20, 0), (15, edge + 25, 10), (35, edge + 45, -40), (60, edge + 2, -14), (75, edge - 10, 0),
                               (90, edge - 10, 0), (110, edge + 40, 60), (150, edge + 60, 20), (170, edge - 10, 0), (290, edge - 10, 0))
                m.play([(x * side, y) for x, y in path], ((edge - 30) * side, 0))
                for drawn, own in m.views:
                    for a, b in zip(drawn, own):
                        self.assertGreater(a - b, -.02 * (own[0] + own[1]))
                self.assertGreater(max(drawn[side > 0] - own[side > 0] for drawn, own in m.views), 15)
                size = lambda view: view[0] + view[1]  # noqa: E731
                self.assertLess(max(size(d) for d, _ in m.views[90:170]), max(size(o) for _, o in m.views[90:170]) * (1.35 + self.percent / 100))
                for drawn, own in m.views[-20:]:  # Back at the game's own, within a second and a half.
                    self.assertAlmostEqual(size(drawn) / size(own), self.base, delta=.03)

    def moves_gradually(self, name, label):
        """One recovery, with a double jump and an up-B that take it nearer and farther, or dips past the ledge over and
        over, with everyone in view the whole time."""
        m = self.machine(name)
        edge = m.ledge[0]
        recovery = between((0, 30, 0), (20, 30, 0), (54, edge + 65, 35), (76, edge + 52, -20), (100, edge + 40, 22),
                           (122, edge + 34, -12), (134, edge + 30, -45), (176, edge + 30, -48), (206, edge + 3, -14),
                           (240, edge + 3, -14), (260, edge - 20, 0), (485, edge - 20, 0))
        dips = between((0, edge - 10, 0), (12, edge + 14, 18), (26, edge + 26, -4), (40, edge + 4, -14), (58, edge - 8, 16),
                       (66, edge - 10, 0))
        seen = m.play(recovery if label == 'recovery' else dips * 4 + [(edge - 10, 0)] * 225, (edge - 40, 0))
        zooms = [zoom for zoom, _ in seen]
        self.assertLess(max(place for _, place in seen), 1.005)
        self.assertAlmostEqual(zooms[-1], self.base, places=1)
        self.assertLess(math.hypot(*m.moved[-1]), .5)
        for i in range(4):  # Each edge as it's drawn. The game's own reaches 1.1 in 1% of real matches' frames,
            # and a wider view's move that much more.
            self.gradual([drawn[i] for drawn, _ in m.views], 6 * self.base, 1.4 * self.base)

    def gradual(self, places, fastest, start):
        steps = [b - a for a, b in zip(places, places[1:])]
        self.assertLess(max(map(abs, steps)), fastest)
        self.assertLess(max(abs(b - a) for a, b in zip(steps, steps[1:])), start)

    def up_high(self, name):
        """Whoever's by the top blast zone shows, and so does it, over the stage or off its side. Hit straight up
        from right in front of the camera, their head stays in view."""
        top = self.machine(name).blast[2]
        for x, under in (0, 30), (100, 25), (0, 10):
            with self.subTest(x=x, y=top - under):
                m = self.settled(name, (-20, 0), (x, top - under))
                self.assertLess(m.where(x, top - under + 16)[1], 1)
                self.assertLess(m.where(x, top)[1], 1.1 if name == 'Fountain of Dreams' else 1)  # The farthest one up.
                self.assertLess(m.where(0, m.blast[3])[1], -1.2)
        for hit in 3, 5, 6:
            with self.subTest(hit=hit):
                seen = self.machine(name).fly(0, .13, hit=hit)
                self.assertLess(max(head for _, _, head, _ in seen), 1.02)
                self.gradual([zoom for _, zoom, _, _ in seen], .06, .012)

    def test_jumps_dont_move_it(self):
        """Fox's and Marth's full hop and double jump from the ground."""
        for jump in (3.68, .23, 4.4), (2.4, .085, 2.1):
            with self.subTest(jump=jump):
                m = self.machine('Battlefield')
                self.assertLess(max(zoom for _, zoom, _, _ in m.fly(*jump)), self.base + .05)

    def test_a_ko_doesnt_jolt_it(self):
        """Someone who's suddenly gone, or back, leaves it moving as gently as ever."""
        m = self.settled('Battlefield', (40, 0), (100, -100))
        places = []
        for state, at in (WAIT, (100, -100)), (0, (100, -108)), (12, (0, 100)), (WAIT, (0, 60)):
            m.put((40, 0), at, state=WAIT)
            m.cpu.mem_write(FIGHTERS + 0x1000 + 0x110, struct.pack('>I', state))
            for _ in range(60):
                m.zoom()
                places.append(self.moved(m))
        for axis in 0, 1:
            self.gradual([at[axis] for at in places], 3.5, .8)

    def test_star_kos_respawns_and_whoevers_missing_dont_count(self):
        m = self.settled('Battlefield', (-20, 0), (20, 0), frames=3)
        for state in (*range(0, 14), SLEEP):  # DeadDown to RebirthWait.
            m.put((-20, 0), (0, 195))
            m.cpu.mem_write(FIGHTERS + 0x1000 + 0x110, struct.pack('>I', state))
            self.assertAlmostEqual(m.zoom(5), self.base, places=4)
            self.assertLess(math.hypot(*self.moved(m)), .01)
        m.players = {}
        self.assertAlmostEqual(m.zoom(5), self.base, places=4)

    def test_other_stages_and_other_cameras_are_the_games_own(self):
        """At once, since Onett's cars go by where the drawing camera is, and the view could still be somewhere from the
        match before."""
        for kind, id in *((kind, 31) for kind in range(1, 7)), (0, 20):
            m = self.settled('Battlefield', (-20, 0), (-150, -60))
            self.assertGreater(math.hypot(*self.moved(m)), 10)
            m.id = id
            vanilla = wide.Machine()
            vanilla.cpu.mem_write(wide.CAMERA + 8, bytes(m.cpu.mem_read(wide.CAMERA + 8, 0x3F8)))
            self.assertAlmostEqual(m.zoom(1, kind), self.base, places=2)
            vanilla.draw(kind)
            for at in wide.SET_EYE, wide.SET_INTEREST:
                self.assertEqual(m.points[wide.COBJ, at], vanilla.points[wide.COBJ, at])
            if id == 20:
                self.assertEqual(m.visible_range(20), vanilla.visible_range(20))

    def test_fountains_reflection_doesnt_move_it(self):
        """It draws every frame through the same camera once more, first (801CCED4), which made everything twice as fast."""
        once, twice = (self.settled('Fountain of Dreams', (-20, 0), (20, 0), frames=3) for _ in range(2))
        for m in once, twice:
            m.put((-20, 0), (150, -20))
            m.frame_them(60)
        for _ in range(25):
            once.zoom()
            twice.draw_from(REFLECTION)
            twice.zoom()
            self.assertEqual(once.points, twice.points)
            self.assertEqual(once.read(wide.COBJ + 0x40), twice.read(wide.COBJ + 0x40))

    def test_it_only_writes_the_cobj_and_its_own_memory(self):
        m = self.settled('Battlefield', (-20, 0), (-150, -60), frames=2)
        writes, before = [], bytes(m.cpu.mem_read(wide.CAMERA + 8, 0x3F8))
        m.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda c, a, address, size, v, d: writes.append(address))
        m.draw()
        for address in writes:
            self.assertTrue(wide.STACK - 0x1000 <= address < wide.STACK + 0x10 or 0x81700000 <= address < 0x81702000
                            or wide.COBJ <= address < wide.COBJ + 0x100 or wide.COBJ2 <= address < wide.COBJ2 + 0x100, hex(address))
        self.assertEqual(bytes(m.cpu.mem_read(wide.CAMERA + 8, 0x3F8)), before)


for _name in STAGES:  # A test each, so they can run at the same time.
    _slug = re.sub(r'\W+', '_', _name).lower()
    for _test in 'on_the_stage', 'off_the_side', 'zooms_like_the_games', 'up_high':
        setattr(PanTests, f'test_{_test}_{_slug}', lambda self, name=_name, test=_test: getattr(self, test)(name))
    for _label in 'recovery', 'dips':
        setattr(PanTests, f'test_{_label}_moves_gradually_{_slug}',
                lambda self, name=_name, label=_label: self.moves_gradually(name, label))


class Pan0Tests(PanTests, unittest.TestCase):
    percent = 0


class Pan10Tests(PanTests, unittest.TestCase):
    percent = 10


class Pan20Tests(PanTests, unittest.TestCase):
    percent = 20


class CodeTests(unittest.TestCase):
    def test_slippis_widescreen_then_the_two_hooks(self):
        for percent, code in CODES.items():
            with self.subTest(percent=percent):
                self.assertEqual(code[:len(wide.WIDESCREEN)], wide.WIDESCREEN)
                self.assertEqual({(kind, address) for kind, address, _ in code[len(wide.WIDESCREEN):]},
                                 {(0xC2, address) for _, address in wide.build.HOOKS})
                self.assertEqual([c for c in code if c[1] == 0x80030828], [c for c in wide.ZOOMED[35] if c[1] == 0x80030828])

    def test_the_folder_holds_just_these_codes_each_with_its_percent_in_its_name(self):
        self.assertEqual({path.name for path in wide.build.PAN.glob('*.txt')}, set(wide.build.PAN_CODES.values()))
        for percent, text in wide.build.PAN_CODES.items():
            self.assertIn(f'Recovery Pan ({percent}%) v', (wide.build.PAN / text).read_text(encoding='utf-8').splitlines()[0])


if __name__ == '__main__':
    unittest.main()
