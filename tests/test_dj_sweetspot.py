"""DJ Sweetspot (You): under every ledge, where each character's double jump's rings show when it
grabs the ledge at its peak, from src/dj_sweetspot.h.

python tests/test_dj_sweetspot.py -v
Builds tests/dj_sweetspot_probe.c, which includes the production src/dj_sweetspot.h, and runs
it as PowerPC code. The stage's collision lines (with the game's live flags and their descs'),
its ID and the fighter are fixtures, and the GX FIFO writes are recorded, so this checks what
the lines ask the GPU to draw. The jump table is held to scripts/dj_sweetspot.py's measuring of
melee.iso, and the ledges it finds on every legal stage, each Pokémon Stadium form and Brinstar
(Under Fire's stage) to the stages in melee.iso. It needs melee.iso at the repo root.
"""
from pathlib import Path
import re
import struct
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build/test-deps"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from unicorn import UC_HOOK_MEM_WRITE  # noqa: E402
from test_score_storage import NativeMachine  # noqa: E402
import dj_sweetspot as djs  # noqa: E402
import hop_reach as hr  # noqa: E402
import jump_reach as jr  # noqa: E402
import peak_dashes as pd  # noqa: E402
import threat_ranges as tr  # noqa: E402
from test_hop_reach import (FIFO, GRKINDEXT_BATTLE, GRKINDEXT_FD, GRKINDEXT_IZUMI,  # noqa: E402
                            GRKINDEXT_OLDPU, GRKINDEXT_PSTAD, GRKINDEXT_STORY, LINE_COLORS, bits,
                            iso_data, shaded)
from test_hop_reach import f32 as from_bits  # noqa: E402
from test_player_overlays import ledge_lines  # noqa: E402

ELF = ROOT / "build/dj-sweetspot-test.elf"
FLOOR, CEIL, RIGHT, LEFT = 1, 2, 4, 8
PLATFORM, LEDGE, OFF, EMPTY = 0x100, 0x200, 0x400, 0x800  # TestLine's how, past the kinds.
GX_LINES, LINE_WIDTH = 0xA8, 12
MARIO, FOX, KIRBY, NESS, PEACH, POPO, NANA, YOSHI, JIGGLYPUFF, MEWTWO, MARTH, FALCO, ROY = \
    0, 1, 4, 8, 9, 10, 11, 14, 15, 16, 18, 22, 26
LINK, GANONDORF = 6, 25
CAST = range(ROY + 1)
MULTI = (KIRBY, JIGGLYPUFF)
RED = 1  # The Double Jump Lines' default line color (TM_LINE_DOUBLE_JUMP_DEFAULT).
(INFO_LEDGES, INFO_RANDALL, INFO_STORY, INFO_LINES, INFO_WIDTH, INFO_KIRBY, INFO_JIGGLYPUFF, INFO_MULTI,
 INFO_ROY, INFO_POPO, INFO_NANA, INFO_DJ_DEFAULT, INFO_COLORS, INFO_WALK, INFO_ZEBES, INFO_PATH,
 INFO_BACK_LINES) = range(17)
LEGAL = [('GrIz.dat', GRKINDEXT_IZUMI, None), ('GrSt.dat', GRKINDEXT_STORY, None),
         ('GrOp.dat', GRKINDEXT_OLDPU, None), ('GrNBa.dat', GRKINDEXT_BATTLE, None),
         ('GrNLa.dat', GRKINDEXT_FD, None)] + \
        [('GrPs.dat', GRKINDEXT_PSTAD, form) for form in hr.STADIUM_FORMS]
# Brinstar's ledge lines: the left end of line 5 and the right end of line 17.
BRINSTAR = (5, 17)
# Rock's rock (Pokémon Stadium), lines 100 to 103 and 37 to 40, sits on the base floor: its top's
# left end (line 37's) is a ledge over its left side at 69 high. The base floor's inner end
# (line 52's, at -70) runs into it, and the top's right end steps up into it, so they aren't.
ROCK_LEDGE = 37


def build():
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/dj_sweetspot_probe.c", "-o", str(ELF)
    ], cwd=ROOT, check=True)


def f32(value):
    """A value in single precision."""
    return struct.unpack(">f", struct.pack(">f", value))[0]


def signed(word):
    return word - (1 << 32) if word >> 31 else word


MEASURED = None


def measured():
    """scripts/dj_sweetspot.py's measuring of melee.iso: ({kind: (rise, drift)},
    {Kirby and Jigglypuff: [their five]}, {kind: grab box}, {kind: rings}, {kind: paths back}),
    read once."""
    global MEASURED
    if MEASURED is None:
        with open(ROOT / "melee.iso", "rb") as iso:
            MEASURED = djs.measure(iso)
    return MEASURED


def stage(filename, groups=None):
    """Every line of a stage's collision in melee.iso, as TestLine and TestLink take it:
    (x0, y0, x1, y1, how, prev, next). A line disabled in its flags, or (groups given) outside
    those groups, isn't enabled. Fountain's platforms go where the game starts them."""
    from legal_stage_positions import read_file
    with open(ROOT / "melee.iso", "rb") as iso:
        dat = read_file(iso, filename)
    _, size, relocs, publics, externs = struct.unpack_from('>5I', dat)
    roots_at = 32 + size + 4 * relocs
    strings = roots_at + 8 * (publics + externs)
    roots = {}
    for i in range(publics):
        data, name = struct.unpack_from('>II', dat, roots_at + i * 8)
        roots[dat[strings + name:].split(b'\0', 1)[0].decode()] = 32 + data
    coll = roots['coll_data']
    verts, _, lines, line_count = struct.unpack_from('>4I', dat, coll)
    scale = struct.unpack_from('>f', dat, roots['grGroundParam'])[0]
    group_table, group_count = struct.unpack_from('>2I', dat, coll + 0x24)
    group_of = {}
    for g in range(group_count):
        spans = struct.unpack_from('>10H', dat, 32 + group_table + g * 0x28)
        for k in range(5):
            for i in range(spans[2 * k], spans[2 * k] + spans[2 * k + 1]):
                group_of[i] = g
    out = []
    for i in range(line_count):
        at = 32 + lines + i * 16
        start, end, prev, nxt = struct.unpack_from('>4h', dat, at)
        flags, more = struct.unpack_from('>2B', dat, at + 13)
        a = struct.unpack_from('>2f', dat, 32 + verts + start * 8)
        b = struct.unpack_from('>2f', dat, 32 + verts + end * 8)
        x0, y0, x1, y1 = (f32(v * scale) for v in (*a, *b))
        if filename == 'GrIz.dat' and more & 1 and i in hr.FOUNTAIN_PLATFORMS:
            x0, y0, x1, y1 = hr.FOUNTAIN_PLATFORMS[i]
        off = flags & 0x10 or (groups is not None and group_of.get(i) not in groups)
        how = flags & 0xF | PLATFORM * (more & 1) | LEDGE * bool(more & 2) | OFF * bool(off)
        out.append((x0, y0, x1, y1, how, prev, nxt))
    return out


