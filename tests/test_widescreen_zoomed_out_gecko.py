"""Run the Widescreen 16:9 Zoomed Out Gecko codes over the game's own camera code.

python tests/test_widescreen_zoomed_out_gecko.py -v
Requires Unicorn (the existing build/test-deps install is supported) and
build/Start.dol, NTSC 1.02's executable. It checks what the camera and the
game's logic get, not the picture.
"""
import importlib.util
import math
from pathlib import Path
import os
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/test-deps'))
from unicorn import Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_WRITE
from unicorn import ppc_const as reg

_spec = importlib.util.spec_from_file_location('build_code', ROOT / 'scripts/build_widescreen_zoomed_out_gecko.py')
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)

DOL = ROOT / 'build/Start.dol'
INI = Path(os.environ.get('APPDATA', '')) / 'Slippi Launcher/netplay/Sys/GameSettings/GALE01r2.ini'
R2, R13, STACK, STOP = 0x804DF9E0, 0x804DB6A0, 0x817F0000, 0x80004000
CAMERA, STAGE = 0x80452C68, 0x8049E6C8
GOBJ, COBJ, COBJ2, DESC = 0x81600000, 0x81601000, 0x81602000, 0x81603000
UPDATE, RANGE, PERSPECTIVE, LOAD_DESC = 0x8002A4AC, 0x800307D0, 0x80342BEC, 0x8036A4A4
INIT_TRIG = 0x80326578  # The static constructor that fills the constants sin, cos and tan use.
SET_EYE, SET_INTEREST, GET_EYE, GET_INTEREST, GET_VECTOR = (
    0x803687F0, 0x80368718, 0x80368784, 0x803686AC, 0x8036885C)
VANILLA_ASPECT = struct.unpack('>f', bytes.fromhex('3F9BD194'))[0]
WIDE = 320 / 219
STAGES = {'Fountain': 12, 'Stadium': 16, 'Yoshi': 11, 'Dream Land': 29, 'Battlefield': 36, 'FD': 37, 'Onett': 20}
STAGE_FOVS = (10.0, 15.0, 18.0, 20.0, 22.0, 25.0, 30.0, 35.0)  # Every one in the stages' grGroundParam.
EYE, INTEREST = (12.0, 30.0, 260.0), (4.0, 20.0, 0.0)


def gpr(n):
    return getattr(reg, f'UC_PPC_REG_{n}')


def fpr(n):
    return getattr(reg, f'UC_PPC_REG_FPR{n}')


def f32(value):
    return struct.unpack('>f', struct.pack('>f', value))[0]


def parse(lines):
    """[(kind, address, words)] for 04 and C2 codes."""
    words = [int(w, 16) for line in lines if line and line[0] not in '$*' for w in line.split()[:2]]
    codes, at = [], 0
    while at < len(words):
        kind, address = words[at] >> 24, 0x80000000 | (words[at] & 0x1FFFFFF)
        size = 2 * words[at + 1] if kind == 0xC2 else 0
        assert kind in (0x04, 0xC2), f'{words[at]:08X}'
        codes.append((kind, address, words[at + 2:at + 2 + size] if size else [words[at + 1]]))
        at += 2 + size
    return codes


ZOOMED = {percent: parse((build.FOLDER / text).read_text(encoding='utf-8').splitlines())
          for percent, text in build.CODES.items()}
WIDESCREEN = parse(build.SLIPPI_WIDESCREEN)


