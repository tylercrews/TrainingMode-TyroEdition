"""Crouch Cancel Training: its percents, its CPU's timing, its readouts and its list of hits.

python tests/test_crouchcancel.py -v
Builds tests/crouchcancel_probe.c, which includes the production src/crouchcancel.c, and runs it as PowerPC code. The
percents come from the game's own knockback (Damage_KnockbackCalculate) and trigonometry in build/Start.dol and
PlCo.dat's common data in melee.iso, and are checked against every cell of the crouch cancel table
(notes/frame-curiosities/crouch-cancel). The rest of the engine is a model, so this doesn't check that a hit lands
where scripts/crouch_cancel_spacing.py says it does.
"""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/test-deps'))
sys.path.insert(0, str(ROOT / 'scripts'))
import crouch_cancel_spacing as spacing
import fighter_move_data as moves
import recovery_windows as windows
from test_score_storage import NativeMachine

ELF, ISO = ROOT / 'build/crouchcancel-probe.elf', ROOT / 'melee.iso'
NATIVE = {'Fighter_KnockbackCalculate': 0x80079AB0, 'atan2': 0x80022C30, 'cos': 0x80326240, 'sin': 0x803263D4,
          'sqrtf': 0x8000D5BC}
FTCOMMON, COMMON_AT = 0x804DB6A0 - 0x514C, 0x80500000
TRIG_INIT = 0x80326578  # Fills in the table sin and cos read, which the game does as it boots.
TABLE = json.loads(spacing.TABLE.read_text(encoding='utf-8'))
NEVER, UNIT = 1000, .25
KINDS = {'CC_GROUND': 0, 'CC_AERIAL': 1, 'CC_SPECIAL': 2, 'CC_PROJECTILE': 3, 'CC_CODED': 4}
CC_NO_REACH, CC_BEHIND, CC_AGAIN = 1000, 1001, 1002
FOX, DK, KIRBY, LINK, NESS, POPO, MARTH, ZELDA, YLINK, GAW = 1, 3, 4, 6, 8, 10, 18, 19, 20, 24
WAIT, SQUAT, SQUATWAIT, DAMAGE, FLY = 14, 39, 40, 75, 87
GUARDON, GUARDSETOFF, GUARDREFLECT = 178, 181, 182
DOWNBOUND, PASSIVE, CAPTURE = 183, 199, 223
LEFT, RIGHT, DDOWN, DUP, A, B = 1, 2, 4, 8, 0x100, 0x200
(YOU_X, CPU_X, YOU_FACE, CPU_FACE, PERCENT, CPU_STATE, PHASE, PICK, SHIELDED, CROUCHED, FRAME, SHIELD_IN, NUDGE_OFF,
 CPU_NANA, YOUR_NANA, SAVED_HIT, SAVED_CPU, SAVED_PERCENT, WRITES, TABLE_AT, DESTROYED, TABLE_OPEN, YOUR_HELD,
 HIDDEN, FIRST, CAMERA, COUNT, SOUND, CPU_FRAME, LEAD, FIRSTS, CPU_HELD, ENDED) = range(33)
WAITING, ATTACKING, DONE = range(3)
GREEN, RED, WHITE, YELLOW = 0x50FF5AFF, 0xFF4646FF, 0xFFFFFFFF, 0xFFF000FF


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin',
                    '-msdata=none', '-mcpu=750', '-nostdlib', '-Wl,-Ttext=0x80600000,-e,TestStart,'
                    '--unresolved-symbols=ignore-all,' + ','.join(f'--defsym={n}={a:#x}' for n, a in NATIVE.items()),
                    'tests/crouchcancel_probe.c', '-o', str(ELF)], cwd=ROOT, check=True)


