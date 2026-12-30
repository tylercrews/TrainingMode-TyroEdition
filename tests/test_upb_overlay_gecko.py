"""Execute the Up-B Overlay B0XX Gecko codes in a PowerPC emulator.

python tests/test_upb_overlay_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported). The
native functions the codes call are stubbed and the GX FIFO writes are
recorded, so this checks what the codes ask the GPU to draw, not the picture.
tests/test_recovery_sweetspots_gecko.py runs its codes on this Machine too.
"""
import importlib.util
import math
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
from unicorn import (Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE,
                     UC_HOOK_MEM_WRITE)
from unicorn import ppc_const as reg

_spec = importlib.util.spec_from_file_location('upb_overlay_numbers', ROOT / 'scripts/upb_overlay_numbers.py')
numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(numbers)

FOLDER = numbers.FOLDER
CODES = {c.key: c for c in numbers.CODES}
TEXT = lambda key: FOLDER / f'{key}-up-b-overlay.txt'  # noqa: E731
ASM = lambda key: numbers.asm_path(CODES[key])  # noqa: E731
STOP, R13, FIFO, SCRATCH = 0x80004000, 0x804DB6A0, 0xCC008000, 0x80F00000
R2 = 0x804DF9E0  # The game's small data base.
GX = {'GX_LINES': 0xA8, 'GX_LINESTRIP': 0xB0, 'GX_POINTS': 0xB8, 'GX_QUADS': 0x80}
# External stage ID: (left line, right line), live ledges (x, y) from
# scripts/sweetspot_dj_platforms.py.
STAGES = {
    2: ((0x03, 0x07), (63.35, 0.62)),
    3: ((0x33, 0x36), (87.75, 0.0)),
    8: ((0x02, 0x06), (56.0, -3.5)),
    28: ((0x03, 0x05), (77.27, 0.01)),
    31: ((0x00, 0x05), (68.4, 0.0)),
    32: ((0x00, 0x02), (85.57, 0.0)),
}
NATIVES = {
    0x803901F0: 'GObj_Create', 0x8039069C: 'GObj_AddGXLink', 0x80034110: 'Player_GetEntity',
    0x80225194: 'Stage_GetExternalID', 0x8003241C: 'PlayerBlock_LoadSlotType',
    0x80053ECC: 'Stage_GetLeftOfLineCoordinates', 0x80053DA4: 'Stage_GetRightOfLineCoordinates',
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm',
    0x80361A74: 'HSD_StateSetLineWidth', 0x80361C60: 'HSD_StateSetPointSize',
    0x8036199C: 'HSD_SetupRenderMode', 0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt',
    0x8033BF00: 'GXSetVtxDesc', 0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
    0x80054ED8: 'GrColl_CheckIfLineEnabled', 0x80224B38: 'Stage_GetBlastzoneRight',
    0x80224B50: 'Stage_GetBlastzoneLeft', 0x80224B80: 'Stage_GetBlastzoneBottom',
}
SETS_CR0 = {'cmplwi', 'cmpwi', 'rlwinm.'}


def gpr(n):
    return getattr(reg, f"UC_PPC_REG_{n}")


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def code(path):
    """The C2 code's address and instructions, from the distributed text."""
    words = []
    for line in path.read_text().splitlines():
        if line and line[0] not in '$*':
            words += [int(word, 16) for word in line.split()]
    assert words[0] >> 24 == 0xC2 and words[1] * 2 == len(words) - 2, 'one C2 code'
    return 0x80000000 | (words[0] & 0x1FFFFFF), words[2:]


def replaced(words):
    """The original instruction: the last one before the return slot and any nop padding."""
    at = len(words) - 2
    while words[at] == 0x60000000:
        at -= 1
    return words[at]


def shapes(path, port=0):
    """(GX shape, width, count, color, points) from the code's .asm, its shades being whose_shades' row `port` (0 yours, 1 an opponent's)."""
    found, rows = [], []
    for line in path.read_text().splitlines():
        line = line.split('#')[0].strip()
        if line.startswith('shape '):
            kind, width, count, color = (part.strip() for part in line[6:].split(','))
            found.append((GX[kind], int(width), int(count), int(color, 16), []))
        elif line.startswith('shaded '):
            kind, width, count, shade = (part.strip() for part in line[7:].split(','))
            found.append((GX[kind], int(width), int(count), rows[port][int(shade)], []))
        elif line.startswith('.long ') and ',' in line:
            rows.append([int(color, 16) for color in line[6:].split(',')])
        elif line.startswith('point '):
            found[-1][4].append(tuple(f32(float(part)) for part in line[6:].split(',')))
    return found


