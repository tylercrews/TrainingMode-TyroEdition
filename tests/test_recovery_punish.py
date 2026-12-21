"""Execute the production Recovery Punish Timing (Beta) fuse in a PowerPC emulator.

python tests/test_recovery_punish.py -v
Builds tests/recovery_punish_probe.c, which includes the production src/recovery_punish_game.c (and
src/recovery_punish.h through it), and runs its GX callback with fixture fighters, recording the GX
FIFO writes. The fuse must be the Fox Up-B Fuse Gecko code's, vertex for vertex: both include the
same header, and tests/test_fox_up_b_fuse_gecko.py's expected_fuse models it. The tint is Cue_Draw's,
which tests/test_settings.py covers (RecoveryPunishTintTests). Needs Unicorn in build/test-deps and
build/Start.dol.
"""
from pathlib import Path
import math
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
from unicorn import UC_HOOK_MEM_WRITE
from test_score_storage import NativeMachine
from test_fox_up_b_fuse_gecko import expected_fuse, FTKIND_FOX, FTKIND_FALCO, HOLD, HOLD_AIR, LAUNCH, WAIT

ELF = ROOT / "build/recovery-punish-test.elf"
FIFO, CAMERA_FLAG = 0xCC008000, 0x80031060
(LINKS, LINK, CREATES, LINES_GX_LINK, LINES_GX_PASS, GX_QUADS, FLAG, MAX_VERTICES, OFF_KIND, OFF_STATE,
 OFF_FRAME, OFF_POS) = range(12)
PRESENT, DEAD, ASLEEP, INVISIBLE = 1, 2, 4, 8
AT = (10.0, 20.0, 0.0)


def build():
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/recovery_punish_probe.c", "-o", str(ELF)
    ], cwd=ROOT, check=True)


