"""Fox Upthrow Followup Practice: how long you have on everyone, which percent comes next, the CPU's DI and the D-pad.

python tests/test_uthrow.py -v
Builds tests/uthrow_probe.c, which includes the production src/uthrow.c, and runs it as PowerPC code. Its window is checked
against scripts/uthrow_followups.py's, which real matches check, and src/uthrow_data.h against what that script writes. The
throws, hits and landings here are states the test puts the fighters in, frame by frame. It needs melee.iso at the repo root,
build/Start.dol, and unicorn in build/test-deps.
"""
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts'), str(ROOT / 'tests')]
import ic_handoffs as ics  # noqa: E402
import test_crouchcancel as crouch  # noqa: E402
import uthrow_followups as u  # noqa: E402

ELF = ROOT / 'build/uthrow-probe.elf'
(PHASE, PERCENT, REP, DI, HITS, ATTEMPTS, HIT, FRAME, WINDOW, STICK_X, STICK_Y, PLACED, WRITES, ENDED, NANA_OUT, HELD, CHOICES, STALE, CARD,
 TEXTS, CPU_SET) = range(21)
READY, THROWN, FOLLOW, DONE = 1, 2, 3, 4
(SWAP, START, END, CAP, REPEAT, POSITION, CPU_DI, ANGLE, BEHAVIOR, DISPLAY, OSDS, RESET, HELP, EXIT) = range(14)
SAVED_DISPLAY, SAVED_OSDS, SAVED_CAP, SAVED_POSITION, SAVED_CPU = range(5)
DEFAULTS = {SAVED_DISPLAY: 1, SAVED_OSDS: 1, SAVED_CAP: 1, SAVED_POSITION: 0, SAVED_CPU: 0}
FOX, FALCON, POPO, PUFF, FALCO, MARIO = 1, 2, 10, 15, 22, 0
CKINDS = {FOX: 2, FALCON: 0, POPO: 14, PUFF: 15, FALCO: 20, MARIO: 8}
WAIT, FALL, LANDING, FLY_TOP, FLY_N, THROW_HI, CATCH_WAIT, CAPTURE_WAIT, THROWN_HI, THROWN_F, SHINE = 14, 29, 42, 90, 88, 221, 216, 224, 241, 239, 360
LEFT, RIGHT, DOWN, UP = 1, 2, 4, 8
NO_END = 201
FACING, POS = 0x2C, 0xB0
# Events OSDs' texts, then the score's and the DI Display's, after the timer's.
HEADER, _, PUNISH, CONNECTED, CLOCK, SCORE, DI_TEXT = range(7)
RED, CYAN, GREEN, YELLOW = 0xFFA2BAFF, 0x00FFFFFF, 0x8DFF6EFF, 0xFFF000FF
BATTLEFIELD = [(-68.4, 68.4, 0, 0), (-57.6, -20, 27.2, 1), (20, 57.6, 27.2, 1), (-18.8, 18.8, 54.4, 1)]


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin', '-fno-strict-aliasing',
                    '-msdata=none', '-mcpu=750', '-nostdlib', '-Wl,-Ttext=0x80600000,-e,TestStart,--unresolved-symbols=ignore-all',
                    'tests/uthrow_probe.c', '-o', str(ELF)], cwd=ROOT, check=True)


def bits(value):
    return struct.unpack('>I', struct.pack('>f', value))[0]


