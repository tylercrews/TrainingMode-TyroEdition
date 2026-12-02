"""Execute the Up-B Overlay Gecko codes in a PowerPC emulator.

python tests/test_upb_overlay_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported). The
native functions the codes call are stubbed and the GX FIFO writes are
recorded, so this checks what the codes ask the GPU to draw, not the picture.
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
STOP, R13, FIFO, SCRATCH = 0x80004000, 0x804DB6A0, 0xCC008000, 0x80F00000
# The game's small data base, and the ftCommonData the knockback codes read
# through r13 (stc_ftcommon, -0x514C): kb_frameDecay at 0x204, meteor_lockout at 0x1C.
R2, COMMON = 0x804DF9E0, 0x80E80000
DECAY = struct.unpack('>f', struct.pack('>f', .051))[0]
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
    0x80225194: 'Stage_GetExternalID',
    0x80053ECC: 'Stage_GetLeftOfLineCoordinates', 0x80053DA4: 'Stage_GetRightOfLineCoordinates',
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm',
    0x80361A74: 'HSD_StateSetLineWidth', 0x80361C60: 'HSD_StateSetPointSize',
    0x8036199C: 'HSD_SetupRenderMode', 0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt',
    0x8033BF00: 'GXSetVtxDesc', 0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
}
SETS_CR0 = {'cmplwi', 'cmpwi', 'rlwinm.'}


def gpr(n):
    return getattr(reg, f"UC_PPC_REG_{n}")


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def code(slug):
    """The C2 code's address and instructions, from the distributed text."""
    words = []
    for line in (FOLDER / f'{slug}-up-b-overlay.txt').read_text().splitlines():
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


def shapes(slug):
    """(GX shape, width, count, color, points, moved) from the code's .asm;
    moved is a Knockback Ring code's shape that moves with the carry."""
    found = []
    for line in numbers.asm_path(CODES[slug]).read_text().splitlines():
        line = line.split('#')[0].strip()
        if line.startswith('shape '):
            kind, width, count, color, *moved = (part.strip() for part in line[6:].split(','))
            found.append((GX[kind], int(width), int(count), int(color, 16), [], bool(moved and int(moved[0]))))
        elif line.startswith('point '):
            found[-1][4].append(tuple(f32(float(part)) for part in line[6:].split(',')))
    return found


def combined(key='all'):
    """A combined code's lists from its .asm (All Characters, or an All-in-One
    code): [(kind, shapes)] and [(kind, first, last, grayed guide, moved half)],
    shapes as shapes() gives them."""
    characters, knockbacks, current = [], [], None
    for line in numbers.asm_path(CODES[key]).read_text().splitlines():
        line = line.split('#')[0].strip()
        if line.startswith('character '):
            current = []
            characters.append((int(line.split()[1]), current))
        elif line.startswith('knockback_of '):
            kind, first, last = (int(part) for part in line[13:].split(','))
            current, moved = [], []
            knockbacks.append((kind, first, last, current, moved))
        elif line == 'end_shapes' and knockbacks and current is knockbacks[-1][3]:
            current = knockbacks[-1][4]  # Then the moved half.
        elif line.startswith('shape '):
            kind, width, count, color, *moved = (part.strip() for part in line[6:].split(','))
            current.append((GX[kind], int(width), int(count), int(color, 16), [], bool(moved and int(moved[0]))))
        elif line.startswith('point '):
            current[-1][4].append(tuple(f32(float(part)) for part in line[6:].split(',')))
    return characters, knockbacks


def expected(slug, left, right, offset=(0.0, 0.0)):
    """Each ledge's shapes in order: left (points mirrored), then right, the
    moved ones moved by offset (the knockback ring's, in world space, not
    mirrored)."""
    return place(shapes(slug), left, right, offset)


def place(found, left, right, offset=(0.0, 0.0)):
    """expected() for a list of shapes."""
    drawn = []
    for (x, y), outward in ((left, -1.0), (right, 1.0)):
        for kind, width, count, color, points, moved in found:
            sx, sy = (f32(f32(x) + offset[0]), f32(f32(y) + offset[1])) if moved else (f32(x), f32(y))
            drawn.append((kind, width, count,
                          [(f32(f32(dx * outward) + sx), f32(dy + sy), 0.0, color) for dx, dy in points]))
    return drawn


