"""Execute the Techchase Distances Gecko code in a PowerPC emulator.

python scripts/build_techchase_distances_gecko.py
python tests/test_techchase_distances_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported) and build/Start.dol. The
natives the code calls are stubbed, the fighters and the stage's floor lines are laid out in
memory where the game keeps them, and the GX FIFO writes and Develop_DrawSphere calls are
recorded, so this checks what the code asks the GPU to draw, not the picture. Each scenario also
runs through Training Mode's Techchase Distances (tests/test_techchase_distances.py's probe of
src/techchase_distances_game.c, set to Orange), and the code must draw exactly what it draws:
the line, the ticks, the mark and the getup attack's spheres. Slippi's rollback is replayed
frames: the code has to end up drawing what a run without the rollback draws. With melee.iso at
the repo root, the hook and natives are checked against the disc.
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
import test_techchase_distances as tdt

FOLDER = ROOT / "slippi-gecko-codes/techchase-distances"
GCT, TEXT = FOLDER / "techchase-distances.gct", FOLDER / "techchase-distances.txt"
OPAQUE_GCT, OPAQUE_TEXT = (FOLDER / f"techchase-distances-opaque.{kind}" for kind in ("gct", "txt"))
ISO = ROOT / "melee.iso"
HOOK, CALLER = 0x8026D018, 0x8016E86C  # Items_InitItemSpawnThinkStruct; StartMelee's call to it.
MARKER = HOOK + 12                     # Inside the stubbed native.
STOP, R13, FIFO = 0x80004000, 0x804DB6A0, 0xCC008000
MATCH_FRAME = 0x8046B6A0 + 0x24        # stc_match->time_frames.
GOBJ, CAMERA, HEAP = 0x80E00000, 0x80D00000, 0x81200000
FIGHTER_GOBJ, FIGHTER = 0x80C00000, 0x80900000
# FighterData (MexTK's fighter.h): kind, state, facing, position, air state, coll_data.ground_index,
# the flags word with dead (0x40) and invisible (0x8000), and state.frame, the animation's frame, a float
# (TM.state_frame is past the end of vanilla's FighterData, VANILLA_FIGHTER bytes). For the
# knockback slide: phys.kb_vel, the ground speed it's kept as (0xF0) and the ground friction.
FT_KIND, FT_STATE, FT_FACING, FT_X, FT_AIR, FT_GROUND = 0x4, 0x10, 0x2C, 0xB0, 0xE0, 0x83C
FT_KB, FT_GROUND_KB, FT_FRICTION = 0x8C, 0xF0, 0x128
# ftCommonData (stc_ftcommon): the ground friction's multiplier (0x200) and the knockback decay
# (0x204), as Training Mode's probe sets them; and the floor's friction multiplier.
COMMON_PTR, COMMON = R13 - 0x514C, 0x80B30000
FLOOR_FRICTION = 1.0
FT_FLAGS, DEAD, INVISIBLE, FT_FRAME, FT_SIZE = 0x221C, 0x40, 0x8000, 0x894, 0x2600
VANILLA_FIGHTER, FIGHTER_SLOTS = 0x23EC, 24
# The stage's collision, through the game's pointers (MexTK's collision.h), as
# tests/test_threat_range_lines_gecko.py lays it out.
COLLDATA_PTR, COLLLINE_PTR, COLLVERT_PTR = R13 - 0x51EC, R13 - 0x51E4, R13 - 0x51E8
COLLDATA, DESCS, LINES, VERTS = 0x80B20000, 0x80B21000, 0x80B22000, 0x80B23000
GX_LINES, ORANGE = 0xA8, 8  # TM_COLOR_ORANGE, for Training Mode's run.
# The code's line: Orange (255, 150, 40) at alpha 235, premultiplied, almost solid, as Training
# Mode's is.
LINE_ALPHA = 235
LINE = (255 * LINE_ALPHA // 255, 150 * LINE_ALPHA // 255, 40 * LINE_ALPHA // 255, LINE_ALPHA)
OPAQUE_LINE = (255, 150, 40, 255)  # The Opaque Line code's.
# Each frame's tracking (TCDFrame: its frame, set, and 12 TCDAnchors of 36 bytes) 16 times, and
# the last frame tracked.
BANK_SIZE = 8 + 16 * (8 + 12 * 36)
NATIVES = {
    0x803901F0: 'GObj_Create', 0x8038FD54: 'GObj_AddProc', 0x8039069C: 'GObj_AddGXLink',
    0x80390B68: 'GObj_AddUserData', 0x8037F1E4: 'HSD_MemAlloc', 0x8003418C: 'Fighter_GetSubcharGObj',
    0x80054ED8: 'GrColl_CheckIfLineEnabled', 0x8000D5BC: 'sqrtf', 0x80008FC8: 'Develop_DrawSphere',
    0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm',
    0x80361A74: 'HSD_StateSetLineWidth', 0x8036199C: 'HSD_SetupRenderMode',
    0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt', 0x8033BF00: 'GXSetVtxDesc',
    0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
    0x80084A40: 'Stage_GetGroundFrictionMultiplier',
}
HSD_FREE = 0x8037F1B0
# The map's names for the natives no other code here calls.
MAP_NAMES = {HOOK: 'Items_InitItemSpawnThinkStruct', 0x80008FC8: 'CollisionBubbles_DisplayBubble',
             0x80054ED8: 'Line_CheckIfEnabled', 0x80084A40: 'Stage_GetGroundFrictionMultiplier'}
# A stand-in for the native from its second instruction: a frame and a marker.
NATIVE_REST = bytes.fromhex("90010004 9421FFF0 60000000 80010014 38210010 7C0803A6 4E800020")
# Characters, the stage's floor flag and its lines (x0, y0, x1, y1, how, line_prev, line_next).
MARIO, FOX, FALCON, POPO, NANA, PIKACHU, MEWTWO, MARTH, FALCO, ROY = 0, 1, 2, 10, 11, 12, 16, 18, 22, 26
FLOOR = 1
FLAT = tdt.FLAT
# A floor and a ramp up from it to a ledge, and a platform past it.
RAMP = [(-60, 0, 0, 0, FLOOR, -1, 1), (0, 0, 30, 12, FLOOR, 0, -1), (40, 30, 70, 30, FLOOR, -1, -1)]
BOUND, DOWN_WAIT, DAMAGE, STAND, ATTACK, FORWARD, BACK, SPOT = range(8)
IN_PLACE, TECH_F, TECH_B = range(3)


def gpr(n):
    return getattr(reg, f"UC_PPC_REG_{n}")


def fpr(n):
    return getattr(reg, f"UC_PPC_REG_FPR{n}")


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def double_bits(value):
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def code_words(gct):
    code = gct.read_bytes()
    first, second = struct.unpack_from(">II", code, 8)
    assert first >> 24 == 0xC2 and 0x80000000 | (first & 0x1FFFFFF) == HOOK
    assert code[16 + second * 8:] == bytes.fromhex("F0000000 00000000"), "one C2 code"
    return bytearray(code[16:16 + second * 8])


class Machine:
    gct = GCT  # The code it runs: OpaqueLine's tests switch it.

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
        body = code_words(self.gct)
        end = allocation + len(body) - 4
        struct.pack_into(">I", body, len(body) - 4, 0x48000000 | ((HOOK + 4 - end) & 0x3FFFFFC))
        self.cpu.mem_write(allocation, bytes(body))
        self.cpu.mem_write(HOOK, struct.pack(">I", 0x48000000 | ((allocation - HOOK) & 0x3FFFFFC)))
        self.allocation, self.size = allocation, len(body)
        self.created, self.heap, self.fighters, self.enabled = GOBJ, HEAP, {}, []
        self.calls, self.fifo, self.native_ran, self.think_fn, self.gx = [], [], None, None, None
        self.w(COLLDATA_PTR, COLLDATA)
        self.w(COLLLINE_PTR, LINES)
        self.w(COLLVERT_PTR, VERTS)
        self.w(COMMON_PTR, COMMON)
        self.w(COMMON + 0x200, 1.0, "f")
        self.w(COMMON + 0x204, 0.051, "f")
        self.lines(FLAT)
        for address in (MARKER, *NATIVES):  # Only where the stubs are: a hook on every instruction is slow.
            self.cpu.hook_add(UC_HOOK_CODE, self.native, begin=address, end=address)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.cpu.hook_add(UC_HOOK_MEM_READ, self.read, begin=FIGHTER, end=FIGHTER + FIGHTER_SLOTS * FT_SIZE - 1)

    def w(self, address, value, kind="I"):
        self.cpu.mem_write(address, struct.pack(">" + kind, value))

    def r(self, address, kind="I"):
        return struct.unpack(">" + kind, self.cpu.mem_read(address, struct.calcsize(kind)))[0]

    def lines(self, stage):
        """tests/test_techchase_distances.py's stage lines: how's bit 1 a floor, 4 disabled, 8 not
        enabled (GrColl_CheckIfLineEnabled)."""
        self.enabled = []
        self.cpu.mem_write(COLLDATA, struct.pack(">4I", 0, 2 * len(stage), DESCS, len(stage)))
        for i, (x0, y0, x1, y1, how, prev, nxt) in enumerate(stage):
            flags = (0x01 if how & 1 else 0x08) | (0x10 if how & 4 else 0)
            self.cpu.mem_write(DESCS + 0x10 * i, struct.pack(">6h4B", 2 * i, 2 * i + 1, prev, nxt, -1, -1,
                                                             0, flags, 0, 0))
            self.w(LINES + 8 * i, DESCS + 0x10 * i)
            self.cpu.mem_write(VERTS + 0x18 * 2 * i + 8, struct.pack(">2f", x0, y0))
            self.cpu.mem_write(VERTS + 0x18 * (2 * i + 1) + 8, struct.pack(">2f", x1, y1))
            self.enabled.append(not how & 8)

    def fighter(self, kind, x, y, state, frame=0, facing=1, ground=0, ply=0, ms=0, air=False, dead=False,
                invisible=False, present=True, kb=(0, 0), ground_kb=0, friction=0, which=0):
        """tests/test_techchase_distances.py's Machine.fighter; which=1 puts another fighter in
        the slot."""
        slot = (ply * 2 + ms) * 2 + which
        gobj, data = FIGHTER_GOBJ + slot * 0x100, FIGHTER + slot * FT_SIZE
        if not present:
            self.fighters.pop((ply, ms), None)
            return
        self.cpu.mem_write(data, bytes(FT_SIZE))
        self.w(gobj + 0x2C, data)
        self.w(data + FT_KIND, kind, "i")
        self.w(data + FT_STATE, state, "i")
        self.w(data + FT_FACING, facing, "f")
        self.cpu.mem_write(data + FT_X, struct.pack(">2f", x, y))
        self.w(data + FT_AIR, int(air))
        self.w(data + FT_GROUND, ground, "i")
        self.w(data + FT_FLAGS, (DEAD if dead else 0) | (INVISIBLE if invisible else 0))
        self.w(data + FT_FRAME, frame, "f")
        self.cpu.mem_write(data + FT_KB, struct.pack(">2f", *kb))
        self.w(data + FT_GROUND_KB, ground_kb, "f")
        self.w(data + FT_FRICTION, friction, "f")
        self.fighters[(ply, ms)] = gobj

    def native(self, cpu, address, size, _):
        args = tuple(cpu.reg_read(gpr(n)) for n in range(3, 9))
        if address == MARKER:
            self.native_ran = (args[0], len(self.calls))
            return
        name = NATIVES.get(address)
        if not name:
            return
        f1 = struct.unpack(">d", struct.pack(">Q", cpu.reg_read(fpr(1))))[0]
        self.calls.append((name, args))
        if name == 'Develop_DrawSphere':
            a, b = (struct.unpack(">3f", cpu.mem_read(p, 12)) for p in args[:2])
            colors = [struct.unpack(">I", cpu.mem_read(p, 4))[0] for p in args[2:4]]
            self.spheres.append((f32(f1), a, b, *colors))
        # Clobber the volatile registers, cr0 and the volatile floats the way a real call may.
        for n in (0, 4, 5, 6, 7, 8, 9, 10, 11, 12):
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(fpr(n), 0x7FF8DEAD00000000 | n)
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        if name == 'GObj_Create':
            cpu.reg_write(gpr(3), self.created)
        elif name == 'HSD_MemAlloc':
            cpu.reg_write(gpr(3), self.heap)
            if self.heap:  # Unset memory, as the heap's is.
                cpu.mem_write(self.heap, bytes(random.Random(args[0]).getrandbits(8) for _ in range(args[0])))
        elif name == 'GObj_AddUserData':
            self.w(args[0] + 0x2C, args[3])
        elif name == 'GObj_AddProc':
            self.think_fn = args[1]
        elif name == 'GObj_AddGXLink':
            self.gx = args[1]
        elif name == 'Fighter_GetSubcharGObj':
            assert args[0] < 6 and args[1] < 2, 'port and subfighter in range'
            cpu.reg_write(gpr(3), self.fighters.get((args[0], args[1]), 0))
        elif name == 'GrColl_CheckIfLineEnabled':
            cpu.reg_write(gpr(3), int(0 <= args[0] < len(self.enabled) and self.enabled[args[0]]))
        elif name == 'sqrtf':
            cpu.reg_write(fpr(1), double_bits(f32(math.sqrt(f1))))
        elif name == 'Stage_GetGroundFrictionMultiplier':
            assert args[0] in [self.r(gobj + 0x2C) for gobj in self.fighters.values()], 'a fighter'
            cpu.reg_write(fpr(1), double_bits(FLOOR_FRICTION))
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
        self.cpu.emu_start(function, STOP, count=20000000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP
        assert self.cpu.reg_read(gpr(1)) == sp, 'stack restored'
        for n, value in saved.items():
            assert self.cpu.reg_read(gpr(n)) == value, f'r{n} preserved'
        for n, value in saved_fpr.items():
            assert self.cpu.reg_read(fpr(n)) == value, f'f{n} preserved'

    def think(self, frame):
        """The process, on match frame `frame`."""
        self.w(MATCH_FRAME, frame)
        self.calls = []
        self.run(self.think_fn, GOBJ)

    def draw(self, render_pass=0):
        """tests/test_techchase_distances.py's Machine.draw: ([(vertex count, shape, line width,
        no_depth, [(x, y, z, rgba)])], [(radius, (x0, y0, z0), (x1, y1, z1), diffuse, ambient)])."""
        self.calls, self.fifo, self.spheres = [], [], []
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
        return batches, list(self.spheres)

    def bank(self):
        return bytes(self.cpu.mem_read(HEAP, BANK_SIZE))

    def restore(self, bank):
        """Slippi's savestate putting the match heap back."""
        self.cpu.mem_write(HEAP, bank)


