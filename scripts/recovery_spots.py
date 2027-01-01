"""Work out every character's recovery sweetspots: where to start each move from to grab the ledge.

Each mark is relative to the ledge, out from the stage and up, for a move done from a
standstill at normal size, so it never moves. It's for your feet (the fighter's
position) but for the double jump, whose line is where its rings show. Specials are
flown with the game's own code (move_sim.py), double jumps come from dj_sweetspot.py
and air dodges from airdodge_ledge_lines.py.

- The ledge-grab box (mpColl_80044164) is only checked on a frame that moves down,
  over that frame's whole drop, and holds the ledge from right under it out to the
  ECB's front plus its width. So the lowest a move can start and still grab is the one
  whose box's top is at the ledge as its first drop that checks begins.
- An up-B that goes one way (UP_B) has a dot at its fastest grab: where to start for
  the top of the rise to have the ledge in the middle of the box. The line from it goes
  on through the later grabs, on the way back down.
- Side-Bs and down-Bs (bars) are at their lowest height, from where they end right at
  the ledge out to where the box just reaches it. Only Fox's and Falco's side-Bs look
  for the ledge themselves. The rest grab from the fall right after, like an air dodge.
- The stick's held toward the stage, but for an up-B's own mark, which is with it up.
  Their dim marks are the ones with it toward the stage, for the up-Bs that turn.
- Fox's and Falco's up-B has a spot for the farthest out it still makes it from (farthest), and how far it
  drops them as it charges (sink), which kills them that far over the bottom blast zone.
- On Yoshi's Story the spot straight below the ledge is under the blast zone for Fox, so he gets the angle into the
  wall that rides it up to the ledge from just over the kill line (wallride, flown with the stage's collision).
- Pikachu's and Pichu's up-B has a second line (two_zips), for how far both zips go: the farthest
  they can start, each way from the X, and still sweetspot the ledge with the second one.

Run: python scripts/recovery_spots.py [melee.iso]           print every mark
     python scripts/recovery_spots.py --write               update src/recovery_spots.h's table and src/upb_guides.h's
                                                        two-zip lines
"""
from concurrent.futures import ProcessPoolExecutor
import math
from pathlib import Path
import random
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import airdodge_ledge_lines as air  # noqa: E402
import dj_sweetspot as dj  # noqa: E402
import fighter_ecb_pose  # noqa: E402
import fighter_move_data as f  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_windows as r  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'src/recovery_spots.h'
BEGIN, END = "// The rows are scripts/recovery_spots.py --write's.", '// End of the table.'
GUIDES = ROOT / 'src/upb_guides.h'
ZIPS_BEGIN, ZIPS_END = "// The lines are scripts/recovery_spots.py --write's.", '// End of the lines.'
MOVES = ['UP_B', 'SIDE_B', 'DOUBLE_JUMP', 'AIR_DODGE', 'GRAPPLE', 'DOWN_B']  # The header's enum, less its RING.
# How far the ECB reaches toward the ledge standing (upb_guides.h's UpB_StandingFront): at least 2.
FRONT = {'Fx': 2.00, 'Fc': 2.30, 'Ms': 2.00, 'Sk': 3.07, 'Ca': 4.07, 'Pe': 2.00, 'Pk': 2.00, 'Ss': 2.03,
         'Lg': 2.36, 'Mr': 2.15, 'Dr': 2.14, 'Gn': 5.67, 'Mt': 3.14, 'Zd': 2.00, 'Fe': 2.21, 'Pc': 2.00,
         'Kb': 2.00, 'Gw': 2.18}
