"""Execute the Recovery Punish Timing Gecko code in a PowerPC emulator.

python scripts/build_recovery_punish_gecko.py
python tests/test_recovery_punish_gecko.py -v
It's the Fox Up-B Fuse's source with every fighter's part on, so this runs that code's tests
(tests/test_fox_up_b_fuse_gecko.py) on it, then the invincibility fuse's. Requires Unicorn (the
existing build/test-deps install is supported), and melee.iso for the disc checks.
"""
import re
import struct
import unittest

import recovery_model as model
import test_fox_up_b_fuse_gecko as fox
from test_fox_up_b_fuse_gecko import CODES, FT, HOOK, Machine, WAIT, expected_fuse, expected_invincibility
from test_invincibility_gecko import BLUE

FOLDER = CODES / "recovery-punish-timing"
GCT, TEXT = FOLDER / "recovery-punish-timing.gct", FOLDER / "recovery-punish-timing.txt"
AT = (10, 20, 0)


class ThisCode:
    """The Fox code's Machine, with this code installed instead."""
    @classmethod
    def setUpClass(cls):
        cls.other, fox.GCT = fox.GCT, GCT
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        fox.GCT = cls.other
        super().tearDownClass()


# These two are for the Fox code alone: this one has the rest of his recoveries, and Falco's.
SHINE = 360


class FoxTintTests(ThisCode, fox.TintTests):
    def test_only_foxs_charge(self):
        m = Machine()
        for kwargs in [dict(state=SHINE), dict(state=fox.WAIT), dict(state=SHINE, kind=fox.FTKIND_FALCO),
                       dict(state=fox.HOLD, kind=0)]:
            with self.subTest(**kwargs):
                m.fox(frame=25, **kwargs)
                self.assertEqual(m.draw(), 0)
                self.assertEqual(m.calls, [])


class FoxFuseTests(ThisCode, fox.FuseTests):
    def test_no_fuse_without_a_charge(self):
        m = Machine()
        m.fox(state=SHINE, frame=0)
        m.draw()
        self.assertEqual(m.fifo, [])


