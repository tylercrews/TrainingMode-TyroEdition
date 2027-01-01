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
from test_fox_up_b_fuse_gecko import CODES, FT, HOOK, WAIT, expected_fuse, expected_invincibility
from test_invincibility_gecko import BLUE, gpr, reg
from test_ledge_timing import CASES, OPTIONS, drawn
from test_throw_timing import THROWS, played, rates

FOLDER = CODES / "recovery-punish-timing"
GCT, TEXT = FOLDER / "recovery-punish-timing.gct", FOLDER / "recovery-punish-timing.txt"
AT = (10, 20, 0)
CHECK_LINES, ECB_BOTTOM = 0x80051EC8, 0x780  # mpCheckMultiple, and the height of the ECB's bottom.


class Machine(fox.Machine):
    """With a floor for the air dodge's line check: (x0, x1, y), or none."""
    floor = None

    def native(self, cpu, address, size, _):
        if address != CHECK_LINES:
            return super().native(cpu, address, size, _)
        x, y, to_x, to_y = (struct.unpack(">d", struct.pack(">Q", cpu.reg_read(getattr(reg, f"UC_PPC_REG_FPR{n}"))))[0]
                            for n in range(1, 5))
        ints = [cpu.reg_read(gpr(n)) for n in range(3, 10)]
        assert x == to_x and ints == [0, 0, 0, 0, 1, 0xFFFFFFFF, 0xFFFFFFFF], (x, to_x, ints)
        self.calls.append(("mpCheckMultiple", (x, y, to_y)))
        for n in (0, *range(4, 13)):  # As a real call may.
            cpu.reg_write(gpr(n), 0xDEAD0000 | n)
        for n in range(14):
            cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{n}"), 0x7FF8DEAD00000000 | n)
        cpu.reg_write(reg.UC_PPC_REG_CR0, 0)
        x0, x1, height = self.floor or (0, 0, 0)
        cpu.reg_write(gpr(3), int(bool(self.floor) and x0 <= x <= x1 and to_y <= height <= y))
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))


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

    def ledge_options(self, cases, base):
        m = Machine(base)
        for kind, option in cases:
            frames, _, windows = OPTIONS[kind, option]
            for state, frame, at in drawn(kind, option):
                m.fox(state=state, kind=kind, frame=frame)
                self.assertEqual(m.draw(), model.tint(windows, at), (kind, option, at))
                batch, = m.batches()
                self.assertBatch(batch, model.expected_move(*AT, frames, windows, at))
            m.fox(state=state, kind=kind, frame=frame + 1)
            self.assertEqual((m.draw(), m.fifo), (0, []))

    # Every getup, attack, roll and jump from the ledge, in parts too, at two allocations.
    def test_every_ledge_option_1(self): self.ledge_options(CASES[0::4], 0x81700000)
    def test_every_ledge_option_2(self): self.ledge_options(CASES[1::4], 0x80010000)
    def test_every_ledge_option_3(self): self.ledge_options(CASES[2::4], 0x81700000)
    def test_every_ledge_option_4(self): self.ledge_options(CASES[3::4], 0x80010000)

    def test_an_air_dodge_shows_anywhere(self):
        m, falcon = Machine(), model.KINDS["FTKIND_FALCON"]
        for floor in ((-85, 85, 0), (-85, 85, AT[1]), None):  # Over the stage, a wavedash and off the stage.
            m.floor = floor
            for frame, tint in ((2, model.GREEN), (4, model.CYAN), (29, model.CYAN), (30, model.GREEN), (49, model.GREEN)):
                m.fox(state=model.AIR_DODGE, kind=falcon, frame=frame)
                self.assertEqual(m.draw(), tint)
                self.assertBatch(m.batches()[0], model.expected_move(*AT, *model.MOVES["MOVE_AIR_DODGE"], frame))
                self.assertEqual(m.named("mpCheckMultiple"), [])
        m.fox(state=43, kind=falcon, frame=1)  # Landing out of it.
        self.assertEqual((m.draw(), m.fifo), (0, []))

    def test_firing_a_grapple_only_shows_with_no_floor_under_it(self):
        m, samus = Machine(), model.KINDS["FTKIND_SAMUS"]
        x, y, _ = AT
        for floor, bottom, shows in (((-85, 85, 0), 0, False), ((-85, 85, y), 0, False), ((-85, x - 1, 0), 0, True),
                                     ((-85, 85, y + 5), 0, True), ((-85, 85, y + 5), 6, False), (None, 0, True)):
            with self.subTest(floor=floor, bottom=bottom):
                m.floor = floor
                m.w(FT + ECB_BOTTOM, bottom, "f")
                m.fox(state=357, kind=samus, frame=12)
                self.assertEqual(m.draw(), model.MAGENTA if shows else 0)
                self.assertEqual(m.named("mpCheckMultiple"), [(x, y + bottom + 1, y + bottom - 499)])
                if not shows:
                    self.assertEqual(m.fifo, [])
        m.fox(frame=25)
        m.draw()
        self.assertEqual(m.named("mpCheckMultiple"), [])  # Only the grapples look.

    def test_the_grapples_hang(self):
        m, (chain, item) = Machine(), (0x80D80000, 0x80D90000)
        frames, windows = model.MOVES[model.HANG]
        m.w(chain + 0x2C, item)
        for (state, kind), at in model.CHAINS.items():
            m.fox(state=state, kind=kind, frame=24)
            m.w(FT + 0x2238, 0), m.w(FT + 0x223C, 0)
            m.w(FT + at, chain)
            for what, left in [(model.HANGING, left) for left in range(180, -1, -1)] + [(model.SWINGING, 0), (model.PULLING, 90)]:
                m.w(item + 0x24, what)
                m.w(FT + 0x2344, left, "f")
                self.assertEqual(m.draw(), model.GREEN)
                if what == model.HANGING:
                    self.assertBatch(m.batches()[0], model.expected_move(*AT, frames, windows, min(180 - left, 179)))
                else:
                    self.assertEqual(m.fifo, [])
        # Over the stage, only firing it looks for a floor.
        m.floor = (-85, 85, 0)
        for state, kind in model.CHAINS:
            for at, tint, looks in ((state - 1, 0, 1), (state, model.GREEN, 0)):
                m.fox(state=at, kind=kind, frame=12)
                self.assertEqual((m.draw(), len(m.named("mpCheckMultiple"))), (tint, looks))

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

    def test_every_throw_is_a_fuse_with_no_tint(self):
        """At its slowest and fastest. tests/test_throw_timing.py has every speed."""
        m = Machine()
        for kind, throw in THROWS:
            for rate in {max(rates(kind, throw)), min(rates(kind, throw))}:
                frames, windows = played(kind, throw, rate)
                m.w(FT + 0x89C, rate, "f")
                for i, at in enumerate(frames):
                    m.fox(state=219 + throw, kind=kind, frame=at)
                    m.ledge(0, respawn=max(8 - i, 0))
                    self.assertEqual(m.draw(), 0)
                    batch, = m.batches()  # Its 8 invincible frames are in it, not a fuse of their own.
                    self.assertBatch(batch, model.expected_move(*AT, len(frames), windows, i))

    def test_a_respawns_invincibility_still_shows_over_a_throw(self):
        m = Machine()
        frames, windows = played(1, 2, 1.0)
        for i in range(12):
            m.fox(state=221, frame=frames[i])
            m.ledge(0, respawn=50 - i)
            m.draw()
            throw, left = m.batches()
            self.assertBatch(throw, model.expected_move(*AT, len(frames), windows, i))
            self.assertBatch(left, expected_invincibility(*AT, 50 - i, 60, i, len(frames)))

    def test_nothing_for_a_throw_while_kirbys_out_of_sight(self):
        m = Machine()
        m.fox(state=221, kind=4, frame=40)
        m.b(FT + 0x221E, 0x80)
        self.assertEqual((m.draw(), m.fifo), (0, []))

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
