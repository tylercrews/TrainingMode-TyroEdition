"""Ledgechase's ledge hops, flown by the game's own code (tests/ledgechase_sim.py): that each attack comes out,
where it hits, and that the CPU makes it onto the stage. None of this is Dolphin."""
from collections import Counter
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

AIR_DODGE = 236
PLATFORM_OPTION = 9  # LC_PLATFORM
RETREAT = 2  # ROUTE_PUFF_RETREAT_FAIR
RISERS = ('Yoshi', 'Ness', 'Peach', 'Mewtwo')  # Their double jumps are animations that speed up.
NUDGES = (0, 0), (0, .4), (0, -.4), (.4, 0), (-.4, 0)  # Hanging a bit off from where the simulator has it.
# Which of LedgeRoutes are whose.
ROUTES = {'Jigglypuff': (0, 1, 2, 3), 'Fox': (4, 6), 'Falco': (5, 6), 'Marth': (7, 8)}
# Everyone else's stall, in order.
ROUTES |= {name: (9 + i,) for i, name in enumerate((
    'Sheik', 'Peach', 'Pikachu', 'Samus', 'Yoshi', 'Dr. Mario', 'Ganondorf', 'Mario', 'Young Link', 'Donkey Kong', 'Link', 'Roy',
    'Mewtwo', 'Zelda', 'Pichu', 'Kirby', 'Bowser'))}
BATCH = ('Jigglypuff', 'Fox', 'Falco', 'Marth')
OWN = BATCH + tuple(name for name in base.CPUS if name not in BATCH)  # Who has Ledge Options.
AERIALS = sim.AIR[1:6]
HEIGHTS = {'Both Low': (8, 8), 'First Mid': (17, 8), 'First High': (26, 8)}  # LedgeLaser_Heights
HOP_ADJUST = 2  # SETUP_ADJUST
DISTANCE_ROW, DISTANCES = 5, {0: 4, 1: 12, 4: 80}  # OPT_DISTANCE, and LC_Distance's At Ledge, Close and Safe.
BAIR, MULTIJUMPS, SINGS = 67, range(341, 346), {366, 368}  # Sing facing either way.
BAIR_REACH = 12.7 + 3.9  # Behind her, from its hitboxes (scripts/techchase_distances.py), at its longest.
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


def refreshes(job):
    """Jigglypuff's back airs from one ledge, with you at `distance`: (where, Hop, the states it went through)."""
    stage, side, distance = job
    cpu, out = sim.climber('Jigglypuff', stage, side), []
    first = 1 + 8 * list(DISTANCES).index(distance)  # Different plans at each one.
    for seed in range(first, first + 8):
        hop = cpu.climb(sim.HOP, 'Back Air', rows=((DISTANCE_ROW, distance),), seed=seed)
        out.append(((stage, side, distance, seed), hop, [f.state for f in hop.frames]))
    return out


STATES = {'Neutral Air': 65, 'Forward Air': 66, 'Back Air': BAIR, 'Up Air': 68, 'Down Air': 69}


# The rows that end back on the ledge, the ones that don't hit, and the frames a row should be over by: what it takes
# to be the option it says it is.
BACK = {'Back Air Refresh', 'Empty Refresh', 'Forward Air Refresh', 'Retreating Forward Air', 'Up-B Stall', 'Side-B Stall', 'Down-B Stall'}
HARMLESS = {'Empty Refresh', 'Side-B Onto Stage'}
ENDS = {'Empty Refresh': (37, 42), 'Forward Air Refresh': (40, 55), 'Retreating Forward Air': (44, 56),
        'Delayed Forward Air': (55, 70), 'Delayed Down Air': (55, 70),
        'Up-B Stall': (29, 80), 'Side-B Stall': (29, 80), 'Down-B Stall': (29, 40)}
# Whose stall has no hitbox, or one the simulator can't see: his charge has no fire, or it's a teleport.
QUIET = {'Yoshi', 'Falco', 'Sheik', 'Ganondorf', 'Mewtwo', 'Zelda', 'Pichu'}


# Who can get up to the side platform with each of their rows (Fox only just misses Dream Land's, and nobody but
# Jigglypuff makes Pokemon Stadium's). Fountain's move.
PLATFORM_ROWS = {'Side Platform Aerial': (sim.LANDING, 65), 'Side Platform Drop Aerial': (sim.PASS, None),
                 'Side Platform Drop Laser': (sim.PASS, None)}
