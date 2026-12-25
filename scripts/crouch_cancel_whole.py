"""Hit someone crouching with a whole move, with the game's own code, for Crouch Cancel Training's multi-hit moves.

Only the first hit's sure to be crouch canceled. What comes after depends on what each one does: whether it takes them
off the ground, where they've slid, and whether they've landed and crouched again by the next. So they're a fighter on
an endless floor (scripts/special_flight.py's), and every hit runs the game's launch (ftCo_8008DCE0), its hitlag's end,
and the damage, landing and crouch states' own code, with one stick held all along.

The attacker's only its hitboxes on each frame, from scripts/crouch_cancel_spacing.py. Each frame, in the game's order:

- Whoever's in hitlag waits. A crouch's hitlag is shorter than the attacker's, so there's more time to the next hit than
  the attack has frames. A projectile's hit only stops the one it hits.
- Two on the ground push each other apart while they overlap (ftCommon_8007DD7C), PUSH_SPEED each.
- Every hitbox group that touches a hurtbox and hasn't yet does its damage. The most knockback's the hit
  (ftColl_8007A06C), and it goes away from the attacker's middle.
- A tumble that reaches the floor is a knockdown, which ends it: they'd tech, or lie there.

A few hits on their own need it too. Leaving the ground holds the bottom of someone's collision box to their feet for 10
frames, and hitlag uses them up. After 10 frames of it the box is the hurt pose's, which can be too high for the pull down
to reach the floor, so they pop up long before the table's percents.
"""
from collections import namedtuple
import math
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'tests'), str(ROOT / 'scripts')]
import crouch_cancel as cc  # noqa: E402
import crouch_cancel_spacing as spacing  # noqa: E402
from crouch_cancel_spacing import segment_gap, turned  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as rs  # noqa: E402
import recovery_windows as rw  # noqa: E402
import special_flight as sf  # noqa: E402
from item_flight import Thrower  # noqa: E402

SQUAT, SQUAT_WAIT, DOWN = 39, 40, 183
LAUNCH, DOWN_ENTER = 0x8008DCE0, 0x80097D40
HITLAG_END, SINCE_HIT, PERCENT, TAKEN, KNOCKBACK, ANGLE, REGION, TOWARD, ELEMENT = (
    0x21D8, 0x18AC, 0x1830, 0x1838, 0x1850, 0x1848, 0x184C, 0x1844, 0x1860)
STICK = 0x620
PUSH_SPEED = .3  # PlCo 0x450.
DOWN_STICK = 0., -1.
BAD_STICKS = [(x, -.625) for x in (-.775, -.7625, -.75, .75, .7625, .775)]  # cc_bad_di in src/crouch_cancel.h.
Look = namedtuple('Look', 'x y state frame air facing down lag')


