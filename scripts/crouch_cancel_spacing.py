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

Usage: python -I scripts/crouch_cancel_spacing.py [path/to/melee.iso] [--write]
       It prints every hit's distances, or with --write, makes src/crouch_cancel_hits.h. About a minute.
"""
from collections import Counter, namedtuple
import json
import math
from multiprocessing import Pool
from pathlib import Path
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
SLIDE_FRAMES = 60

READY, NO_REACH, BEHIND_ANOTHER, HITS_AGAIN = range(4)

Box = namedtuple('Box', 'id group bone radius offset hit element ground')
Out = namedtuple('Out', 'id box start end fresh')  # A hitbox out on a frame: its segment, and whether it's new.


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


def frames_out(ft, action):
    """[(frame, [Out])]: every frame of an attack with a hitbox out. Its timing is crouch_cancel.boxes()'s."""
    move, script = ft.names[action], f.u32(ft.body, f.u32(ft.body, ft.ftdata + 0x0C) + action * 0x18 + 0x0C)
    body, p, length = ft.body, script, ft.frames(move)
    frame, early, loops, calls, events = 0, 1, [], [], {}
    for _ in range(6000):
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
            events.setdefault(max(1, frame), []).append((op, [f.u32(body, p + 4 * i) for i in range(5)]))
        p += 4 * (rw.WORDS[op - 10] if op >= 10 else 1)
    live, last, out = {}, {}, []
    for frame in range(1, length + 1):
        fresh = set()
        for op, w in events.get(frame, ()):
            if op == 11:
                which, group = w[0] >> 23 & 7, w[0] >> 20 & 7
                if which not in live or live[which].group != group:
                    fresh.add(which)
                only = w[0] >> 19 & 1 or w[3] >> 3 & 1
                hit = (w[0] & 0x3FF, w[3] >> 23, w[3] >> 14 & 511, w[4] >> 23, w[3] >> 5 & 511)
                live[which] = Box(which, group, w[0] >> 11 & 0xFF, (w[1] >> 16) * SCRIPT_UNITS,
                                  tuple(s16(v) * SCRIPT_UNITS for v in (w[1] & 0xFFFF, w[2] >> 16, w[2] & 0xFFFF)),
                                  hit, w[4] >> 18 & 31, bool(w[4] >> 1 & 1) and not only)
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
        world, dx, now, here = ft.world(move, frame), ft.travel(move, frame), {}, []
        for which, box in sorted(live.items()):
            m = np.array(world[ft.part_joint[box.bone]])[:3]
            now[which] = m[:, :3] @ box.offset + m[:, 3] + (0, 0, dx)
            start = now[which] if which in fresh or which not in last else last[which]
            here.append(Out(which, box, start, now[which], which in fresh))
        last = now
        out.append((frame, here))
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


def gaps(out, crouch):
    """How far a hitbox is from touching the crouch (below 0 touches) at each FINE distance: poses x distances."""
    starts, ends, radii = crouch
    p0, p1 = turned(np.asarray(out.start), 1), turned(np.asarray(out.end), 1)
    # Past this no part of the crouch is near it.
    around = np.abs(np.concatenate((starts, ends))[..., 2]).max() + radii.max() + out.box.radius + 2
    near = (COARSE >= min(p0[0], p1[0]) - around - 1) & (COARSE <= max(p0[0], p1[0]) + around + 1)
    gap = np.full((len(starts), len(COARSE)), FAR)
    for facing, side in (-1, COARSE >= 0), (1, COARSE < 0):  # In front, facing back at it, and behind.
        at = near & side
        if at.any():
            shift = np.zeros((at.sum(), 1, 1, 3))
            shift[..., 0] = COARSE[at][:, None, None]
            here = segment_gap(p0, p1, turned(starts, facing)[None] + shift, turned(ends, facing)[None] + shift)
            gap[:, at] = np.minimum(FAR, (here - radii[None] - out.box.radius).min(-1)).T
    return np.array([np.interp(FINE, COARSE, g) for g in gap])


def in_row(row, frame, box):
    return (box.id in row['boxes'] and any(a <= frame <= b for a, b in row['frames']) and box.hit[0] == row['damage'])


