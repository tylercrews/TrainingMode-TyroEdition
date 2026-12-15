"""src/hop_reach.h in Python, for the tests of the Hop Peak Lines: how far each hop drifts out
by its peak (reach), each floor's lines from a stage's collision lines (find), and each line's
fitted dashes (dashes). Also every collision line of a stage in melee.iso (stage_lines), with
the groups Pokémon Stadium's transformations switch on and off.

The game works in single precision and this in double, so compare with a small tolerance.
A stage line is (x0, y0, x1, y1, kinds, platform): kinds is CollLineDesc byte 0xD's low
nibble (FLOOR, CEIL, RIGHT, LEFT), platform its byte 0xE bit 0, and only enabled lines are
given."""
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

TINY, JOIN, ABOVE, SHORTEST, MERGE = .001, .05, .1, 2.0, .5  # HOP_TINY .. HOP_MERGE
SUNK = 1.0  # SUNK_PLATFORM
DARK, BASE, LIGHT = range(3)  # SHADE_*
FLOOR, CEIL, RIGHT, LEFT = 1, 2, 4, 8  # CollLineDesc byte 0xD: is_floor, is_ceil, is_right, is_left.
FLY_FRAMES = 300  # THREAT_FLY_FRAMES


def f32(value):
    return struct.unpack(">f", struct.pack(">f", value))[0]


def reach(a, velocity):
    """HopReach: how far a standing hop at `velocity` drifts out, stick held out, by the last
    frame it rises (threat_ranges.py's flight, without JumpF's clamp). a: threat_ranges.py's
    attribute names."""
    import threat_ranges as tr
    l = tr.launch(0.0, min(a['jump_h_init'], a['jump_h_max']), velocity, 1.0, False, True, False, 0.0, 0.0)
    b, out = tr.body(l), 0.0
    for _ in range(1, FLY_FRAMES):
        tr.step(a, {'ecb_fall': 0.0}, l, b)
        if not b['vy'] > 0:
            break
        out = b['x']
    return out


def seg_y(x0, y0, x1, y1, x):
    return y0 + (y1 - y0) * (x - x0) / (x1 - x0)