class Event(crouch.Probe):
    elf = ELF

    def __init__(self, cpu=FALCO, floors=BATTLEFIELD, seed=1, saved=None):
        super().__init__()
        self.m.cpu.mem_map(0xCC008000, 0x1000)  # The GX pipe.
        for key, value in {**DEFAULTS, **(saved or {})}.items():
            self.call('TestSet', key, value)
        self.floors(floors)
        self.start(cpu, seed)

    def start(self, cpu, seed=1):
        ft = ics.fighter(cpu)
        self.kind = cpu
        self.call('TestFall', bits(ics.attribute(ft, ics.GRAVITY)), bits(ics.attribute(ft, ics.TERMINAL)))
        self.call('TestStart', cpu, CKINDS.get(cpu, 0), seed)
        self.you, self.cpu = (self.call('TestFighter', i) & 0xFFFFFFFF for i in range(2))

    def floors(self, floors):
        self.call('TestNoFloors')
        for i, (left, right, y, platform) in enumerate(floors):
            self.call('TestFloor', i, round(left * 100), round(right * 100), round(y * 100), platform)

    def info(self, key):
        return self.call('TestInfo', key)

    def at(self, who):
        return self.read((self.you, self.cpu)[who] + POS, '2f')

    def think(self, count=1):
        for _ in range(count):
            self.call('TestThink')
        return self

    def press(self, held, frames=1):
        for _ in range(frames):
            self.call('TestPad', held)
            self.think()
        return self

    def tap(self, held):
        """On its own, with the moment left and right wait for up."""
        return self.press(held).press(0, 5)

    def grab(self):
        self.call('TestState', 0, CATCH_WAIT)
        self.call('TestState', 1, CAPTURE_WAIT)
        return self.think()

    def throw(self):
        """An up throw, up to the first frame you can act."""
        lets_go, _, free = u.timing(self.kind)
        self.grab()
        self.call('TestState', 0, THROW_HI)
        self.call('TestState', 1, THROWN_HI)
        self.think(lets_go)
        self.call('TestHurt', 2, 1, 0)
        self.call('TestAir', 1)
        self.call('TestState', 1, FLY_TOP)
        self.call('TestHitstun', 1)
        self.think(free - lets_go)
        self.call('TestState', 0, WAIT)
        return self.think()

    def hit(self, frame):
        """Hit it at the end of a frame, from 1 on the first one you can act on, then see it on the next."""
        self.think(frame - 1)
        self.call('TestHurt', 13, 1, 6)
        self.call('TestHitstun', 1)
        self.call('TestState', 1, FLY_N)
        self.think()
        self.call('TestHurt', 0, 0, 0)
        return self.think()

    def land(self):
        self.call('TestAir', 0)
        self.call('TestState', 1, LANDING)
        self.call('TestHitstun', 0)
        return self.think()

    def round(self, hit=None):
        """A whole throw, and the wait for the next one."""
        self.throw()
        if hit:
            self.hit(hit)
        self.land()
        while self.info(PHASE) == DONE:
            self.think()
        return self.info(PERCENT)

    def lines(self, text, count=3):
        return [self.text(self.call('TestText', text, line)) for line in range(count)]

    def row(self, row, value):
        self.call('TestRow', row, value)

    def value(self, row):
        return self.call('TestRowValue', row)

    def shown(self, row):
        return self.text(self.call('TestRowText', row))

    def window(self, percent, angle=0, x=0., y=0., facing=1):
        value = self.call('TestWindow', percent, angle, round(x * 100), round(y * 100), facing)
        return value & 0xFFFF, bool(value >> 16)