def started(allocation=0x81700000):
    m = Machine(allocation)
    m.start()
    return m


class Training:
    """Training Mode's Techchase Distances, set to Orange with Hitbox Trails See-Thru on, as
    tests/test_techchase_distances.py runs it, and its constants (TestInfo)."""
    machine = None

    @classmethod
    def probe(cls):
        if cls.machine is None:
            tdt.build()
            cls.machine = tdt.Machine()
        return cls.machine

    @classmethod
    def get(cls):
        """A fresh run: no fighters, a flat floor."""
        m = cls.probe()
        m.fn("TestInit")
        m.fn("TestSet", 0, ORANGE)
        m.fn("TestSet", 1, 1)  # See-Thru.
        m.lines(FLAT)
        return m


def down(sub, face=0):
    return Training.probe().info(tdt.DOWNBOUNDU) + face * 8 + sub


def tech(which):
    return Training.probe().tech(which)


def wait():
    return Training.probe().info(tdt.WAIT)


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
                # The whole native ran first, with its argument.
                self.assertEqual(m.native_ran, (255, 0))
                # Its tracking on the match heap, freed with the object; a process after the
                # fighters and items (22); and a draw on GX link 4, before the fighters (5).
                self.assertEqual([n for n, _ in m.calls], ['GObj_Create', 'HSD_MemAlloc', 'GObj_AddUserData',
                                                            'GObj_AddProc', 'GObj_AddGXLink'])
                self.assertEqual(m.named('GObj_Create')[0][:3], (0, 7, 0))
                self.assertEqual(m.named('HSD_MemAlloc')[0][0], BANK_SIZE)
                self.assertEqual(m.named('GObj_AddUserData')[0][:4], (GOBJ, 4, HSD_FREE, HEAP))
                self.assertEqual(m.named('GObj_AddProc')[0][:3], (GOBJ, m.think_fn, 22))
                self.assertEqual(m.named('GObj_AddGXLink')[0][:4], (GOBJ, m.gx, 4, 0))
                self.assertTrue(base <= m.think_fn < base + m.size and base <= m.gx < base + m.size)
                self.assertEqual(m.cpu.reg_read(gpr(1)), sp)
                self.assertEqual([m.cpu.reg_read(gpr(i)) for i in [2, 13] + list(range(14, 32))], kept)
                self.assertEqual([m.cpu.reg_read(fpr(i)) for i in range(14, 32)], kept_fpr)
                # The next match gets its own object, with the relocation done once.
                first = (m.think_fn, m.gx)
                m.start()
                self.assertEqual((m.think_fn, m.gx), first)
                self.assertEqual(len(m.named('GObj_Create')), 1)

    def test_a_failed_object_or_allocation_adds_nothing_more(self):
        m = Machine()
        m.created = 0
        m.start()
        self.assertEqual([n for n, _ in m.calls], ['GObj_Create'])
        self.assertEqual(m.native_ran, (255, 0))
        m = Machine()
        m.heap = 0
        m.start()
        self.assertEqual([n for n, _ in m.calls], ['GObj_Create', 'HSD_MemAlloc'])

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
        for text, gct, name in ((TEXT, GCT, 'Techchase Distances'),
                                (OPAQUE_TEXT, OPAQUE_GCT, 'Techchase Distances Opaque Line')):
            with self.subTest(name=name):
                lines = text.read_text().splitlines()
                words = [line for line in lines if re.fullmatch(r'[0-9A-F]{8} [0-9A-F]{8}', line)]
                code = bytes.fromhex(''.join(words).replace(' ', ''))
                self.assertEqual(gct.read_bytes(),
                                 bytes.fromhex("00D0C0DE 00D0C0DE") + code + bytes.fromhex("F0000000 00000000"))
                self.assertRegex(lines[0], rf'^\${name} v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$')

    def test_its_constants_are_training_modes(self):
        source = (FOLDER / 'overlay.c').read_text()
        game = (ROOT / 'src/techchase_distances_game.c').read_text()
        trails = (ROOT / 'src/trails.h').read_text()

        def define(text, name):
            return int(re.search(rf'#define {name} (0x[0-9A-Fa-f]+|\d+)u?\b', text)[1], 0)
        source = re.sub(r'#ifdef OPAQUE_LINE.*?#else\n', '', source, count=1, flags=re.S)
        self.assertEqual(define(source, 'LINE_WIDTH'), define(game, 'TCD_LINE_WIDTH'))
        self.assertEqual(define(source, 'LINE_ALPHA'), LINE_ALPHA)
        self.assertEqual(LINE_ALPHA, define(game, 'TCD_LINE_ALPHA'))
        # The getup attack as Training Mode draws it with See-Thru on.
        self.assertEqual(define(source, 'BRIGHT_ALPHA'), define(trails, 'TM_TRAIL_TRANSLUCENT_CURRENT_ALPHA'))
        self.assertEqual(define(source, 'FAINT_ALPHA'), define(game, 'TCD_SEE_THRU_FAINT_ALPHA'))
        names = re.findall(r'"([^"]+)"', re.search(r'#define TM_OSD_COLOR_NAMES(.*?)\n(?!\s)',
                                                   (ROOT / 'src/osd_style.h').read_text(), re.S)[1])
        self.assertEqual(names.index('Orange'), ORANGE)
        palette = re.findall(r'0x[0-9A-F]{8}', re.search(r'palette\[\] = \{(.*?)\}',
                                                         (ROOT / 'src/osd_style.c').read_text(), re.S)[1])
        self.assertEqual(define(source, 'COLOR'), int(palette[ORANGE], 16))
        self.assertEqual(Training.probe().rgb(ORANGE), int(palette[ORANGE], 16) & 0xFFFFFF00)


