"""Execute the Air Dodge Ledge Lines Gecko code in a PowerPC emulator.

python scripts/build_airdodge_ledge_gecko.py
python tests/test_airdodge_ledge_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported). The
native functions the code calls are stubbed, the fighters and the game's common
data are laid out in memory where the game keeps them, and the GX FIFO writes
are recorded, so this checks what the code asks the GPU to draw, not the
picture. The expected lines come from scripts/airdodge_ledge_lines.py, which
works them out from the ISO; with melee.iso at the repo root every character
is checked, and the code's table and hook against the disc.
"""
import importlib.util
from pathlib import Path
import random
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
from unicorn import (Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE,
                     UC_HOOK_MEM_WRITE)
from unicorn import ppc_const as reg

_spec = importlib.util.spec_from_file_location('airdodge_ledge_lines', ROOT / 'scripts/airdodge_ledge_lines.py')
numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(numbers)

FOLDER = ROOT / "slippi-gecko-codes/airdodge-ledge-lines"
GCT, TEXT = FOLDER / "airdodge-ledge-lines.gct", FOLDER / "airdodge-ledge-lines.txt"
ISO = ROOT / "melee.iso"
HOOK, CALLER = 0x80021A18, 0x8016E8C4  # ScreenFlash_Init's first instruction; StartMelee's call to it.
MARKER = HOOK + 12                     # Inside the stubbed native ScreenFlash_Init.
STOP, R13, FIFO = 0x80004000, 0x804DB6A0, 0xCC008000
SCENE, COMMON_PTR, ONLINE_PTR = 0x80479D30, R13 - 0x514C, R13 - 0x49E4
COMMON, ONLINE = 0x80B00000, 0x80B10000
LINES_GOBJ, CAMERA = 0x80E00000, 0x80D00000
FIGHTER_GOBJ, FIGHTER = 0x80C00000, 0x80C80000
GX_POINTS, DOT_SIZE = 0xB8, 24
RED, GREEN = 0xFF4646FF, 0x8DFF6EFF  # Training Mode's Red and Green, opaque.
NATIVES = {
    0x803901F0: 'GObj_Create', 0x8039069C: 'GObj_AddGXLink', 0x80034110: 'Player_GetEntity',
    0x8003241C: 'PlayerBlock_LoadSlotType', 0x80225194: 'Stage_GetExternalID',
    0x80053ECC: 'Stage_GetLeftOfLineCoordinates', 0x80053DA4: 'Stage_GetRightOfLineCoordinates',
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm',
    0x80361C60: 'HSD_StateSetPointSize', 0x8036199C: 'HSD_SetupRenderMode',
    0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt', 0x8033BF00: 'GXSetVtxDesc',
    0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
}
# The map's names for the natives no other code here calls.
MAP_NAMES = {0x80021A18: 'ScreenFlash_Init', 0x80361C60: 'HSD_StateSetPointSize'}
# External stage ID: its left and right ledges' floor lines (the Double-Jump Height
# Indicators') and where the game says those ledges are (their README's table).
STAGES = {
    2: ((0x03, 0x07), (-63.35, 0.62)), 3: ((0x33, 0x36), (-87.75, 0.0)),
    8: ((0x02, 0x06), (-56.0, -3.5)), 28: ((0x03, 0x05), (-77.27, 0.01)),
    31: ((0x00, 0x05), (-68.4, 0.0)), 32: ((0x00, 0x02), (-85.57, 0.0)),
}
# FighterData: kind, the common attributes from gravity (0x16C) to the horizontal
# air speed limit (0x188), and coll_data's ledge-grab box (0x6F0 + 0x54).
FT_KIND, FT_ATTRS, FT_GRAB = 0x4, 0x16C, 0x744
ATTRS = ('gravity', 'terminal', 'drift_mult', 'drift_base', 'drift_max', 'friction', 'fast_fall', 'limit')
# Vanilla Fox, Marth, Bowser and Mewtwo from the ISO, for runs without it.
FIXTURES = {
    1: dict(name='Fox', gravity=0.23, terminal=2.8, drift_mult=0.06, drift_base=0.02, drift_max=0.83,
            friction=0.02, fast_fall=3.4, limit=3.0, grab_width=11.0, grab_y=13.0, grab_height=9.0,
            gravity_frame=30, end_frame=50),
    18: dict(name='Marth', gravity=0.085, terminal=2.2, drift_mult=0.03, drift_base=0.02, drift_max=0.9,
             friction=0.005, fast_fall=2.5, limit=3.0, grab_width=12.0, grab_y=17.0, grab_height=11.0,
             gravity_frame=30, end_frame=50),
    5: dict(name='Bowser', gravity=0.13, terminal=1.9, drift_mult=0.03, drift_base=0.02, drift_max=0.8,
            friction=0.01, fast_fall=2.4, limit=3.0, grab_width=13.0, grab_y=12.0, grab_height=12.0,
            gravity_frame=30, end_frame=50),
    16: dict(name='Mewtwo', gravity=0.082, terminal=1.5, drift_mult=0.03, drift_base=0.02, drift_max=1.2,
             friction=0.016, fast_fall=2.3, limit=3.0, grab_width=11.0, grab_y=14.0, grab_height=12.0,
             gravity_frame=30, end_frame=40),
}
for _c in FIXTURES.values():
    for _k, _v in list(_c.items()):
        if isinstance(_v, float):
            _c[_k] = numbers.f32(_v)
