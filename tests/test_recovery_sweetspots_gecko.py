"""Execute the Recovery Sweetspots Gecko codes in a PowerPC emulator.

python tests/test_recovery_sweetspots_gecko.py -v
The 26 per-character codes and the on-screen one, from their distributed text, on test_upb_overlay_gecko.py's Machine
(natives stubbed, GX FIFO writes recorded). Both are checked against what src/recovery_spots.h draws in Training Mode
(test_recovery_spots.py's Machine), and src/edge_cancels.h on the platforms (test_edge_cancels.py's), so a change there
without rebuilding the codes fails here. Needs melee.iso,
build/Start.dol, devkitPPC and unicorn in build/test-deps.
"""
import math
import os
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'build/test-deps'))
sys.path.insert(0, str(ROOT / 'scripts'))
import build_recovery_sweetspots_gecko as builds  # noqa: E402
import test_recovery_spots as training  # noqa: E402
import test_upb_overlay_gecko as gecko  # noqa: E402
from unicorn import ppc_const as reg  # noqa: E402

ISO = ROOT / 'melee.iso'
CODES = {c.slug: c for c in builds.CODES}
TEXT = lambda key: builds.FOLDER / f'{key}-recovery-sweetspots.txt'  # noqa: E731
ASM = lambda key: builds.asm_path(CODES[key])  # noqa: E731
LEDGES = ((-100.0, 0.0), (100.0, 0.0))  # Where test_recovery_spots.py's probe has them.
ON_SCREEN = 'on-screen'
COMMON = 0x80E80000  # The common fighter data, for the stick's deadzones.
FTCOMMON_POINTER = 0x804D6554
YOURS, THEIRS = training.BLUE, training.RED
SCENE, ONLINE_POINTER, ONLINE_DATA = 0x80479D30, gecko.R13 - 0x49E4, 0x80E90000  # Slippi's: its first byte is your port.
IN_GAME = 0x08000002  # Slippi's online match: major 8, minor 2.
TEAMS_MATCH, TEAM = 0x8046DB70, lambda port: 0x80453080 + port * 0xE90 + 0x47


COLLISION = 0x80EA0000  # The stage's CollDataStage, CollLines, CollLineDescs and CollVerts.
COLL_STAGE, COLL_LINES, COLL_VERTS = gecko.R13 - 0x51EC, gecko.R13 - 0x51E4, gecko.R13 - 0x51E8
BATTLEFIELD = [(-576, 272, -200, 272), (-188, 544, 188, 544), (200, 272, 576, 272)]
# Every way a floor line isn't one: off, not enabled, the main floor, Randall's width, a slope and a ceiling. Its ends
# can be either way around, and Fountain of Dreams' are a little off level.
AWKWARD = [*BATTLEFIELD, (-684, 0, 684, 0), (0, 300, 119, 300), (0, 100, 300, 200), (300, 400, 0, 400), (-495, 161, -210, 162),
           (-300, 600, 0, 600)]
KINDS = {'line0': (1, 1, 1, 0), 'line1': (1, 1, 0, 1), 'line3': (1, 0, 0, 0), 'line8': (0, 1, 0, 0)}


def lay(m, lines, **kinds):
    """The stage's floor lines, as test_edge_cancels.py's Machine.stage lays them."""
    line_at, desc_at, vert_at = COLLISION + 0x100, COLLISION + 0x400, COLLISION + 0x800
    m.w(COLL_STAGE, COLLISION)
    m.w(COLL_LINES, line_at)
    m.w(COLL_VERTS, vert_at)
    m.w(COLLISION + 4, 2 * len(lines))
    m.w(COLLISION + 0xC, len(lines))
    m.lines_off = set()
    for i, (x0, y0, x1, y1) in enumerate(lines):
        floor, platform, disabled, off = kinds.get(f'line{i}', (1, 1, 0, 0))
        m.w(line_at + 8 * i, desc_at + 0x10 * i)
        m.cpu.mem_write(desc_at + 0x10 * i, struct.pack('>8h', 2 * i, 2 * i + 1, 0, 0, 0, 0, 0, 0))
        m.w(desc_at + 0x10 * i + 0xD, disabled << 4 | floor, 'B')
        m.w(desc_at + 0x10 * i + 0xE, platform, 'B')
        for n, (x, y) in enumerate(((x0, y0), (x1, y1))):
            m.cpu.mem_write(vert_at + 0x18 * (2 * i + n), struct.pack('>6f', 999, 999, x / 10, y / 10, 999, 999))
        if off:
            m.lines_off.add(i)


