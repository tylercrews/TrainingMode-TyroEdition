"""Execute the production ledge option fuses in a PowerPC emulator.

python tests/test_ledge_timing.py -v
Uses tests/recovery_punish_probe.c, since they're part of Recovery Punish Timing. Every frame of every
option in src/ledge_timing.h's table must draw tests/recovery_model.py's fuse, and the table must be what
scripts/ledge_timing.py reads from melee.iso. The tint is Cue_Draw's (LedgeTimingTintTests in
tests/test_settings.py). The Recovery Punish Timing and Timing Fuses Only Gecko tests use its OPTIONS and
drawn() too. Needs Unicorn in build/test-deps and build/Start.dol.
"""
import re
import sys
import unittest

import recovery_model as model
import test_recovery_punish as punish
from test_recovery_punish import ASLEEP, AT, DEAD, INVISIBLE, PRESENT, ROOT, WAIT
sys.path.insert(0, str(ROOT / "scripts"))
import fighter_move_data as data
import ledge_timing as disc

ELF = ROOT / "build/ledge-timing-test.elf"
ISO = ROOT / "melee.iso"
FOX, BOWSER, POPO, NANA = (model.KINDS["FTKIND_" + k] for k in ("FOX", "BOWSER", "POPO", "NANA"))


def parse():
    """{(kind, option): (frames, open, windows)}, a hit winning over being invulnerable."""
    rows = {}
    for kind, cells in re.findall(r"^    \[(FTKIND_\w+)\] = \{(.*)\},$", disc.header_table(), re.M):
        for option, cell in enumerate(re.findall(r"\{([\d, ]+)\}", cells)):
            frames, opens, hit, end = (*map(int, cell.split(", ")), 0, 0)[:4]
            safe_from = min(opens, hit) if end else opens
            rows[model.KINDS[kind], option] = frames, opens, (
                [(0, safe_from, model.INVULNERABLE)] + ([(hit, end, model.HIT)] if end else []))
    return rows


OPTIONS = parse()
CASES = sorted(OPTIONS)


def drawn(kind, option):
    """(state, its animation frame, the option's frame) for each frame the game draws. Each state runs its
    first frame as it starts, so none draws a 0, and a jump's rise goes on from getting off the ledge."""
    frames, opens, _ = OPTIONS[kind, option]
    if option < 6:
        return [(254 + option, n, n) for n in range(1, frames)]
    first = 260 + (option - 6) * 2
    return [(first, n, n) for n in range(1, opens)] + [(first + 1, n, opens - 1 + n) for n in range(1, frames - opens + 1)]


class LedgeTimingTest(unittest.TestCase):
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

    def test_every_frame_of_every_option(self):
        m = self.m
        for kind, option in CASES:
            frames, _, windows = OPTIONS[kind, option]
            cases = drawn(kind, option)
            self.assertEqual([at for *_, at in cases], list(range(1, frames)))  # No gap or repeat in a jump.
            for state, frame, at in cases:
                m.fighter(kind=kind, state=state, frame=float(frame))
                batch, = m.draw()
                self.assertBatch(batch, model.expected_move(*AT, frames, windows, at))
            m.fighter(kind=kind, state=state, frame=float(frame + 1))  # They can act: nothing to punish.
            self.assertEqual(m.draw(), [], (kind, option))

    def test_only_with_recovery_punish_timing_on(self):
        m = self.m
        m.fighter(kind=FOX, state=257, frame=30.0)
        for recoveries, smashes in ((0, 0), (0, 1), (1, 0), (1, 1)):
            m.fn("TestOn", recoveries)
            m.fn("TestSmashOn", smashes)
            self.assertEqual(len(m.draw()), recoveries)

    def test_nothing_for_other_states_or_fighters_it_cant_show(self):
        m = self.m
        for state in (WAIT, 252, 253, 264):  # CliffCatch, CliffWait, and the state after the jumps.
            m.fighter(kind=FOX, state=state, frame=5.0)
            self.assertEqual(m.draw(), [], state)
        for kind in (27, 32, 255):  # Master Hand, Sandbag, and past the table.
            m.fighter(kind=kind, state=254, frame=5.0)
            self.assertEqual(m.draw(), [], kind)
        for how in (0, PRESENT | DEAD, PRESENT | ASLEEP, PRESENT | INVISIBLE):
            m.fighter(kind=FOX, state=254, frame=5.0, how=how)
            self.assertEqual(m.draw(), [])
        for frame in (-1.0, float("nan")):
            m.fighter(kind=FOX, state=254, frame=frame)
            self.assertEqual(m.draw(), [])

    def test_what_the_ledges_invincibility_has_left_lines_up_with_a_jump(self):
        m = self.m
        frames, _, windows = OPTIONS[FOX, 7]
        for state, frame, at in drawn(FOX, 7)[:24]:
            m.fighter(kind=FOX, state=state, frame=float(frame))
            m.timers(ledge=25 - at)
            jump, left = m.draw()
            self.assertBatch(jump, model.expected_move(*AT, frames, windows, at))
            self.assertBatch(left, punish.expected_invincibility(*AT, 25 - at, 30, at, frames=frames))

    def test_nana_has_her_own(self):
        m, other = self.m, (30.0, 20.0, 0.0)
        m.fighter(kind=POPO, state=255, frame=10.0)
        m.fighter(ms=1, kind=NANA, state=257, frame=4.0, at=other)
        popo, nana = m.draw()
        self.assertBatch(popo, model.expected_move(*AT, *OPTIONS[POPO, 1][::2], 10))
        self.assertBatch(nana, model.expected_move(*other, *OPTIONS[NANA, 3][::2], 4))