FOUNTAIN_HEIGHTS = 16, 22, 28
REACHES = {('Fox', row): {'Battlefield', "Yoshi's Story", 'Fountain of Dreams'} for row in PLATFORM_ROWS}
REACHES |= {('Falco', row): stages | ({'Dream Land'} if 'Drop' in row else set()) for (_, row), stages in REACHES.items()}
REACHES['Jigglypuff', 'Side Platform Drop Aerial'] = set(sim.PLATFORMS)


def platforms(job):
    """Each platform row's climbs from one ledge: [(row, Fountain's height, whether it picked it, Hop)]."""
    name, stage, side = job
    cpu, out = sim.climber(name, stage, side), []
    for i, label, _ in cpu.own_rows():
        if label in PLATFORM_ROWS:
            for n, nudge in enumerate(NUDGES if side == 1 else NUDGES[:2]):
                height = FOUNTAIN_HEIGHTS[n % 3] if 'Fountain' in stage else None
                hop = cpu.climb(only=i, seed=1 + n, frames=130, nudge=nudge, platform=height)
                out.append((label, height, cpu.ask('SimOption') == PLATFORM_OPTION, hop))
    return name, stage, side, out


def own_rows(job):
    name, stage, side = job
    cpu = sim.climber(name, stage, side)
    first = 1 + 4 * list(base.STAGES).index(stage) + 2 * (side < 0)  # Different frames on each.
    return name, [(label, cpu.climb(only=i, seed=seed)) for i, label, _ in cpu.own_rows()
                  if label not in PLATFORM_ROWS for seed in range(first, first + 4)]


def routes(job):
    """Every frame each of a character's routes can pick: [(what it was, whether it ends on the stage, Hop)]."""
    name, stage, side = job
    cpu, out = sim.climber(name, stage, side), []
    for route in ROUTES[name]:
        jumps, presses, onto, _ = (cpu.ask('SimRoute', route, field) for field in range(4))
        for jump in range(jumps):
            for press in range(presses):
                for nudge in NUDGES if stage == 'Final Destination' and side == 1 else NUDGES[:1]:
                    hop = cpu.climb(after=('SimRouteFrames', route, jump, press), seed=1 + jump * presses + press, nudge=nudge)
                    out.append(((name, stage, side, route, jump, press, nudge), bool(onto), hop))
    return out