def reset(m):
    """Nobody in the match on Final Destination, offline, free for all, with port 1 the only human."""
    m.players, m.stage, m.ledges, m.humans, m.lines_off = {}, 32, LEDGES, {0}, set()
    for pointer in COLL_STAGE, COLL_LINES, COLL_VERTS:  # No platforms.
        m.w(pointer, 0)
    m.w(SCENE, 0)
    m.w(ONLINE_POINTER, 0)
    m.w(TEAMS_MATCH, 0, 'B')


def online(m, port):
    m.w(SCENE, IN_GAME)
    m.w(ONLINE_POINTER, ONLINE_DATA)
    m.w(ONLINE_DATA, port, 'B')


def teams(m, *each):
    m.w(TEAMS_MATCH, 1, 'B')
    for port, team in enumerate(each):
        m.w(TEAM(port), team, 'B')
MATH = {0x80022C30: lambda y, x: math.atan2(y, x), 0x80326240: lambda x, _: math.cos(x),
        0x803263D4: lambda x, _: math.sin(x), 0x8000D5BC: lambda x, _: math.sqrt(x)}
PINK = 0xFF60E0FF
ZELDA, SHEIK, FOX, MARTH, FALCON, NANA = 19, 7, 1, 18, 2, 11
SLIPPI_INI = Path(os.environ.get('APPDATA', '')) / 'Slippi Launcher/netplay/Sys/GameSettings/GALE01r2.ini'


def double(value):
    return struct.unpack('>Q', struct.pack('>d', value))[0]


class OnScreen(gecko.Machine):
    """The C code, with the game's math, the common data and each fighter's grab box and attributes."""
    class Hook:
        hook = builds.ALL_HOOK

    def __init__(self):
        super().__init__((ON_SCREEN,), {ON_SCREEN: self.Hook}, TEXT)
        self.w(builds.ALL_HOOK + 4, 0x7C0803A6)  # The rest of loadFile_PdPm.dat: mtlr r0,
        self.w(builds.ALL_HOOK + 8, 0x4E800020)  # blr.
        self.w(FTCOMMON_POINTER, COMMON)
        self.w(COMMON, .28, 'f')
        self.w(COMMON + 4, .28, 'f')

    def native(self, cpu, address, size, data):
        if address in MATH:
            a, b = (struct.unpack('>d', struct.pack('>Q', cpu.reg_read(getattr(reg, f'UC_PPC_REG_FPR{n}'))))[0] for n in (1, 2))
            cpu.reg_write(reg.UC_PPC_REG_FPR1, double(gecko.f32(MATH[address](a, b))))
            cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))
        else:
            super().native(cpu, address, size, data)

    def start(self, created=True):
        self.created = self.gobjs[ON_SCREEN] if created else 0
        self.prime()
        self.calls = []
        self.cpu.reg_write(reg.UC_PPC_REG_LR, gecko.STOP)
        sp = self.cpu.reg_read(gecko.gpr(1))
        self.cpu.emu_start(builds.ALL_HOOK, gecko.STOP)
        assert self.cpu.reg_read(gecko.gpr(1)) == sp, 'stack restored'
        for _, callback, *_ in self.named('GObj_AddGXLink'):
            self.callbacks[ON_SCREEN] = callback

    def add_fighter(self, slot, kind):
        self.add_player(slot, kind)
        data, offsets = self.data(slot), training.offsets()
        attributes, box = training.fixtures().get(kind, (bytes(0x200), (0, 0, 0)))
        at = 0x80D80000 + slot * 0x400
        self.cpu.mem_write(at, attributes)
        self.w(data + offsets['special_attributes'], at)
        self.w(data + offsets['scale'], 1.0, 'f')
        for name, value in zip(('width', 'y_offset', 'height'), box):
            self.w(data + offsets[name], value, 'f')

    def drawn(self):
        """As gecko.Machine.drawn, with colors written a byte at a time."""
        raw = b''.join((value & (1 << 8 * size) - 1).to_bytes(size, 'big') for size, value in self.fifo)
        vertices = [struct.unpack_from('>3fI', raw, at) for at in range(0, len(raw), 16)]
        batches = []
        for (shape, _, count, *_), (width, *_) in zip(self.named('GXBegin'), self.named('HSD_StateSetLineWidth')):
            batches.append((shape, width, count, vertices[:count]))
            vertices = vertices[count:]
        assert vertices == [], 'every vertex in a batch'
        return batches


