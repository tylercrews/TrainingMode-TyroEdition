"""Crouch cancel table: every hit's percents, against the game's own damage code.

python tests/test_crouch_cancel.py -v
Lands each hit on a crouching or standing defender with the game's knockback, launch, hitlag exit and movement, at the
percents scripts/crouch_cancel.py says and just under them. Then checks what holds a crouch, the C-stick, and that
notes/frame-curiosities/crouch-cancel/'s files are what the script makes now. It needs melee.iso at the repo root,
openpyxl, and unicorn in build/test-deps.
"""
import json
from pathlib import Path
import random
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts')]
import crouch_cancel as cc  # noqa: E402
import fighter_move_data as f  # noqa: E402
import move_sim as sim  # noqa: E402
from unicorn.ppc_const import UC_PPC_REG_0, UC_PPC_REG_FPR0  # noqa: E402

KNOCKBACK, CROUCH, LAUNCH, UPDATE, HITLAG = 0x80079EA8, 0x8008D930, 0x8008DCE0, 0x8006B82C, 0x8007DA74
SQUAT, SQUAT_WAIT, SQUAT_REVERSE, WAIT = 39, 40, 41, 14
SQUAT_WAIT_INPUT, SQUAT_REVERSE_CHECK = 0x800D6474, 0x800D65D8
TUMBLES = {87, 88, 89, 90, 91}  # DamageFly's: Hi, N, Lw, Top and Roll.
HIT = sim.PARTS + 0x6000
HITLAG_END, PHYSICS = 0x21D8, 0x21A4
NOTHING = 0x38600000, 0x4E800020  # li r3, 0; blr
ALL = []


def table():
    if not ALL:
        with open(ROOT / 'melee.iso', 'rb') as iso:
            ALL.append(cc.Table(iso))
    return ALL[0]


class Game(sim.Sim):
    """Someone standing on a flat floor, for the game's code to hit."""
    allowed = sim.ALLOWED + [(KNOCKBACK, 0x8007A06C), (UPDATE, 0x8006C0F0), (HITLAG, 0x8007DB24), (0x8008D7F0, 0x8008DA4C),
                             (0x8008DC0C, 0x8008E908), (0x8008FB18, 0x8008FB64), (0x8008FF84, 0x800900EC),
                             (SQUAT_WAIT_INPUT, 0x800D6584), (SQUAT_REVERSE_CHECK, 0x800D6658)]
    patches = {
        0x8007B924: (0x38000000, 0x90040000, 0x90040004, 0x90040008, *NOTHING),  # The wind: none, at r4.
        0x80342D54: (0x48000000 | 0x81300000 - 0x80342D54,),  # PSVECAdd and PSVECCrossProduct, whose paired singles
        0x81300000: (*(code for at in (0, 4, 8) for code in (0xC0030000 | at, 0xC0240000 | at, 0xEC00082A, 0xD0050000 | at)),
                     0x4E800020),  # Unicorn doesn't have. As in recovery_sim.py.
        0x80342E58: (0x48000000 | 0x81300100 - 0x80342E58,),
        0x81300100: (0xC0030000, 0xC0230004, 0xC0430008, 0xC0640000, 0xC0840004, 0xC0A40008, 0xECC10172, 0xECC2313C,
                     0xECE200F2, 0xECE0397C, 0xED000132, 0xED0140FC, 0xD0C50000, 0xD0E50004, 0xD1050008, 0x4E800020),
        0x803222EC: NOTHING, 0x8032233C: NOTHING}  # The crowd's.

    def __init__(self, iso):
        super().__init__(iso, 'Mr')
        self.fresh = {}
        for fighter in table().fighters:
            data = next(at for name, at in f.archive(fighter.archive)[1].items() if name.startswith('ftData'))
            self.fresh[fighter.kind] = fighter.body[f.u32(fighter.body, data):][:0x184]

    def enter(self, state, *_):
        self.state = state
        self.put(0x10, state, '>I')
        self.put(PHYSICS, self.word(0x803C2800 + 0x20 * state + 0x14), '>I')

    def advance(self):
        pass

    def stand(self, kind, state, stick, cstick=(0, 0)):
        uc = self.uc
        uc.mem_write(sim.FIGHTER, bytes(0x2400))
        uc.mem_write(sim.GOBJ + 0x28, struct.pack('>II', sim.JOBJ, sim.FIGHTER))
        uc.mem_write(sim.FIGHTER + 0x110, self.fresh[kind])
        uc.mem_write(sim.COMMON_POINTER, struct.pack('>I', sim.COMMON))
        uc.mem_write(sim.COMMON + 0x240, struct.pack('>f', -1))  # Never the random spinning tumble.
        uc.mem_write(sim.FIGHTER + 0x844, struct.pack('>3f', 0, 1, 0))
        uc.mem_write(sim.FIGHTER + 0x620, struct.pack('>2f', *stick))
        uc.mem_write(sim.FIGHTER + 0x638, struct.pack('>2f', *cstick))
        # What the hurt sounds are read from, which don't play.
        for offset, value, fmt in ((0, sim.GOBJ, '>I'), (4, kind, '>I'), (0x2C, -1, '>f'), (0x34, 1, '>f'), (0x38, 1, '>f'),
                                   (0x3C, 1, '>f'), (0x10C, sim.PARTS, '>I'), (0x5E8, sim.PARTS, '>I'), (0x1844, -1, '>f'),
                                   (0x184C, 1, '>I')):
            self.put(offset, value, fmt)
        uc.mem_write(sim.PARTS, struct.pack('>I', sim.PARTS + 0x1000) * 0x400)
        self.enter(state)

    def land(self, hit, kind, percent, crouching, stick, cstick=(0, 0)):
        """The hit, and where the first frame out of hitlag leaves them: (knockback, state, height, in the air)."""
        self.stand(kind, SQUAT_WAIT if crouching else WAIT, stick, cstick)
        self.put(0x1830, percent)
        self.put(0x1838, hit.damage)
        self.put(0x1848, hit.angle, '>I')
        self.uc.mem_write(HIT, struct.pack('>IIIf', 1, 0, hit.damage, hit.damage) + bytes(16) +
                          struct.pack('>5I', hit.angle, hit.growth, hit.fixed, hit.base, 0))
        self.call(KNOCKBACK, sim.FIGHTER, HIT, hit.damage)
        kb, = struct.unpack('>d', struct.pack('>Q', self.uc.reg_read(UC_PPC_REG_FPR0 + 1)))
        self.put(0x1850, kb)
        self.call(CROUCH, sim.FIGHTER)
        kb = self.get(0x1850)
        self.uc.reg_write(UC_PPC_REG_FPR0 + 1, 0)
        self.call(LAUNCH, sim.GOBJ, 0xFFFFFFFF)
        self.call(self.get(HITLAG_END, '>I'), sim.GOBJ)
        self.call(UPDATE, sim.GOBJ)
        return kb, self.state, self.get(0xB4), self.get(0xE0, '>I')

    def crouch_input(self, stick):
        """The state after a frame of crouching with the stick there."""
        self.stand(0, SQUAT_WAIT, stick)
        self.call(SQUAT_WAIT_INPUT, sim.GOBJ)
        return self.state