def floor_end(lines, i, right):
    """The end of the floor line i is part of, walking its neighbors while they're floors."""
    for _ in range(256):
        nxt = lines[i][6] if right else lines[i][5]
        if not 0 <= nxt < len(lines) or not lines[nxt][4] & FLOOR:
            break
        i = nxt
    x0, y0, x1, y1 = lines[i][:4]
    return (f32(x1), f32(y1)) if right else (f32(x0), f32(y0))


def ledges_of(lines, left, right):
    """The game's two ledges, at the left end of line left's floor and the right end of line
    right's, each with its ledge line's lowest point: [(x, y, bottom, out)]."""
    lx, ly = floor_end(lines, left, False)
    rx, ry = floor_end(lines, right, True)
    return [(lx, ly, f32(min(lines[left][1], lines[left][3])), -1),
            (rx, ry, f32(min(lines[right][1], lines[right][3])), 1)]


def box(x0, y0, x1, y1, how=LEDGE):
    """A solid box: its top a floor (with how), its sides walls, its bottom a ceiling."""
    return [(x0, y1, x1, y1, FLOOR | how, -1, -1), (x1, y1, x1, y0, RIGHT, -1, -1),
            (x1, y0, x0, y0, CEIL, -1, -1), (x0, y0, x0, y1, LEFT, -1, -1)]


FRAMES_BACK = {}


def frames_back(kind, jump=0):
    """Every frame of a jump drifting out from under the stage, measured from melee.iso:
    [(out, up, the ECB's top, its half-width)], the first where it starts."""
    kind = POPO if kind == NANA else kind
    if not FRAMES_BACK:
        with open(ROOT / "melee.iso", "rb") as iso:
            co = djs.f.archive(djs.f.read_file(iso, 'PlCo.dat'))
            for k, prefix in enumerate(djs.jt.CAST):
                if prefix is None:
                    continue
                ft = tr.Fighter(iso, prefix, k, co)
                for n in range(5 if k in MULTI else 1):
                    path, move = djs.moved(ft, k, n, True), djs.back_move(k, n)
                    bodies = [djs.ecb(ft, move, max(i - 1, 0)) for i in range(len(path))]
                    FRAMES_BACK[k, n] = [(*at, *body) for at, body in zip(path, bodies)]
    return FRAMES_BACK[kind, jump]


def inside(lines, ledge, path, y, heights=33, steps=4):
    """How far in from the ledge a jump along path (frames_back's) can start and drift out to
    it, by testing every frame, `steps` places between them, at `heights` heights of the ECB's
    diamond: the reference DJSweetspot_Inside's eight points are held to."""
    x, _, _, out = ledge
    best = path[-1][0]
    walls = [l for l in lines if not l[4] & (PLATFORM | OFF | EMPTY) and l[4] & 0xF and l[1] != l[3] and
             -5 < max((x - l[0]) * out, (x - l[2]) * out) and min((x - l[0]) * out, (x - l[2]) * out) < best + 12]
    for a, b in zip(path, path[1:]):
        for step in range(steps + 1):
            drifted, up, top, side = (p + (q - p) * step / steps for p, q in zip(a, b))
            for h in range(heights):
                part = h / (heights - 1)
                at = y + up + top * part
                for x0, y0, x1, y1, *_ in walls:
                    if min(y0, y1) <= at < max(y0, y1):
                        room = (x - (x0 + (x1 - x0) * (at - y0) / (y1 - y0))) * out
                        if room > -5:
                            best = min(best, room + drifted - side * (1 - abs(2 * part - 1)))
    return max(best, 0)


def jump_reach():
    """src/jump_lines.h's JumpReach and MultiJumpReach: how far each jump in the air drifts out
    by its peak."""
    text = (ROOT / 'src/jump_lines.h').read_text(encoding='utf-8')
    reach = [f32(float(v)) for v in re.findall(r'([\d.]+)f,', text.split('JumpReach[FTKIND_ROY + 1] = {', 1)[1]
                                                 .split('};', 1)[0])]
    multi = [[f32(float(v)) for v in re.findall(r'([\d.]+)f', row)]
             for row in re.findall(r'\{([\d.f, ]+)\}', text.split('MultiJumpReach[2]', 1)[1].split('};', 1)[0])]
    return reach, dict(zip(MULTI, multi))