def wanted(machine, kind, shades, plain=False, stage=32):
    """What Training Mode draws for one character at both ledges in yours or an opponent's shades, in draw order, in
    gecko.Machine.drawn's shape: a player's own, or Everyone's (plain)."""
    batches = []
    for out in (-1, 1):
        for vertices, shape, width, _ in machine.draw(kind, out, plain=plain, shades=shades, stage=stage):
            batches.append((shape, width, len(vertices), [(out * (100 + x), y, 0.0, c) for x, y, c in vertices]))
    return batches


def kill_line(machine, kind, shades, blast):
    """What Training Mode draws along the bottom blast zone, in gecko.Machine.drawn's shape."""
    return [(shape, width, len(vertices), [(x, y, 0.0, c) for x, y, c in vertices])
            for vertices, shape, width, _ in machine.kill_line(kind, blast['Left'], blast['Right'], blast['Bottom'], shades)]


def from_the_ledge(batches):
    """Each line of a GX_LINES batch from its end nearest the ledges' middle, in order. The per-character codes mirror
    the right ledge's points for the left, where the C works out the left's own, so it can list a line, or a
    dashed one's dashes, from the other end. It's the same picture."""
    found = []
    for shape, width, count, vertices in batches:
        if shape == 0xA8:
            near = lambda v: (round(abs(v[0]) * 4), round(v[1] * 4))  # noqa: E731
            pairs = [sorted(vertices[i:i + 2], key=near) for i in range(0, count, 2)]
            vertices = [v for pair in sorted(pairs, key=lambda pair: [near(v) for v in pair]) for v in pair]
        found.append((shape, width, count, vertices))
    return found


def on_platforms(edges, kind, whose, lines, **kinds):
    """What Training Mode draws on those platforms in yours or an opponent's shades, in gecko.Machine.drawn's shape."""
    edges.stage(lines, **kinds)
    theirs = {edges.fn('TestShade', YOURS, move) & 0xFFFFFFFF: edges.fn('TestShade', whose, move) & 0xFFFFFFFF
              for move in range(training.RING)}
    return [(shape, width, len(vertices), [(x, y, 0.0, theirs[c]) for x, y, c in vertices])
            for vertices, shape, width, _ in edges.edges(kind)]


class Drawn(unittest.TestCase):
    def assertDrawn(self, actual, expected, places=2):
        self.assertEqual([batch[:3] for batch in actual], [batch[:3] for batch in expected])
        for got_batch, want_batch in zip(actual, expected):
            for got, want in zip(got_batch[3], want_batch[3]):
                self.assertAlmostEqual(got[0], want[0], places=places)
                self.assertAlmostEqual(got[1], want[1], places=places)
                self.assertEqual(got[2:], want[2:])