class Victim(sf.Flier):
    """Someone crouching at 0, facing the attacker, who's behind x = 0."""
    allowed = sf.Flier.allowed + [(0x8008D7F0, 0x8008E984), (0x800D5F58, 0x800D67C4)]
    patches = {**sf.Flier.patches, 0x803222EC: rs.returns(0), 0x8032233C: rs.returns(0)}  # The crowd's.

    def __init__(self, kind):
        super().__init__(kind)
        self.uc.mem_write(sim.COMMON + 0x240, struct.pack('>f', -1))  # Never the random spinning tumble.

    def crouch(self, percent, stick):
        self.stand(-1.)
        self.stick, self.percent, self.lag, self.down = stick, percent, 0, False
        self.put(SINCE_HIT, -1, '>i')
        self.hold_stick()
        self.enter(SQUAT_WAIT, 0, 0, 1)
        self.uc.mem_write(sim.FIGHTER + sf.STICK_TIMERS[0], b'\xFE' * sf.STICK_TIMERS[1])
        return self

    def block(self, uc, address, size, extra):
        if address == DOWN_ENTER:
            self.down = True
            self.state = DOWN
            uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))
            return
        return super().block(uc, address, size, extra)

    @property
    def x(self):
        return self.get(rs.POS)

    @property
    def y(self):
        return self.get(rs.POS + 4)

    @property
    def air(self):
        return bool(self.get(rs.AIR, '>I'))

    @property
    def crouching(self):
        return self.state in (SQUAT, SQUAT_WAIT)

    def look(self):
        return Look(self.x, self.y, self.state, self.frame, self.air, self.get(rs.FACING), self.down, self.lag)

    def struck(self, common, weight, hit, element, damage, toward, region):
        """A hit at the end of a frame. `damage` is what every one that frame did, and toward the way the attacker is."""
        crouching = self.crouching
        kb = cc.knockback(common, hit, self.percent + damage - hit.damage, weight, crouching)
        self.percent += damage
        for offset, value, fmt in (
                (PERCENT, float(self.percent), '>f'), (TAKEN, float(damage), '>f'), (KNOCKBACK, kb, '>f'), (ANGLE, hit.angle, '>I'),
                (REGION, region, '>I'), (TOWARD, float(toward), '>f'), (ELEMENT, 0, '>I')):
            self.put(offset, value, fmt)
        self.uc.reg_write(sim.UC_PPC_REG_FPR0 + 1, 0)
        self.call(LAUNCH, sim.GOBJ, 0xFFFFFFFF)
        self.lag = cc.hitlag(common, hit.damage, element, crouching)
        self.flag(0x2219, 0x04, self.lag > 0)
        return kb

    def step(self):
        """The next frame, up to where hitboxes are checked."""
        if self.lag > 0:
            self.lag -= 1
            if self.lag == 0:
                self.put(STICK, self.stick[0]), self.put(STICK + 4, self.stick[1])
                self.call(self.get(HITLAG_END, '>I'), sim.GOBJ)
                self.flag(0x2219, 0x04, False)
        if self.lag > 0:
            lock = self.get(rs.COLL_LOCK, '>i')
            if lock > 0:
                self.put(rs.COLL_LOCK, lock - 1, '>i')
            return
        since = self.get(SINCE_HIT, '>i')
        if since != -1:
            self.put(SINCE_HIT, since + 1, '>i')
        self.animate()
        self.hold_stick()
        self.move()

    def hold_stick(self):
        self.press(0, round(self.stick[0] * 127), -math.ceil(-self.stick[1] * 127))  # Still low enough to hold a crouch.
        self.call(rs.INPUT, sim.GOBJ)

    # Going back to a moment, so ways that start the same are only worked out once.
    KEPT = ('state', 'frame', 'speed', 'length', 'flags', 'track', 'lifts', 'foot', 'lag', 'down', 'percent', 'shields')

    def save(self):
        kept = {name: getattr(self, name) for name in self.KEPT}
        kept['flags'], kept['lifts'] = list(self.flags), list(self.lifts)
        return bytes(self.uc.mem_read(sim.FIGHTER, 0x2400)), kept

    def load(self, moment):
        data, kept = moment
        self.uc.mem_write(sim.FIGHTER, data)
        for name, value in kept.items():
            setattr(self, name, list(value) if isinstance(value, list) else value)


# One frame of an attack: its hitboxes (crouch_cancel_spacing.Out), where its owner is ahead, and whether they're standing.
Beat = namedtuple('Beat', 'outs x ground')
# What an attack came to: each hit as (the Beat's index, its damage, whether it was crouch canceled), and whether they
# ended up 'standing', 'down' or 'up' in the air.
Result = namedtuple('Result', 'hits end')