class Hop:
    """HopLines: the work and its answer, from HopLines_Find."""

    def __init__(self, lines, heights, reaches, top=-1, randall=-1):
        """lines: the stage's enabled lines, by index (None for one that's off); top: the top
        platform's line (FindPlatform(0)'s), or -1; randall: a line to leave out."""
        self.solid, self.piece, self.floor, self.line = [], [], [], []
        for i, line in enumerate(lines):
            if line is None or i == randall:
                continue
            x0, y0, x1, y1, kinds, platform = line
            if x0 > x1:
                x0, y0, x1, y1 = x1, y1, x0, y0
            if not platform and kinds & 0xF and x1 - x0 >= TINY:
                self.solid.append((x0, y0, x1, y1))
        for i, line in enumerate(lines):
            if line is None or i == randall:
                continue
            x0, y0, x1, y1, kinds, platform = line
            if x0 > x1:
                x0, y0, x1, y1 = x1, y1, x0, y0
            if kinds & FLOOR and x1 - x0 >= .01:
                self.pieces(i, (x0, y0), (x1, y1), platform)
        self.chain(top)
        for f in range(len(self.floor)):
            for hop, (h, d) in enumerate(zip(heights, reaches)):
                self.raise_(f, hop, h, d)
        self.merge()

    def inside(self, x, y):
        return sum(1 for s in self.solid if s[0] <= x < s[2] and seg_y(*s, x) > y) % 2 == 1

    def blocked(self, x, y0, y1):
        return any(s[0] <= x < s[2] and y0 < seg_y(*s, x) < y1 for s in self.solid)

    @staticmethod
    def brk(breaks, x, lo, hi):
        if lo < x < hi:
            breaks.append(x)

    def cross(self, breaks, s, x0, y0, x1, y1, up, lo, hi):
        l, r = max(s[0], x0), min(s[2], x1)
        if not r > l:
            return
        dl = seg_y(*s, l) - (seg_y(x0, y0, x1, y1, l) + up)
        dr = seg_y(*s, r) - (seg_y(x0, y0, x1, y1, r) + up)
        if (dl < 0 < dr) or (dl > 0 > dr):
            self.brk(breaks, l + (r - l) * dl / (dl - dr), lo, hi)

    def pieces(self, line, a, b, platform):
        breaks = []
        for s in self.solid:
            if not (s[2] > a[0] and s[0] < b[0]):
                continue
            self.brk(breaks, s[0], a[0], b[0])
            self.brk(breaks, s[2], a[0], b[0])
            self.cross(breaks, s, a[0], a[1], b[0], b[1], 0, a[0], b[0])
        breaks.sort()
        y = lambda x: seg_y(a[0], a[1], b[0], b[1], x)
        open_, u = False, a[0]
        for v in breaks + [b[0]]:
            if v - u > TINY:
                m = (u + v) * .5
                ok = not self.inside(m, y(m) + ABOVE) and not (platform and self.inside(m, y(m) - SUNK))
                if ok and open_:
                    self.piece[-1].update(x1=v, y1=y(v))
                elif ok:
                    self.piece.append(dict(x0=u, y0=y(u), x1=v, y1=y(v), line=line, platform=platform, used=False))
                    open_ = True
                else:
                    open_ = False
            u = v

    @staticmethod
    def point(run, x, y):
        """Hop_Point."""
        p = run['points']
        if p and not x > p[-1][0] + TINY:
            return
        if len(p) >= 2:
            (ax, ay), (bx, by) = p[-2], p[-1]
            if abs((by - ay) / (bx - ax) - (y - by) / (x - bx)) < 1e-4:
                p[-1] = (x, y)
                return
        p.append((x, y))

    @staticmethod
    def meets(ax, ay, bx, by):
        return abs(ax - bx) < JOIN and abs(ay - by) < JOIN

    def chain(self, top):
        for pass_ in range(2):
            for i, p in enumerate(self.piece):
                if p['used'] or (not pass_ and any(q is not p and self.meets(p['x0'], p['y0'], q['x1'], q['y1'])
                                                   for q in self.piece)):
                    continue
                f = dict(points=[], shade=BASE, hop=0)
                solid = platform = 0.0
                light = False
                self.point(f, p['x0'], p['y0'])
                at = i
                while at >= 0:
                    p = self.piece[at]
                    p['used'] = True
                    self.point(f, p['x1'], p['y1'])
                    if p['platform']:
                        platform += p['x1'] - p['x0']
                    else:
                        solid += p['x1'] - p['x0']
                    light = light or p['line'] == top
                    at = next((j for j, q in enumerate(self.piece) if not q['used'] and q is not p and
                               self.meets(q['x0'], q['y0'], p['x1'], p['y1'])), -1)
                if len(f['points']) < 2:
                    continue
                f['shade'] = LIGHT if light else DARK if solid >= platform else BASE
                self.floor.append(f)

    @staticmethod
    def at(p, x):
        """Hop_At."""
        if x <= p[0][0]:
            return p[0][1]
        for (ax, ay), (bx, by) in zip(p, p[1:]):
            if x <= bx:
                return seg_y(ax, ay, bx, by, x)
        return p[-1][1]

    def raise_(self, floor, hop, h, d):
        f = self.floor[floor]
        p = f['points']
        lo, hi = p[0][0] - d, p[-1][0] + d
        breaks = []
        for x, _ in p:
            self.brk(breaks, x, lo, hi)
        for s in self.solid:
            if not (s[2] > lo and s[0] < hi):
                continue
            self.brk(breaks, s[0], lo, hi)
            self.brk(breaks, s[2], lo, hi)
            for rise in (0, h):
                self.cross(breaks, s, lo, p[0][1], p[0][0], p[0][1], rise, lo, hi)
                for (ax, ay), (bx, by) in zip(p, p[1:]):
                    self.cross(breaks, s, ax, ay, bx, by, rise, lo, hi)
                self.cross(breaks, s, p[-1][0], p[-1][1], hi, p[-1][1], rise, lo, hi)
        breaks.sort()
        count = len(breaks)
        edge = lambda k: breaks[k - 1] if k else lo
        end = lambda k: breaks[k] if k < count else hi
        clear, first, last = [], -1, count
        for k in range(count + 1):
            u, v = edge(k), end(k)
            m = (u + v) * .5
            y = self.at(p, m)
            if k and v - u < TINY:
                clear.append(clear[-1])
            else:
                clear.append(not self.blocked(m, y + ABOVE, y + h) and not self.inside(m, y + h))
            if first < 0 and u >= p[0][0] - TINY:
                first = k
            if v <= p[-1][0] + TINY:
                last = k
        if first < 0:
            first = count
        from_, to = 0, count
        for k in range(first - 1, -1, -1):
            if not clear[k]:
                from_ = k + 1
                break
        for k in range(last + 1, count + 1):
            if not clear[k]:
                to = k - 1
                break
        k = from_
        while k <= to:
            if not clear[k]:
                k += 1
                continue
            e = k
            while e < to and clear[e + 1]:
                e += 1
            u, v = edge(k), end(e)
            k = e + 1
            if v - u < SHORTEST:
                continue
            line = dict(points=[], shade=f['shade'], hop=hop)
            self.point(line, u, self.at(p, u) + h)
            for x, y in p:
                if u < x < v:
                    self.point(line, x, y + h)
            self.point(line, v, self.at(p, v) + h)
            if len(line['points']) >= 2:
                self.line.append(line)

    @staticmethod
    def flat(line):
        p = line['points']
        return len(p) == 2 and abs(p[0][1] - p[1][1]) < TINY

    def merge(self):
        merged = True
        while merged:
            merged = False
            i = 0
            while i < len(self.line):
                j = i + 1
                while j < len(self.line):
                    a, b = self.line[i], self.line[j]
                    pa, pb = a['points'], b['points']
                    if (a['hop'] == b['hop'] and a['shade'] == b['shade'] and self.flat(a) and self.flat(b) and
                            abs(pa[0][1] - pb[0][1]) < MERGE and not pa[0][0] > pb[1][0] + JOIN and
                            not pb[0][0] > pa[1][0] + JOIN):
                        y = (pa[0][1] + pb[0][1]) * .5 if pa[0][1] != pb[0][1] else pa[0][1]
                        a['points'] = [(min(pa[0][0], pb[0][0]), y), (max(pa[1][0], pb[1][0]), y)]
                        del self.line[j]
                        merged = True
                    else:
                        j += 1
                i += 1


