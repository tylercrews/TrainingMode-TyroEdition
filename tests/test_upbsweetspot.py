"""Execute the production Up-B Sweetspot event's Marth and up-B line, frame by frame."""
import importlib.util
import math
from pathlib import Path
import struct
import subprocess
import sys
import unittest
import test_settings as fixtures  # Puts build/test-deps on sys.path first.
from unicorn import UC_HOOK_MEM_WRITE
from test_lowlaser import load_probe

ROOT = Path(__file__).resolve().parents[1]
# The Gecko codes' generator, whose shapes the event's guides must match.
_spec = importlib.util.spec_from_file_location('upb_overlay_numbers', ROOT / 'scripts/upb_overlay_numbers.py')
numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(numbers)
sys.path.insert(0, str(ROOT / 'scripts'))
import recovery_spots as spots  # noqa: E402
DPAD_LEFT = 1
FSMASH_FRAME, DTILT_FRAME = 13, 7  # MARTH_FSMASH_FRAME, MARTH_DTILT_FRAME
FSMASH, DTILT, OFF = 0, 1, 2  # TMUpBMarth
FOX_UP_B = 354
FTKIND_FOX, FTKIND_FALCON, FTKIND_SHEIK, FTKIND_PIKACHU, FTKIND_FALCO = 1, 2, 7, 12, 22
FALCON_UP_B = 354
FALCON_PATH = 37.6, 11.9  # UpB_Info's rise and forward.
FALL_SPECIAL = 35
GX_PIPE = 0xCC008000
YELLOW = (0xff, 0xe0, 0x00, 0xff)
BLUE = (0x30, 0xc8, 0xff, 0xff)
DIM_BLUE = (0x1c, 0x6c, 0x94, 0xff)
WHITE = (0xff, 0xff, 0xff, 0xff)
GREEN = (0x00, 0xff, 0x00, 0xff)
PINK = (0xff, 0x60, 0xe0, 0xff)
FILL = (0x40, 0x00, 0x00, 0x40)  # Faint red, premultiplied.
GAP_FILL = 6 * 4 * 4  # Fox's and Falco's: 4 quads over each side of a gap, 6 sides in their ring.
RING = 8 + 16 + 16 + 12 + 3 * 3  # Fox's and Falco's ring: its four stretches and the bits through the ticks.


def build():
    subprocess.run([
        'C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w',
        '-ffreestanding', '-fno-builtin', '-msdata=none', '-mcpu=750', '-nostdlib',
        '-Wl,-Ttext=0x101000,-e,TestUpBLoaded,--unresolved-symbols=ignore-all',
        'tests/upbsweetspot_probe.c', '-o', 'build/upbsweetspot-probe.elf'
    ], cwd=ROOT, check=True)


class MarthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def start(self, marth=FSMASH):
        self.m = fixtures.Machine()
        load_probe(self.m, 'upbsweetspot-probe.elf', 'TestUpBLoaded')
        self.m.call('TestUpBInit', marth)

    def info(self, key):
        value = self.m.call('TestUpBInfo', key)
        return value - (1 << 32) if value >> 31 else value
    def step(self, frames=1): self.m.call('TestUpBThink', frames)
    def swings(self): return self.info(0)
    def freezes(self): return self.info(1)
    def swinging(self): return bool(self.info(2))
    def on_platform(self): return bool(self.info(4))
    def dtilts(self): return self.info(8)

    def test_marth_swings_as_the_attempt_starts_with_you_still_on_the_platform(self):
        self.start()
        self.step()
        self.assertTrue(self.on_platform())
        self.assertEqual(self.swings(), 1)
        self.assertTrue(self.swinging())

    def test_he_freezes_with_the_hitboxes_out_before_you_leave_the_platform(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.assertTrue(self.on_platform())
        self.assertEqual((self.freezes(), self.info(3)), (1, 0))
        self.assertEqual(self.info(5), 1)

    def test_he_freezes_on_the_last_frame_before_the_hitboxes_clear(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.assertEqual((self.info(9), self.info(5)), (FSMASH_FRAME, 1))

    def test_the_tipper_is_moved_over_the_ledge_on_that_freeze(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.assertEqual(self.info(6), -850)  # Over the left ledge, at -85.

    def test_the_hitboxes_just_linger_while_you_wait(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.step(200)
        self.assertEqual((self.swings(), self.freezes(), self.info(3), self.info(5)), (1, 1, 0, 1))

    def test_your_up_b_doesnt_start_anything(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.m.call('TestUpBStart', FOX_UP_B)
        self.step(5)
        self.assertEqual((self.swings(), self.freezes()), (1, 1))

    def test_a_reset_swings_again(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.m.call('TestUpBDown', DPAD_LEFT)
        self.step()
        self.m.call('TestUpBDown', 0)
        self.assertEqual(self.swings(), 2)
        self.assertEqual(self.info(3), 100)  # The savestate let go of the freeze.
        self.step(FSMASH_FRAME + 2)
        self.assertEqual(self.freezes(), 2)

    def test_a_finished_attempt_lets_the_swing_end(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.m.call('TestUpBFakeGrab')
        self.step()
        self.assertEqual(self.info(3), 100)

    def test_marth_off_leaves_him_standing(self):
        self.start(marth=OFF)
        self.step(FSMASH_FRAME + 2)
        self.assertEqual((self.swings(), self.dtilts(), self.freezes()), (0, 0, 0))
        self.assertFalse(self.swinging())

    def test_the_freeze_holds_if_anything_starts_him_moving_again(self):
        self.start()
        self.step(FSMASH_FRAME + 2)
        self.m.call('TestUpBRate', 100)
        self.step()
        self.assertEqual(self.info(3), 0)

    def test_down_tilt_swings_as_the_attempt_starts_instead_of_the_forward_smash(self):
        self.start(marth=DTILT)
        self.step()
        self.assertEqual((self.dtilts(), self.swings()), (1, 0))

    def test_down_tilt_freezes_on_its_first_active_frame(self):
        self.start(marth=DTILT)
        self.step(DTILT_FRAME - 1)
        self.assertEqual(self.freezes(), 0)
        self.step(3)
        self.assertEqual((self.freezes(), self.info(3), self.info(5)), (1, 0, 1))

    def test_it_stands_where_side_b_has_it_so_the_tip_reaches_past_the_ledge(self):
        self.start(marth=DTILT)
        self.step(DTILT_FRAME + 2)
        self.assertEqual(self.info(6), -880)  # 15 in from the ledge at -85, and 18 of reach.

    def test_down_tilt_stays_frozen_like_the_forward_smash(self):
        self.start(marth=DTILT)
        self.step(DTILT_FRAME + 2)
        self.m.call('TestUpBRate', 100)
        self.step(200)
        self.assertEqual((self.freezes(), self.info(3), self.info(5)), (2, 0, 1))

    def test_a_finished_attempt_lets_the_down_tilt_end(self):
        self.start(marth=DTILT)
        self.step(DTILT_FRAME + 2)
        self.m.call('TestUpBFakeGrab')
        self.step(3)
        self.assertEqual(self.info(3), 100)

    def test_changing_the_attack_waits_for_the_next_reset(self):
        self.start()
        self.step(2)
        self.m.call('TestUpBAttack', DTILT)
        self.step(FSMASH_FRAME)
        self.assertEqual((self.dtilts(), self.freezes(), self.info(3)), (0, 1, 0))  # Still the forward smash.
        self.m.call('TestUpBDown', DPAD_LEFT)
        self.step()
        self.m.call('TestUpBDown', 0)
        self.assertEqual((self.swings(), self.dtilts()), (1, 1))


class StartSpotTests(unittest.TestCase):
    """Where each fighter's angel platform puts them. The fixture's ledges are at
    (-85, 0) and (85, 0)."""
    MARIO, DK, BOWSER, NESS, GAW = 0, 3, 5, 8, 24
    DPAD_RIGHT = 2

    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'upbsweetspot-probe.elf', 'TestUpBLoaded')
        self.m.call('TestUpBInit', OFF)
        self.m.call('TestUpBThink', 1)

    def info(self, key):
        value = self.m.call('TestUpBInfo', key)
        return value - (1 << 32) if value >> 31 else value

    def placed(self, kind, button=DPAD_LEFT):
        """Where a D-pad reset on that ledge puts this fighter, and which way it faces."""
        self.m.call('TestUpBKind', kind)
        self.m.call('TestUpBDown', button)
        self.m.call('TestUpBThink', 1)
        self.m.call('TestUpBDown', 0)
        return self.info(10) / 10, self.info(11) / 10, self.info(12)

    def test_donkey_kong_starts_high_and_beyond_where_his_spin_sweetspots(self):
        self.assertEqual(self.placed(self.DK), (-190, 35, 1))
        self.assertEqual(self.placed(self.DK, self.DPAD_RIGHT), (190, 35, -1))

    def test_bowser_starts_far_enough_out_to_drift_in_first(self):
        self.assertEqual(self.placed(self.BOWSER), (-195, 15, 1))

    def test_fox_starts_above_where_holding_straight_sweetspots(self):
        self.assertEqual(self.placed(FTKIND_FOX), (-173, 7, 1))

    def test_mario_starts_20_above_his_blue_dot_under_the_ledge(self):
        self.assertEqual(self.placed(self.MARIO), (-110, -35, 1))

    def test_ness_keeps_the_old_spot(self):
        self.assertEqual(self.placed(self.NESS), (-125, 15, 1))

    def test_the_platform_stays_clear_of_the_bottom_blast_zone(self):
        self.assertEqual(self.placed(self.GAW)[1], -71)
        self.m.call('TestUpBBlastBottom', -91)  # Yoshi's Story's.
        self.assertEqual(self.placed(self.GAW)[1], -56)

    def test_the_platform_stays_clear_of_the_side_blast_zones(self):
        self.m.call('TestUpBBlastSide', 200)
        self.assertEqual(self.placed(self.BOWSER), (-180, 15, 1))
        self.assertEqual(self.placed(self.BOWSER, self.DPAD_RIGHT), (180, 15, -1))
        self.assertEqual(self.placed(self.DK), (-180, 35, 1))
        self.assertEqual(self.placed(self.NESS), (-125, 15, 1))


class UpBLineTests(unittest.TestCase):
    """The yellow line, read from the vertices the event sends to the GX pipe."""
    START = (-120, -40)

    @classmethod
    def setUpClass(cls): build()

    def setUp(self):
        self.m = fixtures.Machine()
        load_probe(self.m, 'upbsweetspot-probe.elf', 'TestUpBLoaded')
        self.m.cpu.mem_map(GX_PIPE & ~0xFFF, 0x1000)
        self.writes = []
        self.m.cpu.hook_add(UC_HOOK_MEM_WRITE, self.pipe_write, begin=GX_PIPE, end=GX_PIPE + 3)
        self.m.call('TestUpBInit', OFF)
        self.step()
        self.m.call('TestUpBStart', FALCON_UP_B)
        self.m.call('TestUpBKind', FTKIND_FALCON)
        self.move(*self.START)

    def pipe_write(self, cpu, access, address, size, value, data):
        self.writes.append((size, value & ((1 << size * 8) - 1)))

    def step(self, frames=1): self.m.call('TestUpBThink', frames)

    def move(self, x, y):
        self.m.call('TestUpBMove', x, y)
        self.step()

    def drawn(self, wanted):
        """Every vertex of one drawn frame in this color, in order, as (x, y)."""
        self.writes.clear()
        self.m.call('TestUpBDraw')
        vertices = []
        for i in range(0, len(self.writes), 7):
            x, y, z, *color = self.writes[i:i + 7]
            if tuple(part[1] for part in color) == wanted:
                vertices.append(tuple(round(struct.unpack('>f', struct.pack('>I', v[1]))[0], 3)
                                      for v in (x, y)))
        return vertices

    def everything(self):
        """All that one drawn frame sends the GPU, positions and colors."""
        self.writes.clear()
        self.m.call('TestUpBDraw')
        return list(self.writes)

    def yellow(self): return self.drawn(YELLOW)

    def cross(self, at):
        x, y, size = at[0], at[1], 2.5
        return [(x - size, y - size), (x + size, y + size), (x - size, y + size), (x + size, y - size)]

    def assert_line(self, x, y):
        """The line from the start through (x, y), as long as the whole path."""
        vertices = self.yellow()
        self.assertEqual(len(vertices), 7)
        start, end, dot = vertices[:3]
        self.assertEqual((start, dot), (self.START, end))
        out_x, out_y = x - self.START[0], y - self.START[1]
        scale = math.hypot(*FALCON_PATH) / math.hypot(out_x, out_y)
        self.assertAlmostEqual(end[0], self.START[0] + out_x * scale, places=2)
        self.assertAlmostEqual(end[1], self.START[1] + out_y * scale, places=2)
        self.assertEqual(vertices[3:], self.cross(self.START))

    def test_only_the_start_shows_until_the_up_b_has_risen(self):
        self.assertEqual(self.yellow(), self.cross(self.START))
        self.move(-121, -48)  # Mario and Peach drop before they rise.
        self.assertEqual(self.yellow(), self.cross(self.START))
        self.move(-110, -35)  # Not far enough yet for a frame of drift not to matter.
        self.assertEqual(self.yellow(), self.cross(self.START))

    def test_the_line_shows_the_angle_it_set_out_at(self):
        self.move(-112, -20)
        self.assert_line(-112, -20)

    def test_the_angle_doesnt_move_for_the_rest_of_the_up_b(self):
        self.move(-112, -20)
        for x, y in ((-100, -5), (-130, 0), (-90, 10), (-125, -30)):
            self.move(x, y)
            self.assert_line(-112, -20)

    def test_a_later_up_b_in_the_same_attempt_ignored_after_the_ledge_grab(self):
        self.move(-112, -20)
        self.m.call('TestUpBFakeGrab')
        self.step()
        self.m.call('TestUpBState', FALCON_UP_B)
        self.move(-100, 30)
        self.assert_line(-112, -20)

    def test_a_reset_clears_it(self):
        self.move(-100, -5)
        self.m.call('TestUpBDown', DPAD_LEFT)
        self.step()
        self.m.call('TestUpBDown', 0)
        self.assertEqual(self.yellow(), [])

    def test_game_and_watch_gets_a_place_to_up_b_from(self):
        self.m.call('TestUpBGameAndWatch')
        # The X sits at (-85, 0) in this fixture: no ECB or ledge box.
        fast, slow, dot = self.drawn(BLUE)[:3]
        self.assertEqual(fast, dot)
        self.assertEqual(fast, (-94.1, -75.6))
        self.assertEqual(slow, (-96.9, -65.8))

    def test_game_and_watch_shows_the_full_stick_angle_too(self):
        self.m.call('TestUpBGameAndWatch')
        fast, slow, dot = self.drawn(DIM_BLUE)[:3]
        self.assertEqual(fast, dot)
        # Held toward the stage, with the game's own code (test_recovery_spots.py).
        self.assertAlmostEqual(fast[0], -85 - 37.4, 1)
        self.assertAlmostEqual(fast[1], -66.3, 1)

    def assert_at(self, vertices, points):
        self.assertEqual(len(vertices), len(points))
        for vertex, point in zip(vertices, points):
            self.assertAlmostEqual(vertex[0], point[0], 1)
            self.assertAlmostEqual(vertex[1], point[1], 1)

    def on_top(self): return self.m.call('TestUpBOnTopVertices')

    # The probe's aimed fixtures (TestUpBAimed): the X at (-85, 0) on the left
    # ledge, Firefox's 81.6 for any stick past 0.5 of |x| + |y|, and Sheik's
    # 20 * (tilt + 1) past a 0.5 tilt, with PlCo.dat's 0.28 deadzones.
    FIXTURES = {FTKIND_FOX: ('fox', lambda tilt: 81.6), FTKIND_FALCO: ('falco', lambda tilt: 81.6),
                FTKIND_SHEIK: ('sheik', lambda tilt: 20 * (tilt + 1)),
                FTKIND_PIKACHU: ('pikachu', lambda tilt: 5 * (4 * tilt + 5.9))}

    def generated(self, kind, b0xx, box=None):
        """What the Gecko generator draws for the fixture: points by color, in
        order. box is a ledge-grab box (width, y offset, height); the fixture's
        ECB is 0, so the X is half the width out."""
        slug, distance = self.FIXTURES[kind]
        n = {'target': (0, 0), 'distance': distance, 'threshold': .5, 'stick': numbers.stick(.28, .28)}
        if box:
            width, y_offset, height = box
            n['target'], n['snap'] = (width / 2, -y_offset), (width / 2, -y_offset + height / 2)
        drawn = {}
        for _, _, color, points, _ in numbers.aimed_shapes(slug, n, b0xx):
            drawn.setdefault(tuple(color.to_bytes(4, 'big')), []).extend((-85 - x, y) for x, y in points)
        return drawn

    def assert_dot(self, vertices, point):
        self.assertLess(min(math.hypot(x - point[0], y - point[1]) for x, y in vertices), .05)

    def at_angle(self, degrees, radius, center=(-85, 0)):
        """A point on a ring around the X, by ring angle: 90 above it, 0 out past the ledge."""
        a = math.radians(degrees)
        return (center[0] - math.cos(a) * radius, center[1] + math.sin(a) * radius)

    def test_fox_and_falcos_ring_leaves_out_what_the_stick_cant_aim(self):
        gap = math.degrees(math.atan2(23, 76))  # The least tilted axis, with the most the circle allows.
        for kind in FTKIND_FOX, FTKIND_FALCO:
            with self.subTest(kind=kind):
                self.m.call('TestUpBAimed', kind)
                ring = self.drawn(BLUE)
                # Four stretches of 81.6 around the X: over the stage from 43 past straight up,
                # out and up, out and down, and in under the stage to 30 degrees short of level,
                # each ending 16.84 short of straight.
                self.assertEqual(len(ring), RING)
                self.assert_at([ring[0], ring[7], ring[8], ring[23], ring[24], ring[39], ring[40], ring[51]],
                               [self.at_angle(a, 81.6) for a in (133, 90 + gap, 90 - gap, gap, -gap, gap - 90,
                                                                 -90 - gap, -150)])
                # Then a bit of ring through each straight mark: 2 degrees either side.
                self.assert_at(ring[52:], [self.at_angle(straight + 2 - 2 * i, 81.6)
                                           for straight in (90, 0, -90) for i in range(3)])
                self.assert_at(ring, self.generated(kind, False)[BLUE])
                # After the ledge lines: a tick across the ring above, level with and below the X.
                ticks = self.drawn(WHITE)[4:10]
                self.assert_at(ticks, [(-85, 75.6), (-85, 87.6), (-160.6, 0), (-172.6, 0), (-85, -75.6), (-85, -87.6)])
                self.assert_at(ticks, self.generated(kind, False)[WHITE])
                self.assertEqual(self.drawn(DIM_BLUE), [])
                self.assertEqual(self.on_top(), RING + 6)  # The gap fill is depth tested.

    def test_fox_and_falcos_ring_goes_on_over_the_stage_to_just_short_of_45_past_straight_up(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        ring, fill = self.drawn(BLUE), self.drawn(FILL)
        # From 133 degrees (43 past straight up, inward over the stage) to where the gap
        # after straight up starts, and that gap filled red from 2 past straight up.
        self.assert_at(ring[:8], [self.at_angle(133 - (133 - 90 - self.GAP) * i / 7, 81.6) for i in range(8)])
        self.assert_at(fill[:16], self.gap_fill((-85, 0), (-85, 0))[:16])
        self.assert_at([fill[0], fill[15]], [self.at_angle(92, 75.6), self.at_angle(90 + self.GAP, 75.6)])
        self.assertTrue(all(x > -85 for x, _ in ring[:8]))  # Over the stage, inside the ledge.

    def gap_fill(self, center_above, center_below, inner=81.6 - 6, outer=81.6 + 6):
        """Fox's gap fill, in order: each side of each gap that's inside the
        ring's span, from 2 degrees off straight (left clear, since straight
        aims) to the gap's edge, in 4 quads from 6 inside the ring to 6 outside,
        where the ticks reach, around the snap above level and the X below."""
        g, quads = self.GAP, []
        for straight, side in ((90, 1), (90, -1), (0, 1), (0, -1), (-90, 1), (-90, -1)):
            center = center_above if straight + side * g / 2 > 0 else center_below
            for i in range(4):
                a0, a1 = (straight + side * (2 + (g - 2) * j / 4) for j in (i, i + 1))
                quads += [self.at_angle(a0, inner, center), self.at_angle(a0, outer, center),
                          self.at_angle(a1, outer, center), self.at_angle(a1, inner, center)]
        return quads

    def test_fox_and_falcos_gaps_are_filled_faint_red(self):
        for kind in FTKIND_FOX, FTKIND_FALCO:
            with self.subTest(kind=kind):
                self.m.call('TestUpBAimed', kind)
                fill = self.drawn(FILL)
                # A band along the ring, as far in and out as the ticks.
                self.assert_at(fill, self.gap_fill((-85, 0), (-85, 0)))
                self.assert_at(fill, self.generated(kind, False)[FILL])

    def test_above_level_the_gap_fill_goes_around_the_snap(self):
        self.fox_box()
        fill, generated = self.drawn(FILL), self.generated(FTKIND_FOX, False, (11, 13, 9))
        self.assert_at(fill, generated[FILL])
        self.assert_at(fill, self.gap_fill(self.SNAP, self.X))
        # Each side's far edge is where the ring stops: the last quad's far corners.
        ring = self.drawn(BLUE)
        for side, end, center in ((0, 7, self.SNAP), (1, 8, self.SNAP), (2, 23, self.SNAP), (3, 24, self.X),
                                  (4, 39, self.X), (5, 40, self.X)):
            out = (ring[end][0] - center[0], ring[end][1] - center[1])
            self.assert_at([fill[side * 16 + 14], fill[side * 16 + 15]],
                           [(center[0] + out[0] * r / 81.6, center[1] + out[1] * r / 81.6) for r in (87.6, 75.6)])

    def test_the_gap_fill_leaves_each_straight_direction_clear(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        fill = self.drawn(FILL)
        # Each side's first quad starts 2 degrees off straight: straight up from below the
        # X stays clear between the two sides under it, which meet nowhere.
        self.assert_at([fill[64], fill[65], fill[80], fill[81]],
                       [self.at_angle(-88, 75.6), self.at_angle(-88, 87.6), self.at_angle(-92, 75.6), self.at_angle(-92, 87.6)])
        angles = [math.degrees(math.atan2(y, -85 - x)) for x, y in fill]
        self.assertFalse([a for a in angles if abs(a + 90) < 1.99 or abs(a) < 1.99 or abs(a - 90) < 1.99])

    def test_the_gap_fill_hides_behind_fighters_and_the_guides_draw_once_a_frame(self):
        # The lines draw over the stage; the fill is depth tested, so fighters and
        # items in front of it hide it. The match camera renders passes 0 to 2:
        # only the last draws, or the translucent fill would stack.
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.assertEqual(len(self.drawn(FILL)), GAP_FILL)
        self.assertEqual(self.on_top(), RING + 6)
        self.assertEqual([self.m.call('TestUpBDrawPass', p) for p in (0, 1, 2)], [0, 0, RING + 6])
        self.writes.clear()
        self.m.call('TestUpBDrawPass', 0)
        self.assertEqual(self.writes, [])

    def test_pikachus_second_line_is_how_far_both_zips_go(self):
        self.m.call('TestUpBAimed', FTKIND_PIKACHU)
        drawn = self.drawn(BLUE)
        self.assert_at(drawn, self.generated(FTKIND_PIKACHU, False)[BLUE])
        far = numbers.two_zips('pikachu')
        self.assertEqual(len(far), 46)
        self.assert_at(drawn[:46], [self.at_angle(90 - 4 * i, r) for i, r in enumerate(far)])
        self.assertEqual({round(math.hypot(x + 85, y), 1) for x, y in drawn[46:]}, {49.5})  # The first zip's ring.
        self.assertEqual(self.on_top(), 0)
        self.m.call('TestUpBAimed', FTKIND_SHEIK)
        self.assertEqual(len(self.drawn(BLUE)), len(self.generated(FTKIND_SHEIK, False)[BLUE]))
        self.m.call('TestUpBAimed', FTKIND_PIKACHU)
        self.m.call('TestUpBB0XX', 1)  # Those have dots of their own.
        self.assertFalse(any(math.hypot(x + 85, y) > 60 for x, y in self.drawn(BLUE)))

    def test_only_fox_and_falcos_ring_gets_gap_fill(self):
        self.m.call('TestUpBAimed', FTKIND_SHEIK)
        self.assertEqual(self.drawn(FILL), [])
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBB0XX', 1)
        self.assertEqual(self.drawn(FILL), [])

    def test_fox_aim_lines_also_draw_over_the_stage(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.step()  # Up-B state 354 is his charge.
        self.drawn(BLUE)
        self.assertEqual(self.on_top(), RING + 6 + 2 + 2 + 1)  # The ring, ticks, both lines and the dot.

    def test_sheiks_band_follows_the_least_tilt_that_aims_and_stays_behind_the_stage(self):
        self.m.call('TestUpBAimed', FTKIND_SHEIK)
        full, least, generated = self.drawn(BLUE), self.drawn(DIM_BLUE), self.generated(FTKIND_SHEIK, False)
        self.assertEqual((len(full), len(least)), (16 + 16 + 3 * 3, 31 + 31 + 3 * 3))
        # A bit of each through the ends of the straight marks: the blue at 40, the dim at 30.
        self.assert_at(full[32:35], [self.at_angle(92 - 2 * i, 40) for i in range(3)])
        self.assert_at(least[62:65], [self.at_angle(92 - 2 * i, 30) for i in range(3)])
        self.assert_at(full, generated[BLUE])
        self.assert_at(least, generated[DIM_BLUE])
        # The least-tilt edge starts at the ring, 23/80 across needing nearly a full
        # tilt so close to straight, and is the 0.5 threshold's 30 halfway round.
        self.assert_at([least[0], least[15], least[30]],
                       [self.at_angle(73.16, 20 * (1 + .2875 / math.cos(math.radians(73.16)))),
                        self.at_angle(45, 30), self.at_angle(16.84, 20 * (1 + .2875 / math.sin(math.radians(16.84))))])
        # Straight up, down and across, any tilt past the threshold works: from 30 out to 40.
        marks = self.drawn(WHITE)[4:10]
        self.assert_at(marks, [(-85, 30), (-85, 40), (-115, 0), (-125, 0), (-85, -30), (-85, -40)])
        self.assert_at(marks, generated[WHITE])
        self.assertEqual(self.on_top(), 0)

    def test_b0xx_angles_draw_a_dot_for_each_of_foxs_instead_of_the_ring(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBB0XX', 1)
        dots, generated = self.drawn(BLUE), self.generated(FTKIND_FOX, True)
        # Mod X and Mod Y, with C-buttons or not, up and down toward the stage, up away
        # from it under the stage, as far as its 30 degrees short of level, and down
        # and away over it, as far as 43 past straight down.
        self.assertEqual(len(dots), 10 + 10 + 8 + 5)
        self.assert_at(dots, generated[BLUE])
        # Mod X up and toward the stage, with B: (73, 31), 23 degrees, from below and out.
        self.assert_dot(dots, (-85 - 81.6 * 73 / math.hypot(73, 31), -81.6 * 31 / math.hypot(73, 31)))
        # No modifier: straight up, down and across, and the diagonals.
        self.assert_at(self.drawn(WHITE)[4:10], generated[WHITE])
        self.assertEqual(len(generated[WHITE]), 6)
        self.assertEqual(self.drawn(DIM_BLUE), [])  # B moves Fox's under half a degree.
        self.assertEqual(self.on_top(), 33 + 6)

    def test_b0xx_angles_for_sheik_also_show_the_shorter_spots_without_b(self):
        self.m.call('TestUpBAimed', FTKIND_SHEIK)
        self.m.call('TestUpBB0XX', 1)
        generated = self.generated(FTKIND_SHEIK, True)
        # After the ledge lines; before the bar over the X, then the X.
        blue, dim, white = self.drawn(BLUE), self.drawn(DIM_BLUE), self.drawn(WHITE)[4:-6]
        self.assertEqual((len(blue), len(dim), len(white)), (25, 16, 5))
        self.assert_at(blue, generated[BLUE])
        self.assert_at(dim, generated[DIM_BLUE])
        self.assert_at(white, generated[WHITE])
        # Mod X up toward the stage: 59, 25 without B is 0.80 of a tilt, so 36 away.
        tilt = math.hypot(59, 25) / 80
        self.assert_dot(dim, (-85 - 20 * (tilt + 1) * 59 / math.hypot(59, 25), -20 * (tilt + 1) * 25 / math.hypot(59, 25)))
        self.assertEqual(self.on_top(), 0)

    def test_b0xx_angles_keep_the_live_lines(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBB0XX', 1)
        self.step()
        self.drawn(BLUE)
        self.assertEqual(self.on_top(), 33 + 6 + 2 + 2 + 1)

    def test_b0xx_angles_leave_the_paths_alone(self):
        self.m.call('TestUpBGameAndWatch')
        before = self.drawn(BLUE)
        self.m.call('TestUpBB0XX', 1)
        self.assertEqual(self.drawn(BLUE), before)

    # Fox's ledge-grab box (TestUpBBox, in tenths): 11 out from his position (the
    # fixture's ECB is 0), 9 tall, centered 13 up. The X is 5.5 out and 13 down,
    # and the box's top, where coming down grabs, 4.5 above it.
    FOX_BOX = (110, 130, 90)
    X, SNAP = (-90.5, -13), (-90.5, -8.5)
    GAP = math.degrees(math.atan2(23, 76))

    def fox_box(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBBox', *self.FOX_BOX)

    def test_the_ring_above_goes_around_where_coming_down_snaps_to_the_ledge(self):
        self.fox_box()
        ring, generated = self.drawn(BLUE), self.generated(FTKIND_FOX, False, (11, 13, 9))
        self.assert_at(ring, generated[BLUE])
        # Over the stage and out and up around the snap, then out and down around the X.
        self.assert_at([ring[0], ring[8], ring[23], ring[24], ring[39]],
                       [self.at_angle(133, 81.6, self.SNAP), self.at_angle(90 - self.GAP, 81.6, self.SNAP),
                        self.at_angle(self.GAP, 81.6, self.SNAP), self.at_angle(-self.GAP, 81.6, self.X),
                        self.at_angle(self.GAP - 90, 81.6, self.X)])
        # The bit through straight up, then across and down.
        self.assert_at(ring[52:55], [self.at_angle(92 - 2 * i, 81.6, self.SNAP) for i in range(3)])
        self.assert_at(ring[55:58], [self.at_angle(2 - 2 * i, 81.6, self.X) for i in range(3)])
        # Straight down onto the snap, and across and up to the X.
        ticks = self.drawn(WHITE)[4:10]
        self.assert_at(ticks, [(-90.5, 67.1), (-90.5, 79.1), (-166.1, -13), (-178.1, -13), (-90.5, -88.6), (-90.5, -100.6)])
        self.assert_at(ticks, generated[WHITE])

    def test_a_bar_over_the_x_marks_the_snap(self):
        self.fox_box()
        white = self.drawn(WHITE)
        self.assert_at(white[10:12], [(-93, -8.5), (-88, -8.5)])
        self.assert_at(white[12:], self.cross(self.X))

    def test_b0xx_dots_coming_down_start_from_the_snap(self):
        self.fox_box()
        self.m.call('TestUpBB0XX', 1)
        generated = self.generated(FTKIND_FOX, True, (11, 13, 9))
        dots, white = self.drawn(BLUE), self.drawn(WHITE)[4:10]
        self.assert_at(dots, generated[BLUE])
        self.assert_at(white, generated[WHITE])
        self.assert_dot(white, (-90.5, -8.5 + 81.6))  # Straight down.
        self.assert_dot(white, (-90.5 - 81.6, -13))  # Straight across.
        self.assert_dot(white, (-90.5, -13 - 81.6))  # Straight up.

    def charge(self, at, stick):
        """Fox's charge from `at`, holding the stick (in thousandths); returns
        the white line to aim along, after the ledge lines, ticks and bar."""
        self.fox_box()
        self.m.call('TestUpBStick', *stick)
        self.move(*at)
        return self.drawn(WHITE)[12:14]

    def test_from_above_the_snap_the_white_line_aims_at_it(self):
        self.assert_at(self.charge((-150, 40), (0, 1000)), [(-150, 40), self.SNAP])

    def test_from_below_it_the_white_line_aims_at_the_x(self):
        self.assert_at(self.charge((-150, -40), (0, 1000)), [(-150, -40), self.X])
        self.assert_at(self.charge((-150, -10), (0, 1000)), [(-150, -10), self.X])  # Inside the box's height.

    def test_coming_down_into_the_box_is_green(self):
        # 76.8 from the snap, aimed at it: the travel reaches the box with 4.8 to spare.
        self.charge((-150, 40), (775, -632))
        line = self.drawn(GREEN)
        self.assertEqual(len(line), 3)  # The line and its dot.
        self.assertTrue(line[1][1] < -8.5)

    def test_ending_just_above_the_box_is_yellow(self):
        # 83.4 from the snap, aimed at it: the travel stops 1.8 short, above the
        # box, and only falls into the grab after.
        self.charge((-150, 50), (713, -701))
        line = self.drawn(YELLOW)
        self.assertEqual(len(line), 3)
        self.assertTrue(-8.5 < line[1][1] < -6)

    # Knockback that's left (TestUpBKnockback, thousandths a frame) carries Fox on
    # through his up-B, which only the live lines show: the guides stay put. It
    # loses 0.051 a frame along its own direction, so from speed v the next
    # n = floor(v / 0.051) frames move him n v - 0.051 n (n + 1) / 2.
    FALL, DAMAGE_FLY_N = 29, 88

    def carry(self, speed, decays=0):
        """How far knockback of `speed` carries, once `decays` frames have taken it down."""
        speed -= .051 * decays
        n = int(speed / .051)
        return n * speed - .051 * n * (n + 1) / 2

    def ring(self):
        """Fox's ring in its own colors: the gap fill, the ring's stretches and
        the bits through the ticks, then the ticks, after the ledge lines."""
        return self.drawn(FILL) + self.drawn(BLUE) + self.drawn(WHITE)[4:10]

    def test_knockback_never_moves_the_guides(self):
        for kind in FTKIND_FOX, FTKIND_FALCO, FTKIND_SHEIK:
            self.m.call('TestUpBKnockback', 0, 0)
            self.m.call('TestUpBAimed', kind)
            self.m.call('TestUpBState', self.FALL)
            self.m.call('TestUpBHitstun', 0, 0, 0, 255)
            still, on_top = self.everything(), self.on_top()
            self.assertTrue(still)
            for state, hitstun, x, y in ((self.FALL, 0, 0, -1000), (self.FALL, 0, 900, -1200),
                                         (self.DAMAGE_FLY_N, 200, -1500, 1500)):
                with self.subTest(kind=kind, state=state, kb=(x, y)):
                    self.m.call('TestUpBState', state)
                    self.m.call('TestUpBHitstun', hitstun, 0, 0, 255)
                    self.m.call('TestUpBKnockback', x, y)
                    self.assertEqual(self.everything(), still)
                    self.assertEqual(self.on_top(), on_top)

    def test_while_charging_the_live_lines_take_the_knockback(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBKnockback', 0, -1000)
        self.m.call('TestUpBState', FOX_UP_B)  # His charge: it launches 9.3 lower.
        self.assertAlmostEqual(self.carry(1), 9.31, 2)
        self.assert_at(self.charge((-150, 40), (0, 1000)), [(-150, 40 - self.carry(1)), self.SNAP])

    # The Knockback rows (TestUpBKnockbackRows, by index): Off, 50, 75, 100, ...,
    # and Down, Down and Away, Away, Up and Away, Up. 100 knockback has 40 frames
    # of hitstun, leaving 0.03 * 100 - 0.051 * 39 = 1.011 a frame as it ends.
    KB_100, DOWN, DOWN_AWAY, UP_AWAY = 3, 0, 1, 3

    def reset(self):
        """A D-pad reset on the left ledge: back on the platform for a new attempt."""
        self.m.call('TestUpBDown', DPAD_LEFT)
        self.step()
        self.m.call('TestUpBDown', 0)

    def on_platform(self):
        """Fox standing on the platform off the left ledge, his ring with no knockback."""
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.reset()
        self.assertEqual(self.m.call('TestUpBInfo', 4), 1)
        return self.ring()

    def kb(self):
        return tuple(v - (1 << 32) if v >> 31 else v for v in (self.m.call('TestUpBInfo', k) for k in (13, 14)))

    def test_on_the_platform_the_knockback_rows_dont_move_the_ring(self):
        ring = self.on_platform()
        for amount, angle in (self.KB_100, self.DOWN), (self.KB_100, self.UP_AWAY), (0, self.DOWN):
            with self.subTest(amount=amount, angle=angle):
                self.m.call('TestUpBKnockbackRows', amount, angle)
                self.assert_at(self.ring(), ring)

    def test_leaving_the_platform_sends_you_off_with_that_knockback_once(self):
        self.on_platform()
        self.step()
        self.m.call('TestUpBKnockbackRows', self.KB_100, self.DOWN_AWAY)
        self.assertEqual(self.kb(), (0, 0))  # Not while you're on it.
        self.m.call('TestUpBState', self.FALL)
        self.step()
        x, y = self.kb()
        self.assertAlmostEqual(x / 1000, -1.011 / math.sqrt(2), 2)  # Away from the left ledge, and down.
        self.assertAlmostEqual(y / 1000, -1.011 / math.sqrt(2), 2)
        self.m.call('TestUpBKnockback', 0, 0)
        self.step(5)
        self.assertEqual(self.kb(), (0, 0))
        # A reset puts you back on the platform, and the next attempt gets it again.
        self.reset()
        self.assertEqual(self.kb(), (0, 0))
        self.m.call('TestUpBState', self.FALL)
        self.step()
        self.assertAlmostEqual(self.kb()[0] / 1000, -1.011 / math.sqrt(2), 2)

    def test_leaving_with_knockback_off_adds_none(self):
        self.on_platform()
        self.step()
        self.m.call('TestUpBState', self.FALL)
        self.step()
        self.assertEqual(self.kb(), (0, 0))

    def test_the_angle_row_is_greyed_out_while_knockback_is_off(self):
        for amount, disabled in (self.KB_100, 0), (0, 1), (1, 0):
            self.m.call('TestUpBChangeKnockback', amount)
            self.assertEqual(self.m.call('TestUpBKnockbackAngleDisabled'), disabled)

    # Start: Midair. Fox's gravity and terminal velocity are 0.23 and 2.8, and
    # 100 knockback tumbles: its 40 frames of hitstun reach the game's 32.
    DAMAGE_FALL, MIDAIR = 38, 1

    def midair(self, amount=KB_100, angle=DOWN, fall=(230, 2800)):
        """A reset onto the left ledge with Start: Midair."""
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBFallSpeed', *fall)
        self.m.call('TestUpBKnockbackRows', amount, angle)
        self.m.call('TestUpBStartRow', self.MIDAIR)
        self.reset()

    def signed(self, key):
        value = self.m.call('TestUpBInfo', key)
        return value - (1 << 32) if value >> 31 else value

    def test_midair_starts_tumbling_where_the_platform_would_be_with_the_knockback_on(self):
        self.midair()
        self.assertEqual(self.m.call('TestUpBInfo', 4), 0)  # No platform.
        self.assertEqual(self.signed(15), self.DAMAGE_FALL)
        # Fox's platform spot, facing the stage, a double jump left, and falling as
        # fast as 40 frames of hitstun leave him: terminal velocity.
        self.assertEqual((self.signed(10), self.signed(11), self.signed(12)), (-1730, 70, 1))
        self.assertEqual((self.signed(17), self.signed(16)), (1, -2800))
        x, y = self.kb()
        self.assertEqual(x, 0)
        self.assertAlmostEqual(y / 1000, -1.011, 2)
        # The next attempt starts the same way.
        self.m.call('TestUpBKnockback', 0, 0)
        self.step(5)
        self.reset()
        self.assertAlmostEqual(self.kb()[1] / 1000, -1.011, 2)
        self.assertEqual(self.signed(15), self.DAMAGE_FALL)

    def test_hits_too_light_to_tumble_start_falling_as_fast_as_their_hitstun_leaves_you(self):
        # Gravity 0.05 up to 1.3: 50 knockback's 20 frames reach 1, 75's 30 the 1.3.
        for amount, state, speed in (1, self.FALL, -1000), (2, self.FALL, -1300), (self.KB_100, self.DAMAGE_FALL, -1300):
            with self.subTest(amount=amount):
                self.midair(amount, fall=(50, 1300))
                self.assertEqual((self.signed(15), self.signed(16)), (state, speed))
        # Knockback off: just falling, from a standstill.
        self.midair(0)
        self.assertEqual((self.signed(15), self.signed(16), self.kb()), (self.FALL, 0, (0, 0)))

    def test_starting_midair_the_ring_is_where_the_platforms_is(self):
        ring = self.on_platform()
        self.midair()
        # The X is from Fox's standing ECB, 2 to the probe's 0: 1 farther out.
        self.assert_at(self.ring(), [(x - 1, y) for x, y in ring])

    def test_starting_midair_the_targets_come_from_the_standing_ecb_and_stay_put(self):
        self.m.call('TestUpBBox', 110, 130, 90)
        self.on_platform()
        self.assertEqual((self.signed(18), self.signed(19)), (-905, -130))  # The live ECB's 0: half of 11.
        self.midair()
        self.assertEqual((self.signed(18), self.signed(19)), (-915, -130))  # Fox's 2 and 11, halved.
        self.step(10)
        self.assertEqual(self.signed(18), -915)

    def landing(self, kind):
        """What the Gecko generator's Landing Line draws for the fixture."""
        slug, distance = self.FIXTURES[kind]
        n = {'distance': distance, 'stick': numbers.stick(.28, .28), 'landing': numbers.LANDING_ECB[slug]}
        return [(-85 - x, y) for _, _, _, points, _ in numbers.landing_shapes(n) for x, y in points]

    def test_the_landing_line_is_off_until_you_turn_it_on(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.assertEqual(self.drawn(PINK), [])

    def test_the_landing_line_is_where_the_travel_just_clears_the_ledge(self):
        for kind, bottom in ((FTKIND_FOX, 2.2), (FTKIND_FALCO, 2.5)):
            with self.subTest(kind=kind):
                self.m.call('TestUpBAimed', kind)
                self.m.call('TestUpBLanding', 1)
                line = self.drawn(PINK)
                self.assertEqual(len(line), 16 + 3 + 2)
                self.assert_at(line, self.landing(kind))
                # From below and out, aimed up 16.84 degrees, through the ledge's x
                # with the ECB's bottom just over it; straight across, with a tick.
                a = math.radians(self.GAP)
                self.assert_at([line[0]], [(-85 - 81.6 * math.cos(a), -bottom - 81.6 * math.sin(a))])
                self.assert_at(line[-2:], [(-85 - 75.6, -bottom), (-85 - 87.6, -bottom)])
                self.assertEqual(self.on_top(), RING + 6 + 16 + 3 + 2)  # Over the stage, like the ring.

    def test_steep_angles_need_the_ecbs_side_over_the_corner_too(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBLanding', 1)
        steep = math.radians(90 - self.GAP)
        self.assert_at([self.drawn(PINK)[15]],
                       [(-85 - 81.6 * math.cos(steep), 2 * math.tan(steep) - 6.8 - 81.6 * math.sin(steep))])

    def test_only_fox_and_falco_get_a_landing_line(self):
        self.m.call('TestUpBAimed', FTKIND_SHEIK)
        self.m.call('TestUpBLanding', 1)
        self.assertEqual(self.drawn(PINK), [])
        for kind, disabled in ((FTKIND_SHEIK, 1), (FTKIND_FOX, 0), (FTKIND_FALCON, 1), (FTKIND_FALCO, 0)):
            with self.subTest(kind=kind):
                self.m.call('TestUpBKind', kind)
                self.m.call('TestUpBDown', DPAD_LEFT)
                self.step()
                self.m.call('TestUpBDown', 0)
                self.assertEqual(self.m.call('TestUpBLandingDisabled'), disabled)

    def test_paths_still_draw_behind_the_stage(self):
        self.move(-100, -5)
        self.drawn(YELLOW)
        self.assertEqual(self.on_top(), 0)


ZIP, ZIP_END, ZIP_CHARGE = 357, 358, 356
ZIP_ONLY, ZIP_FIRST, ZIP_SECOND, ZIP_OUT, ZIP_MISSED = range(5)
RED = (0xff, 0x00, 0x00, 0xff)


class TwoZipTests(unittest.TestCase):
    """The guide for both of Quick Attack's zips, with Pikachu's and Pichu's own attributes, against every pair flown by
    the game (recovery_spots.zip_grabs). Spots are how far out from the left ledge and up from it; angles are degrees up
    from toward the stage."""
    KINDS = {'Pk': FTKIND_PIKACHU, 'Pc': 23}
    LEDGE, SPECIAL = -85, 0x700000
    COST = 1500000  # Instructions for a think, with the probe's slow square roots and trigonometry.

    @classmethod
    def setUpClass(cls):
        build()
        cls.game = {}
        for name in cls.KINDS:
            with open(ROOT / 'melee.iso', 'rb') as iso:
                fighter = spots.sim.Sim(iso, name)
            box, flown = spots.Box(fighter), spots.zips(fighter)
            special = b''.join(fighter.ft.attribute(o, lambda b, at: bytes(b[at:at + 4])) for o in range(0, 0x100, 4))
            cls.game[name] = (box, special, spots.air.attributes(fighter.ft.archive),
                              struct.unpack_from('>i', special, 0xA8)[0], flown,
                              list(spots.zip_grabs(name, box, fighter, *flown)))

    def start(self, name):
        self.box, special, common, self.apart, self.flown, self.grabs = self.game[name]
        self.m = fixtures.Machine()
        load_probe(self.m, 'upbsweetspot-probe.elf', 'TestUpBLoaded')
        self.m.cpu.mem_map(GX_PIPE & ~0xFFF, 0x1000)
        self.writes = []
        self.m.cpu.hook_add(UC_HOOK_MEM_WRITE, UpBLineTests.pipe_write.__get__(self), begin=GX_PIPE, end=GX_PIPE + 3)
        self.m.cpu.mem_map(self.SPECIAL, 0x1000)
        self.m.cpu.mem_write(self.SPECIAL, special)
        self.m.CALL_LIMIT = self.COST
        self.m.call('TestUpBInit', OFF)
        self.m.call('TestUpBThink', 1)
        self.m.call('TestUpBStart', ZIP_CHARGE)
        self.m.call('TestUpBZips', self.KINDS[name], self.SPECIAL,
                    *(round(common[k] * 10000) for k in ('friction', 'gravity', 'drift_max')),
                    *(round(v * 100) for v in (self.box.width, self.box.y, self.box.height)))

    drawn = UpBLineTests.drawn

    def info(self, key):
        value = self.m.call('TestUpBZipInfo', key)
        return value - (1 << 32) if value >> 31 else value

    def color(self, key): return (*self.info(key).to_bytes(3, 'big'), 0xff)

    def stick(self, angle, tilt=1):
        a = math.radians(angle)
        self.m.call('TestUpBStick', round(math.cos(a) * 1000 * tilt), round(math.sin(a) * 1000 * tilt))

    def charge(self, out, up, angle):
        """A frame of the start-up there, holding that way."""
        self.stick(angle)
        self.m.call('TestUpBFly', ZIP_CHARGE, 5, (self.LEDGE - out) * 1000, up * 1000, 0, 0)
        self.m.call('TestUpBThink', 1)

    def fly(self, state, frame, at, vel=(0, 0)):
        self.m.call('TestUpBFly', state, frame, *(round(v * 1000) for v in (*at, *vel)))
        self.m.call('TestUpBThink', 1)

    def really_grab(self, out, up):
        return [g for g in self.grabs if g[0] <= out <= g[1] and g[2] <= up <= g[3]]

    def test_every_pair_it_shows_really_sweetspots_the_ledge_and_turns_enough(self):
        for name in self.KINDS:
            self.start(name)
            shown = missing = 0
            for out in range(4, 118, 9):
                for up in range(-105, 106, 10):
                    if not 40 < math.hypot(out - self.box.reach / 2, up + self.box.y) < 115:
                        continue
                    self.charge(out, up, 0)
                    if self.info(0) != ZIP_FIRST:
                        continue
                    if not self.info(1):
                        missing += len(self.really_grab(out, up)) > 10  # Of some 10,000 pairs: fewer takes a perfect stick.
                        continue
                    shown += 1
                    first, second = self.info(2), self.info(5)
                    self.assertGreater(abs(spots.turn(first - second)), self.apart, (name, out, up))
                    self.assertTrue([g for g in self.grabs if abs(spots.turn(g[4] - first)) <= 1
                                     and abs(spots.turn(g[5] - second)) <= 1 and g[0] - 1 <= out <= g[1] + 1
                                     and g[2] - 1 <= up <= g[3] + 1], (name, out, up, first, second))
            self.assertGreater(shown, 80, name)
            self.assertLess(missing, shown / 20, name)

    def test_within_one_zip_its_still_one_line(self):
        for name, out in (('Pk', 50), ('Pc', 50)):
            self.start(name)
            self.charge(out, round(-self.box.y), 0)
            self.assertEqual(self.info(0), ZIP_ONLY)
            self.assertIn((self.LEDGE - self.box.reach / 2, -self.box.y), self.drawn(WHITE))

    def test_near_enough_for_one_but_at_an_angle_the_stick_cant_aim_it_takes_both(self):
        self.start('Pk')
        self.charge(65, -20, 0)  # 9 degrees up.
        self.assertEqual((self.info(0), self.info(1)), (ZIP_FIRST, 1))

    def test_one_zip_points_at_the_nearest_way_the_stick_can_aim(self):
        self.start('Pk')
        self.charge(20, -65, 0)  # 75 degrees up, where the steepest is 73.
        self.assertEqual((self.info(0), self.info(1), self.info(2)), (ZIP_ONLY, 1, 73))
        white = self.drawn(WHITE)
        x, y = white[white.index((self.LEDGE - 20, -65)) + 1]
        self.assertAlmostEqual(math.degrees(math.atan2(y + 65, x - self.LEDGE + 20)), 73, delta=4)

    def test_past_it_the_white_line_bends_and_never_goes_straight_to_the_ledge(self):
        self.start('Pk')
        self.charge(85, -11, 0)
        self.assertEqual((self.info(0), self.info(1)), (ZIP_FIRST, 1))
        white = self.drawn(WHITE)
        launch, bend = (self.LEDGE - 85, -11), (self.info(3) / 1000, self.info(4) / 1000)
        at = white.index(launch)
        for got, want in zip(white[at + 1], bend):
            self.assertAlmostEqual(got, want, 2)
        self.assertEqual(white[at + 2], white[at + 1])
        end = white[at + 3]
        self.assertLessEqual(math.hypot(end[0] - self.LEDGE + 5.5, end[1] + 11), 9)  # In the grab box.
        self.assertNotIn(launch, white[at + 1:])

    def test_the_first_zips_line_is_green_when_a_second_can_finish_it(self):
        self.start('Pk')
        self.charge(85, -11, 0)
        need = self.info(2)
        self.charge(85, -11, need)
        self.assertEqual(self.color(6), GREEN)
        self.assertEqual(self.drawn(GREEN)[0], self.drawn(GREEN)[3])  # The thin second starts where the thick first ends.
        self.charge(85, -11, 180)
        self.assertEqual(self.color(6), RED)
        self.charge(95, -11, 0)  # Straight at it, where the second would have to go the same way.
        self.assertEqual(self.color(6), RED)

    def test_the_way_to_go_doesnt_jump_around_as_you_fall(self):
        self.start('Pk')
        self.charge(85, 20, 0)
        ways = [self.info(2)]
        for up in range(19, -24, -1):
            self.charge(85, up, 0)
            ways.append(self.info(2))
        jumps = [(a, b) for a, b in zip(ways, ways[1:]) if abs(spots.turn(b - a)) > 4]
        self.assertEqual(len(jumps), 1, ways)  # Over the gap beside level, which the stick can't aim in.
        self.assertEqual(jumps[0][0], 0)

    def zip(self, first):
        """The first zip from (85, -11), and the coast after it, as the game flies them. Leaves it 5 frames from the second."""
        path = self.flown[0][first]
        at = lambda i: (self.LEDGE - 85 + path[i][0], -11 + path[i][1])  # noqa: E731
        steps = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])]
        zips = [i for i, v in enumerate(steps) if math.hypot(*v) > 9]
        self.charge(85, -11, first)
        self.m.call('TestUpBFly', ZIP_CHARGE, 9, *(round(v * 1000) for v in at(zips[0])), 0, 0)
        for n, i in enumerate(zips):
            self.fly(ZIP, n, at(i + 1), steps[i])
        for n in range(4):
            i = zips[-1] + 1 + n  # Its first frame is still where the zip ended, with the speed it's about to slow from.
            slow = steps[i][0] + math.copysign(.01, steps[i][0]), steps[i][1] * 9 / 8
            self.fly(ZIP_END, n + 1, at(i), slow)
        return at(len(path) - 1)

    def test_between_the_zips_it_shows_the_second_from_where_the_first_ends(self):
        self.start('Pk')
        self.charge(85, -11, 0)
        first = self.info(2)
        end = self.zip(first)
        self.assertEqual((self.info(0), self.info(1)), (ZIP_SECOND, 1))
        for key, want in ((3, end[0]), (4, end[1])):
            self.assertAlmostEqual(self.info(key) / 1000, want, delta=.3)
        self.fly(ZIP_END, 9, end)
        need = self.info(2)
        self.assertGreater(abs(spots.turn(first - need)), self.apart)
        self.stick(need)
        self.fly(ZIP_END, 9, end)
        self.assertEqual(self.color(8), GREEN)

    def test_the_same_way_twice_is_red(self):
        self.start('Pk')
        self.charge(85, -11, 0)
        first = self.info(2)
        end = self.zip(first)
        for off in (0, 30, -30):
            self.stick(first + off)
            self.fly(ZIP_END, 5, end, (.5, 0))
            self.assertEqual(self.color(8), RED, off)

    def test_letting_go_of_the_stick_shows_no_second_zip(self):
        self.start('Pk')
        self.charge(85, -11, 0)
        end = self.zip(self.info(2))
        self.m.call('TestUpBStick', 0, 0)
        self.fly(ZIP_END, 5, end, (.5, 0))
        self.assertEqual(self.drawn(RED), [])
        self.assertEqual(len(self.drawn(GREEN)), 3)  # The first one, and its dot.
        self.fly(35, 0, end)
        self.assertEqual(self.info(0), ZIP_MISSED)

    def test_the_second_one_stays_once_its_out(self):
        self.start('Pk')
        self.charge(85, -11, 0)
        end = self.zip(self.info(2))
        need = math.radians(self.info(2))
        way = math.cos(need) * 8.906, math.sin(need) * 8.906
        for n in range(5, 10):
            self.fly(ZIP_END, n, end, (.5, 0))
        self.fly(ZIP, 0, (end[0] + way[0], end[1] + way[1]), way)
        self.assertEqual(self.info(0), ZIP_OUT)
        self.assertEqual(self.color(8), GREEN)
        self.stick(0, 0)
        was = self.info(9), self.info(10)
        self.fly(ZIP, 1, (end[0] + way[0] * 2, end[1] + way[1] * 2), way)
        self.assertEqual((self.info(9), self.info(10)), was)


if __name__ == '__main__':
    unittest.main(verbosity=2)
