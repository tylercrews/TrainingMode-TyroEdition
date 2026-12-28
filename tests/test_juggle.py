"""Juggle Training: how the CPU comes down, what counts as a hit, and when a juggle's over.

python tests/test_juggle.py -v
Builds tests/juggle_probe.c, which includes the production src/juggle.c, and runs it as PowerPC code. The CPU is the
game's own fighter over the game's own stage (scripts/jab_resets.py's), falling, jumping, attacking, dodging and landing
from the buttons the event presses, with the event thinking where it does in a frame. A hit is the game's launch, with
its hitlag, DI and hitstun. You only stand there. It needs melee.iso at the repo root, build/Start.dol, and unicorn in
build/test-deps.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import functools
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
import crouch_cancel as cc  # noqa: E402
import crouch_cancel_spacing as spacing  # noqa: E402
import edge_cancel_landings as landings  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
import test_crouchcancel as crouch  # noqa: E402
import thunders_combo as combo  # noqa: E402

ELF = ROOT / 'build/juggle-probe.elf'
(PHASE, HITS, END, END_HITS, DID, DID_AERIAL, JUMPED, FASTED, ATTEMPTS, ALL_HITS, BEST, KOS, MADE, OPTION, AERIAL, WHEN, FAST, DRIFT,
 DODGE, STARTED, WRITES, ENDED, HIDDEN, CPU_NANA_OUT, YOUR_NANA_OUT, STALE, CARD, DI_X, DI_Y, PLACED, TIMER, TO, CLOCK) = range(33)
JUGGLE, DONE = 1, 2
KO, DOWN, BELOW, ON_LEDGE = 1, 2, 3, 4
NOTHING, ATTACK, DODGED, JUMP = range(4)
NOW, PARTWAY, REACH = range(3)
(PERCENT_MIN, PERCENT_MAX, DISTANCE, AERIALS, DO_NOTHING, AIR_DODGE, DOUBLE_JUMP, FALL, DI) = SETTINGS = range(9)
DEFAULTS = {PERCENT_MIN: 0, PERCENT_MAX: 60, DISTANCE: 0, AERIALS: 1, DO_NOTHING: 1, AIR_DODGE: 1, DOUBLE_JUMP: 1, FALL: 0, DI: 0}
ONLY = {AERIALS: 0, DO_NOTHING: 0, AIR_DODGE: 0, DOUBLE_JUMP: 0}  # Then turn one back on.
RANDOM, NEAR, FAR = range(3)
MIX, ALWAYS, NEVER = range(3)
DI_RANDOM, DI_NONE, DI_TOWARD, DI_AWAY = range(4)
FALLING, SLEEP, GUARD, LEDGE, WAIT, AIR_DODGING, TUMBLE, TECH = 29, 11, 178, 252, 14, 236, 38, 199
# In the event's order: neutral, forward, down, back and up air.
STATES = 65, 66, 69, 67, 68
KIND, STATE, FACING, POS, AIR, FREEZE, PERCENT, INSTANCE, HITLAG, USED = 0x4, 0x10, 0x2C, 0xB0, 0xE0, 0x2219, 0x1830, 0x18EC, 0x195C, 0x1968
DEAD = 0x221F
SHIELD_CHECK, TECH_CHECKS = 0x80091A4C, (0x80098634, 0x800988E4)
# What the event reads of the CPU, and what it can change before the game goes on with the frame.
READS = (0x10, 0x20), (0x74, 0x70), (0x110, 0x184), (0x620, 0x80), (0x894, 0x10), (0x18AC, 0x50), (0x1968, 4), (0x2200, 0x40), (0x2340, 0x20)
WRITES_BACK = (0x620, 0x80), (game.CPU, 12)
# (Its floors in the probe as (left, right, y, platform), the top blast zone.)
STAGES = {'Final Destination': ([(-85.57, 85.57, 0, 0)], 188),
          'Battlefield': ([(-68.4, 68.4, 0, 0), (-57.6, -20, 27.2, 1), (20, 57.6, 27.2, 1), (-18.8, 18.8, 54.4, 1)], 200)}
FOX, POPO, GAW = 1, 10, 24
UPPERCUT = cc.Hit(12, 90, 100, 30, 0)  # Straight up.
SHORT = cc.Hit(6, 90, 0, 60, 0)


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin',
                    '-msdata=none', '-mcpu=750', '-nostdlib', '-Wl,-Ttext=0x80600000,-e,TestStart,--unresolved-symbols=ignore-all',
                    'tests/juggle_probe.c', '-o', str(ELF)], cwd=ROOT, check=True)


class Event(crouch.Probe):
    elf = ELF

    def __init__(self, cpu=FOX, stage='Final Destination', seed=1, hmn=FOX, **_):
        super().__init__()
        self.kinds, self.stage, self.seed = (hmn, cpu), stage, seed

    def begin(self, settings=None):
        for key, value in {**DEFAULTS, **(settings or {})}.items():
            self.call('TestSet', key, value)
        floors, top = STAGES[self.stage]
        for i, (left, right, y, platform) in enumerate(floors):
            self.call('TestFloor', i, round(left * 100), round(right * 100), round(y * 100), platform)
        hmn, cpu = self.kinds
        self.call('TestStart', hmn, 2, cpu, 2, top, self.seed)
        self.you, self.cpu = (self.call('TestFighter', i) & 0xFFFFFFFF for i in range(2))
        self.think()
        return self

    def info(self, key):
        return self.call('TestInfo', key)

    def put(self, who, offset, value, form='f'):
        self.m.cpu.mem_write(who + offset, struct.pack('>' + form, value))

    def get(self, who, offset, form='f'):
        return self.read(who + offset, form)[0]

    def think(self, count=1):
        for _ in range(count):
            self.call('TestThink')

    def lines(self):
        """The two OSDs, each its value and then its note after a comma. An empty one is ''."""
        shown = [[self.text(self.call('TestText', 1 + i, line)) for line in (1, 2)] for i in range(2)]
        return ['' if value == '-' else f'{value}, {note}' if note else value for value, note in shown]

    def color(self):
        return self.call('TestColor', 1, 1) & 0xFFFFFFFF

    def panel(self):
        if not self.call('TestDrawPanel'):
            return None
        return {self.text(self.call('TestPanel', row, 0)): self.text(self.call('TestPanel', row, 1)) for row in range(5)}

    def buttons(self):
        """(held, stick x and y, C-stick x and y)"""
        return self.read(self.cpu + game.CPU, 'I4b')


class Dropped(Exception):
    """The event put in the next one in the middle of the frame."""


class Faller(combo.Shined):
    """The CPU: the game's own fighter in the air over a stage, which can tech and shield."""
    allowed = [*combo.Shined.allowed, TECH_CHECKS, (0x8008A494, 0x8008AE30)]  # And ftCo_Wait.
    match = None

    def __init__(self, name, stage):
        landings.Lander.__init__(self, name, stage)
        spacing.open_iso(str(ROOT / 'melee.iso'))
        self.uc.mem_write(sim.COMMON + 0x240, struct.pack('>f', -1))  # Never the random spinning tumble.
        self.weight, = struct.unpack_from('>f', self.attributes, 0x88)
        self.freeze = 0

    def call(self, address, *args, **more):
        if address:  # The game skips a callback that's 0.
            return super().call(address, *args, **more)

    def block(self, uc, address, size, extra):
        if address == SHIELD_CHECK:
            held = self.get(0x65C, '>I') & 0x60
            if held:
                self.enter(GUARD, 0, 0, 1)
            uc.reg_write(sim.UC_PPC_REG_0 + 3, int(bool(held)))
        elif address == game.CLIFF_CATCH:
            self.enter(LEDGE, 0, 0, 1)
            uc.reg_write(sim.UC_PPC_REG_0 + 3, 1)
        else:
            return super().block(uc, address, size, extra)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    def drop(self, x, y, facing):
        self.freeze, self.fell = 0, False
        self.start(FALLING, x, y, 0, 0, facing)
        self.put(USED, 1, '>B')
        self.uc.mem_write(sim.FIGHTER + j.STICK_TIMERS, b'\xFE' * 9)
        self.uc.mem_write(sim.FIGHTER + j.PRESS_TIMERS, b'\xFF' * 4)

    def think(self, rows):
        self.match.think()

    def launched(self, hit, percent, toward=1.):
        """A hit, at the end of a frame."""
        self.fell, s = False, j.struck_by
        for offset, value, form in ((s.PERCENT, percent + hit.damage, '>f'), (s.TAKEN, float(hit.damage), '>f'), (s.ANGLE, hit.angle, '>I'),
                                    (s.REGION, 1, '>I'), (s.KNOCKBACK, cc.knockback(spacing.COMMON, hit, percent, self.weight), '>f'),
                                    (s.TOWARD, toward, '>f'), (s.ELEMENT, 0, '>I')):
            self.put(offset, value, form)
        self.uc.reg_write(sim.UC_PPC_REG_FPR0 + 1, 0)
        self.call(self.HIT, sim.GOBJ, 0xFFFFFFFF)
        self.freeze = cc.hitlag(spacing.COMMON, hit.damage, 0, False)
        self.frozen(True)
        self.put(HITLAG, self.freeze)