class Machine:
    dol = DOL.read_bytes() if DOL.exists() else None

    def __init__(self, codes=()):
        self.cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.cpu.mem_map(0x80000000, 0x1800000)
        header = struct.unpack('>54I', self.dol[:216])
        for offset, address, size in zip(header[:18], header[18:36], header[36:54]):
            if size:
                self.cpu.mem_write(address, self.dol[offset:offset + size])
        self.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)  # Floating point on.
        body = 0x81700000
        for kind, address, words in codes:  # Install like the code handler.
            words = list(words)
            if kind == 0xC2:
                end = body + 4 * (len(words) - 1)
                words[-1] = 0x48000000 | ((address + 4 - end) & 0x3FFFFFC)
                self.cpu.mem_write(body, struct.pack(f'>{len(words)}I', *words))
                words, body = [0x48000000 | ((body - address) & 0x3FFFFFC)], end + 4
            self.cpu.mem_write(address, struct.pack('>I', *words))
        self.points, self.writes = {}, []
        self.cpu.mem_write(CAMERA, struct.pack('>I', GOBJ))
        self.cpu.mem_write(GOBJ + 0x28, struct.pack('>I', COBJ))
        self.cpu.mem_write(R13 - 21052, struct.pack('>I', COBJ2))
        self.floats(CAMERA + 0x14, *INTEREST)
        self.floats(CAMERA + 0x2C, *EYE)
        for base in (0x3BC, 0x3D8):  # The two develop cameras: interest, eye, FOV.
            self.floats(CAMERA + base, *INTEREST, *EYE)
        self.set_fov(30.0)
        self.cpu.hook_add(UC_HOOK_CODE, self.native)
        self.call(INIT_TRIG)
        for cobj in (COBJ, COBJ2):
            self.load_aspect(cobj)

    def floats(self, address, *values):
        self.cpu.mem_write(address, struct.pack(f'>{len(values)}f', *values))

    def read(self, address, count=1):
        return struct.unpack(f'>{count}f', self.cpu.mem_read(address, 4 * count))

    def set_fov(self, fov):
        for at in (0x44, 0x7C, 0x3D4, 0x3F0):
            self.floats(CAMERA + at, fov)

    def native(self, cpu, address, size, _):
        """The CObj's eye and interest are WObjs, whose code needs HSD classes: keep them here."""
        out = gpr(4)
        if address in (SET_EYE, SET_INTEREST):
            self.points[cpu.reg_read(gpr(3)), address] = self.read(cpu.reg_read(out), 3)
        elif address in (GET_EYE, GET_INTEREST, GET_VECTOR):
            cobj = cpu.reg_read(gpr(3))
            eye, interest = self.points[cobj, SET_EYE], self.points[cobj, SET_INTEREST]
            value = {GET_EYE: eye, GET_INTEREST: interest}.get(address)
            if value is None:
                length = math.dist(eye, interest)
                value = [(b - a) / length for a, b in zip(eye, interest)]
            self.floats(cpu.reg_read(out), *value)
        else:
            return
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def call(self, address, *args, floats=()):
        saved = {n: 0x81000000 + n for n in range(14, 32)}
        for n, value in {**saved, **{3 + i: a for i, a in enumerate(args)}, 1: STACK, 2: R2, 13: R13}.items():
            self.cpu.reg_write(gpr(n), value)
        for i, value in enumerate(floats):
            self.cpu.reg_write(fpr(1 + i), struct.unpack('>Q', struct.pack('>d', value))[0])
        for n in range(14, 32):
            self.cpu.reg_write(fpr(n), struct.unpack('>Q', struct.pack('>d', n))[0])
        self.cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
        self.cpu.emu_start(address, STOP, count=200000)
        assert self.cpu.reg_read(reg.UC_PPC_REG_PC) == STOP, f'{address:08X} returned'
        assert self.cpu.reg_read(gpr(1)) == STACK, 'stack restored'
        for n, value in saved.items():
            assert self.cpu.reg_read(gpr(n)) == value, f'r{n} restored'
        for n in range(14, 32):
            assert self.cpu.reg_read(fpr(n)) == struct.unpack('>Q', struct.pack('>d', n))[0], f'f{n} restored'

    def load_aspect(self, cobj):
        """HSD's perspective branch of the CObj loader, which Widescreen hooks."""
        self.floats(DESC + 0x30, 30.0, VANILLA_ASPECT)
        self.cpu.reg_write(gpr(30), cobj)
        self.cpu.reg_write(gpr(31), DESC)
        self.cpu.reg_write(gpr(13), R13)
        self.cpu.emu_start(LOAD_DESC, 0x8036A540, count=1000)

    def draw(self, kind=0):
        """The start of the camera's draw: the camera into the CObj. Returns its (FOV, aspect)."""
        self.cpu.mem_write(CAMERA + 4, struct.pack('>I', kind))
        self.call(UPDATE, GOBJ)
        return self.read(COBJ + 0x40, 2)

    def view(self):
        """How much shows at a distance of 1, (across, up), from the game's own projection matrix."""
        fov, aspect = self.read(COBJ + 0x40, 2)
        self.call(PERSPECTIVE, 0x81604000, floats=(fov, aspect, 0.1, 16384.0))
        matrix = self.read(0x81604000, 16)
        return 1 / matrix[0], 1 / matrix[5]

    def visible_range(self, stage):
        """What the stage code gets: the raw (left, middle, right)."""
        self.cpu.mem_write(STAGE + 0x88, struct.pack('>I', stage))
        self.call(RANGE, 0x81605000, 0x81605004, 0x81605008)
        return bytes(self.cpu.mem_read(0x81605000, 12))


