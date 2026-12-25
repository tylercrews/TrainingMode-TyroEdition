"""Execute the Boost Grab Overlay Gecko code in a PowerPC emulator.

python scripts/build_boost_grab_gecko.py
python tests/test_boost_grab_gecko.py -v
With melee.iso at the repo root, the game's own dash attack check (800D8AE0) and window timer
(8008B584) decide every boost grab here. It checks each frame's color, the misses, rollbacks and the
code alongside the other fighter tint codes, whose committed .gct files it uses. Requires Unicorn (the
existing build/test-deps install is supported).
"""
import functools
import random
import re
import struct
import unittest

import test_fox_up_b_fuse_gecko as fox
from test_invincibility_gecko import BLUE, FT, OBJ, ROOT, gpr, install, reg

CODES = ROOT / "slippi-gecko-codes"
FOLDER = CODES / "boost-grab-overlay"
GCT, TEXT = FOLDER / "boost-grab-overlay.gct", FOLDER / "boost-grab-overlay.txt"
OTHERS = {name: CODES / name / f"{name}.gct" for name in (
    "invincibility-overlay", "invincibility-stoplight", "recovery-punish-timing", "smash-attack-timing", "actionable")}
CALLBACK, HOOK = fox.CALLBACK, 0x80080E28
CAMERA, TICK = 0x8006D9EC, 0x8006D9F0
# The callback's prologue through the hook (mr r28,r3), then its 800805C8 renderer call, which gets the
# fighter back from r28.
STUB = bytes.fromhex("7C0802A6 90010004 9421FF60 BF61008C 7C7C1B78 38A00001 7F83E378 4BFFF795"
                     "BB61008C 800100A4 382100A0 7C0803A6 4E800020")
PADS = 0x804C21CC
WAIT, DASH, RUN, DASH_ATTACK, GUARD, CATCH, GRAB = 14, 20, 21, 50, 178, 212, 214
KIRBY, KIRBY_DASH_ATTACK = 4, 351
LR, A, Z = 0x80000000, 0x100, 0x10
IASA, ENTER_GRAB, SET_TIMER = 0x800D8AE0, 0x800D8C54, 0x8008B584
PULSE = (180, 140, 100, 60, 20, 60, 100, 140)
RED, YELLOW, GREEN, CYAN = 0xFF2828, 0xFFF000, 0x50FF5A, 0x00FFFF
ACTIONABLE_YELLOW = 0xFFF000DC


def flash(color, frames, start=0):
    return [color << 8 | PULSE[(start + i) % 8] for i in range(frames)]


@functools.lru_cache(maxsize=None)
def native_code():
    """The dash attack's interrupt check and its window timer's setter, from the disc."""
    if not fox.ISO.exists(): return []
    disc = fox.DiscTests()
    disc.setUpClass()
    return [(at, struct.pack(f">{words}I", *disc.words(at, words))) for at, words in ((IASA, 47), (SET_TIMER, 10))]


class Machine(fox.Machine):
    def __init__(self, allocation=0x81700000, others=()):
        stub, gct = fox.CALLBACK_STUB, fox.GCT
        fox.CALLBACK_STUB, fox.GCT = STUB, GCT
        try:
            super().__init__(allocation)
        finally:
            fox.CALLBACK_STUB, fox.GCT = stub, gct
        self.cpu.mem_write(CAMERA, bytes.fromhex("7C0802A6"))
        self.w(0x804DB6A0 - 0x514C, 0x80C10000)  # stc_ftcommon, PlCo.
        self.w(0x80C10000 + 0x68, 3, "f")
        for at, code in native_code(): self.cpu.mem_write(at, code)
        self.w(FT + 8, 1)
        self.actionable = "actionable" in others
        for at, name in zip(range(0x81500000, 0x81700000, 0x20000), others):
            install(self.cpu, OTHERS[name], at, self.allocations)
        self.now, self.state, self.lr = 100, RUN, 0

    def native(self, cpu, address, size, _):
        done = {0x800952DC: 0, 0x800D8E94: 1, 0x800D952C: 1}.get(address)  # Not throwing an item; can grab.
        if address == ENTER_GRAB:
            assert cpu.reg_read(gpr(4)) == GRAB
            self.state = GRAB
            self.w(FT + 0x2340, 0)
            done = 0
        if done is None: return super().native(cpu, address, size, _)
        cpu.reg_write(gpr(3), done)
        cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))

    def frame(self, state=None, lr=0, pad=0, hitlag=0, at=None, anim=0):
        """One simulated frame: the inputs, the game's own check or a new state, then the tick and a draw."""
        self.now = self.now + 1 if at is None else at
        lr = lr or pad & Z  # The game's inputs keep Z's own bit, and set shield's and A's with it.
        self.w(FT + 0x65C, (LR if lr else 0) | (A if pad & (Z | A) else 0) | pad & Z)
        self.w(FT + 0x668, LR if lr and not self.lr else 0)
        self.lr = lr
        self.w(PADS, pad)
        self.b(FT + 0x221A, 0x20 if hitlag else 0)
        self.cpu.reg_write(gpr(3), OBJ)
        if state is not None:
            if state in (DASH_ATTACK, KIRBY_DASH_ATTACK) and self.state != state: self.run(SET_TIMER)
            self.state = state
        elif self.state in (DASH_ATTACK, KIRBY_DASH_ATTACK) and not hitlag: self.run(IASA)
        self.w(FT + 0x10, self.state)
        self.w(FT + 0x894, anim, "f")
        self.w(0x804DB6A0 - 0x49AC, self.now & 0xFFFFFFFF)
        self.cpu.reg_write(gpr(3), OBJ)
        self.run(CAMERA, TICK + 4)
        return self.draw()


