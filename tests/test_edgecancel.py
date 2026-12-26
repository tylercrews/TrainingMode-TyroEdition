"""Edge Cancel Training: what it says about a landing, where it puts you, and the lines it draws.

python tests/test_edgecancel.py -v
Builds tests/edgecancel_probe.c, which includes the production src/edgecancel.c, and runs it as PowerPC code. The landings
are the game's own (scripts/edge_cancel_landings.py): its landing, L-cancel, friction, slide and edge check, on the ISO's
stages, with the event thinking where it does in a frame. So a landing that says it edge canceled is one the game slid off.
"""
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
import struct
import subprocess
import sys
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts'), str(ROOT / 'tests')]
import edge_cancel_landings as native  # noqa: E402
import edge_cancel_moves as moves  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
import test_crouchcancel as crouch  # noqa: E402
from unicorn import UC_HOOK_MEM_WRITE  # noqa: E402

ELF = ROOT / 'build/edgecancel-probe.elf'
RESET, FREE = 0, 1
NOTHING, SLID_OFF, TEETERED, SHORT, NOT_MOVING, WENT_PAST, WRONG_EDGE = range(7)
(KIND, SAVED, MOST, EARLY, CANCELED, DISTANCE, REACH, PAST, LEDGE, FLOOR, SIDE, MOVE, MADE, TRIES, PLACED, LAG, FLOORS,
 STORED, WRITES, ENDED, HIDDEN, BAR_LINK, SWAP_ROWS, STOOD_LINE, OVER, HELD, CARD) = range(27)
MAIN, LEFT_PLATFORM, RIGHT_PLATFORM, TOP = range(4)
DLEFT, DRIGHT = 1, 2
WAIT, FALL, JUMP, LANDING, AIRDODGE, WAVELAND, CLIFF, TEETER = 14, 29, 25, 42, 236, 43, 252, 245
NAIR, LANDS_NAIR = 65, 70
POS, VEL, GROUND_VEL, AIR, FACING, TIMER, RATE = 0xB0, 0x80, 0xEC, 0xE0, 0x2C, 0x67F, 0x89C
FIFO, FIGHTER_SIZE = 0xCC008000, 0x23EC
GREEN, YELLOW, RED, WHITE = 0x50FF5AFF, 0xFFF000FF, 0xFF4646FF, 0xFFFFFFFF
BAR, THIN = 24, 10
BATTLEFIELD = ((-68.4, 0, 68.4, 0, 0), (-57.6, 27.2, -20, 27.2, 1), (20, 27.2, 57.6, 27.2, 1), (-18.8, 54.4, 18.8, 54.4, 1))
YOSHIS = ((-56, -3.5, -39.2, 0, 0), (-39.2, 0, 39.2, 0, 0), (39.2, 0, 56, -3.5, 0))
FIGHTERS = {prefix: name for name, prefix in game.CPUS.items()}


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin',
                    '-msdata=none', '-mcpu=750', '-nostdlib', '-Wl,-Ttext=0x80600000,-e,TestStart,--unresolved-symbols=ignore-all',
                    'tests/edgecancel_probe.c', '-o', str(ELF)], cwd=ROOT, check=True)


