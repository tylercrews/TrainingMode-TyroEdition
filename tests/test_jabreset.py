"""Jab Reset Training: what it says about your push, how the CPU gets you there, and where it puts you both.

python tests/test_jabreset.py -v
Builds tests/jabreset_probe.c, which includes the production src/jabreset.c, and runs it as PowerPC code. The resets are
the game's own (scripts/jab_resets.py): its launch, SDI, ASDI and bounce, with the event thinking where it does in a
frame, so a push that gets you out is one the game let out. In the Thunders combo, Fox is the game's code too, from the
buttons the event presses. It needs melee.iso at the repo root, build/Start.dol, and unicorn in build/test-deps.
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
import jab_resets as j  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
import test_crouchcancel as crouch  # noqa: E402
import thunders_combo as combo  # noqa: E402

ELF = ROOT / 'build/jabreset-probe.elf'
MARIO, FOX, FALCON, DK, SHEIK, POPO, PIKACHU, PUFF, MARTH, ZELDA, FALCO, GANON = 0, 1, 2, 3, 7, 10, 12, 15, 18, 19, 22, 25
CKIND = {MARIO: 8, FOX: 2, FALCON: 0, DK: 1, SHEIK: 19, POPO: 14, PIKACHU: 13, PUFF: 15, MARTH: 9, ZELDA: 18, FALCO: 20, GANON: 25}
LYING, THUNDERS = 0, 1
(PHASE, PLACED, WAY, PERCENT, SIDE, END, PUSH, FRAME, WINDOW, SDIS, ROSE, HOLDING, COMBO, HITS_IN, NOW, SAVED, WRITES, ENDED,
 HIDDEN, START_ROW, YOUR_NANA_OUT, CPU_NANA_OUT, YOUR_HELD, STALE, CARD, READY) = range(26)
WAITING, COMBOING, JABBING, RESETTING, DONE, CANT = range(6)
NONE, ON_TIME, EARLY, LATE, HELD = range(5)
NOTHING, OUT, RESET, DOWN, GOT_UP, ATTACKED, ROLLED, TECHED, IN_AIR, MISSED = range(10)
APART, JAB_AT, JAB_RANDOM, WAIT_LEAST, WAIT_RANDOM, BACK, LOOP, SHINE_DAMAGE = range(8)
DLEFT, DRIGHT, DDOWN, DUP = 1, 2, 4, 8
KIND, STATE, FACING, POS, AIR, STICK, CSTICK, FREEZE, PERCENT_AT = 0x4, 0x10, 0x2C, 0xB0, 0xE0, 0x620, 0x638, 0x2219, 0x1830
WAIT, JAB, STANDS, FREEZE_BIT = 14, 44, (j.STAND_U, j.STAND_D), 0x04
CYAN, GREEN, YELLOW, RED, WHITE = 0x00FFFFFF, 0x8DFF6EFF, 0xFFF000FF, 0xFFA2BAFF, 0xFFFFFFFF
UP, REST = (0, 127), (0, 0)


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin',
                    '-msdata=none', '-mcpu=750', '-nostdlib', '-Wl,-Ttext=0x80600000,-e,TestStart,--unresolved-symbols=ignore-all',
                    'tests/jabreset_probe.c', '-o', str(ELF)], cwd=ROOT, check=True)


class Event(crouch.Probe):
    elf = ELF

    def __init__(self, hmn=FOX, cpu=FOX, start=LYING):
        super().__init__()
        self.call('TestStart', hmn, CKIND[hmn], cpu, CKIND[cpu], start)
        self.you, self.cpu = (self.call('TestFighter', i) & 0xFFFFFFFF for i in range(2))
        self.think()

    def info(self, key):
        return self.call('TestInfo', key)

    def constant(self, key):
        return self.call('TestConstant', key)

    def put(self, who, offset, value, form='f'):
        self.m.cpu.mem_write(who + offset, struct.pack('>' + form, value))

    def get(self, who, offset, form='f'):
        return self.read(who + offset, form)[0]

    def think(self, down=0, repeat=0, count=1):
        for i in range(count):
            self.call('TestThink', 0 if i else down, 0 if i else repeat)

    def lines(self):
        """Your percent, and what the stick has to do, at the top."""
        return [self.text(self.call('TestText', 0, i)) for i in (0, 1)]

    def osd(self, i=0):
        """An OSD's value, note and color: your push, then what came of it."""
        assert self.text(self.call('TestText', 1 + i, 0)) == ('Up DI', 'Result')[i]
        return (*(self.text(self.call('TestText', 1 + i, line)) for line in (1, 2)), self.call('TestColor', 1 + i, 1) & 0xFFFFFFFF)

    def timer(self):
        """The mark's middle and the green's ends, from where the jab hits, in frames, or None while it's not up."""
        count = self.call('TestDrawTimer')
        if not count:
            return None
        assert count == 16
        x = [self.call('TestCorner', i, 0) / 400 for i in range(16)]
        hit = x[8]
        return round((x[12] + x[13]) / 2 - hit + .5, 1), round(x[9] - hit, 1), round(x[4] - hit, 1)

    def panel(self):
        if not self.call('TestDrawPanel'):
            return None
        return {self.text(self.call('TestPanel', row, 0)): self.text(self.call('TestPanel', row, 1)) for row in range(5)}

    def buttons(self):
        return self.read(self.cpu + game.CPU, 'I2b')


