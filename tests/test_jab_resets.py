"""Jab resets (scripts/jab_resets.py) and Fox's Thunders combo (scripts/thunders_combo.py), with the game's own code.

python tests/test_jab_resets.py -v
Checks that a sample of notes/jab-resets/jab-resets.json is what the script measures now, which frames a push up works on,
that more percent never makes it harder, and when Fox can reset someone he shined. It needs melee.iso at the repo root,
build/Start.dol, and unicorn in build/test-deps.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts')]
import jab_resets as j  # noqa: E402
import thunders_combo as combo  # noqa: E402

SAMPLE = 'Fox', 'Falco', 'Falcon', 'Marth', 'Peach', 'Jigglypuff'
FULL = {'Falcon': 'Captain Falcon'}
VICTIMS = {}


def victim(name):
    return VICTIMS.setdefault(name, j.Downed(name))


def hit_of(attacker, part=''):
    return next(jab for jab in j.jabs() if (jab.attacker, jab.part) == (attacker, part))


def up_from(start, end=99):
    return lambda n: ((0, 127 * (start <= n < end)), (0, 0))


class Table(unittest.TestCase):
    def test_a_sample_is_what_it_measures_now(self):
        with open(j.OUT / 'jab-resets.json', encoding='utf-8') as file:
            rows = json.load(file)['rows']
        self.assertEqual(len(rows), 26 * len(j.jabs()))
        measured = j.tables(SAMPLE)
        jabs = {(jab.attacker, jab.part): jab for jab in j.jabs()}
        for name in SAMPLE:
            for row in (row for row in rows if row['you'] == FULL.get(name, name)):
                for how in j.WAYS:
                    both = [measured[name, state, jabs[row['cpu'], row['part']].hit, how] for state in (j.WAIT_D, j.WAIT_U)]
                    self.assertEqual(row[how], None if None in both else max(both), (name, row['cpu'], row['part'], how))

    def test_ganondorfs_does_too_much_to_reset(self):
        self.assertNotIn('Ganondorf', {jab.attacker for jab in j.jabs()})
        self.assertEqual(len({jab.attacker for jab in j.jabs()}), 25)
        self.assertIsNone(victim('Fox').reset_by(hit_of('Fox').hit._replace(damage=7), 40))

    def test_more_percent_never_makes_it_harder(self):
        for attacker, part in ('Fox', ''), ('Marth', 'weak'), ('Kirby', ''):
            for how in j.WAYS:
                got = [victim('Fox').gets_out(hit_of(attacker, part).hit, percent, how) for percent in range(0, 200, 12)]
                self.assertEqual(got, sorted(got), (attacker, how))


class Timing(unittest.TestCase):
    def test_a_push_works_on_every_frame_of_the_freeze_and_no_later(self):
        for attacker, part in ('Captain Falcon', ''), ('Fox', ''), ('Marth', 'tipper'):
            jab = hit_of(attacker, part)
            peaks = [victim('Fox').reset_by(jab.hit, 40, up_from(start)).peak for start in range(1, 9)]
            on_time, late = peaks[:jab.freeze - 1], peaks[jab.freeze - 1:]
            self.assertLess(max(on_time) - min(on_time), .01, attacker)
            self.assertLess(max(late) - min(late), .01, attacker)
            self.assertGreater(min(on_time), max(late) + 8, attacker)

    def test_holding_from_before_only_gets_the_asdi(self):
        nothing, hold, push = (victim('Fox').reset_by(hit_of('Fox').hit, 40, how).peak for how in (j.NOTHING, j.HOLD, j.PUSH))
        self.assertAlmostEqual(push - hold, 6, delta=.2)
        self.assertGreater(hold, nothing + 2)

    def test_letting_go_before_the_freeze_ends_loses_the_asdi(self):
        kept, dropped = (victim('Fox').reset_by(hit_of('Fox').hit, 40, up_from(1, end)).peak for end in (99, 3))
        self.assertGreater(kept, dropped + 2)

    def test_you_can_act_on_the_frame_the_table_says(self):
        for attacker, part, percent in ('Fox', '', 40), ('Marth', 'tipper', 40), ('Captain Falcon', '', 40):
            jab = hit_of(attacker, part)
            got = victim('Fox').reset_by(jab.hit, percent, j.PUSH)
            self.assertEqual((got.end, got.frame), (j.FALL, jab.freeze + j.BOUNCE_LENGTH), attacker)
        self.assertEqual(victim('Fox').reset_by(hit_of('Fox').hit, 20, j.PUSH).end, j.STAND_D)
        self.assertEqual(victim('Fox').reset_by(hit_of('Fox').hit, 20, j.PUSH, state=j.WAIT_U).end, j.STAND_U)

    def test_its_the_same_while_still_bouncing(self):
        for state in (j.BOUND_U, j.BOUND_D):
            for frame in (0, 12, 24):
                for percent, out in ((20, False), (40, True)):
                    self.assertEqual(victim('Fox').gets_out(hit_of('Fox').hit, percent, j.PUSH, state=state, frame=frame), out, (state, frame))


class Thunders(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ProcessPoolExecutor(2) as pool:
            cls.got = dict(zip(combo.KINDS, pool.map(combo.measure, combo.KINDS)))

    def test_foxs_frames(self):
        alone, _, _ = self.got['Fox']
        first = lambda state: next(n for n, (_, s) in alone.items() if s == state)  # noqa: E731
        self.assertEqual((first(combo.SQUAT), first(43), first(combo.WAIT)), (6, 9, 19))

    def test_the_jab_reaches_before_they_can_get_up(self):
        for name, (_, down, reach) in self.got.items():
            self.assertEqual(down[combo.NO_DI], 8, name)
            for first in range(20, 31):
                near, far = reach[first, combo.NO_DI]
                self.assertTrue(near == 3 and far >= 12, (name, first, near, far))
            self.assertIsNone(reach[33, combo.NO_DI], name)

    def test_sdi_away_means_he_has_to_start_closer(self):
        for name, (_, _, reach) in self.got.items():
            for first in range(22, 27):
                self.assertTrue(7 <= reach[first, combo.AWAY][1] <= 9.5, (name, first, reach[first, combo.AWAY]))


if __name__ == '__main__':
    unittest.main()
