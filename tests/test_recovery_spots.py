"""Recovery Sweetspots' numbers: the special moves flown with the game's own code, and the table made from them.

python tests/test_recovery_spots.py -v
Runs scripts/move_sim.py against moves whose path is known another way (root motion read from the disc, and
arithmetic on the special attributes), then checks that src/recovery_spots.h's table and
src/upb_guides.h's up-B paths are what scripts/recovery_spots.py measures now. tests/recovery_spots_probe.c
then draws every character's with the production code, as PowerPC. It needs melee.iso at the repo root, build/Start.dol,
and unicorn in build/test-deps.
"""
import math
from pathlib import Path
import re
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/test-deps'))
sys.path.insert(0, str(ROOT / 'scripts'))
import fighter_move_data as f  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_spots as spots  # noqa: E402
from test_score_storage import NativeMachine  # noqa: E402
from unicorn import UC_HOOK_MEM_WRITE  # noqa: E402

ISO = ROOT / 'melee.iso'
ELF = ROOT / 'build/recovery-spots-test.elf'
FIFO = 0xCC008000
MOVES = spots.MOVES + ['RING', 'FARTHEST', 'WALLRIDE']
UP_B, SIDE_B, DOUBLE_JUMP, AIR_DODGE, GRAPPLE, DOWN_B, RING, FARTHEST, WALLRIDE = range(9)
SHADES = BLUE, RED = range(2)  # Recovery_Shades: yours, and your opponents'.
COLORS = {UP_B: 0x4682FFFF, SIDE_B: 0x46BEFFFF, DOUBLE_JUMP: 0x9BB4FFFF, AIR_DODGE: 0x50FFFFFF,
          GRAPPLE: 0xBEE1FFFF, DOWN_B: 0x0096C8FF, FARTHEST: 0x4682FFFF, WALLRIDE: 0x4682FFFF}  # The blues.
