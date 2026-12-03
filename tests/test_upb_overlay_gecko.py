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
# The scene controller (major, pending, previous, minor), and Slippi's online
# data buffer through r13, its first byte the local player's port.
SCENE, ODB_POINTER, ODB = 0x80479D30, R13 - 0x49E4, 0x80E90000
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
    0x80051EC8: 'GrColl_RaycastMultiple', 0x8003241C: 'PlayerBlock_LoadSlotType',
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
    moved is a knockback ring's shape, which moves with the carry."""
    found = []
    for line in numbers.asm_path(CODES[slug]).read_text().splitlines():
        line = line.split('#')[0].strip()
        if line.startswith('shape '):
            kind, width, count, color, *moved = (part.strip() for part in line[6:].split(','))
            found.append((GX[kind], int(width), int(count), int(color, 16), [], bool(moved and int(moved[0]))))
        elif line.startswith('point '):
            found[-1][4].append(tuple(f32(float(part)) for part in line[6:].split(',')))
    return found


def combined(key):
    """An All-in-One code's lists from its .asm: [(kind, shapes)] and
    [(kind, first, last, grayed guide, moved ring)], shapes as shapes() gives
    them."""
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
            current = knockbacks[-1][4]  # Then the moved ring.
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


def box_hits(x0, y0, x1, y1, checks, edge, bottom):
    """Whether the line from (x0, y0) to (x1, y1) crosses a box from x -edge to
    edge and y 0 down to bottom, by the kinds in checks, the way the game counts
    each: floors going down, ceilings going up, walls going in."""
    if checks & 1 and y0 >= 0 > y1 and -edge <= x0 + (x1 - x0) * y0 / (y0 - y1) <= edge:
        return True
    if checks & 2 and y0 <= bottom < y1 and -edge <= x0 + (x1 - x0) * (bottom - y0) / (y1 - y0) <= edge:
        return True
    if checks & 0xC:
        for side in (-1, 1):
            if side * x0 >= edge and side * x1 < edge:
                at = y0 + (y1 - y0) * (side * edge - x0) / (x1 - x0)
                if bottom <= at <= 0:
                    return True
    return False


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
            if i:
                allocation += (4 * len(previous) + 0xFFF) & ~0xFFF
            previous = words
            end = allocation + 4 * (len(words) - 1)
            words[-1] = 0x48000000 | ((hook + 4 - end) & 0x3FFFFFC)
            self.cpu.mem_write(allocation, struct.pack(f">{len(words)}I", *words))
            self.w(hook, 0x48000000 | ((allocation - hook) & 0x3FFFFFC))
            self.allocations[slug], self.gobjs[slug] = allocation, 0x80E00000 + i * 0x100
        self.stage, self.ledges, self.created = 32, ((-85.57, 0.0), (85.57, 0.0)), None
        self.stage_bottom = None  # The box GrColl_RaycastMultiple checks against: none.
        self.players = {}  # slot: (gobj, kind)
        self.slot_types = {}  # slot: 1 for a CPU; otherwise human (0)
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
        elif name == 'PlayerBlock_LoadSlotType':
            assert args[0] < 6, 'slot in range'
            cpu.reg_write(gpr(3), self.slot_types.get(args[0], 0))
        elif name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), 0x80D00000)
        elif name == 'GrColl_RaycastMultiple':
            line = tuple(self.fpr(n) for n in range(1, 5))
            self.calls[-1] = (name, (*line, args[4], cpu.reg_read(gpr(8)), cpu.reg_read(gpr(9)), args[:4]))
            cpu.reg_write(gpr(3), int(self.hits(*line, args[4])))
        # Clobber the volatile registers and cr0 the way a real call may.
        for n in (0, 4, 5, 6, 7, 8, 9, 10, 11, 12):
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{n}"), 0x7FF8DEAD00000000 | n)
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def fpr(self, n):
        return struct.unpack('>d', struct.pack('>Q', self.cpu.reg_read(getattr(reg, f"UC_PPC_REG_FPR{n}"))))[0]

    def hits(self, x0, y0, x1, y1, checks):
        """mpCheckMultiple against a box for the stage, between the ledges and
        from y 0 down to stage_bottom: its top a floor (1), crossed going down,
        its bottom a ceiling (2), crossed going up, its sides walls (4 and 8),
        crossed going in."""
        if self.stage_bottom is None:
            return False
        return box_hits(x0, y0, x1, y1, checks, self.ledges[1][0], self.stage_bottom)

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    def scene(self, major=2, minor=2, local=None):
        """The scene (a VS match by default), and with local, Slippi's online data
        buffer with that port as yours; without it, no buffer."""
        self.w(SCENE, major << 24 | minor)
        self.w(ODB_POINTER, 0 if local is None else ODB)
        self.w(ODB, (local or 0) << 24)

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
                self.assertEqual((gobj, link, priority), (m.gobjs[slug], 5, 0))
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
            if character.combined:
                continue  # AllInOneTests.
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
        m.add_player(0, CODES['zelda'].kind)
        m.stage, m.ledges = 8, ((-70.5, 2.25), (81.25, -3.5))
        m.draw('zelda')
        self.assertDrawn(m.drawn(), expected('zelda', *m.ledges))

    def test_fox_on_final_destination_by_hand(self):
        # Target: (2 ECB + 11 snap) / 2 = 6.5 out, 13 down. Ring: 81.5, but for
        # the 16.84 degrees either side of straight the stick can't aim: the
        # least tilted axis, 23/80, with the most the circle allows, 76/80. Above
        # level, where Firefox comes down, it's around the snap: the top of the
        # 9-tall box, 4.5 above the X. It goes on over the stage to 133 degrees.
        m = self.m
        m.add_player(3, CODES['fox'].kind)
        m.stage, m.ledges = 32, ((-85.5657, 0.0), (85.5657, 0.0))
        m.draw('fox')
        batches = m.drawn()
        self.assertEqual([batch[:3] for batch in batches],
                         ([(0x80, 0, 96), (0xB0, 10, 8), (0xB0, 10, 16), (0xB0, 10, 16), (0xB0, 10, 12)] +
                          [(0xB0, 10, 3)] * 3 + [(0xA8, 12, 6), (0xA8, 12, 2), (0xA8, 12, 4)]) * 2)
        rounded = lambda v: (round(v[0], 2), round(v[1], 2), v[3])
        fill = batches[11][3]
        left, right = batches[1:11], batches[12:]
        right = right[:4] + right[7:]  # The ring's stretches, ticks, bar and X; the bits are below.
        gap = math.degrees(math.atan2(23, 76))
        # First, each side of each gap filled faint red (premultiplied), from 2
        # degrees off straight to the gap's edge, in 4 quads from 6 inside the
        # ring (75.5) to 6 outside (87.5), where the ticks reach, around the snap
        # above level and the X below.
        at = lambda degrees, r, y: (round(92.0657 + r * math.cos(math.radians(degrees)), 2),
                                    round(y + r * math.sin(math.radians(degrees)), 2), 0x40000040)
        quads = []
        for straight, side, y in ((90, 1, -8.5), (90, -1, -8.5), (0, 1, -8.5), (0, -1, -13), (-90, 1, -13),
                                  (-90, -1, -13)):
            for i in range(4):
                a0, a1 = (straight + side * (2 + (gap - 2) * j / 4) for j in (i, i + 1))
                quads += [at(a0, 75.5, y), at(a0, 87.5, y), at(a1, 87.5, y), at(a1, 75.5, y)]
        self.assertEqual([rounded(v) for v in fill], quads)
        ring = lambda degrees, y=-13: (round(92.0657 + 81.5 * math.cos(math.radians(degrees)), 2),
                                       round(y + 81.5 * math.sin(math.radians(degrees)), 2), 0x30C8FFFF)
        # Over the stage from 133 degrees and out and up, around the snap, then
        # out and down, and in under the stage to 30 degrees short of level,
        # around the X.
        self.assertEqual([rounded(right[i][3][j]) for i in range(4) for j in (0, -1)],
                         [ring(133, -8.5), ring(90 + gap, -8.5), ring(90 - gap, -8.5), ring(gap, -8.5)] +
                         [ring(a) for a in (-gap, gap - 90, -90 - gap, -150)])
        self.assertEqual(rounded(right[0][3][0]), (36.48, 51.11, 0x30C8FFFF))
        self.assertEqual(rounded(right[1][3][0]), (115.67, 69.51, 0x30C8FFFF))
        self.assertEqual(rounded(right[3][3][-1]), (21.48, -53.75, 0x30C8FFFF))
        self.assertEqual(rounded(left[1][3][0]), (-115.67, 69.51, 0x30C8FFFF))
        # A tick across the ring above the snap, and level with and below the X:
        # 6 each side of 81.5.
        self.assertEqual([rounded(v)[:2] for v in right[4][3]],
                         [(92.07, 67.0), (92.07, 79.0), (167.57, -13.0), (179.57, -13.0), (92.07, -88.5), (92.07, -100.5)])
        self.assertEqual([rounded(v)[:2] for v in left[7][3]][2:4], [(-167.57, -13.0), (-179.57, -13.0)])
        # The bar over the X where coming down snaps, as wide as the X.
        self.assertEqual([rounded(v) for v in right[5][3]], [(89.57, -8.5, 0xFFFFFFFF), (94.57, -8.5, 0xFFFFFFFF)])
        self.assertEqual([rounded(v) for v in right[6][3]],
                         [(89.57, -15.5, 0xFFFFFFFF), (94.57, -10.5, 0xFFFFFFFF),
                          (89.57, -10.5, 0xFFFFFFFF), (94.57, -15.5, 0xFFFFFFFF)])
        self.assertEqual(rounded(left[8][3][0]), (-89.57, -8.5, 0xFFFFFFFF))
        self.assertEqual(rounded(left[9][3][0]), (-89.57, -15.5, 0xFFFFFFFF))
        # A bit of ring through each tick, 2 degrees either side, at 81.5.
        bits = batches[16:19]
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


