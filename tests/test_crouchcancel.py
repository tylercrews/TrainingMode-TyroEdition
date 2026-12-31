"""Crouch Cancel Training: its percents, its CPU's timing, its readouts and its list of hits.

python tests/test_crouchcancel.py -v
Builds tests/crouchcancel_probe.c, which includes the production src/crouchcancel.c, and runs it as PowerPC code. The
percents come from the game's own knockback (Damage_KnockbackCalculate) and trigonometry in build/Start.dol and
PlCo.dat's common data in melee.iso, and are checked against every cell of the crouch cancel table
(notes/frame-curiosities/crouch-cancel). The CPU's aerials and specials are done by the game's own jump, aerial, special,
landing, physics and input code from the buttons the event presses. The rest of the engine is a model, so this doesn't
check that a hit lands where scripts/crouch_cancel_spacing.py says it does. A whole move's percents are checked with
scripts/crouch_cancel_whole.py, which hits someone the game's own damage, landing and crouch code moves.
"""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/test-deps'))
sys.path.insert(0, str(ROOT / 'scripts'))
import crouch_cancel_spacing as spacing
import crouch_cancel_whole as whole
import fighter_move_data as moves
import item_flight
import jump_tops
import legal_stage_positions as stages
import move_sim as sim
import recovery_sim
import recovery_windows as windows
import special_flight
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
CC_NOT_YET, CC_TOO_LONG, CC_PART, CC_NANA, CC_CLEARED, CC_FOLLOWS, CC_FRONT = range(-1, -8, -1)
PRESSED = KINDS['CC_SPECIAL'], KINDS['CC_PROJECTILE']  # The ones that are a B, whatever it is that hits you.
GROUND_ROWS, SPECIAL_ROWS = (int(re.search(rf'#define CC_{name}_ROWS (\d+)', spacing.HEADER.read_text(encoding='utf-8'))[1])
                             for name in ('GROUND', 'SPECIAL'))
FOX, DK, KIRBY, LINK, SHEIK, NESS, PEACH, POPO, SAMUS, YOSHI, PUFF, MEWTWO, MARTH, ZELDA, YLINK, GAW, GANON, ROY, CAPTAIN, FALCO = (
    1, 3, 4, 6, 7, 8, 9, 10, 13, 14, 15, 16, 18, 19, 20, 24, 25, 26, 2, 22)
WHOLES = 55  # The moves that hit several times,
LONGS = 9    # and the hits that freeze you so long that the table's percents aren't theirs.
WAIT, SQUAT, SQUATWAIT, DAMAGE, FLY = 14, 39, 40, 75, 87
GUARDON, GUARDSETOFF, GUARDREFLECT = 178, 181, 182
DOWNBOUND, PASSIVE, CAPTURE = 183, 199, 223
LEFT, RIGHT, DDOWN, DUP, A, B = 1, 2, 4, 8, 0x100, 0x200
(YOU_X, CPU_X, YOU_FACE, CPU_FACE, PERCENT, CPU_STATE, PHASE, PICK, SHIELDED, CROUCHED, FRAME, SHIELD_IN, NUDGE_OFF,
 CPU_NANA, YOUR_NANA, SAVED_HIT, SAVED_CPU, SAVED_PERCENT, WRITES, TABLE_AT, DESTROYED, TABLE_OPEN, YOUR_HELD,
 HIDDEN, FIRST, CAMERA, COUNT, SOUND, CPU_FRAME, LEAD, FIRSTS, CPU_HELD, ENDED, CROWDED, CHARGE, ROLL, HITS, LISTED,
 CURSOR, PROVOKED, SHOT, SHADOW_BALL, TURNIP, EASED, ITEMS, READY_HERE, SAUSAGE) = range(47)
WAITING, ATTACKING, DONE = range(3)
CYAN, GREEN, RED, WHITE, YELLOW = 0x00FFFFFF, 0x8DFF6EFF, 0xFFA2BAFF, 0xFFFFFFFF, 0xFFF000FF
TOOK, ACT, PUNISH = range(3)  # The OSDs.


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin',
                    '-msdata=none', '-mcpu=750', '-nostdlib', '-Wl,-Ttext=0x80600000,-e,TestStart,'
                    '--unresolved-symbols=ignore-all,' + ','.join(f'--defsym={n}={a:#x}' for n, a in NATIVE.items()),
                    'tests/crouchcancel_probe.c', '-o', str(ELF)], cwd=ROOT, check=True)


