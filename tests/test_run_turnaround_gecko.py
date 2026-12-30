"""Execute the Run Turnaround Gecko code in a PowerPC emulator.

python scripts/build_run_turnaround_gecko.py
python tests/test_run_turnaround_gecko.py -v
It checks when a fighter flashes and what color, pauses, hitlag and rollbacks, and the code alongside the
other fighter tint codes, whose committed .gct files it uses. With melee.iso at the repo root, the hook is
checked against the disc. Requires Unicorn (the existing build/test-deps install is supported).
"""
import random
import re
import struct
import unittest

import test_fox_up_b_fuse_gecko as fox
from test_invincibility_gecko import BLUE, FT, OBJ, ROOT, gpr, install, reg

CODES = ROOT / "slippi-gecko-codes"
FOLDER = CODES / "run-turnaround"
GCT, TEXT = FOLDER / "run-turnaround.gct", FOLDER / "run-turnaround.txt"
OTHERS = {name: CODES / name / f"{name}.gct" for name in (
    "invincibility-overlay", "invincibility-stoplight", "recovery-punish-timing", "smash-attack-timing",
    "boost-grab-overlay", "actionable")}
CALLBACK, HOOK = fox.CALLBACK, 0x80080E2C
# The callback's prologue through the hook (mr r29,r4), then its 800805C8 renderer call, which gets the
# fighter and the pass back from r28 and r29.
STUB = bytes.fromhex("7C0802A6 90010004 9421FF60 BF61008C 7C7C1B78 7C9D2378 38A00001 7F83E378 7FA4EB78 4BFFF78D"
                     "BB61008C 800100A4 382100A0 7C0803A6 4E800020")
WAIT, TURN, TURN_RUN, DASH, RUN = 14, 18, 19, 20, 21
PULSE = (180, 140, 100, 60, 20, 60, 100, 140)


def flash(frames, start=0):
    return [0xFF282800 | PULSE[(start + i) % 8] for i in range(frames)]


class Machine(fox.Machine):
    def __init__(self, allocation=0x81700000, others=()):
        stub, gct = fox.CALLBACK_STUB, fox.GCT
        fox.CALLBACK_STUB, fox.GCT = STUB, GCT
        try:
            super().__init__(allocation)
        finally:
            fox.CALLBACK_STUB, fox.GCT = stub, gct
        self.actionable = "actionable" in others
        for at, name in zip(range(0x81500000, 0x81700000, 0x20000), others):
            install(self.cpu, OTHERS[name], at, self.allocations)
        self.now = 100

    def frame(self, state, at=None):
        self.now = self.now + 1 if at is None else at
        self.w(FT + 0x10, state)
        self.w(FT + 0x894, 1, "f")
        self.w(0x804DB6A0 - 0x49AC, self.now & 0xFFFFFFFF)
        return self.draw()