@functools.lru_cache(2)
def faller(name, stage):
    """Loading one takes longer than a few juggles."""
    return Faller(name, stage)


class Match:
    """The event with the CPU, a frame at a time."""

    def __init__(self, name='Fox', stage='Final Destination', settings=None, seed=1):
        self.cpu = faller(name, stage)
        self.event = Event(self.cpu.kind, stage, seed).begin(settings)
        self.cpu.match, self.instance, self.now = self, 0, 0
        self.put_in()

    def put_in(self):
        e = self.event
        self.cpu.drop(e.get(e.cpu, POS), e.get(e.cpu, POS + 4), e.get(e.cpu, FACING))
        self.percent, self.placed, self.pressed = e.get(e.cpu, PERCENT), e.info(PLACED), []
        self.cpu.put(PERCENT, self.percent)
        self.cpu.put(INSTANCE, self.instance, '>H')
        self.attempts, self.log = e.info(ATTEMPTS), []

    def think(self):
        e, c = self.event, self.cpu
        for offset, size in READS:
            e.m.cpu.mem_write(e.cpu + offset, bytes(c.uc.mem_read(sim.FIGHTER + offset, size)))
        e.put(e.cpu, PERCENT, self.percent)
        e.put(e.cpu, HITLAG, float(c.freeze))
        phase, timer = e.info(PHASE), e.info(TIMER)
        e.think()
        if phase == DONE and timer <= 1:
            raise Dropped
        for offset, size in WRITES_BACK:
            c.uc.mem_write(sim.FIGHTER + offset, bytes(e.m.cpu.mem_read(e.cpu + offset, size)))
        self.pressed = e.buttons()

    def step(self):
        """A frame. False if the next one fell in."""
        try:
            self.cpu.next()
        except Dropped:
            self.put_in()
            return False
        self.now += 1
        c = self.cpu
        self.log.append((c.state, c.x, c.y, c.frame, self.pressed, c.freeze, bool(c.get(AIR, '>I'))))
        return True

    def hit(self, hit=UPPERCUT, toward=1., new=True):
        self.instance += new
        self.cpu.launched(hit, self.percent, toward)
        self.cpu.put(INSTANCE, self.instance, '>H')
        self.percent += hit.damage

    def play(self, most=1500, hits=(), hit=UPPERCUT, height=20, toward=1.):
        """Until it's over, hitting it `hits` times as it comes down to this height. How it ended."""
        e, left = self.event, hits
        while e.info(PHASE) == JUGGLE:
            self.step()
            falling = self.cpu.get(game.VEL + 4) < 0
            if left and falling and not self.cpu.freeze and self.cpu.y < height and self.cpu.get(AIR, '>I'):
                self.hit(hit, toward)
                left -= 1
            most -= 1
            assert most, (self.log[-3:], e.info(OPTION))
        return e.info(END)

    def next(self):
        while self.step():
            pass


