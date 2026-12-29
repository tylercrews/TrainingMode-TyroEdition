"""Run the Widescreen 16:9 Recovery Zoom Gecko code over the game's own camera code.

python tests/test_widescreen_recovery_zoom_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported), build/Start.dol and melee.iso. The game's match
camera (CameraType_Normal) frames two players where a test puts them, with each legal stage's camera numbers and blast
zones from the disc, and the code zooms it. It checks what's in view, not the picture.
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
CODES = {percent: wide.parse((wide.build.RECOVERY / text).read_text(encoding='utf-8').splitlines())
         for percent, text in wide.build.RECOVERY_CODES.items()}
NORMAL_CAMERA, SUBJECT, FIRST_SUBJECT, GLOBALS = 0x8002B3D4, 0x81610000, 0x804D6468, 0x803BCCA0
PLAYER, STAGE_ID, LINE_LEFT, LINE_RIGHT = 0x80034110, 0x80225194, 0x80053ECC, 0x80053DA4
FIGHTERS, WAIT, SLEEP = 0x81620000, 14, 11
WIDE = 16 / 9
MOST = 2.2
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
        seen, self.moved = [], []  # And how far it's moved from the game's camera.
        for x, y in path:
            self.put(other, (x, y))
            self.floats(SUBJECT + 0x110, x, y + 10, 0)
            self.call(NORMAL_CAMERA, 0)
            zoom, places = self.zoom(), [self.where(*at) for at in ((x, y), (x, y + 16), other)]
            seen.append((zoom, max(abs(v) for place in places for v in place)))
            self.moved.append([a - b for a, b in zip(self.points[wide.COBJ, wide.SET_EYE], self.read(wide.CAMERA + 0x2C, 3))])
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


@unittest.skipUnless(wide.DOL.exists() and ISO.exists(), 'needs build/Start.dol and melee.iso')
class ZoomTests:
    """What each version has to do, whatever it shows normally."""

    percent = None

    @property
    def base(self):
        return 1 + self.percent / 100

    def machine(self, name):
        return Machine(name, CODES[self.percent])

    def test_the_blast_zones_are_the_known_ones(self):
        self.assertEqual([round(v, 1) for v in stage('GrNBa.dat')[1]], [-224.0, 224.0, 200.0, -108.8])
        self.assertEqual([round(v, 1) for v in stage('GrNLa.dat')[1]], [-246.0, 246.0, 188.0, -140.0])

    def on_the_stage(self, name):
        """At its percent, and right where the game's camera is."""
        m = self.machine(name)
        for places in ((20, 0), (-20, 0)), ((-50, 0), (50, 30)), ((0, 55), (40, 0)):
            with self.subTest(places=places):
                m.put(*places)
                m.frame_them(20)
                self.assertAlmostEqual(m.zoom(200), self.base, places=2)
                self.assertLess(math.dist(m.points[wide.COBJ, wide.SET_EYE], m.read(wide.CAMERA + 0x2C, 3)), .01)

    def deep_recovery(self, name):
        """Both blast zones by whoever's recovering show, from either side. Battlefield's is the reported one: Fox at the
        bottom, cut off even at 65%."""
        m = self.machine(name)
        left, right, _, bottom = m.blast
        for side, x, y in ((-1, 130, -80), (1, 150, -60), (-1, 120, -40)):
            with self.subTest(side=side, at=(x, y)):
                m.put((-20 * side, 0), (x * side, y))
                m.frame_them(90)
                self.assertLessEqual(m.zoom(90), MOST + .001)
                if name == 'Fountain of Dreams':  # Its bottom one is so far down that it's shown as far as MOST goes.
                    bottom = y - 20
                self.assertLess(abs(m.where(left if side < 0 else right, y)[0]), 1)
                self.assertGreater(m.where(x * side, bottom)[1], -1)
                self.assertGreater(m.where(x * side, y - 8)[1], -.95)  # And all of whoever's down there.

    def test_the_fixed_zooms_cut_that_off(self):
        for percent, shows in ((35, False), (65, False), (75, True)):
            m = Machine('Battlefield', wide.ZOOMED[percent])
            m.put((-20, 0), (-130, -85))
            m.frame_them()
            m.zoom()
            self.assertEqual(m.where(-130, m.blast[3])[1] > -1, shows, percent)

    def test_it_shows_more_of_the_side_the_further_out_you_are(self):
        """Where the blast zone's line is across the screen, off it at the ledge and just on it by 40 units out."""
        m = self.machine('Battlefield')
        lines = []
        for out in range(0, 41, 5):
            m.put((-20, 0), (-68.4 - out, -20))
            m.frame_them(40)
            m.zoom(250)
            lines.append(-m.where(m.blast[0], -20)[0])
        self.assertGreater(lines[0], 1.3)
        self.assertGreater(lines[2], 1.1)  # Just off the edge barely does anything.
        self.assertLess(lines[-1], 1)
        self.assertLess(max(abs(b - a) for a, b in zip(lines, lines[1:])), .35)

    def only_its_side(self, name):
        """The camera goes over to whoever's out there instead of backing off from the whole stage: the blast zone on
        the other side stays out of view, and so does the bottom one for someone up at the top."""
        left, right, top, bottom = self.machine(name).blast
        edge, far = STAGES[name][2][0], 1.75 if name == 'Fountain of Dreams' else 1.45
        for x, y in (edge + 45, 5), (right - 20, -10), (edge + 30, -60), (edge + 40, top - 30):
            for side in -1, 1:
                with self.subTest(at=(x * side, y)):
                    m = self.machine(name)  # A new one starts where it would end up.
                    m.put((-20 * side, 0), (x * side, y))
                    m.frame_them(100)
                    self.assertLess(m.zoom(3), max(far, self.base + .001))
                    self.assertGreater(m.where(left if side > 0 else right, y)[0] * -side, 1.1)
                    self.assertLess(abs(m.where(right if side > 0 else left, y)[0]), 1)
                    self.assertLess(max(abs(v) for at in ((x * side, y + 16), (-20 * side, 0), (-20 * side, 16)) for v in m.where(*at)), 1)
        m = self.machine(name)
        m.put((-20, 0), (0, top - 20))
        m.frame_them(100)
        self.assertLess(m.zoom(3), 1.8)
        self.assertLess(m.where(0, bottom)[1], -1.2)
        self.assertLess(m.where(0, top)[1], 1)

    def test_it_eases_out_and_back_in_a_little_each_frame(self):
        m = self.machine('Battlefield')
        m.put((-20, 0), (20, 0))
        m.frame_them()
        self.assertAlmostEqual(m.zoom(), self.base, places=4)  # From the first frame.
        for places, up in (((-20, 0), (0, 180)), True), (((-20, 0), (20, 0)), False):
            m.put(*places)
            m.frame_them()
            seen = [m.zoom()]
            for _ in range(200):
                seen.append(m.zoom())
            steps = [b - a for a, b in zip(seen, seen[1:])]
            self.assertLess(max(map(abs, steps)), .16)
            self.assertTrue(all((step >= -1e-4) if up else (step <= 1e-4) for step in steps))
            # Gradually: it never starts or stops all at once, and waits a second and a quarter before coming back in.
            self.assertLess(max(abs(b - a) for a, b in zip(steps, steps[1:])), .02)
            if not up:
                self.assertAlmostEqual(seen[60], seen[0], places=2)
                self.assertGreater(seen[0], 1.33)
                self.assertLess(seen[150], seen[0] - (seen[0] - self.base) / 2)
        self.assertAlmostEqual(m.zoom(150), self.base, places=2)

    def goes_out_and_in_once(self, name, label):
        """One recovery, with a double jump and an up-B that take it nearer and farther, or dips past the ledge over and
        over: it opens up, stays there and comes back, instead of pumping out and in (5 and 7 turns before)."""
        m = self.machine(name)
        edge = m.ledge[0]
        recovery = between((0, 30, 0), (20, 30, 0), (54, edge + 65, 35), (76, edge + 52, -20), (100, edge + 40, 22),
                           (122, edge + 34, -12), (134, edge + 30, -45), (176, edge + 30, -48), (206, edge + 3, -14),
                           (240, edge + 3, -14), (260, edge - 20, 0), (485, edge - 20, 0))
        dips = between((0, edge - 10, 0), (12, edge + 14, 18), (26, edge + 26, -4), (40, edge + 4, -14), (58, edge - 8, 16),
                       (66, edge - 10, 0))
        seen = m.play(recovery if label == 'recovery' else dips * 4 + [(edge - 10, 0)] * 225, (20 - edge, 0))
        zooms = [zoom for zoom, _ in seen]
        self.assertLessEqual(turns(zooms), 1)
        self.assertLess(max(place for _, place in seen), 1)  # Everyone's still in view the whole time.
        self.assertAlmostEqual(zooms[-1], self.base, places=1)
        self.gradual(zooms, .07)
        for axis in 0, 1:  # Moving over is gradual too, and it ends up back at the game's camera.
            places = [at[axis] for at in m.moved]
            self.assertLess(abs(places[-1]), 2)
            self.gradual(places, 4.5, .8)

    def test_only_the_bottom_blast_zone_waits_until_you_are_low(self):
        """High up, the one under you doesn't matter, so it only shows the side's."""
        shown = []
        for y in 90, -40:
            m = self.machine('Final Destination')
            m.put((-20, 0), (-150, y))
            m.frame_them()
            m.zoom(3)
            self.assertLess(abs(m.where(m.blast[0], y)[0]), 1)
            shown.append(m.where(-150, m.blast[3])[1])
        self.assertLess(shown[0], -1.2)
        self.assertGreater(shown[1], -1)

    def up_high(self, name):
        """Whoever's by the top blast zone shows, and so does it, over the stage or off its side."""
        m = self.machine(name)
        top = m.blast[2]
        for x, under in ((0, 40), (100, 25), (0, 5)):
            with self.subTest(x=x, y=top - under):
                m.put((-20, 0), (x, top - under))
                m.frame_them(80)
                self.assertLessEqual(m.zoom(60), MOST + .001)
                self.assertLess(m.where(x, top - under + 16)[1], 1.05)
                if under < 30:
                    self.assertLess(m.where(x, top)[1], 1)
        m = self.machine(name)  # Hit straight up just hard enough to KO on any of them, they're in view all the way there.
        seen = m.fly(0, .23, hit=8)
        self.assertGreater(seen[-1][0], top - 10)
        self.assertLess(max(head for _, _, head, _ in seen), 1.25)
        self.assertLess(seen[-1][3], 1.08)
        self.gradual([zoom for _, zoom, _, _ in seen], .075)

    def gradual(self, zooms, fastest, start=.015):
        steps = [b - a for a, b in zip(zooms, zooms[1:])]
        self.assertLess(max(map(abs, steps)), fastest)
        self.assertLess(max(abs(b - a) for a, b in zip(steps, steps[1:])), start)

    def launches(self, name):
        """Hit straight up without being KO'd, like an up-smash, they stay in view the whole way without the zoom rushing
        after them: it starts when they're hit."""
        m = self.machine(name)
        for hit, fastest in (3, .02), (4, .03), (5, .055), (6, .075):
            with self.subTest(hit=hit):
                seen = m.fly(0, .13, hit=hit)
                self.assertLess(max(head for _, _, head, _ in seen), 1.03)
                self.assertLessEqual(turns([zoom for _, zoom, _, _ in seen]), 1)
                self.gradual([zoom for _, zoom, _, _ in seen], fastest)

    def jumps(self, name):
        """Fox's and Marth's full hop and double jump from the ground don't move it."""
        m = self.machine(name)
        for jump in (3.68, .23, 4.4), (2.4, .085, 2.1):
            with self.subTest(jump=jump):
                self.assertLess(max(zoom for _, zoom, _, _ in m.fly(*jump)), self.base + .1)

    def test_star_kos_and_respawns_dont_count(self):
        m = self.machine('Battlefield')
        for state in range(3, 14):  # DeadUp to RebirthWait.
            m.put((-20, 0), (0, 195), state=state)
            m.frame_them(1)
            self.assertAlmostEqual(m.zoom(), self.base, places=4)

    def test_whoevers_out_of_stocks_or_missing_doesnt_count(self):
        m = self.machine('Battlefield')
        m.put((-20, 0), (-224, -90), state=SLEEP)
        m.frame_them()
        self.assertAlmostEqual(m.zoom(100), self.base, places=2)
        m.players = {}
        self.assertAlmostEqual(m.zoom(100), self.base, places=2)

    def test_other_stages_and_other_cameras_get_its_percent(self):
        m = self.machine('Battlefield')
        m.put((-20, 0), (-150, -60))
        m.frame_them()
        for kind in range(1, 7):
            self.assertAlmostEqual(m.zoom(1, kind), self.base, places=2)
        m.id = 20
        self.assertAlmostEqual(m.zoom(), self.base, places=2)

    def test_it_only_writes_the_cobj_and_its_own_memory(self):
        m = self.machine('Battlefield')
        m.put((-20, 0), (-150, -60))
        m.frame_them()
        m.draw()
        writes, before = [], bytes(m.cpu.mem_read(wide.CAMERA + 8, 0x3F8))
        m.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda c, a, address, size, v, d: writes.append(address))
        m.draw()
        body = range(0x81700000, 0x81700000 + 0x2000)
        for address in writes:
            self.assertTrue(wide.STACK - 0x1000 <= address < wide.STACK + 0x10 or address in body
                            or wide.COBJ <= address < wide.COBJ + 0x100 or wide.COBJ2 <= address < wide.COBJ2 + 0x100, hex(address))
        self.assertLess(len({a for a in writes if a in body}), 32)  # Its view, how fast it's moving and what it's shown.
        self.assertEqual(bytes(m.cpu.mem_read(wide.CAMERA + 8, 0x3F8)), before)

    def test_onetts_cars_get_the_vanilla_range(self):
        zoomed, vanilla = self.machine('Battlefield'), wide.Machine()
        zoomed.put((-20, 0), (-150, -60))
        zoomed.zoom(30)
        moved = [zoomed.points[wide.COBJ, at] for at in (wide.SET_EYE, wide.SET_INTEREST)]
        zoomed.id = 20  # Then a match on Onett, whose first frame has to be the game's own already.
        zoomed.draw()
        vanilla.draw()
        self.assertNotEqual(moved, [vanilla.points[wide.COBJ, at] for at in (wide.SET_EYE, wide.SET_INTEREST)])
        for at in wide.SET_EYE, wide.SET_INTEREST:
            self.assertEqual(zoomed.points[wide.COBJ, at], vanilla.points[wide.COBJ, at])
        self.assertEqual(zoomed.visible_range(20), vanilla.visible_range(20))


