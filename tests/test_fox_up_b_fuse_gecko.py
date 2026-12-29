"""Execute the Fox Up-B Fuse Gecko code in a PowerPC emulator.

python scripts/build_fox_up_b_fuse_gecko.py
python tests/test_fox_up_b_fuse_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported). The
fighter GX callback is a stand-in with the real one's frame, the natives the
fuse calls are stubbed, and the GX FIFO writes are recorded, so this checks the
tint the renderer gets and what the code asks the GPU to draw. The checks
alongside the other codes use their committed .gct files. With melee.iso at the
repo root, the hook, the camera flag, Fox's state table and PlFx.dat's charge
script are checked against the disc.
"""
from pathlib import Path
import random
import re
import struct
import sys
import unittest

from test_invincibility_gecko import (FT, HURT_STATUS, OBJ, ROOT, Machine as OverlayMachine, Uc,
                                      UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE, gpr,
                                      install, reg)
from unicorn import UC_HOOK_MEM_WRITE

CODES = ROOT / "slippi-gecko-codes"
FOLDER = CODES / "fox-up-b-fuse"
GCT, TEXT = FOLDER / "fox-up-b-fuse.gct", FOLDER / "fox-up-b-fuse.txt"
ISO = ROOT / "melee.iso"
CALLBACK, OVERLAY_HOOK, STOPLIGHT_HOOK, HOOK = 0x80080E18, 0x80080E18, 0x80080E1C, 0x80080E20
RENDERER, CAMERA_FLAG, FIFO, CAMERA = 0x800805C8, 0x80031060, 0xCC008000, 0x80D00000
# The fighter GX callback with its real frame (stwu r1,-160), reduced to its renderer call.
CALLBACK_STUB = bytes.fromhex("7C0802A6 90010004 9421FF60 38A00001 4BFFF7A1 800100A4 382100A0 7C0803A6 4E800020")
FTKIND_FOX, FTKIND_FALCO = 1, 22
HOLD, HOLD_AIR, LAUNCH, WAIT = 353, 354, 355, 14
GREEN, MAGENTA = 0x8DFF6E96, 0xFF50FF96  # The line colors' Green and Magenta at alpha 150.
CYAN = 0x00FFFF96  # Invincible or intangible.
# The fuse: its windows, its size and its colors (premultiplied at alpha 230).
SEGMENTS = [(0, 20), (20, 33), (33, 43)]
UNIT, LIFT, SAFE_HALF, FIRE_HALF, PAD, SPARK_W, SPARK_H = .4, 18, .5, 1, .3, .3, 1.6
SAFE_COLOR, FIRE_COLOR = (127, 230, 99, 230), (230, 72, 230, 230)
BACKING, SPARK = (14, 14, 14, 180), (255, 250, 200, 255)
# The invincibility fuse, which Recovery Punish Timing adds just above it.
INV_LIFT, INV_SPARK_H, INV_COLOR = 21.0, 1.0, (0, 230, 230, 230)
GX_QUADS = 0x80
NATIVES = {
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm', 0x8036199C: 'HSD_SetupRenderMode',
    0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt', 0x8033BF00: 'GXSetVtxDesc',
    0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin', CAMERA_FLAG: 'Camera_GetFlag',
}


def expected_fuse(x, y, z, frame):
    """The fuse's quads as (x0, y0, x1, y1, color): the backing, the unburnt windows, the spark."""
    left, cy = x - 43 * UNIT / 2, y + LIFT
    quads = []
    for i, (start, end) in enumerate(SEGMENTS):
        half = (FIRE_HALF if i == 1 else SAFE_HALF) + PAD
        quads.append((left + start * UNIT - (PAD if i == 0 else 0), cy - half,
                      left + end * UNIT + (PAD if i == 2 else 0), cy + half, BACKING))
    for i, (start, end) in enumerate(SEGMENTS):
        if frame < end:
            half = FIRE_HALF if i == 1 else SAFE_HALF
            quads.append((left + max(frame, start) * UNIT, cy - half, left + end * UNIT, cy + half,
                          FIRE_COLOR if i == 1 else SAFE_COLOR))
    spark = left + frame * UNIT
    quads.append((spark - SPARK_W, cy - SPARK_H, spark + SPARK_W, cy + SPARK_H, SPARK))
    return [[(x0, y0, z, c), (x1, y0, z, c), (x1, y1, z, c), (x0, y1, z, c)] for x0, y0, x1, y1, c in quads]


