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
an aerial, a hit has one way to do it, whoever it's on. NEVER has the ones that can't happen, and why.

A projectile is flown the same way, by the game's own item code (scripts/item_flight.py), until it's gone.

Usage: python -I scripts/crouch_cancel_spacing.py [path/to/melee.iso] [--write | --specials]
       It prints every hit's distances, or just the specials', or with --write, makes src/crouch_cancel_hits.h. That
       takes close to an hour, most of it the moves that hit several times.
"""
from collections import Counter, namedtuple
import gc
import json
import math
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import Pool
import os
from pathlib import Path
import struct
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # Or every worker sets aside 760 MB for math it doesn't do.
import numpy as np  # noqa: E402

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
WIDE = 130.01
FAR = 9.  # A gap past any that matters.
ENOUGH, NEAR = 1.5, .02  # The room an item needs, and what each unit farther away costs it, in units of room.
FINDS = 11  # The element of a hitbox that only looks for someone.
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

    def bent(self, move, frame, turns, stretch):
        """world() with some parts turned to angles, as ((part, axis), angle)s, and one stretched, as (part, scale)."""
        frames, curves, root = self.anim(move)
        joints = {(self.part_joint[part], 1 + axis): [angle] for (part, axis), angle in turns}
        if stretch:
            joints |= {(self.part_joint[stretch[0]], 8 + axis): [size] for axis, size in enumerate(stretch[1])}
        self.anims['bent'] = frames, {**curves, **joints}, root
        return self.world('bent', frame)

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


def frames_out(ft, action, times=None, still=False, carried=None, events=None, bends=None):
    """[(index, [Out])]: every time an action has a hitbox out, of the animation frames it's shown on. An attack's are 1
    to its length. Its timing is crouch_cancel.boxes()'s. `still` leaves its root motion out. `carried` is the action
    whose hitboxes it still has from before it started, for good. `events` are its hitbox commands if they've been
    worked out, for one that goes around. `bends` are how a special has turned and stretched the body at each time."""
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
        if bends:
            turns, size = bends[index]
            turns = [turn for turn in turns if turn[0][0]]  # The whole of them only turns to face the other way.
            if turns or size and ft.kind not in ROLLERS:
                world = ft.bent(move, shown, turns, (XROTN, size) if size and ft.kind not in ROLLERS else None)
            if size and ft.kind in ROLLERS:
                world = [np.diag((*size, 1)) @ np.vstack((np.array(m)[:3], (0, 0, 0, 1))) for m in world]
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


def look_wide(wide):
    """How far apart this job looks: past the usual for what only hits a long way off."""
    global COARSE, FINE
    COARSE, FINE = np.arange(-45, WIDE if wide else 70.01, 1.), np.arange(-45, WIDE if wide else 70.01, STEP)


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


# Where a hit works, as arrays over poses and FINE distances: whether it hits before anything else, how far past the edge
# it or the nearest wrong one before it is, the frame, and whether it ever touches.
Reach = namedtuple('Reach', 'done room when touch')


def reach(attack, touches, mine, shape=None):
    """Where one hit works on one opponent. touches[frame index][box index] is gaps(), and mine(frame, box) whether that's
    the hit."""
    shape = shape or next(gap.shape for here in touches for gap in here)
    done, lost, when = np.zeros(shape, bool), np.zeros(shape, bool), np.zeros(shape, int)
    room = np.full(shape, FAR)
    touch = np.zeros(shape, bool)
    for (frame, outs), here in zip(attack, touches):
        for out, gap in zip(outs, here):
            if not out.box.ground or out.box.element == FINDS:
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
    return Reach(done, room, when, touch)


def found(attack, touches, after):
    """The same for a move whose first hitboxes only look for someone, and which hits once they've found them. after(frame)
    is its (attack, touches, mine) from there if they do on that one. They're found anywhere from the first frame they
    could be, in any pose, to the last they'd have to be, and it has to work for all of those."""
    shape = next(gap.shape for here in touches for gap in here)
    first, last = np.full(shape, np.inf), np.full(shape, np.inf)
    looks = []
    for (frame, outs), here in zip(attack, touches):
        for out, gap in zip(outs, here):
            if out.box.element == FINDS and out.box.ground:
                first = np.where(np.isinf(first) & (gap < MARGIN), frame, first)
                last = np.where(np.isinf(last) & (gap < -MARGIN), frame, last)
                looks += [frame] if frame not in looks else []
    first, last = first.min(0), last.max(0)
    done, room, when, touch = np.tile(np.isfinite(last), (shape[0], 1)), np.full(shape, FAR), np.zeros(shape, int), np.isfinite(last)
    for frame in looks:
        here = (first <= frame) & (frame <= last) & np.isfinite(last)
        if here.any():
            got = reach(*after(frame), shape)
            done &= got.done | ~here
            room = np.where(here, np.minimum(room, got.room), room)
            when = np.where(here & got.done, np.maximum(when, got.when), when)
    return Reach(done, room, when, np.tile(touch, (shape[0], 1)))