PATHS = ('Dk', 'Kp', 'Lk', 'Cl', 'Pp')  # The up-Bs whose marks are in the table, not upb_guides.h.
RINGS = ('Fx', 'Fc', 'Sk', 'Zd', 'Mt', 'Pk', 'Pc', 'Ns')  # Their up-Bs are rings: upb_guides.h draws them.
# Quick Attack, for two_zips: its states, the frames after each zip that coast at a tenth of its speed or so,
# and how far the ECB reaches toward the ledge in a zip (posed by fighter_ecb_pose.py, at least 2). After one
# it's the attribute at 0xE8.
ZIP, ZIP_END, ZIP_COAST = 357, 358, 8
ZIP_FRONT = {'Pk': 2.5, 'Pc': 2.0}
CHARGE, FOX_FALL = 42, 358  # The frames Fox's and Falco's up-B charges for, and the state after its travel.
STICK_UNITS = 80  # What the stick reads in, as far as it goes.
ARROW = 30  # How long the line from the farthest up-B is.
# The wallride's: how far over the kill line its dot is, and out from the ledge, and how long its line is. It works
# from any distance out, so the dot is where the arrow's tip just reaches the wall, which keeps it all off the stage.
WALL_OVER, WALL_OUT, WALL_ARROW = 2, 10, 20
WALL_STAGE = "Yoshi's Story"
STICK_GAP = 17  # The least whole degrees off straight the stick can aim (16.8: upb_guides.h's GetStick).
ZIP_STEP = 4    # Degrees between the line's points, upb_guides.h's ARC_STEP.
UP = lambda n: (0, 1)  # noqa: E731
TOWARD = lambda n: (1, 0)  # noqa: E731
PRESSES = 6  # Frames between a mashed move's B presses: 10 a second, as Edgeguard's CPU mashes.
MASH = lambda n: sim.B if n % PRESSES < 2 else 0  # noqa: E731


# The grapples, from ftCo_AirCatch_Anim: the place of each character's chain attributes in its articles, the
# special attribute holding the frame the head's launched on, the chain's own for its speed and for how much
# more of both the air version has, and how wide the head's ECB is. The chain isn't scaled by the model.
GRAPPLE = {'Ss': (3, 0xC0, 0x18, 0x60, 1.5), 'Lk': (2, 0xA8, 0x18, 0x50, 1.0), 'Cl': (2, 0xA8, 0x18, 0x50, 1.0)}
GRAPPLE_STATE = {'Ss': 357, 'Lk': 360, 'Cl': 360}
# The hand it leaves from and stays on, posed from the ISO: Samus's ThrowN, and the Links' RThumbNb and 6 along it.
GRAPPLE_HANDS = {'Ss': (56, 0.), 'Lk': (64, 6.), 'Cl': (68, 6.)}
# It only latches onto a wall, so the head has to hit at least this far under the ledge. The reel ends in a grab
# when the ledge is in the box then, which is 5 taller and 5 higher for it (ftCo_800C3A14), and a hop up the wall
# when it's not, which gets them back too.
GRAPPLE_EXTRA, GRAPPLE_UNDER = 5.0, 1.0
# How far in the side of a legal stage goes, that far under the ledge, at the most. The first two are Battlefield's,
# which is a ceiling from 6 under, so the rest is the other five's: Pokemon Stadium's.
GRAPPLE_WALLS = (1.2, 0.7), (5.5, 3.42), (15.0, 14.5)
GRAPPLE_THROWS = 200  # Samus's chain shakes at random, so hers is the least of this many.


class Box:
    """A character's ledge-grab box: how far out it reaches, and its top and middle over the feet."""

    def __init__(self, fighter):
        ft = next(off for name, off in f.archive(fighter.ft.archive)[1].items() if name.startswith('ftData'))
        width, y, height = struct.unpack_from('>3f', fighter.ft.body, f.u32(fighter.ft.body, ft + 0x44) + 0x10)
        self.width, self.y, self.height, self.top = width, y, height, y + height / 2
        self.reach = width + FRONT.get(fighter.prefix, 2.0)


def falls(path, first=0):
    """The first frame from `first` on that moves down."""
    return next(n for n in range(max(first, 1), len(path)) if path[n][1] < path[n - 1][1])


def bar(box, x, before):
    """From where the fighter's right at the ledge to where the box just reaches it, at the lowest height:
    x is how far it's gone by the grab, before its height going into that frame."""
    y = -(before + box.top)
    return x, y, x + box.reach, y


def after(box, path):
    """A bar for a move that can't grab itself: the fall right after it ends does, carrying on as fast."""
    (x0, _, _), (x1, y1, _) = path[-2:]
    return bar(box, x1 + max(x1 - x0, 0), y1)


