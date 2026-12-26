"""Which moves edge cancel (scripts/edge_cancel_moves.py), checked against the game's own landing, slide and edge.

python tests/test_edge_cancel_moves.py -v
Checks that notes/edge-cancels/edge-cancels.json is what the script measures now, then lands every character's five
aerials on Battlefield's side platform with the game's code (scripts/edge_cancel_landings.py), from just inside each
reach and just outside it, and tries every way of facing and holding the stick at the edge. It needs melee.iso at the
repo root, build/Start.dol, and unicorn in build/test-deps.
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts')]
import edge_cancel_landings as native  # noqa: E402
import edge_cancel_moves as moves  # noqa: E402
import recovery_sim as game  # noqa: E402
import recovery_windows as r  # noqa: E402

STAGE, FLOOR = native.PLATFORM
SHORT_NAMES = dict(zip(moves.AERIALS.values(), native.AERIALS))
FIGHTERS = {prefix: name for name, prefix in game.CPUS.items()}
AWAY, TOWARD = -1, 1  # Facing, from the edge.
NEAR = .03  # The table's reaches are rounded to .01.
MEASURED = []


def measured():
    if not MEASURED:
        MEASURED.append(moves.table())
    return MEASURED[0]


def land_all(job):
    """One character's aerials: [(what, wrong)] for each landing that doesn't go as the table says."""
    kind, rows = job
    lander, wrong, count = native.Lander(FIGHTERS[r.CAST[kind][0]], STAGE), [], 0
    for row in rows:
        for l_cancel, lag, reach in zip((True, False), (row.l_cancel, row.lag), row.drift_reach):
            for short, saves in ((min(.05, reach / 2), True), (reach - NEAR, True), (reach + NEAR, False)):
                got = lander.land(SHORT_NAMES[row.move], FLOOR, short, row.drift, AWAY, 0, l_cancel)
                count += 1
                saved = got and lag - 1 - got.frame if got and got.end == native.END_FALL else 0
                if not got or got.lag != lag or (saved > 0) != saves:
                    wrong.append((row.character, row.move, l_cancel, lag, short, got))
    return count, wrong


def edge_rule(kind):
    """How a landing right by the edge ends, for each way to face and hold the stick: {(facing, stick, nudged): end}."""
    lander = native.Lander(FIGHTERS[r.CAST[kind][0]], STAGE)
    return {(facing, stick, nudged): lander.land('nair', FLOOR, .3, .7, facing, stick, nudge=-.3 * facing if nudged else 0.).end
            for facing in (TOWARD, AWAY) for stick in (-1, 0, .7, 1) for nudged in (False, True)}


class EdgeCancelMovesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = measured()

    def find(self, character, start):
        found = [row for row in self.rows if row.character == character and row.move.startswith(start)]
        self.assertTrue(found, (character, start))
        return found

    def test_the_data_file_is_what_the_script_measures(self):
        path = ROOT / 'build/edge-cancels-test.json'
        moves.data_file(self.rows, path)
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')),
                         json.loads((moves.OUT / 'edge-cancels.json').read_text(encoding='utf-8')),
                         'run python scripts/edge_cancel_moves.py --write')

    def test_every_row_has_its_own_name(self):
        names = [(row.character, row.move) for row in self.rows]
        self.assertEqual(sorted(set(names)), sorted(names))
        self.assertEqual(27, len({row.character for row in self.rows}))  # 26, and everyone.

    def test_every_aerial_edge_cancels(self):
        aerials = [row for row in self.rows if row.move in moves.AERIALS.values()]
        self.assertEqual(26 * 5, len(aerials))
        self.assertEqual({(moves.YES, moves.EITHER)}, {(row.cancels, row.edge) for row in aerials})

    def test_the_moves_people_ask_about(self):
        for character, move, cancels in (
                ('Everyone', 'Jabs', moves.NO), ('Everyone', 'Dash attack', moves.NO), ('Everyone', 'Grabs', moves.NO),
                ('Everyone', 'Tech in place', moves.YES), ('Everyone', 'Shield', moves.YES), ('Fox', 'Blaster', moves.YES),
                ('Fox', 'Shine', moves.CARRIES), ('Fox', 'Taunt', moves.YES), ('Bowser', 'Bowser Bomb', moves.YES),
                ('Kirby', 'Dash attack', moves.CARRIES), ('Marth', 'Dancing Blade', moves.NO), ('Yoshi', 'Yoshi Bomb', moves.YES)):
            with self.subTest(character=character, move=move):
                self.assertEqual({cancels}, {row.cancels for row in self.find(character, move)})
        self.assertEqual([moves.NO], [row.cancels for row in self.find('Fox', 'Fox Illusion (side-B), on the ground (end)')])
        self.assertEqual([20], [row.lag for row in self.find('Fox', 'Fox Illusion (side-B), landing from the air (end)')])

    def test_the_whole_casts_aerials_land_as_far_away_as_it_says(self):
        jobs = {}
        for row in self.rows:
            if row.move in SHORT_NAMES:
                jobs.setdefault(row.kind, []).append(row)
        with ProcessPoolExecutor(min(9, os.cpu_count() or 1)) as pool:
            results = list(pool.map(land_all, jobs.items()))
        self.assertEqual(26 * 5 * 2 * 3, sum(count for count, _ in results))
        self.assertEqual([], [one for _, wrong in results for one in wrong])

    def test_facing_and_the_stick_decide_it_for_everyone(self):
        kinds = sorted({row.kind for row in self.rows if row.kind is not None})
        with ProcessPoolExecutor(min(9, os.cpu_count() or 1)) as pool:
            for kind, ends in zip(kinds, pool.map(edge_rule, kinds)):
                for (facing, stick, nudged), end in ends.items():
                    with self.subTest(character=r.CAST[kind][1], facing=facing, stick=stick, nudged=nudged):
                        # Someone's body pushing you against the way you face keeps you on.
                        self.assertEqual(native.END_STAND if nudged else native.END_FALL if facing == AWAY or stick == 1
                                         else native.END_TEETER, end)


if __name__ == '__main__':
    unittest.main()
