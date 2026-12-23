"""Execute the Smash Attack Timing Gecko code in a PowerPC emulator.

python scripts/build_smash_timing_gecko.py
python tests/test_smash_timing_gecko.py -v
The tint and the fuse on every frame of every smash in src/smash_timing.h, and the code alongside the
other fighter tint codes, whose committed .gct files it uses. Requires Unicorn (the existing
build/test-deps install is supported), and melee.iso for the disc checks.
"""
import random
import re
import struct
import unittest

import recovery_model as model
import test_fox_up_b_fuse_gecko as fox
from test_fox_up_b_fuse_gecko import CALLBACK, CODES, FT, WAIT, expected_fuse, expected_invincibility
from test_invincibility_gecko import BLUE, OBJ, gpr, install, reg
from test_smash_timing import AIMED, DOWN, FORWARD, FOX, MARTH, ROWS, UP, row

FOLDER = CODES / "smash-attack-timing"
GCT, TEXT = FOLDER / "smash-attack-timing.gct", FOLDER / "smash-attack-timing.txt"
PUNISH = CODES / "recovery-punish-timing/recovery-punish-timing.gct"
AT, HOOK = (10, 20, 0), 0x80080E24
# fox.CALLBACK_STUB with the real stmw r27,140(r1) and its lmw: the hook is the fourth instruction.
STUB = bytes.fromhex("7C0802A6 90010004 9421FF60 BF61008C 38A00001 4BFFF79D BB61008C 800100A4 382100A0 7C0803A6 4E800020")


class Machine(fox.Machine):
    def __init__(self, allocation=0x81700000, others=(), **kwargs):
        stub, gct = fox.CALLBACK_STUB, fox.GCT
        fox.CALLBACK_STUB, fox.GCT = STUB, GCT
        try:
            super().__init__(allocation, **kwargs)
        finally:
            fox.CALLBACK_STUB, fox.GCT = stub, gct
        for at, path in zip((0x81600000, 0x81680000), others):
            install(self.cpu, path, at, self.allocations)


