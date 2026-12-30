"""The crowd and top KO notes' claims, against the game's own code (scripts/crowd_and_star_kos.py)."""
from pathlib import Path
import math
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import crowd_and_star_kos as c  # noqa: E402

GASPS, CHEERS = [0x13F, 0x13E, 0x13D], [0x146, 0x145, 0x144]
MORE_CHEERS = [0x142, 0x141, 0x140]
LENGTHS = {0x140: 263, 0x141: 152, c.NAME_SOUND: 97}
ISO = open(ROOT / 'melee.iso', 'rb')


class Crowd(unittest.TestCase):
    def setUp(self):
        self.game = c.Game(ISO, lengths=LENGTHS)

    def pair(self, percent=0., **kw):
        return self.game.add(percent, **kw), self.game.add()

    def test_one_hit(self):
        me, them = self.pair(150.)
        for knockback, sounds in ((99.9, []), (100., CHEERS[:1]), (129.9, CHEERS[:1]), (130., CHEERS[1:2]),
                                  (159.9, CHEERS[1:2]), (160., CHEERS[2:])):
            self.assertEqual(self.game.hit(me, them, knockback), sounds, knockback)
            self.game.wait(60)
        self.assertEqual(self.game.bonuses, [])

    def test_straight_up_counts_for_less(self):
        me, them = self.pair()
        for knockback, angle, sounds in ((124.9, 90, []), (125.1, 90, CHEERS[:1]), (162.6, 90, CHEERS[1:2]),
                                         (200.1, 90, CHEERS[2:]), (100., 74.9, CHEERS[:1]), (100., 75.1, []),
                                         (100., 114.9, []), (100., 115.1, CHEERS[:1])):
            self.assertEqual(self.game.hit(me, them, knockback, math.radians(angle)), sounds, (knockback, angle))
            self.game.wait(60)

    def test_two_hits(self):
        for gap, sounds in ((59, True), (60, False)):
            game = c.Game(ISO, lengths=LENGTHS)
            me, them = game.add(100.), game.add()
            self.assertEqual(game.hit(me, them, 160.), CHEERS[2:])
            game.wait(gap)
            # The chant starts with a cheer as loud as the harder of the two hits, but needs this hit's too.
            self.assertEqual(game.hit(me, them, 100.), [0x140] if sounds else CHEERS[:1])
            self.assertEqual(game.bonuses, [(c.CHANTED, me)] if sounds else [])

    def test_hitting_back(self):
        me, them = self.pair(100.)
        self.game.put(me, 0x18A4, 3.)
        self.assertEqual(self.game.hit(me, them, 130.), [0x141])
        self.assertEqual(self.game.bonuses, [(c.CHANTED, me)])

    def test_who_gets_a_chant(self):
        for percent, kind, knockback, chant in ((100., c.HUMAN, 130., 1), (99.9, c.HUMAN, 130., 0),
                                                (100., c.CPU, 130., 0), (100., c.HUMAN, 129.9, 0)):
            game = c.Game(ISO, lengths=LENGTHS)
            me, them = game.add(percent, kind), game.add()
            game.put(me, 0x18A4, 3.)
            self.assertEqual(game.hit(me, them, knockback), [MORE_CHEERS[1] if knockback >= 130 else MORE_CHEERS[0]])
            self.assertEqual(len(game.bonuses), chant, (percent, kind, knockback))

    def chant(self):
        me, them = self.pair(100.)
        self.game.put(me, 0x18A4, 3.)
        self.game.hit(me, them, 160.)
        return me, them

    def test_the_chant(self):
        me, them = self.chant()
        self.game.wait(263 + 8 * 97 + 5)
        self.assertEqual([number for _, number in self.game.played], [0x140, *[c.NAME_SOUND] * 8, 0x140])
        end = self.game.played[-1][0]
        # 20 seconds before the next, and never the same life twice in a row.
        self.game.put(them, 0x1830, 100.)
        self.game.put(them, 0x18A4, 3.)
        self.game.wait(end + 1199 - self.game.frame)
        self.game.hit(them, me, 160.)
        self.assertEqual(len(self.game.bonuses), 1)
        self.game.wait(1)
        self.game.put(me, 0x18A4, 3.)
        self.game.put(them, 0x18A4, 3.)
        self.game.hit(me, them, 160.)
        self.assertEqual(len(self.game.bonuses), 1)
        self.game.put(them, 0x18A4, 3.)
        self.game.hit(them, me, 160.)
        self.assertEqual(self.game.bonuses[1:], [(c.CHANTED, them)])

    def test_cutting_the_chant_short(self):
        me, them = self.chant()
        self.game.wait(263 + 97 + 10)  # The 2nd name: too soon to cut it.
        self.game.put(them, 0x18A4, 0.)
        self.game.hit(them, me, 160.)
        self.game.wait(97 + 10)  # The 3rd.
        names = lambda: [n for _, n in self.game.played].count(c.NAME_SOUND)  # noqa: E731
        self.assertEqual(names(), 3)
        self.game.wait(60)
        self.game.put(them, 0x18A4, 0.)
        self.game.hit(them, me, 130.)
        self.game.wait(1000)
        self.assertEqual(names(), 3)

    def test_gasps(self):
        me, them = self.pair()
        game, right = self.game, 68.4
        for x, knockback, sounds in ((right - 15.1, 160., []), (right - 14.9, 99.9, []), (right - 14.9, 100., GASPS[:1]),
                                     (right + 5, 130., GASPS[1:2]), (-right + 14.9, 160., GASPS[2:])):
            self.assertEqual(game.heard(c.LAND, 1, floats=(x, knockback)), sounds, (x, knockback))
        for y, sounds in ((.1, []), (-.1, GASPS[2:]), (-9.9, GASPS[2:]), (-10.1, GASPS[1:2]), (-30.1, GASPS[:1]),
                          (-79.9, GASPS[:1]), (-80.1, [])):
            self.assertEqual(game.heard(c.HELPLESS, 1, floats=(y,)), sounds, y)

    def test_three_fighters_low(self):
        for count, sounds in ((2, []), (3, GASPS[2:])):
            game = c.Game(ISO)
            for _ in range(count):
                game.add(y=-30.1)
            game.wait(5)
            self.assertEqual([number for _, number in game.played], sounds)


