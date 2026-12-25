"""Make Meteor Cancel Training's hits (src/meteor_hits.h), and check that every one of them connects.

A meteor cancel only works on a hit whose angle is 260 to 280 (ftColl_8007AC68), and only in the air. So these are every
hitbox at those angles that hits someone in the air, by the CPU that has it: HITS is written by hand from a scan of every
character's scripts (`--scan` does it again), and its damage, angle and frames are checked against the ISO.

The event floats you in Fall beside the stage, facing it, with your hip at a fixed spot. Everyone's hip is well inside a
hurtbox, so that's what the CPU aims at:

- A move in the air: the CPU jumps off the stage and glides, so that its feet are `ahead` and `up` from your hip on the
  frame the move is meant to hit. It then stays there while the hitbox is still out.
- A move on the ground: the CPU stands `back` from the ledge, and your hip hangs `ahead` and `up` from where it started.

A hit has to touch every character's hurtboxes, in every pose of Fall, by at least MARGIN. The hitbox is the segment from
where it was last frame, and its sideways offset counts, like the game's own check (lbColl_80006E58). The event keeps the
rest of the move's hitboxes off, and these ones off outside their own frames.

Usage: python -I scripts/meteor_hits.py [path/to/melee.iso] [--write | --scan]
"""
from collections import namedtuple
from concurrent.futures import ProcessPoolExecutor
import json
import os
from pathlib import Path
import re
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'tests'), str(ROOT / 'build/test-deps')]
import crouch_cancel as cc  # noqa: E402
import crouch_cancel_spacing as spacing  # noqa: E402
import fighter_move_data as f  # noqa: E402
import jump_tops  # noqa: E402
import recovery_windows as rw  # noqa: E402

HEADER = ROOT / 'src/meteor_hits.h'
METEOR = range(260, 281)
MARGIN = 1.5
POSES = 4
HIP = 4  # FtPart_HipN.
OUT, UP = 26., 5.       # Where your hip is for a move in the air: from the ledge, and over the stage's edge.
START_IN, RISE = 10., 12.  # Where the CPU jumps from, in from the ledge, and how far over a straight line it glides.
CLEARANCE = 8.          # Your hip's least distance from the ledge, so no one's collision box is in the wall.
LOCKOUT, WINDOW = 8, 15  # The frames before you can cancel, and how many you get at a hit's starting percent, at least.
HITSTUN = .4            # Frames of it for each unit of knockback (PlCo 0x154).
LEAST_PERCENT, STEP = 50, 10
SEARCH = 11  # The element of a hitbox that only looks for someone.
KINDS = [k for k in range(27) if k != 11]  # All but Nana.
NAMES = {0: 'Mario', 2: 'Captain Falcon', 3: 'Donkey Kong', 4: 'Kirby', 6: 'Link', 8: 'Ness', 9: 'Peach', 10: 'Ice Climbers',
         13: 'Samus', 14: 'Yoshi', 16: 'Mewtwo', 17: 'Luigi', 18: 'Marth', 19: 'Zelda', 20: 'Young Link', 22: 'Falco',
         24: 'Mr. Game & Watch', 25: 'Ganondorf', 26: 'Roy'}

# how: AIR is an aerial, AIR_SIDE a side-B in the air, SEARCH_SIDE one that looks for you first, DASH Falco's, which hits
# with an item as he goes by, GROUND an attack from standing, TAUNT a taunt, and PRESSES B with a stick on frames 0, 7
# and 23 (S ahead, U up, D down, N neither), as fast as Marth's and Roy's side-Bs can be done.
# reach is the frame of the move that's meant to hit: for a side-B that looks for you, the one it starts looking on.
Hit = namedtuple('Hit', 'kind name how state action boxes first last reach ahead up back presses', defaults=(0, ''))
FAIR, DAIR, DTILT = 66, 69, 57
ACTIONS = {FAIR: 'AttackAirF', DAIR: 'AttackAirLw', DTILT: 'AttackLw3'}


def air(kind, name, state, boxes, first, last, reach, ahead, up):
    return Hit(kind, name, 'AIR', state, ACTIONS[state], boxes, first, last, reach, ahead, up)


def ground(kind, name, boxes, first, last, ahead, up):
    return Hit(kind, name, 'GROUND', DTILT, ACTIONS[DTILT], boxes, first, last, first, ahead, up, .5)