@unittest.skipUnless(fox.ISO.exists(), "melee.iso is not at the repo root")
class BoostGrabTests(unittest.TestCase):
    def test_each_boost_grab_frame_has_its_color(self):
        for base in (0x80010000, 0x81700000):
            for state, kind in ((DASH_ATTACK, 1), (KIRBY_DASH_ATTACK, KIRBY)):
                for wait, color in enumerate((YELLOW, GREEN, CYAN)):
                    with self.subTest(base=hex(base), state=state, wait=wait):
                        m = Machine(base)
                        m.w(FT + 4, kind)
                        shown = [m.frame(RUN), m.frame(state)] + [m.frame() for _ in range(wait)]
                        self.assertEqual(shown, [0] * (wait + 2))
                        self.assertEqual([m.frame(lr=1) for _ in range(10)], flash(color, 10))
                        self.assertEqual((m.state, m.frame(WAIT)), (GRAB, 0))

    def test_too_late_is_red_until_the_dash_attack_ends(self):
        for late in range(3, 12):
            m = Machine()
            m.frame(RUN); m.frame(DASH_ATTACK)
            self.assertEqual([m.frame() for _ in range(late)], [0] * late)
            self.assertEqual([m.frame(lr=i < 2) for i in range(10)], flash(RED, 10))
            self.assertEqual((m.state, m.frame(WAIT)), (DASH_ATTACK, 0))

    def test_a_dash_attack_without_a_grab_shows_nothing(self):
        m = Machine()
        m.frame(RUN)
        self.assertEqual([m.frame(DASH_ATTACK)] + [m.frame() for _ in range(30)], [0] * 31)
        m.w(FT + 0xE0, 1)  # Off an edge, it can't grab.
        self.assertEqual(m.frame(lr=1), 0)

    def test_hitlag_holds_the_window_and_the_pulse(self):
        m = Machine()
        m.frame(RUN); m.frame(DASH_ATTACK); m.frame()
        self.assertEqual([m.frame(lr=1, hitlag=1) for _ in range(4)], [0] * 4)
        self.assertEqual(m.frame(lr=1), flash(GREEN, 1)[0])  # 2f once the hitlag is over.
        self.assertEqual([m.frame(hitlag=h) for h in (0, 1, 1, 0)], [GREEN << 8 | a for a in (140, 140, 140, 100)])

    def test_too_early_is_a_dash_grab_and_red(self):
        early = {  # Shield and A as (pad, shield held) from the dash grab's own frame on.
            "together": [(A, 1)],
            "shield first": [(A, 1)] * 4,
            "z and a": [(Z | A, 1)],
        }
        for name, inputs in early.items():
            for before in (DASH, RUN, GUARD):
                with self.subTest(name, before=before):
                    m = Machine()
                    m.frame(before)
                    shown = [m.frame(GRAB if i == 0 else None, lr=lr, pad=pad) for i, (pad, lr) in enumerate(inputs)]
                    shown += [m.frame() for _ in range(10 - len(inputs))]
                    self.assertEqual(shown, flash(RED, 10))
                    self.assertEqual(m.frame(WAIT), 0)

    def z_grab(self, *pads):
        """A Z dash grab holding these buttons on each frame, from its own on."""
        m = Machine()
        m.frame(RUN)
        return [m.frame(GRAB if i == 0 else None, pad=pad) for i, pad in enumerate(pads)]

    def test_a_z_dash_grab_is_red_only_if_a_follows(self):
        self.assertEqual(self.z_grab(*[Z] * 10), [0] * 10)
        for late in range(6):
            shown = self.z_grab(*[Z] * late, *[Z | A] * 4)
            self.assertEqual(shown, [0] * late + (flash(RED, 4) if late <= 3 else [0] * 4), late)

    def test_other_grabs_show_nothing(self):
        m = Machine()
        for before in (WAIT, GUARD, RUN):
            m.frame(before)
            self.assertEqual([m.frame(CATCH, lr=1, pad=A) for _ in range(5)], [0] * 5)

    def test_a_rollback_forgets_the_frames_it_replaces(self):
        m = Machine()
        start = m.now + 1
        m.frame(RUN); m.frame(DASH_ATTACK); m.frame(); m.frame(lr=1)
        self.assertEqual(m.draw(), flash(GREEN, 1)[0])
        # Back to the dash attack's first frame, with the grab a frame earlier.
        m.frame(RUN, at=start); m.frame(DASH_ATTACK, at=start + 1)
        self.assertEqual(m.draw(), 0)
        self.assertEqual([m.frame(lr=1, at=start + 2 + i) for i in range(4)], flash(YELLOW, 4))
        # And again: it never grabbed, then pressed too late. Simulating a frame twice changes nothing.
        m.frame(RUN, at=start); m.frame(DASH_ATTACK, at=start + 1)
        self.assertEqual([m.frame(at=start + 2 + i) for i in range(4)], [0] * 4)
        timer = struct.unpack(">I", m.cpu.mem_read(FT + 0x2340, 4))[0]
        self.assertEqual(timer, 0)
        for _ in range(3):
            m.lr = 0
            self.assertEqual(m.frame(lr=1, at=start + 6), flash(RED, 1)[0])
        self.assertEqual(m.frame(at=start + 7), flash(RED, 2)[1])

    def test_a_respawn_a_gap_or_a_dead_fighter_starts_over(self):
        for change in (lambda m: m.w(FT + 8, 2), lambda m: m.b(FT + 0x221F, 0x40), lambda m: m.b(FT + 0x221F, 0x10)):
            m = Machine()
            m.frame(RUN); m.frame(DASH_ATTACK)
            self.assertEqual(m.frame(lr=1), flash(YELLOW, 1)[0])
            change(m)
            self.assertEqual((m.draw(), m.frame(lr=1)), (0, 0))
        m = Machine()
        m.frame(RUN); m.frame(DASH_ATTACK); m.frame(lr=1)
        self.assertEqual(m.frame(lr=1, at=m.now + 2), 0)  # A frame it never saw in between.

    def test_the_ring_wraps_and_each_fighter_has_their_own(self):
        m = Machine()
        for ply in (0, 1, 3):
            m.fighter(ply)
            for wait, color in ((0, YELLOW), (2, CYAN)):
                m.frame(RUN); m.frame(DASH_ATTACK)
                for _ in range(wait): m.frame()
                self.assertEqual([m.frame(lr=1) for _ in range(40)], flash(color, 40))
        for ply in (6, 255):  # Not a port the game has.
            m.fighter(ply)
            m.frame(RUN); m.frame(DASH_ATTACK)
            self.assertEqual(m.frame(lr=1), 0)

    def test_with_the_other_tint_codes(self):
        m = Machine(others=tuple(OTHERS))
        self.assertEqual(sorted(m.allocations), [CAMERA, TICK, 0x800805C8] + [CALLBACK + i for i in range(0, 20, 4)])
        m.frame(RUN); m.frame(DASH_ATTACK)
        m.protect(game=1)
        self.assertEqual(m.draw(), BLUE)  # The Invincibility Overlay's color,
        self.assertEqual(m.frame(lr=1), flash(YELLOW, 1)[0])  # which this shows over,
        self.assertEqual(m.frame(anim=1), flash(YELLOW, 2)[1])
        self.assertEqual(m.frame(anim=4), ACTIONABLE_YELLOW)  # and under Actionable's.
        self.assertEqual(m.frame(WAIT) >> 8, GREEN)  # Actionable's green, once they can act.
        for _ in range(3): shown = m.frame(WAIT, anim=9)
        self.assertEqual(shown, BLUE)

    def test_it_puts_back_the_colors_the_registers_and_the_stack(self):
        for others in ((), tuple(OTHERS)):
            for colanim in (0, 10):
                m = Machine(others=others)
                m.cpu.mem_write(FT + 0x408, random.Random(9).randbytes(0x180))
                m.w(FT + 0x430, colanim)
                m.frame(RUN); m.frame(DASH_ATTACK); m.frame(lr=1)
                before = bytes(m.cpu.mem_read(FT, 0x2400))
                rng = random.Random(72)
                for i in range(14, 32): m.cpu.reg_write(gpr(i), rng.getrandbits(32))
                m.cpu.reg_write(reg.UC_PPC_REG_CR, 0x12345678)
                saved = [1, 2, 13] + list(range(14, 32))
                expected = [m.cpu.reg_read(gpr(i)) for i in saved]
                self.assertEqual(m.draw(), flash(YELLOW, 1)[0])
                self.assertEqual([m.cpu.reg_read(gpr(i)) for i in saved], expected)
                self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_CR) & 0x00FFF000, 0x00345000)  # cr2-cr4
                self.assertEqual(bytes(m.cpu.mem_read(FT, 0x2400)), before)

    def test_the_tick_keeps_every_register(self):
        m = Machine()
        m.frame(RUN); m.frame(DASH_ATTACK)
        rng = random.Random(71)
        for i in range(32):
            if i not in (1, 2, 13): m.cpu.reg_write(gpr(i), rng.getrandbits(32))
            m.cpu.reg_write(getattr(reg, f"UC_PPC_REG_FPR{i}"), struct.unpack(">Q", struct.pack(">d", i + .25))[0])
        m.cpu.reg_write(gpr(3), OBJ)
        controls = (reg.UC_PPC_REG_CR, reg.UC_PPC_REG_CTR, reg.UC_PPC_REG_FPSCR)
        for control, value in zip(controls, (0x12345678, 0x12345678, 0)): m.cpu.reg_write(control, value)
        everything = lambda: ([m.cpu.reg_read(gpr(i)) for i in range(32)] +
                              [m.cpu.reg_read(getattr(reg, f"UC_PPC_REG_FPR{i}")) for i in range(32)] +
                              [m.cpu.reg_read(c) for c in controls])
        expected, fighter = everything(), bytes(m.cpu.mem_read(FT, 0x2400))
        m.run(TICK, TICK + 4)
        self.assertEqual(everything(), expected)
        self.assertEqual(bytes(m.cpu.mem_read(FT, 0x2400)), fighter)
        # The displaced stw r0,4(r1): r0 is the return address the instruction before it read.
        self.assertEqual(struct.unpack(">I", m.cpu.mem_read(expected[1] + 4, 4))[0], expected[0])