class Machine:
    def __init__(self, slugs=tuple(CODES)):
        self.cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.cpu.mem_map(0x80000000, 0x1800000)
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)  # Floating point on.
        self.cpu.reg_write(gpr(1), 0x817F0000)
        self.cpu.reg_write(gpr(13), R13)
        self.cpu.reg_write(gpr(2), R2)
        self.w(R13 - 0x514C, COMMON)
        self.common(DECAY)
        self.allocations, self.gobjs, self.originals = {}, {}, {}
        allocation = 0x81700000
        for i, slug in enumerate(slugs):
            hook, words = code(slug)
            assert hook == CODES[slug].hook
            self.originals[slug] = replaced(words)
            # Install like the code handler: branch in, and the final word back out.
            # The All Characters code is about 15 KB; the rest under 4 KB.
            if i:
                allocation += (4 * len(previous) + 0xFFF) & ~0xFFF
            previous = words
            end = allocation + 4 * (len(words) - 1)
            words[-1] = 0x48000000 | ((hook + 4 - end) & 0x3FFFFFC)
            self.cpu.mem_write(allocation, struct.pack(f">{len(words)}I", *words))
            self.w(hook, 0x48000000 | ((allocation - hook) & 0x3FFFFFC))
            self.allocations[slug], self.gobjs[slug] = allocation, 0x80E00000 + i * 0x100
        self.stage, self.ledges, self.created = 32, ((-85.57, 0.0), (85.57, 0.0)), None
        self.players = {}  # slot: (gobj, kind)
        self.calls, self.fifo, self.callbacks = [], [], {}
        self.cpu.hook_add(UC_HOOK_CODE, self.native)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)

    def w(self, address, value, kind="I"):
        self.cpu.mem_write(address, struct.pack(">" + kind, value))

    def native(self, cpu, address, size, _):
        name = NATIVES.get(address)
        if not name:
            return
        args = tuple(cpu.reg_read(gpr(n)) for n in range(3, 8))
        self.calls.append((name, args))
        if name == 'GObj_Create':
            cpu.reg_write(gpr(3), self.created)
        elif name == 'Player_GetEntity':
            assert args[0] < 6, 'slot in range'
            cpu.reg_write(gpr(3), self.players.get(args[0], (0, 0))[0])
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
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    def common(self, decay, lockout=40):
        self.w(COMMON + 0x204, decay, 'f')
        self.w(COMMON + 0x1C, lockout)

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
        hook = CODES[slug].hook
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
                # The Knockback Ring codes draw after the rest, so their gray covers the regular ring.
                self.assertEqual((gobj, link, priority), (m.gobjs[slug], 5, 1 if character.knockback else 0))
                self.assertTrue(m.allocations[slug] <= callback < m.allocations[slug] + 0x1000)
                got = m.registers()
                if character.original.split()[0] not in SETS_CR0:
                    # Only cr0 may differ: nothing reads it across these hooks.
                    got['cr'] &= 0x0FFFFFFF
                    wanted['cr'] &= 0x0FFFFFFF
                self.assertEqual(got, wanted)
        self.assertEqual(len(set(m.callbacks.values())), len(CODES))

    def test_compares_still_set_cr0_for_the_native_branch(self):
        m = Machine(('sheik', 'ganondorf'))
        for slug, register, value, flags in (('sheik', 12, 0, 0b0010), ('sheik', 12, 0x80400000, 0b0100),
                                             ('ganondorf', 3, 0, 0b0010), ('ganondorf', 3, 5, 0b0100)):
            with self.subTest(slug=slug, value=value):
                m.prime()
                m.cpu.reg_write(gpr(register), value)
                m.created = m.gobjs[slug]
                hook = CODES[slug].hook
                m.cpu.emu_start(hook, hook + 4)
                self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_CR) >> 28 & 0b1110, flags)

    def test_the_fox_knockback_hook_still_loads_f1(self):
        # 8016E774 is lfs f1, -22328(r2): the float StartMelee divides by next.
        m = Machine(('fox-knockback',))
        m.w(R2 - 22328, 1.25, 'f')
        m.created = m.gobjs['fox-knockback']
        m.start_match('fox-knockback')
        self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_FPR1), 0x3FF4000000000000)  # 1.25

    def test_the_falco_all_in_one_hook_keeps_f1(self):
        # 8016E778 sits between StartMelee loading f1 and dividing by it at 8016E788.
        m = Machine(('falco-all',))
        m.created = m.gobjs['falco-all']
        m.cpu.reg_write(reg.UC_PPC_REG_FPR1, 0x3FF4000000000000)  # 1.25
        m.start_match('falco-all')
        self.assertTrue(m.named('GObj_AddGXLink'))  # Its calls clobbered f1 on the way.
        self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_FPR1), 0x3FF4000000000000)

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
            if character.knockback or character.combined:
                continue  # Only with knockback left: KnockbackTests. Every character: CombinedTests.
            m.players = {}
            m.add_player(1, character.kind)
            for stage, ((left_line, right_line), (x, y)) in STAGES.items():
                with self.subTest(slug=slug, stage=stage):
                    m.stage, m.ledges = stage, ((-x, y), (x, y))
                    m.draw(slug)
                    self.assertEqual([args[0] for args in m.named('Stage_GetLeftOfLineCoordinates')], [left_line])
                    self.assertEqual([args[0] for args in m.named('Stage_GetRightOfLineCoordinates')], [right_line])
                    self.assertEqual(m.named('HSD_StateSetLineWidth'), m.named('HSD_StateSetPointSize'))
                    self.assertTrue(all(args[:3] == (0, 7, 0) for args in m.named('HSD_StateSetZMode')))
                    self.assertDrawn(m.drawn(), expected(slug, *m.ledges))

    def test_shapes_follow_each_ledge_separately(self):
        m = self.m
        m.add_player(0, CODES['zelda'].kind)
        m.stage, m.ledges = 8, ((-70.5, 2.25), (81.25, -3.5))
        m.draw('zelda')
        self.assertDrawn(m.drawn(), expected('zelda', *m.ledges))

    def test_fox_on_final_destination_by_hand(self):
        # Target: (2 ECB + 11 snap) / 2 = 6.5 out, 13 down. Ring: 81.5, but for
        # the 16.84 degrees either side of straight the stick can't aim: the
        # least tilted axis, 23/80, with the most the circle allows, 76/80. The
        # quarter above, where Firefox comes down, is around the snap: the top
        # of the 9-tall box, 4.5 above the X.
        m = self.m
        m.add_player(3, CODES['fox'].kind)
        m.stage, m.ledges = 32, ((-85.5657, 0.0), (85.5657, 0.0))
        m.draw('fox')
        batches = m.drawn()
        self.assertEqual([batch[:3] for batch in batches],
                         ([(0x80, 0, 100), (0xB0, 10, 16), (0xB0, 10, 16), (0xB0, 10, 12)] + [(0xB0, 10, 3)] * 3 +
                          [(0xA8, 12, 6), (0xA8, 12, 2), (0xA8, 12, 4)]) * 2)
        rounded = lambda v: (round(v[0], 2), round(v[1], 2), v[3])
        fill = batches[10][3]
        left, right = batches[1:10], batches[11:]
        right = right[:3] + right[6:]  # The ring's stretches, ticks, bar and X; the bits are below.
        gap = math.degrees(math.atan2(23, 76))
        # First, each side of each gap filled faint red (premultiplied), in 5
        # quads from half the travel (40.75) out to the ring, around the snap
        # above level and the X below.
        at = lambda degrees, r, y: (round(92.0657 + r * math.cos(math.radians(degrees)), 2),
                                    round(y + r * math.sin(math.radians(degrees)), 2), 0x40000040)
        quads = []
        for straight, side, y in ((90, -1, -8.5), (0, 1, -8.5), (0, -1, -13), (-90, 1, -13), (-90, -1, -13)):
            for i in range(5):
                a0, a1 = straight + side * gap * i / 5, straight + side * gap * (i + 1) / 5
                quads += [at(a0, 40.75, y), at(a0, 81.5, y), at(a1, 81.5, y), at(a1, 40.75, y)]
        self.assertEqual([rounded(v) for v in fill], quads)
        ring = lambda degrees, y=-13: (round(92.0657 + 81.5 * math.cos(math.radians(degrees)), 2),
                                       round(y + 81.5 * math.sin(math.radians(degrees)), 2), 0x30C8FFFF)
        # Out and up around the snap, then out and down, and in under the stage
        # to 30 degrees short of level, around the X.
        self.assertEqual([rounded(right[i][3][j]) for i in range(3) for j in (0, -1)],
                         [ring(90 - gap, -8.5), ring(gap, -8.5)] +
                         [ring(a) for a in (-gap, gap - 90, -90 - gap, -150)])
        self.assertEqual(rounded(right[0][3][0]), (115.67, 69.51, 0x30C8FFFF))
        self.assertEqual(rounded(right[2][3][-1]), (21.48, -53.75, 0x30C8FFFF))
        self.assertEqual(rounded(left[0][3][0]), (-115.67, 69.51, 0x30C8FFFF))
        # A tick across the ring above the snap, and level with and below the X:
        # 6 each side of 81.5.
        self.assertEqual([rounded(v)[:2] for v in right[3][3]],
                         [(92.07, 67.0), (92.07, 79.0), (167.57, -13.0), (179.57, -13.0), (92.07, -88.5), (92.07, -100.5)])
        self.assertEqual([rounded(v)[:2] for v in left[6][3]][2:4], [(-167.57, -13.0), (-179.57, -13.0)])
        # The bar over the X where coming down snaps, as wide as the X.
        self.assertEqual([rounded(v) for v in right[4][3]], [(89.57, -8.5, 0xFFFFFFFF), (94.57, -8.5, 0xFFFFFFFF)])
        self.assertEqual([rounded(v) for v in right[5][3]],
                         [(89.57, -15.5, 0xFFFFFFFF), (94.57, -10.5, 0xFFFFFFFF),
                          (89.57, -10.5, 0xFFFFFFFF), (94.57, -15.5, 0xFFFFFFFF)])
        self.assertEqual(rounded(left[7][3][0]), (-89.57, -8.5, 0xFFFFFFFF))
        self.assertEqual(rounded(left[8][3][0]), (-89.57, -15.5, 0xFFFFFFFF))
        # A bit of ring through each tick, 2 degrees either side, at 81.5.
        bits = batches[14:17]
        self.assertEqual([(rounded(bit[3][0]), rounded(bit[3][-1])) for bit in bits],
                         [(ring(92, -8.5), ring(88, -8.5)), (ring(2), ring(-2)), (ring(-88), ring(-92))])
        self.assertEqual(rounded(bits[1][3][0]), (173.52, -10.16, 0x30C8FFFF))

    def test_fox_b0xx_on_final_destination_by_hand(self):
        # A dot 81.5 from the X (92.07, -13) for each of the B0XX's angles, or
        # from the snap 4.5 above it for the ones that come down.
        m = self.m
        m.add_player(3, CODES['fox-b0xx'].kind)
        m.stage, m.ledges = 32, ((-85.5657, 0.0), (85.5657, 0.0))
        m.draw('fox-b0xx')
        batches = m.drawn()
        self.assertEqual([batch[:3] for batch in batches],
                         [(0xB8, 30, 28), (0xB8, 30, 6), (0xA8, 12, 2), (0xA8, 12, 4)] * 2)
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

    def test_fox_landing_line_on_final_destination_by_hand(self):
        # The lowest Firefox lands from: 81.5 back along each angle from where it
        # crosses the ledge's x 2.2 below it (the ECB's bottom then clears the
        # corner), or on steep angles, where the side's 2 out at 6.8 up reaches
        # the wall first, 2 tan(rise) - 6.8.
        m = self.m
        m.add_player(1, CODES['fox-landing'].kind)
        m.stage, m.ledges = 32, ((-85.5657, 0.0), (85.5657, 0.0))
        m.draw('fox-landing')
        batches = m.drawn()
        self.assertEqual([batch[:3] for batch in batches], [(0xB0, 10, 16), (0xB0, 10, 3), (0xA8, 12, 2)] * 2)
        self.assertTrue(all(v[3] == 0xFF60E0FF for batch in batches for v in batch[3]))
        rounded = lambda v: (round(v[0], 2), round(v[1], 2))
        gap = math.degrees(math.atan2(23, 76))
        line, level, tick = batches[3][3], batches[4][3], batches[5][3]
        a, steep = math.radians(gap), math.radians(90 - gap)
        self.assertEqual(rounded(line[0]), (round(85.5657 + 81.5 * math.cos(a), 2), round(-2.2 - 81.5 * math.sin(a), 2)))
        self.assertEqual(rounded(line[-1]), (round(85.5657 + 81.5 * math.cos(steep), 2),
                                             round(2 * math.tan(steep) - 6.8 - 81.5 * math.sin(steep), 2)))
        self.assertEqual(rounded(line[-1]), (109.17, -78.2))
        self.assertEqual(rounded(level[1]), (167.07, -2.2))
        self.assertEqual([rounded(v) for v in tick], [(161.07, -2.2), (173.07, -2.2)])
        self.assertEqual(rounded(batches[0][3][0]), (-163.57, -25.81))

    def test_falco_landing_line_sits_lower_with_his_ecb(self):
        m = self.m
        m.add_player(1, CODES['falco-landing'].kind)
        m.stage, m.ledges = 32, ((-85.5657, 0.0), (85.5657, 0.0))
        m.draw('falco-landing')
        tick = m.drawn()[5][3]
        self.assertEqual([(round(v[0], 2), round(v[1], 2)) for v in tick], [(139.67, -2.5), (151.67, -2.5)])

    def test_mario_dots_by_hand(self):
        # Target 7.08 out, 15 down; Super Jump Punch peaks 40.4 up and 17.6 forward.
        m = self.m
        m.add_player(0, CODES['mario'].kind)
        m.stage, m.ledges = 31, ((-68.4, 0.0), (68.4, 0.0))
        m.draw('mario')
        batches = m.drawn()
        self.assertEqual([batch[:3] for batch in batches][:5],
                         [(0xA8, 12, 2), (0xB8, 42, 1), (0xA8, 12, 2), (0xB8, 42, 1), (0xA8, 12, 4)])
        dot = batches[8][3][0]  # the right ledge's blue dot: 68.4 + 7.075 + 17.6
        self.assertAlmostEqual(dot[0], 93.075, places=3)
        self.assertAlmostEqual(dot[1], -55.4, places=3)
        self.assertEqual(dot[3], 0x30C8FFFF)

    def test_only_while_the_character_is_in_the_match(self):
        m = self.m
        m.stage = 31
        m.draw('falco')
        self.assertEqual(m.fifo, [])
        self.assertEqual([args[0] for args in m.named('Player_GetEntity')], list(range(6)))
        self.assertEqual(m.named('Stage_GetExternalID'), [])
        m.add_player(0, CODES['fox'].kind)
        m.add_player(2, CODES['falco'].kind, userdata=False)  # still being set up
        m.draw('falco')
        self.assertEqual(m.fifo, [])
        m.add_player(5, CODES['falco'].kind)
        m.draw('falco')
        self.assertDrawn(m.drawn(), expected('falco', *m.ledges))

    def test_other_stages_and_render_passes_draw_nothing(self):
        m = self.m
        for slug, character in CODES.items():
            if character.combined:
                continue  # CombinedTests, with real characters.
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