class Probe:
    def __init__(self):
        self.m = NativeMachine()
        self.symbols = {}
        elf = ELF.read_bytes()
        at = struct.unpack_from('>I', elf, 0x20)[0]
        stride, count = struct.unpack_from('>HH', elf, 0x2E)
        sections = [struct.unpack_from('>10I', elf, at + i * stride) for i in range(count)]
        for _, kind, flags, address, offset, size, link, _, _, entry in sections:
            if flags & 2 and size:
                self.m.cpu.mem_write(address, bytes(size) if kind == 8 else elf[offset:offset + size])
            if kind == 2:
                names = elf[sections[link][4]:]
                for i in range(0, size, entry):
                    name, value = struct.unpack_from('>II', elf, offset + i)
                    self.symbols[names[name:names.index(b'\0', name)].decode()] = value
        with open(ISO, 'rb') as iso:
            body, roots = moves.archive(moves.read_file(iso, 'PlCo.dat'))
        common = moves.u32(body, roots['ftLoadCommonData'])
        self.m.cpu.mem_write(COMMON_AT, bytes(body[common:common + 0x800]))
        self.m.cpu.mem_write(FTCOMMON, struct.pack('>I', COMMON_AT))
        self.m.call(TRIG_INIT)

    def call(self, name, *args):
        value = self.m.call(self.symbols[name], *(int(a) for a in args), count=60000000)
        return value if value < 0x80000000 else value - (1 << 32)

    def read(self, address, form):
        return struct.unpack('>' + form, self.m.cpu.mem_read(address & 0xFFFFFFFF, struct.calcsize('>' + form)))

    def text(self, address):
        return bytes(self.m.cpu.mem_read(address & 0xFFFFFFFF, 160)).split(b'\0', 1)[0].decode()

    def hits(self, kind):
        """The header's rows for a character: (name, spacing row, state, shield, angle, growth, base, set, damage, kind)."""
        firsts = self.read(self.symbols['cc_first'], '28H')
        out = []
        for i in range(firsts[kind], firsts[kind + 1]):
            name, *rest = self.read(self.call('TestHitAt', i), 'IhHHHHHHBB')
            out.append((self.text(name), *rest))
        return out

    def spacing(self, row):
        return self.read(self.call('TestSpacing', row), '27h')


def first(value):
    return NEVER if value is None else value


def wrong_percents(columns):
    """How many cells of these defenders' columns were checked, and the ones that aren't the table's."""
    p, cells, wrong = Probe(), 0, []
    by_kind = {}
    for row in TABLE['hits']:
        by_kind.setdefault(row['kind'], []).append(row)
    for column in columns:
        defender = TABLE['defenders'][column]
        gravity = struct.unpack('>I', struct.pack('>f', defender['gravity']))[0]
        for kind, rows in by_kind.items():
            got = p.read(p.call('TestLimits', kind, defender['weight'], gravity), f'{3 * len(rows)}h')
            for i, row in enumerate(rows):
                want = tuple(first(row[k][column]) for k in ('crouch_down', 'crouch_up', 'crouch_up_bad'))
                cells += 1
                if got[3 * i:3 * i + 3] != want:
                    wrong.append((row['attacker'], row['move'], row['hit'], defender['name'], want, got[3 * i:3 * i + 3]))
    return cells, wrong


class PercentTests(unittest.TestCase):
    def test_every_percent_is_the_table_s(self):
        with ProcessPoolExecutor(8) as pool:
            parts = list(pool.map(wrong_percents, [range(i, 26, 8) for i in range(8)]))
        self.assertEqual(sum(cells for cells, _ in parts), 1351 * 26)
        wrong = [row for _, rows in parts for row in rows]
        # The table's math is in doubles and the event's in singles, so a couple past 600% round the other way.
        self.assertLessEqual(len(wrong), 2, wrong[:12])
        for *_, want, got in wrong:
            self.assertEqual(want[0], got[0])
            self.assertTrue(all(a == b or (min(a, b) > 600 and abs(a - b) == 1) for a, b in zip(want, got)), (want, got))


