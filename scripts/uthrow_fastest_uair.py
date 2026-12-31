"""The fastest up air Fox can land after an up throw, on everyone, by percent and DI, for the event's OSDs, and the buttons
for it, for its Show Best Uair.

notes/FOX-UPTHROW-FASTEST-UP-AIR.md says what it shows. It's scripts/uthrow_followups.py's throw, flight
and hitboxes, with more of what Fox can do to get there: a dash ahead, or a turnaround and a dash back, for any number of frames, or none, then a short
hop or a full hop, and a double jump on any frame after or none. The stick's held full left, full right or neutral from the
frame after the jump on, and anywhere between the farthest those get counts as reachable.

It's his up air's strong second hit that counts. That lands one of two ways: the weak first hit misses on the way up and
the strong one's the first to touch them, or the weak one hits and the strong one links after it. The weak one always
launches them the same way, and then the two of them stand still for its hitlag.

Frames count from 1 on Fox's first free one. Launches are by how far the DI turned them, in degrees: positive is the way
Fox faces. No stage: the floor's flat and endless, and nothing's in the way.

For the event to play one, it steers Fox to where he should be on the frame it hits. Whichever double jump, hop and up air
hit on that frame will do, so it's the ones that work for the most percents in a row.

Run from the repository root, with melee.iso there (a few minutes either way):
    python scripts/uthrow_fastest_uair.py            what it finds, without writing anything
    python scripts/uthrow_fastest_uair.py --write    src/uthrow_best.h at every percent and degree, and notes/fox-uthrow/'s
                                                     fastest-up-air spreadsheet and data file at every 5% and 3 degrees
"""
from concurrent.futures import ProcessPoolExecutor
import json
import os
import sys

import uthrow_followups as u  # Sets up the paths, so it's first.
import numpy as np
import crouch_cancel as cc
import crouch_cancel_spacing as spacing
import ic_handoffs as ics
import move_sim as sim
import recovery_sim as game

JUMP, OTHER_JUMP = 0x400, 0x800
KNEE_BEND, DOUBLE_JUMPS, GROUNDED = 24, (27, 28), (14, 42, 43)
NOWHERE = 0., -999.  # He's landed.
TURNS = range(-18, 19)
MOST = 200  # The highest percent.
SHOWN_TURNS, SHOWN_PERCENTS = range(-18, 19, 3), range(0, MOST + 1, 5)  # The spreadsheet's.
# Frames before the jump, and frames in the air the double jump's on. Ahead they're all dash. Back, the first turns around.
LEADS, DOUBLES = range(-13, 13), range(1, 25)
HEADER = u.HEADER.with_name('uthrow_best.h')
SPAN = u.LONGEST
STICKS = -127, 0, 127
ACROSS = np.arange(-12., 12.1, 1.)
INSIDE = .15  # How far in a hit has to be: by any less, the game's own numbers can miss it.
SWINGING = {16: (21, 23)}  # Mewtwo's tail swings by itself, so where it'll be isn't known.
OUTSIDE = .3  # How far out a weak hit has to be to miss for sure,
WANDERS = 4   # with them anywhere within this many of ACROSS of where they are for the strong one.
WEAK, STRONG = (8, 9), (11, 12, 13, 14)  # The up air's frames.
LAG = 3  # The weak hit's hitlag.
MOVING = (0, 0), (1.6, 3)  # How far he goes in a frame, across and up, from the least to the most there could be.
# Every way the strong hit lands: (the weak hit's frame, or None if it misses, the strong one's), the surest and latest first.
LANDS = [(None, s) for s in STRONG] + [(w, s) for s in STRONG for w in reversed(WEAK)]
HARDER = 21, .4  # The hitstun a hit in the air needs for DamageAir3 instead of 2, and the hitstun of each unit of knockback.


