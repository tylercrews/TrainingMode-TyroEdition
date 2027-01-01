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
from test_slalom import (CYAN, DASH, GREEN, NEUTRAL, NativeFighter, RED, RUN, TURN, TURNRUN, WAIT, WHITE_RGBA, YELLOW,
                         DASH_IASA, SMASH_TURN, calls, dol_word, find)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import fighter_move_data as moves
import legal_stage_positions as stages
import dash_dance
import threat_ranges
import move_sim as sim
import recovery_sim as rs
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE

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

    def frames(self, moves):
        """The event's camera subject for each (x, facing), as (where it is, left, right)."""
        subject, found = self.m.call('TestSubject'), []
        for x, facing in moves:
            self.m.call('TestSteady', round(x * 1000), facing & 0xFFFFFFFF)
            found.append((struct.unpack('>f', self.m.cpu.mem_read(subject + 0x10, 4))[0],
                          *struct.unpack('>2f', self.m.cpu.mem_read(subject + 0x2C, 8))))
        return found

    def test_the_steady_follow_runs_between_your_camera_update_and_the_cameras(self):
        """All three are priority 18, run in p_link order: the fighters' 8 and the camera's 18 are in the DOL."""
        self.assertEqual((self.info(20), self.info(21)), (17, 18))
        links = {}
        for name, (start, end) in {'fighter': (0x80068E98, 0x80069000), 'camera': (0x80030688, 0x80030730)}.items():
            create, = [at for at in range(start, end, 4) if dol_word(at) >> 26 == 18 and dol_word(at) & 1
                       and (at + (dol_word(at) & 0x03FFFFFC) - (0x04000000 if dol_word(at) & 0x02000000 else 0))
                       & 0xFFFFFFFF == 0x803901F0]  # GObj_Create(class, p_link, priority).
            links[name], = {dol_word(at) & 0xFFFF for at in range(create - 0x30, create, 4) if dol_word(at) >> 16 == 0x3880}
        self.assertEqual(links, {'fighter': 8, 'camera': 18})

    def test_the_camera_stays_put_while_you_dash_dance_and_keeps_up_when_you_run(self):
        """Through the game's own camera code (CameraType_Normal), with this stage's camera numbers."""
        import test_widescreen_zoomed_out_gecko as camera
        with open(ROOT / 'melee.iso', 'rb') as iso:
            data = moves.read_file(iso, 'GrHr.usd')
        roots = moves.archive(data)
        param = 0x20 + roots[1]['grGroundParam']
        real = lambda at: struct.unpack_from('>f', data, param + at)[0]  # noqa: E731
        whole = lambda at: struct.unpack_from('>i', data, param + at)[0]  # noqa: E731
        SUBJECT, FIRST = 0x81610000, 0x804D6468

        def follow(subjects):
            m = camera.Machine()
            m.floats(camera.STAGE, -1e5, 1e5, 5000, -200, 0, 0, 30, whole(0x14), real(0x1C), real(0x18),
                     real(0x20), real(0x24), real(0x28), whole(0xC), whole(0x10))
            m.floats(camera.CAMERA + 0x2BC, 1.0)
            m.cpu.mem_write(FIRST, struct.pack('>I', SUBJECT))
            m.cpu.mem_write(SUBJECT, bytes(0x80))
            for at in 0x14, 0x4C:
                m.floats(camera.CAMERA + at, 1000, 20, 0, 1000, 20, 0, 1000, 20, 150, 1000, 20, 150, 30, 30)
            seen = []
            for x, left, right in subjects:
                m.floats(SUBJECT + 0x10, x, 10, 0)
                m.floats(SUBJECT + 0x40, left, right, 16, -9, 0)
                m.call(0x8002B3D4, 0)
                seen.append(m.read(camera.CAMERA + 0x14)[0])
            return seen

        def swing(seen, period):
            return max(max(part) - min(part) for part in (seen[i:i + period] for i in range(100, 160)))

        x, dance = 1000.0, []
        for t in range(190):  # Fox: 11 frames each way at 2 units, and a turn each.
            facing = 1 if t % 24 < 11 or t % 24 == 23 else -1
            x += 2.0 * facing * (t % 24 not in (11, 23))
            dance.append((x, facing))
        self.m.call('TestMove', 1000, 2)
        self.frames([(1000, 1)])
        raw = follow([(x, -9 if facing > 0 else -22, 22 if facing > 0 else 9) for x, facing in dance])
        self.assertGreater(swing(raw, 24), 40)
        self.assertLess(swing(follow(self.frames(dance)), 24), 3)
        run = [(1000 + 2.2 * t, 1) for t in range(200)]
        self.frames([(5000, 1)]), self.frames([(1000, 1)])
        steady = follow(self.frames(run))
        self.assertLess(max(abs(a - b) for a, (b, _) in zip(steady, run)), 30)  # About 49 shows on each side.
        self.assertAlmostEqual(steady[-1] - steady[-2], 2.2, delta=.05)

    def test_the_camera_frames_as_much_on_both_sides_and_jumps_with_the_d_pad(self):
        for facing in 1, -1:
            (x, left, right), = self.frames([(START / 1000, facing)])
            self.assertEqual((left, right), (-15.5, 15.5))
            self.assertAlmostEqual(x, START / 1000, delta=.01)
        self.think(DPAD_RIGHT)
        (x, *_), = self.frames([(END / 1000, -1)])
        self.assertAlmostEqual(x, END / 1000, delta=.01)

    def test_the_help_is_its_own_menu(self):
        self.assertEqual(self.info(22), 5)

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
        self.m.call('TestMenu', 5)
        self.assertEqual((self.info(16), self.info(17)), (1, 0))
        self.m.call('TestMenu', 4)
        self.assertEqual(self.info(16), 2)
        self.assertNotEqual(self.info(17), 0)

    def string(self, address):
        return bytes(self.m.cpu.mem_read(address, 96)).split(b'\0', 1)[0].decode() if address else None
    def swap(self, key):
        value = self.m.call('TestSwap', key)
        return value if value < 0x80000000 else value - 0x100000000

    def test_the_character_switch_is_the_menus_first_row(self):
        names = [self.string(self.m.call('TestRowName', row)) for row in range(8)]
        self.assertEqual(names, ['Player Character', 'Show Max Dash Dance', 'OSDs', 'Dash Forward Fuse', 'Help',
                                 'Retry', 'Exit', None])

    def test_a_restarts_as_the_character_and_costume_picked(self):
        # Fox is first of all 26, and the row isn't greyed out.
        self.assertEqual((self.swap(6), self.swap(7), self.swap(8)), (0, 0, 26))
        self.assertEqual(self.string(self.m.call('TestSwapText', 2)),
                         'Left/Right: character. X/Y: costume color. A: restart the match.')
        # A with nothing picked buzzes.
        self.m.call('TestSwapPress', 0)
        self.assertEqual((self.swap(4), self.swap(5)), (0, 4))
        self.assertEqual(self.m.call('TestDashInfo', 10), 1)
        self.m.call('TestSwapPick', 1)
        self.m.call('TestSwapPress', 1)
        self.assertEqual(self.string(self.m.call('TestSwapText', 0)), 'Selected: Marth, Red.')
        self.m.call('TestSwapPress', 0)
        marth = 9
        self.assertEqual([self.swap(key) for key in range(6)], [marth, 1, -1, 0, 1, 1])
        # The observer points into this .dat, which the restart reloads.
        self.assertEqual(self.m.call('TestDashInfo', 10), 0)

    def test_show_max_dash_dance_stays_on_through_a_switch_only(self):
        for on in (1, 0):
            self.setUp()
            self.m.call('TestShow', on)
            self.m.call('TestSwapPick', 1)
            self.m.call('TestSwapPress', 0)
            self.m.call('TestRestarted')
            self.assertEqual(self.m.call('TestShowInfo', 3), on)
            self.m.call('TestRestarted')  # A retry after it starts with it off, as always.
            self.assertEqual(self.m.call('TestShowInfo', 3), 0)