class Sounds(unittest.TestCase):
    def test_three_recordings(self):
        got = {number: c.sound(ISO, number) for number in c.SOUNDS}
        self.assertEqual([got[n] for n in GASPS], [(216, 76), (216, 127), (216, 178)])
        self.assertEqual([got[n] for n in CHEERS], [(218, 76), (218, 119), (217, 160)])
        self.assertEqual([got[n] for n in MORE_CHEERS], [got[n] for n in CHEERS])


class TopKos(unittest.TestCase):
    def setUp(self):
        self.game = c.Game(ISO)

    def test_the_roll(self):
        for state in (88, 90, 325):  # Tumbles, and frozen.
            for speed in (2.41, 10.):
                kos = [self.game.top_ko(roll, speed, state=state) for roll in range(100)]
                self.assertEqual(kos, ['screen'] * 16 + ['star'] * 84)
        self.assertEqual(self.game.rolls, 600)

    def test_what_skips_it(self):
        self.assertEqual({self.game.top_ko(roll, free_camera=1) for roll in range(100)}, {'star'})
        self.assertEqual({self.game.top_ko(roll, swarm=1) for roll in range(100)}, {'up'})
        self.assertIsNone(self.game.top_ko(0, 2.4))
        self.assertEqual(self.game.top_ko(0, 0., grounded=1), 'screen')

    def test_how_long(self):
        ko = c.ko_config(ISO)
        star = ko['star_start'] + ko['star_drift']
        screen = ko['screen_start'] + ko['screen_fly'] + ko['screen_hit'] + ko['screen_fall']
        self.assertEqual((star, star + ko['star_wait']), (131, 176))
        self.assertEqual((ko['screen_start'] + ko['screen_fly'], screen, screen + ko['screen_wait']), (51, 94, 129))
        self.assertEqual(ko['side_wait'], 60)


if __name__ == '__main__':
    unittest.main()