HITS = [
    air(0, 'Forward Air', FAIR, 0b11, 18, 22, 20, 6., 6.2),
    air(2, 'Down Air', DAIR, 0b11, 16, 20, 17, -1.2, -2.3),
    Hit(2, 'Raptor Boost', 'SEARCH_SIDE', 352, 'SpecialAirS', 0b1, 3, 7, 18, 8., 2.),
    air(3, 'Forward Air', FAIR, 0b1111, 27, 29, 28, 6.5, 6.5),
    air(3, 'Down Air (Strong)', DAIR, 0b1, 18, 23, 19, -1.9, -3.3),
    air(3, 'Down Air (Weak)', DAIR, 0b110, 18, 23, 19, 1.5, 6.),
    Hit(3, 'Headbutt', 'AIR_SIDE', 380, 'SpecialAirS', 0b11, 20, 21, 20, 11.1, 6.1),
    air(4, 'Down Air (Last Hit)', DAIR, 0b11, 33, 34, 33, 2.4, -1.8),
    Hit(4, 'Final Cutter', 'PRESSES', 390, 'SpecialAirHi2', 0b1, 24, 33, 30, 12., 6., .5, 'U'),
    ground(6, 'Down Tilt', 0b1110, 14, 16, 18., 1.),
    air(8, 'Down Air', DAIR, 0b1, 20, 28, 22, -.7, -.8),
    ground(9, 'Down Tilt', 0b1100, 12, 13, 10., 1.),
    air(10, 'Forward Air', FAIR, 0b1, 19, 22, 20, 6.9, 3.),
    air(13, 'Down Air', DAIR, 0b11, 18, 22, 20, .9, -1.9),
    air(14, 'Forward Air', FAIR, 0b1, 19, 21, 20, 8.3, 3.),
    air(14, 'Down Air (Last Hit)', DAIR, 0b11, 44, 44, 44, 1.8, 2.2),  # Frame 46's are cleared as they're made.
    air(16, 'Down Air (Strong)', DAIR, 0b100, 18, 21, 20, 1.8, -6.5),
    air(16, 'Down Air (Middle)', DAIR, 0b10, 18, 21, 20, .3, 1.3),
    air(16, 'Down Air (Weak)', DAIR, 0b1, 18, 21, 20, -.6, 3.3),
    air(17, 'Down Air', DAIR, 0b100, 10, 14, 11, 2.9, 5.2),
    Hit(17, 'Taunt', 'TAUNT', 264, 'Appeal', 0b1, 45, 45, 45, 8.3, 2., .3),
    Hit(18, 'Side-B 3 Down', 'PRESSES', 354, 'SpecialS3Lw', 0b1111, 14, 17, 14, 24., 8., 14.2, 'SUD'),
    ground(19, 'Down Tilt', 0b1100, 5, 7, 10., 1.),
    air(19, 'Down Air (Strong)', DAIR, 0b1, 14, 17, 15, .8, .4),
    air(19, 'Down Air (Weak)', DAIR, 0b10, 14, 17, 15, .2, -4.8),
    ground(20, 'Down Tilt (Strong)', 0b11, 14, 16, 10., 2.),
    ground(20, 'Down Tilt (Middle)', 0b100, 14, 16, 13., 1.),
    air(20, 'Down Air (Early)', DAIR, 0b100, 13, 15, 14, 1.9, 9.4),
    air(20, 'Down Air (Late)', DAIR, 0b100, 17, 40, 20, 1.9, 9.4),
    Hit(22, 'Falco Phantasm', 'DASH', 0, '', 0, 0, 0, 18, 12., -5.),
    air(24, 'Down Air (Strong)', DAIR, 0b1, 12, 12, 12, .8, 0.),
    air(25, 'Down Air', DAIR, 0b111, 16, 20, 17, -1., 1.5),
    air(26, 'Down Air (Strong)', DAIR, 0b1100, 7, 10, 8, 1.3, 6.7),
    Hit(26, 'Side-B 3 Up (Strong)', 'PRESSES', 352, 'SpecialS3Hi', 0b111, 12, 13, 12, 21.5, 13., 13., 'SNU'),
    Hit(26, 'Side-B 3 Up (Weak)', 'PRESSES', 352, 'SpecialS3Hi', 0b1000, 12, 13, 12, 22., 21., 13., 'SNU'),
]
PHANTASM = (7, 270, 70, 70, 0)  # Its item's hitbox, which scripts/item_flight.py finds and check() makes sure of.
PRESS_AT = 0, 7, 23
STICKS = {'S': 'S', 'U': 'Hi', 'D': 'Lw', 'N': 'N'}


