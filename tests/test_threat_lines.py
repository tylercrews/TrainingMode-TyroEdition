"""Threat Range Lines: each fighter's dash, hops and platform drop, on every floor they reach,
in a run its short hop, double jump and wavedash, and in a dash its short hop, full hop and
wavedash following it and its dash line reaching back from it and ahead to where the dash ends.
Past each end of a wavedash, how far its slide goes on.

python tests/test_threat_lines.py -v
Builds tests/threat_lines_probe.c, which includes the production
src/stage_overlay_game.c, and runs it as PowerPC code. The fighters (with their
attributes from melee.iso), the stage's floor lines, PlCo's drop speed, the
settings and the savestate restore serial are fixtures, and the GX FIFO writes
are recorded, so this checks what the overlay asks the GPU to draw, not the
picture. Mirror (below) replays src/threat_lines.h's plan and lines in Python
with scripts/threat_ranges.py's fly() and run_reach(): every draw is checked
against it vertex by vertex, and the hand-written tests check what the lines
mean. It also checks the header's table and docs/THREAT-RANGE-LINES.md against
the script, the flights (standing and in a run) against the script's bit for
bit, and the hops' ECB shortcut against the script's full per-frame model. It
needs melee.iso at the repo root.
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
from unicorn import UC_HOOK_MEM_WRITE
from test_score_storage import NativeMachine

ELF = ROOT / "build/threat-lines-test.elf"
ISO = ROOT / "melee.iso"
HEADER = ROOT / "src/threat_lines.h"
DOC = ROOT / "docs/THREAT-RANGE-LINES.md"
FIFO = 0xCC008000
GX_LINES = 0xA8
FLAG, COUNT, WIDTH, REBIRTHWAIT, ROY, ALPHA, BLAST_ZONES, LIVE, FLAG_YOU, FLOORS = range(10)
GROUND_INDEX, ATTR, GROUND_SPEED, OUTLINE_WIDTH, FLAG_TEAM, LINE_FLAG, LINE_FLAG_LAST = 29, 30, 31, 32, 33, 34, 35
DRIFT_FLAG, DRIFT_ALPHA = 36, 37
DASH, SH, FH, DROP, DJ, WD, DRIFT = range(7)
LINES = 7
# Every line that's drawn (THREAT_LINES_ALL), and each one's On/Off row: its bit in TestSet 6's
# mask of the rows that are Off, from TM_FLAG_THREAT_DASH's (Dash, Short Hop, Full Hop, Wavedash,
# Drop), then the drift's.
ALL_LINES = frozenset((DASH, SH, FH, WD, DROP, DRIFT))
LINE_ROW = {DASH: 0, SH: 1, FH: 2, WD: 3, DROP: 4, DRIFT: 5}
SH_FAR, SH_NEAR, FH_FAR, FH_NEAR, DROP_FAR = range(5)
# The OSD palette (OSD_PaletteColor): Teal, Sky Blue, Gray, Blue, Red, Lavender, Yellow, the line
# colors' defaults (ThreatColors).
PALETTE = [0x00B4A0, 0x78C8FF, 0xA0A0A0, 0x4691FF, 0xFF4646, 0xC8A0FF, 0xFFF000]
# The line colors (TMLine), by the TestSet line color they're set with, and each line's.
LINE_DOUBLE_JUMP, LINE_FULL_HOP, LINE_SHORT_HOP, LINE_DASH, LINE_WAVEDASH, LINE_DROP, LINE_WAVEDASH_DRIFT = range(7)
LINE_OF = {DASH: LINE_DASH, SH: LINE_SHORT_HOP, FH: LINE_FULL_HOP, DROP: LINE_DROP, DJ: LINE_DOUBLE_JUMP,
           WD: LINE_WAVEDASH, DRIFT: LINE_WAVEDASH_DRIFT}
# The OSD palette's White..Lavender, the line colors' values (osd_style.c).
LINE_COLORS = [0xFFFFFF, 0xFF4646, 0x8DFF6E, 0x4691FF, 0xFFF000, 0x00FFFF, 0xFF50FF, 0xFF9628, 0xFF8CC8,
               0x000000, 0x00B4A0, 0xC8FF32, 0xA0A0A0, 0x78C8FF, 0xC8A0FF]
LINE_ALPHA, FAINT_ALPHA = 230, 170  # THREAT_LINE_ALPHA, and the drift's THREAT_DRIFT_ALPHA, its outline's too.
OUTLINE = (0, 0, 0, LINE_ALPHA)  # ThreatLines_Outline: black at the line's alpha.
FAINT_OUTLINE = (0, 0, 0, FAINT_ALPHA)
REACH = 0.25  # THREAT_OUTLINE_REACH: how far the outline goes past each piece's ends.
BELOW = 0.75  # THREAT_WD_BELOW: how far below its floor the wavedash's line and its drift's are.
OUTLINE_PX, LINE_PX = 36, 18  # THREAT_OUTLINE_WIDTH and THREAT_LINE_WIDTH, GXBegin's line widths.
MARIO, FOX, FALCON, PEACH, POPO, NANA, GANONDORF, GAW, LUIGI = 0, 1, 2, 9, 10, 11, 25, 24, 17
KIRBY, NESS, YOSHI, JIGGLYPUFF, MEWTWO, MARTH = 4, 8, 14, 15, 16, 18
# Whose double jump has no line: their table rows have dj_frames 0.
SPECIAL_DOUBLE_JUMPS = (KIRBY, NESS, PEACH, YOSHI, JIGGLYPUFF, MEWTWO)
# The run flights TestRun gives: the short hop's landings forward, back fast falling and back
# floating, and its apex; the double jump's landings forward and back, and its highest; the
# wavedash forward and back; and the short hop's takeoff (where, how fast forward and back).
RUN_SH, RUN_SH_FAST, RUN_SH_FLOAT, RUN_SH_APEX, RUN_DJ, RUN_DJ_BACK, RUN_DJ_TOP, RUN_WD, RUN_WD_BACK, \
    RUN_TAKEOFF_X, RUN_TAKEOFF_VX, RUN_TAKEOFF_BACK_VX = range(12)
RUN_FULL = 12  # Added to any of them: the full hop's instead of the short hop's.
RUN_STOP, RUN_STOP_BACK = 24, 25  # Where the wavedash's slide stops, forward and back.
# ASID_*: TestInfo gives the build's, which test_the_build_s_constants checks against these.
WAIT, TURN, TURNRUN, DASH_STATE, RUN, RUNDIRECT, RUNBRAKE, KNEEBEND, JUMPF = 14, 18, 19, 20, 21, 22, 23, 24, 25
FALL, LANDING, LANDINGFALLSPECIAL, ATTACKDASH, LANDINGAIRN, LANDINGAIRLW = 29, 42, 43, 50, 70, 74
DAMAGEFALL, DAMAGEHI1, DAMAGEFLYROLL, DAMAGESCREW, DAMAGESCREWAIR, PASSIVE, PASSIVECEIL = 38, 75, 91, 156, 157, 199, 204
# A stage line: (x0, y0, x1, y1, how, line_prev, line_next). how: a floor, a platform, disabled
# in its flags, or switched off (GrColl_CheckIfLineEnabled says no).
FLOOR, PLATFORM, DISABLED, OFF = 1, 2, 4, 8
TOP = 2 * 27.2
# Battlefield-like: the main floor in two connected halves between its walls, the side
# platforms and the top one.
STAGE = [
    (-68.4, 0, 0, 0, FLOOR, 2, 1),
    (0, 0, 68.4, 0, FLOOR, 0, 3),
    (-68.4, -30, -68.4, 0, 0, -1, 0),
    (68.4, 0, 68.4, -30, 0, 1, -1),
    (-57.6, 27.2, -20, 27.2, FLOOR | PLATFORM, -1, -1),
    (20, 27.2, 57.6, 27.2, FLOOR | PLATFORM, -1, -1),
    (-18.8, TOP, 18.8, TOP, FLOOR | PLATFORM, -1, -1),
]
LEFT_PLATFORM, RIGHT_PLATFORM, TOP_PLATFORM = 4, 5, 6
# One flat floor and nothing over it, where every line is whole.
FLAT = [(-200, 0, 200, 0, FLOOR, -1, -1)]


def build():
    compiler = Path("C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe")
    subprocess.run([
        str(compiler) if compiler.exists() else "powerpc-eabi-gcc", "-O2", "-w",
        "-ffreestanding", "-fno-builtin", "-msdata=none", "-mcpu=750", "-nostdlib",
        "-Wl,-Ttext=0x80600000,-e,TestInit,--unresolved-symbols=ignore-all",
        "tests/threat_lines_probe.c", "-o", str(ELF)
    ], cwd=ROOT, check=True)


def bits(value):
    return struct.unpack(">I", struct.pack(">f", value))[0]


def f32(word):
    return struct.unpack(">f", struct.pack(">I", word & 0xFFFFFFFF))[0]


def single(value):
    return f32(bits(value))


def signed(word):
    return word - (1 << 32) if word >> 31 else word


def header_table():
    """src/threat_lines.h's rows: [(name, [ThreatChar's eight values])], by internal kind."""
    text = HEADER.read_text()
    number = r'(-?[\d.]+(?:e-?\d+)?)f'
    rows = re.findall(r'\{' + ', '.join([number] * 8) + r'\}, // (.+)', text)
    return [(name, [float(v) for v in values]) for *values, name in rows]


def premultiplied(rgb, alpha=LINE_ALPHA):
    return tuple(c * alpha // 255 for c in (rgb >> 16, rgb >> 8 & 255, rgb & 255)) + (alpha,)


def alpha_of(line):
    return FAINT_ALPHA if line == DRIFT else LINE_ALPHA


def color(line):
    return premultiplied(PALETTE[line], alpha_of(line))


ISO_DATA = None


def iso_data():
    """(threat_ranges.measure()'s rows, PlCo's common values), read once."""
    global ISO_DATA
    if ISO_DATA is None:
        import threat_ranges as tr
        with open(ISO, "rb") as iso:
            ISO_DATA = tr.measure(iso), tr.read_common(iso)
    return ISO_DATA


class Mirror:
    """src/threat_lines.h's ThreatLines_Plan and ThreatLines_Emit in Python, in single
    precision, on a stage of STAGE-style lines. common: PlCo's values (read_common()), which a
    run's lines use."""

    def __init__(self, stage, pass_vy, common=None):
        import threat_ranges as tr
        self.tr = tr
        self.stage = stage
        self.pass_vy = pass_vy
        self.common = common
        self.table = [dict(zip(tr.TABLE, [single(v) for v in values])) for _, values in header_table()]

    def ends(self, i):
        """ThreatLines_Line: an enabled floor line's ends, left first, or None."""
        if not 0 <= i < len(self.stage):
            return None
        x0, y0, x1, y1, how, _, _ = self.stage[i]
        if not how & FLOOR or how & (DISABLED | OFF):
            return None
        a, b = (single(x0), single(y0)), (single(x1), single(y1))
        if a[0] > b[0]:
            a, b = b, a
        return (a, b) if single(b[0] - a[0]) >= single(0.01) else None

    def chain(self, i):
        lowest = i
        for way in (0, 1):
            at = i
            for _ in range(64):
                if self.ends(at) is None:
                    break
                lowest = min(lowest, at)
                at = self.stage[at][6 if way else 5]
                if at == i:
                    break
        return lowest

    def plan(self, kind, attrs, anchor):
        row = self.table[kind]
        stood = self.ends(anchor["line"])
        mine = self.chain(anchor["line"]) if stood else -1
        floors = []
        for i in range(len(self.stage)):
            if len(floors) >= 32:
                break
            ends = self.ends(i)
            if ends is None:
                continue
            (x0, y0), (x1, y1) = ends
            chain = self.chain(i)
            h = 0.0 if chain == mine else single(single(y0 + y1) * 0.5 - anchor["y"])
            floors.append(dict(x0=x0, y0=y0, x1=x1, y1=y1, h=h, chain=chain, lo=[0.0] * LINES,
                               hi=[0.0] * LINES))
        heights = [f["h"] for f in floors]
        if anchor.get("run") or anchor.get("dash"):
            return self.plan_run(row, attrs, anchor, floors, heights, mine)
        lands, apexes = zip(*(self.tr.fly(attrs, row, flight, heights, self.pass_vy) for flight in range(5)))
        ceiling = [0.0] * LINES
        ceiling[SH], ceiling[FH] = apexes[SH_FAR], apexes[FH_FAR]
        platform = stood is not None and self.stage[anchor["line"]][4] & PLATFORM
        in_place = attrs, self.common or iso_data()[1], 0.0, 1.0
        wavedash, stop = self.tr.wavedash(*in_place), self.tr.wavedash_drift(*in_place)
        for i, f in enumerate(floors):
            if f["chain"] == mine:
                f["hi"][DASH] = row["dash"]
                if wavedash > 0:
                    f["hi"][WD] = wavedash
                    f["lo"][DRIFT], f["hi"][DRIFT] = wavedash, stop
            for line, far_flight, near_flight in ((SH, SH_FAR, SH_NEAR), (FH, FH_FAR, FH_NEAR)):
                far, near = lands[far_flight][i], lands[near_flight][i]
                if far is None:
                    continue
                lo = 0.0 if near is None or near < 0 else near
                if far > lo:
                    f["lo"][line], f["hi"][line] = lo, far
            drop = lands[DROP_FAR][i]
            if platform and f["chain"] != mine and f["h"] < 0 and drop is not None and drop > 0:
                f["hi"][DROP] = drop
        return dict(floors=floors, ceiling=ceiling, drift_back=(0.0, 0.0))

    def plan_run(self, row, attrs, anchor, floors, heights, mine):
        """ThreatLines_PlanRun: a run's lines, or a dash's. A run's double jump (DJ, the
        script's "dj") is commented out there, so it's left out here too: to bring it back,
        put back `second = FH if dash else DJ` and "fh" if dash else "dj" for its reach."""
        dash = anchor.get("dash", False)
        got = self.tr.run_reach(attrs, row, self.common or iso_data()[1], anchor["speed"], heights, dash)
        back, forward = (self.tr.wavedash(attrs, self.common or iso_data()[1], anchor["speed"], way) for way in (-1.0, 1.0))
        ceiling = [0.0] * LINES
        ceiling[SH] = got["ceiling"]["sh"]
        hops = [(SH, got["sh"])]
        if dash:
            ceiling[FH] = got["ceiling"]["fh"]
            hops.append((FH, got["fh"]))
        for i, f in enumerate(floors):
            for line, reaches in hops:
                if reaches[i] is not None:
                    f["lo"][line], f["hi"][line] = reaches[i]
            if f["chain"] == mine:
                if got["wd"] is not None:
                    f["lo"][WD], f["hi"][WD] = got["wd"]
                f["lo"][DRIFT], f["hi"][DRIFT] = forward, got["drift"][1]
                if dash:
                    f["hi"][DASH] = row["dash"]
        return dict(floors=floors, ceiling=ceiling, drift_back=(-back, -got["drift"][0]))

    @staticmethod
    def catches(p, g, f, m):
        return g["chain"] != f["chain"] and g["h"] > f["h"] and g["h"] < p["ceiling"][m]

    @staticmethod
    def floor_y(f, x):
        return f["y0"] + (f["y1"] - f["y0"]) * (x - f["x0"]) / (f["x1"] - f["x0"])

    def stretch(self, p, f, m, s, e, side, start, ticks):
        out = []
        far, near = (e, s) if side > 0 else (s, e)
        below = single(BELOW) if m in (WD, DRIFT) else 0.0
        s, e = max(s, f["x0"]), min(e, f["x1"])
        at = s
        while at < e:
            moved = True
            while moved:
                moved = False
                for g in p["floors"]:
                    if self.catches(p, g, f, m) and g["x0"] <= at < g["x1"]:
                        at, moved = g["x1"], True
            if at >= e:
                break
            nxt = e
            for g in p["floors"]:
                if self.catches(p, g, f, m) and at < g["x0"] < nxt:
                    nxt = g["x0"]
            if not ticks:
                out += [(at, self.floor_y(f, at) - below, m), (nxt, self.floor_y(f, nxt) - below, m)]
            else:
                if far in (at, nxt):
                    y = self.floor_y(f, far) - below
                    out += [(far, y, m), (far, y + 3, m)]
                if start and near in (at, nxt):
                    y = self.floor_y(f, near) - below
                    out += [(near, y, m), (near, y - 1.5, m)]
            at = nxt
        return out

    def emit(self, p, anchor, lines=ALL_LINES):
        """[(x, y, line)]: every line in lines but the dash (the wavedash's drift first, then the
        wavedash, then from the farthest reaching), then their ticks, then the dash's line and its ticks, which
        ThreatLines_Draw draws after every fighter's other lines. A line that's left out changes
        none of the others, so leaving it out here is ThreatLines_Plan not planning it."""
        out = []
        held, eaten, dash = anchor["dir"], anchor["eaten"], anchor.get("dash", False)
        follow = anchor.get("run", False) or dash
        for dash_pass in (False, True):
            for ticks in (False, True):
                for f in p["floors"]:
                    under = {DRIFT: 0, WD: 1}
                    for m in sorted(range(LINES), key=lambda m: (under.get(m, 2), -f["hi"][m])):
                        if (m == DASH) != dash_pass or not f["hi"][m] > f["lo"][m] or m not in lines:
                            continue
                        for side in (-1, 1):
                            near, hi, x = f["lo"][m], f["hi"][m], anchor["x"]
                            start = near > 0 and m != DRIFT
                            if dash_pass:
                                # A dash's line ahead: from the fighter (eaten past where the dash
                                # started) to the dash's end; behind, from the fighter.
                                if dash and side == held:
                                    x, near = anchor.get("dash_x", anchor["x"]), eaten
                            elif m == DRIFT:
                                if follow and side != held:  # Behind, past the wavedash back's end.
                                    near, hi = p["drift_back"]
                            elif follow:
                                if side != held:
                                    continue
                                start = True
                            if near >= hi:
                                continue
                            s, e = (single(x + near), single(x + hi)) if side > 0 else (single(x - hi), single(x - near))
                            out += self.stretch(p, f, m, s, e, side, start, ticks)
        return out