class HitListTests(unittest.TestCase):
    """src/crouch_cancel_hits.h, which scripts/crouch_cancel_spacing.py --write makes."""

    @classmethod
    def setUpClass(cls):
        cls.p = Probe()

    def test_it_is_the_table_s_hits_in_order(self):
        by_kind = {}
        for row in TABLE['hits']:
            by_kind.setdefault(row['kind'], []).append(row)
        firsts = self.p.read(self.p.symbols['cc_first'], '28H')
        self.assertEqual((firsts[0], firsts[27]), (0, 1351))
        self.assertEqual(max(b - a for a, b in zip(firsts, firsts[1:])), 88)  # CC_MOST_HITS, under the 128 that save.
        for kind, rows in by_kind.items():
            hits = self.p.hits(kind)
            self.assertEqual([h[4:9] for h in hits], [(r['angle'], r['growth'], r['base'], r['set'], r['damage']) for r in rows])
            self.assertEqual(len({h[0] for h in hits}), len(hits))  # Each has a name of its own,
            self.assertTrue(all(h[0].isascii() and len(h[0]) < 60 for h in hits))  # that fits the menu's text.
            for hit, row in zip(hits, rows):
                self.assertTrue(hit[0].startswith(row['move']) or hit[9] != KINDS['CC_GROUND'], hit)
                self.assertEqual(hit[1] >= 0, hit[9] == KINDS['CC_GROUND'])  # Distances for just the ground attacks.

    def test_every_cpu_has_hits_ready_against_everyone(self):
        fewest = 99
        for cpu in range(27):
            hits = self.p.hits(cpu)
            for you in range(27):
                if cpu == 11 or you == 11:  # Nana's never either one.
                    continue
                ready = sum(h[9] == 0 and self.p.spacing(h[1])[you] < CC_NO_REACH for h in hits)
                fewest = min(fewest, ready)
        self.assertGreaterEqual(fewest, 5)

    def test_the_distances_and_shields_are_ones_the_game_could_have(self):
        for cpu in range(27):
            for hit in self.p.hits(cpu):
                if hit[9]:
                    continue
                self.assertTrue(10 < hit[3] < 120, hit)  # A shield's frame.
                for near in self.p.spacing(hit[1]):
                    self.assertTrue(-160 <= near <= 280 or near in (CC_NO_REACH, CC_BEHIND, CC_AGAIN), (hit, near))

    def test_the_shield_frame_is_each_interrupt_s_or_the_end(self):
        # Fox's jab 1 can be interrupted at 16 but only by a crouch first; his forward smash from 40.
        fox, marth = self.p.hits(FOX), self.p.hits(MARTH)
        self.assertEqual({h[2]: h[3] for h in fox if not h[9] and h[2] in (44, 60)}, {44: 17, 60: 40})
        self.assertEqual({h[2]: h[3] for h in marth if not h[9] and h[2] == 53}, {53: 36})


class Event(Probe):
    """The event with Fox as you and Marth as the CPU, unless told otherwise."""

    def __init__(self, hmn=FOX, cpu=MARTH, weight=75, gravity=230, hit=0, percent=0, saved_for=MARTH, timing=(0, 200)):
        super().__init__()
        self.cpu_kind, self.hmn_kind = cpu, hmn
        self.start = hmn, cpu, weight, gravity, hit, percent, saved_for
        self.call('TestStart', *self.start)
        self.call('TestTiming', *timing)
        self.frame()

    def info(self, key):
        return self.call('TestInfo', key)

    def frame(self, down=0, count=1):
        for i in range(count):
            self.call('TestFrame', down if i == 0 else 0)

    def pick(self):
        return self.hits(self.cpu_kind)[self.info(PICK)]

    def attack(self):
        """Wait for the CPU's attack. Returns with its first frame just thought about."""
        for _ in range(200):
            self.frame()
            if self.info(PHASE) == ATTACKING:
                return
        raise AssertionError('it never attacked')

    def lines(self):
        """The hit, your percent, how it went and the punish, as shown."""
        return [self.text(self.call('TestText', t, i)) for t in (0, 1) for i in (0, 1)]

    def color(self, text, line):
        return self.call('TestColor', text, line) & 0xFFFFFFFF

    def panel(self):
        return [self.text(self.call('TestPanel', row)) for row in range(4)]

    def percents(self, index):
        """The table's: standing with good DI and bad, and knocked down."""
        rows = [r for r in TABLE['hits'] if r['kind'] == self.cpu_kind]
        column = [d['kind'] for d in TABLE['defenders']].index(self.hmn_kind)
        down, up, bad = (first(rows[index][k][column]) for k in ('crouch_down', 'crouch_up', 'crouch_up_bad'))
        return min(down, up) - 1, min(down, bad) - 1, up - 1

    def take(self, stick=(0, -1000), c=(0, -1000), start=SQUATWAIT, state=DAMAGE, air=0, damage=None, lag=4):
        """Take the hit now, and play it to the first frame past the one the hitlag ends."""
        self.call('TestHitYou', self.pick()[8] if damage is None else damage, lag, lag, start, state, air)
        self.call('TestStick', *stick, *c)
        self.frame(count=lag + 1)