class Bout:
    """One attack on one opponent, who holds one stick: the full tilt down, or one of BAD_STICKS."""

    def __init__(self, common, ft, victim, weight, push, stick=DOWN_STICK, poses=None):
        self.common, self.ft, self.victim, self.weight, self.push, self.stick = common, ft, victim, weight, push, stick
        self.paths, self.poses, self.shapes = {}, {} if poses is None else poses, {}

    def pose(self, state, frame, facing):
        """Their hurt capsules, facing that way at 0: (start, end, radius, height, the farthest left and right they are)."""
        move = self.ft.names[self.victim.action(state)]
        key = move, int(frame) % max(self.ft.frames(move), 1), facing
        if key not in self.poses:
            world, a, b, r, high = self.ft.world(*key[:2]), [], [], [], []
            for bone, height, _, ax, ay, az, bx, by, bz, radius in self.ft.hurtboxes:
                m = np.array(world[self.ft.part_joint[bone]])[:3]
                a.append(m[:, :3] @ (ax, ay, az) + m[:, 3])
                b.append(m[:, :3] @ (bx, by, bz) + m[:, 3])
                r.append(radius * abs(np.linalg.det(m[:, :3])) ** (1 / 3))
                high.append(height)
            a, b, r = turned(np.array(a), facing), turned(np.array(b), facing), np.array(r)
            self.poses[key] = a, b, r, high, float((np.minimum(a, b)[:, 0] - r).min()), float((np.maximum(a, b)[:, 0] + r).max())
        return self.poses[key]

    def shape(self, out):
        """A hitbox on one frame: (it, where it was and is, the farthest left and right it is)."""
        if id(out) not in self.shapes:
            start, end, r = turned(np.asarray(out.start), 1), turned(np.asarray(out.end), 1), out.box.radius
            self.shapes[id(out)] = out, start, end, float(min(start[0], end[0]) - r), float(max(start[0], end[0]) + r)
        return self.shapes[id(out)]

    def at(self, percent, events, n):
        """How they are n frames after the last of these hits, each (the frames since the one before, and what struck()
        takes). Ways that start the same share what's been worked out."""
        v = self.victim
        if (percent, events) not in self.paths:
            if len(events) > 1:
                self.at(percent, events[:-1], events[-1][0])
                v.load(self.paths[percent, events[:-1]][1][events[-1][0]])
            else:
                v.crouch(percent, self.stick)
            v.struck(self.common, self.weight, *events[-1][1:])
            self.paths[percent, events] = [v.look()], [v.save()]
        seen, moments = self.paths[percent, events]
        if n >= len(seen):
            v.load(moments[-1])
            while len(seen) <= n:
                v.step()
                seen.append(v.look()), moments.append(v.save())
        return seen[n]

    def fight(self, beats, distance, percent, pose=0):
        """The attack from that far away, center to center (under 0 for behind the attacker)."""
        x, ax, base = float(distance), 0., 0.  # Where they'd both be without the attack's own movement.
        events, hits, seen = (), [], {}
        since = lag = index = 0
        while True:
            moved, beat = lag <= 0, beats[index] if index < len(beats) else None
            if events:
                now = self.at(percent, events, since)
                x = base + now.x
            else:
                now = Look(0., 0., SQUAT_WAIT, pose, False, -1. if x >= 0 else 1., False, 0)
            if now.down:
                return Result(hits, 'down')
            if beat is None and now.lag <= 0:
                return Result(hits, 'up' if now.air else 'standing')
            struck = {}
            if beat and beat.outs:
                if moved:
                    kept = {o.id: seen[o.id] for o in beat.outs if not o.fresh and o.id in seen}
                    seen = {o.id: kept.get(o.id) or (o.box.group, any(v[1] for v in kept.values() if v[0] == o.box.group))
                            for o in beat.outs}
                starts, ends, radii, high, left, right = self.pose(now.state, now.frame, now.facing)
                here = np.array((x - ax, now.y, 0.))
                for o in beat.outs:
                    if seen[o.id][1] or o.box.group in struck or not (o.box.air if now.air else o.box.ground):
                        continue
                    _, start, end, low, far = self.shape(o)
                    if low > x - ax + right or far < x - ax + left:
                        continue
                    start = start if moved else end
                    gap = segment_gap(start, end, starts + here, ends + here) - radii - o.box.radius
                    if gap.min() < 0:
                        struck[o.box.group] = o.box, high[int(np.argmax(gap < 0))]
            elif moved:
                seen = {}
            if struck:
                before = percent + sum(hit[1] for hit in hits)
                box, region = max(struck.values(), key=lambda s: cc.knockback(self.common, cc.Hit(*s[0].hit), before, self.weight))
                damage = sum(box.hit[0] for box, _ in struck.values())
                seen = {which: (group, was or group in struck) for which, (group, was) in seen.items()}
                events += (since, cc.Hit(*box.hit), box.element, damage, -1. if x > ax + beat.x else 1., region),
                hits.append((index, damage, now.state in (SQUAT, SQUAT_WAIT)))
                since, base = 0, x - self.at(percent, events, 0).x
                lag = 0 if isinstance(box.bone, tuple) else cc.hitlag(self.common, box.hit[0], box.element, False)  # Not for an item.
            # On to the next frame.
            lag -= lag > 0
            index += lag <= 0
            if events:
                since += 1
                if beat and beat.ground and not now.air and abs(x - ax - beat.x) < self.push:
                    way = PUSH_SPEED if x > ax + beat.x else -PUSH_SPEED
                    base += way * (self.at(percent, events, since).lag <= 0)
                    ax -= way * (lag <= 0)