def path(job):
    """[(x, y)] by frame, up to where he lands. `lead` is negative for the other way."""
    lead, full, double, stick = job
    fox, out = u.fox(), []
    fox.stand()
    for n in range(SPAN):
        if n:
            fox.animate()
        since = n - abs(lead)
        held = 0
        if 0 <= since < (u.SQUAT if full else 1):
            held = JUMP
        elif double and since == u.SQUAT + double - 1:
            held = OTHER_JUMP
        if n == 0 and lead:
            fox.uc.mem_write(sim.FIGHTER + 0x670, bytes(1))  # The stick was just pushed.
        # The dash is held through the press: turning the stick around right on it is a dash dance, and no jump.
        fox.press(held, stick if since > 0 or not lead else 127 if lead > 0 else -127, 0)
        fox.call(game.INPUT, sim.GOBJ)
        fox.move()
        if since >= u.SQUAT and fox.state in GROUNDED:
            return out + [NOWHERE] * (SPAN - n)
        if 0 <= since < u.SQUAT and fox.state != KNEE_BEND or double and since == u.SQUAT + double - 1 and fox.state not in DOUBLE_JUMPS:
            raise SystemExit(f'No jump on frame {n + 1} of {job}')
        out.append((fox.get(game.POS), fox.get(game.POS + 4)))
    return out


def ways(pool):
    """[(lead, full hop, double jump, the first frame an up air can be pressed on, (least x, most x, y) by frame)], simplest
    first: the least lead, then no double jump or the earliest, then a full hop."""
    kinds = [(lead, full, double) for lead in LEADS for full in (True, False) for double in (None, *DOUBLES)]
    kinds.sort(key=lambda way: (abs(way[0]), way[2] or 0, not way[1], way[0] < 0))
    jobs = [(*kind, stick) for kind in kinds for stick in STICKS]
    paths = dict(zip(jobs, pool.map(path, jobs, chunksize=32)))
    out = []
    for lead, full, double in kinds:
        ran = np.array([paths[lead, full, double, stick] for stick in STICKS])
        off = abs(lead) + u.SQUAT  # His first frame in the air, from 0.
        out.append((lead, full, double, off if double is None else off + double, np.stack((ran[..., 0].min(0), ran[..., 0].max(0), ran[1, :, 1]))))
    return out


def boxes(facing, moving=(0, 0)):
    """{the up air's frame: [(start, end, radius)]} from Fox's feet. It sweeps from where it was a frame ago, and so was he."""
    back = np.array((moving[0] * facing, moving[1], 0))
    return {n: [(spacing.turned(np.asarray(o.start), facing) - (0 if o.fresh else back), spacing.turned(np.asarray(o.end), facing), o.box.radius)
                for o in some] for n, some in spacing.frames_out(ics.fighter(u.FOX), u.UP_AIR)}


def masks(hits):
    """Whether each of ACROSS hits, as bits, by height."""
    return (hits.T.astype(np.uint32) << SHIFTS).sum(1, dtype=np.uint32)


def spread(bits):
    """Any of ACROSS within WANDERS of one of these."""
    out = bits.copy()
    for n in range(1, WANDERS + 1):
        out |= bits << np.uint32(n) | bits >> np.uint32(n)
    return out & EVERYWHERE


EVERYWHERE, SHIFTS = np.uint32((1 << len(ACROSS)) - 1), np.arange(len(ACROSS), dtype=np.uint32)
NONE = (np.zeros(0, int),) * 2 + (np.zeros(0, np.uint32),)


def between(low, high):
    """ACROSS from `low` up to before `high`, as bits."""
    one = np.uint32(1)
    return np.where(low < high, (one << high.astype(np.uint32)) - (one << low.astype(np.uint32)), 0).astype(np.uint32)


def weak_hit(kind):
    """(how fast the weak hit sends them up, the animation it puts them in). It goes by their weight and not the percent."""
    ft, box = ics.fighter(kind), spacing.frames_out(ics.fighter(u.FOX), u.UP_AIR)[0][1][0].box
    kb = cc.knockback(spacing.COMMON, cc.Hit(*box.hit), 0, ics.attribute(ft, ics.WEIGHT))
    return kb * spacing.COMMON.speed * np.sin(np.radians(box.hit[1])), f'DamageAir{3 if kb * HARDER[1] >= HARDER[0] else 2}'