@unittest.skipUnless(ISO.exists(), 'needs melee.iso')
class CharacterTests(Drawn):
    @classmethod
    def setUpClass(cls):
        training.build()
        cls.training = training.Machine()
        cls.m = gecko.Machine(tuple(CODES), CODES, TEXT)
        for slug in CODES:
            cls.m.start_match(slug)

    def setUp(self):
        reset(self.m)

    def test_one_for_every_character(self):
        self.assertEqual(sorted(c.kind for c in builds.CODES), [k for k in range(27) if k != NANA])

    def test_each_creates_its_marks_then_acts_like_the_replaced_instruction(self):
        m = gecko.Machine(tuple(CODES), CODES, TEXT)
        for slug, character in CODES.items():
            with self.subTest(slug=slug):
                want = m.start_match(slug)
                self.assertEqual([args[:3] for args in m.named('GObj_Create')], [(0, 7, 0)])
                (gobj, callback, link, priority, _), = m.named('GObj_AddGXLink')
                self.assertEqual((gobj, link, priority), (m.gobjs[slug], 4, 0))  # LINES_GX_LINK: behind the fighters.
                self.assertTrue(m.allocations[slug] <= callback < m.allocations[slug] + 0x1000)
                got = m.registers()
                if character.original.split()[0] not in gecko.SETS_CR0:
                    got['cr'] &= 0x0FFFFFFF  # Only cr0 may differ: nothing reads it across these hooks.
                    want['cr'] &= 0x0FFFFFFF
                self.assertEqual(got, want)

    def test_compares_still_set_cr0_for_the_native_branch(self):
        for slug, register, value, flags in (('sheik', 12, 0, 0b0010), ('sheik', 12, 0x80400000, 0b0100),
                                             ('falcon', 12, 0, 0b0010), ('ganondorf', 3, 0, 0b0010),
                                             ('ganondorf', 3, 5, 0b0100)):
            with self.subTest(slug=slug, value=value):
                m = self.m
                m.prime()
                m.cpu.reg_write(gecko.gpr(register), value)
                m.created = m.gobjs[slug]
                m.cpu.emu_start(CODES[slug].hook, CODES[slug].hook + 4)
                self.assertEqual(m.cpu.reg_read(reg.UC_PPC_REG_CR) >> 28 & 0b1110, flags)

    def test_failed_gobj_creation_skips_the_draw_link(self):
        for slug in ('fox', 'dk', 'jigglypuff'):
            with self.subTest(slug=slug):
                m = gecko.Machine((slug,), CODES, TEXT)
                m.created = 0
                want = m.start_match(slug)
                self.assertEqual(m.named('GObj_AddGXLink'), [])
                self.assertEqual(m.registers()[30], want[30])

    def test_each_draws_what_training_mode_does_for_yours_and_an_opponents(self):
        for n, (slug, character) in enumerate(CODES.items()):
            # Every port as yours and not for a few, including one with a Landing Line and one with dim marks, and one
            # each for the rest.
            for port, whose in ([(port, whose) for port in range(6) for whose in (YOURS, THEIRS)]
                                if slug in ('fox', 'marth', 'samus') else ((n % 4, YOURS), (n % 4, THEIRS))):
                with self.subTest(slug=slug, port=port, whose=whose):
                    self.m.players, self.m.humans = {}, {port if whose == YOURS else (port + 1) % 6}
                    self.m.add_player(port, character.kind)
                    self.m.draw(slug, 0)
                    got, want = self.m.drawn(), wanted(self.training, character.kind, whose)
                    kills = kill_line(self.training, character.kind, whose, self.m.blast)
                    if kills:  # After both ledges.
                        self.assertDrawn(got[-len(kills):], kills)
                        got = got[:-len(kills)]
                    if slug in builds.LANDING:  # Their Landing Line goes first at each ledge, which Training Mode doesn't draw.
                        pink = [batch for batch in got if {v[3] for v in batch[3]} == {PINK}]
                        self.assertEqual(len(pink), 6)
                        self.assertEqual(got[:3] + got[len(got) // 2:][:3], pink)
                        got = [batch for batch in got if batch not in pink]
                    self.assertDrawn(from_the_ledge(got), from_the_ledge(want))
                    # Only the gap fill is depth tested, so the stage never hides the rest.
                    self.assertEqual([args[:3] for args in self.m.named('HSD_StateSetZMode')],
                                     [(1, 3, 0) if args[0] == 0x80 else (0, 7, 0) for args in self.m.named('GXBegin')])

    def whose(self, slug):
        """Whose shades a code draws in: its up-B's."""
        self.m.draw(slug, 0)
        colors = {v[3] for batch in self.m.drawn() for v in batch[3]}
        found = [whose for whose in (YOURS, THEIRS)
                 if self.training.fn('TestShade', whose, training.UP_B) & 0xFFFFFFFF in colors]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_whose_it_is(self):
        """You're the local player online, and the lowest human offline; a ditto's yours; and teammates count as yours."""
        m = self.m
        m.add_player(0, FOX)
        m.add_player(1, MARTH)
        m.add_player(2, FALCON)
        m.add_player(3, FOX)
        m.humans = {1, 2}
        both = lambda: [self.whose(slug) for slug in ('fox', 'marth', 'falcon')]  # noqa: E731
        self.assertEqual(both(), [THEIRS, YOURS, THEIRS])
        m.humans = {3}  # A Fox on a lower port too.
        self.assertEqual(both(), [YOURS, THEIRS, THEIRS])
        m.humans = set()
        self.assertEqual(both(), [THEIRS] * 3)
        m.humans = {0, 1, 2, 3}
        online(m, 2)
        self.assertEqual(both(), [THEIRS, THEIRS, YOURS])
        self.assertEqual(m.named('PlayerBlock_LoadSlotType'), [])
        teams(m, 1, 0, 0, 1)
        self.assertEqual(both(), [THEIRS, YOURS, YOURS])
        teams(m, 1, 0, 0, 0)  # Your teammate's the second Fox.
        self.assertEqual(both(), [YOURS, YOURS, YOURS])
        m.w(TEAMS_MATCH, 0, 'B')  # Teams left over outside a teams match don't count.
        self.assertEqual(both(), [THEIRS, THEIRS, YOURS])
        m.w(ONLINE_POINTER, 0)  # Slippi's buffer isn't there: as offline.
        self.assertEqual(both(), [YOURS, THEIRS, THEIRS])
        teams(m, 0, 0, 0, 0)
        m.humans = set()  # Nobody's you, whatever the teams.
        self.assertEqual(both(), [THEIRS] * 3)

    def test_every_legal_stage(self):
        m = self.m
        m.add_player(1, CODES['ness'].kind)
        for stage, ((left_line, right_line), (x, y)) in gecko.STAGES.items():
            with self.subTest(stage=stage):
                m.stage, m.ledges = stage, ((-x, y), (x, y))
                m.draw('ness', 0)
                self.assertEqual([args[0] for args in m.named('Stage_GetLeftOfLineCoordinates')], [left_line])
                self.assertEqual([args[0] for args in m.named('Stage_GetRightOfLineCoordinates')], [right_line])
                self.assertDrawn(m.drawn(), gecko.place(gecko.shapes(ASM('ness'), THEIRS), *m.ledges), 3)

    def test_only_its_character_on_a_legal_stage_and_its_pass(self):
        m = self.m
        for slug, character in CODES.items():
            with self.subTest(slug=slug):
                m.players, m.stage = {}, 32
                m.add_player(0, next(c.kind for c in builds.CODES if c is not character))
                m.draw(slug, 0)
                self.assertEqual(m.fifo, [])
                m.add_player(5, character.kind)
                for pass_ in (1, 2):
                    m.draw(slug, pass_)
                    self.assertEqual(m.calls, [])
                for stage in (0, 4, 24, 255):
                    m.stage = stage
                    m.draw(slug, 0)
                    self.assertEqual(m.fifo, [])

    def test_only_foxs_has_the_wallride_and_only_on_yoshis_story(self):
        m = self.m
        for slug, character in CODES.items():
            m.players = {}
            m.add_player(0, character.kind)
            for whose in (YOURS, THEIRS):
                m.humans = {0 if whose == YOURS else 1}
                count = {}
                for stage in gecko.STAGES:
                    with self.subTest(slug=slug, whose=whose, stage=stage):
                        m.stage = stage
                        m.draw(slug, 0)
                        kills = len(kill_line(self.training, character.kind, whose, m.blast))
                        got = [b for b in m.drawn() if {v[3] for v in b[3]} != {PINK}]
                        count[stage] = len(got)
                        self.assertDrawn(from_the_ledge(got[:len(got) - kills]),
                                         from_the_ledge(wanted(self.training, character.kind, whose, stage=stage)))
                self.assertEqual(count.pop(8) - 8 * (slug == 'fox'), count[32])
                self.assertEqual(len(set(count.values())), 1)

    def test_the_platform_edge_cancels_are_training_modes(self):
        edges, m = builds.edge_machine(), self.m
        for slug, character in CODES.items():
            for whose in (YOURS, THEIRS):
                m.players, m.humans = {}, {2 if whose == YOURS else 3}
                m.add_player(2, character.kind)
                for pointer in COLL_STAGE, COLL_LINES, COLL_VERTS:
                    m.w(pointer, 0)
                m.draw(slug, 0)
                kills = kill_line(self.training, character.kind, whose, m.blast)
                ledges = m.drawn()[:-len(kills)] if kills else m.drawn()
                for lines, kinds in ((BATTLEFIELD, {}), (AWKWARD, KINDS), ([(-495, 123, -210, 123)], {}), ([], {})):
                    with self.subTest(slug=slug, whose=whose, lines=len(lines)):
                        lay(m, lines, **kinds)
                        m.draw(slug, 0)
                        got, want = m.drawn(), on_platforms(edges, character.kind, whose, lines, **kinds)
                        self.assertEqual(got[:len(ledges)], ledges)
                        self.assertDrawn(got[len(ledges):], want + kills)
                        count = {len(BATTLEFIELD): 3, len(AWKWARD): 3, 1: 1, 0: 0}[len(lines)]
                        each = {'fox': 2, 'falco': 2}.get(slug, 0)
                        self.assertEqual(len(want), count * each)
                        self.assertEqual({args[:3] for args in m.named('HSD_StateSetZMode')[len(ledges):]},
                                         {(0, 7, 0)} if want or kills else set())

    def test_the_kill_line_follows_each_stages_blast_zones(self):
        m = self.m
        for slug in ('fox', 'falco'):
            m.players = {}
            m.add_player(0, CODES[slug].kind)
            for blast in ((-224, 224, -108.8), (-175.7, 173.6, -91), (-255, 255, -123), (-5, 5, -100)):  # The last only has room for tiny ones.
                with self.subTest(slug=slug, blast=blast):
                    m.blast = dict(zip(('Left', 'Right', 'Bottom'), blast))
                    m.draw(slug, 0)
                    want = kill_line(self.training, CODES[slug].kind, YOURS, m.blast)
                    self.assertEqual(len(want), 1 if blast[0] == -5 else 2)
                    self.assertDrawn(m.drawn()[-len(want):], want)
        m.blast = {'Left': -246.0, 'Right': 246.0, 'Bottom': -140.0}

    def test_the_asm_is_what_the_header_draws_now(self):
        for slug, shapes in builds.recorded().items():
            with self.subTest(slug=slug):
                self.assertEqual(ASM(slug).read_text(encoding='utf-8'), builds.asm(CODES[slug], shapes),
                                 'run python scripts/build_recovery_sweetspots_gecko.py --write')


@unittest.skipUnless(ISO.exists(), 'needs melee.iso')
class OnScreenTests(Drawn):
    @classmethod
    def setUpClass(cls):
        training.build()
        cls.training = training.Machine()
        cls.m = OnScreen()
        cls.m.start()

    def setUp(self):
        reset(self.m)

    def drawn(self, pass_=0):
        self.m.draw(ON_SCREEN, pass_)
        return self.m.drawn()

    def test_match_start_runs_the_native_function_and_links_the_marks(self):
        m = OnScreen()
        m.start()
        self.assertEqual([args[:3] for args in m.named('GObj_Create')], [(0, 7, 0)])
        (gobj, _, link, priority, _), = m.named('GObj_AddGXLink')
        self.assertEqual((gobj, link, priority), (m.gobjs[ON_SCREEN], 4, 0))
        m.start()  # The next match: relocating only once.
        self.assertEqual(len(m.named('GObj_AddGXLink')), 1)
        m.start(created=False)
        self.assertEqual(m.named('GObj_AddGXLink'), [])

    def test_every_character_as_yours_and_an_opponents(self):
        for kind in training.fixtures():
            port = kind % 6
            for whose in (YOURS, THEIRS):
                with self.subTest(kind=kind, whose=whose):
                    self.m.players, self.m.humans = {}, {port if whose == YOURS else (port + 1) % 6}
                    self.m.add_fighter(port, kind)
                    self.assertDrawn(self.drawn(), wanted(self.training, kind, whose, True) + kill_line(self.training, kind, whose, self.m.blast))
                    self.assertEqual({args[:3] for args in self.m.named('HSD_StateSetZMode')}, {(0, 7, 0)})

    def test_foxs_wallride_on_yoshis_story(self):
        m = self.m
        m.humans = {0}
        for port, kind in enumerate((FOX, 22, MARTH)):
            m.add_fighter(port, kind)
        for stage in gecko.STAGES:
            with self.subTest(stage=stage):
                m.stage = stage
                want = []
                for kind, whose in (22, THEIRS), (MARTH, THEIRS), (FOX, YOURS):
                    want += wanted(self.training, kind, whose, True, stage) + kill_line(self.training, kind, whose, m.blast)
                self.assertDrawn(self.drawn(), want)

    def test_everyone_in_the_match_once_per_character(self):
        """Your opponents' first, so yours go over them, and a ditto's in yours."""
        m = self.m
        for port, kind in enumerate((FOX, MARTH, FOX, FALCON)):
            m.add_fighter(port, kind)

        def check(*want):
            self.assertDrawn(self.drawn(), [batch for kind, whose in want
                                            for batch in wanted(self.training, kind, whose, True)
                                            + kill_line(self.training, kind, whose, m.blast)])
        check((MARTH, THEIRS), (FALCON, THEIRS), (FOX, YOURS))
        m.humans = {2, 3}  # The second Fox.
        check((MARTH, THEIRS), (FALCON, THEIRS), (FOX, YOURS))
        m.humans = {1, 3}
        check((FOX, THEIRS), (FALCON, THEIRS), (MARTH, YOURS))
        online(m, 3)
        check((FOX, THEIRS), (MARTH, THEIRS), (FALCON, YOURS))
        teams(m, 0, 1, 0, 1)
        check((FOX, THEIRS), (MARTH, YOURS), (FALCON, YOURS))
        teams(m, 0, 0, 1, 1)
        check((MARTH, THEIRS), (FOX, YOURS), (FALCON, YOURS))
        reset(m)
        m.humans = set()
        m.add_fighter(1, MARTH)
        check((MARTH, THEIRS))

    def test_the_platform_edge_cancels_are_training_modes(self):
        """After each character's ledges, so an opponent's are under yours."""
        edges, m = builds.edge_machine(), self.m
        for lines, kinds in (BATTLEFIELD, {}), (AWKWARD, KINDS):
            reset(m)
            lay(m, lines, **kinds)
            for port, kind in enumerate((FOX, 22, 12, 23, MARTH)):
                m.add_fighter(port, kind)
            want = []
            for kind, whose in (22, THEIRS), (12, THEIRS), (23, THEIRS), (MARTH, THEIRS), (FOX, YOURS):
                want += wanted(self.training, kind, whose, True) + on_platforms(edges, kind, whose, lines, **kinds)
                want += kill_line(self.training, kind, whose, m.blast)
            self.assertDrawn(self.drawn(), want)

    def test_zelda_and_sheik_swap_as_they_transform(self):
        for kind in (ZELDA, SHEIK, ZELDA):
            self.m.add_fighter(1, kind)
            self.assertDrawn(self.drawn(), wanted(self.training, kind, THEIRS, True))

    def test_nothing_without_a_character_a_legal_stage_or_its_pass(self):
        self.assertEqual(self.drawn(), [])
        self.m.add_fighter(0, 27)  # Master Hand and the rest.
        self.assertEqual(self.drawn(), [])
        self.m.add_fighter(0, FOX)
        self.assertEqual(self.drawn(1) + self.drawn(2), [])
        for stage in (0, 4, 24, 255):
            self.m.stage = stage
            self.assertEqual(self.drawn(), [])
        for stage, ((left_line, right_line), (x, y)) in gecko.STAGES.items():
            self.m.stage, self.m.ledges = stage, ((-x, y), (x, y))
            self.assertTrue(self.drawn())
            self.assertEqual([args[0] for args in self.m.named('Stage_GetLeftOfLineCoordinates')], [left_line])
            self.assertEqual([args[0] for args in self.m.named('Stage_GetRightOfLineCoordinates')], [right_line])


class HookTests(unittest.TestCase):
    HOOKS = [c.hook for c in builds.CODES] + [builds.ALL_HOOK]

    def test_the_hooks_are_no_other_codes(self):
        self.assertEqual(len(set(self.HOOKS)), 27)
        for path in (ROOT / 'slippi-gecko-codes').glob('*/*.txt'):
            if path.parent == builds.FOLDER:
                continue
            for line in path.read_text(encoding='utf-8').splitlines():
                match = re.match(r'(?:C2|04|06)([0-9A-F]{6}) ', line)
                if match:
                    self.assertNotIn(0x80000000 | int(match[1], 16), self.HOOKS, path.name)

    @unittest.skipUnless(SLIPPI_INI.exists(), 'needs Slippi installed')
    def test_slippis_codes_leave_them_alone(self):
        for line in SLIPPI_INI.read_text(encoding='utf-8', errors='replace').splitlines():
            match = re.match(r'(?:C2|04|06)([0-9A-Fa-f]{6}) ', line)
            if match:
                address = 0x80000000 | int(match[1], 16)
                self.assertNotIn(address, self.HOOKS)
                self.assertFalse(0x80030688 <= address < 0x80030730 or 0x80036DD8 <= address < 0x80036E20, hex(address))

    @unittest.skipUnless(ISO.exists(), 'needs melee.iso')
    def test_each_replaces_the_vanilla_instruction_and_runs_once_a_match(self):
        with open(ISO, 'rb') as iso:
            sections = training.sim.sections(iso)
        read = lambda at: next(struct.unpack_from('>I', data, at - base)[0]  # noqa: E731
                               for base, data in sections if base <= at < base + len(data))
        for slug, character in CODES.items():
            _, words = gecko.code(TEXT(slug))
            with self.subTest(slug=slug):
                self.assertEqual(read(character.hook), gecko.replaced(words))
        self.assertEqual(read(builds.ALL_HOOK), 0x7C0802A6)  # mflr r0
        # Only StartMelee calls the two functions outside it.
        for target, caller in ((0x80030688, 0x8016E7B8), (builds.ALL_HOOK, 0x8016E7E0)):
            calls = []
            for base, data in sections[:2]:
                for at in range(0, len(data) - 3, 4):
                    word = struct.unpack_from('>I', data, at)[0]
                    if word >> 26 == 18:
                        offset = (word & 0x3FFFFFC) - ((word & 0x2000000) << 1)
                        if base + at + offset == target:
                            calls.append(base + at)
            self.assertEqual(calls, [caller])


if __name__ == '__main__':
    unittest.main()