def settle(got, push, again=None, front=.01, far=False, near=False):
    """One hit's Cell on one opponent, from where it works. again(frames) is where a later part of the move hits a second
    time if this hit is on one of those. It can take a while, so it's only asked about the ones around the best spot so far.
    `front` is what facing them is worth, in units of room. `far` is as far in front as it surely reaches instead of the
    roomiest spot, and `near` the closest that has enough room, for what flies on."""
    good = got.done.all(0)
    if not good.any():
        return Cell(BEHIND_ANOTHER if got.touch.all(0).any() else NO_REACH, 0., 0., 0)
    fine, room, asked = good, got.room.min(0), set()
    while True:
        # Past where they'd push each other if anywhere does, then the roomiest spot, then in front.
        apart = fine & (np.abs(FINE) >= push + .2)
        pool = apart if apart.any() else fine
        score = np.minimum(np.minimum(edge(pool), room), ENOUGH if near else 3) + (FINE > 0) * front - np.abs(FINE) * (NEAR if near else 1e-4)
        score = np.where(pool, score, -99)
        if far:
            score += FINE * (pool & (room >= TIP_ROOM))
        best = int(score.argmax())
        around = got.done & (np.abs(FINE - FINE[best]) <= 3 + 2 * STEP)
        frames = {*map(int, np.unique(got.when[around]))} - asked if again else ()
        if not frames:
            break
        asked |= frames
        fine = fine & ~again(frames).any(0)
        if not fine.any():
            return Cell(HITS_AGAIN, 0., 0., 0)
    return Cell(READY, float(FINE[best]), float(min(edge(pool)[best], room[best], 3)), int(got.when[:, best].min()))


def spacing(attack, touches, mine, push, slide, front=.01, far=False):
    """One hit's Cell. `slide` is how far it has moved the opponent by so many frames after it, or None if nothing can hit
    again."""
    got = reach(attack, touches, mine)
    again = (lambda frames: hits_again(lambda _: (attack, touches), mine, got.done, got.when, slide, frames)) if slide else None
    return settle(got, push, again, front, far)


def edge(ok):
    """How far each distance is inside its run of ones that work."""
    left, right = np.zeros(len(ok)), np.zeros(len(ok))
    for i in range(1, len(ok)):
        left[i] = left[i - 1] + STEP if ok[i] else 0
    for i in range(len(ok) - 2, -1, -1):
        right[i] = right[i + 1] + STEP if ok[i] else 0
    return np.minimum(left, right)


SEEN = 30  # How long after a hit you can do something about a projectile, if you can move by then.


def hits_again(after, mine, done, when, slide, frames, free=SLIDE_FRAMES):
    """Where a later part of the move hits the opponent a second time, as they slide away from the first, which is on one of
    these frames. after(frame) is what's out if it hits on that one: (attack, touches). A projectile doesn't count once
    they've been able to move for a while, from `free` frames after the first hit."""
    again = np.zeros(done.shape, bool)
    for first in sorted(frames):
        here = done & (when == first)
        seen, before = {}, None  # Each box's group, and whether it counts as having hit.
        for (frame, outs), gap in zip(*after(int(first))):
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
                    if o.box.ground and not seen[o.id][1] and not (isinstance(o.box.bone, tuple) and frame - first > max(free, SEEN)):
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
    def slide(frames):
        return path[min(frames, SLIDE_FRAMES)]
    slide.free = row['hitlag'][0] + int(kb * HITSTUN)
    return slide


HITSTUN = .4  # Frames for each unit of knockback.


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
WAYS = {'N': 'neutral-B', 'S': 'side-B', 'Hi': 'up-B', 'Lw': 'down-B'}
AIM = 45  # Held longer than Fox and Falco charge their up-Bs for, which is when they aim.
FOX, FALCO = 1, 22
# Hits that can't be practiced, by how their move starts, and the reason (CCHit.spacing): Popo's with Nana and her own, who
# sits out, the one the game clears before anything's checked against it (the frame it comes out runs the script twice), the
# pillar the spark becomes when it hits, and the egg behind Egg Roll's front, which is always out ahead of it below its top speed.
NEVER = {'Squall Hammer (side-B), with Nana': 'NANA', 'Belay (up-B), Nana': 'NANA', "Farore's Wind (up-B), reappearing": 'CLEARED',
         'PK Fire (side-B), pillar': 'FOLLOWS', 'Egg Roll (side-B), the egg, half speed': 'FRONT'}
MARIO, CAPTAIN, DK, PIKACHU, SAMUS, YOSHI, JIGGLYPUFF, MEWTWO, LUIGI, MARTH, ZELDA, DR_MARIO, PICHU, GANON, ROY = (
    0, 2, 3, 12, 13, 14, 15, 16, 17, 18, 19, 21, 23, 25, 26)
