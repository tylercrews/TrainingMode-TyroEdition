"""Fox Upthrow Followup Practice: how long you have on everyone, which percent comes next, the CPU's DI and the D-pad.

python tests/test_uthrow.py -v
Builds tests/uthrow_probe.c, which includes the production src/uthrow.c, and runs it as PowerPC code. Its window is checked
against scripts/uthrow_followups.py's, which real matches check, and src/uthrow_data.h against what that script writes. The
throws, hits and landings here are states the test puts the fighters in, frame by frame. It needs melee.iso at the repo root,
build/Start.dol, and unicorn in build/test-deps. ShowBest runs the event's own inputs on the game's Fox, frame by frame.
"""
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import unittest

import numpy as np

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts'), str(ROOT / 'tests')]
import ic_handoffs as ics  # noqa: E402
import test_crouchcancel as crouch  # noqa: E402
import uthrow_fastest_uair as fastest  # noqa: E402
import uthrow_followups as u  # noqa: E402

ELF = ROOT / 'build/uthrow-probe.elf'
(PHASE, PERCENT, REP, DI, HITS, ATTEMPTS, HIT, FRAME, WINDOW, STICK_X, STICK_Y, PLACED, WRITES, ENDED, NANA_OUT, HELD, CHOICES, STALE, CARD,
 TEXTS, CPU_SET, SLOT, SHOW_HELD, SHOW_X, SHOW_Y, SHOW_C, SUPPRESSED, OVERLAY, LEFT_OF_THROW, OVERLAID, UP_AIR_IN, WAITED) = range(32)
READY, THROWN, FOLLOW, DONE = 1, 2, 3, 4
(SWAP, SHOW, START, FIRST, END, CAP, REPEAT, POSITION, CPU_DI, ANGLE, BEHAVIOR, TECH, DISPLAY, OSDS, THROW_OVERLAY, UPAIR_OVERLAY, DOUBLE_JUMP,
 SUPPRESS, RESET, HELP, EXIT) = range(21)
SAVED_DISPLAY, SAVED_OSDS, SAVED_CAP, SAVED_POSITION, SAVED_CPU, SAVED_SUPPRESS, SAVED_DOUBLE_JUMP, SAVED_THROW, SAVED_UPAIR, SAVED_TECH, SAVED_FIRST = range(11)
DEFAULTS = {SAVED_DISPLAY: 1, SAVED_OSDS: 1, SAVED_CAP: 1, SAVED_POSITION: 0, SAVED_CPU: 0, SAVED_SUPPRESS: 0, SAVED_DOUBLE_JUMP: 1,
            SAVED_THROW: 1, SAVED_UPAIR: 1, SAVED_TECH: 0, SAVED_FIRST: 0}
FOX, FALCON, POPO, PUFF, FALCO, MARIO = 1, 2, 10, 15, 22, 0
CKINDS = {FOX: 2, FALCON: 0, POPO: 14, PUFF: 15, FALCO: 20, MARIO: 8}
KNEE_BEND, WAIT, FALL, LANDING, FLY_TOP, FLY_N, THROW_HI, CATCH_WAIT, CAPTURE_WAIT, THROWN_HI, THROWN_F, SHINE, UP_AIRING, DOUBLE_JUMPING, JUMPING, JAB, UP_TILT, UP_SMASH = 24, 14, 29, 42, 90, 88, 221, 216, 224, 241, 239, 360, 68, 27, 25, 44, 56, 63
DOWN_BOUND, DOWN_WAIT, DOWN_ATTACK, TECH_IN_PLACE, TECH_ROLL = 183, 184, 187, 199, 200
LEFT, RIGHT, DOWN, UP = 1, 2, 4, 8
NO_END = 201
FACING, POS = 0x2C, 0xB0
# Events OSDs' texts, the table's five columns being the last of them, then the score's and the DI Display's, after the timer's.
HEADER, PUNISH, NAMES, JUMP, DOUBLE, UP_AIR, CONNECTED, CLOCK, SCORE, DI_TEXT = range(10)
COLUMNS = JUMP, DOUBLE, UP_AIR, CONNECTED
TITLE, BEST, YOURS, NOTE = range(4)  # A column's lines.
WHITE = 0xFFFFFFFF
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
        self.think(lets_go - 1)  # It starts after a think, and each frame's animation is before the next one's.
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
        self.call('TestAttackFrame', 11)  # The strong hit, if it's an up air.
        self.call('TestHurt', 13, 1, 6)
        self.call('TestHitstun', 1)
        self.call('TestState', 1, FLY_N)
        self.think()
        self.call('TestHurt', 0, 0, 0)
        return self.think()

    def jump(self, frame):
        """Jump on a frame, from 1 on the first one you can act on, then see it on the next."""
        self.think(frame - 1)
        self.call('TestState', 0, KNEE_BEND)
        return self.think()

    def up_air(self, frame):
        """The same for the up air."""
        self.think(frame - 1)
        self.call('TestState', 0, UP_AIRING)
        return self.think()

    def table(self, row):
        """That row's four cells."""
        return [self.lines(text, 4)[row] for text in COLUMNS]

    def yours(self, text):
        """(your cell, its color)."""
        return self.lines(text, 4)[YOURS], self.color(text)

    def color(self, text, line=YOURS):
        return self.call('TestColor', text, line) & 0xFFFFFFFF

    def best(self, percent, angle=0, facing=1):
        """(hit, first and last jump, first and last up air, double jump, full hop, turns around, its up air, how far across, the first
        hit, which is the weak one if it lands), or None past the percents there are."""
        out = [self.call('TestBest', percent, angle, facing, what) for what in range(11)]
        return None if out[0] == -1 else [n - (n > 1 << 31) * (1 << 32) for n in out]

    def attack(self, frame, state):
        """The same for an attack on the ground."""
        self.think(frame - 1)
        self.call('TestState', 0, state)
        return self.think()

    def tech(self, state, above=27.2):
        """It lands on something that far over the floor, into this state."""
        x, _ = self.at(1)
        self.call('TestFlown', bits(x), bits(above), 0, 0, 0)
        self.call('TestAir', 0), self.call('TestState', 1, state), self.call('TestHitstun', 0)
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