class Numbers(unittest.TestCase):
    def test_the_throw_matches_real_ones(self):
        self.assertEqual(u.check(), [])
        # When they touched the floor after he let go, from the replays: (kind, percent, turn, frames).
        for kind, percent, turn, landed in (FOX, 0, u.MOST_DI, 35), (FALCO, 0, 0, 37), (FALCO, 0, u.MOST_DI, 36), (FALCON, 0, u.MOST_DI, 38):
            self.assertEqual(u.lands(kind, u.flight(kind, percent, turn)), landed)

    def test_the_header_has_the_scripts_numbers(self):
        text = (ROOT / 'src/uthrow_data.h').read_text(encoding='utf-8')
        rows = {row['kind']: row for row in json.loads((ROOT / 'notes/fox-uthrow/fox-uthrow.json').read_text(encoding='utf-8'))['rows']}
        self.assertEqual(len(rows), 26)
        for kind, row in rows.items():
            lets_go, _, free = u.timing(kind)
            ahead, up = u.held_at(kind)
            self.assertIn(f'[{kind}] = {{{lets_go}, {free}, {min(row["end_percent"] or 200, 200)}, {ahead:.4f}f, {up:.4f}f', text)
            self.assertIn(f'[{kind}] = {{{", ".join(str(round(low * 256)) for low in u.lows(kind)[:u.LOWS])}}}', text)
            self.assertEqual(row['window'][::20], [u.window(kind, percent)[0] for percent in range(0, 221, 20)])

    def test_the_end_percent_is_the_first_one_the_followup_misses(self):
        for row in json.loads((ROOT / 'notes/fox-uthrow/fox-uthrow.json').read_text(encoding='utf-8'))['rows']:
            late = [None if n is None else n - window for n, window in zip(row['double_jump'], row['window'])]
            end, least = row['end_percent'], row['least_late']
            good = [percent for percent, n in enumerate(late) if n is not None and n <= least]
            self.assertEqual(least, max(min(n for n in late if n is not None), 0))
            self.assertEqual(good[-1] + 1, end or len(late), row['character'])


class Window(unittest.TestCase):
    def test_everyone_at_every_percent_and_di(self):
        p = Event(floors=[(-1000, 1000, 0, 0)])
        for kind in u.KINDS:
            p.start(kind)
            for angle in (0, 16, 30, -45, 90, -90):
                across = math.sin(math.radians(angle))
                turn = math.copysign(18 * across * across, angle) if abs(across) >= .2875 else 0
                for percent in range(1, 201, 1 if angle in (0, 90) else 9):
                    self.assertEqual(p.window(percent, angle), u.window(kind, percent, turn), (u.NAMES[kind], percent, angle))

    def test_a_platform_ends_it_too_but_only_on_the_way_down(self):
        p = Event(FALCO, floors=BATTLEFIELD)
        flat = u.window(FALCO, 1)
        self.assertEqual(p.window(1), flat)  # He never gets as high as the top one's.
        under = p.window(40, 0, x=-38)
        self.assertTrue(under[1])
        path, waits = u.flight(FALCO, 40), u.timing(FALCO)[2] - u.timing(FALCO)[0]
        landed = next(n for n in range(1, 90) if path[n][1] < path[n - 1][1] and path[n][1] + u.lows(FALCO)[n] <= 27.2)
        self.assertEqual(under[0], landed - waits)
        self.assertLess(under[0], u.window(FALCO, 40)[0])
        self.assertEqual(p.window(40, 0, x=-90), u.window(FALCO, 40))  # Past the edge there's nothing to land on.

    def test_the_way_you_face_only_moves_where_it_starts(self):
        p = Event(FALCON)
        self.assertEqual(p.window(60, 40, facing=1), p.window(60, -40, facing=-1))


