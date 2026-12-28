"""Get hit by a jab while you're knocked down, and see what the stick does about it, with the game's own code.

A hit under 7% on someone who's lying down puts them in DownDamage: a small bounce they can't act out of. If they're
on the floor when it ends, they have to stand up (a jab reset). If they're still in the air, they're in Fall, and free.
So getting out is about being high enough for long enough, and the stick has two ways to put you higher:

    SDI   a push that's new during the hit's freeze (hitlag) moves you 6 units
    ASDI  a stick that's up as the freeze ends moves you 3

This is scripts/edge_cancel_landings.py's fighter on Final Destination's floor. ftCo_8009F0F0 takes the hit, and
everything after it is the game's: the launch, the stick, DownDamage's own callbacks and the collision, on every frame
in the game's order. The hits come from the crouch cancel table, and their knockback from scripts/crouch_cancel.py.

Frames count from the hit, on 0. The freeze is frames 1 to lag - 1, and it ends as `lag` starts, before that frame's stick
is read. So a push counts on 1 to lag - 1, and one on `lag` is a frame late.

Whose jab reaches someone on the floor is worked out from both of their poses, like scripts/crouch_cancel_spacing.py.

Run from the repository root, with melee.iso there:
    python scripts/jab_resets.py [character]            what it takes to get out of everyone's jab 1, or for one victim
    python scripts/jab_resets.py --trace FOX FALCO 40   Falco's frames when Fox's jab hits at 40%, each way
    python scripts/jab_resets.py --write                notes/jab-resets/'s spreadsheet and data file (needs openpyxl)
    python scripts/jab_resets.py --event                src/jab_reset_hits.h, for Jab Reset Training, from that data file
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
import os
from pathlib import Path
import struct
import sys
from typing import NamedTuple

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'tests'), str(ROOT / 'scripts')]
import numpy as np  # noqa: E402
import crouch_cancel as cc  # noqa: E402
import crouch_cancel_spacing as spacing  # noqa: E402
import crouch_cancel_whole as struck_by  # noqa: E402
import edge_cancel_landings as landings  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
import recovery_windows as r  # noqa: E402

OUT = ROOT / 'notes/jab-resets'
HEADER = ROOT / 'src/jab_reset_hits.h'
HITS = ROOT / 'notes/frame-curiosities/crouch-cancel/crouch-cancel.json'
(BOUND_U, WAIT_U, DAMAGE_U, STAND_U), (BOUND_D, WAIT_D, DAMAGE_D, STAND_D) = range(183, 187), range(191, 195)
FALL = 29
ON_THE_FLOOR = WAIT_U, STAND_U, WAIT_D, STAND_D
TAKE_HIT, UNLOCK_ECB = 0x8009F0F0, 0x8007D5BC
STICK_TIMERS, PRESS_TIMERS, HITLAG_END, VAR0 = 0x670, 0x67C, 0x21D8, 0x2340
MOST = 6  # The damage a reset can do (PlCo 0x428 is 7).
MOST_PERCENT = 200
# What the stick does: nothing, up since before the hit, up from frame 1, or a quarter circle: up, up and to the side, up.
NOTHING, HOLD, PUSH, ROLL = WAYS = 'nothing', 'hold', 'push', 'roll'
UP, SIDE = (0, 127), (90, 90)


class Reset(NamedTuple):
    end: int       # The state after DownDamage: FALL, or a stand, or DownWait if it's still in hitstun.
    frame: int     # When.
    height: float  # The feet over the floor then,
    peak: float    # and at the most.


class Downed(landings.Lander):
    """Someone lying on Final Destination."""
    allowed = [*landings.Lander.allowed, (0x8008D7F0, 0x8008E984), (0x800D5F58, 0x800D67C4), (0x80097E8C, 0x80098634),
               (0x8009F0F0, 0x8009F39C)]
    patches = {**landings.Lander.patches, 0x803222EC: game.returns(0), 0x8032233C: game.returns(0)}  # The crowd's.
    c_stick = 0, 0
    KEPT = 'state', 'frame', 'speed', 'length', 'flags', 'track', 'x', 'y', 'freeze'

    def __init__(self, name):
        super().__init__(name, 'Final Destination')
        spacing.open_iso(str(ROOT / 'melee.iso'))
        self.uc.mem_write(sim.COMMON + 0x240, struct.pack('>f', -1))  # Never the random spinning tumble.
        self.weight, = struct.unpack_from('>f', self.attributes, 0x88)
        self.lying = {}

    def lie(self, state=WAIT_D, frame=0):
        """At 0, facing right, this many frames into being down."""
        key = state, frame
        if key not in self.lying:
            self.freeze = 0
            self.land('nair', (-60., 60., 0.), 60., 0.)  # So the game's own landing finds the floor.
            self.ledge = 0., 0.
            self.enter(state, 0, 0, 1)
            self.uc.mem_write(sim.FIGHTER + STICK_TIMERS, b'\xFE' * 9)
            self.uc.mem_write(sim.FIGHTER + PRESS_TIMERS, b'\xFF' * 4)
            self.put(VAR0, struct.unpack('>i', bytes(self.uc.mem_read(sim.COMMON + 0x424, 4)))[0], '>i')
            for _ in range(frame):
                self.advance()
            self.set_ecb()
            self.lying[key] = bytes(self.uc.mem_read(sim.FIGHTER, 0x2400)), {k: getattr(self, k) for k in self.KEPT}
        data, kept = self.lying[key]
        self.uc.mem_write(sim.FIGHTER, data)
        for name, value in kept.items():
            setattr(self, name, list(value) if isinstance(value, list) else value)
        self.result, self.held, self.stick, self.c_stick = None, 0, (0, 0), (0, 0)
        return self

    def think(self, rows):
        self.press(self.held, *(int(v) for v in (*self.stick, *self.c_stick)))

    def struck(self, hit, percent, toward=1.):
        """The hit, at the end of a frame. `toward` is the way whoever hit them is. Whether it was a reset."""
        knockback = cc.knockback(spacing.COMMON, hit, percent, self.weight)
        s = struck_by
        for offset, value, form in ((s.PERCENT, float(percent + hit.damage), '>f'), (s.TAKEN, float(hit.damage), '>f'),
                                    (s.KNOCKBACK, knockback, '>f'), (s.ANGLE, hit.angle, '>I'), (s.REGION, 1, '>I'),
                                    (s.TOWARD, toward, '>f'), (s.ELEMENT, 0, '>I')):
            self.put(offset, value, form)
        self.call(TAKE_HIT, sim.GOBJ)
        if self.state not in (DAMAGE_U, DAMAGE_D):
            return False
        self.freeze = cc.hitlag(spacing.COMMON, hit.damage, 0, False)
        self.frozen(True)
        return True

    def frozen(self, on):
        self.flag(0x2219, 0x04, on)  # In hitlag,
        self.flag(0x221A, 0x20, on)  # and it's one to SDI.

    def next(self):
        """A frame, in the game's order: hitlag's end, the animation, the stick, the move and SDI, then the floor."""
        if self.freeze > 0:
            self.freeze -= 1
            if not self.freeze:
                self.call(self.get(HITLAG_END, '>I'), sim.GOBJ)
                self.frozen(False)
        self.uc.mem_write(sim.FIGHTER + game.PREV_POS, bytes(self.uc.mem_read(sim.FIGHTER + game.POS, 12)))
        if not self.freeze:
            self.advance()
            self.call(self.get(game.CALLBACKS + 4, '>I'), sim.GOBJ)
        self.think(0)
        self.call(game.INPUT, sim.GOBJ)
        self.call(game.UPDATE, sim.GOBJ)
        lock = self.get(game.COLL_LOCK, '>i')
        if lock > 0:
            self.put(game.COLL_LOCK, lock - 1, '>i')
            if lock == 1:
                self.call(UNLOCK_ECB, sim.FIGHTER)
        self.call(self.get(game.CALLBACKS + 0xC, '>I'), sim.GOBJ)
        self.x, self.y = self.get(game.POS), self.get(game.POS + 4)

    def reset_by(self, hit, percent, stick=NOTHING, state=WAIT_D, frame=0, trace=None):
        """Get hit, with the stick as NOTHING, HOLD, PUSH, or a function from the frame to (stick, C-stick)."""
        self.lie(state, frame)
        if stick == HOLD:  # Already up, for as long as it takes for the push to be old.
            self.uc.mem_write(sim.FIGHTER + 0x620, struct.pack('>4f', 0, 1, 0, 1))
        if not self.struck(hit, percent):
            return None
        bounce, peak = self.state, 0.
        for n in range(1, 60):
            self.stick, self.c_stick = stick(n) if callable(stick) else (
                (0, 0) if stick == NOTHING else SIDE if stick == ROLL and n == 2 else UP, (0, 0))
            self.next()
            if trace is not None:
                trace.append((n, self.state, self.freeze, self.get(game.AIR, '>I'), round(self.x, 2), round(self.y, 2)))
            if self.state != bounce:
                return Reset(self.state, n, self.y, peak)
            peak = max(peak, self.y)
        raise AssertionError('never ended')

    def gets_out(self, hit, percent, stick, **more):
        got = self.reset_by(hit, percent, stick, **more)
        return got is not None and got.end not in ON_THE_FLOOR  # Not always Fall: with up held, Peach floats.


class Jab(NamedTuple):
    attacker: str
    part: str       # Of the hitboxes, if they aren't all the same.
    hit: cc.Hit
    freeze: int
    frame: int      # The first it's out on,
    boxes: tuple    # and which hitboxes.
    kind: int
    action: int


def jabs():
    """Every jab 1 that can reset."""
    with open(HITS, encoding='utf-8') as file:
        data = json.load(file)
    out = []
    for hit in data['hits']:
        if hit['move'] == 'Jab 1' and hit['damage'] <= MOST:
            part = hit['hit'].split('%')[0].rsplit(' ', 1)[0] if ' ' in hit['hit'].split('%')[0] else ''
            out.append(Jab(hit['attacker'], part, cc.Hit(hit['damage'], hit['angle'], hit['growth'], hit['base'], hit['set']),
                           hit['hitlag'][1], hit['frames'][0][0], tuple(hit['boxes']), hit['kind'], hit['actions'][0]))
    return out


def first(works, most=MOST_PERCENT):
    """The first percent something works at, 0 if it always does, or None. More percent only ever helps."""
    if works(0):
        return 0
    if not works(most):
        return None
    low, high = 0, most
    while low < high:
        middle = (low + high) // 2
        low, high = (low, middle) if works(middle) else (middle + 1, high)
    return low


@lru_cache(1)
def downed(name):
    return Downed(name)


def table_for(job):
    """{(which of these hits, what the stick does): the first percent it gets out at} for one victim, lying one way."""
    name, state, hits = job
    victim, out = downed(name), {}
    for hit in hits:
        most = 0 if hit.fixed else MOST_PERCENT  # Set knockback's the same at any percent.
        for how in WAYS:
            out[hit, how] = first(lambda p: victim.gets_out(hit, p, how, state=state), most)
    return out


def tables(names, states=(WAIT_D, WAIT_U)):
    """{(victim, state, Hit, what the stick does): percent}."""
    hits = sorted({jab.hit for jab in jabs()})
    jobs = [(name, state, hits[i::4]) for name in names for state in states for i in range(4)]
    with ProcessPoolExecutor(max(1, min(20, (os.cpu_count() or 2) - 4))) as pool:
        return {(name, state, *key): percent for (name, state, _), got in zip(jobs, pool.map(table_for, jobs)) for key, percent in got.items()}


# Reaching the floor ---------------------------------------------------------

BOUNCE, LYING = ('DownBoundD', 'DownBoundU'), ('DownWaitD', 'DownWaitU')
SPOTS = np.arange(0., 40.1, .5)
ENOUGH = 2.  # How wide a stretch has to be to stand in.


def capsules(ft, move, frame, facing):
    world, a, b, r = ft.world(move, frame), [], [], []
    for bone, _, _, ax, ay, az, bx, by, bz, radius in ft.hurtboxes:
        m = np.array(world[ft.part_joint[bone]])[:3]
        a.append(m[:, :3] @ (ax, ay, az) + m[:, 3]), b.append(m[:, :3] @ (bx, by, bz) + m[:, 3])
        r.append(radius * abs(np.linalg.det(m[:, :3])) ** (1 / 3))
    return spacing.turned(np.array(a), facing), spacing.turned(np.array(b), facing), np.array(r)


def reaches(kind):
    """{(jab, move, which way they face): (nearest, farthest) center to center it always hits from, or None} for one
    victim on the floor. Facing 1 is the way the attacker faces, so away from them."""
    iso, co = spacing.open_iso(str(ROOT / 'melee.iso'))
    fighter = lambda k: spacing.Fighter(iso, spacing.jt.CAST[k], k, co)  # noqa: E731
    victim, out = fighter(kind), {}
    bodies = {(move, facing): [capsules(victim, move, frame, facing) for frame in range(0, victim.frames(move), 3)]
              for move in (*BOUNCE, *LYING) for facing in (1, -1)}
    for index, jab in enumerate(jabs()):
        attacker = fighter(jab.kind)
        near = attacker.push + victim.push
        boxes = [(spacing.turned(np.asarray(o.start), 1), spacing.turned(np.asarray(o.end), 1), o.box.radius)
                 for frame, some in spacing.frames_out(attacker, jab.action) if frame == jab.frame for o in some if o.id in jab.boxes]
        for key, poses in bodies.items():
            always = np.ones(len(SPOTS), bool)
            for a, b, r in poses:
                shift = np.zeros((len(SPOTS), 1, 3))
                shift[..., 0] = SPOTS[:, None]
                always &= np.any([(spacing.segment_gap(p, q, a + shift, b + shift) - r - radius).min(-1) < 0 for p, q, radius in boxes], 0)
            spots = SPOTS[always & (SPOTS >= near)]
            out[index, *key] = (float(spots[0]), float(spots[-1])) if len(spots) and spots[-1] - spots[0] >= ENOUGH else None
    return out


# The table ------------------------------------------------------------------

BOUNCE_LENGTH, FORCED_GETUP = 12, 30  # Frames of DownDamage after the freeze, and of the stand it ends in.


def rows():
    """The table: one row for each jab on each victim."""
    names = {k: n for n, prefix in game.CPUS.items() for k in range(27) if r.CAST[k][0] == prefix}
    table, out, full = tables(list(game.CPUS)), [], {'Falcon': 'Captain Falcon'}
    with open(ROOT / 'melee.iso', 'rb') as iso:
        acts = {jab.kind: r.walk((ft := r.Fighter(iso, r.read_dol(iso), jab.kind)).body, ft.actions[jab.action][2], 90)['iasa'] or ft.length(jab.action)
                for jab in jabs()}
    with ProcessPoolExecutor(max(1, min(13, (os.cpu_count() or 2) - 4))) as pool:
        reach = dict(zip(names, pool.map(reaches, names)))
    for kind, name in sorted(names.items(), key=lambda item: full.get(item[1], item[1])):
        for index, jab in enumerate(jabs()):
            percents = {}
            for how in WAYS:
                both = [table[name, state, jab.hit, how] for state in (WAIT_D, WAIT_U)]
                percents[how] = None if None in both else max(both)  # The harder way to be lying.
            hits = lambda moves: [reach[kind][index, move, facing] for move in moves for facing in (1, -1)]  # noqa: E731
            out.append({'you': full.get(name, name), 'cpu': jab.attacker, 'part': jab.part, **jab.hit._asdict(), 'freeze': jab.freeze,
                        'push_from': 1, 'push_to': jab.freeze - 1, **percents, 'you_act': jab.freeze + BOUNCE_LENGTH,
                        'cpu_acts': jab.freeze + acts[jab.kind] - jab.frame - 1, 'reset_ends': jab.freeze + BOUNCE_LENGTH + FORCED_GETUP,
                        'reaches_bounce': hits(BOUNCE), 'reaches_lying': hits(LYING)})
    return out


# Jab Reset Training's -------------------------------------------------------

WAYS_DOWN = [(move, facing) for move in LYING for facing in (1, -1)]  # Face down, facing away and toward, then face up.
ROOM = 1            # Steps of SPOTS on each side of where the CPU stands that hit too.
SEVERAL = 'Zelda',  # Her jab is three hits, so one push isn't all there is to it.
NEVER = 255
KIND_COUNT = 27


def standing_spots(kind):
    """{(jab's kind, way): (how far apart to stand, the part that hits)} for one victim lying still: the middle of the
    widest stretch where the same part of the jab hits on its first frame, whatever frame they're lying on."""
    iso, co = spacing.open_iso(str(ROOT / 'melee.iso'))
    fighter = lambda k: spacing.Fighter(iso, spacing.jt.CAST[k], k, co)  # noqa: E731
    victim, out, by_kind = fighter(kind), {}, {}
    poses = {(move, facing): [capsules(victim, move, frame, facing) for frame in range(0, victim.frames(move), 3)] for move, facing in WAYS_DOWN}
    for jab in jabs():
        if jab.attacker not in SEVERAL:
            by_kind.setdefault(jab.kind, []).append(jab)
    for attacker_kind, parts in by_kind.items():
        attacker = fighter(attacker_kind)
        near = attacker.push + victim.push
        first = next(some for frame, some in spacing.frames_out(attacker, parts[0].action) if frame == parts[0].frame)
        boxes = [(spacing.turned(np.asarray(o.start), 1), spacing.turned(np.asarray(o.end), 1), o.box.radius) for o in first]
        part_of = np.array([next((i for i, jab in enumerate(parts) if o.id in jab.boxes), -1) for o in first])
        for way, bodies in poses.items():
            hit_by = None  # At each spot, the part that hits on every pose, or -1.
            for a, b, r in bodies:
                shift = np.zeros((len(SPOTS), 1, 3))
                shift[..., 0] = SPOTS[:, None]
                touch = np.array([(spacing.segment_gap(p, q, a + shift, b + shift) - r - radius).min(-1) < 0 for p, q, radius in boxes])
                now = np.where(touch.any(0), part_of[touch.argmax(0)], -1)
                hit_by = now if hit_by is None else np.where(hit_by == now, now, -1)
            hit_by[SPOTS < near] = -1
            best, start = None, 0
            for i in range(1, len(SPOTS) + 1):
                if i == len(SPOTS) or hit_by[i] != hit_by[start]:
                    if hit_by[start] >= 0 and i - start > 2 * ROOM and (not best or i - start > best[1] - best[0]):
                        best = start, i
                    start = i
            if best:
                out[attacker_kind, way] = float(SPOTS[(best[0] + best[1] - 1) // 2]), parts[hit_by[best[0]]].part
    return out


def event_header():
    """src/jab_reset_hits.h."""
    with open(OUT / 'jab-resets.json', encoding='utf-8') as file:
        percents = {(row['you'], row['cpu'], row['part']): (row[PUSH], row[HOLD]) for row in json.load(file)['rows']}
    full = {'Falcon': 'Captain Falcon'}
    names = {k: full.get(n, n) for n, prefix in game.CPUS.items() for k in range(KIND_COUNT) if r.CAST[k][0] == prefix}
    with ProcessPoolExecutor(max(1, min(13, (os.cpu_count() or 2) - 4))) as pool:
        spots = dict(zip(names, pool.map(standing_spots, names)))
    first = {}
    for jab in jabs():
        if jab.attacker not in SEVERAL:
            first.setdefault(jab.kind, jab)
    lines = ['#ifndef TM_JAB_RESET_HITS_H', '#define TM_JAB_RESET_HITS_H',
             "/* Generated by scripts/jab_resets.py --event. Don't edit it by hand.", ' *',
             ' * For each CPU and each of you, by FTKIND_*: how far apart to stand, center to', ' * center in half units, so the jab hits you lying still, or 0 if it never',
             ' * does. There are four ways to lie: face down facing away from the CPU and', ' * toward it, then face up. With each is the least percent that one push up in',
             ' * time gets you out at, then the least that holding up from before the hit does,',
             ' * or JR_NEVER. */', '',
             f'#define JR_NEVER {NEVER}', f'#define JR_KINDS {KIND_COUNT}', f'#define JR_WAYS {len(WAYS_DOWN)}', '',
             'typedef struct JRSpot {', '    u8 apart, percent, held;', '} JRSpot;', '',
             "/* The jab's first frame out, or 0 for one that can't do it. */", 'static const u8 jr_frame[JR_KINDS] = {']
    lines += [f'    /* {jab.attacker} */ [{kind}] = {jab.frame},' for kind, jab in sorted(first.items())] + ['};']
    lines += ['/* How many frames after it hits a push works on: its freeze, but the last. */', 'static const u8 jr_window[JR_KINDS] = {']
    lines += [f'    /* {jab.attacker} */ [{kind}] = {jab.freeze - 1},' for kind, jab in sorted(first.items())] + ['};', '']
    lines.append('static const JRSpot jr_spots[JR_KINDS][JR_KINDS][JR_WAYS] = {')
    for kind, jab in sorted(first.items()):
        lines.append(f'    [{kind}] = {{ /* {jab.attacker} */')
        for you, name in sorted(names.items()):
            cells = []
            for way in WAYS_DOWN:
                apart, part = spots[you].get((kind, way), (0, jab.part))
                works = ', '.join(str(NEVER if percent is None else percent) for percent in percents[name, jab.attacker, part])
                cells.append(f'{{{int(apart * 2)}, {works}}}')
            lines.append(f'        [{you}] = {{{", ".join(cells)}}}, /* {name} */')
        lines.append('    },')
    lines += ['};', '#endif', '']
    return '\n'.join(lines), spots, names


COLUMNS = [('You', 18, lambda d: d['you']), ('CPU', 18, lambda d: d['cpu']), ('Part', 8, lambda d: d['part']),
           ('Damage', 9, lambda d: d['damage']), ('Freeze', 8, lambda d: d['freeze']),
           ('Push up on', 11, lambda d: f"{d['push_from']} to {d['push_to']}"),
           ('Nothing', 10, lambda d: d[NOTHING]), ('Holding up', 11, lambda d: d[HOLD]), ('One push up', 12, lambda d: d[PUSH]),
           ('Quarter circle', 14, lambda d: d[ROLL]), ('You act on', 11, lambda d: d['you_act']), ('CPU acts on', 12, lambda d: d['cpu_acts']),
           ('Reset ends', 11, lambda d: d['reset_ends']), ('Reaches: bouncing', 18, lambda d: ways(d['reaches_bounce'])),
           ('Reaches: lying still', 19, lambda d: ways(d['reaches_lying']))]
COLOR = {'always': 'C6E7C8', 'some': 'FFF2B3', 'never': 'F4B6B6'}


def ways(spots):
    """Of the four ways to be lying (face down or up, facing away or toward), how many it reaches."""
    count = sum(spot is not None for spot in spots)
    return 'always' if count == 4 else 'never' if not count else f'{count} of 4 ways'


def write():
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    table, book = rows(), openpyxl.Workbook()
    sheet = book.active
    sheet.title = 'Jab resets'
    sheet.append([name for name, *_ in COLUMNS])
    for d in table:
        cells = [value(d) for *_, value in COLUMNS]
        sheet.append([shown(v) if name in ('Nothing', 'Holding up', 'One push up', 'Quarter circle') else v for (name, *_), v in zip(COLUMNS, cells)])
        for cell, (name, *_) in zip(sheet[sheet.max_row], COLUMNS):
            if name in ('Nothing', 'Holding up', 'One push up', 'Quarter circle') or name.startswith('Reaches'):
                kind = cell.value if cell.value in COLOR else 'some'
                cell.fill = PatternFill('solid', fgColor=COLOR[kind])
                cell.alignment = Alignment(horizontal='center')
    for i, (_, width, _) in enumerate(COLUMNS, 1):
        sheet.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
        sheet.cell(1, i).font = Font(bold=True)
    sheet.freeze_panes, sheet.auto_filter.ref = 'D2', sheet.dimensions
    OUT.mkdir(parents=True, exist_ok=True)
    book.save(OUT / 'jab-resets.xlsx')
    about = ('Made by scripts/jab_resets.py --write. notes/JAB-RESETS.md says what it means. Frames count from the hit, on 0. '
             'nothing, hold, push and roll are the first percent (before the hit) that gets you out: 0 is always, null never. '
             'reaches_* are [nearest, farthest] center to center for face down facing away and toward, then face up, or null.')
    with open(OUT / 'jab-resets.json', 'w', encoding='utf-8', newline='\n') as file:
        file.write('{"about": ' + json.dumps(about) + ',\n"rows": [\n' + ',\n'.join(json.dumps(d) for d in table) + '\n]}\n')
    print(f'{len(table)} rows in {OUT}')


def shown(percent):
    return 'never' if percent is None else 'always' if percent == 0 else f'{percent}%'


def main():
    args = sys.argv[1:]
    if args == ['--write']:
        return write()
    if args == ['--event']:
        text, spots, names = event_header()
        with open(HEADER, 'w', encoding='utf-8', newline='\n') as file:
            file.write(text)
        for you, name in names.items():
            missing = [jab.attacker for jab in jabs() if jab.attacker not in SEVERAL and not any((jab.kind, way) in spots[you] for way in WAYS_DOWN)]
            print(f'{name}: never hit lying down by', ', '.join(dict.fromkeys(missing)) or 'nobody')
        return
    if args[:1] == ['--trace']:
        names = {n.lower(): n for n in game.CPUS}
        attacker, victim, percent = names[args[1].lower()], names[args[2].lower()], int(args[3])
        hit = next(j.hit for j in jabs() if j.attacker in (attacker, 'Captain ' + attacker))
        for how in WAYS:
            frames = []
            print(how, Downed(victim).reset_by(hit, percent, how, trace=frames))
            for frame in frames:
                print('  frame {} state {} freeze {} air {} x {} y {}'.format(*frame))
        return
    picked = [n for n in game.CPUS if not args or n.lower() == args[0].lower()]
    table = tables(picked)
    for name in picked:
        print(name)
        for attacker, part, hit, *_ in jabs():
            cells = [[table[name, state, hit, how] for how in WAYS] for state in (WAIT_D, WAIT_U)]
            row = ['/'.join(dict.fromkeys(shown(cell[i]) for cell in cells)) for i in range(len(WAYS))]
            print(f'  {(attacker + " " + part).strip():20}', *(f'{how} {percent:12}' for how, percent in zip(WAYS, row)))


if __name__ == '__main__':
    main()