class Machine(NativeMachine):
    def __init__(self):
        super().__init__()
        elf = ELF.read_bytes()
        offset = struct.unpack_from(">I", elf, 0x20)[0]
        stride, count = struct.unpack_from(">HH", elf, 0x2E)
        sections = [struct.unpack_from(">10I", elf, offset + i * stride) for i in range(count)]
        self.symbols = {}
        for _, kind, flags, address, at, size, link, _, _, entry in sections:
            if flags & 2 and size and kind != 8:
                self.cpu.mem_write(address, elf[at:at + size])
            if kind == 2:
                strings = sections[link]
                names = elf[strings[4]:strings[4] + strings[5]]
                for index in range(0, size, entry):
                    name, value, *_ = struct.unpack_from(">IIIBBH", elf, at + index)
                    self.symbols[names[name:].split(b"\0", 1)[0].decode()] = value
        self.cpu.mem_map(0xCC000000, 0x10000)
        self.fifo = []
        self.cpu.hook_add(UC_HOOK_MEM_WRITE, self.write, begin=FIFO, end=FIFO + 3)
        self.fn("TestInit")

    def write(self, uc, access, address, size, value, data):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def fn(self, name, *args, count=10000000):
        return self.call(self.symbols[name], *(a & 0xFFFFFFFF for a in args), count=count)

    def info(self, what):
        return signed(self.fn("TestInfo", what))

    def stage(self, lines, stage_id=GRKINDEXT_BATTLE):
        for i, (x0, y0, x1, y1, how, prev, nxt) in enumerate(lines):
            self.fn("TestLine", i, bits(x0), bits(y0), bits(x1), bits(y1), how)
            self.fn("TestLink", i, prev, nxt)
        self.fn("TestStage", stage_id, len(lines))

    def ledges(self, most=16):
        """DJSweetspot_Ledges: [(x, y, bottom, out)]."""
        count = self.fn("TestLedges", most)
        return [(from_bits(self.fn("TestLedge", i, 0)), from_bits(self.fn("TestLedge", i, 1)),
                 from_bits(self.fn("TestLedge", i, 2)), signed(self.fn("TestLedge", i, 3))) for i in range(count)]

    def fighter(self, kind, used=0, grab=None):
        """The fighter: its kind, jumps used and ledge-grab box (its own from the ISO by default)."""
        width, y_offset, height = grab or measured()[2].get(kind, (10, 5, 10))
        self.fn("TestFighter", kind, used, bits(width), bits(y_offset), bits(height))

    def attrs(self, kind):
        attrs = iso_data()[kind]["attrs"]
        for index, name in enumerate(tr.ATTRS):
            self.fn("TestAttr", index, attrs[name] if name == "max_jumps" else bits(attrs[name]))

    def jump(self, kind, jump=0):
        """DJSweetspot_Jump: (rise, drift, ring, ring_out, ring_back), or None."""
        if not self.fn("TestJump", kind, jump, 0):
            return None
        return tuple(from_bits(self.fn("TestJump", kind, jump, what)) for what in range(1, 6))

    def back(self, kind, jump=0):
        """DJSweetspot_Back's points: [(out, up, top, side)], as stored."""
        return [tuple(signed(self.fn("TestBack", kind, jump, i, what)) for what in range(4))
                for i in range(self.info(INFO_PATH))]

    def inside(self, i, kind, y, jump=0):
        """DJSweetspot_Inside for ledge i."""
        return from_bits(self.fn("TestInside", i, kind, jump, bits(y)))

    def span(self, i):
        """DJSweetspot_Span for ledge i and the fighter's next jump: (left, total, y, jump), or None."""
        if not self.fn("TestSpan", i, 0):
            return None
        return (*(from_bits(self.fn("TestSpan", i, what)) for what in (1, 2, 3)), signed(self.fn("TestSpan", i, 4)))

    def mark(self, i):
        """DJSweetspot_Mark for ledge i, as span."""
        if not self.fn("TestMark", i, 0):
            return None
        return (*(from_bits(self.fn("TestMark", i, what)) for what in (1, 2, 3)), signed(self.fn("TestMark", i, 4)))

    def draw(self, color=RED):
        """DJSweetspot_Draw: its GFX_Start calls as (count, shape, size, no depth), and its vertices,
        each (x, y, z, color)."""
        self.fifo.clear()
        starts = self.fn("TestDraw", color)
        start = [tuple(self.fn("TestStart", i, what) for what in range(4)) for i in range(starts)]
        vertices = []
        for at in range(0, len(self.fifo), 7):
            sizes, values = zip(*self.fifo[at:at + 7])
            assert sizes == (4, 4, 4, 1, 1, 1, 1), sizes
            vertices.append((*struct.unpack('>3f', struct.pack('>3I', *values[:3])), tuple(values[3:])))
        return start, vertices


def feet(ledge, jump, grab):
    """How high your feet are as you jump from the line."""
    width, y_offset, height = grab
    return ledge[2] - (y_offset + height * .5) - jump[0]


def mirror_span(ledge, jump, grab, number, room):
    """DJSweetspot_Span in Python: (left, total, y, jump). room: how far in under the stage the
    jump can start (DJSweetspot_Inside, which has its own tests)."""
    x, _, _, side = ledge
    _, drift, ring, ring_out, ring_back = jump
    out, into = drift + grab[0] - ring_out, max(room - ring_back, 0)
    return x - (out if side < 0 else into), out + into, feet(ledge, jump, grab) + ring, number


def dots(spans, color):
    """The vertices JumpLines_DrawSpans gives one batch, in line color `color` lightened:
    [(x, y, color)]."""
    shade = shaded(color, hr.LIGHT)
    out = []
    for left, total, y, jump in spans:
        for a, b in pd.span(left, total, pd.JUMP_DOTS[jump]):
            out += [(a, y, shade), (b, y, shade)]
    return out


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def assertLedges(self, got, wanted, delta=0.0):
        self.assertEqual(len(got), len(wanted), (got, wanted))
        for g, w in zip(sorted(got, key=lambda l: (l[3], l[0])), sorted(wanted, key=lambda l: (l[3], l[0]))):
            self.assertEqual(g[3], w[3], (got, wanted))
            for a, b in zip(g[:3], w[:3]):
                self.assertAlmostEqual(a, b, delta=delta, msg=(got, wanted))

    def assertVertices(self, got, wanted, delta=.002):
        self.assertEqual(len(got), len(wanted))
        for (x, y, _, color), (wx, wy, wcolor) in zip(got, wanted):
            self.assertAlmostEqual(x, wx, delta=delta)
            self.assertAlmostEqual(y, wy, delta=delta)
            self.assertEqual(color, wcolor)