def path_marks(box, path, dim=0, points=1, last=None):
    """An up-B's dot and line, for a path whose top is its fastest grab: start = the middle of the box less
    the path. points is how many stretches the line has, last where it stops."""
    top = max(range(len(path)), key=lambda n: path[n][1])
    last = len(path) - 1 if last is None else last
    at = [round(top + (last - top) * i / points) for i in range(points + 1)]
    spots = [(box.reach / 2 + path[n][0], -box.y - path[n][1]) for n in at]
    return [('UP_B', dim, *a, *b) for a, b in zip(spots, spots[1:])]


def up_b_paths(fighter):
    """The up and toward-the-stage flights of an up-B whose guide in upb_guides.h is a path (toward None when the
    stick can't turn it), each to its last useful frame."""
    p = fighter.prefix
    path = fighter.fly('Hi', 250, lambda n: (0, 0) if p in ('Ca', 'Gn', 'Pe', 'Pp', 'Ss') else UP(n))
    if p == 'Kb':  # The drop goes on until it lands: back to where it started.
        top = max(range(len(path)), key=lambda n: path[n][1])
        return path[:next(n for n in range(top, len(path)) if path[n][1] <= 0) + 1], None
    count = len([n for n in range(len(path)) if path[n][2] == path[0][2] or p != 'Pe'])  # Peach's jump, not her float.
    turns = p in ('Mr', 'Dr', 'Ms', 'Fe', 'Pe', 'Gw')  # Holding toward the stage turns these.
    return path[:count], fighter.fly('Hi', count, TOWARD) if turns else None


def up_b(fighter, box):
    p = fighter.prefix
    if p in ('Fx', 'Fc'):
        out, (across, up) = farthest(fighter, box)
        out, size = math.floor(out * 10) / 10, ARROW / math.hypot(across, up)
        return [('FARTHEST', 0, out, 0, out - across * size, up * size)]
    if p in RINGS or p in ('Ys', 'Pr'):  # Rings, or no recovery up-B.
        return []
    if p in PATHS[:4]:  # Barely rising, going sideways: held toward the stage all the way.
        return path_marks(box, fighter.fly('Hi', 250, TOWARD), points=4)
    path = fighter.fly('Hi', 250, lambda n: (0, 0) if p in ('Ca', 'Gn', 'Pe', 'Pp', 'Ss') else UP(n))
    if p == 'Kb':  # The drop goes on until it lands: back to where it started.
        top = max(range(len(path)), key=lambda n: path[n][1])
        return path_marks(box, path, last=next(n for n in range(top, len(path)) if path[n][1] <= 0))
    first = [n for n in range(len(path)) if path[n][2] == path[0][2] or p != 'Pe']  # Peach's jump, not her float.
    marks = path_marks(box, path[:len(first)])
    if p in ('Mr', 'Dr', 'Ms', 'Fe', 'Pe', 'Gw'):  # Holding toward the stage turns these.
        marks = path_marks(box, fighter.fly('Hi', len(first), TOWARD), dim=1) + marks
    return marks


def farthest(fighter, box):
    """The farthest out from the ledge, with your feet level with it, that Fox's or Falco's up-B still makes it, as
    (how far, the stick to aim it with in 80ths). Aimed straight at the ledge it only goes as far as the ring. Aimed
    level or a little up it goes over the ledge's height and falls into the box, still going forward, and he drifts
    in as he falls, helpless or not. The travel only looks for the ledge aimed down, and what's after it anywhere."""
    c, best = air.attributes(fighter.ft.archive), (0, None)
    for up in (0, *range(23, 40)):  # An axis under 23 reads as 0 (upb_guides.h's GetStick).
        across = int(math.sqrt(STICK_UNITS ** 2 - up ** 2))
        path = fighter.fly('Hi', 150, lambda n: (across / STICK_UNITS, up / STICK_UNITS) if n <= CHARGE else (1, 0))
        travel = [state for *_, state in path].index(FOX_FALL)
        (x0, y0, _), (x, y, _) = path[-2:]
        vx, vy = x - x0, y - y0
        for _ in range(60):  # Helpless: ftCo_FallSpecial_Phys, which drifts and falls as any fall does.
            vy = air.fall(vy, c['gravity'], c['terminal'])
            vx = air.drift(vx, c['drift_mult'] + c['drift_base'], c['drift_max'], c['friction'], c['limit'])
            x, y = x + vx, y + vy
            path.append((x, y, 0))
        for n in range(travel, len(path)):
            before, now = path[n - 1][1], path[n][1]
            if now < before and now + box.top - box.height <= 0 <= before + box.top:
                best = max(best, (path[n][0] + box.reach, (across, up)))
    return best


