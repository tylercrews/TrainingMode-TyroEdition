"""Execute the Timing Fuses Only Gecko code in a PowerPC emulator.

python scripts/build_timing_fuses_only_gecko.py
python tests/test_timing_fuses_only_gecko.py -v
Recovery Punish Timing's and Smash Attack Timing's fuses on every frame of every move in their tables,
with no tint of its own, and the invincibility fuse alone and lined up with either. Requires Unicorn
(the existing build/test-deps install is supported).
"""
import random
import re
import struct
import unittest

import recovery_model as model
import test_fox_up_b_fuse_gecko as fox
from test_fox_up_b_fuse_gecko import CODES, FT, HOOK, WAIT, expected_fuse, expected_invincibility
from test_invincibility_gecko import BLUE, gpr, reg
from test_ledge_timing import CASES, OPTIONS, drawn
from test_recovery_punish_gecko import Machine as PunishMachine
from test_smash_timing import DOWN, MARTH, ROWS, UP, row
from test_throw_timing import THROWS, played, rates

FOLDER = CODES / "timing-fuses-only"
GCT, TEXT = FOLDER / "timing-fuses-only.gct", FOLDER / "timing-fuses-only.txt"
AT = (10, 20, 0)


class Machine(PunishMachine):
    def __init__(self, *args, **kwargs):
        other, fox.GCT = fox.GCT, GCT
        try:
            super().__init__(*args, **kwargs)
        finally:
            fox.GCT = other