class Best(unittest.TestCase):
    def test_the_weak_hit_launches_them_like_it_did_in_the_game(self):
        """How fast up it sent them and the pose, logged in Dolphin. The rest were still going faster from the throw."""
        for kind, up, pose in ((PUFF, 1.654, 3), (MARIO, 1.453, 2), (5, 1.420, 2), (6, 1.437, 2), (7, 1.575, 2), (9, 1.495, 2), (14, 1.422, 2), (25, 1.418, 2)):
            speed, action = fastest.weak_hit(kind)
            self.assertLess(speed, up + .002, u.NAMES[kind])
            self.assertEqual(action, f'DamageAir{pose}', u.NAMES[kind])
            if kind in (PUFF, MARIO, 14, 25):
                self.assertAlmostEqual(speed, up, 2, u.NAMES[kind])

    def test_everyones_either_way_you_face(self):
        rows = json.loads((ROOT / 'notes/fox-uthrow/fastest-up-air.json').read_text(encoding='utf-8'))
        turns = {angle: round(math.copysign(18 * math.sin(math.radians(angle)) ** 2, angle)) for angle in (*range(-90, -16), *range(17, 91))}
        angles = {turn: next(angle for angle, turned in turns.items() if turned == turn) for turn in range(-18, 19, 3) if turn}
        self.assertEqual((angles[18] > 0, len(rows['rows'])), (True, 26))
        p = Event()
        for row in rows['rows']:
            p.start(row['kind'])
            for turn, best in row['by_turn'].items():
                for percent, hit, weak, how in zip(rows['percents'], best['fastest'], best['weak'], best['how']):
                    for facing in 1, -1:
                        got, jump, jump_last, first, last, double, full, back, press, _, starts = p.best(percent, facing * angles.get(int(turn), 0), facing)
                        self.assertEqual((got, jump), (hit or 0, abs(how[0]) + 1 if how else 0), (row['character'], turn, percent))
                        if not hit:
                            continue
                        self.assertEqual(back, how[0] < 0)
                        self.assertGreaterEqual(jump_last, jump)
                        self.assertTrue(first <= press <= last, (row['character'], turn, percent))
                        self.assertEqual(starts, weak or hit)
                        self.assertIn(starts - press + 1, fastest.WEAK if weak else fastest.STRONG)
                        self.assertTrue(not weak or 5 <= hit - weak <= 9)
                        self.assertGreaterEqual(press, jump + u.SQUAT + double)
        self.assertIsNone(p.best(201))

    def test_the_first_jump_there_is_is_cyan(self):
        for frame, color in (1, CYAN), (2, GREEN), (3, GREEN), (4, YELLOW), (6, YELLOW), (7, RED), (12, RED):
            p = Event()
            p.row(START, 50), p.think()
            self.assertEqual((p.lines(JUMP, 4), p.lines(CONNECTED)), (['Jump/Attack', '1f', '-', ''], ['Connected', '17f', '-']))
            p.throw()
            self.assertEqual((p.lines(JUMP, 4), p.lines(CONNECTED)), (['Jump/Attack', '1f', '-', ''], ['Connected', '17f', '-']))
            p.jump(frame)
            self.assertEqual((p.lines(JUMP, 4), p.color(JUMP)), (['Jump/Attack', '1f', f'{frame}f', ''], color))
            p.think(3).jump(3)  # Only the first.
            self.assertEqual(p.yours(JUMP)[0], f'{frame}f')

    def test_the_best_row_is_show_best_uairs_frames(self):
        """Its jump, its double jump if it does one, its up air and its strong hit, all from the first frame you can act on."""
        seen = set()
        for kind in FALCO, PUFF, MARIO, FOX:
            p = Event(kind, floors=[(-1000, 1000, 0, 0)])
            p.row(CAP, 0)
            for percent in range(0, 201, 8):
                for angle in 0, 90, -55:
                    p.row(START, percent), p.row(ANGLE, angle), p.think()
                    hit, jump, _, _, _, double, _, _, press, _, _ = p.best(percent, angle)
                    want = [f'{jump}f', f'{jump + u.SQUAT + double - 1}f' if double else '-', f'{press}f', f'{hit}f'] if hit else ['-', '-', '-', 'None']
                    self.assertEqual(p.table(BEST), want, (kind, percent, angle))
                    self.assertEqual(p.table(YOURS), ['-'] * 4)
                    seen.add((bool(hit), bool(double), jump > 1))
        self.assertGreaterEqual(len(seen), 4, seen)

    def test_an_attack_on_the_ground_counts_too(self):
        for state, name in (UP_TILT, 'Up Tilt'), (UP_SMASH, 'Up Smash'), (JAB, 'Attack'):
            for frame, color in (1, CYAN), (3, GREEN), (6, YELLOW), (7, RED):
                p = Event()
                p.row(START, 50), p.think()
                p.throw().attack(frame, state)
                self.assertEqual((p.lines(JUMP, 4), p.color(JUMP)), (['Jump/Attack', '1f', f'{frame}f', name], color))
                p.think(20).jump(3)  # Only the first.
                self.assertEqual(p.lines(JUMP, 4)[YOURS:], [f'{frame}f', name])
        p = Event()
        percent = next(percent for percent in range(201) if p.best(percent, 90)[1] > 6)  # You'd dash before the best jump,
        p.row(START, percent), p.row(ANGLE, 90), p.think()
        p.throw().attack(1, UP_TILT)
        self.assertEqual(p.yours(JUMP), ('1f', CYAN))  # but not before this.

    def test_an_up_smash_out_of_a_jump(self):
        p = Event()
        p.think()
        p.throw().jump(2).attack(1, UP_SMASH)
        self.assertEqual(p.lines(JUMP, 4)[YOURS:], ['2f', 'Up Smash'])
        p = Event()  # But not once you've left the ground.
        p.think()
        p.throw().jump(2).think(2)
        p.call('TestState', 0, JUMPING), p.think(30)
        p.attack(1, UP_SMASH)
        self.assertEqual(p.lines(JUMP, 4)[YOURS:], ['2f', ''])

    def test_when_you_should_dash_first_it_goes_by_that(self):
        p = Event()
        percent, (_, first, last, *_) = next((percent, best) for percent in range(201) for best in [p.best(percent, 90)] if best[2] > best[1] > 6)
        for frame, color in ((first - 6, RED), (first - 5, YELLOW), (first - 2, GREEN), (first, CYAN), (last, CYAN), (last + 2, GREEN), (last + 5, YELLOW),
                             (last + 6, RED)):
            p = Event()
            p.row(START, percent), p.row(ANGLE, 90), p.think()
            p.throw().jump(frame)
            self.assertEqual((p.lines(JUMP)[BEST], *p.yours(JUMP)), (f'{first}f', f'{frame}f', color))

    def test_the_up_airs_frame_counts_from_the_throw(self):
        """The frame it's input, so a late jump makes it late too, by how far that is from the best one's."""
        p = Event(PUFF)
        first, last = p.best(24)[3:5]
        for jump in 1, 3, 9:
            for frame in 1, 2, 8:
                p = Event(PUFF)
                p.row(START, 24), p.think()
                self.assertEqual(p.lines(UP_AIR, 4), ['Upair Start', f'{p.best(24)[8]}f', '-', ''])
                p.throw().jump(jump).think(1)  # The rest of the jump squat.
                self.assertEqual(p.yours(UP_AIR), ('-', WHITE))
                for _ in range(frame):  # Seen from the frame you leave the ground on, before what you press on it.
                    p.call('TestState', 0, JUMPING), p.think()
                p.call('TestState', 0, UP_AIRING), p.think()
                at = jump + u.SQUAT + frame - 1
                off = max(first - at, at - last, 0)
                want = f'{at}f', CYAN if not off else GREEN if off <= 2 else YELLOW if off <= 5 else RED
                self.assertEqual((p.yours(UP_AIR), p.yours(JUMP)[0], p.yours(DOUBLE)), (want, f'{jump}f', ('-', WHITE)), (jump, frame))
                p.think(12)  # Its hits don't change it, and
                p.call('TestState', 0, FALL), p.think(), p.call('TestState', 0, UP_AIRING), p.think()
                self.assertEqual(p.yours(UP_AIR), want)  # it's only the first.

    def test_the_double_jumps_frame_counts_from_the_throw(self):
        p = Event()
        percent, double = next((percent, best[1] + u.SQUAT + best[5] - 1) for percent in range(201) for best in [p.best(percent)] if best[5] > 1)
        for late, color in (0, CYAN), (-1, GREEN), (2, GREEN), (5, YELLOW), (6, RED):
            p = Event()
            p.row(CAP, 0), p.row(START, percent), p.think()
            p.throw().jump(1).think(2)
            p.call('TestState', 0, JUMPING)
            p.think(double + late - 1 - u.SQUAT)
            self.assertEqual(p.lines(DOUBLE), ['Double Jump', f'{double}f', '-'])
            p.call('TestState', 0, DOUBLE_JUMPING), p.think()
            self.assertEqual(p.yours(DOUBLE), (f'{double + late}f', color))
            p.think(3)
            p.call('TestState', 0, UP_AIRING), p.think()
            self.assertEqual((p.yours(DOUBLE), p.yours(UP_AIR)[0]), ((f'{double + late}f', color), f'{double + late + 4}f'))
        p = Event()  # White when the best one doesn't double jump.
        p.row(START, next(percent for percent in range(201) for best in [p.best(percent)] if best[0] and not best[5])), p.think()
        p.throw().jump(1).think(2)
        p.call('TestState', 0, DOUBLE_JUMPING), p.think()
        self.assertEqual((p.lines(DOUBLE)[BEST], p.yours(DOUBLE)), ('-', ('4f', WHITE)))
        p = Event()
        p.think()
        p.throw()
        p.call('TestState', 0, FALL), p.think(3)  # Off a platform, without a jump.
        p.call('TestState', 0, UP_AIRING), p.think()
        self.assertEqual((p.yours(JUMP)[0], p.yours(UP_AIR)[0]), ('-', '4f'))

    def test_a_jump_pressed_before_you_can_act(self):
        def pressed(early, then=0, stick=False, pad=0x400, c=False):
            """Pressed `early` frames before the first you can act on, then jumping on frame `then`."""
            p = Event()
            p.think()
            lets_go, _, free = u.timing(FALCO)
            p.grab()
            p.call('TestStick', 100)  # Up, for the throw.
            p.call('TestState', 0, THROW_HI), p.call('TestState', 1, THROWN_HI)
            p.think(lets_go)
            p.call('TestStick', 0)
            p.call('TestHurt', 2, 1, 0), p.call('TestAir', 1), p.call('TestState', 1, FLY_TOP), p.call('TestHitstun', 1)
            for n in range(free - lets_go, 0, -1):
                if n == early:
                    p.call('TestStick', 100) if stick else p.call('TestCStick', 100) if c else p.call('TestPad', pad)
                p.think()
                p.call('TestStick', 0), p.call('TestCStick', 0), p.call('TestPad', 0)
            p.call('TestState', 0, WAIT)
            if not early:
                p.call('TestPad', 0x800)
            p.think()
            return p.jump(then) if then else p
        for early, stick in (1, False), (3, True), (10, False):
            p = pressed(early, stick=stick)
            self.assertEqual((p.lines(JUMP, 4)[YOURS:], p.color(JUMP, NOTE)), (['-', f'{early}f Early'], RED))
        self.assertEqual([pressed(n).lines(JUMP, 4)[NOTE] for n in (0, 11)], ['', ''])  # On time, or too long before to have been for this.
        self.assertEqual(pressed(2, 3).lines(JUMP, 4)[YOURS:], ['3f', '2f Early'])
        self.assertEqual(pressed(2, 1).lines(JUMP, 4)[YOURS:], ['1f', ''])  # You pressed it again in time.
        for how in {'pad': 0x100}, {'c': True}:  # An attack's the same.
            self.assertEqual(pressed(3, **how).lines(JUMP, 4)[YOURS:], ['-', '3f Early'])

    def test_both_rows_stay_on_your_last_throw_until_the_next(self):
        def frames(percent, angle=0, facing=1):
            hit, jump, _, _, _, double, _, _, press, _, _ = p.best(percent, angle, facing)
            return [f'{jump}f', f'{jump + u.SQUAT + double - 1}f' if double else '-', f'{press}f', f'{hit}f']
        p = Event()
        percent = next(n for n in range(50, 200) if frames(n) != frames(n + 1))
        p.row(START, percent), p.think()
        p.throw().jump(2).think(2)
        p.call('TestState', 0, JUMPING)
        p.up_air(4).hit(8)
        shown = ['2f', '-', '8f', '16f']
        self.assertEqual((p.table(YOURS), p.table(BEST)), (shown, frames(percent)))
        p.land().think(60)
        p.call('TestState', 0, KNEE_BEND)
        p.think(3)
        self.assertEqual((p.info(PHASE), p.info(PERCENT), p.table(YOURS), p.table(BEST)), (READY, percent + 1, shown, frames(percent)))
        self.assertEqual(p.lines(PUNISH)[1], f'{p.info(WINDOW)}f')  # The top row's already for the next one.
        p.call('TestState', 0, WAIT)
        p.throw()
        self.assertEqual((p.table(YOURS), p.table(BEST)), (['-'] * 4, frames(percent + 1)))
        p.hit(3).jump(1)  # That jump's for the next hit.
        self.assertEqual(p.table(YOURS), ['-', '-', '-', '3f'])
        # Changing what you're about to do puts up that one's.
        for change in (lambda: p.row(ANGLE, 90)), (lambda: p.row(ANGLE, 0)), (lambda: p.press(DOWN)), (lambda: p.row(POSITION, 1)):
            p.land().think(60)
            self.assertEqual((p.info(PHASE), p.table(YOURS) == ['-'] * 4), (READY, False))
            change(), p.think()
            facing = 1 if p.read(p.you + FACING, 'f')[0] > 0 else -1
            self.assertEqual((p.table(YOURS), p.table(BEST)), (['-'] * 4, frames(p.info(PERCENT), p.info(DI), facing)))
            p.throw().hit(3)
        p.row(ANGLE, 90), p.think()  # In the middle of one, that's for the next.
        self.assertEqual(p.table(YOURS)[3], '3f')

    def test_when_even_the_best_is_late_or_there_isnt_one(self):
        for kind, percent, text, color in ((FALCO, 50, '17f', 0xFFFFFFFF), (MARIO, 50, '16f', YELLOW), (FALCO, 0, 'None', YELLOW), (PUFF, 200, 'None', YELLOW)):
            p = Event(kind)
            p.row(CAP, 0), p.row(START, percent), p.think()
            p.throw().jump(2)
            self.assertEqual((p.lines(CONNECTED)[BEST], p.color(CONNECTED, BEST), *p.yours(JUMP)), (text, color, '2f', GREEN), (kind, percent))
        p = Event()
        p.row(CAP, 0), p.row(START, 200), p.think()
        p.round()
        p.throw().jump(1)
        self.assertEqual((p.info(PERCENT), p.table(BEST), *p.yours(JUMP)), (201, ['-'] * 4, '1f', CYAN))