class Event(crouch.Probe):
    elf = ELF

    def __init__(self, mode=FREE, floors=BATTLEFIELD):
        super().__init__()
        self.fifo = []
        try:
            self.m.cpu.mem_map(0xCC000000, 0x10000)
        except Exception:  # It's there already.
            pass
        self.m.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda uc, access, at, size, value, _: self.fifo.append((size, value)), begin=FIFO, end=FIFO + 3)
        self.call('TestStart', mode)
        for x0, y0, x1, y1, platform in floors:
            self.call('TestFloor', *(round(v * 1000) for v in (x0, y0, x1, y1)), platform)
        self.you = self.call('TestFighter') & 0xFFFFFFFF
        for offset, value in ((0x118, 1.6), (0x128, .06), (0x17C, .9), (0x1F4, 4), *((0x1F8 + 4 * i, 14 + 2 * i) for i in range(5))):
            self.put(offset, value)
        self.think()

    def info(self, key):
        return self.call('TestInfo', key)

    def put(self, offset, value, form='f'):
        self.m.cpu.mem_write(self.you + offset, struct.pack('>' + form, value))

    def get(self, offset, form='f'):
        return self.read(self.you + offset, form)[0]

    def think(self, down=0, count=1):
        for i in range(count):
            self.call('TestThink', 0 if i else down)

    def be(self, state, x, y, vx=0., air=None, facing=None, vy=0., count=1):
        """You, for this many frames."""
        air = state in (FALL, JUMP, AIRDODGE, NAIR) if air is None else air
        for offset, value, form in ((0x10, state, 'I'), (POS, x, 'f'), (POS + 4, y, 'f'), (VEL, vx, 'f'), (VEL + 4, vy, 'f'),
                                    (GROUND_VEL, 0 if air else vx, 'f'), (AIR, air, 'I')):
            self.put(offset, value, form)
        if facing:
            self.put(FACING, facing)
        self.think(count=count)

    def land(self, x, y, vx, state=LANDS_NAIR, l_cancel=True, end=None, after=1):
        """Fall, land here going vx, and end the landing in this state after this many frames, or stand it out."""
        self.be(NAIR, x - 4 * vx, y + 6, vx, count=4)
        self.put(TIMER, 1 if l_cancel else 0xFE, 'B')
        self.be(state, x, y, vx)
        if end:
            self.think(count=after - 1)
            self.be(end, x, y, vx)
        else:
            self.think(count=60 if self.info(LAG) > 60 else self.info(LAG))

    def lines(self):
        return [self.text(self.call('TestText', t, i)) for t in (0, 1) for i in (0, 1)]

    def color(self, line=0):
        return self.call('TestColor', 1, line) & 0xFFFFFFFF

    def panel(self):
        if not self.call('TestDrawPanel'):
            return None
        return {self.text(self.call('TestPanel', row, 0)): self.text(self.call('TestPanel', row, 1)) for row in range(5)}

    def bars(self, pass_=0):
        """[((x, y), (x, y), color, width)] as drawn."""
        self.fifo.clear()
        count, data = self.call('TestBars', pass_), self.fifo
        size = 7  # Three floats and four bytes.
        assert len(data) == 2 * count * size, (len(data), count)
        real = lambda word: struct.unpack('>f', struct.pack('>I', word & 0xFFFFFFFF))[0]  # noqa: E731
        out = []
        for i in range(count):
            width = self.call('TestWidth', i)
            assert width >> 8 == 0x102, hex(width)  # Two vertices, over the stage.
            points = [data[(2 * i + j) * size:][:size] for j in (0, 1)]
            (a, b), color = [(real(p[0][1]), real(p[1][1])) for p in points], tuple(v & 0xFF for _, v in points[0][3:])
            out.append((a, b, color, width & 0xFF))
        return out

    def pick(self, floor, side):
        """In Reset mode, start on this edge."""
        count, want = 2 * self.info(FLOORS), 2 * floor + (side > 0)
        last = 2 * self.info(FLOOR) + (self.info(SIDE) > 0)
        if want != last:
            self.call('TestRandom', (want - last - 1) % count)
            self.think(DRIGHT)
        assert (self.info(FLOOR), self.info(SIDE)) == (floor, side)


class You(native.Lander):
    """The game's landing, with the event watching it."""
    event, fell = None, False

    def show(self):
        ev = self.event
        ev.m.cpu.mem_write(ev.you, bytes(self.uc.mem_read(sim.FIGHTER, FIGHTER_SIZE)))

    def watch(self):
        if self.event:
            self.show()
            self.event.think()

    def think(self, rows):
        self.watch()
        super().think(rows)

    def fall_frame(self, vx, l_cancel):
        for _ in range(1 if self.fell else 4):
            self.watch()
        self.fell = True
        super().fall_frame(vx, l_cancel)

    def try_it(self, event, *args, **more):
        """The landing, and what the event made of it: (kind, frames saved)."""
        self.event, self.fell = event, False
        before = event.info(TRIES)
        got = self.land(*args, **more)
        self.watch()
        tried = event.info(TRIES) - before
        return got, (event.info(KIND), event.info(SAVED)) if tried else None, tried