AERIAL_NAMES = 'Neutral Air', 'Forward Air', 'Down Air', 'Back Air', 'Up Air'
AERIAL_STATES = {state: i for i, state in enumerate(STATES)}
GAW_STATES = {347: 0, 348: 3, 349: 4}  # His own neutral, back and up airs.


def descents(job):
    """Everyone coming down with nobody hitting them: (how each one ended, the farthest out, how high each aerial timed to
    reach you was on its first hitbox)."""
    name, stage = job
    match = Match(name, stage, seed=7)
    e, ends, far, heights = match.event, Counter(), 0, []
    for _ in range(6):
        ends[match.play()] += 1
        far = max(far, *(abs(row[1]) for row in match.log))
        match.next()
    match = Match(name, stage, {**ONLY, AERIALS: 1}, seed=3)
    e = match.event
    for _ in range(6):
        timed = None
        while e.info(PHASE) == JUGGLE:
            match.step()
            if e.info(WHEN) == REACH and e.info(STARTED) and timed is None:
                timed = e.call('TestFirst', match.cpu.kind, e.info(AERIAL)), len(match.log)
        if timed:
            out = [row[2] for row in match.log[timed[1] - 2:] if (row[0] in STATES or row[0] in GAW_STATES) and row[3] >= timed[0] - 1]
            heights.append(out[0] if out else None)
        match.next()
    return name, stage, ends, far, heights