# Solving --------------------------------------------------------------------

# A whole move on one opponent: how far apart, how many hits land at the last percent it leaves them standing at (or at 0),
# that percent with the stick down and with the worst it can be, the last it doesn't pop them up at, and the frame it
# first hits. A percent's -1 for never, and 999 for always.
Whole = namedtuple('Whole', 'distance hits standing bad knockdown when')
MOST = cc.MAX_PERCENT
SPOTS = np.arange(-45., 70.1, 1.)  # As far as crouch_cancel_spacing.py looks.
FRONT = 1.   # What facing them is worth, in units of room.
STEP = 4     # How far apart the percents tried are, where one hit missing at a few of them doesn't matter.


def spot(bout, beats, percent, own=0):
    """(The most hits at a percent, the roomiest distance they land from), past where the two would push each other.
    Whatever comes before the Beat `own`, like a Dancing Blade's earlier swings, has to miss."""
    counts = []
    for distance in SPOTS:
        hits = bout.fight(beats, distance, percent).hits if abs(distance) >= bout.push + .2 else []
        counts.append(len(hits) if hits and hits[0][0] >= own else 0)
    most = max(counts)
    if not most:
        return 0, 0.
    best = None
    for i, count in enumerate(counts):
        if count == most:
            room = next(k for k in range(1, len(counts)) if not (0 <= i - k and counts[i - k] == most and i + k < len(counts) and counts[i + k] == most))
            score = min(room, 3) + (SPOTS[i] > 0) * FRONT - abs(SPOTS[i]) * 1e-3
            if best is None or score > best[0]:
                best = score, float(SPOTS[i])
    return most, best[1]


def first_that(does, low, high, step=1):
    """The first percent from low to high something's so at, or None. It can stop being so and start again, as a later hit
    misses at one percent and not the next, so they're tried from the bottom: every step'th, then each before it."""
    before = low - 1
    for percent in [*range(low, high, step), high] if low <= high else ():
        if does(percent):
            return next((p for p in range(before + 1, percent) if does(p)), percent)
        before = percent
    return None