def ground_line(stage, x, y):
    """The floor line under (x, y) in stage, as coll_data.ground_index would be, or -1."""
    mirror = Mirror(stage, 0.0)
    for i in range(len(stage)):
        ends = mirror.ends(i)
        if ends and ends[0][0] <= x <= ends[1][0]:
            f = dict(x0=ends[0][0], y0=ends[0][1], x1=ends[1][0], y1=ends[1][1])
            if abs(Mirror.floor_y(f, x) - y) < 0.01:
                return i
    return -1


def expected(stage, kind, x, y, line=None, held=0, eaten=0.0, speed=None, dash=None, lines=ALL_LINES):
    """[(x, y, line)]: a fighter's lines from (x, y), stood on floor line line (the one under it by
    default), as Mirror draws them: whole, or with speed a run's lines going the way held says (1
    right, -1 left) that fast, or with dash (where it started) a dash's going the way held says at
    speed (0 by default; negative going back), its dash line ahead starting eaten past dash. Only
    the lines in lines (every one by default)."""
    rows, common = iso_data()
    mirror = Mirror(stage, common["pass_vy"], common)
    if line is None:
        line = ground_line(stage, x, y)
    anchor = dict(x=single(x), y=single(y), line=line, dir=held, eaten=single(eaten),
                  run=speed is not None and dash is None, dash=dash is not None,
                  dash_x=single(x if dash is None else dash), speed=single(speed or 0.0))
    return mirror.emit(mirror.plan(kind, rows[kind]["attrs"], anchor), anchor, lines)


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
        self.rows, self.common = iso_data()
        self.pass_vy = self.common["pass_vy"]
        self.fn("TestInit")
        for what, name in enumerate(("above_walk", "dodge_speed", "dodge_decay", "dodge_landing")):
            self.fn("TestCommon", what, bits(self.common[name]))
        self.fn("TestSet", 0, self.everyone())
        self.lines_on = set(ALL_LINES)
        self.lines(STAGE)

    def everyone(self):
        """The flags for everyone's lines: Threat Lines (Opps), (You) and (Team)."""
        return 1 << self.info(FLAG) | 1 << self.info(FLAG_YOU) | 1 << self.info(FLAG_TEAM)

    def whose(self, *who):
        """Turns on the Threat Lines rows named ("you", "teammates", "opps") and the rest off."""
        flags = {"you": FLAG_YOU, "teammates": FLAG_TEAM, "opps": FLAG}
        self.fn("TestSet", 0, sum(1 << self.info(flags[name]) for name in who))

    def shown(self, lines):
        """Turns on the rows of the lines in lines and the rest off."""
        self.lines_on = set(lines)
        self.fn("TestSet", 6, sum(1 << LINE_ROW[m] for m in ALL_LINES - self.lines_on))

    def teams(self, *teams):
        """A teams match with each port on its team (teams[ply]), or with none a free-for-all."""
        self.fn("TestSet", 7, int(bool(teams)))
        for ply, team in enumerate(teams):
            self.fn("TestSet", 8, ply << 8 | team)

    def write(self, uc, access, address, size, value, data):
        self.fifo.append((size, value & 0xFFFFFFFF))

    def fn(self, name, *args):
        return self.call(self.symbols[name], *args, count=100000000)

    def info(self, what):
        return signed(self.fn("TestInfo", what))

    def lines(self, stage):
        self.stage = stage
        for i, (x0, y0, x1, y1, how, prev, nxt) in enumerate(stage):
            self.fn("TestLine", i, bits(x0), bits(y0), bits(x1), bits(y1), how, prev, nxt)
        self.fn("TestSet", 3, len(stage))

    def ground(self, x, y):
        return ground_line(self.stage, x, y)

    def fighter(self, ply, kind, x, y, air=False, state=WAIT, dead=False, present=True, which=0, cpu=False,
                facing=1, frame=0, interruptible=False, landing_lag=4, ground=None, speed=0.0):
        """A port's fighter. ground: the floor line it stands on, or the one under it; speed: its
        ground speed."""
        self.fn("TestFighter", ply, kind, bits(x), bits(y), state,
                int(present) | which << 1 | int(air) << 2 | int(dead) << 3 | int(cpu) << 4)
        if ground is None:
            ground = -1 if air else self.ground(x, y)
        self.fn("TestFighterMore", ply, bits(facing), bits(frame), int(interruptible), bits(landing_lag), ground,
                bits(speed))
        if kind in self.rows:
            import threat_ranges as tr
            attrs = self.rows[kind]["attrs"]
            for index, name in enumerate(tr.ATTRS):
                value = attrs[name]
                self.fn("TestAttr", ply, index, value if name == "max_jumps" else bits(value))

    def anchor(self, ply):
        """(x, y, live)."""
        return (f32(self.fn("TestAnchor", ply, 0)), f32(self.fn("TestAnchor", ply, 1)), self.fn("TestAnchor", ply, 2))

    def held(self, ply):
        """The anchor's dash hold or run: (eaten, dir, run, dashing)."""
        a = [self.fn("TestAnchor", ply, what) for what in range(3, 7)]
        return (f32(a[0]), signed(a[1]), a[2], a[3])

    def speed(self, ply):
        return f32(self.fn("TestAnchor", ply, 8))

    def dash(self, ply):
        """(whether its lines are a dash's, where its dash line starts)."""
        return self.fn("TestAnchor", ply, 9), f32(self.fn("TestAnchor", ply, 10))

    def line(self, ply):
        return signed(self.fn("TestAnchor", ply, 7))

    def plan(self, ply=0):
        """A port's fighter's floors, planned again where its lines are (TestReplan): [(h, chain, lo, hi,
        (x0, y0, x1, y1))], and the ceilings."""
        self.fn("TestReplan", ply)
        count = self.fn("TestPlan", 0, 0, 0)
        floors = []
        for i in range(count):
            floors.append((f32(self.fn("TestPlan", i, 1, 0)), self.fn("TestPlan", i, 2, 0),
                           [f32(self.fn("TestPlan", i, 3, n)) for n in range(LINES)],
                           [f32(self.fn("TestPlan", i, 4, n)) for n in range(LINES)],
                           tuple(f32(self.fn("TestPlan", i, 5, n)) for n in range(4))))
        return floors, [f32(self.fn("TestPlan", 0, 6, n)) for n in range(LINES)]

    def drift_back(self):
        """The planned drift behind: where it starts and ends, out from the anchor the other way."""
        return tuple(f32(self.fn("TestPlan", 0, 7, n)) for n in range(2))

    def run(self, ply, what, speed, h=0.0):
        """TestRun: a run flight's value, None for no landing."""
        value = f32(self.fn("TestRun", ply, what, bits(speed), bits(h)))
        return None if value >= 1e29 else value

    def fly(self, ply, flight, h):
        """ThreatLines_Fly to one height: (where it lands or None, its apex)."""
        land = f32(self.fn("TestFly", ply, flight, bits(h), 0))
        return (None if land >= 1e29 else land), f32(self.fn("TestFly", ply, flight, bits(h), 1))

    def draws(self, render_pass=2):
        """Each fighter's lines as (shape, line width, depth compare, depth update, vertices): its
        lines but the dash, then its dash line, from the batches after every fighter's
        (fighters()), after checking its outline."""
        batches = self.batches(render_pass)
        for batch in batches:
            assert (batch[0], *batch[2:4]) == (GX_LINES, 0, 0), batch[:4]
        return [(GX_LINES, LINE_PX, 0, 0, lines)
                for _, lines in fighters([(b[1], b[4]) for b in batches], dash_only=self.lines_on == {DASH})]

    def batches(self, render_pass=2):
        """Each GXBegin's (shape, line width, depth compare, depth update, vertices)."""
        self.fifo = []
        self.fn("TestStageGX", render_pass)
        stream, out = list(self.fifo), []
        for i in range(self.fn("TestBegins")):
            shape, count, width, compare, update = (self.fn("TestBegin", i, w) for w in range(5))
            vertices = []
            for _ in range(count):
                (s0, x), (s1, y), (s2, z) = stream[:3]
                rgba = tuple(value for _, value in stream[3:7])
                assert (s0, s1, s2) == (4, 4, 4) and all(s == 1 for s, _ in stream[3:7])
                vertices.append((f32(x), f32(y), f32(z), rgba))
                stream = stream[7:]
            out.append((shape, width, compare, update, vertices))
        assert not stream, "every vertex belongs to a GXBegin"
        return out