class Machine(OverlayMachine):
    """A Fox in the fighter GX callback, with this code and any of the other fighter tint codes."""

    def __init__(self, allocation=0x81700000, overlay=False, stoplight=False, actionable=False):
        self.cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.cpu.mem_map(0x80000000, 0x1800000)
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)
        self.cpu.reg_write(gpr(1), 0x817F0000)
        self.cpu.reg_write(gpr(2), 0x804DF9E0)
        self.cpu.reg_write(gpr(13), 0x804DB6A0)
        self.cpu.mem_write(OBJ + 0x2C, struct.pack(">I", FT))
        self.cpu.mem_write(0x8007B868, HURT_STATUS)
        self.cpu.mem_write(CALLBACK, CALLBACK_STUB)
        self.w(FT + 0x89C, 1, "f")  # Animation rate.
        self.w(FT + 0x3E4, 100, "f")  # No script command due, for the Stoplight's lookahead.
        self.colors, self.calls, self.fifo, self.flag = [], [], [], 0
        self.actionable = actionable
        self.cpu.hook_add(UC_HOOK_CODE, self.native)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.allocations = {}
        allocation = install(self.cpu, GCT, allocation, self.allocations)
        for on, path in [(overlay, "invincibility-overlay/invincibility-overlay.gct"),
                         (stoplight, "invincibility-stoplight/invincibility-stoplight.gct"),
                         (actionable, "actionable/actionable.gct")]:
            if on:
                allocation = install(self.cpu, CODES / path, allocation, self.allocations)
        self.player(0, accent=1)
        self.fighter(0)
        self.fox()

    def fox(self, state=HOLD_AIR, frame=0, kind=FTKIND_FOX, at=(10, 20, 0)):
        self.w(FT + 4, kind)
        self.w(FT + 0x10, state)
        self.w(FT + 0x894, frame, "f")
        self.cpu.mem_write(FT + 0xB0, struct.pack(">3f", *at))

    def ledge(self, frames, respawn=0):
        """The ledge and respawn timers after this frame's update, as the Stoplight reads them."""
        self.protect(game=2 if frames else 1 if respawn else 0)
        self.w(FT + 0x1990, frames)
        self.w(FT + 0x1994, respawn)

    def capsules(self, count, state):
        self.b(FT + 0x119E, count)
        for i in range(15):
            self.w(FT + 0x11A0 + i * 0x4C, state)

    def native(self, cpu, address, size, _):
        if address == 0x800805CC or (address == RENDERER and not self.actionable):
            # The renderer reads the tint the native chooser selects.
            assert cpu.reg_read(gpr(3)) == OBJ
            selected = 0 if struct.unpack(">I", cpu.mem_read(FT + 0x430, 4))[0] else 1
            color = struct.unpack(">I", cpu.mem_read(FT + 0x408 + selected * 0x80 + 0x2C, 4))[0]
            flags = [cpu.mem_read(FT + 0x408 + i * 0x80 + 0x7C, 1)[0] & 0x80 for i in range(3)]
            self.colors.append((color if flags[selected] else 0, flags, cpu.reg_read(gpr(4)), len(self.calls)))
            cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))
            return
        if address == 0x8006F484:  # Animation length, for Actionable's timing.
            cpu.reg_write(reg.UC_PPC_REG_FPR1, struct.unpack(">Q", struct.pack(">d", 5))[0])
            cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))
            return
        name = NATIVES.get(address)
        if not name:
            return
        self.calls.append((name, tuple(cpu.reg_read(gpr(n)) for n in range(3, 8))))
        # Clobber the volatile registers, cr0 and the volatile floats the way a real call may.
        for n in (0, 4, 5, 6, 7, 8, 9, 10, 11, 12):
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{n}"), 0x7FF8DEAD00000000 | n)
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        if name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), CAMERA)
        elif name == 'Camera_GetFlag':
            cpu.reg_write(gpr(3), self.flag)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & (0xFFFFFFFF if size == 4 else 0xFF)))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    def draw(self, pass_number=0, flag=0):
        """One call of the fighter GX callback: the tint the renderer got."""
        self.calls, self.fifo, self.flag = [], [], flag
        self.cpu.reg_write(gpr(3), OBJ)
        self.cpu.reg_write(gpr(4), pass_number)
        self.run(CALLBACK)
        assert self.colors[-1][2] == pass_number, 'the pass reaches the renderer'
        return self.colors[-1][0]

    def batches(self):
        """Each GXBegin's vertices, (x, y, z, color), after checking the batch's state."""
        begins = self.named('GXBegin')
        assert len(self.named('HSD_StateSetZMode')) == len(begins)
        for args in self.named('HSD_StateSetZMode'):
            assert args[:3] == (0, 7, 0), 'depth testing off'
        for args in self.named('HSD_SetupRenderMode'):
            assert args[0] == 0x68000002
        sizes = [size for size, _ in self.fifo]
        assert sizes == [4, 4, 4, 1, 1, 1, 1] * (len(sizes) // 7) and len(sizes) % 7 == 0
        words = [value for _, value in self.fifo]
        vertices = []
        for i in range(0, len(words), 7):
            x, y, z = struct.unpack(">3f", struct.pack(">3I", *words[i:i + 3]))
            vertices.append((x, y, z, tuple(words[i + 3:i + 7])))
        result = []
        for shape, fmt, count, *_ in begins:
            assert (shape, fmt) == (GX_QUADS, 0)
            result.append(vertices[:count])
            vertices = vertices[count:]
        assert vertices == [], 'every vertex in a batch'
        return result


def expected_invincibility(x, y, z, left, width, frame=None, frames=43, unit=UNIT):
    """The invincibility fuse's quads: the backing, what's left, the spark. width is its frames by
    itself, frame the recovery's when there is one, frames long. Over 60 left, the spark crosses a full fuse."""
    cy = y + INV_LIFT
    this_pass = left if left <= 60 else (left - 1) % 60 + 1
    if frame is None:
        start, end = x - width * unit / 2, x + width * unit / 2
    else:
        start = x - frames * unit / 2 + frame * unit
        end = start + min(left, 60) * unit
    spark = end - this_pass * unit
    quads = [(start - PAD, cy - SAFE_HALF - PAD, end + PAD, cy + SAFE_HALF + PAD, BACKING),
             (start if left > 60 else spark, cy - SAFE_HALF, end, cy + SAFE_HALF, INV_COLOR),
             (spark - SPARK_W, cy - INV_SPARK_H, spark + SPARK_W, cy + INV_SPARK_H, SPARK)]
    return [[(x0, y0, z, c), (x1, y0, z, c), (x1, y1, z, c), (x0, y1, z, c)] for x0, y0, x1, y1, c in quads]


class HookTests(unittest.TestCase):
    def test_one_c2_at_the_callbacks_third_instruction(self):
        code = GCT.read_bytes()
        first, second = struct.unpack_from(">II", code, 8)
        self.assertEqual(0x80000000 | (first & 0x1FFFFFF), HOOK)
        self.assertEqual(first >> 24, 0xC2)
        self.assertEqual(code[16 + second * 8:], bytes.fromhex("F0000000 00000000"))

    def test_text_and_gct_hold_the_same_code(self):
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r'[0-9A-F]{8} [0-9A-F]{8}', line)]
        code = bytes.fromhex(''.join(words).replace(' ', ''))
        self.assertEqual(GCT.read_bytes(), bytes.fromhex("00D0C0DE 00D0C0DE") + code + bytes.fromhex("F0000000 00000000"))
        self.assertRegex(TEXT.read_text().splitlines()[0], r'^\$Fox Up-B Fuse v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$')

    def test_the_hook_is_no_other_codes(self):
        taken = set()
        for text in CODES.rglob('*.txt'):
            # Recovery Punish Timing is this code and more, and Timing Fuses Only is that without the tint, so
            # each replaces it at the same hook.
            if text.parent in (FOLDER, CODES / "recovery-punish-timing", CODES / "timing-fuses-only"):
                continue
            for line in text.read_text().splitlines():
                if re.fullmatch(r'C[23][0-9A-F]{6} [0-9A-F]{8}', line):
                    taken.add(0x80000000 | (int(line[:8], 16) & 0x1FFFFFF))
        for asm in CODES.rglob('*.asm'):
            match = re.search(r'inserted at ([0-9a-fA-F]{8})', asm.read_text())
            if match:
                taken.add(int(match[1], 16))
        self.assertGreater(len(taken), 30)
        self.assertIn(OVERLAY_HOOK, taken)
        self.assertIn(STOPLIGHT_HOOK, taken)
        self.assertNotIn(HOOK, taken)