def reach(x, least, most):
    """The first and last of ACROSS they can be at, from Fox anywhere from `least` to `most`: the ones he's sure to get to, or
    the nearest if there's none between."""
    step = ACROSS[1] - ACROSS[0]
    low, high = (x - most - ACROSS[0]) / step, (x - least - ACROSS[0]) / step
    first, last = np.ceil(low), np.floor(high)
    none = first > last
    return np.where(none, np.round(low), first).astype(int), np.where(none, np.round(high), last).astype(int)


class Chase:
    """One character, with everything Fox can do."""

    def __init__(self, kind, every):
        self.kind, self.every, (lets_go, _, free) = kind, every, u.timing(kind)
        self.waits, self.sides = free - lets_go, []
        poses, swinging = range(self.waits + u.POSED, self.waits + u.POSED + SPAN), SWINGING.get(kind, ())
        self.speed, launched = weak_hit(kind)
        links = sorted({s - w for w in WEAK for s in STRONG})
        for facing in (1, -1):
            mine, out = np.array([i for i, way in enumerate(every) if (way[0] >= 0) == (facing > 0)]), boxes(facing)
            fast = {n: some for n, some in boxes(facing, MOVING[1]).items() if n not in (WEAK[0], STRONG[0])}  # Those don't sweep.

            def table(some, frames, either, *more):
                """Whether it hits however fast he's going, or if `either`, at any speed."""
                slow = u.touches(kind, {n: out[n] for n in some}, frames, ACROSS, *more)
                for at, hits in u.touches(kind, {n: fast[n] for n in some if n in fast}, frames, ACROSS, *more).items():
                    slow[at] = slow[at] | hits if either else slow[at] & hits
                return slow
            sure = table(u.UP_AIR_OUT, poses, False, INSIDE, swinging)
            maybe = table(WEAK, poses, True, -OUTSIDE)
            # The weak hit turns them toward him, whichever side he's on.
            left, right = (table(STRONG, links, False, INSIDE, swinging, lambda n: (launched, n + 1), way) for way in (1, -1))
            after = {at: np.where(ACROSS[:, None] < 0, left[at], np.where(ACROSS[:, None] > 0, right[at], left[at] & right[at])) for at in left}
            self.sides.append((mine, np.array([every[i][3] for i in mine]), np.array([every[i][4] for i in mine]),
                               np.array([[masks(sure[pose, frame]) for pose in poses] for frame in u.UP_AIR_OUT]),
                               np.array([[spread(masks(maybe[pose, frame])) for pose in poses] for frame in WEAK]),
                               np.array([[masks(after[n, s]) for n in links] for s in STRONG])))
        self.links = links
        self.leads = {lead: np.array([i for i, way in enumerate(self.sides[lead < 0][0]) if every[way][0] == lead]) for lead in LEADS}

    def launched(self, flights, speeds):
        """How high the weak hit has sent them from where it hit, by percent, the frame it hit on and how many frames since. It
        keeps the throw's speed if that's still faster."""
        gravity = u.ics.attribute(u.ics.fighter(self.kind), u.ics.GRAVITY)
        terminal = u.ics.attribute(u.ics.fighter(self.kind), u.ics.TERMINAL)
        up, fall, y, out = np.maximum(speeds, self.speed), 0., np.zeros_like(speeds), []
        for _ in range(max(self.links)):
            up, fall = np.maximum(up - spacing.COMMON.decay, 0), max(fall - gravity, -terminal)
            y = y + up + fall
            out.append(y)
        return np.stack([out[n - 1] for n in self.links], -1)

    def throws(self, percents, turn):
        """(where they are on each frame, how much higher the weak hit has them after it, the frame they land on), by percent."""
        flights, last, speeds = [], [], []
        for percent in percents:
            flight = u.flight(self.kind, percent, turn, self.waits + SPAN + 2)
            floor, start = u.lands(self.kind, flight), cc.knockback(spacing.COMMON, u.THROW, percent, 100) * spacing.COMMON.speed
            flights.append(flight[self.waits:self.waits + SPAN])
            last.append(SPAN if floor is None else min(SPAN, floor - self.waits))
            speeds.append(np.maximum(start - spacing.COMMON.decay * (self.waits + 1 + np.arange(SPAN)), 0) * np.cos(np.radians(turn)))
        flights = np.array(flights)
        return flights, self.launched(flights, np.array(speeds)), np.array(last)

    def landing(self, n, flights, after, last, side, which):
        """For each of LANDS, (which percents, which of a side's ways, where across they can be, as bits) for the strong hit to
        land on frame n."""
        _, first, paths, sure, maybe, linked = side
        first, paths, alone = first[which], paths[which], self.alone(side, which)
        step = u.REACH_Y[1] - u.REACH_Y[0]
        for w, s in LANDS:
            hit = n if w is None else n - (s - w) - LAG  # The first hit.
            press = hit - (s if w is None else w) + 1
            if press < u.SQUAT:
                yield NONE
                continue
            # Only the ones it's in reach of at all are worth the rest.
            table = sure[u.UP_AIR_OUT.index(s if w is None else w)]
            up = flights[:, hit, 1][:, None] - paths[None, :, 2, hit]
            reaches = u.REACH_Y[np.nonzero(table[hit])[0]]
            if not len(reaches):
                yield NONE
                continue
            some, way = np.nonzero((press >= first) & (last[:, None] > hit) & (up > reaches[0] - 1) & (up < reaches[-1] + 1))
            sinks = np.where((press == first[way]) & alone[way], u.sinks(1), 0)  # An up air on his first frame up has him lower.

            def at(bits, frame, height):
                """A table's bits with them this high on one of Fox's frames."""
                rows = np.round((height - paths[way, 2, frame] + sinks * (frame - press + 1) - u.REACH_Y[0]) / step).astype(int)
                return np.where((rows >= 0) & (rows < len(u.REACH_Y)), bits[np.clip(rows, 0, len(u.REACH_Y) - 1)], np.uint32(0))

            def there(frame):
                low, high = reach(flights[some, frame, 0], paths[way, 0, frame], paths[way, 1, frame])
                return between(np.clip(low, 0, len(ACROSS)), np.clip(high + 1, 0, len(ACROSS)))

            bits = at(table[hit], hit, flights[some, hit, 1]) & there(hit)
            if w is not None:
                link = self.links.index(s - w)
                bits &= at(linked[STRONG.index(s)][link], n - LAG, flights[some, hit, 1] + after[some, hit, link]) & there(n - LAG)
            for early, frame in enumerate(WEAK):  # The weak ones before it have to miss.
                before = press + frame - 1
                if before < hit:
                    bits &= ~at(maybe[early][before], before, flights[some, before, 1])
            can = bits != 0
            yield some[can], way[can], bits[can]

    def alone(self, side, which):
        return np.array([self.every[i][2] is None for i in side[0][which]])

    def fastest(self, percents, turn):
        """For each percent, (the frame the strong hit lands on, from 1, and how: lead, full hop, double jump, and the most lead
        that's still as fast, then which of the frames the up air can be pressed on for it, as bits, back from the latest), the
        simplest way there is, or None."""
        flights, after, last = self.throws(percents, turn)
        out, left = [None] * len(last), np.arange(len(last))
        none, leads = len(self.every), np.array([abs(way[0]) for way in self.every])
        backs = [np.uint32(1 << back(i)) for i in range(len(LANDS))]
        for n in range(u.SQUAT + STRONG[0] - 1, SPAN):
            left = left[last[left] > n - LAG]
            if not len(left):
                break
            best, most, presses = np.full(len(left), none), np.zeros(len(left), int), np.zeros(len(left), np.uint32)
            for side in self.sides:
                which = np.nonzero(side[1] <= n - STRONG[0] + 1)[0]
                if not len(which):
                    continue
                mine = side[0][which]
                for bit, (at, way, _) in zip(backs, self.landing(n, flights[left], after[left], last[left], side, which)):
                    np.minimum.at(best, at, mine[way])  # They're in order, simplest first.
                    np.maximum.at(most, at, leads[mine[way]])
                    presses[at] |= bit
            for i in np.nonzero(best < none)[0]:
                out[left[i]] = (n + 1, *self.every[best[i]][:3], int(most[i]), int(presses[i]))
            left = left[best == none]
        return out

    def plays(self, thrown, best):
        """[full hop, double jump, where they are across from Fox, which of LANDS] that land on `best`'s frame with its jump, with
        room on both sides if any have it. `thrown` is one percent's throws()."""
        side = self.sides[best[1] < 0]
        which, out = self.leads[best[1]], np.zeros((2, 2, len(DOUBLES) + 1, len(ACROSS), len(LANDS)), bool)
        for lands, (_, ways, all_of_them) in enumerate(self.landing(best[0] - 1, *thrown, side, which)):
            for way, bits in zip(ways, all_of_them):
                _, full, double = self.every[side[0][which[way]]][:3]
                one = np.uint32(1)
                for roomy, some in enumerate((bits, bits & bits << one & bits >> one)):
                    out[roomy, int(not full), double or 0, :, lands] = some >> SHIFTS & 1
        return out[int(out[1].any())]


