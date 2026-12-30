"""Execute the production Edgeguard knockback, recovery and Recovery Sweetspots logic."""
import importlib.util
import math
from pathlib import Path
import re
import struct
import sys
import unittest
import recovery_sim as sim
import test_settings as fixtures
from test_lowlaser import load_probe
from unicorn import UC_HOOK_MEM_WRITE

ROOT = Path(__file__).resolve().parents[1]
# The up-B guides worked out apart from the C.
_spec = importlib.util.spec_from_file_location('upb_overlay_numbers', ROOT / 'scripts/upb_overlay_numbers.py')
numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(numbers)
sys.path.insert(0, str(ROOT / 'scripts'))
import move_sim  # noqa: E402
import recovery_spots  # noqa: E402
RANDOM, VERY_HIGH, HIGH, LEVEL, LOW, VERY_LOW, CUSTOM, SWEETSPOT = range(8)
HEIGHTS = {VERY_HIGH: (51, 61), HIGH: (23, 33), LEVEL: (-5, 5), LOW: (-33, -23), VERY_LOW: (-61, -51)}
CLOSE, NEAR, MEDIUM, FAR, SHINE = 1, 2, 3, 4, 5
DISTANCES = {CLOSE: (20, 30), NEAR: (40, 50), MEDIUM: (60, 70), FAR: (80, 90)}
KB_HEIGHT, KB_DISTANCE = 7, 25  # TM_EG_KB_HEIGHT, TM_EG_KB_DISTANCE
MAG, ANGLE, DISTANCE, PERCENT = range(4)
LAUNCH_OFF_LEDGE = -2
# Gravity and terminal velocity of every Edgeguard CPU, from the ISO.
CPUS = {
    'Fox': (.23, 2.8), 'Falco': (.17, 3.1), 'Sheik': (.12, 2.13), 'Zelda': (.073, 1.4),
    'Falcon': (.13, 2.9), 'Marth': (.085, 2.2), 'Yoshi': (.093, 1.93), 'Peach': (.08, 1.5),
    'Luigi': (.069, 1.6), 'Dr. Mario': (.095, 1.7), 'Popo': (.1, 1.6), 'Puff': (.064, 1.3),
    'Samus': (.066, 1.4),
}
SPEED, RATE, DECAY = .03, .4, .051
DASH = 3 * 78 / 4 * .96  # Fox's full side-B dash

MISSILE_FLIGHT = 351  # Luigi's Green Missile.
ESCAPE_AIR = 236


build = sim.build


def milli(value):
    return round(value * 1000)


def replay(gravity, terminal, inland, mag, angle):
    """Hitstun frame by frame, like Fighter_procUpdate. (out, height, lowest over the stage)."""
    speed = mag * SPEED
    kb_x, kb_y = speed * math.cos(math.radians(angle)), speed * math.sin(math.radians(angle))
    fall = 0.0
    out, height, lowest = -inland, 0.0, math.inf
    for _ in range(int(RATE * mag)):
        fall = min(fall + gravity, terminal)
        size = math.hypot(kb_x, kb_y)
        if size < DECAY:
            kb_x = kb_y = 0.0
        else:
            kb_x -= DECAY * kb_x / size
            kb_y -= DECAY * kb_y / size
        out += kb_x
        height += kb_y - fall
        if out <= 0:
            lowest = min(lowest, height)
    return out, height, lowest


class KnockbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')

    def info(self, key):
        value = self.m.call('TestLaunchInfo', key)
        return (value if value < 0x80000000 else value - 0x100000000) / 1000

    def launch(self, name, height, distance, inland, rand, ledge_y=0.0, choice=0):
        gravity, terminal = CPUS[name]
        self.m.call('TestCPU', milli(gravity), milli(terminal))
        self.m.call('TestLedgeHeight', milli(ledge_y))
        self.m.call('TestRand', milli(rand), choice)
        self.m.call('TestRows', height, distance)
        self.m.call('TestLaunch', 1, inland)
        return self.info(MAG), self.info(ANGLE), self.info(DISTANCE), self.info(PERCENT)

    def test_every_cpu_ends_hitstun_on_the_chosen_spot_from_either_launch_spot(self):
        for name, (gravity, terminal) in CPUS.items():
            for height, ups in HEIGHTS.items():
                for distance, outs in DISTANCES.items():
                    for inland in (15, 5):
                        for rand in (0, .999):
                            mag, angle, start, percent = self.launch(name, height, distance, inland, rand)
                            spot = (name, height, distance, inland, rand)
                            self.assertIn(start, (inland, LAUNCH_OFF_LEDGE), spot)
                            out, up, lowest = replay(gravity, terminal, start, mag, angle)
                            self.assertAlmostEqual(out, outs[0] + (outs[1] - outs[0]) * rand, delta=2, msg=spot)
                            self.assertAlmostEqual(up, ups[0] + (ups[1] - ups[0]) * rand, delta=2, msg=spot)
                            if start > 0:
                                self.assertGreaterEqual(lowest, 1, spot)
                            self.assertTrue(40 < mag < 230, spot)
                            self.assertTrue(50 <= percent < 80, spot)

    def test_only_a_launch_that_would_touch_the_stage_moves_off_the_ledge(self):
        self.assertEqual(self.launch('Fox', LOW, NEAR, 15, .5)[2], 15)
        self.assertEqual(self.launch('Puff', HIGH, NEAR, 15, .5)[2], 15)
        mag, angle, start, _ = self.launch('Puff', VERY_LOW, NEAR, 15, .5)
        self.assertEqual(start, LAUNCH_OFF_LEDGE)
        self.assertLess(angle, 0)  # Puff falls too little in hitstun to end low any other way.
        self.assertEqual(self.launch('Fox', VERY_LOW, CLOSE, 15, .5)[2], LAUNCH_OFF_LEDGE)

    def test_the_spot_is_relative_to_the_ledge_on_every_stage(self):
        gravity, terminal = CPUS['Fox']
        for ledge_y in (-3.5, 0, .6):
            mag, angle, start, _ = self.launch('Fox', LEVEL, NEAR, 15, .5, ledge_y)
            self.assertAlmostEqual(replay(gravity, terminal, start, mag, angle)[1], ledge_y, delta=1.5)

    def test_random_rows_pick_a_row_each_reset_and_keep_the_other_axis(self):
        gravity, terminal = CPUS['Fox']
        for choice, height in enumerate(HEIGHTS):  # Random Height, fixed Distance.
            mag, angle, start, _ = self.launch('Fox', RANDOM, MEDIUM, 15, .5, choice=choice)
            out, up, _ = replay(gravity, terminal, start, mag, angle)
            self.assertAlmostEqual(out, 65, delta=1.5)
            self.assertAlmostEqual(up, sum(HEIGHTS[height]) / 2, delta=1.5)
        for choice, distance in enumerate(DISTANCES):  # Random Distance, fixed Height.
            mag, angle, start, _ = self.launch('Fox', HIGH, RANDOM, 15, .5, choice=choice)
            out, up, _ = replay(gravity, terminal, start, mag, angle)
            self.assertAlmostEqual(up, 28, delta=1.5)
            self.assertAlmostEqual(out, sum(DISTANCES[distance]) / 2, delta=1.5)

    def test_custom_uses_its_own_ranges_from_the_usual_spot(self):
        for row, value in enumerate((100, 120, 45, 60, 10, 30)):
            self.m.call('TestCustom', row, value)
        self.m.call('TestRand', 500, 7)
        self.m.call('TestRows', CUSTOM, NEAR)
        self.m.call('TestLaunch', 1, 15)
        self.assertEqual((self.info(MAG), self.info(ANGLE), self.info(DISTANCE), self.info(PERCENT)),
                         (110, 52.5, 15, 17))

    def test_saves_from_before_these_rows_keep_their_hit_strength(self):
        for hit_strength, expected in ((0, (LOW, CLOSE)), (1, (LOW, NEAR)), (2, (HIGH, MEDIUM)),
                                       (3, (VERY_LOW, FAR)), (4, (CUSTOM, NEAR))):
            self.m.call('TestPreference', KB_HEIGHT, hit_strength)
            self.m.call('TestPreference', KB_DISTANCE, 0)
            self.m.call('TestLoadKnockback')
            self.assertEqual((self.m.call('TestRow', 0), self.m.call('TestRow', 1)), expected)
            self.assertEqual(self.m.call('TestRow', 2), int(hit_strength == 4))

    def test_every_choice_saves_and_loads_including_random(self):
        for height in range(8):
            for distance in range(6):
                self.m.call('TestRows', height, distance)
                self.m.call('TestChangeHeight', height)
                self.assertEqual(self.m.call('TestReadPreference', KB_HEIGHT), height)
                self.assertEqual(self.m.call('TestReadPreference', KB_DISTANCE), distance + 1)
                self.m.call('TestRows', 0, 0)
                self.m.call('TestLoadKnockback')
                self.assertEqual((self.m.call('TestRow', 0), self.m.call('TestRow', 1)), (height, distance))

    def test_distance_is_greyed_out_only_while_custom(self):
        self.m.call('TestChangeHeight', CUSTOM)
        self.assertEqual(self.m.call('TestRow', 2), 1)
        for height in LEVEL, SWEETSPOT:
            self.m.call('TestChangeHeight', height)
            self.assertEqual(self.m.call('TestRow', 2), 0)
        self.m.call('TestChangeCustom')  # Editing a custom value selects Custom, as Hit Strength did.
        self.assertEqual((self.m.call('TestRow', 0), self.m.call('TestRow', 2)), (CUSTOM, 1))

    def test_height_is_greyed_out_only_while_its_a_shine(self):
        greyed = lambda: (self.m.call('TestRow', 3), self.m.call('TestRow', 2))  # noqa: E731
        self.m.call('TestRows', LOW, NEAR)
        self.m.call('TestChangeDistance', SHINE)
        self.assertEqual(greyed(), (1, 0))
        self.m.call('TestRows', 0, 0)
        self.m.call('TestLoadKnockback')  # And after a restart.
        self.assertEqual((self.m.call('TestRow', 0), self.m.call('TestRow', 1), *greyed()), (LOW, SHINE, 1, 0))
        self.m.call('TestChangeCustom')  # Customize Knockback's still there, and takes over.
        self.assertEqual((self.m.call('TestRow', 0), *greyed()), (CUSTOM, 0, 1))
        self.m.call('TestChangeHeight', LEVEL)
        self.assertEqual(greyed(), (1, 0))
        self.m.call('TestChangeDistance', FAR)
        self.assertEqual(greyed(), (0, 0))

    def test_random_is_never_a_shine(self):
        for height in LEVEL, RANDOM:
            for choice in range(40):  # It'd take the game's knockback code, which isn't here.
                self.assertIn(self.launch('Fox', height, RANDOM, 15, .5, choice=choice)[2], (15, LAUNCH_OFF_LEDGE))

    def test_knockback_trajectorys_row_is_the_global_one(self):
        flag = self.m.call('TestTrajectoryFlag')
        self.assertEqual(self.m.call('TestTrajectoryRow', 0xFFFFFFFF), 0)
        self.m.call('TestFlag', flag, 1)
        self.assertEqual(self.m.call('TestTrajectoryRow', 0xFFFFFFFF), 0b11)
        self.m.call('TestTrajectoryRow', 0)
        self.assertEqual(self.m.call('TestTrajectoryRow', 0xFFFFFFFF), 0)
        self.m.call('TestTrajectoryRow', 1)
        self.assertEqual(self.m.call('TestTrajectoryRow', 0xFFFFFFFF), 0b11)

    def test_menu_defaults_match_a_save_with_no_choice_yet(self):
        header = (ROOT / 'src' / 'edgeguard.h').read_text()
        self.assertIn('.val = KB_HEIGHT_LOW,', header)
        self.assertIn('.val = KB_DISTANCE_NEAR,', header)
        for name in ('Hit Strength', 'HitStrength'):
            self.assertNotIn(name, header)
        table = re.search(r'Values_KnockbackHeight\[\] = \{(.*?)\};', header).group(1)
        self.assertEqual(re.findall(r'"([^"]+)"', table),
                         ['Random', 'Very High', 'High', 'Level', 'Low', 'Very Low', 'Custom', 'Sweetspot'])
        table = re.search(r'Values_KnockbackDistance\[\] = \{(.*?)\};', header).group(1)
        self.assertEqual(re.findall(r'"([^"]+)"', table), ['Random', 'Close', 'Near', 'Medium', 'Far', 'Fox Shine'])


SIDE = 22  # TM_EG_SIDE
SAVED_RANDOM, SAVED_LEFT, SAVED_RIGHT = range(3)  # TM_EG_SIDE_*, the save's order
ROW_LEFT, ROW_RIGHT, ROW_RANDOM = range(3)  # the menu's order
DPAD_LEFT, DPAD_RIGHT, DPAD_DOWN, DPAD_UP = 1, 2, 4, 8


class SideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')

    def test_the_menu_lists_left_right_random_and_defaults_to_random(self):
        header = (ROOT / 'src' / 'edgeguard.h').read_text()
        table = re.search(r'Values_Side\[\] = \{(.*?)\};', header).group(1)
        self.assertEqual(re.findall(r'"([^"]+)"', table), ['Left', 'Right', 'Random'])
        self.assertIn('.val = EG_SIDE_RANDOM,', header)

    def test_saved_sides_keep_their_meaning(self):
        # 0 is a save that never set Side, and still reads as Random.
        for saved, row in ((SAVED_RANDOM, ROW_RANDOM), (SAVED_LEFT, ROW_LEFT), (SAVED_RIGHT, ROW_RIGHT)):
            with self.subTest(saved=saved):
                self.m.call('TestPreference', SIDE, saved)
                self.m.call('TestLoadSettings')
                self.assertEqual(self.m.call('TestSideRow'), row)
                self.m.call('TestPreference', SIDE, 3)
                self.m.call('TestChangeSide', row)
                self.assertEqual(self.m.call('TestReadPreference', SIDE), saved)

    def test_left_and_right_always_use_their_ledge(self):
        for rand in (0, 1):
            self.m.call('TestRand', 0, rand)
            for row, ledge in ((ROW_LEFT, 0), (ROW_RIGHT, 1), (ROW_RANDOM, rand)):
                self.m.call('TestChangeSide', row)
                self.assertEqual(self.m.call('TestChooseSide'), ledge, (row, rand))

    def reset_timer(self):
        value = self.m.call('TestResetTimer')
        return value if value < 0x80000000 else value - 0x100000000

    def test_the_dpad_picks_a_side_saves_it_and_restarts(self):
        self.m.call('TestChangeSide', ROW_RANDOM)
        # The last press picks the side already chosen, which only restarts.
        for button, row, saved in ((DPAD_RIGHT, ROW_RIGHT, SAVED_RIGHT), (DPAD_LEFT, ROW_LEFT, SAVED_LEFT),
                                   (DPAD_LEFT, ROW_LEFT, SAVED_LEFT)):
            self.m.call('TestClearReset')
            self.m.call('TestDPad', button)
            self.assertEqual(self.m.call('TestSideRow'), row)
            self.assertEqual(self.m.call('TestReadPreference', SIDE), saved)
            self.assertEqual(self.reset_timer(), 0)

    def test_up_and_down_leave_the_side_alone(self):
        self.m.call('TestChangeSide', ROW_RANDOM)
        for button in (0, DPAD_DOWN, DPAD_UP):
            self.m.call('TestDPad', button)
            self.assertEqual(self.m.call('TestSideRow'), ROW_RANDOM)
            self.assertEqual(self.reset_timer(), -1)


class ToMainStageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')
        self.m.call('TestRand', 500, 0)

    def signed(self, value):
        return value if value < 0x80000000 else value - 0x100000000

    def think(self, out, h, vy=-2.0, kbx=0.0, kby=0.0):
        return self.m.call('TestStageThink', milli(out), milli(h), milli(vy), milli(kbx), milli(kby))

    def dash_height(self, out, h, kbx=0.0, kby=0.0):
        return self.signed(self.m.call('TestDashHeight', milli(out), milli(h), milli(kbx), milli(kby))) / 1000

    def plan(self, key, out=500, h=0, hmn_grounded=0):
        return self.m.call('TestStagePlan', key, milli(out), milli(h), hmn_grounded) / 1000

    def test_the_plan_targets_right_above_the_ledge(self):
        self.assertEqual((self.plan(0), self.plan(1)), (1, 5))

    def test_it_can_aim_past_a_full_dash_but_only_a_little(self):
        self.assertAlmostEqual(self.plan(2), DASH + 6, delta=.01)

    def test_a_player_at_the_ledge_gets_slashed_when_the_cpu_can_get_there(self):
        self.m.call('TestRand', 999, 0)  # The far end of "near where the CPU is".
        self.assertAlmostEqual(self.plan(2, out=52, h=-20), 60, delta=.05)
        self.assertAlmostEqual(self.plan(2, out=52, h=-20, hmn_grounded=1), DASH - 6, delta=.01)

    def test_a_player_at_the_ledge_never_costs_the_cpu_the_main_stage(self):
        self.assertAlmostEqual(self.plan(2, hmn_grounded=1), DASH + 6, delta=.01)

    def test_side_b_right_above_the_ledge_goes(self):
        self.assertEqual(self.think(40, 3), 1)

    def test_side_b_above_the_band_waits(self):
        self.assertEqual(self.think(40, 8), 0)

    def test_side_b_below_the_ledge_never_goes(self):
        self.assertEqual(self.think(40, -3), 0)

    def test_leftover_knockback_that_would_lift_the_dash_waits(self):
        # Before: this press height was in the band, and the dash ran near side platform height.
        self.assertGreater(self.dash_height(40, 3, kby=1.2), 15)
        self.assertEqual(self.think(40, 3, kby=1.2), 0)

    def test_leftover_knockback_that_lifts_a_low_press_into_the_band_goes(self):
        self.assertAlmostEqual(self.dash_height(40, -6, kby=1.0), 3.14, delta=.2)
        self.assertEqual(self.think(40, -6, kby=1.0), 1)

    def test_a_dash_just_short_of_the_ledge_still_lands_on_the_stage(self):
        self.assertEqual(self.think(61, 3), 1)

    def test_too_far_out_to_land_waits(self):
        self.assertEqual(self.think(90, 3), 0)

    def test_carry_counts_only_rising_knockback(self):
        self.assertEqual(self.m.call('TestCarryUp', 0, milli(-1)), 0)
        self.assertAlmostEqual(self.m.call('TestCarryUp', 0, milli(1)) / 1000, 1 / (2 * DECAY), delta=.05)


# Row bits, as in recovery.c's enums.
FF_LOW, FF_LEDGE, SIDEB_SWEETSPOT, SIDEB_TO_LEDGE = 1, 1 << 3, 1 << 7, 1 << 8
LG_JUMP, LG_CYCLONE, LG_MISSILE, LG_SWEETSPOT, LG_BACKFLIP, LG_FAST = 1, 2, 4, 1 << 4, 1 << 5, 1 << 6
LG_DEFAULTS = LG_JUMP | LG_CYCLONE | LG_MISSILE
MISS, GRAB_STARTUP, GRAB_DASH, GRAB_ENDLAG = 0, 2, 3, 4
KIND_FOX, KIND_LUIGI = 1, 17