class Percents(unittest.TestCase):
    def test_the_example_ten_to_fifteen_five_times_each(self):
        p = Event()
        p.row(END, 15), p.row(START, 10), p.row(REPEAT, 5)
        p.think()
        seen = [p.info(PERCENT)] + [p.round(hit=4 if i % 2 else None) for i in range(31)]
        self.assertEqual(seen, [percent for percent in range(10, 16) for _ in range(5)] + [10, 10])
        self.assertEqual((p.info(HITS), p.info(ATTEMPTS)), (15, 31))
        self.assertEqual(p.lines(SCORE, 1), ['15/31'])

    def test_a_character_ends_at_its_last_followup(self):
        for kind, end in (PUFF, 107), (FALCO, 200), (MARIO, 98):
            p = Event(kind)
            self.assertEqual((p.value(START), p.value(END), p.value(CAP), p.shown(END)), (1, end, 1, f'{end}%'))
        p.row(START, 98)
        p.think()
        self.assertEqual((p.round(), p.value(CAP)), (98, 1))  # It does that one, then starts over.

    def test_off_or_your_own_end(self):
        p = Event(PUFF)
        p.row(CAP, 0)
        self.assertEqual((p.value(END), p.shown(END), p.call('TestSaved', SAVED_CAP)), (NO_END, 'No End', 0))
        p.row(START, 200)
        p.think()
        self.assertEqual([p.round(), p.round()], [201, 202])  # It keeps going.
        p.row(CAP, 1)
        self.assertEqual((p.value(START), p.value(END), p.call('TestSaved', SAVED_CAP)), (107, 107, 1))
        p.row(END, 50)
        self.assertEqual((p.value(START), p.value(END), p.value(CAP), p.call('TestSaved', SAVED_CAP)), (50, 50, 0, 0))
        p.row(START, 60)
        self.assertEqual((p.value(START), p.value(END)), (60, 60))
        p.row(START, 0), p.row(END, 2), p.think()
        self.assertEqual([p.info(PERCENT), p.round(), p.round(), p.round()], [0, 1, 2, 0])
        self.assertEqual([p.call('TestRange', row, what) for row in (START, END) for what in (0, 1)], [0, 200, 0, NO_END])
        p.row(CAP, 1), p.row(START, 150)  # Starting past the last followup turns it off too.
        self.assertEqual((p.value(END), p.value(CAP)), (150, 0))

    def test_a_shorter_repeat_goes_on_from_here(self):
        p = Event()
        p.row(REPEAT, 100)
        p.think()
        for _ in range(3):
            p.round()
        p.row(REPEAT, 2)
        self.assertEqual((p.info(PERCENT), p.round()), (1, 2))

    def test_what_isnt_saved_lasts_through_a_character_change(self):
        p = Event(PUFF)
        p.row(START, 20), p.row(REPEAT, 7), p.row(ANGLE, -33), p.row(CPU_DI, 1)
        saved = p.info(WRITES)
        p.call('TestRestart')
        p.start(MARIO)
        self.assertEqual([p.value(row) for row in (START, END, REPEAT, CPU_DI, ANGLE)], [20, 98, 7, 1, -33])  # Its own last followup.
        p.row(END, 44)
        p.call('TestRestart')
        p.start(PUFF)
        self.assertEqual([p.value(row) for row in (START, END, CAP)], [20, 44, 0])
        p.start(PUFF)  # And not past leaving.
        self.assertEqual([p.value(row) for row in (START, END, REPEAT, CPU_DI, ANGLE)], [1, NO_END, 1, 0, 0])
        self.assertEqual(saved, 0)


