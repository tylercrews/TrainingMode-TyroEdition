"""Hop Peak Lines (You), Recovery Sweetspots, DJ Sweetspot (You), Powershield Bubble and Edge Cancel Overlay: the global overlays that
draw Target Practice's and Grabs-ercise's Hop Peak Lines, where to start every recovery from and,
under every ledge, where a double jump grabs it at its peak, the powershield events' circle around
where a powershield would reflect and Edge Cancel Training's lines for where to land, for every human player (Recovery
Sweetspots for everyone too).

python tests/test_player_overlays.py -v
Builds tests/player_overlays_probe.c, which includes the production
src/player_overlays_game.c, and runs it as PowerPC code. The lines and the overlays are
stand-ins that record each call (their drawing has its own tests), so this checks whose
overlays draw, where and when: humans only (or everyone), each character's lines once, both ledges of
the legal stages only (DJ Sweetspot's and Powershield Bubble on any stage), behind the fighters, and never in an
event that draws its own. It needs build/Start.dol.
"""
from pathlib import Path
import re
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
from test_score_storage import NativeMachine

ELF = ROOT / "build/player-overlays-test.elf"
MEASURE, HOPS, UPB, DJ, BATCH, BUBBLE, EDGES, TRACK, DOUBLE = range(9)
HUMAN, CPU, ABSENT = 0, 1, 3
MARIO, FOX = 0, 1
(LINKS, LINK, CREATES, LINES_GX_LINK, LINES_GX_PASS, FLAG_HOPS, FLAG_UPB, EVENT,
 LINE_SH, LINE_FH, LINE_DJ, ZELDA, SHEIK, ROY, FLAG_DJ, KIRBY, FLAG_ALL, SKIPPED, FLAG_EDGES, AIR_DODGE, PLAIN, FLAG_DOUBLE, PRIORITY) = range(23)
BLUE, RED = 0, 1  # Recovery_Shades.


def build():
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/player_overlays_probe.c", "-o", str(ELF)
    ], cwd=ROOT, check=True)


def signed(word):
    return word - (1 << 32) if word >> 31 else word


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
        self.fn("TestInit")

    def fn(self, name, *args):
        return signed(self.call(self.symbols[name], *args, count=1000000))

    def info(self, what):
        return self.fn("TestInfo", what)

    def on(self, *flags):
        bits = sum(1 << self.info(flag) for flag in flags)
        self.fn("TestFlags", bits & 0xFFFFFFFF, bits >> 32)

    def draw(self, pass_=None):
        """Each call the overlays make on one pass (LINES_GX_PASS's by default), as
        (what, port, a, b, c)."""
        count = self.fn("TestDraw", self.info(LINES_GX_PASS) if pass_ is None else pass_)
        return [tuple(self.fn("TestCall", i, key) for key in range(5)) for i in range(count)]


def ledge_lines():
    """Up-B Sweetspot's ledge line IDs, by external stage ID (GetLedgePositions' table)."""
    text = (ROOT / "src/upbsweetspot.c").read_text(encoding="utf-8")
    table = text[text.index("ledge_ids[34][2] = {"):]
    table = table[:table.index("};")]
    return [(int(a, 16), int(b, 16)) for a, b in re.findall(r"\{ (0x[0-9A-F]+), (0x[0-9A-F]+) \}", table)]


class PlayerOverlaysTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def test_nothing_draws_until_turned_on(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.assertEqual(self.m.draw(), [])

    def test_a_gobj_on_the_lines_link_made_once_a_match(self):
        """Behind the fighters and items: on LINES_GX_LINK (GX link 4, before the fighters'),
        as the events' Hop Peak Lines draw, and only on its pass."""
        self.assertEqual(self.m.info(LINES_GX_LINK), 4)
        self.assertEqual((self.m.info(LINKS), self.m.info(LINK), self.m.info(CREATES)),
                         (1, self.m.info(LINES_GX_LINK), 1))
        self.m.fn("TestMatchStart")
        self.assertEqual(self.m.info(CREATES), 1)  # Still the match's.
        self.m.fn("TestSceneChange")
        self.m.fn("TestMatchStart")
        self.assertEqual((self.m.info(LINKS), self.m.info(CREATES)), (2, 2))
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_HOPS, FLAG_UPB)
        for pass_ in range(3):
            if pass_ != self.m.info(LINES_GX_PASS):
                self.assertEqual(self.m.draw(pass_), [])
        self.assertTrue(self.m.draw())

    def test_hop_lines_for_each_human_in_the_global_line_colors(self):
        self.m.fn("TestPort", 0, CPU, MARIO)
        self.m.fn("TestPort", 1, HUMAN, FOX)
        self.m.fn("TestPort", 2, ABSENT, MARIO)
        self.m.fn("TestPort", 3, HUMAN, MARIO)
        self.m.on(FLAG_HOPS)
        colors = tuple(10 + self.m.info(line) for line in (LINE_SH, LINE_FH, LINE_DJ))
        self.assertEqual(self.m.draw(), [(MEASURE, 1, FOX, 1, 0), (HOPS, 1, *colors),
                                         (MEASURE, 3, MARIO, 1, 0), (HOPS, 3, *colors)])
        # Measured once: a port's lines are measured again only when its kind changes.
        self.assertEqual(self.m.draw(), [(HOPS, 1, *colors), (HOPS, 3, *colors)])

    def test_two_humans_playing_one_character_share_its_lines(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.fn("TestPort", 1, HUMAN, FOX)
        self.m.on(FLAG_HOPS)
        self.assertEqual([call[:2] for call in self.m.draw()], [(MEASURE, 0), (HOPS, 0)])

    def test_zelda_and_sheik_are_measured_as_they_transform(self):
        self.m.fn("TestPort", 0, HUMAN, self.m.info(ZELDA))
        self.m.on(FLAG_HOPS)
        self.assertEqual(self.m.draw()[0][:3], (MEASURE, 0, self.m.info(ZELDA)))
        self.m.fn("TestPort", 0, HUMAN, self.m.info(SHEIK))
        self.assertEqual(self.m.draw()[0][:4], (MEASURE, 0, self.m.info(SHEIK), 2))

    def test_no_lines_for_a_kind_past_the_cast(self):
        self.m.fn("TestPort", 0, HUMAN, self.m.info(ROY) + 1)  # Master Hand and the rest.
        self.m.on(FLAG_HOPS)
        self.assertEqual(self.m.draw(), [])

    def test_recovery_sweetspots_at_both_ledges_of_each_legal_stage_for_each_human(self):
        lines = ledge_lines()
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.fn("TestPort", 1, CPU, MARIO)
        self.m.fn("TestPort", 4, HUMAN, MARIO)
        self.m.on(FLAG_UPB)
        stages = [self.m.fn("TestStageID", i) for i in range(6)]
        for stage in stages:
            with self.subTest(stage=stage):
                self.m.fn("TestStage", stage)
                left, right = lines[stage]  # Up-B Sweetspot's ledges, at x = -100 - ID and 100 + ID.
                ledges = [(-100 - left, -1), (100 + right, 1)]  # x, outward.
                # Yours in blue, over the other human's in red.
                self.assertEqual(self.m.draw(), [(UPB, ply, *ledge, color) for ply, color in ((4, RED), (0, BLUE))
                                                 for ledge in ledges])
                self.assertEqual(self.m.info(PLAIN), 0)
        for stage in set(range(len(lines))) - set(stages):
            with self.subTest(stage=stage):
                self.m.fn("TestStage", stage)
                self.assertEqual(self.m.draw(), [])

    def spots(self):
        """[(port, its shades)] in draw order, each at both ledges."""
        drawn = [(ply, out, color) for what, ply, _, out, color in self.m.draw() if what == UPB]
        self.assertEqual([out for _, out, _ in drawn], [-1, 1] * (len(drawn) // 2))
        self.assertEqual(drawn[::2], [(ply, -1, color) for ply, _, color in drawn[1::2]])
        return [(ply, color) for ply, _, color in drawn[::2]]

    def test_recovery_sweetspots_for_everyone_yours_blue_and_the_rest_red(self):
        self.m.fn("TestPort", 0, CPU, FOX)
        self.m.fn("TestPort", 1, HUMAN, MARIO)
        self.m.fn("TestPort", 3, CPU, self.m.info(ZELDA))
        self.m.on(FLAG_ALL)  # Only counts with the setting On.
        self.assertEqual(self.m.draw(), [])
        self.m.on(FLAG_UPB, FLAG_ALL)
        self.assertEqual(self.spots(), [(0, RED), (3, RED), (1, BLUE)])  # Yours last, over the rest.
        self.assertEqual(self.m.info(PLAIN), 1)
        self.m.fn("TestPort", 3, CPU, self.m.info(SHEIK))  # She transforms.
        self.assertEqual(self.spots(), [(0, RED), (3, RED), (1, BLUE)])
        self.m.fn("TestPort", 3, ABSENT, self.m.info(SHEIK))
        self.assertEqual(self.spots(), [(0, RED), (1, BLUE)])
        self.m.fn("TestPort", 0, CPU, self.m.info(ROY) + 1)  # Master Hand and the rest.
        self.assertEqual(self.spots(), [(1, BLUE)])
        self.m.fn("TestPort", 0, CPU, FOX)
        self.m.fn("TestPort", 1, CPU, MARIO)  # Nobody's yours.
        self.assertEqual(self.spots(), [(0, RED), (1, RED)])

    def test_recovery_sweetspots_are_blue_on_any_port_and_the_other_humans_red(self):
        self.m.on(FLAG_UPB)
        for ply in range(6):
            for other in range(6):
                self.m.fn("TestPort", other, HUMAN if other == ply else CPU, FOX if other == ply else MARIO)
            self.assertEqual(self.spots(), [(ply, BLUE)])
        self.m.fn("TestPort", 0, HUMAN, MARIO)  # You're the lowest human.
        self.assertEqual(self.spots(), [(5, RED), (0, BLUE)])

    def test_recovery_sweetspots_of_a_ditto_are_yours(self):
        """One set for both, blue even when the opponent's port is lower."""
        self.m.fn("TestPort", 0, CPU, FOX)
        self.m.fn("TestPort", 1, HUMAN, FOX)
        self.m.on(FLAG_UPB, FLAG_ALL)
        self.assertEqual(self.spots(), [(1, BLUE)])
        self.m.fn("TestPort", 2, CPU, MARIO)
        self.m.fn("TestPort", 3, CPU, MARIO)
        self.assertEqual(self.spots(), [(2, RED), (1, BLUE)])

    def test_recovery_sweetspots_of_teammates_are_blue(self):
        kinds = (FOX, MARIO, self.m.info(ZELDA), self.m.info(KIRBY))
        for ply, kind in enumerate(kinds):
            self.m.fn("TestPort", ply, HUMAN if ply == 1 else CPU, kind)
        self.m.on(FLAG_UPB, FLAG_ALL)
        self.m.fn("TestTeams", 1, 0, 2, 0, 2)
        self.assertEqual(self.spots(), [(0, RED), (2, RED), (1, BLUE), (3, BLUE)])
        self.m.fn("TestTeams", 0, 0, 2, 0, 2)  # Teams left over outside a teams match don't count.
        self.assertEqual(self.spots(), [(0, RED), (2, RED), (3, RED), (1, BLUE)])

    def test_recovery_sweetspots_air_dodge_is_in_its_line_color_once_one_is_picked(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_UPB)
        auto = (10 * BLUE + 3) << 24
        for value, rgba in ((15, auto), (2, 0x8DFF6EFF), (0, 0xFFFFFFFF), (5, 0x00FFFFFF), (14, 0xC8A0FFFF)):  # Auto, Green to Lavender.
            self.m.fn("TestAirDodgeColor", value)
            self.m.draw()
            self.assertEqual(self.m.info(AIR_DODGE) & 0xFFFFFFFF, rgba)
        self.m.on(FLAG_UPB, FLAG_ALL)  # On Everyone too, for yours only.
        self.m.draw()
        self.assertEqual(self.m.info(AIR_DODGE) & 0xFFFFFFFF, 0xC8A0FFFF)
        self.m.fn("TestPort", 0, CPU, FOX)
        self.m.draw()
        self.assertEqual(self.m.info(AIR_DODGE), (10 * RED + 3) << 24)

    def test_edge_cancels_and_the_kill_line_go_with_recovery_sweetspots(self):
        """Once per fighter it draws for, in their side-B's and up-B's shades."""
        last = 0xFFFFFFFF  # The last one's color.
        both = lambda: [[self.m.fn(name, ply) for ply in range(4)] for name in ("TestEdges", "TestKills")]
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.fn("TestPort", 1, CPU, MARIO)
        self.m.fn("TestPort", 2, HUMAN, FOX)
        self.m.draw()
        self.assertEqual(both(), [[0, 0, 0, 0]] * 2)
        self.m.on(FLAG_UPB)
        self.m.draw()
        self.assertEqual(both(), [[1, 0, 0, 0]] * 2)
        yours = self.m.fn("TestEdges", last), self.m.fn("TestKills", last)
        self.assertEqual(yours, (10 * BLUE + 1, 10 * BLUE))
        self.m.on(FLAG_UPB, FLAG_ALL)
        self.m.draw()
        self.assertEqual(both(), [[1, 1, 0, 0]] * 2)
        self.assertEqual((self.m.fn("TestEdges", last), self.m.fn("TestKills", last)), yours)  # Yours last, over the CPU's.
        self.m.fn("TestStage", 0)
        self.m.draw()
        self.assertEqual(both(), [[0, 0, 0, 0]] * 2)

    def test_recovery_sweetspots_once_per_character(self):
        """Two on one character share a set, yours if either is: their marks are the same."""
        for ply, slot, kind in ((0, CPU, FOX), (1, HUMAN, FOX), (2, HUMAN, MARIO), (3, HUMAN, FOX)):
            self.m.fn("TestPort", ply, slot, kind)
        self.m.on(FLAG_UPB)
        self.assertEqual(self.spots(), [(2, RED), (1, BLUE)])
        self.m.on(FLAG_UPB, FLAG_ALL)
        self.assertEqual(self.spots(), [(2, RED), (1, BLUE)])

    def test_recovery_sweetspots_leave_the_double_jump_to_dj_sweetspot(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_UPB, FLAG_DJ)
        self.m.draw()
        self.assertEqual(self.m.info(SKIPPED), 1 << 2)  # SPOT_DOUBLE_JUMP.
        self.m.on(FLAG_UPB, FLAG_DJ, FLAG_ALL)
        self.m.draw()
        self.assertEqual(self.m.info(SKIPPED), 1 << 2)
        self.m.fn("TestPort", 0, CPU, FOX)  # A CPU has no DJ Sweetspot (You), so its jump stays.
        self.m.draw()
        self.assertEqual(self.m.info(SKIPPED), 0)

    def test_hop_lines_on_the_legal_stages_only(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_HOPS)
        stages = [self.m.fn("TestStageID", i) for i in range(6)]
        for stage in range(len(ledge_lines())):
            with self.subTest(stage=stage):
                self.m.fn("TestStage", stage)
                self.assertEqual(bool(self.m.draw()), stage in stages)

    def test_dj_sweetspot_for_each_human_on_any_stage(self):
        """In the Double Jump Lines color, for each human's next jump, the ledges found once a
        draw for everyone, on any stage (Under Fire's Brinstar, Ledgedash's any)."""
        self.m.fn("TestPort", 0, CPU, MARIO)
        self.m.fn("TestPort", 1, HUMAN, FOX)
        self.m.fn("TestPort", 3, HUMAN, MARIO)
        self.m.on(FLAG_DJ)
        self.assertEqual(self.m.info(FLAG_DJ), 38)
        color = 10 + self.m.info(LINE_DJ)
        for stage in range(len(ledge_lines())):
            with self.subTest(stage=stage):
                self.m.fn("TestStage", stage)
                searches = self.m.fn("TestLedgeSearches")
                self.assertEqual(self.m.draw(), [(DJ, 1, 0, 2, color), (DJ, 3, 0, 2, color)])
                self.assertEqual(self.m.fn("TestLedgeSearches"), searches + 1)

    def test_dj_sweetspot_is_off_until_turned_on_and_needs_a_ledge(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_HOPS, FLAG_UPB)
        self.assertNotIn(DJ, {call[0] for call in self.m.draw()})
        self.m.on(FLAG_DJ)
        self.m.fn("TestLedges", 0)
        self.assertEqual(self.m.draw(), [])
        self.m.fn("TestLedges", 3)
        self.assertEqual(self.m.draw(), [(DJ, 0, 0, 3, 10 + self.m.info(LINE_DJ))])
        self.m.fn("TestPort", 0, HUMAN, self.m.info(ROY) + 1)
        self.assertEqual(self.m.draw(), [])
        self.m.fn("TestPort", 0, ABSENT, FOX)
        self.assertEqual(self.m.draw(), [])

    def test_dj_sweetspot_once_per_character_and_jump(self):
        """Two humans on one character share theirs; two Kirbys on different jumps each get their
        own."""
        kirby = self.m.info(KIRBY)
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.fn("TestPort", 1, HUMAN, FOX)
        self.m.fn("TestPort", 2, HUMAN, kirby)
        self.m.fn("TestPort", 3, HUMAN, kirby)
        self.m.fn("TestJumps", 2, 1)
        self.m.fn("TestJumps", 3, 1)
        self.m.on(FLAG_DJ)
        self.assertEqual([call[:3] for call in self.m.draw()], [(DJ, 0, 0), (DJ, 2, 1)])
        self.m.fn("TestJumps", 3, 3)
        self.assertEqual([call[:3] for call in self.m.draw()], [(DJ, 0, 0), (DJ, 2, 1), (DJ, 3, 3)])

    def test_dj_sweetspot_draws_in_every_event_on_its_pass(self):
        """No event draws it itself: Ledgedash's and Under Fire's rows turn on the global."""
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_DJ)
        event = self.m.info(EVENT)
        for owns in ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1), (1, 1, 1, 1), (0, 0, 0, 0)):
            with self.subTest(owns=owns):
                self.m.fn("TestEvent", event, *owns)
                self.assertEqual([call[0] for call in self.m.draw()], [DJ])
        for pass_ in range(3):
            if pass_ != self.m.info(LINES_GX_PASS):
                self.assertEqual(self.m.draw(pass_), [])

    def test_an_event_that_draws_its_own_is_left_alone(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_HOPS, FLAG_UPB)
        event = self.m.info(EVENT)
        self.m.fn("TestEvent", event, 1, 0, 0, 0)  # Target Practice, Grabs-ercise.
        self.assertEqual({call[0] for call in self.m.draw()}, {UPB})
        self.m.fn("TestEvent", event, 0, 1, 0, 0)  # Up-B Sweetspot.
        self.assertEqual({call[0] for call in self.m.draw()}, {MEASURE, HOPS})
        self.m.fn("TestEvent", event, 0, 0, 0, 0)  # Any other event (Fox's lines are measured now).
        self.assertEqual({call[0] for call in self.m.draw()}, {HOPS, UPB})
        # The last event's desc stays after leaving it: out of the events, both draw.
        self.m.fn("TestEvent", event + 1, 1, 1, 1, 1)
        self.assertEqual({call[0] for call in self.m.draw()}, {HOPS, UPB})


    def bubbles(self):
        """Each Powershield Bubble drawn: (port, radius, dots, color), each after a batch of its own of
        two vertices a dot, lines 2 pixels wide with no depth test."""
        calls = self.m.draw()
        self.assertEqual([call[0] for call in calls], [BATCH, BUBBLE] * (len(calls) // 2))
        for batch, bubble in zip(calls[::2], calls[1::2]):
            self.assertEqual(batch[1:], (2 * bubble[3], 1, 12, 1))
        return [(ply, radius, dots, color & 0xFFFFFFFF) for _, ply, radius, dots, color in calls[1::2]]

    def test_powershield_bubble_for_each_human_on_any_stage_in_its_color(self):
        """Humans' fighters only, Off by default, in the events' shade of each line color."""
        import test_targets as tt
        for ply, slot in enumerate((HUMAN, CPU, HUMAN, HUMAN)):
            self.m.fn("TestPort", ply, slot, FOX)  # On one character, each still gets their own.
            self.m.fn("TestShield", ply, 10 + ply)
        self.assertEqual(self.bubbles(), [])
        for color in range(1, 16):
            with self.subTest(color=color):
                self.m.fn("TestBubble", color)
                r, g, b, a = tt.line_color(color - 1, tt.BASE)
                rgba = r << 24 | g << 16 | b << 8 | a
                self.assertEqual(self.bubbles(), [(ply, 10 + ply, 10 + ply, rgba) for ply in (0, 2, 3)])
        for stage in range(len(ledge_lines())):
            self.m.fn("TestStage", stage)
            self.assertEqual([ply for ply, *_ in self.bubbles()], [0, 2, 3])
        self.m.fn("TestShield", 2, 0)  # In the air, or in the shield's other states: no circle.
        self.m.fn("TestPort", 3, ABSENT, FOX)
        self.assertEqual([ply for ply, *_ in self.bubbles()], [0])
        self.m.fn("TestBubble", 16)  # Not a color.
        self.assertEqual(self.bubbles(), [])

    def test_powershield_bubble_leaves_the_powershield_events_to_draw_yours(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.fn("TestShield", 0, 10)
        self.m.fn("TestBubble", 13)
        event = self.m.info(EVENT)
        for major, owns, drawn in ((event, (0, 0, 1, 0), 0), (event, (1, 1, 0, 1), 1), (event + 1, (0, 0, 1, 0), 1)):
            with self.subTest(major=major, owns=owns):
                self.m.fn("TestEvent", major, *owns)
                self.assertEqual(len(self.bubbles()), drawn)
        for pass_ in range(3):
            if pass_ != self.m.info(LINES_GX_PASS):
                self.assertEqual(self.m.draw(pass_), [])
        # Only the two that draw it say so.
        text = (ROOT / "src/events.c").read_text(encoding="utf-8")
        owners = [name for name, body in re.findall(r"^EventDesc (\w+) = \{\n(.*?)^\};", text, re.M | re.S)
                  if ".own_ps_bubble = true," in body]
        self.assertEqual(owners, ["Powershield", "PowershieldRally"])

    def test_edge_cancel_overlay_for_each_human_on_the_legal_stages(self):
        """Every human's, on one character or not, for the last move each did, with the floors found once
        a draw for everyone."""
        for ply, slot in enumerate((HUMAN, CPU, HUMAN, HUMAN)):
            self.m.fn("TestPort", ply, slot, FOX)
        self.assertEqual(self.m.draw(), [])  # Off by default.
        self.m.on(FLAG_EDGES)
        self.assertEqual(self.m.info(FLAG_EDGES), 45)
        self.assertEqual(self.m.draw(), [(EDGES, ply, 0, 3, 1) for ply in (0, 2, 3)])
        self.m.fn("TestState", 2, 4)
        self.m.draw()
        self.m.fn("TestState", 2, 0)
        searches = self.m.fn("TestFloorSearches")
        self.assertEqual(self.m.draw(), [(EDGES, ply, move, 3, 1) for ply, move in ((0, 0), (2, 4), (3, 0))])
        self.assertEqual(self.m.fn("TestFloorSearches"), searches + 1)
        stages = [self.m.fn("TestStageID", i) for i in range(6)]
        for stage in range(len(ledge_lines())):
            self.m.fn("TestStage", stage)
            self.assertEqual(bool(self.m.draw()), stage in stages)
        self.m.fn("TestStage", stages[0])
        for pass_ in range(3):
            if pass_ != self.m.info(LINES_GX_PASS):
                self.assertEqual(self.m.draw(pass_), [])
        self.m.fn("TestSceneChange")  # The next match starts over.
        self.m.fn("TestMatchStart")
        self.assertEqual(self.m.draw(), [(EDGES, ply, 0, 3, 1) for ply in (0, 2, 3)])

    def test_edge_cancel_overlay_leaves_edge_cancel_training_to_draw_yours(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_EDGES)
        event = self.m.info(EVENT)
        for major, owns, drawn in ((event, (0, 0, 0, 1), 0), (event, (1, 1, 1, 0), 1), (event + 1, (0, 0, 0, 1), 1)):
            with self.subTest(major=major, owns=owns):
                self.m.fn("TestEvent", major, *owns)
                self.assertEqual(len(self.m.draw()), drawn)
        text = (ROOT / "src/events.c").read_text(encoding="utf-8")
        owners = [name for name, body in re.findall(r"^EventDesc (\w+) = \{\n(.*?)^\};", text, re.M | re.S)
                  if ".own_edge_cancel = true," in body]
        self.assertEqual(owners, ["EdgeCancel"])

    def track(self):
        """The calls a frame's process makes."""
        count = self.m.fn("TestTrack")
        return [tuple(self.m.fn("TestCall", i, key) for key in range(3)) for i in range(count)]

    def test_double_jump_height_for_each_human_on_any_stage(self):
        """Every human's, two on one character or not, followed each frame after the fighters move."""
        for ply, slot in enumerate((HUMAN, CPU, HUMAN, ABSENT)):
            self.m.fn("TestPort", ply, slot, FOX)
        self.assertEqual((self.m.draw(), self.track()), ([], []))  # Off by default.
        self.assertEqual((self.m.info(FLAG_DOUBLE), self.m.info(PRIORITY)), (46, 15))
        self.m.on(FLAG_DOUBLE)
        self.assertEqual(self.track(), [(MEASURE, 0, FOX), (TRACK, 0, 0), (MEASURE, 2, FOX), (TRACK, 2, 0)])
        color = 10 + self.m.info(LINE_DJ)
        for stage in range(len(ledge_lines())):
            self.m.fn("TestStage", stage)
            self.assertEqual(self.m.draw(), [(DOUBLE, 0, 0, color, 0), (DOUBLE, 2, 2, color, 0)])  # Each its own lines.
        for pass_ in range(3):
            if pass_ != self.m.info(LINES_GX_PASS):
                self.assertEqual(self.m.draw(pass_), [])
        self.m.fn("TestPause", 1)
        self.assertEqual(self.track(), [])  # It holds still, and still shows.
        self.assertEqual(len(self.m.draw()), 2)

    def test_double_jump_height_starts_over_when_its_turned_on(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_DOUBLE)
        self.track()
        self.assertEqual(self.track(), [(TRACK, 0, 1)])  # It knows a jump could come last frame.
        self.m.on()
        self.assertEqual(self.track(), [])
        self.m.on(FLAG_DOUBLE)
        self.assertEqual(self.track(), [(TRACK, 0, 0)])
        self.m.fn("TestPort", 0, HUMAN, self.m.info(ROY) + 1)  # Past the cast.
        self.assertEqual((self.track(), self.m.draw()), ([], []))

    def test_double_jump_height_leaves_the_events_that_draw_it(self):
        self.m.fn("TestPort", 0, HUMAN, FOX)
        self.m.on(FLAG_DOUBLE)
        self.track()
        event = self.m.info(EVENT)
        for major, own, drawn in ((event, 1, 0), (event, 0, 1), (event + 1, 1, 1)):
            with self.subTest(major=major, own=own):
                self.m.fn("TestEvent", major, 1, 1, 1, 1)
                self.m.fn("TestOwnDoubleJump", own)
                self.assertEqual((len(self.track()), len(self.m.draw())), (drawn, drawn))
        text = (ROOT / "src/events.c").read_text(encoding="utf-8")
        owners = [name for name, body in re.findall(r"^EventDesc (\w+) = \{\n(.*?)^\};", text, re.M | re.S)
                  if ".own_double_jump = true," in body]
        self.assertEqual(sorted(owners), ["FoxUpthrow", "Grabercise", "TargetPractice"])


if __name__ == "__main__":
    unittest.main()