def outlined(vertices):
    """ThreatLines_Piece's outline of GX_LINES vertices' (x, y): each piece REACH longer at
    each end, along it."""
    out = []
    for a, b in zip(vertices[::2], vertices[1::2]):
        (x0, y0), (x1, y1) = a[:2], b[:2]
        if x0 == x1:
            d = REACH if y1 > y0 else -REACH
            y0, y1 = y0 - d, y1 + d
        else:
            d = REACH if x1 > x0 else -REACH
            rise = (y1 - y0) / (x1 - x0) * d
            x0, y0, x1, y1 = x0 - d, y0 - rise, x1 + d, y1 + rise
        out += [(x0, y0), (x1, y1)]
    return out


def black(color):
    """The outline of a line that color, an (r, g, b, a) or a word: black at the line's alpha."""
    return color & 255 if isinstance(color, int) else (0, 0, 0, color[3])


def outline_matches(outline, lines):
    """Whether outline's vertices, (x, y, ..., color), are lines' outlined() in each one's
    black(), to within single precision."""
    return len(outline) == len(lines) and all(
        abs(g[0] - w[0]) < 1e-3 and abs(g[1] - w[1]) < 1e-3 and g[-1] == black(line[-1])
        for g, w, line in zip(outline, outlined(lines), lines))


def fighters(batches, dash_only=False):
    """Each fighter's (outline, lines) from a draw's batches, each (line width, vertices).
    ThreatLines_Draw draws each fighter's outline (OUTLINE_PX wide) and then its lines but the dash
    (LINE_PX), and once every fighter's are drawn, the dash line of each that has one (LINE_PX),
    the last fighter's first. A fighter's lines are its batch with its dash's after it, and its
    outline must be theirs (outline_matches). With dash_only (only the dash's row On), a fighter has
    no batch of other lines, only its outline and its dash."""
    out, i = [], 0
    while i < len(batches) and batches[i][0] == OUTLINE_PX:
        if dash_only:
            out.append((batches[i][1], []))
            i += 1
            continue
        # (A fighter with nothing but a dash line would have no batch here: none in the tests but
        # dash_only's.)
        assert i + 1 < len(batches) and batches[i + 1][0] == LINE_PX, "each fighter's outline, then its lines"
        out.append((batches[i][1], list(batches[i + 1][1])))
        i += 2
    for outline, lines in reversed(out):
        if len(lines) < len(outline):
            assert i < len(batches) and batches[i][0] == LINE_PX, "the dash lines after every fighter's"
            lines += batches[i][1]
            i += 1
    assert i == len(batches), "every batch is a fighter's"
    for outline, lines in out:
        assert outline_matches(outline, lines)
    return out


def segments(draw, line, ticks=False):
    """A draw's pieces of one line as ((x0, y0), (x1, y1)) pairs: its lines, or with ticks
    its ticks."""
    vertices = draw[4]
    pairs = [(vertices[i], vertices[i + 1]) for i in range(0, len(vertices), 2)]
    out = [((a[0], a[1]), (b[0], b[1])) for a, b in pairs if a[3] == color(line)]
    return [s for s in out if (s[0][0] == s[1][0]) == ticks and (s[0][1] != s[1][1] or not ticks)]