BOWSER, NESS, SHEIK, PEACH = 5, 8, 7, 9
ROLLERS = {YOSHI: range(355, 364), JIGGLYPUFF: range(341, 363)}  # The states they roll in.
XROTN = 2  # The part a zip stretches.
CHAIN, CHAIN_SCRIPT = (349, 350, 351, 352), 303
# What can only hit a long way off: Din's Fire, a thrown bomb's explosion, Link's full arrow, and the second half of a Quick
# Attack.
FAR_OFF = {(LINK, 'N'), (LINK, 'Lw'), (YOUNG_LINK, 'Lw'), (ZELDA, 'S'), (PIKACHU, 'Hi'), (PICHU, 'Hi')}
# The last frame of holding B before it goes by itself.
LONGEST_CHARGE = {(MARTH, 'N'): 131, (ROY, 'N'): 221, (PIKACHU, 'S'): 83, (PICHU, 'S'): 173, (LUIGI, 'S'): 87}
SHORTENED = 21  # The first frame Fox's side-B can be cut short on and still hit.
STORED = {SAMUS: (14, 7), MEWTWO: (17, 7)}  # Samus's and Mewtwo's shots: when a second B can let go of one, and the most.
# How long to hold the ones whose items are different for it: Ness's flash falls until it goes off by itself.
HOLDS = {(6, 'N'): (0, 60), (20, 'N'): (0, 60), (8, 'N'): range(110, 156, 5), (ZELDA, 'S'): (0, 100),
         (JIGGLYPUFF, 'N'): (0, 10, 20, *range(30, 42, 2), 60)}
WAIT_FOR = (MARTH, 'Lw'), (PEACH, 'N')  # Moves that only hit if they're hit first.
# Ness's thunder around and into his back: when it starts, and for how long it goes behind him and then down.
AROUND = (12 + 19, 8, 9), (12 + 19, 11, 7), (14 + 19, 5, 11), (10 + 19, 14, 5), (12 + 19, 2, 17), (14 + 19, 14, 17)
CHARGE_DAMAGE = 'Skull Bash', 'Green Missile'  # Their damage comes from the charge, not their script.
JUDGED = 2, 3, 4, 5, 6, 7, 9  # Judge's hammers with a hit that's in the table.
LONG_AIR = {(CAPTAIN, 'N'), (MARIO, 'Lw'), (LUIGI, 'Lw'), (DR_MARIO, 'Lw')}  # They need a double jump to come out before landing.
TOO_LONG = 'Warlock Punch (neutral-B), air'  # It lands first even then.
FLYING = {(PIKACHU, 350), (PICHU, 350), (LUIGI, 351)}  # They launch with the hitbox of the state before.
PRESS = {'wait': 'WAIT', 'charged': 'CHARGED', 'roll': 'ROLL', 'jump': 'JUMP', 'N': 'NEUTRAL', 'S': 'SIDE', 'Hi': 'UP', 'Lw': 'DOWN',
         'Eased': 'EASED', 'ahead': 'AHEAD', 'behind': 'BACK', 'above': 'ABOVE', 'below': 'BELOW', 'struck': 'STRUCK'}
# How long Jigglypuff charges for the slowest roll that hits and for the fastest, and how far apart her jumps are.
ROLL_SLOWEST, ROLL_CHARGED, PUFF_JUMPS = 35, 60, 20
CHASES = 8, 60, 4  # The distances a homing missile's tried at.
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
        shown = frames_out(ft, action, [at.frame for at in path[first:last + 1]], True, before,
                           bends=ft.flier.bends[first:last + 1]) if action in ft.names else ()
        if ft.kind == SHEIK and ft.throws and path[first].state in CHAIN:
            shown = chain(ft, path, first, last)
        for i, outs in shown:
            n = first + i
            if path[n].state in ROLLERS.get(ft.kind, ()):
                outs = rolling(outs, ft.flier.first[n], n and path[n - 1].state == path[n].state)
            now = np.array((0, path[n].y, path[n].x))
            before = np.array((0, path[n - 1].y, path[n - 1].x)) if n else now
            out.append((n, [o._replace(start=o.start + (now if o.fresh else before), end=o.end + now) for o in outs]))
        first = last + 1
    return out


def rolling(outs, first, going):
    """A roll's hitboxes on a frame, `first` being what its own code has made of the first of them (special_flight.ROLLERS).
    They're still the same ones when the animation goes around."""
    damage, on, group = first
    out = []
    for o in outs:
        if o.box.id == 0 and (not on or damage is None):
            continue
        box = o.box._replace(hit=(damage, *o.box.hit[1:]), group=group) if o.box.id == 0 else o.box
        out.append(o._replace(box=box, fresh=o.fresh and not going))
    return out


def chain(ft, path, first, last):
    """[(index, [Out])] for Sheik's chain, whose code puts her script's hitboxes along it and turns them on and off."""
    boxes = {o.box.id: o.box for _, outs in frames_out(ft, CHAIN_SCRIPT) for o in outs}
    from_her = lambda n, at: np.array((-at[2], at[1] - path[n].y, at[0] - path[n].x))  # noqa: E731
    out = []
    for n in range(first, last + 1):
        now, before = (ft.flier.placed[k] if 0 <= k < len(ft.flier.placed) else {} for k in (n, n - 1))
        if now:
            out.append((n - first, [Out(i, boxes[i], from_her(n - 1, before[i]) if i in before else from_her(n, at),
                                        from_her(n, at), i not in before) for i, at in sorted(now.items())]))
    return out


def thrown(shots):
    """[(frame, [Out])] for the hitboxes of a flight's items (scripts/item_flight.py). Its Boxes' `bone` is the table's
    `item`."""
    side = lambda at: np.array((-at[2], at[1], at[0]))  # noqa: E731
    return [(n, [Out((s.item, s.id), Box(s.id, s.group, (s.slot, s.script), s.radius, None, s.hit, None, s.ground, s.air),
                     side(s.before), side(s.now), s.fresh) for s in some if not s.done]) for n, some in enumerate(shots) if some]