def expected(slug, left, right):
    """Each ledge's shapes in order: left (points mirrored), then right."""
    return place(shapes(ASM(slug)), left, right)


def place(found, left, right):
    """expected() for a list of shapes."""
    drawn = []
    for (x, y), outward in ((left, -1.0), (right, 1.0)):
        for kind, width, count, color, points in found:
            drawn.append((kind, width, count,
                          [(f32(f32(dx * outward) + f32(x)), f32(dy + f32(y)), 0.0, color) for dx, dy in points]))
    return drawn


class Machine:
    """The codes, installed at their hooks as the code handler does it. codes has each one's hook by key, and
    text its text file."""
    def __init__(self, slugs=tuple(CODES), codes=CODES, text=TEXT):
        self.codes = codes
        self.cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.cpu.mem_map(0x80000000, 0x1800000)
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)  # Floating point on.
        self.cpu.reg_write(gpr(1), 0x817F0000)
        self.cpu.reg_write(gpr(13), R13)
        self.cpu.reg_write(gpr(2), R2)
        self.allocations, self.gobjs, self.originals = {}, {}, {}
        allocation = 0x81700000
        for i, slug in enumerate(slugs):
            hook, words = code(text(slug))
            assert hook == codes[slug].hook
            self.originals[slug] = replaced(words)
            # Install like the code handler: branch in, and the final word back out.
            if i:
                allocation += (4 * len(previous) + 0xFFF) & ~0xFFF
            previous = words
            end = allocation + 4 * (len(words) - 1)
            words[-1] = 0x48000000 | ((hook + 4 - end) & 0x3FFFFFC)
            self.cpu.mem_write(allocation, struct.pack(f">{len(words)}I", *words))
            self.w(hook, 0x48000000 | ((allocation - hook) & 0x3FFFFFC))
            self.allocations[slug], self.gobjs[slug] = allocation, 0x80E00000 + i * 0x100
        self.stage, self.ledges, self.created = 32, ((-85.57, 0.0), (85.57, 0.0)), None
        self.blast = {'Left': -246.0, 'Right': 246.0, 'Bottom': -140.0}
        self.players = {}  # slot: (gobj, kind)
        self.humans = {0}  # The ports the game says are human; the rest are CPUs.
        self.lines_off = set()  # The stage's lines that aren't enabled.
        self.calls, self.fifo, self.callbacks = [], [], {}
        self.cpu.hook_add(UC_HOOK_CODE, self.native)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)

    def w(self, address, value, kind="I"):
        self.cpu.mem_write(address, struct.pack(">" + kind, value))

    def native(self, cpu, address, size, _):
        name = NATIVES.get(address)
        if not name:
            return
        args, blast = tuple(cpu.reg_read(gpr(n)) for n in range(3, 8)), None
        self.calls.append((name, args))
        if name == 'GObj_Create':
            cpu.reg_write(gpr(3), self.created)
        elif name == 'Player_GetEntity':
            assert args[0] < 6, 'slot in range'
            cpu.reg_write(gpr(3), self.players.get(args[0], (0, 0))[0])
        elif name == 'PlayerBlock_LoadSlotType':
            assert args[0] < 6, 'slot in range'
            cpu.reg_write(gpr(3), 0 if args[0] in self.humans else 1)
        elif name == 'GrColl_CheckIfLineEnabled':
            cpu.reg_write(gpr(3), args[0] not in self.lines_off)
        elif name.startswith('Stage_GetBlastzone'):
            blast = struct.pack('>d', f32(self.blast[name[18:]]))
        elif name == 'Stage_GetExternalID':
            cpu.reg_write(gpr(3), self.stage)
        elif name.startswith('Stage_Get'):
            x, y = self.ledges[name == 'Stage_GetRightOfLineCoordinates']
            cpu.mem_write(args[1], struct.pack(">3f", x, y, 0))
        elif name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), 0x80D00000)
        # Clobber the volatile registers and cr0 the way a real call may.
        for n in (0, 4, 5, 6, 7, 8, 9, 10, 11, 12):
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{n}"), 0x7FF8DEAD00000000 | n)
        if blast:
            cpu.reg_write(reg.UC_PPC_REG_FPR1, struct.unpack('>Q', blast)[0])
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    @staticmethod
    def data(slot):
        return 0x80C80000 + slot * 0x3000  # Room for FighterData's 0x2400 bytes.

    def add_player(self, slot, kind, userdata=True):
        gobj = 0x80C00000 + slot * 0x100
        data = self.data(slot)
        self.cpu.mem_write(data, bytes(0x2400))  # Standing still, on the ground.
        self.w(gobj + 0x2C, data if userdata else 0)
        self.w(data + 0x4, kind)
        self.players[slot] = (gobj, kind)

    def registers(self):
        state = {n: self.cpu.reg_read(gpr(n)) for n in range(32) if n not in (2, 13)}
        state['lr'] = self.cpu.reg_read(reg.UC_PPC_REG_LR)
        state['cr'] = self.cpu.reg_read(reg.UC_PPC_REG_CR)
        return state

    def prime(self):
        """Distinct registers and the stack words the epilogue hooks load."""
        for n in range(32):
            if n not in (1, 2, 13):
                self.cpu.reg_write(gpr(n), 0x80100000 + n * 0x100)
        self.cpu.reg_write(gpr(1), 0x817F0000)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, 0x8016E8B0)
        self.cpu.reg_write(reg.UC_PPC_REG_CR, 0x24680000)
        for offset in (24, 28, 36):
            self.w(0x817F0000 + offset, 0x80200000 + offset)

    def start_match(self, slug):
        """Run StartMelee's hooked instruction. Returns the registers its
        original instruction alone leaves."""
        self.prime()
        self.w(SCRATCH, self.originals[slug])
        self.cpu.emu_start(SCRATCH, SCRATCH + 4)
        wanted = self.registers()
        self.created = self.gobjs[slug] if self.created != 0 else 0
        self.prime()
        hook = self.codes[slug].hook
        self.calls = []
        self.cpu.emu_start(hook, hook + 4)
        links = self.named('GObj_AddGXLink')
        if links:
            self.callbacks[slug] = links[0][1]
        return wanted

    def draw(self, slug, pass_number=2):
        saved = {n: 0x81000000 + n for n in range(14, 32)}
        for n, value in saved.items():
            self.cpu.reg_write(gpr(n), value)
        sp = self.cpu.reg_read(gpr(1))
        self.calls, self.fifo = [], []
        self.cpu.reg_write(gpr(3), self.gobjs[slug])
        self.cpu.reg_write(gpr(4), pass_number)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(self.callbacks[slug], STOP)
        assert self.cpu.reg_read(gpr(1)) == sp, 'stack restored'
        for n, value in saved.items():
            assert self.cpu.reg_read(gpr(n)) == value, f'r{n} preserved'

    def drawn(self):
        """GXBegin batches as (shape, width, count, [(x, y, z, color)])."""
        assert all(size == 4 for size, _ in self.fifo)
        words = [value for _, value in self.fifo]
        vertices = [(*struct.unpack(">3f", struct.pack(">3I", *words[i:i + 3])), words[i + 3])
                    for i in range(0, len(words), 4)]
        begins, widths = self.named('GXBegin'), self.named('HSD_StateSetLineWidth')
        batches = []
        for (shape, _, count, *_), (width, *_) in zip(begins, widths):
            batches.append((shape, width, count, vertices[:count]))
            vertices = vertices[count:]
        assert vertices == [], 'every vertex in a batch'
        return batches