def wall_start():
    """How high over the ledge the wallride starts from: WALL_OVER over the kill line, src/recovery_spots.h's."""
    import wallride  # It imports this, through tests/recovery_sim.py.
    _, _, (_, ledge), blast = wallride.STAGES[WALL_STAGE]
    margin = float(re.search(r'#define KILL_MARGIN ([\d.]+)f', HEADER.read_text(encoding='utf-8')).group(1))
    with open(ROOT / 'melee.iso', 'rb') as iso:
        return blast - ledge + sink(sim.Sim(iso, 'Fx')) + margin + WALL_OVER


def wall_grabs(up, heights, out=WALL_OUT, name='Fox'):
    """Which of those heights an up-B on Yoshi's Story grabs the ledge from, aimed with the stick `up` 80ths up and the
    rest toward the wall, all of it flown with the game's own code and the stage's collision (scripts/wallride.py)."""
    import wallride
    rider, found = wallride.Rider(name, WALL_STAGE), []
    for h in heights:
        rider.place(WALL_STAGE).up_b(out, h, math.degrees(math.acos(math.sqrt(1 - (up / STICK_UNITS) ** 2))))
        rider.stick = -127, 0  # Helpless, held in.
        for _ in range(120):
            if rider.result:
                break
            rider.step(0)
        if rider.result == 'ledge':
            found.append(h)
    return found


def wallride_mark():
    """Fox's up-B into Yoshi's Story's wall from just over the kill line: the angle whose heights that grab are the
    most evenly around it, so pressing early or late both have as much room as they can."""
    start = wall_start()
    heights, aims = [start + n / 2 for n in range(-10, 11)], range(66, 75)
    with ProcessPoolExecutor(max_workers=len(aims)) as pool:
        grabs = list(pool.map(wall_grabs, aims, [heights] * len(aims)))
    _, up = min((abs((min(at) + max(at)) / 2 - start), up) for up, at in zip(aims, grabs) if at)
    across = math.sqrt(STICK_UNITS ** 2 - up ** 2)
    size = WALL_ARROW / STICK_UNITS
    return 'WALLRIDE', 0, WALL_OUT, start, WALL_OUT - across * size, start + up * size


def sink(fighter):
    """How far Fox or Falco drops while his up-B charges: always the same, since it stops his fall as it starts."""
    return -min(y for _, y, _ in fighter.fly('Hi', CHARGE))


def side_b(fighter, box):
    p = fighter.prefix
    if p in ('Fx', 'Fc'):
        # The dash is 3 frames after the first, and B ends it early: its lengths, longest first. Only its
        # ending falls, and that looks for the ledge.
        marks = []
        path = fighter.fly('S', 250, TOWARD)
        dash = [n for n in range(len(path)) if path[n][2] == path[0][2] + 1]
        grab = falls(path, dash[-1] + 1)
        full = path[grab][0]
        step = (path[dash[-1]][0] - path[dash[0] - 1][0]) / (len(dash) - 1 or 1)
        for short in range(4):
            x0, y0, x1, y1 = bar(box, full - short * step, path[grab - 1][1])
            marks.append(('SIDE_B', int(short > 0), x0, y0, x1, y1))
        return marks[::-1]
    if p in ('Lg', 'Pk', 'Pc', 'Pe'):  # Farther with the stick smashed, and dim for tilted. Never charged:
        # charging falls so far that its start is off the screen.
        return [('SIDE_B', int(not smash), *after(box, fighter.fly('S', 250, TOWARD, smash=smash)))
                for smash in (False, True)]
    stick = {'Pr': lambda n: (1, .5)}.get(p, TOWARD)  # Pound goes up when it's aimed up.
    hold = {'Pp': MASH}.get(p, lambda n: 0)
    if p not in ('Ca', 'Gn', 'Pr', 'Pp', 'Mr', 'Ms', 'Fe'):
        return []
    return [('SIDE_B', 0, *after(box, fighter.fly('S', 250, stick, hold)))]


def down_b(fighter, box):
    if fighter.prefix not in ('Mr', 'Dr', 'Lg'):
        return []
    return [('DOWN_B', 0, *after(box, fighter.fly('Lw', 250, TOWARD, MASH)))]