WHITE = 0xFFFFFFFF
dimmed = lambda color: int.from_bytes(bytes(c * 9 // 16 for c in color.to_bytes(4, 'big')[:3]) + b'\xff', 'big')  # noqa: E731
FOX, FALCON, DK, SAMUS, YOSHI, NESS, MARIO, NANA = 1, 2, 3, 13, 14, 8, 0, 11
LEGAL = 32, 31, 28, 3, 2  # Final Destination, and the other legal stages but Yoshi's Story, by external ID.
YOSHIS = 8
MARKS = {}
CENTER = lambda n: (0, 0)  # noqa: E731


def fighter(prefix):
    with open(ISO, 'rb') as iso:
        return sim.Sim(iso, prefix)


def measured():
    """Every character's marks (scripts/recovery_spots.py), measured once."""
    if not MARKS:
        MARKS.update(spots.measure(ISO))
    return MARKS


def peak(path):
    x, y, _ = max(path, key=lambda at: at[1])
    return x, y


@unittest.skipUnless(ISO.exists(), 'needs melee.iso')
class SimTest(unittest.TestCase):
    def test_root_motion_up_bs(self):
        """Falcon's, Ganondorf's and Game & Watch's up-Bs move with their animation from frame 1, unscaled."""
        for prefix, forward, rise in (('Ca', 11.9, 37.6), ('Gn', 13.2, 41.9), ('Gw', 9.1, 75.6)):
            with self.subTest(prefix):
                x, y = peak(fighter(prefix).fly('Hi', 250, CENTER))
                self.assertAlmostEqual(x, forward, delta=.06)
                self.assertAlmostEqual(y, rise, delta=.06)

    def test_sine_and_cosine(self):
        """The game's own, which need the constants it copies as it starts. Without them they were off by up to a
        third, and every move at an angle flew wrong."""
        gaw = fighter('Gw')
        up = peak(gaw.fly('Hi', 250, CENTER))
        for degrees in range(-180, 181, 15):
            for address, exact in ((0x803263D4, math.sin), (0x80326240, math.cos)):
                gaw.uc.reg_write(sim.UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', math.radians(degrees)))[0])
                gaw.call(address)
                got, = struct.unpack('>d', struct.pack('>Q', gaw.uc.reg_read(sim.UC_PPC_REG_FPR0 + 1)))
                self.assertAlmostEqual(got, exact(math.radians(degrees)), places=5)
        # So Game & Watch's up-B held in is his straight one, turned the 22.5 degrees it locks at.
        turn = math.radians(22.5)
        x, y = peak(gaw.fly('Hi', 250, spots.TOWARD))
        self.assertAlmostEqual(x, up[0] * math.cos(turn) + up[1] * math.sin(turn), delta=.1)
        self.assertAlmostEqual(y, up[1] * math.cos(turn) - up[0] * math.sin(turn), delta=.1)

    def test_screw_attack(self):
        """Samus's is physics alone: a launch speed against her gravity, so its rise is their arithmetic."""
        path = fighter('Ss').fly('Hi', 250, CENTER)
        speeds = [b[1] - a[1] for a, b in zip(path, path[1:])]
        rising = [v for v in speeds if v > 0]
        steps = {round(a - b, 3) for a, b in zip(rising[8:], rising[9:])}
        self.assertEqual(steps, {.066})

    def test_illusions(self):
        """Fox's side-B: 3 dash frames at its speed, then what the ending carries on (56.16 + 27.58)."""
        path = fighter('Fx').fly('S', 250, spots.TOWARD)
        self.assertAlmostEqual(path[-1][0], 83.7, delta=.3)

    def test_script_timing(self):
        """Donkey Kong's script loops before it lets go of his fall, and Luigi's uncharged flight has its own."""
        flags = lambda p, state: sim.script_flags(p.ft.body, p.ft.actions[p.ft.states[state]][2])  # noqa: E731
        self.assertEqual(flags(fighter('Dk'), 382)[0], (51, 0, 1))
        luigi = fighter('Lg')
        self.assertEqual(flags(luigi, 351), [(24, 0, 1)])
        self.assertEqual(flags(luigi, 353), [(4, 0, 1)])

    def test_a_grapples_chain_is_the_games(self):
        """it_802B9328 (Samus) and it_802A4BFC (the Links), a frame at a time, with the hand falling away from the
        head until it runs out: the same links out, in the same places."""
        links, attributes, ft, at, other, stub = (0x80700000 + i * 0x10000 for i in range(6))
        for prefix, loop, collision, length, out_of_chain in (('Ss', 0x802B9328, 0x802A3D90, 0x38, 3), ('Lk', 0x802A4BFC, 0x802A40D0, 0x30, 2),
                                                              ('Cl', 0x802A4BFC, 0x802A40D0, 0x30, 2)):
            for shake in (0., .95) if prefix == 'Ss' else (0.,):
                chain = spots.Chain(fighter(prefix).ft, prefix, lambda: shake)
                m = NativeMachine()
                write, read = m.cpu.mem_write, m.cpu.mem_read
                pointer = lambda to: struct.pack('>I', to)  # noqa: E731
                # The head hits nothing, and HSD_Randf is always `shake`.
                write(collision, struct.pack('>2I', 0x38600000, 0x4E800020))
                write(0x80380528, struct.pack('>3I', 0x3C600000 | stub >> 16, 0xC0230000, 0x4E800020))
                write(stub, struct.pack('>f', shake))
                total = chain.left + 1
                for i in range(total):  # Each one's the one ahead of it, then the next.
                    write(links + i * 0x200, pointer(links + (i - 1) * 0x200 if i else 0) + pointer(links + (i + 1) * 0x200 if i + 1 < total else 0))
                write(attributes + length, struct.pack('>2f', chain.length, chain.length))
                write(ft + 0xE0, pointer(1))
                for offset in (0x10C, 0x2238, 0x223C, 0x2240):
                    write(ft + offset, pointer(other))
                write(other + 4, pointer(other))
                write(other + 0x2C, pointer(other + 0x1000))
                head, hand, fall = [10., 9.], [8., 9.], 0.
                write(links + 0x14, struct.pack('>3f', head[0] - chain.speed, head[1], 0))
                write(links + 8, struct.pack('>3f', chain.speed, 0, 0))
                write(links + 0x2C, b'\x80')
                for frame in range(40):
                    write(at, struct.pack('>3f', *hand, 0))
                    native = m.call(loop, links, at, attributes, ft)
                    reaches = chain.reaches(tuple(head), tuple(hand))
                    with self.subTest(prefix=prefix, shake=shake, frame=frame):
                        self.assertEqual(native, 0 if reaches else out_of_chain)
                        if reaches:
                            self.assertEqual(sum(read(links + i * 0x200 + 0x2C, 1)[0] >> 7 for i in range(1, total)), len(chain.out))
                            for i, (x, y, _) in enumerate(chain.out):
                                got = struct.unpack('>2f', read(links + (i + 1) * 0x200 + 0x14, 8))
                                self.assertAlmostEqual(math.dist(got, (x, y)), 0, delta=.01)
                    if not reaches:
                        break
                    head[0] += chain.speed
                    fall = min(fall + .05, 1.4)
                    hand = [hand[0] + .7, hand[1] - fall]
                self.assertFalse(reaches)
                if prefix == 'Ss':  # Curved, so it covers a lot less than its 44.
                    self.assertLess(math.dist(head, hand), 36)

    def test_ness(self):
        """PK Thunder 2 slows from 3.6 by 0.072 a frame, so it goes 3.6 * 49 / 2."""
        travel, drop = spots.ness()
        self.assertAlmostEqual(travel, 88.2, delta=.01)
        self.assertGreater(drop, 0)


@unittest.skipUnless(ISO.exists(), 'needs melee.iso')
class TableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.marks = measured()

    def test_header_is_current(self):
        text = spots.HEADER.read_text(encoding='utf-8')
        self.assertIn(spots.table(self.marks), text, 'run python scripts/recovery_spots.py --write')

    def test_two_zip_lines_are_current(self):
        """Pikachu's and Pichu's second line: how far both zips go."""
        lines = spots.zip_lines()
        self.assertIn(spots.zip_table(lines), spots.GUIDES.read_text(encoding='utf-8'),
                      'run python scripts/recovery_spots.py --write')
        for line, apart in zip(lines, (38, 5)):
            self.assertEqual([angle for angle, *_ in line], list(range(90, -91, -4)))
            for angle, far, first, second in line:
                self.assertGreater(abs(spots.turn(first - second)), apart, angle)
                self.assertGreater(far, 90)  # The first zip alone goes 49.5, and Pichu's 35.2.
        # A narrow zip up toward the ledge and then one straight up is the farthest from some spots under it.
        self.assertIn((51, 90), [at[2:] for at in lines[0]])

    def test_up_b_paths_are_current(self):
        """UpB_Info's rise and forward at the peak and at the end, up and toward the stage."""
        names = {'MARIO': 'Mr', 'DRMARIO': 'Dr', 'LUIGI': 'Lg', 'MARTH': 'Ms', 'ROY': 'Fe', 'FALCON': 'Ca',
                 'GANONDORF': 'Gn', 'PEACH': 'Pe', 'KIRBY': 'Kb', 'SAMUS': 'Ss', 'GAW': 'Gw'}
        text = (ROOT / 'src/upb_guides.h').read_text(encoding='utf-8')
        rows = re.findall(r'\[FTKIND_(\w+)\]\s*= \{ \d+, \d+, GUIDE_PATH, 0, \{([^}]*)\}(?:, \{([^}]*)\})? \}', text)
        self.assertEqual(sorted(name for name, *_ in rows), sorted(names))
        for name, *paths in rows:
            for path, flown in zip(paths, spots.up_b_paths(fighter(names[name]))):
                with self.subTest(name=name, toward=path is paths[1]):
                    self.assertEqual(bool(path), flown is not None)
                    if not flown:
                        continue
                    x, y = peak(flown)
                    end_x, end_y, _ = flown[-1]
                    numbers = [float(v.strip().rstrip('f')) for v in path.split(',')]
                    for got, want in zip(numbers, (y, x, end_y, end_x)):
                        self.assertAlmostEqual(got, want, delta=.0501)

    def test_everyone_but_nana(self):
        self.assertEqual(sorted(self.marks), [k for k in range(27) if k != 11])
        for kind, rows in self.marks.items():
            moves = [m[0] for m in rows]
            self.assertEqual((moves.count('AIR_DODGE'), moves.count('DOUBLE_JUMP')), (1, 2), kind)  # Its line and the mark at the ledge.

    def test_marks_are_offstage(self):
        """None starts under the stage, and none is higher than an air dodge could still save."""
        for kind, rows in self.marks.items():
            for move, _, x0, y0, x1, y1 in rows:
                with self.subTest(kind=kind, move=move):
                    self.assertGreaterEqual(min(x0, x1), 0)
                    self.assertLess(max(y0, y1), 60)
                    self.assertGreater(min(y0, y1), -100)

    def test_farthest_up_b(self):
        """From the spot, it grabs aimed the way the arrow points, and from any farther out no angle does. From nearer the
        stage a flatter one wouldn't have: the shallowest the stick can aim up is what gets there. It's farther than
        the ring says, and than aiming at the ledge."""
        for kind, prefix, ring in ((1, 'Fx', 81.5), (22, 'Fc', 60.1)):
            mark, = (m for m in self.marks[kind] if m[0] == 'FARTHEST')
            _, dim, x0, y0, x1, y1 = mark
            angle = math.degrees(math.atan2(y1 - y0, x0 - x1))
            ft = fighter(prefix)
            box = spots.Box(ft)
            with self.subTest(prefix):
                self.assertEqual((dim, y0), (0, 0))
                self.assertGreater(x0, ring + box.reach / 2 + 15)
                self.assertTrue(16.8 <= angle < 20, angle)
                self.assertAlmostEqual(math.hypot(x1 - x0, y1 - y0), spots.ARROW, places=3)
                c = spots.air.attributes(ft.ft.archive)

                def grabs(out, up, aim):
                    """Flown there a frame at a time: whether the box, checked as he goes down, gets the ledge at (0, 0)."""
                    way = math.cos(math.radians(aim)), math.sin(math.radians(aim))
                    path = ft.fly('Hi', 150, lambda n: way if n <= spots.CHARGE else (1, 0))
                    (ax, ay, _), (bx, by, _) = path[-2:]
                    vx, vy = bx - ax, by - ay
                    for _ in range(40):  # Falling helpless, with the stick held in.
                        vy = max(vy - c['gravity'], -c['terminal'])
                        vx = min(vx + c['drift_mult'] + c['drift_base'], c['drift_max']) if vx < c['drift_max'] else max(vx - c['friction'], c['drift_max'])
                        bx, by = bx + vx, by + vy
                        path.append((bx, by, 0))
                    for (_, y, _), (x, now, state) in zip(path, path[1:]):
                        if now < y and state not in (354, 356) or (state == 356 and aim < 0):
                            if 0 <= out - x <= box.reach and up + now + box.top - box.height <= 0 <= up + y + box.top:
                                return True
                    return False
                self.assertTrue(grabs(x0, 0, angle))
                self.assertTrue(grabs(x0 - 1, 0, angle))
                for aim in (0, 17, 18, 19, 20, 23, 27, 35, 45, -17, -20):
                    self.assertFalse(grabs(x0 + 1, 0, aim), aim)
                self.assertFalse(grabs(x0 - 2, 0, 0))  # Straight forward falls short of it.

    def test_sink(self):
        """How far the charge drops them, which the kill line is a margin over, whatever they were doing."""
        for prefix, name in (('Fx', 'FOX'), ('Fc', 'FALCO')):
            ft = fighter(prefix)
            tall = float(re.search(rf'#define SINK_{name} (\S+)f', spots.HEADER.read_text(encoding='utf-8')).group(1))
            for velocity in ((0, 0), (.8, 0), (-.8, -2.8), (0, -3.4), (0, 2.5)):
                charge = ft.fly('Hi', spots.CHARGE, spots.UP, velocity=velocity)
                self.assertEqual({state for *_, state in charge}, {354})
                self.assertAlmostEqual(-min(y for _, y, _ in charge), tall, delta=.011)
            self.assertGreater(ft.fly('Hi', spots.CHARGE + 1, spots.UP)[-1][1], charge[-1][1])  # Then it goes up.

    def test_yoshis_wallride(self):
        """Only Fox's, just over the Xs and off the side of the wall. Its angle grabs from there and a while either way,
        from right beside the wall out to past the dot."""
        self.assertEqual([kind for kind, rows in self.marks.items() for m in rows if m[0] == 'WALLRIDE'], [1])
        mark, = (m for m in self.marks[1] if m[0] == 'WALLRIDE')
        _, dim, x0, y0, x1, y1 = mark
        up = round((y1 - y0) / spots.WALL_ARROW * 80)
        self.assertEqual((dim, up), (0, 70))
        self.assertAlmostEqual(math.hypot(x1 - x0, y1 - y0), spots.WALL_ARROW, places=3)
        line = -91 + 3.5 + 5.67 + 5.6  # The Xs' top, from the ledge.
        self.assertAlmostEqual(y0, line + 2, delta=.011)
        self.assertTrue(0 <= x1 < 1, x1)  # The tip's at the ledge's x, and the wall's never farther out than that.
        room = [y0 + d for d in (-3, -2, 0, 2, 3)]
        for out in (2, 4, x0, 20):
            self.assertEqual(spots.wall_grabs(up, room, out), room, out)
        self.assertEqual(spots.wall_grabs(up, [y0 - 6, y0 + 6]), [])
        # Falco doesn't go up that far from there, whichever way he aims.
        for aim in (70, 76, 80):
            self.assertEqual(spots.wall_grabs(aim, [y0], name='Falco'), [], aim)

    def test_side_b_shortens_evenly(self):
        for kind in (1, 22):  # Fox and Falco.
            bars = [m for m in self.marks[kind] if m[0] == 'SIDE_B']
            self.assertEqual([m[1] for m in bars], [1, 1, 1, 0])
            steps = [b[2] - a[2] for a, b in zip(bars, bars[1:])]
            for step in steps:
                self.assertAlmostEqual(step, steps[0], places=3)
            self.assertEqual(len({m[3] for m in bars}), 1)


def build(source='tests/recovery_spots_probe.c'):
    compiler = Path('C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe')
    subprocess.run([
        str(compiler) if compiler.exists() else 'powerpc-eabi-gcc', '-O2', '-w',
        '-ffreestanding', '-fno-builtin', '-msdata=none', '-mcpu=750', '-nostdlib',
        '-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all',
        source, '-o', str(ELF)
    ], cwd=ROOT, check=True)


FIXTURES, OFFSETS = {}, {}


def fixtures():
    """{internal kind: (its special attributes, its ledge-grab box's width, y offset and height)}, read once."""
    if not FIXTURES:
        for kind, (prefix, _) in enumerate(spots.r.CAST):
            if prefix != 'Nn':
                ft = fighter(prefix).ft
                data = next(at for name, at in f.archive(ft.archive)[1].items() if name.startswith('ftData'))
                special, coll = (struct.unpack_from('>I', ft.body, data + at)[0] for at in (4, 0x44))
                FIXTURES[kind] = ft.body[special:special + 0x200], struct.unpack_from('>3f', ft.body, coll + 0x10)
    return FIXTURES


def offsets():
    """FighterData's offsets of what RecoverySpots_Draw reads."""
    if not OFFSETS:
        machine = Machine()
        names = ('special_attributes', 'scale', 'width', 'y_offset', 'height', 'kind')
        OFFSETS.update({name: machine.fn('TestOffset', i) for i, name in enumerate(names)})
        assert OFFSETS['kind'] == 4
    return OFFSETS


class Machine(NativeMachine):
    def __init__(self):
        super().__init__()
        elf = ELF.read_bytes()
        offset = struct.unpack_from('>I', elf, 0x20)[0]
        stride, count = struct.unpack_from('>HH', elf, 0x2E)
        sections = [struct.unpack_from('>10I', elf, offset + i * stride) for i in range(count)]
        self.symbols = {}
        for _, kind, flags, address, at, size, link, _, _, entry in sections:
            if flags & 2 and size and kind != 8:
                self.cpu.mem_write(address, elf[at:at + size])
            if kind == 2:
                strings = sections[link]
                names = elf[strings[4]:strings[4] + strings[5]]
                for index in range(0, size, entry):
                    name, value, *_ = struct.unpack_from('>IIIBBH', elf, at + index)
                    self.symbols[names[name:].split(b'\0', 1)[0].decode()] = value
        self.writes = []
        self.cpu.mem_map(FIFO & ~0xFFF, 0x1000)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda cpu, access, at, size, value, data: self.writes.append(
            value & ((1 << size * 8) - 1)), begin=FIFO, end=FIFO + 3)
        self.fn('TestInit')
        for kind, (attributes, box) in fixtures().items():
            self.cpu.mem_write(self.fn('TestAttributes', kind), attributes)
            self.cpu.mem_write(self.fn('TestBox', kind), struct.pack('>3f', *box))

    def fn(self, name, *args):
        return self.call(self.symbols[name], *args, count=4000000)

    def draw(self, kind, outward=1, plain=False, skip=0, shades=BLUE, stage=32):
        """One character's marks at a ledge at (100, 0) (or (-100, 0)), as (vertices, shape, width, no_depth) a batch,
        each vertex (x out from the ledge, y, color)."""
        self.fn('TestStage', stage)
        self.writes.clear()
        return self.batches(self.fn('TestDraw', kind, outward & 0xFFFFFFFF, shades, plain, skip), outward, 100)

    def kill_line(self, kind, left, right, bottom, shades=BLUE):
        """The kill line on a stage with those blast zones, as draw()'s batches but in the stage's own coordinates."""
        self.writes.clear()
        return self.batches(self.fn('TestDrawKillLine', kind, shades, *(round(v * 100) & 0xFFFFFFFF for v in (left, right, bottom))))

    def batches(self, count, outward=1, ledge=0):
        batches, at = [], 0
        for i in range(count):
            size, shape, width, on_top = (self.fn('TestStart', i, what) for what in range(4))
            vertices = []
            for _ in range(size):
                x, y, z, *color = self.writes[at:at + 7]
                x, y = (struct.unpack('>f', struct.pack('>I', v))[0] for v in (x, y))
                vertices.append(((x - ledge * outward) * outward, y, int.from_bytes(bytes(color), 'big')))
                at += 7
            batches.append((vertices, shape, width, on_top))
        assert at == len(self.writes), 'a batch had more or fewer vertices than it said'
        return batches


@unittest.skipUnless(ISO.exists(), 'needs melee.iso')
class DrawTest(unittest.TestCase):
    """RecoverySpots_Draw, with every character's grab box and attributes from the disc."""
    @classmethod
    def setUpClass(cls):
        build()
        cls.marks = measured()

    def setUp(self):
        self.m = Machine()

    def rows(self, kind):
        return [(MOVES.index(m), dim, *(round(v * 10) / 10 for v in at)) for m, dim, *at in self.marks[kind]]

    def test_every_mark_of_the_table_is_drawn_where_it_says(self):
        for kind in self.marks:
            batches = self.m.draw(kind, stage=YOSHIS)
            if kind in (1, 22):
                farthest = next(at for at in self.rows(kind) if at[0] == FARTHEST)
                self.assertTrue([1 for vertices, shape, *_ in batches if shape == 0xB8 and len(vertices) == 1
                                 and all(abs(a - b) < .02 for a, b in zip(vertices[0], farthest[2:4]))])  # Its dot.
            for move, dim, x0, y0, x1, y1 in self.rows(kind):
                if move == RING:
                    continue
                color = dimmed(COLORS[move]) if dim else COLORS[move]
                with self.subTest(kind=kind, move=MOVES[move], dim=dim):
                    found = False
                    for vertices, shape, *_ in batches:
                        if len(vertices) < 2 or {c for *_, c in vertices} != {color}:
                            continue
                        (ax, ay, _), (bx, by, _) = vertices[0], vertices[-1]
                        apart = .5 if move == DOWN_B else 0
                        ends = sorted(((ax, ay), (bx, by)))
                        want = sorted(((x0, y0), (x1, y1)))
                        # upb_guides.h's paths and X are each rounded, so theirs are within a tenth and a bit.
                        if all(abs(g - w) < (.16 if move == UP_B else .02) + (apart if i else 0) for got, at in zip(ends, want)
                               for i, (g, w) in enumerate(zip(got, at))):
                            found = True
                    self.assertTrue(found, (x0, y0, x1, y1))

    def test_both_ledges_mirror(self):
        for kind in self.marks:
            right, left = self.m.draw(kind, 1), self.m.draw(kind, -1)
            key = lambda batches: sorted((round(x, 1), round(y, 1), c) for b in batches for x, y, c in b[0])  # noqa: E731
            with self.subTest(kind=kind):
                for a, b in zip(key(right), key(left)):
                    self.assertAlmostEqual(a[0], b[0], delta=.11)
                self.assertEqual(len(key(right)), len(key(left)))

    def test_plain_leaves_out_the_dim_marks_and_the_x(self):
        for kind in self.marks:
            with self.subTest(kind=kind):
                batches = self.m.draw(kind, plain=True)
                self.assertTrue(batches)
                rows = self.rows(kind)
                want = {COLORS[UP_B if m in (RING, FARTHEST) else m] for m, d, *_ in rows if not d}
                want |= {dimmed(COLORS[GRAPPLE])} if any(m == GRAPPLE and d for m, d, *_ in rows) else set()
                colors = {c for b in batches for *_, c in b[0]}
                self.assertLessEqual(want, colors)
                self.assertLessEqual(colors, want | {COLORS[UP_B]})  # upb_guides.h's ups aren't all in the table.
                self.assertLessEqual(len(batches), len(self.m.draw(kind)))

    def test_yours_and_your_opponents_have_shades_of_their_own_color(self):
        """All six moves apart from each other, every one nearer its own hue than the other's, and none of them dark."""
        import colorsys
        hue = {}
        for shades in SHADES:
            colors = [self.m.fn('TestShade', shades, move) & 0xFFFFFFFF for move in range(6)]
            rgb = [[c >> at & 0xFF for at in (24, 16, 8)] for c in colors]
            self.assertTrue(all(c & 0xFF == 0xFF and max(part) >= 0x82 for c, part in zip(colors, rgb)), shades)
            for i, a in enumerate(rgb):
                for b in rgb[:i]:
                    self.assertGreater(sum(abs(x - y) for x, y in zip(a, b)), 25, (shades, a, b))
            hue[shades] = [colorsys.rgb_to_hsv(*(v / 255 for v in part))[0] * 360 for part in rgb]
        self.assertEqual([self.m.fn('TestShade', BLUE, move) & 0xFFFFFFFF for move in range(6)], [COLORS[move] for move in range(6)])
        away = lambda a, b: abs((a - b + 180) % 360 - 180)  # noqa: E731
        middle = {RED: 0, BLUE: 205}
        for shades, at in middle.items():
            for value in hue[shades]:
                self.assertEqual(min(middle, key=lambda other: away(middle[other], value)), shades, (shades, value, at))
        for kind in (1, 13):  # And drawn in them.
            for shades in SHADES:
                want = [self.m.fn('TestShade', shades, move) & 0xFFFFFFFF for move in range(6)]
                blue = self.m.draw(kind)
                swap = {**dict(zip(COLORS.values(), want)), **{dimmed(c): dimmed(w) for c, w in zip(COLORS.values(), want)}}
                self.assertEqual(self.m.draw(kind, shades=shades), [([(x, y, swap.get(c, c)) for x, y, c in b[0]], *b[1:]) for b in blue])

    def test_the_farthest_up_bs_arrowhead(self):
        """Two short lines back from its end, either side of the way it points, at both ledges."""
        for kind in (1, 22):
            _, _, x0, y0, x1, y1 = next(at for at in self.rows(kind) if at[0] == FARTHEST)
            for outward in (1, -1):
                heads = [b[0] for b in self.m.draw(kind, outward, plain=True)
                         if len(b[0]) == 2 and math.dist(b[0][0][:2], (x1, y1)) < .02 and math.dist(b[0][1][:2], (x1, y1)) < 10]
                self.assertEqual(len(heads), 2)
                (ax, ay, _), (bx, by, _) = (h[1] for h in heads)
                middle = (ax + bx) / 2, (ay + by) / 2
                self.assertAlmostEqual(math.dist((ax, ay), (bx, by)), 6, delta=.05)
                self.assertAlmostEqual(math.dist(middle, (x1, y1)), 6, delta=.05)
                self.assertAlmostEqual(math.dist(middle, (x0, y0)) + 6, math.dist((x0, y0), (x1, y1)), delta=.05)  # On the line.

    def test_yoshis_wallride_is_only_on_yoshis_story(self):
        """A dot, a line and an arrowhead after the rest, in the up-B's shade, for an opponent's (plain) too."""
        _, _, x0, y0, x1, y1 = next(at for at in self.rows(1) if at[0] == WALLRIDE)
        for kind in self.marks:
            for outward in (1, -1):
                for plain in (False, True):
                    with self.subTest(kind=kind, outward=outward, plain=plain):
                        usual = self.m.draw(kind, outward, plain)
                        for stage in LEGAL:
                            self.assertEqual(self.m.draw(kind, outward, plain, stage=stage), usual)
                        yoshis = self.m.draw(kind, outward, plain, stage=YOSHIS)
                        self.assertEqual(yoshis[:len(usual)], usual)
                        added = yoshis[len(usual):]
                        self.assertEqual([(shape, len(v)) for v, shape, *_ in added],
                                         [(0xB8, 1), (0xA8, 2), (0xA8, 2), (0xA8, 2)] if kind == 1 else [])
                        for (vertices, *_), ends in zip(added, ([(x0, y0)], [(x0, y0), (x1, y1)], [(x1, y1)], [(x1, y1)])):
                            self.assertEqual({c for *_, c in vertices}, {COLORS[UP_B]})
                            for (x, y, _), end in zip(vertices, ends):
                                self.assertLess(math.dist((x, y), end), .02)

    def test_the_kill_line(self):
        """Fox's and Falco's rows of Xs from one side blast zone to the other: big ones up from the bottom one, then tiny
        ones up to the line, 5.6 over where he'd just make it."""
        for left, right, bottom in ((-224, 224, -108.8), (-175.7, 173.6, -91), (-198.75, 198.75, -146.25)):
            for kind, line in ((1, 5.67 + 5.6), (22, 6.04 + 5.6)):
                for shades in SHADES:
                    rows = self.m.kill_line(kind, left, right, bottom, shades)
                    self.assertEqual(len(rows), 2)
                    for drawn, size, step, low, thick in zip(rows, (8, 1.6), (24, 3.2), (bottom, bottom + line - 1.6), (24, 8)):
                        vertices, shape, width, on_top = drawn
                        self.assertEqual((shape, width, on_top), (0xA8, thick, 1))
                        self.assertEqual({c for *_, c in vertices}, {self.m.fn('TestShade', shades, UP_B) & 0xFFFFFFFF})
                        self.assertEqual(len(vertices), int((right - left) / step) * 4)
                        for i in range(0, len(vertices), 4):
                            (ax, ay, _), (bx, by, _), (cx, cy, _), (dx, dy, _) = vertices[i:i + 4]
                            self.assertAlmostEqual(ax, left + step * (i // 4) + (step - size) / 2, delta=.02)
                            for got, want in zip((ay, bx, by, cx, cy, dx, dy),
                                                 (low, ax + size, low + size, ax, low + size, ax + size, low)):
                                self.assertAlmostEqual(got, want, delta=.02)
                        self.assertTrue(left < vertices[0][0] and right - 2 * step < vertices[-1][0] < right)
                    self.assertLess(bottom + 8, bottom + line - 1.6)  # The rows don't touch.
        for kind in set(range(27)) - {1, 22}:
            self.assertEqual(self.m.kill_line(kind, -224, 224, -108.8), [])

    def test_the_x_shows_once_for_every_up_b_with_a_mark(self):
        for kind in self.marks:
            crosses = [b for b in self.m.draw(kind) if len(b[0]) == 4 and {c for *_, c in b[0]} == {WHITE}]
            with self.subTest(kind=kind):
                self.assertEqual(len(crosses), 0 if kind in (YOSHI, 15) else 1)  # Yoshi and Jigglypuff have none.

    def test_quick_attack_has_a_second_line_for_both_zips(self):
        table = spots.GUIDES.read_text(encoding='utf-8')
        for kind, name, y in ((12, 'Pikachu', -11), (23, 'Pichu', -6)):
            row = re.search(r'\{ // ' + name + r'\n([^}]*)\}', table).group(1)
            far = [int(v) / 10 for v in re.findall(r'\d+', row)]
            for plain in (False, True):
                with self.subTest(name=name, plain=plain):
                    found = [b for b in self.m.draw(kind, plain=plain) if len(b[0]) == len(far) == 46]
                    self.assertEqual(len(found), 1)
                    self.assertEqual({c for *_, c in found[0][0]}, {COLORS[UP_B]})
                    for i, (at, up, _) in enumerate(found[0][0]):
                        a = math.radians(90 - 4 * i)
                        self.assertAlmostEqual(at, 5.5 + far[i] * math.cos(a), delta=.01)
                        self.assertAlmostEqual(up, y + far[i] * math.sin(a), delta=.01)
        for kind in self.marks:  # Nobody else's up-B goes twice.
            if kind not in (12, 23):
                self.assertFalse([b for b in self.m.draw(kind) if b[1] == 0xB0 and len(b[0]) == 46], kind)

    def test_skipping_a_move(self):
        for move, lines in ((DOUBLE_JUMP, 2), (AIR_DODGE, 1)):
            batches = self.m.draw(YOSHI, skip=1 << move)
            self.assertNotIn(COLORS[move], {c for b in batches for *_, c in b[0]})
            self.assertEqual(len(batches), len(self.m.draw(YOSHI)) - lines)

    def test_nobody_past_the_cast(self):
        for kind in (27, 0xFFFFFFFF):
            self.assertEqual(self.m.draw(kind), [])

    def test_cost(self):
        """The most batches and vertices a character's two ledges take."""
        most = max((sum(len(b[0]) for b in self.m.draw(kind)), kind) for kind in self.marks)
        self.assertLess(most[0], 900, most)


if __name__ == '__main__':
    unittest.main()