for _name in STAGES:  # A test each, so they can run at the same time.
    setattr(ZoomTests, 'test_a_deep_recovery_shows_both_blast_zones_on_' + re.sub(r'\W+', '_', _name).lower(),
            lambda self, name=_name: self.deep_recovery(name))
    setattr(ZoomTests, 'test_its_percent_with_everyone_on_' + re.sub(r'\W+', '_', _name).lower(),
            lambda self, name=_name: self.on_the_stage(name))
    setattr(ZoomTests, 'test_it_stays_on_its_side_on_' + re.sub(r'\W+', '_', _name).lower(),
            lambda self, name=_name: self.only_its_side(name))
    setattr(ZoomTests, 'test_up_high_shows_the_top_blast_zone_on_' + re.sub(r'\W+', '_', _name).lower(),
            lambda self, name=_name: self.up_high(name))
    setattr(ZoomTests, 'test_launches_stay_in_view_without_a_rush_on_' + re.sub(r'\W+', '_', _name).lower(),
            lambda self, name=_name: self.launches(name))
    for _label in 'recovery', 'dips':
        setattr(ZoomTests, f'test_{_label}_go_out_and_in_once_on_' + re.sub(r'\W+', '_', _name).lower(),
                lambda self, name=_name, label=_label: self.goes_out_and_in_once(name, label))
    setattr(ZoomTests, 'test_jumps_dont_move_it_on_' + re.sub(r'\W+', '_', _name).lower(),
            lambda self, name=_name: self.jumps(name))


class Zoom0Tests(ZoomTests, unittest.TestCase):
    percent = 0


class Zoom10Tests(ZoomTests, unittest.TestCase):
    percent = 10


class Zoom20Tests(ZoomTests, unittest.TestCase):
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
        self.assertEqual({path.name for path in wide.build.RECOVERY.glob('*.txt')}, set(wide.build.RECOVERY_CODES.values()))
        for percent, text in wide.build.RECOVERY_CODES.items():
            self.assertIn(f'Recovery Zoom ({percent}%) v', (wide.build.RECOVERY / text).read_text(encoding='utf-8').splitlines()[0])

    def test_only_the_zoomed_out_codes_share_its_addresses(self):
        mine = {address for code in CODES.values() for _, address, _ in code}
        for path in (ROOT / 'slippi-gecko-codes').glob('*/*.txt'):
            if path.parent not in (wide.build.FOLDER, wide.build.RECOVERY):
                for line in path.read_text(encoding='utf-8').splitlines():
                    if re.match(r'(C2|04|06)[0-9A-F]{6} ', line):
                        self.assertNotIn(0x80000000 | (int(line[:8], 16) & 0x1FFFFFF), mine, path.name)


if __name__ == '__main__':
    unittest.main()