def carry(speed, decays=0, decay=DECAY):
    """How far knockback of `speed` carries, after `decays` frames take it
    down first: each frame it loses `decay`, or stops under it."""
    speed = f32(speed)
    for _ in range(decays):
        if speed < decay:
            return 0.0
        speed = f32(speed - decay)
    total = 0.0
    while speed >= decay:
        speed = f32(speed - decay)
        total = f32(total + speed)
    return total


class KnockbackTests(unittest.TestCase):
    """The Knockback Ring codes: each Fox (or Falco) with knockback left gets
    the lower half of the regular code's ring (level and below), gap lines and
    ticks included, in gray right over it, then the same again in their colors,
    moved back against how far the knockback will still carry them, as Up-B
    Sweetspot's UpB_DrawRings does. The half above level stays as it is."""
    FALL, DAMAGE_FLY_N, FIREFOX = 29, 88, 354
    LEDGES = ((-85.5657, 0.0), (85.5657, 0.0))

    @classmethod
    def setUpClass(cls):
        cls.m = Machine()
        for slug in CODES:
            cls.m.start_match(slug)

    def setUp(self):
        self.m.players, self.m.stage, self.m.ledges = {}, 32, self.LEDGES
        self.m.common(DECAY)

    def fighter(self, slot, kb, slug='fox', state=FALL, air=1, hitstun=0.0, meteor=0, countdown=0, since=255):
        """A fighter in slot with knockback kb left, in `state`; with hitstun
        left, the damage state's meteor bytes and frames since up-B was pressed."""
        m = self.m
        m.add_player(slot, CODES[slug].kind)
        data = m.data(slot)
        m.w(data + 0x10, state)
        m.w(data + 0x8C, kb[0], 'f')
        m.w(data + 0x90, kb[1], 'f')
        m.w(data + 0xE0, air)
        m.w(data + 0x221C, 0x2 if hitstun else 0, 'B')
        m.w(data + 0x2340, hitstun, 'f')
        m.w(data + 0x235A, meteor, 'B')
        m.w(data + 0x235B, countdown, 'B')
        m.w(data + 0x686, since, 'B')

    def moved(self, slug, kb, distance):
        """The code's shapes, moved back `distance` against knockback kb."""
        size = math.hypot(*kb)
        return expected(slug, *self.LEDGES, (-distance * kb[0] / size, -distance * kb[1] / size))

    def drawn(self, slug='fox-knockback'):
        self.m.draw(slug)
        return self.m.drawn()

    def assertMoved(self, actual, wanted):
        DrawTests.assertDrawn(self, actual, wanted)

    # The lower half of the regular code's ring at one ledge: the ring's 2
    # stretches from level down, its 2 bits through the ticks there, and those
    # 2 ticks, in gray; then the same moved, with its 3 sides of gap fill first.
    GRAYED = [(0xB0, 10, 16), (0xB0, 10, 12), (0xB0, 10, 3), (0xB0, 10, 3), (0xA8, 12, 4)]
    MOVED = [(0x80, 0, 60)] + GRAYED

    def test_knocked_straight_down_the_ring_is_higher_by_the_carry(self):
        for slug, kind in ('fox-knockback', 'fox'), ('falco-knockback', 'falco'):
            with self.subTest(slug=slug):
                self.m.players = {}
                self.fighter(0, (0, -1), kind)
                batches = self.drawn(slug)
                self.assertAlmostEqual(carry(1), 9.31, 2)
                self.assertMoved(batches, self.moved(slug, (0, -1), carry(1)))
                # Each ledge: the lower half in gray, then moved, at both ledges.
                self.assertEqual([batch[:3] for batch in batches], (self.GRAYED + self.MOVED) * 2)
                gray = batches[:5] + batches[11:16]
                self.assertTrue(all(v[3] == numbers.GRAY for batch in gray for v in batch[3]))
                self.assertEqual({v[3] for batch in batches[5:11] for v in batch[3]},
                                 {numbers.GAP_FILL, numbers.BLUE, numbers.WHITE})

    def test_its_the_regular_codes_lower_half_grayed_then_moved(self):
        self.fighter(0, (0, -1))
        # The regular code's shapes at each ledge: gap fill, 3 stretches, 3
        # bits, ticks, bar and X. The lower half is the last 3 sides of fill,
        # the last 2 stretches and bits, and the last 2 ticks.
        regular = expected('fox', *self.LEDGES)
        drawn, lift = self.drawn(), carry(1)
        for ledge, (fill, *arcs_bits, ticks, _, _) in enumerate((regular[:10], regular[10:])):
            lower = arcs_bits[1:3] + arcs_bits[4:6] + [(*ticks[:2], 4, ticks[3][2:])]
            gray, moved = drawn[11 * ledge:11 * ledge + 5], drawn[11 * ledge + 5:11 * ledge + 11]
            # The gray lands exactly on the regular code's points, with no fill.
            for grays, want in zip(gray, lower):
                self.assertEqual(grays[:3], want[:3])
                self.assertEqual([v[:3] for v in grays[3]], [v[:3] for v in want[3]])
                self.assertTrue(all(v[3] == numbers.GRAY for v in grays[3]))
            for moves, want in zip(moved, [(*fill[:2], 60, fill[3][40:])] + lower):
                self.assertEqual(moves[:3], want[:3])
                self.assertEqual([v[3] for v in moves[3]], [v[3] for v in want[3]])
                for g, w in zip(moves[3], want[3]):
                    self.assertAlmostEqual(g[0], w[0], places=3)
                    self.assertAlmostEqual(g[1], w[1] + lift, places=3)

    def test_it_moves_back_along_the_knockbacks_angle_the_same_way_off_both_ledges(self):
        self.fighter(0, (0.9, -1.2))  # 1.5 a frame, down and to the right.
        # Left and up by 0.6 and 0.8 of the carry off both ledges: the move isn't mirrored.
        self.assertMoved(self.drawn(), self.moved('fox-knockback', (0.9, -1.2), carry(1.5)))

    def test_the_decay_is_the_games(self):
        self.m.common(f32(.102))
        self.fighter(0, (0, -1))
        self.assertMoved(self.drawn(), self.moved('fox-knockback', (0, -1), carry(1, decay=f32(.102))))

    def test_in_hitstun_its_where_it_will_be_when_hitstun_ends(self):
        for hitstun in 10.0, 9.5:  # Acting 10 frames from now, after 9 frames of decay.
            with self.subTest(hitstun=hitstun):
                self.fighter(0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=hitstun)
                self.assertMoved(self.drawn(), self.moved('fox-knockback', (0, -1.5), carry(1.5, 9)))

    def test_a_meteor_that_up_b_can_cancel_draws_none(self):
        # Up-B cancels it once its countdown is done (here from 5 frames on), if up-B
        # wasn't pressed in the 40 frames before: 36 frames ago is 40 by then.
        for countdown, since in (0, 255), (5, 36):
            with self.subTest(countdown=countdown, since=since):
                self.fighter(0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=20.0, meteor=1,
                             countdown=countdown, since=since)
                self.assertEqual(self.drawn(), [])
        # Pressed 35 frames ago it isn't there yet: until it is, where hitstun ends.
        self.fighter(0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=20.0, meteor=1, countdown=5, since=35)
        self.assertMoved(self.drawn(), self.moved('fox-knockback', (0, -1.5), carry(1.5, 19)))
        # Hitstun ending on the frame it could cancel: no cancel.
        self.fighter(0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=5.0, meteor=1, countdown=5)
        self.assertMoved(self.drawn(), self.moved('fox-knockback', (0, -1.5), carry(1.5, 4)))
        # Out of hitstun the meteor bytes mean nothing.
        self.fighter(0, (0, -1.5), meteor=1)
        self.assertMoved(self.drawn(), self.moved('fox-knockback', (0, -1.5), carry(1.5)))

    def test_nothing_without_a_ring_to_draw(self):
        for what, kb, kwargs in (('no knockback', (0, 0), {}), ('on the ground', (0, -1), {'air': 0}),
                                 ('under a unit of carry', (0, -.25), {}),
                                 ('in Firefox', (0, -1), {'state': self.FIREFOX}),
                                 ('Falco, for the Fox code', (0, -1), {'slug': 'falco'})):
            with self.subTest(what):
                self.m.players = {}
                self.fighter(0, kb, **kwargs)
                self.assertEqual(self.drawn(), [])
                self.assertEqual(self.m.named('Stage_GetExternalID'), [])

    def test_each_fox_gets_its_own_ring(self):
        # A ditto or doubles: the code can't tell which is you, so each Fox
        # with knockback left gets one, in slot order.
        self.fighter(0, (0, -1))
        self.fighter(1, (0, -2), 'falco')
        self.fighter(2, (.6, -.8))
        self.fighter(3, (0, 0))
        self.assertMoved(self.drawn(), self.moved('fox-knockback', (0, -1), carry(1)) +
                         self.moved('fox-knockback', (.6, -.8), carry(1)))
        self.assertEqual(len(self.m.named('Stage_GetLeftOfLineCoordinates')), 1)  # The ledges once.

    def test_other_stages_draw_nothing(self):
        self.fighter(0, (0, -1))
        for stage in (0, 4, 22, 255):
            with self.subTest(stage=stage):
                self.m.stage = stage
                self.assertEqual(self.drawn(), [])
                self.assertEqual(self.m.named('Stage_GetLeftOfLineCoordinates'), [])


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
            hook, words = code(slug)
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