class SameAsTrainingModeTests(unittest.TestCase):
    """Each frame's fighters, through Training Mode's overlay (drawing each frame, with See-Thru
    on) and the code (tracking each frame, then drawing): the same draw. The line is
    LINE in both, but for the Opaque Line code's."""
    line = LINE

    def assertSameDraw(self, gecko, training, label=''):
        (batches, spheres), (want_batches, want_spheres) = gecko, training
        self.assertEqual(len(batches), len(want_batches), label)
        for (count, shape, width, no_depth, vertices), (wcount, wshape, wwidth, wno_depth, wvertices) in \
                zip(batches, want_batches):
            self.assertEqual((count, shape, width, no_depth), (wcount, wshape, wwidth, wno_depth), label)
            for (x, y, z, color), (wx, wy, wz, wcolor) in zip(vertices, wvertices):
                self.assertAlmostEqual(x, wx, delta=1e-3, msg=label)
                self.assertAlmostEqual(y, wy, delta=1e-3, msg=label)
                self.assertEqual((z, wcolor), (wz, LINE), label)
                self.assertEqual(color, self.line, label)
        self.assertEqual(len(spheres), len(want_spheres), label)
        for (r, a, b, diffuse, ambient), (wr, wa, wb, wdiffuse, wambient) in zip(spheres, want_spheres):
            self.assertAlmostEqual(r, wr, delta=1e-4, msg=label)
            for got, want in zip(a + b, wa + wb):
                self.assertAlmostEqual(got, want, delta=1e-3, msg=label)
            self.assertEqual((diffuse, ambient), (wdiffuse, wambient), label)

    def play(self, frames, stage=FLAT, first=100):
        """frames: each frame's fighters, as keyword arguments to fighter(). Returns each
        frame's draws, checked the same."""
        tm, gecko = Training.get(), started()
        tm.lines(stage)
        gecko.lines(stage)
        draws = []
        for i, fighters in enumerate(frames):
            for spec in fighters:
                tm.fighter(**spec)
                gecko.fighter(**spec)
            gecko.think(first + i)
            draw = gecko.draw()
            self.assertSameDraw(draw, tm.draw(), f'frame {i}')
            draws.append(draw)
        return draws

    def test_a_tech_roll_and_tech_in_place_each_way(self):
        for which, step in ((TECH_F, 1.5), (TECH_B, -1.5), (IN_PLACE, 0)):
            for facing in (1, -1):
                with self.subTest(which=which, facing=facing):
                    rolled = tech(which)
                    draws = self.play([[dict(kind=FOX, x=10 + facing * step * f, y=0, state=rolled, frame=f,
                                             facing=facing)] for f in range(6)])
                    (batch,), spheres = draws[-1]
                    self.assertEqual(spheres, [])
                    # Drawn where it landed, in orange.
                    self.assertEqual({v[3] for v in batch[4]}, {self.line})
                    self.assertIn(10, {round(v[0], 3) for v in batch[4]})

    def test_every_characters_missed_tech_face_up_and_down(self):
        for kind in range(ROY + 1):
            for face in (0, 1):
                with self.subTest(kind=kind, face=face):
                    facing = -1 if kind % 2 else 1
                    draws = self.play(
                        [[dict(kind=kind, x=-20, y=0, state=down(BOUND, face), frame=f, facing=facing)] for f in range(2)] +
                        [[dict(kind=kind, x=-20, y=0, state=down(ATTACK, face), frame=f, facing=facing)] for f in range(2)])
                    (batch,), spheres = draws[-1]
                    self.assertTrue(spheres)  # Its getup attack.
                    self.assertTrue({s[3] & 255 for s in spheres} <= {96, 48})

    def test_getup_rolls_lying_hit_and_jab_reset(self):
        frames = [[dict(kind=MARTH, x=5, y=0, state=down(BOUND, 1), frame=0, facing=-1)],
                  [dict(kind=MARTH, x=5, y=0, state=down(DOWN_WAIT, 1), frame=0, facing=-1)],
                  [dict(kind=MARTH, x=8, y=0, state=down(DAMAGE, 1), frame=0, facing=-1)],
                  [dict(kind=MARTH, x=9, y=0, state=down(SPOT, 1), frame=0, facing=-1)]]
        frames += [[dict(kind=MARTH, x=9 - 2 * f, y=0, state=down(BACK, 1), frame=f, facing=-1)] for f in range(4)]
        frames += [[dict(kind=MARTH, x=1, y=0, state=wait(), frame=0, facing=-1)]]
        draws = self.play(frames)
        self.assertTrue(all(spheres for _, spheres in draws[:4]))
        self.assertTrue(all(batches and not spheres for batches, spheres in draws[4:8]))  # Rolling: no getup attack.
        self.assertEqual(draws[-1], ([], []))  # Gone once the option ends.

    def test_a_missed_techs_bounce_flagged_airborne(self):
        # As Slippi replays record it: DownBound airborne from frame 4 to 21, sliding along the floor.
        for face in (0, 1):
            with self.subTest(face=face):
                frames = [[dict(kind=FOX, x=10 + f, y=0, state=down(BOUND, face), frame=f, air=4 <= f <= 21)]
                          for f in range(26)]
                frames += [[dict(kind=FOX, x=36, y=0, state=down(STAND, face), frame=f)] for f in range(3)]
                draws = self.play(frames)
                self.assertTrue(all(batches and spheres for batches, spheres in draws[:26]))
                # Standing up drops the getup attack, and keeps the line.
                self.assertTrue(all(batches and not spheres for batches, spheres in draws[26:]))

    def test_the_knockback_slide_from_replays(self):
        """tests/test_techchase_distances.py's replay bounces and tech, frame by frame: drawn
        where the slide stopped, as Training Mode draws them."""
        for kind, face, rest, bounce in tdt.BOUNCES:
            with self.subTest(kind=kind):
                frames = [[dict(kind=kind, x=x, y=0, state=down(BOUND, face), frame=f, air=bool(air), kb=(kb, 0),
                                ground_kb=0 if air else kb, friction=tdt.friction(kind))] for f, x, kb, air in bounce]
                frames += [[dict(kind=kind, x=rest, y=0, state=down(DOWN_WAIT, face), frame=f,
                                 friction=tdt.friction(kind))] for f in range(2)]
                draws = self.play(frames)
                self.assertIn(round(rest, 1), {round(v[0], 1) for v in draws[0][0][0][4]})
        kind, x, kb, rest = tdt.TECH_SLIDE
        self.play([[dict(kind=kind, x=x + kb * f, y=0, state=tech(IN_PLACE), frame=f, kb=(kb, -0.5 if f == 0 else 0),
                         ground_kb=0 if f == 0 else kb, friction=tdt.friction(kind))] for f in range(4)])

    def test_a_roll_out_of_the_bounce_and_off_a_platform(self):
        lying = [[dict(kind=PIKACHU, x=0, y=0, state=down(BOUND), frame=f)] for f in range(2)]
        self.play(lying + [[dict(kind=PIKACHU, x=f, y=0, state=down(FORWARD, 1), frame=f)] for f in range(3)])
        self.play(lying + [[dict(kind=PIKACHU, x=0, y=0, state=down(DOWN_WAIT), frame=0)]] +
                  [[dict(kind=PIKACHU, x=-f, y=0, state=down(BACK), frame=f)] for f in range(3)])
        self.play(lying + [[dict(kind=PIKACHU, x=f, y=0, state=down(FORWARD), frame=f)] for f in range(3)])
        platform = [(-20, 30, 20, 30, FLOOR, -1, -1)]
        self.play([[dict(kind=FOX, x=10, y=30, state=down(BOUND, 1), frame=f, kb=(1.5, 0), ground_kb=1.5,
                         friction=tdt.friction(FOX))] for f in range(3)], stage=platform)

    def test_on_slopes_and_at_ledges(self):
        for x, ground in ((-50, 0), (-5, 0), (20, 1), (29, 1), (45, 2), (68, 2)):
            for which in (TECH_F, TECH_B):
                with self.subTest(x=x, which=which):
                    y = 30 if ground == 2 else (0 if ground == 0 else 12 * x / 30)
                    rolled = tech(which)
                    self.play([[dict(kind=FALCON, x=x, y=y, state=rolled, frame=f, ground=ground)] for f in range(3)],
                              stage=RAMP)
                    self.play([[dict(kind=FALCON, x=x, y=y, state=down(BOUND), frame=f, ground=ground)] for f in range(2)],
                              stage=RAMP)

    def test_every_port_and_nana_but_not_an_invisible_dead_or_airborne_fighter(self):
        # Only the Ice Climbers lie there: Training Mode's probe records 96 spheres a draw.
        rolled, in_place, lying = tech(TECH_F), tech(IN_PLACE), down(DOWN_WAIT)
        frames = []
        for f in range(4):
            frames.append([
                dict(kind=FOX, x=-40, y=0, state=rolled, frame=f, ply=0),
                dict(kind=POPO, x=-10, y=0, state=lying, frame=f, ply=3),
                dict(kind=NANA, x=0, y=0, state=lying, frame=f, ply=3, ms=1),
                dict(kind=MEWTWO, x=20, y=0, state=in_place, frame=f, ply=5, invisible=f >= 2),
                dict(kind=MARIO, x=40, y=0, state=in_place, frame=f, ply=1, dead=f >= 2),
                dict(kind=ROY, x=60, y=0, state=in_place, frame=f, ply=2, air=f >= 2),
                dict(kind=FOX, x=80, y=0, state=lying, frame=f, ply=4, ms=1),  # Not Nana: not drawn.
            ])
        draws = self.play(frames)
        self.assertEqual(len(draws[1][0]), 6)
        self.assertEqual(len(draws[-1][0]), 3)
        self.assertTrue(draws[-1][1])  # Both Ice Climbers' getup attacks.

    def test_a_tech_first_seen_mid_roll(self):
        draws = self.play([[dict(kind=FOX, x=10, y=0, state=tech(TECH_B), frame=3 + f)] for f in range(3)])
        self.assertEqual(draws[-1], ([], []))

    def test_paused_and_drawn_twice(self):
        rolled = tech(TECH_F)
        tm, gecko = Training.get(), started()
        for spec, frame in ((dict(kind=FOX, x=10, y=0, state=rolled, frame=0), 50),
                            (dict(kind=FOX, x=11, y=0, state=rolled, frame=1), 51)):
            tm.fighter(**spec)
            gecko.fighter(**spec)
            gecko.think(frame)
            gecko.think(frame)  # Paused, or the process run again on the same frame.
            want = tm.draw()
            self.assertSameDraw(gecko.draw(), want)
            self.assertSameDraw(gecko.draw(), tm.draw())
            self.assertTrue(want[0])