class HookTests(unittest.TestCase):
    def test_hooks_are_distinct_and_outside_the_other_codes(self):
        hooks = [c.hook for c in numbers.CODES]
        self.assertEqual(len(hooks), len(set(hooks)))
        # Slippi's own, then the Randall Timer Minimap's, Blast Zone, Randall and Double-Jump codes,
        # Training Mode's frame counter and the Hop Peak Lines.
        taken = {0x8016E748, 0x8016E74C, 0x8016E904, 0x8016E750, 0x8016E8C0, 0x8016E8C8, 0x8016E8E0, 0x8016E8E8,
                 0x8016E744, 0x8016E740, 0x8016E930}
        self.assertFalse(taken & set(hooks))
        self.assertTrue(all(0x8016E730 <= hook < 0x8016E934 for hook in hooks), 'inside StartMelee')

    def test_each_code_creates_its_overlay_then_acts_like_the_replaced_instruction(self):
        m = Machine()
        for slug, character in CODES.items():
            with self.subTest(slug=slug):
                wanted = m.start_match(slug)
                self.assertEqual([args[:3] for args in m.named('GObj_Create')], [(0, 7, 0)])
                (gobj, callback, link, priority, _), = m.named('GObj_AddGXLink')
                self.assertEqual((gobj, link, priority), (m.gobjs[slug], 5, 0))
                self.assertTrue(m.allocations[slug] <= callback < m.allocations[slug] + 0x1000)
                got = m.registers()
                if character.original.split()[0] not in SETS_CR0:
                    # Only cr0 may differ: nothing reads it across these hooks.
                    got['cr'] &= 0x0FFFFFFF
                    wanted['cr'] &= 0x0FFFFFFF
                self.assertEqual(got, wanted)
        self.assertEqual(len(set(m.callbacks.values())), len(CODES))

    def test_failed_gobj_creation_skips_the_draw_link(self):
        for slug in CODES:
            with self.subTest(slug=slug):
                m = Machine((slug,))
                m.created = 0
                wanted = m.start_match(slug)
                self.assertEqual(m.named('GObj_AddGXLink'), [])
                self.assertEqual(m.registers()[30], wanted[30])


class DrawTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = Machine()
        for slug in CODES:
            cls.m.start_match(slug)

    def setUp(self):
        self.m.players, self.m.stage = {}, 32

    def assertDrawn(self, actual, wanted):
        self.assertEqual([batch[:3] for batch in actual], [batch[:3] for batch in wanted])
        for got_batch, want_batch in zip(actual, wanted):
            for got, want in zip(got_batch[3], want_batch[3]):
                self.assertAlmostEqual(got[0], want[0], places=3)
                self.assertAlmostEqual(got[1], want[1], places=3)
                self.assertEqual(got[2:], want[2:])

    def test_every_legal_stage_draws_the_shapes_at_both_ledges(self):
        m = self.m
        for slug, character in CODES.items():
            m.players = {}
            m.add_player(1, character.kind)
            for stage, ((left_line, right_line), (x, y)) in STAGES.items():
                with self.subTest(slug=slug, stage=stage):
                    m.stage, m.ledges = stage, ((-x, y), (x, y))
                    m.draw(slug)
                    self.assertEqual([args[0] for args in m.named('Stage_GetLeftOfLineCoordinates')], [left_line])
                    self.assertEqual([args[0] for args in m.named('Stage_GetRightOfLineCoordinates')], [right_line])
                    self.assertEqual(m.named('HSD_StateSetLineWidth'), m.named('HSD_StateSetPointSize'))
                    # Depth testing off, but on (no update) for the gap fill, so fighters hide it.
                    self.assertEqual([args[:3] for args in m.named('HSD_StateSetZMode')],
                                     [(1, 3, 0) if args[0] == 0x80 else (0, 7, 0) for args in m.named('GXBegin')])
                    self.assertDrawn(m.drawn(), expected(slug, *m.ledges))

    def test_shapes_follow_each_ledge_separately(self):
        m = self.m
        m.add_player(0, CODES['zelda-b0xx'].kind)
        m.stage, m.ledges = 8, ((-70.5, 2.25), (81.25, -3.5))
        m.draw('zelda-b0xx')
        self.assertDrawn(m.drawn(), expected('zelda-b0xx', *m.ledges))

    def test_fox_b0xx_on_final_destination_by_hand(self):
        # A dot 81.5 from the X (92.07, -13) for each of the B0XX's angles, or
        # from the snap 4.5 above it for the ones that come down.
        m = self.m
        m.add_player(3, CODES['fox-b0xx'].kind)
        m.stage, m.ledges = 32, ((-85.5657, 0.0), (85.5657, 0.0))
        m.draw('fox-b0xx')
        batches = m.drawn()
        self.assertEqual([batch[:3] for batch in batches],
                         [(0xB8, 30, 33), (0xB8, 30, 6), (0xA8, 12, 2), (0xA8, 12, 4)] * 2)
        rounded = lambda v: (round(v[0], 2), round(v[1], 2), v[3])
        blue, white = batches[4][3], batches[5][3]
        # Mod X with B up toward the stage, (73, 31): 23 degrees, so from below and out.
        self.assertEqual(rounded(blue[0]), (167.08, -44.86, 0x30C8FFFF))
        # No modifier: straight across, then up and down, then the diagonals, the
        # one up and away from the stage from in under it. Straight down and the
        # diagonal down come down onto the snap.
        self.assertEqual([rounded(v)[:2] for v in white],
                         [(173.57, -13.0), (92.07, -94.5), (92.07, 73.0), (149.69, -70.63), (149.69, 49.13),
                          (34.44, -70.63)])
        self.assertEqual(rounded(batches[1][3][0])[:2], (-173.57, -13.0))
        # Every dot is on the ring: around the snap above it, else around the X.
        for x, y, _, _ in blue + white:
            self.assertAlmostEqual(math.hypot(x - 92.0657, y - (-8.5 if y > -8.5 else -13)), 81.5, places=3)

    def test_only_while_the_character_is_in_the_match(self):
        m = self.m
        m.stage = 31
        m.draw('falco-b0xx')
        self.assertEqual(m.fifo, [])
        self.assertEqual([args[0] for args in m.named('Player_GetEntity')], list(range(6)))
        self.assertEqual(m.named('Stage_GetExternalID'), [])
        m.add_player(0, CODES['fox-b0xx'].kind)
        m.add_player(2, CODES['falco-b0xx'].kind, userdata=False)  # still being set up
        m.draw('falco-b0xx')
        self.assertEqual(m.fifo, [])
        m.add_player(5, CODES['falco-b0xx'].kind)
        m.draw('falco-b0xx')
        self.assertDrawn(m.drawn(), expected('falco-b0xx', *m.ledges))

    def test_other_stages_and_render_passes_draw_nothing(self):
        m = self.m
        for slug, character in CODES.items():
            m.players = {}
            m.add_player(0, character.kind)
            for stage in (0, 1, 4, 22, 24, 33, 255):
                with self.subTest(slug=slug, stage=stage):
                    m.stage = stage
                    m.draw(slug)
                    self.assertEqual(m.fifo, [])
                    self.assertEqual(m.named('Stage_GetLeftOfLineCoordinates'), [])
            m.stage = 32
            for pass_number in (0, 1, 3):
                with self.subTest(slug=slug, pass_number=pass_number):
                    m.draw(slug, pass_number)
                    self.assertEqual(m.calls, [])