class FirstTrue(unittest.TestCase):
    def first(self, p, kind, angle, facing=1):
        for percent in range(201):
            best = p.best(percent, angle, facing)
            if best and 0 < best[0] <= u.window(kind, percent, math.copysign(18, angle) if angle else 0)[0]:
                return percent
        return 0

    def test_it_starts_at_the_first_percent_with_a_true_up_air(self):
        for kind in FOX, FALCO, FALCON, PUFF, MARIO:
            for angle in 0, 90, -90:
                p = Event(kind, floors=[(-1000, 1000, 0, 0)])
                p.row(ANGLE, angle)
                self.assertEqual((p.value(FIRST), p.value(START)), (0, 0))  # Off to start.
                p.row(FIRST, 1), p.think()
                want = self.first(p, kind, angle)
                self.assertEqual((p.value(START), p.info(PERCENT), p.call('TestSaved', SAVED_FIRST)), (want, want, 1), (kind, angle))
                if want:  # It's the one where the best one's Connected turns white.
                    self.assertEqual((p.color(CONNECTED, BEST), int(p.lines(CONNECTED)[BEST][:-1]) <= p.info(WINDOW)), (0xFFFFFFFF, True))
                    p.row(START, want - 1), p.think()
                    self.assertEqual(p.color(CONNECTED, BEST), YELLOW)

    def test_it_follows_the_di_and_goes_off_with_your_own_start(self):
        p = Event(saved={SAVED_FIRST: 1})
        straight = self.first(p, FALCO, 0)
        self.assertEqual((p.value(FIRST), p.value(START), p.info(PERCENT)), (1, straight, straight))  # Saved, so it loads with it.
        p.row(ANGLE, 90)
        self.assertEqual(p.value(START), self.first(p, FALCO, 90))
        p.row(CPU_DI, 1)  # Random goes by no DI.
        self.assertEqual(p.value(START), straight)
        p.row(START, 7), p.think()
        self.assertEqual((p.value(FIRST), p.value(START), p.info(PERCENT), p.call('TestSaved', SAVED_FIRST)), (0, 7, 7, 0))
        p.row(FIRST, 1), p.row(FIRST, 0), p.think()
        self.assertEqual((p.value(START), p.info(PERCENT)), (0, 0))

    def test_it_comes_back_to_it_after_the_end(self):
        p = Event()
        p.row(FIRST, 1)
        first = p.value(START)
        p.row(END, first + 1), p.think()
        self.assertEqual([p.info(PERCENT), p.round(), p.round()], [first, first + 1, first])
        p.row(END, first - 2), p.think()  # Never past the end.
        self.assertEqual((p.value(START), p.info(PERCENT)), (first - 2, first - 2))