class Probe:
    elf = ELF

    def __init__(self):
        self.m = NativeMachine()
        self.symbols = {}
        elf = self.elf.read_bytes()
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
        """The header's rows for a character: (name, spacing row, state, shield, angle, growth, base, set, damage, kind,
        which whole move it is from 1, the first frame its hitboxes count)."""
        firsts = self.read(self.symbols['cc_first'], '28H')
        out = []
        for i in range(firsts[kind], firsts[kind + 1]):
            name, *rest = self.read(self.call('TestHitAt', i), 'IhHHHHHHBBBB')
            out.append((self.text(name), *rest))
        return out

    def spacing(self, row):
        return self.read(self.call('TestSpacing', row), '27h')

    def whole(self, hit, you):
        """A whole move's last percents on this character, or a long hit's: standing, with the worst DI, and only knocked down."""
        return self.read(self.symbols['cc_whole'] + 6 * (27 * (hit[10] - 1) + you), '3h')

    def ready(self, hit, you):
        """Whether the event can do one of hits() to this character."""
        return hit[1] >= 0 and self.spacing(hit[1])[you] < CC_NO_REACH

    def turn(self, how):
        """(The first frame a special that changes when it hits can hit on, [the shield's frame for a hit on each from
        there]), or None if it isn't one."""
        if not how[-1]:
            return None
        first, count, at = self.read(self.symbols['cc_turns'] + 4 * (how[-1] - 1), '2BH')
        return first, self.read(self.symbols['cc_turn_shields'] + 2 * at, f'{count}H')

    def latest(self, row):
        """The last frame a special hits anyone on."""
        return self.read(self.symbols['cc_specials'] + 10 * (row - SPECIAL_ROWS) + 8, 'B')[0]

    def aerial(self, row):
        """How the CPU does an aerial, from its spacing row: (full hop, start, fast fall, land)."""
        return self.read(self.symbols['cc_aerials'] + 4 * (row - GROUND_ROWS), '4B')

    def special(self, row):
        """How the CPU does a special, from its spacing row: its inputs as (press, first frame, last), how far
        ahead it is at the least and at the most, how high it gets, and which of cc_falls and cc_turns it is."""
        first, count, *room, _ = self.read(self.symbols['cc_specials'] + 10 * (row - SPECIAL_ROWS), 'HBb5B')
        return tuple(self.read(self.symbols['cc_inputs'] + 3 * (first + i), '3B') for i in range(count)), *room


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
                if kind == PEACH and row['move'] == 'Down smash':
                    row = next(r for r in rows if r['move'] == row['move'])  # Both of its rows are the strong hitbox.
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
            numbers = [(r['angle'], r['growth'], r['base'], r['set'], r['damage']) for r in rows]
            if kind == PEACH:  # Both of her down smash's are the strong hitbox.
                last = next(i for i, h in enumerate(hits) if h[0] == 'Down smash, last hit 14%')
                numbers[last] = numbers[last - 1]
            self.assertEqual([h[4:9] for h in hits], numbers)
            shown = [h for h in hits if h[1] != CC_PART]
            self.assertEqual(len({h[0] for h in shown}), len(shown))  # Each has a name of its own,
            self.assertTrue(all(h[0].isascii() and len(h[0]) < 60 for h in hits))  # that fits the menu's text.
            for hit, row in zip(hits, rows):
                self.assertTrue(hit[0].startswith(row['move']) or hit[9] != KINDS['CC_GROUND'], hit)
                # All that's left is the yo-yo, getup and ledge attacks, and Luigi's taunt.
                self.assertEqual(hit[1] == CC_NOT_YET, hit[9] == KINDS['CC_CODED'] or 0 < hit[2] < 341 and hit[9] == KINDS['CC_SPECIAL'], hit)

    def test_a_whole_move_is_one_row_and_its_other_hits_are_never_shown(self):
        by_kind, count = {}, 0
        for row in TABLE['hits']:
            by_kind.setdefault(row['kind'], []).append(row)
        for kind, rows in by_kind.items():
            hits, moves = self.p.hits(kind), {}
            for hit, row in zip(hits, rows):
                self.assertTrue(hit[10] or hit[1] != CC_PART, hit)
                if 0 < hit[10] <= WHOLES:
                    moves.setdefault(hit[10], []).append((hit, row['move'].replace(' landing', '')))
            for (first, name), *parts in moves.values():
                count += 1
                self.assertEqual(first[0], f'{name}, all hits')
                self.assertGreaterEqual(first[1], 0)
                self.assertEqual({(part[1], move) for part, move in parts} or {(CC_PART, name)}, {(CC_PART, name)})
                self.assertNotIn(name, [row['move'].replace(' landing', '') for hit, row in zip(hits, rows) if not 0 < hit[10] <= WHOLES])
                for you in range(27):
                    if self.p.ready(first, you):
                        standing, bad, down = self.p.whole(first, you)
                        self.assertTrue(-1 <= standing <= down <= NEVER - 1 and -1 <= bad < NEVER, (first, you))
        self.assertEqual(count, WHOLES)

    def test_a_hit_that_freezes_you_long_enough_to_let_go_of_your_feet_has_percents_of_its_own(self):
        found, soon, late = 0, 0, set()
        for kind in range(27):
            for hit, row in zip(self.p.hits(kind), (r for r in TABLE['hits'] if r['kind'] == kind)):
                long = row['hitlag'][0] >= TABLE['constants']['ecb_lock_frames']
                self.assertEqual(hit[10] > WHOLES, long and hit[1] >= 0, hit)
                if hit[10] <= WHOLES:
                    continue
                found += 1
                for column, you in enumerate(d['kind'] for d in TABLE['defenders']):
                    if self.p.ready(hit, you):
                        standing, bad, down = self.p.whole(hit, you)
                        self.assertTrue(-1 <= bad <= standing <= down, (hit, you))
                        # It pops nearly everyone up sooner than the table says.
                        self.assertLessEqual(standing, min(row['crouch_down'][column], row['crouch_up'][column]) - 1, (hit, you))
                        soon += down < row['crouch_up'][column] - 1
                        if down >= row['crouch_up'][column]:
                            late.add((you, row['move'].split(' (')[0]))
        self.assertEqual(found, LONGS)
        self.assertGreater(soon, 13 * LONGS)
        # The bottoms of their collision boxes are under their feet then, so they still reach the floor a little later.
        self.assertEqual(late, {(you, 'Charge Shot') for you in (CAPTAIN, FOX, FALCO)})

    def test_peach_s_and_sheik_s_down_smashes_are_their_first_and_last_hits(self):
        for kind, first, last in ((PEACH, 14, 14), (SHEIK, 13, 10)):
            hits = [h for h in self.p.hits(kind) if h[0].startswith('Down smash')]
            self.assertEqual([h[0] for h in hits], [f'Down smash, first hit {first}%', f'Down smash, last hit {last}%'])
            self.assertEqual([h[10] for h in hits], [0, 0])
            near, far = (self.p.spacing(h[1]) for h in hits)
            for you in range(27):
                self.assertTrue(self.p.ready(hits[0], you) and self.p.ready(hits[1], you), (kind, you))
                if kind == PEACH:
                    self.assertGreater(far[you], near[you] + 2 / UNIT)  # The last is from near the end of her reach.
                else:
                    self.assertTrue(near[you] > 0 > far[you])  # Only it reaches behind her.
            self.assertEqual([h[11] for h in hits], [0, 21 if kind == PEACH else 0])

    def test_every_cpu_has_hits_ready_against_everyone(self):
        for kind, least in (('CC_GROUND', 5), ('CC_AERIAL', 4)):
            for cpu in range(27):
                hits = [h for h in self.p.hits(cpu) if h[9] == KINDS[kind]]
                for you in range(27):
                    if cpu != 11 and you != 11:  # Nana's never either one.
                        self.assertGreaterEqual(sum(self.p.ready(h, you) for h in hits), least, (kind, cpu, you))

    def test_the_distances_and_shields_are_ones_the_game_could_have(self):
        for cpu in range(27):
            for hit in self.p.hits(cpu):
                if hit[1] < 0 or min(self.p.spacing(hit[1])) >= CC_NO_REACH:
                    continue
                if hit[9] == KINDS['CC_AERIAL']:
                    full, start, fast, land = self.p.aerial(hit[1])
                    self.assertTrue(full < 2 and 0 < start <= land < 70 and fast < land, hit)
                    self.assertTrue(4 <= hit[3] < 30, hit)  # Its landing's lag.
                elif hit[9] in PRESSED:
                    inputs, back, far, top, fall, _ = self.p.special(hit[1])
                    self.assertTrue(all(press < 14 and at <= until < 250 for press, at, until in inputs), hit)
                    self.assertTrue(inputs[0][1] == 0 and top < 130 and bool(top) == bool(fall) and -35 < back <= 0 <= far < 100, hit)
                    self.assertTrue(25 < hit[3] < 300, hit)  # A shield's frame, from the press.
                else:
                    self.assertTrue(10 < hit[3] < 120, hit)  # A shield's frame.
                for near in self.p.spacing(hit[1]):
                    self.assertTrue(-160 <= near <= 500 or near in (CC_NO_REACH, CC_BEHIND, CC_AGAIN), (hit, near))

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

    def fly(self, state, air, at, y, rise, feet, hitlag, iasa):
        bits = [struct.unpack('>I', struct.pack('>f', v))[0] for v in (at, y, rise, feet)]
        self.call('TestFly', state, air, *bits, hitlag, iasa)

    def buttons(self):
        """What the CPU's holding: (buttons, stick x, y, C-stick x, y)."""
        return self.read(self.call('TestButtons'), 'I4b')

    def weigh(self, attributes):
        """Give the CPU its character's own jumps and gravity."""
        self.m.cpu.mem_write(self.call('TestAttributes') & 0xFFFFFFFF, attributes)

    def attack(self):
        """Wait for the CPU's attack. Returns with its first frame just thought about."""
        for _ in range(200):
            self.frame()
            if self.info(PHASE) == ATTACKING:
                return
        raise AssertionError('it never attacked')

    def lines(self):
        """The hit, your percent, how it went and the punish, as shown."""
        return [*(self.text(self.call('TestText', 0, i)) for i in (0, 1)), self.osd(TOOK), self.osd(PUNISH)]

    def osd(self, i):
        """An OSD's value, and its note after a comma. An empty one is ''."""
        value, note = (self.text(self.call('TestText', 1 + i, line)) for line in (1, 2))
        return '' if value == '-' else f'{value}, {note}' if note else value

    def shade(self, i):
        return self.color(1 + i, 1)

    def color(self, text, line):
        return self.call('TestColor', text, line) & 0xFFFFFFFF

    def panel(self):
        return [self.text(self.call('TestPanel', row)) for row in range(4)]

    def percents(self, index):
        """The table's, or a whole move's or a long hit's: standing with good DI and bad, and knocked down."""
        hit = self.hits(self.cpu_kind)[index]
        if hit[10]:
            standing, bad, down = self.whole(hit, self.hmn_kind)
            return standing, min(standing, bad), down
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
            if not e.ready(hit, FOX):
                continue
            for setting in (0, 1):
                e.call('TestStart', *e.start[:4], index, setting, MARTH)
                e.frame()
                e.frame()
                last = e.percents(index)[2 if setting else 0]
                down = e.percents(index)[0] + 1  # The first that knocks you down, for one that never pops you up.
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
        for spare, line in ((4, '4f Left'), (1, '1f Left'), (0, '0f Left')):
            e = self.struck(spare)
            self.assertEqual(e.lines()[2:], ['Stood', line], spare)
            self.assertEqual((e.shade(TOOK), e.shade(PUNISH)), (GREEN, GREEN))
            self.assertEqual(e.info(PHASE), DONE)

    def test_a_late_grab_shows_how_late(self):
        for late, line in ((1, '1f Late'), (3, '3f Late')):
            e = self.struck(-late)
            self.assertEqual((e.lines()[3], e.shade(PUNISH)), (line, RED))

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
        self.assertEqual(e.lines()[3], '1f Late')

    def test_what_the_hit_did_to_you(self):
        for how, after, line, color in (
                ({}, (DAMAGE, 0, 1), 'Stood', GREEN),
                ({'start': WAIT}, (DAMAGE, 0, 1), 'Stood, Not Crouching', GREEN),
                ({'state': FLY, 'air': 1}, (FLY, 1, 1), 'Popped Up', RED),
                ({'state': FLY}, (DOWNBOUND, 0, 1), 'Missed Tech', RED),
                ({'state': FLY}, (PASSIVE, 0, 0), 'Teched', YELLOW),
                ({'damage': 14}, (DAMAGE, 0, 1), 'Wrong Hit, 14%', WHITE)):
            e = Event(hit=SMASH)
            e.attack()
            e.frame(count=9)
            lag = 4
            e.call('TestHitYou', how.get('damage', e.pick()[8]), lag, lag, how.get('start', SQUATWAIT),
                   how.get('state', DAMAGE), how.get('air', 0))
            e.frame(count=lag)
            e.call('TestYou', *after)
            e.frame(count=2)
            self.assertEqual((e.lines()[2], e.shade(TOOK)), (line, color), how)

    def test_a_tech_is_what_last_knockdown_is_after(self):
        e = Event(hit=SMASH, percent=1)
        e.attack()
        e.frame(count=9)
        e.call('TestHitYou', 20, 4, 4, SQUATWAIT, FLY, 0)
        e.frame(count=4)
        e.call('TestYou', PASSIVE, 0, 0)
        e.frame(count=2)
        self.assertEqual((e.lines()[2], e.shade(TOOK)), ('Teched', GREEN))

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
        self.assertEqual((e.lines()[3], e.info(PHASE)), ("Can't, CPU Acts First", DONE))

    def test_the_first_thing_you_did_and_how_soon(self):
        """`acted` is the frame your input first counts on, and its state is there on the next."""
        for state, air, late, act, color in ((60, 0, 0, 'Fsmash', CYAN), (212, 0, 1, 'Grab', GREEN), (KNEEBEND, 0, 2, 'Jump', YELLOW),
                                             (20, 0, 0, 'Dash', CYAN), (GUARDON, 0, 9, 'Shield', YELLOW)):
            e = Event(hit=SMASH)
            e.call('TestTiming', 90, 100)
            e.attack()
            e.frame(count=9)
            e.take()
            e.call('TestYou', DAMAGE, 0, 1)
            e.frame(count=3)
            self.assertEqual(e.osd(ACT), '')
            e.call('TestYou', WAIT, 0, 0)
            e.frame()
            self.assertEqual(e.osd(ACT), '')
            e.call('TestYou', SQUATWAIT, 0, 0)  # Neither standing nor crouching is anything.
            e.frame(count=late)
            e.call('TestAct', state)
            e.frame()
            self.assertEqual((e.osd(ACT), e.shade(ACT)), (f'{late + 1}f, {act}', color))
            e.call('TestAct', 44)  # Only the first.
            e.frame(count=3)
            self.assertEqual(e.osd(ACT), f'{late + 1}f, {act}')

    def test_missing_shielding_and_hitting_it_first(self):
        e = Event(hit=SMASH)
        e.call('TestTiming', 48, 60)
        e.attack()
        e.frame(count=48 + 62)
        self.assertEqual(e.lines()[2:], ['Missed You', 'None'])
        e = Event(hit=SMASH)
        e.call('TestTiming', 48, 60)
        e.attack()
        e.frame(count=9)
        e.call('TestYou', GUARDSETOFF, 0, 0)
        e.frame(count=48 + 62)
        self.assertEqual(e.lines()[2:], ['Shielded', 'None'])
        e = Event(hit=SMASH)
        e.call('TestHitCPU', DAMAGE)
        e.frame(count=2)
        self.assertEqual(e.lines()[2:], ['', 'Too Early, Before It Hit'])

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


def named(kind, name):
    """An Event with this CPU on the hit of its that's called this."""
    index = next(i for i, h in enumerate(Probe().hits(kind)) if h[0] == name)
    return Event(cpu=kind, saved_for=kind, hit=index)


