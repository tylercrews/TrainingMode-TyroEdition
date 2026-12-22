"""Execute the Knockback Trajectory Gecko code in a PowerPC emulator.

python scripts/build_knockback_trajectory_gecko.py
python tests/test_knockback_trajectory_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported) and build/Start.dol. The
natives the code calls are stubbed (the line check, mpCheckMultiple, and the ledge search as tests/test_kb_trajectory.py's
probe has it), and the fighters, the common data and the blast zones are laid out in memory where
the game keeps them; the GX FIFO writes are recorded, so this checks what the code asks the GPU to
draw, not the picture. Each scenario also runs through Training Mode's Knockback Trajectory
(tests/test_kb_trajectory.py's probe of src/kb_trajectory_game.c), whose fighter is copied into the
code's memory, and the code must draw exactly what it draws. With melee.iso at the repo root, the
hook and natives are checked against the disc.
"""
from pathlib import Path
import math
import random
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
sys.path.insert(0, str(ROOT / "tests"))
from unicorn import Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_HOOK_MEM_READ
from unicorn import ppc_const as reg
import test_kb_trajectory as kbt

FOLDER = ROOT / "slippi-gecko-codes/knockback-trajectory"
GCT, TEXT = FOLDER / "knockback-trajectory.gct", FOLDER / "knockback-trajectory.txt"
ISO = ROOT / "melee.iso"
HOOK, CALLER = 0x8002785C, 0x8016E870  # Audio_LoadStageAndCharAudio; StartMelee's call to it.
MARKER = HOOK + 12                     # Inside the stubbed native.
STOP, R13, FIFO = 0x80004000, 0x804DB6A0, 0xCC008000
GOBJ, CAMERA = 0x80E00000, 0x80D00000
FIGHTER_GOBJ, FIGHTER, FT_SIZE = 0x80C00000, 0x80900000, 0x2800
VANILLA_FIGHTER, FIGHTER_SLOTS = 0x23EC, 12
# ftCommonData (stc_ftcommon), with the probe's 0x1B0, 0x1BC and 0x204, and the stage
# (stc_stage) with its blast zones at 0x74.
COMMON_PTR, COMMON, STAGE = R13 - 0x514C, 0x80B30000, 0x8049E6C8
GX_LINES = 0xA8
NATIVES = {
    0x803901F0: 'GObj_Create', 0x8039069C: 'GObj_AddGXLink', 0x8003418C: 'Fighter_GetSubcharGObj',
    0x8000D5BC: 'sqrtf', 0x80051EC8: 'GrColl_RaycastMultiple',
    0x80044164: 'GrColl_SearchLedgeLeft', 0x800443C4: 'GrColl_SearchLedgeRight',
    0x80053ECC: 'GrColl_GetGroundLineEndLeft', 0x80053DA4: 'GrColl_GetGroundLineEndRight',
    0x8006F484: 'Fighter_GetCurrentAnimLength',
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm',
    0x80361A74: 'HSD_StateSetLineWidth', 0x8036199C: 'HSD_SetupRenderMode',
    0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt', 0x8033BF00: 'GXSetVtxDesc',
    0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
}
# The map's names for the natives the other codes' tests don't check.
MAP_NAMES = {HOOK: 'Audio_LoadStageAndCharAudio', 0x8000D5BC: 'sqrt'}
# A stand-in for the native from its second instruction: a frame and a marker.
NATIVE_REST = bytes.fromhex("90010004 9421FFF0 60000000 80010014 38210010 7C0803A6 4E800020")


def gpr(n):
    return getattr(reg, f"UC_PPC_REG_{n}")


def fpr(n):
    return getattr(reg, f"UC_PPC_REG_FPR{n}")


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def double(bits):
    return struct.unpack(">d", struct.pack(">Q", bits))[0]


def double_bits(value):
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def code_words():
    code = GCT.read_bytes()
    first, second = struct.unpack_from(">II", code, 8)
    assert first >> 24 == 0xC2 and 0x80000000 | (first & 0x1FFFFFF) == HOOK
    assert code[16 + second * 8:] == bytes.fromhex("F0000000 00000000"), "one C2 code"
    return bytearray(code[16:16 + second * 8])