class RunTurnaroundTests(unittest.TestCase):
    def test_only_a_run_turnaround_flashes_and_from_its_first_frame(self):
        for base in (0x80010000, 0x81700000):
            m = Machine(base)
            self.assertEqual([m.frame(s) for s in (WAIT, TURN, DASH, RUN)], [0] * 4)
            self.assertEqual([m.frame(TURN_RUN) for _ in range(20)], flash(20))
            self.assertEqual([m.frame(RUN), m.frame(WAIT)], [0, 0])
            self.assertEqual([m.frame(TURN_RUN) for _ in range(3)], flash(3))  # The next one starts over.
        for state in range(400):
            if state != TURN_RUN: self.assertEqual(m.frame(state), 0, state)

    def test_a_pause_holds_the_pulse(self):
        m = Machine()
        m.frame(RUN); m.frame(TURN_RUN); m.frame(TURN_RUN)
        self.assertEqual([m.draw() for _ in range(5)], flash(1, 1) * 5)
        self.assertEqual(m.frame(TURN_RUN), flash(1, 2)[0])

    def test_rollbacks(self):
        m = Machine()
        m.frame(RUN)
        shown = [m.frame(TURN_RUN) for _ in range(3)]
        # Netplay draws only the last frame it simulated, so a few can be skipped and the pulse goes on.
        self.assertEqual(shown + [m.frame(TURN_RUN, at=m.now + 3)], flash(3) + flash(1, 5))
        # A replacement that isn't turning around stops at once.
        self.assertEqual(m.frame(RUN), 0)
        # Drawn on an earlier frame than the last one: it starts over, still red.
        m.frame(TURN_RUN); m.frame(TURN_RUN)
        self.assertEqual(m.frame(TURN_RUN, at=m.now - 1), flash(1)[0])
        # A match starts its count over at -123.
        self.assertEqual([m.frame(TURN_RUN, at=-123), m.frame(TURN_RUN)], flash(2))

    def test_each_fighter_has_their_own_and_dead_ones_none(self):
        m = Machine()
        for ply in (0, 1, 2, 3):
            m.fighter(ply)
            m.frame(RUN)
            self.assertEqual([m.frame(TURN_RUN) for _ in range(9)], flash(9))
        for ply in (6, 255):  # Not a port the game has.
            m.fighter(ply)
            self.assertEqual(m.frame(TURN_RUN), 0)
        for flag in (0x40, 0x10):
            m = Machine()
            m.b(FT + 0x221F, flag)
            self.assertEqual(m.frame(TURN_RUN), 0)

    def test_with_the_other_tint_codes(self):
        m = Machine(others=tuple(OTHERS))
        self.assertEqual([at for at in sorted(m.allocations) if CALLBACK <= at < CALLBACK + 64],
                         [CALLBACK + i for i in range(0, 24, 4)])
        m.protect(game=1)
        self.assertEqual(m.frame(RUN), BLUE)  # The Invincibility Overlay's color,
        self.assertEqual([m.frame(TURN_RUN) for _ in range(9)], flash(9))  # which this shows over.
        self.assertEqual(m.frame(RUN), BLUE)

    def test_it_puts_back_the_colors_the_registers_and_the_stack(self):
        for others in ((), tuple(OTHERS)):
            for colanim in (0, 10):
                for state in (RUN, TURN_RUN):
                    m = Machine(others=others)
                    m.cpu.mem_write(FT + 0x408, random.Random(9).randbytes(0x180))
                    m.w(FT + 0x430, colanim)
                    m.frame(state)
                    before = bytes(m.cpu.mem_read(FT, 0x2400))
                    rng = random.Random(72)
                    for i in range(14, 32): m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                    m.cpu.reg_write(reg.UC_PPC_REG_CR, 0x12345678)
                    saved = [1, 2, 13] + list(range(14, 32))
                    expected = [m.cpu.reg_read(gpr(i)) for i in saved]
                    shown = m.draw()
                    if state == TURN_RUN: self.assertEqual(shown, flash(1)[0])
                    self.assertEqual([m.cpu.reg_read(gpr(i)) for i in saved], expected)
                    self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_CR) & 0x00FFF000, 0x00345000)  # cr2-cr4
                    self.assertEqual(bytes(m.cpu.mem_read(FT, 0x2400)), before)


class HookTests(unittest.TestCase):
    def test_one_c2_and_the_text_holds_it(self):
        code = GCT.read_bytes()
        first, second = struct.unpack_from(">II", code, 8)
        self.assertEqual((first, code[16 + second * 8:]), (0xC2000000 | HOOK & 0x1FFFFFF, bytes.fromhex("F0000000 00000000")))
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r"[0-9A-F]{8} [0-9A-F]{8}", line)]
        self.assertEqual(code[8:-8], bytes.fromhex("".join(words)))
        self.assertRegex(TEXT.read_text().splitlines()[0], r"^\$Run Turnaround v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$")

    def test_the_hook_is_no_other_codes(self):
        taken = set()
        for text in CODES.rglob("*.txt"):
            if text.parent != FOLDER:
                taken |= {0x80000000 | (int(at, 16) & 0x1FFFFFF)
                          for at in re.findall(r"^C[23]([0-9A-F]{6}) [0-9A-F]{8}$", text.read_text(), re.M)}
        self.assertIn(HOOK - 4, taken)
        self.assertNotIn(HOOK, taken)

    @unittest.skipUnless(fox.ISO.exists(), "melee.iso is not at the repo root")
    def test_the_hooked_instructions_on_the_disc(self):
        disc = fox.DiscTests()
        disc.setUpClass()
        # The prologue through mr r28,r3, mr r29,r4 (the hook), and lwz r30,44(r3), which still needs r3.
        self.assertEqual(disc.words(CALLBACK, 7), [0x7C0802A6, 0x90010004, 0x9421FF60, 0xBF61008C, 0x7C7C1B78,
                                                   0x7C9D2378, 0x83C3002C])


if __name__ == "__main__":
    unittest.main()