class Chain:
    """A grapple's chain in the air, between its head and the hand, as it_802B9328 (Samus) and it_802A4BFC (the
    Links) have it. Each link that's out follows the one ahead of it, no farther than its length, and more leave
    the hand until they reach. It's a miss once there's none left to. Samus's are always a whole length apart,
    and one in ten a frame shakes up or down, which uses the chain up a little sooner."""
    def __init__(self, ft, prefix, rand):
        article, _, speed, more, self.wide = GRAPPLE[prefix]
        links = f.u32(ft.body, ft.article(article) + 4)
        value = lambda at: f.f32(ft.body, links + at)  # noqa: E731
        self.left = int(f.u32(ft.body, links + 0xC) * value(more)) - 1
        self.length, self.speed = value(0x10), value(speed) * value(more)
        self.shakes, self.rand, self.out = prefix == 'Ss', rand, []

    def follow(self, ahead, at, always):
        apart = math.dist(ahead, at)
        if apart <= self.length and not always or not apart:
            return at
        return tuple(a + (b - a) * self.length / apart for a, b in zip(ahead, at))

    def reaches(self, head, hand):
        """The frame's, once the head's where it is: whether it still does."""
        ahead = head
        for link in self.out:  # [x, y, how fast it's going up]
            if self.shakes and self.rand() > .9:
                link[2] = self.rand() if link[2] < 0 else -self.rand()
            link[:2] = ahead = self.follow(ahead, (link[0], link[1] + link[2]), self.shakes)
        while self.left > 0:
            if math.dist(ahead, hand) <= self.length:
                if not self.shakes:
                    self.out.append([*hand, 0.])
                    self.left -= 1
                return True
            ahead = self.follow(ahead, hand, True)
            self.out.append([*ahead, 0.])
            self.left -= 1
        return False


def grapple(fighter, box):
    """The farthest from the ledge a grapple latches onto the wall under it, by how far under they start: down
    Battlefield's side, then, dim, on down the other stages'. Falling and drifting are ftCo_AirCatch_Phys's: a
    fifth of the gravity for its first 20 frames, once it's falling. The head flies level from the hand, as fast
    as its launch and the fighter were going. The wall stops it, and then the chain has to reach from the hand."""
    prefix, ft = fighter.prefix, fighter.ft
    if prefix not in GRAPPLE:
        return []
    launch, state = ft.attribute(GRAPPLE[prefix][1]), ft.states[GRAPPLE_STATE[prefix]]
    with open(ROOT / 'melee.iso', 'rb') as iso:
        pose = fighter_ecb_pose.Pose(iso, f'Pl{prefix}')
    joint, along = GRAPPLE_HANDS[prefix]
    pose.follow(joint)
    c = air.attributes(ft.archive)
    x = y = vx = vy = 0.0
    path = []
    for n in range(launch + 60):  # From the frame Z's pressed, which moves too.
        going = vx
        vy = air.fall(vy, c['gravity'] * (.2 if vy < 0 and n < 20 else 1), c['terminal'])
        vx = air.drift(vx, c['drift_mult'] + c['drift_base'], c['drift_max'], c['friction'], c['limit'])
        x, y = x + vx, y + vy
        if n >= launch:
            ahead, over = pose.point(state, min(n, pose.anim(state)[0]), joint, along)
            path.append((x + ahead, y + over, going))

    def latches(wall, rand):
        chain = Chain(ft, prefix, rand)
        at, height, going = path[0]
        for hand_x, hand_y, _ in path:
            at = min(at + chain.speed + going, wall - chain.wide)
            if not chain.reaches((at, height), (hand_x, hand_y)):
                return False
            if at == wall - chain.wide:
                return True
        return False

    far = 1000.
    for throw in range(GRAPPLE_THROWS if prefix == 'Ss' else 1):
        near, miss = 0., far
        if latches(far, random.Random(throw).random):
            continue
        while miss - near > .01:
            middle = (near + miss) / 2
            near, miss = (middle, miss) if latches(middle, random.Random(throw).random) else (near, middle)
        far = near
    spots = [(far - inset, -path[0][1] - under) for under, inset in GRAPPLE_WALLS]
    return [('GRAPPLE', dim, *spots[dim], *spots[dim + 1]) for dim in (0, 1)]