def dashes(job):
    """Every ledgedash in LedgeDashes for a character: [(what it was, its dodge frame, Hop)]."""
    name, stage, side = job
    cpu, out = sim.climber(name, stage, side), []
    for index in range(6):
        jump, dodge, _ = (cpu.ask('SimDash', cpu.kind, index, field) for field in range(3))
        if jump:
            out.append(((name, stage, side, index), dodge, cpu.climb(sim.DASH, frames=60, after=('SimDashPick', index))))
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
        header = (ROOT / 'src/aerial_frames.h').read_text(encoding='utf-8')
        self.assertEqual(len(rows), 27)
        self.assertIn('[5] = {\n' + '\n'.join(rows) + '\n};', header)

    def test_the_first_four_hit_over_the_stage_l_cancel_and_land_from_both_ledges_of_every_stage(self):
        climbs = {}
        for found in self.pool.map(aerials, [(n, t, s, SEEDS) for n in BATCH for t in base.STAGES for s in (1, -1)]):
            for name, stage, side, move, seed, hop, trigger in found:
                climbs[name, stage, move, seed, side] = hop
                if (name, move) == ('Jigglypuff', 'Back Air'):
                    continue  # She goes back to the ledge, below.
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

    def test_jigglypuffs_back_air_hits_toward_the_stage_and_she_takes_the_ledge_back(self):
        ways, jumps = {}, set()
        for found in self.pool.map(refreshes, [(t, s, d) for t in base.STAGES for s in (1, -1) for d in DISTANCES]):
            for (stage, side, distance, seed), hop, states in found:
                with self.subTest(stage=stage, side=side, distance=DISTANCES[distance], seed=seed):
                    self.assertEqual(hop.result, 'ledge')
                    # Her back is to the stage: she's outside the ledge, and the hit is over it.
                    self.assertIn(BAIR, states)
                    self.assertNotIn(66, states)
                    self.assertTrue(all(f.inside < 0 and f.h > 3 for f in hop.hits))
                    reach = hop.hits[-1].inside + BAIR_REACH
                    self.assertGreater(reach, DISTANCES[distance] if distance < 4 else 10)
                    self.assertTrue(15 <= hop.hits[0].n <= 26, hop.hits[0].n)
                    after = states[states.index(BAIR):]
                    way = any(x in MULTIJUMPS for x in after), bool(SINGS & set(after))
                    ways.setdefault(way, []).append(hop.last.n)
                    jumps.add(hop.jumped)
        self.assertEqual(set(ways), {(False, True), (True, False), (True, True)})  # Sing, a jump, and both.
        self.assertLess(max(ways[False, True]), 56)
        self.assertLess(max(n for found in ways.values() for n in found), 105)
        self.assertEqual(jumps, {2, 3, 4})
        # Sing is half of them, and every mix of the rest comes up as often.
        cpu = sim.climber('Jigglypuff')
        plans = Counter(tuple(cpu.ask('SimRefresh', roll, field) for field in range(4)) for roll in range(cpu.ask('SimRefresh', 0, 4)))
        backs = Counter()
        for (_, _, back, _), times in plans.items():
            backs[back] += times
        self.assertEqual([backs[i] * 4 // sum(backs.values()) for i in range(3)], [2, 1, 1])
        self.assertEqual({times for (_, _, back, _), times in plans.items()}, {1, 2})

    def test_each_ledge_options_row_does_what_it_says(self):
        count = {}
        for name, climbs in self.pool.map(own_rows, [(n, t, s) for n in OWN for t in base.STAGES for s in (1, -1)]):
            count[name] = len({label for label, _ in climbs})
            for label, hop in climbs:
                with self.subTest(name=name, row=label):
                    self.assertEqual(hop.result, 'ledge' if label in BACK else 'stage')
                    if 'Laser' in label:
                        self.assertEqual(len(hop.shots), 2)
                        continue
                    if 'Ledgedash' in label:
                        self.assertIn(AIR_DODGE, [f.state for f in hop.frames])
                        continue
                    if label == 'Ledge Hop Aerials':
                        if name != 'Mr. Game & Watch':  # Most of his are moves of his own.
                            self.assertEqual(len({f.state for f in hop.frames} & set(STATES.values())), 1)
                        self.assertTrue([f for f in hop.hits if f.inside > 0 and f.h > -6])
                        continue
                    want = next((state for move, state in STATES.items() if move in label), None)
                    self.assertEqual({f.state for f in hop.frames} & set(STATES.values()), {want} - {None})
                    if 'Stall' not in label or name not in QUIET:
                        self.assertEqual(bool(hop.hits), label not in HARMLESS)
                    first, last = ENDS.get(label, (0, 200))
                    self.assertTrue(first <= hop.last.n <= last, hop.last.n)
        # And the platform ones, below.
        self.assertEqual(count, {name: 2 for name in OWN} | {'Jigglypuff': 11, 'Fox': 9, 'Falco': 9, 'Marth': 9})

    def test_the_side_platform_rows_only_go_where_they_land_on_it(self):
        found = 0
        for name, stage, side, climbs in self.pool.map(platforms, [(n, t, s) for n in ('Fox', 'Falco', 'Jigglypuff')
                                                                   for t in base.STAGES for s in (1, -1)]):
            for label, height, picked, hop in climbs:
                with self.subTest(name=name, stage=stage, side=side, row=label, height=height):
                    # Fox's legs hang too low in a neutral air for Fountain's at its highest.
                    high = (name, label, height) == ('Fox', 'Side Platform Aerial', 28)
                    self.assertEqual(picked, stage in REACHES[name, label] and not high)
                    if not picked:
                        continue
                    found += 1
                    states = [f.state for f in hop.frames]
                    self.assertIn(sim.LANDING, states)
                    through, move = PLATFORM_ROWS[label]
                    if through == sim.PASS:
                        self.assertEqual(hop.result, 'stage')
                        down = hop.frames[len(states) - 1 - states[::-1].index(sim.SQUAT):]
                        if 'Laser' in label:
                            self.assertEqual(len(hop.shots), 1)
                            self.assertTrue(5 < hop.shots[0][2] < 15, hop.shots[0])
                        else:
                            self.assertTrue([f for f in down if f.hitting and f.h < 11])
                    else:  # It hits on the way up, by the ledge, and stays up there.
                        self.assertNotIn(sim.PASS, states)
                        self.assertIn(move, states)
                        self.assertLess(hop.hits[0].n, 12)
        self.assertGreater(found, 100)

    def test_the_hang_heights_are_the_games(self):
        header = (ROOT / 'src/ledge_hop.h').read_text(encoding='utf-8')
        for name in base.CPUS:
            cpu = sim.climber(name)
            self.assertIn(f'    [{cpu.kind}] = {round(cpu.hang[0], 1)}f, // {name}\n', header)

    def test_a_double_jump_that_speeds_up_is_canceled_low_and_lands_with_the_aerial(self):
        low = {}
        for found in self.pool.map(aerials, [(n, t, s, (1, 2, 3)) for n in RISERS for t in base.STAGES for s in (1, -1)]):
            for *where, hop, trigger in found:
                with self.subTest(where=where):
                    if 65 <= hop.last.state <= 69:
                        self.assertLess(trigger, LCANCEL[1])
                    self.assertEqual(hop.result, 'stage')
                    self.assertTrue(hop.hits)
                    self.assertLess(hop.peak, 21)  # It was up to 26 for Yoshi and 37 for Mewtwo.
                    self.assertGreater(hop.last.inside, 2)
                    low.setdefault(where[0], []).append(hop.last.n)
        self.assertLessEqual(min(low['Yoshi']), 48)
        self.assertLessEqual(max(low['Ness']), 50)

    def test_every_route_ends_where_it_should_on_every_frame_it_can_pick(self):
        cpu = sim.climber('Fox')
        self.assertEqual(sorted({route for each in ROUTES.values() for route in each}),
                         [i for i in range(64) if cpu.ask('SimRoute', i, 0) > 0])
        for found in self.pool.map(routes, [(n, t, s) for n in ROUTES for t in base.STAGES for s in (1, -1)]):
            for where, onto, hop in found:
                with self.subTest(where=where):
                    self.assertEqual(hop.result, 'stage' if onto else 'ledge')

    def test_jigglypuffs_retreating_forward_air_goes_out_and_falls_back_to_the_ledge_with_one_jump(self):
        # In 56 of them from real replays, she's back on frame 47 to 62 and goes 6 to 34 out, 16 in the middle.
        out = []
        for found in self.pool.map(routes, [('Jigglypuff', t, s) for t in base.STAGES for s in (1, -1)]):
            for where, _, hop in found:
                if where[3] != RETREAT:
                    continue
                with self.subTest(where=where):
                    states = {f.state for f in hop.frames}
                    self.assertEqual(hop.result, 'ledge')
                    self.assertEqual(len(states & set(MULTIJUMPS)), 1)
                    self.assertGreater(min(f.h for f in hop.frames), -13)  # It used to fall to 45 under.
                    self.assertTrue(44 <= hop.last.n <= 56, hop.last.n)
                    self.assertGreater(hop.hits[0].inside, -5)  # It hits at the ledge, and then she backs off.
                    out.append(-min(f.inside for f in hop.frames))
        self.assertGreater(min(out), 8)
        self.assertLess(max(out), 34)
        self.assertTrue(13 < sorted(out)[len(out) // 2] < 19)

    def test_everyones_ledgedashes_land_right_after_the_air_dodge_on_every_stage(self):
        first = {}
        for found in self.pool.map(dashes, [(n, t, s) for n in base.CPUS for t in base.STAGES for s in (1, -1)]):
            for where, dodge, hop in found:
                with self.subTest(where=where):
                    self.assertEqual(hop.result, 'stage')
                    self.assertIn(AIR_DODGE, [f.state for f in hop.frames])
                    self.assertLessEqual(hop.last.n, dodge + 3)
                    self.assertGreater(hop.last.inside, 1)
                    first[where[0]] = min(first.get(where[0], 99), hop.last.n)
        self.assertEqual(set(first), set(base.CPUS))
        # Ten frames of landing, and the ledge's invincibility goes through 29.
        self.assertEqual((first['Fox'], first['Falco'], first['Marth'], first['Jigglypuff']), (6, 7, 17, 11))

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
        # Ganondorf's peaks under it, so he lands without one.
        names = [n for n in base.CPUS if n not in BATCH + RISERS + ('Ganondorf',)]
        for found in self.pool.map(aerials, [(n, 'Final Destination', 1, (1,)) for n in names]):
            for name, _, _, move, _, hop, _ in found:
                with self.subTest(name=name, move=move):
                    self.assertEqual(hop.result, 'stage')
                    self.assertTrue([f for f in hop.hits if f.inside > 0 and f.h > -6])
        for *_, move, _, hop, _ in aerials(('Ganondorf', 'Final Destination', 1, (1,))):
            self.assertEqual((hop.result, hop.attacked), ('stage', None), move)


if __name__ == '__main__':
    unittest.main()