# FTKIND_*, and each one's longest dash as the OSD has it.
FOX, FALCON, SHEIK, MEWTWO, KINDS = 1, 2, 7, 16, 27
FORWARD, BACK = 0, 1  # The OSDs.
OSDS_OFF, OSDS_DASH, OSDS_PIVOT = range(3)  # The OSDs row's values.
RIGHT, LEFT = (1.0, 0.0), (-1.0, 0.0)


class Dasher(NativeFighter):
    """Slalom's model of the game's dash, turn and run, as a character who runs `longest` frames in."""
    def __init__(self, longest, observe):
        super().__init__(observe)
        self.RUN_FROM_DASH = longest


class MaxDashDanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def setUp(self, kind=FOX, saved=1):
        self.m = fixtures.Machine()
        load_probe(self.m, 'homerun-probe.elf', 'TestInit')
        self.m.call('TestDashOSDs', saved, kind)
        self.longest = self.info(12 + kind)
        self.f = Dasher(self.longest, self.observe)
        self.who = 0

    def observe(self, f, phase, next):
        if phase == 2: self.m.call('TestDashTiming', f.state, f.count, int(f.facing) & 0xFFFFFFFF, next, self.who)

    def info(self, key): return self.m.call('TestDashInfo', key)
    def text(self, osd, row):
        return bytes(self.m.cpu.mem_read(self.m.call('TestDashText', osd, row), 24)).split(b'\0', 1)[0].decode()

    def frame(self, stick):
        self.f.animate()
        self.f.read(stick)
        self.f.iasa()

    def dash(self, *lengths, first=RIGHT):
        """Dash dance: hold each way until the dash has gone that many frames, then the other."""
        way = first
        self.frame(way)
        for length in lengths:
            while self.f.state == TURN: self.frame(way)
            self.assertEqual((self.f.state, self.f.count), (DASH, 0))
            for _ in range(length - 1): self.frame(way)
            way = LEFT if way is RIGHT else RIGHT
            self.frame(way)
            self.assertEqual(self.f.state, TURN, f'{length} frames in')
        self.frame(way)
        self.assertEqual(self.f.state, DASH)

    def shown(self):
        self.m.call('TestThink', 0)
        return tuple((self.text(osd, 1), self.info(osd * 3 + 1)) for osd in (FORWARD, BACK))

    def test_the_longest_dash_forward_and_the_shortest_back_are_cyan(self):
        for kind, longest in ((FOX, 11), (FALCON, 15), (SHEIK, 7), (MEWTWO, 18)):
            with self.subTest(kind=kind):
                self.setUp(kind)
                self.assertEqual(self.shown(), (('-', WHITE_RGBA), ('-', WHITE_RGBA)))
                self.dash(longest, 1)
                self.assertEqual(self.shown(), ((f'{longest}f', CYAN), ('1f', CYAN)))
                self.assertEqual([self.text(osd, row) for osd in (FORWARD, BACK) for row in (0, 2)],
                                 ['Dash Forward', f'Max {longest}f', 'Dash Back', ''])

    def test_each_frame_off_is_a_color_and_dash_back_has_the_looser_ones(self):
        back = (CYAN, GREEN, GREEN, YELLOW, YELLOW, YELLOW, RED)
        for off, color in enumerate((CYAN, GREEN, YELLOW, RED, RED, RED, RED)):
            with self.subTest(off=off):
                self.setUp()
                self.dash(11 - off, 1 + off)
                self.assertEqual(self.shown(), ((f'{11 - off}f', color), (f'{1 + off}f', back[off])))

    def test_they_show_only_once_you_dash_forward_again_and_then_every_time(self):
        self.dash(11)
        self.assertEqual(self.shown(), (('-', WHITE_RGBA), ('-', WHITE_RGBA)))
        self.setUp()
        self.dash(10, 2, 11, 1, 9)  # The last dash back is still going: the pair before it shows.
        self.assertEqual(self.shown(), (('11f', CYAN), ('1f', CYAN)))
        self.setUp()
        self.dash(10, 2, 11, 1, 9, 3)
        self.assertEqual(self.shown(), (('9f', YELLOW), ('3f', GREEN)))

    def test_it_goes_either_way(self):
        self.dash(11, 1, first=LEFT)
        self.assertEqual(self.shown(), (('11f', CYAN), ('1f', CYAN)))

    def test_a_short_dash_the_other_way_to_start_isnt_forward(self):
        self.dash(5, 11, first=LEFT)
        self.assertEqual(self.shown(), (('-', WHITE_RGBA), ('-', WHITE_RGBA)))
        self.setUp()
        self.dash(5, 11, 2, first=LEFT)
        self.assertEqual(self.shown(), (('11f', CYAN), ('2f', GREEN)))
        # A dash back that's only too long still shows as one.
        self.setUp()
        self.dash(6, 7)
        self.assertEqual(self.shown(), (('6f', RED), ('7f', RED)))

    def test_letting_go_and_coasting_past_the_longest_is_off_by_as_much(self):
        self.frame(RIGHT)
        for _ in range(9): self.frame(RIGHT)
        for _ in range(2): self.frame(NEUTRAL)  # Its 11th, where it would have run, and 12th.
        self.frame(LEFT)
        self.assertEqual(self.f.state, TURN)
        self.frame(LEFT); self.frame(RIGHT); self.frame(RIGHT)
        self.assertEqual(self.shown(), (('12f', GREEN), ('1f', CYAN)))

    def test_running_starts_over_and_keeps_whats_shown(self):
        self.dash(11, 1)
        before = self.shown()
        for _ in range(12): self.frame(RIGHT)
        self.assertEqual(self.f.state, RUN)
        for _ in range(60): self.frame(NEUTRAL)
        self.assertEqual(self.f.state, WAIT)
        self.dash(9)
        self.assertEqual(self.shown(), before)

    def test_a_restore_drops_the_dash_dance_in_progress(self):
        self.dash(11)
        self.m.call('TestDashClear')
        self.frame(RIGHT); self.frame(RIGHT)
        self.assertEqual(self.f.state, DASH)
        self.assertEqual(self.shown(), (('-', WHITE_RGBA), ('-', WHITE_RGBA)))

    def test_nana_isnt_followed(self):
        self.who = 1
        self.dash(11, 1)
        self.assertEqual(self.shown(), (('-', WHITE_RGBA), ('-', WHITE_RGBA)))

    def test_the_row_is_off_by_default_saved_and_hides_them(self):
        self.setUp(saved=0)
        self.dash(11, 1)
        self.shown()
        self.assertEqual([self.info(key) for key in (6, 7, 8, 9, 11)], [1, 1, 0, 0, 0])
        self.m.call('TestDashChange', 1)
        self.assertEqual(self.shown(), (('-', WHITE_RGBA), ('-', WHITE_RGBA)))  # Nothing from while it was off.
        self.assertEqual([self.info(key) for key in (6, 7, 8, 9)], [0, 0, 1, 2])  # Both flags, one On.
        self.setUp(saved=1)
        self.assertEqual(self.info(11), 1)
        self.m.call('TestSet', PAUSED, 2)
        self.m.call('TestThink', 0)
        self.assertEqual([self.info(key) for key in (6, 7)], [1, 1])

    def test_the_row_is_off_or_one_of_the_two_sets_saved_as_a_flag_each(self):
        self.setUp(saved=0)
        self.assertEqual([self.info(key) for key in (11, 41)], [OSDS_OFF, 3])
        names = [bytes(self.m.cpu.mem_read(self.m.call('TestOSDsValue', i), 24)).split(b'\0', 1)[0] for i in range(3)]
        self.assertEqual(names, [b'Off', b'Max Dash Dance', b'Pivot Fsmash'])
        for value, flags in ((OSDS_DASH, (1, 0)), (OSDS_PIVOT, (0, 1)), (OSDS_OFF, (0, 0))):
            self.m.call('TestDashChange', value)
            self.assertEqual((self.info(8), self.info(40)), flags)
        for saved, value in ((0, OSDS_OFF), (1, OSDS_DASH), (2, OSDS_PIVOT), (3, OSDS_DASH)):  # Both: the first wins.
            with self.subTest(saved=saved):
                self.setUp(saved=saved)
                self.m.call('TestThink', 0)
                self.assertEqual([self.info(key) for key in (6, 7, 11)], [int(not value)] * 2 + [value])

    def test_a_dash_dance_leaves_the_pivot_osds_alone(self):
        self.setUp(saved=2)
        self.dash(11, 1)
        self.assertEqual(self.shown(), (('-', WHITE_RGBA), ('-', WHITE_RGBA)))
        self.assertEqual([self.text(osd, 0) for osd in (0, 1)], ['Fsmash Timing', 'Stick Back'])

    def test_retry_and_exit_let_go_of_the_observer(self):
        for row in (4, 5):
            self.setUp()
            self.assertEqual(self.info(10), 1)
            self.m.call('TestMenu', row)
            self.assertEqual(self.info(10), 0)

    def test_each_characters_longest_dash_is_the_frame_before_its_script_lets_it_run(self):
        # The animation's frame F is the dash's count F - 1: Fighter_ChangeMotionState runs frame 0
        # and ftCo_Dash_Enter runs frame 1 before the count's first.
        popo, nana = 10, 11
        with open(ROOT / 'melee.iso', 'rb') as iso:
            common = moves.archive(moves.read_file(iso, 'PlCo.dat'))
            for kind in range(KINDS):
                prefix = threat_ranges.jt.CAST[popo if kind == nana else kind]
                fighter = threat_ranges.Fighter(iso, prefix, kind, common)
                run = fighter.cmd_var0_frame('Dash')
                with self.subTest(prefix=prefix):
                    self.assertLess(run, fighter.frames('Dash'))
                    self.assertEqual(self.info(12 + kind), run - 1)

    def test_a_dash_checks_for_a_dashback_before_it_runs(self):
        # ftCo_Dash_IASA: the smash turn comes before command variable 0 (lwz r0,0x2200(r31)) and
        # the run (fn_800CA5F0), so its last frame before a run can still dash back.
        start, size = DASH_IASA
        run = next(at for at in range(start, start + size, 4) if dol_word(at) >> 26 == 18 and dol_word(at) & 1
                   and (at + (dol_word(at) & 0x03FFFFFC) - (0x04000000 if dol_word(at) & 0x02000000 else 0)) == 0x800CA5F0)
        self.assertIn(SMASH_TURN, calls(DASH_IASA, run))
        self.assertTrue(any(dol_word(at) & 0xFFE0FFFF == 0x80002200 for at in range(run - 0x20, run, 4)))