class SideBRulesTests(unittest.TestCase):
    """The side-B simulation against the rules in mpcoll.c, on real stage lines."""
    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')

    def stage(self, name):
        sim.Fighter(self.m, 'Fox', name)

    def side_b(self, out, h):
        value = self.m.call('TestSideBResult', milli(out), milli(h), 0)
        value = value if value < 0x80000000 else value - 0x100000000
        return (value // 100, value % 100)

    def inset(self, depth):
        value = self.m.call('TestWallInset', milli(depth))
        return (value if value < 0x80000000 else value - 0x100000000) / 1000

    def test_the_stages_side_is_read_from_its_lines(self):
        self.stage('Battlefield')
        self.assertAlmostEqual(self.inset(-3), 1.71, delta=.01)
        self.assertGreater(self.inset(-10), 13)  # Under the lip: only the underside, far inland.
        self.stage('Final Destination')
        self.assertAlmostEqual(self.inset(-8), 0, delta=.01)

    def test_a_level_dash_never_grabs(self):
        # Before: a dash reaching the box counted as a grab on that step, but a
        # frame only looks for a ledge if it moved down.
        self.stage('Final Destination')
        for out in (20, 30, 45, 60, 75):
            for h in (-8, -9, -10, -12):
                self.assertNotEqual(self.side_b(out, h)[0], GRAB_DASH, (out, h))

    def test_the_first_grab_out_of_a_dash_is_the_endlags_first_fall(self):
        self.stage('Final Destination')
        self.assertEqual(self.side_b(45, -9), (GRAB_ENDLAG, 6))

    def test_a_dash_into_a_tall_wall_stops_and_grabs_from_low(self):
        self.stage('Final Destination')
        self.assertEqual(self.side_b(45, -15)[0], GRAB_ENDLAG)

    def test_the_same_dash_goes_under_battlefields_lip(self):
        # Two steps reach the ledge, and the third goes on with no wall to stop it.
        # This is the suicide: the plan used to call step two a grab.
        self.stage('Battlefield')
        self.assertEqual(self.side_b(45, -15)[0], MISS)

    def test_a_dash_at_the_top_of_battlefields_wall_stops_there(self):
        self.stage('Battlefield')
        self.assertEqual(self.side_b(45, -9)[0], GRAB_ENDLAG)

    def test_low_on_battlefield_only_an_exact_dash_works(self):
        self.stage('Battlefield')
        self.assertEqual(self.side_b(DASH + 18, -13)[0], GRAB_ENDLAG)

    def test_firefox_travel_is_the_moves_real_distance(self):
        sim.Fighter(self.m, 'Fox', 'Battlefield')
        self.assertAlmostEqual(self.m.call('TestFirefoxTravel') / 1000, 81.5, delta=.01)
        sim.Fighter(self.m, 'Falco', 'Battlefield')
        self.assertAlmostEqual(self.m.call('TestFirefoxTravel') / 1000, 60.1, delta=.2)


class ClosedLoop(unittest.TestCase):
    """Production Recovery_Think, frame by frame, on a fighter in the game's own code (tests/recovery_sim.py).

    Fewer attempts than the tables in the notes: `python tests/recovery_sim.py`."""
    @classmethod
    def setUpClass(cls): build()

    def attempts(self, name, stage, rows, samples=2, **more):
        return sim.spread(name, stage, rows, samples, **more)


    def up_b_works(self, name, lows, farther, drift, to_ledge=None):
        """Its up-B, pressed as low as the CPU's table goes ({how far out: how far under}) and from other spots, with
        drift and knockback left, always makes it from where the CPU counts on it. to_ledge is the flag that has it
        come back down to the ledge."""
        for stage, side in ('Battlefield', 1), ("Yoshi's Story", -1):
            cpu = sim.fighter(name, stage, side)
            think = cpu.think
            for out in *lows, *farther:
                for h in -lows.get(out, 0), -30, -15, 0:
                    for vx, kbx in (0, 0), (drift, 0), (-drift, 0), (0, -1.2):
                        cpu.m.call('TestSeed', out * 7919 - h)
                        cpu.begin(out, h, vx=vx, vy=-cpu.terminal, kbx=kbx, state=sim.FALL, jumps=2)
                        cpu.hitlag = 0

                        def press(rows):
                            think(rows)
                            if cpu.now == 1:
                                cpu.works = cpu.m.call('TestUpBReaches', 0)
                                if to_ledge:
                                    cpu.m.cpu.mem_write(cpu.m.symbols[to_ledge], b'\1')
                                cpu.press(sim.sim.B, 0, 127)
                        cpu.think = press
                        try:
                            result = cpu.run(0)
                        finally:
                            del cpu.think
                        if not vx and not kbx and out in lows and -h <= lows[out]:
                            self.assertTrue(cpu.works, (name, stage, out, h))
                        if cpu.works:
                            self.assertIn(result, ('ledge', 'stage'), (name, stage, out, h, vx, kbx))


class ClosedLoopTests(ClosedLoop):
    def test_ledge_sweetspot_never_goes_under_the_stage(self):
        for name in ('Fox', 'Falco'):
            for stage in ('Pokemon Stadium', "Yoshi's Story"):
                for spot, a in self.attempts(name, stage, SIDEB_SWEETSPOT, 1):
                    self.assertTrue(a.back, (name, stage, spot))

    def test_ledge_sweetspot_is_high_enough_for_the_wall_or_an_exact_dash(self):
        dashes = 0
        for spot, a in self.attempts('Fox', 'Battlefield', SIDEB_SWEETSPOT):
            self.assertTrue(a.back, spot)
            if a.did(sim.FOX_SIDEB_DASH):
                dashes += 1
                self.assertGreaterEqual(a.height_of(sim.FOX_SIDEB_DASH), -13.6, spot)
                self.assertEqual(a.result, 'ledge', spot)
        self.assertGreater(dashes, 20)

    def test_it_works_from_the_left_ledge_too(self):
        for spot, a in self.attempts('Fox', 'Battlefield', SIDEB_SWEETSPOT, 1, side=-1):
            self.assertTrue(a.back, spot)

    def test_up_b_to_ledge_grabs_the_ledge(self):
        for name in ('Fox', 'Falco'):
            for stage in ('Battlefield', 'Final Destination', "Yoshi's Story"):
                for spot, a in self.attempts(name, stage, FF_LEDGE, 1):
                    self.assertEqual(a.result, 'ledge', (name, stage, spot))

    def test_up_b_to_ledge_starts_as_soon_as_it_can(self):
        # Before: it fell to the one distance where the travel ends at the ledge.
        cpu = sim.fighter('Fox', 'Final Destination')
        cpu.launch('Low', 'Near')
        cpu.m.call('TestSeed', 1)
        for _ in range(int(cpu.hitstun) + 9):  # Hitlag, hitstun, and a frame or two.
            cpu.step(FF_LEDGE)
        self.assertEqual(cpu.state, sim.FOX_FF_CHARGE, 'no up-B yet')
        self.assertGreater(cpu.entered[-1][2], -40)

    def test_up_b_to_ledge_comes_from_all_over(self):
        spots = [a.did(sim.FOX_FF_CHARGE)[0] for _, a in self.attempts('Fox', 'Battlefield', FF_LEDGE) if a.did(sim.FOX_FF_CHARGE)]
        self.assertGreater(max(out for _, out, _, _ in spots) - min(out for _, out, _, _ in spots), 50)
        self.assertGreater(max(h for _, _, h, _ in spots) - min(h for _, _, h, _ in spots), 70)

    def test_up_b_to_ledge_from_over_the_ledge_grabs_in_flight(self):
        grabs = sum(a.state == sim.FOX_FF_TRAVEL for _, a in self.attempts(
            'Fox', 'Final Destination', FF_LEDGE, 3, spots=[('High', 'Near'), ('High', 'Medium'), ('Very High', 'Medium')]))
        self.assertGreater(grabs, 3)

    def test_up_b_to_ledge_double_jumps_on_some_attempts_with_the_row_on(self):
        attempts = self.attempts('Fox', 'Battlefield', FF_LEDGE | 1 << 4, 24, spots=[('Low', 'Near')])
        self.assertEqual({a.result for _, a in attempts}, {'ledge'})
        jumped = sum(bool(a.did(sim.JUMP_F, sim.JUMP_B)) for _, a in attempts)
        self.assertTrue(4 < jumped < 20, jumped)

    def test_a_side_b_that_cant_make_it_goes_for_the_ledge_with_the_up_b(self):
        # Before: a double jump and a side-B from under the ledge, which only SDs.
        for spot, a in self.attempts('Fox', 'Battlefield', SIDEB_SWEETSPOT, spots=[('Very Low', 'Near')]):
            self.assertEqual(a.result, 'ledge', spot)

    def cyclones(self, rows):
        """How much height each attempt's first Cyclone gains."""
        return [top - h for _, a in self.attempts('Luigi', 'Battlefield', rows) for _, _, h, top in a.did(sim.LG_CYCLONE)[:1]]

    def test_luigi_mashes_a_cyclone_before_the_up_b(self):
        gains = self.cyclones(LG_DEFAULTS)
        self.assertGreater(len(gains), 20)  # Of 40. Before: about 1 in 10, and it gained about 1.
        self.assertGreater(min(gains), 20)

    def test_fast_mashing_gains_more(self):
        mean = lambda gains: sum(gains) / len(gains)
        self.assertGreater(mean(self.cyclones(LG_DEFAULTS | LG_FAST)), mean(self.cyclones(LG_DEFAULTS)) + 5)

    def test_luigi_recovers_from_nearly_everywhere(self):
        died = [spot for spot, a in self.attempts('Luigi', 'Battlefield', LG_DEFAULTS, 3) if not a.back]
        self.assertLessEqual(len(died), 3, died)  # Before: half of them.

    def test_up_b_sweetspot_grabs_coming_down_from_its_top(self):
        grabs = 0
        for spot, a in self.attempts('Luigi', 'Battlefield', LG_DEFAULTS | LG_SWEETSPOT):
            if a.result == 'ledge' and a.state == sim.LG_UPB:
                grabs += 1
                self.assertLessEqual(a.height_of(sim.LG_UPB), -50, spot)  # So low only the top reaches.
                self.assertLessEqual(a.frames, 36, spot)
        self.assertGreater(grabs, 20)

    def test_the_plain_up_b_ends_around_the_ledge(self):
        for spot, a in self.attempts('Luigi', 'Battlefield', LG_JUMP, spots=[('Low', 'Close'), ('Very Low', 'Close')]):
            self.assertEqual(a.result, 'ledge', spot)
            if a.did(sim.LG_UPB):  # A fall past the ledge grabs it too.
                self.assertLessEqual(a.height_of(sim.LG_UPB) + 41.8, 8.1, spot)

    def test_backflip_jump_sweetspot_is_a_backflip_with_no_up_b(self):
        flips = 0
        for spot, a in self.attempts('Luigi', 'Battlefield', LG_BACKFLIP | LG_DEFAULTS):
            if a.did(sim.JUMP_B) and a.result == 'ledge' and not a.did(sim.LG_UPB):
                flips += 1
                self.assertIn(a.state, (sim.JUMP_B, sim.FALL, sim.FALL_AERIAL), spot)
        self.assertGreater(flips, 10)


class MakeItBackTests(ClosedLoop):
    """How often every CPU makes it back, at both ledges. The rest die where nothing they have on reaches."""
    # Of 40 attempts on two stages with the default rows, from every Knockback Height and Distance.
    DEATHS = {'Fox': 2, 'Falco': 8, 'Sheik': 4, 'Falcon': 6, 'Marth': 2, 'Yoshi': 0, 'Peach': 0, 'Luigi': 1,
              'Dr. Mario': 2, 'Ice Climbers': 5, 'Jigglypuff': 0, 'Samus': 2, 'Pikachu': 0, 'Pichu': 0, 'Ganondorf': 7,
              'Roy': 2, 'Mario': 2, 'Mr. Game & Watch': 0, 'Zelda': 0, 'Mewtwo': 0, 'Donkey Kong': 0,
              'Link': 2, 'Young Link': 0, 'Bowser': 0, 'Kirby': 0, 'Ness': 0}
    STAGES = 'Battlefield', "Yoshi's Story"
    # More rows on, on Battlefield: (rows, deaths of 40).
    MORE = {'Fox': (0x11, 0), 'Falco': (0x11, 0), 'Falcon': (0x1F, 2), 'Ganondorf': (0x1F, 2), 'Marth': (0xF, 2), 'Roy': (0xF, 2),
            'Yoshi': (0x1F, 0), 'Peach': (0x1F, 0), 'Luigi': (0x7F, 1), 'Samus': (0x1F, 2), 'Sheik': (8 | 4, 0),
            'Dr. Mario': (0x1F, 2), 'Mario': (0x1F, 2), 'Mr. Game & Watch': (7, 0),
            'Zelda': (0x1F, 0), 'Mewtwo': (0x1F, 0), 'Donkey Kong': (0xF, 0),
            'Link': (0xF, 2), 'Young Link': (0xF, 0), 'Bowser': (0xF, 0), 'Kirby': (0x3F, 0), 'Ness': (0xF, 0)}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        defaults = [(name, stage, None, 1, side) for name in sim.CPUS for stage in cls.STAGES for side in (1, -1)]
        more = [(name, 'Battlefield', rows, 2) for name, (rows, _) in cls.MORE.items()]
        others = [('Luigi', 'Battlefield', 1 << 2, 2), ('Yoshi', 'Battlefield', 1 << 1 | 1 << 2, 2),
                  ('Samus', 'Battlefield', 1 | 1 << 2, 4)]
        cls.ends = dict(zip(defaults + more + others, sim.in_parallel(defaults + more + others)))

    def test_every_cpu_makes_it_back(self):
        for name, most in self.DEATHS.items():
            died = [(stage, spot) for stage in self.STAGES for spot, a in self.ends[name, stage, None, 1, 1] if not a.back]
            self.assertLessEqual(len(died), most, (name, died))

    def test_both_ledges_end_the_same(self):
        """Nearly: a stick is x / 127 to the right and x / 128 to the left, so an aim can be a step off, and end on
        the stage instead of the ledge. That's 9 of 6,720 on the six legal stages."""
        differ = []
        for name in sim.CPUS:
            for stage in self.STAGES:
                for (spot, right), (_, left) in zip(*(self.ends[name, stage, None, 1, side] for side in (1, -1))):
                    self.assertEqual(right.back, left.back, (name, stage, spot))
                    if right.result != left.result:
                        differ.append((name, stage, spot))
        self.assertLessEqual(len(differ), 2, differ)  # Of 560.

    def test_holding_in_is_full_tilt_to_either_side(self):
        """The game reads a CPU's stick as x / 127 to the right, but x / 128 to the left."""
        for side, held in (1, -128), (-1, 127):
            cpu = sim.fighter('Fox', 'Battlefield', side)
            cpu.launch('High', 'Far', .5)
            sticks = set()
            for _ in range(80):
                if cpu.step(0):
                    break
                sticks.add(struct.unpack('>b', bytes(cpu.uc.mem_read(sim.sim.FIGHTER + sim.CPU + 4, 1)))[0])
            self.assertIn(held, sticks)
            self.assertNotIn(-127, sticks)

    def test_more_rows_dont_get_them_killed(self):
        for name, (rows, most) in self.MORE.items():
            died = [spot for spot, a in self.ends[name, 'Battlefield', rows, 2] if not a.back]
            self.assertLessEqual(len(died), most, (name, died))

    def test_luigi_flicks_his_green_missile(self):
        went = []
        for _, a in self.ends['Luigi', 'Battlefield', 1 << 2, 2]:
            for (state, out, h, _), (_, to_out, _, _) in zip(a.entered, a.entered[1:]):
                if state == MISSILE_FLIGHT and to_out > 15:  # Not stopped by the stage.
                    went.append(out - to_out)
                    self.assertGreater(h, 0)
        self.assertGreater(len(went), 3)
        self.assertGreater(min(went), 55)  # Held in, it only goes 46.

    def test_samus_hangs_on_her_grapple_for_a_random_time(self):
        hung = [a.hung for _, a in self.ends['Samus', 'Battlefield', 1 | 1 << 2, 4] if a.hung is not None]
        self.assertGreater(len(hung), 8, hung)
        self.assertGreater(sum(count < 8 for count in hung), 1, hung)  # Right away.
        self.assertGreater(sum(count > 40 for count in hung), 2, hung)
        self.assertLess(max(hung), 160)  # The grapple lets go after 180.

    def test_yoshi_air_dodges_to_the_ledge(self):
        dodged = [a for _, a in self.ends['Yoshi', 'Battlefield', 1 << 1 | 1 << 2, 2] if a.did(ESCAPE_AIR)]
        self.assertGreater(len(dodged), 5)
        for a in dodged:
            self.assertEqual(a.result, 'ledge')


SWEET_UPB, SWEET_SIDEB, SWEET_JUMP, SWEET_BELAY, SWEET_BELAY_ALONE, SWEET_RAPTOR = range(1, 7)


class AirDodgeTests(ClosedLoop):
    """Air Dodge to Ledge, on everyone's menu but Yoshi's, who's had his own."""
    ROWS = {'Fox': 12, 'Falco': 12, 'Sheik': 6, 'Falcon': 5, 'Marth': 4, 'Peach': 5, 'Luigi': 7, 'Dr. Mario': 5,
            'Ice Climbers': 3, 'Jigglypuff': 4, 'Samus': 5, 'Pikachu': 7, 'Pichu': 7, 'Ganondorf': 5, 'Roy': 4,
            'Mario': 5, 'Mr. Game & Watch': 3, 'Zelda': 4, 'Mewtwo': 4, 'Donkey Kong': 3,
            'Link': 3, 'Young Link': 3, 'Bowser': 3, 'Kirby': 5, 'Ness': 3}
    JUMPS = {'Fox': 4, 'Falco': 4, 'Sheik': 3, 'Falcon': 2, 'Marth': 1, 'Ganondorf': 2, 'Roy': 1}  # The Double Jump rows that start Off.

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.jobs = {}
        for name, row in cls.ROWS.items():
            cpu = sim.fighter(name, 'Battlefield')
            rows = cpu.m.call('TestDefaultRows', cpu.kind) | (1 << cls.JUMPS[name] if name in cls.JUMPS else 0)
            for on in False, True:
                cls.jobs[name, on] = (name, 'Battlefield', rows | on << row, 4)
        cls.ends = dict(zip(cls.jobs, ([a for _, a in out] for out in sim.in_parallel(list(cls.jobs.values())))))

    def test_only_with_the_row_on(self):
        for name in self.ROWS:
            self.assertFalse(any(a.did(ESCAPE_AIR) for a in self.ends[name, False]), name)
            self.assertGreaterEqual(sum(bool(a.did(ESCAPE_AIR)) for a in self.ends[name, True]), 3, name)

    def test_it_gets_them_to_the_ledge(self):
        dodged = [(name, a) for (name, on), out in self.ends.items() if on for a in out if a.did(ESCAPE_AIR)]
        grabbed = sum(a.result == 'ledge' for _, a in dodged)
        self.assertGreater(grabbed / len(dodged), .9, [(name, a.result, a.entered) for name, a in dodged if a.result != 'ledge'])

    def test_it_never_costs_them_the_recovery(self):
        for name in self.ROWS:
            without, dodging = (sum(a.back for a in self.ends[name, on]) for on in (False, True))
            self.assertGreaterEqual(dodging, without - 2, name)

    def test_it_counts_on_the_knockback_thats_left(self):
        """The dodge keeps it, so it goes higher and less far in."""
        for name, row in self.ROWS.items():
            dodged = 0
            for h, out in (4., 26.), (4., 38.), (-4., 32.), (-4., 38.):
                for seed in range(1, 10):
                    cpu = sim.fighter(name, 'Battlefield')
                    cpu.begin(out, h, vy=-1., kbx=-.9, kby=.9, state=sim.FALL, jumps=2)
                    cpu.m.call('TestSeed', seed * 7919)  # Neighboring seeds start on nearly the same roll.
                    while not cpu.step(1 << row):
                        pass
                    attempt = cpu.ended()
                    if attempt.did(ESCAPE_AIR):
                        dodged += 1
                        self.assertEqual(attempt.result, 'ledge', (name, h, out, seed, attempt.entered))
            self.assertGreater(dodged, 2, name)

    def test_they_tap_out_of_tumble_or_jump_first(self):
        """The game doesn't let anyone air dodge in tumble."""
        before = {'tap': 0, 'jump': 0}
        for (_, on), out in self.ends.items():
            for a in out if on else ():
                for (state, *_), (after, *_) in zip(a.entered, a.entered[1:]):
                    if after == ESCAPE_AIR:
                        self.assertNotEqual(state, sim.TUMBLE)
                        before['tap' if state == sim.FALL else 'jump'] += 1
        self.assertGreater(min(before.values()), 10, before)


class RightToTheLedgeTests(ClosedLoop):
    """The recoveries that end on the ledge with nothing after them: a saved double jump, Falcon's Raptor
    Boost, a grapple from as far as it goes, a Belay from under 66, and Dr. Mario's Tornado."""
    JUMPS = {'Fox': 4, 'Falco': 4, 'Sheik': 3, 'Falcon': 2, 'Marth': 1, 'Luigi': 0, 'Dr. Mario': 0, 'Samus': 0,
             'Pikachu': 0, 'Pichu': 0, 'Ganondorf': 2, 'Roy': 1, 'Mario': 0,
             'Mr. Game & Watch': 0, 'Zelda': 3, 'Mewtwo': 3, 'Donkey Kong': 0,
             'Link': 0, 'Young Link': 0, 'Bowser': 0, 'Ness': 0}
    GRAPPLES = {'Samus': 38, 'Link': 45, 'Young Link': 35}  # And how far out it at least goes from.
    RAPTOR_BOOST = 351, 352
    DR_UPB, DR_TORNADO = 348, 350
    WAIT, CLIFF_WAIT = 14, 253

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        low = [spot for spot in sim.SPOTS if spot[0] in ('Low', 'Very Low')]
        jobs = {('jump', name): (name, 'Battlefield', 1 << row, 6) for name, row in cls.JUMPS.items()}
        jobs |= {('raptor', name, on): (name, 'Battlefield', 1 | on << 6, 24, 1, [('Very High', distance)])
                 for name, distance in (('Falcon', 'Medium'), ('Ganondorf', 'Near')) for on in (0, 1)}
        jobs |= {('grapple', name, stage): (name, stage, 1 << 2 if name == 'Samus' else 1 << 1, 4) for name in cls.GRAPPLES for stage in sim.STAGES}
        jobs |= {('belay', side): ('Ice Climbers', 'Final Destination', None, 8, side, low, 104729, (0, 1), True) for side in (1, -1)}
        jobs |= {('tornado', name): (name, 'Battlefield', None, 6) for name in ('Dr. Mario', 'Mario')}
        cls.ends = dict(zip(jobs, ([a for _, a in out] for out in sim.in_parallel(list(jobs.values())))))

    def test_the_jumps_are_dj_sweetspots(self):
        source = (ROOT / 'src/dj_sweetspot.h').read_text(encoding='utf-8')
        table = source[source.index('DJSweetspot_Jumps['):]
        jumps = {name: (float(rise), float(drift)) for rise, drift, name in
                 re.findall(r'\{([\d.]+)f, ([\d.]+)f, [^}]*\}, // (.+)', table[:table.index('};')])}
        names = {'FOX': 'Fox', 'FALCO': 'Falco', 'SHEIK': 'Sheik', 'FALCON': 'Captain Falcon', 'MARTH': 'Marth', 'LUIGI': 'Luigi',
                 'DRMARIO': 'Dr. Mario', 'SAMUS': 'Samus', 'PIKACHU': 'Pikachu', 'PICHU': 'Pichu', 'GANONDORF': 'Ganondorf',
                 'ROY': 'Roy', 'MARIO': 'Mario', 'GAW': 'Mr. Game & Watch', 'ZELDA': 'Zelda', 'MEWTWO': 'Mewtwo',
                 'DK': 'Donkey Kong', 'LINK': 'Link', 'YOUNGLINK': 'Young Link', 'BOWSER': 'Bowser', 'NESS': 'Ness'}
        ours = re.findall(r'\{ FTKIND_(\w+), OPT_\w+_JUMP, ([\d.]+)f, ([\d.]+)f \}', (ROOT / 'src/recovery.c').read_text(encoding='utf-8'))
        self.assertEqual({names[kind]: (float(rise), float(drift)) for kind, rise, drift in ours},
                         {name: jumps[name] for name in names.values()})

    def test_everyone_with_a_double_jump_row_sometimes_jumps_right_to_the_ledge(self):
        for name in self.JUMPS:
            jumped = [a for a in self.ends['jump', name] if a.did(sim.JUMP_F, sim.JUMP_B) and a.result == 'ledge'
                      and not any(state >= sim.FIRST_SPECIAL for state, *_ in a.entered)]
            self.assertGreaterEqual(len(jumped), 5, name)
            lowest = min(h for a in jumped for state, _, h, _ in a.entered if state in (sim.JUMP_F, sim.JUMP_B))
            self.assertLess(lowest, -30, name)

    def test_raptor_boost_takes_the_ledge_and_only_with_its_row(self):
        for name in 'Falcon', 'Ganondorf':  # His Gerudo Dragon.
            self.assertFalse(any(a.did(*self.RAPTOR_BOOST) for a in self.ends['raptor', name, 0]), name)
            boosts = [a for a in self.ends['raptor', name, 1] if a.did(*self.RAPTOR_BOOST)]
            self.assertGreater(len(boosts), 5, name)  # Of 24, some of them too far out by the time hitstun's over.
            self.assertEqual({a.result for a in boosts}, {'ledge'}, [a.entered for a in boosts if a.result != 'ledge'])

    def test_a_dive_right_by_the_ledge_doesnt_turn_around(self):
        """Holding away in its first 13 frames does, and then he comes down facing out and can't grab."""
        for name in 'Falcon', 'Ganondorf':
            cpu, dove = sim.fighter(name, 'Battlefield'), 0
            cpu.m.call('TestHumanState', self.CLIFF_WAIT)  # Or he'd just fall to it.
            for out in 3, 4, 5, 6, 7:
                for seed in range(1, 5):
                    cpu.begin(out, -2., vy=-1.9, state=sim.FALL)
                    cpu.hitlag = 0
                    cpu.m.call('TestSeed', seed)
                    while not cpu.step(1):
                        pass
                    attempt = cpu.ended()
                    dove += bool(attempt.did(sim.CF_DIVE))
                    self.assertTrue(attempt.back, (name, out, seed, attempt.entered))
            cpu.m.call('TestHumanState', self.WAIT)
            self.assertGreater(dove, 4, name)

    def test_the_stick_turns_an_up_special_around_on_its_own_frame(self):
        """The simulator has it from the move's script, like the game."""
        for name, turn in ('Marth', 5), ('Roy', 9), ('Dr. Mario', 3), ('Mario', 6), ('Luigi', 8), ('Peach', 5):
            cpu, turned = sim.fighter(name, 'Battlefield'), []
            think = cpu.think
            for at in range(1, 13):
                def up_b(rows):
                    going = cpu.state >= sim.FIRST_SPECIAL
                    cpu.press(0 if going else sim.sim.B, 127 * -cpu.side if going and cpu.count == at else 0, 0 if going else 127)
                cpu.think = up_b
                try:
                    cpu.begin(60, 60, state=sim.FALL, facing=-1)
                    cpu.hitlag = 0
                    for _ in range(20):
                        cpu.step(0)
                finally:
                    cpu.think = think
                if cpu.get(sim.FACING) * -cpu.side > 0:
                    turned.append(at)
            self.assertEqual(turned, [turn], name)

    def test_marth_and_roy_count_on_their_drift(self):
        """What they're moving carries on until the up-B goes, and through a side-B, which goes nowhere itself."""
        for name in 'Marth', 'Roy':
            for stage in 'Battlefield', "Yoshi's Story":
                for rows in 0xF, 0x1F:
                    for spot, a in sim.spread(name, stage, rows, 8, spots=[(h, d) for h in ('Very High', 'High', 'Level') for d in sim.DISTANCES]):
                        self.assertTrue(a.back, (name, stage, rows, spot, a.entered))

    def test_a_grapple_never_misses_and_goes_from_far_out(self):
        """Even on Battlefield, whose side is a ceiling from 6 under the ledge, which a grapple can't latch onto."""
        for name, far in self.GRAPPLES.items():
            throw, latched = sim.TETHERS[sim.CPUS[name]]
            outs, ends = [], {'reel': 0, 'hop': 0}
            for stage in sim.STAGES:
                for a in self.ends['grapple', name, stage]:
                    if a.did(throw):
                        self.assertTrue(a.did(latched) and a.back, (name, stage, a.entered))
                        ends['reel' if a.state == latched else 'hop'] += 1
                        if not a.did(sim.WALL_JUMP):
                            self.assertEqual(a.result, 'ledge', (name, stage))
                        outs.append(next(out for state, out, *_ in a.entered if state == throw))
                self.assertGreater(sum(bool(a.did(throw)) for a in self.ends['grapple', name, stage]), 3, (name, stage))
            self.assertGreater(max(outs), far, name)
            # A hop up the wall, or straight to the ledge, which Link's too far under for unless he reels in at once.
            self.assertGreater(ends['hop'], 15, (name, ends))
            self.assertGreater(ends['reel'], 0 if name == 'Link' else 10, (name, ends))

    def test_a_grapple_from_its_mark_makes_it(self):
        """Recovery Sweetspots' lines: the bright one on every stage, and the dim one on all but Battlefield."""
        spots = sim.recovery_spots
        deepest = {}
        for name, stage in ((name, stage) for name in self.GRAPPLES for stage in sim.STAGES):
            cpu = sim.fighter(name, stage)
            if name not in deepest:
                deepest[name] = spots.grapple(cpu, None)
            missed = 0
            for _, dim, x0, y0, x1, y1 in deepest[name]:
                for t in (0, .25, .5, .75, 1):
                    out, h = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    if dim and stage == 'Battlefield':
                        continue
                    for inward in (.3, 5, 12):  # And from closer in.
                        a = cpu.grapple_from(out - inward, h)
                        self.assertTrue(a.did(cpu.latched) and a.back, (name, stage, out, h, inward, a.entered))
                    missed += not cpu.grapple_from(out + 5, h).did(cpu.latched)
            if stage in ('Battlefield', 'Pokemon Stadium'):  # The ones it's drawn for, so from much farther it's a miss.
                self.assertGreater(missed, 3, (name, stage))

    def test_the_grapple_marks_go_by_the_deepest_sides(self):
        """GRAPPLE_WALLS: no stage's side is farther in than the line between them, but Battlefield's under its first."""
        walls = sim.recovery_spots.GRAPPLE_WALLS
        for stage in sim.STAGES:
            cpu = sim.fighter('Samus', stage)
            for (top, near), (bottom, far) in zip(walls, walls[1:]):
                if stage == 'Battlefield' and bottom > 6:
                    self.assertIsNone(cpu.wall(-top - .6))
                    continue
                for step in range(21):
                    under = top + (bottom - top) * step / 20
                    self.assertLessEqual(cpu.inset(-under), near + (far - near) * step / 20 + .01, (stage, under))

    def test_belay_brings_popo_back_from_under_66(self):
        starts = []
        for side in 1, -1:
            for a in self.ends['belay', side]:
                self.assertTrue(a.back, a.entered)
                if a.did(sim.PP_PULLED):
                    starts.append(next(h for state, _, h, _ in a.entered if state == sim.PP_THROW))
        self.assertLess(min(starts), -70)

    def test_dr_tornado_falls_right_to_the_ledge(self):
        for name in 'Dr. Mario', 'Mario':
            home = [a for a in self.ends['tornado', name] if a.did(self.DR_TORNADO) and not a.did(self.DR_UPB) and a.result == 'ledge']
            self.assertGreater(len(home), 8, name)

    def test_nobody_up_bs_when_falling_grabs_the_ledge(self):
        """Unless you're on it. It's too high for the last up-B to be the one that makes it."""
        for name, upb in ('Dr. Mario', self.DR_UPB), ('Mario', self.DR_UPB), ('Marth', 368), ('Roy', 368), ('Samus', 353):
            cpu, went = sim.fighter(name, 'Battlefield'), []
            for on_ledge in False, True:
                cpu.m.call('TestHumanState', self.CLIFF_WAIT if on_ledge else self.WAIT)
                for out in 3., 5.:
                    cpu.begin(out, -6., vy=-1.5, state=sim.FALL)
                    cpu.hitlag = 0
                    while not cpu.step(0):
                        pass
                    attempt = cpu.ended()
                    if on_ledge:
                        went += attempt.did(upb)
                    else:
                        self.assertEqual((attempt.result, attempt.did(upb)), ('ledge', []), (name, out, attempt.entered))
            cpu.m.call('TestHumanState', self.WAIT)
            if name == 'Mario':  # The rest make it from low enough to grab first either way.
                self.assertGreater(len(went), 0, name)


class GameWatchTests(ClosedLoop):
    """Mr. Game & Watch: Fire, straight up or tilted in, and Oil Panic."""
    NAME, FIRE, PANIC = 'Mr. Game & Watch', 374, 378
    JUMP, EARLY, STALL = 1, 2, 4

    def runs(self, rows, samples=6, stage='Battlefield', heights=('High', 'Level', 'Low')):
        spots = [(h, d) for h in heights for d in ('Close', 'Near', 'Medium')]
        return [a for _, a in sim.spread(self.NAME, stage, rows, samples, spots=spots)]

    def test_his_rise_isnt_in_his_box(self):
        """TransN is his second joint. Left in, he'd touch the ledge from twice as low."""
        cpu = sim.fighter(self.NAME, 'Battlefield')
        for frame in 0, 10, 20, 30:
            _, _, bottom, top, _ = cpu.pose.ecb(cpu.action(self.FIRE), frame)
            self.assertLess(bottom, 2, frame)
            self.assertLess(top, 12, frame)

    def test_fire_makes_it_wherever_he_counts_on_it(self):
        """Each way, from as low as his tables go."""
        cpu = sim.fighter(self.NAME, 'Pokemon Stadium')
        for tilt, lows in (0, {2: 70, 8: 80, 20: 84, 30: 72, 46: 42, 60: 18}), (1, {4: 49, 12: 62, 30: 69, 40: 83, 50: 40, 60: 17}):
            for out, low in lows.items():
                for h in range(-low, -10, 12):
                    cpu.begin(out, h, state=sim.FALL, jumps=2)
                    cpu.hitlag = 0
                    think = cpu.think

                    def fire(rows):
                        if cpu.now > 9:
                            return think(rows)
                        x = tilt * -cpu.side if cpu.now > 1 else 0
                        cpu.press(sim.sim.B if cpu.now == 1 else 0, 127 * x if x > 0 else 128 * x, 127 if cpu.now == 1 else 0)
                    cpu.think = fire
                    try:
                        self.assertIn(cpu.run(0), ('ledge', 'stage'), (tilt, out, h))
                    finally:
                        del cpu.think

    def test_he_never_turns_around_in_it(self):
        """Holding away as it starts would, and then he couldn't grab. He holds away when he's this close in."""
        cpu, fired = sim.fighter(self.NAME, 'Battlefield'), 0
        for out in 3, 5, 7, 9:
            cpu.begin(out, -60, state=sim.FALL, jumps=2)
            cpu.hitlag = 0
            for _ in range(60):
                if cpu.step(0):
                    break
                if cpu.state == self.FIRE and cpu.count == 12:
                    fired += 1
                    self.assertGreater(cpu.get(sim.FACING) * -cpu.side, 0, out)
        self.assertEqual(fired, 4)

    def test_fire_goes_to_the_ledge_or_the_stage(self):
        """From under the ledge. High ones can land on it."""
        ends = [a.result for a in self.runs(self.JUMP) if (a.height_of(self.FIRE) or 0) < -8]
        self.assertGreater(ends.count('ledge'), 5)
        self.assertGreater(ends.count('stage'), 5)

    def test_fire_early_is_from_above_the_ledge(self):
        early = lambda runs: [h for a in runs for _, _, h, _ in a.did(self.FIRE) if h > -8]  # noqa: E731
        self.assertEqual(early(self.runs(self.JUMP)), [])
        self.assertGreater(len(early(self.runs(self.JUMP | self.EARLY))), 3)

    def test_oil_panic_is_only_with_room_for_a_fire_after(self):
        self.assertFalse(any(a.did(self.PANIC) for a in self.runs(self.JUMP)))
        for stage in sim.STAGES:
            runs = self.runs(self.JUMP | self.STALL, stage=stage)
            self.assertGreater(sum(bool(a.did(self.PANIC)) for a in runs), 5, stage)
            for a in runs:
                self.assertTrue(a.back, (stage, a.entered))

    def test_he_tilts_it_when_the_knockback_left_takes_him_too_far(self):
        """Straight up makes it from where hitstun ends, but not from where he ends up."""
        for distance in 'Near', 'Far':
            for seed, run in enumerate(sim.sweetspots([(self.NAME, None, 1, distance, seed) for seed in range(1, 9)]), 1):
                self.assertEqual(run[3], 'ledge', (distance, seed, run))

    def test_nobody_slides_in_under_the_lip_from_above(self):
        """A saved double jump can peak just over the ledge. Holding in then took him past it on these."""
        for stage in 'Battlefield', "Yoshi's Story":
            for a in self.runs(self.JUMP, 8, stage):
                self.assertTrue(a.back, (stage, a.entered))


class DonkeyKongTests(ClosedLoop):
    """Spinning Kong, which hardly rises but goes a long way in, and the Headbutt."""
    NAME, SPIN, SPIN_LANDED, HEADBUTT = 'Donkey Kong', 382, 381, 380
    JUMP, EARLY, STALL = 1, 2, 4

    def runs(self, rows, samples=6, stage='Battlefield', heights=('Very High', 'High', 'Level')):
        spots = [(h, d) for h in heights for d in ('Close', 'Near', 'Medium')]
        return [a for _, a in sim.spread(self.NAME, stage, rows, samples, spots=spots)]

    def test_he_makes_it_wherever_he_counts_on_it(self):
        """As low as his table goes, right by the ledge and far out, with drift and knockback left."""
        self.up_b_works(self.NAME, {2: 42, 30: 42, 60: 42, 72: 42, 90: 34, 105: 12}, (118, 128), .8)

    def test_drifting_in_first_takes_him_farther(self):
        cpu = sim.fighter(self.NAME, 'Battlefield')
        think, works = cpu.think, {}
        for vx in -.8, 0, .8:
            for out in range(70, 140):
                cpu.begin(out, -5, vx=vx, vy=-cpu.terminal, state=sim.FALL, jumps=2)
                cpu.hitlag = 0

                def look(rows):
                    think(rows)
                    works[vx, out] = cpu.m.call('TestUpBReaches', 0)
                cpu.think = look
                try:
                    cpu.step(0)
                finally:
                    del cpu.think
        farthest = [max(out for (v, out), yes in works.items() if v == vx and yes) for vx in (-.8, 0, .8)]
        self.assertEqual(farthest, sorted(farthest))
        self.assertGreater(farthest[2] - farthest[1], 12)

    def test_spinning_kong_early_is_from_above_the_ledge_onto_the_stage(self):
        early = lambda runs: [a for a in runs if (a.height_of(self.SPIN) or -1) > 0]  # noqa: E731
        self.assertEqual(early(self.runs(self.JUMP)), [])
        spins = early(self.runs(self.JUMP | self.EARLY))
        self.assertGreater(len(spins), 10)
        self.assertGreater(sum(a.result == 'stage' for a in spins), len(spins) // 2)
        self.assertTrue(any(a.did(self.SPIN_LANDED) for a in spins))  # He lands still spinning.

    def test_the_headbutt_is_only_with_room_for_a_spin_after(self):
        self.assertFalse(any(a.did(self.HEADBUTT) for a in self.runs(self.JUMP)))
        for stage in sim.STAGES:
            runs = self.runs(self.STALL, stage=stage)
            self.assertGreater(sum(bool(a.did(self.HEADBUTT)) for a in runs), 8, stage)
            for a in runs:
                self.assertTrue(a.back, (stage, a.entered))


class LinkTests(ClosedLoop):
    """Link's and Young Link's Spin Attack. Their grapple is in RightToTheLedgeTests."""
    SPIN = 357
    JUMP, EARLY = 1, 4

    def test_they_make_it_wherever_they_count_on_it(self):
        self.up_b_works('Link', {2: 65, 30: 65, 36: 65, 45: 56, 54: 32, 63: 7}, (70, 80), .9)
        self.up_b_works('Young Link', {2: 65, 30: 65, 39: 65, 51: 58, 60: 44, 72: 16, 78: 5}, (84, 92), .9)

    def test_spin_attack_early_is_from_above_the_ledge_onto_the_stage(self):
        spots = [(h, d) for h in ('Very High', 'High') for d in ('Close', 'Near', 'Medium')]
        for name in 'Link', 'Young Link':
            early = {rows: [a for _, a in sim.spread(name, 'Battlefield', rows, 6, spots=spots) if (a.height_of(self.SPIN) or -1) > 0]
                     for rows in (self.JUMP, self.JUMP | self.EARLY)}
            self.assertEqual(early[self.JUMP], [], name)
            self.assertGreater(len(early[self.JUMP | self.EARLY]), 8, name)
            for a in early[self.JUMP | self.EARLY]:
                self.assertEqual(a.result, 'stage', (name, a.entered))


class BowserTests(ClosedLoop):
    """Whirling Fortress, which goes as far as the drift he takes into it, and the Bowser Bomb."""
    NAME, FORTRESS, BOMB = 'Bowser', 360, 362
    JUMP, EARLY, TO_LEDGE = 1, 2, 4

    def runs(self, rows, samples=6, stage='Battlefield', heights=('Very High', 'High', 'Level')):
        spots = [(h, d) for h in heights for d in ('Close', 'Near', 'Medium')]
        return [a for _, a in sim.spread(self.NAME, stage, rows, samples, spots=spots)]

    def test_he_makes_it_wherever_he_counts_on_it(self):
        self.up_b_works(self.NAME, {2: 48, 20: 48, 30: 47, 40: 41, 45: 35, 50: 24, 60: 1}, (75, 90, 105, 120), .8)

    def test_fortress_early_is_from_above_the_ledge_onto_the_stage(self):
        early = {rows: [a for a in self.runs(rows) if (a.height_of(self.FORTRESS) or -1) > 0] for rows in (self.JUMP, self.JUMP | self.EARLY)}
        self.assertEqual(early[self.JUMP], [])
        self.assertGreater(len(early[self.JUMP | self.EARLY]), 8)
        for a in early[self.JUMP | self.EARLY]:
            self.assertEqual(a.result, 'stage', a.entered)

    def test_a_bowser_bomb_always_grabs(self):
        self.assertFalse(any(a.did(self.BOMB) for a in self.runs(self.JUMP)))
        for stage in sim.STAGES:
            bombs = [a for a in self.runs(self.TO_LEDGE, stage=stage) if a.did(self.BOMB)]
            self.assertGreater(len(bombs), 8, stage)
            for a in bombs:
                self.assertEqual((a.state, a.result), (self.BOMB, 'ledge'), (stage, a.entered))

    def test_he_only_bombs_from_where_it_grabs(self):
        """From right by the ledge to out of reach, drifting either way, some of it with knockback left. Drifting in
        too fast, he'd land on the stage with his legs up."""
        for stage, side in ('Battlefield', 1), ("Yoshi's Story", -1):
            cpu = sim.fighter(self.NAME, stage, side)
            think, results = cpu.think, []
            for out in 2, 8, 14, 20, 27:
                for h in -2, 9, 30, 60:
                    for vx, kbx in (0, 0), (.5, 0), (1, 0), (-.6, 0), (0, -1):
                        cpu.begin(out, h, vx=vx, vy=-cpu.terminal, kbx=kbx, state=sim.FALL, jumps=2)
                        cpu.hitlag = 0

                        def press(rows):
                            think(rows)
                            if cpu.now == 1:
                                cpu.grabs = cpu.m.call('TestBombGrabs')
                                cpu.press(sim.sim.B, 0, -128)
                        cpu.think = press
                        try:
                            results.append((cpu.run(0, 200), cpu.grabs, (out, h, vx, kbx)))
                        finally:
                            del cpu.think
            for result, grabs, at in results:
                if grabs:
                    self.assertEqual(result, 'ledge', (stage, at))
            self.assertGreater(sum(bool(grabs) for _, grabs, _ in results), 25, stage)
            self.assertGreater(sum(result == 'stage' for result, *_ in results), 5, stage)


class KirbyTests(ClosedLoop):
    """Final Cutter. His jumps are Jigglypuff's code, with his own numbers."""
    NAME, CUTTER, LANDED, JUMPS = 'Kirby', 389, 388, range(341, 346)
    HIGH, LOW, FINAL_CUTTER, EARLY = 1, 2, 4, 8

    def runs(self, rows, samples=6, stage='Battlefield', heights=('Very High', 'High', 'Level')):
        spots = [(h, d) for h in heights for d in ('Close', 'Near', 'Medium')]
        return [a for _, a in sim.spread(self.NAME, stage, rows, samples, spots=spots)]

    def test_he_makes_it_wherever_he_counts_on_it(self):
        """Right by the ledge too, where he can't steer out before it starts, since that turns him around."""
        self.up_b_works(self.NAME, {1: 55, 4: 55, 8: 55, 16: 55, 24: 55, 26: 53, 28: 38}, (31, 36, 45), .7, 'kb_to_ledge')

    def test_he_goes_under_the_ledge_for_it_with_jumps_left(self):
        for stage in sim.STAGES:
            sometimes, always = self.runs(self.LOW | self.FINAL_CUTTER, stage=stage), self.runs(self.FINAL_CUTTER, stage=stage)
            for runs, low, high in (sometimes, .15, .6), (always, .7, 1):
                cuts = [a for a in runs if a.did(self.CUTTER)]
                self.assertTrue(low <= len(cuts) / len(runs) <= high, (stage, len(cuts), len(runs)))
                for a in cuts:
                    self.assertEqual(a.result, 'ledge', (stage, a.entered))
                    self.assertLess(a.height_of(self.CUTTER), -13, (stage, a.entered))
                    self.assertFalse(a.did(self.JUMPS[-1]), (stage, a.entered))

    def test_he_uses_it_when_hes_out_of_jumps(self):
        """Even on the attempts where he doesn't go under for it."""
        cpu = sim.fighter(self.NAME, 'Battlefield')
        for seed in range(12):
            for out, h in (14, -20), (22, -5), (18, -44):
                cpu.m.call('TestSeed', 1 + seed * 7919)
                cpu.begin(out, h, vy=-cpu.terminal, state=sim.FALL, jumps=6)
                self.assertEqual(cpu.run(self.HIGH | self.FINAL_CUTTER), 'ledge', (seed, out, h))
                self.assertIn(self.CUTTER, [state for state, *_ in cpu.entered])

    def test_final_cutter_early_is_from_above_the_ledge_onto_the_stage(self):
        early = {rows: [a for a in self.runs(rows) if (a.height_of(self.CUTTER) or -1) > 0] for rows in (self.HIGH | self.FINAL_CUTTER, self.HIGH | self.EARLY)}
        self.assertEqual(early[self.HIGH | self.FINAL_CUTTER], [])
        self.assertGreater(len(early[self.HIGH | self.EARLY]), 8)
        for a in early[self.HIGH | self.EARLY]:
            self.assertEqual((a.result, a.state), ('stage', self.LANDED), a.entered)


class NessTests(ClosedLoop):
    """PK Thunder: he steers it around into himself, in the game's own code, and it launches him the way it hits him."""
    NAME = 'Ness'
    JUMP, LEDGE, STAGE = 1, 2, 4
    # As low as he counts on it from, by how far out.
    LOWS = {LEDGE: {10: 75, 25: 75, 50: 65, 70: 56, 90: 29}, STAGE: {10: 33, 26: 45, 50: 45, 66: 27, 78: 12}}

    def thunder(self, cpu, rows, seed, out, h, vx=0., kbx=0.):
        """PK Thunder from right here: whether he counts on it, the way it launched him in degrees, and how it ended."""
        cpu.m.call('TestSeed', 1 + seed * 7919)
        cpu.begin(out, h, vx=vx, vy=-cpu.terminal, kbx=kbx, state=sim.FALL, jumps=2)
        cpu.hitlag, think, launch = 0, cpu.think, None

        def press(rows):
            think(rows)
            if cpu.now == 1:
                cpu.works = cpu.m.call('TestUpBReaches', rows)
                cpu.press(sim.sim.B, 0, 127)
        cpu.think = press
        try:
            for _ in range(400):
                result = cpu.step(rows)
                if launch is None and cpu.state == sim.NS_LAUNCH:
                    launch = math.degrees(math.atan2(*reversed(cpu.velocity)))
                if result:
                    break
        finally:
            del cpu.think
        return cpu.works, launch, result

    def test_he_makes_it_wherever_he_counts_on_it(self):
        for stage, side, lowest in ('Battlefield', 1, 75), ("Yoshi's Story", -1, 60):  # Its blast zone's close.
            cpu = sim.fighter(self.NAME, stage, side)
            for rows, lows in self.LOWS.items():
                for out, low in lows.items():
                    low = min(low, lowest)
                    for i, (up, vx, kbx) in enumerate(((0, 0, 0), (20, .9, 0), (20, -.9, 0), (10, 0, -1.2))):
                        works, launch, result = self.thunder(cpu, rows, out + i, out, up - low, vx, kbx)
                        key = stage, rows, out, up - low, vx, kbx, launch
                        if not vx and not kbx:
                            self.assertTrue(works, key)
                        if works:
                            self.assertIsNotNone(launch, key)
                            self.assertEqual(result, 'ledge' if rows == self.LEDGE else 'stage', key)

    def test_he_doesnt_always_come_in_the_same_way(self):
        cpu = sim.fighter(self.NAME, 'Battlefield')
        runs = [self.thunder(cpu, self.LEDGE | self.STAGE, seed, 45, -15) for seed in range(16)]
        self.assertEqual({result for *_, result in runs}, {'ledge', 'stage'})
        angles = [launch for _, launch, _ in runs]
        self.assertGreater(len({round(angle / 5) for angle in angles}), 3, angles)
        self.assertGreater(max(angles) - min(angles), 25, angles)

    def test_each_row_is_its_own(self):
        spots = [(h, d) for h in ('High', 'Level', 'Low') for d in ('Close', 'Near', 'Medium')]
        for rows, thunder, jump, ends in ((self.JUMP, False, True, {'ledge', 'stage'}), (self.LEDGE, True, False, {'ledge'}),
                                          (self.JUMP | self.LEDGE | self.STAGE, True, True, {'ledge', 'stage'})):
            runs = [a for _, a in sim.spread(self.NAME, 'Battlefield', rows, 4, spots=spots)]
            self.assertEqual(any(a.did(sim.NS_START) for a in runs), thunder, rows)
            self.assertEqual(any(a.did(sim.JUMP_F, sim.JUMP_B) for a in runs), jump, rows)
            self.assertEqual({a.result for a in runs if a.back}, ends, rows)

    def test_the_wall_meets_his_air_dodge_lower(self):
        """He curls up for it. Right at the ledge but still over it, he'd slide under Battlefield's lip."""
        runs = [a for _, a in sim.spread(self.NAME, 'Battlefield', 0xF, 10) if a.did(ESCAPE_AIR)]
        self.assertGreater(len(runs), 30)
        self.assertLessEqual(sum(not a.back for a in runs), 1, [a.entered for a in runs if not a.back])


class VanishTests(ClosedLoop):
    """Zelda's Farore's Wind and Mewtwo's Teleport, which share Sheik's code and rows."""
    START = {'Zelda': 352, 'Mewtwo': 356}
    LEDGE, STAGE, HIGH, JUMP = 1, 2, 4, 8
    JUMPS = 27, 28

    def runs(self, name, rows, samples=6, stage='Battlefield', heights=('High', 'Level', 'Low'), distances=('Close', 'Near', 'Medium')):
        spots = [(h, d) for h in heights for d in distances]
        return [a for _, a in sim.spread(name, stage, rows, samples, spots=spots)]

    def test_they_only_count_on_ones_that_work(self):
        """Falling at full speed with no jump left. They say yes from low down too, and it always makes it."""
        lows = {'Zelda': {30: 57, 45: 57, 60: 57, 75: 52, 90: 39, 110: 4}, 'Mewtwo': {30: 66, 45: 58, 60: 49, 75: 33, 90: 15}}
        for name, low in lows.items():
            for stage, side in ('Battlefield', 1), ('Final Destination', -1), ("Yoshi's Story", 1):
                cpu = sim.fighter(name, stage, side)
                think = cpu.think
                for out in 10, 20, 30, 45, 60, 75, 90, 110:
                    for h in (*range(-4, -80, -15), -low.get(out, 0)):
                        cpu.m.call('TestSeed', out * 7919 - h)
                        cpu.begin(out, h, vy=-cpu.terminal, state=sim.FALL, jumps=2)
                        cpu.hitlag = 0

                        def press(rows):
                            if cpu.now == 1:
                                think(rows)
                                cpu.works = cpu.m.call('TestVanishPressed', rows)
                                cpu.press(sim.sim.B, 0, 127)
                            elif cpu.works:
                                think(rows)
                        cpu.think = press
                        try:
                            result = cpu.run(0xF)
                        finally:
                            del cpu.think
                        if out in low and h == -low[out]:
                            self.assertTrue(cpu.works, (name, stage, out, h))
                        if cpu.works:
                            self.assertIn(result, ('ledge', 'stage'), (name, stage, out, h))

    def test_each_row_goes_its_own_way(self):
        for name, start in self.START.items():
            ends = {rows: [a.result for a in self.runs(name, rows) if a.did(start)] for rows in (self.LEDGE, self.STAGE, self.HIGH)}
            for rows, results in ends.items():
                self.assertGreater(len(results), 45, (name, rows))
            self.assertGreater(ends[self.LEDGE].count('ledge'), len(ends[self.LEDGE]) * 3 // 5, name)
            self.assertGreater(ends[self.HIGH].count('stage'), len(ends[self.HIGH]) * 3 // 5, name)
            self.assertGreater(ends[self.STAGE].count('stage'), ends[self.LEDGE].count('stage'), name)

    def test_a_slanted_wall_never_leaves_them_under_the_stage(self):
        """Final Destination's walls slant under it, and flying up into one stops them there."""
        for name in self.START:
            for stage in 'Final Destination', 'Battlefield':
                for a in self.runs(name, None, 12, stage, ('Low', 'Very Low'), ('Close',)):
                    self.assertTrue(a.back, (name, stage, a.entered))

    def test_mewtwo_teleports_once_his_jump_has_risen(self):
        """It drops 8 before it rises, so right after it he'd be lower than he started."""
        after = 0
        for stage in sim.STAGES:
            for a in self.runs('Mewtwo', self.LEDGE | self.JUMP, 4, stage, ('Low', 'Very Low')):
                states = [state for state, *_ in a.entered]
                for state, then in zip(states, states[1:]):
                    self.assertFalse(state in self.JUMPS and then == 356, (stage, a.entered))
                after += 356 in states and any(state in self.JUMPS for state in states)
        self.assertGreater(after, 5)

    def test_some_go_with_the_double_jump_still_in_hand(self):
        for name, start in self.START.items():
            saved = [not any(state in self.JUMPS for state, *_ in a.entered) for a in self.runs(name, None) if a.did(start)]
            self.assertGreater(sum(saved), 5, name)
        used = [any(state in self.JUMPS for state, *_ in a.entered) for a in self.runs('Zelda', None) if a.did(352)]
        self.assertGreater(sum(used), 5)


class SweetspotLaunchTests(ClosedLoop):
    """Knockback Height's Sweetspot: hitstun ends on a recovery mark, and it goes."""
    # One row on: what it goes with.
    ROWS = (('Fox', 1, SWEET_UPB), ('Fox', SIDEB_SWEETSPOT, SWEET_SIDEB), ('Falco', SIDEB_TO_LEDGE, SWEET_SIDEB),
            ('Fox', 1 << 30, SWEET_JUMP), ('Falcon', 1 << 6, SWEET_RAPTOR), ('Ganondorf', 1 << 6, SWEET_RAPTOR),
            ('Sheik', 1 << 1, SWEET_UPB), ('Samus', 1 << 2, SWEET_JUMP),
            ('Luigi', LG_SWEETSPOT, SWEET_UPB), ('Pikachu', 1 << 3, SWEET_UPB), ('Pikachu', 1 << 5, SWEET_UPB),
            ('Pichu', 1 << 3, SWEET_UPB), ('Pichu', 1 << 5, SWEET_UPB))

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        spots = [(name, rows, side, distance, seed) for name, rows in
                 [(name, None) for name in sim.CPUS] + [(name, rows) for name, rows, _ in cls.ROWS]
                 for side in (1, -1) for distance in sim.DISTANCES for seed in (1, 4, 7)]
        cls.runs = {}
        for key, run in zip(spots, sim.sweetspots(spots)):
            cls.runs.setdefault(key[:2], []).append((key, run))

    def test_every_cpu_goes_right_away_and_makes_it(self):
        for (name, _), runs in self.runs.items():
            for key, (move, spot, waited, result) in runs:
                self.assertNotEqual(move, 0, key)
                self.assertIsNotNone(waited, (key, spot))
                # Pikachu and Pichu roll their second zips, so the one that worked can take a few frames to come up again.
                self.assertLessEqual(waited, 3 if name in ('Pikachu', 'Pichu') else 1, (key, spot))
                self.assertIn(result, ('ledge', 'stage'), (key, spot))
        waits = [run[2] for runs in self.runs.values() for _, run in runs]
        self.assertGreater(waits.count(0) / len(waits), .9)

    def test_each_row_goes_with_its_own_move(self):
        for name, rows, move in self.ROWS:
            self.assertEqual({run[0] for _, run in self.runs[name, rows]}, {move}, (name, rows))

    def test_it_is_as_low_as_the_move_goes(self):
        """Not just anywhere it makes it from: the up-Bs are well under the ledge."""
        for name in 'Fox', 'Falcon', 'Ganondorf', 'Marth', 'Roy', 'Dr. Mario', 'Mario', 'Samus', 'Pikachu', 'Pichu', 'Luigi', 'Mr. Game & Watch', 'Zelda', 'Mewtwo', 'Donkey Kong', 'Link', 'Young Link', 'Bowser', 'Kirby', 'Ness':
            close = [run[1][1] for key, run in self.runs[name, None] if key[3] == 'Close']
            # Roy's falls off fast past 30 out, about where the knockback that's left takes him, and Mario's, Donkey Kong's and Bowser's don't go as low.
            self.assertLess(max(close), -30 if name in ('Roy', 'Mario', 'Donkey Kong', 'Bowser') else -35, (name, close))

    def test_knockback_distance_still_counts(self):
        for name in 'Fox', 'Falco', 'Sheik', 'Pikachu', 'Pichu', 'Donkey Kong', 'Ness':  # The ones whose recoveries go that far.
            for distance, (low, high) in sim.DISTANCES.items():
                outs = [run[1][0] for key, run in self.runs[name, None] if key[3] == distance]
                if (name, distance) != ('Falco', 'Far'):
                    self.assertTrue(all(low - 2 < out < high + 2 for out in outs), (name, distance, outs))

    def test_popo_belays_with_nana(self):
        for seed in 1, 4, 7:
            move, spot, waited, result = sim.sweetspot('Ice Climbers', None, 1, 'Near', seed, nana=True)
            self.assertEqual((move, waited), (SWEET_BELAY, 0), spot)
            self.assertIn(result, ('ledge', 'stage'), spot)
            self.assertLess(spot[1], -66, spot)
        self.assertEqual({run[0] for _, run in self.runs['Ice Climbers', None]}, {SWEET_BELAY_ALONE})

    def test_a_hit_before_it_goes_leaves_it_to_the_cpu(self):
        for percent, planned in (0, True), (200, False):
            cpu = sim.fighter('Fox', 'Battlefield')
            cpu.m.call('TestLaunchRows', 1)
            cpu.launch('Sweetspot', 'Near', .5)
            cpu.put(sim.PERCENT, percent, '>f')
            for _ in range(10):
                cpu.step(1)
            self.assertGreater(cpu.hitstun, 0)
            self.assertEqual(cpu.m.call('TestSweetMove') != 0, planned)


class Ground(sim.sim.Sim):
    """A fighter sliding to a stop on a flat floor, by the game's own friction."""
    FRICTION = 0x80084F3C
    patches = {0x80084A40: (0x3C608008, 0xC0234A4C, 0x4E800020, 0x3F800000)}  # The floor's multiplier: 1.

    def slides(self, speed):
        self.state = 0
        self.put(0xE0, 0, '>I')
        self.put(0xEC, speed)
        self.put(0x6F0 + 0x14C + 0xC, 1.0)
        gone = 0
        while self.get(0xEC):
            self.call(self.FRICTION, sim.sim.GOBJ)
            self.put(0xEC, self.get(0xEC) + self.get(0xE4))
            gone += self.get(0xEC)
        return gone


class ShineTests(ClosedLoop):
    """Knockback Distance's Fox Shine: everyone's knocked off the edge the way his shine really does it."""
    DAMAGE_AIR, TUMBLES = 86, 88  # DamageAir3 and DamageFlyN

    def launched(self, cpu, height='Low', rand=.5, rows=None):
        cpu.m.call('TestLaunchRows', cpu.m.call('TestDefaultRows', cpu.kind) if rows is None else rows)
        cpu.launch(height, 'Fox Shine', rand)
        return [cpu.m.call('TestLaunchInfo', key) for key in (MAG, ANGLE, DISTANCE, 4)]

    def test_its_knockback_is_the_shines(self):
        """The hitbox in PlFx.dat, put through the knockback formula with PlCo.dat's numbers and everyone's weight."""
        fox = sim.fighter('Fox', 'Battlefield').ft
        script, u32 = fox.actions[fox.states[360]][2], sim.windows.f.u32
        while (command := u32(fox.body, script) >> 26) != 11:  # To the one that makes its hitbox.
            self.assertNotEqual(command, 0)
            script += 4 * (sim.windows.WORDS[command - 10] if command >= 10 else 1)
        word = u32(fox.body, script + 12)
        angle, growth, set_kb = word >> 23, word >> 14 & 511, word >> 5 & 511
        self.assertEqual((angle, growth, set_kb, u32(fox.body, script + 16) >> 23), (0, 100, 80, 0))
        for name in sim.CPUS:
            cpu = sim.fighter(name, 'Battlefield')
            mag, launch_angle, distance, state = self.launched(cpu)
            plco = lambda offset: cpu.get(offset, base=move_sim.COMMON)  # noqa: E731
            weight = struct.unpack_from('>f', cpu.attributes, 0x88)[0] * plco(0xF4)
            hit = plco(0x118) * plco(0x110) + plco(0x114) * plco(0x118) * set_kb
            expected = .01 * growth * (plco(0x11C) * (plco(0xF8) - weight * plco(0xF8) / (1 + weight)) * hit + plco(0x120))
            self.assertAlmostEqual(mag / 1000, expected, delta=.01, msg=name)
            self.assertEqual((launch_angle, distance - (1 << 32)), (0, LAUNCH_OFF_LEDGE * 1000), name)
            # Marth and heavier stay out of tumble.
            self.assertEqual(state // 1000, self.TUMBLES if expected >= 80 else self.DAMAGE_AIR, (name, expected))
            self.assertEqual(expected >= 80, weight < .86, name)

    def test_its_the_same_at_every_height_and_percent(self):
        cpu = sim.fighter('Sheik', 'Battlefield')
        launches = {tuple(self.launched(cpu, height, rand)) for height in sim.HEIGHT_ROWS for rand in (0, .5, .999)}
        self.assertEqual(len(launches), 1, launches)
        self.assertEqual(cpu.m.call('TestSweetMove'), 0)

    def resets(self, cpu, side, inland):
        cpu.m.call('TestResets', side, inland)
        signed = lambda v: (v if v < 0x80000000 else v - 0x100000000) / 1000  # noqa: E731
        return [[signed(cpu.m.call('TestResetInfo', ply, key)) for key in range(13)] for ply in (0, 1)]

    def test_the_cpu_starts_where_the_shine_has_it_by_your_waveland(self):
        """The game's own flight from the hit, 6 frames after hitlag: the shine's 2nd and 3rd, Fox's jumpsquat, and the
        air dodge, which lands on the frame it starts. The reset puts the CPU there too, with that much less hitstun."""
        for name in sim.CPUS:
            cpu = sim.fighter(name, 'Final Destination')
            mag, *_, state = self.launched(cpu)
            there = cpu.out, cpu.h, *cpu.velocity, cpu.hitstun
            cpu.begin(-LAUNCH_OFF_LEDGE, 0, kbx=-mag * .03 / 1000, hitstun=int(.4 * mag / 1000), state=state // 1000)
            cpu.think = lambda rows, cpu=cpu: cpu.press(0)
            for _ in range(7 + 6):
                cpu.step(0)
            del cpu.think
            for ours, games in zip(there, (cpu.out, cpu.h, *cpu.velocity, cpu.hitstun)):
                self.assertAlmostEqual(ours, games, delta=.02, msg=(name, there))
            self.launched(cpu)
            for side, way in ((0, -1), (1, 1)):
                _, (x, y, facing, _, kbx, kby, vy, hitstun, *_, hitlag) = self.resets(cpu, side, 15)
                ledge = struct.unpack('>f', cpu.m.cpu.mem_read(cpu.m.symbols['ledge_positions'] + 8 * side, 4))[0]
                self.assertAlmostEqual((x - ledge) * way, there[0], delta=.02, msg=name)
                self.assertAlmostEqual(y, there[1], delta=.02, msg=name)
                self.assertAlmostEqual(kbx * way, mag * .03 / 1000 - 6 * .051, delta=.02, msg=name)
                self.assertEqual((facing, kby, hitstun, hitlag), (-way, 0, there[-1], 7), name)

    def test_you_start_in_a_waveland_that_stops_on_the_stage(self):
        """Facing the ledge, with the whole landing lag to go, and as fast as an air dodge can land unless that would slide
        off. The slide is the game's own."""
        for name, prefix in sim.CPUS.items():
            cpu = sim.fighter(name, 'Final Destination')
            self.launched(cpu)
            with open(ROOT / 'melee.iso', 'rb') as iso:
                ground = Ground(iso, prefix)
            ground.fly('N', 1)  # Sets it up.
            speeds = []
            for inland in (5, 15, 40, 85):
                for side, way in ((0, -1), (1, 1)):
                    you, _ = self.resets(cpu, side, inland)
                    ledge = struct.unpack('>f', cpu.m.cpu.mem_read(cpu.m.symbols['ledge_positions'] + 8 * side, 4))[0]
                    self.assertAlmostEqual((ledge - you[0]) * way, inland, delta=.01)
                    self.assertEqual((you[1], you[2], you[8], you[9], you[10], you[11], you[12]), (0, way, 0, 43, 10, 3, 7), name)
                    speed = you[3] * way
                    self.assertGreater(speed, 0, (name, inland))
                    self.assertLessEqual(ground.slides(speed), inland - 2 + .02, (name, inland))
                speeds.append(speed)
            self.assertEqual(speeds, sorted(speeds), name)
            self.assertLess(speeds[0], speeds[-1], name)

    def test_everything_else_still_starts_with_the_bair(self):
        cpu = sim.fighter('Fox', 'Final Destination')
        self.launched(cpu)
        cpu.launch('Low', 'Near')
        you, _ = self.resets(cpu, 1, 15)
        self.assertEqual((you[1], you[2], you[3], you[9]), (5, -1, 0, 67))  # AttackAirB

    def test_they_make_it_back_like_from_a_real_one(self):
        """Falco needs his Double Jump, which is Off to start."""
        for name in sim.CPUS:
            cpu = sim.fighter(name, 'Battlefield')
            for rows, back in ((None, name != 'Falco'), (cpu.m.call('TestDefaultRows', cpu.kind) | 1 << 4, True)) if name == 'Falco' else ((None, True),):
                for seed in range(3):
                    self.launched(cpu, rows=rows)
                    cpu.m.call('TestSeed', 1 + seed * 7919)
                    cpu.run(cpu.m.call('TestDefaultRows', cpu.kind) if rows is None else rows)
                    self.assertEqual(cpu.ended().back, back, (name, rows, seed, cpu.entered))


class HeldZips(sim.Fighter):
    """Two zips along set angles, from a spot in the air, with the stick let go after them."""

    def think(self, rows):
        zips, held = [entry[0] for entry in self.entered].count(sim.PK_ZIP), 0
        x, y = (math.cos(math.radians(self.aims[zips])), math.sin(math.radians(self.aims[zips]))) if zips < 2 else (0, 0)
        if self.state == sim.FALL:
            held, x, y = move_sim.B, 0, 1
        self.press(held, round(127 * x) * -self.side, round(127 * y))

    def sweetspots(self, out, h, first, second):
        """Whether the second zip takes him to the ledge, before he falls any farther to it."""
        self.aims = first, second
        self.begin(out, h, state=sim.FALL)
        self.hitlag = 0
        for _ in range(60):
            before = self.h
            result = self.step(0)
            zips = [entry[0] for entry in self.entered].count(sim.PK_ZIP)
            if result:
                return result == 'ledge' and zips > 1
            if zips > 1 and (self.h < before if second >= 0 else self.state == sim.PK_END and self.count >= 8):
                return False
        return False


class PikachuTests(ClosedLoop):
    """Quick Attack: he flies each one in his head before he goes."""
    NAME, PREFIX = 'Pikachu', 'Pk'
    ZIP_FRAMES = 5
    TOO_FAR = ()  # (way, Knockback Height, Distance) that never works.
    DEFAULTS = 0x1F  # Everything but Two Zips, Then Fall and To Stage.
    WAYS = ('Over the Ledge', 'Under the Ledge', 'One Zip', 'Two Zips, Then Fall', 'To Stage')

    def test_his_flight_is_the_games(self):
        cpu = sim.fighter(self.NAME, 'Final Destination')
        joints = lambda s: s.uc.mem_write(move_sim.PARTS, struct.pack('>I', move_sim.JOBJ) * 64)
        with open(sim.ROOT / 'melee.iso', 'rb') as iso:
            game = move_sim.Sim(iso, self.PREFIX)
        # Raw sticks: toward the ledge, up over it, straight up, tilted, down and away. No
        # longer than 127, like the ones he makes.
        for first, second in (((88, 88), (60, -110)), ((119, 40), (100, -78)), ((0, 127), (127, 0)), ((70, 50), (0, -127)),
                              ((60, -110), (88, 88)), ((-40, 119), (110, -30)), ((127, 0), (-50, 60))):
            # The game's own reading of a raw stick: 127 or 128 is all the way, and under .28 nothing.
            sticks = [tuple(v if abs(v) > .28 else 0. for v in (n / (127 if n > 0 else 128) for n in raw)) for raw in (first, second)]

            def stick(frame):
                ends = sum(state == sim.PK_END for _, state, _ in game.names)
                return sticks[0] if not ends else sticks[1] if ends == 1 else (0., 0.)
            path = game.fly('Hi', 30 + 2 * self.ZIP_FRAMES, stick, setup=joints)
            cpu.m.call('TestPikaFlight', *(v & 0xFFFFFFFF for v in (*first, *second)))
            flight = struct.unpack('>6f', bytes(cpu.m.cpu.mem_read(cpu.m.symbols['pika_flight'], 24)))
            self.assertEqual(sum(state == sim.PK_ZIP for _, _, state in path), 2 * self.ZIP_FRAMES)
            # The last frame of the startup, and of the pause after each zip.
            for i, frame in enumerate((13, 21 + self.ZIP_FRAMES, 29 + 2 * self.ZIP_FRAMES)):
                for axis in range(2):
                    self.assertAlmostEqual(flight[i * 2 + axis], path[frame - 1][axis], 2, (first, second, frame))

    def test_the_second_line_is_as_far_as_both_zips_sweetspot(self):
        """recovery_spots.two_zips, which the overlay draws, against the game's flight: its zips make it from just
        inside the line on legal stages, and nothing near them does from just outside. The deepest are under some
        stages' blast zones, where he can't be."""
        line = recovery_spots.two_zips(self.PREFIX)
        self.assertEqual(len(line), 46)
        with open(sim.ROOT / 'melee.iso', 'rb') as iso:
            box = recovery_spots.Box(move_sim.Sim(iso, self.PREFIX))
        spot = lambda angle, far: (box.reach / 2 + far * math.cos(math.radians(angle)), -box.y + far * math.sin(math.radians(angle)))
        # The line's aims are exact, and a stick's come in steps, so try the ones next to them too.
        steps = [(0, 0), *((a, b) for a in (0, -.5, .5) for b in (0, -.5, .5) if a or b)]
        cpu = HeldZips(sim.machine(), self.NAME)
        for stage in ('Battlefield', 'Final Destination', "Yoshi's Story"):
            cpu.place(stage)
            tried = 0
            for angle, far, first, second in line:
                out, h = spot(angle, far - .5)
                if cpu.ledge[1] + h > cpu.blast + 1:
                    tried += 1
                    self.assertTrue(any(cpu.sweetspots(out, h, first + a, second + b) for a, b in steps),
                                    (stage, angle, far, first, second))
            self.assertGreater(tried, 30, stage)
        # The stick can't aim just off straight, so those would really be straight.
        near = lambda aim: [a for a in range(aim - 4, aim + 5, 4) if a % 90 == 0 or 17 <= a % 90 <= 73]
        for angle, far, first, second in line[::3]:
            for a in near(first):
                for b in near(second):
                    self.assertFalse(cpu.sweetspots(*spot(angle, far + 2), a, b), (angle, far, a, b))

    def test_he_makes_it_back_from_everywhere(self):
        for stage in ('Final Destination', 'Battlefield', "Yoshi's Story"):
            for spot, a in self.attempts(self.NAME, stage, self.DEFAULTS, 1):
                self.assertTrue(a.back, (stage, spot))

    def test_he_makes_it_to_the_left_ledge(self):
        for spot, a in self.attempts(self.NAME, 'Battlefield', self.DEFAULTS, 1, side=-1):
            self.assertTrue(a.back, spot)

    def test_each_row_goes_its_own_way(self):
        for way, name in enumerate(self.WAYS):
            # Some double jump right to the ledge, with no zips.
            zipped = [(spot, a.way()) for spot, a in self.attempts(self.NAME, 'Battlefield', 1 | 1 << (2 + way), 4)
                      if a.zips() and (way, *spot[:2]) not in self.TOO_FAR]
            others = [(spot, went) for spot, went in zipped if went != way]
            self.assertLess(len(others) / len(zipped), .12, (name, others))  # One that can't work from there uses another.

    def test_a_fast_zip_grabs_the_way_the_game_checks(self):
        """At most 6 at a time. A zip that dips under the ledge before it's close enough doesn't grab, though a box
        around the whole frame has the ledge in its corner."""
        m = sim.machine()
        grabs = lambda *frame: m.call('TestSweepGrabs', *(round(v * 1000) & 0xFFFFFFFF for v in frame))  # noqa: E731
        self.assertFalse(grabs(16.6, -14.9, 8.2, -17.7))
        self.assertTrue(grabs(16.6, -11.0, 8.2, -13.8))  # A little higher does.
        self.assertTrue(grabs(9., 10., 5., -8.))  # Down past it, in 3 steps.
        self.assertFalse(grabs(20., -9., 12., -10.))  # Too far out.

    def test_the_default_rows_all_get_used(self):
        ways = [a.way() for _, a in self.attempts(self.NAME, 'Dream Land', self.DEFAULTS)]
        for way in range(3):
            self.assertGreater(ways.count(way), 5, self.WAYS[way])  # Of 40.

    def test_over_the_ledge_snaps_down_from_all_over(self):
        zips = [a.zips()[1] for _, a in self.attempts(self.NAME, 'Battlefield', 1 | 1 << 2) if a.way() == 0]
        self.assertLess(max(angle for _, _, angle in zips), 0)  # Down to it.
        self.assertGreater(max(h for _, h, _ in zips) - min(h for _, h, _ in zips), 20)
        self.assertGreater(max(out for out, _, _ in zips) - min(out for out, _, _ in zips), 30)
        for low, high in ((-91, -65), (-65, -35), (-35, 0)):  # Steep, diagonal and shallow.
            self.assertGreater(sum(low <= angle < high for _, _, angle in zips), 2, (low, high))

    def test_knockback_doesnt_throw_his_aim_off(self):
        """A zip ends the knockback he had left. When he counted on it going on, a third of these had to go another
        way between the zips."""
        cpu = sim.fighter(self.NAME, 'Battlefield')
        others = []
        for seed in range(1, 25):
            cpu.launch('High', 'Near', seed / 25)
            cpu.m.call('TestSeed', seed)
            while not cpu.step(1 << 2):
                pass
            attempt = cpu.ended()
            if attempt.way() != 0:
                others.append((seed, attempt.way()))
        self.assertLessEqual(len(others), 2, others)

    def test_a_zip_that_hits_someone_keeps_its_plan(self):
        cpu = sim.fighter(self.NAME, 'Battlefield')
        for seed in range(1, 9):
            cpu.launch('High', 'Near', seed / 9)
            cpu.m.call('TestSeed', seed)
            hit = False
            for _ in range(700):
                if cpu.state == sim.PK_ZIP and not hit:
                    cpu.hitlag, hit = 5, True
                if cpu.step(1 << 2):  # No Double Jump, which could take him to the ledge with no zip.
                    break
            self.assertEqual((hit, cpu.ended().way()), (True, 0), seed)

    def test_skull_bash_is_only_for_far_out(self):
        far = self.attempts(self.NAME, 'Dream Land', self.DEFAULTS, 6, spots=[(height, 'Far') for height in ('Very High', 'High', 'Level')])
        near = self.attempts(self.NAME, 'Dream Land', self.DEFAULTS, 1, spots=[(height, d) for height in sim.HEIGHTS for d in ('Close', 'Near')])
        self.assertTrue(any(a.did(sim.PK_BASH_START) for _, a in far))
        self.assertFalse(any(a.did(sim.PK_BASH_START) for _, a in near))


class PichuTests(PikachuTests):
    """Agility: the same moves with his own numbers. The rest of his are Pikachu's."""
    NAME, PREFIX = 'Pichu', 'Pc'
    ZIP_FRAMES = 8
    TOO_FAR = (2, 'Very Low', 'Far'),  # One zip of 35.


class HitMessageTests(unittest.TestCase):
    """What You Hit Them Out Of: the message with Recovery Punish Timing On."""
    FOX, YOSHI, SAMUS, SHEIK = 1, 14, 16, 7
    CHARGE, FLIGHT = 354, 355
    DAMAGE, FALL, AIR_DODGE, YOSHI_JUMP = 88, 29, 236, 27

    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')
        self.m.call('TestFlag', self.m.call('TestRecoveryPunishFlag'), 1)

    def string(self, pointer):
        return bytes(self.m.cpu.mem_read(pointer & 0xFFFFFFFF, 48)).split(b'\0', 1)[0].decode()

    def hit(self, kind, state, frame, after=DAMAGE, cpu=10, you=0, reeling=0, source=1):
        """(message, color) after one frame of hits, or None."""
        m = self.m
        m.call('TestHitSetup', kind, state, frame, reeling)
        m.call('TestHit', after, cpu, you, int(you > 0), source)
        words = struct.unpack('>7i', bytes(m.cpu.mem_read(m.symbols['message'], 28)))
        if not words[0]:
            return None
        self.assertEqual(words[:2], (1, 15))
        color = {m.call('TestColor', i): name for i, name in enumerate(('green', 'yellow', 'red'))}[words[2]]
        text, args = self.string(words[3]), list(words[4:])
        for i, kind in enumerate(re.findall('%([sd])', text)):
            text = text.replace('%' + kind, self.string(args[i]) if kind == 's' else str(args[i]), 1)
        for line in text.split('\n'):
            self.assertLessEqual(len(line), 32)
        return text, color

    def test_a_hit_says_the_move_its_frame_and_whether_it_was_open(self):
        for frame, how in ((10, ('open', 'green')), (19, ('open', 'green')), (20, ('beat its hit', 'yellow')),
                           (32, ('beat its hit', 'yellow')), (33, ('open', 'green'))):
            self.assertEqual(self.hit(self.FOX, self.CHARGE, frame), (f'Firefox Charge\nFrame {frame}: {how[0]}', how[1]))
        self.assertEqual(self.hit(self.SHEIK, self.AIR_DODGE, 35), ('Air Dodge\nFrame 35: open', 'green'))

    def test_trades_and_hits_you_take(self):
        self.assertEqual(self.hit(self.FOX, self.FLIGHT, 5, you=14), ('Firefox\nFrame 5: trade', 'yellow'))
        self.assertEqual(self.hit(self.FOX, self.FLIGHT, 5, self.FLIGHT, 0, 14), ('Firefox\nFrame 5: hit you', 'red'))
        # The rest of a move's hits, your own recoil and someone else's say nothing.
        self.assertIsNone(self.hit(self.FOX, self.FLIGHT, 5, self.FLIGHT, 0, 14, reeling=1))
        self.assertIsNone(self.hit(self.FOX, self.FLIGHT, 5, self.FLIGHT, 0, 14, source=0))

    def test_armor(self):
        self.assertEqual(self.hit(self.YOSHI, self.YOSHI_JUMP, 12, self.YOSHI_JUMP), ('Double Jump\nFrame 12: armor', 'yellow'))
        self.assertEqual(self.hit(self.YOSHI, self.YOSHI_JUMP, 12), ('Double Jump\nFrame 12: broke its armor', 'green'))

    def test_nothing_without_a_recovery_a_real_hit_or_the_setting(self):
        self.assertIsNone(self.hit(self.FOX, self.FALL, 5))
        self.assertIsNone(self.hit(self.FOX, self.CHARGE, 5, cpu=0))
        self.assertIsNone(self.hit(self.FOX, self.CHARGE, 5, self.CHARGE, 3))  # Fox's laser doesn't stop it.
        self.m.call('TestFlag', self.m.call('TestRecoveryPunishFlag'), 0)
        self.assertIsNone(self.hit(self.FOX, self.CHARGE, 5))

    def test_a_cpu_with_anothers_moves_has_its_own_names(self):
        FALCON, GANONDORF, UPB = 2, 25, 354
        self.assertEqual(self.hit(FALCON, UPB, 5), ('Falcon Dive\nFrame 5: open', 'green'))
        self.assertEqual(self.hit(GANONDORF, UPB, 5), ('Dark Dive\nFrame 5: open', 'green'))
        MARTH, ROY, UPB, SIDE_B = 18, 26, 368, 358
        self.assertEqual(self.hit(MARTH, UPB, 30), ('Dolphin Slash\nFrame 30: open', 'green'))
        self.assertEqual(self.hit(ROY, UPB, 30), ('Blazer\nFrame 30: open', 'green'))
        self.assertEqual(self.hit(MARTH, SIDE_B, 20), ('Dancing Blade\nFrame 20: open', 'green'))
        self.assertEqual(self.hit(ROY, SIDE_B, 20), ('Double-Edge Dance\nFrame 20: open', 'green'))
        MARIO, TORNADO = 0, 350
        self.assertEqual(self.hit(MARIO, TORNADO, 38)[0].split('\n')[0], 'Mario Tornado')
        self.assertEqual(self.hit(24, 374, 39), ('Fire\nFrame 39: open', 'green'))
        ZELDA, MEWTWO = 19, 16
        self.assertEqual(self.hit(ZELDA, 352, 20), ("Farore's Wind\nFrame 20: open", 'green'))
        self.assertEqual(self.hit(MEWTWO, 356, 5), ('Teleport\nFrame 5: open', 'green'))
        self.assertEqual(self.hit(MEWTWO, self.AIR_DODGE, 35), ('Air Dodge\nFrame 35: open', 'green'))
        DONKEY_KONG = 3
        self.assertEqual(self.hit(DONKEY_KONG, 382, 70), ('Spinning Kong\nFrame 70: open', 'green'))
        self.assertEqual(self.hit(DONKEY_KONG, 380, 40), ('Headbutt\nFrame 40: open', 'green'))
        for LINK in 6, 20:  # And Young Link.
            self.assertEqual(self.hit(LINK, 357, 60), ('Spin Attack\nFrame 60: open', 'green'))
            self.assertEqual(self.hit(LINK, 360, 40), ('Grapple\nFrame 40: open', 'green'))
        self.assertEqual(self.hit(5, 360, 48), ('Whirling Fortress\nFrame 48: open', 'green'))
        self.assertEqual(self.hit(4, 389, 10), ('Final Cutter\nFrame 10: open', 'green'))
        self.assertEqual(self.hit(8, 365, 50), ('PK Thunder 2\nFrame 50: open', 'green'))

    def test_every_cpus_recovery_has_a_name(self):
        names, i = set(), 0
        while (pointer := self.m.call('TestHitName', i)) & 0xFFFFFFFF != 0xFFFFFFFF:
            if pointer:
                names.add(self.string(pointer))
            i += 1
        self.assertGreater(len(names), 30)
        self.assertNotIn('Recovery', names)


class CharacterSelectTests(unittest.TestCase):
    def test_every_cpu_can_be_picked_on_the_character_select(self):
        """Change Characters' list and EventDesc's, which is by CSS icon (Sheik's is Zelda's)."""
        header, events = ((ROOT / 'src' / name).read_text(encoding='utf-8') for name in ('edgeguard.h', 'events.c'))
        kinds = re.findall(r'CKIND_(\w+)', re.search(r'Edgeguard_CPUKinds\[\] = {(.*?)}', header, re.S)[1])
        event = events[events.index('EventDesc Edgeguard = {'):]
        icons = re.findall(r'CSSID_(\w+)', re.search(r'\.cpu = (.*?)}', event, re.S)[1])
        names = {'SHEIK': 'ZELDA', 'FALCON': 'CAPTAIN_FALCON', 'ICECLIMBERS': 'ICE_CLIMBERS', 'DRMARIO': 'DOCTOR_MARIO',
                 'GAW': 'GAME_AND_WATCH', 'DK': 'DONKEY_KONG', 'YOUNGLINK': 'YOUNG_LINK'}
        self.assertEqual({names.get(kind, kind) for kind in kinds}, set(icons))  # Zelda and Sheik share one.
        self.assertEqual((len(set(kinds)), len(set(icons))), (len(kinds), len(icons)))
        self.assertEqual(len(kinds), len(sim.CPUS))


class LuigiCycloneFlagTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')

    def test_any_nonzero_flag_is_cleared_for_luigi(self):
        self.m.call('TestKind', KIND_LUIGI)
        self.m.call('TestRefreshCyclone')
        self.assertEqual(self.m.call('TestCycloneFlag'), 0)

    def test_every_attempt_starts_with_the_lift(self):
        # The flag's only cleared by a Cyclone touching down. A CPU never does
        # that, and a savestate brings back whatever the match started with.
        self.m.call('TestKind', KIND_LUIGI)
        self.assertEqual(self.m.call('TestResetCpuClears', 1), 0)

    def test_another_fighters_var_is_left_alone(self):
        self.m.call('TestKind', KIND_FOX)
        self.assertEqual(self.m.call('TestResetCpuClears', 1), 1)


class RecoveryRowSaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')

    def test_every_row_saves_and_loads(self):
        MORE, MORE2 = 32, 33  # TM_EG_RECOVERY_MORE, _MORE2
        menus = [(menu, self.m.call('TestRowCount', menu)) for menu in range(26)]
        self.assertEqual([count for _, count in menus], [13, 13, 8, 8, 7, 7, 5, 5, 6, 6, 4, 5, 6, 8, 7, 5, 6, 4, 5, 5, 4, 4, 4, 4, 6, 4])
        for menu, count in menus:
            for row in range(count):
                self.m.call('TestSaveRows', menu, 1 << row)
                self.assertEqual(self.m.call('TestLoadRows', menu), 1 << row, (menu, row))
            self.m.call('TestSaveRows', menu, (1 << count) - 1)
            self.assertEqual(self.m.call('TestLoadRows', menu), (1 << count) - 1, menu)
        # One menu's rows never touch another's. The ones On by default are saved when they're Off: Mr. Game &
        # Watch's, Donkey Kong's and Bowser's Double Jump, Link's Double Jump and Grapple, all of Zelda and Mewtwo's but
        # Air Dodge to Ledge, all of Kirby's but that and Final Cutter Early, and all of Ness's but that.
        self.assertEqual(self.m.call('TestReadPreference', MORE), 0xFFFFFF & ~(1 << 12 | 0b1111 << 16 | 0b111 << 21))
        self.assertEqual(self.m.call('TestReadPreference', MORE2), 0xFFFFFF & ~(1 | 1 << 2 | 0b11 << 6 | 1 << 10 | 0b10111 << 14 | 0b111 << 20))
        for menu, count in menus:
            self.assertEqual(self.m.call('TestLoadRows', menu), (1 << count) - 1, menu)

    def test_cpus_with_no_mask_of_their_own_start_with_their_default_rows(self):
        for menu, kind, rows in (17, 24, 1), (18, 19, 0b1111), (19, 16, 0b1111), (20, 3, 1), (21, 6, 0b11), (22, 20, 0b11), (23, 5, 1), (24, 4, 0b10111), (25, 8, 0b111):  # Mr. Game & Watch, Zelda, Mewtwo, Donkey Kong, the Links, Bowser, Kirby, Ness
            self.assertEqual((self.m.call('TestLoadRows', menu), self.m.call('TestDefaultRows', kind)), (rows, rows))

    def test_a_cpu_with_anothers_moves_shares_its_rows(self):
        PIKACHU, PICHU, FALCON, GANONDORF, MARTH, ROY, DR_MARIO, MARIO, LINK, YOUNG_LINK = 3, 13, 5, 14, 6, 15, 9, 16, 21, 22
        for a, b, count in (PIKACHU, PICHU, 8), (FALCON, GANONDORF, 7), (MARTH, ROY, 5), (DR_MARIO, MARIO, 6), (LINK, YOUNG_LINK, 4):
            for rows in 0b10100101 & (1 << count) - 1, 0b01011010 & (1 << count) - 1:
                for saved, loaded in (a, b), (b, a):
                    self.m.call('TestSaveRows', loaded, 0)
                    self.m.call('TestSaveRows', saved, rows)
                    self.assertEqual(self.m.call('TestLoadRows', loaded), rows)

    def test_old_saves_keep_their_rows_where_they_were(self):
        LUIGI, FOX = 15, 8  # TM_EG_RECOVERY_LUIGI, TM_EG_RECOVERY_FOX
        self.m.call('TestPreference', LUIGI, 0b10111)  # Double Jump to Green Missile, and Fast Mashing.
        self.assertEqual(self.m.call('TestLoadRows', 2), 0b1000111)
        self.m.call('TestPreference', FOX, 1 | 1 << 3 | 1 << 4 | 1 << 5)  # Low, Jump, Instant, Fast Fall.
        self.assertEqual(self.m.call('TestLoadRows', 0), 1 | 1 << 4 | 1 << 5 | 1 << 6)


class RecoverySpotsTests(unittest.TestCase):
    """The Player and CPU Recovery Sweetspots: every mark recovery_spots.h and edge_cancels.h draw, at both
    ledges (test_recovery_spots.py and test_edge_cancels.py check the marks themselves)."""
    GX_PIPE = 0xCC008000
    PLAYER, CPU = 0, 1
    MARIO, FOX, FALCON, SHEIK, POPO, PIKACHU, YOSHI, GAW = 0, 1, 2, 7, 10, 12, 14, 24
    # Ledge-grab boxes in tenths (snap x, y, height), from the ISO.
    BOXES = {FOX: (110, 130, 90), SHEIK: (110, 150, 110), FALCON: (90, 170, 110), MARIO: (120, 150, 100),
             PIKACHU: (90, 110, 100)}
    # Your blues, and the CPU's reds: up-B, side-B, double jump and air dodge.
    BLUES = UP_B, SIDE_B, DOUBLE_JUMP, AIR_DODGE = ((0x46, 0x82, 0xff, 0xff), (0x46, 0xbe, 0xff, 0xff), (0x9b, 0xb4, 0xff, 0xff),
                                                    (0x50, 0xff, 0xff, 0xff))
    REDS = (0xff, 0x46, 0x46, 0xff), (0xff, 0x82, 0x64, 0xff), (0xff, 0x82, 0xa5, 0xff), (0xff, 0xb9, 0xaf, 0xff)

    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'edgeguard-probe.elf', 'TestEdgeguardInit')
        self.writes = []
        self.m.cpu.mem_map(self.GX_PIPE & ~0xFFF, 0x1000)
        self.m.cpu.hook_add(UC_HOOK_MEM_WRITE, self.pipe_write, begin=self.GX_PIPE, end=self.GX_PIPE + 3)
        self.m.call('TestOverlayInit')

    def pipe_write(self, cpu, access, address, size, value, data):
        self.writes.append((size, value & ((1 << size * 8) - 1)))

    def fighter(self, ply, kind):
        self.m.call('TestOverlayFighter', ply, kind, *self.BOXES.get(kind, (110, 130, 90)))

    def vertices(self, name, *args):
        """Every vertex one call draws, in order, as (x, y, color)."""
        self.writes.clear()
        self.m.call(name, *args)
        vertices = []
        for i in range(0, len(self.writes), 7):
            x, y, z, *color = self.writes[i:i + 7]
            x, y = (struct.unpack('>f', struct.pack('>I', v[1]))[0] for v in (x, y))
            vertices.append((x, y, tuple(part[1] for part in color)))
        return vertices

    def drawn(self, pass_=2):
        return self.vertices('TestOverlayDraw', pass_)

    def spots(self, ply, orange=False, skip_dj=False):
        return self.vertices('TestSpotsOf', ply, orange, skip_dj)

    def test_both_rows_are_off_until_saved_on(self):
        self.m.call('TestLoadSettings')
        self.assertEqual([self.m.call('TestOverlayRow', row, key) for row in (0, 1) for key in (0, 1)], [0] * 4)
        for row in (0, 1):
            self.m.call('TestPreference', self.m.call('TestOverlayPreference', row), 1)
        self.m.call('TestLoadSettings')
        self.assertEqual([self.m.call('TestOverlayRow', row, key) for row in (0, 1) for key in (0, 1)], [1] * 4)

    def test_each_row_saves_its_own_setting(self):
        player, cpu = (self.m.call('TestOverlayPreference', row) for row in (0, 1))
        self.m.call('TestChangeOverlay', 1, 1)
        self.assertEqual((self.m.call('TestReadPreference', player), self.m.call('TestReadPreference', cpu)), (0, 1))
        self.m.call('TestChangeOverlay', 0, 1)
        self.m.call('TestChangeOverlay', 1, 0)
        self.assertEqual((self.m.call('TestReadPreference', player), self.m.call('TestReadPreference', cpu)), (1, 0))

    def test_nothing_draws_with_both_rows_off_or_on_other_passes(self):
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.FOX)
        self.assertEqual(self.drawn(), [])
        self.m.call('TestOverlayRows', 1, 1)
        self.assertEqual(self.drawn(0) + self.drawn(1), [])
        self.assertTrue(self.drawn(2))

    def test_yours_has_a_color_for_each_move_at_both_ledges(self):
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.FALCON)
        self.m.call('TestOverlayRows', 1, 0)
        drawn = self.drawn()
        self.assertEqual(drawn, self.spots(self.PLAYER))
        for color in self.BLUES:
            out = [abs(x) for x, _, c in drawn if c == color]
            for side in (-1, 1):
                self.assertTrue([1 for x, _, c in drawn if c == color and x * side > 0], (color, side))
            self.assertGreater(max(out), 85, color)  # Off the stage.

    def test_your_air_dodge_line_is_the_global_color(self):
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.FOX)
        self.m.call('TestOverlayRows', 1, 1)
        auto, green = self.drawn(), (0x8d, 0xff, 0x6e, 0xff)
        self.assertIn(self.AIR_DODGE, {c for _, _, c in auto})
        self.m.call('TestAirDodgeColor', 2)  # Green, by its place in the palette from White.
        self.assertEqual(self.drawn(), [(x, y, green if c == self.AIR_DODGE else c) for x, y, c in auto])

    def test_the_cpus_is_all_red_and_draws_before_yours(self):
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.SHEIK)
        cpu, yours = self.spots(self.CPU, True), self.spots(self.PLAYER)
        self.assertLessEqual({c for _, _, c in cpu}, {*self.REDS})
        self.assertIn(self.REDS[0], {c for _, _, c in cpu})
        self.m.call('TestOverlayRows', 1, 1)
        self.assertEqual(self.drawn(), cpu + yours)
        self.m.call('TestOverlayRows', 0, 1)
        self.assertEqual(self.drawn(), cpu)

    def test_platform_edge_cancels_and_the_kill_line_go_with_them(self):
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.FALCON)
        self.m.call('TestOverlayRows', 1, 0)
        without = self.drawn()
        kills = without[-4 * (int(448 / 24) + int(448 / 3.2)):]  # Xs all along the bottom, last.
        self.assertEqual({c for _, _, c in kills}, {self.UP_B})
        self.assertAlmostEqual(max(y for _, y, _ in kills) - min(y for _, y, _ in kills), 11.27, places=2)
        self.m.call('TestOverlayPlatform', -58, -20, 27)
        drawn = self.drawn()
        added = drawn[len(without) - len(kills):-len(kills)]
        self.assertEqual(drawn, without[:-len(kills)] + added + kills)
        self.assertEqual({c for _, _, c in added}, {self.SIDE_B})
        self.assertFalse([x for x, y, _ in added if -57 < x < -21])  # Nothing on the platform.
        self.assertEqual({x > 0 for x, *_ in added}, {True, False})  # One off each side of it.
        self.m.call('TestOverlayRows', 0, 1)  # Falcon has neither.
        self.assertEqual(self.drawn(), self.spots(self.CPU, True))

    def test_the_rows_leave_a_fighter_to_the_global_setting(self):
        """The global Recovery Sweetspots draws the same marks itself, so yours stop while it's On, and
        the CPU's only while it's for everyone."""
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.FALCON)
        cpu, yours = self.spots(self.CPU, True), self.spots(self.PLAYER)
        you, everyone = (self.m.call('TestRecoverySpotsFlag', i) for i in range(2))
        self.m.call('TestOverlayRows', 1, 1)
        self.m.call('TestFlag', everyone, 1)  # Nothing without the setting itself.
        self.assertEqual(self.drawn(), cpu + yours)
        self.m.call('TestFlag', you, 1)
        self.assertEqual(self.drawn(), [])
        self.m.call('TestFlag', everyone, 0)
        self.assertEqual(self.drawn(), cpu)

    def test_your_double_jump_is_left_to_dj_sweetspot(self):
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.FOX)
        self.m.call('TestOverlayRows', 1, 1)
        self.m.call('TestFlag', self.m.call('TestDJSweetspotFlag'), 1)
        drawn = self.drawn()
        self.assertEqual(drawn, self.spots(self.CPU, True) + self.spots(self.PLAYER, False, True))
        self.assertNotIn(self.DOUBLE_JUMP, {c for _, _, c in drawn})

    def test_knockback_never_moves_the_marks(self):
        self.fighter(self.PLAYER, self.FOX)
        self.fighter(self.CPU, self.FOX)
        self.m.call('TestOverlayRows', 1, 1)
        still = self.drawn()
        for ply in self.CPU, self.PLAYER:
            self.m.call('TestOverlayKnockback', ply, 900, -1200)
            self.assertEqual(self.drawn(), still)

    def test_every_character_has_marks_and_neither_row_is_greyed_out(self):
        for kind in range(27):
            if kind == 11:  # Nana.
                continue
            self.fighter(self.PLAYER, kind)
            self.fighter(self.CPU, kind)
            for rows in (1, 0), (0, 1):
                self.m.call('TestOverlayRows', *rows)
                self.assertTrue(self.drawn(), (kind, rows))
        self.assertEqual([self.m.call('TestOverlayRow', row, 2) for row in (0, 1)], [0, 0])

    def test_recovery_punish_timing_row_loads_and_sets_the_global_flag(self):
        """Recovery Punish Timing is the global setting: the row loads it and its changes
        write it, and nothing of Edgeguard's own."""
        m = self.m
        flag = m.call('TestRecoveryPunishFlag')
        self.assertEqual(flag, 37)
        # A toggle under CPU Recovery Sweetspots, with the other overlays.
        self.assertEqual([m.call('TestRecoveryPunishInfo', what) for what in (0, 1, 3)], [1, 1, 1])
        name = m.call('TestRecoveryPunishInfo', 2)
        self.assertEqual(bytes(m.cpu.mem_read(name, 30)).split(b'\0')[0], b'Recovery Punish Timing')
        m.call('TestLoadSettings')
        self.assertEqual([m.call('TestRecoveryPunishRow', key) for key in (0, 1)], [0, 0])
        m.call('TestFlag', flag, 1)
        m.call('TestLoadSettings')
        self.assertEqual([m.call('TestRecoveryPunishRow', key) for key in (0, 1)], [1, 1])
        own = range(m.call('TestRecoveryPunishInfo', 4))
        preferences = [m.call('TestReadPreference', i) for i in own]
        writes = m.call('TestFlagWrites')
        m.call('TestChangeRecoveryPunish', 0)
        self.assertEqual(m.call('TestFlagWrites'), writes + 1)
        m.call('TestLoadSettings')
        self.assertEqual(m.call('TestRecoveryPunishRow', 0), 0)
        m.call('TestChangeRecoveryPunish', 1)
        m.call('TestLoadSettings')
        self.assertEqual(m.call('TestRecoveryPunishRow', 0), 1)
        self.assertEqual([m.call('TestReadPreference', i) for i in own], preferences)

    def test_recovery_punish_timing_is_never_greyed_out(self):
        self.assertEqual(self.m.call('TestRecoveryPunishRow', 2), 0)  # Every character has its invincibility fuse.

    def test_the_standing_ecbs_are_the_gecko_codes(self):
        for slug, _, kind, *_, ecb in numbers.CHARACTERS:
            self.assertEqual(self.m.call('TestStandingFront', kind), round(ecb * 100), slug)
        self.assertEqual(self.m.call('TestStandingFront', self.GAW), 218)  # Posed the same way, Wait1.
        self.assertEqual(self.m.call('TestStandingFront', self.POPO), 200)  # The game's minimum.


if __name__ == '__main__':
    unittest.main()