@unittest.skipUnless((ROOT / "melee.iso").exists(), "needs a vanilla melee.iso at the repo root")
class IsoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.iso = open(ROOT / "melee.iso", "rb")

    @classmethod
    def tearDownClass(cls):
        cls.iso.close()

    def test_the_asm_files_match_the_iso(self):
        stick = numbers.stick(*numbers.deadzones(self.iso))
        for code in numbers.CODES:
            with self.subTest(code=code.key):
                n = numbers.code_numbers(self.iso, code, stick)
                self.assertEqual(numbers.asm_path(code).read_text(), numbers.asm(code, n))

    def test_the_stick_is_vanillas(self):
        # PlCo.dat's 0.28 deadzones: an axis reads at least 23/80 once it isn't 0.
        self.assertEqual(numbers.deadzones(self.iso), (f32(.28), f32(.28)))
        stick = numbers.stick(*numbers.deadzones(self.iso))
        self.assertEqual(stick['least'], (23, 23))
        self.assertAlmostEqual(stick['gaps'][0], 16.837, places=3)

    def test_each_hook_replaces_the_vanilla_instruction(self):
        self.iso.seek(0x420)
        dol_at = struct.unpack('>I', self.iso.read(4))[0]
        self.iso.seek(dol_at)
        header = self.iso.read(0x100)
        sections = list(zip(struct.unpack_from('>18I', header, 0), struct.unpack_from('>18I', header, 0x48),
                            struct.unpack_from('>18I', header, 0x90)))
        for slug in CODES:
            hook, words = code(TEXT(slug))
            offset, address, _ = next(s for s in sections if s[1] <= hook < s[1] + s[2])
            self.iso.seek(dol_at + offset + hook - address)
            with self.subTest(slug=slug):
                self.assertEqual(struct.unpack('>I', self.iso.read(4))[0], replaced(words))

    def test_ledges_match_the_iso(self):
        spec = importlib.util.spec_from_file_location('platforms', ROOT / 'scripts/sweetspot_dj_platforms.py')
        platforms = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(platforms)
        for dat, _, stage, left_line, right_line in platforms.STAGES:
            (lx, ly), (rx, ry) = platforms.ledges(platforms.read_file(self.iso, dat), left_line, right_line)
            lines, (x, y) = STAGES[stage]
            self.assertEqual((left_line, right_line), lines)
            self.assertAlmostEqual(rx, x, places=2)
            self.assertAlmostEqual(-lx, x, places=2)
            self.assertAlmostEqual(ry, y, places=2)


if __name__ == "__main__":
    unittest.main()