def spacing(attack, touches, row, push, slide):
    """(reason, distance) for one hit on one opponent. touches[frame index][box index] is gaps(). `slide` is how far the
    hit has moved the opponent by so many frames after it."""
    shape = touches[0][0].shape
    done, lost, when = np.zeros(shape, bool), np.zeros(shape, bool), np.zeros(shape, int)
    room = np.full(shape, FAR)  # How far past the edge the hit, or the nearest wrong one before it, is.
    touch = np.zeros(shape, bool)
    for (frame, outs), here in zip(attack, touches):
        for out, gap in zip(outs, here):
            if not out.box.ground:
                continue
            open_ = ~done & ~lost
            if in_row(row, frame, out.box):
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
        return (BEHIND_ANOTHER if touch.all(0).any() else NO_REACH), 0.
    fine = good & ~hits_again(attack, touches, row, done, when, slide).any(0)
    if not fine.any():
        return HITS_AGAIN, 0.
    # Past where they'd push each other if anywhere does, then the roomiest spot, then in front.
    apart = fine & (np.abs(FINE) >= push + .2)
    pool = apart if apart.any() else fine
    score = np.where(pool, np.minimum(np.minimum(edge(pool), room.min(0)), 3) + (FINE > 0) * .01 - np.abs(FINE) * 1e-4, -1)
    return READY, float(FINE[int(score.argmax())])


def edge(ok):
    """How far each distance is inside its run of ones that work."""
    left, right = np.zeros(len(ok)), np.zeros(len(ok))
    for i in range(1, len(ok)):
        left[i] = left[i - 1] + STEP if ok[i] else 0
    for i in range(len(ok) - 2, -1, -1):
        right[i] = right[i + 1] + STEP if ok[i] else 0
    return np.minimum(left, right)


def hits_again(attack, touches, row, done, when, slide):
    """Where a later part of the move hits the opponent a second time, as they slide away from the first."""
    again = np.zeros(done.shape, bool)
    for first in np.unique(when[done]):
        here = done & (when == first)
        seen, before = {}, None  # Each box's group, and whether it counts as having hit.
        for (frame, outs), gap in zip(attack, touches):
            if frame < first:
                continue
            if frame == first:
                hit_groups = {o.box.group for o in outs if in_row(row, frame, o.box)}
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
        touches = [[gaps(o, crouch) for o in outs] for _, outs in attack]
        for index, row in rows:
            out[index].append(spacing(attack, touches, row, ft.push + push, slide_model(row, defender, friction, i)))
    return list(out.items())


def solve_all(iso_path, workers=12):
    """{hit index in the table: [(reason, distance) in the table's defender order]} for step 1's hits."""
    data = json.loads(TABLE.read_text(encoding='utf-8'))
    jobs = {}
    for index, row in enumerate(data['hits']):
        if is_ground(row):
            jobs.setdefault((row['kind'], row['actions'][0]), []).append((index, row))
    with Pool(workers) as pool:
        crouches = pool.map(opponent, [(iso_path, d['kind']) for d in data['defenders']], chunksize=1)
        found = pool.map(solve, [(iso_path, *key, rows, data['defenders'], crouches) for key, rows in jobs.items()],
                         chunksize=1)
    return data, {index: cells for part in found for index, cells in part}


# What each hit is in the event, CCReady in src/crouch_cancel_hits.h: the kinds it does so far, and the ones to come.
GROUND, AERIAL, SPECIAL, PROJECTILE, CODED = range(5)
AERIALS = ('Neutral air', 'Forward air', 'Back air', 'Up air', 'Down air')
NESS, FIRST_SPECIAL = 8, 341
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
GAW, GAW_NO_SHIELD = 24, {341, 345}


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