def ness():
    """PK Thunder 2: (how far it goes along its angle, how far it's dropped by then). Its speed (0x54) slows
    by 0x5C a frame until it's about 0, and from its script's flag it falls faster by 0x50 a frame besides
    (ftNs_SpecialAirHi_Phys)."""
    with open(ROOT / 'melee.iso', 'rb') as iso:
        ft = sim.Sim(iso, 'Ns').ft
    speed, slow, fall = (ft.attribute(o, f.f32) for o in (0x54, 0x5C, 0x50))
    name, _, script = ft.actions[ft.states[365]]
    start = sim.script_flags(ft.body, script)[0][0]
    travel = drop = frame = 0
    while speed - slow > 1e-4:
        speed, frame = speed - slow, frame + 1
        travel += speed
        drop += fall * max(frame - start + 1, 0)
    return travel, drop


def turn(degrees):
    """The same angle, from -180 up to 180."""
    return (degrees + 180) % 360 - 180


def zips(fighter):
    """Every first and second zip on its own, flown by the game at every whole degree the stick can aim, 0 toward
    the stage and 90 up: {angle: the path up to the frame the second leaves}, and {angle: (the path from there,
    the frames it zips for)}. A zip starts from a standstill, so what one does never depends on the other."""
    quarter = range(STICK_GAP, 91 - STICK_GAP)
    aims = [0, 90, -90, *quarter, *(-a for a in quarter)]
    first, second = {}, {}
    joints = lambda s: s.uc.mem_write(sim.PARTS, struct.pack('>I', sim.JOBJ) * 64)  # noqa: E731
    way = lambda a: (math.cos(math.radians(a)), math.sin(math.radians(a)))  # noqa: E731
    for a, b in [*((a, turn(a + 90) if turn(a + 90) in aims else turn(a - 90)) for a in aims), (0, -90)]:

        def stick(n):
            ends = sum(state == ZIP_END for _, state, _ in fighter.names)
            return way(a) if not ends else way(b) if ends == 1 else (0, 0)
        path = fighter.fly('Hi', 75, stick, setup=joints)
        states = [state for *_, state in path]
        leaves = states.index(ZIP, states.index(ZIP_END))
        x, y, _ = path[leaves - 1]
        first[a] = [at[:2] for at in path[:leaves]]
        if a not in (90, -90):  # Away from the stage is the mirror image.
            first[turn(180 - a)] = [(-px, py) for px, py in first[a]]
        second[b] = [(px - x, py - y) for px, py, _ in path[leaves - 1:]], states.index(ZIP_END, leaves) - leaves
    return first, second


def zip_grabs(prefix, box, fighter, first, second):
    """Every spot both zips sweetspot the ledge from, as (out from, out to, up from, up to, first angle, second),
    relative to the ledge: for each pair the game takes, where the box holds the ledge on a frame of the second
    zip, or the coast after it, that moves down. One that isn't aimed down gets the first frame it falls, so the
    ledge has to be in the box already. Falling any farther to it is another way back, not a sweetspot."""
    apart = fighter.ft.attribute(0xA8, lambda b, o: struct.unpack_from('>i', b, o)[0])
    zip_reach, end_reach = box.width + ZIP_FRONT[prefix], box.width - fighter.ft.attribute(0xE8, f.f32)
    for a, one in first.items():
        x1, y1 = one[-1]
        for b, (two, frames) in second.items():
            # They grab what they face, the way of the last zip that isn't straight up or down.
            if abs(turn(a - b)) <= apart or (abs(b) == 90 and abs(a) >= 90):
                continue
            far = max(x for x, _ in one)  # The side of the stage is in the way of anything past the ledge.
            for n, ((px, py), (x, y)) in enumerate(zip(two, two[1:]), 1):
                far = max(far, x1 + x)
                falls = y < py - 1e-4  # A level zip drops a millionth as it starts.
                if falls:
                    reach = zip_reach if n <= frames else end_reach
                    yield (far + ZIP_FRONT[prefix], x1 + max(x, px) + reach, -box.top - y1 - py,
                           box.height - box.top - y1 - y, a, b)
                if (b >= 0 and falls) or (b < 0 and n >= frames + ZIP_COAST):
                    break


