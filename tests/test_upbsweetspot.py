"""Execute the production Up-B Sweetspot event's Marth and up-B line, frame by frame."""
import importlib.util
import math
from pathlib import Path
import struct
import subprocess
import unittest
import test_settings as fixtures  # Puts build/test-deps on sys.path first.
from unicorn import UC_HOOK_MEM_WRITE
from test_lowlaser import load_probe

ROOT = Path(__file__).resolve().parents[1]
# The Gecko codes' generator, whose shapes the event's guides must match.
_spec = importlib.util.spec_from_file_location('upb_overlay_numbers', ROOT / 'scripts/upb_overlay_numbers.py')
numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(numbers)
DPAD_LEFT = 1
FSMASH_FRAME, DTILT_FRAME = 13, 7  # MARTH_FSMASH_FRAME, MARTH_DTILT_FRAME
FSMASH, DTILT, OFF = 0, 1, 2  # TMUpBMarth
FOX_UP_B = 354
FTKIND_FOX, FTKIND_FALCON, FTKIND_SHEIK, FTKIND_FALCO = 1, 2, 7, 22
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
GRAY = (0x28, 0x28, 0x28, 0x28)  # The faintest white, premultiplied: the ring under the knockback ring.
CLEAR = (0, 0, 0, 0)  # A knockback ring's point where the stage is in the way.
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
        # 22.5 degrees past the path: 0.75 of the 30 per unit of stick past 0.25.
        self.assertAlmostEqual(fast[0], -85 - (9.1 * 0.92388 + 75.6 * 0.38268), 1)
        self.assertAlmostEqual(fast[1], -(75.6 * 0.92388 - 9.1 * 0.38268), 1)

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
                FTKIND_SHEIK: ('sheik', lambda tilt: 20 * (tilt + 1))}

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
    # through his up-B. It loses 0.051 a frame along its own direction, so from
    # speed v the next n = floor(v / 0.051) frames move him n v - 0.051 n (n + 1) / 2.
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

    def knocked(self, x, y, state=None):
        """Fox falling with knockback (x, y) left; his ring and ticks with none."""
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBState', state or self.FALL)
        ring = self.ring()
        self.assertEqual(self.drawn(GRAY), [])
        self.m.call('TestUpBKnockback', x, y)
        return ring

    @staticmethod
    def parts(ring):
        """ring() as (gap fill, ring, ticks)."""
        return ring[:GAP_FILL], ring[GAP_FILL:GAP_FILL + RING], ring[GAP_FILL + RING:]

    def assert_moved(self, ring, dx, dy):
        """The ring grayed out where it was, ticks included but with no gap
        fill, and drawn again, all of it moved, in its colors."""
        fill, blue, ticks = self.parts(ring)
        move = lambda points: [(x + dx, y + dy) for x, y in points]
        self.assert_at(self.drawn(GRAY), blue + ticks)
        self.assert_at(self.drawn(FILL), move(fill))
        self.assert_at(self.drawn(BLUE), move(blue))
        self.assert_at(self.drawn(WHITE)[4:10], move(ticks))

    def test_knockback_left_draws_foxs_ring_again_moved_back_against_its_carry(self):
        ring = self.knocked(0, -1000)  # Knocked straight down at 1 a frame: 9.3 more.
        lift = self.carry(1)
        self.assertAlmostEqual(lift, 9.31, 2)
        self.assertEqual(len(ring), GAP_FILL + RING + 6)
        self.assert_moved(ring, 0, lift)
        # The ring and ticks in gray, then moved, all over the stage; the gap fill moves too.
        self.assertEqual(self.on_top(), 2 * (RING + 6))

    def test_it_moves_back_along_the_knockbacks_own_angle(self):
        ring = self.knocked(900, -1200)  # 1.5 a frame, down and right.
        back = self.carry(1.5)
        self.assert_moved(ring, -.6 * back, .8 * back)

    def test_it_follows_the_knockback_down_to_the_last_of_it(self):
        ring = self.knocked(0, -250)  # 0.25 a frame: 0.49 more.
        self.assert_moved(ring, 0, self.carry(.25))
        self.assertAlmostEqual(self.carry(.25), .49, 2)
        # Under the 0.051 a frame it loses, it stops: no knockback ring.
        self.m.call('TestUpBKnockback', 0, -40)
        self.assertEqual(self.drawn(GRAY), [])
        self.assert_at(self.ring(), ring)

    # The probe's stage (TestUpBStage): a box from x -85 to 85, its top at 0 and
    # its bottom at STAGE_BOTTOM, above the ring under it.
    STAGE_BOTTOM = -30

    def in_the_way(self, x, y, dx, dy):
        """Whether the probe's stage blocks the carry from (x, y), a knockback
        ring's point, to (x + dx, y + dy): any surface going that way, a ceiling
        or wall coming back, as CarryBlocked checks."""
        bottom = self.STAGE_BOTTOM
        def hits(x0, y0, x1, y1, floors):
            if floors and y0 >= 0 > y1 and -85 <= x0 + (x1 - x0) * y0 / (y0 - y1) <= 85:
                return True
            if y0 <= bottom < y1 and -85 <= x0 + (x1 - x0) * (bottom - y0) / (y1 - y0) <= 85:
                return True
            for side in (-1, 1):
                if side * x0 >= 85 and side * x1 < 85:
                    at = y0 + (y1 - y0) * (side * 85 - x0) / (x1 - x0)
                    if bottom <= at <= 0:
                        return True
            return False
        return hits(x, y, x + dx, y + dy, True) or hits(x + dx, y + dy, x, y, False)

    def test_the_knockback_ring_fades_out_where_the_stage_is_in_the_way(self):
        # Knocked down at 2 a frame, the ring moves up 38.2: under the stage, up into it.
        ring = self.knocked(0, -2000)
        self.m.call('TestUpBStage', self.STAGE_BOTTOM)
        lift = self.carry(2)
        fill, blue, ticks = (
            [(x, y + lift) for x, y in part] for part in self.parts(ring))
        blocked = lambda points: [p for p in points if self.in_the_way(*p, 0, -lift)]
        clear = lambda points: [p for p in points if not self.in_the_way(*p, 0, -lift)]
        # Each point where it is or moves through the stage drawn clear, in the order
        # drawn: the gap fill, the ring, the ticks.
        self.assert_at(self.drawn(CLEAR), blocked(fill) + blocked(blue) + blocked(ticks))
        self.assert_at(self.drawn(FILL), clear(fill))
        self.assert_at(self.drawn(BLUE), clear(blue))
        self.assert_at(self.drawn(WHITE)[4:4 + len(clear(ticks))], clear(ticks))
        self.assertTrue(blocked(blue) and clear(blue))
        # Every point under the stage that moves up into it, and none of the rest.
        for x, y in blue:
            self.assertEqual(self.in_the_way(x, y, 0, -lift), -85 <= x <= 85 and y - lift <= self.STAGE_BOTTOM < y,
                             (x, y))
        # The regular ring, grayed, isn't checked.
        self.assert_at(self.drawn(GRAY), self.parts(ring)[1] + self.parts(ring)[2])

    def test_the_regular_ring_checks_nothing(self):
        self.m.call('TestUpBAimed', FTKIND_FOX)
        self.m.call('TestUpBStage', self.STAGE_BOTTOM)
        self.drawn(BLUE)
        self.assertEqual(self.m.call('TestUpBLineChecks'), 0)

    def test_in_hitstun_its_the_carry_left_when_hitstun_ends(self):
        ring = self.knocked(0, -1500, self.DAMAGE_FLY_N)
        for tenths in 100, 95:  # Acting 10 frames from now, after 9 frames of decay.
            with self.subTest(hitstun=tenths / 10):
                self.m.call('TestUpBHitstun', tenths, 0, 0, 255)
                self.assert_moved(ring, 0, self.carry(1.5, 9))

    def test_a_meteor_that_up_b_can_cancel_draws_no_second_ring(self):
        ring = self.knocked(0, -1500, self.DAMAGE_FLY_N)
        # Up-B cancels it from 8 frames in, here 5 from now, unless it was pressed in
        # the 40 frames before. 36 frames since the last press is 40 by then.
        for countdown, since in (0, 255), (5, 36):
            with self.subTest(countdown=countdown, since=since):
                self.m.call('TestUpBHitstun', 200, 1, countdown, since)
                self.assertEqual(self.drawn(GRAY), [])
        # Pressed 35 frames ago, the cancel isn't there yet: until it is, hitstun's end.
        self.m.call('TestUpBHitstun', 200, 1, 5, 35)
        self.assert_moved(ring, 0, self.carry(1.5, 19))
        # Hitstun ending first, on the frame it could have cancelled, leaves the knockback on.
        self.m.call('TestUpBHitstun', 50, 1, 5, 255)
        self.assert_moved(ring, 0, self.carry(1.5, 4))

    def test_once_the_up_b_starts_the_live_lines_take_the_knockback_instead(self):
        self.knocked(0, -1000)
        self.m.call('TestUpBState', FOX_UP_B)  # His charge: it launches 9.3 lower.
        self.assert_at(self.charge((-150, 40), (0, 1000)), [(-150, 40 - self.carry(1)), self.SNAP])
        self.assertEqual(self.drawn(GRAY), [])

    def test_b0xx_angles_have_no_knockback_ring(self):
        self.knocked(0, -1000)
        self.m.call('TestUpBB0XX', 1)
        self.assertEqual(self.drawn(GRAY), [])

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
        ring = self.ring()
        self.assertEqual(self.drawn(GRAY), [])
        return ring

    def kb(self):
        return tuple(v - (1 << 32) if v >> 31 else v for v in (self.m.call('TestUpBInfo', k) for k in (13, 14)))

    def test_on_the_platform_the_ring_moves_for_the_knockback_youll_leave_with(self):
        ring = self.on_platform()
        self.m.call('TestUpBKnockbackRows', self.KB_100, self.DOWN)
        self.assert_moved(ring, 0, self.carry(1.011))
        self.assertAlmostEqual(self.carry(1.011), 9.52, 2)
        # Sent up and away from the left ledge, it moves down and toward the stage.
        self.m.call('TestUpBKnockbackRows', self.KB_100, self.UP_AWAY)
        back = self.carry(1.011) / math.sqrt(2)
        self.assert_moved(ring, back, -back)

    def test_with_knockback_off_the_platform_shows_just_the_ring(self):
        ring = self.on_platform()
        self.m.call('TestUpBKnockbackRows', 0, self.DOWN)
        self.assertEqual(self.drawn(GRAY), [])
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

    def test_starting_midair_the_ring_has_already_moved(self):
        ring = self.on_platform()
        self.midair()
        # The X is from Fox's standing ECB, 2 to the probe's 0: 1 farther out.
        self.assert_moved([(x - 1, y) for x, y in ring], 0, self.carry(1.011))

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


if __name__ == '__main__':
    unittest.main(verbosity=2)
