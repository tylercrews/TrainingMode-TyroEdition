"""Execute the Edge Cancel Overlay Gecko code in a PowerPC emulator.

python scripts/build_edge_cancel_gecko.py
python tests/test_edge_cancel_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported). The native functions the code calls are stubbed,
the fighters and the stage's collision are laid out in memory where the game keeps them, and the GX FIFO writes are
recorded, so this checks what the code asks the GPU to draw, not the picture. The dots are src/edge_cancel_overlay.h's:
MatchTests runs the production event (test_edgecancel.py's, which checks them against the game's own landings) on the same
fighter and stage, and the code has to draw the same ones. That and the disc's hook need melee.iso at the repo root.
"""
import math
from pathlib import Path
import random
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'tests')]
from unicorn import Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_WRITE  # noqa: E402
from unicorn import ppc_const as reg  # noqa: E402

FOLDER = ROOT / 'slippi-gecko-codes/edge-cancel-overlay'
GCT, TEXT = FOLDER / 'edge-cancel-overlay.gct', FOLDER / 'edge-cancel-overlay.txt'
ISO = ROOT / 'melee.iso'
HOOK, CALLER = 0x800222A4, 0x8016E7C4  # Load_LbRf.dat; StartMelee's call to it.
MARKER = HOOK + 12                     # Inside the stubbed native.
STOP, R13, FIFO = 0x80004000, 0x804DB6A0, 0xCC008000
SCENE, ONLINE_PTR, ONLINE = 0x80479D30, R13 - 0x49E4, 0x80B10000
COMMON_PTR, COMMON = R13 - 0x514C, 0x80B00000
COLLDATA_PTR, COLLLINE_PTR, COLLVERT_PTR = R13 - 0x51EC, R13 - 0x51E4, R13 - 0x51E8
COLLDATA, DESCS, LINES, VERTS = 0x80B20000, 0x80B21000, 0x80B22000, 0x80B23000
OVERLAY_GOBJ, CAMERA, FIGHTER_GOBJ, FIGHTER = 0x80E00000, 0x80D00000, 0x80C00000, 0x81000000
GX_QUADS, DOT = 0x80, 20  # A dot's vertices.
DIM = (70, 100, 120, 170)  # The dots for your top drift speed.
CYAN, GREEN, YELLOW = (0, 255, 255, 255), (141, 255, 110, 255), (255, 240, 0, 255)
FRICTION_MULT = .5  # PlCo 0x6C's place; MatchTests takes the event's.
# FighterData: state, air, position, velocity, facing and the attributes the reach goes by.
STATE, AIR, POS, VEL, FACING, WALK, FRICTION, DRIFT_MAX, AERIAL_LAGS = 0x10, 0xE0, 0xB0, 0x80, 0x2C, 0x118, 0x128, 0x17C, 0x1F8
WAIT, FALL, JUMP, NAIR, DAIR, AIRDODGE = 14, 29, 25, 65, 69, 236
BATTLEFIELD_ID, FD_ID, YOSHIS_ID = 31, 32, 8
LEGAL = {2, 3, YOSHIS_ID, 28, BATTLEFIELD_ID, FD_ID}
BATTLEFIELD = ((-68.4, 0, 68.4, 0, 0), (-57.6, 27.2, -20, 27.2, 1), (20, 27.2, 57.6, 27.2, 1), (-18.8, 54.4, 18.8, 54.4, 1))
EDGES = {-68.4, 68.4, -57.6, -20, 20, 57.6, -18.8, 18.8}
NATIVES = {
    0x803901F0: 'GObj_Create', 0x8039069C: 'GObj_AddGXLink', 0x80034110: 'Player_GetEntity',
    0x8003241C: 'PlayerBlock_LoadSlotType', 0x80054ED8: 'GrColl_CheckIfLineEnabled', 0x80225194: 'Stage_GetExternalID',
    0x8000D5BC: 'sqrtf', 0x8036C244: 'HSD_ClearVtxDesc', 0x80341510: 'GXSetCurrentMtx', 0x8036A288: 'COBJ_GetCurrent',
    0x803695F0: 'COBJ_GetViewingMtx', 0x80341494: 'GXLoadPosMtxImm', 
    0x8036199C: 'HSD_SetupRenderMode', 0x80361BB8: 'HSD_StateSetZMode', 0x8033C414: 'GXSetVtxAttrFmt',
    0x8033BF00: 'GXSetVtxDesc', 0x80361AD8: 'HSD_StateSetCullMode', 0x8033D0DC: 'GXBegin',
}
# A stand-in for the native from its second instruction: a frame and a marker.
NATIVE_REST = bytes.fromhex('90010004 9421FFF0 60000000 80010014 38210010 7C0803A6 4E800020')