SMASH = 21  # Marth's forward smash tipper.


class AttemptTests(unittest.TestCase):
    def test_you_start_as_far_apart_as_the_hit_needs_facing_each_other(self):
        for hit, sign in ((SMASH, 1), (30, -1)):  # The second is behind him.
            e = Event(hit=hit)
            gap = e.spacing(e.pick()[1])[FOX] * 250
            self.assertEqual(gap > 0, sign > 0)
            self.assertEqual((e.info(YOU_X), e.info(CPU_X)), (-abs(gap) // 2, abs(gap) // 2))
            self.assertEqual((e.info(YOU_FACE), e.info(CPU_FACE)), (1, -sign))

    def test_the_d_pad_switches_your_side_and_steps_your_percent(self):
        e = Event(hit=SMASH)
        good = e.percents(SMASH)[0]
        left = e.info(YOU_X)
        self.assertLess(left, 0)
        e.frame(RIGHT)
        self.assertEqual((e.info(YOU_X), e.info(CPU_X), e.info(YOU_FACE), e.info(CPU_FACE)), (-left, left, -1, 1))
        self.assertEqual(e.info(YOUR_HELD) & 0xF, RIGHT)  # Or the held D-pad would be a new press, a taunt.
        e.frame(LEFT)
        self.assertEqual((e.info(YOU_X), e.info(CPU_X)), (left, -left))
        self.assertEqual(e.info(PERCENT), good)
        self.assertEqual(e.lines()[:2], ['Forward smash, tipper 20%', f'{good}% (Last Standing)'])
        for down, change in ((DUP, 1), (DUP, 2), (DDOWN, 1), (DDOWN, 0), (DDOWN, -1)):
            e.frame(down)
            e.frame()
            off = f' {change:+d}' if change else ''
            self.assertEqual((e.info(PERCENT), e.lines()[1]), (good + change, f'{good + change}% (Last Standing{off})'))
        e.frame(count=5)
        self.assertEqual(e.info(PERCENT), good - 1)

    def test_the_percent_setting_starts_you_at_the_last_that_only_knocks_you_down(self):
        e = Event(hit=SMASH, percent=1)
        knockdown = e.percents(SMASH)[2]
        self.assertEqual((e.info(PERCENT), e.lines()[1] if e.frame() is None else 0), (knockdown, f'{knockdown}% (Last Knockdown)'))
        e.frame(DUP)
        e.call('TestOption', 0)
        e.frame()
        e.frame()
        good = e.percents(SMASH)[0]
        self.assertEqual((e.info(PERCENT), e.info(SAVED_PERCENT), e.lines()[1]), (good, 0, f'{good}% (Last Standing)'))

    def test_a_hit_that_never_or_always_knocks_you_down(self):
        e = Event(hit=0)  # His jab's tipper.
        names = [h[0] for h in e.hits(MARTH)]
        # Every ready hit starts from a percent that's possible, whatever its limits.
        for index, hit in enumerate(e.hits(MARTH)):
            if hit[9] or e.spacing(hit[1])[FOX] >= CC_NO_REACH:
                continue
            for setting in (0, 1):
                e.call('TestStart', *e.start[:4], index, setting, MARTH)
                e.frame()
                e.frame()
                last = e.percents(index)[2 if setting else 0]
                down = first([r for r in TABLE['hits'] if r['kind'] == MARTH][index]['crouch_down'][
                    [d['kind'] for d in TABLE['defenders']].index(FOX)])
                want = max(100, down if down < NEVER else 0) if last == NEVER - 1 else max(last, 0)
                self.assertEqual((e.info(PERCENT), e.lines()[0]), (want, names[index]), (hit, setting))

    def test_the_cpu_attacks_after_a_wait_whether_you_crouch_or_not(self):
        for state in (WAIT, SQUATWAIT):
            e = Event(hit=SMASH)
            e.call('TestYou', state, 0, 0)
            started = e.info(FRAME)
            e.attack()
            self.assertEqual(e.info(FRAME) - started, 45)  # WAIT_LEAST, with the fixture's random always 0.
            self.assertEqual(e.info(CPU_STATE), 60)
            self.assertTrue(e.info(NUDGE_OFF))

    def test_it_waits_for_you_to_land_and_keeps_its_distance_as_you_move(self):
        e = Event(hit=SMASH)
        gap = e.info(CPU_X) - e.info(YOU_X)
        e.call('TestYou', 25, 1, 0)
        e.frame(count=80)
        self.assertEqual((e.info(PHASE), e.info(CPU_STATE)), (WAITING, WAIT))
        e.call('TestMove', -30000, 0)
        e.call('TestYou', WAIT, 0, 0)
        e.frame()
        self.assertEqual((e.info(CPU_X), e.info(PHASE)), (-30000 + gap, ATTACKING))

    def test_it_goes_back_to_the_center_when_there_is_no_floor_for_it(self):
        e = Event(hit=SMASH)
        spots = e.info(YOU_X), e.info(CPU_X)
        e.call('TestMove', 80000, 0)  # The floor ends at 85.
        e.frame(count=50)
        self.assertEqual((e.info(YOU_X), e.info(CPU_X), e.info(PHASE)), (*spots, WAITING))
        e.attack()

    def test_the_cpu_shields_on_its_first_possible_frame(self):
        # Forward smash, whose interrupt shields.
        e = Event(hit=SMASH)
        shield = e.pick()[3]
        e.call('TestTiming', shield, 60)
        e.attack()
        start = e.info(FRAME)
        e.frame(count=shield + 3)
        self.assertEqual(e.info(SHIELDED) - start, shield)
        self.assertEqual(e.info(CPU_STATE), GUARDON)  # And never a powershield, since it held L already.

    def test_a_move_that_cannot_shield_out_crouches_a_frame_first(self):
        e = Event(hit=0)  # Jab 1.
        shield = e.pick()[3]
        e.call('TestTiming', shield - 1, 40)
        e.attack()
        start = e.info(FRAME)
        e.frame(count=shield + 3)
        self.assertEqual((e.info(CROUCHED) - start, e.info(SHIELDED) - start), (shield - 1, shield))
        self.assertEqual(e.info(CPU_STATE), GUARDON)

    def test_hitlag_puts_its_shield_off(self):
        e = Event(hit=SMASH)
        shield = e.pick()[3]
        e.call('TestTiming', shield, 60)
        e.attack()
        start = e.info(FRAME)
        e.frame(count=9)
        e.take(lag=6)
        e.frame(count=shield)
        self.assertEqual(e.info(SHIELDED) - start, shield + 5)

    def test_nana_sits_out_as_the_cpu_and_starts_behind_you(self):
        e = Event(cpu=POPO, saved_for=POPO)
        e.call('TestFollower', 1)
        e.frame()
        self.assertEqual(e.info(CPU_NANA), 999)
        e.call('TestFollower', 0)
        e.frame(RIGHT)
        self.assertEqual(e.info(YOUR_NANA) - e.info(YOU_X), 6000)


class ReadoutTests(unittest.TestCase):
    def struck(self, spare, **how):
        """Punish so the CPU is hit this many frames before its shield could be up (less than 0: how late)."""
        e = Event(hit=SMASH)
        shield = e.pick()[3]
        e.call('TestTiming', shield, 60)
        e.attack()
        e.frame(count=9)
        e.take(**how)
        e.call('TestYou', WAIT, 0, 0)
        while e.info(SHIELD_IN) > spare + 1 if spare >= 0 else e.info(SHIELDED) != e.info(FRAME):
            e.frame()
        if spare < -1:  # Its shield went up on the frame just played, so a hit on that one is 1 late.
            e.frame(count=-spare - 1)
        e.call('TestHitCPU', CAPTURE if spare < 0 else DAMAGE)
        e.frame()
        return e

    def test_a_punish_shows_the_frames_to_spare(self):
        for spare, line in ((4, 'Punished: 4 frames to spare'), (1, 'Punished: 1 frame to spare'), (0, 'Punished on the last frame')):
            e = self.struck(spare)
            self.assertEqual(e.lines()[2:], ['Stayed standing', line], spare)
            self.assertEqual((e.color(1, 0), e.color(1, 1)), (GREEN, GREEN))
            self.assertEqual(e.info(PHASE), DONE)

    def test_a_late_grab_shows_how_late(self):
        for late, line in ((1, 'Late by 1 frame'), (3, 'Late by 3 frames')):
            e = self.struck(-late)
            self.assertEqual((e.lines()[3], e.color(1, 1)), (line, RED))

    def test_a_hit_on_its_shield_is_late(self):
        e = Event(hit=SMASH)
        shield = e.pick()[3]
        e.call('TestTiming', shield, 60)
        e.attack()
        e.frame(count=9)
        e.take()
        e.call('TestYou', WAIT, 0, 0)
        while e.info(SHIELDED) != e.info(FRAME):
            e.frame()
        e.call('TestHitCPU', GUARDSETOFF)  # On the first frame it's up.
        e.frame()
        self.assertEqual(e.lines()[3], 'Late by 1 frame')

    def test_what_the_hit_did_to_you(self):
        for how, after, line, color in (
                ({}, (DAMAGE, 0, 1), 'Stayed standing', GREEN),
                ({'start': WAIT}, (DAMAGE, 0, 1), 'Stayed standing, not crouching', GREEN),
                ({'state': FLY, 'air': 1}, (FLY, 1, 1), 'Popped up', RED),
                ({'state': FLY}, (DOWNBOUND, 0, 1), 'Knocked down, no tech', RED),
                ({'state': FLY}, (PASSIVE, 0, 0), 'Knocked down, teched', YELLOW),
                ({'damage': 14}, (DAMAGE, 0, 1), 'Another part of the move hit you: 14%', WHITE)):
            e = Event(hit=SMASH)
            e.attack()
            e.frame(count=9)
            lag = 4
            e.call('TestHitYou', how.get('damage', e.pick()[8]), lag, lag, how.get('start', SQUATWAIT),
                   how.get('state', DAMAGE), how.get('air', 0))
            e.frame(count=lag)
            e.call('TestYou', *after)
            e.frame(count=2)
            self.assertEqual((e.lines()[2], e.color(1, 0)), (line, color), how)

    def test_a_tech_is_what_last_knockdown_is_after(self):
        e = Event(hit=SMASH, percent=1)
        e.attack()
        e.frame(count=9)
        e.call('TestHitYou', 20, 4, 4, SQUATWAIT, FLY, 0)
        e.frame(count=4)
        e.call('TestYou', PASSIVE, 0, 0)
        e.frame(count=2)
        self.assertEqual((e.lines()[2], e.color(1, 0)), ('Knocked down, teched', GREEN))

    def test_the_panel_has_what_you_held_as_the_hitlag_ended(self):
        for stick, c, start, want in (((0, -1000), (0, -1000), SQUATWAIT, ['Yes', 'Down', 'Down']),
                                      ((-707, -707), (0, 0), SQUAT, ['Yes', '45 off', 'None']),
                                      ((0, 0), (1000, 0), WAIT, ['No', 'None', '90 off'])):
            e = Event(hit=SMASH)
            e.attack()
            e.frame(count=9)
            e.take(stick=stick, c=c, start=start)
            self.assertEqual(e.panel()[:3], want)

    def test_your_head_start_is_how_long_before_its_shield_you_can_act(self):
        e = Event(hit=SMASH)
        e.attack()
        e.frame(count=9)
        e.take()
        e.call('TestYou', DAMAGE, 0, 1)
        e.frame(count=4)
        self.assertEqual(e.panel()[3], '-')
        left = e.info(SHIELD_IN)
        e.call('TestYou', WAIT, 0, 0)
        e.frame()
        self.assertEqual(e.panel()[3], f'{left - 1}f')
        self.assertEqual(e.info(PHASE), ATTACKING)

    def test_no_punish_was_possible_if_it_could_act_first(self):
        e = Event(hit=SMASH)
        shield = e.pick()[3]
        e.call('TestTiming', shield, 60)
        e.attack()
        e.frame(count=9)
        e.take()
        e.call('TestYou', DAMAGE, 0, 1)
        while e.info(CPU_STATE) == 60:
            e.frame()
        e.call('TestYou', WAIT, 0, 0)
        e.frame(count=2)
        self.assertEqual((e.lines()[3], e.info(PHASE)), ('No punish possible', DONE))

    def test_missing_shielding_and_hitting_it_first(self):
        e = Event(hit=SMASH)
        e.call('TestTiming', 48, 60)
        e.attack()
        e.frame(count=48 + 62)
        self.assertEqual(e.lines()[2:], ["It didn't hit you", 'No punish'])
        e = Event(hit=SMASH)
        e.call('TestTiming', 48, 60)
        e.attack()
        e.frame(count=9)
        e.call('TestYou', GUARDSETOFF, 0, 0)
        e.frame(count=48 + 62)
        self.assertEqual(e.lines()[2:], ['You shielded it', 'No punish'])
        e = Event(hit=SMASH)
        e.call('TestHitCPU', DAMAGE)
        e.frame(count=2)
        self.assertEqual(e.lines()[2:], ['You hit it before it attacked', ''])

    def test_it_sets_up_again_and_the_result_stays_until_the_next_attack(self):
        e = self.struck(2)
        shown = e.lines()
        e.frame(count=51)
        self.assertEqual((e.info(PHASE), e.info(CPU_STATE), e.info(PERCENT)), (WAITING, WAIT, e.percents(SMASH)[0]))
        self.assertEqual(e.lines(), shown)
        e.attack()
        e.frame()
        self.assertEqual(e.lines()[2:], ['', ''])

    def test_the_text_hides_while_paused(self):
        e = Event(hit=SMASH)
        e.frame()
        self.assertEqual(e.info(HIDDEN), 0)
        e.call('TestPause', 1)
        e.frame()
        self.assertEqual(e.info(HIDDEN), 1)


class MoveSelectionTests(unittest.TestCase):
    ROWS, LAST = range(9), 9
    TITLE, NAMES, GOOD, BAD, KNOCKDOWN, DESC = range(8, 14)

    def table(self, e):
        return [[e.text(e.call('TestText', t, row)) for t in (self.NAMES, self.GOOD, self.BAD, self.KNOCKDOWN)] for row in self.ROWS]

    @staticmethod
    def shown(value):
        return 'Never' if value < 0 else 'Always' if value == NEVER - 1 else f'{value}%'

    def test_it_lists_every_hit_with_its_percents(self):
        e = Event(hit=SMASH)
        e.call('TestOpen')
        self.assertEqual(e.text(e.call('TestText', self.TITLE, 0)), "Marth's Hits vs Fox")
        self.assertEqual([e.text(e.call('TestText', t, self.LAST)) for t in (self.GOOD, self.BAD, self.KNOCKDOWN)],
                         ['Good DI', 'Bad DI', 'Knockdown'])
        names, seen = [h[0] for h in e.hits(MARTH)], {}
        while e.info(TABLE_AT) > 0:  # To the top,
            e.call('TestMenu', DUP)
        for _ in range(e.info(COUNT)):  # then past every one.
            scroll = e.info(TABLE_AT) // 100
            for row, line in enumerate(self.table(e)):
                seen[scroll + row] = line
            e.call('TestMenu', DDOWN)
        self.assertEqual(len(seen), len(names))
        for index, line in seen.items():
            self.assertEqual(line, [names[index]] + [self.shown(v) for v in e.percents(index)])

    def test_the_one_in_use_is_highlighted_and_the_ones_that_are_not_ready_are_gray(self):
        e = Event(hit=SMASH)
        e.call('TestOpen')
        at = e.info(TABLE_AT)
        self.assertEqual(at // 100 + at % 100, SMASH)
        for row in self.ROWS:
            index = at // 100 + row
            hit = e.hits(MARTH)[index]
            ready = hit[9] == 0 and e.spacing(hit[1])[FOX] < CC_NO_REACH
            self.assertEqual(e.color(self.NAMES, row), GREEN if index == SMASH else WHITE if ready else 0x808080FF)

    def test_a_picks_it_saves_it_and_starts_over(self):
        e = Event(hit=SMASH)
        e.frame(DUP)
        e.call('TestOpen')
        e.call('TestMenu', DDOWN)
        self.assertEqual(e.call('TestMenu', A), 1)  # Start still unpauses.
        self.assertEqual((e.info(TABLE_OPEN), e.info(DESTROYED)), (0, 61))  # Its six texts and its model.
        self.assertEqual((e.info(SAVED_HIT), e.info(SAVED_CPU), e.info(PICK)), (SMASH + 1, MARTH, SMASH + 1))
        self.assertEqual(e.text(e.call('TestString', 3)), 'Forward smash, weak 14%%')  # The menu prints it as a format.
        e.frame(count=2)
        self.assertEqual(e.info(PERCENT), max(e.percents(SMASH + 1)[0], 0))
        self.assertEqual(e.lines()[0], 'Forward smash, weak 14%')

    def test_b_goes_back_and_a_hit_that_is_not_ready_says_why(self):
        e = Event(hit=SMASH)
        e.call('TestOpen')
        for _ in range(2):  # Up smash's tipper is over a crouching Fox.
            e.call('TestMenu', DDOWN)
        self.assertEqual(e.text(e.call('TestText', self.DESC, 0)), "It can't reach your crouch.")
        e.call('TestMenu', A)
        self.assertEqual((e.info(TABLE_OPEN), e.info(PICK), e.info(WRITES)), (1, SMASH, 0))
        while e.hits(MARTH)[e.info(TABLE_AT) // 100 + e.info(TABLE_AT) % 100][9] != KINDS['CC_AERIAL']:
            e.call('TestMenu', DDOWN)
        self.assertEqual(e.text(e.call('TestText', self.DESC, 0)), 'Not ready yet: the aerials come next.')
        e.call('TestMenu', B)
        self.assertEqual((e.info(TABLE_OPEN), e.info(PICK), e.info(DESTROYED)), (0, SMASH, 61))

    def test_the_saved_hit_is_only_for_its_character(self):
        self.assertEqual(Event(hit=SMASH, saved_for=MARTH).info(PICK), SMASH)
        self.assertEqual(Event(hit=SMASH, saved_for=FOX).info(PICK), 0)
        self.assertEqual(Event(hit=127).info(PICK), 0)  # Past his last.
        e = Event(hit=23)  # One that can't reach you gives way to the first that can, but stays saved.
        self.assertEqual((e.info(PICK), e.info(SAVED_HIT), e.info(WRITES)), (0, 23, 0))


class NativeEntryTests(unittest.TestCase):
    def test_the_moves_with_their_own_code_start_with_it(self):
        p = Probe()
        want = {(NESS, 341): 0x80114C24, (GAW, 341): 0x8014C07C, (GAW, 345): 0x8014ADB8, (GAW, 346): 0x8014AA10,
                (KIRBY, 351): 0x800F1F68, (LINK, 341): 0x800CED30, (YLINK, 341): 0x800CED30}
        for address in set(want.values()):  # Each notes it was called, in the fixture.
            to = p.symbols['TestNativeEntry']
            p.m.cpu.mem_write(address, struct.pack('>4I', 0x3D800000 | to >> 16, 0x618C0000 | to & 0xFFFF, 0x7D8903A6, 0x4E800420))
        p.call('TestStart', FOX, MARTH, 75, 230, 0, 0, MARTH)
        for kind in range(27):
            for state in {h[2] for h in p.hits(kind) if h[9] == 0}:
                self.assertEqual(p.call('TestNative', kind, state), int((kind, state) in want), (kind, state))
        ready = {(kind, h[2]) for kind in range(27) for h in p.hits(kind) if h[9] == 0}
        self.assertLessEqual({k for k in want if k[0] != NESS}, ready)


if __name__ == '__main__':
    build()
    unittest.main()