def expected(got, lag):
    saved = lag - 1 - got.frame
    if saved > 0 and got.end in (native.END_FALL, native.END_TEETER):
        return SLID_OFF if got.end == native.END_FALL else TEETERED, saved
    return SHORT, None


def land_everything(job):
    """One character's aerials by the right platform's edge, just inside and just outside each reach."""
    name, rows = job
    you, event, wrong, count = You(name, native.PLATFORM[0]), Event(), [], 0
    for move, lags, reaches, drift in rows:
        for l_cancel, lag, reach in zip((True, False), lags, reaches):
            for short in (min(.05, reach / 2), reach - .03, reach + .03):
                got, said, tried = you.try_it(event, move, native.PLATFORM[1], short, drift, -1, 0, l_cancel)
                count += 1
                kind, saved = expected(got, lag)
                right = said and said[0] == kind and (saved is None or said[1] == saved)
                close = abs(event.info(DISTANCE) / 1000 - short) < .002 and abs(event.info(REACH) / 1000 - reach) < .011
                if not right or not close or tried != 1 or event.info(MOST) != lag - 2 or event.info(CANCELED) != l_cancel:
                    wrong.append((name, move, l_cancel, lag, short, got, said, tried, event.info(DISTANCE), event.info(REACH), reach))
    return count, wrong


def ledge(name):
    return name, native.Teeterer(name, 'Battlefield').to_ledge(20, 1)


class EdgeCancelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def test_every_characters_aerials_read_as_the_game_ended_them(self):
        rows = moves.table()
        short_names = dict(zip(moves.AERIALS.values(), native.AERIALS))
        jobs = {}
        for row in rows:
            if row.kind is not None and row.move in short_names:
                jobs.setdefault(FIGHTERS[moves.r.CAST[row.kind][0]], []).append((
                    short_names[row.move], (row.l_cancel, row.lag), row.drift_reach, row.drift))
        self.assertEqual((len(jobs), {len(v) for v in jobs.values()}), (26, {5}))
        with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 2))) as pool:
            results = list(pool.map(land_everything, jobs.items()))
        self.assertEqual([w for _, wrong in results for w in wrong], [])
        self.assertEqual(sum(count for count, _ in results), 780)

    def test_facing_the_edge_teeters_unless_you_hold_toward_it(self):
        you, event = You('Marth', native.PLATFORM[0]), Event()
        for facing, stick, kind in ((1, 0, TEETERED), (1, .7, TEETERED), (1, 1, SLID_OFF), (-1, 0, SLID_OFF), (-1, -1, SLID_OFF)):
            got, said, tried = you.try_it(event, 'nair', native.PLATFORM[1], .3, .7, facing, stick)
            self.assertEqual((said, tried), (expected(got, got.lag), 1), (facing, stick))
            self.assertEqual(said[0], kind)
        self.assertEqual((event.info(MADE), event.info(TRIES)), (5, 5))

    def test_wavelands_and_empty_landings(self):
        you, event = You('Marth', native.PLATFORM[0]), Event()
        for state, lag, speeds in ((AIRDODGE, 10, (1.5, 2.5)), (FALL, 4, (.8,))):
            for speed in speeds:
                kinds = set()
                for short in (.1, .5, 1, 1.5, 2, 4, 8, 12, 16):
                    got, said, tried = you.try_it(event, state, native.PLATFORM[1], short, speed, -1, 0, frame=5)
                    saved = lag - 1 - got.frame
                    if saved > 0 and got.end == native.END_FALL:
                        self.assertEqual(said, (SLID_OFF, saved), (state, speed, short, got))
                    elif said:
                        self.assertEqual(said[0], SHORT, (state, speed, short, got))
                    else:  # An empty landing that isn't close says nothing.
                        self.assertEqual(state, FALL)
                        self.assertGreater(short, 4)
                    kinds.add(said and said[0])
                self.assertLessEqual({SLID_OFF, SHORT}, kinds)

    def test_the_slopes_down_to_yoshis_storys_ledges(self):
        you, event, kinds = You('Marth', "Yoshi's Story"), Event(floors=YOSHIS), []
        for speed in (.5, .9, 1.5):
            for tenths in range(2, 90, 6):
                short = tenths / 10
                height = -3.5 + 3.5 * short / 16.8
                got, said, tried = you.try_it(event, 'nair', (-56, 56., height), short, speed, -1, 0)
                self.assertIsNotNone(got, (speed, short))
                want, saved = expected(got, got.lag)
                reach = event.info(REACH) / 1000
                if abs(reach - short) > .05:  # Right at the reach it can be a frame either way.
                    self.assertEqual((said[0], tried), (want, 1), (speed, short, got, reach))
                kinds.append(said[0])
        self.assertTrue({SLID_OFF, SHORT} <= set(kinds))

    def test_sliding_off_the_main_stage_counts_once(self):
        """Its floor reaches a little past the ledge for a fighter in the air, so it can land you again on the next frame."""
        again = 0
        for name in ('Fox', 'Marth', 'Falcon'):
            you, event = You(name, 'Battlefield'), Event()
            for speed in (.6, .9, 1.3):
                got, said, tried = you.try_it(event, 'bair', (-68.4, 68.4, 0.), .4, speed, -1, 0)
                self.assertEqual((said, tried), (expected(got, got.lag), 1))
                you.ledge = 68.4, 0.
                for _ in range(12):
                    you.result = None
                    you.step(0)
                    again += you.state == LANDING
                self.assertEqual(event.info(TRIES), 1 + (.6, .9, 1.3).index(speed))
        self.assertGreater(again, 0)

    def test_a_teeter_turnaround_gets_everyone_to_the_ledge_in_9_to_15_frames(self):
        with ProcessPoolExecutor(max(1, min(8, (os.cpu_count() or 2) - 2))) as pool:
            frames = dict(pool.map(ledge, game.CPUS))
        self.assertEqual(len(frames), 26)
        self.assertEqual((min(frames.values()), max(frames.values())), (9, 15))
        event = Event()
        said = ' '.join(self.help(event, 'Teeter'))
        self.assertIn('9 to 15 frames', said)

    def help(self, event, word):
        for option in range(4, 12):
            address = event.call('TestDescription', option, 0)
            if address == -1:
                break
            lines = [event.text(event.call('TestDescription', option, line)) for line in range(4) if event.call('TestDescription', option, line)]
            if word.lower() in ' '.join(lines).lower() and 'ledge' in ' '.join(lines):
                return lines
        self.fail(word)

    # Reset mode ----------------------------------------------------------------

    def test_reset_mode_puts_you_on_each_edges_floor_facing_it(self):
        event = Event(RESET)
        self.assertEqual((event.info(FLOORS), event.info(PLACED)), (4, 1))
        names = {MAIN: 'Main stage', LEFT_PLATFORM: 'Left platform', RIGHT_PLATFORM: 'Right platform', TOP: 'Top platform'}
        for floor, (left, y, right, _, platform) in enumerate(BATTLEFIELD):
            for side in (-1, 1):
                event.pick(floor, side)
                edge = left if side < 0 else right
                self.assertAlmostEqual(event.get(POS), edge - side * min(32, right - left - 4), 3)
                self.assertAlmostEqual(event.get(POS + 4), y, 3)
                self.assertEqual((event.get(0x10, 'I'), event.get(FACING), event.get(AIR, 'I'), event.get(VEL)), (WAIT, side, 0, 0))
                self.assertEqual(event.info(STOOD_LINE), floor)
                self.assertEqual(event.lines()[0], f'{names[floor]}, {"left" if side < 0 else "right"} edge')

    def test_every_legal_stage_gives_its_platforms_and_ledges(self):
        """Reset mode on the ISO's own floors: which edges there are, and standing on each, inside its ends."""
        counts = {'Final Destination': 1, 'Pokemon Stadium': 3}
        stages = crouch.floors()
        stages['Fountain of Dreams, sunk'] = [[*lines[:2], *((x0, 3, x1, 3, p) for x0, _, x1, _, p in lines[2:])]
                                              for name, lines in stages.items() if name.startswith('Fountain')][0]
        self.assertEqual(len(stages), 8)
        for name, floors in stages.items():
            with self.subTest(stage=name):
                floors = [(*sorted(((ax, ay), (bx, by))), int(platform)) for ax, ay, bx, by, platform in floors]
                event = Event(RESET, [(*a, *b, platform) for a, b, platform in floors])
                count = event.info(FLOORS)
                self.assertEqual(count, 2 if name.endswith('sunk') else counts.get(name, 4))
                names = set()
                for floor in range(count):
                    for side in (-1, 1):
                        event.pick(floor, side)
                        x, y = event.get(POS), event.get(POS + 4)
                        under = [(a, b, p) for a, b, p in floors if a[0] <= x <= b[0] and abs(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) - y) < .01]
                        self.assertTrue(under, (floor, side, x, y))
                        a, b, platform = under[0]
                        self.assertEqual(platform, floor > 0)
                        if platform:
                            self.assertGreaterEqual(min(x - a[0], b[0] - x), 3.9)
                        edge = b[0] if side > 0 else a[0]
                        if platform:
                            self.assertAlmostEqual(abs(edge - x), min(32, b[0] - a[0] - 4), 2)
                        self.assertEqual(event.get(FACING), side)
                        names.add(event.lines()[0])
                self.assertEqual(len(names), 2 * count, names)  # No two edges share a name.

    def test_every_other_edge_can_come_next_and_never_the_same_one(self):
        event = Event(RESET)
        event.pick(TOP, 1)
        seen = set()
        for i in range(7):
            event.pick(TOP, 1)
            event.call('TestRandom', i)
            event.think(DRIGHT)
            seen.add((event.info(FLOOR), event.info(SIDE)))
        self.assertEqual(seen, {(f, s) for f in range(4) for s in (-1, 1)} - {(TOP, 1)})
        for floors, count in ((BATTLEFIELD[:1], 2),):  # Final Destination has its two ledges.
            event = Event(RESET, floors)
            first = event.info(SIDE)
            event.think(DRIGHT)
            self.assertEqual((2 * event.info(FLOORS), event.info(SIDE)), (count, -first))

    def test_a_made_edge_moves_on_and_a_miss_gives_it_again(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, 1)
        event.land(57.5, 27.2, .9, end=TEETER, after=2)
        self.assertEqual((event.info(KIND), event.info(OVER), event.info(MADE), event.info(TRIES)), (TEETERED, 1, 1, 1))
        placed = event.info(PLACED)
        event.think(count=49)
        self.assertEqual(event.info(PLACED), placed)
        event.think()
        self.assertEqual(event.info(PLACED), placed + 1)
        self.assertNotEqual((event.info(FLOOR), event.info(SIDE)), (RIGHT_PLATFORM, 1))
        self.assertEqual(event.info(KIND), TEETERED)  # It stays up.
        event.pick(LEFT_PLATFORM, -1)
        event.land(-40., 27.2, -.9)
        self.assertEqual((event.info(KIND), event.info(MADE), event.info(TRIES)), (SHORT, 1, 2))
        event.think(count=50)
        self.assertEqual((event.info(OVER), event.info(FLOOR), event.info(SIDE)), (0, LEFT_PLATFORM, -1))

    def test_the_d_pad_starts_you_again(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, -1)
        event.be(FALL, 0, 60, count=3)
        event.think(DLEFT)
        self.assertEqual((event.info(FLOOR), event.info(SIDE), event.get(0x10, 'I'), event.info(TRIES)), (RIGHT_PLATFORM, -1, WAIT, 0))
        self.assertTrue(event.info(HELD) & DLEFT)  # Or it'd taunt.
        event = Event(FREE)
        event.think(DRIGHT)
        self.assertEqual(event.info(PLACED), 0)

    def test_coming_down_past_the_edge_is_a_miss(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, 1)
        event.be(JUMP, 50, 30, 1., count=4)
        event.be(NAIR, 59, 28, 1.)
        self.assertEqual(event.info(KIND), NOTHING)
        event.be(NAIR, 60, 26, 1.)
        self.assertEqual((event.info(KIND), event.info(PAST), event.info(OVER)), (WENT_PAST, 2400, 1))
        self.assertEqual((event.lines()[2], event.color()), ('2.4 past the edge', RED))
        self.assertEqual(event.panel(), {'Landed': '-', 'Reach': '-', 'L-Cancel': '-', 'Ledge': '-', 'Made': '0/1'})

    def test_getting_under_the_platform_isnt_a_miss(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, 1)
        event.be(WAIT, 57, 27.2, air=False)
        event.be(FALL, 58, 27.1, .9)  # Off the edge without a jump,
        event.be(FALL, 59, 20, .9, count=5)
        event.be(LANDING, 60, 0, .9, air=False, count=10)
        self.assertEqual((event.info(TRIES), event.info(OVER)), (0, 0))
        event.be(JUMP, 40, 27.3, count=2)
        event.be(FALL, 40, 26)  # or down through it.
        event.be(FALL, 40, 12, count=5)
        self.assertEqual(event.info(TRIES), 0)

    def test_only_the_edge_you_were_given_counts(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, 1)
        event.land(-57.5, 27.2, -.9, end=FALL, after=1)
        self.assertEqual((event.info(KIND), event.info(MADE), event.info(TRIES), event.lines()[2]), (WRONG_EDGE, 0, 1, 'Wrong edge'))
        event.think(count=60)
        event.pick(RIGHT_PLATFORM, 1)
        event.land(0, 0, .9)  # Landing somewhere else on the way there is fine,
        event.land(30, 27.2, .9, state=LANDING)  # and so is an empty landing on it.
        self.assertEqual((event.info(TRIES), event.info(OVER)), (1, 0))

    def test_about_to_be_koed_starts_you_again(self):
        event = Event(RESET)
        placed = event.info(PLACED)
        event.be(FALL, 80, -106, vy=-3)
        self.assertEqual((event.info(PLACED), event.info(TRIES), event.get(0x10, 'I')), (placed + 1, 0, WAIT))
        event = Event(FREE)
        event.be(FALL, 80, -106, vy=-3)
        self.assertEqual(event.info(PLACED), 0)

    def test_a_platform_that_sinks_into_the_stage(self):
        event = Event(RESET)
        event.pick(LEFT_PLATFORM, 1)
        event.call('TestSink', 1, 15000)
        event.think(DLEFT)
        self.assertAlmostEqual(event.get(POS + 4), 15, 3)
        event.pick(TOP, 1)
        event.call('TestSink', 1, 3000)
        event.think(DLEFT)
        self.assertEqual(event.info(FLOORS), 3)
        self.assertLess(event.info(FLOOR), 3)

    # What it says --------------------------------------------------------------

    def test_the_words(self):
        event = Event()
        self.assertEqual(event.lines(), ['Free Play', 'Lines: neutral air', '', ''])
        self.assertIsNone(event.panel())
        event.land(57.5, 27.2, .9, end=FALL, after=1)
        self.assertEqual(event.lines()[2:], ['Edge canceled: saved 5 of 5 frames', 'Landed 0.1 from the edge'])
        self.assertEqual(event.color(), GREEN)
        event.land(56, 27.2, .9, end=FALL, after=3)
        self.assertEqual((event.lines()[2], event.color()), ('Edge canceled: saved 3 of 5 frames', YELLOW))
        event.land(57, 27.2, .9, end=TEETER, after=1)
        self.assertEqual(event.lines()[2:], ['Teetered: saved 5 of 5 frames', 'Hold toward the edge to slide off'])
        event.land(50, 27.2, .9)
        reach = event.info(REACH) / 1000
        self.assertAlmostEqual(reach, sum(.9 - .06 * i for i in range(1, 6)) - .1, 2)
        self.assertEqual((event.info(EARLY), event.color()), (5, RED))
        self.assertEqual(event.lines()[2:], ['4.1 too far from the edge, 5 frames early', 'Landed 7.6 from the edge'])
        self.assertEqual(event.panel(), {'Landed': '7.6', 'Reach': '3.5', 'L-Cancel': 'Yes', 'Ledge': '-', 'Made': '3/4'})
        event.land(40, 27.2, .9, l_cancel=False)
        self.assertEqual(event.lines()[3], 'Missed the L-cancel')
        self.assertEqual(event.panel()['L-Cancel'], 'No')
        event.land(55, 27.2, 0)
        self.assertEqual(event.lines()[2], "You weren't moving toward the edge")

    def test_free_play_leaves_out_landings_in_the_middle(self):
        event = Event()
        event.land(10, 0, .9)
        self.assertEqual((event.info(TRIES), event.lines()[2]), (0, ''))
        event.land(55, 0, .9)
        self.assertEqual((event.info(TRIES), event.info(KIND)), (1, SHORT))

    def test_how_long_the_ledge_took(self):
        for mode in (FREE, RESET):
            event = Event(mode)
            if mode == RESET:
                event.pick(MAIN, 1)
            event.land(68.3, 0, .9, end=TEETER, after=1)
            self.assertEqual(event.info(KIND), TEETERED)
            event.be(18, 68.4, 0, air=False, count=1)
            event.be(JUMP, 68.4, 1, count=4)
            event.be(WAVELAND, 68.4, 0, 2.2, air=False)  # The wavedash back isn't another try.
            event.be(FALL, 71, -2, .9, count=5)
            event.be(CLIFF, 72, -8, air=True)
            self.assertEqual((event.info(TRIES), event.info(LEDGE), event.lines()[3]), (1, 13, 'Grabbed ledge 13 frames after landing'))
            self.assertEqual(event.panel()['Ledge'], '13f')
            if mode == RESET:
                placed = event.info(PLACED)
                event.think(count=49)
                self.assertEqual(event.info(PLACED), placed + 1)
        event.pick(RIGHT_PLATFORM, 1)  # A platform has no ledge.
        event.land(57.5, 27.2, .9, end=FALL, after=1)
        event.be(CLIFF, 72, -8, air=True, count=3)
        self.assertEqual(event.info(LEDGE), 0)

    # The bar -------------------------------------------------------------------

    def test_the_bar_is_the_reach_at_your_speed(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, 1)
        self.assertEqual(event.info(BAR_LINK), 4)
        self.assertEqual((event.bars(1), event.bars(2)), ([], []))  # Behind the fighters only.
        thin = [line for line in event.bars() if line[3] == THIN]
        self.assertEqual(len(thin), len(event.bars()))  # On the ground, how far your top drift speed gets,
        drift = event.call('TestReach', 900, 7) / 1000
        self.assertAlmostEqual(57.6 - thin[0][0][0], drift, 2)
        self.assertEqual(thin[1][:2], ((thin[1][0][0], thin[1][0][1]), (thin[1][0][0], thin[1][0][1] + 4)))  # and a post at the edge.
        for speed in (.4, .9, 1.4):
            event.be(NAIR, 50, 35, speed, facing=-1)
            bars = [line for line in event.bars() if line[3] == BAR]
            self.assertEqual(len(bars), 5)
            self.assertAlmostEqual(bars[0][1][0], 57.6, 2)
            self.assertAlmostEqual(57.6 - bars[-1][0][0], event.call('TestReach', round(speed * 1000), 7) / 1000, 2)
            for a, b in zip(bars, bars[1:]):
                self.assertAlmostEqual(a[0][0], b[1][0], 3)
            self.assertTrue(all(abs(y - 27.2) < 1e-3 for (_, y), *_ in bars))
            self.assertEqual((bars[0][2], bars[-1][2]), ((80, 255, 40, 255), (255, 255, 40, 255)))
        event.be(NAIR, 50, 35, -.9)  # Going away from it.
        self.assertEqual([line for line in event.bars() if line[3] == BAR], [])

    def test_the_arrow_is_up_while_you_face_the_edge(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, 1)
        for facing, count in ((1, 3), (-1, 0)):
            event.be(JUMP, 50, 35, .9, facing=facing)
            self.assertEqual(len([line for line in event.bars() if line[2] == (255, 240, 0, 255)]), count)

    def test_free_play_has_every_edge(self):
        event = Event()
        lines = event.bars()
        self.assertEqual(len(lines), 8)
        self.assertEqual({round(line[1][0], 1) for line in lines}, {-68.4, 68.4, -57.6, -20, 20, 57.6, -18.8, 18.8})
        event.be(NAIR, 0, 35, .9)
        edges = {round(max(line[0][0], line[1][0]), 1) for line in event.bars() if line[3] == BAR}
        self.assertLessEqual({68.4, -20, 57.6, 18.8}, edges)
        self.assertEqual(len([line for line in event.bars() if line[3] == BAR]), 4 * 5)

    def test_the_bar_follows_your_move(self):
        event = Event()
        for state, move, name in ((66, 1, 'forward air'), (69, 4, 'down air'), (AIRDODGE, 5, 'waveland'), (68, 3, 'up air')):
            event.be(state, 0, 35, 1., air=True)
            event.be(JUMP, 0, 35, 1.)  # It stays until the next one.
            self.assertEqual((event.info(MOVE), event.lines()[1]), (move, f'Lines: {name}'))
        event.be(JUMP, 0, 35, 0.)
        event.be(69, 0, 35, 1., air=True)
        self.assertEqual(len([line for line in event.bars() if line[3] == BAR]), 4 * (11 - 2))  # Its 22 frames, L-canceled.

    # The rest ------------------------------------------------------------------

    def test_the_menu(self):
        event = Event(RESET)
        self.assertEqual(event.info(SWAP_ROWS), 21)  # Your character and the stage, and no CPU.
        for mode in (FREE, RESET):
            event.call('TestMode', mode)
            self.assertEqual(event.info(STORED), mode)
            placed = event.info(PLACED)
            event.think()
            self.assertEqual((event.info(PLACED) - placed, event.info(TRIES)), (mode == RESET, 0))
        self.assertEqual(event.info(WRITES), 2)
        for option in range(4 + 5):
            lines = [event.call('TestDescription', option, i) for i in range(4)]
            self.assertTrue(lines[0] and lines[0] != -1, option)
            for line in lines:
                if line:
                    self.assertLessEqual(len(event.text(line)), 56, event.text(line))
        self.assertEqual(event.call('TestDescription', 4 + 5, 0), -1)
        event.call('TestExit')
        self.assertEqual((event.info(ENDED), event.info(CARD)), (13, 1))
        placed = event.info(PLACED)
        event.think(DRIGHT)
        self.assertEqual(event.info(PLACED), placed)

    def test_a_pause_stops_it(self):
        event = Event(RESET)
        event.pick(RIGHT_PLATFORM, 1)
        event.call('TestPause', 1)
        placed = event.info(PLACED)
        event.think(DRIGHT)
        self.assertEqual((event.info(PLACED), event.info(HIDDEN)), (placed, 1))
        event.call('TestPause', 0)
        event.think()
        self.assertEqual(event.info(HIDDEN), 0)


if __name__ == '__main__':
    unittest.main()