MARTH, LUIGI, NESS, PEACH, NANA, GAW = 18, 17, 8, 9, 11, 24
FSMASH, BATSWING1, BATSWING4, BATSWINGDASH, DASH_ATTACK, FTILT, JAB = 60, 124, 126, 127, 50, 53, 44  # ASID_*
A, C, C_FORWARD = 'A', 'C-stick', 'C-stick forward'
FULL = 127  # A stick all the way over, as a CPU's raw input.


class Pivoter(dash_dance.Runner):
    """A character on the ground in the game's own code, with TM's observer called where TM's hooks are. Phase 0 is at procInput's load of the IASA (Generic Per Frame.asm) and phase 2 at each
    state change (ShiftStates.asm), before the state is the new one."""
    observe = staticmethod(lambda fighter, phase, next: None)
    IASA_LOAD = 0x8006B7F4

    def __init__(self, kind):
        super().__init__(kind)
        self.uc.hook_add(UC_HOOK_CODE, lambda *_: self.observe(self, 0, 0), begin=self.IASA_LOAD, end=self.IASA_LOAD)

    def enter(self, state, change, start, speed):
        self.observe(self, 2, state)
        super().enter(state, change, start, speed)


class PivotFsmashTests(unittest.TestCase):
    """The Pivot Fsmash OSDs, in the game's own code. Frame 0 is the first with the stick all the way back."""
    fighters = {}

    @classmethod
    def setUpClass(cls): build()

    info, text = MaxDashDanceTests.info, MaxDashDanceTests.text

    def setUp(self, kind=MARTH):
        self.m = fixtures.Machine()
        load_probe(self.m, 'homerun-probe.elf', 'TestInit')
        self.at, common = self.m.call('TestFighter'), self.m.call('TestCommon')
        self.f = self.fighters.get(kind) or self.fighters.setdefault(kind, Pivoter(kind))
        self.m.cpu.mem_write(common, bytes(self.f.uc.mem_read(sim.COMMON, 0x100)))
        self.m.call('TestDashOSDs', 2, kind)
        self.entered, self.states = [], {}
        self.swap = {}  # States to report as others, for what this can't do.
        self.f.observe = lambda *_: None
        self.f.stand(1.)
        self.f.count = 0
        self.f.observe = self.observe

    def observe(self, f, phase, next):
        for start, end in ((0x10, 0x14), (0x2C, 0x30), (0x620, 0x690)):  # The state, facing and inputs.
            self.m.cpu.mem_write(self.at + start, bytes(f.uc.mem_read(sim.FIGHTER + start, end - start)))
        self.m.cpu.mem_write(self.at + 0x10, struct.pack('>I', self.swap.get(f.state, f.state)))
        self.m.cpu.mem_write(self.at + 0x23F8, struct.pack('>h', f.count))
        if phase == 2: self.entered.append(next)
        self.m.call('TestTiming', phase, self.swap.get(next, next))

    def go(self, sticks, presses=None, dash=10, frames=16, held=None):
        """Dash right for `dash` frames, then the stick by frame (as a part of all the way right) from `sticks`, its
        last one held, or let go after `held` frames. `presses` are the attacks, {frame: A, C or C_FORWARD}."""
        first, presses = min(sticks), presses or {}
        for n in range(first - dash, frames):
            x = 1 if n < first else sticks[max(at for at in sticks if at <= n)]
            if held is not None and n >= held: x = 0
            press = presses.get(n)
            self.f.frame_of(round(x * FULL), sim.A if press == A else 0,
                            {C: -FULL, C_FORWARD: FULL}.get(press, 0))
        return self.shown()

    def flick(self, press, how=C, held=None, **more): return self.go({0: -1}, {press: how}, held=held, **more)

    def shown(self):
        self.m.call('TestThink', 0)
        return tuple((self.text(osd, 1), self.info(osd * 3 + 1), self.text(osd, 2)) for osd in (0, 1))

    def assertTiming(self, shown, value, color, note=''): self.assertEqual(shown[0], (value, color, note))
    def assertStick(self, shown, value, color, note=''): self.assertEqual(shown[1], (value, color, note))

    NOTHING = (('-', WHITE_RGBA, ''), ('-', WHITE_RGBA, ''))

    def test_the_c_stick_on_the_pivot_frame_is_perfect_for_everyone(self):
        for kind in (k for k in range(KINDS) if k != NANA):
            with self.subTest(kind=kind):
                self.setUp(kind)
                self.assertTiming(self.flick(1, dash=self.info(12 + kind)), 'Perfect', CYAN)
                self.assertEqual(self.entered[:2], [DASH, TURN])
                self.assertEqual(self.entered[2], {NESS: 341, PEACH: 350, GAW: 346}.get(kind, FSMASH))
                self.assertEqual(len(self.entered), 3)

    def test_the_stick_held_back_makes_it_the_only_frame(self):
        for press in range(-5, 13):  # Any earlier is in the dash's first frames, below.
            with self.subTest(press=press):
                self.setUp()
                timing, stick = self.flick(press)
                came_out = FSMASH in self.entered
                self.assertEqual(came_out, press == 1)
                off = press - 1
                self.assertEqual(timing, ('Perfect', CYAN, '') if not off else
                                 (f'{abs(off)}f {"Late" if off > 0 else "Early"}', RED, 'Dashed Back'))
                self.assertEqual(stick, ('16f', WHITE_RGBA, '1f Window'))

    def test_an_empty_pivot_still_fsmashes_late(self):
        for press, value, color in ((1, 'Perfect', CYAN), (2, '1f Late', GREEN), (3, '2f Late', YELLOW), (4, '3f Late', YELLOW),
                                    (10, '9f Late', YELLOW), (14, '13f Late', YELLOW)):  # The last is from standing.
            with self.subTest(press=press):
                self.setUp()
                shown = self.flick(press, held=1, frames=20)
                self.assertIn(FSMASH, self.entered)
                self.assertNotIn(DASH, self.entered[1:])
                self.assertTiming(shown, value, color)
                self.assertStick(shown, '1f', CYAN, 'Empty Pivot')
        for press in (0, -1):  # Too early is too early.
            self.setUp()
            shown = self.flick(press, held=1)
            self.assertNotIn(FSMASH, self.entered)
            self.assertTiming(shown, f'{1 - press}f Early', RED)
            self.assertStick(shown, '1f', CYAN, 'Empty Pivot')

    def test_a_is_an_fsmash_on_the_pivot_frame_and_other_attacks_around_it(self):
        for press, state, value, color in ((1, FSMASH, 'Perfect', CYAN), (0, DASH_ATTACK, '1f Early', RED), (-2, DASH_ATTACK, '3f Early', RED),
                                           (2, DASH_ATTACK, '1f Late', RED), (5, DASH_ATTACK, '4f Late', RED)):
            with self.subTest(press=press):
                self.setUp()
                shown = self.flick(press, A)
                self.assertEqual(self.entered[-1], state)
                self.assertTiming(shown, value, color, 'Dash Attack' if state == DASH_ATTACK else '')
                self.assertStick(shown, '16f', WHITE_RGBA, '1f Window')

    def test_a_with_the_stick_let_go_is_a_jab(self):
        shown = self.flick(1, A, held=1)
        self.assertEqual(self.entered[-1], JAB)
        self.assertTiming(shown, 'Jab', RED, 'Stick Let Go')
        self.assertStick(shown, '1f', RED, 'Too Short for A')
        self.setUp()
        self.assertTiming(self.flick(3, A, held=1), '2f Late', RED, 'Jab')

    def test_a_after_a_two_frame_flick_is_an_ftilt_but_the_c_stick_still_works(self):
        for how, state, timing in ((A, FTILT, ('Ftilt', RED, 'Flick Too Slow')), (C, FSMASH, ('Perfect', CYAN, ''))):
            with self.subTest(how=how):
                self.setUp()
                shown = self.go({-1: -.5, 0: -1}, {1: how})
                self.assertEqual(self.entered[-1], state)
                self.assertEqual(shown[0], timing)
        self.setUp()  # Through the middle on the way isn't a tilt yet.
        self.assertTiming(self.go({-1: 0, 0: -1}, {1: A}), 'Perfect', CYAN)

    def test_a_flick_too_slow_to_turn_you_says_so(self):
        for how in (A, C):
            with self.subTest(how=how):
                self.setUp()
                shown = self.go({-2: -.3, -1: -.5, 0: -1}, {1: how})
                self.assertNotEqual(self.entered[1], TURN)  # Once the dash ends, it's a slow turn from standing.
                self.assertTiming(shown, 'No Pivot', RED, 'Flick Too Slow')
                self.assertStick(shown, '-', WHITE_RGBA)

    def test_the_first_4_frames_of_a_dash_cant_pivot(self):
        # The C-stick is an fsmash with no turn there, which looks right.
        shown = self.flick(1, dash=2)
        self.assertEqual(self.entered, [DASH, FSMASH])
        self.assertTiming(shown, 'No Pivot', RED, 'Dash Too Short')
        self.setUp()  # With no flick, it isn't a try.
        self.assertEqual(self.go({0: 1}, {1: C}, dash=1), self.NOTHING)
        self.assertEqual(self.entered, [DASH, FSMASH])
        self.setUp()  # Its 4th count can turn, and a flick is good for 2 frames.
        self.assertTiming(self.flick(1, dash=4), 'Perfect', CYAN)
        self.setUp()
        self.assertTiming(self.flick(2, dash=3), 'Perfect', CYAN)

    def test_a_flick_out_of_a_run_says_so(self):
        for press in (-1, 0, 1, 3):
            with self.subTest(press=press):
                self.setUp()
                shown = self.flick(press, dash=30)
                self.assertIn(RUN, self.entered)
                self.assertNotIn(TURN, self.entered)
                self.assertTiming(shown, 'No Pivot', RED, 'Already Running')

    def test_the_c_stick_the_way_you_were_going_is_on_time_and_faces_that_way(self):
        shown = self.flick(1, C_FORWARD)
        self.assertGreater(self.f.get(0x2C), 0)
        self.assertTiming(shown, 'Perfect', CYAN, 'Faced Forward')

    def test_a_dash_dance_without_an_fsmash_keeps_whats_shown(self):
        self.assertEqual(self.go({0: -1, 8: 1, 16: -1}, frames=24), self.NOTHING)
        self.assertEqual(self.entered.count(TURN), 3)
        self.setUp()
        shown = self.go({0: -1, 8: 1, 16: -1}, {0: C}, frames=30)
        self.assertTiming(shown, '1f Early', RED, 'Dashed Back')
        self.assertStick(shown, '8f', WHITE_RGBA, '1f Window')

    def test_a_press_in_a_dash_dance_goes_by_the_nearest_flick(self):
        for press, value in ((2, '1f Late'), (4, '3f Late'), (6, '3f Early'), (8, '1f Early')):
            with self.subTest(press=press):
                self.setUp()
                self.assertTiming(self.go({0: -1, 8: 1}, {press: C}), value, RED, 'Dashed Back')

    def test_the_stick_is_counted_until_you_let_go(self):
        for held in (2, 3, 7):
            with self.subTest(held=held):
                self.setUp()
                self.assertStick(self.flick(1, held=held), f'{held}f', WHITE_RGBA, '1f Window')

    def test_the_next_try_replaces_the_last(self):
        self.assertTiming(self.flick(0), '1f Early', RED, 'Dashed Back')
        self.f.stand(1.)
        self.assertTiming(self.flick(1), 'Perfect', CYAN)

    def test_the_bat_counts_as_its_own_swings(self):
        # A swings it as it would the fighter's own attack. The C-stick throws it.
        self.swap = {FSMASH: BATSWING4, JAB: BATSWING1, DASH_ATTACK: BATSWINGDASH}
        self.assertTiming(self.flick(1, A), 'Perfect', CYAN)
        for press, held, timing in ((1, 1, ('Jab', RED, 'Stick Let Go')), (0, None, ('1f Early', RED, 'Dash Attack')),
                                    (-1, None, ('2f Early', RED, 'Dash Attack'))):
            self.setUp()
            self.swap = {FSMASH: BATSWING4, JAB: BATSWING1, DASH_ATTACK: BATSWINGDASH}
            self.assertEqual(self.flick(press, A, held=held)[0], timing)

    def test_a_restore_drops_the_pivot_in_progress(self):
        self.go({0: -1}, frames=1)
        self.m.call('TestDashClear')
        self.f.frame_of(-FULL, 0, -FULL)
        self.assertEqual(self.entered[-1], FSMASH)
        self.assertEqual(self.shown(), self.NOTHING)

    def test_its_hidden_while_paused_and_starts_over_when_picked_again(self):
        self.flick(1)
        self.m.call('TestSet', PAUSED, 2)
        self.m.call('TestThink', 0)
        self.assertEqual([self.info(key) for key in (6, 7)], [1, 1])
        self.m.call('TestSet', PAUSED, 0)
        self.m.call('TestDashChange', OSDS_PIVOT)
        self.assertEqual(self.shown(), self.NOTHING)