class Throws(unittest.TestCase):
    def test_they_stand_in_front_of_you_on_every_position(self):
        p = Event()
        p.think()
        for position in range(10):
            p.row(POSITION, position)
            p.think()
            (x, y), (its, height) = p.at(0), p.at(1)
            facing = p.read(p.you + FACING, 'f')[0]
            self.assertAlmostEqual((its - x) * facing, 8.1, places=2)
            self.assertEqual((round(y, 3), round(height, 3)), ({5: 27.2, 6: 54.4, 7: 27.2}.get(position, 0),) * 2)
            self.assertLessEqual(abs(its), abs(x) + 1e-3 if abs(x + its) > 1 else 99)  # It's the one nearer the middle.
            self.assertEqual((p.info(PHASE), p.call('TestSaved', SAVED_POSITION)), (READY, position))

    def test_a_stage_without_platforms(self):
        p = Event(floors=[(-85.57, 85.57, 0, 0)], saved={SAVED_POSITION: 6})
        p.think()
        self.assertEqual((p.at(0)[1], p.shown(POSITION)), (0, 'On Top Plat (N/A)'))
        for want in (0, 1, 2, 3, 4, 0):
            p.tap(RIGHT)
            self.assertEqual(p.value(POSITION), want)
        p.tap(LEFT)
        self.assertEqual(p.value(POSITION), 4)

    def test_which_frame_you_hit_it_on(self):
        p = Event()
        p.think()
        window = p.info(WINDOW)
        self.assertEqual(window, u.window(FALCO, 1)[0])
        self.assertEqual(p.lines(PUNISH), ['Punish', f'{window}f', ''])
        self.assertEqual(p.lines(CONNECTED), ['Connected', '-', ''])
        hits = (1, CYAN), (window, CYAN), (window + 1, GREEN), (window + 4, GREEN), (window + 5, YELLOW), (window + 8, YELLOW), (window + 9, RED)
        for frame, color in hits:
            p.row(START, 1)
            p.think()
            p.throw().hit(frame)
            self.assertEqual((p.info(HIT), p.info(FRAME)), (1, frame))
            self.assertEqual(p.lines(CONNECTED), ['Connected', f'{frame}f', ''])
            self.assertEqual(p.call('TestColor', CONNECTED, 1) & 0xFFFFFFFF, color)
            p.hit(3)  # Only the first one's counted.
            self.assertEqual((p.info(FRAME), p.info(HITS) - p.info(ATTEMPTS)), (frame, 1))
            p.land()
        p.think(60)  # It's still up for the next one, until you throw it.
        self.assertEqual((p.info(PHASE), p.lines(CONNECTED)[1]), (READY, f'{window + 9}f'))
        p.throw()
        self.assertEqual(p.lines(CONNECTED)[1], '-')
        p.land()
        self.assertEqual(p.lines(CONNECTED), ['Connected', 'MISS', ''])
        self.assertEqual(p.call('TestColor', CONNECTED, 1) & 0xFFFFFFFF, RED)
        self.assertEqual((p.info(HITS), p.info(ATTEMPTS)), (len(hits), len(hits) + 1))

    def test_lasers_arent_followups_and_a_regrab_is(self):
        p = Event()
        p.think()
        p.throw()
        p.call('TestHurt', 2, 1, 0)
        p.think(3)
        self.assertEqual((p.info(HIT), p.info(PHASE)), (0, FOLLOW))
        p.grab()
        self.assertEqual((p.info(HIT), p.info(FRAME), p.info(HITS)), (1, 4, 1))
        p.call('TestAir', 0)
        p.think(30)  # Held on the ground isn't landing.
        self.assertEqual(p.info(PHASE), FOLLOW)
        p.throw().land()
        self.assertEqual((p.info(HITS), p.info(ATTEMPTS)), (1, 1))

    def test_it_does_its_behavior_on_the_first_frame_it_can_act(self):
        x, a, b, left, right = 0x400, 0x100, 0x200, -100, 100
        wants = [None, (x, 0, 0, 0, 0), None, (a, 0, 0, 0, 0), (0, 0, 0, right, 0), (0, 0, 0, left, 0), (0, 0, 0, 0, 100), (0, 0, 0, 0, left),
                 (b, 0, left, 0, 0)]
        names = ['None', 'Jump', 'Air Dodge', 'Neutral Air', 'Forward Air', 'Back Air', 'Up Air', 'Down Air', 'Down B']
        def pressed(p):
            return tuple(p.call('TestPressed', i) for i in range(1, 6))
        def count(p):
            return p.call('TestPressed', 0)
        for option, (want, name) in enumerate(zip(wants, names)):
            with self.subTest(name):
                p = Event()
                p.row(BEHAVIOR, option)
                self.assertEqual((p.shown(BEHAVIOR), p.call('TestSaved', SAVED_CPU)), (name, option))
                p.think()
                p.throw()
                facing = struct.unpack('>f', p.m.cpu.mem_read(p.cpu + FACING, 4))[0]
                p.think(20)
                self.assertEqual(count(p), 0)  # Not in hitstun.
                p.call('TestHitstun', 0)
                p.think()
                if name == 'Air Dodge':
                    self.assertEqual((count(p), pressed(p)[0], abs(pressed(p)[1])), (1, 0, 100))  # Out of the tumble first.
                    p.think()
                    self.assertEqual((count(p), pressed(p)), (2, (-0x80000000 | 0x40, 0, 0, 0, 0)))
                elif want:
                    want = (*want[:3], int(want[3] * facing), want[4])
                    self.assertEqual((count(p), pressed(p)), (1, want))
                before = count(p)
                p.think(5)
                self.assertEqual(count(p), before)  # Once,
                p.call('TestState', 1, FLY_TOP)
                p.call('TestHurt', 9, 1, 0)
                p.call('TestHitstun', 1)
                p.think(10)
                self.assertEqual(count(p), before)
                p.call('TestHitstun', 0)
                p.think(2)
                self.assertEqual(count(p), 2 * before)  # and again after another hit.

    def test_its_own_hitlag_isnt_a_new_hit_and_its_bomb_goes(self):
        p = Event()
        p.row(BEHAVIOR, 8)
        p.think()
        p.throw()
        p.call('TestHitstun', 0)
        p.think(3)
        p.call('TestHurt', 0, 0, 5)  # It hit you.
        p.think(5)
        p.call('TestHurt', 0, 0, 0)
        p.call('TestItem')
        p.think(3)
        self.assertEqual((p.call('TestPressed', 0), p.info(HIT), p.info(PHASE), p.call('TestItems')), (1, 0, FOLLOW, 1))
        p.think(26)
        self.assertEqual((p.info(PHASE), p.call('TestItems')), (READY, 0))

    def test_dying_ends_it(self):
        p = Event()
        p.think()
        p.throw().hit(5)
        p.call('TestDead', 1, 1)
        p.think()
        self.assertEqual((p.info(PHASE), p.info(ATTEMPTS)), (DONE, 1))
        p.think(14)
        self.assertEqual((p.info(PHASE), p.call('TestPercentGone', 1)), (DONE, 1))
        p.think()
        self.assertEqual((p.info(PHASE), p.info(PERCENT), p.call('TestPercentGone', 1)), (READY, 2, 0))  # Its percent's back.
        p.throw()
        p.call('TestDead', 0, 1)  # You: the same one again.
        p.think()
        self.assertEqual((p.info(PHASE), p.info(PERCENT), p.info(ATTEMPTS), p.call('TestPercentGone', 0)), (READY, 2, 1, 0))

    def test_its_over_soon_after_it_can_act_or_lands(self):
        def frames(p):
            for frame in range(200):
                if p.info(PHASE) == READY:
                    return frame
                p.think()
        def thrown(late):
            p = Event()
            p.think()
            p.throw()
            p.think(20)
            self.assertEqual(p.info(PHASE), FOLLOW)  # Still in hitstun.
            p.call('TestHitstun', 0)
            return p.think(late)
        self.assertEqual(frames(thrown(0)), 31)       # 30 frames it could have acted, then the next one.
        self.assertEqual(frames(thrown(0).land()), 15)  # Or 15 after it lands,
        self.assertEqual(frames(thrown(24).land()), 5)  # but never later than the 30.
        p = thrown(25)
        p.hit(1)  # A late hit still connects, and starts the count over.
        self.assertEqual((p.info(HIT), p.info(PHASE)), (1, FOLLOW))
        p.think(20)
        self.assertEqual(p.info(PHASE), FOLLOW)

    def test_anything_but_an_up_throw_is_the_same_one_again(self):
        def shined(p):
            p.call('TestHurt', 5, 1, 4)
            p.call('TestState', 1, FLY_N)
        def forward(p):
            p.grab()
            p.call('TestState', 1, THROWN_F)
            p.think(5)
            p.call('TestState', 1, FLY_N)
        def let_go(p):
            p.grab()
            p.call('TestState', 1, WAIT)
        for spoil in shined, forward, let_go:
            p = Event()
            p.think()
            before = p.info(PLACED)
            spoil(p)
            p.think(60)
            self.assertEqual((p.info(PHASE), p.info(PERCENT), p.info(ATTEMPTS), p.info(PLACED)), (READY, 1, 0, before + 1), spoil.__name__)

    def test_pummels_give_you_longer(self):
        p = Event()
        p.think()
        p.grab()
        p.call('TestHurt', 30, 1, 0)
        p.think()
        self.assertEqual(p.info(WINDOW), u.window(FALCO, 31)[0])
        p.throw()
        self.assertEqual((p.info(PHASE), p.info(WINDOW)), (FOLLOW, u.window(FALCO, 31)[0]))

    def test_moves_dont_go_stale_and_nana_sits_out(self):
        p = Event(POPO)
        p.call('TestFollower')
        p.call('TestStale')
        p.think()
        self.assertEqual((p.info(STALE), p.info(NANA_OUT)), (0, 1))