class JumpTests(Case):
    def test_the_build_s_constants(self):
        self.assertEqual([self.m.info(i) for i in (INFO_LEDGES, INFO_RANDALL, INFO_STORY, INFO_LINES, INFO_WIDTH)],
                         [16, 0, GRKINDEXT_STORY, GX_LINES, LINE_WIDTH])
        self.assertEqual([self.m.info(i) for i in (INFO_KIRBY, INFO_JIGGLYPUFF, INFO_MULTI, INFO_ROY, INFO_POPO,
                                                   INFO_NANA, INFO_DJ_DEFAULT)],
                         [KIRBY, JIGGLYPUFF, 5, ROY, POPO, NANA, RED])
        # mpColl_80044164's 5 from the floor's end, Ledge_Find's 2 outside and 5 over or under,
        # and the inside 1 under it.
        self.assertEqual([from_bits(self.m.fn("TestConstant", i)) for i in range(4)], [5, 2, 5, 1])
        self.assertEqual(self.m.info(INFO_PATH), djs.PATH)

    def test_the_table_is_the_iso_s(self):
        """Each kind's rise and drift are scripts/dj_sweetspot.py's measuring of melee.iso, to the
        table's 4 places: Nana's are Popo's, Kirby's and Jigglypuff's their first jump's."""
        jumps, multis, _, rings, _ = measured()
        for kind in CAST:
            with self.subTest(kind=kind):
                for got, wanted in zip(self.m.jump(kind), (*jumps[kind], *rings[kind]), strict=True):
                    self.assertAlmostEqual(got, wanted, delta=6e-5)
        self.assertEqual(self.m.jump(NANA), self.m.jump(POPO))
        for kind in MULTI:
            for jump in range(5):
                with self.subTest(kind=kind, jump=jump):
                    for got, wanted in zip(self.m.jump(kind, jump), (*multis[kind][jump], 0, 0, 0), strict=True):
                        self.assertAlmostEqual(got, wanted, delta=6e-5)

    def test_the_rings_by_hand(self):
        """Fox's spawn after his first frame: 3.68 * 1.2 less a frame of 0.23 gravity up, and 0.8
        and its drift over. Captain Falcon's script waits for its frame 2, his third: 3.1 * 0.9
        less 0.13 each frame. Kirby's and Jigglypuff's jumps spawn none."""
        self.assertAlmostEqual(self.m.jump(FOX)[2], 3.68 * 1.2 - .23, delta=.001)
        self.assertAlmostEqual(self.m.jump(2)[2], 3 * 3.1 * .9 - .13 * 6, delta=.001)
        for kind in MULTI:
            for jump in range(5):
                self.assertEqual(self.m.jump(kind, jump)[2:], (0, 0, 0))

    def test_the_paths_back_are_the_iso_s(self):
        """Each jump's points out from under the stage are the ISO's, to the hundredth and tenth
        they're stored in, and end where the jump drifts to, but for the kinds that would turn
        around, which start slower."""
        _, _, _, _, backs = measured()
        for kind in CAST:
            for jump, path in enumerate(backs[kind]):
                with self.subTest(kind=kind, jump=jump):
                    got = self.m.back(kind, jump)
                    for (out, up, top, side), wanted in zip(got, path, strict=True):
                        self.assertAlmostEqual(out / 100, wanted[0], delta=.0051)
                        self.assertAlmostEqual(up / 100, wanted[1], delta=.0051)
                        self.assertTrue(0 <= top / 10 - wanted[2] < .1001 and 0 <= side / 10 - wanted[3] < .1001)
                    drift = self.m.jump(kind, jump)[1]
                    if kind in (*MULTI, YOSHI):
                        self.assertLess(got[-1][0] / 100, drift)
                    elif kind != NESS:  # His goes back with its own animation.
                        self.assertAlmostEqual(got[-1][0] / 100, drift, delta=.0051)

    def test_a_basic_double_jump_rises_as_double_jump_rise(self):
        """The double jumps that don't rise with their animation rise as jump_lines.h's
        DoubleJumpRise works it out from the fighter's attributes."""
        for kind in CAST:
            if kind in jr.ANIMATED or kind in MULTI:
                continue
            with self.subTest(kind=kind):
                self.m.attrs(kind)
                self.assertAlmostEqual(self.m.jump(kind)[0], from_bits(self.m.fn("TestRise")), delta=1e-4)

    def test_the_drift_is_one_frame_past_the_peak_s(self):
        """The first frame it can grab is the first after its peak that moves it down, so each
        jump drifts a frame more than jump_lines.h's JumpReach: by hand, Fox's 0.83 and Marth's
        0.9 more, their air speeds, and every basic one by at most its air speed. Link's and
        Ganondorf's stop at the top to within a rounding error, too little to move them down,
        so it's two frames."""
        reach, multi = jump_reach()
        for kind in CAST:
            with self.subTest(kind=kind):
                more = self.m.jump(kind)[1] - reach[kind]
                self.assertGreater(more, 0)
                if kind not in jr.ANIMATED and kind not in MULTI:
                    frames = 2 if kind in (LINK, GANONDORF) else 1
                    self.assertLessEqual(more, frames * iso_data()[kind]["attrs"]["drift_max"] + .001)
                    self.assertGreater(more, (frames - 1) * iso_data()[kind]["attrs"]["drift_max"])
        self.assertAlmostEqual(self.m.jump(FOX)[1] - reach[FOX], .83, delta=.001)
        self.assertAlmostEqual(self.m.jump(MARTH)[1] - reach[MARTH], .9, delta=.001)
        for kind in MULTI:
            for jump in range(5):
                with self.subTest(kind=kind, jump=jump):
                    self.assertGreater(self.m.jump(kind, jump)[1], multi[kind][jump])

    def test_samus_rises_as_her_jump_lines_say(self):
        """docs/JUMP-LINES.md works her double jump out by hand: 28 * 1.89 - 0.066 * 406."""
        self.assertAlmostEqual(self.m.jump(13)[0], 26.124, delta=.001)

    def test_kirby_and_jigglypuff_jumps_past_their_fifth_are_their_fifth(self):
        for kind in MULTI:
            self.assertEqual(self.m.jump(kind, -1), self.m.jump(kind, 0))
            self.assertEqual(self.m.jump(kind, 9), self.m.jump(kind, 4))
        self.assertEqual(self.m.jump(FOX, 3), self.m.jump(FOX, 0))  # Everyone else has one.

    def test_no_jump_past_the_cast(self):
        self.assertIsNone(self.m.jump(ROY + 1))
        self.assertIsNone(self.m.jump(-1))