def header(data, cells, iso_path):
    """src/crouch_cancel_hits.h: every hit by its character, in the table's order, and step 1's distances."""
    column = {d['kind']: i for i, d in enumerate(data['defenders'])}
    iso = open(iso_path, 'rb')
    word = rw.read_dol(iso)
    by_kind = {}
    for index, row in enumerate(data['hits']):
        by_kind.setdefault(row['kind'], []).append((index, row))
    first, hits, distances = [], [], []
    for kind in range(len(jt.CAST)):
        first.append(len(hits))
        rows = by_kind.get(kind, [])
        fighter = rw.Fighter(iso, word, kind) if rows else None
        for name, (index, row) in zip(names([row for _, row in rows]), rows):
            what, at = kind_of(row), -1
            if what == GROUND:
                at = len(distances)
                line = []
                for defender in range(len(jt.CAST)):
                    why, distance = cells[index][column.get(defender, column[10])]
                    if row['move'] == 'Rapid jab' and why == READY:
                        why = HITS_AGAIN  # It keeps going.
                    line.append(str(round(distance * 4)) if why == READY else WHY[why])
                distances.append('    {' + ', '.join(line) + '},')
            special = [s for s in row['states'] if s >= FIRST_SPECIAL]
            state = special[0] if special else row['states'][0] if row['states'] else 0
            shield = first_shield(fighter, row['actions'][0], state) if what == GROUND else 0
            assert shield < 256
            hits.append('    {"%s", %d, %d, %d, %d, %d, %d, %d, %d, %s},' % (
                name, at, state, shield, row['angle'], row['growth'], row['base'], row['set'], row['damage'],
                ('CC_GROUND', 'CC_AERIAL', 'CC_SPECIAL', 'CC_PROJECTILE', 'CC_CODED')[what]))
    first.append(len(hits))
    most = max(b - a for a, b in zip(first, first[1:]))
    return '''#ifndef TM_CROUCH_CANCEL_HITS_H
#define TM_CROUCH_CANCEL_HITS_H
/* Generated by scripts/crouch_cancel_spacing.py --write. Don't edit it by hand.
 *
 * Every hit in the crouch cancel table (notes/frame-curiosities/crouch-cancel),
 * by the character it's from, and how far apart to stand for each one Crouch
 * Cancel Training can do so far. The script says how the distances are worked
 * out. A hit's place among its character's is what's saved, so it can't change:
 * a hit that isn't ready yet is still listed. */

typedef struct CCHit {
    const char *name;
    s16 spacing; /* Its row in cc_spacing, or -1. */
    u16 state;
    u16 shield;  /* Its first frame with a shield up instead, by state.frame. */
    u16 angle, growth, base, set;
    u8 damage;
    u8 kind;
} CCHit;

/* What the event has to do for a hit. Only CC_GROUND is in yet. */
enum CCKind { CC_GROUND, CC_AERIAL, CC_SPECIAL, CC_PROJECTILE, CC_CODED };

/* Where the CPU stands: center to center, in quarters of a unit, less than 0
 * for a hit behind it. Or why there's nowhere. */
#define CC_SPACING_UNIT .25f
#define CC_NO_REACH 1000 /* It can't reach that character's crouch. */
#define CC_BEHIND 1001   /* Another of the move's hitboxes always touches first. */
#define CC_AGAIN 1002    /* The move hits again after it. */

#define CC_HITS %d
#define CC_MOST_HITS %d /* The most any character has. */

/* By FTKIND_*: where each character's hits start. */
static const u16 cc_first[%d] = {
    %s
};

static const CCHit cc_hits[CC_HITS] = {
%s
};

/* By FTKIND_* of the one crouching. Nana's are Popo's. */
static const s16 cc_spacing[%d][%d] = {
%s
};

#endif
''' % (len(hits), most, len(first), ', '.join(map(str, first)), '\n'.join(hits), len(distances), len(jt.CAST),
       '\n'.join(distances))


def main():
    paths = [a for a in sys.argv[1:] if not a.startswith('--')]
    iso_path = paths[0] if paths else str(ROOT / 'melee.iso')
    data, cells = solve_all(iso_path)
    if '--write' in sys.argv:
        HEADER.write_text(header(data, cells, iso_path), encoding='utf-8', newline='\n')
        return
    reasons = ['ready', 'no reach', 'behind another', 'hits again']
    total = [0] * 4
    for index, row in cells.items():
        counts = [sum(c[0] == k for c in row) for k in range(4)]
        total = [a + b for a, b in zip(total, counts)]
        hit = data['hits'][index]
        near = [c[1] for c in row if c[0] == READY]
        print(f"{hit['attacker']:18} {hit['move']:28} {hit['hit']:40} " +
              ' '.join(f'{n}:{c}' for n, c in zip(reasons, counts) if c) +
              (f'  {min(near):.2f}..{max(near):.2f}' if near else ''))
    print(dict(zip(reasons, total)))


if __name__ == '__main__':
    main()