def together(*attacks):
    """Several [(frame, [Out])] as one."""
    out = {}
    for attack in attacks:
        for frame, outs in attack:
            out.setdefault(frame, []).extend(outs)
    return sorted(out.items(), key=lambda one: one[0])


def recipes(ft, which):
    """The ways to do a special, the plainest first: lists of lists of Inputs."""
    from special_flight import ABOVE, AHEAD, BEHIND, BELOW, CHARGED, EASED, JUMP, ROLL, STRUCK, WAITS, Input
    ways, b, rolls = [], Input(0, 0, which), [()]
    if (ft.kind, which) == (GAW, 'S'):
        rolls = [(Input(n, n, ROLL),) for n in JUDGED]
    if (ft.kind, which) == (GAW, 'N'):
        rolls = [(Input(n, n, ROLL),) for n in range(1, 6)]
    if ft.kind in (FOX, FALCO) and which == 'Hi':
        ways = [[b, Input(1, AIM, AHEAD)]]
    elif ft.kind == FOX and which == 'S':  # A B cuts it short, or he'd run off half the stages.
        ways = [[b, Input(SHORTENED, SHORTENED, 'N')]]
    elif (ft.kind, which) in LONGEST_CHARGE:
        ways = [[b], [Input(0, LONGEST_CHARGE[ft.kind, which], which)]]
        if ft.kind == LUIGI:
            ways = [[*way, Input(2, 2, ROLL)] for way in ways] + [[b, Input(1, 1, ROLL)]]
    elif ft.kind == DK and which == 'N':
        ways = [[b, Input(7, 7, which)], [b, Input(0, 0, CHARGED)]]
    elif ft.kind in STORED and which == 'N':  # A second B lets go of what it has stored, as soon as it's charging.
        again, most = STORED[ft.kind]
        ways = [[b, Input(again, again, which), *([Input(n, n, CHARGED)] if n else [])] for n in range(most)]
        ways.append([b, Input(most, most, CHARGED)])
        if ft.kind == MEWTWO:  # An L cancels the charge, from its loop on.
            ways += [[b, Input(n, n, WAITS)] for n in range(17, 27)]
    elif (ft.kind, which) in HOLDS:
        ways = [[Input(0, n, which)] for n in HOLDS[ft.kind, which]]
    elif (ft.kind, which) in WAIT_FOR:
        plain = [at.state for at in ft.flier.attempt([b])]  # As soon as it's waiting.
        ways = [[b, next(one for one in (Input(n, n, STRUCK) for n in range(1, 40))
                         if [at.state for at in ft.flier.attempt([b, one]) or ()] != plain)]]
    elif (ft.kind, which) in ((SAMUS, 'S'), (PEACH, 'S')):
        ways = [[b], [Input(0, 0, EASED)]]
    elif ft.kind in (LINK, YOUNG_LINK, PEACH) and which == 'Lw':  # The second one throws what the first one pulled.
        n = len(ft.flier.attempt([b]) or ())
        ways = [[b, Input(n, n, which), *roll] for roll in ([(Input(1, 1, ROLL),), (Input(2, 2, ROLL),), (Input(3, 3, ROLL),), (Input(4, 4, ROLL),)]
                                                          if ft.kind == PEACH else [()])]
    elif ft.kind in (LINK, YOUNG_LINK) and which == 'S':  # Aimed up, it comes back from over their head.
        ways = [[b], [b, Input(1, 30, ABOVE)]]
    elif ft.kind == NESS and which == 'Hi':
        ways = [[b]] + [[b, Input(n, n + back - 1, BEHIND), Input(n + back, n + back + down - 1, BELOW),
                         Input(n + back + down, n + back + down + 60, AHEAD)] for n, back, down in AROUND]
    elif ft.kind in (PIKACHU, PICHU) and which == 'Hi':
        aim = lambda first, last, ways: [Input(first, last, way) for way in ways]  # noqa: E731
        ways = [[b]] + [[b, *aim(1, 15, first), *aim(16, 40, then)] for first in ((), (AHEAD,), (AHEAD, ABOVE))
                        for then in ((AHEAD,), (BELOW,), (AHEAD, BELOW), (BEHIND,))]
    elif (ft.kind, which) == (YOSHI, 'S'):  # It rolls for 6 seconds without another B.
        ways = [[b, Input(n, n, 'N')] for n in range(60, 130, 10)]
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
        elif ft.kind in STORED and which == 'N':  # One B lets go of what's stored in the air.
            yield [[jump, Input(n, n, which), *([Input(level, level, CHARGED)] if level else [])]
                   for level in range(STORED[ft.kind][1] + 1) for n in presses]
        elif ft.kind == ROY and which == 'S':  # His third swing up is its own hit in the air.
            yield [way for n in presses for way in swings(ft, [jump, Input(n, n, which)], (('N',), ('Hi',)))]
        elif (ft.kind, which) == (JIGGLYPUFF, 'N'):  # It takes enough jumps to still be up there when it's charged.
            jumps, hold = (5, ROLL_CHARGED) if full else (3, ROLL_SLOWEST)
            jumps = [Input(n, n, JUMP) for n in range(0, jumps * PUFF_JUMPS, PUFF_JUMPS)]
            first = jumps[-1].at + 6
            yield [[*jumps, Input(n, n + hold, which)] for n in range(first, first + 30)]
        elif (ft.kind, which) == (YOSHI, 'S'):
            yield [[jump, Input(n, n, which), Input(n + 120, n + 120, 'N')] for n in presses]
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


