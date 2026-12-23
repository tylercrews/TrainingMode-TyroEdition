"""Ledgechase's ledge hops, flown by the game's own code (tests/ledgechase_sim.py): that each attack comes out,
where it hits, and that the CPU makes it onto the stage. None of this is Dolphin."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import os
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'scripts')]
import ledge_aerials
import ledgechase_sim as sim
import recovery_sim as base

BATCH = ('Jigglypuff', 'Fox', 'Falco', 'Marth')
AERIALS = sim.AIR[1:6]
HEIGHTS = {'Both Low': (8, 8), 'First Mid': (17, 8), 'First High': (26, 8)}  # LedgeLaser_Heights
HOP_ADJUST = 2  # SETUP_ADJUST
LCANCEL = 0x67F, 7  # Frames since the last trigger press, and how many still L-cancel.
SEEDS = (1, 2, 3)


def aerials(job):
    """Every aerial's climbs from one ledge: (name, stage, side, move, seed, Hop, frames since the trigger)."""
    name, stage, side, seeds = job
    cpu, out = sim.climber(name, stage, side), []
    for move in AERIALS:
        for seed in seeds:
            hop = cpu.climb(sim.HOP, move, seed=seed)
            out.append((name, stage, side, move, seed, hop, cpu.get(LCANCEL[0], '>B')))
    return out


def lasers(job):
    name, stage, side = job
    cpu = sim.climber(name, stage, side)
    return [(name, stage, side, label, cpu.climb(sim.HOP, 'Neutral B', ((sim.LASER_ROW, row),)))
            for row, label in enumerate(sim.LASERS) if row]


class LedgeHopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sim.build()
        cls.pool = ProcessPoolExecutor(max(2, min(12, (os.cpu_count() or 4) // 2)))
        cls.addClassCleanup(cls.pool.shutdown)

    def test_the_aerials_frames_match_the_iso(self):
        with open(ROOT / 'melee.iso', 'rb') as iso:
            rows = ledge_aerials.rows(iso)
        header = (ROOT / 'src/ledge_hop.h').read_text(encoding='utf-8')
        self.assertEqual(len(rows), 27)
        self.assertIn('[5] = {\n' + '\n'.join(rows) + '\n};', header)

    def test_the_first_four_hit_over_the_stage_l_cancel_and_land_from_both_ledges_of_every_stage(self):
        climbs = {}
        for found in self.pool.map(aerials, [(n, t, s, SEEDS) for n in BATCH for t in base.STAGES for s in (1, -1)]):
            for name, stage, side, move, seed, hop, trigger in found:
                climbs[name, stage, move, seed, side] = hop
                with self.subTest(name=name, stage=stage, side=side, move=move, seed=seed):
                    self.assertEqual(hop.result, 'stage')
                    self.assertTrue([f for f in hop.hits if f.inside > 0 and f.h > -6])
                    self.assertLess(trigger, LCANCEL[1])
                    self.assertLess(hop.last.n, 40)
        self.assertEqual(len(climbs), len(BATCH) * len(base.STAGES) * len(AERIALS) * len(SEEDS) * 2)
        for (name, stage, move, seed, side), hop in climbs.items():
            if side == 1:  # The same hop from the other one.
                other = climbs[name, stage, move, seed, -1]
                self.assertEqual(hop.attacked, other.attacked, (name, stage, move, seed))

    def test_both_lasers_come_out_at_their_heights_from_both_ledges_of_every_stage(self):
        for found in self.pool.map(lasers, [(n, t, s) for n in ('Fox', 'Falco') for t in base.STAGES for s in (1, -1)]):
            for name, stage, side, label, hop in found:
                with self.subTest(name=name, stage=stage, side=side, height=label):
                    self.assertEqual((hop.result, len(hop.shots)), ('stage', 2))
                    for (_, _, height), want in zip(hop.shots, HEIGHTS[label]):
                        self.assertLess(abs(height - want), 2)
                    self.assertLess(hop.last.n, 42)

    def test_random_picks_every_height_and_the_adjustment_moves_them(self):
        cpu = sim.climber('Falco')
        picked = {round(cpu.climb(sim.HOP, 'Neutral B', seed=seed).shots[0][2]) for seed in range(1, 16)}
        self.assertEqual(len(picked), len(HEIGHTS))
        first = [cpu.climb(sim.HOP, 'Neutral B', ((sim.LASER_ROW, 2), (HOP_ADJUST, by))).shots[0][2] for by in (-6, 0, 6)]
        self.assertGreater(first[0], first[1] + 3)
        self.assertLess(first[2], first[1] - 3)

    def test_everyone_whose_jump_gets_over_the_ledge_hits_and_lands(self):
        # Ganondorf's peaks under it, so he lands without one. Yoshi's and Mewtwo's lowered jumps don't always
        # make it: notes/LEDGECHASE-TODO.md.
        names = [n for n in base.CPUS if n not in BATCH + ('Ganondorf', 'Yoshi', 'Mewtwo')]
        for found in self.pool.map(aerials, [(n, 'Final Destination', 1, (1,)) for n in names]):
            for name, _, _, move, _, hop, _ in found:
                with self.subTest(name=name, move=move):
                    self.assertEqual(hop.result, 'stage')
                    self.assertTrue([f for f in hop.hits if f.inside > 0 and f.h > -6])
        for *_, move, _, hop, _ in aerials(('Ganondorf', 'Final Destination', 1, (1,))):
            self.assertEqual((hop.result, hop.attacked), ('stage', None), move)


if __name__ == '__main__':
    unittest.main()
