"""Execute the Double Jump Ledge Sweetspot Gecko code in a PowerPC emulator.

python scripts/build_double_jump_ledge_sweetspot_gecko.py
python tests/test_double_jump_ledge_sweetspot_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported), build/Start.dol and
melee.iso at the repo root. The natives the code calls are stubbed, and the GX FIFO writes are
recorded, so this checks what the code asks the GPU to draw, not the picture. Each stage (its
collision from melee.iso) and fighter also goes through Training Mode's DJ Sweetspot (You)
(tests/test_dj_sweetspot.py's probe of src/dj_sweetspot.h), whose stage and fighter are copied into
the code's memory, and the code must draw exactly what it draws.
"""
from pathlib import Path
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
import test_dj_sweetspot as djt
from test_dj_sweetspot import FALCO, FOX, KIRBY, JIGGLYPUFF, MARTH, NANA, ROY

FOLDER = ROOT / "slippi-gecko-codes/double-jump-ledge-sweetspot"
GCT, TEXT = FOLDER / "double-jump-ledge-sweetspot.gct", FOLDER / "double-jump-ledge-sweetspot.txt"
MARIO_HOPS = ROOT / "slippi-gecko-codes/hop-peak-lines/mario-hop-peak-lines.txt"
ISO = ROOT / "melee.iso"
HOOK, CALLER = 0x801A1134, 0x8016E890  # InitializePause's first instruction; StartMelee's call to it.
MARKER = HOOK + 16                     # Inside the stubbed native.
STOP, R13, FIFO = 0x80004000, 0x804DB6A0, 0xCC008000
SCENE, ONLINE_PTR, ONLINE = 0x80479D30, R13 - 0x49E4, 0x80B10000
GOBJ, CAMERA = 0x80E00000, 0x80D00000
FIGHTER_GOBJ, FIGHTER, FT_SIZE, VANILLA_FIGHTER = 0x80C00000, 0x80900000, 0x2800, 0x23EC
COLLISION = (R13 - 0x51EC, 12)          # stc_colldata, stc_collvert and stc_collline.
GX_LINES, LINE_WIDTH = 0xA8, 12
LIGHT_RED = (0xE6, 0x92, 0x92, 0xE6)    # Red (FF4646) halfway to white, premultiplied at alpha 230.
NATIVES = {
    0x803901F0: 'GObj_Create', 0x8039069C: 'GObj_AddGXLink', 0x80034110: 'Fighter_GetGObj',
    0x8003241C: 'Fighter_GetSlotType', 0x80225194: 'Stage_GetExternalID',
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm',
    0x80361A74: 'HSD_StateSetLineWidth', 0x8036199C: 'HSD_SetupRenderMode',
    0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt', 0x8033BF00: 'GXSetVtxDesc',
    0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
}
# The native from its second instruction, which Mario's Hop Peak Lines code hooks: that one, then a
# stand-in for the rest, a frame and a marker.
NATIVE_REST = bytes.fromhex("3C60803E 90010004 9421FFF0 60000000 80010014 38210010 7C0803A6 4E800020")


def gpr(n):
    return getattr(reg, f"UC_PPC_REG_{n}")


def fpr(n):
    return getattr(reg, f"UC_PPC_REG_FPR{n}")


def double_bits(value):
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def text_code(path):
    words = [line for line in path.read_text().splitlines() if re.fullmatch(r'[0-9A-F]{8} [0-9A-F]{8}', line)]
    return bytes.fromhex(''.join(words).replace(' ', ''))