def as_special(inputs, path, slack, shots=()):
    """A Special from how it went. `falls` is where it could land on a platform: for every FALL_STEP of height from
    FALL_LOW up, the nearest and farthest ahead it is as it comes down through there, or None if it never does. An item that
    goes up that high counts too."""
    lines, items = [[(at.x, at.low) for at in path]], {}
    for some in shots:
        for shot in some:
            items.setdefault((shot.item, shot.id), []).append((float(shot.now[0]), float(shot.now[1])))
    lines += [line for line in items.values() if max(y for _, y in line) > FALL_LOW + FALL_STEP]
    top, falls = max(y for line in lines for _, y in line), []
    for low in range(FALL_LOW, FALL_LOW + FALL_STEP * FALL_BANDS, FALL_STEP):
        xs = [x for line in lines for a, b in zip(line, line[1:]) if b[1] < a[1] and b[1] < low + FALL_STEP and a[1] > low for x, _ in (a, b)]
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


# One way to do a special: its Special, its hitboxes, {hit index: whether a box is that hit}, its path, and for a move that
# looks for someone first, what it is if it finds them on a frame: (its hitboxes, the same of its hits, its path).
Flight = namedtuple('Flight', 'how attack mine path finds', defaults=(None,))


def matches(ft, row, path):
    """Whether a box out on a frame of a path is the hit."""
    def is_it(n, box):
        if row['item'] or isinstance(box.bone, tuple):
            return box.bone == tuple(row['item'] or ()) and box.id in row['boxes'] and box.hit[0] == row['damage']
        if path[n].state in CHAIN and ft.kind == SHEIK:
            return path[n].state >= row['states'][0] and box.id in row['boxes'] and box.hit[0] == row['damage']
        if row['move'].startswith(CHARGE_DAMAGE):
            return box.id in row['boxes'] and ((ft.kind, path[n].state) in FLYING or path[n].state in row['states'])
        frame = max(1, int(path[n].frame))
        if n and path[n - 1][:2] == path[n][:2]:  # It's held on the last frame of a zip.
            frame = min(frame, row['frames'][-1][1])
        return path[n].state in row['states'] and in_row(row, frame, box)
    return is_it


def fly(ft, rows, inputs):
    """One way to do a special, as a Flight, or None if it doesn't end or hit."""
    import special_flight
    path = ft.flier.attempt(inputs)
    own = flown(ft, path) if path else []
    attack = together(own, thrown(ft.flier.shots)) if path and ft.throws else own
    charged = any(one.how == special_flight.CHARGED or one.how in WAYS and one.until > one.at for one in inputs)
    misfires = any(one == (1, 1, special_flight.ROLL) for one in inputs)
    twice = sum(one.how == special_flight.JUMP for one in inputs) > 1

    def hits(attack, path):
        mine = {}
        for index, row in rows:
            if twice and ', air' not in row['move']:
                continue
            if not row['item'] and ft.kind not in ROLLERS and (
                    'charge' in row['move'] and ('full charge' in row['move']) != charged or misfires != ('misfire' in row['move'])):
                continue
            is_it = matches(ft, row, path)
            if any(is_it(n, o.box) for n, outs in attack for o in outs):
                mine[index] = is_it
        return mine
    looks = [n for n, outs in own if any(o.box.element == FINDS for o in outs)]
    if looks:
        seen = {}

        def finds(frame):
            if frame not in seen:
                there = ft.flier.attempt(inputs, contact=frame)
                out = flown(ft, there) if there else []
                out = [(n, outs) for n, outs in (together(out, thrown(ft.flier.shots)) if there and ft.throws else out) if n > frame]
                seen[frame] = out, hits(out, there), there
            return seen[frame]
        mine = finds(looks[0])[1]
        return Flight(as_special(inputs, path, ft.flier.slack), attack, mine, path, finds) if mine else None
    mine = hits(attack, path)
    if not mine:
        return None
    special = as_special(inputs, path, ft.flier.slack, ft.flier.shots if ft.throws else ())
    if own:
        first = own[0][0]
        struck = ft.flier.attempt(inputs, hit=first)
        if ft.flier.reacts and [at.state for at in struck or ()] != [at.state for at in path]:
            special = special._replace(turns=(first, ()))  # `turned` has the rest.
    return Flight(special, attack, mine, path)


def struck(ft, flight, index):
    """What's out in a flight after an item's hit has hit on a frame, without what can't hit them again, worked out once for
    each."""
    seen = {}

    def on(frame):
        if frame not in seen:
            box = next(o for n, outs in flight.attack if n == frame for o in outs if flight.mine[index](n, o.box))
            ft.flier.strike = frame, *box.id, box.box.hit[0]
            path = ft.flier.attempt(flight.how.inputs)
            ft.flier.strike = None
            seen[frame] = [(n, outs) for n, outs in together(flown(ft, path), thrown(ft.flier.shots)) if n > frame]
        return seen[frame]
    return on