SPEED, DECAY = numbers.f32(3.1), numbers.f32(0.9)
# A stand-in for ScreenFlash_Init from its second instruction: a frame and a marker.
SCREEN_FLASH_REST = bytes.fromhex("90010004 9421FFF0 60000000 80010014 38210010 7C0803A6 4E800020")
TOLERANCE = 2e-4  # The compiler may fuse a multiply and add the script rounds twice.


def gpr(n):
    return getattr(reg, f"UC_PPC_REG_{n}")


def fpr(n):
    return getattr(reg, f"UC_PPC_REG_FPR{n}")


def f32(value):
    return numbers.f32(value)


def characters():
    """Every character the ISO has, or the fixtures without it."""
    if ISO.exists():
        return numbers.characters(ISO)
    return FIXTURES


def expected_dots(c, ledge):
    """The code's one batch for a character: off the left ledge, then the right,
    each the air dodge line and then the fast fall line, from the ledge out."""
    rise, fast, reach = numbers.lines(c, SPEED, DECAY, c['gravity_frame'], c['end_frame'])
    gaps = numbers.dot_gaps(reach)
    dots = []
    for outward, (x, y) in ((-1.0, ledge), (1.0, (-ledge[0], ledge[1]))):
        step = f32(f32(outward * reach) / gaps)
        for height, color in ((rise, RED), (fast, GREEN)):
            dots += [(f32(x + step * i), f32(y + height), color) for i in range(gaps + 1)]
    return dots