class Opponent:
    """One of the cast, crouching, for a job's moves."""

    def __init__(self, iso_path, defender, push):
        iso, co = spacing.open_iso(iso_path)
        kind = defender['kind']
        self.ft, self.victim = spacing.Fighter(iso, spacing.jt.CAST[kind], kind, co), Victim(kind)
        self.defender, self.common = defender, spacing.COMMON
        self.push = self.ft.push + push
        self.bouts, self.poses = {}, {}

    def bout(self, stick=DOWN_STICK):
        if stick not in self.bouts:
            self.bouts[stick] = Bout(self.common, self.ft, self.victim, self.defender['weight'], self.push, stick, self.poses)
        return self.bouts[stick]

    def stand_off(self, push):
        """Someone else attacking, who's this wide."""
        self.push = self.ft.push + push
        for bout in self.bouts.values():
            bout.push = self.push

    def alone(self, hit, sticks):
        """(The first percent a hit on its own does anything but leave them standing at, the first it pops them up at.)"""
        c, weight = self.common, self.defender['weight']
        lift = cc.liftoff(c, hit.angle, self.defender['gravity'], sticks)
        down, up = (cc.first_percent(c, hit, weight, True, least) for least in (c.tumble, lift))
        return min(MOST + 1 if p is None else p for p in (down, up)), MOST + 1 if up is None else up

    def ends(self, beats, distance, percent, stick=DOWN_STICK):
        """How it leaves them. What's been worked out for other percents goes, since it's a lot to keep."""
        bout = self.bout(stick)
        bout.paths.clear()
        return bout.fight(beats, distance, percent).end

    def last_standing(self, beats, distance, stick, most, step=1):
        """The last percent under `most` before the first it doesn't leave them standing at."""
        first = first_that(lambda p: self.ends(beats, distance, p, stick) != 'standing', 0, most - 1, step)
        return most - 1 if first is None else first - 1

    def whole(self, beats, own=0, only_hits=False):
        """The Whole of an attack on them, or None if it can't reach. With only_hits, just its distance and hits at 0%."""
        bout = self.bout()
        for b in self.bouts.values():
            b.paths.clear(), b.shapes.clear()
        hits, distance = spot(bout, beats, 0, own)
        if not hits:
            return None
        bout.paths.clear()
        result = bout.fight(beats, distance, 0)
        if only_hits:
            return Whole(distance, len(result.hits), None, None, None, result.hits[0][0])
        return self.lasts(beats, distance, own)

    def lasts(self, beats, distance, own=None):
        """The Whole from a distance, or with `own`, from there or somewhere that lands more by the last percent it leaves
        them standing at."""
        bout = self.bout()
        for b in self.bouts.values():
            b.paths.clear(), b.shapes.clear()
        bout.fight(beats, distance, 0)
        hit = next(events[0][1] for _, events in bout.paths)  # The first one, which every percent starts with.
        most = self.alone(hit, [DOWN_STICK])[0]
        standing = self.last_standing(beats, distance, DOWN_STICK, most)
        if standing > 0 and own is not None:  # They slide farther then, so somewhere else might be better.
            bout.paths.clear()
            again, there = spot(bout, beats, standing, own)
            if again > len(bout.fight(beats, distance, standing).hits):
                distance = there
                standing = self.last_standing(beats, distance, DOWN_STICK, most)
        bad = min(standing + 1, self.alone(hit, BAD_STICKS)[0])
        for stick in BAD_STICKS:
            bad = self.last_standing(beats, distance, stick, bad, STEP) + 1
        popped = first_that(lambda p: self.ends(beats, distance, p) == 'up', standing + 1, MOST, STEP)
        bout.paths.clear()
        result = bout.fight(beats, distance, max(0, standing))
        bout.paths.clear()
        return Whole(distance, len(result.hits), standing, bad - 1, MOST if popped is None else popped - 1, result.hits[0][0] if result.hits else 0)


# Which moves, and how the CPU does each.
LAND_BOUNCES = {(6, 69), (20, 69)}  # Link's and Young Link's down airs bounce off you, so nothing more hits.
WAYS_KEPT = 3
SCOUTS = 18, 1, 5  # Who the ways are tried on: Marth, Fox and Bowser.


def ground_way(ft, action, move):
    """A ground attack's Beats."""
    if move == spacing.RAPID_JAB:
        end, events = spacing.rapid_jab(ft)
        return beats_of(dict(spacing.frames_out(ft, action, range(end), events=events)), lambda n: 0., lambda n: True)
    return beats_of(dict(spacing.frames_out(ft, action)), lambda n: ft.travel(ft.names[action], n), lambda n: True)


def beats_of(outs, x, standing):
    first, last = min(outs), max(outs)
    return first, [Beat(outs.get(n, ()), x(n), standing(n)) for n in range(first, last + 1)]


def flight_beats(attack, path):
    end = len(path) - 1  # What's thrown goes on after it.
    return beats_of(dict(attack), lambda n: path[min(n, end)].x, lambda n: path[min(n, end)].low <= 0)


def air_way(aerial, plan):
    """A timed aerial's, at its height on each frame."""
    outs = {}
    for frame, some, before, now in aerial.timeline(plan):
        lift = lambda point, up: np.asarray(point) + (0., up, 0.)  # noqa: E731
        outs[frame] = [o._replace(start=lift(o.start, now if o.fresh else before), end=lift(o.end, now)) for o in some]
    return beats_of(outs, lambda n: 0., lambda n: n >= plan.land)