def aim(ft):
    """How high the middle of a crouch is, where a homing missile goes (ftLib_GetCameraBonePos)."""
    at = f.u32(ft.body, ft.ftdata) + 0x16C
    bone, *offset = struct.unpack_from('>I3f', ft.body, at)
    pose = next(move for move in ('SquatWait', 'SquatWait1') if move in ft.actions)
    m = np.array(ft.world(pose, 0)[ft.part_joint[bone]])[:3]
    return float((m[:, :3] @ offset + m[:, 3])[1])


def chased(ft, flight, crouch, height, index):
    """Reach for a homing missile, which goes a different way for everywhere they could be."""
    out = None
    for near in range(*CHASES):
        ft.flier.target = near, height
        ft.flier.attempt(flight.how.inputs)
        attack = thrown(ft.flier.shots)
        ft.flier.target = None
        got = reach(attack, [[gaps(o, crouch)[0] for o in outs] for _, outs in attack], flight.mine[index], (len(crouch[2]), len(FINE)))
        if out is None:
            out = Reach(np.zeros_like(got.done), np.full_like(got.room, FAR), np.zeros_like(got.when), np.zeros_like(got.touch))
        here = np.abs(FINE - near) <= CHASES[2] / 2
        for all_, one in zip(out, got):
            all_[:, here] = one[:, here]
    return out


def special_solver(job):
    """What solve_special needs for one of a character's specials: (its fighter, on, turned), kept for the next time it's
    asked for in this process."""
    import special_flight  # Unicorn's only needed here.
    iso_path, kind, which, rows, defenders, crouches = job
    look_wide((kind, which) in FAR_OFF)
    if (kind, which) in SOLVERS:
        return SOLVERS[kind, which]
    SOLVERS.clear()  # A simulated game holds on to 80 MB until it's collected, and one is usually asked for many times in a row.
    gc.collect()
    iso, co = open_iso(iso_path)
    ft = Fighter(iso, jt.CAST[kind], kind, co)
    ft.flights = {}
    ft.kind, ft.waits, ft.throws = kind, {}, kind == SHEIK or any(row['item'] for _, row in rows)
    heights = [aim(Fighter(iso, jt.CAST[d['kind']], d['kind'], co)) for d in defenders] if (kind, which) == (SAMUS, 'S') else ()
    if ft.throws:
        import item_flight
        ft.flier = item_flight.Thrower(kind)
    else:
        ft.flier = special_flight.Flier(kind)
    replays = {}

    def turned(flight, cells):
        """How to do it with the shield's frame for a hit on each frame, and the room for the latest it hits anyone."""
        how = flight.how
        when = [c.when for c in cells if c.why == READY]
        if not when or not (how.turns or flight.finds):
            return how
        if not flight.finds:
            last = max(n for n, _ in flown(ft, ft.flier.attempt(how.inputs)))
            return with_turns(ft.flier, how, cells, how.turns[0], last)
        looks = [n for n, outs in flight.attack if any(o.box.element == FINDS for o in outs)]
        hits = {}  # The frame it hits on when it finds them on each one.
        for n in looks:
            attack, mine, there = flight.finds(n)
            if mine:
                hits[next(k for k, outs in attack for o in outs if any(is_it(k, o.box) for is_it in mine.values()))] = there
        used = range(min(when), max(when) + LATE_TOUCH + 1)
        ways = [hits[n] for n in used if n in hits]
        rooms = [as_special(how.inputs, there, how.slack) for there in ways]
        assert ways == [hits[n] for n in range(used[0], used[0] + len(ways))], 'it hits later on some frames'
        falls = [[band for band in bands if band] for bands in zip(*(room.falls for room in rooms))]
        return Special(how.inputs, how.shield, max(r.top for r in rooms), min(r.back for r in rooms), max(r.far for r in rooms),
                       tuple((min(a for a, _ in bands), max(b for _, b in bands)) if bands else None for bands in falls),
                       how.slack, (used[0], tuple(map(len, ways))))

    def on(i, flight, only, poses=slice(None)):
        """{hit index: Cell} on one opponent."""
        (starts, ends, radii), push, friction = crouches[i]
        crouch = starts[poses], ends[poses], radii[poses]
        touch = lambda attack: [[gaps(o, crouch)[0] for o in outs] for _, outs in attack]  # noqa: E731
        attack, touches = flight.attack, touch(flight.attack)
        cells = {}
        for index, is_it in flight.mine.items():
            if index not in only:
                continue
            row, again = dict(rows)[index], None
            slide = slide_model(row, defenders[i], friction, i)
            if flight.finds:
                got = found(attack, touches, lambda n: (flight.finds(n)[0], touch(flight.finds(n)[0]),  # noqa: B023
                                                        flight.finds(n)[1].get(index, lambda *_: False)))  # noqa: B023
            elif flight.how.inputs[0].how == special_flight.EASED and kind == SAMUS:
                got = chased(ft, flight, crouch, heights[i], index)
            else:
                got = reach(attack, touches, is_it)
                if row['item']:  # The item doesn't wait while they're frozen, and what it does next depends on the hit.
                    lag, out = row['hitlag'][0], replays.setdefault((flight.how.inputs, index), struck(ft, flight, index))
                    again = lambda frames: hits_again(lambda n: (out(n), touch(out(n))), is_it, got.done, got.when,  # noqa: B023,E731
                                                      lambda after: slide(max(0, after - lag)), frames, slide.free)  # noqa: B023
                elif not flight.how.turns:  # Its hitbox goes as it changes.
                    again = lambda frames: hits_again(lambda _: (attack, touches), is_it, got.done, got.when, slide, frames, slide.free)  # noqa: B023,E731
            cells[index] = settle(got, ft.push + push, again, near=bool(row['item']))
        return cells

    SOLVERS[kind, which] = solver = ft, on, turned
    return solver


