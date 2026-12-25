"""Work out how far apart Crouch Cancel Training stands the CPU for each of its hits.

The distance puts the hit's own hitbox on a crouching opponent before any other hitbox of the move. Everything comes
from the ISO, posed frame by frame like scripts/jump_tops.py:

- An attack runs its first animation and script frame as it starts (ftAnim_8006EBA4) and doesn't blend in from the
  stance (its blend, ftData + 0x10, is 0), so its frame N shows the animation's frame N. A root motion attack's TransN
  is its movement (ft_80085030), and any other's stays in the pose.
- A hitbox is the segment from where it was last frame to where it is now, with its radius, except its first frame,
  which is a point. It hits when that touches a hurtbox's capsule (lbColl_80006E58).
- Each frame checks hitboxes 0 to 3 in order against the whole opponent, and the first to touch is the hit
  (ftColl_80078C70). Every other one in its group then counts as having hit too, until the group goes away
  (ftColl_800768A0), which is what makes a move hit more than once.
- The opponent crouches (SquatWait), facing the attacker. The distance has to work on every frame of that loop, with
  MARGIN to spare: a touch closer than that to the edge counts as one that might miss, or might hit.
- Two fighters on the ground push each other apart until they're the sum of their widths (ftData + 0x50) apart
  (ftCommon_8007DD7C), so a distance past that is chosen when there is one.

Distances are center to center, in Melee units. A negative one is behind the attacker.

An aerial also needs a timing, which is the same against everyone: a short or full hop straight up, the frame it starts
the aerial on, and maybe one it fast falls on. Counting from the first frame in the air (1):

- The hop's first frame rises the whole speed (ftCo_Jump_Phys skips gravity once), unless the aerial's already out.
  Then it's gravity before each move, no faster than the terminal speed. A fast fall sets its own speed, from the frame
  after the character starts falling (ftCommon_CheckFallFast).
- It lands once the bottom of its collision box touches the floor: 2 under the lowest of its six joints, but never
  under TopN (mpColl_LoadECB_JObj). The box's bottom stays at TopN for the first 10 frames.
- Landing ends the aerial and its hitboxes before they can hit that frame. So a move that would hit again, or whose
  early hitbox is in the way, still works if it lands or passes over in time.
- The landing lag is the move's halved (an L-cancel), or a plain landing's outside the frames the move sets its first
  flag for (its auto-cancel). A few landings have hitboxes of their own. The animation plays at the rate that fits the
  lag (ftCo_LandingAir_EnterWithMsidLag). Mr. Game & Watch's neutral, back and up airs can't be L-cancelled.
- Link's and Young Link's down airs bounce off what they hit and lose their hitboxes for 30 frames, unless the script
  makes new ones: the early hit always runs into the late one.

A special is flown by the game's own code from standing (scripts/special_flight.py), which says what state it's in, on
which frame of its animation and where, up to the frame it could shield. Most are one press of B from the ground. A
charged one holds it until it goes by itself, and the later swings of Marth's and Roy's side-Bs press it again as early as
they can. A hit that can't do to everyone is tried out of a hop too, with B on every frame of it, short hops first. Like
an aerial, a hit has one way to do it, whoever it's on. NOT_YET has the ones left out.

Usage: python -I scripts/crouch_cancel_spacing.py [path/to/melee.iso] [--write | --specials]
       It prints every hit's distances, or just the specials', or with --write, makes src/crouch_cancel_hits.h. That
       takes close to an hour, most of it the moves that hit several times.
"""
from collections import Counter, namedtuple
import json
import math
from multiprocessing import Pool
from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crouch_cancel as cc  # noqa: E402
import fighter_move_data as f  # noqa: E402
import jump_tops as jt  # noqa: E402
import recovery_windows as rw  # noqa: E402

SCRIPT_UNITS = 0.003906
MARGIN = .3
CROUCH_POSES = 5
STEP = .25
COARSE = np.arange(-45, 70.01, 1.)
FINE = np.arange(-45, 70.01, STEP)
FAR = 9.  # A gap past any that matters.
TIP_ROOM = 1.  # How far past the edge the tip of a hit is, to be sure of it.
SLIDE_FRAMES = 60

READY, NO_REACH, BEHIND_ANOTHER, HITS_AGAIN = range(4)

Box = namedtuple('Box', 'id group bone radius offset hit element ground air')
Out = namedtuple('Out', 'id box start end fresh')  # A hitbox out on a frame: its segment, and whether it's new.
# One hit on one opponent: whether it works, how far apart, how much room that leaves (3 at most) and the frame it hits.
Cell = namedtuple('Cell', 'why distance room when')


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