def fighter(m, slot, kb, slug='fox', state=29, air=1, hitstun=0.0, meteor=0, countdown=0, since=255):
    """A fighter in slot with knockback kb left, in `state` (29 is Fall); with
    hitstun left, the damage state's meteor bytes and frames since up-B was
    pressed."""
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


class AllInOneTests(unittest.TestCase):
    """Fox's and Falco's All-in-One codes: the regular code and the Landing
    Line in one, and for each of them with knockback left, the ring grayed out
    to a faint line and drawn again moved back against how far the knockback
    will still carry them, as Up-B Sweetspot's UpB_DrawRings does, faded out
    where the stage is in the way."""
    DAMAGE_FLY_N, FIREFOX = 88, 354
    LEDGES = ((-85.5657, 0.0), (85.5657, 0.0))
    KINDS = {slug: kind for slug, _, kind, *_ in numbers.CHARACTERS}

    @classmethod
    def setUpClass(cls):
        cls.m = Machine(('fox-all', 'falco-all'))
        for slug in ('fox-all', 'falco-all'):
            cls.m.start_match(slug)
        cls.lists = {slug: combined(f'{slug}-all') for slug in ('fox', 'falco')}

    def setUp(self):
        self.m.players, self.m.stage, self.m.ledges, self.m.stage_bottom = {}, 32, self.LEDGES, None
        self.m.slot_types = {}
        self.m.scene()
        self.m.common(DECAY)

    def guide(self, slug='fox'):
        (kind, shapes_), = self.lists[slug][0]
        return shapes_

    def knockback(self, slug='fox'):
        """(the grayed guide, the moved ring) of slug's knockback entry."""
        (_, _, _, grayed, moved), = self.lists[slug][1]
        return grayed, moved

    def drawn(self, slug='fox'):
        self.m.draw(f'{slug}-all')
        return self.m.drawn()

    def assertDrawn(self, actual, wanted):
        DrawTests.assertDrawn(self, actual, wanted)

    def knocked(self, kb, slug='fox', **kwargs):
        """What the code draws for one fighter with knockback kb left and a ring
        to draw, moved back `distance` against it."""
        grayed, moved = self.knockback(slug)
        size = math.hypot(*kb)
        def wanted(distance):
            return place(grayed, *self.LEDGES) + place(moved, *self.LEDGES,
                                                       (-distance * kb[0] / size, -distance * kb[1] / size))
        return wanted

    def test_each_holds_its_own_character_and_up_b(self):
        for slug in 'fox', 'falco':
            with self.subTest(slug=slug):
                characters, knockbacks = self.lists[slug]
                self.assertEqual([kind for kind, _ in characters], [self.KINDS[slug]])
                self.assertEqual([(kind, first, last) for kind, first, last, *_ in knockbacks],
                                 [(self.KINDS[slug], *numbers.UPB_STATES[slug])])

    def test_the_guide_is_the_separate_codes_together(self):
        for slug in 'fox', 'falco':
            with self.subTest(slug=slug):
                # The regular code's, with the Landing Line under it. The B0XX dots stay their own code.
                self.assertEqual(self.guide(slug), shapes(f'{slug}-landing') + shapes(slug))

    def test_the_knockback_entry_grays_the_whole_ring_and_moves_all_of_it(self):
        for slug in 'fox', 'falco':
            with self.subTest(slug=slug):
                guide, (grayed, moved) = self.guide(slug), self.knockback(slug)
                # The guide: Landing Line, gap fill, the ring's 4 stretches and 3 bits,
                # ticks, bar, X. The ring is the gap fill through the ticks.
                ring = guide[3:12]
                self.assertEqual(ring[0][3], numbers.GAP_FILL)
                # Drawn instead: the Landing Line, the ring in the faint gray where it is,
                # with no gap fill, then the bar and the X; none of it moves.
                self.assertEqual(grayed[:3], guide[:3])
                self.assertEqual(grayed[3:-2], [(k, w, c, numbers.GRAY, p, False) for k, w, c, _, p, _ in ring[1:]])
                self.assertEqual(grayed[-2:], guide[-2:])
                self.assertFalse(any(s[5] for s in grayed))
                # Then the whole ring, gap fill and ticks included, in its colors, moved.
                self.assertEqual(moved, [(*s[:5], True) for s in ring])
                self.assertEqual(numbers.GRAY, 0x28282828)  # The faintest white, premultiplied.

    def test_each_draws_only_for_its_character(self):
        self.m.add_player(0, self.KINDS['fox'])
        self.assertDrawn(self.drawn('fox'), place(self.guide('fox'), *self.LEDGES))
        self.drawn('falco')
        self.assertEqual(self.m.fifo, [])
        self.m.add_player(3, self.KINDS['falco'])
        self.assertDrawn(self.drawn('falco'), place(self.guide('falco'), *self.LEDGES))

    def test_knocked_straight_down_the_ring_is_higher_by_the_carry(self):
        for slug in 'fox', 'falco':
            with self.subTest(slug=slug):
                self.m.players = {}
                fighter(self.m, 0, (0, -1), slug)
                self.assertAlmostEqual(carry(1), 9.31, 2)
                self.assertDrawn(self.drawn(slug), self.knocked((0, -1), slug)(carry(1)))
                self.assertEqual(self.m.named('GrColl_RaycastMultiple')[0][4:7], (0xF, 0xFFFFFFFF, 0xFFFFFFFF))

    def test_it_moves_back_along_the_knockbacks_angle_the_same_way_off_both_ledges(self):
        fighter(self.m, 0, (0.9, -1.2))  # 1.5 a frame, down and to the right.
        # Left and up by 0.6 and 0.8 of the carry off both ledges: the move isn't mirrored.
        self.assertDrawn(self.drawn(), self.knocked((0.9, -1.2))(carry(1.5)))

    def test_the_decay_is_the_games(self):
        self.m.common(f32(.102))
        fighter(self.m, 0, (0, -1))
        self.assertDrawn(self.drawn(), self.knocked((0, -1))(carry(1, decay=f32(.102))))

    def test_it_follows_the_knockback_down_to_the_last_of_it(self):
        fighter(self.m, 0, (0, -.25))  # 0.49 more.
        self.assertDrawn(self.drawn(), self.knocked((0, -.25))(carry(.25)))
        self.assertAlmostEqual(carry(.25), .49, 2)

    def test_in_hitstun_its_where_it_will_be_when_hitstun_ends(self):
        for hitstun in 10.0, 9.5:  # Acting 10 frames from now, after 9 frames of decay.
            with self.subTest(hitstun=hitstun):
                fighter(self.m, 0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=hitstun)
                self.assertDrawn(self.drawn(), self.knocked((0, -1.5))(carry(1.5, 9)))

    def test_a_meteor_that_up_b_can_cancel_has_no_knockback_ring(self):
        wanted, regular = self.knocked((0, -1.5)), place(self.guide(), *self.LEDGES)
        # Up-B cancels it once its countdown is done (here from 5 frames on), if up-B
        # wasn't pressed in the 40 frames before: 36 frames ago is 40 by then.
        for countdown, since in (0, 255), (5, 36):
            with self.subTest(countdown=countdown, since=since):
                fighter(self.m, 0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=20.0, meteor=1,
                        countdown=countdown, since=since)
                self.assertDrawn(self.drawn(), regular)
        # Pressed 35 frames ago it isn't there yet: until it is, where hitstun ends.
        fighter(self.m, 0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=20.0, meteor=1, countdown=5, since=35)
        self.assertDrawn(self.drawn(), wanted(carry(1.5, 19)))
        # Hitstun ending on the frame it could cancel: no cancel.
        fighter(self.m, 0, (0, -1.5), state=self.DAMAGE_FLY_N, hitstun=5.0, meteor=1, countdown=5)
        self.assertDrawn(self.drawn(), wanted(carry(1.5, 4)))
        # Out of hitstun the meteor bytes mean nothing.
        fighter(self.m, 0, (0, -1.5), meteor=1)
        self.assertDrawn(self.drawn(), wanted(carry(1.5)))

    def test_without_a_ring_to_draw_its_the_regular_guide(self):
        for what, kb, kwargs in (('no knockback', (0, 0), {}), ('on the ground', (0, -1), {'air': 0}),
                                 ('less than a frame of decay', (0, -.04), {}),
                                 ('in Firefox', (0, -1), {'state': self.FIREFOX})):
            with self.subTest(what):
                self.m.players = {}
                fighter(self.m, 0, kb, **kwargs)
                self.assertDrawn(self.drawn(), place(self.guide(), *self.LEDGES))
                self.assertEqual(self.m.named('GrColl_RaycastMultiple'), [])

    def test_each_human_fox_with_knockback_gets_its_own_ring(self):
        # A ditto or doubles on one console: each human Fox with knockback left
        # gets one, in slot order, over the guide grayed once.
        fighter(self.m, 0, (0, -1))
        fighter(self.m, 2, (.6, -.8))
        fighter(self.m, 3, (0, 0))
        grayed, moved = self.knockback()
        lift = carry(1)
        self.assertDrawn(self.drawn(), place(grayed, *self.LEDGES) + place(moved, *self.LEDGES, (0.0, lift)) +
                         place(moved, *self.LEDGES, (-.6 * lift, .8 * lift)))

    def test_a_cpus_knockback_doesnt_move_the_ring(self):
        # You and a CPU Fox, both knocked off: only yours moves it.
        fighter(self.m, 0, (0, -1))
        fighter(self.m, 1, (.6, -.8))
        self.m.slot_types = {1: 1}
        self.assertDrawn(self.drawn(), self.knocked((0, -1))(carry(1)))
        self.assertEqual([args[0] for args in self.m.named('PlayerBlock_LoadSlotType')], [0, 1])
        # The CPU alone: the regular guide, still drawn for the Fox in the match.
        self.m.players = {}
        fighter(self.m, 1, (.6, -.8))
        self.assertDrawn(self.drawn(), place(self.guide(), *self.LEDGES))
        self.assertEqual(self.m.named('GrColl_RaycastMultiple'), [])
        # And a Falco's All-in-One for a CPU Falco.
        self.m.players = {}
        fighter(self.m, 0, (0, 0))
        fighter(self.m, 1, (0, -1), 'falco')
        self.assertDrawn(self.drawn('falco'), place(self.guide('falco'), *self.LEDGES))

    def test_online_only_the_local_players_knockback_moves_it(self):
        # A Slippi online ditto, you in port 2: both are human, but your
        # opponent's knockback doesn't move it.
        self.m.scene(8, 2, local=1)
        fighter(self.m, 0, (.6, -.8))
        fighter(self.m, 1, (0, -1))
        self.assertDrawn(self.drawn(), self.knocked((0, -1))(carry(1)))
        self.assertEqual(self.m.named('PlayerBlock_LoadSlotType'), [])
        self.m.scene(8, 2, local=0)
        self.assertDrawn(self.drawn(), self.knocked((.6, -.8))(carry(1)))

    def test_outside_an_online_match_its_every_human(self):
        fighter(self.m, 0, (.6, -.8))
        fighter(self.m, 1, (0, -1))
        self.m.slot_types = {0: 1}
        # Slippi's buffer left over from an online match, in a VS match, or an online
        # match without one: the slot types decide.
        for major, minor, local in (2, 2, 0), (8, 2, None), (8, 0, 0), (2, 8, 0):
            with self.subTest(scene=(major, minor), local=local):
                self.m.scene(major, minor, local)
                self.assertDrawn(self.drawn(), self.knocked((0, -1))(carry(1)))

    def test_the_knockback_ring_fades_out_where_the_stage_is_in_the_way(self):
        # Knocked down at 2 a frame, the ring moves up 38.2. The probe's stage runs
        # between the ledges from y 0 down to -40, just above the ring under it.
        self.m.stage_bottom = -40.0
        fighter(self.m, 0, (0, -2))
        lift = carry(2)
        wanted = self.knocked((0, -2))(lift)
        drawn = self.drawn()
        self.assertEqual([batch[:3] for batch in drawn], [batch[:3] for batch in wanted])
        grayed = 2 * len(self.knockback()[0])  # The grayed guide at both ledges, unchecked, comes first.
        blocked = 0
        for index, (got_batch, want_batch) in enumerate(zip(drawn, wanted)):
            for got, want in zip(got_batch[3], want_batch[3]):
                self.assertAlmostEqual(got[0], want[0], places=3)
                self.assertAlmostEqual(got[1], want[1], places=3)
                if index < grayed:
                    self.assertEqual(got[3], want[3])
                    continue
                # Any surface going down from where it is, or a ceiling or wall coming back.
                x, y = want[0], want[1]
                stopped = (box_hits(x, y, x, y - lift, 0xF, self.LEDGES[1][0], -40.0) or
                           box_hits(x, y - lift, x, y, 0xE, self.LEDGES[1][0], -40.0))
                blocked += stopped
                self.assertEqual(got[3], 0 if stopped else want[3], (x, y))
        self.assertGreater(blocked, 0)
        # Each point asks the game: along the carry with every kind of line, then, if
        # that was clear, back the other way with ceilings and walls.
        calls = self.m.named('GrColl_RaycastMultiple')
        x0, y0, x1, y1, checks, skip, only, outs = calls[0]
        self.assertAlmostEqual(y1, y0 - lift, places=3)
        self.assertEqual((x1, checks, skip, only, outs), (x0, 0xF, 0xFFFFFFFF, 0xFFFFFFFF, (0, 0, 0, 0)))
        self.assertEqual(calls[1][:5], (x1, y1, x0, y0, 0xE))

    def test_other_stages_and_passes_draw_nothing(self):
        fighter(self.m, 0, (0, -1))
        for stage in (0, 1, 4, 22, 24, 33, 255):
            with self.subTest(stage=stage):
                self.m.stage = stage
                self.assertEqual(self.drawn(), [])
                self.assertEqual(self.m.named('Stage_GetLeftOfLineCoordinates'), [])
        self.m.stage = 32
        for pass_number in (0, 1, 3):
            with self.subTest(pass_number=pass_number):
                self.m.draw('fox-all', pass_number)
                self.assertEqual(self.m.calls, [])


if __name__ == "__main__":
    unittest.main()