def gpr(n):
    return getattr(reg, f'UC_PPC_REG_{n}')


def fpr(n):
    return getattr(reg, f'UC_PPC_REG_FPR{n}')


def double_bits(value):
    return struct.unpack('>Q', struct.pack('>d', value))[0]


def install(cpu, allocation):
    code = GCT.read_bytes()
    first, second = struct.unpack_from('>II', code, 8)
    assert first >> 24 == 0xC2 and 0x80000000 | (first & 0x1FFFFFF) == HOOK
    body = bytearray(code[16:16 + second * 8])
    assert code[16 + second * 8:] == bytes.fromhex('F0000000 00000000'), 'one C2 code'
    end = allocation + len(body) - 4
    struct.pack_into('>I', body, len(body) - 4, 0x48000000 | ((HOOK + 4 - end) & 0x3FFFFFC))
    cpu.mem_write(allocation, bytes(body))
    cpu.mem_write(HOOK, struct.pack('>I', 0x48000000 | ((allocation - HOOK) & 0x3FFFFFC)))
    return len(body)


class Machine:
    def __init__(self, allocation=0x81700000, floors=BATTLEFIELD):
        self.cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.cpu.mem_map(0x80000000, 0x1800000)
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)  # Floating point on.
        for n, value in ((1, 0x817F0000), (2, 0x804DF9E0), (13, R13)):
            self.cpu.reg_write(gpr(n), value)
        self.cpu.mem_write(HOOK, bytes.fromhex('7C0802A6') + NATIVE_REST)
        self.w(COMMON_PTR, COMMON)
        self.w(COMMON + 0x6C, FRICTION_MULT, 'f')
        self.allocation, self.size = allocation, install(self.cpu, allocation)
        self.created, self.players, self.slot_types, self.disabled = OVERLAY_GOBJ, {}, {}, set()
        self.calls, self.fifo, self.native_ran, self.gx, self.stage_id = [], [], None, None, BATTLEFIELD_ID
        self.stage(floors)
        self.offline()
        for address in (*NATIVES, MARKER):  # Any other address the code calls is empty memory, which isn't an instruction.
            self.cpu.hook_add(UC_HOOK_CODE, self.native, begin=address, end=address)
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)

    def w(self, address, value, kind='I'):
        self.cpu.mem_write(address, struct.pack('>' + kind, value))

    def stage(self, floors):
        """Its collision: floor lines (x0, y0, x1, y1, platform), left to right."""
        self.w(COLLDATA_PTR, COLLDATA)
        self.w(COLLLINE_PTR, LINES)
        self.w(COLLVERT_PTR, VERTS)
        self.cpu.mem_write(COLLDATA, struct.pack('>4I', 0, 2 * len(floors), DESCS, len(floors)))
        for i, (x0, y0, x1, y1, platform) in enumerate(floors):
            self.cpu.mem_write(DESCS + 0x10 * i, struct.pack('>8h', 2 * i, 2 * i + 1, -1, -1, -1, -1, 1, platform << 8))
            self.w(LINES + 8 * i, DESCS + 0x10 * i)
            self.cpu.mem_write(VERTS + 0x18 * 2 * i + 8, struct.pack('>2f', x0, y0))
            self.cpu.mem_write(VERTS + 0x18 * (2 * i + 1) + 8, struct.pack('>2f', x1, y1))

    def offline(self):
        self.w(SCENE, 0x02000001)  # VS mode (major 2, minor 1).
        self.w(ONLINE_PTR, 0)

    def online(self, local, buffer=True):
        self.w(SCENE, 0x08000002)  # Slippi's online match: major 8, minor 2.
        self.w(ONLINE_PTR, ONLINE if buffer else 0)
        self.cpu.mem_write(ONLINE, bytes([local]))

    def add_player(self, port, cpu=False):
        """Standing, with test_edgecancel.py's fighter's attributes: L-canceled, its aerials' lag is 7 to 11 frames."""
        gobj, data = FIGHTER_GOBJ + port * 0x100, FIGHTER + port * 0x4000
        self.cpu.mem_write(data, bytes(0x4000))
        self.w(gobj + 0x2C, data)
        for offset, value in ((WALK, 1.6), (FRICTION, .06), (DRIFT_MAX, .9), *((AERIAL_LAGS + 4 * i, 14 + 2 * i) for i in range(5))):
            self.w(data + offset, value, 'f')
        self.players[port], self.slot_types[port] = gobj, int(cpu)
        self.be(port)

    def be(self, port, state=WAIT, x=0., y=0., vx=0., facing=1, air=None):
        data = FIGHTER + port * 0x4000
        air = state not in (WAIT,) if air is None else air
        for offset, value, kind in ((STATE, state, 'I'), (AIR, air, 'I'), (POS, x, 'f'), (POS + 4, y, 'f'), (VEL, vx, 'f'), (FACING, facing, 'f')):
            self.w(data + offset, value, kind)

    def native(self, cpu, address, size, _):
        args = tuple(cpu.reg_read(gpr(n)) for n in range(3, 8))
        if address == MARKER:
            self.native_ran = len(self.calls)
            return
        name = NATIVES[address]
        f1 = struct.unpack('>d', struct.pack('>Q', cpu.reg_read(fpr(1))))[0]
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
        elif name == 'GrColl_CheckIfLineEnabled':
            cpu.reg_write(gpr(3), int(args[0] not in self.disabled))
        elif name == 'Stage_GetExternalID':
            cpu.reg_write(gpr(3), self.stage_id)
        elif name == 'sqrtf':
            cpu.reg_write(fpr(1), double_bits(struct.unpack('>f', struct.pack('>f', math.sqrt(f1)))[0]))
        elif name == 'COBJ_GetCurrent':
            cpu.reg_write(gpr(3), CAMERA)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def write(self, cpu, access, address, size, value, _):
        self.fifo.append((size, value & (0xFFFFFFFF if size == 4 else 0xFF)))

    def named(self, name):
        return [args for called, args in self.calls if called == name]

    def run(self, entry, *args):
        for i, value in enumerate(args):
            self.cpu.reg_write(gpr(3 + i), value)
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(entry, STOP, count=5000000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP

    def start(self):
        """StartMelee's call to the hooked function."""
        self.calls = []
        self.run(HOOK)

    def draw(self, pass_=0):
        """[((x, y), (x, y), color, width)] as drawn, after checking what a callback has to keep."""
        saved = {n: 0x81000000 + n for n in range(14, 32)}
        saved_fpr = {n: double_bits(n + .25) for n in range(14, 32)}
        for n in saved:
            self.cpu.reg_write(gpr(n), saved[n])
            self.cpu.reg_write(fpr(n), saved_fpr[n])
        sp = self.cpu.reg_read(gpr(1))
        self.calls, self.fifo = [], []
        self.run(self.gx, OVERLAY_GOBJ, pass_)
        assert self.cpu.reg_read(gpr(1)) == sp, 'stack restored'
        for n in saved:
            assert (self.cpu.reg_read(gpr(n)), self.cpu.reg_read(fpr(n))) == (saved[n], saved_fpr[n]), f'r{n} and f{n} preserved'
        begins = self.named('GXBegin')
        assert all(args[:2] == (GX_QUADS, 0) and args[2] % (2 * DOT) == 0 for args in begins)
        assert [args[:3] for args in self.named('HSD_StateSetZMode')] == [(0, 7, 0)] * len(begins), 'depth testing off'
        assert [size for size, _ in self.fifo] == [4, 4, 4, 1, 1, 1, 1] * sum(args[2] for args in begins)
        words, out, at = [value for _, value in self.fifo], [], 0
        for _, _, count, *_ in begins:
            batch = []
            for _ in range(count):
                x, y, z = struct.unpack('>3f', struct.pack('>3I', *words[at:at + 3]))
                assert z == 0
                batch.append((x, y, tuple(words[at + 3:at + 7])))
                at += 7
            out.append(read_dots(batch))
        return out


def started(allocation=0x81700000, **kwargs):
    m = Machine(allocation, **kwargs)
    m.start()
    return m


def read_dots(batch):
    """The dots of one edge's batch, nearest it first: [(x, y, radius, color)]. Their black outlines are drawn first."""
    out, half = [], len(batch) // 2
    for at in range(0, half, DOT):
        (x, y, radius, color), (*under, outline, black) = (circle(batch[start:start + DOT]) for start in (half + at, at))
        assert black == (0, 0, 0, 255) and abs(outline - radius - .25) < 3e-3 and max(abs(under[0] - x), abs(under[1] - y)) < 1e-3
        out.append((x, y, radius, color))
    return out


def circle(vertices):
    """A dot's middle, radius and color, from its five quads: twelve corners, all as far out."""
    corners = {(round(x, 4), round(y, 4)) for x, y, _ in vertices}
    assert len(corners) == 12 and len({color for *_, color in vertices}) == 1, vertices
    x, y = (sum(corner[i] for corner in corners) / 12 for i in (0, 1))
    radii = [math.hypot(a - x, b - y) for a, b in corners]
    assert max(radii) - min(radii) < 1e-3
    area = sum(abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(quad, quad[1:] + quad[:1]))) / 2
               for quad in (vertices[i:i + 4] for i in range(0, DOT, 4)))
    assert abs(area - 3 * radii[0] ** 2) < .01 * area, 'filled in, with nothing drawn twice'
    return x, y, round(radii[0], 3), vertices[0][2]