class SeveralHitsTests(unittest.TestCase):
    def test_every_hit_of_a_whole_move_counts_and_the_last_says_how_it_went(self):
        e = named(SHEIK, 'Forward smash, all hits')
        self.assertEqual(e.info(PERCENT), e.whole(e.pick(), FOX)[0])
        e.attack()
        e.frame(count=11)
        e.take()
        self.assertEqual((e.lines()[2], e.info(HITS)), ('Stood, 1 Hit', 1))
        e.call('TestYou', WAIT, 0, 0)  # You could act before the next one,
        e.frame()
        self.assertNotEqual(e.panel()[3], '-')
        e.call('TestHitYou', 8, 4, 4, WAIT, DAMAGE, 0)  # which does another damage, and isn't crouch canceled.
        e.frame()
        self.assertEqual((e.lines()[2], e.panel()[3]), ('Stood, 2 Hits', '-'))
        e.frame(count=4)
        self.assertEqual((e.lines()[2], e.shade(TOOK), e.info(PHASE)), ('Stood, 2 Hits', GREEN, ATTACKING))
        e.call('TestHitCPU', DAMAGE)
        e.frame()
        self.assertTrue(e.lines()[3].endswith('f Left'), e.lines())

    def test_a_later_hit_can_pop_you_up_or_find_you_down(self):
        for state, air, line in ((FLY, 1, 'Popped Up, 2 Hits'), (DOWNBOUND, 0, 'Missed Tech, 2 Hits')):
            e = named(SHEIK, 'Forward smash, all hits')
            e.attack()
            e.frame(count=11)
            e.take()
            e.take(state=state, air=air)
            self.assertEqual((e.lines()[2], e.shade(TOOK)), (line, RED))

    def test_getting_hit_again_by_the_rest_of_the_move_shows(self):
        for kind, name in ((PEACH, 'Down smash, first hit 14%'), (SHEIK, 'Down smash, first hit 13%')):
            e = named(kind, name)
            e.attack()
            e.frame(count=4)
            e.take()
            self.assertEqual(e.lines()[2], 'Stood')
            e.take(state=FLY, air=1)
            self.assertEqual(e.lines()[2], 'Popped Up, 2 Hits')

    def test_only_the_last_spin_counts_for_peach_s_last_hit(self):
        for name, off in (('Down smash, first hit 14%', ()), ('Down smash, last hit 14%', (5, 9, 13, 17, 18, 20))):
            e = named(PEACH, name)
            e.attack()
            self.assertEqual([n for n in (5, 9, 13, 17, 18, 20, 21, 22) if not e.call('TestHitboxes', n)], [*off])

    def test_the_menu_says_the_percents_are_for_all_of_it(self):
        for kind, name, line in ((SHEIK, 'Forward smash, all hits', 'The last percent all of it leaves you standing at:'),
                                 (SHEIK, 'Down smash, first hit 13%', 'The last percent it leaves you standing at:'),
                                 (GANON, 'Down air, 22%', 'The last percent it leaves you standing at:')):
            self.assertEqual(named(kind, name).text(named(kind, name).call('TestString', 0)), line)

    def test_a_long_hit_is_still_one_hit(self):
        e = named(GANON, 'Down air, 22%')
        self.assertEqual((e.info(PERCENT), e.whole(e.pick(), FOX)), (5, (5, 5, 5)))


class Jabber(special_flight.Flier):
    """A rapid jab that nobody holds A for, with the game's own states and script timer. Of its script, only what waits,
    goes around or stops it runs."""
    TIMER, HANDLERS, STOPS, ENTRY = 0x80073240, 0x803C06E8, 20, {GAW: 0x8014C1E8}
    SCRIPTS, LOOPS = 0x81400000, {48, 343}
    allowed = special_flight.Flier.allowed + [(0x80073240, 0x80073354), (0x80005940, 0x80005BC0), (0x800718A4, 0x80071908),
                                              (0x800D6A50, 0x800D7100), (0x8014C1E8, 0x8014C460)]

    def __init__(self, kind):
        super().__init__(kind)
        self.handlers = {self.word(self.HANDLERS + 4 * i): size for i, size in enumerate(windows.WORDS) if i != self.STOPS - 10}
        self.uc.mem_write(self.SCRIPTS, bytes(self.ft.body))
        self.owed = []

    def script_of(self, action):
        """A script's address, with what it calls and goes to pointed at where it is here."""
        start = self.ft.actions[action][2]
        todo, seen = [start], set()
        while todo:
            p = todo.pop()
            while p not in seen:
                seen.add(p)
                word = moves.u32(self.ft.body, p)
                op = word >> 26
                if op in (5, 7):
                    to = moves.u32(self.ft.body, p + 4)
                    self.uc.mem_write(self.SCRIPTS + p + 4, struct.pack('>I', self.SCRIPTS + to))
                    todo.append(to)
                if op in (0, 6, 7):
                    break
                p += 4 * (windows.WORDS[op - 10] if op >= 10 else 2 if op == 5 else 1)
        return self.SCRIPTS + start

    def enter(self, state, change, start, speed):
        super().enter(state, change, start, speed)
        self.owed = []
        if self.action(state) >= 0 and self.ft.actions[self.action(state)][2]:
            for offset, value in ((0x3E4, 0), (0x3EC, self.script_of(self.action(state))), (0x3F0, 0), (0x898, 0)):
                self.put(offset, value, '>I')
            self.owed = [self.frame]

    def script(self):
        self.owed.append(self.frame)

    def advance(self):
        if self.state in self.LOOPS and self.frame + self.speed >= self.length:
            self.frame -= self.length
        super().advance()

    def catch_up(self):
        """Run the script for each frame since the last time, which can't be done in the middle of the game's code."""
        owed, self.owed = self.owed, []
        for frame in owed:
            self.put(0x894, frame)
            self.call(self.TIMER, sim.GOBJ)
        self.put(0x894, self.frame)

    def block(self, uc, address, size, extra):
        if address not in self.handlers:
            return super().block(uc, address, size, extra)
        command = uc.reg_read(sim.UC_PPC_REG_0 + 4) + 8
        at = struct.unpack('>I', uc.mem_read(command, 4))[0]
        uc.mem_write(command, struct.pack('>I', at + 4 * self.handlers[address]))
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    def jab(self, event):
        """[(frame, state, the event's own count to the shield)], up to the frame it's standing again."""
        self.stand()
        self.owed = []
        event.attack()
        if self.kind in self.ENTRY:
            self.call(self.ENTRY[self.kind], sim.GOBJ)
        else:
            self.enter(48, 0, 0, 1)
            self.advance()
        self.catch_up()
        seen = [(0, self.state, event.info(SHIELD_IN))]
        for n in range(1, 200):
            self.advance()
            self.catch_up()
            self.call(self.get(recovery_sim.CALLBACKS + 4, '>I'), sim.GOBJ)
            self.catch_up()
            event.fly(self.state, 0, self.frame, 0, 0, 0, 0, 0)
            seen.append((n, self.state, event.info(SHIELD_IN)))
            if self.state == WAIT:
                assert event.buttons()[0] & L
                return seen
        raise AssertionError('it never stopped')


class RapidJabTests(unittest.TestCase):
    def test_it_stops_by_itself_and_shields_when_the_event_says(self):
        p, count = Probe(), 0
        for kind in range(27):
            for index, hit in enumerate(p.hits(kind)):
                if hit[0] == 'Rapid jab, all hits':
                    count += 1
                    event = Event(cpu=kind, saved_for=kind, hit=index)
                    for entry in Jabber.ENTRY.values():  # Jabber does the entry's work.
                        event.m.cpu.mem_write(entry, struct.pack('>I', 0x4E800020))
                    seen = Jabber(kind).jab(event)
                    self.assertEqual({n + left for n, _, left in seen}, {seen[-1][0]}, (kind, seen))
        self.assertEqual(count, 9)


# Whole moves ------------------------------------------------------------------

def way(kind, hit, rows):
    """A whole move or a long hit as the event does it: (how wide its owner is, its Beats, the first that's this move's)."""
    p, (iso, co) = Probe(), spacing.open_iso(str(ISO))
    ft = spacing.Fighter(iso, jump_tops.CAST[kind], kind, co)
    if hit[9] == KINDS['CC_GROUND']:
        return ft.push, whole.ground_way(ft, rows[0][1]['actions'][0], rows[0][1]['move'])[1], 0
    if hit[9] == KINDS['CC_AERIAL']:
        aerial = spacing.Aerial(ft, co, spacing.air_state(rows[0][1]))
        return ft.push, whole.air_way(aerial, next(plan for plan in aerial.plans() if plan[:4] == p.aerial(hit[1])))[1], 0
    row, mine = rows[0][1], len(rows)
    press = re.findall(r'CC_(\w+)', re.search(r'enum CCPress \{(.*?)\}', spacing.HEADER.read_text(encoding='utf-8'), re.S).group(1))
    how = {press.index(there): name for name, there in spacing.PRESS.items()}
    rows = rows + [(mine + i, r) for i, r in enumerate(TABLE['hits']) if r['item'] and r['kind'] == kind and spacing.same_way(r, row)
                   and r is not row]  # What it throws hits too.
    whole.set_up(ft, kind, rows)
    inputs = tuple(special_flight.Input(at, until, how[which]) for which, at, until in p.special(hit[1])[0])
    if hit[10] > WHOLES:
        return ft.push, whole.one_way(ft, co, row, rows, SimpleNamespace(inputs=inputs)), 0
    _, attack, hits, path, _ = spacing.fly(ft, rows, inputs)
    first, beats = whole.flight_beats(whole.with_elements(attack, rows), path)
    return ft.push, beats, next(n for n, outs in attack if any(is_it(n, o.box) for i, is_it in hits.items() if i < mine for o in outs)) - first


def whole_moves():
    """[(character, its hits_ row, [(index, table row)])] for each."""
    p, out = Probe(), []
    for kind in range(27):
        rows, moves_ = [row for row in TABLE['hits'] if row['kind'] == kind], {}
        for hit, row in zip(p.hits(kind), rows):
            if hit[10]:
                moves_.setdefault(hit[10], (hit, []))[1].append((len(moves_), row))
        out += [(kind, hit, list(enumerate(row for _, row in some))) for hit, some in moves_.values()]
    return out