class DITests(unittest.TestCase):
    def held(self, p):
        """The stick through the throw, having checked it's let go of before and after."""
        self.assertEqual((p.info(STICK_X), p.info(STICK_Y)), (0, 0))
        p.grab()
        self.assertEqual((p.info(STICK_X), p.info(STICK_Y)), (0, 0))
        p.call('TestState', 1, THROWN_HI)
        p.think()
        stick = p.info(STICK_X), p.info(STICK_Y)
        p.call('TestState', 1, FLY_TOP)
        p.call('TestAir', 1)
        p.think()
        self.assertEqual((p.info(STICK_X), p.info(STICK_Y), p.info(CPU_SET)), (0, 0, 15000))
        return stick

    def test_the_angle_is_the_stick(self):
        for angle, stick in (0, (0, 0)), (90, (127, 0)), (-90, (-127, 0)), (-30, (-63, 109)), (45, (89, 89)):
            p = Event()
            p.row(ANGLE, angle)
            p.think()
            self.assertEqual(p.info(DI), angle)
            got = self.held(p)
            self.assertTrue(all(abs(a - b) <= 1 for a, b in zip(got, stick)), (angle, got))

    def test_the_display_says_the_next_throws(self):
        for angle, lines in ((0, ['No DI']), (-90, ['90 Left']), (45, ['45 Right']), (12, ['12 Right'])):
            p = Event()
            p.row(ANGLE, angle)
            p.think()
            self.assertEqual(p.lines(DI_TEXT, 1), lines)
        self.assertEqual([p.shown(ANGLE), p.row(ANGLE, 0), p.shown(ANGLE), p.row(ANGLE, -7), p.shown(ANGLE)], ['12 Right', None, '0 (No DI)', None, '-7 Left'])
        self.assertEqual((p.call('TestDisplay', 0), p.call('TestDisplay', 2)), (0, 2))
        self.assertEqual([p.call('TestStarted', i, 0) for i in range(2)], [10, 2])
        p.row(DISPLAY, 0)
        p.think()
        self.assertEqual((p.call('TestHidden', DI_TEXT), p.call('TestDisplay', 2), p.call('TestSaved', SAVED_DISPLAY)), (1, 0, 0))
        self.assertEqual((p.call('TestHidden', PUNISH), p.call('TestHidden', SCORE)), (0, 0))
        p.row(OSDS, 0)
        p.think()
        self.assertEqual((p.call('TestHidden', PUNISH), p.call('TestHidden', CONNECTED), p.call('TestSaved', SAVED_OSDS)), (1, 1, 0))

    def test_random_is_shown_before_the_throw_and_new_each_time(self):
        p = Event(seed=5)
        p.row(CPU_DI, 1)
        p.think()
        seen = []
        for _ in range(40):
            angle = p.info(DI)
            seen.append(angle)
            self.assertEqual(p.lines(DI_TEXT, 1), [f'{abs(angle)} {"Left" if angle < 0 else "Right"}' if angle else 'No DI'])
            x, y = self.held(p)
            self.assertLess(abs(math.degrees(math.atan2(x, y)) - angle), 1.5)
            p.land().think(45)
        self.assertGreater(len(set(seen)), 25)
        self.assertTrue(min(seen) < -45 and max(seen) > 45 and all(-90 <= n <= 90 for n in seen))


