"""Wallriding: the game's own code against open air, and Up-B Sweetspot's angles against the game's own code.

scripts/wallride.py flies the up-Bs on each legal stage's collision from the ISO. The event's side runs the
production src/wallride.h and src/upbsweetspot.c on that same collision."""
from concurrent.futures import ProcessPoolExecutor
import math
from pathlib import Path
import os
import struct
import sys
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'scripts')]
import test_settings as fixtures  # noqa: E402  Puts build/test-deps on sys.path first.
import wallride  # noqa: E402
from unicorn import UC_HOOK_MEM_WRITE  # noqa: E402
from test_lowlaser import load_probe  # noqa: E402
from test_upbsweetspot import build  # noqa: E402

KINDS = {'Fox': 1, 'Falco': 22}
TRAVEL = {'Fox': 81.5, 'Falco': 60.1}
RIDDEN, CAST = wallride.RIDDEN, wallride.CAST
STEEPEST_STOPPED = dict.fromkeys(('Sheik', 'Zelda', 'Mewtwo', 'Pikachu'), 44) | {'Pichu': 39}
RIGHT, LEFT = 1, 0
STAGE_MEMORY = [(wallride.STAGE_AT, 0x40000), (wallride.HEAP, 0x80000)]
GREEN, RED = 0x00FF00, 0xFF0000
BLUE, WHITE = (0x30, 0xc8, 0xff, 0xff), (0xff, 0xff, 0xff, 0xff)


def rises(name):
    stopped = [STEEPEST_STOPPED[name]] if name in STEEPEST_STOPPED else []
    return name, wallride.heights(name, (*range(20, 91, 10), 45, *stopped))


def rides(job):
    """Whether each (out, h, angle) grabs the ledge."""
    name, stage, launches = job
    rider = wallride.Rider(name, stage)
    ends = []
    for out, h, angle in launches:
        rider.launch(out, h, angle)
        for frame in range(70):
            if rider.result:
                break
            rider.step(0) if frame else rider.frame_after_animation()
        ends.append(rider.result)
    return ends


class HeightTests(unittest.TestCase):
    """The myth: up-B into a wall goes higher than the same angle in open air."""
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(min(12, os.cpu_count() or 1)) as pool:
            cls.rises = dict(pool.map(rises, CAST))

    def test_nobody_rises_any_higher_on_a_wall(self):
        for name, angles in self.rises.items():
            for angle, (air, wall, _) in angles.items():
                with self.subTest(name=name, angle=angle):
                    self.assertLess(wall, air + .05)

    def test_everyone_but_the_teleports_and_quick_attack_rises_just_as_far(self):
        for name in set(CAST) - set(STEEPEST_STOPPED):
            for angle, (air, wall, _) in self.rises[name].items():
                with self.subTest(name=name, angle=angle):
                    self.assertAlmostEqual(wall, air, 1)

    def test_fox_and_falco_do_ride_it(self):
        for name in KINDS:
            self.assertTrue(all(self.rises[name][angle][2] for angle in (20, 30, 40, 50, 60, 70)))

    def test_a_wall_ends_a_teleport_or_quick_attack_that_hits_it_too_head_on(self):
        for name, stopped in STEEPEST_STOPPED.items():
            with self.subTest(name=name):
                air, wall, _ = self.rises[name][stopped]
                self.assertLess(wall, air - 5)
                for angle in 45, 50, 60, 70:
                    self.assertAlmostEqual(self.rises[name][angle][1], self.rises[name][angle][0], 1)


class EventWall:
    """The event's own answers, on a stage's collision."""
    def __init__(self, rider, stage):
        rider.place(stage)
        self.right, self.blast, self.kind = rider.ledge, rider.blast, KINDS[rider.name]
        self.m = m = fixtures.Machine()
        m.cpu.mem_map(wallride.STAGE_AT, 0x200000)
        load_probe(m, 'upbsweetspot-probe.elf', 'TestUpBLoaded')
        m.call('TestUpBInit', 2)
        for at, size in STAGE_MEMORY:
            m.cpu.mem_write(at, bytes(rider.uc.mem_read(at, size)))
        for at in self.statics():
            m.cpu.mem_write(at, bytes(rider.uc.mem_read(at, 4)))
        m.cpu.mem_write(self.special, bytes(rider.special[:0x200]))
        self.place(RIGHT)

    special = wallride.STAGE_AT + 0x1F0000

    def place(self, side):
        self.outward = 1 if side == RIGHT else -1
        self.ledge = self.outward * self.right[0], self.right[1]
        self.m.call('TestUpBWall', self.kind, self.special, side,
                    *(round(v * 100) & 0xFFFFFFFF for v in (*self.ledge, self.blast / 100)))

    def statics(self):
        """stc_colldata, stc_collvert and stc_collline, R13 - 0x51EC to - 0x51E4."""
        return [0x804DB6A0 - offset for offset in (0x51EC, 0x51E8, 0x51E4)]

    def info(self, key):
        value = self.m.call('TestUpBWallInfo', key)
        return value - (1 << 32) if value >> 31 else value

    def marks(self, b0xx=False):
        """Each mark's (height from the ledge, angle, plain)."""
        base = 100 * b0xx
        return [(self.info(base + 10 + 3 * i) / 100 - self.ledge[1], self.info(base + 11 + 3 * i),
                 self.info(base + 12 + 3 * i)) for i in range(self.info(base + 6))]

    def aim(self, out, h, angle=45):
        """Whether the stick rides, whether the ledge needs a ride, that ride's angle, and the live line's color."""
        self.m.call('TestUpBWallAim', round((self.ledge[0] + self.outward * out) * 100) & 0xFFFFFFFF,
                    round((self.ledge[1] + h) * 100) & 0xFFFFFFFF, round(angle * 10))
        return self.info(1), self.info(2), self.info(3) / 100, self.info(5)


class EventTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()
        riders = {name: wallride.Rider(name, RIDDEN) for name in KINDS}
        cls.walls = {(name, stage): EventWall(riders[name], stage) for name in KINDS for stage in wallride.STAGES}

    def fly(self, launches):
        """{(name, stage): launches} to each one's results, flown a few at a time in parallel."""
        jobs = [(*key, row[i:i + 25]) for key, row in launches.items() for i in range(0, len(row), 25)]
        with ProcessPoolExecutor(min(12, os.cpu_count() or 1)) as pool:
            results = {key: [] for key in launches}
            for (name, stage, _), ends in zip(jobs, pool.map(rides, jobs)):
                results[name, stage] += ends
        return results

    def test_every_mark_grabs_the_ledge_from_anywhere_inside_the_ring(self):
        launches = {}
        for (name, stage), wall in self.walls.items():
            launches[name, stage] = [
                (out, h, angle) for b0xx in (False, True) for h, angle, _ in wall.marks(b0xx)
                for out in (0, 4, 12, 28, 45) if out < TRAVEL[name] * math.cos(math.radians(angle)) - 1]
        self.assertGreater(sum(map(len, launches.values())), 300)
        for key, ends in self.fly(launches).items():
            for launch, end in zip(launches[key], ends):
                with self.subTest(key=key, launch=launch):
                    self.assertEqual(end, 'ledge')

    def test_which_marks_each_stage_gets(self):
        found = {key: [angle for _, angle, _ in wall.marks()] for key, wall in self.walls.items()}
        every = [20, 30, 40, 50, 60, 70]
        self.assertEqual(found['Fox', "Yoshi's Story"], every)
        self.assertEqual(found['Fox', 'Final Destination'], every)
        self.assertEqual(found['Fox', 'Fountain of Dreams'], every)
        self.assertEqual(found['Falco', "Yoshi's Story"], every)
        # Undersides close to the ledge: nothing on Battlefield, and only the lowest angle or none on the others.
        self.assertEqual(found['Fox', 'Battlefield'], [])
        self.assertEqual(found['Falco', 'Battlefield'], [])
        self.assertEqual(found['Fox', 'Pokemon Stadium'], [])
        self.assertEqual(found['Fox', 'Dream Land'], [20])

    def test_foxs_marks_on_yoshis_story_are_all_above_the_blast_zone(self):
        wall = self.walls['Fox', "Yoshi's Story"]
        bottom = wall.blast - wall.ledge[1]
        self.assertLess(-13 - TRAVEL['Fox'], bottom)  # Straight up to the X would start under it.
        for b0xx in False, True:
            self.assertTrue(all(h > bottom for h, *_ in wall.marks(b0xx)))

    def test_the_b0xx_marks_are_its_eleven_angles_with_45_plain(self):
        marks = self.walls['Fox', "Yoshi's Story"].marks(True)
        self.assertEqual([angle for _, angle, _ in marks], [23, 27, 32, 36, 40, 45, 50, 54, 58, 63, 67])
        self.assertEqual([angle for _, angle, plain in marks if plain], [45])
        self.assertEqual(sorted(marks, reverse=True), marks)

    def test_the_left_side_has_the_same_marks(self):
        for key, wall in self.walls.items():
            with self.subTest(key=key):
                right = wall.marks()
                wall.place(LEFT)
                left = wall.marks()
                wall.place(RIGHT)
                self.assertEqual([m[1:] for m in left], [m[1:] for m in right])
                for a, b in zip(left, right):
                    self.assertAlmostEqual(a[0], b[0], 1)

    def grid(self, wall):
        for h in range(-85, -20, 11):
            for out in (1, 4, 12, 26, 40):
                if h + wall.ledge[1] > wall.blast + 1:
                    yield out, h

    def test_the_angle_it_says_you_need_grabs_the_ledge(self):
        launches = {}
        for key, wall in self.walls.items():
            for out, h in self.grid(wall):
                _, needs, angle, _ = wall.aim(out, h)
                if needs and 17 <= angle <= 73:  # Closer to straight, the stick can't aim it.
                    launches.setdefault(key, []).append((out, h, angle))
        self.assertGreater(sum(map(len, launches.values())), 90)
        for key, ends in self.fly(launches).items():
            for launch, end in zip(launches[key], ends):
                with self.subTest(key=key, launch=launch):
                    self.assertEqual(end, 'ledge')

    def test_a_green_ride_grabs_and_a_red_one_doesnt(self):
        launches, colors = {}, {}
        for key, wall in self.walls.items():
            for out, h in self.grid(wall):
                for angle in range(18, 73, 9):
                    ride, _, _, color = wall.aim(out, h, angle)
                    if ride and color in (GREEN, RED):
                        launches.setdefault(key, []).append((out, h, angle))
                        colors.setdefault(key, []).append(color)
        shown = [color for row in colors.values() for color in row]
        self.assertGreater(shown.count(GREEN), 30)
        self.assertGreater(shown.count(RED), 100)
        for key, ends in self.fly(launches).items():
            for launch, color, end in zip(launches[key], colors[key], ends):
                with self.subTest(key=key, launch=launch):
                    (self.assertEqual if color == GREEN else self.assertNotEqual)(end, 'ledge')

    def drawn(self, wall):
        """One drawn frame's vertices, as (x, y, color)."""
        writes, pipe = [], 0xCC008000
        hook = wall.m.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda cpu, access, at, size, value, data: writes.append(
            value & ((1 << size * 8) - 1)), begin=pipe, end=pipe + 3)
        wall.m.call('TestUpBDraw')
        wall.m.cpu.hook_del(hook)
        real = lambda v: struct.unpack('>f', struct.pack('>I', v))[0]  # noqa: E731
        return [(real(x), real(y), tuple(color)) for x, y, _, *color in zip(*[iter(writes)] * 7)]

    def test_a_tick_and_its_angle_are_drawn_at_each_marks_height(self):
        wall = EventWall(wallride.Rider('Fox', RIDDEN), RIDDEN)
        wall.m.cpu.mem_map(0xCC008000, 0x1000)
        with_marks = self.drawn(wall)
        for h, angle, _ in wall.marks():
            y = h + wall.ledge[1]
            tick = [(round(x - wall.ledge[0], 2), color) for x, at, color in with_marks if abs(at - y) < .02]
            self.assertIn((3, BLUE), tick)
            self.assertIn((7, BLUE), tick)
            number = [x - wall.ledge[0] for x, at, color in with_marks
                      if abs(at - y) < 1.4 and color == WHITE and 7.5 < x - wall.ledge[0] < 12.5]
            bars = {2: 5, 3: 5, 4: 4, 5: 5, 6: 6, 7: 3, 0: 6}
            self.assertEqual(len(number), 2 * (bars[angle // 10] + bars[0]))

    def test_aiming_from_inside_the_ring_the_lines_run_up_the_wall(self):
        wall = EventWall(wallride.Rider('Fox', RIDDEN), RIDDEN)
        wall.m.cpu.mem_map(0xCC008000, 0x1000)
        ride, needs, angle, color = wall.aim(12, -70, 51)
        self.assertEqual((ride, needs, color), (1, 1, GREEN))
        lines = self.drawn(wall)[-13:-4]  # The needed ride, the live one and its dot, then the X.
        self.assertEqual([v[2] for v in lines], [WHITE] * 4 + [(0, 255, 0, 255)] * 5)
        out, h = zip(*((x - wall.ledge[0], y - wall.ledge[1]) for x, y, _ in lines))
        self.assertAlmostEqual(h[3], -7, 1)  # 6 over the X, up the wall.
        self.assertAlmostEqual(h[8], -70 + 81.5 * math.sin(math.radians(51)), 1)
        for start, contact in (0, 1), (4, 5):
            self.assertAlmostEqual(out[start], 12, 1)
            self.assertLess(out[contact], 1)
            self.assertLess(h[contact], h[3])

    def test_on_or_past_the_ring_the_ledge_needs_no_ride(self):
        wall = self.walls['Fox', "Yoshi's Story"]
        for angle in 30, 45, 60:
            a = math.radians(angle)
            for past in 0, 3, 10:
                far = TRAVEL['Fox'] + past
                self.assertEqual(wall.aim(6.5 + far * math.cos(a), -13 - far * math.sin(a), angle)[1], 0)


if __name__ == '__main__':
    unittest.main()