def wrong_wholes(job):
    """The percents the event has for some whole moves on one character that aren't where the game's code changes."""
    column, moves_ = job
    defender = TABLE['defenders'][column]
    p, them, wrong = Probe(), whole.Opponent(str(ISO), defender, 0), []
    for kind, hit, rows in moves_:
        if not p.ready(hit, defender['kind']):
            continue
        push, beats, own = way(kind, hit, rows)
        them.stand_off(push)
        distance = p.spacing(hit[1])[defender['kind']] * UNIT
        standing, bad, down = p.whole(hit, defender['kind'])
        end = lambda percent, stick=whole.DOWN_STICK: them.bout(stick).fight(beats, distance, percent)  # noqa: E731
        for bout in them.bouts.values():
            bout.paths.clear(), bout.shapes.clear()
        checks = [('hits', end(max(standing, 0)).hits[0][0] >= own)]
        if standing >= 0:
            under = {standing * i // 5 for i in range(6)}  # A later hit can miss at some percents and not others.
            checks.append(('standing', all(end(percent).end == 'standing' for percent in under)))
        if standing < NEVER - 1:
            checks.append(('no more', end(standing + 1).end != 'standing'))
        if 0 <= down:
            under = {standing + 1 + (down - standing - 1) * i // 5 for i in range(6)} if down > standing else {down}
            checks.append(('down', all(end(percent).end != 'up' for percent in under)))
        if down < NEVER - 1:
            checks.append(('up', end(down + 1).end == 'up'))
        if 0 <= bad:
            checks.append(('bad', bad <= standing and all(end(percent, stick).end == 'standing' for stick in whole.BAD_STICKS
                                                          for percent in {bad // 2, bad})))
        if bad < standing:
            end(0)
            first = next(events[0][1] for _, events in them.bout().paths)  # That one popping you up is enough.
            checks.append(('worse', bad + 1 >= them.alone(first, whole.BAD_STICKS)[0] or
                           any(end(bad + 1, stick).end != 'standing' for stick in whole.BAD_STICKS)))
        wrong += [(kind, hit[0], defender['name'], distance, (standing, bad, down), what) for what, ok in checks if not ok]
    return len(moves_), wrong


def wrong_alone(column):
    """The table's percents that the game's own damage code doesn't agree with, for a hit in 40 on one character. A few
    freeze you for so long that your feet aren't held to the floor anymore, which the table says it doesn't work out."""
    defender, wrong, count = TABLE['defenders'][column], [], 0
    them = whole.Opponent(str(ISO), defender, 0)
    for row in TABLE['hits'][column::40]:
        if row['hitlag'][0] >= TABLE['constants']['ecb_lock_frames']:
            continue
        hit = row['damage'], row['angle'], row['growth'], row['base'], row['set']
        box = spacing.Box(0, 0, 0, 40., (0, 0, 0), hit, row['element'], True, True)
        beats = [whole.Beat([spacing.Out(0, box, (0, 5, 0), (0, 5, 0), True)], 0., True)]
        down, up = (first(row[k][column]) for k in ('crouch_down', 'crouch_up'))
        them.bout().paths.clear(), them.bout().shapes.clear()
        for percent, ends in ((min(down, up) - 1, {'standing'}), (min(down, up), {'down', 'up'}), (up - 1, {'standing', 'down'}), (up, {'up'})):
            if 0 <= percent < NEVER:
                count += 1
                end = them.bout().fight(beats, 20., percent).end
                if end not in ends:
                    wrong.append((row['attacker'], row['move'], row['hit'], defender['name'], percent, end, ends))
    return count, wrong


class WholeMoveTests(unittest.TestCase):
    def test_the_percents_are_the_last_before_the_game_s_code_does_something_else(self):
        """Each on two of eight characters, and the long hits on all eight."""
        columns = [[d['kind'] for d in TABLE['defenders']].index(kind) for kind in (15, GAW, FOX, PEACH, MARTH, 2, 16, 5)]
        found = whole_moves()
        longs = [move for move in found if move[1][10] > WHOLES]
        found = [move for move in found if move not in longs]
        self.assertEqual((len(found), len(longs)), (WHOLES, LONGS))
        jobs = [(column, [move for i, move in enumerate(found) if (i - k) % 4 == 0]) for k, column in enumerate(columns)]
        with ProcessPoolExecutor(8) as pool:
            parts = list(pool.map(wrong_wholes, jobs + [(column, longs) for column in columns]))
        self.assertEqual(sum(count for count, _ in parts), 2 * WHOLES + 8 * LONGS)
        self.assertEqual([row for _, rows in parts for row in rows], [])

    def test_the_game_s_damage_code_agrees_with_the_table(self):
        with ProcessPoolExecutor(8) as pool:
            parts = list(pool.map(wrong_alone, range(1, 26, 3)))
        self.assertGreater(sum(count for count, _ in parts), 500)
        self.assertEqual([row for _, rows in parts for row in rows], [])


class MoveSelectionTests(unittest.TestCase):
    ROWS, LAST = range(9), 9
    TITLE, NAMES, GOOD, BAD, KNOCKDOWN, DESC = range(10, 16)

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
        hits, seen = e.hits(MARTH), {}
        listed = [i for i, h in enumerate(hits) if h[1] != CC_PART]
        self.assertLess(len(listed), len(hits))  # His Dancing Blade's last swing down is one row.
        while e.info(TABLE_AT) > 0:  # To the top,
            e.call('TestMenu', DUP)
        for _ in listed:  # then past every one.
            scroll = e.info(TABLE_AT) // 100
            for row, line in enumerate(self.table(e)):
                seen[scroll + row] = line
            e.call('TestMenu', DDOWN)
        self.assertEqual((sorted(seen), e.info(LISTED)), ([*range(len(listed))], len(listed)))
        for at, line in seen.items():
            self.assertEqual(line, [hits[listed[at]][0]] + [self.shown(v) for v in e.percents(listed[at])])
        for index in (listed[-1], listed[0]):  # The list ends where the hits do.
            self.assertEqual(e.info(CURSOR), index)
            for _ in listed:
                e.call('TestMenu', DUP)

    def test_the_one_in_use_is_highlighted_and_the_ones_that_are_not_ready_are_gray(self):
        e = Event(hit=SMASH)
        e.call('TestOpen')
        at = e.info(TABLE_AT)
        self.assertEqual(at // 100 + at % 100, SMASH)
        for row in self.ROWS:
            index = at // 100 + row
            hit = e.hits(MARTH)[index]
            ready = e.ready(hit, FOX)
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
        while e.hits(MARTH)[e.info(TABLE_AT) // 100 + e.info(TABLE_AT) % 100][9] != KINDS['CC_SPECIAL']:
            e.call('TestMenu', DDOWN)
        self.assertEqual(e.text(e.call('TestText', self.DESC, 0)), 'Not ready yet: getup and ledge attacks come later.')
        e.call('TestMenu', B)
        self.assertEqual((e.info(TABLE_OPEN), e.info(PICK), e.info(DESTROYED)), (0, SMASH, 61))

    def test_a_saved_hit_that_is_part_of_a_whole_move_is_that_move_s(self):
        for kind, name in ((SHEIK, 'Forward smash, all hits'), (KIRBY, 'Forward air, all hits')):
            hits = Probe().hits(kind)
            index = next(i for i, h in enumerate(hits) if h[0] == name)
            parts = [i for i, h in enumerate(hits) if h[10] == hits[index][10] and i != index]
            self.assertTrue(parts)
            for part in parts:  # Kirby's landing hit comes after his down air's.
                e = Event(cpu=kind, saved_for=kind, hit=part)
                self.assertEqual((e.info(PICK), e.info(SAVED_HIT), e.info(WRITES)), (index, part, 0))
            e.call('TestOpen')
            self.assertEqual(e.info(CURSOR), index)

    def test_the_saved_hit_is_only_for_its_character(self):
        self.assertEqual(Event(hit=SMASH, saved_for=MARTH).info(PICK), SMASH)
        self.assertEqual(Event(hit=SMASH, saved_for=FOX).info(PICK), 0)
        self.assertEqual(Event(hit=127).info(PICK), 0)  # Past his last.
        e = Event(hit=23)  # One that can't reach you gives way to the first that can, but stays saved.
        self.assertEqual((e.info(PICK), e.info(SAVED_HIT), e.info(WRITES)), (0, 23, 0))


KNEEBEND, JUMP, LANDING, X, L = 24, 25, 42, 0x400, 0x40
DEAL_DAMAGE = 0x21C0
NEAR = 1e-3


class Hopper(recovery_sim.Fighter):
    """A CPU the game's own code flies: its jump squat, jump, aerial, landing, physics and input reading.

    The floor is where scripts/crouch_cancel_spacing.py says the collision box meets it, and what an animation or a
    script does is read from the ISO."""
    KNEEBEND_ENTER, WAIT_ENTER, LENGTH, RATE, BOUNCE = 0x800CB4E0, 0x8008A2BC, 0x8006F484, 0x8006F190, 0x800EB484
    allowed = recovery_sim.Fighter.allowed + [(0x8008C9C0, 0x8008D7F0), (0x800CB110, 0x800CB6EC), (0x800D5AEC, 0x800D5D78)]

    def __init__(self, kind):
        nothing = SimpleNamespace(mem_read=lambda at, size: bytes(size), mem_write=lambda *_: None)
        symbols = dict.fromkeys(('sim_out', 'fighters', 'attributes', 'sim_fighter'), 0)
        name = next(n for n, prefix in recovery_sim.CPUS.items() if 'Pl' + prefix == jump_tops.CAST[kind])
        super().__init__(SimpleNamespace(cpu=nothing, symbols=symbols), name)
        iso, co = spacing.open_iso(str(ISO))
        self.model = {state: spacing.Aerial(spacing.Fighter(iso, jump_tops.CAST[kind], kind, co), co, state)
                      for state in range(65, 70)}
        self.stage, self.side = None, 1
        self.ledge, self.blast, self.lines = recovery_sim.STAGES['Final Destination']

    def show(self): pass

    def bottom(self):
        """The collision box's bottom over the feet, which stays put for 10 frames after leaving the ground."""
        aerial = self.aerial
        return aerial.bottom(min(int(self.frame), aerial.length)) if self.out_now and not self.locked else 0.

    def block(self, uc, address, size, extra):
        if address in recovery_sim.AIR_CHECKS:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, int(self.get(recovery_sim.POS + 4) + self.bottom() <= 0))
        elif address == self.LENGTH:
            uc.reg_write(sim.UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', self.length))[0])
        elif address == self.RATE:
            self.speed = struct.unpack('>d', struct.pack('>Q', uc.reg_read(sim.UC_PPC_REG_FPR0 + 1)))[0]
        elif address == self.WAIT_ENTER:
            self.enter(WAIT, 0, 0, 1)
        else:
            return super().block(uc, address, size, extra)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    def hop(self, event, hit_on=0, lag=0):
        """Fly the event's aerial, from the frame it presses jump to the one it has a shield up on. It hits you on this
        frame in the air, for this much hitlag. Returns what it did as (frame, frame in the air, state, height, fast
        falling, the event's own count to the shield)."""
        state = event.pick()[2]
        self.aerial, self.out_now, self.locked = self.model[{347: 65, 348: 67, 349: 68}.get(state, state)], False, True
        self.reset()
        self.put(recovery_sim.FACING, float(event.info(CPU_FACE)))
        self.put(recovery_sim.AIR, 0, '>I')
        self.enter(WAIT, 0, 0, 1)
        event.attack()
        event.weigh(self.attributes)
        seen, held, count, stopped, iasa = [], 0, 0, 0, self.aerial.iasa
        self.press(*event.buttons())
        self.call(recovery_sim.INPUT, sim.GOBJ)
        assert event.buttons()[0] == X
        self.call(self.KNEEBEND_ENTER, sim.GOBJ, 3)  # As its X does from standing (ftCo_Jump_CheckInput).
        started = event.info(FRAME)
        for n in range(1, 200):
            self.now, held = n, event.buttons()[0]
            stopped = max(0, stopped - 1)
            if not stopped:
                y = self.get(recovery_sim.POS + 4)
                self.put(recovery_sim.POS_DELTA + 4, y - self.get(recovery_sim.PREV_POS + 4))
                self.uc.mem_write(sim.FIGHTER + recovery_sim.PREV_POS,
                                  bytes(self.uc.mem_read(sim.FIGHTER + recovery_sim.POS, 12)))
                self.advance()
                self.call(self.get(recovery_sim.CALLBACKS + 4, '>I'), sim.GOBJ)
            air = self.get(recovery_sim.AIR, '>I')
            count += bool(air and not stopped)
            attacking = self.state == state
            free = attacking and self.frame >= iasa
            self.flag(0x2218, 0x80, free)
            self.flag(0x221A, 0x20, stopped > 0)
            event.fly(self.state, air, self.frame, self.get(recovery_sim.POS + 4), self.get(recovery_sim.VEL + 4),
                      self.bottom(), stopped, free)
            buttons = event.buttons()
            seen.append((n, count, self.state, self.get(recovery_sim.POS + 4), self.get(0x221A, '>B') >> 3 & 1,
                         event.info(SHIELD_IN)))
            plain = self.state == LANDING and self.frame >= self.get(0x1F4)  # A landing's interrupt can shield.
            if buttons[0] & L and (plain or self.state == WAIT):
                assert held & L, 'a powershield'
                return seen
            assert not (self.state == WAIT or n > 1 and air and free and buttons[0] & L), 'no shield, or an air dodge'
            self.press(*buttons)
            self.call(recovery_sim.INPUT, sim.GOBJ)
            if stopped:
                continue
            self.call(recovery_sim.UPDATE, sim.GOBJ)
            lock = self.get(recovery_sim.COLL_LOCK, '>i')
            if lock > 0:
                self.put(recovery_sim.COLL_LOCK, lock - 1, '>i')
            self.out_now, self.locked = self.state == state, lock > 1
            if self.state != KNEEBEND:
                self.call(self.get(recovery_sim.CALLBACKS + 0xC, '>I'), sim.GOBJ)
            if hit_on and count == hit_on:
                hit_on, stopped = 0, lag
                event.call('TestHitYou', event.pick()[8], lag, lag, SQUATWAIT, DAMAGE, 0)
                if self.name in ('Link', 'Young Link') and state == 69:
                    self.call(self.BOUNCE, sim.GOBJ)
        raise AssertionError('it never got to shield')


class Presses:
    """A CPU whose special the game's own code picks and does from the event's buttons."""
    # Side, up, neutral and down B's checks from standing, in the game's order (ftCo_Wait_IASA), and what reads the
    # buttons for each, which tests/recovery_sim.py has always say no.
    CHECKS, READS = (0x80096540, 0x800D695C, 0x800D6824, 0x800D68C0), (0x800964FC, 0x800D6928, 0x800D67C4, 0x800D688C)
    CODE = [(0x800964FC, 0x8009665C), (0x800D67C4, 0x800D69C4)]
    STORED = {DK: CHARGE, SAMUS: SHOT, MEWTWO: SHADOW_BALL}

    def __init__(self, kind):
        super().__init__(kind)
        game = NativeMachine().cpu
        for at in self.READS:
            self.uc.mem_write(at, bytes(game.mem_read(at, 8)))

    def roll(self, event):
        """The random number the event has set (Character Randomness), which is only for the frame of a B, or until Peach
        has thrown her turnip."""
        roll = event.info(TURNIP)
        if self.kind == PEACH:
            self.face = special_flight.FACES[roll]
        else:
            assert not roll
        self.sausage = event.info(SAUSAGE)
        if self.sausage:
            self.prepare([special_flight.Input(self.sausage, self.sausage, special_flight.ROLL)])
        roll = event.info(ROLL)
        assert not roll or event.buttons()[0] == B, 'it would change your random numbers too'
        if roll:
            self.prepare([special_flight.Input(roll, roll, special_flight.ROLL)])

    def begin(self):
        """Whatever its B does from standing."""
        for check in self.CHECKS:
            if self.state == WAIT:
                self.call(check, sim.GOBJ)
        assert self.state != WAIT, 'B did nothing'

    def attempt(self, event, hit_on=None, lag=0, contact=None):
        """Do the event's special, with the random numbers it sets, from the press to the frame it has a shield up on. It
        hits you this many of its frames after the press, for this much hitlag, and one that looks for you first finds you
        on `contact`. Returns what it did as (frame, its frames outside hitlag, state, animation frame, x ahead, height,
        the height of its collision box's bottom, the event's own count to the shield). `looked` has the frames it was
        looking for you on, and `provoked` whether the event had something hit it."""
        facing = float(event.info(CPU_FACE))
        self.stand(facing)
        self.now, self.misfires, self.sausage, self.looked, self.provoked = 0, False, 0, [], False
        self.press(0)
        self.call(recovery_sim.INPUT, sim.GOBJ)  # So a B is newly pressed.
        event.attack()
        if self.kind in self.STORED:
            self.put(special_flight.CHARGES[self.kind][0], event.info(self.STORED[self.kind]), '>I')
        if event.info(EASED):  # Where the event says the stick was already.
            self.put(event.call('TestOffset', 5), event.info(EASED) / 1000)
        self.roll(event)
        self.press(*event.buttons())
        self.call(recovery_sim.INPUT, sim.GOBJ)
        if event.buttons()[0] == X:
            self.call(self.KNEEBEND_ENTER, sim.GOBJ, 3)  # As its X does (ftCo_Jump_CheckInput).
        if self.state == WAIT:
            self.begin()
        seen, count, stopped = [], 0, 0
        for n in range(400):
            if n:
                self.now, held = n, event.buttons()[0]
                stopped = max(0, stopped - 1)
                if n - 1 == contact:
                    self.found()
                if not stopped:
                    count += 1
                    self.animate()
                self.flag(0x2219, 0x04, stopped > 0)  # Its state's own input code waits out the hitlag.
                waiting = self.get(special_flight.WAITING, '>B') & 0x80 and self.get(special_flight.SHIELD_HIT, '>I')
                event.call('TestWaiting', bool(waiting))
                event.fly(self.state, self.get(recovery_sim.AIR, '>I'), self.frame, self.get(recovery_sim.POS + 4),
                          self.get(recovery_sim.VEL + 4), 0, stopped, 0)
                if event.info(PROVOKED) and not self.provoked:
                    self.provoked = True
                    self.caught()
                buttons = event.buttons()
                self.roll(event)
                self.press(*buttons)
                self.call(recovery_sim.INPUT, sim.GOBJ)
                if self.state == WAIT and buttons[0] & B:  # To throw what it pulled.
                    self.begin()
                elif self.state == WAIT or self.shields:  # Out of a landing's lag.
                    assert buttons[0] & L, 'no shield'
                    assert held & L, 'a powershield'
                    return seen + [(n, count, self.state, 0, 0, 0, 0, 0)]
            if not stopped:
                self.move()
            y = self.get(recovery_sim.POS + 4)
            low = y + self.foot if self.get(recovery_sim.AIR, '>I') else y
            seen.append((n, count, self.state, self.frame, facing * self.get(recovery_sim.POS), y, low,
                         event.info(SHIELD_IN)))
            if self.get(special_flight.DETECTS, '>I'):
                self.looked.append(n)
            if count == hit_on:
                hit_on, stopped = None, lag
                event.call('TestHitYou', event.pick()[8], lag, lag, SQUATWAIT, DAMAGE, 0)
                if lag and self.get(DEAL_DAMAGE, '>I'):  # What its hits do to it, like slowing a Falcon Kick.
                    self.call(self.get(DEAL_DAMAGE, '>I'), sim.GOBJ)
        raise AssertionError('it never got to shield')


class Presser(Presses, special_flight.Flier):
    allowed = special_flight.Flier.allowed + Presses.CODE


class Tosser(Presses, item_flight.Thrower):
    """The same for one that throws something, which the game's own code throws too."""
    allowed = item_flight.Thrower.allowed + Presses.CODE


def floors():
    """Each legal stage's floors, as [(left x, y, right x, y, is a platform)]."""
    out = {}
    with open(ISO, 'rb') as iso:
        for dat, name, _, normal in stages.STAGES:
            out[name] = [(ax, ay, bx, by, bool(low & 0x100)) for i, ax, ay, bx, by, low in stages.floors(stages.read_file(iso, dat))
                         if normal is None or i in normal]
    for y in (16, 28):  # Its side platforms move, so the ISO doesn't have where they are.
        out[f'Fountain of Dreams, {y}'] = [(-63.35, .62, 63.35, .62, False), (-14.25, 42.75, 14.25, 42.75, True),
                                           (-49.5, y, -21, y, True), (21, y, 49.5, y, True)]
    return out


def place_all(cpu, kind):
    """Where each of a character's timings goes on each stage, at its farthest: what's wrong with any, and how many."""
    farthest, wrong, count = {}, [], 0
    event = Event(cpu=kind, saved_for=kind)
    event.weigh(cpu.attributes)
    for index, hit in enumerate(event.hits(kind)):
        if hit[9] == KINDS['CC_AERIAL'] and hit[1] >= 0:
            near, you = max(((abs(d), you) for you, d in enumerate(event.spacing(hit[1])) if d < CC_NO_REACH), default=(0, None))
            key = hit[2], event.aerial(hit[1])
            if you is not None and near >= farthest.get(key, (0,))[0]:
                farthest[key] = near, you, index
    for name, lines in floors().items():
        event.call('TestStage', name.startswith('Fountain'))
        for i, (ax, ay, bx, by, platform) in enumerate(lines):
            event.call('TestFloor', i, *(round(v * 1000) for v in (ax, ay, bx, by)), platform)
        for (state, (full, start, fast, land)), (near, you, index) in farthest.items():
            model = cpu.model[{347: 65, 348: 67, 349: 68}.get(state, state)]
            heights = model.hop(full, start, fast)
            top = max(heights[k] + (model.bottom(k - start + 1) if k >= start else 0) for k in range(land))
            for side in (-1, 1):
                event.call('TestPlace', index, you, side)
                x, at = event.info(YOU_X) / 1000, event.info(CPU_X) / 1000
                under = [[ay + (by - ay) * (spot - ax) / (bx - ax) for ax, ay, bx, by, platform in lines
                          if not platform and ax <= spot <= bx] for spot in (x, at)]
                over = [ay for ax, ay, bx, by, platform in lines if platform and ax <= at <= bx]
                count += 1
                if (event.info(CROWDED) or abs(abs(x - at) - near * UNIT) > .01 or not all(under)
                        or abs(max(under[0]) - max(under[1])) > 1 or any(top >= y - max(under[1]) > 1 for y in over)):
                    wrong.append((name, state, (full, start, fast, land), x, at, top, over))
    return wrong, count


def fly_all(kind):
    """Each of a character's timings, flown by the game: [(hit, timing, what it did, and with a hit two frames before it
    lands)], then place_all()."""
    p, out, done = Probe(), [], set()
    cpu = Hopper(kind)
    for index, hit in enumerate(p.hits(kind)):
        if hit[9] != KINDS['CC_AERIAL'] or hit[1] < 0:
            continue
        timing = p.aerial(hit[1])
        you = next((k for k, near in enumerate(p.spacing(hit[1])) if near < CC_NO_REACH), None)
        if you is None or (hit[2], timing) in done:
            continue
        done.add((hit[2], timing))
        event = lambda: Event(you, kind, hit=index, saved_for=kind)  # noqa: E731
        out.append((hit, timing, cpu.hop(event()), cpu.hop(event(), hit_on=timing[3] - 2, lag=7)))
    return kind, (out, *place_all(cpu, kind))


def press_all(kind):
    """Each of a character's specials, done by the game: [Pressed]. Then what's wrong with where each goes on each stage,
    how many, the ones with nowhere to go, and the stages that are too small for some."""
    p, out, wrong, crowded, small, count, flights = Probe(), [], [], [], set(), 0, {}
    way = lambda row: re.search(r'\((.*?-B)', row['move']).group(1)  # noqa: E731
    cpu, rows, spots, falling = {}, [row for row in TABLE['hits'] if row['kind'] == kind], {}, {}
    for index, hit in enumerate(p.hits(kind)):
        near = {d: you for you, d in enumerate(p.spacing(hit[1])) if d < CC_NO_REACH} if hit[9] in PRESSED and hit[1] >= 0 else 0
        if not near:
            continue
        row, how, you = rows[index], p.special(hit[1]), next(iter(near.values()))
        for d in (min(near), max(near)):
            spots.setdefault(how, {})[d] = near[d], index
        thrown = kind == SHEIK or any(r['item'] and way(r) == way(row) for r in rows)
        pilot = cpu.setdefault(thrown, (Tosser if thrown else Presser)(kind) if thrown not in cpu else None)
        begin = lambda: Event(you, kind, hit=index, saved_for=kind)  # noqa: B023,E731
        facing = begin().info(CPU_FACE)
        if thrown:
            pilot.target = facing * min(near) * UNIT, 6.  # The one a homing missile goes for.
        plain, turn, looked = pilot.attempt(begin()), p.turn(how), pilot.looked
        touched, provoked = None, pilot.provoked
        if thrown:
            pilot.finish()
            falling[how] = {}
            for shots in pilot.shots:
                for shot in shots:
                    falling[how].setdefault((shot.item, shot.id), []).append((facing * shot.now[0], shot.now[1]))
        # When one that's this hit is as far away as someone it hits.
        touches = lambda: [n for n, shots in enumerate(pilot.shots) for shot in shots for d in near  # noqa: B023,E731
                           if [shot.slot, shot.script] == row['item'] and shot.id in row['boxes'] and shot.hit[0] == hit[8]  # noqa: B023
                           and abs(facing * shot.now[0] - d * UNIT) < shot.radius + 12]  # noqa: B023
        if row['item']:
            touched = touches()
        on, struck, sooner = None, None, None
        is_it = lambda state, frame: state in row['states'] and (  # noqa: B023,E731
            row['move'].endswith('either zip') or any(a <= max(frame, 1) <= b for a, b in row['frames']))  # noqa: B023  (A zip holds one.)
        if turn and looked and row['item']:  # Nor does whoever's blows up on you.
            for contact in looked:
                pilot.attempt(begin(), contact=contact)
                pilot.finish()
                now = [n for n in touches() if turn[0] <= n < turn[0] + len(turn[1])]
                if now:
                    on, touched, struck, sooner = now[0], now, pilot.attempt(begin(), now[0], 0, contact), turn[1][now[0] - turn[0]]
        elif row['item']:  # Whoever threw it doesn't stop when it hits.
            on = p.latest(hit[1])
            struck = pilot.attempt(begin(), on, 0) if on < hit[3] - 1 else None
        elif turn and looked:
            for contact in looked:
                there = pilot.attempt(begin(), contact=contact)
                now = next((n for _, n, state, frame, *_ in there if n > contact and is_it(state, frame)), None)
                if now is not None and turn[0] <= now < turn[0] + len(turn[1]):  # The last one of these goes the farthest.
                    on, struck, sooner = now, pilot.attempt(begin(), now, 7, contact), turn[1][now - turn[0]]
        else:
            on = turn[0] + 3 if turn else next((n for _, n, state, frame, *_ in plain if is_it(state, frame)), None)
            struck, sooner = pilot.attempt(begin(), on, 7) if on is not None else None, turn and turn[1][3]
        out.append(SimpleNamespace(hit=hit, row=row, how=how, plain=plain, struck=struck, sooner=sooner, touched=touched,
                                   on=on, latest=p.latest(hit[1]), provoked=provoked, thrown=thrown, lag=0 if row['item'] else 7))
        flights[how] = plain
        for n in range(turn[0], turn[0] + len(turn[1])) if turn and not looked else ():  # Its room is for the latest it hits anyone.
            flights[how] = pilot.attempt(begin(), n, 1)
            if max(ahead for *_, ahead, _, _, _ in flights[how][:-1]) > how[2] - 1:
                break
        if turn and looked:
            flights[how] = struck
    event = Event(cpu=kind, saved_for=kind)
    for name, lines in floors().items():
        event.call('TestStage', name.startswith('Fountain'))
        for i, (ax, ay, bx, by, platform) in enumerate(lines):
            event.call('TestFloor', i, *(round(v * 1000) for v in (ax, ay, bx, by)), platform)
        def ground(x, over=False):  # noqa: E306
            return [ay + (by - ay) * (x - ax) / (bx - ax) for ax, ay, bx, by, platform in lines if platform == over and ax <= x <= bx]
        for how, near in spots.items():
            for d, (you, index) in near.items():
                for side in (-1, 1):
                    event.call('TestPlace', index, you, side)
                    x, at, facing = event.info(YOU_X) / 1000, event.info(CPU_X) / 1000, event.info(CPU_FACE)
                    count += 1
                    if not event.info(READY_HERE):
                        small.add((name, kind, rows[index]['move']))
                        continue
                    if event.info(CROWDED):
                        crowded.append((name, how, d * UNIT, side))
                        continue
                    floor = max(ground(at), default=None)
                    path = [(at + facing * ahead, floor + low) for *_, ahead, _, low, _ in flights[how][:-1]] if floor is not None else []
                    lines_down = [path] + [[(at + facing * v, floor + y) for v, y in line] for line in falling.get(how, {}).values()]
                    falls = [(b, y) for line in lines_down for a, b in zip(line, line[1:]) for y in ground(b[0], True) if a[1] >= y > b[1]]
                    if (not path or not ground(x) or not all(ground(spot) for spot, _ in path) or falls
                            or how[3] and abs(max(ground(path[-1][0])) - floor) > 1):
                        wrong.append((name, how, d * UNIT, side, at, falls))
    return kind, (out, wrong, crowded, count, flights, small)


THROWERS = {LINK, YLINK, SAMUS, PEACH, SHEIK, NESS}  # The slowest.
# How many specials are over sooner once they hit you, and later: Raptor Boost's and Gerudo Dragon's landings, from the air.
TURNED = {True: 14, False: 2}
# The stages that don't have the room for a hit this far away.
TOO_SMALL = {("Yoshi's Story", ZELDA, "Din's Fire (side-B), full charge"), ("Yoshi's Story", NESS, 'PK Thunder (up-B), the ball'),
             *((stage, LINK, 'Bow (neutral-B), full charge')
               for stage in ("Yoshi's Story", 'Fountain of Dreams, 16', 'Fountain of Dreams, 28'))}


class SpecialTests(unittest.TestCase):
    """The CPU's specials: the event's buttons, and the game's own code for what they do."""

    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(9) as pool:
            cls.done = dict(pool.map(press_all, sorted((k for k in range(27) if k != 11), key=lambda k: k not in THROWERS)))

    def specials(self):
        for kind, (rows, *_) in self.done.items():
            for one in rows:
                yield (kind, one.hit[0], one.how), one

    def test_each_comes_out_with_its_hitbox(self):
        self.assertGreater(len(list(self.specials())), 160)
        for what, one in self.specials():
            if one.row['item']:
                self.assertTrue(one.touched, what)  # It really is as far away as you are, at some point,
                self.assertLessEqual(min(one.touched), one.latest + (spacing.LATE_TOUCH if one.sooner else 0), what)  # before the event stops waiting for it.
            else:  # One that looks for you first only does once it finds you.
                self.assertTrue({state for path in (one.plain, one.struck or ()) for _, _, state, *_ in path} & set(one.row['states']), what)

    def test_it_shields_as_soon_as_it_can(self):
        for what, one in self.specials():
            self.assertEqual(one.plain[-1][0], one.hit[3], what)
            self.assertEqual({n + left for n, *_, left in one.plain[:-1]}, {one.hit[3]}, what)

    def test_a_hit_puts_its_shield_off_by_its_hitlag(self):
        """But not a projectile's: only you freeze."""
        turned = Counter()
        for what, one in self.specials():
            if one.struck is None:
                self.assertTrue(one.row['item'] and one.latest >= one.hit[3] - 1, what)  # It only gets there after the shield's up.
                continue
            shield, more = one.sooner or one.hit[3], max(one.lag - 1, 0)  # Some are over sooner once they hit you.
            if one.sooner is not None and one.sooner != one.hit[3]:
                turned[one.sooner < one.hit[3]] += 1
            self.assertEqual(one.struck[-1][0], shield + more, what)
            hit_at = next((n for (n, count, *_), (_, after, *_) in zip(one.struck, one.struck[1:]) if count == after), one.on)
            self.assertEqual({n + left for n, *_, left in one.struck[:-1] if n > hit_at}, {shield + more}, what)
        self.assertEqual(turned, TURNED)

    def test_a_counter_or_a_toad_goes_off_by_itself(self):
        self.assertEqual({(kind, one.row['move'].split(' (')[0]) for (kind, *_), one in self.specials() if one.provoked},
                         {(MARTH, 'Counter'), (PEACH, 'Toad')})

    def test_the_event_and_the_game_agree_on_where_things_are(self):
        p = Event()
        self.assertEqual([p.call('TestOffset', i) for i in range(6)],
                         [special_flight.SHIELD_HIT, special_flight.HIT_FROM, *(special_flight.CHARGES[k][0] for k in (DK, SAMUS, MEWTWO)),
                          special_flight.STICKS[0]])

    def test_a_hopped_neutral_b_still_faces_you(self):
        """Within 20 frames of moving the stick, a neutral B in the air can turn it around (ftCo_SpecialAir_CheckInput).
        The event's has been still for longer than that, which is how Presser starts too."""
        cpu = Presser(GANON)
        cpu.stand()
        common = struct.unpack('>I', cpu.uc.mem_read(sim.COMMON_POINTER, 4))[0]
        window = struct.unpack('>i', cpu.uc.mem_read(common + 0x224, 4))[0]
        self.assertEqual(window, 20)
        for _ in range(20):
            e, still = Event(cpu=GANON, saved_for=GANON), 0
            e.frame()
            while e.info(PHASE) != ATTACKING:
                self.assertEqual(e.buttons()[1:3], (0, 0))
                still += 1
                e.frame()
            self.assertGreater(still, window)
        for stick, facing in ((0xFE, 1), (0, -1)):
            cpu.stand()
            cpu.put(recovery_sim.AIR, 1, '>I')
            cpu.uc.mem_write(sim.FIGHTER + 0x676, bytes([stick]))
            cpu.press(special_flight.sim.B)
            cpu.call(recovery_sim.INPUT, sim.GOBJ)
            cpu.call(0x8009665C, sim.GOBJ)
            self.assertEqual(cpu.get(recovery_sim.FACING), facing)

    def test_the_room_it_asks_for_is_the_room_it_takes(self):
        for (kind, name, how), one in self.specials():
            _, _, far, top, _, _ = how
            path = [(x, low) for *_, x, _, low, _ in self.done[kind][4][how][:-1]]
            peak = max(y for _, y in path)
            self.assertTrue(peak <= 3 if not top else top - 1 <= peak <= top or one.thrown and peak <= top, (kind, name, top, peak))
            self.assertTrue(far - 1 <= max(x for x, _ in path) <= far + .05, (kind, name, far))  # It's rounded to a tenth.

    def test_it_never_lands_on_a_platform_or_leaves_the_stage(self):
        nowhere = set()
        small = set()
        for kind, (_, wrong, crowded, count, _, tight) in self.done.items():
            self.assertEqual(wrong, [], (kind, count))
            nowhere |= {(kind, name) for name, *_ in crowded}
            small |= tight
        # Roy's late up-B hit, from far enough away that he comes down over the top platform or a side one, Jigglypuff's
        # Rollouts from several jumps up, the ball of a PK Thunder on its way around, and an Illusion that ends on a slope.
        fountain = 'Fountain of Dreams, 16', 'Fountain of Dreams, 28'
        self.assertEqual(nowhere, {(ROY, 'Battlefield'), (FOX, "Yoshi's Story"), (PUFF, "Yoshi's Story"),
                                   *((kind, stage) for kind in (PUFF, NESS) for stage in fountain)})
        self.assertEqual(small, TOO_SMALL)

    def test_hitting_it_before_its_b_is_too_early(self):
        p = Probe()
        index, at = next((i, inputs[1][1]) for i, h in enumerate(p.hits(KIRBY)) if h[9] == KINDS['CC_SPECIAL'] and p.ready(h, FOX)
                         for inputs in p.special(h[1])[:1] if inputs[0][0] == 0 and inputs[1][1] > 5)
        for n, line in ((at, ('', 'Too Early, Before It Hit')), (at + 1, ('Missed You', '4f Left'))):
            e = Event(cpu=KIRBY, saved_for=KIRBY, hit=index)
            e.attack()
            self.assertEqual(e.buttons()[0], X)
            for i in range(1, n):
                e.fly(JUMP, 1, i, 5, 0, 0, 0, 0)
            e.call('TestHitCPU', DAMAGE)
            e.fly(DAMAGE, 1, 1, 5, 0, 0, 0, 0)
            self.assertEqual((e.lines()[2], e.lines()[3][-4:]), (line[0], line[1][-4:]))

    def test_landing_early_is_a_shield_that_early(self):
        p = Probe()
        index = next(i for i, h in enumerate(p.hits(MARTH)) if h[9] == KINDS['CC_SPECIAL'] and p.ready(h, FOX) and h[2] == 367)
        e = Event(hit=index)
        e.attack()
        for n in range(1, 30):
            e.fly(367 if n < 20 else 43, n < 20, n, 0, 0, 0, 0, 0)
            self.assertEqual(e.buttons()[0], L)
        e.fly(GUARDON, 0, 0, 0, 0, 0, 0, 0)
        self.assertEqual((e.info(SHIELD_IN), e.info(PHASE)), (-1, ATTACKING))  # It went up a frame ago.
        e.fly(GUARDSETOFF, 0, 1, 0, 0, 0, 0, 0)
        self.assertEqual(e.lines()[3], '2f Late')


class ThrowerTests(unittest.TestCase):
    """scripts/item_flight.py, which has the game's own item code throw what a special does."""

    @staticmethod
    def spots(cpu, *inputs):
        cpu.attempt([special_flight.Input(*one) for one in inputs])
        return {n: shots[0].now[:2] for n, shots in enumerate(cpu.shots) if any(not one.done for one in shots)}

    def test_a_fireball_bounces_and_is_gone_once_it_hits(self):
        mario = item_flight.Thrower(0)
        path = self.spots(mario, (0, 0, 'N'))
        self.assertEqual(min(path) + 1, 14)  # As every frame data page has it.
        heights = [path[n][1] for n in sorted(path)]
        lows = [b for a, b, c in zip(heights, heights[1:], heights[2:]) if a > b <= c]
        self.assertGreaterEqual(len(lows), 2)
        self.assertGreater(min(heights), 0)
        self.assertEqual(self.spots(mario, (0, 0, 'N')), path)  # Nothing's left over from the last one.
        shot, on = mario.shots[min(path) + 5][0], min(path) + 5
        self.assertEqual((shot.hit[0], shot.fresh, mario.shots[min(path)][0].fresh), (6, False, True))
        mario.strike = on, shot.item, shot.id, shot.hit[0]
        self.assertEqual(max(self.spots(mario, (0, 0, 'N'))), on)

    def test_a_missile_goes_for_whoever_is_there(self):
        samus, ends = item_flight.Thrower(SAMUS), []
        for target in ((60, 40), None, (60, 2)):
            samus.target = target
            path = self.spots(samus, (0, 0, special_flight.EASED))
            ends.append(next(y for n, (x, y) in sorted(path.items()) if x > 55))
        self.assertEqual(ends, sorted(ends, reverse=True))
        self.assertGreater(ends[0], ends[1] + 5)
        self.assertLess(ends[2], ends[1] - 5)

    def test_each_sausage_goes_its_own_way(self):
        gaw, ends = item_flight.Thrower(GAW), set()
        for which in range(1, 6):
            path = self.spots(gaw, (0, 0, 'N'), (which, which, special_flight.ROLL))
            self.assertEqual(path, self.spots(gaw, (0, 0, 'N'), (which, which, special_flight.ROLL)))
            ends.add(tuple(round(v, 1) for v in path[max(path)]))
        self.assertEqual(len(ends), 5)

    def test_the_game_throws_the_sausage_the_event_asks_for(self):
        """GnW Chef.asm, where the game takes one of the sausages it can be this time."""
        m, left, variables, rng = NativeMachine(), 0x80400000, 0x80400100, 0x80400200
        m.install_hook(0x8014E5F8, 0x80620000)
        m.cpu.mem_write(left, struct.pack('>3I', 1, 3, 4))
        for at, there in ((0x803D7054, variables), (variables + 0x10, rng)):  # EventVars_Ptr.
            m.cpu.mem_write(at, struct.pack('>I', there))
        for asked in range(6):
            m.cpu.mem_write(rng, bytes((7, 7, 7, 7, 7, asked)))
            for at, random in enumerate((1, 3, 4)):
                m.call(0x8014E5F8, left, 4 * at, stop=0x8014E5FC)
                self.assertEqual(m.cpu.reg_read(sim.UC_PPC_REG_0 + 5), asked - 1 if asked else random)


class ProjectileTests(unittest.TestCase):
    """What the event does for a projectile, which can get to you long after the CPU threw it."""

    @staticmethod
    def find(kind, name, ready=FOX):
        p = Probe()
        return next(i for i, h in enumerate(p.hits(kind)) if name in h[0] and p.ready(h, ready)), p

    def late(self):
        """One that hits after its shield's up: (its index, its hit, the last frame it hits on)."""
        p = Probe()
        for kind in sorted(THROWERS):
            for i, h in enumerate(p.hits(kind)):
                if h[9] == KINDS['CC_PROJECTILE'] and p.ready(h, FOX) and p.latest(h[1]) > h[3] + 5:
                    return kind, i, h, p.latest(h[1])
        raise AssertionError('none do')

    def test_a_new_attempt_clears_what_the_last_one_left(self):
        e = Event()
        for count, left in ((3, 0), (4, 1), (0, 0)):  # The fourth is one the game won't let go of.
            e.call('TestItems', count)
            self.assertEqual(e.info(ITEMS), count)
            e.call('TestGun')  # One's your blaster, which the game has to put away first.
            e.frame(LEFT)  # Your other side.
            e.frame()
            self.assertEqual((e.info(ITEMS), e.call('TestGunLost')), (left, 0))

    def fly_past(self, e, shield, until):
        """The CPU throws it, shields when it can, and you stay out of the way. Returns the frame the attempt ends on."""
        e.attack()
        for n in range(1, until):
            e.fly(341 if n < shield else GUARDON, 0, n, 0, 0, 0, 0, 0)
            if e.info(PHASE) == DONE:
                return n
        return None

    def test_it_waits_for_one_that_is_still_on_its_way(self):
        kind, index, hit, latest = self.late()
        e = Event(cpu=kind, saved_for=kind, hit=index)
        ended = self.fly_past(e, hit[3], latest + 200)
        self.assertGreater(ended, latest)
        self.assertEqual(e.lines()[2], 'Missed You')

    def test_one_that_hits_after_its_shield_is_up_leaves_no_punish(self):
        kind, index, hit, latest = self.late()
        e = Event(cpu=kind, saved_for=kind, hit=index)
        self.assertIsNone(self.fly_past(e, hit[3], latest))
        e.call('TestHitYou', hit[8], 4, 0, SQUATWAIT, DAMAGE, 0)
        for n in range(20):
            e.fly(GUARDON, 0, n, 0, 0, 0, 0, 0)
        e.call('TestYou', WAIT, 0, 0)
        for n in range(20, 30):
            e.fly(GUARDON, 0, n, 0, 0, 0, 0, 0)
        self.assertEqual((e.info(PHASE), e.lines()[3]), (DONE, "Can't, CPU Acts First"))

    def test_landing_on_a_platform_says_so(self):
        index, _ = self.find(PUFF, 'Rollout (neutral-B), air, full')
        for height, line in ((27.2, 'Missed You, On a Platform'), (0, 'Missed You')):
            e = Event(cpu=PUFF, saved_for=PUFF, hit=index)
            e.attack()
            for n in range(1, 700):
                e.fly(358 if n < 280 else GUARDON, int(n < 120), n, 30 if n < 120 else height, 0, 0, 0, 0)
                if e.info(PHASE) == DONE:
                    break
            self.assertEqual((e.info(PHASE), e.lines()[2]), (DONE, line))

    def test_a_stage_without_the_room_says_so_and_picks_another(self):
        index, p = self.find(ZELDA, "Din's Fire")
        apart = abs(p.spacing(p.hits(ZELDA)[index][1])[FOX]) * UNIT
        e = Event(cpu=ZELDA, saved_for=ZELDA, hit=index)
        self.assertEqual((e.info(PICK), e.info(CROWDED)), (index, 0))
        for half, fits in ((apart / 2 + 6, True), (apart / 2 + 4, False)):  # It keeps you both 5 from the edge.
            e.call('TestFloor', 0, *(round(v * 1000) for v in (-half, 0, half, 0)), 0)
            e.call('TestPlace', index, FOX, 1)
            self.assertEqual(bool(e.info(READY_HERE)), fits)
        e.call('TestOpen')
        self.assertEqual(e.text(e.call('TestText', MoveSelectionTests.DESC, 0)), 'This stage is too small for it.')
        e.call('TestMenu', A)
        self.assertEqual((e.info(TABLE_OPEN), e.info(WRITES)), (1, 0))

    def test_the_ones_that_can_never_be_done_say_why(self):
        for kind, name, why in ((ZELDA, 'reappearing', 'The game turns this off before it can hit.'),
                                (YOSHI, 'Egg Roll', 'The front of the egg always hits you first.'),
                                (POPO, 'Nana', "It needs the CPU's Nana, who sits this out."),
                                (NESS, 'PK Fire', 'It only comes out once the spark has hit you.')):
            p = Probe()
            codes = {h[1]: i for i, h in enumerate(p.hits(kind)) if h[1] in (CC_NANA, CC_CLEARED, CC_FOLLOWS, CC_FRONT)}
            self.assertTrue(codes, kind)
            e = Event(cpu=kind, saved_for=kind)
            e.call('TestOpen')
            seen = set()
            for _ in p.hits(kind):
                e.call('TestMenu', DDOWN)
                if e.hits(kind)[e.info(CURSOR)][1] in codes:
                    seen.add(e.text(e.call('TestText', MoveSelectionTests.DESC, 0)))
            self.assertEqual(seen, {why}, name)


class AerialTests(unittest.TestCase):
    """The CPU's aerials: the event's buttons, and the game's own code for what they do."""

    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(9) as pool:
            cls.flown = dict(pool.map(fly_all, [k for k in range(27) if k != 11]))

    def test_it_never_hops_into_a_platform(self):
        for kind, (_, wrong, count) in self.flown.items():
            self.assertGreater(count, 50, kind)
            self.assertEqual(wrong, [], kind)

    def flights(self):
        for kind, (rows, _, _) in self.flown.items():
            self.assertTrue(rows, kind)
            for row in rows:
                yield (kind, *row)

    def test_each_starts_and_lands_on_its_frames(self):
        iso, co = spacing.open_iso(str(ISO))
        for kind, hit, (full, start, fast, land), seen, _ in self.flights():
            what = kind, hit[0], (full, start, fast, land)
            ft = spacing.Fighter(iso, jump_tops.CAST[kind], kind, co)
            state = {347: 65, 348: 67, 349: 68}.get(hit[2], hit[2])
            heights = spacing.Aerial(ft, co, state).hop(full, start, fast)
            for _, count, now, y, falling, _ in seen:
                if 0 < count <= land and now in (JUMP, 29, hit[2]):  # y is from the frame before.
                    self.assertAlmostEqual(y, heights[count - 1], delta=NEAR, msg=what)
                    self.assertEqual(falling, int(0 < fast < count), what)
            self.assertEqual(next(count for _, count, now, *_ in seen if now == hit[2]), start + 1, what)  # Seen a frame later.
            self.assertEqual(max(count for _, count, *_ in seen), land, what)

    def test_it_l_cancels_and_shields_as_soon_as_it_can(self):
        for kind, hit, timing, seen, _ in self.flights():
            what, last = (kind, hit[0], timing), seen[-1]
            touched = next(n for n, count, now, *_ in seen if count == timing[3])
            self.assertEqual(last[0] - touched, hit[3], what)
            # The event's count says so from the start.
            self.assertEqual({n + left for n, _, _, _, _, left in seen if left > 0}, {last[0]}, what)

    def test_a_hit_puts_the_landing_off_by_its_hitlag(self):
        for kind, hit, timing, seen, struck in self.flights():
            what, bounced = (kind, hit[0], timing), kind in (LINK, YLINK) and hit[2] == 69
            late = struck[-1][0] - seen[-1][0]
            if not bounced:
                self.assertEqual(late, 6, what)
                self.assertEqual({n + left for n, _, _, _, _, left in struck if left > 0 and n > seen[-1][0] - hit[3] - 1},
                                 {struck[-1][0]}, what)
                continue
            # A bounce, which it counts from where they are.
            self.assertGreater(late, 20, what)
            off = [abs(n + left - struck[-1][0]) for n, count, _, _, _, left in struck if left > 0 and count >= timing[3] - 1]
            self.assertLessEqual(max(off), 3, what)


class HopTests(unittest.TestCase):
    """An aerial's attempt, with the CPU where the game has it on each frame (AerialTests)."""

    @classmethod
    def setUpClass(cls):
        p = Probe()
        cls.hit = next(i for i, h in enumerate(p.hits(MARTH)) if h[2] == 66 and p.ready(h, FOX))  # A forward air.
        cls.timing = p.aerial(p.hits(MARTH)[cls.hit][1])
        iso, co = spacing.open_iso(str(ISO))
        ft = spacing.Fighter(iso, jump_tops.CAST[MARTH], MARTH, co)
        common = moves.u32(ft.body, ft.ftdata)
        cls.attributes, cls.squat = bytes(ft.body[common:common + 0x184]), int(moves.f32(ft.body, common + 0x38))
        cls.heights = [0., *spacing.Aerial(ft, co, 66).hop(*cls.timing[:3])]

    def setUp(self):
        self.e = self.event(self.hit)

    def event(self, hit):
        e = Event(hit=hit)
        e.weigh(self.attributes)
        return e

    def frames(self):
        """Attack, then yield (frames in the air, frames landed) for each."""
        e, y, (_, start, _, land) = self.e, self.heights, self.timing
        e.attack()
        for n in range(1, self.squat):
            e.fly(KNEEBEND, 0, n, 0, 0, 0, 0, 0)
            yield 0, 0
        for k in range(1, land + 1):
            e.fly(JUMP if k <= start else 66, 1, k if k <= start else k - start, y[k], y[k] - y[k - 1] if k > 1 else y[2], 0, 0, 0)
            yield k, 0
        for n in range(1, e.pick()[3]):
            e.fly(71, 0, n, 0, 0, 0, 0, 0)
            yield land, n

    def until(self, air, landed=0, take=None):
        for at in self.frames():
            if take and at == (take, 0):
                self.e.call('TestHitYou', self.e.pick()[8], 1, 1, SQUATWAIT, DAMAGE, 0)
            if at == (air, landed):
                return
        raise AssertionError('it never got there')

    def strike(self):
        self.e.call('TestHitCPU', DAMAGE)
        self.e.fly(DAMAGE, 1, 1, 5, 0, 0, 0, 0)

    def test_hitting_it_on_its_way_up_is_too_early(self):
        for air in (0, self.timing[1] - 1):
            self.setUp()
            self.until(air)
            self.strike()
            self.assertEqual((self.e.lines()[2:], self.e.info(PHASE)), (['', 'Too Early, Before It Hit'], DONE), air)

    def test_hitting_it_out_of_the_aerial_is_a_punish(self):
        self.until(self.timing[1] + 1)
        spare = self.e.info(SHIELD_IN) - 1
        self.assertGreater(spare, self.e.pick()[3])
        self.strike()
        self.assertEqual(self.e.lines()[2:], ['Missed You', f'{spare}f Left'])

    def test_its_landing_lag_is_what_you_punish(self):
        self.until(self.timing[3], self.e.pick()[3] - 4, take=self.timing[3] - 2)
        self.assertEqual(self.e.info(SHIELD_IN), 4)
        self.e.call('TestYou', WAIT, 0, 0)
        self.strike()
        self.assertEqual(self.e.lines()[2:], ['Stood', '3f Left'])

    def test_walking_under_a_platform_starts_over_if_it_would_land_on_it(self):
        self.assertLess(max(self.heights), 16)
        for hit, y, back in ((self.hit, 16, True), (self.hit, 27.2, False), (SMASH, 16, False)):
            e = self.event(hit)
            for i, line in enumerate(((-68.4, 0, 68.4, 0, 0), (20, y, 57.6, y, 1), (-57.6, y, -20, y, 1))):
                e.call('TestFloor', i, *(int(v * 1000) for v in line[:4]), line[4])
            e.call('TestPlace', hit, FOX, -1)
            spot = e.info(YOU_X)
            e.call('TestMove', -50000, 0)
            e.frame(count=50)
            self.assertEqual(e.info(YOU_X) == spot, back, (hit, y))


class NativeEntryTests(unittest.TestCase):
    def test_the_moves_with_their_own_code_start_with_it(self):
        p = Probe()
        want = {(NESS, 341): 0x80114C24, (GAW, 341): 0x8014C07C, (GAW, 342): 0x8014C1E8, (GAW, 345): 0x8014ADB8, (GAW, 346): 0x8014AA10,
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