class CrouchCancel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = table()
        with open(ROOT / 'melee.iso', 'rb') as iso:
            cls.game = Game(iso)
        cls.hits = sorted({row.hit for row in cls.table.rows})

    def check(self, hit, defender, percent, crouching, stick, cstick=None):
        """The game's result, once it's been checked against the script's: (tumbles, off the ground)."""
        c = self.table.common
        kb, state, y, air = self.game.land(hit, defender.kind, percent, crouching, stick, cstick or (0, 0))
        said = hit, defender.name, percent, crouching, stick, cstick
        self.assertEqual(kb, cc.knockback(c, hit, percent, defender.weight, crouching), said)
        self.assertEqual(state in TUMBLES, kb >= c.tumble, said)
        height = cc.height(c, kb, hit.angle, defender.gravity, stick, cstick)
        if air:
            self.assertAlmostEqual(y, height, 4, said)
        else:
            self.assertEqual(height, 0, said)
        return state in TUMBLES, bool(air) and y > 0

    def worst(self, hit, defender, percent, crouching):
        c = self.table.common
        kb = cc.knockback(c, hit, percent, defender.weight, crouching)
        return max(self.table.sticks, key=lambda s: cc.height(c, kb, hit.angle, defender.gravity, s))

    def test_every_hit_at_its_percents(self):
        """Each hit on two defenders, crouching on one: it does what the table says from its percents, and not a
        percent sooner."""
        pick, edges = random.Random(1), 0
        for hit in self.hits:
            for crouching, defender in zip((True, False), pick.sample(self.table.defenders, 2)):
                down, up, bad = self.table.percents(hit, defender, crouching)
                for which, first, stick in (0, down, cc.DOWN), (1, up, cc.DOWN), (1, bad, None):
                    for percent, does in ((cc.MAX_PERCENT, False),) if first is None else ((first, True), (first - 1, False)):
                        if percent < 0:
                            continue
                        held = stick or self.worst(hit, defender, percent, crouching)
                        with self.subTest(hit=hit, defender=defender.name, crouching=crouching, percent=percent, stick=held):
                            self.assertEqual(self.check(hit, defender, percent, crouching, held)[which], does)
                            edges += 1
        self.assertGreater(edges, 4000)

    def test_anywhere(self):
        """Any percent and any stick, full or not, moves them as far as the script says."""
        pick = random.Random(2)
        for _ in range(1500):
            stick = pick.uniform(-1, 1), pick.uniform(-1, 1)
            self.check(pick.choice(self.hits), pick.choice(self.table.defenders), pick.randrange(300), pick.random() < .5, stick)

    def test_hitlag(self):
        """How long each hit freezes them, crouching and not."""
        c, game = self.table.common, self.game
        for damage, element in sorted({(row.hit.damage, row.element) for row in self.table.rows}):
            for crouching in True, False:
                scale = c.lag_electric if element == cc.ELECTRIC else 1
                game.uc.reg_write(UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', scale))[0])
                game.call(HITLAG, damage, SQUAT if crouching else WAIT)
                frames, = struct.unpack('>d', struct.pack('>Q', game.uc.reg_read(UC_PPC_REG_FPR0 + 1)))
                self.assertEqual(min(frames, c.lag_most), cc.hitlag(c, damage, element, crouching), (damage, element, crouching))

    def test_c_stick(self):
        """The C-stick does the pull to the floor, whatever the left stick's doing, and the left stick the DI."""
        pick = random.Random(3)
        for _ in range(300):
            stick = pick.choice(((0, 0), (0, -.65), (-.7, -.65), (.7, -.65), (0, -1)))
            self.check(pick.choice(self.hits), pick.choice(self.table.defenders), pick.randrange(300), True, stick, (0, -1))

    def test_what_holds_a_crouch(self):
        """Bad DI's sticks all hold it, and it stands up over them."""
        for stick in self.table.sticks:
            self.assertEqual(self.game.crouch_input(stick), SQUAT_WAIT, stick)
        for x in -.79, -.4, 0, .4, .79:
            self.assertEqual(self.game.crouch_input((x, -.625)), SQUAT_WAIT, x)
            self.assertEqual(self.game.crouch_input((x, -.6125)), SQUAT_REVERSE, x)

    def test_hits_read_right(self):
        """Hits whose numbers are well known."""
        rows = {(row.attacker, row.move, row.hit) for row in self.table.rows}
        for attacker, move, *hit in (('Marth', 'Forward smash', 20, 361, 70, 80, 0), ('Fox', 'Up smash', 18, 80, 112, 30, 0),
                                     ('Fox', 'Shine (down-B)', 5, 0, 100, 0, 80), ('Falco', 'Down air', 12, 290, 100, 10, 0),
                                     ('Falco', 'Shine (down-B)', 8, 84, 50, 110, 0)):
            self.assertIn((attacker, move, cc.Hit(*hit)), rows, sorted(r[2] for r in rows if r[:2] == (attacker, move)))

    def test_rows(self):
        """Everyone's here, and no two rows look the same."""
        names = [(row.attacker, row.move, row.label) for row in self.table.rows]
        self.assertEqual(sorted({n for n in names if names.count(n) > 1}), [])
        self.assertEqual(len({n[0] for n in names}), 26)
        self.assertEqual({d.name for d in self.table.defenders}, {n[0] for n in names})

    def test_files(self):
        """The data and the spreadsheet are this table."""
        from openpyxl import load_workbook
        with tempfile.TemporaryDirectory() as folder:
            cc.data_file(self.table, Path(folder) / 'new.json')
            text = (cc.OUT / 'crouch-cancel.json').read_text(encoding='utf-8')
            self.assertEqual(text, (Path(folder) / 'new.json').read_text(encoding='utf-8'))
        data = json.loads(text)
        self.assertEqual(len(data['hits']), len(self.table.rows))
        book = load_workbook(cc.OUT / 'crouch-cancel.xlsx', read_only=True)
        for title, crouching in ('Crouching', True), ('Not crouching', False):
            rows = list(book[title].iter_rows(values_only=True))
            self.assertEqual((len(rows), len(rows[0])), (len(self.table.rows) + 1, 55))
            for cells, row in zip(rows[1:], self.table.rows):
                self.assertEqual(cells[:3], (row.attacker, row.move, row.label))
                expected = [text for d in self.table.defenders for text in self.table.cells(row, d, crouching)]
                self.assertEqual(list(cells[3:]), expected, cells[:3])


if __name__ == '__main__':
    unittest.main()
