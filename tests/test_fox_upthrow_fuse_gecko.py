"""Execute the Fox Upthrow Fuse Gecko code in a PowerPC emulator.

python scripts/build_fox_upthrow_fuse_gecko.py
python tests/test_fox_upthrow_fuse_gecko.py -v
It checks every frame of Fox's up throw on every weight, that nothing else shows it, and the code alongside the
others that draw on a fighter, whose committed .gct files it uses. With melee.iso at the repo root, the hook is
checked against the disc. Requires Unicorn (the existing build/test-deps install is supported).
"""
import random
import re
import struct
import unittest

import test_fox_up_b_fuse_gecko as fox
from test_invincibility_gecko import BLUE, FT, gpr, install, reg
from test_throw_timing import WEIGHTS, played, speed

CODES = fox.CODES
FOLDER = CODES / "fox-upthrow-fuse"
GCT, TEXT = FOLDER / "fox-upthrow-fuse.gct", FOLDER / "fox-upthrow-fuse.txt"
OTHERS = {name: CODES / name / f"{name}.gct" for name in (
    "invincibility-overlay", "invincibility-stoplight", "timing-fuses-only", "recovery-punish-timing",
    "smash-attack-timing", "boost-grab-overlay", "run-turnaround", "actionable")}
CALLBACK, HOOK = fox.CALLBACK, 0x80080E30
# The callback's prologue through the hook (lwz r30,44(r3)), then its 800805C8 renderer call, which gets the
# fighter and the pass back from r28 and r29.
STUB = bytes.fromhex("7C0802A6 90010004 9421FF60 BF61008C 7C7C1B78 7C9D2378 83C3002C 38A00001 7F83E378 7FA4EB78 4BFFF789"
                     "BB61008C 800100A4 382100A0 7C0803A6 4E800020")
FOX, FALCO, UP_THROW, WAIT = 1, 22, 221, 14
RED, YELLOW = (230, 50, 50, 230), (230, 216, 0, 230)
DROP, YELLOW_FRAMES = 5, 4
AT = (10, 20, 0)
# How long Fox is in it: the replays' numbers (scripts/uthrow_followups.py) for Pichu, Fox, Mario and Bowser.
KNOWN = {55: 21, 75: 29, 100: 38, 117: 45}


def expected(x, y, z, frames, frame):
    """The fuse's quads: the backing, what's left of the red and the yellow, and the spark."""
    left, cy, turns = x - frames * fox.UNIT / 2, y - DROP, frames - YELLOW_FRAMES
    half, pad = fox.SAFE_HALF, fox.PAD
    at = lambda n: left + n * fox.UNIT  # noqa: E731
    quads = [(at(0) - pad, cy - half - pad, at(frames) + pad, cy + half + pad, fox.BACKING)]
    if frame < turns:
        quads.append((at(frame), cy - half, at(turns), cy + half, RED))
    quads += [(at(max(frame, turns)), cy - half, at(frames), cy + half, YELLOW),
              (at(frame) - fox.SPARK_W, cy - fox.SPARK_H, at(frame) + fox.SPARK_W, cy + fox.SPARK_H, fox.SPARK)]
    return [v for a, b, c, d, color in quads for v in ((a, b, z, color), (c, b, z, color), (c, d, z, color), (a, d, z, color))]


class Machine(fox.Machine):
    def __init__(self, allocation=0x81700000, others=()):
        stub, gct = fox.CALLBACK_STUB, fox.GCT
        fox.CALLBACK_STUB, fox.GCT = STUB, GCT
        try:
            super().__init__(allocation)
        finally:
            fox.CALLBACK_STUB, fox.GCT = stub, gct
        self.actionable = "actionable" in others
        for at, name in zip(range(0x81400000, 0x81700000, 0x20000), others):
            install(self.cpu, OTHERS[name], at, self.allocations)

    def throw(self, frame, rate=1.0, kind=FOX, state=UP_THROW, at=AT):
        self.fox(state=state, frame=frame, kind=kind, at=at)
        self.w(FT + 0x89C, rate, "f")