class CombinedTests(unittest.TestCase):
    """The All Characters code: every character's guide in one code, the same
    shapes the separate codes draw, and Fox's and Falco's knockback rings."""
    LEDGES = KnockbackTests.LEDGES
    FALL, FIREFOX = KnockbackTests.FALL, KnockbackTests.FIREFOX
    KINDS = {slug: kind for slug, _, kind, *_ in numbers.CHARACTERS}

    @classmethod
    def setUpClass(cls):
        cls.m = Machine(('all',))
        cls.m.start_match('all')
        cls.characters, cls.knockbacks = combined()

    def setUp(self):
        self.m.players, self.m.stage, self.m.ledges = {}, 32, self.LEDGES
        self.m.common(DECAY)

    def fighter(self, slot, kb, slug='fox', **kwargs):
        KnockbackTests.fighter(self, slot, kb, slug, **kwargs)

    def guide(self, slug):
        return dict(self.characters)[self.KINDS[slug]]

    def knockback(self, slug):
        """(the grayed guide, the moved half) of slug's knockback entry."""
        return next((grayed, moved) for kind, _, _, grayed, moved in self.knockbacks if kind == self.KINDS[slug])

    def drawn(self):
        self.m.draw('all')
        return self.m.drawn()

    def assertDrawn(self, actual, wanted):
        DrawTests.assertDrawn(self, actual, wanted)

    def test_every_character_with_a_code_is_in_it_once(self):
        self.assertEqual([kind for kind, _ in self.characters], [kind for _, _, kind, *_ in numbers.CHARACTERS])
        self.assertEqual([(kind, first, last) for kind, first, last, *_ in self.knockbacks],
                         [(self.KINDS[slug], *numbers.UPB_STATES[slug]) for slug in ('fox', 'falco')])

    def test_each_guide_is_the_separate_codes_together(self):
        for slug, *_ in numbers.CHARACTERS:
            with self.subTest(slug=slug):
                regular = shapes(slug)
                if f'{slug}-b0xx' not in CODES:
                    wanted = regular  # A path: the dots and the X.
                else:
                    # The Landing Line under the rest, the ring, the B0XX dots, then the bar and the X.
                    landing = shapes(f'{slug}-landing') if f'{slug}-landing' in CODES else []
                    wanted = landing + regular[:-2] + shapes(f'{slug}-b0xx')[:-2] + regular[-2:]
                self.assertEqual(self.guide(slug), wanted)

    def test_each_character_in_the_match_draws_its_guide_at_both_ledges(self):
        for slug, *_ in numbers.CHARACTERS:
            with self.subTest(slug=slug):
                self.m.players = {}
                self.m.add_player(1, self.KINDS[slug])
                self.assertDrawn(self.drawn(), place(self.guide(slug), *self.LEDGES))

    def test_several_characters_draw_once_each_in_the_codes_order(self):
        self.m.add_player(0, self.KINDS['marth'])
        self.m.add_player(2, self.KINDS['fox'])
        self.m.add_player(5, self.KINDS['fox'])  # A ditto: one guide.
        self.assertDrawn(self.drawn(), place(self.guide('fox'), *self.LEDGES) + place(self.guide('marth'), *self.LEDGES))

    def test_the_knockback_entry_is_the_add_ons_with_the_b0xx_dots_below_level(self):
        for slug in 'fox', 'falco':
            with self.subTest(slug=slug):
                addon, (grayed, moved) = shapes(f'{slug}-knockback'), self.knockback(slug)
                guide = self.guide(slug)
                b0xx = {(point, s[3]) for s in shapes(f'{slug}-b0xx')[:-2] for point in s[4]}
                below = {dot for dot in b0xx if dot[0][1] <= -13}  # At or below the X.
                self.assertTrue(below and below != b0xx)
                # The moved half: the add-on's moved ring, gap fill included, then
                # the B0XX dots at or below the X.
                self.assertEqual(moved[:6], addon[5:])
                self.assertTrue(all(s[5] for s in moved))
                self.assertEqual({(point, s[3]) for s in moved[6:] for point in s[4]}, below)
                # The guide to draw instead: the Landing Line, the ring above level
                # as the guide has it (its 2 sides of gap fill, stretch, bit and tick),
                # the add-on's gray for the rest (no fill), the B0XX dots above the X
                # as they are and the rest in gray, then the bar and the X.
                self.assertEqual(grayed[:3], shapes(f'{slug}-landing'))
                self.assertEqual(grayed[3][4], guide[3][4][:40])
                self.assertEqual(grayed[4:6], [guide[4], guide[7]])
                self.assertEqual(grayed[6][4], guide[10][4][:2])
                self.assertEqual(grayed[7:12], addon[:5])
                dots = grayed[12:-2]
                self.assertEqual({(point, s[3]) for s in dots if s[3] != numbers.GRAY for point in s[4]}, b0xx - below)
                self.assertEqual({point for s in dots if s[3] == numbers.GRAY for point in s[4]},
                                 {point for point, _ in below})
                self.assertEqual(grayed[-2:], guide[-2:])
                self.assertFalse(any(s[5] for s in grayed))

    def test_knockback_left_draws_the_grayed_guide_and_the_moved_half(self):
        self.fighter(0, (0, -1))
        grayed, moved = self.knockback('fox')
        self.assertDrawn(self.drawn(), place(grayed, *self.LEDGES) + place(moved, *self.LEDGES, (0.0, carry(1))))

    def test_each_fighter_with_knockback_gets_its_own_ring(self):
        self.fighter(0, (0, -1))
        self.fighter(2, (.6, -.8))
        self.fighter(3, (0, -2), 'falco')
        self.fighter(4, (0, 0))
        (fox, fox_moved), (falco, falco_moved), lift = self.knockback('fox'), self.knockback('falco'), carry(1)
        self.assertDrawn(self.drawn(), place(fox, *self.LEDGES) + place(falco, *self.LEDGES) +
                         place(fox_moved, *self.LEDGES, (0.0, lift)) +
                         place(fox_moved, *self.LEDGES, (-.6 * lift, .8 * lift)) +
                         place(falco_moved, *self.LEDGES, (0.0, carry(2))))

    def test_a_fox_with_no_knockback_left_still_draws_the_regular_guide(self):
        self.fighter(0, (0, 0))
        self.fighter(3, (0, -2), 'falco')
        falco, falco_moved = self.knockback('falco')
        self.assertDrawn(self.drawn(), place(self.guide('fox'), *self.LEDGES) + place(falco, *self.LEDGES) +
                         place(falco_moved, *self.LEDGES, (0.0, carry(2))))

    def test_no_knockback_ring_once_the_up_b_starts(self):
        self.fighter(0, (0, -1), state=self.FIREFOX)
        self.assertDrawn(self.drawn(), place(self.guide('fox'), *self.LEDGES))

    def test_nothing_for_characters_without_a_guide_other_stages_or_passes(self):
        self.m.add_player(0, 14)  # Yoshi
        self.m.add_player(1, 3)  # Donkey Kong
        self.assertEqual(self.drawn(), [])
        self.m.players = {}
        self.m.add_player(0, self.KINDS['fox'])
        for stage in (0, 1, 4, 22, 24, 33, 255):
            with self.subTest(stage=stage):
                self.m.stage = stage
                self.m.draw('all')
                self.assertEqual(self.m.fifo, [])
                self.assertEqual(self.m.named('Stage_GetLeftOfLineCoordinates'), [])
        self.m.stage = 32
        for pass_number in (0, 1, 3):
            with self.subTest(pass_number=pass_number):
                self.m.draw('all', pass_number)
                self.assertEqual(self.m.calls, [])