SOLVERS = {}


def try_way(task):
    """One way to do a special against some of the opponents, and whether only in their first pose: (its Special, [{hit
    index: Cell}]), or None if it doesn't do anything."""
    job, inputs, left, who, quick = task
    ft, on, _ = special_solver(job)
    flight = ft.flights.get(tuple(inputs)) or fly(ft, job[3], inputs)
    if not flight:
        return None
    ft.flights = {tuple(inputs): flight}
    return flight.how, [on(i, flight, left, slice(0, 1) if quick else slice(None)) for i in who]


def solve_special(job, each=map):
    """A character's specials against everyone: [(hit index, Special, [Cell])], without the ones it can't do yet. `each` is
    what does the ways to do it, which can be a pool's map."""
    _, _, which, rows, defenders, crouches = job
    ft, _, turned = special_solver(job)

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
                sum(c.why == READY for c in best[index][2]) < len(defenders)}
        if not left:
            break
        if len(ways) > HOP_KEPT:
            tried = [(way, *got) for way, got in zip(ways, each(try_way, [(job, way, left, scouts, True) for way in ways])) if got]
            ways = [way for way, _, _ in tried]
            if len(tried) > HOP_KEPT:
                def kept(index):
                    works = [q for q, (_, _, cells) in enumerate(tried) if any(c[index].why == READY for c in cells if index in c)]
                    if not works and index not in best:  # Any of them can say why it doesn't.
                        return [q for q, (_, _, cells) in enumerate(tried) if index in cells[0]][:1]
                    return sorted(works, key=lambda q: rank(tried[q][1], [c[index] for c in tried[q][2]]))[:HOP_KEPT]  # noqa: B023
                ways = [ways[q] for q in sorted({q for index in left for q in kept(index)})]
        for way, got in zip(ways, each(try_way, [(job, way, left, range(len(defenders)), False) for way in ways])):
            for index in got[1][0] if got else ():
                these = [c[index] for c in got[1]]
                if index not in best or rank(got[0], these) < rank(best[index][1], best[index][2]):
                    best[index] = way, got[0], these
    return [(index, turned(fly(ft, rows, way), cells), cells) for index, (way, _, cells) in best.items()]


# The specials that take the longest to solve.
SLOWEST = {(BOWSER, 'N'), (LINK, 'S'), (YOUNG_LINK, 'S'), (SAMUS, 'S'), (SAMUS, 'N'), (MEWTWO, 'N'), (GANON, 'S'), (CAPTAIN, 'S'),
           (NESS, 'Hi'), (YOSHI, 'S'), (PEACH, 'N')}
SPREAD = 4  # How many of them have their ways being tried at once.