class RollbackTests(unittest.TestCase):
    """Slippi replays frames after a rollback without drawing them, and its savestate may or may
    not put the match heap back. Either way the code draws what a run without the rollback draws
    (Training Mode's, which only ever sees the real frames)."""
    assertSameDraw = SameAsTrainingModeTests.assertSameDraw
    line = LINE

    def training(self, frames):
        tm = Training.get()
        for fighters in frames:
            for spec in fighters:
                tm.fighter(**spec)
            draw = tm.draw()
        return draw

    def feed(self, m, frames, first):
        for i, fighters in enumerate(frames):
            for spec in fighters:
                m.fighter(**spec)
            m.think(first + i)

    def test_a_tech_predicted_as_a_missed_tech(self):
        missed = [[dict(kind=FOX, x=10, y=0, state=down(BOUND), frame=f)] for f in range(4)]
        teched = [[dict(kind=FOX, x=10 + 1.5 * f, y=0, state=tech(TECH_F), frame=f)] for f in range(4)]
        for restored in (False, True):
            with self.subTest(restored=restored):
                m = started()
                self.feed(m, [[dict(kind=FOX, x=10, y=20, state=wait(), air=True)]], 99)
                bank = m.bank()
                self.feed(m, missed, 100)
                self.assertTrue(m.draw()[1])  # The prediction's getup attack.
                if restored:
                    m.restore(bank)
                self.feed(m, teched, 100)  # Replayed from the landing, drawn only at the end.
                want = self.training([[dict(kind=FOX, x=10, y=20, state=wait(), air=True)]] + teched)
                self.assertSameDraw(m.draw(), want)
                self.assertTrue(want[0] and not want[1])

    def test_a_rollback_in_the_middle_of_a_roll(self):
        roll = [[dict(kind=MARTH, x=10 - 2 * f, y=0, state=tech(TECH_B), frame=f)] for f in range(8)]
        for restored in (False, True):
            for back in (1, 3, 7):
                with self.subTest(restored=restored, back=back):
                    m = started()
                    self.feed(m, roll[:8 - back], 200)
                    bank = m.bank()
                    self.feed(m, roll[8 - back:], 200 + 8 - back)
                    if restored:
                        m.restore(bank)
                    self.feed(m, roll[8 - back:], 200 + 8 - back)
                    want = self.training(roll)
                    self.assertSameDraw(m.draw(), want)
                    self.assertTrue(want[0])

    def test_a_slide_rolled_back(self):
        """A prediction that it slid farther, rolled back: placed from the slide it really had."""
        f = tdt.friction(FOX)
        first = [[dict(kind=FOX, x=0, y=10, state=wait(), air=True)]]
        predicted = [[dict(kind=FOX, x=2 * i, y=0, state=down(BOUND), frame=i, kb=(2, 0), ground_kb=2, friction=f)]
                     for i in range(3)]
        real = [[dict(kind=FOX, x=0.5 * i, y=0, state=down(BOUND), frame=i, kb=(0.5, 0), ground_kb=0.5, friction=f)]
                for i in range(3)]
        for restored in (False, True):
            with self.subTest(restored=restored):
                m = started()
                self.feed(m, first, 400)
                bank = m.bank()
                self.feed(m, predicted, 401)
                if restored:
                    m.restore(bank)
                self.feed(m, real, 401)
                want = self.training(first + real)
                self.assertSameDraw(m.draw(), want)
                self.assertTrue(want[0])

    def test_a_getup_that_came_sooner_than_predicted(self):
        lying = [[dict(kind=MARIO, x=0, y=0, state=down(DOWN_WAIT, 1), frame=f)] for f in range(6)]
        getup = [[dict(kind=MARIO, x=0, y=0, state=down(ATTACK, 1), frame=f)] for f in range(3)]
        m = started()
        self.feed(m, lying, 300)
        self.feed(m, getup, 303)
        want = self.training(lying[:3] + getup)
        self.assertSameDraw(m.draw(), want)
        self.assertTrue(want[1])

    def test_a_gap_carries_on_from_the_last_frame_tracked(self):
        rolled = tech(TECH_F)
        frames = [[dict(kind=FOX, x=10, y=0, state=rolled, frame=0)], [dict(kind=FOX, x=14, y=0, state=rolled, frame=5)]]
        m = started()
        m.fighter(**frames[0][0])
        m.think(500)
        m.fighter(**frames[1][0])
        m.think(510)
        want = self.training(frames)
        self.assertSameDraw(m.draw(), want)
        self.assertTrue(want[0])