class TableTest(unittest.TestCase):
    def test_every_character_has_all_eight(self):
        self.assertEqual(CASES, [(kind, option) for kind in range(27) for option in range(8)])
        for (kind, option), (frames, opens, windows) in OPTIONS.items():
            self.assertTrue(0 < opens < frames <= 120, (kind, option))
            self.assertEqual(len(windows), 2 if option in (2, 3) else 1)
            for start, end, _ in windows:
                self.assertTrue(0 <= start < end <= frames)

    def test_some_everyone_knows(self):
        hit, inv = model.HIT, model.INVULNERABLE
        self.assertEqual([OPTIONS[FOX, option] for option in (1, 3, 5, 7)],
                         [(35, 31, [(0, 31, inv)]), (55, 22, [(0, 22, inv), (25, 35, hit)]),
                          (50, 35, [(0, 35, inv)]), (52, 15, [(0, 15, inv)])])
        self.assertEqual(OPTIONS[BOWSER, 3], (55, 35, [(0, 7, inv), (7, 35, hit)]))  # Both at once: it hits.

    @unittest.skipUnless(ISO.exists(), "melee.iso is not at the repo root")
    def test_the_table_is_the_discs(self):
        with open(ISO, "rb") as iso:
            rows = disc.moves(iso)
            word = disc.r.read_dol(iso)
            raw, roots = data.archive(data.read_file(iso, "PlCo.dat"))
        self.assertEqual(disc.header_table(), disc.table(rows))
        self.assertIn(disc.markdown(rows), (ROOT / "docs/RECOVERY-PUNISH-TIMING.md").read_text(encoding="utf-8"))
        common = data.u32(raw, roots["ftLoadCommonData"])
        self.assertEqual(data.u32(raw, common + disc.SLOW_PERCENT), 100)
        # Nothing cancels one: their IASA callbacks (CliffClimb, Attack, Escape, Jump1, Jump2) are a bare blr.
        for iasa in (0x8009ACA4, 0x8009AF90, 0x8009B12C, 0x8009B2B4, 0x8009B460):
            self.assertEqual(word(iasa), 0x4E800020)
        # Each runs its first frame as it starts: its enter function calls ftAnim_8006EBA4.
        for enter in (0x8009AB9C, 0x8009AEA4, 0x8009B040, 0x8009B1B8, 0x8009B2F8):
            calls = {(a + ((word(a) & 0x3FFFFFC) ^ 0x2000000) - 0x2000000) & 0xFFFFFFFF
                     for a in range(enter, enter + 0x98, 4) if word(a) >> 26 == 18 and word(a) & 1}
            self.assertIn(0x8006EBA4, calls, hex(enter))


if __name__ == "__main__":
    unittest.main()