class StageTests(Case):
    def test_both_ledges_of_every_legal_stage_and_stadium_form(self):
        """The ends of the floors Up-B Sweetspot's table names, which the game's ledge lookup
        returns, and no others: not Stadium's base floor where it meets the main one or runs into
        Rock's rock, nor Yoshi's Story's Randall. Rock's rock has one of its own."""
        ids = ledge_lines()
        for filename, stage_id, form in LEGAL:
            with self.subTest(stage=filename, form=form):
                lines = stage(filename, hr.STADIUM_FORMS[form] if form else None)
                self.m = Machine()
                self.m.stage(lines, stage_id)
                wanted = ledges_of(lines, *ids[stage_id])
                if form == 'rock':
                    x, y = floor_end(lines, ROCK_LEDGE, False)
                    wanted.append((x, y, f32(lines[ROCK_LEDGE][1]), -1))
                    self.assertEqual((x, y), (-74.75, 69))
                self.assertLedges(self.m.ledges(), wanted)

    def test_brinstar_s_two_ledges(self):
        """Under Fire's stage, which no table names: the main floor's ends, by hand at -52.77
        and 56.31, the right one lower, as its floor slopes down there."""
        lines = stage('GrZe.dat')
        self.m.stage(lines, self.m.info(INFO_ZEBES))
        got = self.m.ledges()
        self.assertLedges(got, ledges_of(lines, *BRINSTAR))
        (left, _, left_bottom, _), (right, _, right_bottom, _) = sorted(got, key=lambda l: l[3])
        self.assertAlmostEqual(left, -52.77, delta=.01)
        self.assertAlmostEqual(right, 56.31, delta=.01)
        self.assertLess(right_bottom, left_bottom)

    def test_a_box_s_two_ledges(self):
        self.m.stage(box(-50, -20, 50, 0))
        self.assertLedges(self.m.ledges(), [(-50, 0, 0, -1), (50, 0, 0, 1)])

    def test_only_an_enabled_ledge_flagged_floor_that_isn_t_empty(self):
        for how in (0, OFF | LEDGE, EMPTY | LEDGE):
            with self.subTest(how=how):
                self.m.stage(box(-50, -20, 50, 0, how))
                self.assertEqual(self.m.ledges(), [])
        self.m.stage([(-50, 0, -50, 20, LEFT | LEDGE, -1, -1)])  # A wall with the flag.
        self.assertEqual(self.m.ledges(), [])

    def test_the_end_of_the_floor_the_ledge_line_is_part_of(self):
        """A floor in three lines, its ends' lines flagged: the game walks to each end. A flagged
        line more than 5 from the end has none, and one 5 or less from it, its own."""
        lines = [(-50, 0, -46, 0, FLOOR, -1, 1), (-46, 0, 46, 0, FLOOR, 0, 2), (46, 0, 50, -1, FLOOR, 1, -1)]
        for flagged, wanted in (((0, 2), [(-50, 0, 0, -1), (50, -1, -1, 1)]), ((1,), [(-50, 0, 0, -1), (50, -1, 0, 1)]),
                                ((2,), [(50, -1, -1, 1)]), ((0,), [(-50, 0, 0, -1)])):
            with self.subTest(flagged=flagged):
                self.m.stage([(*l[:4], l[4] | LEDGE * (i in flagged), *l[5:]) for i, l in enumerate(lines)])
                self.assertLedges(self.m.ledges(), wanted)
        wide = [(-50, 0, -45, 0, FLOOR, -1, 1), (-45, 0, 45, 0, FLOOR | LEDGE, 0, 2), (45, 0, 50, 0, FLOOR, 1, -1)]
        self.m.stage(wide)  # 5 from each end: mpColl_80044164 wants under 5.
        self.assertEqual(self.m.ledges(), [])

    def test_the_walk_stops_at_a_line_that_isn_t_a_floor(self):
        lines = [(-60, -10, -50, 0, LEFT, -1, 1), (-50, 0, 50, 0, FLOOR | LEDGE, 0, 2), (50, 0, 60, -10, RIGHT, 1, -1)]
        self.m.stage(lines)
        self.assertLedges(self.m.ledges(), [(-50, 0, 0, -1), (50, 0, 0, 1)])

    def test_a_floor_whose_neighbors_loop_still_ends(self):
        lines = [(-50, 0, 0, 0, FLOOR | LEDGE, 1, 1), (0, 0, 50, 0, FLOOR | LEDGE, 0, 0)]
        self.m.stage(lines)
        self.assertLessEqual(len(self.m.ledges()), 4)

    def test_a_floor_just_outside_buries_the_ledge(self):
        """Ledge_Find's test: an enabled floor 2 outside the end, within 5 over or under it, even
        a lone one."""
        for outside, wanted in (((50, 3, 80, 3, FLOOR), False), ((50, -4.9, 80, -4.9, FLOOR), False),
                                ((50, -5.5, 80, -5.5, FLOOR), True), ((52.5, 0, 80, 0, FLOOR), True),
                                ((50, 0, 80, 0, FLOOR | OFF), True), ((50, 0, 80, 0, FLOOR | EMPTY), True),
                                ((80, 0, 50, 0, FLOOR), False)):
            with self.subTest(outside=outside):
                self.m.stage(box(-50, -20, 50, 0) + [(*outside, -1, -1)])
                got = self.m.ledges()
                self.assertIn((-50, 0, 0, -1), got)
                self.assertEqual((50, 0, 0, 1) in got, wanted)

    def test_the_stage_s_inside_just_outside_buries_the_ledge(self):
        """A solid box beside the end that's over 5 higher, the floor stepping up into it, as
        Rock's rock's top steps up: 1 under and 2 outside the end is inside it. A box over
        that point, a platform's top or a disabled box isn't. A lone line over it counts as a
        solid's top, unless it's Yoshi's Story's Randall."""
        for beside, stage_id, wanted in (
                (box(50, -10, 80, 6), GRKINDEXT_BATTLE, False), (box(50, 2, 80, 10), GRKINDEXT_BATTLE, True),
                (box(52.5, -10, 80, 6), GRKINDEXT_BATTLE, True), (box(50, -10, 80, 6, PLATFORM), GRKINDEXT_BATTLE, True),
                ([(*l[:4], l[4] | OFF, *l[5:]) for l in box(50, -10, 80, 6)], GRKINDEXT_BATTLE, True),
                ([(50, 7, 80, 7, FLOOR, -1, -1)], GRKINDEXT_BATTLE, False),
                ([(50, 7, 80, 7, FLOOR, -1, -1)], GRKINDEXT_STORY, True)):
            with self.subTest(beside=beside[0], stage=stage_id):
                self.m.stage(beside[:1] + box(-50, -20, 50, 0) + beside[1:], stage_id)
                got = self.m.ledges()
                self.assertIn((-50, 0, 0, -1), got)
                self.assertEqual((50, 0, 0, 1) in got, wanted)
        # The way the rock's top meets it: a ledge onto a higher floor, the wall between them up.
        self.m.stage([(-20, 0, 0, 0, FLOOR | LEDGE, -1, 1), (0, 0, 0, 10, LEFT, 0, 2), (0, 10, 20, 10, FLOOR, 1, -1),
                      (20, 10, 20, -20, RIGHT, -1, -1), (20, -20, -20, -20, CEIL, -1, -1),
                      (-20, -20, -20, 0, LEFT, -1, -1)])
        self.assertLedges(self.m.ledges(), [(-20, 0, 0, -1)])

    def test_randall_has_none_on_yoshi_s_story(self):
        """Line 0 there circles the stage (hop_reach.h's HOP_RANDALL); the same line elsewhere is
        a ledge."""
        cloud = [(-10, -40, 10, -40, FLOOR | LEDGE, -1, -1)]  # Under the stage.
        self.m.stage(cloud + box(-50, -20, 50, 0), GRKINDEXT_STORY)
        self.assertLedges(self.m.ledges(), [(-50, 0, 0, -1), (50, 0, 0, 1)])
        self.m.stage(cloud + box(-50, -20, 50, 0), GRKINDEXT_BATTLE)
        self.assertEqual(len(self.m.ledges()), 4)

    def test_two_ledge_lines_at_one_end_are_one_at_the_lower_bottom(self):
        lines = [(-48, 0, 50, 0, FLOOR | LEDGE, 1, -1), (-50, -2, -48, 0, FLOOR | LEDGE, -1, 0)]
        self.m.stage(lines)
        self.assertLedges(self.m.ledges(), [(-50, -2, -2, -1), (50, 0, 0, 1)])

    def test_a_sloped_ledge_line_s_lowest_point(self):
        """Yoshi's Story's slopes down to its ledges; this one slopes up to it, so the grab box
        reaches the line lower than the ledge."""
        self.m.stage([(-50, 2, 50, -1, FLOOR | LEDGE, -1, -1)])
        self.assertLedges(self.m.ledges(), [(-50, 2, -1, -1), (50, -1, -1, 1)])

    def test_at_most_max(self):
        lines = [l for i in range(8) for l in box(i * 100, -20, i * 100 + 50, 0)]
        self.m.stage(lines)
        self.assertEqual(len(self.m.ledges()), 16)
        self.assertEqual(len(self.m.ledges(5)), 5)

    def test_none_without_collision(self):
        for which in range(3):
            with self.subTest(which=which):
                self.m = Machine()
                self.m.stage(box(-50, -20, 50, 0))
                self.m.fn("TestNoCollision", which)
                self.assertEqual(self.m.ledges(), [])