class Machine:
    def __init__(self, allocation=0x81700000):
        self.cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.cpu.mem_map(0x80000000, 0x1800000)
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)  # Floating point on.
        self.cpu.reg_write(gpr(1), 0x817F0000)
        self.cpu.reg_write(gpr(2), 0x804DF9E0)
        self.cpu.reg_write(gpr(13), R13)
        self.cpu.mem_write(HOOK, bytes.fromhex("7C0802A6"))
        self.cpu.mem_write(HOOK + 4, NATIVE_REST)
        body = code_words()
        end = allocation + len(body) - 4
        struct.pack_into(">I", body, len(body) - 4, 0x48000000 | ((HOOK + 4 - end) & 0x3FFFFFC))
        self.cpu.mem_write(allocation, bytes(body))
        self.cpu.mem_write(HOOK, struct.pack(">I", 0x48000000 | ((allocation - HOOK) & 0x3FFFFFC)))
        self.allocation, self.size = allocation, len(body)
        self.created, self.fighters, self.stage_lines, self.ledges = GOBJ, {}, [], []
        self.lengths = {}
        self.calls, self.fifo, self.native_ran, self.gx = [], [], None, None
        self.w(COMMON_PTR, COMMON)
        for offset, value in ((0x1B0, kbt.BOUNCE), (0x1BC, kbt.KEEP), (0x204, kbt.DECAY)):
            self.w(COMMON + offset, value, "f")
        self.blast(*kbt.BLAST)
        for address in (MARKER, *NATIVES):  # Only where the stubs are: a hook on every instruction is slow.
            self.cpu.hook_add(UC_HOOK_CODE, self.native, begin=address, end=address)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.cpu.hook_add(UC_HOOK_MEM_READ, self.read, begin=FIGHTER, end=FIGHTER + FIGHTER_SLOTS * FT_SIZE - 1)

    def w(self, address, value, kind="I"):
        self.cpu.mem_write(address, struct.pack(">" + kind, value))

    def r(self, address, kind="I"):
        return struct.unpack(">" + kind, self.cpu.mem_read(address, struct.calcsize(kind)))[0]

    def blast(self, left, right, top, bottom):
        self.cpu.mem_write(STAGE + 0x74, struct.pack(">4f", left, right, top, bottom))

    def fighter(self, probe, ply=0, ms=0, present=True, length=29.0):
        """The probe's fighter in that slot, byte for byte but for its GObj, and its animation's length."""
        if not present:
            self.fighters.pop((ply, ms), None)
            return
        slot = ply * 2 + ms
        gobj, data = FIGHTER_GOBJ + slot * 0x100, FIGHTER + slot * FT_SIZE
        size = probe.info(kbt.FIGHTER_SIZE)
        assert size <= FT_SIZE
        self.cpu.mem_write(data, bytes(probe.cpu.mem_read(probe.fn("TestFighterData", ply, ms), size)))
        self.w(gobj + 0x2C, data)
        self.w(data, gobj)
        self.lengths[gobj] = length
        self.fighters[(ply, ms)] = gobj

    def native(self, cpu, address, size, _):
        args = tuple(cpu.reg_read(gpr(n)) for n in range(3, 10))
        if address == MARKER:
            self.native_ran = (args[0], len(self.calls))
            return
        name = NATIVES.get(address)
        if not name:
            return
        floats = [double(cpu.reg_read(fpr(n))) for n in range(1, 5)]
        self.calls.append((name, args, floats))
        # Clobber the volatile registers, cr0 and the volatile floats the way a real call may.
        for n in (0, 4, 5, 6, 7, 8, 9, 10, 11, 12):
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(fpr(n), 0x7FF8DEAD00000000 | n)
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        if name == 'GObj_Create':
            cpu.reg_write(gpr(3), self.created)
        elif name == 'GObj_AddGXLink':
            self.gx = args[1]
        elif name == 'Fighter_GetSubcharGObj':
            assert args[0] < 6 and args[1] < 2, 'port and subfighter in range'
            cpu.reg_write(gpr(3), self.fighters.get((args[0], args[1]), 0))
        elif name == 'sqrtf':
            cpu.reg_write(fpr(1), double_bits(f32(math.sqrt(floats[0]))))
        elif name == 'GrColl_RaycastMultiple':
            pos, line, kind, normal, checks = args[:5]
            hit = kbt.crossing(self.stage_lines, *floats, checks)
            if hit:
                if pos:
                    cpu.mem_write(pos, struct.pack(">3f", hit[0], hit[1], 0))
                if normal:
                    cpu.mem_write(normal, struct.pack(">3f", hit[2], hit[3], 0))
            cpu.reg_write(gpr(3), int(hit is not None))
        elif name.startswith('GrColl_SearchLedge'):
            read = lambda at, n: struct.unpack(f">{n}f", cpu.mem_read(args[0] + at, 4 * n))
            top, bottom, right, left = (read(0x84 + 8 * i, 2) for i in range(4))
            i = kbt.search(self.ledges, read(0x10, 2), read(4, 2), (top, bottom, left, right), read(0x54, 3),
                           name.endswith('Left'))
            if i is not None:
                self.w(args[1], i)
            cpu.reg_write(gpr(3), int(i is not None))
        elif name.startswith('GrColl_GetGroundLineEnd'):
            x, y, left = self.ledges[args[0]]
            assert left == name.endswith('Left')
            cpu.mem_write(args[1], struct.pack(">3f", x, y, 0))
        elif name == 'Fighter_GetCurrentAnimLength':
            cpu.reg_write(fpr(1), double_bits(self.lengths[args[0]]))
        elif name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), CAMERA)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def read(self, cpu, access, address, size, value, _):
        """Only m-ex's FighterData goes past VANILLA_FIGHTER bytes: Slippi's has nothing there."""
        assert (address - FIGHTER) % FT_SIZE + size <= VANILLA_FIGHTER, f'read past vanilla FighterData: {address:#x}'

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & (0xFFFFFFFF if size == 4 else 0xFF)))

    def named(self, name):
        return [args for called, args, _ in self.calls if called == name]

    def start(self, argument=255):
        """StartMelee's call to the hooked function, with an argument in r3."""
        self.calls = []
        self.cpu.reg_write(gpr(3), argument)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(HOOK, STOP, count=200000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP

    def run(self, function, *args):
        """Call function as the game calls a GObj callback, checking it keeps the nonvolatile
        registers and the stack."""
        saved = {n: 0x81000000 + n for n in range(14, 32)}
        saved_fpr = {n: double_bits(n + 0.25) for n in range(14, 32)}
        for n, value in saved.items():
            self.cpu.reg_write(gpr(n), value)
        for n, value in saved_fpr.items():
            self.cpu.reg_write(fpr(n), value)
        sp = self.cpu.reg_read(gpr(1))
        for n, value in enumerate(args, 3):
            self.cpu.reg_write(gpr(n), value)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(function, STOP, count=50000000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP
        assert self.cpu.reg_read(gpr(1)) == sp, 'stack restored'
        for n, value in saved.items():
            assert self.cpu.reg_read(gpr(n)) == value, f'r{n} preserved'
        for n, value in saved_fpr.items():
            assert self.cpu.reg_read(fpr(n)) == value, f'f{n} preserved'

    def draw(self, render_pass=0):
        """tests/test_kb_trajectory.py's Machine.draw: [(vertex count, shape, line width, no_depth,
        [(x, y, z, rgba)])]."""
        self.calls, self.fifo = [], []
        self.run(self.gx, GOBJ, render_pass)
        begins, widths, zmodes = self.named('GXBegin'), self.named('HSD_StateSetLineWidth'), self.named('HSD_StateSetZMode')
        assert len(widths) == len(zmodes) == len(begins)
        sizes = [size for size, _ in self.fifo]
        assert sizes == [4, 4, 4, 1, 1, 1, 1] * (len(sizes) // 7) and len(sizes) % 7 == 0
        words = [value for _, value in self.fifo]
        vertices = []
        for i in range(0, len(words), 7):
            x, y, z = struct.unpack(">3f", struct.pack(">3I", *words[i:i + 3]))
            vertices.append((x, y, z, tuple(words[i + 3:i + 7])))
        batches = []
        for (shape, fmt, count, *_), width, zmode in zip(begins, widths, zmodes):
            assert fmt == 0 and width[1] == 5
            batches.append((count, shape, width[0], int(zmode[:3] == (0, 7, 0)), vertices[:count]))
            vertices = vertices[count:]
        assert vertices == [], 'every vertex in a batch'
        return batches


def started(allocation=0x81700000):
    m = Machine(allocation)
    m.start()
    return m


class Training:
    """Training Mode's Knockback Trajectory, as tests/test_kb_trajectory.py runs it."""
    machine = None

    @classmethod
    def get(cls):
        """A fresh run: no fighters, no stage lines, the usual blast zones."""
        if cls.machine is None:
            kbt.build()
            cls.machine = kbt.Machine()
        m = cls.machine
        m.fn("TestInit")
        return m


class HookTests(unittest.TestCase):
    def test_runs_the_native_then_makes_the_overlays_object(self):
        for base in [0x80010000, 0x81700000]:
            with self.subTest(base=hex(base)):
                m = Machine(base)
                rng = random.Random(base)
                for i in range(14, 32):
                    m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                    m.cpu.reg_write(fpr(i), double_bits(i + 0.5))
                kept = [m.cpu.reg_read(gpr(i)) for i in [2, 13] + list(range(14, 32))]
                kept_fpr = [m.cpu.reg_read(fpr(i)) for i in range(14, 32)]
                sp = m.cpu.reg_read(gpr(1))
                m.start(255)
                # The whole native ran first, with its argument; then a draw on GX link 4, before
                # the fighters (5), and nothing kept between frames.
                self.assertEqual(m.native_ran, (255, 0))
                self.assertEqual([n for n, *_ in m.calls], ['GObj_Create', 'GObj_AddGXLink'])
                self.assertEqual(m.named('GObj_Create')[0][:3], (0, 7, 0))
                self.assertEqual(m.named('GObj_AddGXLink')[0][:4], (GOBJ, m.gx, 4, 0))
                self.assertTrue(base <= m.gx < base + m.size)
                self.assertEqual(m.cpu.reg_read(gpr(1)), sp)
                self.assertEqual([m.cpu.reg_read(gpr(i)) for i in [2, 13] + list(range(14, 32))], kept)
                self.assertEqual([m.cpu.reg_read(fpr(i)) for i in range(14, 32)], kept_fpr)
                # The next match gets its own object, with the relocation done once.
                first = m.gx
                m.start()
                self.assertEqual(m.gx, first)
                self.assertEqual(len(m.named('GObj_Create')), 1)

    def test_a_failed_object_adds_nothing_more(self):
        m = Machine()
        m.created = 0
        m.start()
        self.assertEqual([n for n, *_ in m.calls], ['GObj_Create'])
        self.assertEqual(m.native_ran, (255, 0))

    def test_the_hook_is_no_other_codes(self):
        taken = set()
        for text in (ROOT / 'slippi-gecko-codes').rglob('*.txt'):
            if text.parent == FOLDER:
                continue
            for line in text.read_text().splitlines():
                if re.fullmatch(r'(C[23]|0[46])[0-9A-F]{6} [0-9A-F]{8}', line):
                    taken.add(0x80000000 | (int(line[:8], 16) & 0x1FFFFFF))
        for asm in (ROOT / 'slippi-gecko-codes').rglob('*.asm'):
            match = re.search(r'inserted at ([0-9a-fA-F]{8})', asm.read_text())
            if match:
                taken.add(int(match[1], 16))
        self.assertGreater(len(taken), 30)
        self.assertFalse({HOOK, HOOK + 4} & taken)
        self.assertNotIn(HOOK, {0x8016E748, 0x8016E74C, 0x8016E904})  # Slippi's in StartMelee.

    def test_text_and_gct_hold_the_same_code(self):
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r'[0-9A-F]{8} [0-9A-F]{8}', line)]
        code = bytes.fromhex(''.join(words).replace(' ', ''))
        self.assertEqual(GCT.read_bytes(), bytes.fromhex("00D0C0DE 00D0C0DE") + code + bytes.fromhex("F0000000 00000000"))
        self.assertRegex(TEXT.read_text().splitlines()[0], r'^\$Knockback Trajectory v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$')

    def test_its_constants_are_training_modes(self):
        source = (FOLDER / 'overlay.c').read_text()
        game = (ROOT / 'src/kb_trajectory_game.c').read_text()

        def define(text, name):
            return int(re.search(rf'#define {name} (0x[0-9A-Fa-f]+|\d+)u?\b', text)[1], 0)
        self.assertEqual(define(source, 'LINE_WIDTH'), define(game, 'KBT_LINE_WIDTH'))
        self.assertEqual(define(source, 'LINE_ALPHA'), define(game, 'KBT_LINE_ALPHA'))
        tm = Training.get()
        self.assertEqual(define(source, 'STUN_COLOR'), tm.fn("TestPalette", tm.info(kbt.MAGENTA)))
        self.assertEqual(define(source, 'FREE_COLOR'), tm.fn("TestPalette", tm.info(kbt.RED)))


class SameAsTrainingModeTests(unittest.TestCase):
    """The same fighters and stage through Training Mode's overlay and the code: the same draw."""

    def assertSameDraw(self, got, want, label=''):
        self.assertEqual(len(got), len(want), label)
        for (count, shape, width, no_depth, vertices), (wcount, wshape, wwidth, wno_depth, wvertices) in zip(got, want):
            self.assertEqual((count, shape, width, no_depth), (wcount, wshape, wwidth, wno_depth), label)
            for (x, y, z, color), (wx, wy, wz, wcolor) in zip(vertices, wvertices):
                self.assertAlmostEqual(x, wx, delta=1e-3, msg=label)
                self.assertAlmostEqual(y, wy, delta=1e-3, msg=label)
                self.assertEqual((z, color), (wz, wcolor), label)

    def same(self, fighters, lines=(), blast=kbt.BLAST, label='', ledges=()):
        """fighters: [(kbt.Fighter, keyword arguments to its fighter())]. Returns the code's draw,
        checked against Training Mode's."""
        tm, gecko = Training.get(), started()
        tm.lines(list(lines))
        tm.blast(*blast)
        tm.ledges(ledges)
        gecko.stage_lines, gecko.ledges = list(lines), list(ledges)
        gecko.blast(*blast)
        for f, kw in fighters:
            tm.fighter(f, **kw)
            gecko.fighter(tm, kw.get('ply', 0), kw.get('ms', 0), kw.get('present', True), f.anim[2])
        draw = gecko.draw()
        self.assertSameDraw(draw, tm.draw(), label)
        return draw

    def tumble(self, **kw):
        return kbt.Fighter(Training.get().info(kbt.DAMAGEFLYHI) + 1, **kw)

    def test_a_tumble_in_the_air_magenta_then_red(self):
        (batch,) = self.same([(self.tumble(pos=(0.0, 50.0), kb=(2.0, 2.5), speed=(0.5, 0.3), hitstun=30.0), {})])
        tm = Training.get()
        magenta, red = tm.color(tm.info(kbt.MAGENTA)), tm.color(tm.info(kbt.RED))
        self.assertEqual([v[3] for v in batch[4][::2]], [magenta] * 29 + [red] * 33)
        self.assertEqual(batch[1:4], (GX_LINES, 18, 1))

    def test_a_knockdown_on_the_floor_under_an_x(self):
        (batch,) = self.same([(self.tumble(pos=(-20.0, 30.0), kb=(1.5, -1.0), hitstun=20.0), {})], kbt.GROUND)
        self.assertAlmostEqual(batch[4][-4][1], -3.0, places=4)  # The X's corner under the floor.

    def test_a_hit_that_only_lands(self):
        state = Training.get().info(kbt.DAMAGEHI1) + 4
        self.same([(kbt.Fighter(state, pos=(0.0, 10.0), kb=(1.0, -0.5), hitstun=8.0), {})], kbt.GROUND)

    def test_bounces_off_walls_and_ceilings(self):
        wall = [(kbt.WALL, (-60.0, -50.0, -60.0, 100.0), (1.0, 0.0))]
        self.same([(self.tumble(pos=(-40.0, 20.0), kb=(-3.0, 0.5), hitstun=30.0), {})], wall, label='wall')
        self.same([(self.tumble(pos=(-40.0, 20.0), kb=(-3.0, 0.5), surface=kbt.LEFT_WALL), {})], wall,
                  label='same wall')
        ceiling = [(kbt.CEILING, (-100.0, 60.0, 100.0, 60.0), (0.0, -1.0))] + kbt.GROUND
        self.same([(self.tumble(pos=(0.0, 40.0), kb=(0.5, 3.0), hitstun=30.0), {})], ceiling, label='ceiling')

    def test_the_line_ends_at_a_blast_zone(self):
        self.same([(self.tumble(pos=(0.0, 60.0), kb=(0.0, 5.0)), {})], blast=(-250.0, 250.0, 100.0, -150.0))

    def test_a_circle_around_a_ledge_it_grabs(self):
        tm = Training.get()
        fall, roll, hanging = tm.info(kbt.DAMAGEFALL), tm.info(kbt.DAMAGEFLYROLL), tm.info(kbt.WAIT)

        def off(state=fall, **kw):
            return kbt.Fighter(state, **{'pos': (-75.0, 20.0), 'kb': (0.2, -1.9), **kw})
        sides = 2 * tm.info(kbt.CIRCLE)

        def ring(fighters, lines=kbt.STAGE):
            (batch,) = self.same(fighters, lines, ledges=kbt.LEDGES)
            xs, ys = zip(*((v[0], v[1]) for v in batch[4][-sides:]))
            return round(sum(xs) / sides, 2), round(sum(ys) / sides, 2)
        left, right = (-60.0, 0.0), (60.0, 0.0)
        self.assertEqual(ring([(off(), {})]), left)
        self.assertEqual(ring([(off(pos=(75.0, 20.0), kb=(-0.2, -1.9), facing=-1), {})]), right)
        self.assertEqual(ring([(off(roll, hitstun=5.0), {})]), left)
        self.assertEqual(ring([(off(tm.info(kbt.DAMAGEFLYHI) + 1, hitstun=5.0, anim=(20.0, 1.0, 29.0)), {})]), left)
        self.assertEqual(ring([(off(pos=(-65.0, -7.6), kb=(2.0, 0.1)), {})]), left)  # Down the wall.
        for label, f in (('facing away', off(facing=-1)), ('cooldown', off(cooldown=60)),
                         ('hitstun', off(roll, hitstun=40.0)),
                         ('animating', off(tm.info(kbt.DAMAGEFLYHI) + 1, anim=(0.0, 1.0, 60.0)))):
            with self.subTest(label):
                self.assertNotEqual(ring([(f, {})]), left)
        self.assertNotEqual(ring([(off(), {}), (kbt.Fighter(hanging, (-62.0, -10.0), (0.0, 0.0), held=0),
                                               {'ply': 1})]), left)

    def test_everyones_line_and_nanas(self):
        fighters = [(self.tumble(pos=(ply * 10.0, 50.0), kb=(2.0, 2.5)), {'ply': ply}) for ply in range(6)]
        fighters.append((self.tumble(pos=(0.0, 80.0), kb=(-2.0, 2.5), kind=kbt.NANA), {'ply': 1, 'ms': 1}))
        fighters.append((self.tumble(pos=(0.0, 80.0), kb=(-2.0, 2.5), kind=kbt.FOX), {'ply': 2, 'ms': 1}))
        self.assertEqual(len(self.same(fighters, kbt.GROUND)), 7)

    def test_nothing_before_the_di_or_without_a_launch(self):
        f = self.tumble(pos=(0.0, 50.0), kb=(2.0, 2.5), hitstun=30.0)
        for kw in ({"hitlag": True}, {"freeze": True}, {"hitlag_frames": 3.0}, {"air": False}, {"dead": True},
                   {"invisible": True}, {"present": False}):
            with self.subTest(**kw):
                self.assertEqual(self.same([(f, kw)]), [])
        self.assertEqual(self.same([(kbt.Fighter(Training.get().info(kbt.WAIT), pos=(0.0, 50.0), kb=(2.0, 2.5)), {})]), [])

    def test_only_on_pass_0(self):
        m = started()
        tm = Training.get()
        tm.fighter(self.tumble(pos=(0.0, 50.0), kb=(2.0, 2.5)))
        m.fighter(tm)
        for render_pass in (1, 2):
            self.assertEqual(m.draw(render_pass), [])
            self.assertEqual(m.calls, [])
        self.assertEqual(len(m.draw()), 1)

    def test_every_port_and_subfighter_is_asked_for_and_the_line_checks_are_the_whole_stages(self):
        m = started()
        tm = Training.get()
        tm.fighter(self.tumble(pos=(-20.0, 30.0), kb=(1.5, -1.0)))
        m.stage_lines = kbt.GROUND
        m.fighter(tm)
        m.draw()
        self.assertEqual(sorted(a[:2] for a in m.named('Fighter_GetSubcharGObj')),
                         [(ply, ms) for ply in range(6) for ms in range(2)])
        casts = m.named('GrColl_RaycastMultiple')
        self.assertTrue(casts)
        self.assertEqual({c[4:7] for c in casts}, {(1, 0xFFFFFFFF, 0xFFFFFFFF), (0xC, 0xFFFFFFFF, 0xFFFFFFFF)})
        self.assertTrue(all(c[1] == 0 and c[2] == 0 for c in casts))  # No line index or kind wanted.


@unittest.skipUnless(ISO.exists(), "melee.iso is not at the repo root")
class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ISO, 'rb') as iso:
            iso.seek(0x420)
            at = struct.unpack('>I', iso.read(4))[0]
            iso.seek(at)
            header = iso.read(0x100)
            offsets, addresses, sizes = (struct.unpack_from('>18I', header, o) for o in (0, 0x48, 0x90))
            iso.seek(at)
            cls.dol = iso.read(max(o + s for o, s in zip(offsets, sizes)))
        cls.sections = [(o, a, s) for o, a, s in zip(offsets, addresses, sizes) if s]

    def word(self, address):
        for offset, start, size in self.sections:
            if start <= address < start + size:
                return struct.unpack_from('>I', self.dol, offset + address - start)[0]
        raise KeyError(hex(address))

    def target(self, address):
        w = self.word(address)
        return (address + ((w & 0x3FFFFFC) - (0x4000000 if w & 0x2000000 else 0))) & 0xFFFFFFFF

    def test_the_hook_replaces_mflr_and_only_start_melee_calls_it(self):
        self.assertEqual(self.word(HOOK), 0x7C0802A6)  # mflr r0
        self.assertEqual(self.word(HOOK + 4), 0x3C60803C)  # lis r3: it takes no argument in r3.
        callers = []
        for offset, start, size in self.sections[:7]:  # Text sections.
            for i in range(0, size, 4):
                w = struct.unpack_from('>I', self.dol, offset + i)[0]
                if w >> 26 == 18 and w & 3 == 1 and self.target(start + i) == HOOK:
                    callers.append(start + i)
        self.assertEqual(callers, [CALLER])
        # Nothing stores its address either, so nothing calls it through a pointer.
        for offset, start, size in self.sections:
            self.assertNotIn(struct.pack('>I', HOOK), self.dol[offset:offset + size])
        # StartMelee doesn't use its return value: the next instruction calls
        # StageInitialization_Prefunction, which sets r4 and r3 before it reads either, and the
        # one before is Techchase Distances' hook, Items_InitItemSpawnThinkStruct.
        self.assertEqual(self.word(CALLER + 4) >> 26, 18)
        after = self.target(CALLER + 4)
        self.assertEqual(after, 0x8022524C)
        self.assertEqual([self.word(after + 4 * i) for i in range(6)],
                         [0x7C0802A6, 0x388D9348, 0x90010004, 0x9421FFF0, 0x800D9350, 0x38610008])
        self.assertEqual(self.target(CALLER - 4), 0x8026D018)

    def test_natives_are_the_maps_and_mextks(self):
        names = {}
        for line in (ROOT / 'GTME01.map').read_text(errors='replace').splitlines():
            parts = line.split(maxsplit=4)
            if len(parts) == 5 and len(parts[0]) == 8:
                names[int(parts[0], 16)] = parts[4]
        for address, name in MAP_NAMES.items():
            self.assertEqual(names.get(address, '').split(' ')[0], name)
        link = {}
        for line in (ROOT / 'MexTK/melee.link').read_text().splitlines():
            address, _, name = line.partition(':')
            link[name.strip()] = int(address, 16)
        for address, name in NATIVES.items():
            if name in link:
                self.assertEqual(link[name], address, name)
        self.assertEqual(link['GrColl_RaycastMultiple'], 0x80051EC8)


if __name__ == "__main__":
    unittest.main()