class Fighter(jt.Fighter):
    """A fighter posed for hitboxes and hurtboxes."""

    def __init__(self, iso, prefix, kind, co):
        super().__init__(iso, prefix, kind, co)
        self.kind, self.prefix = kind, prefix
        self.push = f.f32(self.body, f.u32(self.body, self.ftdata + 0x50) + 4)
        self.names = {}
        table = f.u32(self.body, self.ftdata + 0x0C)
        for i in range(480):
            name = f.u32(self.body, table + i * 0x18)
            if name and name < len(self.body):
                short = self.body[name:].split(b'\0', 1)[0].decode('ascii', 'replace')
                self.names[i] = short.split('ACTION_')[-1].replace('_figatree', '')

    def crouch(self):
        """Hurt capsules (start, end, radius) for poses spread over each crouch loop: arrays of poses x capsules."""
        moves = [m for m in ('SquatWait', 'SquatWait1', 'SquatWait2') if m in self.actions]
        starts, ends, radii = [], [], []
        for move in moves:
            frames = max(self.frames(move), 1)
            for k in range(CROUCH_POSES):
                world = self.world(move, frames * k // CROUCH_POSES)
                a, b, r = [], [], []
                for bone, _, _, ax, ay, az, bx, by, bz, radius in self.hurtboxes:
                    m = np.array(world[self.part_joint[bone]])[:3]
                    a.append(m[:, :3] @ (ax, ay, az) + m[:, 3])
                    b.append(m[:, :3] @ (bx, by, bz) + m[:, 3])
                    r.append(radius * abs(np.linalg.det(m[:, :3])) ** (1 / 3))
                starts.append(a), ends.append(b), radii.append(r)
        return np.array(starts), np.array(ends), np.array(radii)

    def frames(self, move):
        return self.anim(move)[0]

    def travel(self, move, frame):
        """How far forward root motion has moved an attack by a frame."""
        frames, curves, root = self.anim(move)
        z = curves.get((self.transn, 7))
        return self.scale * (z[min(frame, len(z) - 1)] - z[0]) if root and z else 0.


JAB_LOOP, JAB_END = 'Attack100Loop', 'Attack100End'


def rapid_jab(ft):
    """A rapid jab with nothing held after it starts, as (the frame it goes into its end on, its hitbox commands as
    frames_out() has them, on frames that keep counting as it goes around).

    Its script and its animation don't always go around together: most wait for the animation to (command 8), but Mewtwo's
    and Mr. Game & Watch's only count. So this is the game's own timer (ftAction_80073240). It stops at the first command
    20 once the animation's been around (ftCo_Attack100Loop_Anim)."""
    action = next(i for i, name in ft.names.items() if name == JAB_LOOP)
    body, length = ft.body, ft.frames(JAB_LOOP)
    p, timer, loops, calls, events = f.u32(body, f.u32(body, ft.ftdata + 0x0C) + action * 0x18 + 0x0C), -1, [], [], []
    for n in range(4 * length):
        frame, stops = n % length, False
        if timer is not None and n:
            timer -= 1
        while timer is None and frame < 1 or timer is not None and timer <= 0:
            timer = -frame if timer is None else timer
            word = f.u32(body, p)
            op, low, at = word >> 26, word & 0x3FFFFFF, p
            p += 4 * (rw.WORDS[op - 10] if op >= 10 else 1)
            assert op, 'it never stops'
            if op == 1:
                timer += low
            elif op == 2:
                timer = low - frame
            elif op == 3:
                loops.append([low, p])
            elif op == 4:
                loops[-1][0] -= 1
                if loops[-1][0]:
                    p = loops[-1][1]
                else:
                    loops.pop()
            elif op == 5:
                calls.append(at + 8)
                p = f.u32(body, at + 4)
            elif op == 6:
                p = calls.pop()
            elif op == 7:
                p = f.u32(body, at + 4)
            elif op == 8:
                timer = None  # Until the animation goes around.
            elif op == 20 and low == 0:
                stops = n >= length
            elif op in (11, 12, 15, 16):
                events.append((n, op, [f.u32(body, at + 4 * i) for i in range(5)]))
        if stops:
            return n, events
    raise AssertionError('it never stops')


def frames_out(ft, action, times=None, still=False, carried=None, events=None):
    """[(index, [Out])]: every time an action has a hitbox out, of the animation frames it's shown on. An attack's are 1
    to its length. Its timing is crouch_cancel.boxes()'s. `still` leaves its root motion out. `carried` is the action
    whose hitboxes it still has from before it started, for good. `events` are its hitbox commands if they've been
    worked out, for one that goes around."""
    owner, around = action if carried is None else carried, events is not None
    move, script = ft.names[action], f.u32(ft.body, f.u32(ft.body, ft.ftdata + 0x0C) + owner * 0x18 + 0x0C)
    body, p, length = ft.body, script, ft.frames(move)
    frame, early, loops, calls, events = 0, 1, [], [], events or []
    for _ in range(0 if around else 6000):
        word = f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0 or frame > length:
            break
        if op == 1:
            frame, early = max(frame + low - early, frame), 0 if low else early
        elif op == 2:
            frame, early = max(frame, low), 0
        elif op == 3:
            loops.append([low, p + 4])
        elif op == 4:
            loops[-1][0] -= 1
            if loops[-1][0] > 0:
                p = loops[-1][1]
                continue
            loops.pop()
        elif op == 5:
            calls.append(p + 8)
            p = f.u32(body, p + 4)
            continue
        elif op == 6:
            p = calls.pop()
            continue
        elif op == 7:
            p = f.u32(body, p + 4)
            continue
        elif op in (11, 12, 15, 16):
            events.append((frame, op, [f.u32(body, p + 4 * i) for i in range(5)]))
        p += 4 * (rw.WORDS[op - 10] if op >= 10 else 1)
    if carried is not None:
        events = [event for event in events if event[0] <= times[0]]
    live, last, out, done = {}, {}, [], 0
    for index, time in enumerate(times) if times is not None else ((n, n) for n in range(1, length + 1)):
        fresh = set()
        while done < len(events) and events[done][0] <= time:
            _, op, w = events[done]
            done += 1
            if op == 11:
                which, group = w[0] >> 23 & 7, w[0] >> 20 & 7
                if which not in live or live[which].group != group:
                    fresh.add(which)
                only = w[0] >> 19 & 1 or w[3] >> 3 & 1
                hit = (w[0] & 0x3FF, w[3] >> 23, w[3] >> 14 & 511, w[4] >> 23, w[3] >> 5 & 511)
                live[which] = Box(which, group, w[0] >> 11 & 0xFF, (w[1] >> 16) * SCRIPT_UNITS,
                                  tuple(s16(v) * SCRIPT_UNITS for v in (w[1] & 0xFFFF, w[2] >> 16, w[2] & 0xFFFF)),
                                  hit, w[4] >> 18 & 31, bool(w[4] >> 1 & 1) and not only, bool(w[4] & 1) and not only)
                assert not w[0] >> 10 & 1, 'common bone ids are not followed'
            elif op == 12:
                which = w[0] >> 23 & 7
                if which in live:
                    live[which] = live[which]._replace(hit=(w[0] & 0x7FFFFF, *live[which].hit[1:]))
            elif op == 15:
                live.pop(w[0] & 0x3FFFFFF, None)
            else:
                live = {}
        if not live:
            last = {}
            continue
        shown = int(time + .5) % (length if around else 9999)
        world, dx, now, here = ft.world(move, shown), 0. if still else ft.travel(move, shown), {}, []
        for which, box in sorted(live.items()):
            m = np.array(world[ft.part_joint[box.bone]])[:3]
            now[which] = m[:, :3] @ box.offset + m[:, 3] + (0, 0, dx)
            new = which in fresh or which not in last
            here.append(Out(which, box, now[which] if new else last[which], now[which], new))
        last = now
        out.append((index, here))
    return out


def segment_gap(p0, p1, q0, q1):
    """The distance between segments p and q, broadcast over the leading axes."""
    d1, d2, r = p1 - p0, q1 - q0, p0 - q0
    a, e, fv = (d1 * d1).sum(-1), (d2 * d2).sum(-1), (d2 * r).sum(-1)
    c, b = (d1 * r).sum(-1), (d1 * d2).sum(-1)
    a_, e_ = np.maximum(a, 1e-9), np.maximum(e, 1e-9)
    den = a * e - b * b
    s = np.where(den > 1e-9, np.clip((b * fv - c * e) / np.maximum(den, 1e-9), 0, 1), 0)
    t = (b * s + fv) / e_
    s = np.where(t < 0, np.clip(-c / a_, 0, 1), np.where(t > 1, np.clip((b - c) / a_, 0, 1), s))
    t = np.clip(t, 0, 1)
    gap = (p0 + d1 * s[..., None]) - (q0 + d2 * t[..., None])
    return np.sqrt((gap * gap).sum(-1))


def turned(points, facing):
    """Model space points (side, up, forward) in the world's (forward, up, side), facing +x or -x."""
    return np.stack((facing * points[..., 2], points[..., 1], -facing * points[..., 0]), -1)


GROUNDED = np.zeros(1)


def gaps(out, crouch, before=GROUNDED, now=GROUNDED):
    """How far a hitbox is from touching the crouch (below 0 touches) at each FINE distance, with the attacker this high
    last frame and now: heights x poses x distances."""
    starts, ends, radii = crouch
    p0, p1 = turned(np.asarray(out.start), 1), turned(np.asarray(out.end), 1)
    before = now if out.fresh else before
    gap = np.full((len(now), len(starts), len(COARSE)), FAR)
    # Past these no part of the crouch is near it.
    top = (np.maximum(starts[..., 1], ends[..., 1]) + radii).max()
    low = np.nonzero(np.minimum(p0[1] + before, p1[1] + now) - out.box.radius < top + 3)[0]
    around = np.abs(np.concatenate((starts, ends))[..., 2]).max() + radii.max() + out.box.radius + 2
    near = (COARSE >= min(p0[0], p1[0]) - around - 1) & (COARSE <= max(p0[0], p1[0]) + around + 1)
    for some in (low[i:i + 16] for i in range(0, len(low), 16)):  # Few enough at once to stay in the cache.
        up0, up1 = np.zeros((2, len(some), 1, 1, 1, 3))
        up0[..., 1], up1[..., 1] = before[some][:, None, None, None], now[some][:, None, None, None]
        for facing, side in (-1, COARSE >= 0), (1, COARSE < 0):  # In front, facing back at it, and behind.
            at = near & side
            if at.any():
                shift = np.zeros((1, at.sum(), 1, 1, 3))
                shift[..., 0] = COARSE[at][None, :, None, None]
                here = segment_gap(p0 + up0, p1 + up1, turned(starts, facing) + shift, turned(ends, facing) + shift)
                gap[np.ix_(some, range(len(starts)), at)] = np.minimum(
                    FAR, (here - radii - out.box.radius).min(-1)).transpose(0, 2, 1)
    left = np.clip(np.searchsorted(COARSE, FINE, 'right') - 1, 0, len(COARSE) - 2)
    part = FINE - COARSE[left]
    return gap[..., left] * (1 - part) + gap[..., left + 1] * part


def in_row(row, frame, box):
    return (box.id in row['boxes'] and any(a <= frame <= b for a, b in row['frames']) and box.hit[0] == row['damage'])


def spacing(attack, touches, mine, push, slide, front=.01, far=False):
    """One hit's Cell on one opponent. touches[frame index][box index] is gaps(), and mine(frame, box) whether that's the
    hit. `slide` is how far it has moved the opponent by so many frames after it, or None if nothing can hit again.
    `front` is what facing them is worth, in units of room. `far` is as far in front as it surely reaches instead of the
    roomiest spot."""
    shape = touches[0][0].shape
    done, lost, when = np.zeros(shape, bool), np.zeros(shape, bool), np.zeros(shape, int)
    room = np.full(shape, FAR)  # How far past the edge the hit, or the nearest wrong one before it, is.
    touch = np.zeros(shape, bool)
    for (frame, outs), here in zip(attack, touches):
        for out, gap in zip(outs, here):
            if not out.box.ground:
                continue
            open_ = ~done & ~lost
            if mine(frame, out.box):
                touch |= gap < -MARGIN
                hit = open_ & (gap < -MARGIN)
                room = np.where(hit, np.minimum(room, -gap), room)
                when = np.where(hit, frame, when)
                done |= hit
            else:
                lost |= open_ & (gap < MARGIN)
                room = np.where(open_, np.minimum(room, gap), room)
    good = done.all(0)
    if not good.any():
        return Cell(BEHIND_ANOTHER if touch.all(0).any() else NO_REACH, 0., 0., 0)
    fine = good & ~hits_again(attack, touches, mine, done, when, slide).any(0) if slide else good
    if not fine.any():
        return Cell(HITS_AGAIN, 0., 0., 0)
    # Past where they'd push each other if anywhere does, then the roomiest spot, then in front.
    apart = fine & (np.abs(FINE) >= push + .2)
    pool = apart if apart.any() else fine
    score = np.where(pool, np.minimum(np.minimum(edge(pool), room.min(0)), 3) + (FINE > 0) * front - np.abs(FINE) * 1e-4, -1)
    if far:
        score += FINE * (pool & (room.min(0) >= TIP_ROOM))
    best = int(score.argmax())
    return Cell(READY, float(FINE[best]), float(min(edge(pool)[best], room.min(0)[best], 3)), int(when[:, best].min()))


def edge(ok):
    """How far each distance is inside its run of ones that work."""
    left, right = np.zeros(len(ok)), np.zeros(len(ok))
    for i in range(1, len(ok)):
        left[i] = left[i - 1] + STEP if ok[i] else 0
    for i in range(len(ok) - 2, -1, -1):
        right[i] = right[i + 1] + STEP if ok[i] else 0
    return np.minimum(left, right)


def hits_again(attack, touches, mine, done, when, slide):
    """Where a later part of the move hits the opponent a second time, as they slide away from the first."""
    again = np.zeros(done.shape, bool)
    for first in np.unique(when[done]):
        here = done & (when == first)
        seen, before = {}, None  # Each box's group, and whether it counts as having hit.
        for (frame, outs), gap in zip(attack, touches):
            if frame < first:
                continue
            if frame == first:
                hit_groups = {o.box.group for o in outs if mine(frame, o.box)}
                seen = {o.id: (o.box.group, o.box.group in hit_groups) for o in outs}
            else:
                kept = {o.id: seen[o.id] for o in outs if not o.fresh and o.id in seen and frame == before + 1}
                seen = {o.id: kept.get(o.id) or (o.box.group, any(v[1] for v in kept.values() if v[0] == o.box.group))
                        for o in outs}
                moved = slide(frame - first)
                for o, g in zip(outs, gap):
                    if o.box.ground and not seen[o.id][1]:
                        there = FINE + np.where(FINE >= 0, moved, -moved)
                        again |= here & np.array([np.interp(there, FINE, one, left=FAR, right=FAR) < 0 for one in g])
            before = frame
    return again


STEP1 = ('Jab', 'Rapid jab', 'Dash attack', 'Forward tilt', 'Up tilt', 'Down tilt', 'Forward smash', 'Up smash', 'Down smash')
ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / 'notes/frame-curiosities/crouch-cancel/crouch-cancel.json'


def is_ground(row):
    return row['move'].startswith(STEP1)


def slide_model(row, defender, friction, column):
    """How far the hit has slid the opponent along the floor by so many frames after it, at the event's own percent (one
    short of `crouch_down`, or of popping up): both freeze for the hit's hitlag first."""
    limits = [row[k][column] for k in ('crouch_down', 'crouch_up') if row[k][column] is not None]
    percent = min(limits) - 1 if limits else 100
    if percent < 0:
        percent = 0
    c = COMMON
    hit = cc.Hit(row['damage'], row['angle'], row['growth'], row['base'], row['set'])
    kb = cc.knockback(c, hit, percent, defender['weight'], True)
    angle = row['angle']
    if angle == 361:
        angle = 0 if kb < c.flat else min(c.floor_angle, c.floor_angle * (kb - c.flat) / (c.steep - c.flat) + 1)
    speed, x, path = kb * c.speed * math.cos(math.radians(angle)), 0., [0.]
    for _ in range(SLIDE_FRAMES):
        speed = math.copysign(max(0, abs(speed) - friction), speed)
        x += speed
        path.append(x)
    return lambda frames: path[min(frames, SLIDE_FRAMES)]


COMMON = None


def open_iso(iso_path):
    """The ISO, PlCo.dat's archive and its hit numbers, read once in each worker."""
    global COMMON, FILES
    if COMMON is None:
        iso = open(iso_path, 'rb')
        COMMON = cc.Common(iso)
        FILES = iso, f.archive(f.read_file(iso, 'PlCo.dat'))
    return FILES


def opponent(job):
    """A character's crouch, how close anyone can stand to it, and its floor friction."""
    iso, co = open_iso(job[0])
    ft = Fighter(iso, jt.CAST[job[1]], job[1], co)
    return ft.crouch(), ft.push, f.f32(ft.body, f.u32(ft.body, ft.ftdata) + 0x18)


def solve(job):
    """One attack's hits against everyone: [(hit index, [(reason, distance)])]."""
    iso_path, kind, action, rows, defenders, crouches = job
    iso, co = open_iso(iso_path)
    ft = Fighter(iso, jt.CAST[kind], kind, co)
    attack = frames_out(ft, action)
    out = {index: [] for index, _ in rows}
    for i, (defender, (crouch, push, friction)) in enumerate(zip(defenders, crouches)):
        touches = [[gaps(o, crouch)[0] for o in outs] for _, outs in attack]
        if (kind, rows[0][1]['move']) == (PEACH, 'Down smash'):
            # Her two are the first spin and the last by itself, both the strong hitbox. Every one reaches as far as the
            # rest, so the event keeps the ones before the last from hitting. It's from near the end of its reach.
            (first, strong), (last, _) = rows
            spin = [k for k, (frame, _) in enumerate(attack) if frame >= strong['frames'][-1][0]]
            for index, frames, far in ((first, range(len(attack)), False), (last, spin, True)):
                out[index].append(spacing([attack[k] for k in frames], [touches[k] for k in frames],
                                          lambda frame, box: in_row(strong, frame, box), ft.push + push, None, far=far))
            continue
        for index, row in rows:
            out[index].append(spacing(attack, touches, lambda frame, box: in_row(row, frame, box), ft.push + push,
                                      slide_model(row, defender, friction, i)))
    return list(out.items())


# Aerials --------------------------------------------------------------------

AIR_N, AIR_B, AIR_HI, AIR_LW, LAND_N, LAND_LW = 65, 67, 68, 69, 70, 74
LINK, YOUNG_LINK, GAW = 6, 20, 24
GAW_AIRS = {AIR_N: 347, AIR_B: 348, AIR_HI: 349}  # His own states (ftGw_AttackAirN_DecideAction).
LOCKED = 10          # Frames in the air before the collision box's bottom can leave TopN.
LONGEST_START = 60   # No hop's as long as this before its aerial.
FALLS = (0, 3, 6)    # How long after it can that a plan fast falls.
SCOUTS, KEPT = 6, 12 # The opponents every plan's tried on, and how many go on to everyone.
FULL_COST, TIGHT, TIGHT_COST, CLOSE, CLOSE_COST, SLACK, SLACK_COST = 4, 1, 6, 2, 4, .05, 3
FRONT = 1.           # An aerial that can hit either way faces them, unless there's this much less room.

# A timing: the frames in the air it starts the aerial on, fast falls on (0: never) and lands on, then its height after
# each, whether that's an auto-cancel, the frames until it can shield once it has landed, and how near the floor the
# collision box is on the frame before the landing or as far under it on that one, whichever's less.
Plan = namedtuple('Plan', 'full start fast land heights cancel lag slack')


class Aerial:
    """One character's aerial, from the hop to the landing."""

    def __init__(self, ft, co, state):
        self.ft, common = ft, f.u32(ft.body, ft.ftdata)
        self.move = ('AttackAirN', 'AttackAirF', 'AttackAirB', 'AttackAirHi', 'AttackAirLw')[state - AIR_N]
        self.actions = {name: i for i, name in reversed(ft.names.items())}
        self.action = self.actions[self.move]
        self.length = ft.frames(self.move)
        windows = rw.walk(ft.body, ft.scripts[self.move], self.length)
        self.iasa = windows['iasa'] or self.length
        self.flags = [(frame, value) for frame, which, value in windows['flags'] if which == 0]
        self.fast, self.landing = f.f32(ft.body, common + 0x74), int(f.f32(ft.body, common + 0xE4))
        # Mr. Game & Watch's own aerials can't be L-cancelled, and his up air lands with his back air's lag
        # (ftGw_LandingAirHi_Init).
        own = ft.kind == GAW and state in GAW_AIRS
        lag = AIR_B if own and state == AIR_HI else state
        divide = 1. if own else f.f32(co[0], f.u32(co[0], co[1]['ftLoadCommonData']) + 0xE8)
        self.lag = max(1, int(f.f32(ft.body, common + 0xE8 + 4 * (lag - AIR_N)) / divide))
        self.attack = dict(frames_out(ft, self.action))
        land = self.move.replace('Attack', 'Landing')
        rate = (ft.frames(land) + .1) / self.lag
        self.after = frames_out(ft, self.actions[land], [i * rate for i in range(self.lag)])
        self.joints = [ft.part_joint[p] for p in struct.unpack_from('>6h', ft.body, f.u32(ft.body, ft.ftdata + 0x44))]
        self.bottoms = {}

    def bottom(self, frame):
        """How far the collision box's bottom is over TopN on a frame of the attack."""
        if frame not in self.bottoms:
            world = self.ft.world(self.move, frame)
            self.bottoms[frame] = max(0., min(world[j][1][3] for j in self.joints) - 2)
        return self.bottoms[frame]

    def hop(self, full, start, fast):
        """TopN's height after each frame in the air, with the aerial out from `start` and a fast fall on `fast`, or None if
        it can't fall by then."""
        single = np.float32  # Some land right on the floor, where the game's rounding settles it.
        gravity, terminal, y, out = single(self.ft.attr['gravity']), single(self.ft.attr['terminal']), single(0), [0.]
        v, falling = single(self.ft.attr['jump_v' if full else 'hop_v']), False
        for k in range(1, 200):
            if k == fast:
                if v >= 0:
                    return None
                falling = True
            if k > 1 or start == 1:
                v = single(-self.fast) if falling else max(v - gravity, -terminal)
            y += v
            out.append(float(y))
        return np.array(out)

    def plan(self, full, start, fast):
        """That timing's Plan, or None if it lands too soon, or too late to be out or L-cancelled."""
        heights = self.hop(full, start, fast)
        if heights is None or start > 1 and heights[start - 1] <= 0:
            return None
        over = heights[start - 1]
        for k in range(start, start + self.length - 1):
            frame = k - start + 1
            before, over = over, heights[k] + (self.bottom(frame) if k >= LOCKED else 0.)
            if over <= 0:
                cancel = not next((value for at, value in reversed(self.flags) if at <= frame), 0)
                if fast >= k or frame > self.iasa + 4 and not cancel:
                    return None
                return Plan(full, start, fast, k, heights, cancel, self.landing if cancel else self.lag, min(before, -over))
        return None

    def plans(self):
        falls = [next(k for k in range(1, 200) if self.hop(full, 2, k) is not None) for full in (0, 1)]
        tries = [(full, start, fast) for full in (0, 1) for fast in (0, *(falls[full] + wait for wait in FALLS))
                 for start in range(1, LONGEST_START) if start != fast]
        return [p for p in (self.plan(*t) for t in tries) if p]

    def timeline(self, plan):
        """[(frame in the air, [Out], heights before and now)]: every frame of a plan with a hitbox out, the landing's too."""
        out = [(plan.start + n - 1, self.attack[n], plan.heights[plan.start + n - 2], plan.heights[plan.start + n - 1])
               for n in sorted(self.attack) if plan.start + n - 1 < plan.land]
        return out + ([] if plan.cancel else [(plan.land + i, outs, 0., 0.) for i, outs in self.after])


def mine_in(plan, row):
    """Whether a box out on a frame of a plan is the hit."""
    if row['states'][0] >= LAND_N:
        return lambda frame, box: frame >= plan.land and box.id in row['boxes'] and box.hit[0] == row['damage']
    return lambda frame, box: frame < plan.land and in_row(row, frame - plan.start + 1, box)


def air_state(row):
    state = row['states'][0]
    return state if state < LAND_N else state - LAND_N + AIR_N


def try_plans(aerial, plans, rows, crouch, push, slides):
    """{(plan index, hit index): Cell} on one opponent."""
    cells, touches = {}, [[] for _ in plans]
    lines = [aerial.timeline(p) for p in plans]
    shown = {}  # The same boxes at every height any plan has them at, worked out together.
    for q, line in enumerate(lines):
        for at, (_, outs, before, now) in enumerate(line):
            shown.setdefault(id(outs), (outs, []))[1].append((q, at, before, now))
        touches[q] = [None] * len(line)
    for outs, uses in shown.values():
        before, now = np.array([u[2] for u in uses]), np.array([u[3] for u in uses])
        found = [gaps(o, crouch, before, now) for o in outs]
        for i, (q, at, _, _) in enumerate(uses):
            touches[q][at] = [g[i] for g in found]
    for q, (plan, line) in enumerate(zip(plans, lines)):
        attack = [(frame, outs) for frame, outs, _, _ in line]
        for (index, row), slide in zip(rows, slides):
            mine = mine_in(plan, row)
            hits = [gap for (frame, outs), here in zip(attack, touches[q]) for o, gap in zip(outs, here) if mine(frame, o.box)]
            if hits:
                cells[q, index] = spacing(attack, touches[q], mine, push, slide, FRONT) \
                    if min(gap.min() for gap in hits) < -MARGIN else Cell(NO_REACH, 0., 0., 0)
    return cells


def cost(plan, cells):
    """What's wrong with a plan's hits: how long before the landing they come, how little room they have, a full hop, and
    a landing so near the floor that it could be a frame off. The CPU's as quick to shield as it can be, like someone
    good at it."""
    ready = [c for c in cells if c.why == READY]
    return FULL_COST * plan.full + SLACK_COST * (plan.slack < SLACK) + sum(
        max(0, plan.land - c.when) + max(0, TIGHT - c.room) * TIGHT_COST + CLOSE_COST * (0 <= plan.land - c.when < CLOSE)
        for c in ready) / max(1, len(ready))


def solve_air(job):
    """One aerial's hits against everyone: [(hit index, Plan or None, [Cell])]."""
    iso_path, kind, state, rows, defenders, crouches = job
    iso, co = open_iso(iso_path)
    ft = Fighter(iso, jt.CAST[kind], kind, co)
    aerial = Aerial(ft, co, state)
    plans = aerial.plans()
    bounces = kind in (LINK, YOUNG_LINK) and state == AIR_LW

    def on(i, plans, rows, poses=slice(None)):
        crouch, push, friction = crouches[i]
        slides = [None if bounces else slide_model(row, defenders[i], friction, i) for _, row in rows]
        return try_plans(aerial, plans, rows, [c[poses] for c in crouch], ft.push + push, slides)

    # Every plan on a few opponents, from the shortest crouch to the tallest, then the best ones on everyone.
    top = [np.maximum(starts, ends)[..., 1].max() for (starts, ends, _), _, _ in crouches]
    tall = sorted(range(len(defenders)), key=lambda i: top[i])
    scouts = [tall[round(k * (len(tall) - 1) / (SCOUTS - 1))] for k in range(SCOUTS)]
    out, found, left = [], {index: [] for index, _ in rows}, rows
    for full in (0, 1):  # A full hop only for what a short one can't do to all of them.
        these = [q for q, plan in enumerate(plans) if plan.full == full]
        tried = [on(i, [plans[q] for q in these], left, slice(0, 1)) for i in scouts]
        for at, index in tried[0]:
            cells = [cell[at, index] for cell in tried]
            found[index].append((-sum(c.why == READY for c in cells), cost(plans[these[at]], cells), these[at]))
        left = [(index, row) for index, row in rows if min(found[index], default=(0,))[0] > -SCOUTS]
        if not left:
            break
    kept = {index: [q for _, _, q in sorted(ranked)[:KEPT]] for index, ranked in found.items()}
    use = sorted({q for keep in kept.values() for q in keep})
    everyone = [on(i, [plans[q] for q in use], rows) for i in range(len(defenders))]
    for index, row in rows:
        tried = {q: [cells[use.index(q), index] for cells in everyone] for q in kept[index]}
        if not tried:
            out.append((index, None, [Cell(NO_REACH, 0., 0., 0)] * len(defenders)))
            continue
        q = min(tried, key=lambda q: (-sum(c.why == READY for c in tried[q]), cost(plans[q], tried[q]), q))
        cells = tried[q]
        if bounces and max(b for _, b in row['frames']) < 16:
            cells = [c._replace(why=HITS_AGAIN) if c.why == READY else c for c in cells]
        out.append((index, plans[q], cells))
    return out


# Specials -------------------------------------------------------------------

# How the CPU does one: its Inputs (scripts/special_flight.py), the frame it could shield on, and what of the stage it
# needs. That's how high its feet get if it leaves the ground (or 0), how far ahead it is from there on at the least, since
# a platform there would catch it, and how far ahead it ever gets. Then how near the floor it is around its landing.
# `turns` is for a move that changes when it hits: the first frame it can, and the shield's frame for a hit on each one from
# there. The room is what it needs when it hits, then.
Special = namedtuple('Special', 'inputs shield top back far falls slack turns', defaults=((),))
FALL_LOW, FALL_STEP, FALL_BANDS = 8, 4, 13  # The heights of every legal stage's platforms.
WAYS = ('N', 'S', 'Hi', 'Lw')
AIM = 45  # Held longer than Fox and Falco charge their up-Bs for, which is when they aim.
FOX, FALCO = 1, 22
# Grabs, speeds and numbers that aren't always the same, and moves whose hit is another state's or an item's.
NOT_YET = ('Koopa Klaw', 'Rollout', 'Egg Roll', "Farore's Wind (up-B), reappearing", 'Raptor Boost', 'Gerudo Dragon', 'Chain')
MARIO, CAPTAIN, DK, PIKACHU, MEWTWO, LUIGI, MARTH, DR_MARIO, PICHU, GANON, ROY = 0, 2, 3, 12, 16, 17, 18, 21, 23, 25, 26
# The last frame of holding B before it goes by itself.
LONGEST_CHARGE = {(MARTH, 'N'): 131, (ROY, 'N'): 221, (PIKACHU, 'S'): 83, (PICHU, 'S'): 173, (LUIGI, 'S'): 87}
CHARGE_DAMAGE = 'Skull Bash', 'Green Missile'  # Their damage comes from the charge, not their script.
JUDGED = 2, 3, 4, 5, 6, 7, 9  # Judge's hammers with a hit that's in the table.
LONG_AIR = {(CAPTAIN, 'N'), (MARIO, 'Lw'), (LUIGI, 'Lw'), (DR_MARIO, 'Lw')}  # They need a double jump to come out before landing.
TOO_LONG = 'Warlock Punch (neutral-B), air'  # It lands first even then.
FLYING = {(PIKACHU, 350), (PICHU, 350), (LUIGI, 351)}  # They launch with the hitbox of the state before.
PRESS = {'wait': 'WAIT', 'charged': 'CHARGED', 'roll': 'ROLL', 'jump': 'JUMP', 'N': 'NEUTRAL', 'S': 'SIDE', 'Hi': 'UP', 'Lw': 'DOWN', 'ahead': 'AHEAD'}
HOP = 3.  # Anything that rises less than this is still on the ground.
HOP_KEPT = 4  # How many ways to do a hit out of a hop go on to everyone.
LATE_TOUCH = 2  # How much later than its Cell says a hit can be, with the crouch in another pose.
WORTH_IT = 4  # A hit that works from the ground only takes a hop if it's ready on this many more of them.


def flown(ft, path):
    """[(frame, [Out])] for a flight: its hitboxes where it has them, counted from the press."""
    out, first = [], 0
    while first < len(path):
        last = first
        while last + 1 < len(path) and path[last + 1].state == path[first].state and path[last + 1].frame > path[last].frame:
            last += 1
        action = ft.flier.action(path[first].state)
        before = ft.flier.action(path[first - 1].state) if (ft.kind, path[first].state) in FLYING else None
        for i, outs in frames_out(ft, action, [at.frame for at in path[first:last + 1]], True, before) if action in ft.names else ():
            n = first + i
            now = np.array((0, path[n].y, path[n].x))
            before = np.array((0, path[n - 1].y, path[n - 1].x)) if n else now
            out.append((n, [o._replace(start=o.start + (now if o.fresh else before), end=o.end + now) for o in outs]))
        first = last + 1
    return out


def recipes(ft, which):
    """The ways to do a special, the plainest first: lists of lists of Inputs."""
    from special_flight import AHEAD, CHARGED, JUMP, ROLL, WAITS, Input
    ways, b, rolls = [], Input(0, 0, which), [()]
    if (ft.kind, which) == (GAW, 'S'):
        rolls = [(Input(n, n, ROLL),) for n in JUDGED]
    if ft.kind in (FOX, FALCO) and which == 'Hi':
        ways = [[b, Input(1, AIM, AHEAD)]]
    elif (ft.kind, which) in LONGEST_CHARGE:
        ways = [[b], [Input(0, LONGEST_CHARGE[ft.kind, which], which)]]
        if ft.kind == LUIGI:
            ways = [[*way, Input(2, 2, ROLL)] for way in ways] + [[b, Input(1, 1, ROLL)]]
    elif ft.kind == DK and which == 'N':
        ways = [[b, Input(7, 7, which)], [b, Input(0, 0, CHARGED)]]
    elif ft.kind == MEWTWO and which == 'N':  # An L cancels the charge, from its loop on.
        ways = [[b, Input(n, n, WAITS)] for n in range(17, 27)]
    elif ft.kind in (MARTH, ROY) and which == 'S':
        ways = swings(ft, [b], (('N', 'Hi'), ('N', 'Hi', 'Lw'), ('N', 'Hi', 'Lw')))
    yield ways or [[b, *roll] for roll in rolls]
    squat = ft.flier.squat()
    for full in (0, 1):
        jump = Input(0, squat if full else 0, JUMP)
        presses = range(squat, len(ft.flier.attempt([jump])))
        if ft.kind == DK and which == 'N':
            yield [[jump, Input(n, n, which), last] for n in presses
                   for last in (Input(n + 7, n + 7, which), Input(0, 0, CHARGED))]
        elif ft.kind == ROY and which == 'S':  # His third swing up is its own hit in the air.
            yield [way for n in presses for way in swings(ft, [jump, Input(n, n, which)], (('N',), ('Hi',)))]
        elif ft.kind == LUIGI and which == 'S':
            yield [[jump, Input(n, n, which), Input(roll, roll, ROLL)] for n in presses for roll in (1, 2)]
        else:
            yield [[jump, Input(n, n, which), *roll] for n in presses for roll in rolls]
    if (ft.kind, which) in LONG_AIR:
        yield [[jump, Input(t, t, JUMP), Input(n, n, which)] for t in range(squat + 12, presses[-1], 3) for n in range(t + 1, t + 30, 2)]


def swings(ft, inputs, sticks):
    """A Dancing Blade that far in, and every way on from there with each swing as early as it can be. sticks has the ones
    that each later swing is different for."""
    from special_flight import Input
    def states(way):
        return {at.state for at in ft.flier.attempt(way) or () if at.state >= FIRST_SPECIAL}
    out, before, last = [inputs], states(inputs), inputs[-1].at
    def way(wait, how):
        return inputs + [Input(last + wait, last + wait, how)]
    for how in sticks[0] if sticks else ():
        def works(wait):
            return wait and states(way(wait, how)) - before
        # It's nearly always as early as it was the last time, which two tries can tell.
        key = len(sticks), inputs[-1].how, how
        first = ft.waits.get(key)
        if not first or not works(first) or works(first - 1):
            first = next(filter(works, range(1, 40)), None)
        if first:
            ft.waits[key] = first
            out += swings(ft, way(first, how), sticks[1:])
    return out


def as_special(inputs, path, slack):
    """A Special from how it went. `falls` is where it could land on a platform: for every FALL_STEP of height from
    FALL_LOW up, the nearest and farthest ahead it is as it comes down through there, or None if it never does."""
    top, falls = max(at.low for at in path), []
    for low in range(FALL_LOW, FALL_LOW + FALL_STEP * FALL_BANDS, FALL_STEP):
        xs = [at.x for a, b in zip(path, path[1:]) if b.low < a.low and b.low < low + FALL_STEP and a.low > low for at in (a, b)]
        falls.append((min(xs), max(xs)) if xs else None)
    return Special(tuple(inputs), len(path), top if top > HOP else 0., min(at.x for at in path), max(at.x for at in path),
                   tuple(falls), slack)


def with_turns(flier, how, cells, first, last):
    """A Special that changes when it hits, with the shield's frame for a hit on each frame from first to last, and the
    room for the latest it hits anyone."""
    ways = [flier.attempt(how.inputs, hit=n) for n in range(first, last + 1)]
    late = max(c.when for c in cells if c.why == READY) + LATE_TOUCH
    room = as_special(how.inputs, ways[min(late, last) - first], how.slack)
    return room._replace(shield=how.shield, turns=(first, tuple(map(len, ways))))


def fly(ft, rows, inputs):
    """One way to do a special: (Special, its hitboxes, {hit index: whether a box is that hit}, its flight), or None if it
    doesn't end or hit."""
    import special_flight
    kind = ft.kind
    path = ft.flier.attempt(inputs)
    attack = flown(ft, path) if path else []
    mine = {}
    charged = any(one.how == special_flight.CHARGED or one.how in WAYS and one.until > one.at for one in inputs)
    misfires = any(one == (1, 1, special_flight.ROLL) for one in inputs)
    twice = sum(one.how == special_flight.JUMP for one in inputs) > 1
    for index, row in rows:
        if twice and ', air' not in row['move']:
            continue
        if 'charge' in row['move'] and ('full charge' in row['move']) != charged or misfires != ('misfire' in row['move']):
            continue

        def is_it(n, box, row=row):
            if row['move'].startswith(CHARGE_DAMAGE):
                return box.id in row['boxes'] and ((kind, path[n].state) in FLYING or path[n].state in row['states'])
            return path[n].state in row['states'] and in_row(row, max(1, int(path[n].frame)), box)
        if any(is_it(n, o.box) for n, outs in attack for o in outs):
            mine[index] = is_it
    if not mine:
        return None
    special, first = as_special(inputs, path, ft.flier.slack), next(n for n, _ in attack)
    struck = ft.flier.attempt(inputs, hit=first)
    if ft.flier.reacts and [at.state for at in struck or ()] != [at.state for at in path]:
        special = special._replace(turns=(first, ()))  # `turned` has the rest.
    return special, attack, mine, path


def solve_special(job):
    """A character's specials against everyone: [(hit index, Special, [Cell])], without the ones it can't do yet."""
    import special_flight  # Unicorn's only needed here.
    iso_path, kind, which, rows, defenders, crouches = job
    iso, co = open_iso(iso_path)
    ft = Fighter(iso, jt.CAST[kind], kind, co)
    ft.kind, ft.flier, ft.waits = kind, special_flight.Flier(kind), {}

    def turned(how, cells):
        """It with the shield's frame for a hit on each frame, and the room for the latest it hits anyone."""
        if not how.turns or not any(c.why == READY for c in cells):
            return how
        last = max(n for n, _ in flown(ft, ft.flier.attempt(how.inputs)))
        return with_turns(ft.flier, how, cells, how.turns[0], last)

    def on(i, flight, only, poses=slice(None)):
        """{hit index: Cell} on one opponent."""
        (starts, ends, radii), push, friction = crouches[i]
        _, attack, mine, _ = flight
        crouch = starts[poses], ends[poses], radii[poses]
        touches = [[gaps(o, crouch)[0] for o in outs] for _, outs in attack]
        slide = (lambda index: None) if flight[0].turns else (  # Its hitbox goes as it changes.
            lambda index: slide_model(dict(rows)[index], defenders[i], friction, i))
        return {index: spacing(attack, touches, is_it, ft.push + push, slide(index))
                for index, is_it in mine.items() if index in only}

    def rank(how, cells):
        ready = [c for c in cells if c.why == READY]
        count = len(ready) + (WORTH_IT - 1 if ready and how.inputs[0].how != 'jump' else 0)
        wait = sum(how.shield - c.when + max(0, TIGHT - c.room) * TIGHT_COST for c in ready) / max(1, len(ready))
        return -count, wait + FULL_COST * (how.inputs[0].until > 0) + SLACK_COST * (how.slack < SLACK)

    # As with the aerials: every way on a few opponents, then the best ones on everyone.
    top = [np.maximum(starts, ends)[..., 1].max() for (starts, ends, _), _, _ in crouches]
    tall = sorted(range(len(defenders)), key=lambda i: top[i])
    scouts = [tall[round(k * (len(tall) - 1) / (SCOUTS - 1))] for k in range(SCOUTS)]
    best = {}
    for ways in recipes(ft, which):
        left = {index for index, _ in rows if index not in best or
                sum(c.why == READY for c in best[index][1]) < len(defenders)}
        if not left:
            break
        flights = [flight for flight in (fly(ft, rows, way) for way in ways) if flight]
        if len(flights) > HOP_KEPT:
            tried = [[on(i, flight, left, slice(0, 1)) for i in scouts] for flight in flights]
            keep = {q for index in left for q in sorted(
                (q for q, cells in enumerate(tried) if any(c[index].why == READY for c in cells if index in c)),
                key=lambda q: rank(flights[q][0], [c[index] for c in tried[q]]))[:HOP_KEPT]}
            flights = [flights[q] for q in sorted(keep)]
        for flight in flights:
            cells = [on(i, flight, left) for i in range(len(defenders))]
            for index in cells[0]:
                these = [c[index] for c in cells]
                if index not in best or rank(flight[0], these) < rank(*best[index]):
                    best[index] = flight[0], these
    return [(index, turned(how, cells), cells) for index, (how, cells) in best.items()]


def solve_all(iso_path, workers=16, only=None):
    """The table, {hit index in it: [Cell in its defender order]} for every hit that's in, and {hit index: Plan or
    Special} for the ones that aren't just an attack."""
    data = json.loads(TABLE.read_text(encoding='utf-8'))
    ground, air, special = {}, {}, {}
    for index, row in enumerate(data['hits']):
        if kind_of(row) == SPECIAL:
            if jt.CAST[row['kind']] and row['states'] and row['states'][0] >= FIRST_SPECIAL and \
                    not row['move'].startswith(NOT_YET):  # Nana has her own hits.
                special.setdefault(row['kind'], []).append((index, row))
        elif only == SPECIAL:
            continue
        elif kind_of(row) == AERIAL:
            air.setdefault((row['kind'], air_state(row)), []).append((index, row))
        elif is_ground(row):
            ground.setdefault((row['kind'], row['actions'][0]), []).append((index, row))
    with Pool(workers) as pool:
        crouches = pool.map(opponent, [(iso_path, d['kind']) for d in data['defenders']], chunksize=1)
        # The longest first, so that none's left running alone at the end.
        long = lambda item: -sum(len(row['boxes']) * (b - a) for _, row in item[1] for a, b in row['frames'] or ())
        jobs = [[(iso_path, *key, rows, data['defenders'], crouches) for key, rows in sorted(some.items(), key=long)]
                for some in (air, ground)]
        aerials = pool.map_async(solve_air, jobs[0], chunksize=1)
        pressed = pool.map_async(solve_special, [(iso_path, kind, which, rows, data['defenders'], crouches)
                                                 for kind, rows in sorted(special.items()) for which in WAYS], chunksize=1)
        found = pool.map_async(solve, jobs[1], chunksize=1)
        cells = {index: cells for part in found.get() for index, cells in part}
        planned = [one for some in (aerials, pressed) for part in some.get() for one in part]
        assert len({index for index, *_ in planned}) == len(planned), 'one hit is two specials'
        plans = {index: plan for index, plan, _ in planned}
        cells.update((index, cells) for index, _, cells in planned)
    return data, cells, plans


# What each hit is in the event, CCReady in src/crouch_cancel_hits.h: the kinds it does so far, and the ones to come.
GROUND, AERIAL, SPECIAL, PROJECTILE, CODED = range(5)
AERIALS = ('Neutral air', 'Forward air', 'Back air', 'Up air', 'Down air')
NESS, FIRST_SPECIAL = 8, 341
SHEIK, PEACH = 7, 9
# Two rows of their own for a move's first and last hits, instead of one for all of it. Both of Peach's are her strong one.
SPLIT = {(PEACH, 'Down smash'): ('first hit 14%', 'last hit 14%'), (SHEIK, 'Down smash'): ('first hit 13%', 'last hit 10%')}
RAPID_JAB, GAW_JAB_START = 'Rapid jab', 342  # He has to start his to have his spray in hand.
HEADER = ROOT / 'src/crouch_cancel_hits.h'
WHY = {NO_REACH: 'CC_NO_REACH', BEHIND_ANOTHER: 'CC_BEHIND', HITS_AGAIN: 'CC_AGAIN'}


def kind_of(row):
    if row['item']:
        return PROJECTILE
    if row['kind'] == NESS and row['move'].startswith(('Up smash', 'Down smash')):
        return CODED  # The yo-yo's code moves its hitbox (ftNs_AttackHi4_YoyoUpdateHitPos), not a bone.
    if is_ground(row):
        return GROUND
    return AERIAL if row['move'].startswith(AERIALS) else SPECIAL


# Moves whose interrupt can't shield (ftCo_Attack11_IASA, ftCo_Attack12_IASA, ftCo_AttackLw3_IASA and G&W's own): they
# crouch on its first frame and shield on the next.
NO_SHIELD = {44, 45, 57}
GAW_NO_SHIELD = {341, 345}


def first_shield(fighter, action, state):
    """The state's frame the attacker can first have a shield up on: its interrupt (IASA), or its animation's end."""
    length = fighter.length(action)
    iasa = rw.walk(fighter.body, fighter.actions[action][2], length)['iasa']
    if iasa is None:
        return length
    late = state in NO_SHIELD or fighter.kind == GAW and state in GAW_NO_SHIELD
    return min(iasa + late, length)


def names(rows):
    """What the event calls a character's hits: as short as tells them apart, like "Forward tilt, tipper 13%"."""
    def split(row):
        label, _, rest = row['hit'].partition(' (')
        strong, _, angle = label.partition(', ')
        frames = [f'{a}-{b}' if a != b else str(a) for a, b in row['frames'] or ()]
        return strong, angle.rstrip('\N{DEGREE SIGN}'), 'f' + frames[0] if frames else ''

    out = [(row['move'], *split(row)) for row in rows]
    plain = Counter((move, strong) for move, strong, _, _ in out)
    framed = Counter((move, strong, frames) for move, strong, _, frames in out)
    named = []
    for move, strong, angle, frames in out:
        text = f'{move}, {strong}'
        if plain[move, strong] > 1:
            others = {f for m, s, _, f in out if (m, s) == (move, strong)}
            if len(others) > 1:
                text += f' {frames}'
            if framed[move, strong, frames] > 1 and len({a for m, s, a, f in out if (m, s, f) == (move, strong, frames)}) > 1:
                text += f' at {angle}' if angle else ''
        named.append(text)
    count, seen = Counter(named), Counter()
    for i, text in enumerate(named):
        if count[text] > 1:
            seen[text] += 1
            named[i] = f'{text} #{seen[text]}'
    return named


def jab_shield(fighter):
    """The first frame a rapid jab that's let go of can shield on. The one it starts on is 1, as for any attack, and the
    states after it start on 0 (Fighter_ChangeMotionState, which leaves the rest to an attack's own code)."""
    end, _ = rapid_jab(fighter)
    return (fighter.frames('Attack100Start') if fighter.kind == GAW else 0) + end + fighter.frames(JAB_END)


def header(data, cells, plans, wholes, longs, iso_path):
    """src/crouch_cancel_hits.h: every hit by its character, in the table's order, and the distances and timings of the
    ones that are in. `wholes` is crouch_cancel_whole.whole_moves()'s: {a move's first hit: (all its hits, how, [Whole])}.
    `longs` is its long_hits()'s: {hit: [Whole]}."""
    column = {d['kind']: i for i, d in enumerate(data['defenders'])}
    iso = open(iso_path, 'rb')
    word = rw.read_dol(iso)
    by_kind = {}
    for index, row in enumerate(data['hits']):
        by_kind.setdefault(row['kind'], []).append((index, row))
    first, hits, distances, timings, aerials, presses, specials, inputs, turns, after, falls = [], [], [], [], [], [], [], {}, {}, [], {}
    parts = {part: some[0] for some, _, _ in wholes.values() for part in some[1:]}  # They're only in as their move's first.
    grounded, flying = (sum(kind_of(row) == kind and index not in parts for index, row in enumerate(data['hits']))
                        for kind in (GROUND, AERIAL))
    limits, number, alone = [], {}, []
    def percents(some):
        return '    {' + ', '.join('{%d, %d, %d}' % (one[2:5] if one else (-1,) * 3) for one in (
            some[column.get(defender, column[10])] for defender in range(len(jt.CAST)))) + '},'
    for kind in range(len(jt.CAST)):
        first.append(len(hits))
        rows, split = by_kind.get(kind, []), {}
        fighter = rw.Fighter(iso, word, kind) if rows else None
        for name, (index, row) in zip(names([row for _, row in rows]), rows):
            what, at, late, whole = kind_of(row), -2 if row['move'].startswith(TOO_LONG) else -1, 0, wholes.get(index)
            if (kind, row['move']) in SPLIT:
                which = split[row['move']] = split.get(row['move'], -1) + 1
                name = f"{row['move']}, {SPLIT[kind, row['move']][which]}"
                if kind == PEACH and which:
                    late, row = row['frames'][-1][0], data['hits'][index - 1]
            if whole:
                name, number[index] = f"{row['move']}, all hits", len(limits) + 1
                limits.append(percents(whole[2]))
            elif index in longs:  # After all of the whole moves.
                number[index] = len(wholes) + len(alone) + 1
                alone.append(percents(longs[index]))
            if index in parts:
                at = -3
            elif index in cells and what != CODED:
                mine, start = {GROUND: (distances, 0), AERIAL: (aerials, grounded), SPECIAL: (specials, grounded + flying)}[what]
                at, line = start + len(mine), []
                for defender in range(len(jt.CAST)):
                    if whole:
                        one = whole[2][column.get(defender, column[10])]
                        line.append(str(round(one.distance * 4)) if one else WHY[NO_REACH])
                        continue
                    why, distance, _, _ = cells[index][column.get(defender, column[10])]
                    line.append(str(round(distance * 4)) if why == READY else WHY[why])
                mine.append('    {' + ', '.join(line) + '},')
            special = [s for s in row['states'] if s >= FIRST_SPECIAL]
            state = special[0] if special else row['states'][0] if row['states'] else 0
            shield = first_shield(fighter, row['actions'][0], state) if what == GROUND else 0
            if row['move'] == RAPID_JAB:
                shield = jab_shield(Fighter(*open_iso(iso_path)[:1], jt.CAST[kind], kind, open_iso(iso_path)[1]))
                state = GAW_JAB_START if kind == GAW else state
            how = whole[1] if whole else plans.get(index)
            if what == AERIAL:
                state = air_state(row)
                state = GAW_AIRS.get(state, state) if kind == GAW else state
                shield = how.lag if how else 0
                if index not in parts:
                    timings.append('    {%d, %d, %d, %d},' % (how[:4] if how else (0,) * 4))
            elif index in cells and what == SPECIAL and index not in parts:
                shield = how.shield
                list_at = inputs.setdefault(how.inputs, sum(map(len, inputs)))
                if how.turns and how.turns not in turns:
                    turns[how.turns] = len(turns) + 1, how.turns[0], len(how.turns[1]), len(after)
                    after += how.turns[1]
                    assert max(after) < 256
                if how.top:
                    falls.setdefault(how.falls, len(falls) + 1)
                presses.append('    {%d, %d, %d, %d, %d, %d, %d},' % (
                    list_at, len(how.inputs), math.floor(round(how.back, 1)), math.ceil(round(how.far, 1)), math.ceil(how.top),
                    falls[how.falls] if how.top else 0, turns[how.turns][0] if how.turns else 0))
            assert shield < 256
            hits.append('    {"%s", %d, %d, %d, %d, %d, %d, %d, %d, %s, %d, %d},' % (
                name, at, state, shield, row['angle'], row['growth'], row['base'], row['set'], row['damage'],
                ('CC_GROUND', 'CC_AERIAL', 'CC_SPECIAL', 'CC_PROJECTILE', 'CC_CODED')[what], number.get(parts.get(index, index), 0), late))
    first.append(len(hits))
    most = max(b - a for a, b in zip(first, first[1:]))
    return '''#ifndef TM_CROUCH_CANCEL_HITS_H
#define TM_CROUCH_CANCEL_HITS_H
/* Generated by scripts/crouch_cancel_spacing.py --write. Don't edit it by hand.
 *
 * Every hit in the crouch cancel table (notes/frame-curiosities/crouch-cancel),
 * by the character it's from, and how far apart to stand for each one Crouch
 * Cancel Training can do so far. The script says how the distances and the
 * aerials' timings are worked out. A hit's place among its character's is what's
 * saved, so it can't change: a hit that isn't ready yet is still listed. */

typedef struct CCHit {
    const char *name;
    s16 spacing; /* Its row in cc_spacing, or less than 0. */
    u16 state;
    u16 shield;  /* Its first frame with a shield up instead, by state.frame. An
                    aerial's is counted from the frame it lands on, and a
                    special's and a rapid jab's from the press. */
    u16 angle, growth, base, set;
    u8 damage;
    u8 kind;
    u8 whole;    /* Which of cc_whole it is, from 1, if its percents are there.
                    Up to CC_SEVERAL it's every hit of its move: the numbers
                    above are only its first one's, and the parts after it have
                    the same one. */
    u8 from;     /* Its hitboxes don't count before this state.frame. */
} CCHit;

/* What the event has to do for a hit. The ones without a spacing row aren't in
 * so far. */
enum CCKind { CC_GROUND, CC_AERIAL, CC_SPECIAL, CC_PROJECTILE, CC_CODED };

/* How to do an aerial, in frames in the air: the first is 1. */
typedef struct CCAerial {
    u8 full;  /* A full hop, not a short one. */
    u8 start; /* The frame it starts the aerial on, */
    u8 fast;  /* fast falls on, or 0, */
    u8 land;  /* and lands on. */
} CCAerial;

/* What's held from one frame to another, both counted from the first press: X,
 * B with the stick a way, the stick ahead without a button, or nothing.
 * The last two aren't held: Donkey Kong's punch is wound up before the B, and
 * a random number comes out as `at`, Judge's or Luigi's misfire (RNGControl). */
enum CCPress { CC_JUMP, CC_NEUTRAL, CC_SIDE, CC_UP, CC_DOWN, CC_AHEAD, CC_WAIT, CC_CHARGED, CC_ROLL };
typedef struct CCInput {
    u8 press;
    u8 at;
    u8 until;
} CCInput;

/* How to do a special: its first in cc_inputs, how many, and the room it needs. */
typedef struct CCSpecial {
    u16 input;
    u8 inputs;
    s8 back; /* How far ahead it ever is, at the least (under 0 if it slides back) */
    u8 far;  /* and at the most, */
    u8 top;  /* how high its feet get, or 0 if it stays on the ground, */
    u8 fall; /* which of cc_falls it is then, from 1, */
    u8 turn; /* and which of cc_turns, from 1, if it changes when it hits you. */
} CCSpecial;

/* Where the CPU stands: center to center, in quarters of a unit, less than 0
 * for a hit behind it. Or why there's nowhere. */
#define CC_SPACING_UNIT .25f
#define CC_NO_REACH 1000 /* It can't reach that character's crouch. */
#define CC_BEHIND 1001   /* Another of the move's hitboxes always touches first. */
#define CC_AGAIN 1002    /* The move hits again after it. */

/* CCHit.spacing without a row: it isn't ready yet, it always lands before this
 * comes out, or it's part of a whole move before it, so it's never shown. */
#define CC_NOT_YET -1
#define CC_TOO_LONG -2
#define CC_PART -3

#define CC_HITS %d
#define CC_MOST_HITS %d /* The most any character has. */
#define CC_GROUND_ROWS %d  /* The aerials' rows come after these, */
#define CC_SPECIAL_ROWS %d /* and the specials' after those. */
#define CC_WHOLES %d
#define CC_SEVERAL %d /* The ones of those that are every hit of a move. */

/* By FTKIND_*: where each character's hits start. */
static const u16 cc_first[%d] = {
    %s
};

static const CCHit cc_hits[CC_HITS] = {
%s
};

/* By an aerial's row in cc_spacing, less CC_GROUND_ROWS. */
static const CCAerial cc_aerials[%d] = {
%s
};

/* By a special's row, less CC_SPECIAL_ROWS. */
static const CCSpecial cc_specials[%d] = {
%s
};
static const CCInput cc_inputs[%d] = {
%s
};

/* How far ahead a special is as it comes down through each CC_FALL_STEP of
 * height from CC_FALL_LOW up, the nearest and the farthest. It never comes down
 * through the ones with the nearest past the farthest. */
#define CC_FALL_LOW %d
#define CC_FALL_STEP %d
#define CC_FALL_BANDS %d
static const s8 cc_falls[%d][CC_FALL_BANDS][2] = {
%s
};

/* A special that changes when it hits you: the frames it can shield on are in
 * cc_turn_shields, for a hit on `from`, the frame after that, and so on. */
typedef struct CCTurn {
    u8 from, count;
    u16 shield;
} CCTurn;
static const CCTurn cc_turns[%d] = {
%s
};
static const u8 cc_turn_shields[%d] = {
%s
};

/* The last percents of a whole move, or of a hit that freezes you for 10 frames
 * or more, by FTKIND_* of the one crouching: standing with the stick down, with
 * the worst DI, and only knocked down. -1 is never, and 999 always
 * (scripts/crouch_cancel_whole.py). */
static const s16 cc_whole[CC_WHOLES][%d][3] = {
%s
};

/* By FTKIND_* of the one crouching. Nana's are Popo's. */
static const s16 cc_spacing[%d][%d] = {
%s
};

#endif
''' % (len(hits), most, grounded, grounded + flying, len(limits + alone), len(limits), len(first), ', '.join(map(str, first)), '\n'.join(hits), len(timings), '\n'.join(timings),
       len(presses), '\n'.join(presses), sum(map(len, inputs)),
       '\n'.join('    ' + ' '.join('{CC_%s, %d, %d},' % (PRESS[one.how], one.at, one.until) for one in some) for some in inputs),
       FALL_LOW, FALL_STEP, FALL_BANDS, len(falls), '\n'.join('    {' + ', '.join(
           '{%d, %d}' % ((math.floor(round(band[0], 1)), math.ceil(round(band[1], 1))) if band else (1, 0)) for band in fall) + '},' for fall in falls),
       len(turns), '\n'.join('    {%d, %d, %d},' % turn[1:] for turn in turns.values()), len(after),
       '\n'.join('    ' + ' '.join(f'{n},' for n in after[i:i + 20]) for i in range(0, len(after), 20)),
       len(jt.CAST), '\n'.join(limits + alone), len(distances + aerials + specials), len(jt.CAST),
       '\n'.join(distances + aerials + specials))


def main():
    paths = [a for a in sys.argv[1:] if not a.startswith('--')]
    iso_path = paths[0] if paths else str(ROOT / 'melee.iso')
    data, cells, plans = solve_all(iso_path, only=SPECIAL if '--specials' in sys.argv else None)
    if '--write' in sys.argv:
        import crouch_cancel_whole
        with Pool(16) as pool:
            wholes = crouch_cancel_whole.whole_moves(pool, iso_path, data)
            longs = crouch_cancel_whole.long_hits(pool, iso_path, data, cells, plans)
        HEADER.write_text(header(data, cells, plans, wholes, longs, iso_path), encoding='utf-8', newline='\n')
        return
    reasons = ['ready', 'no reach', 'behind another', 'hits again']
    total = [0] * 4
    for index, row in sorted(cells.items()):
        counts = [sum(c.why == k for c in row) for k in range(4)]
        total = [a + b for a, b in zip(total, counts)]
        hit = data['hits'][index]
        near = [c.distance for c in row if c.why == READY]
        plan, how = (plans.get(index),) * 2
        plan, how = (None, how) if isinstance(how, Special) else (plan, None)
        print(f"{hit['attacker']:18} {hit['move']:28} {hit['hit']:40} " +
              ' '.join(f'{n}:{c}' for n, c in zip(reasons, counts) if c) +
              (f'  {min(near):.2f}..{max(near):.2f}' if near else '') +
              (f"  {'full' if plan.full else 'short'} hop, out on {plan.start}, " +
               (f'fast fall on {plan.fast}, ' if plan.fast else '') + f'lands on {plan.land}' +
               (', auto-cancel' if plan.cancel else '') if plan else '') +
              (f"  {' '.join(f'{one.how} {one.at}-{one.until}' for one in how.inputs)}, hits on {min((c.when for c in row if c.why == READY), default=0)}, shields on {how.shield}" +
               (f', up {how.top:.0f}' if how.top else '') + (f', ahead {how.far:.0f}' if how.far > 1 else '') if how else ''))
    print(dict(zip(reasons, total)))


if __name__ == '__main__':
    import crouch_cancel_spacing  # As the module crouch_cancel_whole.py knows, so its Plans and Specials are the same.
    crouch_cancel_spacing.main()