class SpanTests(Case):
    def test_fox_on_final_destination_by_hand(self):
        """His rings 53.52 under the ledge: his feet 57.70 under it (his rise of 40.204 and his
        box's top 17.5 over his feet) and the rings 4.186 up from there. From it out 26.81: his
        drift of 16.69 and his box's 11, less the 0.88 the rings are already over."""
        self.m.stage(stage('GrNLa.dat'), GRKINDEXT_FD)
        ledges = self.m.ledges()
        self.m.fighter(FOX)
        for i, (x, _, bottom, out) in enumerate(ledges):
            left, total, y, jump = self.m.span(i)
            self.assertAlmostEqual(y, bottom - 53.518, delta=.001)
            outer = left if out < 0 else left + total
            self.assertAlmostEqual(outer, x + out * 26.81, delta=.001)
            self.assertEqual(jump, 0)
            inner = (x - (left if out > 0 else left + total)) * out
            self.assertTrue(3 < inner < 15.81, inner)  # In under the stage, but not through its lip.

    def test_every_kind_s_span_from_the_table_and_its_own_box(self):
        self.m.stage(box(-50, -20, 50, -3) + [(-80, 20, -70, 25, FLOOR | LEDGE, -1, -1)])
        ledges = self.m.ledges()
        for kind in CAST:
            with self.subTest(kind=kind):
                grab = measured()[2][kind]
                self.m.fighter(kind, 0, grab)
                for i, ledge in enumerate(ledges):
                    jump = self.m.jump(kind)
                    room = self.m.inside(i, kind, feet(ledge, jump, grab))
                    got, wanted = self.m.span(i), mirror_span(ledge, jump, grab, 0, room)
                    self.assertEqual(got[3], wanted[3])
                    for a, b in zip(got[:3], wanted[:3]):
                        self.assertAlmostEqual(a, b, delta=.001)

    def test_the_box_is_the_fighter_s_live_one(self):
        self.m.stage(box(-50, -200, 50, 0))
        self.m.ledges()
        self.m.fighter(MARIO, 0, (10, 4, 6))  # Its top 7 over the feet.
        left, total, y, _ = self.m.span(1)
        rise, drift, ring, ring_out, _ = self.m.jump(MARIO)
        self.assertAlmostEqual(y, -7 - rise + ring, delta=.0005)
        self.assertAlmostEqual(left, 50, delta=.0005)  # Down the side of a deep stage, nothing's under it.
        self.assertAlmostEqual(total, drift + 10 - ring_out, delta=.0005)

    def test_kirby_and_jigglypuff_s_next_jump(self):
        """JumpLines_NextJump: the first in the air on the ground, after a ground jump or off a
        ledge; then each one after."""
        self.m.stage(box(-50, -20, 50, 0))
        ledges = self.m.ledges()
        for kind in MULTI:
            for used, jump in ((0, 0), (1, 0), (2, 1), (3, 2), (5, 4), (6, 4)):
                with self.subTest(kind=kind, used=used):
                    self.m.fighter(kind, used)
                    self.assertEqual(self.m.fn("TestNextJump"), jump)
                    grab, own = measured()[2][kind], self.m.jump(kind, jump)
                    room = self.m.inside(0, kind, feet(ledges[0], own, grab), jump)
                    wanted = mirror_span(ledges[0], own, grab, jump, room)
                    got = self.m.span(0)
                    self.assertEqual(got[3], jump)
                    for a, b in zip(got[:3], wanted[:3]):
                        self.assertAlmostEqual(a, b, delta=.001)
        self.m.fighter(FOX, 1)
        self.assertEqual(self.m.span(0)[3], 0)

    def test_no_span_past_the_cast(self):
        self.m.stage(box(-50, -20, 50, 0))
        self.m.ledges()
        self.m.fighter(ROY + 1)
        self.assertIsNone(self.m.span(0))