def most_hits(lines, crouch, push):
    """The most times each way could hit someone who never moves, from anywhere past where they'd push each other. A line
    is a way's [(frame, [Out], heights before and now)]."""
    shown, touches = {}, [[None] * len(line) for line in lines]
    for q, line in enumerate(lines):  # The same boxes at every height they're ever at, worked out together.
        for at, (_, outs, before, now) in enumerate(line):
            shown.setdefault(id(outs), (outs, []))[1].append((q, at, before, now))
    for outs, uses in shown.values():
        before, now = np.array([u[2] for u in uses]), np.array([u[3] for u in uses])
        found = [spacing.gaps(o, crouch, before, now)[:, 0] < 0 for o in outs]
        for i, (q, at, _, _) in enumerate(uses):
            touches[q][at] = [touch[i] for touch in found]
    apart, out = np.abs(spacing.FINE) >= push + .2, []
    for line, touch in zip(lines, touches):
        count, seen, last = np.zeros(len(spacing.FINE), int), {}, None
        for (frame, outs, _, _), here in zip(line, touch):
            kept = {o.id: seen[o.id] for o in outs if not o.fresh and o.id in seen and frame == last + 1}
            seen = {o.id: kept[o.id] if o.id in kept else (
                o.box.group, np.any([hit for group, hit in kept.values() if group == o.box.group] or [np.zeros(len(count), bool)], 0))
                for o in outs}
            for group in {o.box.group for o in outs}:
                hit = np.any([t & ~seen[o.id][1] for o, t in zip(outs, here) if o.box.group == group and o.box.ground] or
                             [np.zeros(len(count), bool)], 0)
                count += hit
                seen = {i: (g, was | hit if g == group else was) for i, (g, was) in seen.items()}
            last = frame
        out.append(int(count[apart].max()))
    return out


def repeats(attack):
    """Whether an attack's [(frame, [Out])] ever brings a hitbox out again, so that it could hit twice."""
    groups, live, last = 0, set(), None
    for frame, outs in attack:
        kept = {o.box.group for o in outs if not o.fresh} if last is not None and frame == last + 1 else set()
        now = {o.box.group for o in outs}
        groups += len(now - (kept & live))
        live, last = now, frame
    return groups > 1


def set_up(ft, kind, rows):
    """Gets a character ready for spacing.fly, with what they throw if any of these hits are from that."""
    ft.kind, ft.waits, ft.throws = kind, {}, kind == spacing.SHEIK or any(row['item'] for _, row in rows)
    ft.flier = Thrower(kind) if ft.throws else sf.Flier(kind)


def with_elements(attack, rows):
    """An attack with the table's element on what's thrown, since electric hits last longer."""
    elements = {tuple(row['item']): row['element'] for _, row in rows if row['item']}
    return [(n, [o._replace(box=o.box._replace(element=elements[o.box.bone])) if o.box.bone in elements else o for o in outs])
            for n, outs in attack]


def ways(job):
    """The best few ways to do each of a character's moves: [(move, hit indices, [(how, first frame, Beats, own)])], how being
    a Plan, a Special or None, and `own` the first Beat that's this move's."""
    iso_path, kind, what, key, rows, defenders = job
    iso, co = spacing.open_iso(iso_path)
    ft = spacing.Fighter(iso, spacing.jt.CAST[kind], kind, co)
    scouts = [spacing.opponent((iso_path, d['kind']))[:2] for d in defenders if d['kind'] in SCOUTS]

    def best(rows, found, cost):
        """The ways that land the most, then the ones that are over the soonest: [(how, line)] to ways()'s."""
        hits = np.array([most_hits([line for _, line in found], [part[:1] for part in crouch], push + ft.push) for crouch, push in scouts])
        order = sorted((-hits[:, i].sum(), cost(how, line[-1][0]), i) for i, (how, line) in enumerate(found) if hits[:, i].max() > 1)
        return [(rows[0][1]['move'], [i for i, _ in rows], [found[i][0] for _, _, i in order[:WAYS_KEPT]])] if order else []

    if what == spacing.GROUND:
        if rows[0][1]['move'] != spacing.RAPID_JAB and not repeats(spacing.frames_out(ft, key)):
            return []
        first, beats = ground_way(ft, key, rows[0][1]['move'])
        line = [(first + i, beat.outs, 0., 0.) for i, beat in enumerate(beats) if beat.outs]
        return [(move, some, [(None, first, beats, 0)]) for move, some, _ in best(rows, [(None, line)], lambda how, end: 0)]
    if what == spacing.AERIAL:
        if (kind, key) in LAND_BOUNCES:
            return []
        aerial = spacing.Aerial(ft, co, key)
        if not repeats(sorted(aerial.attack.items())):
            return []
        found = [(plan, line) for plan, line in ((plan, aerial.timeline(plan)) for plan in aerial.plans()) if line]
        cost = lambda plan, end: (plan.land - end + spacing.FULL_COST * plan.full  # noqa: E731
                                  + spacing.SLACK_COST * (plan.slack < spacing.SLACK))
        return [(move, some, [(plan, *air_way(aerial, plan), 0) for plan in plans]) for move, some, plans in best(rows, found, cost)]
    set_up(ft, kind, rows)
    out, moves = [], {}
    for index, row in rows:
        moves.setdefault(row['move'], []).append((index, row))
    left = {move for move, mine in moves.items() if len({frames[0] for _, row in mine for frames in row['frames'] or ()}) > 1}
    for hop, inputs in enumerate(spacing.recipes(ft, key)):
        now = [move for move in sorted(left) if hop or ', air' not in move]
        if not left:
            break
        if not now:
            continue
        flights = [flight for flight in (spacing.fly(ft, rows, way) for way in inputs) if flight]
        for move in now:
            found = []
            for special, attack, hits, path, _ in flights:
                mine = [is_it for index, is_it in hits.items() if index in dict(moves[move])]
                line = [(n, [o for o in outs if any(is_it(n, o.box) for is_it in mine)], 0., 0.) for n, outs in attack]
                line = [part for part in line if part[1]]
                if line and not special.turns:
                    found.append(((special, attack, path, line[0][0]), line))
            if not found:
                continue
            left.discard(move)  # A hop is only for what can't be done from the ground.
            cost = lambda how, end: how[0].shield - end + spacing.SLACK_COST * (how[0].slack < spacing.SLACK)  # noqa: E731
            for _, which, hows in best(moves[move], found, cost):
                them = []
                for special, attack, path, own in hows:
                    first, beats = flight_beats(with_elements(attack, rows), path)
                    them.append((special, first, beats, own - first))
                out.append((move, which, them))
    return out