@unittest.skipUnless(ISO.exists(), "needs melee.iso at the repo root")
class ThreatLineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        build()

    def setUp(self):
        self.m = Machine()

    def assertDrawn(self, draw, kind, x, y, line=None, held=0, eaten=0.0, speed=None, dash=None, lines=ALL_LINES):
        """draw is a fighter's lines as expected() has them."""
        shape, width, compare, update, vertices = draw
        self.assertEqual((shape, width, compare, update), (GX_LINES, 18, 0, 0))
        want = expected(self.m.stage, kind, x, y, line, held, eaten, speed, dash, lines)
        self.assertEqual(len(vertices), len(want))
        for (gx, gy, gz, gc), (wx, wy, wm) in zip(vertices, want):
            self.assertAlmostEqual(gx, wx, places=3)
            self.assertAlmostEqual(gy, wy, places=3)
            self.assertEqual(gz, 0)
            self.assertEqual(gc, color(wm))

    def reach(self, kind, line, h):
        import threat_ranges as tr
        mirror = Mirror(STAGE, self.m.pass_vy)
        return tr.reach(self.m.rows[kind]["attrs"], mirror.table[kind], line, single(h), self.m.pass_vy)

    # The build and the table.

    def test_the_build_s_constants(self):
        m = self.m
        self.assertEqual((m.info(COUNT), m.info(WIDTH), m.info(ALPHA), m.info(ROY)), (LINES, 18, 230, 26))
        self.assertEqual((m.info(FLAG), m.info(FLAG_YOU), m.info(FLOORS)), (18, 19, 32))
        # Threat Lines (Team), then the lines' rows: Dash, Short Hop, Full Hop, Wavedash, Drop.
        self.assertEqual((m.info(FLAG_TEAM), m.info(LINE_FLAG), m.info(LINE_FLAG_LAST)), (26, 27, 31))
        self.assertEqual((m.info(DRIFT_FLAG), m.info(DRIFT_ALPHA)), (43, FAINT_ALPHA))
        states = (TURN, TURNRUN, DASH_STATE, RUN, RUNDIRECT, RUNBRAKE, KNEEBEND, LANDING, LANDINGFALLSPECIAL,
                  LANDINGAIRN, LANDINGAIRLW, GAW)
        self.assertEqual(tuple(m.info(what) for what in range(10, 22)), states)
        self.assertEqual(tuple(m.info(what) for what in range(22, 29)),
                         (DAMAGEFALL, DAMAGEHI1, DAMAGEFLYROLL, DAMAGESCREW, DAMAGESCREWAIR, PASSIVE, PASSIVECEIL))
        self.assertEqual((m.info(GROUND_INDEX), m.info(ATTR), m.info(GROUND_SPEED)), (0x83C, 0x110, 0xEC))
        self.assertEqual((f32(m.fn("TestConstant", 0)), f32(m.fn("TestConstant", 1))), (3.0, 1.5))
        import threat_ranges as tr
        self.assertEqual(f32(m.fn("TestConstant", 2)), tr.WD_COS)
        self.assertEqual((m.info(OUTLINE_WIDTH), f32(m.fn("TestConstant", 3))), (OUTLINE_PX, REACH))
        self.assertEqual(f32(m.fn("TestConstant", 4)), BELOW)

    def test_the_colors_are_premultiplied(self):
        for line in range(LINES):
            for what, want in ((line, color(line)), (line + 32, FAINT_OUTLINE if line == DRIFT else OUTLINE)):
                c = self.m.fn("TestColor", what) & 0xFFFFFFFF
                self.assertEqual((c >> 24, c >> 16 & 255, c >> 8 & 255, c & 255), want)

    def test_the_probe_s_table_is_the_header_s(self):
        rows = header_table()
        self.assertEqual(len(rows), 27)
        for kind, (_, values) in enumerate(rows):
            self.assertEqual([f32(self.m.fn("TestChar", kind, what)) for what in range(8)],
                             [single(v) for v in values])
        self.assertEqual(rows[NANA][1], rows[POPO][1])

    def test_the_header_s_table_is_the_script_s(self):
        import threat_ranges as tr
        for kind, (name, values) in enumerate(header_table()):
            with self.subTest(name=name):
                self.assertEqual(name, tr.NAMES[kind])
                self.assertEqual([single(v) for v in values], [single(v) for v in tr.table_row(self.m.rows[kind])])

    def test_the_doc_s_table_is_the_script_s(self):
        import threat_ranges as tr
        doc = DOC.read_text(encoding="utf-8")
        for row in tr.markdown(self.m.rows, self.m.common) + tr.run_markdown(self.m.rows, self.m.common):
            self.assertIn(row + "\n", doc)

    def test_the_flights_are_the_script_s_bit_for_bit(self):
        import threat_ranges as tr
        m = self.m
        table = Mirror(STAGE, m.pass_vy).table
        for kind in range(27):
            m.fighter(0, kind, 0, 0)
            for flight in range(5):
                for h in (0.0, 27.2, TOP, -27.2, -TOP, -120.0, 3.5):
                    with self.subTest(kind=kind, flight=flight, h=h):
                        land, apex = tr.fly(m.rows[kind]["attrs"], table[kind], flight, [single(h)], m.pass_vy)
                        self.assertEqual(m.fly(0, flight, h), (land[0], apex))

    def test_the_drop_falls_at_plco_s_speed(self):
        m = self.m
        m.fighter(0, FOX, 0, 0)
        before = m.fly(0, DROP_FAR, -27.2)
        m.fn("TestPassSpeed", bits(-3.0))
        after = m.fly(0, DROP_FAR, -27.2)
        self.assertLess(after[0], before[0])  # Falling faster, it drifts less before it lands.

    def test_the_flights_ecb_shortcut_lands_within_a_frame_of_the_full_model(self):
        """The header's flights use one ECB bottom for JumpF and one for Fall (the table's);
        the script's jump() poses the ECB every frame. Drifting forward with no fast fall,
        both land on the floor they left within one frame's drift."""
        import threat_ranges as tr
        m = self.m
        table = Mirror(STAGE, m.pass_vy).table
        for kind in range(27):
            row = m.rows[kind]
            for full, flight in ((False, SH_FAR), (True, FH_FAR)):
                with self.subTest(kind=kind, full=full):
                    land = tr.fly(row["attrs"], table[kind], flight, [0.0], m.pass_vy)[0][0]
                    self.assertLessEqual(abs(land - row[(full, 1)][0]), 1.5)

    # What the lines mean.

    def test_standing_shows_the_dash_a_wavedash_in_place_and_each_hop_s_range_on_its_own_floor(self):
        m = self.m
        m.lines(FLAT)
        m.fighter(0, FOX, -10, 0)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, -10, 0)
        dash = single(header_table()[FOX][1][0])
        sh, fh = self.reach(FOX, "sh", 0), self.reach(FOX, "fh", 0)
        self.assertGreater(sh[0], 0)  # A hop can't land closer than its shortest.
        # The dash from the fighter out each way; each hop from its shortest landing to its farthest.
        self.assertEqual(sorted(segments(draw, DASH)), [((single(-10 - dash), 0), (-10, 0)),
                                                        ((-10, 0), (single(-10 + dash), 0))])
        for line, (lo, hi) in ((SH, sh), (FH, fh)):
            got = sorted((a[0], b[0]) for a, b in segments(draw, line) if a[1] == 0)
            self.assertEqual(got, [(single(-10 - hi), single(-10 - lo)), (single(-10 + lo), single(-10 + hi))])
            # A tall tick up at the farthest, a short one down at the shortest.
            ticks = sorted(segments(draw, line, ticks=True))
            self.assertIn(((single(-10 + hi), 0), (single(-10 + hi), 3)), ticks)
            self.assertIn(((single(-10 + lo), 0), (single(-10 + lo), -1.5)), ticks)
        # The dash starts at the fighter: no start tick, only the far ones.
        self.assertEqual(len(segments(draw, DASH, ticks=True)), 2)
        # A wavedash in place, from the fighter out each way as far as the script's goes from
        # standing, just under the floor, with only its far ticks.
        import threat_ranges as tr
        wd = tr.wavedash(self.m.rows[FOX]["attrs"], self.m.common, 0.0, 1.0)
        y = -BELOW
        self.assertEqual(sorted(segments(draw, WD)), [((single(-10 - wd), y), (-10, y)), ((-10, y), (single(-10 + wd), y))])
        self.assertEqual(sorted(segments(draw, WD, ticks=True)),
                         [((single(-10 - wd), y), (single(-10 - wd), y + 3)), ((single(-10 + wd), y), (single(-10 + wd), y + 3))])
        # Its slide after it can act carries on from its ends, as low, to where it stops, with only
        # its far ticks too.
        stop = tr.wavedash_drift(self.m.rows[FOX]["attrs"], self.m.common, 0.0, 1.0)
        self.assertGreater(stop, wd + 5)
        self.assertEqual(sorted(segments(draw, DRIFT)), [((single(-10 - stop), y), (single(-10 - wd), y)),
                                                         ((single(-10 + wd), y), (single(-10 + stop), y))])
        self.assertEqual(sorted(segments(draw, DRIFT, ticks=True)),
                         [((single(-10 - stop), y), (single(-10 - stop), y + 3)),
                          ((single(-10 + stop), y), (single(-10 + stop), y + 3))])
        self.assertEqual(segments(draw, DROP), [])  # No platform under it to drop through.

    def test_low_traction_characters_slide_on_far_past_their_wavedash(self):
        """Luigi and the Ice Climbers slide farthest once they can act, and Peach and Zelda hardly."""
        import threat_ranges as tr
        m = self.m
        m.lines(FLAT)
        past = {}
        for kind in range(27):
            m.fighter(0, kind, 0, 0)
            draw = m.draws()[0]
            (_, (_, _)), ((start, _), (end, _)) = sorted(segments(draw, DRIFT))
            self.assertEqual(start, max(x for piece in segments(draw, WD) for x, _ in piece))
            past[kind] = end - start
            # Still sliding a frame before it stops, by less than its friction.
            a, frames = m.rows[kind]["attrs"], tr.drift_frames(m.rows[kind]["attrs"], m.common)
            _, gr = tr.wavedash_slide(a, m.common, 0.0, 1.0)
            _, gr = tr.slide(a, m.common, gr, frames - 1)
            self.assertTrue(0 < gr <= a["ground_friction"], (kind, gr))
        farthest = sorted(past, key=past.get, reverse=True)
        self.assertEqual(farthest[0], LUIGI)
        self.assertEqual(set(farthest[1:3]), {POPO, NANA})
        self.assertGreater(past[LUIGI], 50)
        self.assertGreater(past[POPO], 30)
        self.assertLess(past[PEACH], 3)

    def test_each_line_is_drawn_in_its_line_color(self):
        m = self.m
        m.lines(FLAT)
        m.fighter(0, FOX, -10, 0)
        # The defaults: teal dash, sky blue short hop, gray full hop, lavender wavedash, yellow drift.
        self.assertEqual(set(v[3] for v in m.draws()[0][4]),
                         {color(DASH), color(SH), color(FH), color(WD), color(DRIFT)})
        # And the platform drop's blue.
        m.lines(STAGE)
        m.fighter(0, FOX, -40, 27.2)
        self.assertIn(color(DROP), set(v[3] for v in m.draws()[0][4]))
        m.lines(FLAT)
        m.fighter(0, FOX, -10, 0)
        picks = {LINE_DASH: 14, LINE_SHORT_HOP: 0, LINE_FULL_HOP: 4, LINE_DOUBLE_JUMP: 8, LINE_WAVEDASH: 11, LINE_DROP: 9,
                 LINE_WAVEDASH_DRIFT: 6}
        picked = lambda line: premultiplied(LINE_COLORS[picks[LINE_OF[line]]], alpha_of(line))
        for line, value in picks.items():
            m.fn("TestSet", 5, line << 8 | value)
        self.assertEqual(set(v[3] for v in m.draws()[0][4]),
                         {picked(line) for line in (DASH, SH, FH, WD, DRIFT)})
        # In a run, the wavedash's and its drift's.
        m.fighter(0, FOX, 20, 0, state=RUN, facing=1, speed=2.0)
        self.assertEqual(set(v[3] for v in m.draws()[0][4]),
                         {picked(line) for line in (SH, WD, DRIFT)})
        # The platform drop's too.
        m.lines(STAGE)
        m.fighter(0, FOX, -40, 27.2)
        drawn = set(v[3] for v in m.draws()[0][4])
        self.assertIn(premultiplied(LINE_COLORS[picks[LINE_DROP]]), drawn)
        self.assertNotIn(color(DROP), drawn)

    def test_the_longest_line_on_a_floor_is_drawn_first(self):
        m = self.m
        m.lines(FLAT)
        m.fighter(0, FOX, -10, 0)
        vertices = m.draws()[0][4]
        on_floor = [v[3] for v in vertices if v[1] == 0]
        firsts = list(dict.fromkeys(on_floor))
        self.assertEqual(firsts, [color(FH), color(SH), color(DASH)])  # Fox: FH 53.4, SH 37.6, dash 21.8.

    def test_the_lines_draw_over_a_wider_black_outline_that_goes_round_their_ends(self):
        m = self.m
        m.lines(FLAT)
        m.fighter(0, FOX, -10, 0)
        outline, lines, dash_line = m.batches()
        self.assertEqual(outline[:4], (GX_LINES, 36, 0, 0))
        self.assertEqual(lines[:4], (GX_LINES, 18, 0, 0))
        self.assertEqual(dash_line[:4], (GX_LINES, 18, 0, 0))
        # Black, and fainter around the fainter drift.
        self.assertEqual({v[3] for v in outline[4]}, {OUTLINE, FAINT_OUTLINE})
        # The outline is every line's, the dash's too, all under every line.
        self.assertEqual(len(outline[4]), len(lines[4]) + len(dash_line[4]))
        pieces = [((a[0], a[1]), (b[0], b[1])) for a, b in zip(outline[4][::2], outline[4][1::2])]
        dash = single(header_table()[FOX][1][0])
        # The dash out to the right, a quarter unit longer each way, and its far tick up, a
        # quarter longer at the top and the bottom.
        self.assertIn(((-10 - REACH, 0), (single(single(-10 + dash) + REACH), 0)), pieces)
        self.assertIn(((single(-10 + dash), -REACH), (single(-10 + dash), 3 + REACH)), pieces)
        # A hop's start tick goes down: the outline reaches past its bottom too.
        lo = self.reach(FOX, "sh", 0)[0]
        self.assertIn(((single(-10 + lo), REACH), (single(-10 + lo), -1.5 - REACH)), pieces)

    def test_a_line_over_a_join_between_floor_lines_is_drawn_on_both_with_one_end_tick(self):
        m = self.m
        m.fighter(0, FOX, -5, 0)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, -5, 0)
        dash = single(header_table()[FOX][1][0])
        self.assertIn(((-5, 0), (0, 0)), segments(draw, DASH))
        self.assertIn(((0, 0), (single(-5 + dash), 0)), segments(draw, DASH))
        ticks = segments(draw, DASH, ticks=True)
        self.assertEqual(sorted(t[0][0] for t in ticks), [single(-5 - dash), single(-5 + dash)])

    def test_hops_up_land_on_the_platforms_they_reach(self):
        m = self.m
        m.fighter(0, FOX, 0, 0)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 0, 0)
        lo, hi = self.reach(FOX, "fh", 27.2)
        self.assertIsNone(self.reach(FOX, "sh", 27.2))  # Fox's short hop doesn't get up there.
        up = sorted((a[0], b[0]) for a, b in segments(draw, FH) if a[1] == single(27.2))
        self.assertEqual(up, [(single(-hi), single(-lo)), (single(lo), single(hi))])
        self.assertEqual([s for s in segments(draw, SH) if s[0][1] != 0], [])
        self.assertEqual([s for s in segments(draw, FH) if s[0][1] == single(TOP)], [])  # Nor the top.
        self.assertEqual([s for s in segments(draw, DASH) if s[0][1] != 0], [])  # A dash stays on its floor.

    def test_a_platform_s_drop_and_hops_down_show_on_the_floor_below_only_past_the_platforms(self):
        m = self.m
        m.fighter(0, FOX, -40, 27.2)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, -40, 27.2)
        lo, hi = self.reach(FOX, "drop", -27.2)
        # The drop from the platform, out each way, on the main floor.
        self.assertEqual(lo, 0)
        drop = sorted((a[0], b[0]) for a, b in segments(draw, DROP))
        self.assertEqual(drop, [(single(-40 - hi), -40), (-40, single(-40 + hi))])
        self.assertTrue(all(a[1] == 0 for a, _ in segments(draw, DROP)))
        # The hops can't fall through a platform, so on the main floor they're only where no
        # platform the fighter could come down on is above it: past the side platforms, and
        # for the full hop, which gets above the top platform, past that too.
        sides = [(-57.6, -20.0), (20.0, 57.6)]
        for line, platforms in ((SH, sides), (FH, sides + [(-18.8, 18.8)])):
            low = [(a[0], b[0]) for a, b in segments(draw, line) if a[1] == 0]
            self.assertTrue(low)
            for x0, x1 in low:
                for p0, p1 in platforms:
                    self.assertFalse(x0 < single(p1) and x1 > single(p0), (line, x0, x1, p0, p1))
        # The dash only on its own platform, cut at its ends: no end ticks there.
        self.assertEqual(sorted(segments(draw, DASH)), [((single(-57.6), single(27.2)), (-40, single(27.2))),
                                                        ((-40, single(27.2)), (-20, single(27.2)))])
        self.assertEqual(segments(draw, DASH, ticks=True), [])

    def test_the_drop_shows_only_from_a_platform(self):
        m = self.m
        m.fighter(0, FOX, 0, TOP)  # The top platform: the side ones and the main floor are below.
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 0, TOP)
        self.assertTrue(segments(draw, DROP))
        m.fighter(0, FOX, 0, 0)  # The main floor isn't a platform.
        self.assertEqual(segments(m.draws()[0], DROP), [])

    def test_the_drop_isn_t_caught_by_the_platform_it_leaves(self):
        m = self.m
        m.fighter(0, FOX, 0, TOP)
        floors, ceiling = (m.draws(), m.plan())[1]
        self.assertEqual((ceiling[DASH], ceiling[DROP]), (0, 0))
        mine = [f for f in floors if f[0] == 0]
        self.assertEqual(len(mine), 1)
        self.assertGreater(mine[0][3][DASH], 0)
        self.assertEqual(mine[0][3][DROP], 0)

    def test_the_plan_is_the_mirror_s_for_every_character(self):
        m = self.m
        mirror = Mirror(STAGE, m.pass_vy)
        for kind in range(27):
            for x, y in ((-10, 0), (-40, 27.2), (5, TOP)):
                with self.subTest(kind=kind, x=x, y=y):
                    m.fighter(0, kind, x, y)
                    draws = m.draws()
                    line = m.ground(x, y)
                    anchor = dict(x=single(x), y=single(y), line=line, dir=0, eaten=0.0)
                    want = mirror.plan(kind, m.rows[kind]["attrs"], anchor)
                    floors, ceiling = m.plan()
                    self.assertEqual(ceiling, want["ceiling"])
                    self.assertEqual(m.drift_back(), want["drift_back"])
                    self.assertEqual(len(floors), len(want["floors"]))
                    for got, f in zip(floors, want["floors"]):
                        self.assertEqual(got[:4], (f["h"], f["chain"], f["lo"], f["hi"]))
                        self.assertEqual(got[4], (f["x0"], f["y0"], f["x1"], f["y1"]))
                    self.assertEqual(len(draws), 1)
                    self.assertDrawn(draws[0], kind, x, y)

    def test_connected_floor_lines_share_a_chain_and_walls_and_switched_off_lines_aren_t_floors(self):
        m = self.m
        stage = list(STAGE) + [
            (70, -10, 90, -10, FLOOR, -1, 8),  # 7, 8, 9: a floor in three lines, the last sloped.
            (90, -10, 100, -10, FLOOR, 7, 9),
            (100, -10, 130, 5, FLOOR, 8, -1),
            (-90, -10, -70, -10, FLOOR | DISABLED, -1, -1),
            (-90, -20, -70, -20, FLOOR | OFF, -1, -1),
            (-90, -30, -90, -30, FLOOR, -1, -1),  # No length.
        ]
        m.lines(stage)
        m.fighter(0, FOX, 95, -10)
        draws = m.draws()
        floors, _ = m.plan()
        self.assertEqual([f[1] for f in floors], [0, 0, 4, 5, 6, 7, 7, 7])
        self.assertEqual([f[0] for f in floors][-3:], [0, 0, 0])
        self.assertDrawn(draws[0], FOX, 95, -10)
        # The dash runs up the slope.
        dash = single(header_table()[FOX][1][0])
        tick = [t for t in segments(draws[0], DASH, ticks=True) if t[0][0] > 95][0]
        self.assertAlmostEqual(tick[0][0], single(95 + dash), places=4)
        self.assertAlmostEqual(tick[0][1], -10 + (95 + dash - 100) / 2, places=3)
        self.assertGreater(m.fn("TestEnabledRequests"), 0)

    def test_a_stage_s_first_32_floor_lines_are_used(self):
        m = self.m
        stage = [(-100 + 5 * i, -40, -97 + 5 * i, -40, FLOOR, -1, -1) for i in range(36)]
        stage[0] = (-200, 0, 200, 0, FLOOR, -1, -1)
        m.lines(stage)
        m.fighter(0, FOX, 0, 0)
        draws = m.draws()
        self.assertEqual(len(m.plan()[0]), 32)
        self.assertDrawn(draws[0], FOX, 0, 0)

    def test_a_stood_line_the_stage_no_longer_has_draws_the_hops_on_floors_at_its_height(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, ground=99)
        draws = m.draws()
        self.assertDrawn(draws[0], FOX, 10, 0, line=99)
        self.assertEqual(segments(draws[0], DASH), [])  # No floor of its own.

    # Where the lines are and when they show.

    def test_off_draws_nothing(self):
        m = self.m
        m.fighter(0, FOX, 10, 0)
        m.fn("TestSet", 0, 0)
        self.assertEqual(m.draws(), [])
        self.assertEqual(m.anchor(0)[2], 0)

    def test_in_the_air_nothing_moves(self):
        m = self.m
        m.fighter(0, FOX, -30, 0)
        first = m.draws()
        self.assertEqual((m.anchor(0), m.line(0)), ((-30, 0, 1), 0))
        for x, y in ((-35, 10), (-40, 30), (-10, 60), (30, 5), (-100, -20)):
            with self.subTest(x=x, y=y):
                m.fighter(0, FOX, x, y, air=True, state=JUMPF)
                self.assertEqual(m.draws(), first)
        self.assertEqual((m.anchor(0), m.line(0)), ((-30, 0, 1), 0))
        # Landing on a platform puts them there.
        m.fighter(0, FOX, 40, 27.2)
        self.assertDrawn(m.draws()[0], FOX, 40, 27.2)
        self.assertEqual(m.line(0), RIGHT_PLATFORM)

    def test_starting_in_the_air_waits_for_the_ground(self):
        m = self.m
        m.fighter(0, FOX, -60, 30, air=True, state=JUMPF)
        self.assertEqual(m.draws(), [])
        self.assertEqual(m.anchor(0)[2], 0)
        m.fighter(0, FOX, -60, 0)
        self.assertDrawn(m.draws()[0], FOX, -60, 0)

    def test_knockback_and_teching_hide_them_until_the_ground(self):
        m = self.m
        for state, air in ((DAMAGEHI1, True), (DAMAGEFLYROLL, True), (DAMAGEFALL, True), (DAMAGESCREW, False),
                           (DAMAGESCREWAIR, True), (PASSIVE, False), (PASSIVECEIL, True), (200, False)):
            with self.subTest(state=state):
                m.fighter(0, FOX, 10, 0)
                m.draws()
                m.fighter(0, FOX, 15, 0 if not air else 20, air=air, state=state)
                self.assertEqual(m.draws(), [])
                self.assertEqual(m.anchor(0)[2], 0)
                # Out of it in the air: still hidden.
                m.fighter(0, FOX, 20, 25, air=True, state=FALL)
                self.assertEqual(m.draws(), [])
                m.fighter(0, FOX, -20, 0)
                self.assertDrawn(m.draws()[0], FOX, -20, 0)
        # The states around them don't hide them.
        for state in (DAMAGEFALL - 1, DAMAGEFALL + 1, DAMAGEHI1 - 1, DAMAGEFLYROLL + 1, DAMAGESCREW - 1,
                      DAMAGESCREWAIR + 1, PASSIVE - 1, PASSIVECEIL + 1):
            m.fighter(0, FOX, 10, 0, state=state)
            self.assertEqual(len(m.draws()), 1)

    def test_dead_asleep_or_reviving_fighters_have_none_and_start_over_after(self):
        m = self.m
        m.fighter(0, FOX, 10, 0)
        m.draws()
        for state, dead in ((WAIT, True), (0, False), (11, False), (12, False), (m.info(REBIRTHWAIT), False)):
            with self.subTest(state=state, dead=dead):
                m.fighter(0, FOX, 0, 80, air=True, state=state, dead=dead)
                self.assertEqual(m.draws(), [])
                self.assertEqual(m.anchor(0)[2], 0)
        m.fighter(0, FOX, 5, 60, air=True, state=FALL)
        self.assertEqual(m.draws(), [])
        m.fighter(0, FOX, 5, TOP)
        self.assertDrawn(m.draws()[0], FOX, 5, TOP)

    def test_a_savestate_load_places_them_again(self):
        m = self.m
        m.fighter(0, FOX, 10, 0)
        m.draws()
        m.fighter(0, FOX, 25, 15, air=True, state=JUMPF)
        self.assertDrawn(m.draws()[0], FOX, 10, 0)
        m.fn("TestSet", 1, 7)  # A restore, in the air: they wait for the ground.
        self.assertEqual(m.draws(), [])
        m.fighter(0, FOX, 25, 0)
        self.assertDrawn(m.draws()[0], FOX, 25, 0)

    def test_another_fighter_in_the_slot_starts_over(self):
        m = self.m
        m.fighter(0, FOX, 10, 0)
        m.draws()
        m.fighter(0, PEACH, 30, 27.2, which=1)
        self.assertDrawn(m.draws()[0], PEACH, 30, 27.2)

    def test_kinds_outside_the_table_have_none(self):
        m = self.m
        for kind in (27, 28, 32, -1):
            with self.subTest(kind=kind):
                m.fighter(0, kind, 0, 0)
                self.assertEqual(m.draws(), [])

    def test_each_port_s_main_fighter_gets_its_own_batch(self):
        m = self.m
        m.fn("TestSet", 0, m.everyone())
        m.fighter(0, FOX, -20, 0)
        m.fighter(2, POPO, 10, 0, cpu=True)
        m.fighter(5, GANONDORF, 30, 27.2, cpu=True)
        m.fn("TestSet", 4, 0)
        draws = m.draws()
        self.assertEqual(len(draws), 3)
        self.assertDrawn(draws[0], FOX, -20, 0)
        self.assertDrawn(draws[1], POPO, 10, 0)
        self.assertDrawn(draws[2], GANONDORF, 30, 27.2)
        self.assertEqual(m.fn("TestSubRequests"), 0)  # Never Nana's.
        # All three On: everyone, with no need to ask who's human or on which team.
        self.assertEqual((m.fn("TestSlotRequests"), m.fn("TestTeamRequests")), (0, 0))
        m.fn("TestNoUserdata", 2)
        self.assertEqual(len(m.draws()), 2)

    def test_only_render_pass_two_draws(self):
        m = self.m
        m.fighter(0, FOX, 0, 0, cpu=True)
        for render_pass in (0, 1, 3):
            self.assertEqual(m.draws(render_pass), [])
        self.assertEqual(len(m.draws(2)), 1)

    def test_drawing_again_in_the_same_frame_or_paused_changes_nothing(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, state=DASH_STATE)
        m.draws()
        m.fighter(0, FOX, 16, 0, state=DASH_STATE)
        first = m.draws()
        self.assertEqual(m.draws(), first)
        self.assertEqual(m.held(0), (6, 1, 0, 1))

    def test_turning_them_off_forgets_where_they_were(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 30, 40, air=True, state=JUMPF, cpu=True)
        m.fn("TestSet", 0, 0)
        self.assertEqual(m.draws(), [])
        m.fn("TestSet", 0, 1 << m.info(FLAG))
        self.assertEqual(m.draws(), [])  # In the air: they wait for the ground.
        m.fighter(0, FOX, 30, 27.2, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 30, 27.2)

    def test_opponents_draws_everyone_but_you(self):
        m = self.m
        m.whose("opps")
        m.fighter(0, FOX, -20, 0)
        m.fighter(1, PEACH, 20, 0, cpu=True)
        m.fighter(3, FALCON, 40, 27.2, cpu=True)
        m.fn("TestSet", 4, 0)
        draws = m.draws()
        self.assertEqual(len(draws), 2)
        self.assertDrawn(draws[0], PEACH, 20, 0)
        self.assertDrawn(draws[1], FALCON, 40, 27.2)
        self.assertEqual(m.anchor(0)[2], 0)  # Yours are never placed.
        self.assertEqual(m.fn("TestSlotRequests"), 1)  # Asked only up to the first human.
        # Outside a teams match there are no teammates, so it doesn't ask about teams.
        self.assertEqual(m.fn("TestTeamRequests"), 1)

    def test_you_are_the_human_player_on_the_lowest_port(self):
        m = self.m
        m.whose("you")
        m.fighter(0, PEACH, 20, 0, cpu=True)
        m.fighter(1, FOX, -20, 0)
        m.fighter(3, FALCON, 40, 27.2)
        m.fn("TestSet", 4, 0)
        draws = m.draws()
        self.assertEqual(len(draws), 1)
        self.assertDrawn(draws[0], FOX, -20, 0)
        self.assertEqual((m.anchor(0)[2], m.anchor(3)[2]), (0, 0))  # A second human isn't you.
        self.assertEqual(m.fn("TestSlotRequests"), 2)
        self.assertEqual(m.fn("TestTeamRequests"), 0)  # Teammates and opponents are both Off: no need.
        # Opps adds everyone else's, the other human's too.
        m.whose("you", "opps")
        self.assertEqual(len(m.draws()), 3)

    def test_with_no_human_player_everyone_is_an_opponent(self):
        m = self.m
        m.fighter(0, PEACH, 20, 0, cpu=True)
        m.fighter(2, FALCON, 40, 27.2, cpu=True)
        m.whose("you", "teammates")
        m.teams(0, 0, 0)
        self.assertEqual(m.draws(), [])
        m.whose("opps")
        self.assertEqual(len(m.draws()), 2)

    def test_teammates_are_everyone_else_on_your_team_in_a_teams_match(self):
        m = self.m
        # You (port 1, a human) and a CPU on team 2, against a CPU and a human on team 0.
        m.fighter(0, PEACH, 20, 0, cpu=True)
        m.fighter(1, FOX, -20, 0)
        m.fighter(2, FALCON, 40, 27.2, cpu=True)
        m.fighter(3, MARTH, -40, 27.2)
        m.teams(0, 2, 2, 0)
        for who, want in ((("you",), [(FOX, -20, 0)]), (("teammates",), [(FALCON, 40, 27.2)]),
                          (("opps",), [(PEACH, 20, 0), (MARTH, -40, 27.2)]),
                          (("you", "teammates"), [(FOX, -20, 0), (FALCON, 40, 27.2)]),
                          (("teammates", "opps"), [(PEACH, 20, 0), (FALCON, 40, 27.2), (MARTH, -40, 27.2)])):
            with self.subTest(who=who):
                m.whose(*who)
                draws = m.draws()
                self.assertEqual(len(draws), len(want))
                for draw, (kind, x, y) in zip(draws, want):
                    self.assertDrawn(draw, kind, x, y)
        # A human teammate is a teammate too, not you.
        m.teams(0, 2, 2, 2)
        m.whose("teammates")
        draws = m.draws()
        self.assertEqual(len(draws), 2)
        self.assertDrawn(draws[0], FALCON, 40, 27.2)
        self.assertDrawn(draws[1], MARTH, -40, 27.2)
        # Outside a teams match there are none: they're all opponents.
        m.teams()
        self.assertEqual(m.draws(), [])
        m.whose("opps")
        self.assertEqual(len(m.draws()), 3)

    def test_switching_from_you_to_opponents_drops_yours_and_places_theirs_on_the_ground(self):
        m = self.m
        m.whose("you", "opps")
        m.fighter(0, FOX, 10, 0)
        m.fighter(1, PEACH, -10, 0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 30, 40, air=True, state=JUMPF)
        m.fighter(1, PEACH, -30, 40, air=True, state=JUMPF, cpu=True)
        m.whose("you")
        draws = m.draws()
        self.assertEqual(len(draws), 1)
        self.assertDrawn(draws[0], FOX, 10, 0)  # Still where Fox jumped from.
        self.assertEqual(m.anchor(1)[2], 0)
        m.whose("opps")
        self.assertEqual(m.draws(), [])  # Peach is in the air: hers wait for the ground.
        self.assertEqual(m.anchor(0)[2], 0)

    # Each line's row.

    def test_each_line_s_row_leaves_out_only_that_line(self):
        m = self.m
        m.fighter(0, FOX, 30, 27.2, cpu=True)  # On the right platform, so the drop shows too.
        m.fighter(1, MARTH, -10, 0, cpu=True)
        whole = m.draws()
        self.assertEqual(len(whole), 2)
        for line in ALL_LINES:
            with self.subTest(line=line):
                drawn = [vertex[3] for vertex in whole[0][4]]
                self.assertIn(color(line), drawn)  # Each line is there with every row On.
                m.shown(ALL_LINES - {line})
                draws = m.draws()
                self.assertEqual(len(draws), 2)
                self.assertDrawn(draws[0], FOX, 30, 27.2, lines=ALL_LINES - {line})
                self.assertDrawn(draws[1], MARTH, -10, 0, lines=ALL_LINES - {line})
                self.assertNotIn(color(line), [vertex[3] for draw in draws for vertex in draw[4]])
        for line in ALL_LINES:
            with self.subTest(only=line):
                m.shown({line})
                draws = m.draws()
                self.assertDrawn(draws[0], FOX, 30, 27.2, lines={line})
                self.assertEqual({vertex[3] for vertex in draws[0][4]}, {color(line)})

    def test_a_line_that_s_off_isn_t_planned(self):
        m = self.m
        m.fighter(0, FOX, 30, 27.2, cpu=True)
        m.draws()
        floors, ceilings = m.plan(0)
        self.assertTrue(all(ceilings[line] > 0 for line in (SH, FH)))
        m.shown({DASH, DROP})
        floors, ceilings = m.plan(0)
        self.assertEqual((ceilings[SH], ceilings[FH]), (0, 0))
        for h, chain, lo, hi, ends in floors:
            for line in (SH, FH, WD, DRIFT):
                self.assertEqual((lo[line], hi[line]), (0, 0))
        self.assertTrue(any(hi[DASH] > 0 for *_, hi, _ in floors))
        self.assertTrue(any(hi[DROP] > 0 for *_, hi, _ in floors))

    def test_a_dash_or_run_draws_only_its_lines_that_are_on(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, state=DASH_STATE, cpu=True, speed=1.5)
        m.draws()
        m.fighter(0, FOX, 16, 0, state=DASH_STATE, cpu=True, speed=1.5)
        for lines in ({DASH}, {SH, WD}, {FH}, {WD}, {DRIFT}, {WD, DRIFT}):
            with self.subTest(dash=lines):
                m.shown(lines)
                self.assertDrawn(m.draws()[0], FOX, 16, 0, held=1, eaten=6, speed=1.5, dash=10, lines=lines)
        speed = m.rows[FOX]["attrs"]["dash_max_velocity"]
        m.fighter(0, FOX, 20, 0, state=RUN, speed=speed, cpu=True)
        for lines in ({SH}, {WD}, {DRIFT}, {WD, DRIFT}, {DASH, FH, DROP}):
            with self.subTest(run=lines):
                m.shown(lines)
                draws = m.draws()
                if lines & {SH, WD, DRIFT}:
                    self.assertDrawn(draws[0], FOX, 20, 0, held=1, speed=speed, lines=lines)
                else:
                    self.assertEqual(draws, [])  # A run has no dash, full hop or drop line.

    def test_every_line_off_draws_nothing_and_forgets_where_they_were(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, cpu=True)
        m.draws()
        m.shown(set())
        self.assertEqual(m.draws(), [])
        self.assertEqual(m.anchor(0)[2], 0)
        m.shown(ALL_LINES)
        self.assertDrawn(m.draws()[0], FOX, 10, 0)

    def test_a_new_scene_forgets_where_they_were(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, cpu=True)
        m.draws()
        m.fn("TestSceneChange")
        self.assertEqual(m.anchor(0)[2], 0)
        self.assertEqual(m.info(LIVE), 0)
        self.assertEqual(m.draws(), [])

    # Holding them through landing lag and dashes.

    def test_a_wavedash_slides_across_the_lines_until_it_s_actionable(self):
        m = self.m
        m.fighter(0, FOX, 0, 0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 0, 0, state=KNEEBEND, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 0, 0)
        for x, frame in ((4, 1), (9, 4), (12.5, 9)):
            with self.subTest(x=x):
                m.fighter(0, FOX, x, 0, state=LANDINGFALLSPECIAL, frame=frame, cpu=True)
                self.assertDrawn(m.draws()[0], FOX, 0, 0, line=0)  # Whole, not eaten.
        m.fighter(0, FOX, 13, 0, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 13, 0)

    def test_landing_lag_holds_them_until_the_landing_can_act(self):
        m = self.m
        m.fighter(0, FOX, 0, 0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 10, 20, air=True, state=JUMPF, cpu=True)
        m.draws()
        m.fighter(0, FOX, 20, 0, state=LANDING, frame=3, interruptible=True, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 0, 0, line=0)
        m.fighter(0, FOX, 21, 0, state=LANDING, frame=4, interruptible=True, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 21, 0)
        m.fighter(0, FOX, 21, 20, air=True, state=FALL, cpu=True)
        m.draws()
        m.fighter(0, FOX, 25, 0, state=LANDINGFALLSPECIAL, frame=20, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 21, 0)
        for state in (LANDINGAIRN, LANDINGAIRLW):
            with self.subTest(state=state):
                m.fighter(0, FOX, 30, 0, state=state, frame=50, interruptible=True, cpu=True)
                self.assertDrawn(m.draws()[0], FOX, 21, 0)

    def test_a_waveland_keeps_them_on_the_floor_it_left_until_it_s_actionable(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 25, 30, air=True, state=JUMPF, cpu=True)
        m.draws()
        m.fighter(0, FOX, 30, 27.2, state=LANDINGFALLSPECIAL, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 10, 0)
        self.assertEqual(m.line(0), 1)
        m.fighter(0, FOX, 33, 27.2, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 33, 27.2)
        self.assertEqual(m.line(0), RIGHT_PLATFORM)

    def test_mr_game_and_watch_s_own_aerial_landings_are_landing_lag(self):
        m = self.m
        for kind, holds in ((GAW, True), (FOX, False)):
            for state in (350, 351, 352):
                with self.subTest(kind=kind, state=state):
                    m.fighter(0, kind, 0, 0, cpu=True)
                    m.draws()
                    m.fighter(0, kind, 8, 0, state=state, cpu=True)
                    self.assertDrawn(m.draws()[0], kind, 0 if holds else 8, 0, line=0 if holds else 1)

    def test_starting_in_landing_lag_places_them_at_its_feet(self):
        m = self.m
        m.fighter(0, FOX, 15, 0, state=LANDINGFALLSPECIAL, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 15, 0)
        m.fighter(0, FOX, 18, 0, state=LANDINGFALLSPECIAL, frame=3, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 15, 0)

    def test_a_dash_s_line_follows_it_back_and_ends_ahead_where_the_dash_does_and_its_hops_and_wavedash_follow(self):
        m = self.m
        m.lines(FLAT)
        dash = single(header_table()[FOX][1][0])
        initial = m.rows[FOX]["attrs"]["dash_initial_velocity"]
        m.fighter(0, FOX, 0, 0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 0, 0, state=DASH_STATE, speed=initial, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 0, 0, held=1, speed=initial, dash=0)
        self.assertEqual((m.held(0), m.dash(0)), ((0, 1, 0, 1), (1, 0)))
        for x, v in ((8, 2.1), (30, 2.2)):
            with self.subTest(x=x):
                m.fighter(0, FOX, x, 0, state=DASH_STATE, speed=v, cpu=True)
                draw = m.draws()[0]
                self.assertDrawn(draw, FOX, x, 0, held=1, eaten=x, speed=v, dash=0)
                self.assertEqual((m.anchor(0), m.held(0), m.dash(0), m.speed(0)),
                                 ((x, 0, 1), (x, 1, 0, 1), (1, 0), single(v)))
                # The dash line: its back half whole behind Fox, a dash back from where Fox is,
                # and its front from Fox to where the dash ends, gone once Fox is past it.
                front = [((x, 0), (dash, 0))] if x < dash else []
                self.assertEqual(sorted(segments(draw, DASH)), [((single(x - dash), 0), (x, 0))] + front)
                # The hops and the wavedash out of the dash now, ahead of Fox: each one piece from
                # its back end to its front, with both ticks, wherever the dash has got to.
                floors, ceiling = m.plan()
                lo, hi = floors[0][2], floors[0][3]
                for line in (SH, FH, WD):
                    s, e = single(x + lo[line]), single(x + hi[line])
                    y = -BELOW if line == WD else 0  # The wavedash's is a little below the floor.
                    self.assertEqual(segments(draw, line), [((s, y), (e, y))])
                    self.assertEqual(sorted(segments(draw, line, ticks=True)),
                                     [((s, y), (s, y - 1.5)), ((e, y), (e, y + 3))])
                self.assertEqual((hi[DJ], hi[DROP], ceiling[DJ]), (0, 0, 0))  # (Its gray is the full hop.)
                self.assertGreater(ceiling[FH], ceiling[SH])
                self.assertGreater(hi[FH], hi[SH])
                self.assertGreater(hi[SH], hi[WD])

    def test_a_dash_s_line_is_drawn_over_its_other_lines_and_their_ticks(self):
        m = self.m
        m.lines(FLAT)
        m.fighter(0, FOX, 0, 0, state=DASH_STATE, cpu=True)
        m.draws()
        m.fighter(0, FOX, 6, 0, state=DASH_STATE, speed=2.1, cpu=True)
        outline, lines, dash_line = (b[4] for b in m.batches())
        # The other lines and all their ticks first, with no dash; then the dash's own batch,
        # its line and then its tick.
        self.assertNotIn(color(DASH), {v[3] for v in lines})
        self.assertTrue([p for p in zip(lines[::2], lines[1::2]) if p[0][0] == p[1][0]])
        self.assertEqual({v[3] for v in dash_line}, {color(DASH)})
        pairs = list(zip(dash_line[::2], dash_line[1::2]))
        self.assertEqual([a[0] == b[0] for a, b in pairs], [False, False, True, True])  # Both halves, both far ticks.

    def test_every_fighter_s_dash_line_is_drawn_over_every_fighter_s_other_lines(self):
        m = self.m
        m.lines(FLAT)
        m.fighter(0, FOX, -10, 0)
        m.fighter(1, MARTH, 5, 0, state=DASH_STATE, speed=1.5, cpu=True)
        m.fighter(2, FOX, 30, 0, state=RUN, speed=2.0, cpu=True)  # A run has no dash line.
        batches = m.batches()
        self.assertEqual([b[1] for b in batches], [36, 18] * 3 + [18, 18])
        for batch in batches[:6]:
            self.assertNotIn(color(DASH), {v[3] for v in batch[4]})
        for batch in batches[6:]:
            self.assertEqual({v[3] for v in batch[4]}, {color(DASH)})
        draws = m.draws()
        self.assertDrawn(draws[0], FOX, -10, 0)
        self.assertDrawn(draws[1], MARTH, 5, 0, held=1, speed=1.5, dash=5)
        self.assertDrawn(draws[2], FOX, 30, 0, held=1, speed=2.0)

    def test_the_wavedash_is_a_little_below_its_floor_and_under_the_other_lines(self):
        m = self.m
        m.lines(STAGE)
        m.fighter(0, FOX, -10, 0, state=DASH_STATE, speed=2.0, cpu=True)
        draw = m.draws()[0]
        wd = segments(draw, WD)
        self.assertTrue(wd)
        self.assertEqual({y for piece in wd for _, y in piece}, {-BELOW})
        # Its ticks come off the lowered line: a tall one up at its far end, a short one down at its start.
        self.assertEqual(sorted(t[1][1] - t[0][1] for t in segments(draw, WD, ticks=True)), [-1.5, 3])
        self.assertTrue(all(t[0][1] == -BELOW for t in segments(draw, WD, ticks=True)))
        # The rest stay on the floor.
        for line in (SH, FH, DASH):
            self.assertTrue(all(y == 0 for piece in segments(draw, line) if piece[0][1] <= 0 for _, y in piece))
        # Its drift is as low, all of it.
        drift = segments(draw, DRIFT)
        self.assertTrue(drift)
        self.assertEqual({y for piece in drift for _, y in piece}, {-BELOW})
        self.assertTrue(all(t[0][1] == -BELOW for t in segments(draw, DRIFT, ticks=True)))
        # On the floor they're on, the drift is drawn first and then the wavedash, under the rest.
        firsts = list(dict.fromkeys(v[3] for v in draw[4] if v[1] <= 0))
        self.assertEqual(firsts[:2], [color(DRIFT), color(WD)])
        # Standing, it's a wavedash in place, below the floor too.
        m.fighter(0, FOX, -10, 0)
        self.assertEqual({y for piece in segments(m.draws()[0], WD) for _, y in piece}, {-BELOW})

    def test_a_dash_left_draws_to_the_left_and_eats_its_left_half_while_its_right_half_follows(self):
        m = self.m
        m.lines(FLAT)
        dash = single(header_table()[FOX][1][0])
        m.fighter(0, FOX, 10, 0, state=DASH_STATE, facing=-1, speed=-2.0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 4, 0, state=DASH_STATE, facing=-1, speed=-2.2, cpu=True)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 4, 0, held=-1, eaten=6, speed=2.2, dash=10)
        self.assertEqual((m.held(0), m.speed(0)), ((6, -1, 0, 1), single(2.2)))
        floors, _ = m.plan()
        for line in (SH, FH, WD):
            lo, hi = floors[0][2][line], floors[0][3][line]
            y = -BELOW if line == WD else 0
            self.assertEqual(segments(draw, line), [((single(4 - hi), y), (single(4 - lo), y))])
        self.assertEqual(sorted(segments(draw, DASH)), [((single(10 - dash), 0), (4, 0)),
                                                        ((4, 0), (single(4 + dash), 0))])

    def test_a_dash_back_is_a_new_dash(self):
        m = self.m
        m.fighter(0, FOX, 0, 0, state=DASH_STATE, cpu=True)
        m.draws()
        m.fighter(0, FOX, 10, 0, state=DASH_STATE, speed=2.0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 10, 0, state=DASH_STATE, facing=-1, speed=1.0, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 10, 0, held=-1, speed=-1.0, dash=10)
        self.assertEqual(m.speed(0), -1.0)  # Still sliding the old way.
        # Sliding on past where it turned, its line ahead still starts at Fox, behind where the
        # dash started.
        m.fighter(0, FOX, 10.5, 0, state=DASH_STATE, facing=-1, speed=0.5, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 10.5, 0, held=-1, eaten=-0.5, speed=-0.5, dash=10)
        self.assertEqual(m.held(0)[0], -0.5)
        m.fighter(0, FOX, 6, 0, state=DASH_STATE, facing=-1, speed=-2.0, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 6, 0, held=-1, eaten=4, speed=2.0, dash=10)
        m.fighter(0, FOX, 5, 0, state=TURN, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 5, 0)
        m.fighter(0, FOX, 5, 0, state=DASH_STATE, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 5, 0, held=1, dash=5)

    def test_a_dash_again_the_same_way_is_a_new_dash(self):
        """A foxtrot enters Dash again, its frames starting over: its line ahead is whole again
        from where Fox is, not what's left of the first dash's, which is gone once Fox is past it."""
        m = self.m
        m.lines(FLAT)
        dash = single(header_table()[FOX][1][0])
        m.fighter(0, FOX, 0, 0, state=DASH_STATE, cpu=True)
        m.draws()
        m.fighter(0, FOX, 18, 0, state=DASH_STATE, frame=9, speed=2.2, cpu=True)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 18, 0, held=1, eaten=18, speed=2.2, dash=0)
        self.assertEqual(sorted(segments(draw, DASH)), [((single(18 - dash), 0), (18, 0)), ((18, 0), (dash, 0))])
        self.assertEqual(m.draws()[0], draw)  # Drawn again on the same frame, or paused: the same dash.
        m.fighter(0, FOX, 20, 0, state=DASH_STATE, frame=0, speed=2.0, cpu=True)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 20, 0, held=1, speed=2.0, dash=20)
        self.assertEqual(sorted(segments(draw, DASH)),
                         [((single(20 - dash), 0), (20, 0)), ((20, 0), (single(20 + dash), 0))])
        self.assertEqual((m.held(0), m.dash(0)), ((0, 1, 0, 1), (1, 20)))
        # And it goes on from there.
        m.fighter(0, FOX, 26, 0, state=DASH_STATE, frame=3, speed=2.1, cpu=True)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 26, 0, held=1, eaten=6, speed=2.1, dash=20)
        self.assertEqual(sorted(segments(draw, DASH)),
                         [((single(26 - dash), 0), (26, 0)), ((26, 0), (single(20 + dash), 0))])

    def test_a_jump_out_of_a_dash_keeps_its_lines_where_it_pressed_jump(self):
        m = self.m
        m.fighter(0, FOX, 0, 0, state=DASH_STATE, speed=2.0, cpu=True)
        m.draws()
        m.fighter(0, FOX, 2, 0, state=DASH_STATE, speed=2.1, cpu=True)
        m.draws()
        m.fighter(0, FOX, 5, 0, state=KNEEBEND, speed=1.9, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 2, 0, held=1, eaten=5, speed=2.1, dash=0)
        m.fighter(0, FOX, 25, 30, air=True, state=JUMPF, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 2, 0, held=1, eaten=5, speed=2.1, dash=0)
        self.assertEqual(m.held(0), (5, 1, 0, 0))
        m.fighter(0, FOX, 35, 27.2, state=LANDING, interruptible=True, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 2, 0, held=1, eaten=5, speed=2.1, dash=0)
        m.fighter(0, FOX, 36, 27.2, state=DASH_STATE, cpu=True)  # A new dash, on the platform.
        self.assertDrawn(m.draws()[0], FOX, 36, 27.2, held=1, dash=36)
        m.fighter(0, FOX, 40, 27.2, cpu=True)  # Stopped: whole standing lines again.
        self.assertDrawn(m.draws()[0], FOX, 40, 27.2)
        self.assertEqual((m.held(0), m.dash(0)), ((0, 0, 0, 0), (0, 40)))

    def test_the_dash_plan_is_the_mirror_s_for_every_character(self):
        m = self.m
        mirror = Mirror(STAGE, m.pass_vy, m.common)
        serial = 0
        for kind in range(27):
            top = m.rows[kind]["attrs"]["dash_max_velocity"]
            # Forward at the dash's top speed, left, and still sliding back at its start.
            for x, y, v, facing in ((-10, 0, top, 1), (-40, 27.2, -0.8 * top, -1), (5, TOP, -0.4, 1)):
                with self.subTest(kind=kind, x=x, y=y):
                    serial += 1
                    m.fn("TestSet", 1, serial)  # A new dash each time.
                    m.fighter(0, kind, x, y, state=DASH_STATE, speed=v, facing=facing)
                    draws = m.draws()
                    speed = single(facing * single(v))
                    anchor = dict(x=single(x), y=single(y), line=m.ground(x, y), dir=facing, eaten=0.0, dash=True,
                                  dash_x=single(x), speed=speed)
                    want = mirror.plan(kind, m.rows[kind]["attrs"], anchor)
                    floors, ceiling = m.plan()
                    self.assertEqual(ceiling, want["ceiling"])
                    self.assertEqual(m.drift_back(), want["drift_back"])
                    self.assertEqual(len(floors), len(want["floors"]))
                    for got, f in zip(floors, want["floors"]):
                        self.assertEqual(got[:4], (f["h"], f["chain"], f["lo"], f["hi"]))
                    self.assertEqual(len(draws), 1)
                    self.assertDrawn(draws[0], kind, x, y, held=facing, speed=speed, dash=x)

    def test_a_dash_s_hops_land_within_a_frame_of_the_full_model_on_every_dash_frame(self):
        """The lines on each dash frame are a jump pressed on the next: the script's full
        per-frame model of that jump (the dash, jumpsquat and the hop with the ECB posed every
        frame, holding forward) lands within one frame's drift of each hop line's front end."""
        import threat_ranges as tr
        m = self.m
        table = Mirror(STAGE, m.pass_vy).table
        with open(ISO, "rb") as iso:
            import fighter_move_data as fmd
            co = fmd.archive(fmd.read_file(iso, "PlCo.dat"))
            for kind, prefix in enumerate(tr.jt.CAST):
                if prefix is None:
                    continue
                ft = tr.Fighter(iso, prefix, kind, co)
                frames = tr.dash_frames(ft)
                xs, vs = tr.dash(ft, m.common, frames)
                for n in range(2, frames + 2):
                    for full in (False, True):
                        with self.subTest(kind=kind, frame=n, full=full):
                            (reach,), _ = tr.hop_reach(ft.a, table[kind], m.common, vs[n - 1], [0.0], full)
                            x, vx = tr.takeoff(ft, m.common, n)
                            land = tr.jump(ft, m.common, x, vx, full, 1)[0]
                            self.assertLessEqual(abs(xs[n - 1] + reach[1] - land), 1.5)

    # A run's lines.

    def test_a_run_switches_to_its_lines_and_follows_the_fighter(self):
        m = self.m
        speed = self.m.rows[FOX]["attrs"]["dash_max_velocity"]
        m.fighter(0, FOX, -60, 0, state=DASH_STATE, cpu=True)
        m.draws()
        m.fighter(0, FOX, -39, 0, state=DASH_STATE, speed=2.0, cpu=True)
        m.draws()
        for state, x, v in ((RUN, -30, 2.1), (RUNDIRECT, -25, speed), (RUN, -20, speed), (RUNBRAKE, -15, 1.4)):
            with self.subTest(state=state, x=x):
                m.fighter(0, FOX, x, 0, state=state, speed=v, cpu=True)
                self.assertDrawn(m.draws()[0], FOX, x, 0, held=1, speed=v)
                self.assertEqual(m.anchor(0), (x, 0, 1))
                self.assertEqual(m.held(0), (0, 1, 1, 0))
                self.assertEqual(m.speed(0), single(v))
        m.fighter(0, FOX, -10, 0, cpu=True)  # Stopped: whole standing lines where it stands.
        self.assertDrawn(m.draws()[0], FOX, -10, 0)
        self.assertEqual(m.held(0), (0, 0, 0, 0))

    def test_a_run_shows_its_short_hop_and_wavedash_ahead_with_start_ticks(self):
        m = self.m
        m.lines(FLAT)
        speed = self.m.rows[FOX]["attrs"]["dash_max_velocity"]
        m.fighter(0, FOX, 0, 0, state=RUN, speed=speed, cpu=True)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 0, 0, held=1, speed=speed)
        floors, ceiling = m.plan()
        lo, hi = floors[0][2], floors[0][3]
        for line in (DASH, FH, DROP, DJ):  # (The run's double jump is commented out.)
            self.assertEqual(segments(draw, line), [])
        self.assertEqual((hi[DASH], hi[FH], hi[DROP], hi[DJ]), (0, 0, 0, 0))
        self.assertEqual((ceiling[DASH], ceiling[FH], ceiling[DROP], ceiling[DJ], ceiling[WD]), (0, 0, 0, 0, 0))
        for line in (SH, WD):
            with self.subTest(line=line):
                # One piece, from the back end to the front, ahead of the fighter only (the
                # wavedash's a little below the floor).
                y = -BELOW if line == WD else 0
                self.assertEqual(segments(draw, line), [((lo[line], y), (hi[line], y))])
                self.assertEqual(sorted(segments(draw, line, ticks=True)),
                                 [((lo[line], y), (lo[line], y - 1.5)), ((hi[line], y), (hi[line], y + 3))])
        # The back wavedash lands behind where Fox pressed jump.
        self.assertLess(lo[WD], 0)
        self.assertGreater(hi[SH], hi[WD])
        # The wavedash and its drift are drawn first, under the short hop, though it reaches farther.
        firsts = list(dict.fromkeys(v[3] for v in draw[4]))
        self.assertEqual(firsts[:3], [color(DRIFT), color(WD), color(SH)])

    def test_a_run_s_or_dash_s_drift_goes_on_past_both_of_its_wavedash_s_ends(self):
        """A wavedash forward slides on ahead of its line's front end and one back behind its back
        end, with nothing in between, even with the Wavedash row Off, and no start ticks. The air
        dodge replaces the run's speed, so both slides are as long as a wavedash in place's."""
        m = self.m
        m.lines(FLAT)
        serial = 0
        for kind in (FOX, LUIGI, POPO):
            speed = m.rows[kind]["attrs"]["dash_max_velocity"]
            m.fighter(0, kind, 0, 0)
            (start, _), (end, _) = sorted(segments(m.draws()[0], DRIFT))[1]
            for state, way in ((RUN, 1), (RUN, -1), (DASH_STATE, 1), (DASH_STATE, -1)):
                for lines in (ALL_LINES, ALL_LINES - {WD}, {DRIFT}):
                    with self.subTest(kind=kind, state=state, way=way, lines=lines):
                        m.shown(lines)
                        serial += 1
                        m.fn("TestSet", 1, serial)  # A new dash each time.
                        m.fighter(0, kind, 10, 0, state=state, facing=way, speed=way * speed)
                        draw = m.draws()[0]
                        back, forward = (m.run(0, what, speed) for what in (RUN_WD_BACK, RUN_WD))
                        back_stop, stop = (m.run(0, what, speed) for what in (RUN_STOP_BACK, RUN_STOP))
                        self.assertLess(back_stop, back)
                        self.assertGreater(stop, forward)
                        self.assertAlmostEqual(stop - forward, end - start, places=3)
                        self.assertAlmostEqual(back - back_stop, end - start, places=3)
                        want = sorted(tuple(sorted((single(10 + way * a), single(10 + way * b))))
                                      for a, b in ((back_stop, back), (forward, stop)))
                        got = sorted((a[0], b[0]) for a, b in segments(draw, DRIFT))
                        for g, w in zip(got, want, strict=True):
                            self.assertAlmostEqual(g[0], w[0], places=3)
                            self.assertAlmostEqual(g[1], w[1], places=3)
                        ticks = segments(draw, DRIFT, ticks=True)
                        self.assertEqual([b[1] - a[1] for a, b in ticks], [3, 3])  # Only where each slide stops.
                        for (x, _), w in zip(sorted(a for a, _ in ticks), (want[0][0], want[1][1]), strict=True):
                            self.assertAlmostEqual(x, w, places=3)
            m.shown(ALL_LINES)

    def test_a_run_left_draws_to_the_left(self):
        m = self.m
        m.lines(FLAT)
        m.fighter(0, FOX, 20, 0, state=RUN, facing=-1, speed=-2.0, cpu=True)
        draw = m.draws()[0]
        self.assertDrawn(draw, FOX, 20, 0, held=-1, speed=2.0)
        self.assertEqual(m.held(0), (0, -1, 1, 0))
        self.assertEqual(m.speed(0), 2.0)
        floors, _ = m.plan()
        for line in (SH, WD):
            lo, hi = floors[0][2][line], floors[0][3][line]
            y = -BELOW if line == WD else 0
            self.assertEqual(segments(draw, line), [((single(20 - hi), y), (single(20 - lo), y))])

    def test_runbrake_and_turnrun_go_the_way_the_speed_does(self):
        m = self.m
        m.lines(FLAT)
        # TurnRun faces the new way while it's still sliding the old way.
        m.fighter(0, FOX, 0, 0, state=TURNRUN, facing=-1, speed=1.2, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 0, 0, held=1, speed=1.2)
        m.fighter(0, FOX, 1, 0, state=TURNRUN, facing=-1, speed=-0.4, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 1, 0, held=-1, speed=0.4)
        # Stopped, the way it faces.
        m.fighter(0, FOX, 1, 0, state=RUNBRAKE, facing=-1, speed=0.0, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 1, 0, held=-1, speed=0.0)
        self.assertEqual(m.held(0), (0, -1, 1, 0))

    def test_a_jump_or_wavedash_out_of_a_run_keeps_them_where_it_pressed_jump(self):
        m = self.m
        m.fighter(0, FOX, -30, 0, state=RUN, speed=2.2, cpu=True)
        m.draws()
        m.fighter(0, FOX, -28, 0, state=KNEEBEND, speed=1.9, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, -30, 0, held=1, speed=2.2)
        # A wavedash: through the air dodge and the landing's slide.
        m.fighter(0, FOX, -24, 1, air=True, state=236, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, -30, 0, line=0, held=1, speed=2.2)
        m.fighter(0, FOX, -20, 0, state=LANDINGFALLSPECIAL, frame=3, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, -30, 0, line=0, held=1, speed=2.2)
        m.fighter(0, FOX, -10, 0, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, -10, 0)
        # A jump, landing on a platform.
        m.fighter(0, FOX, 0, 0, state=RUN, speed=2.2, cpu=True)
        m.draws()
        m.fighter(0, FOX, 2, 0, state=KNEEBEND, speed=1.9, cpu=True)
        m.draws()
        m.fighter(0, FOX, 20, 30, air=True, state=JUMPF, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 0, 0, held=1, speed=2.2)
        m.fighter(0, FOX, 30, 27.2, state=LANDING, frame=1, interruptible=True, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 0, 0, held=1, speed=2.2)
        m.fighter(0, FOX, 31, 27.2, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 31, 27.2)

    def test_starting_in_a_run_follows_from_there(self):
        m = self.m
        m.fighter(0, FOX, 10, 0, state=RUN, speed=2.2, cpu=True)
        self.assertDrawn(m.draws()[0], FOX, 10, 0, held=1, speed=2.2)

    def test_no_run_draws_a_double_jump_line(self):
        """The run's double jump is commented out, for everyone. The table still gives the six
        special double jumps no length, for if it comes back."""
        m = self.m
        m.lines(FLAT)
        for kind in range(27):
            with self.subTest(kind=kind):
                m.fighter(0, kind, 0, 0, state=RUN, speed=1.2, cpu=True)
                draw = m.draws()[0]
                self.assertEqual(header_table()[kind][1][7] == 0, kind in SPECIAL_DOUBLE_JUMPS)
                self.assertEqual(segments(draw, DJ), [])
                self.assertTrue(segments(draw, SH))

    def test_the_run_plan_is_the_mirror_s_for_every_character(self):
        m = self.m
        mirror = Mirror(STAGE, m.pass_vy, m.common)
        for kind in range(27):
            top = m.rows[kind]["attrs"]["dash_max_velocity"]
            for x, y, v in ((-10, 0, top), (-40, 27.2, -0.9 * top), (5, TOP, 0.5)):
                with self.subTest(kind=kind, x=x, y=y):
                    m.fighter(0, kind, x, y, state=RUN, speed=v, facing=-1 if v < 0 else 1)
                    draws = m.draws()
                    anchor = dict(x=single(x), y=single(y), line=m.ground(x, y), dir=-1 if v < 0 else 1, eaten=0.0,
                                  run=True, speed=single(abs(v)))
                    want = mirror.plan(kind, m.rows[kind]["attrs"], anchor)
                    floors, ceiling = m.plan()
                    self.assertEqual(ceiling, want["ceiling"])
                    self.assertEqual(m.drift_back(), want["drift_back"])
                    self.assertEqual(len(floors), len(want["floors"]))
                    for got, f in zip(floors, want["floors"]):
                        self.assertEqual(got[:4], (f["h"], f["chain"], f["lo"], f["hi"]))
                    self.assertEqual(len(draws), 1)
                    self.assertDrawn(draws[0], kind, x, y, held=anchor["dir"], speed=abs(v))

    def test_the_run_flights_are_the_script_s_bit_for_bit(self):
        import threat_ranges as tr
        m = self.m
        table = Mirror(STAGE, m.pass_vy).table
        for kind in range(27):
            m.fighter(0, kind, 0, 0)
            a, row, c = m.rows[kind]["attrs"], table[kind], m.common
            # A dash's speed can be negative: still sliding back as it starts.
            for v in (a["dash_max_velocity"], a["walk_max_vel"], 0.3, 0.0, -0.6):
                v = single(v)
                with self.subTest(kind=kind, v=v):
                    for full, stick, fast, what in ((full, *flight) for full in (False, True) for flight in
                                                    ((1.0, False, RUN_SH), (-1.0, True, RUN_SH_FAST),
                                                     (-1.0, False, RUN_SH_FLOAT))):
                        l = tr.run_launch(a, row, c, v, stick, full, fast)
                        hop = RUN_FULL if full else 0
                        if what == RUN_SH:
                            self.assertEqual((m.run(0, hop + RUN_TAKEOFF_X, v), m.run(0, hop + RUN_TAKEOFF_VX, v)),
                                             (l["x"], l["vx"]))
                        if what == RUN_SH_FAST:
                            self.assertEqual(m.run(0, hop + RUN_TAKEOFF_BACK_VX, v), l["vx"])
                        for h in (0.0, 27.2, -27.2, -TOP, 3.5):
                            land, apex = tr.fly_launch(a, row, l, [single(h)])
                            self.assertEqual(m.run(0, hop + what, v, h), land[0])
                            if what == RUN_SH:
                                self.assertEqual(m.run(0, hop + RUN_SH_APEX, v, h), apex)
                    self.assertEqual((m.run(0, RUN_WD, v), m.run(0, RUN_WD_BACK, v)),
                                     (tr.wavedash(a, c, v, 1.0), tr.wavedash(a, c, v, -1.0)))
                    self.assertEqual((m.run(0, RUN_STOP, v), m.run(0, RUN_STOP_BACK, v)),
                                     (tr.wavedash_drift(a, c, v, 1.0), tr.wavedash_drift(a, c, v, -1.0)))
                    if row["dj_frames"] == 0:
                        continue
                    for h in (0.0, 27.2, TOP, -27.2):
                        far, top = tr.double_jump(a, row, c, v, False, [single(h)])
                        near, _ = tr.double_jump(a, row, c, v, True, [single(h)])
                        self.assertEqual((m.run(0, RUN_DJ, v, h), m.run(0, RUN_DJ_BACK, v, h),
                                          m.run(0, RUN_DJ_TOP, v, h)), (far[0], near[0], top))

    def test_the_run_short_hop_lands_within_a_frame_of_the_full_model(self):
        """As the standing hops: the run's short hop forward with the table's ECB bottoms lands
        within one frame's drift of the script's per-frame model."""
        import threat_ranges as tr
        m = self.m
        table = Mirror(STAGE, m.pass_vy).table
        with open(ISO, "rb") as iso:
            import fighter_move_data as fmd
            co = fmd.archive(fmd.read_file(iso, "PlCo.dat"))
            for kind, prefix in enumerate(tr.jt.CAST):
                if prefix is None:
                    continue
                ft = tr.Fighter(iso, prefix, kind, co)
                for v in (ft.a["dash_max_velocity"], ft.a["walk_max_vel"], 0.5):
                    with self.subTest(kind=kind, v=v):
                        l = tr.run_launch(ft.a, table[kind], m.common, single(v), 1.0, False, False)
                        land = tr.fly_launch(ft.a, table[kind], l, [0.0])[0][0]
                        self.assertLessEqual(abs(land - tr.jump(ft, m.common, l["x"], l["vx"], False, 1)[0]), 1.5)

    def test_a_run_s_lines_fit_in_a_frame(self):
        """Every fighter running at once on the Battlefield-like stage: the GX pass, planning and
        drawing all six, each its outline and then its lines, finishes within 1.5 million instructions (a frame is about 8 million
        cycles; each runner is about 21,000 to 30,000, a dash 46,000 to 68,000 and standing 38,000 to 52,000).
        It was the costliest by far, 120,000 to 200,000 a runner, while it searched the run's double jump."""
        m = self.m
        m.fn("TestSet", 0, m.everyone())
        for ply, (kind, x) in enumerate(((MARIO, -50), (MARIO, -30), (FALCON, -10), (MARTH, 10), (FOX, 30),
                                         (GANONDORF, 50))):
            m.fighter(ply, kind, x, 0, state=RUN, speed=m.rows[kind]["attrs"]["dash_max_velocity"], cpu=True)
        m.fifo = []
        m.call(m.symbols["TestStageGX"], 2, count=1500000)
        self.assertEqual(m.fn("TestBegins"), 12)


if __name__ == "__main__":
    unittest.main()