class MarkTests(Case):
    """The short line at the ledge: where your Double Jump Height line is as you jump."""
    def test_fox_and_marth_on_final_destination_by_hand(self):
        """Marth's top at his double jump's peak is 41.67 over where he jumped, and his feet are his
        rise of 25.188 and his box's top of 22.5 under the ledge, so 6.018 under it. Fox's line is
        his laser, 9.5471 over his feet at the peak, whose box tops out 17.5 over them: 7.953 under."""
        self.m.stage(stage('GrNLa.dat'), GRKINDEXT_FD)
        ledges = self.m.ledges()
        for kind, under, width in ((MARTH, 6.018, 12), (FOX, 7.953, 11)):
            self.m.fighter(kind)
            for i, (x, _, bottom, out) in enumerate(ledges):
                left, total, y, jump = self.m.mark(i)
                self.assertAlmostEqual(y, bottom - under, delta=.001)
                self.assertAlmostEqual(left, x if out > 0 else x - width, delta=.001)
                self.assertEqual((total, jump), (width, 0))

    def test_it_is_double_jump_height_s_line_from_the_sweetspot_for_every_kind(self):
        self.m.stage(box(-50, -20, 50, -3))
        ledges = self.m.ledges()
        for kind in CAST:
            for jump in range(5 if kind in MULTI else 1):
                with self.subTest(kind=kind, jump=jump):
                    self.m.attrs(kind)
                    self.m.fighter(kind, jump + 1)
                    grab = measured()[2][kind]
                    for i, ledge in enumerate(ledges):
                        y = feet(ledge, self.m.jump(kind, jump), grab)
                        got = self.m.mark(i)
                        self.assertAlmostEqual(got[2], from_bits(self.m.fn("TestDoubleJumpLine", bits(y))), delta=.001)
                        self.assertEqual(got[3], jump)

    def test_your_line_reaches_the_mark_from_anywhere_on_the_line_out(self):
        """Double Jump Height's line goes as far as the jump drifts by its peak, so from the far end
        of the line under the ledge it still gets within a frame or two's drift of the mark."""
        self.m.stage(box(-50, -200, 50, 0))
        self.m.ledges()
        reach, _ = jump_reach()
        for kind in CAST:
            with self.subTest(kind=kind):
                self.m.fighter(kind)
                left, total, _, _ = self.m.span(1)
                start = left + total - self.m.jump(kind)[3]  # From the rings back to where it jumped.
                mark = self.m.mark(1)
                self.assertLess(start - reach[kind] - (mark[0] + mark[1]), 2.5)

    def test_the_recovery_sweetspots_have_the_same_mark(self):
        """Their table's second double jump row, in tenths, for a first jump."""
        text = (ROOT / "src/recovery_spots.h").read_text(encoding="utf-8")
        rows = re.findall(r"\{SPOT_(\w+), \d, (-?\d+), (-?\d+), (-?\d+), (-?\d+)\}", text)
        first = [int(n) for n in re.findall(r"\d+", re.search(r"Recovery_First\[FTKIND_ROY \+ 2\] = \{(.*?)\}", text, re.S).group(1))]
        self.m.stage(box(-50, -20, 50, 0))
        self.m.ledges()
        for kind in CAST:
            if kind == 11:  # Nana has none of her own.
                continue
            with self.subTest(kind=kind):
                self.m.attrs(kind)
                self.m.fighter(kind)
                left, total, y, _ = self.m.mark(1)
                _, mark = [[int(n) for n in row[1:]] for row in rows[first[kind]:first[kind + 1]] if row[0] == "DOUBLE_JUMP"]
                for got, want in zip(mark, (left - 50, y, left + total - 50, y)):
                    self.assertAlmostEqual(got / 10, want, delta=.0501)

    def test_no_mark_past_the_cast(self):
        self.m.stage(box(-50, -20, 50, 0))
        self.m.ledges()
        self.m.fighter(ROY + 1)
        self.assertIsNone(self.m.mark(0))