THEM = {}  # The Opponents this process has met, by kind. One at a time, since each holds a whole machine.


def against(job):
    """Some moves' Wholes on one opponent: [one for each (their attacker's push, beats, own)]."""
    iso_path, defender, moves, *only_hits = job
    if defender['kind'] not in THEM:
        THEM.clear()
        THEM[defender['kind']] = Opponent(iso_path, defender, 0)
    them, out = THEM[defender['kind']], []
    for push, beats, own in moves:
        them.stand_off(push)
        out.append(them.whole(beats, own, *only_hits))
    return out


def lands_several(row, wholes):
    """Whether a move's one that hits several times: twice or more on at least half of who it reaches. A rapid jab always
    is, though some of them knock you out of its reach by the last percent you're standing at."""
    if row['move'] == spacing.RAPID_JAB:
        return True
    reached = [one.hits for one in wholes if one]
    return 2 * sum(hits > 1 for hits in reached) >= len(reached) > 0


def whole_moves(pool, iso_path, data, want=lambda row: True, say=lambda *a: None):
    """Every move that hits several times: {its first hit's index: (its hits' indices, how to do it, [Whole or None for
    each defender])}. The rest stay as the hits they are."""
    rows = {}
    for index, row in enumerate(data['hits']):
        what = spacing.kind_of(row)
        if not spacing.jt.CAST[row['kind']] or what == spacing.CODED or (row['kind'], row['move']) in spacing.SPLIT or not want(row):
            continue
        if what in (spacing.SPECIAL, spacing.PROJECTILE):
            if spacing.is_pressed(row):
                rows.setdefault((row['kind'], spacing.SPECIAL, spacing.which_way(row)), []).append((index, row))
        else:
            rows.setdefault((row['kind'], what, row['actions'][0] if what == spacing.GROUND else spacing.air_state(row)), []).append((index, row))
    jobs = [(iso_path, *key, some, data['defenders']) for key, some in rows.items()
            if some[0][1]['move'] == spacing.RAPID_JAB or len({frames[0] for _, row in some for frames in row['frames'] or ()}) > 1]
    jobs.sort(key=lambda job: -job[2])  # The specials take longest.
    iso, co = spacing.open_iso(iso_path)
    push = {kind: spacing.Fighter(iso, spacing.jt.CAST[kind], kind, co).push for kind in {job[1] for job in jobs}}
    moves = [(push[job[1]], *move) for job, found in zip(jobs, pool.imap(ways, jobs, chunksize=1)) for move in found]
    say(len(moves), 'moves,', sum(len(move[3]) for move in moves), 'ways')

    def solve(columns, some, only_hits=False):
        """{column: [Whole for each of (push, beats, own)]}."""
        parts = [some[i:i + 4] for i in range(0, len(some), 4)]
        todo = [(column, part) for column in columns for part in parts]
        found = {column: [] for column in columns}
        for (column, _), part in zip(todo, pool.imap(against, [(iso_path, data['defenders'][c], part, only_hits) for c, part in todo], chunksize=1)):
            found[column] += part
        return found

    # The one of its ways that lands the most, on a few of them.
    several = [(k, way) for k, move in enumerate(moves) if len(move[3]) > 1 for way in range(len(move[3]))]
    tried = solve([c for c, d in enumerate(data['defenders']) if d['kind'] in SCOUTS],
                  [(moves[k][0], *moves[k][3][way][2:]) for k, way in several], True)
    score = {(k, way): sum(part[i].hits if part[i] else 0 for part in tried.values()) for i, (k, way) in enumerate(several)}
    best = [max(range(len(move[3])), key=lambda way: (score.get((k, way), 0), -way)) for k, move in enumerate(moves)]
    say('chose')
    found = solve(range(len(data['defenders'])), [(move[0], *move[3][way][2:]) for move, way in zip(moves, best)])
    out = {move[2][0]: (move[2], move[3][way][0], [part[k] for part in found.values()]) for k, (move, way) in enumerate(zip(moves, best))}
    return {index: move for index, move in out.items() if lands_several(data['hits'][index], move[2])}