class PlayedTests(unittest.TestCase):
    """The event with a fighter the game's own code plays."""
    info, text, shown = MaxDashDanceTests.info, MaxDashDanceTests.text, MaxDashDanceTests.shown

    @classmethod
    def setUpClass(cls): build()

    def setUp(self, kind=FOX, saved=1):
        self.m = fixtures.Machine()
        load_probe(self.m, 'homerun-probe.elf', 'TestInit')
        self.at = self.m.call('TestFighter')
        self.m.call('TestThink', 0)
        self.m.call('TestDashOSDs', saved, kind)
        self.kind = kind

    def show(self, key):
        value = self.m.call('TestShowInfo', key)
        return value - (1 << 32) * (value >> 31)

    def place(self):
        return struct.unpack('>f', self.m.cpu.mem_read(self.at + 0xB0, 4))[0], struct.unpack('>f', self.m.cpu.mem_read(self.at + 0x2C, 4))[0]

    def put(self, f, start):
        """The fighter as the game has it, in the event's."""
        for offset, size in ((0x10, 4), (0x2C, 4), (0x620, 0x70)):
            self.m.cpu.mem_write(self.at + offset, bytes(f.uc.mem_read(sim.FIGHTER + offset, size)))
        self.m.cpu.mem_write(self.at + 0xB0, struct.pack('>f', start + f.get(rs.POS)))
        self.m.cpu.mem_write(self.at + 0x23F8, struct.pack('>h', f.count))

    def play(self, frames, button=None, each=None):
        """The CPU's dash dance from the spot of a D-pad button, with `each` called after every frame. Returns (each state it was in and for how long, how fast it went)."""
        kind = self.kind
        self.m.call('TestShow', 1)
        if button: self.m.call('TestPadThink', button)
        else: self.m.call('TestThink', 0)
        start, facing = self.place()
        f, states, where = Pivoter(kind), [], []
        f.stand(facing)
        f.count = 0

        def observe(f, phase, next):
            self.put(f, start)
            if phase == 2: states.append((f.state, f.count))
            self.m.call('TestTiming', phase, next)
        f.observe = observe
        for _ in range(frames):
            f.begin()
            self.put(f, start)
            self.m.call('TestThink', 0)
            self.assertEqual(self.show(5), 0)  # The stick's all it uses, and only across.
            f.finish(self.show(0))
            if each: self.put(f, start), each()
            where.append(f.get(rs.POS))
        return states, where