class TintTests(unittest.TestCase):
    def charge(self, m, state=HOLD_AIR):
        colors = []
        for frame in range(43):
            m.fox(state, frame)
            colors.append(m.draw())
        return colors

    def test_green_then_magenta_for_the_fire_then_green_on_the_ground_and_in_the_air(self):
        for base in [0x80010000, 0x81700000]:
            m = Machine(base)
            for state in (HOLD, HOLD_AIR):
                with self.subTest(base=hex(base), state=state):
                    self.assertEqual(self.charge(m, state), [GREEN] * 20 + [MAGENTA] * 13 + [GREEN] * 10)

    def test_only_foxs_charge(self):
        m = Machine()
        for kwargs in [dict(state=LAUNCH), dict(state=WAIT), dict(state=HOLD_AIR, kind=FTKIND_FALCO),
                       dict(state=HOLD, kind=FTKIND_FALCO)]:
            with self.subTest(**kwargs):
                m.fox(frame=25, **kwargs)
                self.assertEqual(m.draw(), 0)
                self.assertEqual(m.calls, [])

    def test_a_late_or_odd_frame_stays_in_the_last_window(self):
        m = Machine()
        for frame, color in [(42.5, GREEN), (43, GREEN), (60, GREEN), (19.5, GREEN), (20, MAGENTA), (32.9, MAGENTA)]:
            with self.subTest(frame=frame):
                m.fox(frame=frame)
                self.assertEqual(m.draw(), color)
        m.fox(frame=float('nan'))
        self.assertEqual(m.draw(), 0)
        m.fox(frame=-1)
        self.assertEqual(m.draw(), 0)

    def test_dead_sleeping_or_invisible_shows_nothing(self):
        m = Machine()
        m.fox(frame=25)
        for at, flag in [(0x221F, 0x40), (0x221F, 0x10), (0x221E, 0x80)]:
            with self.subTest(at=hex(at), flag=flag):
                m.b(FT + at, flag)
                self.assertEqual(m.draw(), 0)
                self.assertEqual(m.calls, [])
                m.b(FT + at, 0)
        self.assertEqual(m.draw(), MAGENTA)

    def test_an_invincible_fox_is_cyan_but_his_fire_is_still_magenta(self):
        m = Machine()
        for kwargs in [dict(game=1), dict(game=2), dict(script=2)]:
            with self.subTest(**kwargs):
                m.protect(**kwargs)
                m.fox(frame=5)
                self.assertEqual(m.draw(), CYAN)
                m.fox(frame=38)
                self.assertEqual(m.draw(), CYAN)
                m.fox(frame=25)
                self.assertEqual(m.draw(), MAGENTA)
        m.protect()
        m.capsules(15, 2)  # Every capsule intangible, without the status.
        m.fox(frame=5)
        self.assertEqual(m.draw(), CYAN)
        m.capsules(15, 0)
        self.assertEqual(m.draw(), GREEN)

    def test_render_restores_all_native_color_bytes_in_both_selected_slots(self):
        for colanim in [0, 10]:
            with self.subTest(colanim=colanim):
                m = Machine()
                m.cpu.mem_write(FT + 0x408, random.Random(9).randbytes(0x180))
                m.w(FT + 0x430, colanim)
                m.fox(frame=25)
                before = bytes(m.cpu.mem_read(FT, 0x2400))
                selected = 0 if colanim else 1
                for pass_number in (0, 1, 2, 0):
                    self.assertEqual(m.draw(pass_number), MAGENTA)
                    self.assertEqual(m.colors[-1][1], [0x80 if i == selected else 0 for i in range(3)])
                    self.assertEqual(bytes(m.cpu.mem_read(FT, 0x2400)), before)

    def test_draw_preserves_nonvolatile_registers(self):
        for frame in (5, 25):
            with self.subTest(frame=frame):
                m = Machine()
                m.fox(frame=frame)
                rng = random.Random(72)
                for i in range(14, 32):
                    m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                    m.cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{i}"),
                                    struct.unpack(">Q", struct.pack(">d", i + 0.5))[0])
                m.cpu.reg_write(reg.UC_PPC_REG_CR, 0x12345678)
                expected = [m.cpu.reg_read(gpr(i)) for i in [1, 2, 13] + list(range(14, 32))]
                expected_fpr = [m.cpu.reg_read(getattr(reg, f"UC_PPC_REG_FPR{i}")) for i in range(14, 32)]
                m.draw()
                self.assertEqual(len(m.batches()), 1)
                self.assertEqual([m.cpu.reg_read(gpr(i)) for i in [1, 2, 13] + list(range(14, 32))], expected)
                self.assertEqual([m.cpu.reg_read(getattr(reg, f"UC_PPC_REG_FPR{i}")) for i in range(14, 32)],
                                 expected_fpr)
                self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_CR) & 0x00FFF000, 0x00345000)  # cr2-cr4

    def test_with_the_invincibility_and_actionable_codes(self):
        m = Machine(overlay=True, stoplight=True, actionable=True)
        self.assertEqual(sorted(m.allocations), [0x8006D9EC, RENDERER, OVERLAY_HOOK, STOPLIGHT_HOOK, HOOK])
        self.assertEqual(self.charge(m), [GREEN] * 20 + [MAGENTA] * 13 + [GREEN] * 10)
        # Respawn invincibility: cyan over the Overlay's color and the Stoplight's red, while
        # he can't be hit, but the fire is magenta either way.
        m.ledge(0, respawn=20)
        m.fox(frame=5)
        self.assertEqual(m.draw(), CYAN)
        m.ledge(0, respawn=6)
        self.assertEqual(m.draw(), CYAN)
        m.fox(frame=25)
        self.assertEqual(m.draw(), MAGENTA)
        m.ledge(0)
        m.fox(frame=36)
        self.assertEqual(m.draw(), GREEN)
        self.assertEqual(len(m.batches()), 1)