def ray(x, y, dx, dy, area):
    """How far along a direction from (x, y) an area goes, or 0 if it doesn't."""
    near, far = 0, math.inf
    for at, step, low, high in ((x, dx, area[0], area[1]), (y, dy, area[2], area[3])):
        if abs(step) < 1e-9:
            if not low <= at <= high:
                return 0
            continue
        ends = sorted(((low - at) / step, (high - at) / step))
        near, far = max(near, ends[0]), min(far, ends[1])
    return far if near <= far else 0


def two_zips(prefix, path=ROOT / 'melee.iso'):
    """How far away both zips can sweetspot the ledge from: [(ring angle, how far from the X, first zip, second)],
    from straight above it (90) out past the ledge to straight below (-90)."""
    with open(path, 'rb') as iso:
        fighter = sim.Sim(iso, prefix)
    box = Box(fighter)
    x, y = box.reach / 2, -box.y
    far = lambda area: math.hypot(max(abs(area[0] - x), abs(area[1] - x)),  # noqa: E731
                                  max(abs(area[2] - y), abs(area[3] - y)))
    areas = sorted(((far(area), area) for area in zip_grabs(prefix, box, fighter, *zips(fighter))
                    if area[0] <= area[1]), reverse=True)
    line = []
    for angle in range(90, -91, -ZIP_STEP):
        dx, dy = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        best = 0, None, None
        for most, area in areas:
            if most <= best[0]:
                break
            best = max(best, (ray(x, y, dx, dy, area), *area[4:]), key=lambda found: found[0])
        line.append((angle, *best))
    return line


def zip_table(lines):
    """src/upb_guides.h's two lines, in tenths."""
    rows = ['static const u16 UpB_TwoZips[2][TWO_ZIPS_POINTS] = {']
    for name, line in zip(('Pikachu', 'Pichu'), lines):
        tenths = [round(far * 10) for _, far, *_ in line]
        rows += [f'    {{ // {name}', *('        ' + ' '.join(f'{v},' for v in tenths[i:i + 16])
                                        for i in range(0, len(tenths), 16)), '    },']
    return '\n'.join(rows + ['};'])


def zip_lines(path=ROOT / 'melee.iso'):
    with ProcessPoolExecutor(max_workers=2) as pool:
        return list(pool.map(two_zips, ('Pk', 'Pc'), (path, path)))


def character(job):
    """One character's specials, for a pool: each opens the ISO itself."""
    path, prefix = job
    with open(path, 'rb') as iso:
        fighter = sim.Sim(iso, prefix)
    box = Box(fighter)
    return box.top, box.width, [*down_b(fighter, box), *side_b(fighter, box), *grapple(fighter, box),
                                *up_b(fighter, box)]


def height_lines():
    """How far over the feet each character's Double Jump Height line is, by internal kind, as src/jump_lines.h's
    JumpLines_DoubleJump: (its height, whether a double jump's rise goes on top)."""
    lines, lasers = ((ROOT / f'src/{name}.h').read_text(encoding='utf-8') for name in ('jump_lines', 'laser_lines'))
    tops = re.search(r'JumpTops\[FTKIND_ROY \+ 1\]\[3\] = \{(.*?)\n\};', lines, re.S).group(1)
    heights = [(float(top), False) for top in re.findall(r'\{\S+f, \S+f, (\S+)f\}', tops)]
    assert len(heights) == 27
    air_laser = [float(v) for v in re.findall(r'\n    \{(\S+?)f, \S+f, \S+f, \d+, \d+\},', lasers)]
    heights[1], heights[22] = ((laser, True) for laser in air_laser)  # Fox and Falco: a laser at the peak.
    heights[13] = float(re.search(r'SAMUS_MISSILE_RISE (\S+)f', lines).group(1)), True
    return heights