def covers(dots, edge):
    """How far in from the edge these reach, when each is in the middle of its own part of it, with no gaps."""
    end = 0
    for x, _, radius, _ in dots:
        wide = 2 * (abs(edge - x) - end)
        assert wide > 0 and radius <= max(.4, wide * .451), (dots, end)
        end += wide
    return end


def edges(drawn, near=None, floors=BATTLEFIELD):
    """The edges (x) with dots: with near, only the ones to land on now."""
    ends = [x for floor in floors for x in (floor[0], floor[2])]
    return {min((abs(dots[0][0] - x), x) for x in ends)[1] for dots in drawn if not near or dots[0][3] != DIM}


class HookTests(unittest.TestCase):
    def test_runs_the_native_then_creates_the_overlays_object_behind_the_fighters(self):
        for base in (0x80010000, 0x81700000):
            with self.subTest(base=hex(base)):
                m, rng = Machine(base), random.Random(base)
                for i in range(14, 32):
                    m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                    m.cpu.reg_write(fpr(i), double_bits(i + .5))
                kept = lambda: ([m.cpu.reg_read(gpr(i)) for i in [1, 2, 13] + list(range(14, 32))],  # noqa: E731
                                [m.cpu.reg_read(fpr(i)) for i in range(14, 32)])
                before = kept()
                m.start()
                self.assertEqual(m.native_ran, 0)  # The whole native ran before any call of the code's.
                # GX link 4 at 255: the match camera draws it before the fighters (5).
                self.assertEqual([(n, a[:3]) for n, a in m.calls], [('GObj_Create', (0, 7, 0)), ('GObj_AddGXLink', (OVERLAY_GOBJ, m.gx, 4))])
                self.assertEqual(m.named('GObj_AddGXLink')[0][3], 255)
                self.assertTrue(base <= m.gx < base + m.size)
                self.assertEqual(kept(), before)
                first = m.gx
                m.start()  # The next match gets its own object, with the relocation done once.
                self.assertEqual((m.gx, len(m.named('GObj_Create'))), (first, 1))

    def test_failed_gobj_creation_skips_the_draw_link(self):
        m = Machine()
        m.created = 0
        m.start()
        self.assertEqual((m.named('GObj_AddGXLink'), m.native_ran), ([], 0))

    def test_the_hook_is_no_other_codes(self):
        taken = set()
        for text in (ROOT / 'slippi-gecko-codes').rglob('*.txt'):
            if text.parent != FOLDER:
                taken |= {0x80000000 | (int(line[:8], 16) & 0x1FFFFFF) for line in text.read_text().splitlines()
                          if re.fullmatch(r'C[23][0-9A-F]{6} [0-9A-F]{8}', line)}
        for asm in (ROOT / 'slippi-gecko-codes').rglob('*.asm'):
            match = re.search(r'inserted at ([0-9a-fA-F]{8})', asm.read_text())
            if match:
                taken.add(int(match[1], 16))
        self.assertGreater(len(taken), 30)
        self.assertNotIn(HOOK, taken)

    def test_text_and_gct_hold_the_same_code(self):
        lines = TEXT.read_text().splitlines()
        words = [line for line in lines if re.fullmatch(r'[0-9A-F]{8} [0-9A-F]{8}', line)]
        code = bytes.fromhex(''.join(words).replace(' ', ''))
        self.assertEqual(GCT.read_bytes(), bytes.fromhex('00D0C0DE 00D0C0DE') + code + bytes.fromhex('F0000000 00000000'))
        self.assertRegex(lines[0], r'^\$Edge Cancel Overlay v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$')