class ShowMaxDashDanceTests(PlayedTests):
    """The CPU playing your character."""

    def test_everyone_dashes_to_their_max_and_back_for_1_frame_forever(self):
        for kind in (k for k in range(KINDS) if k != NANA):
            for button, way in (None, 1), (DPAD_RIGHT, -1):
                with self.subTest(kind=kind, way=way):
                    self.setUp(kind)
                    states, where = self.play(420, button)
                    longest = self.info(12 + kind)
                    self.assertEqual(states[0][0], WAIT)
                    self.assertGreaterEqual(states[0][1], 30)  # You see it stand first.
                    one = [(DASH, longest), (TURN, 1), (DASH, 1), (TURN, 1)]
                    self.assertGreater(len(states), 60)
                    self.assertEqual(states[1:], (one * len(states))[:len(states) - 1])
                    self.assertEqual(self.shown(), ((f'{longest}f', CYAN), ('1f', CYAN)))
                    far, frames = dash_dance.dance(dash_dance.Runner(kind), longest, 1)
                    self.assertEqual(frames, longest + 3)
                    self.assertAlmostEqual((where[-1] - where[-1 - 5 * (longest + 3)]) / 5, far * way, delta=.01)

    def test_nothing_covers_ground_faster(self):
        """The longest dash before a run and the shortest back, out of every length, for a few. The script's table has everyone."""
        for kind in FOX, SHEIK, MEWTWO, GAW:
            with self.subTest(kind=kind):
                longest = self.info(12 + kind)
                dances, run = dash_dance.everyone(kind, back=3)
                self.assertEqual(dash_dance.fastest(dances), (longest, 1))
                self.assertEqual(max(forward for forward, _ in dances), longest)  # Any longer and it runs.
                self.assertLess(dances[longest, 1][0] / dances[longest, 1][1], run)

    def test_the_docs_have_everyones_length(self):
        rows = [line.split(' | ') for line in (ROOT / 'docs/HOME-RUN-FIELD.md').read_text(encoding='utf-8').splitlines() if line.endswith('% |')]
        self.assertEqual({row[0][2:]: (row[1], row[2], row[3]) for row in rows},
                         {name: (f'{self.info(12 + kind)}f', '1f', f'{self.info(12 + kind) + 3}f') for kind, name in enumerate(dash_dance.NAMES) if kind != NANA})

    def test_it_starts_over_at_the_end_either_way(self):
        for button, x, facing, past, before in ((DPAD_LEFT, START, 1, END + 1000, END - 1000), (DPAD_RIGHT, END, -1, START - 1000, START + 1000)):
            with self.subTest(facing=facing):
                self.setUp()
                self.m.call('TestShow', 1)
                self.m.call('TestPadThink', button)
                self.assertEqual((round(self.place()[0]), self.place()[1]), (round(x / 1000), facing))
                self.m.call('TestMove', before // 1000, 2), self.m.call('TestThink', 0)
                self.assertEqual(self.place()[0], before // 1000)
                self.m.call('TestMove', past // 1000, 2), self.m.call('TestThink', 0)
                self.assertEqual((round(self.place()[0]), self.place()[1]), (round(x / 1000), facing))
        self.m.call('TestShow', 0)  # Yours can go there.
        self.m.call('TestMove', past // 1000, 2), self.m.call('TestThink', 0)
        self.assertEqual(self.place()[0], past // 1000)

    def test_your_pad_moves_it_and_turning_it_off_gives_you_control_back(self):
        self.assertEqual((self.show(3), self.show(1)), (0, 0))  # Off to start.
        self.m.call('TestMove', 5000, 2), self.m.call('TestShow', 1), self.m.call('TestThink', 0)
        self.assertEqual((round(self.place()[0]), self.show(1), self.show(2)), (round(START / 1000), 1, 15))  # It starts from your spot.
        self.m.call('TestThink', DPAD_RIGHT)  # Those would be the CPU's.
        self.assertEqual(round(self.place()[0]), round(START / 1000))
        self.m.call('TestPadThink', DPAD_DOWN)
        self.assertEqual(round(self.place()[0]), round(CENTER / 1000))
        self.m.call('TestMove', 9000, 2), self.m.call('TestShow', 0), self.m.call('TestThink', 0)
        self.assertEqual((self.place()[0], self.show(1)), (9000, 0))  # Right where it was.
        self.assertEqual(struct.pack('>i', self.show(4)), b'lab\0')  # Its controller's model.


class DashForwardFuseTests(PlayedTests):
    """The fuse under you as you dash forward."""
    COLORS = {0x00E6E6E6: CYAN, 0x7FE663E6: GREEN, 0xE6D800E6: YELLOW, 0xE63232E6: RED}

    def setUp(self, kind=FOX, saved=1):
        super().setUp(kind, saved)
        self.m.cpu.mem_map(0xCC008000, 0x1000)  # The GX pipe.
        self.pipe = []
        self.m.cpu.hook_add(UC_HOOK_MEM_WRITE, lambda uc, access, at, size, value, _: self.pipe.append(value), begin=0xCC008000, end=0xCC008003)
        self.m.call('TestFuseRow', 1)

    def quads(self):
        """What's drawn, as (left, right, color)."""
        self.pipe.clear()
        drawn = self.m.call('TestDrawFuse', self.m.call('TestFusePass'))
        self.assertEqual(len(self.pipe), drawn * 7)
        number = lambda value: struct.unpack('>f', (value & 0xFFFFFFFF).to_bytes(4, 'big'))[0]
        out = []
        for at in range(0, len(self.pipe), 28):
            xs = [number(self.pipe[at + i * 7]) for i in range(4)]
            out.append((min(xs), max(xs), int.from_bytes(bytes(v & 0xFF for v in self.pipe[at + 3:at + 7]), 'big')))
        return out

    def frame(self):
        value = self.m.call('TestFuseFrame')
        return value - (1 << 32) * (value >> 31)

    def dash(self, count, facing=1, state=DASH):
        self.m.cpu.mem_write(self.at + 0x10, struct.pack('>i', state))
        self.m.cpu.mem_write(self.at + 0x2C, struct.pack('>f', facing))
        self.m.cpu.mem_write(self.at + 0x23F8, struct.pack('>h', count))

    def frames(self):
        """Each frame's color, and the frame the spark's on, a half for the middle of one."""
        quads = self.quads()
        parts = quads[len(quads) // 2:-1]
        whole = quads[:len(quads) // 2]
        left, right = whole[0][0] + .6, whole[-1][1] - .6
        colors = []
        for a, b, color in parts:
            colors += [self.COLORS[color]] * round((b - a) / 2)
        return colors, ((quads[-1][0] + quads[-1][1]) / 2 - left) / 2, (right - left) / 2

    def test_every_frames_color_is_the_osds_for_dashing_back_on_it(self):
        for kind in (k for k in range(KINDS) if k != NANA):
            with self.subTest(kind=kind):
                self.setUp(kind)
                length = self.m.call('TestFuseLength', kind)
                self.m.call('TestDashTiming', WAIT, 30, 1, DASH, 0)
                self.dash(0)
                colors, spark, whole = self.frames()
                self.assertEqual((len(colors), round(spark, 3), round(whole, 3)), (length, 0, length))
                self.assertEqual([i + 1 for i, color in enumerate(colors) if color == CYAN], [self.info(12 + kind)])
                for frame in range(1, length + 1):
                    self.m.call('TestDashOSDs', 1, kind)
                    for state, count, facing, next in ((WAIT, 30, 1, DASH), (DASH, frame, 1, TURN), (TURN, 1, -1, DASH), (DASH, 1, -1, TURN), (TURN, 1, 1, DASH)):
                        self.m.call('TestDashTiming', state, count, facing, next, 0)
                    self.m.call('TestThink', 0)
                    self.assertEqual(self.shown()[0], (f'{frame}f', colors[frame - 1]), frame)

    def test_it_ends_on_the_last_frame_that_can_dash_back(self):
        """A dash with the stick let go, flicked back on each frame, in the game's own code."""
        for kind in (k for k in range(KINDS) if k != NANA):
            with self.subTest(kind=kind):
                length, f = self.m.call('TestFuseLength', kind), Pivoter(kind)
                turns = []
                for flick in range(5, length + 3):
                    f.stand(1.)
                    f.count = 0
                    f.frame_of(0), f.frame_of(127)
                    while f.state == DASH and f.count < flick - 1: f.frame_of(0)
                    f.begin()
                    if f.state != DASH: break  # It's standing: a turn from there isn't a dash back.
                    f.finish(-128)
                    if f.state == TURN: turns.append(flick)
                self.assertEqual(turns, list(range(5, length + 1)))

    def test_it_burns_through_each_dash_forward_and_stops_where_you_turned(self):
        for kind in FOX, SHEIK, MEWTWO:
            for button in None, DPAD_RIGHT:
                with self.subTest(kind=kind, button=button):
                    self.setUp(kind, 0)  # Without the OSDs.
                    burnt, longest = [], self.info(12 + kind)
                    self.play(200, button, lambda: burnt.append(self.frame()))
                    start = burnt.index(0)
                    self.assertEqual(set(burnt[:start]), {-1})
                    one = list(range(longest)) + [longest] * 3  # The turn, the dash back and the turn out of it.
                    self.assertEqual(burnt[start:], (one * 50)[:len(burnt) - start])

    def test_a_dash_the_other_way_first_gets_its_own_once_its_too_long_to_be_back(self):
        self.m.call('TestDashTiming', WAIT, 30, 1, DASH, 0)
        self.m.call('TestDashTiming', DASH, 5, 1, TURN, 0)
        self.dash(1, -1, TURN)
        self.assertEqual(self.frame(), 5)
        self.m.call('TestDashTiming', TURN, 1, -1, DASH, 0)
        shown = []
        for count in range(0, 12):
            self.dash(count, -1)
            shown.append(self.frame())
        self.assertEqual(shown, [5] * 7 + [7, 8, 9, 10, 11])

    def test_its_row_saves_and_it_only_draws_as_you_dash(self):
        draw = lambda pass_: self.m.call('TestDrawFuse', pass_)
        mine = self.m.call('TestFusePass')
        self.assertEqual(draw(mine), 0)  # Standing.
        self.m.call('TestDashTiming', WAIT, 30, 1, DASH, 0), self.dash(3)
        self.assertEqual([draw(pass_) > 0 for pass_ in range(3)], [pass_ == mine for pass_ in range(3)])
        self.assertAlmostEqual(self.frames()[1], 2.5, places=3)
        self.m.call('TestCameraFlag', 1)
        self.assertEqual(draw(mine), 0)  # The camera's other time through.
        self.m.call('TestCameraFlag', 0), self.dash(3, 1, RUN), self.m.call('TestDashTiming', DASH, 12, 1, RUN, 0)
        self.assertEqual(draw(mine), 0)
        self.m.call('TestDashTiming', RUN, 12, 1, DASH, 0), self.dash(3)
        self.assertGreater(draw(mine), 0)
        self.m.call('TestFuseRow', 0)
        self.assertEqual((draw(mine), self.m.call('TestFuseValue', 1)), (0, 0))
        self.m.call('TestDashOSDs', 0, FOX)
        self.assertEqual(self.m.call('TestFuseValue', 0), 0)
        self.m.call('TestFuseRow', 1), self.m.call('TestDashOSDs', 0, FOX)
        self.assertEqual((self.m.call('TestFuseValue', 1), self.m.call('TestFuseValue', 0)), (1, 1))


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