def measure(path=ROOT / 'melee.iso'):
    """{internal kind: [(move, dim, x0, y0, x1, y1), ...]} for Mario to Roy, but Nana."""
    kinds = [(kind, prefix) for kind, (prefix, _) in enumerate(r.CAST) if prefix != 'Nn']
    with ProcessPoolExecutor(max_workers=6) as pool:
        specials = pool.map(character, [(path, prefix) for _, prefix in kinds])
        dodges = air.characters(path)
        with open(path, 'rb') as iso:
            jumps, _, _, rings, _ = dj.measure(iso)
        marks, heights = {}, height_lines()
        for (kind, _), (top, width, rows) in zip(kinds, specials):
            (rise, drift), (ring, out, _), dodge = jumps[kind], rings[kind], dodges[kind]
            y = -top - rise + ring
            height, over = heights[kind]
            mark = -top - rise + height + rise * over  # Where the height line is as they jump (DJSweetspot_Mark).
            marks[kind] = [('AIR_DODGE', 0, 0, dodge['rise'], dodge['reach'], dodge['rise']),
                           ('DOUBLE_JUMP', 0, 0, y, drift + width - out, y),
                           ('DOUBLE_JUMP', 0, 0, mark, width, mark), *rows]
    marks[1].append(wallride_mark())
    return marks


def table(marks):
    """src/recovery_spots.h's table, in tenths. The up-Bs with a guide in upb_guides.h aren't in it (that draws
    them), and Ness's is one RING: how far PK Thunder 2 goes, and how far over the ledge's X its middle is."""
    rows, first = [], []
    travel, drop = ness()
    for kind, (prefix, name) in enumerate(r.CAST[:27]):
        first.append(len(rows))
        mine = [m for m in marks.get(kind, []) if m[0] != 'UP_B' or prefix in PATHS]
        if prefix == 'Ns':
            mine.append(('RING', 0, travel, drop, 0, 0))
        for n, (move, dim, *spot) in enumerate(mine):
            numbers = ', '.join(str(round(v * 10)) for v in spot)
            rows.append(f'    {{SPOT_{move}, {dim}, {numbers}}},' + (f' // {name}' if n == 0 else ''))
    first.append(len(rows))
    assert len(rows) < 256
    lines = ['static const RecoverySpot Recovery_Spots[] = {', *rows, '};',
             '/* Where each character\'s start in it, by internal kind, and the end. */',
             'static const u8 Recovery_First[FTKIND_ROY + 2] = {']
    lines += ['    ' + ' '.join(f'{n},' for n in first[i:i + 14]) for i in range(0, len(first), 14)]
    lines += ['};', '/* How far Fox and Falco drop as their up-B charges. */']
    with open(ROOT / 'melee.iso', 'rb') as iso:
        # Down to a hundredth, so the Xs never say it kills them where it doesn't.
        lines += [f'#define SINK_{name} {math.floor(sink(sim.Sim(iso, prefix)) * 100 + 1e-3) / 100:.2f}f'
                  for prefix, name in (('Fx', 'FOX'), ('Fc', 'FALCO'))]
    return '\n'.join(lines)


def replace(header, begin, end, rows):
    text = header.read_text(encoding='utf-8')
    start, stop = text.index('\n', text.index(begin)) + 1, text.index(end)
    header.write_text(text[:start] + rows + '\n' + text[stop:], encoding='utf-8', newline='\n')


def write(marks, lines):
    replace(HEADER, BEGIN, END, table(marks))
    replace(GUIDES, ZIPS_BEGIN, ZIPS_END, zip_table(lines))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    marks, lines = (measured(args[0] if args else ROOT / 'melee.iso') for measured in (measure, zip_lines))
    if '--write' in sys.argv:
        write(marks, lines)
        return
    for kind, rows in marks.items():
        print(r.CAST[kind][1])
        for move, dim, x0, y0, x1, y1 in rows:
            print(f"    {move.lower().replace('_', ' '):12} {'dim ' if dim else '    '}"
                  f'out {x0:6.1f} up {y0:6.1f}  to  out {x1:6.1f} up {y1:6.1f}')
    for name, y, line in zip(('Pikachu', 'Pichu'), (-11, -6), lines):
        print(f'{name}, both zips (from the X, 5.5 out and {-y} under; 0 is toward the stage and 90 up)')
        for angle, far, a, b in line:
            a, b = (f'{v if abs(v) <= 90 else 180 - v if v > 0 else -180 - v:4}{" out" if abs(v) > 90 else "    "}' for v in (a, b))
            out, up = 5.5 + far * math.cos(math.radians(angle)), y + far * math.sin(math.radians(angle))
            print(f'    {angle:4} {far:6.1f}  out {out:6.1f} up {up:7.1f}  zips {a}, {b}')


if __name__ == '__main__':
    main()