class ShowBest(unittest.TestCase):
    def play(self, kind, percent, angle, inputs=None):
        """The event's CPU on the game's Fox: (the frame the strong hit lands on, or None, its first jump, its up
        air, the frame of the first hit). Or someone else, whose inputs give (the buttons, the stick, whether to up air) for a
        frame, by how many he's been off the ground. self.seen is how long until the event says an up air works, and the
        overlay, by the frame."""
        p, fox = Event(kind, floors=[(-1000, 1000, 0, 0)]), u.fox()
        p.row(CAP, 0), p.row(START, percent), p.row(ANGLE, angle), p.row(SHOW, int(not inputs)), p.row(THROW_OVERLAY, 0), p.think()
        want, start = p.best(percent, angle), p.at(0)[0]
        p.throw()
        waits, turn = u.timing(kind)[2] - u.timing(kind)[0], math.copysign(18 * math.sin(math.radians(angle)) ** 2, angle) if angle else 0
        flight, boxes, launched = u.flight(kind, percent, turn), fastest.boxes(-1 if want[7] and not inputs else 1), fastest.weak_hit(kind)
        gravity, terminal = (u.ics.attribute(u.ics.fighter(kind), which) for which in (u.ics.GRAVITY, u.ics.TERMINAL))
        falling = [max(-gravity * (n + 1), -terminal) for n in range(len(flight))]  # Its own part of the flight's speed.
        fox.stand()
        jumped = pressed = weak = leapt = None
        was_state, self.start_shown = fox.state, None
        held_c = lag = out = since = 0
        faces = -1
        up = fall = across = 0
        self.seen = []
        for n in range(44 if inputs else want[0]):  # throw() has thought about frame 1.
            frozen, lag = lag > 0, max(lag - 1, 0)
            if n:
                if not frozen:
                    fox.animate()
                    if was_state == KNEE_BEND != fox.state:  # He leaves the ground, before his input's read.
                        leapt = n + 1, ''
                        was_state = fox.state
                p.call('TestFox', bits(start + fox.get(fastest.game.POS)), bits(fox.get(fastest.game.POS + 4)), bits(fox.get(0x80)))
                p.call('TestState', 0, fox.state if pressed is None else UP_AIRING)
                p.call('TestAttackFrame', out)
                p.call('TestRise', bits(fox.get(0x84))), p.call('TestFace', 1 if fox.get(0x2C) > 0 else -1)
                if weak:
                    p.call('TestCPUAt', bits(start + x))
                else:
                    now, before, falls = flight[waits + n - 1], flight[waits + n - 2], falling[waits + n - 1]
                    p.call('TestFlown', *map(bits, (start + now[0], now[1], falls, now[0] - before[0], now[1] - before[1] - falls)))
                p.think()
                p.call('TestHurt', 0, 0, lag)
            else:
                fox.uc.mem_write(fastest.sim.FIGHTER + 0x670, bytes(1))
            held, x_, y_, c = (p.info(key) for key in (SHOW_HELD, SHOW_X, SHOW_Y, SHOW_C))
            self.seen.append((p.info(UP_AIR_IN), p.info(OVERLAY) & 0xFFFFFFFF))
            if inputs:
                held, x_, c = inputs(n + 1, n + 2 - leapt[0] if leapt else 0)
                pressed = n if c and pressed is None else pressed
            elif c:  # The up air doesn't change how he moves. It's held long enough to see on the controller.
                self.assertEqual((c, held_c), (127, 0 if pressed is None else n - pressed))
                pressed, held_c = n if pressed is None else pressed, held_c + 1
            if pressed is not None and n == pressed + 1 and leapt:  # Seen the frame after.
                self.start_shown = p.table(YOURS)[:3], [f'{jumped}f', f'{leapt[0] - 1}f' if leapt[1] else '-', f'{pressed + 1}f'], p.table(BEST)[:3], leapt[1]
            if frozen:
                continue
            was = np.array((fox.get(fastest.game.POS), fox.get(fastest.game.POS + 4), 0))
            fox.press(held, x_, y_)
            fox.call(fastest.game.INPUT, fastest.sim.GOBJ)
            fox.move()
            if fox.state == KNEE_BEND and jumped is None:
                jumped = n + 1
            if pressed is None and fox.state in (DOUBLE_JUMPING, DOUBLE_JUMPING + 1) and was_state != fox.state:  # Forward or back.
                leapt = n + 2, 'Double Jump'
            was_state = fox.state
            out += pressed is not None
            if weak:
                up, fall, since = max(up - .051, 0), max(fall - gravity, -terminal), since + 1
                x, y = x + math.copysign(max(abs(across) - .051 * since, 0), across), y + up + fall
            else:
                x, y = flight[waits + n]
            if out in (fastest.STRONG if weak else u.UP_AIR_OUT):
                # The up air has gravity on it as he leaves the floor, and a jump doesn't.
                sunk = u.sinks(out) if leapt == (pressed + 1, '') else 0
                there = np.array((x - fox.get(fastest.game.POS), y - fox.get(fastest.game.POS + 4) + sunk, 0))
                pose = (launched[1], since + 1) if weak else u.tumbling(kind, waits + u.POSED + n)
                a, b, radius = u.j.capsules(u.ics.fighter(kind), *pose, faces)
                # It sweeps from where it was, and so was he, but not on the first frame of either hit.
                moved = np.array((fox.get(fastest.game.POS), fox.get(fastest.game.POS + 4), 0)) - was if out not in (8, 11) else 0
                if any((u.spacing.segment_gap(start_ - moved, end, a + there, b + there) - radius - size).min() < 0 for start_, end, size in boxes[out]):
                    if out in fastest.STRONG:
                        return n + 1, jumped, pressed + 1, weak or n + 1
                    weak, lag, faces = n + 1, 3, 1 if there[0] < 0 else -1  # It turns toward him.
                    before = flight[waits + n - 1]
                    across, up = x - before[0], max(launched[0], y - before[1] - falling[waits + n])
                    p.call('TestHurt', 5, 1, 3)
        return None, jumped, pressed and pressed + 1, weak

    def test_the_cpu_does_the_best_one(self):
        lots = [(kind, percent, angle) for kind in (FALCO, PUFF, MARIO, 1) for percent in (24, 70, 105, 140) for angle in (0, 90, -90, 40, -55)]
        seen, exact, starts, glowed = set(), [], set(), []
        for kind, percent, angle in lots:
            if not Event(kind).best(percent, angle)[0]:
                continue
            want = Event(kind).best(percent, angle)
            hit, jumped, pressed, first = self.play(kind, percent, angle)
            self.assertEqual((jumped, pressed), (want[1], want[8]), (kind, percent, angle, want))
            yours, his, best, doubled = self.start_shown  # Your row is what the game's Fox did, and that's the best row.
            self.assertEqual((yours, best), (his, his), (kind, percent, angle, want))
            starts.add(doubled)
            burst = next((n + 1 for n, (_, color) in enumerate(self.seen) if color), None)
            glowed.append((bool(burst and burst <= pressed), self.seen[pressed - 1][0] == 1, angle))  # The Upair Overlay by then.
            # The table leaves some room, so he can be a frame sooner. He's never late, and never lands only the weak one.
            self.assertIn(hit, (want[0], want[0] - 1), (kind, percent, angle, want))
            exact.append((hit, first) == (want[0], want[10]))
            seen.add((want[1] > 1, want[7], want[5] > 0, want[10] < want[0]))
        self.assertGreater(sum(exact), .95 * len(exact))
        self.assertGreater(sum(on for on, *_ in glowed), .85 * len(glowed))  # The rest are at the edge of his reach,
        self.assertGreater(sum(on or next_ for on, next_, _ in glowed), .92 * len(glowed))
        self.assertTrue(all(on for on, _, angle in glowed if not angle))  # which takes DI.
        self.assertGreaterEqual(len(seen), 4, seen)
        self.assertEqual(starts, {'', 'Double Jump'})

    def test_it_grabs_throws_and_goes_on_like_yours(self):
        p = Event()
        p.row(START, 40), p.think()
        self.assertEqual(p.info(SLOT), 0)
        placed = p.info(PLACED)
        p.row(SHOW, 1), p.think()
        self.assertEqual((p.info(SLOT), p.info(PLACED), p.info(SHOW_HELD)), (1, placed + 1, 0))
        p.think(29)
        self.assertEqual(p.info(SHOW_HELD), 0)
        p.think()
        self.assertEqual(p.info(SHOW_HELD), 0x10)
        p.grab()
        self.assertEqual((p.info(SHOW_HELD), p.info(SHOW_Y)), (0, 127))
        p.row(REPEAT, 2)
        self.assertEqual([p.round(hit=9) for _ in range(4)], [40, 41, 41, 42])
        self.assertEqual((p.info(HITS), p.info(ATTEMPTS), p.yours(CONNECTED)[0], p.info(WRITES)), (0, 0, '9f', 0))  # But they aren't your hits.
        p.press(UP).press(UP | RIGHT).press(0, 6)
        self.assertEqual(p.info(DI), 1)
        p.row(SHOW, 0), p.think()
        self.assertEqual((p.info(SLOT), p.info(PERCENT), p.info(SHOW_HELD), p.info(SHOW_Y)), (0, 42, 0, 0))
        p.row(REPEAT, 1)
        self.assertEqual((p.round(hit=9), p.info(HITS), p.info(ATTEMPTS)), (43, 1, 1))

    def test_a_controller_shows_what_it_presses(self):
        p = Event()
        shown = lambda: tuple(p.call('TestInputs', what) for what in range(6))
        p.row(START, 24), p.think()
        self.assertEqual(shown()[0], 0)  # Not while you play.
        p.row(SHOW, 1), p.think()
        self.assertEqual(shown(), (1, 0, 0, 0, 0, 0))
        p.think(29)
        for _ in range(6):
            p.think()
            self.assertEqual(shown(), (1, 0x10, 0, 0, 0, 0))  # Z.
        p.think()
        self.assertEqual(shown(), (1, 0, 0, 0, 0, 0))
        p.grab()
        self.assertEqual(shown(), (1, 0, 0, 100, 0, 0))
        p.call('TestPause', 1), p.think()
        self.assertEqual(shown()[0], 0)
        p.call('TestPause', 0), p.row(SHOW, 0), p.think()
        self.assertEqual(shown()[0], 0)

    def test_with_none_it_only_throws(self):
        p = Event()
        p.row(START, 0), p.row(SHOW, 1), p.think()
        p.throw()
        for _ in range(20):
            self.assertEqual([p.info(key) for key in (SHOW_HELD, SHOW_X, SHOW_Y, SHOW_C)], [0] * 4)
            p.think()