class FuseTests(unittest.TestCase):
    def assertFuse(self, batches, at, frame):
        self.assertEqual(len(batches), 1)
        want = [v for q in expected_fuse(*at, frame) for v in q]
        self.assertEqual(len(batches[0]), len(want))
        for (x, y, z, color), (wx, wy, wz, wc) in zip(batches[0], want):
            self.assertAlmostEqual(x, wx, delta=1e-4)
            self.assertAlmostEqual(y, wy, delta=1e-4)
            self.assertAlmostEqual(z, wz, delta=1e-4)
            self.assertEqual(color, wc)

    def test_the_fuse_burns_through_the_three_windows(self):
        m = Machine()
        for frame in [0, 1, 10, 19, 20, 21, 26, 32, 33, 34, 40, 42]:
            with self.subTest(frame=frame):
                m.fox(frame=frame)
                m.draw()
                self.assertFuse(m.batches(), (10, 20, 0), frame)
        # At the start all three are lit; on the last frame only one frame of green is left.
        self.assertEqual(len(expected_fuse(0, 0, 0, 0)), 7)
        last = expected_fuse(0, 0, 0, 42)
        self.assertEqual(len(last), 5)
        self.assertAlmostEqual(last[3][1][0] - last[3][0][0], UNIT)

    def test_it_follows_fox_and_stays_over_him(self):
        m = Machine()
        m.fox(frame=12, at=(-55.5, 3.25, 1.5))
        m.draw()
        self.assertFuse(m.batches(), (-55.5, 3.25, 1.5), 12)
        xs = [v[0] for v in m.batches()[0]]
        self.assertAlmostEqual((min(xs) + max(xs)) / 2, -55.5, delta=1e-4)
        self.assertAlmostEqual(max(xs) - min(xs), 43 * UNIT + 2 * PAD, delta=1e-4)

    def test_the_fires_part_is_twice_as_thick(self):
        quads = expected_fuse(0, 0, 0, 0)
        heights = [q[2][1] - q[0][1] for q in quads[3:6]]
        self.assertAlmostEqual(heights[1], 2 * heights[0])
        self.assertAlmostEqual(heights[1], 2 * heights[2])

    def test_once_a_frame_before_the_model_on_pass_0_with_the_camera_flag_at_0(self):
        m = Machine()
        m.fox(frame=25)
        for pass_number, flag in [(1, 0), (2, 0), (0, 1), (1, 1), (0, 2)]:
            with self.subTest(pass_number=pass_number, flag=flag):
                self.assertEqual(m.draw(pass_number, flag), MAGENTA)
                self.assertEqual(m.named('GXBegin'), [])
                self.assertEqual(m.fifo, [])
        m.draw(0, 0)
        self.assertEqual(len(m.batches()), 1)
        # Every GX call came before the model's.
        self.assertEqual(m.colors[-1][3], len(m.calls))
        self.assertEqual(m.named('GXBegin')[0][:3], (GX_QUADS, 0, 4 * 6))  # The first window has burnt away.

    def test_no_fuse_without_a_charge(self):
        m = Machine()
        m.fox(state=LAUNCH, frame=0)
        m.draw()
        self.assertEqual(m.fifo, [])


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

    def words(self, address, count):
        return [self.word(address + 4 * i) for i in range(count)]

    def test_the_hook_and_the_callbacks_frame(self):
        # mflr r0; stw r0,4(r1); stwu r1,-160(r1) (the hook); stmw r27,140(r1).
        self.assertEqual(self.words(CALLBACK, 4), [0x7C0802A6, 0x90010004, 0x9421FF60, 0xBF61008C])
        # Its one exit returns through the frame the hook's native_draw builds.
        self.assertEqual(self.words(0x80081104, 5), [0xBB61008C, 0x800100A4, 0x382100A0, 0x7C0803A6, 0x4E800020])

    def test_the_game_draws_the_model_only_with_the_camera_flag_at_0(self):
        # bl 0x80031060; cmpwi r3,1; beq; bge exit; cmpwi r3,0; bge 0x800810D4; b exit.
        self.assertEqual(self.words(0x80080E50, 7), [0x4BFB0211, 0x2C030001, 0x41820014, 0x408002A8,
                                                     0x2C030000, 0x40800270, 0x4800029C])
        # The flag-0 path calls the renderer (0x800805C8) and exits.
        self.assertEqual(self.word(0x80081100), 0x4BFFF4C9)
        # 0x80031060 only reads the flag: the low two bits of the camera's byte 0x398.
        self.assertEqual(self.words(CAMERA_FLAG, 5), [0x3C608045, 0x38632C68, 0x88630398, 0x546307BE, 0x4E800020])

    def test_states_353_and_354_are_foxs_charge(self):
        # The special-state tables by character (0x803C12E0): Fox's entries 12 and 13
        # (states 353 and 354) run subactions 307 and 308.
        table = self.word(0x803C12E0 + 4 * FTKIND_FOX)
        self.assertEqual([self.word(table + (state - 341) * 0x20) for state in (HOLD, HOLD_AIR, LAUNCH)],
                         [307, 308, 309])

    def test_plfx_charge_script_and_animation(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        import fighter_move_data as f
        with open(ISO, 'rb') as iso:
            pl, aj = f.read_file(iso, 'PlFx.dat'), f.read_file(iso, 'PlFxAJ.dat')
        body, roots = f.archive(pl)
        ft = next(off for name, off in roots.items() if name.startswith('ftData'))
        table = f.u32(body, ft + 0x0C)
        for action, name in [(307, 'SpecialHiHold'), (308, 'SpecialHiHoldAir')]:
            with self.subTest(name=name):
                at = table + action * 0x18
                self.assertIn(f'ACTION_{name}_figatree', body[f.u32(body, at):].split(b'\0', 1)[0].decode())
                offset, size, script = f.u32(body, at + 4), f.u32(body, at + 8), f.u32(body, at + 0x0C)
                anim, anim_roots = f.archive(aj[offset:offset + size])
                tree = next(o for n, o in anim_roots.items() if n.endswith('figatree'))
                self.assertEqual(f.f32(anim, tree + 8), 43.0)
                self.assertEqual(self.hitbox_frames(f, body, script), set(range(20, 33, 2)))

    @staticmethod
    def hitbox_frames(f, body, p):
        """The animation frames a hitbox is out, running the script's timers, loops and gotos:
        an event at frame F is in effect from animation frame F."""
        frame, on, out, stack, loop = 0, None, set(), [], None
        for _ in range(500):
            word = f.u32(body, p)
            op = (word >> 24) & 0xFC
            if op == 0x1C:
                p = f.u32(body, p + 4)
                continue
            if op == 0x14:
                stack.append(p + 8)
                p = f.u32(body, p + 4)
                continue
            if op in (0x00, 0x18):
                if not stack:
                    break
                p = stack.pop()
                continue
            if op == 0x04:
                frame += word & 0x3FFFFFF
            elif op == 0x08:
                frame = word & 0x3FFFFFF
            elif op == 0x0C:
                loop = [word & 0xFFFF, p + 4]
            elif op == 0x10:
                loop[0] -= 1
                if loop[0] > 0:
                    p = loop[1]
                    continue
            elif op == 0x2C and on is None:
                on = frame
            elif op == 0x40 and on is not None:
                out |= set(range(on, frame))
                on = None
            p += f.CMD_LENGTHS.get(op, 4)
        assert on is None, 'every hitbox cleared'
        return out


if __name__ == "__main__":
    unittest.main()