class InvincibilityFuseTests(ThisCode, unittest.TestCase):
    def assertBatch(self, batch, quads):
        want = [vertex for quad in quads for vertex in quad]
        self.assertEqual(len(batch), len(want))
        for (*at, color), (*wanted, wanted_color) in zip(batch, want):
            for a, b in zip(at, wanted):
                self.assertAlmostEqual(a, b, delta=1e-4)
            self.assertEqual(color, wanted_color)

    def test_one_c2_at_the_fox_codes_hook(self):
        code = GCT.read_bytes()
        first, second = struct.unpack_from(">II", code, 8)
        self.assertEqual((first >> 24, 0x80000000 | (first & 0x1FFFFFF)), (0xC2, HOOK))
        self.assertEqual(code[16 + second * 8:], bytes.fromhex("F0000000 00000000"))
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r"[0-9A-F]{8} [0-9A-F]{8}", line)]
        self.assertEqual(code[8:-8], bytes.fromhex("".join(words)))
        self.assertRegex(TEXT.read_text().splitlines()[0],
                         r"^\$Recovery Punish Timing v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$")

    def every_frame_of(self, states):
        m = Machine()
        for state, kind, name, start in states:
            frames, windows = model.MOVES[name]
            timer, var = model.TIMERS.get((state, kind), (0, 0))
            for frame in model.state_frames(state, kind, name, start):
                m.fox(state=state, kind=kind, frame=35 if timer else frame - start)
                if timer:
                    m.w(FT + 0x2340 + var * 4, timer - (frame - start))
                m.w(FT + 0x914, not frame)  # The first hitbox, which only a move with no set end reads.
                self.assertEqual(m.draw(), model.tint(windows, frame), (name, state, frame))
                if not frames:  # No set end: the tint, without a fuse.
                    self.assertEqual(m.fifo, [])
                    continue
                self.assertBatch(m.batches()[0], model.expected_move(*AT, frames, windows, frame))

    # The whole table, in six parts so they can run side by side.
    def test_every_state_in_the_table_1(self): self.every_frame_of(model.STATES[0::6])
    def test_every_state_in_the_table_2(self): self.every_frame_of(model.STATES[1::6])
    def test_every_state_in_the_table_3(self): self.every_frame_of(model.STATES[2::6])
    def test_every_state_in_the_table_4(self): self.every_frame_of(model.STATES[3::6])
    def test_every_state_in_the_table_5(self): self.every_frame_of(model.STATES[4::6])
    def test_every_state_in_the_table_6(self): self.every_frame_of(model.STATES[5::6])

    def test_a_vanished_character_shows_nothing(self):
        """Online, a fuse on a vanished Sheik would show where she's going."""
        m = Machine()
        m.b(FT + 0x221E, 0x80)
        for state, kind in model.TIMERS:
            m.fox(state=state, kind=kind, frame=35)
            m.w(FT + 0x2340, 5)
            m.ledge(12)
            m.draw()
            self.assertEqual(m.calls, [])

    def test_every_frame_of_the_ledges_and_the_respawns_without_a_tint(self):
        for base in (0x80010000, 0x81700000):
            m = Machine(base)
            m.fox(state=WAIT, kind=9)  # Marth.
            for left in range(30, 0, -1):
                m.ledge(left)
                self.assertEqual(m.draw(), 0)
                self.assertEqual(len(m.batches()), 1)
                self.assertBatch(m.batches()[0], expected_invincibility(*AT, left, 30))
            for left in range(120, 0, -1):
                m.ledge(0, respawn=left)
                self.assertEqual(m.draw(), 0)
                self.assertBatch(m.batches()[0], expected_invincibility(*AT, left, 60))
            m.ledge(0)
            m.draw()
            self.assertEqual(m.calls, [])

    def test_both_fuses_in_a_charge_and_cyan_until_the_invincibility_ends(self):
        m = Machine()
        for frame in range(43):
            left = max(30 - frame, 0)
            m.ledge(left)
            m.fox(frame=frame)
            self.assertEqual(m.draw(), fox.MAGENTA if 20 <= frame < 33 else fox.CYAN if left else fox.GREEN)
            batches = m.batches()
            self.assertBatch(batches[0], expected_fuse(*AT, frame))
            self.assertEqual(len(batches), 2 if left else 1)
            if left:
                self.assertBatch(batches[1], expected_invincibility(*AT, left, 30, frame))

    def test_once_a_frame_before_the_model(self):
        m = Machine()
        m.fox(state=WAIT)
        m.ledge(12)
        for pass_number, flag in [(1, 0), (2, 0), (0, 1), (1, 1), (0, 2)]:
            m.draw(pass_number, flag)
            self.assertEqual(m.fifo, [])
        m.draw()
        self.assertEqual(len(m.batches()), 1)
        self.assertEqual(m.colors[-1][3], len(m.calls))

    def test_a_throws_8_frames_show_nothing(self):
        m = Machine()
        for state in (219, 220, 221, 222):
            for count in range(8):
                m.fox(state=state, frame=count)
                m.ledge(0, respawn=8 - count)
                m.draw()
                self.assertEqual(m.fifo, [])
                m.ledge(0, respawn=50 - count)
                m.draw()
                self.assertBatch(m.batches()[0], expected_invincibility(*AT, 50 - count, 60))

    def test_nothing_for_a_dead_sleeping_or_invisible_fighter(self):
        m = Machine()
        m.fox(state=WAIT)
        m.ledge(12)
        for at, flag in [(0x221F, 0x40), (0x221F, 0x10), (0x221E, 0x80)]:
            m.b(FT + at, flag)
            m.draw()
            self.assertEqual(m.calls, [])
            m.b(FT + at, 0)

    def test_the_invincibility_overlay_and_stoplight_still_tint(self):
        m = Machine(overlay=True, stoplight=True)
        m.fox(state=WAIT)
        m.ledge(20)
        self.assertEqual(m.draw(), BLUE)
        self.assertEqual(len(m.batches()), 1)
        m.ledge(6)
        stoplight = m.draw()
        self.assertNotIn(stoplight, (0, BLUE))
        self.assertBatch(m.batches()[0], expected_invincibility(*AT, 6, 30))


if __name__ == "__main__":
    unittest.main()