class Overlays(unittest.TestCase):
    YELLOW, GREEN, GLOW = 0xFFF000DC, 0x50FF5ADC, 0xFF50FF

    def frames(self, p, count):
        """(the overlay, as it's drawn) on each of some frames."""
        out = []
        for _ in range(count):
            p.think()
            out.append(p.info(OVERLAY) & 0xFFFFFFFF)
        return out

    def throwing(self, p, kind):
        """An up throw by the frame, up to the one before you can act."""
        lets_go, _, free = u.timing(kind)
        p.grab()
        p.call('TestState', 0, THROW_HI), p.call('TestState', 1, THROWN_HI)
        seen = []
        for n in range(1, free):
            if n == lets_go:
                p.call('TestHurt', 2, 1, 0), p.call('TestAir', 1), p.call('TestState', 1, FLY_TOP), p.call('TestHitstun', 1)
            seen += self.frames(p, 1)
            self.assertEqual(p.info(LEFT_OF_THROW), free - n)
            self.assertEqual(p.info(OVERLAID), p.value(THROW_OVERLAY))  # With no color, it still hides the global ones.
        p.call('TestState', 0, WAIT)
        return seen

    def test_four_yellow_then_green_as_you_can_act(self):
        for kind in (PUFF, FALCO, MARIO, 3, 5):
            p = Event(kind)
            p.row(UPAIR_OVERLAY, 0), p.think()
            seen = self.throwing(p, kind)
            self.assertEqual(seen, [0] * (len(seen) - 4) + [self.YELLOW] * 4)
            self.assertEqual(self.frames(p, 2), [self.GREEN] * 2)
            p.call('TestState', 0, KNEE_BEND)
            self.assertEqual((self.frames(p, 20), p.info(OVERLAID)), ([0] * 20, 0))

    def test_green_even_if_it_has_landed_by_then(self):
        p = Event()
        p.row(UPAIR_OVERLAY, 0), p.think(), p.grab()
        p.call('TestState', 0, THROW_HI), p.call('TestState', 1, THROWN_HI), p.think(5)
        p.call('TestState', 1, FLY_TOP), p.call('TestAir', 1), p.call('TestHitstun', 1), p.think(18)
        p.land()
        self.assertEqual(p.info(PHASE), DONE)
        self.assertEqual(self.frames(p, 6), [0, 0] + [self.YELLOW] * 4)
        p.call('TestState', 0, WAIT)
        self.assertEqual(self.frames(p, 3), [self.GREEN] * 2 + [0])

    def jump(self, kind, percent, frame, full=True, double=0, up_air=None):
        """You, jumping on a frame, and again after that many off the ground: (the strong hit, from the up air on a frame, and
        what the overlay did on each one)."""
        def inputs(now, off):
            held = frame <= now < frame + (6 if full else 2) or (double and double < off <= double + 2)
            return 0x400 * held, 0, now == up_air
        flying = ShowBest()
        return flying.play(kind, percent, 0, inputs)[0], flying.seen

    def test_it_bursts_on_the_first_up_air_that_lands_from_the_jump_you_did(self):
        bursts, sooner = [], []
        for kind, percent, *how in ((MARIO, 40, 1), (MARIO, 40, 4), (MARIO, 70, 6), (MARIO, 70, 12), (MARIO, 40, 1, True, 8), (FALCO, 50, 7, False),
                                    (PUFF, 45, 1, True, 8), (13, 45, 1), (FOX, 60, 7, False)):
            with self.subTest(kind=kind, percent=percent, how=how):
                leaves = how[0] + u.SQUAT
                _, seen = self.jump(kind, percent, *how)
                self.assertEqual({wait for wait, _ in seen[:leaves - 1]}, {-1})  # Nothing until you leave the ground.
                glowing = [n + 1 for n, (_, color) in enumerate(seen) if color]
                burst = glowing[0]
                bursts.append(burst - leaves)
                self.assertEqual([seen[n - 1][1] for n in glowing], [self.GLOW << 8 | 255 * n // 20 for n in range(20, 20 - len(glowing), -1)])
                self.assertEqual(glowing, list(range(burst, burst + len(glowing))))
                how = (how + [True, 0][len(how) - 1:])
                self.assertTrue(self.jump(kind, percent, *how, burst)[0])
                if burst > leaves + 1 and not how[2]:
                    sooner.append(self.jump(kind, percent, *how, burst - 1)[0])
                    self.assertIsNone(self.jump(kind, percent, *how, burst - 3)[0])
                    counted = [wait for wait, _ in seen[:burst] if wait >= 0]
                    self.assertEqual(counted, list(range(counted[0], -1, -1)))  # What the fuse burns down.
        self.assertGreaterEqual(len(set(bursts)), 4, bursts)
        self.assertGreaterEqual(sooner.count(None), len(sooner) / 2, sooner)  # Mostly the very first, or the one after it.

    def test_the_glow_waits_for_a_double_jump_when_one_jump_wont_reach(self):
        self.assertEqual({color for _, color in self.jump(PUFF, 45, 1)[1]}, {0})
        self.assertIn(self.GLOW << 8 | 255, [color for _, color in self.jump(PUFF, 45, 1, True, 8)[1]])

    def glowing(self):
        """Just after the burst of a jump on frame 6, with nobody moving from there on."""
        p = Event(MARIO, floors=[(-1000, 1000, 0, 0)])
        p.row(CAP, 0), p.row(START, 70), p.row(THROW_OVERLAY, 0), p.think()
        p.throw(), p.jump(2), p.call('TestState', 0, JUMPING)
        x = p.at(0)[0]
        p.call('TestFox', bits(x), bits(10.), 0), p.call('TestRise', bits(2.))
        for y in range(70, 20, -1):  # Lower and lower, until it's in reach.
            p.call('TestFlown', bits(x), bits(float(y)), bits(-1.), 0, bits(1.)), p.think()
            if p.info(OVERLAY):
                return p
        self.fail('It never glowed.')

    def test_the_up_air_or_a_hit_ends_the_glow(self):
        on = lambda p, count=15: [color >> 8 == self.GLOW for color in self.frames(p, count)]
        self.assertEqual(on(self.glowing(), 25), [True] * 19 + [False] * 6)
        for what in (lambda p: p.call('TestState', 0, UP_AIRING)), (lambda p: p.grab()):
            p = self.glowing()
            what(p)
            self.assertEqual(on(p), [False] * 15)

    def test_the_up_airs_fuse_goes_on_through_its_hits(self):
        p = self.glowing()
        p.row(DOUBLE_JUMP, 0)
        drawn = lambda: p.call('TestDrawLines', p.call('TestLinesPass'))
        self.assertEqual(drawn(), 1)
        p.call('TestState', 0, UP_AIRING)
        out = []
        for frame in range(1, 20):
            p.call('TestAttackFrame', frame), p.think()
            out.append(drawn())
        self.assertEqual(out, [1] * 14 + [0] * 5)  # To its last strong frame.
        p = self.glowing()
        p.row(DOUBLE_JUMP, 0), p.row(UPAIR_OVERLAY, 0)
        self.assertEqual((p.call('TestDrawLines', p.call('TestLinesPass')), p.info(OVERLAY)), (0, 0))

    def test_the_fuse_burns_down_to_the_frame_you_can_act(self):
        p = Event()
        link = p.call('TestLinesPass')
        drawn = lambda: [p.call('TestDrawLines', pass_) for pass_ in range(3)]
        on, off = [int(pass_ == link) for pass_ in range(3)], [0] * 3
        p.row(DOUBLE_JUMP, 0), p.think()
        self.assertEqual(drawn(), off)
        free = u.timing(FALCO)[2]
        p.grab(), p.call('TestState', 0, THROW_HI), p.call('TestState', 1, THROWN_HI)
        for left in range(free - 1, 0, -1):
            p.think()
            self.assertEqual((p.info(LEFT_OF_THROW), drawn()), (left, on))
        p.call('TestCameraFlag', 1)
        self.assertEqual(drawn(), off)  # The camera's other time through.
        p.call('TestCameraFlag', 0), p.row(THROW_OVERLAY, 0)
        self.assertEqual(drawn(), off)
        p.row(THROW_OVERLAY, 1)
        self.assertEqual(drawn(), on)
        p.call('TestState', 0, WAIT), p.think()
        self.assertEqual(drawn(), off)

    def test_the_rows_change_it_while_paused_and_save(self):
        p = Event()
        self.assertEqual((p.value(THROW_OVERLAY), p.value(UPAIR_OVERLAY)), (1, 1))
        p.think(), self.throwing(p, FALCO)
        p.call('TestPause', 1), p.think()
        self.assertEqual(p.info(OVERLAY) & 0xFFFFFFFF, self.YELLOW)
        p.row(THROW_OVERLAY, 0)
        self.assertEqual((p.info(OVERLAY), p.call('TestSaved', SAVED_THROW), p.call('TestSaved', SAVED_UPAIR)), (0, 0, 1))
        p.row(THROW_OVERLAY, 1), p.row(UPAIR_OVERLAY, 0)
        self.assertEqual((p.info(OVERLAY) & 0xFFFFFFFF, p.call('TestSaved', SAVED_THROW), p.call('TestSaved', SAVED_UPAIR)), (self.YELLOW, 1, 0))
        p = Event(saved={SAVED_THROW: 0, SAVED_UPAIR: 0})
        self.assertEqual((p.value(THROW_OVERLAY), p.value(UPAIR_OVERLAY)), (0, 0))

    def test_starting_over_clears_it(self):
        p = Event()
        p.think(), self.throwing(p, FALCO)
        p.press(DOWN)
        self.assertEqual((p.info(PHASE), p.info(OVERLAY), p.info(LEFT_OF_THROW)), (READY, 0, 0))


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
            self.assertEqual((p.value(START), p.value(END), p.value(CAP), p.shown(END)), (0, end, 1, f'{end}%'))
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
        self.assertEqual((p.info(PERCENT), p.round()), (0, 1))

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
        self.assertEqual([p.value(row) for row in (START, END, REPEAT, CPU_DI, ANGLE)], [0, NO_END, 1, 0, 0])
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
        self.assertEqual(p.lines(PUNISH), ['CPU Actionable', f'{window}f', ''])
        self.assertEqual(p.yours(CONNECTED), ('-', WHITE))
        # The DI Display in the middle and CPU Actionable right of it, then the table under them.
        at = lambda text: (p.call('TestAt', text, 0), p.call('TestAt', text, 1))
        self.assertEqual((at(DI_TEXT), at(PUNISH)), ((320, 63), (484, 30)))
        self.assertEqual(len({at(text)[1] for text in (NAMES, *COLUMNS)}), 1)
        self.assertEqual(len({at(b)[0] - at(a)[0] for a, b in zip(COLUMNS, COLUMNS[1:])}), 1)  # As far apart as each other.
        self.assertEqual(p.lines(NAMES, 4), ['', 'Simulated Best Upair', 'Your Attempt', ''])
        self.assertEqual(p.table(TITLE), ['Jump/Attack', 'Double Jump', 'Upair Start', 'Connected'])
        for text in NAMES, *COLUMNS:  # Its rows line up.
            self.assertEqual([p.call('TestLineAt', text, row) for row in range(4)], [p.call('TestLineAt', JUMP, 1) * row for row in range(4)])
        hits = (1, CYAN), (window, CYAN), (window + 1, GREEN), (window + 4, GREEN), (window + 5, YELLOW), (window + 8, YELLOW), (window + 9, RED)
        for frame, color in hits:
            p.row(START, 1)
            p.think()
            p.throw().hit(frame)
            self.assertEqual((p.info(HIT), p.info(FRAME)), (1, frame))
            self.assertEqual(p.yours(CONNECTED), (f'{frame}f', color))
            p.hit(3)  # Only the first one's counted.
            self.assertEqual((p.info(FRAME), p.info(HITS) - p.info(ATTEMPTS)), (frame, 1))
            p.land()
        p.think(60)  # It's still up for the next one, until you throw it.
        self.assertEqual((p.info(PHASE), p.yours(CONNECTED)[0]), (READY, f'{window + 9}f'))
        p.throw()
        self.assertEqual(p.yours(CONNECTED)[0], '-')
        p.land()
        self.assertEqual(p.yours(CONNECTED), ('MISS', RED))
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
                 (b, 0, left, 0, 0), (b, 0, 100, 0, 0)]
        names = ['None', 'Jump', 'Air Dodge', 'Neutral Air', 'Forward Air', 'Back Air', 'Up Air', 'Down Air', 'Down B', 'Up B']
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

    def test_a_tech_on_a_platform_over_you_goes_on(self):
        def over(p):
            """Frames until the next throw."""
            return next(n for n in range(200) if p.info(PHASE) != READY and p.think() and p.info(PHASE) == READY) + 1
        for state in TECH_IN_PLACE, TECH_ROLL, DOWN_ATTACK:
            p = Event()
            p.think()
            p.throw().think(20)
            p.tech(state).think(39)
            self.assertEqual(p.info(PHASE), FOLLOW)
            p.hit(1)  # Inside its window until it can act,
            self.assertEqual((p.info(HIT), p.color(CONNECTED)), (1, CYAN))
            p = Event()
            p.think()
            p.throw().think(20)
            p.tech(state).think(39)
            p.call('TestState', 1, WAIT)
            p.think()
            self.assertEqual(p.info(PHASE), DONE)  # and over once it can.
            p = Event()
            p.think()
            p.throw().think(20)
            p.tech(state, above=0.)  # On the floor you're on, it's over, as ever.
            self.assertEqual(p.info(PHASE), DONE)
        p = Event()
        p.think()
        p.throw().think(20)
        p.tech(DOWN_BOUND)
        p.call('TestAir', 1), p.think(25)  # Its bounce counts as in the air.
        p.call('TestAir', 0)
        p.call('TestState', 1, DOWN_WAIT)
        p.think(29)
        self.assertEqual(p.info(PHASE), FOLLOW)  # Lying there it could get up, so that's like any other 30.
        p.think()
        self.assertNotEqual(p.info(PHASE), FOLLOW)

    def test_what_it_does_on_a_platform(self):
        names = ['Mix', 'Tech in Place', 'Tech Left', 'Tech Right', 'Missed Tech', 'Miss > Attack']
        for option, name in enumerate(names):
            picked = set()
            for seed in range(1, 40 if not option else 3):
                p = Event(seed=seed * 999983)
                p.row(TECH, option)
                self.assertEqual((p.shown(TECH), p.call('TestSaved', SAVED_TECH)), (name, option))
                p.think()
                p.throw().think(5)
                x = p.at(1)[0]
                p.call('TestFlown', bits(x), bits(90.), bits(-2.), 0, 0), p.think()
                timer, far = p.call('TestTech', 0), p.call('TestTech', 1)
                p.call('TestFlown', bits(x), bits(57.), bits(-2.), 0, 0), p.think()
                near = p.call('TestTech', 1)
                p.tech(DOWN_BOUND)
                up = p.call('TestTech', 2)
                self.assertEqual(far, 0)  # Nothing until it's about to land.
                got = names.index({(10, 0, 0): 'Tech in Place', (10, -40, 0): 'Tech Left', (10, 40, 0): 'Tech Right', (255, 0, 0): 'Missed Tech',
                                   (255, 0, 0x100): 'Miss > Attack'}[timer, near, up])
                picked.add(got)
            self.assertEqual(picked, {option} if option else {1, 2, 3, 4, 5})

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

    def test_starting_over_with_the_blaster_out(self):
        for restart in (lambda p: p.row(SHOW, 1)), (lambda p: p.row(POSITION, 1)), (lambda p: p.press(DOWN)):
            p = Event()
            p.think()
            p.grab()
            p.call('TestState', 0, THROW_HI), p.call('TestState', 1, THROWN_HI)
            p.think(3)
            p.call('TestGun')
            restart(p), p.think()
            self.assertEqual((p.info(PHASE), p.call('TestItems'), p.call('TestGunLost')), (READY, 0, 0))

    def test_only_the_strong_hit_of_an_up_air_counts(self):
        def weak(p, frame):
            p.think(frame - 1)
            p.call('TestState', 0, UP_AIRING), p.call('TestAttackFrame', 8)
            p.call('TestHurt', 5, 1, 3), p.call('TestState', 1, FLY_N)
            p.think(3)
            p.call('TestHurt', 0, 0, 0)
            return p.think()

        def strong(p, frames, new=0):
            p.think(frames)
            p.call('TestAttackFrame', 11), p.call('TestHurt', 13, new, 6)
            return p.think()
        p = Event()
        p.row(START, 50), p.think()
        window = p.info(WINDOW)
        p.throw()
        weak(p, 5)
        self.assertEqual((p.info(HIT), p.info(HITS), p.yours(CONNECTED)[0]), (0, 0, '-'))
        strong(p, 1)
        self.assertEqual((p.info(HIT), p.info(HITS), *p.yours(CONNECTED)), (1, 1, '10f', CYAN))
        # It goes by the strong one's frame, even if the weak one was in time.
        p = Event()
        p.row(START, 50), p.think()
        strong(weak(p.throw(), window), 1)
        self.assertEqual(p.yours(CONNECTED), (f'{window + 5}f', YELLOW))
        # Alone it isn't a followup.
        p = Event()
        p.row(START, 50), p.think()
        weak(p.throw(), 5).land()
        self.assertEqual((p.info(PHASE), p.info(HITS), p.info(ATTEMPTS), *p.yours(CONNECTED)), (DONE, 0, 1, 'Weak', RED))
        # Late for the strong one by itself.
        p = Event()
        p.row(START, 50), p.think()
        p.throw().think(window + 5)
        p.call('TestState', 0, UP_AIRING)
        strong(p, 0, 1)
        self.assertEqual(p.color(CONNECTED), YELLOW)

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
        self.assertEqual((p.info(PHASE), p.info(PERCENT), p.call('TestPercentGone', 1)), (READY, 1, 0))  # Its percent's back.
        p.throw()
        p.call('TestDead', 0, 1)  # You: the same one again.
        p.think()
        self.assertEqual((p.info(PHASE), p.info(PERCENT), p.info(ATTEMPTS), p.call('TestPercentGone', 0)), (READY, 1, 1, 0))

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
            self.assertEqual((p.info(PHASE), p.info(PERCENT), p.info(ATTEMPTS), p.info(PLACED)), (READY, 0, 0, before + 1), spoil.__name__)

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
        self.assertEqual(p.info(TEXTS), 10)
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

    def test_double_jump_height(self):
        """jump_lines.h's own line, which test_grabercise.py checks, while its row's on, and never in front."""
        p = Event()
        self.assertEqual(p.value(DOUBLE_JUMP), 1)
        shown = lambda: [p.call('TestDrawLines', pass_) for pass_ in range(3)]
        on = [int(pass_ == p.call('TestLinesPass')) for pass_ in range(3)]
        p.call('TestState', 0, FALL), p.call('TestLineFighter', 1, 1)
        self.assertEqual(shown(), [0, 0, 0])  # Your heights aren't known until your first frame.
        p.call('TestTrackLines')
        self.assertEqual(shown(), on)
        p.row(DOUBLE_JUMP, 0)
        self.assertEqual((shown(), p.call('TestSaved', SAVED_DOUBLE_JUMP)), ([0, 0, 0], 0))
        p.row(DOUBLE_JUMP, 1)
        p.call('TestState', 0, DOUBLE_JUMPING), p.call('TestLineFighter', 1, 2), p.call('TestTrackLines')
        self.assertEqual((shown(), p.call('TestSaved', SAVED_DOUBLE_JUMP)), (on, 1))  # It holds where you jumped,
        p.call('TestLineFighter', 0, 0), p.call('TestState', 0, WAIT), p.call('TestTrackLines')
        self.assertEqual(shown(), [0, 0, 0])  # until you land.
        self.assertEqual(Event(saved={SAVED_DOUBLE_JUMP: 0}).value(DOUBLE_JUMP), 0)

    def test_the_global_osds_can_go(self):
        p = Event()
        self.assertEqual((p.info(SUPPRESSED), p.value(SUPPRESS)), (0, 0))
        p.row(SUPPRESS, 1)
        self.assertEqual((p.info(SUPPRESSED), p.call('TestSaved', SAVED_SUPPRESS)), (1, 1))
        p.call('TestRestart')
        self.assertEqual(p.info(SUPPRESSED) & 0xFFFFFFFF, 0xFFFFFFFF)  # Not read once this .dat's gone.
        p = Event(saved={SAVED_SUPPRESS: 1})
        self.assertEqual(p.info(SUPPRESSED), 1)
        p.call('TestExit')
        self.assertEqual(p.info(SUPPRESSED) & 0xFFFFFFFF, 0xFFFFFFFF)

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