class DrawTests(unittest.TestCase):
    def test_another_fighter_in_the_slot_starts_over(self):
        # Training Mode's probe has one fighter a slot, so this is the code's alone: a tech by
        # another fighter in the slot (a respawn, a transformation) isn't the first one's.
        m = started()
        m.fighter(kind=FOX, x=10, y=0, state=tech(TECH_F), frame=0)
        m.think(1)
        self.assertEqual(len(m.draw()[0]), 1)
        m.fighter(kind=FOX, x=11, y=0, state=tech(TECH_F), frame=1, which=1)
        m.think(2)
        self.assertEqual(m.draw(), ([], []))
        # And one that's gone isn't drawn on a frame the process hasn't seen yet.
        m.fighter(kind=FOX, x=10, y=0, state=tech(TECH_F), frame=0)
        m.think(3)
        m.fighter(kind=FOX, x=10, y=0, state=0, present=False)
        self.assertEqual(m.draw(), ([], []))

    def test_only_on_pass_0_and_not_before_the_first_frame(self):
        m = started()
        m.fighter(kind=FOX, x=10, y=0, state=down(BOUND))
        self.assertEqual(m.draw(), ([], []))
        self.assertEqual(m.named('Fighter_GetSubcharGObj'), [])
        m.think(1)
        for render_pass in (1, 2):
            self.assertEqual(m.draw(render_pass), ([], []))
            self.assertEqual(m.calls, [])
        batches, spheres = m.draw()
        self.assertEqual(len(batches), 1)
        self.assertTrue(spheres)

    def test_every_port_and_subfighter_is_asked_for(self):
        m = started()
        m.think(1)
        self.assertEqual(sorted(a[:2] for a in m.named('Fighter_GetSubcharGObj')),
                         [(ply, ms) for ply in range(6) for ms in range(2)])


    def test_the_getup_attack_goes_over_the_line(self):
        self.assertEqual(self.order(), ['line', 'spheres'] * 2)

    def order(self):
        """What two missed techs draw, in order."""
        m = started()
        for ply in range(2):
            m.fighter(kind=FOX, x=30 * ply, y=0, state=down(BOUND), ply=ply)
        m.think(1)
        m.draw()
        drawn = [{'GXBegin': 'line', 'Develop_DrawSphere': 'spheres'}.get(name) for name, _ in m.calls]
        drawn = [name for name in drawn if name]
        return [name for i, name in enumerate(drawn) if i == 0 or name != drawn[i - 1]]