class CameraTests:
    """Run on each code, by the classes made below."""
    percent = None

    def test_shows_the_percent_more_than_widescreen_every_way(self):
        zoomed, wide, vanilla = Machine(ZOOMED[self.percent]), Machine(WIDESCREEN), Machine()
        for fov in STAGE_FOVS:
            with self.subTest(fov=fov):
                views = []
                for machine in (zoomed, wide, vanilla):
                    machine.set_fov(fov)
                    machine.draw()
                    views.append(machine.view())
                self.assertAlmostEqual(views[2][1], math.tan(math.radians(fov / 2)), places=6)
                for axis in range(2):
                    gain = views[0][axis] / views[1][axis]
                    zoom = self.percent / 100  # Exact at the default FOV, within an eighth of the zoom at others.
                    self.assertAlmostEqual(gain, 1 + zoom, delta=1e-5 if fov == build.FOV else zoom / 8)
                self.assertAlmostEqual(views[1][1], views[2][1], places=6)
                self.assertAlmostEqual(views[1][0] / views[2][0], WIDE, places=4)
                self.assertAlmostEqual(views[0][0] / views[0][1], 16 / 9, delta=0.002)

    def test_every_camera_type_zooms_and_never_compounds(self):
        machine = Machine(ZOOMED[self.percent])
        expected = f32(30.0 * f32(build.fov_scale(self.percent)))
        for kind in range(9):
            for frame in range(3):
                with self.subTest(kind=kind, frame=frame):
                    self.assertAlmostEqual(machine.draw(kind)[0], expected, places=5)

    def test_only_the_cobjs_change(self):
        """The draw's camera update writes nothing the game's logic keeps: only the CObj and the stack."""
        machine, wide = Machine(ZOOMED[self.percent]), Machine(WIDESCREEN)
        for m in (machine, wide):
            m.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda c, a, address, size, v, m: m.writes.append(address), m)
        for kind in range(9):
            for m in (machine, wide):
                m.writes = []
                before = bytes(m.cpu.mem_read(CAMERA + 8, 0x3F8))
                m.draw(kind)
                self.assertEqual(bytes(m.cpu.mem_read(CAMERA + 8, 0x3F8)), before)
            outside = {a for a in machine.writes if not STACK - 0x1000 <= a < STACK + 0x10}
            self.assertEqual(outside, {a for a in wide.writes if not STACK - 0x1000 <= a < STACK + 0x10})
            self.assertTrue(all(COBJ <= a < COBJ + 0x100 or COBJ2 <= a < COBJ2 + 0x100 for a in outside))
        for eye in (SET_EYE, SET_INTEREST):
            self.assertEqual(machine.points[COBJ, eye], wide.points[COBJ, eye])

    def test_onetts_cars_get_the_vanilla_range_to_the_bit(self):
        zoomed, wide, vanilla = Machine(ZOOMED[self.percent]), Machine(WIDESCREEN), Machine()
        for fov in (22.5, 30.0, 33.3, 38.0):
            for machine in (zoomed, wide, vanilla):
                machine.set_fov(fov)
                machine.draw()
            for name, stage in STAGES.items():
                with self.subTest(name, fov=fov):
                    z, w, v = (m.visible_range(stage) for m in (zoomed, wide, vanilla))
                    if name == 'Onett':
                        self.assertEqual(z, v)
                        self.assertNotEqual(w, v)  # Slippi's own code changes it.
                    else:  # The real, wider view.
                        zl, _, zr = struct.unpack('>3f', z)
                        wl, _, wr = struct.unpack('>3f', w)
                        self.assertGreater(abs(zr - zl), abs(wr - wl))


for _percent in build.CODES:
    globals()[f'Zoom{_percent}Tests'] = unittest.skipUnless(DOL.exists(), 'needs build/Start.dol')(
        type(f'Zoom{_percent}Tests', (CameraTests, unittest.TestCase), {'percent': _percent}))


class CodeTests(unittest.TestCase):
    def test_the_folder_holds_just_these_codes(self):
        self.assertEqual(sorted(p.name for p in build.FOLDER.glob('*.txt')), sorted(build.CODES.values()))

    def test_slippis_code_comes_first_unchanged(self):
        for percent, codes in ZOOMED.items():
            with self.subTest(percent):
                self.assertEqual(codes[:len(WIDESCREEN)], WIDESCREEN)
                self.assertEqual([(kind, address) for kind, address, _ in codes[len(WIDESCREEN):]],
                                 [(0xC2, address) for _, address in build.HOOKS])

    @unittest.skipUnless(INI.exists(), 'Slippi Launcher is not installed')
    def test_it_is_still_slippis_code_and_the_hooks_are_free(self):
        lines = INI.read_text(encoding='utf-8', errors='replace').splitlines()
        starts = [i for i, line in enumerate(lines) if line.startswith('$Optional: Widescreen 16:9 [')]
        self.assertTrue(starts)
        body = []
        for line in lines[starts[-1] + 1:]:
            if line.startswith('$'):
                break
            if re.match(r'[0-9A-Fa-f]{8} [0-9A-Fa-f]{8}', line):
                body.append(line[:17].upper())
        self.assertEqual(body, build.SLIPPI_WIDESCREEN)
        hooked = {line[2:8].upper() for line in lines if re.match(r'(C2|04|06)[0-9A-Fa-f]{6} ', line)}
        for _, hook in build.HOOKS:
            self.assertNotIn(f'{hook & 0xFFFFFF:06X}', hooked)

    def test_no_other_code_here_uses_its_addresses(self):
        mine = {address for codes in ZOOMED.values() for _, address, _ in codes}
        for path in (ROOT / 'slippi-gecko-codes').glob('*/*.txt'):
            if path.parent not in (build.FOLDER, build.RECOVERY, build.CUSTOM):  # One of these at a time.
                for line in path.read_text(encoding='utf-8').splitlines():
                    if re.match(r'(C2|04|06)[0-9A-F]{6} ', line):
                        self.assertNotIn(0x80000000 | (int(line[:8], 16) & 0x1FFFFFF), mine, path.name)


if __name__ == '__main__':
    unittest.main()