class HookTests(unittest.TestCase):
    def test_two_c2s_and_the_text_holds_them(self):
        code, at, hooks = GCT.read_bytes(), 8, []
        while code[at] != 0xF0:
            first, second = struct.unpack_from(">II", code, at)
            self.assertEqual(first >> 24, 0xC2)
            hooks.append(0x80000000 | (first & 0x1FFFFFF))
            at += 8 + second * 8
        self.assertEqual((hooks, code[at:]), ([HOOK, TICK], bytes.fromhex("F0000000 00000000")))
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r"[0-9A-F]{8} [0-9A-F]{8}", line)]
        self.assertEqual(code[8:-8], bytes.fromhex("".join(words)))
        self.assertRegex(TEXT.read_text().splitlines()[0], r"^\$Boost Grab Overlay v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$")

    def test_the_hooks_are_no_other_codes(self):
        taken = set()
        for text in CODES.rglob("*.txt"):
            if text.parent != FOLDER:
                taken |= {0x80000000 | (int(at, 16) & 0x1FFFFFF)
                          for at in re.findall(r"^C[23]([0-9A-F]{6}) [0-9A-F]{8}$", text.read_text(), re.M)}
        self.assertTrue({CALLBACK, HOOK - 4, CAMERA} <= taken)
        self.assertFalse({HOOK, TICK} & taken)

    @unittest.skipUnless(fox.ISO.exists(), "melee.iso is not at the repo root")
    def test_the_hooked_instructions_on_the_disc(self):
        disc = fox.DiscTests()
        disc.setUpClass()
        # mflr r0; stw r0,4(r1); stwu r1,-160(r1); stmw r27,140(r1); mr r28,r3 (the hook); mr r29,r4.
        self.assertEqual(disc.words(CALLBACK, 6), [0x7C0802A6, 0x90010004, 0x9421FF60, 0xBF61008C, 0x7C7C1B78, 0x7C9D2378])
        # Fighter_procCamera: mflr r0; stw r0,4(r1) (the hook).
        self.assertEqual(disc.words(CAMERA, 2), [0x7C0802A6, 0x90010004])


if __name__ == "__main__":
    unittest.main()
