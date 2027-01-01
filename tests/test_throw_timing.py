"""Execute the production throw fuses in a PowerPC emulator.

python tests/test_throw_timing.py -v
Uses tests/recovery_punish_probe.c, since they're part of Recovery Punish Timing. Every frame of every
character's throws, on every weight there is, must draw tests/recovery_model.py's fuse for what a model of
the throw's own says, and the table must be what scripts/throw_timing.py reads from melee.iso. The Recovery
Punish Timing, Timing Fuses Only and Fox Upthrow Fuse Gecko tests use its THROWS and played() too. Needs
Unicorn in build/test-deps and build/Start.dol.
"""
import re
import struct
import sys
import unittest

import recovery_model as model
import test_recovery_punish as punish
from test_recovery_punish import ASLEEP, AT, DEAD, INVISIBLE, PRESENT, ROOT, WAIT
sys.path.insert(0, str(ROOT / "scripts"))
import recovery_windows as windows
import throw_timing as disc

ELF = ROOT / "build/throw-timing-test.elf"
ISO = ROOT / "melee.iso"
FOX, KIRBY, BOWSER, POPO, NANA = (model.KINDS["FTKIND_" + k] for k in ("FOX", "KIRBY", "BOWSER", "POPO", "NANA"))
WEIGHTS = [55, 60, 70, 75, 80, 85, 87, 88, 90, 94, 100, 104, 108, 109, 110, 114, 117]
INVINCIBLE = 8
UP = 2
# The throws that play at one speed on everyone, by kind, 1 for forward, 2 back, 4 up and 8 down, which
# test_which_throws_go_by_weight checks against the disc.
SET_SPEED = {model.KINDS["FTKIND_" + name]: mask for name, mask in dict(
    FOX=9, FALCON=7, KIRBY=15, BOWSER=4, LINK=7, SHEIK=15, NESS=8, PEACH=15, POPO=5, NANA=5, PIKACHU=13, JIGGLYPUFF=9,
    MEWTWO=8, ZELDA=8, YOUNGLINK=7, PICHU=13, GANONDORF=7).items()}


def parse():
    """{(kind, throw): (frames, [(start, end)])}, in the animation's frames."""
    rows = {}
    for kind, cells in re.findall(r"^    \[(FTKIND_\w+)\] = \{(.*)\},$", disc.header_table(), re.M):
        found = re.findall(r"\{(\d+)(?:, \{((?:\{\d+, \d+\}(?:, )?)+)\})?\}", cells)
        for throw, (frames, hits) in enumerate(found):
            rows[model.KINDS[kind], throw] = int(frames), [(int(a), int(b)) for a, b in re.findall(r"(\d+), (\d+)", hits)]
    return rows


THROWS = parse()


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def speed(weight):
    """The animation's speed on someone this heavy (Throw_DetermineSpeedFromWeight)."""
    return f32(1 / f32(weight * f32(.01)))


def played(kind, throw, rate):
    """(the animation frame on each frame of the throw, its windows), a step at a time as the game runs it."""
    length, hits = THROWS[kind, throw]
    at, frames = rate, []
    while at < length:
        frames.append(at)
        at = f32(at + rate)
    what = [model.HIT if any(a <= at < b for a, b in hits) else
            model.INVULNERABLE if i < INVINCIBLE else model.SAFE for i, at in enumerate(frames)]
    found = []
    for i, now in enumerate(what):
        if found and found[-1][2] == now:
            found[-1][1] = i + 1
        else:
            found.append([i, i + 1, now])
    return frames, [tuple(w) for w in found if w[2] != model.SAFE]


def masks():
    """{kind: the disc's mask of throws with a set speed}."""
    with open(ISO, "rb") as iso:
        word = windows.read_dol(iso)
        out = {}
        for kind in range(len(windows.CAST)):
            fighter = windows.Fighter(iso, word, kind)
            ft = next(off for name, off in windows.f.archive(fighter.archive)[1].items() if name.startswith("ftData"))
            out[kind] = windows.f.u32(fighter.body, windows.f.u32(fighter.body, ft) + 0x180) >> 24
    return out


def rates(kind, throw):
    """The speeds this throw can play at."""
    return [1.0] if SET_SPEED.get(kind, 0) >> throw & 1 else [speed(weight) for weight in WEIGHTS]


class ThrowTimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        punish.build(ELF)
        cls.elf, punish.ELF = punish.ELF, ELF

    @classmethod
    def tearDownClass(cls):
        punish.ELF = cls.elf

    def setUp(self):
        self.m = punish.Machine()

    def assertBatch(self, batch, quads):
        punish.RecoveryPunishTimingTest.assertBatch(self, batch, quads, self.m.info(punish.MAX_VERTICES))

    def every_frame(self, cases):
        m = self.m
        for kind, throw in cases:
            for rate in rates(kind, throw):
                frames, expected = played(kind, throw, rate)
                for i, at in enumerate(frames):
                    m.fighter(kind=kind, state=219 + throw, frame=at)
                    m.timers(respawn=max(INVINCIBLE - i, 0), rate=rate)
                    batches = m.draw()
                    self.assertEqual(len(batches), 1, (kind, throw, rate, i))  # Its 8 frames are in the fuse.
                    self.assertBatch(batches[0], model.expected_move(*AT, len(frames), expected, i))

    def test_every_frame_of_every_throw_1(self): self.every_frame(sorted(THROWS)[0::4])
    def test_every_frame_of_every_throw_2(self): self.every_frame(sorted(THROWS)[1::4])
    def test_every_frame_of_every_throw_3(self): self.every_frame(sorted(THROWS)[2::4])
    def test_every_frame_of_every_throw_4(self): self.every_frame(sorted(THROWS)[3::4])

    def test_a_heavier_character_takes_longer_to_throw(self):
        lengths = [len(played(FOX, UP, speed(weight))[0]) + 1 for weight in WEIGHTS]
        self.assertEqual(lengths, sorted(lengths))
        self.assertEqual(dict(zip(WEIGHTS, lengths))[100], 39)

    def test_only_with_recovery_punish_timing_on(self):
        m = self.m
        m.fighter(kind=FOX, state=221, frame=12.0)
        m.timers(rate=1.0)
        for recoveries, smashes in ((0, 0), (0, 1), (1, 0), (1, 1)):
            m.fn("TestOn", recoveries)
            m.fn("TestSmashOn", smashes)
            self.assertEqual(len(m.draw()), recoveries)

    def test_nothing_for_other_states_or_fighters_it_cant_show(self):
        m = self.m
        for kind, state, rate in ((FOX, WAIT, 1.0), (FOX, 218, 1.0), (FOX, 223, 1.0), (27, 221, 1.0), (255, 221, 1.0),
                                  (FOX, 221, 0.0), (FOX, 221, -1.0), (FOX, 221, float("nan"))):
            m.fighter(kind=kind, state=state, frame=5.0)
            m.timers(rate=rate)
            self.assertEqual(m.draw(), [], (kind, state, rate))
        for how in (0, PRESENT | DEAD, PRESENT | ASLEEP):
            m.fighter(kind=FOX, state=221, frame=5.0, how=how)
            m.timers(rate=1.0)
            self.assertEqual(m.draw(), [])
        m.fighter(kind=FOX, state=221, frame=39.0)  # Past its end.
        m.timers(rate=1.0)
        self.assertEqual(m.draw(), [])

    def test_kirby_keeps_his_while_hes_out_of_sight(self):
        m = self.m
        m.fighter(kind=KIRBY, state=221, frame=40.0, how=PRESENT | INVISIBLE)
        m.timers(rate=1.0)
        batch, = m.draw()
        frames, expected = played(KIRBY, UP, 1.0)
        self.assertBatch(batch, model.expected_move(*AT, len(frames), expected, 39))

    def test_a_respawns_invincibility_still_shows_over_it(self):
        m = self.m
        frames, expected = played(FOX, UP, 1.0)
        for i in range(20):
            m.fighter(kind=FOX, state=221, frame=frames[i])
            m.timers(respawn=40 - i, rate=1.0)
            throw, left = m.draw()
            self.assertBatch(throw, model.expected_move(*AT, len(frames), expected, i))
            self.assertBatch(left, punish.expected_invincibility(*AT, 40 - i, 60, i, frames=len(frames)))

    def test_nana_has_her_own(self):
        m, other = self.m, (30.0, 20.0, 0.0)
        m.fighter(kind=POPO, state=222, frame=10.0)
        m.timers(rate=1.0)
        m.fighter(ms=1, kind=NANA, state=220, frame=4.0, at=other)
        m.timers(ms=1, rate=1.0)
        popo, nana = m.draw()
        for batch, at, kind, throw, i in ((popo, AT, POPO, 3, 9), (nana, other, NANA, 1, 3)):
            frames, expected = played(kind, throw, 1.0)
            self.assertBatch(batch, model.expected_move(*at, len(frames), expected, i))


class TableTest(unittest.TestCase):
    def test_every_character_has_all_four(self):
        self.assertEqual(sorted(THROWS), [(kind, throw) for kind in range(27) for throw in range(4)])
        for (kind, throw), (frames, hits) in THROWS.items():
            at = 0
            for start, end in hits:
                self.assertTrue(at < start < end <= frames, (kind, throw))
                at = end

    def test_some_everyone_knows(self):
        self.assertEqual(THROWS[FOX, UP], (39, []))  # The lasers aren't part of him.
        self.assertEqual(THROWS[FOX, 0], (34, [(10, 11)]))
        self.assertEqual(THROWS[BOWSER, UP], (70, [(20, 52)]))

    @unittest.skipUnless(ISO.exists(), "melee.iso is not at the repo root")
    def test_the_table_is_the_discs(self):
        with open(ISO, "rb") as iso:
            self.assertEqual(disc.table(disc.moves(iso)), disc.header_table())

    @unittest.skipUnless(ISO.exists(), "melee.iso is not at the repo root")
    def test_which_throws_go_by_weight(self):
        self.assertEqual({kind: mask for kind, mask in masks().items() if mask}, SET_SPEED)

    @unittest.skipUnless(ISO.exists(), "melee.iso is not at the repo root")
    def test_the_docs_table(self):
        with open(ISO, "rb") as iso:
            table = disc.markdown(disc.moves(iso))
        self.assertIn(table, (ROOT / "docs/RECOVERY-PUNISH-TIMING.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