class DPad(unittest.TestCase):
    def test_down_starts_over_from_the_first_percent(self):
        p = Event()
        p.row(START, 30), p.row(REPEAT, 2)
        p.think()
        for _ in range(3):
            p.round()
        self.assertEqual((p.info(PERCENT), p.info(REP)), (31, 1))
        p.throw()
        placed = p.info(PLACED)
        p.press(DOWN, 10)
        self.assertEqual((p.info(PERCENT), p.info(REP), p.info(PHASE), p.info(ATTEMPTS), p.info(PLACED)), (30, 0, READY, 3, placed + 1))

    def test_left_and_right_go_through_the_positions(self):
        p = Event()
        p.think()
        seen = []
        for _ in range(10):
            p.tap(RIGHT)
            seen.append(p.value(POSITION))
        self.assertEqual(seen, [1, 2, 3, 4, 5, 6, 7, 8, 9, 0])
        p.press(LEFT, 40)  # Held is one press.
        self.assertEqual((p.value(POSITION), p.value(ANGLE)), (9, 0))

    def test_up_with_left_or_right_turns_the_di_and_not_the_position(self):
        p = Event()
        p.think()
        p.press(UP, 3).press(UP | LEFT, 3).press(UP, 3)
        self.assertEqual((p.value(ANGLE), p.info(DI)), (-1, -1))
        p.press(UP | RIGHT).press(UP).press(UP | RIGHT).press(UP).press(UP | RIGHT).press(0, 6)
        self.assertEqual(p.info(DI), 2)
        p.press(LEFT, 2).press(LEFT | UP, 2).press(0, 6)  # Left a moment before up.
        self.assertEqual((p.info(DI), p.value(POSITION)), (1, 0))
        p.press(UP).press(UP | RIGHT, 300)  # Held, it keeps going, to the most DI there is.
        self.assertEqual((p.info(DI), p.value(POSITION), p.info(WRITES)), (90, 0, 0))

    def test_from_random_its_the_angle_on_screen(self):
        p = Event(seed=9)
        p.row(CPU_DI, 1)
        p.think()
        angle = p.info(DI)
        p.press(UP).press(UP | LEFT).press(0, 6)
        self.assertEqual((p.value(CPU_DI), p.value(ANGLE), p.info(DI)), (0, angle - 1, angle - 1))
        p.round()
        self.assertEqual(p.info(DI), angle - 1)

    def test_up_never_taunts(self):
        p = Event()
        p.think().press(UP)
        self.assertTrue(p.info(HELD) & UP)

    def test_the_menu_stops_it(self):
        p = Event()
        p.think()
        p.call('TestPause', 1)
        p.press(DOWN).press(RIGHT, 9)
        self.assertEqual((p.value(POSITION), p.call('TestHidden', PUNISH), p.call('TestHidden', SCORE), p.call('TestHidden', DI_TEXT)), (0, 1, 1, 1))


