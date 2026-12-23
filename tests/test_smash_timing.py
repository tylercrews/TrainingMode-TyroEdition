"""Execute the production Smash Attack Timing fuse in a PowerPC emulator.

python tests/test_smash_timing.py -v
Uses tests/recovery_punish_probe.c, since src/recovery_punish_game.c draws both settings' fuses. Every
frame of every row of src/smash_timing.h's table must draw tests/recovery_model.py's fuse, and the table
must be what scripts/smash_timing.py reads from melee.iso. The tint is Cue_Draw's, which
tests/test_settings.py covers (SmashTimingTintTests). Needs Unicorn in build/test-deps and
build/Start.dol.
"""
import re
import unittest

import recovery_model as model
import test_recovery_punish as punish
from test_recovery_punish import ASLEEP, AT, DEAD, INVISIBLE, PRESENT, ROOT, WAIT
import sys
sys.path.insert(0, str(ROOT / "scripts"))
import smash_timing as disc

ELF = ROOT / "build/smash-timing-test.elf"
ISO = ROOT / "melee.iso"
HEADER = (ROOT / "src/smash_timing.h").read_text(encoding="utf-8")
# [(state, fighter kind, frames, [(start, end, what)])]
ROWS = [(int(state), model.KINDS[kind], int(frames),
         [(int(a), int(b), model.HIT) for a, b in re.findall(r"\{(\d+), (\d+)\}", hits)])
        for state, kind, frames, hits in re.findall(r"^    \{(\d+), (FTKIND_\w+), (\d+), \{(.*)\}\},$", HEADER, re.M)]
FORWARD, UP, DOWN, AIMED = 60, 63, 64, (58, 59, 61, 62)
FOX, MARTH, NESS, POPO, NANA, GAW = (model.KINDS["FTKIND_" + k] for k in ("FOX", "MARTH", "NESS", "POPO", "NANA", "GAW"))
FLAG, HIT_WINDOWS = 40, 3


def row(state, kind):
    return next((frames, windows) for s, k, frames, windows in ROWS if (s, k) == (state, kind))


class Machine(punish.Machine):
    def __init__(self):
        super().__init__()
        self.settings(smashes=1)

    def settings(self, recoveries=0, smashes=0):
        self.fn("TestOn", recoveries)
        self.fn("TestSmashOn", smashes)


class SmashTimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        punish.build(ELF)
        cls.elf, punish.ELF = punish.ELF, ELF

    @classmethod
    def tearDownClass(cls):
        punish.ELF = cls.elf

    def setUp(self):
        self.m = Machine()

    def assertBatch(self, batch, quads):
        punish.RecoveryPunishTimingTest.assertBatch(self, batch, quads, self.m.info(punish.MAX_VERTICES))

    def test_every_frame_of_every_smash(self):
        m = self.m
        for state, kind, frames, windows in ROWS:
            for frame in range(frames):
                m.fighter(kind=kind, state=state, frame=float(frame))
                batches = m.draw()
                self.assertEqual(len(batches), 1, (state, kind, frame))
                self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, frame))
            for frame in (frames, frames + 5):  # They can act: nothing to punish.
                m.fighter(kind=kind, state=state, frame=float(frame))
                self.assertEqual(m.draw(), [], (state, kind, frame))

    def test_an_aimed_forward_smash_is_the_same(self):
        frames, windows = row(FORWARD, 0)
        for state in AIMED:
            self.m.fighter(kind=0, state=state, frame=13.0)
            self.assertBatch(self.m.draw()[0], model.expected_move(*AT, frames, windows, 13))

    def test_charging_holds_the_fuse(self):
        """The game stops the animation while a smash charges, so its frame, all this reads, stays put."""
        self.m.fighter(kind=FOX, state=UP, frame=2.0)
        first = self.m.draw()
        self.assertEqual([self.m.draw() for _ in range(60)], [first] * 60)

    def test_nothing_for_other_states_or_fighters_it_cant_show(self):
        m = self.m
        for kind, state in ((FOX, WAIT), (FOX, 57), (FOX, 65), (MARTH, 341), (NESS, FORWARD), (GAW, FORWARD), (GAW, 345)):
            m.fighter(kind=kind, state=state, frame=5.0)
            self.assertEqual(m.draw(), [], (kind, state))
        for how in (0, PRESENT | DEAD, PRESENT | ASLEEP, PRESENT | INVISIBLE):
            m.fighter(kind=FOX, state=UP, frame=5.0, how=how)
            self.assertEqual(m.draw(), [])
        for frame in (-1.0, float("nan")):
            m.fighter(kind=FOX, state=UP, frame=frame)
            self.assertEqual(m.draw(), [])

    def test_each_setting_draws_its_own(self):
        m = self.m
        self.assertEqual(m.info(punish.SMASH_FLAG), FLAG)
        frames, windows = row(UP, FOX)
        smash = model.expected_move(*AT, frames, windows, 9)
        charge = punish.expected_fuse(*AT, 9)
        for recoveries in (0, 1):
            for smashes in (0, 1):
                m.settings(recoveries, smashes)
                m.fighter(kind=FOX, state=UP, frame=9.0)
                batches = m.draw()
                self.assertEqual(len(batches), smashes)
                if smashes:
                    self.assertBatch(batches[0], smash)
                m.fighter(kind=FOX, state=punish.HOLD, frame=9.0)
                batches = m.draw()
                self.assertEqual(len(batches), recoveries)
                if recoveries:
                    self.assertBatch(batches[0], charge)
        m.fighter(kind=FOX, state=UP, frame=9.0)
        for render_pass in (1, 2):
            self.assertEqual(m.draw(render_pass), [])
        m.camera_flag(1)
        self.assertEqual(m.draw(), [])

    def test_the_invincibility_fuse_is_recovery_punish_timings_and_lines_up(self):
        m = self.m
        frames, windows = row(DOWN, MARTH)
        m.fighter(kind=MARTH, state=DOWN, frame=3.0)
        m.timers(ledge=20)
        self.assertEqual(len(m.draw()), 1)  # By itself, only the smash's.
        m.settings(1, 1)
        batches = m.draw()
        self.assertEqual(len(batches), 2)
        self.assertBatch(batches[0], model.expected_move(*AT, frames, windows, 3))
        self.assertBatch(batches[1], punish.expected_invincibility(*AT, 20, 30, 3, frames=frames))

    def test_nana_has_her_own(self):
        m, other = self.m, (30.0, 20.0, 0.0)
        frames, windows = row(DOWN, POPO)
        m.fighter(kind=POPO, state=DOWN, frame=10.0)
        m.fighter(ms=1, kind=NANA, state=DOWN, frame=4.0, at=other)
        popo, nana = m.draw()
        self.assertBatch(popo, model.expected_move(*AT, frames, windows, 10))
        self.assertBatch(nana, model.expected_move(*other, frames, windows, 4))


class TableTest(unittest.TestCase):
    def test_every_character_has_all_three(self):
        self.assertEqual(len(ROWS), disc.header_table().count("FTKIND_"))
        self.assertEqual(len({(state, kind) for state, kind, *_ in ROWS}), len(ROWS))
        for kind in range(27):
            own = disc.OWN.get(kind, {})
            want = [s for common in (FORWARD, UP, DOWN) for s in own.get(common, [common])]
            want += [disc.SECOND[kind]] if kind in disc.SECOND else []
            self.assertEqual([state for state, k, *_ in ROWS if k == kind], want)
        for state, kind, frames, windows in ROWS:
            self.assertTrue(1 <= len(windows) <= HIT_WINDOWS)
            at = 0
            for start, end, _ in windows:
                self.assertTrue(at < start < end <= frames)
                at = end

    def test_some_everyone_knows(self):
        for state, kind, hits, acts in ((UP, FOX, [(7, 18)], 42), (FORWARD, MARTH, [(10, 14)], 48), (346, GAW, [(13, 34)], 42),
                                        (DOWN, model.KINDS["FTKIND_MEWTWO"], [(20, 22)], 38)):
            self.assertEqual(row(state, kind), (acts, [(a, b, model.HIT) for a, b in hits]))

    @unittest.skipUnless(ISO.exists(), "melee.iso is not at the repo root")
    def test_the_table_is_the_discs(self):
        with open(ISO, "rb") as iso:
            rows = disc.moves(iso)
            word = disc.r.read_dol(iso)
        self.assertEqual(disc.header_table(), disc.table(rows))
        doc = (ROOT / "docs/SMASH-ATTACK-TIMING.md").read_text(encoding="utf-8")
        self.assertIn(disc.markdown(rows), doc)
        # Charging: SmashAttack_InterruptThink stops the animation (li r0,2; stw r0,0(r30)... bl 8006F190).
        self.assertEqual([word(a) for a in (0x800DF114, 0x800DF118, 0x800DF140)], [0x38000002, 0x901E0000, 0x4BF90051])


if __name__ == "__main__":
    unittest.main()