def code_body(code, hook):
    """One C2 code's body, checked to be at hook and nothing more."""
    first, second = struct.unpack_from(">II", code)
    assert first >> 24 == 0xC2 and 0x80000000 | (first & 0x1FFFFFF) == hook
    assert len(code) == 8 + second * 8, "one C2 code"
    return bytearray(code[8:])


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
        self.allocation, self.size = allocation, self.install(text_code(TEXT), HOOK, allocation)
        self.created, self.players, self.slot_types, self.stage_id = GOBJ, {}, {}, 0
        self.calls, self.fifo, self.native_ran, self.links = [], [], None, []
        self.offline()
        for address in (MARKER, *NATIVES):  # Only where the stubs are: a hook on every instruction is slow.
            self.cpu.hook_add(UC_HOOK_CODE, self.native, begin=address, end=address)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.cpu.hook_add(UC_HOOK_MEM_READ, self.read, begin=FIGHTER, end=FIGHTER + 6 * FT_SIZE - 1)

    def install(self, code, hook, allocation):
        """The code as Slippi's code handler sets it up: its body somewhere, a branch at its hook,
        and a branch back in its last word."""
        body = code_body(code, hook)
        end = allocation + len(body) - 4
        struct.pack_into(">I", body, len(body) - 4, 0x48000000 | ((hook + 4 - end) & 0x3FFFFFC))
        self.cpu.mem_write(allocation, bytes(body))
        self.w(hook, 0x48000000 | ((allocation - hook) & 0x3FFFFFC))
        return len(body)

    def w(self, address, value, kind="I"):
        self.cpu.mem_write(address, struct.pack(">" + kind, value))

    def offline(self):
        self.w(SCENE, 0x02000001)  # VS mode (major 2, minor 1).
        self.w(ONLINE_PTR, 0)

    def online(self, local, buffer=True):
        self.w(SCENE, 0x08000002)  # Slippi's online match: major 8, minor 2.
        self.w(ONLINE_PTR, ONLINE if buffer else 0)
        self.cpu.mem_write(ONLINE, bytes([local]))

    def stage(self, probe, stage_id):
        """The probe's stage: the game's three collision pointers and all they reach, at the same
        addresses."""
        address, size = COLLISION
        self.cpu.mem_write(address, bytes(probe.cpu.mem_read(address, size)))
        for name, size in (("test_stage", 0x40), ("test_lines", 8 * 200), ("test_descs", 16 * 200),
                           ("test_verts", 0x18 * 400)):
            at = probe.symbols[name]
            self.cpu.mem_write(at, bytes(probe.cpu.mem_read(at, size)))
        self.stage_id = stage_id

    def fighter(self, probe, port=0, cpu=False):
        """The probe's fighter in that port, byte for byte, as far as vanilla's goes."""
        gobj, data = FIGHTER_GOBJ + port * 0x100, FIGHTER + port * FT_SIZE
        self.cpu.mem_write(data, bytes(probe.cpu.mem_read(probe.symbols["test_ft"], VANILLA_FIGHTER)))
        self.w(gobj + 0x2C, data)
        self.players[port], self.slot_types[port] = gobj, int(cpu)

    def native(self, cpu, address, size, _):
        args = tuple(cpu.reg_read(gpr(n)) for n in range(3, 8))
        if address == MARKER:
            self.native_ran = len(self.calls)
            return
        name = NATIVES[address]
        self.calls.append((name, args))
        # Clobber the volatile registers, cr0 and the volatile floats the way a real call may.
        for n in (0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12):
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(fpr(n), 0x7FF8DEAD00000000 | n)
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        if name == 'GObj_Create':
            cpu.reg_write(gpr(3), self.created)
        elif name == 'GObj_AddGXLink':
            self.links.append(args[1])
        elif name == 'Fighter_GetGObj':
            assert args[0] < 6, 'port in range'
            cpu.reg_write(gpr(3), self.players.get(args[0], 0))
        elif name == 'Fighter_GetSlotType':
            assert args[0] in self.players, 'only asked about a port with a fighter'
            cpu.reg_write(gpr(3), self.slot_types[args[0]])
        elif name == 'Stage_GetExternalID':
            cpu.reg_write(gpr(3), self.stage_id)
        elif name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), CAMERA)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def read(self, cpu, access, address, size, value, _):
        """Only m-ex's FighterData goes past VANILLA_FIGHTER bytes: Slippi's has nothing there."""
        assert (address - FIGHTER) % FT_SIZE + size <= VANILLA_FIGHTER, f'read past vanilla FighterData: {address:#x}'

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & (0xFFFFFFFF if size == 4 else 0xFF)))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    def start(self):
        """StartMelee's call to InitializePause."""
        self.calls, self.links, self.native_ran = [], [], None
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(HOOK, STOP, count=200000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP
        self.gx = self.links[-1] if self.links else None

    def draw(self, render_pass=0):
        """The GObj's draw, as the game calls it, checking it keeps the nonvolatile registers and
        the stack: each batch's vertices, (x, y, z, color), after checking its state."""
        saved = {n: 0x81000000 + n for n in range(14, 32)}
        saved_fpr = {n: double_bits(n + 0.25) for n in range(14, 32)}
        for n, value in saved.items():
            self.cpu.reg_write(gpr(n), value)
        for n, value in saved_fpr.items():
            self.cpu.reg_write(fpr(n), value)
        sp = self.cpu.reg_read(gpr(1))
        self.calls, self.fifo = [], []
        self.cpu.reg_write(gpr(3), GOBJ)
        self.cpu.reg_write(gpr(4), render_pass)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(self.gx, STOP, count=20000000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP
        assert self.cpu.reg_read(gpr(1)) == sp, 'stack restored'
        for n, value in saved.items():
            assert self.cpu.reg_read(gpr(n)) == value, f'r{n} preserved'
        for n, value in saved_fpr.items():
            assert self.cpu.reg_read(fpr(n)) == value, f'f{n} preserved'
        begins, widths, zmodes = (self.named(n) for n in ('GXBegin', 'HSD_StateSetLineWidth', 'HSD_StateSetZMode'))
        assert [w[:2] for w in widths] == [(LINE_WIDTH, 5)] * len(begins)
        assert [z[:3] for z in zmodes] == [(0, 7, 0)] * len(begins), 'depth testing off'
        sizes = [size for size, _ in self.fifo]
        assert sizes == [4, 4, 4, 1, 1, 1, 1] * (len(sizes) // 7) and len(sizes) % 7 == 0
        words = [value for _, value in self.fifo]
        vertices = [(*struct.unpack(">3f", struct.pack(">3I", *words[i:i + 3])), tuple(words[i + 3:i + 7]))
                    for i in range(0, len(words), 7)]
        batches = []
        for shape, fmt, count, *_ in begins:
            assert (shape, fmt) == (GX_LINES, 0) and 0 < count <= 0xFFFF
            batches.append(vertices[:count])
            vertices = vertices[count:]
        assert vertices == [], 'every vertex in a batch'
        return batches


def started(allocation=0x81700000):
    m = Machine(allocation)
    m.start()
    return m


def flat():
    return djt.box(-50, -20, 50, 0)


class HookTests(unittest.TestCase):
    def test_runs_the_native_then_makes_the_lines_object(self):
        for base in (0x80010000, 0x81700000):
            with self.subTest(base=hex(base)):
                m = Machine(base)
                rng = random.Random(base)
                for i in range(14, 32):
                    m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                    m.cpu.reg_write(fpr(i), double_bits(i + 0.5))
                kept = [m.cpu.reg_read(gpr(i)) for i in [1, 2, 13, *range(14, 32)]]
                kept_fpr = [m.cpu.reg_read(fpr(i)) for i in range(14, 32)]
                m.start()
                # The whole native ran first; then a draw on GX link 4, before the fighters (5).
                self.assertEqual(m.native_ran, 0)
                self.assertEqual([n for n, _ in m.calls], ['GObj_Create', 'GObj_AddGXLink'])
                self.assertEqual(m.named('GObj_Create')[0][:3], (0, 7, 0))
                self.assertEqual(m.named('GObj_AddGXLink')[0][:4], (GOBJ, m.gx, 4, 0))
                self.assertTrue(base <= m.gx < base + m.size)
                self.assertEqual([m.cpu.reg_read(gpr(i)) for i in [1, 2, 13, *range(14, 32)]], kept)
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
        self.assertEqual([n for n, _ in m.calls], ['GObj_Create'])
        self.assertEqual(m.native_ran, 0)

    def test_the_hop_peak_lines_code_on_the_next_instruction_still_runs(self):
        """Mario's hooks InitializePause's second instruction, which this one's native starts at."""
        m = Machine()
        m.install(text_code(MARIO_HOPS), HOOK + 4, 0x81600000)
        sp = m.cpu.reg_read(gpr(1))
        m.start()
        self.assertEqual([n for n, _ in m.calls], ['GObj_Create', 'GObj_AddGXLink'] * 2)
        self.assertEqual(m.native_ran, 2)  # Between the two.
        self.assertTrue(0x81600000 <= m.links[0] < 0x81700000 <= m.links[1])
        self.assertEqual(m.cpu.reg_read(gpr(1)), sp)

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
        self.assertNotIn(HOOK, taken)

    def test_slippis_own_codes_leave_the_function_alone(self):
        ini = Path.home() / 'AppData/Roaming/Slippi Launcher/netplay/Sys/GameSettings/GALE01r2.ini'
        if not ini.exists():
            self.skipTest("Slippi Launcher's netplay Dolphin isn't installed")
        writes = [0x80000000 | (int(line[:8], 16) & 0x1FFFFFF) for line in ini.read_text(errors='replace').splitlines()
                  if re.match(r'(C2|0[46])[0-9A-Fa-f]{6} [0-9A-Fa-f]{8}', line)]
        self.assertGreater(len(writes), 100)
        self.assertFalse([hex(w) for w in writes if HOOK <= w < HOOK + 0x190])

    def test_text_and_gct_hold_the_same_code(self):
        self.assertEqual(GCT.read_bytes(),
                         bytes.fromhex("00D0C0DE 00D0C0DE") + text_code(TEXT) + bytes.fromhex("F0000000 00000000"))
        self.assertRegex(TEXT.read_text().splitlines()[0],
                         r'^\$Double Jump Ledge Sweetspot v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$')


class SameAsTrainingModeTests(unittest.TestCase):
    """The same stage and fighters through Training Mode's DJSweetspot_Draw and the code."""
    @classmethod
    def setUpClass(cls):
        djt.build()

    def setUp(self):
        self.tm, self.gecko = djt.Machine(), started()

    def stage(self, lines, stage_id=djt.GRKINDEXT_BATTLE):
        self.tm.stage(lines, stage_id)
        self.gecko.stage(self.tm, stage_id)
        return self.tm.ledges()

    def add(self, kind, used=0, port=0, cpu=False):
        """A fighter in a port. Returns Training Mode's vertices for it."""
        self.tm.fighter(kind, used)
        self.gecko.fighter(self.tm, port, cpu)
        return self.tm.draw()[1]

    def assertDraws(self, wanted, label=''):
        """The code draws one batch for each of these fighters' vertices, in order."""
        got = self.gecko.draw()
        self.assertEqual([len(b) for b in got], [len(w) for w in wanted], label)
        for batch, want in zip(got, wanted):
            for a, b in zip(batch, want):
                self.assertAlmostEqual(a[0], b[0], delta=1e-3, msg=label)
                self.assertAlmostEqual(a[1], b[1], delta=1e-3, msg=label)
                self.assertEqual(a[2:], (0.0, b[3]), label)

    def test_every_kind_on_every_legal_stage_stadium_form_and_brinstar(self):
        for filename, stage_id, form in djt.LEGAL + [('GrZe.dat', self.tm.info(djt.INFO_ZEBES), None)]:
            self.setUp()
            ledges = self.stage(djt.stage(filename, djt.hr.STADIUM_FORMS[form] if form else None), stage_id)
            self.assertEqual(len(ledges), 3 if form == 'rock' else 2)
            for kind in range(ROY + 1):
                with self.subTest(stage=filename, form=form, kind=kind):
                    wanted = self.add(kind)
                    self.assertTrue(wanted)
                    self.assertDraws([wanted])

    def test_fox_on_final_destination_by_hand(self):
        """docs/DJ-SWEETSPOT.md's Fox: 53.52 under the ledge, out to 26.81 from it, a dot at the end,
        in light red."""
        ledges = self.stage(djt.stage('GrNLa.dat'), djt.GRKINDEXT_FD)
        self.add(FOX)
        (batch,) = self.gecko.draw()
        self.assertEqual({v[3] for v in batch}, {LIGHT_RED})
        for x, _, bottom, out in ledges:
            ours = [v for v in batch if v[0] * out > 0]
            side = [v for v in ours if v[1] < bottom - 20]
            self.assertAlmostEqual(max(v[0] * out for v in side), x * out + 26.81, delta=.01)
            self.assertEqual(len({v[1] for v in side}), 1)
            self.assertAlmostEqual(side[0][1], bottom - 53.52, delta=.01)
            # And the mark: 7.95 under the ledge, from it out as far as his box reaches, 11.
            mark = [v for v in ours if v not in side]
            self.assertEqual(len({v[1] for v in mark}), 1)
            self.assertAlmostEqual(mark[0][1], bottom - 7.95, delta=.01)
            self.assertAlmostEqual(min(v[0] * out for v in mark), x * out, delta=.01)
            self.assertAlmostEqual(max(v[0] * out for v in mark), x * out + 11, delta=.01)

    def test_kirbys_and_jigglypuffs_line_is_their_next_jumps(self):
        self.stage(flat())
        for kind in (KIRBY, JIGGLYPUFF):
            heights = []
            for used in range(7):
                with self.subTest(kind=kind, used=used):
                    wanted = self.add(kind, used)
                    self.assertDraws([wanted])
                    heights.append(wanted[0][1])
            self.assertLess(heights[0], heights[6])

    def test_only_yours(self):
        """Offline, every human's in port order and no CPU's; online, only the local player's."""
        self.stage(flat())
        fox, marth, falco = self.add(FOX, port=3), self.add(MARTH, port=1), self.add(FALCO, port=0, cpu=True)
        self.assertDraws([marth, fox])
        self.gecko.online(3)
        self.assertDraws([fox])
        self.assertEqual(self.gecko.named('Fighter_GetSlotType'), [])
        self.gecko.online(0)  # Whatever the slot type says.
        self.assertDraws([falco])
        self.gecko.online(2)  # No fighter there.
        self.assertDraws([])
        self.gecko.online(3, buffer=False)  # Without Slippi's buffer, the slot types decide.
        self.assertDraws([marth, fox])

    def test_a_character_twice_shares_its_line_unless_on_another_jump(self):
        self.stage(flat())
        fox, first = self.add(FOX, port=0), self.add(KIRBY, 1, port=2)
        self.add(FOX, port=1)
        self.add(KIRBY, 1, port=3)
        third = self.add(KIRBY, 3, port=4)
        self.assertDraws([fox, first, third])

    def test_six_humans(self):
        self.stage(flat())
        self.assertDraws([self.add(kind, port=port) for port, kind in enumerate((FOX, FALCO, MARTH, KIRBY, 9, 14))])

    def test_a_stage_with_sixteen_ledges_is_one_batch(self):
        self.stage([l for i in range(8) for l in djt.box(i * 100, -20, i * 100 + 50, 0)])
        self.assertDraws([self.add(14)])  # Yoshi, who drifts the furthest.

    def test_a_moved_ledge_moves_its_line(self):
        for x in (50, 40):
            self.stage(djt.box(-50, -20, x, 0))
            self.assertDraws([self.add(FOX)])

    def test_nothing_without_ledges_fighters_or_past_the_cast(self):
        self.stage(flat())
        self.assertDraws([])
        self.assertEqual(len(self.gecko.named('Fighter_GetGObj')), 6)
        for kind in (ROY + 1, 32, -1):
            self.add(kind)
            self.assertDraws([])
        wanted = self.add(NANA)
        self.assertDraws([wanted])  # Never a port's active fighter, but Popo's numbers if she were.
        self.gecko.w(FIGHTER_GOBJ + 0x2C, 0)  # Still being set up.
        self.assertDraws([])
        self.add(FOX)
        self.stage(djt.box(-50, -20, 50, 0, 0))
        self.assertDraws([])
        self.assertEqual(self.gecko.named('Fighter_GetGObj'), [])
        self.gecko.w(COLLISION[0], 0)  # No collision yet.
        self.assertDraws([])

    def test_only_on_pass_0(self):
        self.stage(flat())
        self.add(FOX)
        for render_pass in (1, 2):
            self.assertEqual(self.gecko.draw(render_pass), [])
            self.assertEqual(self.gecko.calls, [])
        self.assertEqual(len(self.gecko.draw()), 1)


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
        self.assertEqual(self.word(HOOK), 0x7C0802A6)      # mflr r0
        self.assertEqual(self.word(HOOK + 4), 0x3C60803E)  # lis r3: it takes no argument in r3.
        callers = []
        for offset, start, size in self.sections[:7]:  # Text sections.
            for i, (w,) in enumerate(struct.iter_unpack('>I', self.dol[offset:offset + (size & ~3)])):
                if w >> 26 == 18 and w & 3 == 1 and self.target(start + i * 4) == HOOK:
                    callers.append(start + i * 4)
        self.assertEqual(callers, [CALLER])
        # Nothing stores its address either, so nothing calls it through a pointer.
        for offset, start, size in self.sections:
            self.assertNotIn(struct.pack('>I', HOOK), self.dol[offset:offset + size])
        # StartMelee doesn't use its return value: the next instruction calls
        # CrowdSFXManager_Create (Whole Cast Hop Peak Lines' hook), then r3 is loaded.
        self.assertEqual(self.word(CALLER + 4) >> 26, 18)
        self.assertEqual(self.target(CALLER + 4), 0x80321900)
        self.assertEqual(self.word(CALLER + 8) >> 16, 0x3C60)  # lis r3

    def test_natives_are_the_maps_and_mextks(self):
        names = {}
        for line in (ROOT / 'GTME01.map').read_text(errors='replace').splitlines():
            parts = line.split(maxsplit=4)
            if len(parts) == 5 and len(parts[0]) == 8:
                names[int(parts[0], 16)] = parts[4]
        self.assertEqual(names.get(HOOK), 'InitializePause')
        link = {}
        for line in (ROOT / 'MexTK/melee.link').read_text().splitlines():
            address, _, name = line.partition(':')
            link[name.strip()] = int(address, 16)
        for name in ('Fighter_GetGObj', 'Fighter_GetSlotType', 'Stage_GetExternalID'):
            self.assertIn(name, link)
        for address, name in NATIVES.items():
            if name in link:
                self.assertEqual(link[name], address, name)


if __name__ == "__main__":
    unittest.main()