class Menu(unittest.TestCase):
    def test_the_rows(self):
        p = Event()
        self.assertEqual(p.info(CHOICES), 126)  # Only Fox, and everyone.
        self.assertEqual(p.info(TEXTS), 7)
        for row in range(EXIT + 1):
            for line in range(4):
                at = p.call('TestDescription', row, line)
                self.assertLessEqual(len(p.text(at)) if at else 0, 58)
        p.call('TestExit')
        self.assertEqual((p.info(ENDED), p.info(CARD)), (13, 1))

    def test_saved_settings_load_and_the_rest_dont(self):
        p = Event(PUFF, saved={SAVED_DISPLAY: 0, SAVED_OSDS: 0, SAVED_CAP: 0, SAVED_POSITION: 7, SAVED_CPU: 4})
        self.assertEqual([p.value(row) for row in (DISPLAY, OSDS, CAP, POSITION, BEHAVIOR)], [0, 0, 0, 7, 4])
        self.assertEqual((p.value(END), p.info(WRITES)), (NO_END, 0))

    def test_reset_stats(self):
        p = Event()
        p.think()
        p.round(hit=3)
        p.call('TestResetStats')
        p.think()
        self.assertEqual(p.lines(SCORE, 1), ['0/0'])


if __name__ == '__main__':
    build()
    unittest.main()