class DrawTests(unittest.TestCase):
    def test_every_edges_reach_and_where_to_land_at_your_speed(self):
        m = started()
        m.add_player(0)
        # Standing: just how far your top drift speed slides, at every edge, for a neutral air's 7 frames.
        drawn, drift = m.draw(), sum(.9 - .06 * i for i in range(1, 6)) - .1
        self.assertEqual((len(drawn), {dot[2:] for dots in drawn for dot in dots}, edges(drawn)), (8, {(.4, DIM)}, EDGES))
        for dots in drawn:
            self.assertAlmostEqual(covers(dots, min(EDGES, key=lambda x: abs(x - dots[0][0]))), drift, 2)
        # Going right, dots to land on at the edges that way: the nearest saves the most frames.
        m.be(0, NAIR, 0, 35, 1.55, facing=-1)
        drawn = m.draw()
        self.assertEqual(edges(drawn, near=True), {68.4, -20, 57.6, 18.8})
        platform = [dot for dots in drawn for dot in dots if dot[0] > 45 and round(dot[1], 1) == 27.2 and dot[3] != DIM]
        self.assertEqual([color for *_, color in platform], [CYAN, GREEN, YELLOW, YELLOW, YELLOW])
        self.assertAlmostEqual(covers(platform, 57.6), sum(1.55 - .06 * i for i in range(1, 6)) - .1, 2)

    def same(self, got, want):
        self.assertEqual(len(got), len(want))
        for a, b in zip(got, want):
            self.assertAlmostEqual(a, b, 2)

    def test_the_dots_are_for_each_ports_last_aerial_or_air_dodge(self):
        m = started()
        far = lambda: [covers(near, 57.6) for dots in m.draw()  # noqa: E731
                       if 45 < dots[0][0] < 57.6 and (near := [dot for dot in dots if dot[3] != DIM])]
        slide = lambda lag: sum(1.55 - .06 * i for i in range(1, lag - 1)) - .1  # noqa: E731
        m.add_player(0)
        m.be(0, FALL, 0, 35, 1.55)
        self.same(far(), [slide(7)])  # A neutral air until you do one.
        for state, lag in ((DAIR, 11), (AIRDODGE, 10), (NAIR + 1, 8)):
            m.be(0, state, 0, 35, 1.55)
            self.same(far(), [slide(lag)])
            m.be(0, FALL, 0, 35, 1.55)
            self.same(far(), [slide(lag)])
        m.be(0, DAIR, 0, 35, 1.55)
        m.add_player(1)
        m.be(1, FALL, 0, 35, 1.55)
        self.same(far(), [slide(11), slide(7)])  # The other port has its own.
        m.be(0, FALL, 0, 35, 1.55)
        m.start()  # Another match starts over.
        self.same(far(), 2 * [slide(7)])

    def test_only_on_pass_0_of_the_legal_stages(self):
        m = started()
        m.add_player(0)
        for pass_ in (1, 2):
            self.assertEqual((m.draw(pass_), m.calls), ([], []))
        for stage in range(34):
            m.stage_id = stage
            self.assertEqual(bool(m.draw()), stage in LEGAL, stage)

    def test_hidden_while_dead_respawning_or_in_knockback(self):
        m = started()
        m.add_player(0)
        for state in (0, 12, 13, 38, 75, 90, 199):  # Dead to RebirthWait, DamageFall, the DamageHi to DamageFlyRoll and Passive.
            m.be(0, state)
            self.assertEqual(m.draw(), [], state)
        m.be(0, WAIT)
        self.assertEqual(len(m.draw()), 8)

    def test_the_stages_floors_as_they_are(self):
        m = started()
        m.add_player(0)
        floors = (-60, 0, 60, 0, 0), (-50, 20, -20, 20, 1), (20, 4, 50, 4, 1), (-6, 40, 6, 40, 1)
        m.stage([*floors])
        self.assertEqual(edges(m.draw(), floors=floors), {-60, 60, -50, -20})  # Not one sunk into the stage, nor one as narrow as Randall.
        m.stage(BATTLEFIELD)
        m.disabled = {3}
        self.assertEqual(edges(m.draw()), EDGES - {-18.8, 18.8})  # Pokemon Stadium's other layouts.
        m.w(COLLDATA_PTR, 0)
        self.assertEqual(m.draw(), [])

    def test_only_your_fighters(self):
        m = started()
        self.assertEqual(m.draw(), [])
        m.add_player(0, cpu=True)
        self.assertEqual(m.draw(), [])
        for port in (3, 1):  # Offline, every human gets them.
            m.add_player(port)
        self.assertEqual(len(m.draw()), 16)
        m.be(3, NAIR, 0, 35, 1., facing=-1)
        both = m.draw()
        m.online(local=1)  # Online, only the local player's, whoever else is human.
        self.assertEqual({dot[3] for dots in m.draw() for dot in dots}, {DIM})
        self.assertEqual(m.named('PlayerBlock_LoadSlotType'), [])
        m.online(local=3)
        self.assertEqual(m.draw(), both[8:])
        m.online(local=3, buffer=False)  # Without Slippi's buffer, the slot types decide.
        self.assertEqual(m.draw(), both)


