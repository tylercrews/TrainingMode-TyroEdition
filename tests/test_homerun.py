"""Production Home Run Contest Field Play (src/homerun.c), run as PowerPC code
against tests/homerun_probe.c's model of the stage, and the numbers it takes
from the game checked against the contest's stage file and the DOL.

python tests/test_homerun.py -v
"""
from pathlib import Path
import struct
import subprocess
import sys
import unittest
import test_settings as fixtures  # Puts build/test-deps on sys.path first.
from test_lowlaser import load_probe

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import legal_stage_positions as stages

DPAD_LEFT, DPAD_RIGHT, DPAD_DOWN, DPAD_UP = 1, 2, 4, 8
ASID_WAIT = 14
PAUSED, DEAD, HAS_FOLLOWER, FACING = range(4)
START, END = 66670, 34642300  # Thousandths.
CENTER = (START + END) // 2


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w',
        '-ffreestanding', '-fno-builtin', '-msdata=none', '-mcpu=750', '-nostdlib',
        '-Wl,-Ttext=0x101000,-e,TestInit,--unresolved-symbols=ignore-all',
        'tests/homerun_probe.c', '-o', 'build/homerun-probe.elf'], cwd=ROOT, check=True)


class HomeRunFieldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'homerun-probe.elf', 'TestInit')
        self.think()

    def think(self, down=0): self.m.call('TestThink', down)
    def info(self, key):
        value = self.m.call('TestInfo', key)
        return value if value < 0x80000000 else value - 0x100000000

    def assertAt(self, x, facing):
        # Float32 is 4 thousandths apart out at the far end.
        self.assertAlmostEqual(self.info(0), x, delta=5)
        self.assertEqual((self.info(2), self.info(3), self.info(18)), (facing, ASID_WAIT, 3))

    def test_you_start_at_the_flat_part_not_on_the_pillar(self):
        self.assertAt(START, 1)
        self.assertAlmostEqual(self.info(1), 1716, delta=5)

    def test_the_d_pad_moves_you_along_the_field(self):
        self.think(DPAD_RIGHT)
        self.assertAt(END, -1)
        self.think(DPAD_LEFT)
        self.assertAt(START, 1)
        self.think(DPAD_DOWN)
        self.assertAt(CENTER, 1)
        # The center keeps the way you face.
        self.m.call('TestSet', FACING, -1)
        self.think(DPAD_DOWN)
        self.assertAt(CENTER, -1)
        # Up is the game's taunt, and nothing happens while paused.
        self.m.call('TestMove', 5000, 2)
        self.think(DPAD_UP)
        self.assertEqual(self.info(0), 5000000)
        self.m.call('TestSet', PAUSED, 2)
        self.think(DPAD_LEFT)
        self.assertEqual(self.info(0), 5000000)

    def test_going_off_either_end_puts_you_back_at_the_last_spot(self):
        # Off the end: a drop, too far out, or a KO.
        for x, y in ((34660, -31), (34720, 50)):
            self.m.call('TestMove', x, y)
            self.think()
            self.assertAt(START, 1)
        self.think(DPAD_RIGHT)
        self.m.call('TestMove', 34660, -31)
        self.think()
        self.assertAt(END, -1)
        # The wall on the left, past the pillar.
        self.m.call('TestMove', -190, 2)
        self.think()
        self.assertAt(END, -1)
        self.m.call('TestSet', DEAD, 1)
        self.think()
        self.assertAt(END, -1)
        self.assertEqual(self.info(4), 0)

    def test_the_rest_of_the_stage_is_in_bounds(self):
        before = self.info(12)
        for x, y in ((-170, 2), (-100, 2), (0, 40), (30, 2), (17000, 2), (34650, 2), (34655, -5), (17000, 700)):
            self.m.call('TestMove', x, y)
            self.think()
            self.assertEqual(self.info(0), x * 1000)
        self.assertEqual(self.info(12), before)

    def test_the_camera_follows_you_though_the_stage_turns_it_off_each_frame(self):
        self.assertEqual(self.info(15), 5)  # Right after the map GObjs' priority 4.
        for _ in range(3):
            self.think()
            self.assertEqual((self.info(5), self.info(19)), (1, 0))

    def test_a_jump_along_the_field_builds_the_floor_around_the_camera_at_once(self):
        self.assertEqual((self.info(9), self.info(10)), (0, 0))  # At the start it's all there.
        for button, x in ((DPAD_RIGHT, END), (DPAD_DOWN, CENTER), (DPAD_LEFT, START), (DPAD_RIGHT, END)):
            self.think(button)
            first = max(0, int((x / 1000 - 2400) / 160 - 1))
            last = int(1 + (x / 1000 + 2400) / 160)
            self.assertEqual((self.info(6), self.info(7), self.info(8)), (first, last - first + 1, 1))
        self.assertEqual(self.info(11), 0)
        # The same spot again rebuilds nothing.
        made = self.info(9)
        self.think(DPAD_RIGHT)
        self.assertEqual(self.info(9), made)

    def test_nana_comes_along_behind_popo(self):
        self.m.call('TestSet', HAS_FOLLOWER, 1)
        self.think(DPAD_RIGHT)
        self.assertAlmostEqual(self.info(13), END + 6000, delta=5)
        self.assertAlmostEqual(self.info(14), END, delta=5)
        self.think(DPAD_LEFT)
        self.assertAlmostEqual(self.info(13), START - 6000, delta=5)

    def test_retry_and_exit_end_the_match(self):
        self.m.call('TestMenu', 2)
        self.assertEqual((self.info(16), self.info(17)), (1, 0))
        self.m.call('TestMenu', 1)
        self.assertEqual(self.info(16), 2)
        self.assertNotEqual(self.info(17), 0)