def bits(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def f32(word):
    return struct.unpack(">f", struct.pack(">I", word))[0]


class Machine(NativeMachine):
    def __init__(self):
        super().__init__()
        elf = ELF.read_bytes()
        offset = struct.unpack_from(">I", elf, 0x20)[0]
        stride, count = struct.unpack_from(">HH", elf, 0x2E)
        sections = [struct.unpack_from(">10I", elf, offset + i * stride) for i in range(count)]
        self.symbols = {}
        for _, kind, flags, address, at, size, link, _, _, entry in sections:
            if flags & 2 and size and kind != 8:
                self.cpu.mem_write(address, elf[at:at + size])
            if kind == 2:
                strings = sections[link]
                names = elf[strings[4]:strings[4] + strings[5]]
                for index in range(0, size, entry):
                    name, value, *_ = struct.unpack_from(">IIIBBH", elf, at + index)
                    self.symbols[names[name:].split(b"\0", 1)[0].decode()] = value
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.fifo = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.camera_flag(0)
        self.fn("TestInit")

    def camera_flag(self, flag):
        """The drawing camera's flag, which 0x80031060 returns: li r3,flag; blr."""
        self.cpu.mem_write(CAMERA_FLAG, struct.pack(">2I", 0x38600000 | flag, 0x4E800020))
        self.cpu.ctl_flush_tb()  # Unicorn would keep running the code it translated before.

    def write(self, uc, access, address, size, value, data):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def fn(self, name, *args):
        return self.call(self.symbols[name], *args, count=20000000)

    def info(self, what):
        return self.fn("TestInfo", what)

    def fighter(self, ply=0, ms=0, kind=FTKIND_FOX, state=HOLD_AIR, frame=0.0, how=PRESENT, at=AT):
        self.fn("TestFighter", ply * 2 + ms, kind, state, how, bits(frame), *(bits(v) for v in at))

    def draw(self, render_pass=None):
        """[(vertex count, shape, size, no_depth, [(x, y, z, rgba)])] of one GX callback."""
        self.fifo = []
        self.fn("TestGX", self.info(LINES_GX_PASS) if render_pass is None else render_pass)
        stream, batches = list(self.fifo), []
        for i in range(self.fn("TestBegins")):
            count, shape, size, no_depth = (self.fn("TestBegin", i, w) for w in range(4))
            vertices = []
            for _ in range(count):
                (s0, x), (s1, y), (s2, z) = stream[:3]
                rgba = tuple(value for _, value in stream[3:7])
                assert (s0, s1, s2) == (4, 4, 4) and all(s == 1 for s, _ in stream[3:7])
                vertices.append((f32(x), f32(y), f32(z), rgba))
                stream = stream[7:]
            batches.append((count, shape, size, no_depth, vertices))
        assert not stream, "every vertex belongs to a GFX_Start"
        return batches


class RecoveryPunishTimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def assertFuse(self, batch, frame, at=AT):
        """One batch of quads with no depth test: the Gecko code's fuse on this frame."""
        count, shape, size, no_depth, vertices = batch
        want = [vertex for quad in expected_fuse(*at, frame) for vertex in quad]
        self.assertEqual((count, shape, no_depth), (len(want), self.m.info(GX_QUADS), 1))
        self.assertLessEqual(count, self.m.info(MAX_VERTICES))
        for got, (x, y, z, color) in zip(vertices, want):
            self.assertEqual(got[3], color)
            for a, b in zip(got[:3], (x, y, z)):
                self.assertAlmostEqual(a, b, places=4)

    def test_the_drawer_is_made_once_a_match_behind_the_fighters(self):
        m = self.m
        self.assertEqual([m.info(w) for w in (CREATES, LINKS, LINK)], [1, 1, m.info(LINES_GX_LINK)])
        self.assertEqual((m.info(LINES_GX_LINK), m.info(LINES_GX_PASS)), (4, 0))  # MATCHGX_4, before the fighters.
        m.fn("TestMatchStart")  # Already made this match.
        self.assertEqual(m.info(CREATES), 1)
        m.fn("TestSceneChange")  # Native cleanup frees it; the next match makes another.
        m.fn("TestMatchStart")
        self.assertEqual([m.info(w) for w in (CREATES, LINKS)], [2, 2])

    def test_it_reads_the_fighter_where_the_game_keeps_it(self):
        # Vanilla's FighterData: the Gecko code reads the same offsets.
        m = self.m
        self.assertEqual([m.info(w) for w in (OFF_KIND, OFF_STATE, OFF_FRAME, OFF_POS)], [4, 0x10, 0x894, 0xB0])
        self.assertEqual(m.info(FLAG), 37)  # TM_FLAG_RECOVERY_PUNISH, the flag field's index.

    def test_every_frame_of_the_charge_draws_the_gecko_codes_fuse(self):
        for state in (HOLD, HOLD_AIR):
            for frame in range(43):
                with self.subTest(state=state, frame=frame):
                    self.m.fighter(state=state, frame=float(frame))
                    batches = self.m.draw()
                    self.assertEqual(len(batches), 1)
                    self.assertFuse(batches[0], frame)
        # The first frame has every window lit: the most it ever draws.
        self.m.fighter(frame=0.0)
        self.assertEqual(self.m.draw()[0][0], self.m.info(MAX_VERTICES))

    def test_it_follows_fox_and_holds_its_last_frame(self):
        m = self.m
        m.fighter(frame=7.0, at=(-60.5, 3.25, 1.0))
        self.assertFuse(m.draw()[0], 7, at=(-60.5, 3.25, 1.0))
        m.fighter(frame=20.5)  # A rate below 1 lands between frames: the frame it's in.
        self.assertFuse(m.draw()[0], 20)
        m.fighter(frame=43.0)  # The animation's end, the frame it launches on.
        self.assertFuse(m.draw()[0], 42)
        for frame in (-1.0, math.nan):
            m.fighter(frame=frame)
            self.assertEqual(m.draw(), [])

    def test_nothing_for_other_states_characters_or_foxes_it_cant_show(self):
        m = self.m
        for kind, state, how in ((FTKIND_FOX, LAUNCH, PRESENT), (FTKIND_FOX, WAIT, PRESENT),
                                 (FTKIND_FALCO, HOLD, PRESENT), (FTKIND_FALCO, HOLD_AIR, PRESENT),
                                 (FTKIND_FOX, HOLD, PRESENT | DEAD), (FTKIND_FOX, HOLD, PRESENT | ASLEEP),
                                 (FTKIND_FOX, HOLD, PRESENT | INVISIBLE), (FTKIND_FOX, HOLD, 0)):
            with self.subTest(kind=kind, state=state, how=how):
                m.fighter(kind=kind, state=state, how=how, frame=25.0)
                self.assertEqual(m.draw(), [])

    def test_it_draws_once_a_frame_only_with_the_setting_on(self):
        m = self.m
        m.fighter(frame=25.0)
        for render_pass in (1, 2):
            self.assertEqual(m.draw(render_pass), [])
        m.camera_flag(1)  # The camera's first call for pass 0.
        self.assertEqual(m.draw(), [])
        m.camera_flag(0)
        self.assertEqual(len(m.draw()), 1)
        m.fn("TestOn", 0)
        self.assertEqual(m.draw(), [])

    def test_every_ports_fox_in_port_order(self):
        m = self.m
        m.fighter(ply=0, frame=3.0, at=(0.0, 0.0, 0.0))
        m.fighter(ply=3, state=HOLD, frame=30.0, at=(50.0, 10.0, 0.0))
        m.fighter(ply=5, kind=FTKIND_FALCO, frame=30.0)
        m.fighter(ply=1, ms=1, frame=10.0)  # A partner's slot: only Nana's, never a Fox.
        batches = m.draw()
        self.assertEqual(len(batches), 2)
        self.assertFuse(batches[0], 3, at=(0.0, 0.0, 0.0))
        self.assertFuse(batches[1], 30, at=(50.0, 10.0, 0.0))


if __name__ == "__main__":
    unittest.main()