def options(name):
    """What each choice on its own does: {setting: [(the line, the states it went through)]}."""
    out = {}
    for setting in (None, AERIALS, DO_NOTHING, AIR_DODGE, DOUBLE_JUMP):
        match = Match(name, settings={**ONLY, **({setting: 1} if setting is not None else {}), FALL: NEVER}, seed=11)
        out[setting] = []
        for _ in range(12):
            match.play()
            out[setting].append((match.event.lines()[1], [row[0] for row in match.log]))
            match.next()
    return name, out


class JuggleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()
        cls.pool = ProcessPoolExecutor(max(2, min(16, (os.cpu_count() or 4) // 2)))
        cls.addClassCleanup(cls.pool.shutdown)
        # The two long ones, while the rest run here.
        cls.descents = [cls.pool.submit(descents, (name, stage)) for name in game.CPUS for stage in STAGES]
        cls.options = [cls.pool.submit(options, name) for name in ('Fox', 'Marth', 'Mr. Game & Watch', 'Jigglypuff', 'Peach', 'Yoshi')]

    # How it comes down.
    def test_z_everyone_gets_down_over_the_stage_with_their_aerials_out_in_time(self):
        timed, landed = Counter(), 0
        for name, stage, ends, far, heights in (job.result() for job in self.descents):
            where = name, stage, far, heights
            self.assertEqual(ends, {DOWN: 6}, where)
            self.assertLess(far, STAGES[stage][0][0][1], where)
            timed[stage] += len(heights)
            landed += heights.count(None)  # Only by drifting onto a platform as it starts.
            if stage == 'Final Destination':
                self.assertNotIn(None, heights, where)
                self.assertTrue(all(5 < height < 90 for height in heights), where)
        self.assertGreater(min(timed.values()), 30)
        self.assertLess(landed, timed['Battlefield'] * .04)

    def test_y_each_option_is_what_comes_out(self):
        for name, out in (job.result() for job in self.options):
            aerials = {**AERIAL_STATES, **(GAW_STATES if name == 'Mr. Game & Watch' else {})}
            special = {341, 342, 343, 344, 345} if name == 'Jigglypuff' else set()  # Her jumps.
            seen = set()
            for line, states in out[AERIALS]:
                did = [aerials[state] for state in dict.fromkeys(states) if state in aerials]
                self.assertTrue(did, (name, line))
                self.assertEqual(line, AERIAL_NAMES[did[-1]], (name, states))
                seen.update(did)
                self.assertNotIn(AIR_DODGING, states)
            self.assertGreaterEqual(len(seen), 4, name)
            for setting in (None, DO_NOTHING):
                for line, states in out[setting]:
                    self.assertEqual((line, set(states) & {*aerials, AIR_DODGING, 27, 28, *special}), ('Nothing', set()), name)
            for line, states in out[AIR_DODGE]:
                self.assertEqual((line, AIR_DODGING in states), ('Air Dodge', True), name)
            jumped = Counter(line for line, _ in out[DOUBLE_JUMP])
            self.assertEqual(set(jumped), {'Double Jump', 'Nothing'}, name)
            for line, states in out[DOUBLE_JUMP]:
                self.assertEqual(line == 'Double Jump', bool(set(states) & {27, 28, *special}), (name, states))

    def test_the_fast_fall_setting(self):
        for fall in MIX, ALWAYS, NEVER:
            match = Match(settings={**ONLY, DO_NOTHING: 1, FALL: fall}, seed=2)
            took = []
            for _ in range(16):
                match.play()
                took.append(len(match.log))
                self.assertIn(match.event.lines()[1], ('Fast Fall', 'Nothing'))
                match.next()
            lengths = set(took)
            if fall == MIX:
                self.assertGreater(len(lengths), 4)  # Right away, partway and never.
            else:
                self.assertLessEqual(max(took) - min(took), 1, took)
                self.assertEqual(max(took) < 50, fall == ALWAYS, took)

    def test_it_wiggles_out_of_tumble_to_air_dodge_and_attacks_out_of_it(self):
        for only, state in ((AIR_DODGE, {AIR_DODGING}), (AERIALS, set(STATES))):
            match = Match(settings={**ONLY, only: 1, FALL: NEVER, PERCENT_MIN: 90, PERCENT_MAX: 90, DI: DI_NONE}, seed=4)
            for _ in range(6):
                match.play(hits=1)
                states = [row[0] for row in match.log]
                launch = max(n for n, s in enumerate(states) if 87 <= s <= 91)
                after = list(dict.fromkeys(states[launch + 1:]))
                self.assertTrue(state & set(after), after)
                if only == AIR_DODGE:
                    self.assertIn(FALLING, after[:after.index(AIR_DODGING)], after)
                match.next()

    def test_it_only_jumps_with_a_jump_left(self):
        match = Match(settings={**ONLY, DOUBLE_JUMP: 1}, seed=1)
        for _ in range(4):
            match.play(hits=3)
            jumps = sum(a[0] not in (27, 28) and b[0] in (27, 28) for a, b in zip(match.log, match.log[1:]))
            self.assertLessEqual(jumps, 1)
            match.next()

    # Hits.
    def test_the_di_setting(self):
        went = {}
        for di in DI_NONE, DI_TOWARD, DI_AWAY:
            match = Match(settings={**ONLY, DO_NOTHING: 1, DISTANCE: FAR, DI: di, FALL: NEVER, PERCENT_MIN: 60}, seed=6)
            went[di] = []
            for _ in range(4):
                match.play(hits=1)
                n = next(i for i, row in enumerate(match.log) if row[5])
                side = 1 if match.log[n][1] > 0 else -1
                sticks = {row[4][1:3] for row in match.log[n:n + match.log[n][5] - 1]}
                self.assertEqual(sticks, {{DI_NONE: (0, 0), DI_TOWARD: (-127 * side, 0), DI_AWAY: (127 * side, 0)}[di]})
                went[di].append((match.log[n + 25][1] - match.log[n][1]) * side)
                match.next()
        self.assertLess(max(went[DI_TOWARD]), min(went[DI_NONE]))
        self.assertGreater(min(went[DI_AWAY]), max(went[DI_NONE]))
        match, ways = Match(settings={**ONLY, DI: DI_RANDOM}, seed=9), set()
        for _ in range(12):
            match.play(hits=2)
            ways.add((match.event.info(DI_X), match.event.info(DI_Y)))
            match.next()
        self.assertGreater(len(ways), 5)

    def test_a_move_that_hits_more_than_once_is_one_hit(self):
        match = Match(settings={**ONLY, DO_NOTHING: 1, DI: DI_NONE, FALL: NEVER, PERCENT_MAX: 0})
        e = match.event
        def step(count):  # noqa: E306
            for _ in range(count):
                match.step()
        step(10)
        match.hit(SHORT), step(8), match.hit(SHORT, new=False), step(8), match.hit(SHORT, new=False), step(2)
        self.assertEqual(e.info(HITS), 1)
        match.hit(SHORT), step(2)  # Another move.
        self.assertEqual(e.info(HITS), 2)
        step(35)
        match.hit(SHORT, new=False), step(2)  # The same laser later, say.
        self.assertEqual(e.info(HITS), 3)
        step(20)
        match.percent += 1  # Damage from being off the screen isn't a hit.
        step(3)
        self.assertEqual((e.info(HITS), e.panel()['Damage']), (3, '31%'))

    def test_a_grab_and_throw_is_one_hit_when_it_lets_go(self):
        e = Event().begin()
        e.put(e.cpu, STATE, 223, 'I'), e.put(e.cpu, PERCENT, 80.), e.think(3)
        self.assertEqual((e.info(HITS), e.buttons()), (0, (0, 0, 0, 0, 0)))
        e.put(e.cpu, STATE, 239, 'I'), e.put(e.cpu, PERCENT, 84.), e.think(3)
        self.assertEqual(e.info(HITS), 0)
        e.put(e.cpu, STATE, 90, 'I'), e.put(e.cpu, PERCENT, 88.), e.put(e.cpu, HITLAG, 4.), e.think(3)
        self.assertEqual(e.info(HITS), 1)

    # The end.
    def test_its_landing_lag_can_still_be_hit(self):
        match = Match('Ganondorf', settings={**ONLY, AERIALS: 1, FALL: NEVER, DI: DI_NONE}, seed=2)
        e, hit_lag = match.event, 0
        for _ in range(8):
            while e.info(PHASE) == JUGGLE and not 70 <= match.cpu.state <= 74:
                match.step()
            if e.info(PHASE) == JUGGLE:
                for _ in range(5):
                    match.step()
                self.assertEqual(e.info(PHASE), JUGGLE)
                match.hit(), match.step()
                self.assertEqual(e.info(HITS), 1)
                hit_lag += 1
            match.play()
            self.assertEqual((e.info(END), match.cpu.state), (DOWN, GUARD))
            match.next()
        self.assertGreater(hit_lag, 3)

    def test_it_techs_and_then_its_down(self):
        match = Match(settings={**ONLY, DO_NOTHING: 1, DI: DI_NONE, PERCENT_MIN: 120, PERCENT_MAX: 120})
        while match.cpu.y > 12:
            match.step()
        match.hit(cc.Hit(12, 270, 100, 60, 0))
        match.play()
        states = [row[0] for row in match.log]
        self.assertIn(TECH, states)
        self.assertEqual((match.event.info(END), states[-1]), (DOWN, GUARD))

    def test_how_it_can_end(self):
        for state, x, y, dead, end, line in (
                (0, 0, 0, 0, KO, '0 Hits, KO'), (FALLING, 0, 200, 1, KO, '0 Hits, KO'), (LEDGE, 87, -8, 0, ON_LEDGE, '0 Hits, Got the Ledge'),
                (FALLING, 95, -6, 0, BELOW, '0 Hits, Below Stage'), (FALLING, -95, -6, 0, BELOW, '0 Hits, Below Stage'),
                (FALLING, 95, -4, 0, 0, ''), (FALLING, 60, -6, 0, 0, ''),  # Its feet dip under the floor as it lands.
                (88, 95, -4, 0, 0, '')):
            e = Event().begin({**ONLY, DO_NOTHING: 1, FALL: NEVER})
            e.put(e.cpu, STATE, state, 'I'), e.put(e.cpu, POS, float(x)), e.put(e.cpu, POS + 4, float(y))
            e.call('TestDead', 1, dead), e.think()
            self.assertEqual((e.info(END), e.lines()[0]), (end, line), (state, x, y))
            self.assertEqual(e.info(PHASE), DONE if end else JUGGLE)
        e = Event().begin()
        for state in (184, 192):  # Lying there after a missed tech.
            e = Event().begin()
            e.put(e.cpu, STATE, state, 'I'), e.put(e.cpu, AIR, 0, 'I'), e.think()
            self.assertEqual(e.info(END), DOWN)

    def test_the_counts_and_what_it_says(self):
        e = Event().begin({PERCENT_MIN: 50, PERCENT_MAX: 50})
        self.assertEqual(e.lines(), ['', ''])
        self.assertEqual(e.panel(), {'Hits': '0', 'Damage': '0%', 'Hits/Attempt': '-', 'Best': '0', 'KOs': '0/0'})
        def hits(count):  # noqa: E306
            for i in range(count):
                e.put(e.cpu, STATE, 88, 'I'), e.put(e.cpu, AIR, 1, 'I'), e.put(e.cpu, POS + 4, 40.)
                e.put(e.cpu, INSTANCE, e.get(e.cpu, INSTANCE, 'H') + 1, 'H')
                e.put(e.cpu, PERCENT, e.get(e.cpu, PERCENT) + 10), e.put(e.cpu, HITLAG, 4.), e.think()
                e.put(e.cpu, HITLAG, 0.), e.think()
        def over(dead=0):  # noqa: E306
            e.put(e.cpu, STATE, 0 if dead else GUARD, 'I'), e.put(e.cpu, AIR, 0, 'I'), e.think()
        hits(3)
        self.assertEqual(e.panel(), {'Hits': '3', 'Damage': '30%', 'Hits/Attempt': '-', 'Best': '3', 'KOs': '0/0'})
        over(dead=1)
        self.assertEqual((e.lines(), e.color()), (['3 Hits, KO', ''], 0x8DFF6EFF))
        self.assertEqual(e.panel(), {'Hits': '3', 'Damage': '30%', 'Hits/Attempt': '3.0', 'Best': '3', 'KOs': '1/1'})
        e.think(59)
        self.assertEqual(e.info(PHASE), DONE)
        e.think()
        self.assertEqual((e.info(PHASE), e.get(e.cpu, PERCENT), e.lines()[0]), (JUGGLE, 50, '3 Hits, KO'))  # It stays up,
        hits(1)
        self.assertEqual(e.lines(), ['', ''])  # until you hit the next one.
        over()
        self.assertEqual((e.lines()[0], e.color()), ('1 Hit, Landed', 0xFFF000FF))
        self.assertEqual(e.panel()['Hits/Attempt'], '2.0')
        e.think(60), over()
        self.assertEqual(e.panel(), {'Hits': '0', 'Damage': '0%', 'Hits/Attempt': '1.3', 'Best': '3', 'KOs': '1/3'})
        e.call('TestResetStats')
        self.assertEqual((e.panel()['KOs'], e.panel()['Best'], e.info(CLOCK)), ('0/0', '0', 0))

    # Where it starts.
    def test_the_percent_and_the_distance_it_starts_with(self):
        for distance, least, most in (NEAR, 0, 15), (FAR, 40, 65), (RANDOM, 0, 65):
            e = Event().begin({PERCENT_MIN: 20, PERCENT_MAX: 25, DISTANCE: distance})
            percents, spots = set(), []
            for _ in range(60):
                percents.add(e.get(e.cpu, PERCENT))
                spots.append(e.get(e.cpu, POS))
                self.assertAlmostEqual(e.get(e.cpu, POS + 4), 188 * .6, delta=.01)
                self.assertEqual((e.get(e.cpu, STATE, 'I'), e.get(e.cpu, AIR, 'I'), e.get(e.cpu, USED, 'B')), (FALLING, 1, 1))
                self.assertEqual(e.get(e.cpu, FACING), -1 if spots[-1] > 0 else 1)
                e.put(e.cpu, STATE, 0, 'I'), e.think(61)
            self.assertEqual(percents, set(range(20, 26)))
            self.assertTrue(all(least <= abs(x) <= most for x in spots), spots)
            self.assertGreater(max(map(abs, spots)) - min(map(abs, spots)), 10)
            self.assertTrue(min(spots) < 0 < max(spots))
        e = Event().begin({DISTANCE: FAR})
        for x in 80, -80:  # By the edge, it's always on your other side.
            e.put(e.you, POS, float(x))
            for _ in range(10):
                e.put(e.cpu, STATE, 0, 'I'), e.think(61)
                self.assertTrue(38 <= abs(x - e.get(e.cpu, POS)) <= 68 and abs(e.get(e.cpu, POS)) < 78, e.get(e.cpu, POS))

    def test_min_and_max_push_each_other_and_every_row_is_saved(self):
        rows = {PERCENT_MIN: 1, PERCENT_MAX: 2, DISTANCE: 3, AERIALS: 4, DO_NOTHING: 5, AIR_DODGE: 6, DOUBLE_JUMP: 7, FALL: 8, DI: 9}
        settings = {PERCENT_MIN: 30, PERCENT_MAX: 40, DISTANCE: 2, AERIALS: 0, DO_NOTHING: 1, AIR_DODGE: 0, DOUBLE_JUMP: 0, FALL: 2, DI: 3}
        e = Event().begin(settings)
        self.assertEqual({key: e.call('TestRowValue', row) for key, row in rows.items()}, settings)
        self.assertEqual(e.info(WRITES), 0)
        saved = lambda: [e.call('TestSaved', key) for key in (PERCENT_MIN, PERCENT_MAX)]  # noqa: E731
        e.call('TestRow', 1, 55)
        self.assertEqual((e.call('TestRowValue', 2), saved()), (55, [55, 55]))
        e.call('TestRow', 2, 12)
        self.assertEqual((e.call('TestRowValue', 1), saved()), (12, [12, 12]))
        for key, value in {DISTANCE: 1, AERIALS: 1, DO_NOTHING: 0, AIR_DODGE: 1, DOUBLE_JUMP: 1, FALL: 1, DI: 2}.items():
            e.call('TestRow', rows[key], value)
            self.assertEqual(e.call('TestSaved', key), value)

    def test_the_rest_of_the_event(self):
        e = Event(cpu=POPO, hmn=POPO).begin()
        e.call('TestFollower', 0), e.call('TestFollower', 1), e.call('TestStale'), e.think()
        self.assertEqual((e.info(CPU_NANA_OUT), e.info(YOUR_NANA_OUT), e.info(STALE)), (1, 0, 0))
        e.put(e.cpu, STATE, 0, 'I'), e.think()
        timer = e.info(TIMER)
        e.call('TestPause', 1), e.think(5)
        self.assertEqual((e.info(TIMER), e.info(HIDDEN), e.panel()), (timer, 1, None))
        e.call('TestPause', 0), e.think()
        self.assertEqual((e.info(TIMER), e.info(HIDDEN)), (timer - 1, 0))
        e = Event().begin()
        e.put(e.you, POS, 200.), e.call('TestDead', 0, 1), e.think()  # You died: both of you start over, and it doesn't count.
        self.assertEqual((e.get(e.you, POS), e.get(e.you, STATE, 'I'), e.info(ATTEMPTS), e.info(PLACED)), (0, WAIT, 0, 2))
        e.call('TestExit')
        self.assertEqual((e.info(ENDED), e.info(CARD)), (13, 1))

    def test_the_menu_text_fits(self):
        e = Event().begin()
        for option in range(13):
            for line in range(4):
                at = e.call('TestDescription', option, line)
                if at:
                    self.assertLessEqual(len(e.text(at)), 50, e.text(at))


if __name__ == '__main__':
    unittest.main()