def glide_frames(hit):
    """How long the CPU's in the air before it's meant to hit you: it jumps at least 8 frames before it attacks."""
    return max(26, hit.reach + 8)


class Falls:
    """Everyone's hurtboxes in Fall, from the hip and facing the CPU, as capsules one after another."""

    def __init__(self, iso, co):
        starts, ends, radii, whose, self.poses = [], [], [], [], []
        for kind in KINDS:
            ft = spacing.Fighter(iso, jump_tops.CAST[kind], kind, co)
            frames = ft.frames('Fall')
            for frame in sorted({max(1, frames * i // POSES) for i in range(POSES)}):
                world = ft.world('Fall', frame)
                hip = np.array(world[ft.part_joint[HIP]])[:3, 3]
                for bone, _, _, ax, ay, az, bx, by, bz, radius in ft.hurtboxes:
                    m = np.array(world[ft.part_joint[bone]])[:3]
                    for out, at in (starts, (ax, ay, az)), (ends, (bx, by, bz)):
                        out.append((m[:, :3] @ at + m[:, 3] - hip) * (-1, 1, -1))
                    radii.append(radius * abs(np.linalg.det(m[:, :3])) ** (1 / 3))
                    whose.append(len(self.poses))
                self.poses.append(kind)
        self.starts, self.ends, self.radii = np.array(starts), np.array(ends), np.array(radii)
        self.first = np.flatnonzero(np.r_[1, np.diff(whose)])

    def gaps(self, start, end, radius):
        """How far a hitbox with its path given from the hip is from each pose, under 0 being a hit."""
        gap = spacing.segment_gap(np.array(start)[None], np.array(end)[None], self.starts, self.ends) - self.radii - radius
        return np.minimum.reduceat(gap, self.first)


def glide(hit, frame):
    """Where the CPU's feet are from where they're meant to be, on a frame of its glide."""
    whole = glide_frames(hit)
    left = max(whole - frame, 0) / whole
    x, y = -(OUT + START_IN - hit.ahead), -(UP - hit.up)
    return np.array((0, y * left + 4 * RISE * left * (1 - left), x * left))


def flight(hit):
    """{frame: (0, y, x)}: where a move on the ground takes the CPU, on each frame of the state that hits, and how far."""
    if hit.how != 'PRESSES':
        return {}, 0.
    from special_flight import Flier, Input
    path, far = {}, 0.
    for at in Flier(hit.kind).attempt([Input(n, n, STICKS[stick]) for n, stick in zip(PRESS_AT, hit.presses)]):
        far = max(far, at.x)
        if at.state == hit.state:
            path.setdefault(int(at.frame), np.array((0, at.y, at.x)))
    return path, far


def boxes(ft, action, mask, first, last):
    return {frame: [o for o in outs if mask >> o.box.id & 1] for frame, outs in spacing.frames_out(ft, action, still=True)
            if first <= frame <= last}


def item_paths():
    """Falco Phantasm's, from where he presses B in the air: [(start, end, radius, hit)]."""
    from item_flight import Thrower
    from special_flight import Input
    falco = Thrower(22)
    path = falco.attempt([Input(0, 0, 'jump'), Input(8, 8, 'S')])
    here = np.array((0, path[8].y, path[8].x))
    return [(np.array(shot.before[::-1]) - here, np.array(shot.now[::-1]) - here, shot.radius, shot.hit, shot.air)
            for shots in falco.shots for shot in shots]


def measure(job):
    """(its numbers, the frame it first hits each pose, its least depth, how far it takes the CPU)."""
    index, iso_path = job
    hit = HITS[index]
    iso, co = spacing.open_iso(iso_path)
    falls = Falls(iso, co)
    aim = np.array((0, hit.up, hit.ahead))
    deepest, when = np.full(len(falls.poses), 99.), np.full(len(falls.poses), -1)

    def touch(frame, start, end, radius):
        gap = falls.gaps(start - aim, end - aim, radius)
        np.minimum(deepest, gap, out=deepest)
        when[(when < 0) & (gap < 0)] = frame

    if hit.how == 'DASH':
        numbers = set()
        for frame, (start, end, radius, what, airborne) in enumerate(item_paths()):
            assert airborne
            numbers.add(what)
            touch(frame, start, end, radius)
        return numbers, when, deepest, 0.
    ft = spacing.Fighter(iso, jump_tops.CAST[hit.kind], hit.kind, co)
    action = next(a for a, name in ft.names.items() if name == hit.action)
    path, far = flight(hit)
    out = boxes(ft, action, hit.boxes, hit.first, hit.last)
    numbers, before = set(), {}
    def offset(frame):  # Once it's found you, a side-B that looked for you stays where it is.
        if hit.how in ('AIR', 'AIR_SIDE'):
            return glide(hit, glide_frames(hit) - hit.reach + frame)
        return path.get(frame, np.zeros(3))

    for frame in sorted(out):
        now = {}
        for o in out[frame]:
            assert o.box.air and o.box.element != SEARCH
            numbers.add(o.box.hit)
            now[o.box.id] = o.end + offset(frame)
            # The event has it off until its first frame.
            touch(frame, now[o.box.id] if o.fresh or o.box.id not in before else before[o.box.id], now[o.box.id], o.box.radius)
        before = now
    if hit.how == 'SEARCH_SIDE':  # The hitboxes that look for you have to find you too.
        look = next(a for a, name in ft.names.items() if name == hit.action + 'Start')
        found = np.full(len(falls.poses), 99.)
        for o in dict(spacing.frames_out(ft, look, still=True))[hit.reach]:
            assert o.box.element == SEARCH and o.fresh
            found = np.minimum(found, falls.gaps(o.end - aim, o.end - aim, o.box.radius))
        deepest = np.maximum(deepest, found)
    return numbers, when, deepest, far


def window(common, hit, percent, weight):
    """How many frames you could cancel a hit for: its hitstun after the first LOCKOUT frames."""
    return int(cc.knockback(common, hit, percent, weight) * HITSTUN) - LOCKOUT


def start_percent(common, hit, weights):
    """The first multiple of STEP, from LEAST_PERCENT, where the whole cast has WINDOW frames to cancel it."""
    percent = LEAST_PERCENT
    while percent < 300 and min(window(common, hit, percent, w) for w in weights) < WINDOW:
        percent += STEP
    return percent


def check(iso_path):
    """[(hit, its cc.Hit, its starting percent, its least depth, the frames it first hits on)], every one of them good."""
    assert [h.kind for h in HITS] == sorted(h.kind for h in HITS)
    iso, _ = spacing.open_iso(iso_path)
    common = cc.Common(iso)
    weights = sorted({d.weight for d in defenders()})
    with ProcessPoolExecutor(min(16, os.cpu_count() or 1)) as pool:
        measured = list(pool.map(measure, [(i, iso_path) for i in range(len(HITS))]))
    rows = []
    for hit, (numbers, when, deepest, far) in zip(HITS, measured):
        what = f'{NAMES[hit.kind]} {hit.name}'
        assert len(numbers) == 1, f'{what}: {numbers}'
        numbers = cc.Hit(*numbers.pop())
        assert numbers.angle in METEOR, f'{what}: {numbers}'
        assert hit.how != 'DASH' or numbers == PHANTASM, f'{what}: {numbers}'
        assert deepest.max() <= -MARGIN, f'{what} only has {-deepest.max():.1f} to spare'
        assert hit.back == 0 or hit.ahead - hit.back >= CLEARANCE and hit.back - far >= .3, f'{what}: no room at the ledge'
        rows.append((hit, numbers, start_percent(common, numbers, weights), deepest.max(), sorted(set(when.tolist()))))
    return rows


def defenders():
    table = json.loads(spacing.TABLE.read_text(encoding='utf-8'))
    return [cc.Defender(*(d[k] for k in ('kind', 'name', 'weight', 'gravity'))) for d in table['defenders']]


def header(rows):
    first = [sum(h.kind < k for h in HITS) for k in range(28)]
    most = max(b - a for a, b in zip(first, first[1:]))
    lines = []
    for hit, numbers, percent, _, _ in rows:
        presses = f'"{hit.presses}"' if hit.presses else '0'
        lines.append(f'    /* {NAMES[hit.kind]} */ {{"{hit.name}", {presses}, {hit.ahead:g}f, {hit.up:g}f, {hit.back:g}f, {hit.state}, '
                     f'MC_{hit.how}, {hit.boxes}, {hit.first}, {hit.last}, {hit.reach}, {numbers.damage}, {percent}}},')
    text = '''#ifndef TM_METEOR_HITS_H
#define TM_METEOR_HITS_H
/* Generated by scripts/meteor_hits.py --write. Don't edit it by hand.
 *
 * Every hit that can be meteor canceled (at 260 to 280 degrees, on someone in
 * the air), by the CPU that has it, and how Meteor Cancel Training lands it.
 * The script says how, and checks that each one reaches everyone. A hit's place
 * among its character's is what's saved, so add new ones after the rest. */

enum MCHow {
    MC_AIR,         /* An aerial. */
    MC_AIR_SIDE,    /* A side-B in the air. */
    MC_SEARCH_SIDE, /* One that looks for you before it hits. */
    MC_DASH,        /* Falco's, which goes by you and hits with an item. */
    MC_GROUND,      /* An attack from standing. */
    MC_TAUNT,
    MC_PRESSES,     /* B from standing, with a stick on each of mc_press_at. */
};
#define MC_ON_GROUND(how) ((how) >= MC_GROUND)

typedef struct MeteorHit {
    const char *name;
    const char *presses; /* The stick with each B: S ahead, U up, D down or N. */
    float ahead, up;     /* From the CPU's feet to your hip as it hits, or for a
                            move on the ground, from where they start. */
    float back;          /* How far from the ledge a move on the ground starts. */
    u16 state;           /* The state that hits, or 0 for an item. */
    u8 how;
    u8 boxes;            /* Which of its hitboxes, as bits. */
    u8 first, last;      /* The state.frames they count on. */
    u8 reach;            /* The move's frame the CPU gets to you on. */
    u8 damage;
    u8 percent;          /* Yours to start with: everyone gets %d frames to cancel. */
} MeteorHit;

#define MC_MOST_HITS %d /* Any CPU has. */
static const u8 mc_press_at[] = {%s};
static const MeteorHit mc_hits[] = {
%s
};
/* Where each FTKIND_* starts in mc_hits, and the end. */
static const u8 mc_first[28] = {%s};

#endif
''' % (WINDOW, most, ', '.join(map(str, PRESS_AT)), '\n'.join(lines), ', '.join(map(str, first)))
    # C wants a point in a float.
    return re.sub(r'(?<![\w.])(-?\d+)f\b', r'\1.f', text)


def made(body, p):
    """Every hitbox a script makes, as (its id, damage, angle, whether it hits someone in the air, its frame)."""
    now, loops, calls, out = 0, [], [], []
    for _ in range(6000):
        word = f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0:
            break
        if op in (1, 2):
            now = now + low if op == 1 else max(now, low)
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
        elif op == 11:
            words = [f.u32(body, p + 4 * i) for i in range(5)]
            only = words[0] >> 19 & 1 or words[3] >> 3 & 1  # Someone it's holding, or has thrown.
            out.append((words[0] >> 23 & 7, words[0] & 0x3FF, words[3] >> 23, bool(words[4] & 1) and not only, now))
        p += 4 * (rw.WORDS[op - 10] if op >= 10 else 1)
    return out


def scan(iso_path):
    """[(kind, action or projectile, hitbox, damage, angle, first frame)]: everything at a meteor's angle that hits someone
    in the air. The projectiles are the crouch cancel table's, without the frame."""
    iso, co = spacing.open_iso(iso_path)
    out = []
    for kind in KINDS:
        ft = spacing.Fighter(iso, jump_tops.CAST[kind], kind, co)
        table = f.u32(ft.body, ft.ftdata + 0x0C)
        for action, name in sorted(ft.names.items()):
            script = f.u32(ft.body, table + 0x18 * action + 0x0C) if name and name.isalnum() else 0  # There aren't any names past the table's end.
            boxes = made(ft.body, script) if script else []
            out += [(kind, name, which, damage, angle, now) for which, damage, angle, airborne, now in boxes if airborne and angle in METEOR]
    rows = json.loads(spacing.TABLE.read_text(encoding='utf-8'))['hits']
    return out + [(r['kind'], r['move'], None, r['damage'], r['angle'], 0) for r in rows if r['item'] and r['angle'] in METEOR]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    iso_path = args[0] if args else str(ROOT / 'melee.iso')
    if '--scan' in sys.argv:
        for kind, name, which, damage, angle, now in scan(iso_path):
            print(f'{jump_tops.CAST[kind]} {name}' + (f' hitbox {which}' if which is not None else '') + f': {damage}% at {angle}, from frame {now}')
        return
    rows = check(iso_path)
    for hit, numbers, percent, depth, when in rows:
        print(f'{NAMES[hit.kind]:16} {hit.name:34} {numbers.damage:2}% at {numbers.angle}, starts at {percent}%, '
              f'{-depth:.1f} to spare, hits on frame {when[0]}' + (f' to {when[-1]}' if when[-1] > when[0] else ''))
    if '--write' in sys.argv:
        HEADER.write_text(header(rows), encoding='utf-8', newline='\n')
        print('wrote', HEADER)


if __name__ == '__main__':
    main()