class FuseTests(unittest.TestCase):
    def assertBatch(self, batch, quads):
        want = [vertex for quad in quads for vertex in quad]
        self.assertEqual(len(batch), len(want))
        for (*at, color), (*wanted, wanted_color) in zip(batch, want):
            for a, b in zip(at, wanted):
                self.assertAlmostEqual(a, b, delta=1e-4)
            self.assertEqual(color, wanted_color)

    def recoveries(self, states, base):
        """Recovery Punish Timing's fuses, frame by frame, and never a tint."""
        m = Machine(base)
        for state, kind, name, start in states:
            frames, windows = model.MOVES[name]
            timer, var = model.TIMERS.get((state, kind), (0, 0))
            for frame in model.state_frames(state, kind, name, start):
                m.fox(state=state, kind=kind, frame=35 if timer else frame - start)
                if timer:
                    m.w(FT + 0x2340 + var * 4, timer - (frame - start))
                m.w(FT + 0x914, not frame)
                self.assertEqual(m.draw(), 0, (name, state, frame))
                batches = m.batches() if m.fifo else []
                self.assertEqual(len(batches), 1 if frames else 0)  # Some have no set end, so no fuse.
                if frames:
                    self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, frame))

    def smashes(self, rows, base):
        m = Machine(base)
        for state, kind, frames, windows in rows:
            for frame in range(frames):
                m.fox(state=state, kind=kind, frame=frame)
                self.assertEqual(m.draw(), 0, (state, kind, frame))
                batch, = m.batches()
                self.assertBatch(batch, model.expected_move(*AT, frames, windows, frame))
            m.fox(state=state, kind=kind, frame=frames)
            self.assertEqual((m.draw(), m.fifo), (0, []))

    def ledge_options(self, cases, base):
        m = Machine(base)
        for kind, option in cases:
            frames, _, windows = OPTIONS[kind, option]
            for state, frame, at in drawn(kind, option):
                m.fox(state=state, kind=kind, frame=frame)
                self.assertEqual(m.draw(), 0, (kind, option, at))
                batch, = m.batches()
                self.assertBatch(batch, model.expected_move(*AT, frames, windows, at))
            m.fox(state=state, kind=kind, frame=frame + 1)
            self.assertEqual((m.draw(), m.fifo), (0, []))

    def test_every_throw(self):
        m = Machine()
        for kind, throw in THROWS:
            for rate in {max(rates(kind, throw)), min(rates(kind, throw))}:
                frames, windows = played(kind, throw, rate)
                m.w(FT + 0x89C, rate, "f")
                for i, at in enumerate(frames):
                    m.fox(state=219 + throw, kind=kind, frame=at)
                    m.ledge(0, respawn=max(8 - i, 0))
                    self.assertEqual(m.draw(), 0, (kind, throw, i))
                    batch, = m.batches()
                    self.assertBatch(batch, model.expected_move(*AT, len(frames), windows, i))

    # All three tables, in parts so they can run side by side, at two allocations.
    def test_every_recovery_1(self): self.recoveries(model.STATES[0::6], 0x81700000)
    def test_every_recovery_2(self): self.recoveries(model.STATES[1::6], 0x80010000)
    def test_every_recovery_3(self): self.recoveries(model.STATES[2::6], 0x81700000)
    def test_every_recovery_4(self): self.recoveries(model.STATES[3::6], 0x80010000)
    def test_every_recovery_5(self): self.recoveries(model.STATES[4::6], 0x81700000)
    def test_every_recovery_6(self): self.recoveries(model.STATES[5::6], 0x80010000)
    def test_every_smash_1(self): self.smashes(ROWS[0::4], 0x81700000)
    def test_every_smash_2(self): self.smashes(ROWS[1::4], 0x80010000)
    def test_every_smash_3(self): self.smashes(ROWS[2::4], 0x81700000)
    def test_every_smash_4(self): self.smashes(ROWS[3::4], 0x80010000)

    def test_every_ledge_option_1(self): self.ledge_options(CASES[0::4], 0x81700000)
    def test_every_ledge_option_2(self): self.ledge_options(CASES[1::4], 0x80010000)
    def test_every_ledge_option_3(self): self.ledge_options(CASES[2::4], 0x81700000)
    def test_every_ledge_option_4(self): self.ledge_options(CASES[3::4], 0x80010000)

    def test_every_frame_of_the_ledges_and_the_respawns(self):
        m = Machine()
        m.fox(state=WAIT, kind=MARTH)
        for ledge, respawn, width in [(left, 0, 30) for left in range(30, 0, -1)] + [(0, left, 60) for left in range(120, 0, -1)]:
            m.ledge(ledge, respawn=respawn)
            self.assertEqual(m.draw(), 0)
            batch, = m.batches()
            self.assertBatch(batch, expected_invincibility(*AT, ledge or respawn, width))
        m.ledge(0)
        self.assertEqual((m.draw(), m.fifo), (0, []))

    def test_the_invincibility_lines_up_with_a_recoverys_and_a_smashs(self):
        """Its end is over the frame they can be hit again, in one code for both."""
        m = Machine()
        for frame in range(43):
            left = max(30 - frame, 0)
            m.ledge(left)
            m.fox(frame=frame)
            self.assertEqual(m.draw(), 0)
            batches = m.batches()
            self.assertEqual(len(batches), 2 if left else 1)
            self.assertBatch(batches[0], expected_fuse(*AT, frame))
            if left:
                self.assertBatch(batches[1], expected_invincibility(*AT, left, 30, frame))
        for state, kind in ((DOWN, MARTH), (UP, 1)):
            frames, windows = row(state, kind)
            for frame in range(20):
                m.fox(state=state, kind=kind, frame=frame)
                m.ledge(20 - frame)
                self.assertEqual(m.draw(), 0)
                smash, inv = m.batches()
                self.assertBatch(smash, model.expected_move(*AT, frames, windows, frame))
                self.assertBatch(inv, expected_invincibility(*AT, 20 - frame, 30, frame, frames))

    def test_no_tint_while_invincible_and_the_other_codes_tints_still_show(self):
        m = Machine()
        m.protect(game=1)
        for state in (UP, fox.HOLD, WAIT):
            m.fox(state=state, frame=9)
            self.assertEqual(m.draw(), 0)
        m = Machine(overlay=True, stoplight=True, actionable=True)
        m.ledge(20)
        for state in (UP, fox.HOLD, WAIT):
            m.fox(state=state, frame=9)
            self.assertEqual(m.draw(), BLUE)  # The Invincibility Overlay's.
            self.assertEqual(len(m.batches()), 1 if state == WAIT else 2)

    def test_nothing_for_other_states_or_a_fighter_it_cant_show(self):
        m = Machine()
        for state in (WAIT, 57, 65):
            m.fox(state=state, frame=5)
            self.assertEqual((m.draw(), m.fifo), (0, []))
        m.ledge(12)
        for state in (UP, fox.HOLD, WAIT):
            m.fox(state=state, frame=9)
            for at, flag in [(0x221F, 0x40), (0x221F, 0x10), (0x221E, 0x80)]:  # Dead, asleep, invisible.
                m.b(FT + at, flag)
                self.assertEqual((m.draw(), m.fifo), (0, []))
                m.b(FT + at, 0)

    def test_once_a_frame_before_the_model(self):
        m = Machine()
        m.ledge(12)
        for state in (UP, fox.HOLD, WAIT):
            m.fox(state=state, frame=9)
            for pass_number, flag in [(1, 0), (2, 0), (0, 1), (1, 1), (0, 2)]:
                m.draw(pass_number, flag)
                self.assertEqual(m.fifo, [])
            m.draw()
            self.assertEqual(len(m.batches()), 1 if state == WAIT else 2)
            self.assertEqual(m.colors[-1][3], len(m.calls))

    def test_it_changes_nothing_on_the_fighter_and_keeps_the_registers_and_the_stack(self):
        for state in (UP, fox.HOLD, WAIT):
            for base in (0x80010000, 0x81700000):
                m = Machine(base)
                m.cpu.mem_write(FT + 0x408, random.Random(9).randbytes(0x180))
                m.w(FT + 0x430, 0)
                m.fox(state=state, frame=9)
                m.ledge(12)
                before = bytes(m.cpu.mem_read(FT, 0x2400))
                rng = random.Random(72)
                for i in range(14, 32):
                    m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                m.cpu.reg_write(reg.UC_PPC_REG_CR, 0x12345678)
                expected = [m.cpu.reg_read(gpr(i)) for i in [1, 2, 13] + list(range(14, 32))]
                m.draw()
                self.assertEqual([m.cpu.reg_read(gpr(i)) for i in [1, 2, 13] + list(range(14, 32))], expected)
                self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_CR) & 0x00FFF000, 0x00345000)  # cr2-cr4
                self.assertEqual(bytes(m.cpu.mem_read(FT, 0x2400)), before)


class HookTests(unittest.TestCase):
    def test_one_c2_and_the_text_holds_it(self):
        code = GCT.read_bytes()
        first, second = struct.unpack_from(">II", code, 8)
        self.assertEqual((first >> 24, 0x80000000 | (first & 0x1FFFFFF)), (0xC2, HOOK))
        self.assertEqual(code[16 + second * 8:], bytes.fromhex("F0000000 00000000"))
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r"[0-9A-F]{8} [0-9A-F]{8}", line)]
        self.assertEqual(code[8:-8], bytes.fromhex("".join(words)))
        self.assertRegex(TEXT.read_text().splitlines()[0],
                         r"^\$Timing Fuses Only v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$")

    def test_only_the_codes_it_replaces_share_the_hook(self):
        sharing = {text.parent.name for text in CODES.rglob("*.txt")
                   if f"\nC2{HOOK & 0xFFFFFF:06X} " in text.read_text()}
        self.assertEqual(sharing, {"timing-fuses-only", "recovery-punish-timing", "fox-up-b-fuse"})


if __name__ == "__main__":
    unittest.main()