class Placed(Exception):
    """The event set up a new attempt in the middle of the frame."""


class You(combo.Shined):
    allowed = [*combo.Shined.allowed, (0x80097DC0, 0x80097E8C)]  # The bounce's end.
    match = None

    def call(self, address, *args, **more):
        if address:  # The game skips a callback that's 0.
            return super().call(address, *args, **more)

    def think(self, rows):
        if self.match:
            self.match.think()
        super().think(rows)


class Stub:
    """A CPU that only stands there and jabs when it's told to."""
    x = 0

    def __init__(self, frame):
        self.hits_on, self.frame, self.state = frame, 0, WAIT

    def stand(self):
        self.frame, self.state, self.stopped = 0, WAIT, 0

    def ready(self):
        self.stopped = max(self.stopped - 1, 0)
        self.frame += self.state == JAB and not self.stopped

    def act(self, buttons):
        if self.state == WAIT and buttons[0] == sim.A:
            self.state, self.frame = JAB, 1


class Fox(combo.Chaser):
    """The game's Fox, from the event's buttons."""
    hits_on, stopped, frame_of = 2, 0, 0

    def __init__(self):
        super().__init__(FOX)

    def stand(self, facing=1.):
        super().stand(facing)
        self.frame_of = self.stopped = 0

    def ready(self):
        self.stopped = max(self.stopped - 1, 0)
        if not self.stopped:
            self.animate()

    def act(self, buttons):
        if self.stopped:
            return
        held, x, y = buttons
        self.press(held, x, y)
        self.call(game.INPUT, sim.GOBJ)
        self.shined = held == sim.B and self.state == WAIT
        if self.shined:
            assert y == -127
            self.start('Lw')
        self.frame_of = self.frame_of + 1 if self.state == JAB else 0
        self.move()

    @property
    def x(self):
        return self.get(game.POS)