class OpaqueLine:
    """The same tests on the Opaque Line code: the same draw but for the line's alpha, the getup
    attack as see-through as ever."""
    line = OPAQUE_LINE

    def setUp(self):
        Machine.gct = OPAQUE_GCT
        self.addCleanup(setattr, Machine, 'gct', GCT)


class OpaqueHookTests(OpaqueLine, HookTests):
    pass


class OpaqueSameAsTrainingModeTests(OpaqueLine, SameAsTrainingModeTests):
    pass


class OpaqueRollbackTests(OpaqueLine, RollbackTests):
    pass


class OpaqueDrawTests(OpaqueLine, DrawTests):
    def test_the_getup_attack_goes_over_the_line(self):
        """Not on this one: the line goes over it, so nothing tints it."""
        self.assertEqual(self.order(), ['spheres', 'line'] * 2)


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
        self.assertEqual(self.word(HOOK + 4), 0x3C60804A)  # the instruction the stub skips to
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
        # StartMelee doesn't use its return value: the next instruction is another call
        # (Audio_LoadStageAndCharAudio), and the one before set up the items.
        self.assertEqual(self.word(CALLER + 4) >> 26, 18)
        self.assertEqual(self.target(CALLER + 4), 0x8002785C)
        self.assertEqual(self.target(CALLER - 4), 0x80266FCC)  # InitializeItemStructSkeleton

    def test_natives_are_the_maps_and_mextks(self):
        names = {}
        for line in (ROOT / 'GTME01.map').read_text(errors='replace').splitlines():
            parts = line.split(maxsplit=4)
            if len(parts) == 5 and len(parts[0]) == 8:
                names[int(parts[0], 16)] = parts[4]
        for address, name in MAP_NAMES.items():
            self.assertEqual(names.get(address, '').split('(')[0], name)  # Some list their arguments.
        link = {}
        for line in (ROOT / 'MexTK/melee.link').read_text().splitlines():
            address, _, name = line.partition(':')
            link[name.strip()] = int(address, 16)
        for address, name in NATIVES.items():
            if name in link:
                self.assertEqual(link[name], address, name)
        self.assertEqual(link['HSD_Free'], HSD_FREE)
        self.assertEqual(link['Develop_DrawSphere'], 0x80008FC8)
        self.assertEqual(link['GObj_AddUserData'], 0x80390B68)


if __name__ == "__main__":
    unittest.main()