def find(lines, heights, reaches, top=-1, randall=-1):
    """HopLines_Find's lines: [(points, shade, hop)], in drawing order."""
    return [(l['points'], l['shade'], l['hop']) for l in Hop(lines, heights, reaches, top, randall).line]


def dashes(points, pattern, dot=0.0):
    """Hop_Dashes: the line through points' dashes (or groups of dots), each [(x, y), ...] (a
    dash over a corner has the corner in it), so that one starts at the line's start and one
    ends at its end (peak_dashes.fit); a lone one stretched over the line. With a dot, one that
    long halfway across each gap too (the lowest laser's dash-dots)."""
    dash, every, group, apart = (*pattern, 1, 0.0)[:4]
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    total = sum(lengths)
    unit = dash + (group - 1) * apart
    n = int((total - unit) / every + .5) if total > unit else 0
    if n > 0 and (total - unit) / n - unit < (every - unit) * .5:
        n -= 1
    space = (total - unit) / n if n > 0 else 0
    if n <= 0:
        if group < 2 or total <= dash:
            dash, group = total, 1
        else:
            apart = (total - dash) / (group - 1)
        unit = dash + (group - 1) * apart
    spans, s = [], 0.0
    for d in range(n + 1):
        spans += [(s + i * apart, s + i * apart + dash) for i in range(group)]
        if dot > 0 and d < n:
            m = s + (unit + space - dot) * .5
            spans.append((m, m + dot))
        s += space
    out = []
    for s, e in spans:
        at = 0.0
        for (a, b), length in zip(zip(points, points[1:]), lengths):
            lo, hi = max(s, at), min(e, at + length)
            if hi > lo and length > 0:
                t0, t1 = (lo - at) / length, (hi - at) / length
                out.append(((a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                            (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)))
            at += length
    return out


def vertices(found, patterns, dot=0.0):
    """The GX_LINES vertex pairs HopLines_Draw gives for find()'s lines: [((x, y), (x, y), shade, hop)]."""
    return [(a, b, shade, hop) for points, shade, hop in found for a, b in dashes(points, patterns[hop], dot)]


# ---- The stages in melee.iso ----

# Fountain's platform lines are joint-local in its DAT, so they go where the game starts them
# (notes/LEGAL-STAGE-PLATFORMS.md): the left at 16.125, the right at 22.125, the top at 42.75.
FOUNTAIN_PLATFORMS = {0: (-49.5, 16.125, -21, 16.125), 1: (21, 22.125, 49.5, 22.125),
                      2: (-14.25, 42.75, 14.25, 42.75)}
# Pokémon Stadium's collision groups for each form (dump: group 6 is always there, the base
# stage's underside and ledges; 4 the normal stage's floor and platforms; 1 and 2 Fire's, 3
# Grass's, 5 Rock's, 7 Water's; 0 the transformations' moving parts, which start disabled).
STADIUM_FORMS = {'normal': {4, 6}, 'fire': {1, 2, 6}, 'grass': {3, 6}, 'rock': {5, 6}, 'water': {6, 7}}


def stage_lines(filename, groups=None):
    """Every line of a stage's collision in melee.iso, by index: (x0, y0, x1, y1, kinds,
    platform), or None for one disabled in its flags or (groups given) outside those groups.
    Fountain's platforms go where the game starts them."""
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
        start, end = struct.unpack_from('>hh', dat, at)
        flags, more = struct.unpack_from('>2B', dat, at + 13)
        a = struct.unpack_from('>2f', dat, 32 + verts + start * 8)
        b = struct.unpack_from('>2f', dat, 32 + verts + end * 8)
        x0, y0, x1, y1 = (f32(v * scale) for v in (*a, *b))
        if filename == 'GrIz.dat' and more & 1 and i in FOUNTAIN_PLATFORMS:
            x0, y0, x1, y1 = FOUNTAIN_PLATFORMS[i]
        off = flags & 0x10 or (groups is not None and group_of.get(i) not in groups)
        out.append(None if off else (x0, y0, x1, y1, flags & 0xF, bool(more & 1)))
    return out


def top_platform(lines):
    """FindPlatform(0)'s line: the highest platform at least 10 wide over x = 0, or -1."""
    best, found = None, -1
    for i, line in enumerate(lines):
        if line is None or not line[4] & FLOOR or not line[5]:
            continue
        (ax, ay), (bx, by) = sorted(((line[0], line[1]), (line[2], line[3])))
        if bx - ax < 10 or ax > 0 or bx < 0:
            continue
        y = seg_y(ax, ay, bx, by, (ax + bx) * .5)
        if best is None or y > best:
            best, found = y, i
    return found