class AllInOneTests(unittest.TestCase):
    """Fox's and Falco's All-in-One codes: each is its character's part of the
    All Characters code, on its own."""
    LEDGES = KnockbackTests.LEDGES
    FALL = KnockbackTests.FALL
    KINDS = CombinedTests.KINDS

    @classmethod
    def setUpClass(cls):
        cls.m = Machine(('fox-all', 'falco-all'))
        for slug in ('fox-all', 'falco-all'):
            cls.m.start_match(slug)
        cls.everyone = combined()

    def setUp(self):
        self.m.players, self.m.stage, self.m.ledges = {}, 32, self.LEDGES
        self.m.common(DECAY)

    def test_each_is_its_characters_part_of_the_all_characters_code(self):
        characters, knockbacks = self.everyone
        for slug in 'fox', 'falco':
            with self.subTest(slug=slug):
                kind = self.KINDS[slug]
                self.assertEqual(combined(f'{slug}-all'),
                                 ([c for c in characters if c[0] == kind], [k for k in knockbacks if k[0] == kind]))

    def test_each_draws_only_for_its_character(self):
        (fox,), _ = combined('fox-all')
        (falco,), _ = combined('falco-all')
        self.m.add_player(0, self.KINDS['fox'])
        self.m.draw('fox-all')
        DrawTests.assertDrawn(self, self.m.drawn(), place(fox[1], *self.LEDGES))
        self.m.draw('falco-all')
        self.assertEqual(self.m.fifo, [])
        self.m.add_player(3, self.KINDS['falco'])
        self.m.draw('falco-all')
        DrawTests.assertDrawn(self, self.m.drawn(), place(falco[1], *self.LEDGES))

    def test_knockback_left_draws_the_grayed_guide_and_the_moved_half(self):
        _, ((_, _, _, grayed, moved),) = combined('fox-all')
        KnockbackTests.fighter(self, 0, (0, -1))
        self.m.draw('fox-all')
        DrawTests.assertDrawn(self, self.m.drawn(), place(grayed, *self.LEDGES) +
                              place(moved, *self.LEDGES, (0.0, carry(1))))

if __name__ == "__main__":
    unittest.main()