GAP = 4  # A strong hit is always more than this long after the weak one.


def back(lands):
    """How many frames before the latest there could be one of LANDS' up air is pressed: a strong hit's first frame out."""
    w, s = LANDS[lands]
    return s - STRONG[0] if w is None else s - STRONG[0] + LAG


def measure(job):
    kind, every = job
    chase = Chase(kind, every)
    found = {turn: chase.fastest(range(MOST + 1), turn) for turn in TURNS}
    return kind, found, played(chase, found)


def simplest(works, best):
    """(full hop, double jump, which of LANDS, where they are across from Fox): no double jump if there needn't be, then the
    surest and latest up air there is and a full hop, in the middle of where it works."""
    options = [tuple(map(int, option)) for option in np.argwhere(works)]
    hop, double, _, lands = min(options, key=lambda o: (o[1] > 0, o[3], o[0], o[1]))
    across = [o[2] for o in options if (o[0], o[1], o[3]) == (hop, double, lands)]
    return not hop, double, lands, int(ACROSS[across[len(across) // 2]])


def played(chase, found):
    """{turn: [simplest() by percent, or None]}: the same one for as many percents in a row as it works for."""
    out = {}
    for turn in TURNS:
        out[turn], run, works, thrown = [None] * (MOST + 1), [], None, chase.throws(range(MOST + 1), turn)
        for percent, best in enumerate((*found[turn], None)):
            can = None
            if best:
                can = chase.plays([some[percent:percent + 1] for some in thrown], best)
                can = can if can.any() else None
            both = works & can if run and can is not None and found[turn][run[-1]] == best else None
            if both is not None and both.any():
                works = both
                run.append(percent)
                continue
            for one in run:
                out[turn][one] = simplest(works, found[turn][one])
            run, works = ([percent], can) if can is not None else ([], None)
    return out


def everyone():
    """({kind: {turn: fastest()'s by percent}}, {kind: {turn: played()'s}})"""
    with ProcessPoolExecutor(max(1, min(26, (os.cpu_count() or 2) - 4))) as pool:
        every = ways(pool)
        got = list(pool.map(measure, [(kind, every) for kind in u.KINDS]))
        return {kind: found for kind, found, _ in got}, {kind: plays for kind, _, plays in got}


def says(found):
    """How, in words."""
    if not found:
        return ''
    lead, full, double = found[1:4]
    before = f'dash ahead {lead}f, ' if lead > 0 else 'turn around, ' if lead == -1 else f'dash back {-lead - 1}f, ' if lead else ''
    return before + ('full hop' if full else 'short hop') + (f', double jump on {double}' if double else '')


def way_of(best, play):
    """What the event has of one: (the first and last frames to jump on for it, the first and last to press the up air on, the
    double jump's or 0, whether it's a full hop, whether it turns around, its up air's press, how long after the weak hit the
    strong one lands and where they are across from him when it does). Presses are how many frames before the latest one there
    could be, so they stay the same as the hit moves, and the first and last are the ones either side of its own that work too.
    When jumping on frame 1 works it's the only one: there's nothing to do before it, so any later is late."""
    _, lead, _, _, most, presses = best
    full, double, lands, across = play
    press = first = last = back(lands)
    while presses >> first + 1 & 1:
        first += 1
    while last and presses >> last - 1 & 1:
        last -= 1
    w, s = LANDS[lands]
    return (abs(lead) + 1, most + 1 if lead else 1, first, last, double, int(full), int(lead < 0), press,
            0 if w is None else s - w + LAG - GAP, list(ACROSS).index(across))


def weak_lands(best, play):
    """The frame its weak hit lands on, or None if it misses."""
    w, s = LANDS[play[2]]
    return None if w is None else best[0] - (s - w) - LAG


def runs(found, plays):
    """[(the first percent, the fastest up air's frame, way_of())] for as long as they stay the same. 0 is none."""
    out = []
    for percent, (best, play) in enumerate(zip(found, plays)):
        now = (best[0], way_of(best, play)) if best else (0, (0,) * 10)
        if not out or out[-1][1:] != now:
            out.append((percent, *now))
    return out


def header(found, plays):
    """One long list of runs, where each character's and degree's starts in it, and the ways they use."""
    entries, starts, ways = [], {}, {}
    for kind in range(max(u.KINDS) + 1):
        starts[kind] = []
        for turn in TURNS:
            starts[kind].append(len(entries))
            if kind in found:
                entries += [(percent, hit, ways.setdefault(way, len(ways))) for percent, hit, way in runs(found[kind][turn], plays[kind][turn])]
    assert len(ways) < 65536
    lines = ['#ifndef TM_UTHROW_BEST_H', '#define TM_UTHROW_BEST_H',
             "/* The fastest up air there is after Fox's up throw, by the CPU's internal kind, how many degrees DI turned",
             ' * the launch (from -18, + is the way Fox faces) and its percent (notes/FOX-UPTHROW-FASTEST-UP-AIR.md).',
             ' * Frames count from 1 on his first free one.',
             " * Made by scripts/uthrow_fastest_uair.py --write. Don't edit it. */",
             'typedef struct UThrowBest {', "    u8 percent; // From this one to the next run's, or to the last there is.",
             '    u8 hit;     // The frame it hits on, or 0 if none can.', '    u16 way;    // Its place in UThrow_Ways.', '} UThrowBest;',
             '/* The hit is the strong one. The up air\'s presses are how many frames before the latest there could be,',
             ' * UTHROW_LAST_PRESS. */',
             'typedef struct UThrowWay {',
             '    u32 jump : 4, jump_last : 4;   // The first frame to jump on for it, and the last.',
             "    u32 start : 3, start_last : 3; // The up air's.",
             "    u32 double_jump : 5;           // How to do it: the double jump's frame in the air, or 0,",
             "    u32 full : 1, back : 1;        // a full hop, and turning around first. It dashes the frames before the jump,",
             "    u32 press : 3;                 // then the up air's.",
             '    u32 weak : 3;                  // Whether the weak hit lands first, by how long before it (UTHROW_FIRST_HIT).',
             '    u32 across : 5;                // Where it is from him as it hits, + the way he faced, in UTHROW_ACROSS.',
             '} UThrowWay;', f'#define UTHROW_LAST_PRESS(hit) ((hit) - {STRONG[0] - 1})',
             f'#define UTHROW_FIRST_HIT(hit, way) ((way)->weak ? (hit) - (int)(way)->weak - {GAP} : (hit)) // The weak one, or the strong one if it misses.',
             f'#define UTHROW_ACROSS(across) ((int)(across) - {-ACROSS[0]:.0f})',
             f'#define UTHROW_BEST_TURN {TURNS[-1]}', f'#define UTHROW_BEST_PERCENT {MOST}',
             f'static const u32 UThrow_BestStarts[{len(starts)} * {len(TURNS)} + 1] = {{']
    lines += [f'    {", ".join(map(str, row))}, // {u.NAMES[kind]}' for kind, row in starts.items()]
    lines += [f'    {len(entries)}', '};', 'static const UThrowWay UThrow_Ways[] = {']
    words = ['{%s}' % ','.join(map(str, way)) for way in ways]
    lines += ['    ' + ','.join(words[i:i + 7]) + ',' for i in range(0, len(words), 7)]
    lines += ['};', 'static const UThrowBest UThrow_Bests[] = {']
    words = ['{%d,%d,%d}' % entry for entry in entries]
    lines += ['    ' + ','.join(words[i:i + 12]) + ',' for i in range(0, len(words), 12)]
    return '\n'.join([*lines, '};', '#endif', ''])


COLUMNS = (('Character', 18), ('Percent', 9), ('Launch turned (18 is full DI, + is the way Fox faces)', 22), ('Frames to punish', 11),
           ('Fastest strong hit', 10), ('Its weak hit', 10), ('In time?', 12), ('How', 48))


def write(found, plays):
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    with open(HEADER, 'w', encoding='utf-8', newline='\n') as file:
        file.write(header(found, plays))
    percents, book, data = SHOWN_PERCENTS, openpyxl.Workbook(), []
    sheet = book.active
    sheet.title = 'Fastest up air'
    sheet.append([name for name, _ in COLUMNS])
    for kind, all_of_them in found.items():
        some = {turn: [all_of_them[turn][percent] for percent in percents] for turn in SHOWN_TURNS}
        weak = {turn: [some[turn][i] and plays[kind][turn][percent] and weak_lands(some[turn][i], plays[kind][turn][percent])
                       for i, percent in enumerate(percents)] for turn in SHOWN_TURNS}
        windows = {turn: [u.window(kind, percent, turn)[0] for percent in percents] for turn in SHOWN_TURNS}
        data.append({'character': u.NAMES[kind], 'kind': kind, 'by_turn': {str(turn): {
            'window': windows[turn], 'fastest': [f[0] if f else None for f in some[turn]], 'weak': weak[turn], 'how': [f[1:4] if f else None for f in some[turn]]}
            for turn in SHOWN_TURNS}})
        for i, percent in enumerate(percents):
            for turn in SHOWN_TURNS:
                got, window = some[turn][i], windows[turn][i]
                late = got and (weak[turn][i] or got[0]) - window  # The first hit's what has to be in time.
                told = "Can't hit" if not got else 'Yes' if late <= 0 else f'{late} late'
                sheet.append([u.NAMES[kind], percent, turn, window, got and got[0], weak[turn][i], told, says(got)])
                sheet.cell(sheet.max_row, 7).fill = PatternFill('solid', fgColor={'Yes': 'C6EFCE', "Can't hit": 'FFC7CE'}.get(told, 'FFEB9C'))
    for i, (_, width) in enumerate(COLUMNS, 1):
        sheet.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
        sheet.cell(1, i).font, sheet.cell(1, i).alignment = Font(bold=True), Alignment(wrap_text=True)
    sheet.freeze_panes, sheet.auto_filter.ref = 'D2', sheet.dimensions
    book.save(u.NOTES / 'fastest-up-air.xlsx')
    about = ('Made by scripts/uthrow_fastest_uair.py --write. notes/FOX-UPTHROW-FASTEST-UP-AIR.md says what it means. by_turn is how many '
             'degrees DI turned the launch, + the way Fox faces. Frames count from 1 on the first one Fox can act; null never hits. fastest is the '
             'up air\'s strong hit, and weak is when its weak one hits before that, or null if it misses. how is '
             '[frames before the jump, full hop, the frame in the air of the double jump]. Before the jump is all dash if it\'s ahead, and - '
             'is back, with the first of them turning around.')
    with open(u.NOTES / 'fastest-up-air.json', 'w', encoding='utf-8', newline='\n') as file:
        file.write('{"about": ' + json.dumps(about) + ',\n"percents": ' + json.dumps(list(percents)) + ',\n"rows": [\n' +
                   ',\n'.join(json.dumps(d) for d in data) + '\n]}\n')


def main():
    found, plays = everyone()
    if sys.argv[1:] == ['--write']:
        write(found, plays)
    without = [(u.NAMES[kind], turn, percent) for kind, some in found.items() for turn, bests in some.items()
               for percent, best in enumerate(bests) if best and not plays[kind][turn][percent]]
    print(len(without), 'of', sum(best is not None for some in found.values() for bests in some.values() for best in bests),
          "can't be played:", without[:40])
    for kind, some in found.items():
        print(u.NAMES[kind])
        for turn in (-18, -9, 0, 9, 18):
            print(f'  {turn:4}', ' '.join(f'{p}:{some[turn][p][0] if some[turn][p] else "-"}' for p in range(0, MOST + 1, 20)))


if __name__ == '__main__':
    main()