@unittest.skipUnless(ISO.exists(), 'melee.iso is not at the repo root')
class MatchTests(unittest.TestCase):
    def test_it_draws_the_dots_edge_cancel_trainings_free_play_does(self):
        import test_edgecancel as training
        training.build()
        checked = 0
        for name, stage, floors in (('Battlefield', BATTLEFIELD_ID, training.BATTLEFIELD), ("Yoshi's Story", YOSHIS_ID, training.YOSHIS)):
            event, m = training.Event(floors=floors), started(floors=floors)
            m.stage_id = stage
            common = event.read(R13 - 0x514C, 'I')[0]
            m.w(COMMON + 0x6C, event.read(common + 0x6C, 'f')[0], 'f')
            m.add_player(0)
            for state in (WAIT, JUMP, *range(NAIR, DAIR + 1), FALL, AIRDODGE, FALL):
                for vx, facing in ((0., 1), (.4, 1), (-.9, 1), (2.1, -1), (-1.7, -1)):
                    with self.subTest(stage=name, state=state, vx=vx, facing=facing):
                        event.be(state, 5, 35, vx, air=state != WAIT, facing=facing)
                        m.be(0, state, 5, 35, vx, facing)
                        want, got = event.dots(), m.draw()
                        self.assertEqual([len(dots) for dots in got], [len(dots) for dots in want])
                        for dot, other in zip(sum(got, []), sum(want, [])):
                            self.assertEqual(dot[3], other[3])
                            for value, wanted in zip(dot[:3], other[:3]):
                                self.assertAlmostEqual(value, wanted, 2)
                        checked += len(got)
        self.assertGreater(checked, 400)