class FuseTests(unittest.TestCase):
    def assertBatch(self, batch, want):
        self.assertEqual(len(batch), len(want))
        for (*at, color), (*wanted, wanted_color) in zip(batch, want):
            for a, b in zip(at, wanted):
                self.assertAlmostEqual(a, b, delta=1e-4)
            self.assertEqual(color, wanted_color)

    def test_every_frame_on_every_weight(self):
        for base in (0x81700000, 0x80010000):
            m = Machine(base)
            for weight in WEIGHTS:
                rate = speed(weight)
                frames, _ = played(FOX, 2, rate)
                self.assertEqual(len(frames), KNOWN.get(weight, len(frames)))
                for i, at in enumerate(frames):
                    m.throw(at, rate)
                    self.assertEqual(m.draw(), 0)  # It has no tint.
                    batch, = m.batches()
                    self.assertBatch(batch, expected(*AT, len(frames), i))

    def test_it_follows_fox(self):
        m = Machine()
        m.throw(12.0, at=(-55.5, 3.25, 1.5))
        m.draw()
        self.assertBatch(m.batches()[0], expected(-55.5, 3.25, 1.5, 38, 11))

    def test_only_foxs_up_throw(self):
        m = Machine()
        for how in (dict(kind=FALCO), dict(kind=0), dict(state=219), dict(state=220), dict(state=222), dict(state=WAIT),
                    dict(frame=39.0), dict(rate=0.0), dict(rate=-1.0), dict(rate=float("nan"))):
            m.throw(**{"frame": 9.0, **how})
            self.assertEqual((m.draw(), m.fifo), (0, []), how)
        m.throw(9.0)
        for at, flag in [(0x221F, 0x40), (0x221F, 0x10), (0x221E, 0x80)]:  # Dead, asleep, invisible.
            m.b(FT + at, flag)
            self.assertEqual((m.draw(), m.fifo), (0, []))
            m.b(FT + at, 0)

    def test_once_a_frame_before_the_model(self):
        m = Machine()
        m.throw(9.0)
        for pass_number, flag in [(1, 0), (2, 0), (0, 1), (1, 1), (0, 2)]:
            m.draw(pass_number, flag)
            self.assertEqual(m.fifo, [])
        m.draw()
        self.assertEqual(len(m.batches()), 1)
        self.assertEqual(m.colors[-1][3], len(m.calls))

    def test_alongside_every_other_code_on_a_fighter(self):
        """With one of the two that share a hook at a time. Theirs is over him, and this one's under his feet."""
        rest = [name for name in OTHERS if name not in ("timing-fuses-only", "recovery-punish-timing")]
        for fuses in ("timing-fuses-only", "recovery-punish-timing"):
            m = Machine(others=[*rest, fuses])
            self.assertIn(HOOK, m.allocations)
            m.throw(9.0)
            m.ledge(0)
            m.draw()
            heights = sorted(min(y for _, y, _, _ in batch) > AT[1] for batch in m.batches())
            self.assertEqual(heights, [False, True])
            m.throw(5.0, state=WAIT)
            m.ledge(20)
            self.assertEqual(m.draw(), BLUE)  # The Invincibility Overlay's.
            self.assertEqual(len(m.batches()), 1)

    def test_it_changes_nothing_on_the_fighter_and_keeps_the_registers_and_the_stack(self):
        for state in (UP_THROW, WAIT):
            for others in ((), ("run-turnaround", "boost-grab-overlay", "smash-attack-timing")):
                m = Machine(others=others)
                m.cpu.mem_write(FT + 0x408, random.Random(9).randbytes(0x180))
                m.w(FT + 0x430, 0)
                m.throw(9.0, state=state)
                before = bytes(m.cpu.mem_read(FT, 0x2400))
                rng = random.Random(72)
                for i in range(14, 32):
                    m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                    m.cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{i}"), struct.unpack(">Q", struct.pack(">d", i + .5))[0])
                m.cpu.reg_write(reg.UC_PPC_REG_CR, 0x12345678)
                saved = [gpr(i) for i in [1, 2, 13, *range(14, 32)]] + [getattr(reg, f"UC_PPC_REG_FPR{i}") for i in range(14, 32)]
                wanted = [m.cpu.reg_read(i) for i in saved]
                m.draw()
                self.assertEqual([m.cpu.reg_read(i) for i in saved], wanted)
                self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_CR) & 0x00FFF000, 0x00345000)  # cr2-cr4
                self.assertEqual(bytes(m.cpu.mem_read(FT, 0x2400)), before)


class HookTests(unittest.TestCase):
    def test_one_c2_and_the_text_holds_it(self):
        code = GCT.read_bytes()
        first, second = struct.unpack_from(">II", code, 8)
        self.assertEqual((first, code[16 + second * 8:]), (0xC2000000 | HOOK & 0x1FFFFFF, bytes.fromhex("F0000000 00000000")))
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r"[0-9A-F]{8} [0-9A-F]{8}", line)]
        self.assertEqual(code[8:-8], bytes.fromhex("".join(words)))
        self.assertRegex(TEXT.read_text().splitlines()[0], r"^\$Fox Upthrow Fuse v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$")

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
        # The prologue through lwz r30,44(r3) (the hook), and the lbz after it, which native_draw goes back to.
        self.assertEqual(disc.words(CALLBACK, 8), [0x7C0802A6, 0x90010004, 0x9421FF60, 0xBF61008C, 0x7C7C1B78,
                                                   0x7C9D2378, 0x83C3002C, 0x881E221F])


if __name__ == "__main__":
    unittest.main()