class GameDataTests(unittest.TestCase):
    """What src/homerun.c takes from the game."""

    @classmethod
    def setUpClass(cls):
        cls.dol = (ROOT / 'build/Start.dol').read_bytes()

    def word(self, address):
        for i in range(18):
            offset, start, size = (struct.unpack_from('>I', self.dol, at + i * 4)[0] for at in (0, 0x48, 0x90))
            if start <= address < start + size:
                return struct.unpack_from('>I', self.dol, offset + address - start)[0]
        raise AssertionError(hex(address))

    def test_the_stage_file_has_the_flat_part_past_the_pillar(self):
        with open(ROOT / 'melee.iso', 'rb') as iso:
            floors = {line[0]: line[1:5] for line in stages.floors(stages.read_file(iso, 'GrHr.usd'))}
        self.assertEqual(sorted(floors), [0, 1, 2, 3, 4])
        left, y, right, _ = floors[3]
        self.assertAlmostEqual(left, 28.7466, places=3)
        self.assertAlmostEqual(right, 14652.3018, places=3)  # Plus the stage's 20000.
        self.assertAlmostEqual(y, 1.716, places=3)
        self.assertLess(floors[4][2] + 10, START / 1000)     # Clear of the pillar's overhang.
        self.assertAlmostEqual(floors[0][0], -201.6193, places=3)

    def test_the_contest_is_stage_84_and_the_floor_pieces_are_the_first_stage_variable(self):
        self.assertEqual(self.word(0x801B9A8C), 0x38000054)  # li r0, 84: the contest's match prep.
        self.assertEqual(self.word(0x8021D844), 0x807E00C4)  # lwz r3, 0xC4(r30): the pieces.
        self.assertEqual(self.word(0x8021D860), 0xA06300C4)  # lhz r3, 0xC4(r3): a piece's index.
        self.assertEqual(self.word(0x8021D954), 0x900300FC)  # stw r0, 63 * 4(r3): the last of 64.
        self.assertEqual(self.word(0x800307B4), 0x80850014)  # lwz r4, 0x14(r5): the camera's interest.

    def test_the_timer_shows_hours_by_the_bit_the_event_sets(self):
        self.assertEqual(self.word(0x802F3B10), 0x88030001)  # lbz r0, 1(r3)
        self.assertEqual(self.word(0x802F3B14), 0x5400FFFF)  # rlwinm. r0, r0, 31, 31, 31: 0x02.


if __name__ == '__main__':
    unittest.main(verbosity=2)