class InsideTests(Case):
    """How far in under the stage a jump can start and still drift out to the ledge."""
    def test_nothing_under_the_ledge_is_the_whole_drift(self):
        """A stage as thin as a line, with nothing to be in the way but its floor."""
        self.m.stage([(-50, 0, 50, 0, FLOOR | LEDGE, -1, -1)])
        self.m.ledges()
        for i in range(2):
            self.assertAlmostEqual(self.m.inside(i, FOX, -57.7), 16.69, delta=.01)
            self.assertAlmostEqual(self.m.inside(i, KIRBY, -36.5, 4), 6.9, delta=.01)

    def test_a_wall_straight_down_leaves_none(self):
        self.m.stage(box(-50, -200, 50, 0))
        self.m.ledges()
        for kind in CAST:
            self.assertEqual([self.m.inside(i, kind, -60) for i in range(2)], [0, 0])

    def test_a_platform_or_a_line_that_s_off_is_never_in_the_way(self):
        for how in (PLATFORM, OFF, EMPTY):
            with self.subTest(how=how):
                self.m = Machine()
                self.m.stage([(-50, 0, 50, 0, FLOOR | LEDGE, -1, -1), (50, -80, 50, -1, RIGHT | how, -1, -1)])
                self.m.ledges()
                self.assertAlmostEqual(self.m.inside(1, FOX, -57.7), 16.69, delta=.01)

    def test_a_wall_well_outside_the_ledge_isn_t_in_the_way(self):
        self.m.stage([(-50, 0, 50, 0, FLOOR | LEDGE, -1, -1), (60, -80, 60, -1, RIGHT, -1, -1)])
        self.m.ledges()
        self.assertAlmostEqual(self.m.inside(1, FOX, -57.7), 16.69, delta=.01)

    def test_a_lip_by_hand(self):
        """A stage 12 thick. Fox's head is what meets it first, so he has to have drifted out
        that far by when it gets there, and be clear of it at every height after."""
        lines = box(-50, -12, 50, 0)
        self.m.stage(lines)
        ledge = self.m.ledges()[1]
        got = self.m.inside(1, FOX, -57.7)
        path = frames_back(FOX)
        first = next(out for out, up, top, _ in path if -57.7 + up + top >= -12)
        self.assertLessEqual(got, first + .5)
        self.assertGreater(got, first - 5)
        self.assertAlmostEqual(got, inside(lines, ledge, path, -57.7), delta=.75)

    def test_every_kind_on_every_stage_is_the_frame_by_frame_reference_s(self):
        """Eight points and nine heights against every frame at 33 heights: never more than 1 too
        far in, and (since each point has the widest the body gets around it) up to 3 short."""
        most = 0
        for filename, stage_id, form in LEGAL + [('GrZe.dat', GRKINDEXT_BATTLE, None)]:
            lines = stage(filename, hr.STADIUM_FORMS[form] if form else None)
            self.m = Machine()
            self.m.stage(lines, stage_id)
            solid = [l for i, l in enumerate(lines) if not (stage_id == GRKINDEXT_STORY and i == 0)]
            ledges = self.m.ledges()
            for kind in CAST:
                if kind == NANA:
                    continue
                for i, ledge in enumerate(ledges):
                    for jump in range(5 if kind in MULTI else 1):
                        with self.subTest(stage=filename, form=form, kind=kind, ledge=i, jump=jump):
                            y = feet(ledge, self.m.jump(kind, jump), measured()[2][kind])
                            got = self.m.inside(i, kind, y, jump)
                            wanted = inside(solid, ledge, frames_back(kind, jump), y)
                            self.assertLess(got - wanted, 1)
                            self.assertGreater(got - wanted, -3)
            for x, y, _, out in ledges:
                near = sum(1 for l in solid if not l[4] & (PLATFORM | OFF | EMPTY) and l[1] != l[3] and
                           max((x - l[0]) * out, (x - l[2]) * out) > -5 and min((x - l[0]) * out, (x - l[2]) * out) < 77)
                most = max(most, near)
        self.assertLess(most, self.m.info(INFO_BACK_LINES))

    def test_randall_is_never_in_the_way(self):
        lines = [(-50, -30, -50, -1, LEFT, -1, -1), (-40, 0, 50, 0, FLOOR | LEDGE, -1, -1)]
        self.m.stage(lines, GRKINDEXT_STORY)
        self.m.ledges()
        self.assertAlmostEqual(self.m.inside(1, FOX, -57.7), 16.69, delta=.01)
        lines[0] = (50, -30, 50, -1, RIGHT, -1, -1)
        self.m.stage(lines, GRKINDEXT_STORY)
        self.assertAlmostEqual(self.m.inside(1, FOX, -57.7), 16.69, delta=.01)
        self.m.stage(lines, GRKINDEXT_BATTLE)
        self.assertLess(self.m.inside(1, FOX, -57.7), 10)


class DrawTests(Case):
    def spans(self):
        """Each ledge's line, then the mark at it."""
        return [s for i in range(len(self.m.ledges_found)) for s in (self.m.span(i), self.m.mark(i))]

    def setup(self, lines, kind=FOX, used=0, stage_id=GRKINDEXT_BATTLE):
        self.m.stage(lines, stage_id)
        self.m.ledges_found = self.m.ledges()
        self.m.fighter(kind, used)

    def test_dotted_in_the_double_jump_lines_color_lightened_behind_the_fighters(self):
        """One GX_LINES batch, 2 pixels wide, no depth test, each line in its jump's dots fitted
        to its ends, in the Hop Peak Lines' highest double jump's light shade."""
        self.setup(stage('GrNLa.dat'), stage_id=GRKINDEXT_FD)
        for color in (RED, 4, 13):
            with self.subTest(color=color):
                starts, vertices = self.m.draw(color)
                wanted = dots(self.spans(), color)
                self.assertEqual(starts, [(len(wanted), GX_LINES, LINE_WIDTH, 1)])
                self.assertVertices(vertices, wanted)
                self.assertEqual(vertices[0][3], shaded(color, hr.LIGHT))
                # Fitted: a dot at each end of each line.
                for left, total, _, _ in self.spans():
                    self.assertTrue(any(abs(v[0] - left) < .002 for v in vertices))
                    self.assertTrue(any(abs(v[0] - (left + total)) < .002 for v in vertices))

    def test_an_unknown_color_is_the_default_red(self):
        self.setup(box(-50, -20, 50, 0))
        for color in (-1, len(LINE_COLORS), 99):
            with self.subTest(color=color):
                _, vertices = self.m.draw(color)
                self.assertVertices(vertices, dots(self.spans(), RED))

    def test_five_lines_a_batch(self):
        """Three floors, six ledges, a line and a mark at each: batches of 5, 5 and 2."""
        self.setup([l for i in range(3) for l in box(i * 100, -20, i * 100 + 50, 0)])
        starts, vertices = self.m.draw()
        spans = self.spans()
        batches = [dots(spans[at:at + 5], RED) for at in (0, 5, 10)]
        self.assertEqual(starts, [(len(b), GX_LINES, LINE_WIDTH, 1) for b in batches])
        self.assertVertices(vertices, [v for b in batches for v in b])

    def test_kirby_s_later_jumps_in_their_own_dots_lower(self):
        self.setup(box(-50, -20, 50, 0), KIRBY)
        ys = []
        for used, jump in ((1, 0), (2, 1), (3, 2), (4, 3), (5, 4)):
            with self.subTest(used=used):
                self.m.fighter(KIRBY, used)
                _, vertices = self.m.draw()
                spans = self.spans()
                self.assertEqual({s[3] for s in spans}, {jump})
                self.assertVertices(vertices, dots(spans, RED))
                ys.append(spans[0][2])
        # Each jump rises less, so the line is higher: you can start closer under the ledge.
        self.assertEqual(ys[1:], sorted(ys[1:]))
        self.assertLess(ys[0], ys[-1])

    def test_nothing_without_ledges_or_past_the_cast(self):
        self.setup(box(-50, -20, 50, 0, 0))
        self.assertEqual(self.m.draw(), ([], []))
        self.setup(box(-50, -20, 50, 0), ROY + 1)
        self.assertEqual(self.m.draw(), ([], []))


if __name__ == "__main__":
    unittest.main()