class SmashTimingTests(unittest.TestCase):
    def assertBatch(self, batch, quads):
        want = [vertex for quad in quads for vertex in quad]
        self.assertEqual(len(batch), len(want))
        for (*at, color), (*wanted, wanted_color) in zip(batch, want):
            for a, b in zip(at, wanted):
                self.assertAlmostEqual(a, b, delta=1e-4)
            self.assertEqual(color, wanted_color)

    def every_frame_of(self, rows, base):
        m = Machine(base)
        for state, kind, frames, windows in rows:
            for frame in range(frames):
                m.fox(state=state, kind=kind, frame=frame)
                self.assertEqual(m.draw(), model.tint(windows, frame), (state, kind, frame))
                batches = m.batches()
                self.assertEqual(len(batches), 1)
                self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, frame))
            m.fox(state=state, kind=kind, frame=frames)
            self.assertEqual((m.draw(), m.calls), (0, []))

    # The whole table, in parts so they can run side by side, at two allocations.
    def test_every_smash_1(self): self.every_frame_of(ROWS[0::4], 0x81700000)
    def test_every_smash_2(self): self.every_frame_of(ROWS[1::4], 0x80010000)
    def test_every_smash_3(self): self.every_frame_of(ROWS[2::4], 0x81700000)
    def test_every_smash_4(self): self.every_frame_of(ROWS[3::4], 0x80010000)

    def test_an_aimed_forward_smash_is_the_same(self):
        m = Machine()
        frames, windows = row(FORWARD, 0)
        for state in AIMED:
            m.fox(state=state, kind=0, frame=13)
            self.assertEqual(m.draw(), model.MAGENTA)
            self.assertBatch(m.batches()[0], model.expected_move(*AT, frames, windows, 13))

    def test_cyan_while_invincible_but_a_hit_is_still_magenta(self):
        m = Machine()
        m.protect(game=1)
        for frame, tint in ((3, model.CYAN), (9, model.MAGENTA), (30, model.CYAN)):
            m.fox(state=UP, frame=frame)
            self.assertEqual(m.draw(), tint)

    def test_nothing_for_other_states_or_a_fighter_it_cant_show(self):
        m = Machine()
        for state, kind in ((WAIT, FOX), (57, FOX), (65, FOX), (fox.HOLD, FOX), (341, MARTH)):
            m.fox(state=state, kind=kind, frame=5)
            self.assertEqual((m.draw(), m.calls), (0, []))
        m.fox(state=UP, frame=9)
        for at, flag in [(0x221F, 0x40), (0x221F, 0x10), (0x221E, 0x80)]:
            m.b(FT + at, flag)
            self.assertEqual((m.draw(), m.calls), (0, []))
            m.b(FT + at, 0)
        self.assertEqual(m.draw(), model.MAGENTA)

    def test_once_a_frame_before_the_model(self):
        m = Machine()
        m.fox(state=UP, frame=9)
        for pass_number, flag in [(1, 0), (2, 0), (0, 1), (1, 1), (0, 2)]:
            self.assertEqual(m.draw(pass_number, flag), model.MAGENTA)
            self.assertEqual(m.fifo, [])
        m.draw()
        self.assertEqual(len(m.batches()), 1)
        self.assertEqual(m.colors[-1][3], len(m.calls))

    def test_it_puts_back_the_colors_the_registers_and_the_stack(self):
        for state in (UP, WAIT):
            for others in ((), (PUNISH,)):
                m = Machine(others=others, overlay=True, stoplight=True)
                m.cpu.mem_write(FT + 0x408, random.Random(9).randbytes(0x180))
                m.w(FT + 0x430, 0)
                m.fox(state=state, frame=9)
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

    def test_with_recovery_punish_timing_or_the_fox_fuse_and_the_other_tints(self):
        for other in (PUNISH, fox.GCT):
            m = Machine(others=(other,), overlay=True, stoplight=True, actionable=True)
            self.assertEqual(sorted(m.allocations)[-4:], [CALLBACK, CALLBACK + 4, CALLBACK + 8, HOOK])
            frames, windows = row(UP, FOX)
            for frame in range(frames):
                m.fox(state=UP, frame=frame)
                self.assertEqual(m.draw(), model.tint(windows, frame))
                self.assertBatch(m.batches()[0], model.expected_move(*AT, frames, windows, frame))
            for frame in range(43):  # His up-B's charge is still the other code's.
                m.fox(frame=frame)
                self.assertEqual(m.draw(), model.MAGENTA if 20 <= frame < 33 else model.GREEN)
                self.assertEqual(len(m.batches()), 1)
                self.assertBatch(m.batches()[0], expected_fuse(*AT, frame))
            m.fox(state=WAIT)
            m.ledge(20)
            self.assertEqual(m.draw(), BLUE)  # The Overlay's color, outside a smash.
        # Recovery Punish Timing's invincibility fuse is centered over a smash's, just above.
        m = Machine(others=(PUNISH,))
        frames, windows = row(DOWN, MARTH)
        m.fox(state=DOWN, kind=MARTH, frame=3)
        m.ledge(20)
        self.assertEqual(m.draw(), model.CYAN)
        inv, smash = m.batches()
        self.assertBatch(inv, expected_invincibility(*AT, 20, 30))
        self.assertBatch(smash, model.expected_move(*AT, frames, windows, 3))


class HookTests(unittest.TestCase):
    def test_one_c2_and_the_text_holds_it(self):
        code = GCT.read_bytes()
        first, second = struct.unpack_from(">II", code, 8)
        self.assertEqual((first >> 24, 0x80000000 | (first & 0x1FFFFFF)), (0xC2, HOOK))
        self.assertEqual(code[16 + second * 8:], bytes.fromhex("F0000000 00000000"))
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r"[0-9A-F]{8} [0-9A-F]{8}", line)]
        self.assertEqual(code[8:-8], bytes.fromhex("".join(words)))
        self.assertRegex(TEXT.read_text().splitlines()[0],
                         r"^\$Smash Attack Timing v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$")

    def test_the_hook_is_no_other_codes(self):
        taken = set()
        for text in CODES.rglob("*.txt"):
            if text.parent != FOLDER:
                taken |= {0x80000000 | (int(at, 16) & 0x1FFFFFF)
                          for at in re.findall(r"^C[23]([0-9A-F]{6}) [0-9A-F]{8}$", text.read_text(), re.M)}
        self.assertGreater(len(taken), 30)
        self.assertIn(CALLBACK + 8, taken)
        self.assertNotIn(HOOK, taken)

    @unittest.skipUnless(fox.ISO.exists(), "melee.iso is not at the repo root")
    def test_the_hooked_instruction_and_what_follows(self):
        disc = fox.DiscTests()
        disc.setUpClass()
        # mflr r0; stw r0,4(r1); stwu r1,-160(r1); stmw r27,140(r1) (the hook); mr r28,r3; mr r29,r4.
        self.assertEqual(disc.words(CALLBACK, 6), [0x7C0802A6, 0x90010004, 0x9421FF60, 0xBF61008C, 0x7C7C1B78, 0x7C9D2378])


if __name__ == "__main__":
    unittest.main()