# Hits that freeze you for so long that the table's percents aren't theirs ------------------------------------------

def freezes(data, row):
    return row['hitlag'][0] >= data['constants']['ecb_lock_frames']


def one_way(ft, co, row, rows, how):
    """The Beats of an attack one of the event's hits is from. `rows` are its character's, with the specials' for one."""
    what = spacing.kind_of(row)
    if what == spacing.GROUND:
        return ground_way(ft, row['actions'][0], row['move'])[1]
    if what == spacing.AERIAL:
        return air_way(spacing.Aerial(ft, co, spacing.air_state(row)), how)[1]
    set_up(ft, row['kind'], rows)
    _, attack, mine, path, _ = spacing.fly(ft, rows, how.inputs)
    is_it = next(is_it for index, is_it in mine.items() if dict(rows)[index] is row)
    hit = tuple(cc.Hit(row['damage'], row['angle'], row['growth'], row['base'], row['set']))
    attack = [(n, [o._replace(box=o.box._replace(hit=hit)) if is_it(n, o.box) else o for o in outs]) for n, outs in attack]
    return flight_beats(with_elements(attack, rows), path)[1]


def lasts_against(job):
    """[A Whole for each (its attacker's push, beats, distance)] on one opponent, or None without a distance."""
    iso_path, defender, hits = job
    them, out = Opponent(iso_path, defender, 0), []
    for push, beats, distance in hits:
        them.stand_off(push)
        out.append(None if distance is None else them.lasts(beats, distance))
    return out


def long_hits(pool, iso_path, data, cells, plans):
    """{hit index: [Whole or None for each defender]} for the hits in the event that freeze you that long."""
    iso, co = spacing.open_iso(iso_path)
    indices, hits = [i for i in sorted(cells) if freezes(data, data['hits'][i])], []
    for index in indices:
        row = data['hits'][index]
        ft = spacing.Fighter(iso, spacing.jt.CAST[row['kind']], row['kind'], co)
        rows = [(i, r) for i, r in enumerate(data['hits']) if i in cells and r['kind'] == row['kind'] and spacing.same_way(r, row)]
        hits.append((ft.push, one_way(ft, co, row, rows, plans.get(index))))
    jobs = [(iso_path, defender, [(*hit, cells[i][column].distance if cells[i][column].why == spacing.READY else None)
                                  for i, hit in zip(indices, hits)]) for column, defender in enumerate(data['defenders'])]
    found = list(pool.imap(lasts_against, jobs, chunksize=1))
    return {index: [part[k] for part in found] for k, index in enumerate(indices)}