def install(cpu, allocation):
    code = GCT.read_bytes()
    first, second = struct.unpack_from(">II", code, 8)
    assert first >> 24 == 0xC2 and 0x80000000 | (first & 0x1FFFFFF) == HOOK
    body = bytearray(code[16:16 + second * 8])
    assert code[16 + second * 8:] == bytes.fromhex("F0000000 00000000"), "one C2 code"
    end = allocation + len(body) - 4
    struct.pack_into(">I", body, len(body) - 4, 0x48000000 | ((HOOK + 4 - end) & 0x3FFFFFC))
    cpu.mem_write(allocation, bytes(body))
    cpu.mem_write(HOOK, struct.pack(">I", 0x48000000 | ((allocation - HOOK) & 0x3FFFFFC)))
    return len(body)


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
        self.cpu.mem_write(HOOK + 4, SCREEN_FLASH_REST)
        self.w(COMMON_PTR, COMMON)
        self.w(COMMON + 0x338, SPEED, "f")
        self.w(COMMON + 0x33C, DECAY, "f")
        self.allocation, self.size = allocation, install(self.cpu, allocation)
        self.created, self.players, self.slot_types = LINES_GOBJ, {}, {}
        self.calls, self.fifo, self.native_ran, self.gx = [], [], None, None
        self.set_stage(32)
        self.offline()
        self.cpu.hook_add(UC_HOOK_CODE, self.native)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)

    def w(self, address, value, kind="I"):
        self.cpu.mem_write(address, struct.pack(">" + kind, value))

    def set_stage(self, stage, ledge=None):
        self.stage = stage
        self.lines, left = STAGES.get(stage, ((None, None), (-50.0, 0.0)))
        self.ledge = ledge or left

    def offline(self):
        self.w(SCENE, 0x02000001)  # VS mode (major 2, minor 1).
        self.w(ONLINE_PTR, 0)

    def online(self, local, buffer=True):
        self.w(SCENE, 0x08000002)  # Slippi's online match: major 8, minor 2.
        self.w(ONLINE_PTR, ONLINE if buffer else 0)
        self.cpu.mem_write(ONLINE, bytes([local]))

    def add_player(self, port, c, kind=None, cpu=False):
        gobj, data = FIGHTER_GOBJ + port * 0x100, FIGHTER + port * 0x1000
        self.w(gobj + 0x2C, data)
        self.w(data + FT_KIND, c['kind'] if kind is None else kind, "i")
        self.cpu.mem_write(data + FT_ATTRS, struct.pack(">8f", *(c[name] for name in ATTRS)))
        self.cpu.mem_write(data + FT_GRAB, struct.pack(">3f", c['grab_width'], c['grab_y'], c['grab_height']))
        self.players[port], self.slot_types[port] = gobj, int(cpu)
        return data

    def native(self, cpu, address, size, _):
        args = tuple(cpu.reg_read(gpr(n)) for n in range(3, 8))
        if address == MARKER:
            self.native_ran = (args[0], len(self.calls))
            return
        name = NATIVES.get(address)
        if not name:
            return
        self.calls.append((name, args))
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
        elif name == 'Player_GetEntity':
            assert args[0] < 6, 'port in range'
            cpu.reg_write(gpr(3), self.players.get(args[0], 0))
        elif name == 'PlayerBlock_LoadSlotType':
            assert args[0] in self.players, 'only asked about a port with a fighter'
            cpu.reg_write(gpr(3), self.slot_types[args[0]])
        elif name == 'Stage_GetExternalID':
            cpu.reg_write(gpr(3), self.stage)
        elif name.startswith('Stage_Get'):
            right = name == 'Stage_GetRightOfLineCoordinates'
            # The game's own walks a line the stage may not have.
            assert args[0] == self.lines[right], f'line {args[0]} on stage {self.stage}'
            x, y = self.ledge
            cpu.mem_write(args[1], struct.pack(">3f", -x if right else x, y, 0.0))
        elif name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), CAMERA)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & (0xFFFFFFFF if size == 4 else 0xFF)))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    def start(self, argument=255):
        """StartMelee's call to ScreenFlash_Init, with its argument."""
        self.calls = []
        self.cpu.reg_write(gpr(3), argument)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(HOOK, STOP, count=200000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP

    def draw(self, pass_number=2):
        saved = {n: 0x81000000 + n for n in range(14, 32)}
        saved_fpr = {n: struct.unpack(">Q", struct.pack(">d", n + 0.25))[0] for n in range(14, 32)}
        for n, value in saved.items():
            self.cpu.reg_write(gpr(n), value)
        for n, value in saved_fpr.items():
            self.cpu.reg_write(fpr(n), value)
        sp = self.cpu.reg_read(gpr(1))
        self.calls, self.fifo = [], []
        self.cpu.reg_write(gpr(3), LINES_GOBJ)
        self.cpu.reg_write(gpr(4), pass_number)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(self.gx, STOP, count=2000000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP
        assert self.cpu.reg_read(gpr(1)) == sp, 'stack restored'
        for n, value in saved.items():
            assert self.cpu.reg_read(gpr(n)) == value, f'r{n} preserved'
        for n, value in saved_fpr.items():
            assert self.cpu.reg_read(fpr(n)) == value, f'f{n} preserved'
        return self.batches()

    def batches(self):
        """Each GXBegin's dots, (x, y, color), after checking the batch's state."""
        begins = self.named('GXBegin')
        assert len(self.named('HSD_StateSetPointSize')) == len(begins)
        for args in self.named('HSD_StateSetPointSize'):
            assert args[:2] == (DOT_SIZE, 5)
        for args in self.named('HSD_StateSetZMode'):
            assert args[:3] == (0, 7, 0), 'depth testing off'
        sizes = [size for size, _ in self.fifo]
        assert sizes == [4, 4, 4, 1, 1, 1, 1] * (len(sizes) // 7) and len(sizes) % 7 == 0
        words = [value for _, value in self.fifo]
        dots = []
        for i in range(0, len(words), 7):
            x, y, z = struct.unpack(">3f", struct.pack(">3I", *words[i:i + 3]))
            assert z == 0.0
            dots.append((x, y, (words[i + 3] << 24) | (words[i + 4] << 16) | (words[i + 5] << 8) | words[i + 6]))
        result = []
        for shape, fmt, count, *_ in begins:
            assert (shape, fmt) == (GX_POINTS, 0)
            result.append(dots[:count])
            dots = dots[count:]
        assert dots == [], 'every dot in a batch'
        return result


def started(allocation=0x81700000):
    m = Machine(allocation)
    m.start()
    return m


class HookTests(unittest.TestCase):
    def test_runs_screen_flash_init_then_creates_the_lines_object(self):
        for base in [0x80010000, 0x81700000]:
            with self.subTest(base=hex(base)):
                m = Machine(base)
                rng = random.Random(base)
                for i in range(14, 32):
                    m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                    m.cpu.reg_write(fpr(i), struct.unpack(">Q", struct.pack(">d", i + 0.5))[0])
                kept = [m.cpu.reg_read(gpr(i)) for i in [2, 13] + list(range(14, 32))]
                kept_fpr = [m.cpu.reg_read(fpr(i)) for i in range(14, 32)]
                sp = m.cpu.reg_read(gpr(1))
                m.start(255)
                # The whole native ScreenFlash_Init ran first, with its argument.
                self.assertEqual(m.native_ran, (255, 0))
                self.assertEqual([(n, a[:3]) for n, a in m.calls],
                                 [('GObj_Create', (0, 7, 0)), ('GObj_AddGXLink', (LINES_GOBJ, m.gx, 5))])
                self.assertEqual(m.named('GObj_AddGXLink')[0][3], 0)
                self.assertTrue(base <= m.gx < base + m.size)
                self.assertEqual(m.cpu.reg_read(gpr(1)), sp)
                self.assertEqual([m.cpu.reg_read(gpr(i)) for i in [2, 13] + list(range(14, 32))], kept)
                self.assertEqual([m.cpu.reg_read(fpr(i)) for i in range(14, 32)], kept_fpr)
                # The next match gets its own object, with the relocation done once.
                first = m.gx
                m.start()
                self.assertEqual(m.gx, first)
                self.assertEqual(len(m.named('GObj_Create')), 1)

    def test_failed_gobj_creation_skips_the_draw_link(self):
        m = Machine()
        m.created = 0
        m.start()
        self.assertEqual(m.named('GObj_AddGXLink'), [])
        self.assertEqual(m.native_ran, (255, 0))

    def test_the_hook_is_no_other_codes(self):
        taken = set()
        for text in (ROOT / 'slippi-gecko-codes').rglob('*.txt'):
            if text.parent == FOLDER:
                continue
            for line in text.read_text().splitlines():
                if re.fullmatch(r'C[23][0-9A-F]{6} [0-9A-F]{8}', line):
                    taken.add(0x80000000 | (int(line[:8], 16) & 0x1FFFFFF))
        for asm in (ROOT / 'slippi-gecko-codes').rglob('*.asm'):
            match = re.search(r'inserted at ([0-9a-fA-F]{8})', asm.read_text())
            if match:
                taken.add(int(match[1], 16))
        self.assertGreater(len(taken), 30)
        self.assertNotIn(HOOK, taken)
        self.assertNotIn(HOOK, {0x8016E748, 0x8016E74C, 0x8016E904})  # Slippi's in StartMelee.

    def test_text_and_gct_hold_the_same_code(self):
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r'[0-9A-F]{8} [0-9A-F]{8}', line)]
        code = bytes.fromhex(''.join(words).replace(' ', ''))
        self.assertEqual(GCT.read_bytes(), bytes.fromhex("00D0C0DE 00D0C0DE") + code + bytes.fromhex("F0000000 00000000"))
        self.assertRegex(TEXT.read_text().splitlines()[0], r'^\$Air Dodge Ledge Lines v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$')


class DrawTests(unittest.TestCase):
    def assertDots(self, actual, wanted):
        self.assertEqual(len(actual), len(wanted))
        for a, b in zip(actual, wanted):
            self.assertEqual(a[2], b[2])
            self.assertAlmostEqual(a[0], b[0], delta=TOLERANCE)
            self.assertAlmostEqual(a[1], b[1], delta=TOLERANCE)

    def fighter(self, kind):
        c = dict(characters().get(kind) or FIXTURES[kind])
        c['kind'] = kind
        return c

    def test_fox_on_final_destination_by_hand(self):
        m = started()
        fox = self.fighter(1)
        m.add_player(0, fox)
        (dots,) = m.draw()
        # Gravity on frames 30 to 49: 12 frames to 2.8 (0.23 to 2.76), then 8 at
        # 2.8. That's 17.94 + 22.4 = 40.34, less the box's top (13 + 9 / 2):
        # 22.84 over the ledge. Fast falling: one frame of gravity, then 19 at 3.4,
        # 64.83, so 47.33. Out 52.4 (the air dodge's 26.6, 14.8 of drift toward
        # the stage, then the box's 11), so 11 gaps of 4.76.
        self.assertEqual(len(dots), 4 * 12)
        self.assertAlmostEqual(dots[0][1], 22.84, delta=0.01)
        self.assertAlmostEqual(dots[12][1], 47.33, delta=0.01)
        self.assertEqual((dots[0][0], dots[0][2], dots[12][2]), (f32(-85.57), RED, GREEN))
        self.assertAlmostEqual(dots[11][0], -85.57 - 52.4, delta=0.05)
        self.assertAlmostEqual(dots[24][0], 85.57, delta=TOLERANCE)
        self.assertAlmostEqual(dots[35][0], 85.57 + 52.4, delta=0.05)
        self.assertDots(dots, expected_dots(fox, (-85.57, 0.0)))

    def test_every_legal_stage_draws_off_both_ledges(self):
        m = started()
        fox = self.fighter(1)
        m.add_player(1, fox)
        for stage, (lines, ledge) in STAGES.items():
            with self.subTest(stage=stage):
                m.set_stage(stage)
                (dots,) = m.draw()
                self.assertEqual([a[0] for a in m.named('Stage_GetLeftOfLineCoordinates')], [lines[0]])
                self.assertEqual([a[0] for a in m.named('Stage_GetRightOfLineCoordinates')], [lines[1]])
                self.assertDots(dots, expected_dots(fox, ledge))
                # Off the stage's side of each ledge only.
                for x, _, _ in dots[:len(dots) // 2]:
                    self.assertLessEqual(x, ledge[0] + TOLERANCE)
                for x, _, _ in dots[len(dots) // 2:]:
                    self.assertGreaterEqual(x, -ledge[0] - TOLERANCE)

    def test_every_character(self):
        found = characters()
        self.assertEqual(len(found), 26 if ISO.exists() else len(FIXTURES))
        for kind, c in found.items():
            with self.subTest(character=c['name']):
                m = started()
                c = dict(c, kind=kind)
                m.add_player(2, c)
                (dots,) = m.draw()
                self.assertDots(dots, expected_dots(c, STAGES[32][1]))

    def test_the_lines_are_the_rules(self):
        """The script's lines are the air dodge, step by step: no movement up or
        down before gravity, and the box's top on the ledge after the last frame."""
        for kind, c in characters().items():
            with self.subTest(character=c['name']):
                rise, fast, reach = numbers.lines(c, SPEED, DECAY, c['gravity_frame'], c['end_frame'])
                top = c['grab_y'] + c['grab_height'] / 2
                frames = c['end_frame'] - c['gravity_frame']  # Falling frames before the first check.
                vy, drop = 0.0, 0.0
                for _ in range(frames):
                    vy = max(vy - c['gravity'], -c['terminal'])
                    drop += vy
                self.assertAlmostEqual(rise, -drop - top, delta=1e-3)
                fast_drop = c['gravity'] + (frames - 1) * c['fast_fall']
                self.assertAlmostEqual(fast, fast_drop - top, delta=1e-3)
                self.assertGreater(fast, rise)
                self.assertGreater(reach, c['grab_width'] + 26)  # At least the air dodge's own carry.

    def test_only_your_fighters(self):
        m = started()
        fox, marth = self.fighter(1), self.fighter(18)
        m.add_player(0, fox, cpu=True)
        self.assertEqual(m.draw(), [])
        # Offline, every human gets their lines, in port order.
        m.add_player(3, marth)
        m.add_player(1, fox)
        ledge = STAGES[32][1]
        batches = m.draw()
        self.assertEqual(len(batches), 2)
        self.assertDots(batches[0], expected_dots(fox, ledge))
        self.assertDots(batches[1], expected_dots(marth, ledge))
        # Online, only the local player's, whoever else is human.
        m.online(local=3)
        (dots,) = m.draw()
        self.assertDots(dots, expected_dots(marth, ledge))
        self.assertEqual(m.named('PlayerBlock_LoadSlotType'), [])
        m.online(local=0)  # The local port is the CPU slot in this setup: still drawn.
        (dots,) = m.draw()
        self.assertDots(dots, expected_dots(fox, ledge))
        # Without Slippi's buffer, the slot types decide.
        m.online(local=3, buffer=False)
        self.assertEqual(len(m.draw()), 2)

    def test_no_lines_for_nana_bosses_or_unknown_kinds(self):
        m = started()
        for kind in (11, 27, 28, 29, 30, 31, 32, 33, -1, 200):
            with self.subTest(kind=kind):
                m.add_player(0, self.fighter(1), kind=kind)
                self.assertEqual(m.draw(), [])
        m.add_player(0, self.fighter(1))
        self.assertEqual(len(m.draw()), 1)

    def test_other_stages_and_render_passes_draw_nothing(self):
        m = started()
        m.add_player(0, self.fighter(1))
        for pass_number in (0, 1):
            self.assertEqual(m.draw(pass_number), [])
            self.assertEqual(m.calls, [])
        for stage in (0, 1, 4, 24, 33, 100):
            with self.subTest(stage=stage):
                m.set_stage(stage)
                self.assertEqual(m.draw(), [])
                # Never asks for a ledge: the game's walk could hang on a line the stage doesn't have.
                self.assertEqual([n for n, _ in m.calls], ['Stage_GetExternalID'])
        m.set_stage(31)
        self.assertEqual(len(m.draw()), 1)

    def test_no_fighters_draws_nothing(self):
        m = started()
        self.assertEqual(m.draw(), [])
        self.assertEqual(len(m.named('Player_GetEntity')), 6)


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

    def test_the_hook_replaces_mflr_and_only_start_melee_calls_it(self):
        self.assertEqual(self.word(HOOK), 0x7C0802A6)  # mflr r0
        self.assertEqual(self.word(HOOK + 4), 0x3C808043)  # the instruction the stub skips to
        callers = []
        for offset, start, size in self.sections[:7]:  # Text sections.
            for i in range(0, size, 4):
                w = struct.unpack_from('>I', self.dol, offset + i)[0]
                if w >> 26 == 18 and w & 3 == 1:
                    target = (start + i + ((w & 0x3FFFFFC) - (0x4000000 if w & 0x2000000 else 0))) & 0xFFFFFFFF
                    if target == HOOK:
                        callers.append(start + i)
        self.assertEqual(callers, [CALLER])
        # StartMelee doesn't use its return value: the next instruction loads r12.
        self.assertEqual(self.word(CALLER + 4), 0x819F0044)

    def test_natives_are_the_maps(self):
        names = {}
        for line in (ROOT / 'GTME01.map').read_text(errors='replace').splitlines():
            parts = line.split(maxsplit=4)
            if len(parts) == 5 and len(parts[0]) == 8:
                names[int(parts[0], 16)] = parts[4]
        for address, name in MAP_NAMES.items():
            self.assertEqual(names.get(address), name)
        link = {}
        for line in (ROOT / 'MexTK/melee.link').read_text().splitlines():
            address, _, name = line.partition(':')
            link[name.strip()] = int(address, 16)
        self.assertEqual(link['Stage_GetLeftOfLineCoordinates'], 0x80053ECC)
        self.assertEqual(link['Stage_GetRightOfLineCoordinates'], 0x80053DA4)
        self.assertEqual(link['Fighter_GetGObj'], 0x80034110)
        self.assertEqual(link['Fighter_GetSlotType'], 0x8003241C)

    def test_the_frames_table_is_the_discs(self):
        text = (ROOT / 'src/airdodge_ledge.h').read_text()
        kinds = {'MARIO': 0, 'FOX': 1, 'FALCON': 2, 'DK': 3, 'KIRBY': 4, 'BOWSER': 5, 'LINK': 6, 'SHEIK': 7,
                 'NESS': 8, 'PEACH': 9, 'POPO': 10, 'PIKACHU': 12, 'SAMUS': 13, 'YOSHI': 14, 'JIGGLYPUFF': 15,
                 'MEWTWO': 16, 'LUIGI': 17, 'MARTH': 18, 'ZELDA': 19, 'YOUNGLINK': 20, 'DRMARIO': 21,
                 'FALCO': 22, 'PICHU': 23, 'GAW': 24, 'GANONDORF': 25, 'ROY': 26}
        table = {kinds[name]: (int(g), int(e))
                 for name, g, e in re.findall(r'\[FTKIND_(\w+)\] = \{ (\d+), (\d+) \}', text)}
        found = numbers.characters(ISO)
        self.assertEqual(table, {k: (c['gravity_frame'], c['end_frame']) for k, c in found.items()})
        # The fixtures are the disc's.
        for kind, fixture in FIXTURES.items():
            for name, value in fixture.items():
                self.assertEqual(found[kind][name], value, f"{fixture['name']} {name}")

    def test_the_common_data_is_the_discs(self):
        with open(ISO, 'rb') as iso:
            self.assertEqual(numbers.common_data(iso), (SPEED, DECAY))


if __name__ == "__main__":
    unittest.main()