@unittest.skipUnless(ISO.exists(), 'melee.iso is not at the repo root')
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
        self.assertEqual((self.word(HOOK), self.word(HOOK + 4)), (0x7C0802A6, 0x3C808043))  # mflr r0, and where the stub goes on from.
        callers = []
        for offset, start, size in self.sections[:7]:  # Text sections.
            for i, w in enumerate(struct.unpack_from(f'>{size // 4}I', self.dol, offset)):
                if w >> 26 == 18 and w & 3 == 1:
                    target = (start + 4 * i + ((w & 0x3FFFFFC) - (0x4000000 if w & 0x2000000 else 0))) & 0xFFFFFFFF
                    if target == HOOK:
                        callers.append(start + 4 * i)
        self.assertEqual(callers, [CALLER])
        # StartMelee doesn't use its return value: the next instruction is a call to a function that sets its own r3.
        self.assertEqual((self.word(CALLER + 4) >> 26, self.word(0x8000FCE0)), (18, 0x3C600001))

    def test_natives_are_the_maps(self):
        link = {}
        for line in (ROOT / 'MexTK/melee.link').read_text().splitlines():
            address, _, name = line.partition(':')
            link[name.strip()] = int(address, 16)
        for name, address in (('sqrtf', 0x8000D5BC), ('GrColl_CheckIfLineEnabled', 0x80054ED8), ('Stage_GetExternalID', 0x80225194),
                              ('Fighter_GetGObj', 0x80034110), ('Fighter_GetSlotType', 0x8003241C)):
            self.assertEqual(link[name], address)


if __name__ == '__main__':
    unittest.main()