class Match:
    """The event with both of you, a frame at a time. `stick` is a function from the frame since the hit, which is on 0."""

    def __init__(self, name='Fox', hmn=FOX, cpu=FOX, start=LYING, jab=None, you=None):
        self.event, self.hit = Event(hmn, cpu, start), jab or next(x for x in j.jabs() if x.kind == cpu)
        self.you, self.cpu = you or You(name), Fox() if start == THUNDERS else Stub(self.hit.frame)
        self.now = 0
        self.put_back()

    def put_back(self):
        e, state = self.event, None
        self.placed, state = e.info(PLACED), e.get(e.you, STATE, 'I')
        self.you.match, sticks = None, bytes(self.you.uc.mem_read(sim.FIGHTER + STICK, 0x20))
        self.you.lie(state if state in (j.BOUND_U, j.BOUND_D) else j.WAIT_D)
        if state == WAIT:
            self.you.enter(WAIT, 0, 0, 1)
        self.you.uc.mem_write(sim.FIGHTER + STICK, sticks)  # You can still be holding it.
        self.you.match, self.percent, self.hit_on = self, e.get(e.you, PERCENT_AT), None
        self.cpu.stand()

    def think(self):
        e, y = self.event, self.you
        for offset, form in ((STATE, 'I'), (AIR, 'I'), (STICK, '2f'), (CSTICK, '2f'), (FREEZE, 'B'), (game.CALLBACKS, '2I'), (POS, '3f')):
            size = struct.calcsize(form)
            e.m.cpu.mem_write(e.you + offset, bytes(y.uc.mem_read(sim.FIGHTER + offset, size)))
        e.put(e.you, PERCENT_AT, self.percent)
        e.put(e.cpu, STATE, self.cpu.state, 'I')
        e.put(e.cpu, FREEZE, FREEZE_BIT * (self.cpu.stopped > 0), 'B')
        e.think()
        if e.info(PLACED) != self.placed:
            raise Placed
        y.uc.mem_write(sim.FIGHTER + game.CALLBACKS, bytes(e.m.cpu.mem_read(e.you + game.CALLBACKS, 8)))  # And its Anim.

    def step(self, stick=REST, c_stick=REST):
        y = self.you
        y.stick, y.c_stick = stick, c_stick
        self.cpu.ready()
        try:
            y.next()
        except Placed:
            self.put_back()
            return
        self.cpu.act(self.event.buttons())
        if getattr(self.cpu, 'shined', False):
            y.take_shine(self.percent)
            self.percent += 5
            self.cpu.stopped, self.shine_on, self.cpu.shined = combo.FREEZE, self.now, False
        frame = self.cpu.frame if isinstance(self.cpu, Stub) else self.cpu.frame_of
        if self.cpu.state == JAB and frame == self.hits() and not self.cpu.stopped and self.hit_on is None and y.state in (
                j.BOUND_U, j.BOUND_D, j.WAIT_U, j.WAIT_D):
            assert y.struck(self.hit.hit, self.percent)
            self.percent += self.hit.hit.damage
            self.cpu.stopped, self.hit_on = self.hit.freeze, self.now
        self.now += 1

    def hits(self):
        return self.cpu.hits_on

    def until(self, *phases, most=400, stick=REST):
        while self.event.info(PHASE) not in phases:
            self.step(stick)
            most -= 1
            assert most, f'still in phase {self.event.info(PHASE)}'

    def push(self, first, last=99, how=UP):
        """An attempt with the stick up from this frame to that one, counting from the hit, which would be on 0. Returns
        the event's (end, push, frame) and the state you ended up in."""
        e = self.event
        self.until(WAITING), self.until(JABBING if first > -20 else WAITING) if first > 0 else None
        while e.info(PHASE) != DONE:
            left = e.info(HITS_IN)  # As of the last think, so the frame coming up is one nearer.
            frame = 1 - left if self.hit_on is None else self.now - self.hit_on
            self.step(how if first <= frame <= last else REST)
        return (e.info(END), e.info(PUSH), e.info(FRAME)), self.you.state


def every_push(job):
    """[(first frame, what the event says, your state, rose, window)] for one matchup."""
    name, hmn, cpu, percent = job
    match, out = Match(name, hmn, cpu), []
    for _ in range(abs(percent - match.event.info(PERCENT))):
        match.event.think(repeat=DUP if percent > match.event.info(PERCENT) else DDOWN)
    match.put_back()
    for first in range(-6, 10):
        said, state = match.push(first)
        out.append((first, said, state, match.event.info(ROSE) / 1000, match.event.info(WINDOW), match.event.info(SDIS), match.event.osd()))
        match.until(WAITING)
    return out


def combos(job):
    """What the event says about pushes from these frames in the combo, for one of who it works on."""
    name, kind, later = job
    match, out = Match(name, kind, FOX, THUNDERS), []
    match.event.call('TestRandom', later)
    match.event.think(DRIGHT)
    match.put_back()
    for first in (-3, 0, 1, 3, 4, 6):
        said, state = match.push(first)
        out.append((first, said, state, match.hit_on - match.shine_on, match.event.osd()))
        match.until(WAITING)
    return out


class JabResetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def test_every_push_is_as_early_or_late_as_it_was(self):
        jobs = [('Fox', FOX, FOX, 40), ('Fox', FOX, FOX, 20), ('Falco', FALCO, FOX, 6), ('Fox', FOX, MARIO, 0), ('Marth', MARTH, MARTH, 0)]
        with ProcessPoolExecutor(len(jobs)) as pool:
            for (name, hmn, cpu, percent), pushes in zip(jobs, pool.map(every_push, jobs)):
                last = pushes[-1][4]
                self.assertEqual(last, next(x for x in j.jabs() if x.kind == cpu).freeze - 1)
                for first, (end, push, frame), state, rose, window, sdis, lines in pushes:
                    where = (name, cpu, percent, first, lines)
                    if first <= 0:  # Up while you're lying there gets you up.
                        self.assertEqual((end, push, frame), (GOT_UP, EARLY, 1 - first), where)
                        self.assertIn(state, STANDS, where)
                        continue
                    on_time = first <= window
                    self.assertEqual((push, frame), (ON_TIME, first) if on_time else (LATE, first - window), where)
                    self.assertAlmostEqual(rose, 9 if on_time else 0, delta=.01)
                    self.assertEqual(sdis, 1 if on_time else 0, where)
                    self.assertEqual(end, RESET if state in STANDS else OUT, where)  # What the game did.
                    if on_time:
                        self.assertEqual(end == OUT, not (cpu == FOX and hmn == FOX and percent < 30), where)

    def test_the_combo_knocks_you_down_and_jabs_before_you_can_get_up(self):
        event = Event(FOX, FOX, THUNDERS)
        first, spread = event.constant(JAB_AT), event.constant(JAB_RANDOM)
        jobs = [(name, kind, later) for name, kind in combo.KINDS.items() for later in range(spread + 1)]
        with ProcessPoolExecutor(min(12, os.cpu_count() or 1)) as pool:
            for (name, kind, later), pushes in zip(jobs, pool.map(combos, jobs)):
                for up_on, said, state, after, lines in pushes:
                    where = (name, later, up_on, said, state, lines)
                    self.assertEqual(after, first + later + 1, where)  # The jab hits on its second frame.
                    self.assertEqual(said[1:], (HELD, 1 - up_on) if up_on < 1 else (ON_TIME, up_on) if up_on < 4 else (LATE, up_on - 3), where)
                    self.assertEqual(said[0], RESET if state in STANDS else OUT, where)
                    if 1 <= up_on < 4:
                        self.assertEqual(said[0], OUT, where)

    def test_the_combos_timing_and_distance_reach_whatever_way_you_di_the_shine(self):
        event = Event(FOX, FOX, THUNDERS)
        apart, first, spread = (event.constant(key) for key in (APART, JAB_AT, JAB_RANDOM))
        self.assertGreater(first + spread, first)
        with ProcessPoolExecutor(2) as pool:
            for name, (_, down, reach) in zip(combo.KINDS, pool.map(combo.measure, combo.KINDS)):
                for start in range(first, first + spread + 1):
                    for stick in (combo.NO_DI, combo.AWAY, combo.IN, combo.UP):
                        near, far = reach[start, stick]
                        self.assertTrue(near <= apart <= far, (name, start, stick, near, far))
                    self.assertLess(start + 1, down[combo.NO_DI] + combo.BOUNCE)

    def test_what_you_were_still_holding_doesnt_get_you_up(self):
        match = Match()
        e = match.event
        for held in (127, 0), (-127, 0), (0, -127):  # The whole time: the CPU waits, and you stay down.
            match.until(DONE), match.until(WAITING, stick=held)
            for _ in range(200):
                match.step(held)
            self.assertEqual((e.info(PHASE), e.info(READY)), (WAITING, 0), held)
            self.assertIn(match.you.state, (j.WAIT_U, j.WAIT_D, j.BOUND_U, j.BOUND_D), held)
            self.assertEqual(e.lines()[1], 'Let Go of the Stick')
            left = e.info(HITS_IN)
            match.step(REST), match.step(REST)
            self.assertEqual((e.info(READY), e.lines()[1]), (1, ''))
        match.step(REST), match.step(REST)
        self.assertEqual(e.info(READY), 1)
        self.assertGreaterEqual(left, e.constant(WAIT_LEAST))
        match.step(UP), match.step(UP)
        self.assertEqual((e.info(END), e.info(PUSH)), (GOT_UP, EARLY))  # And now it does.

    def test_rolling_and_a_getup_attack_are_too_early_too(self):
        match = Match()
        for how, end in (dict(stick=(127, 0)), ROLLED), (dict(stick=(-127, 0)), ROLLED):
            match.until(JABBING)
            match.step(**how)
            match.until(DONE)
            self.assertEqual(match.event.info(END), end)
            value, note, color = match.event.osd()
            self.assertEqual((value, color), ('Rolled', RED))
            self.assertRegex(note, r'^\df Early$')
            match.until(WAITING)

    def test_no_push_and_a_quick_one_and_two(self):
        match = Match()
        e = match.event
        e.think(repeat=DUP), match.put_back()
        self.assertEqual(match.push(50), ((RESET, NONE, 0), j.STAND_D))
        self.assertEqual((e.osd(), e.osd(1)), (('None', '', RED), ('Reset', '', RED)))
        self.assertEqual(e.panel(), {'Window': '3f', 'SDIs': '0', 'Rose': '0.0', 'Push Works': '30%', 'Hold Works': '67%'})
        match.until(WAITING)
        said, _ = match.push(1, 1)  # Let go too soon for the ASDI: 6 up.
        self.assertEqual((said[1:], round(e.info(ROSE) / 1000, 1)), ((ON_TIME, 1), 6))
        match.until(WAITING), match.until(JABBING)
        roll = {1: UP, 2: (90, 90), 3: UP}
        while e.info(PHASE) != DONE:
            match.step(roll.get(match.now - match.hit_on, REST) if match.hit_on is not None else REST)
        self.assertEqual((e.info(END), e.info(PUSH), e.info(FRAME)), (OUT, ON_TIME, 1))
        self.assertGreaterEqual(e.info(SDIS), 2)

    def test_a_harder_hits_hitstun_still_ends_in_a_getup_unless_you_pick_one(self):
        match = Match()
        e = match.event
        for _ in range(45):
            e.think(repeat=DUP)
        match.put_back()
        self.assertEqual(e.info(PERCENT), 80)
        self.assertEqual(match.push(50), ((RESET, NONE, 0), j.STAND_D))
        self.assertGreater(match.now - match.hit_on, 20)  # It ends on 16 with no hitstun left.
        match.until(WAITING)
        said, state = match.push(17, 17, (127, 0))
        self.assertEqual((said, e.osd(1)), ((DOWN, NONE, 0), ('Reset', 'Picked Getup', WHITE)))
        self.assertNotIn(state, STANDS)

    def test_what_it_says(self):
        match = Match()
        e = match.event
        self.assertEqual(e.info(PERCENT), 35)  # Five over what it takes.
        self.assertEqual((e.lines(), e.osd(), e.osd(1), e.panel()), (['You: 35%', ''], ('-', '', WHITE), ('-', '', WHITE), None))
        for frame, color in (1, CYAN), (2, GREEN), (3, YELLOW):
            match.push(frame)
            shown = (f'{frame}f', '', color), ('Got Out', '', GREEN)
            self.assertEqual((e.osd(), e.osd(1)), shown)
            self.assertEqual(e.panel(), {'Window': '3f', 'SDIs': '1', 'Rose': '9.0', 'Push Works': '30%', 'Hold Works': '67%'})
            match.until(WAITING)
            self.assertEqual((e.osd(), e.osd(1)), shown)  # It stays up until the next jab.
            match.until(JABBING)
            self.assertEqual((e.osd()[0], e.osd(1)[0]), ('-', '-'))
        match.push(4)
        self.assertEqual((e.osd(), e.osd(1)), (('1f Late', '', RED), ('Reset', '', RED)))
        match.until(WAITING)
        match.push(-4)
        self.assertEqual((e.osd(), e.osd(1)), (('5f Early', '', RED), ('Got Up', 'Before the Jab', RED)))
        self.assertEqual(set(e.panel().values()), {'-'})
        for _ in range(16):
            e.think(repeat=DDOWN)
        match.put_back()
        match.push(1)
        self.assertEqual((e.lines()[0], e.osd(), e.osd(1)), ('You: 19%', ('1f', '', CYAN), ('Reset', 'Works From 30%', RED)))
        self.assertEqual(Event(FALCO, FOX, THUNDERS).lines()[0], 'You: 1%, Shine: 5%')
        self.assertEqual(Event(FOX, FOX, THUNDERS).info(PERCENT), 30)

    def test_holding_up_from_the_bounce_is_buffered_and_the_jab_still_comes(self):
        for percent, out in (66, False), (67, True):  # What the table says holding it takes.
            match = Match()
            e = match.event
            for _ in range(percent - e.info(PERCENT)):
                e.think(repeat=DUP)
            match.put_back()
            for again in range(2):  # From the bounce's start, then without ever letting go.
                left = e.info(HITS_IN)
                while e.info(PHASE) != DONE:
                    match.step(UP)
                    if e.info(PHASE) == WAITING and e.info(HOLDING):
                        self.assertEqual(e.lines()[1], 'Up Buffered')
                        self.assertIn(match.you.state, (j.BOUND_U, j.BOUND_D))
                self.assertLess(match.hit_on, left + 3 if not again else 999)
                self.assertEqual((e.info(PUSH), e.osd()), (HELD, ('Buffered', 'No SDI', GREEN)))
                self.assertEqual((round(e.info(ROSE) / 1000, 1), e.info(SDIS)), (3, 0))
                self.assertEqual(e.info(END), OUT if out else RESET, (percent, again))
                self.assertEqual(e.osd(1), ('Got Out', '', GREEN) if out else ('Reset', 'Works From 67%', RED))
                match.until(WAITING, stick=UP)

    def test_letting_go_of_a_buffered_up_goes_back_to_a_normal_attempt(self):
        match = Match()
        e = match.event
        for _ in range(35):  # Past the end of the bounce.
            match.step(UP)
        self.assertEqual(e.info(HOLDING), 1)
        for _ in range(4):
            match.step(REST)
        self.assertEqual((e.info(HOLDING), e.info(READY), e.lines()[1]), (0, 1, ''))
        self.assertIn(match.you.state, (j.WAIT_U, j.WAIT_D))
        self.assertEqual(match.push(1)[0], (OUT, ON_TIME, 1))

    def test_the_jab_timer_reaches_the_green_on_the_first_frame_that_works(self):
        for start in LYING, THUNDERS:
            match = Match(start=start)
            e, seen = match.event, []
            self.assertIsNone(e.timer())  # Off by default.
            e.call('TestTimer', 1)
            self.assertEqual(e.call('TestTimerSaved'), 1)
            match.until(COMBOING if start else JABBING)
            while e.info(PHASE) != DONE:
                match.step(REST)
                seen.append((match.now - 1 - match.hit_on if match.hit_on is not None else None, e.timer()))
            after = {frame: at for frame, at in seen if frame is not None}
            self.assertEqual(after[0], (0, 3, -45), start)
            for frame in 1, 2, 3:  # In the middle of the frame's own part of the green.
                self.assertEqual(after[frame], (frame, 3, -45), start)
            self.assertIsNone(after[4])
            before = [at[0] for frame, at in seen if frame is None and at]
            self.assertEqual(before, [before[-1] - n for n in range(len(before))][::-1], start)
        e = Event()
        e.call('TestTimer', 1), e.think(count=5)
        self.assertEqual(e.timer(), None if e.info(HITS_IN) > 45 else e.timer())
        while e.info(HITS_IN) > 45:
            self.assertIsNone(e.timer())
            e.think()
        self.assertEqual(e.timer()[0], -45)
        e.call('TestPause', 1)
        self.assertIsNotNone(e.timer())

    def test_game_speed(self):
        e = Event()
        self.assertEqual([e.call('TestSpeed', i) for i in range(5)], [1000, 833, 667, 500, 250])
        self.assertEqual((e.call('TestSpeed', 4), e.call('TestSpeedCarried')), (250, 4))
        self.assertEqual(Event().call('TestSpeed', 0), 1000)

    def test_it_sets_up_where_the_jab_reaches_on_both_sides(self):
        spots = lambda e, cpu, you: [e.call('TestSpot', cpu, you, way, 0) for way in range(4)]  # noqa: E731
        for hmn, cpu in (FOX, FOX), (FOX, MARIO), (PUFF, MARTH), (DK, FALCON), (GANON, DK):
            e = Event(hmn, cpu)
            ways = [way for way, apart in enumerate(spots(e, cpu, hmn)) if apart]
            seen = set()
            for roll in range(len(ways)):
                for press, side in (DLEFT, -1), (DRIGHT, 1):
                    e.call('TestRandom', roll)
                    e.think(press)
                    way = e.info(WAY)
                    seen.add(way)
                    x = [e.get(who, POS) for who in (e.you, e.cpu)]
                    self.assertAlmostEqual((x[0] - x[1]) * side, spots(e, cpu, hmn)[way] / 2, places=3)
                    self.assertAlmostEqual(x[0], -x[1], places=3)
                    self.assertEqual(e.get(e.cpu, FACING), side)
                    self.assertEqual(e.get(e.you, FACING), -side if way & 1 else side)
                    self.assertEqual(e.get(e.you, STATE, 'I'), j.BOUND_U if way >= 2 else j.BOUND_D)
                    self.assertEqual(e.get(e.cpu, STATE, 'I'), WAIT)
            self.assertEqual(seen, set(ways), (hmn, cpu))
        for press, side in (DLEFT, -1), (DRIGHT, 1):
            e = Event(FALCO, FOX, THUNDERS)
            e.think(press)
            x = [e.get(who, POS) for who in (e.you, e.cpu)]
            self.assertAlmostEqual((x[0] - x[1]) * side, e.constant(APART), places=3)
            self.assertAlmostEqual(x[1], -side * e.constant(BACK), places=3)
            self.assertEqual((e.get(e.you, FACING), e.get(e.cpu, FACING), e.get(e.you, STATE, 'I')), (-side, side, WAIT))

    def test_the_combo_stays_on_the_smallest_stage(self):
        e = Event(FOX, FOX, THUNDERS)
        with ProcessPoolExecutor(2) as pool:
            for _, (alone, _, _) in zip(combo.KINDS, pool.map(combo.measure, combo.KINDS)):
                self.assertLess(max(x for x, _ in alone.values()) - e.constant(BACK), 39)  # Yoshi's Story is level that far.
        for name in combo.KINDS:
            farthest = max(x for x, _ in combo.Shined(name).shined(combo.AWAY, frames=60))
            self.assertLess(farthest + e.constant(APART) - e.constant(BACK), 39, name)

    def test_the_table_is_what_the_script_makes(self):
        self.assertEqual(j.HEADER.read_text(encoding='utf-8'), j.event_header()[0])

    def test_only_a_cpu_that_reaches_you_is_offered(self):
        offered = lambda e: [kind for kind in (e.call('TestOffered', i) for i in range(26)) if kind >= 0]  # noqa: E731
        kinds = {v: k for k, v in CKIND.items()}
        for hmn in FOX, FALCO, PUFF, ZELDA, GANON:
            e = Event(hmn, FOX)
            for cpu, ckind in CKIND.items():
                reaches = any(e.call('TestSpot', cpu, hmn, way, 0) for way in range(4))
                self.assertEqual(ckind in offered(e), reaches or cpu == FOX, (hmn, cpu))
            self.assertNotIn(CKIND[ZELDA], offered(e))
            self.assertNotIn(CKIND[GANON], offered(e))
        e = Event(FOX, FALCON)  # Picked on the character select, where it can't tell.
        self.assertIn(CKIND[FALCON], offered(e))
        self.assertEqual(kinds[offered(e)[0]], FOX)
        self.assertEqual((e.info(PHASE), e.lines()[1]), (CANT, 'This jab goes over you. Pick another CPU.'))
        e.think(count=300)
        self.assertEqual((e.info(PHASE), e.buttons()[0]), (CANT, 0))

    def test_a_cpu_without_the_jab_for_it_is_changed(self):
        for cpu, want, costume in (ZELDA, CKIND[SHEIK], 3), (GANON, CKIND[FOX], 0):
            e = Event(FOX, cpu)
            self.assertEqual([e.call('TestRestart', i) for i in range(4)], [1, -1, want, costume])
            e.think(count=3)
            self.assertEqual(e.call('TestRestart', 0), 1)

    def test_the_combo_is_only_for_fox_on_fox_and_falco_but_stays_saved(self):
        for hmn, cpu, can in (FOX, FOX, 1), (FALCO, FOX, 1), (MARTH, FOX, 0), (FOX, FALCO, 0), (FALCO, MARIO, 0):
            e = Event(hmn, cpu, THUNDERS)
            self.assertEqual((e.info(COMBO), e.info(START_ROW), e.info(SAVED), e.info(WRITES)), (can, 1 if can else 10, THUNDERS, 0), (hmn, cpu))
        e = Event(FOX, FOX)
        placed = e.info(PLACED)
        e.call('TestStartRow', THUNDERS), e.think()
        self.assertEqual((e.info(COMBO), e.info(SAVED), e.info(PLACED), e.info(PERCENT)), (1, THUNDERS, placed + 1, 30))
        e.call('TestStartRow', LYING), e.think()
        self.assertEqual((e.info(COMBO), e.info(SAVED), e.info(PERCENT)), (0, LYING, 35))

    def test_the_percent_to_start_with(self):
        for hmn, cpu, want in (FOX, PIKACHU, 0), (PUFF, FOX, 0), (FOX, MARTH, 42), (FALCO, FOX, 6), (FOX, PUFF, 111):
            self.assertEqual(Event(hmn, cpu).info(PERCENT), want, (hmn, cpu))
        e = Event(FOX, FOX)
        e.think(DDOWN)
        self.assertEqual((e.info(PERCENT), e.info(YOUR_HELD) & 0xF), (34, DDOWN))  # Or it'd taunt next frame.
        e.think(DUP)
        for press, want in (DUP, 36), (DDOWN, 35), (DDOWN, 34):
            e.think(press)
            self.assertEqual((e.info(PERCENT), e.get(e.you, PERCENT_AT)), (want, want))
        for _ in range(40):
            e.think(repeat=DDOWN)
        self.assertEqual(e.info(PERCENT), 0)

    def test_a_tech_a_miss_and_a_hit_in_the_air(self):
        e = Event(FOX, FOX, THUNDERS)
        def to(phase, cpu_state=WAIT):  # noqa: E306
            e.put(e.cpu, STATE, cpu_state, 'I')
            for _ in range(400):
                if e.info(PHASE) == phase:
                    return
                e.think()
            raise AssertionError('never')
        to(COMBOING)
        self.assertEqual(e.buttons(), (sim.B, 0, -127))
        e.put(e.you, STATE, 199, 'I'), e.think()
        self.assertEqual((e.info(END), e.osd()[0]), (TECHED, 'Teched'))
        to(WAITING), to(COMBOING), to(JABBING)
        e.put(e.you, STATE, 88, 'I'), e.put(e.you, PERCENT_AT, 39.), e.think()
        self.assertEqual((e.info(END), e.osd()[:2]), (IN_AIR, ('Hit in Air', 'Not a Reset')))
        to(WAITING), to(COMBOING), to(JABBING)
        e.put(e.you, STATE, j.WAIT_U, 'I'), e.think(count=30)
        self.assertEqual((e.info(END), e.osd()[0]), (MISSED, 'Jab Missed'))

    def test_the_rest_of_the_event(self):
        e = Event(POPO, POPO)
        for who in 0, 1:
            e.call('TestFollower', who)
        e.call('TestStale'), e.think()
        self.assertEqual((e.info(YOUR_NANA_OUT), e.info(CPU_NANA_OUT), e.info(STALE)), (1, 1, 0))
        now = e.info(NOW)
        e.call('TestPause', 1), e.think(count=5)
        self.assertEqual((e.info(NOW), e.info(HIDDEN), e.panel()), (now, 1, None))
        e.call('TestPause', 0), e.think()
        self.assertEqual((e.info(NOW), e.info(HIDDEN)), (now + 1, 0))
        e.call('TestExit')
        self.assertEqual((e.info(ENDED), e.info(CARD)), (13, 1))

    def test_the_menu_text_fits(self):
        e = Event()
        for option in range(10):
            for line in range(4):
                at = e.call('TestDescription', option, line)
                if at:
                    self.assertLessEqual(len(e.text(at)), 54, e.text(at))


if __name__ == '__main__':
    unittest.main()