def solve_all(iso_path, workers=16, only=None):
    """The table, {hit index in it: [Cell in its defender order]} for every hit that's in, and {hit index: Plan or
    Special} for the ones that aren't just an attack."""
    data = json.loads(TABLE.read_text(encoding='utf-8'))
    ground, air, special = {}, {}, {}
    for index, row in enumerate(data['hits']):
        if kind_of(row) in (SPECIAL, PROJECTILE):
            if jt.CAST[row['kind']] and is_pressed(row):  # Nana has her own hits.
                special.setdefault((row['kind'], which_way(row)), []).append((index, row))
        elif only == SPECIAL:
            continue
        elif kind_of(row) == AERIAL:
            air.setdefault((row['kind'], air_state(row)), []).append((index, row))
        elif is_ground(row):
            ground.setdefault((row['kind'], row['actions'][0]), []).append((index, row))
    with ProcessPoolExecutor(workers) as pool:  # Which says so if a worker dies, instead of waiting for it.
        crouches = list(pool.map(opponent, [(iso_path, d['kind']) for d in data['defenders']]))
        # The longest first, so that none's left running alone at the end. What throws something is in the air for so long
        # that each way of doing it is a job of its own.
        long = lambda item: -sum(len(row['boxes']) * (b - a) for _, row in item[1] for a, b in row['frames'] or ())
        jobs = [[(iso_path, *key, rows, data['defenders'], crouches) for key, rows in sorted(some.items(), key=long)]
                for some in (air, ground)]
        aerials = [pool.submit(solve_air, job) for job in jobs[0]]
        threads = ThreadPoolExecutor(SPREAD)
        spread = lambda do, jobs: pool.map(do, jobs, chunksize=max(1, len(jobs) // 16))  # noqa: E731
        pressed = [threads.submit(solve_special, job, spread) if any(row['item'] for _, row in job[3]) else pool.submit(solve_special, job)
                   for job in ((iso_path, *key, special[key], data['defenders'], crouches)
                               for key in sorted(special, key=lambda one: one not in SLOWEST))]
        found = [pool.submit(solve, job) for job in jobs[1]]
        cells = {index: cells for part in found for index, cells in part.result()}
        planned = [one for some in (aerials, pressed) for part in some for one in part.result()]
        assert len({index for index, *_ in planned}) == len(planned), 'one hit is two specials'
        plans = {index: plan for index, plan, _ in planned}
        cells.update((index, cells) for index, _, cells in planned)
    return data, cells, plans


# What each hit is in the event, CCReady in src/crouch_cancel_hits.h: the kinds it does so far, and the ones to come.
GROUND, AERIAL, SPECIAL, PROJECTILE, CODED = range(5)
AERIALS = ('Neutral air', 'Forward air', 'Back air', 'Up air', 'Down air')
FIRST_SPECIAL = 341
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


def which_way(row):
    """The B press a special or a projectile is from, or None."""
    return next((which for which, button in WAYS.items() if f'({button})' in row['move']), None)


def same_way(one, other):
    """Whether two of a character's hits are from the same kind of attack, and the same special."""
    special = SPECIAL, PROJECTILE
    return (kind_of(one) in special) == (kind_of(other) in special) and which_way(one) == which_way(other)


def is_pressed(row):
    """Whether a special or a projectile is one the event can do."""
    return bool(row['item'] or row['states'] and row['states'][0] >= FIRST_SPECIAL) and not row['move'].startswith(tuple(NEVER))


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
            why = 'TOO_LONG' if row['move'].startswith(TOO_LONG) else next(
                (reason for start, reason in NEVER.items() if row['move'].startswith(start)), 'NOT_YET')
            what, at, late, whole = kind_of(row), 'CC_' + why, 0, wholes.get(index)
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
                at = 'CC_PART'
            elif index in cells and what != CODED:
                mine, start = {GROUND: (distances, 0), AERIAL: (aerials, grounded)}.get(what, (specials, grounded + flying))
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
            elif index in cells and what in (SPECIAL, PROJECTILE) and index not in parts:
                shield = how.shield
                list_at = inputs.setdefault(how.inputs, sum(map(len, inputs)))
                if how.turns and how.turns not in turns:
                    turns[how.turns] = len(turns) + 1, how.turns[0], len(how.turns[1]), len(after)
                    after += how.turns[1]
                if how.top:
                    falls.setdefault(how.falls, len(falls) + 1)
                when = [c.when for c in cells[index] if c.why == READY] if not whole else [one.when for one in whole[2] if one]
                presses.append('    {%d, %d, %d, %d, %d, %d, %d, %d},' % (
                    list_at, len(how.inputs), math.floor(round(how.back, 1)), math.ceil(round(how.far, 1)), math.ceil(how.top),
                    falls[how.falls] if how.top else 0, turns[how.turns][0] if how.turns else 0,
                    max(when, default=0)))
            hits.append('    {"%s", %s, %d, %d, %d, %d, %d, %d, %d, %s, %d, %d},' % (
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
 * B with the stick a way (eased there first for the second side-B), the stick a
 * way without a button, or nothing.
 * The last three aren't held: a punch or a shot is charged before the B, up to
 * `at` or all the way for 0, a random number comes out as `at`, Judge's,
 * Luigi's misfire, Peach's turnip or Mr. Game & Watch's sausage (RNGControl),
 * and a move that waits to be hit, like a Counter, is. */
enum CCPress {
    CC_JUMP, CC_NEUTRAL, CC_SIDE, CC_UP, CC_DOWN, CC_EASED,
    CC_AHEAD, CC_BACK, CC_ABOVE, CC_BELOW, CC_WAIT,
    CC_CHARGED, CC_ROLL, CC_STRUCK
};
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
    u8 hits; /* The frame it hits you on, at the latest: an item's can be long
                after the CPU has a shield up. */
} CCSpecial;

/* Where the CPU stands: center to center, in quarters of a unit, less than 0
 * for a hit behind it. Or why there's nowhere. */
#define CC_SPACING_UNIT .25f
#define CC_NO_REACH 1000 /* It can't reach that character's crouch. */
#define CC_BEHIND 1001   /* Another of the move's hitboxes always touches first. */
#define CC_AGAIN 1002    /* The move hits again after it. */

/* CCHit.spacing without a row: why it can't be practiced, or CC_PART. */
#define CC_NOT_YET -1
#define CC_TOO_LONG -2 /* It always lands before this comes out. */
#define CC_PART -3     /* It's part of a whole move before it, so it's never shown. */
#define CC_NANA -4     /* The CPU's Nana sits out. */
#define CC_CLEARED -5  /* The game clears its hitbox before it can hit. */
#define CC_FOLLOWS -6  /* It only comes out once the hit before it has hit. */
#define CC_FRONT -7    /* Another of the move's hitboxes is always ahead of it. */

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
static const u16 cc_turn_shields[%d] = {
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
