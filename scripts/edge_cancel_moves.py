"""Which moves edge cancel, for the whole cast, and how far from an edge each landing still makes it.

Every state on the ground has a collision callback, and it decides what an edge does. There are only three checks
(mpColl_8004ACE4's flags), so the answer for a move is which one its state calls and what it does next:

    off      always goes over the edge
    facing   goes over it, unless you face the edge without the stick at least 0.75 that way: then you teeter
    stops    never goes over it

This runs each state's own callback in Unicorn (scripts/move_sim.py) with those checks answered "the floor's gone",
or "you've landed" for one in the air, and reads what state it asks for next. What that means for the move:

    cancels   it's in Fall or a teeter, both free to act, or in a landing that can be
    carries   the move goes on in the air
    helpless  it falls special
    stops     it stays on the floor

Reach is how far a landing slides while leaving still saves a frame, less the 0.1 past its end that a floor holds
you: every frame but the landing's first and last (its friction is ft_80084F3C's). tests/test_edge_cancel_moves.py lands each aerial at both ends of its reach with
the game's own collision (scripts/edge_cancel_landings.py).

Run from the repository root, with melee.iso there:
    python scripts/edge_cancel_moves.py [character]   the table, or one character's
    python scripts/edge_cancel_moves.py --write       notes/edge-cancels/'s spreadsheet and data file (needs openpyxl)
"""
from concurrent.futures import ProcessPoolExecutor
import itertools
import json
import os
from pathlib import Path
import re
import struct
import sys
from typing import NamedTuple

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'scripts')]
import crouch_cancel as names  # noqa: E402
import fighter_move_data as f  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
import recovery_windows as r  # noqa: E402
import threat_ranges as jumps  # noqa: E402
from unicorn.ppc_const import UC_PPC_REG_0, UC_PPC_REG_FPR0, UC_PPC_REG_LR, UC_PPC_REG_PC  # noqa: E402

OUT = ROOT / 'notes/edge-cancels'
NANA, KIRBY, KIRBY_COPIES = 11, 4, 399  # Copied specials act as their owner's do.
# mpColl's ground checks, by what they do at an edge.
CHECKS = {0x8004B108: 'off', 0x8004B21C: 'off', 0x8004B2DC: 'stops', 0x8004B3F0: 'stops',
          0x8004B4B0: 'facing', 0x8004B5C4: 'facing'}
# Where a callback ends up, and each function's size: they're answered here instead of run.
FALL_SPECIAL = 0x80096900, 0x800969D8
ENDS = {0x800CC730: ('Fall', 0x100), 0x80096900: ('FallSpecial', 0xD8), 0x800969D8: ('FallSpecial', 0xC8),
        0x8009F39C: ('MissFoot', 0x64), 0x8008FC94: ('Tumble', 0x24), 0x8008A2BC: ('Wait', 0x68), 0x8008A348: ('Wait', 0x10)}
NO_IMPACT, NO_IMPACT_SIZE = 0x800D0EC8, 0xD8  # The slowest fall that lands with a landing.
COMMON_CODE = 0x8008A000, 0x800DEAE8
LANDING_ANIMATION = 30.  # Its length is stood in for, so a landing's lag comes back out of its speed.
STATES = {14: 'Wait', 29: 'Fall', 42: 'Landing'}
LANDING_SPECIAL = 43
AERIALS = {'AttackAirN': 'Neutral air', 'AttackAirF': 'Forward air', 'AttackAirB': 'Back air', 'AttackAirHi': 'Up air',
           'AttackAirLw': 'Down air'}
NORMAL_LAG, AERIAL_LAG, L_CANCEL = 0xE4, 0xE8, 2  # Attributes, then nair, fair, bair, uair and dair's; lag / 2.
WAVELAND_LAG = 10
SIDE_PLATFORM = 27.2  # Battlefield's.
PAST_THE_END = .1  # A floor holds you until you're this far past its end (mpLib's floor checks).


def holes(first, last, without):
    """[first, last) without some functions, which stay hooked."""
    out = []
    for at, size in sorted(without):
        if first <= at < last:
            out.append((first, at))
            first = at + size
    return [span for span in (*out, (first, last)) if span[0] < span[1]]


class Edges(sim.Sim):
    """One character's collision callbacks, with the stage's answers made up."""
    allowed = [*sim.ALLOWED, *holes(*COMMON_CODE, [(at, size) for at, (_, size) in ENDS.items()] + [(NO_IMPACT, NO_IMPACT_SIZE)]),
               (0x80081D0C, 0x80084A18), (0x8007D5D4, 0x8007DA00)]
    patches = game.PATCHES

    def block(self, uc, address, size, extra):
        r3 = 0
        if address in CHECKS:
            self.log.append(('check', CHECKS[address]))
        elif address in game.AIR_CHECKS:
            self.log.append(('check', 'air'))
            r3 = 1
        elif address in FALL_SPECIAL:
            self.log.append(('to', 'FallSpecial', round(self.f(2), 1)))
        elif address in ENDS:
            self.log.append(('to', ENDS[address][0], None))
        elif address == NO_IMPACT:
            self.f(1, -1.)
        elif address == 0x8006F484:  # The animation's length.
            self.f(1, LANDING_ANIMATION)
        else:
            return super().block(uc, address, size, extra)
        uc.reg_write(UC_PPC_REG_0 + 3, r3)
        uc.reg_write(UC_PPC_REG_PC, uc.reg_read(UC_PPC_REG_LR))

    def f(self, register, value=None):
        if value is not None:
            self.uc.reg_write(UC_PPC_REG_FPR0 + register, struct.unpack('>Q', struct.pack('>d', value))[0])
        return struct.unpack('>d', struct.pack('>Q', self.uc.reg_read(UC_PPC_REG_FPR0 + register)))[0]

    def enter(self, state, change, start, speed):
        lag = round((LANDING_ANIMATION + .1) / speed, 1) if state == LANDING_SPECIAL and speed else None
        self.log.append(('to', 'LandingFallSpecial' if state == LANDING_SPECIAL else STATES.get(state, state), lag))
        self.state = state

    def ask(self, callback, state, air, done=False, flag=0, fill=0, speed=(1., -.1)):
        """What a callback does: [(what, ...)]. done is at the end of its animation. flag and fill are what the
        move's own variables hold, since some look at them first."""
        uc = self.uc
        for base in (sim.FIGHTER, sim.GOBJ, sim.JOBJ, sim.SPECIAL, sim.PARTS):
            uc.mem_write(base, bytes(0x4000))
        uc.mem_write(sim.GOBJ + 0x28, struct.pack('>II', sim.JOBJ, sim.FIGHTER))
        uc.mem_write(sim.FIGHTER + 0x110, self.attributes)
        uc.mem_write(sim.SPECIAL, self.special)
        uc.mem_write(sim.COMMON_POINTER, struct.pack('>I', sim.COMMON))
        uc.mem_write(sim.PARTS + 0x4000, struct.pack('>I', sim.PARTS + 0x5000) * 0x40)
        for offset, value, fmt in ((0x0, sim.GOBJ, '>I'), (0x4, self.kind, '>I'), (0x10, state, '>I'), (0x2C, 1, '>f'),
                                   (0x30, 1, '>f'), (0x34, 1, '>f'), (0x38, 1, '>f'), (0x3C, 1, '>f'), (game.AIR, air, '>I'),
                                   (0x2D0, sim.SPECIAL, '>I'), (0x2D4, sim.SPECIAL, '>I'), (0x5E8, sim.PARTS, '>I'),
                                   (0x10C, sim.PARTS + 0x4000, '>I'), (game.VEL, speed[0], '>f'), (game.VEL + 4, speed[1], '>f'),
                                   (0xEC, speed[0], '>f'), (0x2EC, LANDING_ANIMATION, '>f'), (0x67F, 0xFE, '>B'),
                                   (game.FLOOR_NORMAL + 4, 1, '>f'),
                                   *((0x2200 + 4 * i, flag, '>I') for i in range(4)), *((0x2340 + 4 * i, fill, '>I') for i in range(16))):
            self.put(offset, value, fmt)
        self.log, self.state, self.names, self.now, self.motion, self.flags, self.track = [], state, [], 0, {}, [], None
        self.length, self.frame, self.speed = 30, 30 if done else 5, 1
        try:
            self.call(callback, sim.GOBJ)
        except RuntimeError:  # It went on into something that isn't set up; what it did before that is what counts.
            pass
        return self.log


class Edge(NamedTuple):
    """What a state does: at an edge on the ground, or landing from the air."""
    ground: tuple  # ((check, what it's in next), ...), one for each way it can go.
    air: tuple     # ((what it lands in, its lag), ...)
    helpless: float or None  # The landing lag of the helpless fall it ends in.


def edges(prefix, common=False):
    """{state: Edge} for one character's own states, or everyone's."""
    kind = next(k for k, (p, _) in enumerate(r.CAST) if p == prefix)
    with open(ROOT / 'melee.iso', 'rb') as iso:
        fighter = Edges(iso, prefix)
    states = {s: r.COMMON_TABLE + 0x20 * s for s in range(r.FIRST_SPECIAL)} if common else \
        {s: fighter.table + 0x20 * (s - r.FIRST_SPECIAL) for s in fighter.ft.states if kind != KIRBY or s < KIRBY_COPIES}
    out = {}
    for state, at in states.items():
        animation, collision = fighter.word(at + 0x0C), fighter.word(at + 0x18)
        ground, air, helpless = set(), set(), None
        ways = list(itertools.product((0, 1), (0, 1), ((1., -.1), (-1., -3.))))
        for on_air in (0, 1):
            for flag, fill, speed in ways:
                log = fighter.ask(collision, state, on_air, flag=flag, fill=fill, speed=speed)
                check = next((entry[1] for entry in log if entry[0] == 'check'), None)
                to = [entry[1:] for entry in log if entry[0] == 'to' and isinstance(entry[1], (str, int))
                      and (isinstance(entry[1], str) or entry[1] in states or entry[1] < 400)]
                if check == 'air' and to:
                    air.add(to[0])
                elif check and check != 'air':
                    ground.add((check, to[0][0] if to else 'the same state'))
        for flag in 0, 1:
            for entry in fighter.ask(animation, state, 1, done=True, flag=flag):
                if entry[:2] == ('to', 'FallSpecial'):
                    helpless = max(helpless or 0, entry[2]) or None
        out[state] = Edge(tuple(sorted(ground, key=str)), tuple(sorted(air, key=str)), helpless)
    return out


# How fast they land, and how far they slide.
def reach(attributes, common, speed, lag):
    """How far from an edge a landing can be and still save a frame by leaving. The landing's frame 0 doesn't slide,
    leaving on frame n acts on n + 1, and standing it out acts on frame lag."""
    return max(jumps.slide(attributes, common, speed, max(lag - 2, 0))[0] - PAST_THE_END, 0)


def running_speed(attributes, common, row, height=SIDE_PLATFORM):
    """How fast a full hop out of a full run comes down on a platform, drifting forward, in an aerial (which keeps
    speed that Fall would cut to the drift's), or None if it's not high enough."""
    launch = jumps.run_launch(attributes, row, common, attributes['dash_max_velocity'], 1., True, False)
    launch['clamp'] = False
    flight = jumps.path(attributes, row, launch, height)
    for (x0, _, before, _), (x, _, bottom, falling) in zip(flight, flight[1:]):
        if falling and before > height >= bottom:
            return x - x0
    return None


class Row(NamedTuple):
    character: str
    kind: int      # None for everyone's.
    move: str
    cancels: str   # Yes, Lands in one that can, No...
    edge: str      # What happens, in words.
    lag: int or None
    l_cancel: int or None
    drift: float or None  # A landing speed: the top drift,
    drift_reach: tuple    # and its reach, L-canceled (or the only one) and not.
    run: float or None    # The same out of a running full hop.
    run_reach: tuple
    states: tuple


YES, NO, CARRIES, HELPLESS = 'Yes', 'No', 'No, it carries on', 'No, helpless'
EITHER = 'Slides off, or teeters if you face the edge without holding toward it'
WORDS = {('facing', 'Fall'): (YES, EITHER), ('off', 'Fall'): (YES, 'Slides off, whatever you hold'),
         ('off', 'FallSpecial'): (HELPLESS, 'Slides off into a helpless fall'),
         ('off', 'MissFoot'): (NO, 'Slides off backward into a tumble')}


def ground_words(edge):
    """(whether it cancels, what happens) at an edge. Moves that change on the way say each."""
    said = []
    for check, to in edge.ground:
        words = WORDS.get((check, to)) or ((NO, 'Stops at the edge') if check == 'stops' else (CARRIES, 'Goes over it, and the move carries on in the air'))
        if words not in said:
            said.append(words)
    said.sort(key=lambda w: (NO, YES, CARRIES, HELPLESS).index(w[0]))
    if not said:
        return None
    if len(said) == 1:
        return said[0]
    return said[-1][0], said[0][1] + ' or ' + said[-1][1][0].lower() + said[-1][1][1:] + ', by how far into it you are'


def air_words(edge, all_edges):
    """(whether it cancels, what happens, its landing lag) landing by an edge."""
    lands = [to for to in edge.air if to[0] != 'Wait']
    if not lands:
        return None
    to, lag = lands[0]
    if to == 'LandingFallSpecial':
        return YES, EITHER, lag
    if to == 'Landing' or isinstance(to, str):
        return YES, EITHER, None
    ground = all_edges.get(to) and ground_words(all_edges[to])
    if not ground:
        return None
    return ground[0], 'Lands still in the move. ' + ground[1], None


NAMELESS = {('Ss', 'Special'): 'SpecialSSmash', ('Ss', 'SpecialAir'): 'SpecialAirSSmash'}  # Samus's smash missile.
PART = re.compile(r'^Special(Air)?(N|S|Hi|Lw)(Air)?(.*)$')
PART_NAMES = {'Start': 'start', 'Loop': 'loop', 'Hold': 'held', 'End': 'end', 'Cancel': 'letting go', 'Cansel': 'letting go',
              'Landing': 'landing', 'Throw': 'throw', 'Hit': 'hit', 'Bound': 'bounce', 'Fall': 'falling after it', 'HoldAir': 'held',
              'EndR': 'end', 'EndL': 'end', 'StartR': 'start', 'StartL': 'start', 'Lost': 'the end', 'Smash': 'smash', 'EndAir': 'end',
              'EndF': 'end', 'EndB': 'end', 'Throw2': 'throw'}
AFTER = 'landing from the helpless fall'
# Parts whose animation's name doesn't say, by state. Falcon Kick's bounce off a wall borrows the up-B throw's.
STATE_PARTS = {('Pr', 351): 'turning around', ('Pr', 359): 'turning around', ('Pr', 362): 'after hitting someone', ('Ss', 349): 'homing'}
for _p in 'Ca', 'Gn':
    STATE_PARTS |= {(_p, 349): 'the dash', (_p, 351): 'missed', (_p, 350): 'the hit', (_p, 352): 'the hit', (_p, 357): 'the kick',
                    (_p, 360): 'the end of one from the air', (_p, 363): 'off a wall'}
STATE_PARTS |= {('Pr', s): 'rolling' for s in (348, 349, 350, 356, 357, 358)}
for _p in 'Lk', 'Cl':
    STATE_PARTS |= {(_p, s): 'throwing it' for s in (350, 352, 353, 355)} | {(_p, s): 'catching it' for s in (351, 354)}
STATE_SLOTS = {('Ca', 363): 'Lw', ('Gn', 363): 'Lw'}
REST = {'Giant Punch': 'the punch', 'Fire Fox': 'flying', 'Fire Bird': 'flying', 'Counter': 'the stance', 'Teleport': 'reappearing',
        'Vanish': 'reappearing', "Farore's Wind": 'reappearing', 'Oil Panic': 'holding out the bucket'}


def character_rows(kind):
    prefix, title = r.CAST[kind][0], names.name(kind)
    with open(ROOT / 'melee.iso', 'rb') as iso:
        co = f.archive(f.read_file(iso, 'PlCo.dat'))
        fighter, common = jumps.Fighter(iso, 'Pl' + prefix, kind, co), jumps.read_common(iso)
        own = r.Fighter(iso, r.read_dol(iso), kind)
    a = fighter.a
    ecb_jump, _, jump_frames = jumps.ecb_constants(fighter)
    _, ecb_fall, _ = jumps.ecb_constants(fighter)
    ran = running_speed(a, common, {'ecb_jump': ecb_jump, 'ecb_fall': ecb_fall, 'jump_frames': jump_frames})
    top, found, rows = a['drift_max'], edges(prefix), []
    attribute = lambda offset: struct.unpack_from('>f', own.body, f.u32(own.body, next(  # noqa: E731
        at for name, at in f.archive(own.archive)[1].items() if name.startswith('ftData'))) + offset)[0]

    def add(move, cancels, words, states, lag=None, l_cancel=None, speeds=None):
        drift, run = speeds or (top, ran)
        lags = [n for n in (l_cancel, lag) if n] if cancels.startswith(YES) and lag else []
        far = lambda v: tuple(round(reach(a, common, v, int(n)), 2) for n in lags) if v is not None and lags else ()  # noqa: E731
        rows.append(Row(title, kind, move, cancels, words, lag and int(lag), l_cancel, round(drift, 3) if lags and drift else None, far(drift),
                        round(run, 3) if lags and run else None, far(run), tuple(states)))

    for i, (action, move) in enumerate(AERIALS.items()):
        lag = int(attribute(AERIAL_LAG + 4 * i))
        state = next((s for s, n in own.states.items() if n >= 0 and own.actions[n][0] == action.replace('Attack', 'Landing')), 70 + i)
        words = ground_words(found[state]) if state in found else (YES, EITHER)
        add(move, *words, [state], lag, max(int(lag / L_CANCEL), 1))
    normal = int(attribute(NORMAL_LAG))
    add('Empty hop, or an auto-canceled aerial', YES, EITHER, [42], normal)
    waveland = jumps.r(jumps.r(common['dodge_speed'] * jumps.WD_COS) * common['dodge_decay'])
    add('Waveland, as fast as one lands', YES, EITHER, [LANDING_SPECIAL], WAVELAND_LAG, speeds=(waveland, None))
    for state, edge in found.items():  # Normals with a state of their own.
        action = own.actions[own.states[state]][0] if own.states[state] >= 0 else ''
        if action.startswith(('AttackDash', 'Attack1', 'AttackS', 'AttackHi', 'AttackLw', 'Appeal')) and edge.ground and ground_words(edge)[0] != NO:
            label = 'Taunt' if action.startswith('Appeal') else 'Dash attack'
            if not any(row.move == label for row in rows):
                add(label, *ground_words(edge), [s for s in found if own.states[s] >= 0 and own.actions[own.states[s]][0].startswith(action[:6])])

    grouped = {}  # {(slot, side, words): [(state, part)]}
    for state, edge in found.items():
        action = own.actions[own.states[state]][0] if own.states[state] >= 0 else ''
        match = PART.match(NAMELESS.get((prefix, action), action))
        if not match:
            continue
        _, slot, _, name = match.groups()
        slot = STATE_SLOTS.get((prefix, state), slot)
        name = STATE_PARTS.get((prefix, state)) or PART_NAMES.get(name, name.lower())
        said = {'on the ground': ground_words(edge) and (*ground_words(edge), None), 'landing from the air': air_words(edge, found),
                AFTER: edge.helpless and (YES, EITHER, edge.helpless)}
        for side, words in said.items():
            if words:
                if words[:2] == (YES, EITHER):
                    words = *words[:2], int(words[2] or normal)
                grouped.setdefault((slot, side, words), []).append((state, name))
    for slot, side, words in list(grouped):  # The helpless fall lands like the move does, for most.
        if side == AFTER and (slot, 'landing from the air', words) in grouped:
            del grouped[slot, side, words]
    sides = 'on the ground', 'landing from the air', AFTER
    for (slot, side, words), parts in sorted(grouped.items(), key=lambda item: ('N S HiLw'.index(item[0][0]), sides.index(item[0][1]))):
        which, button = names.SLOTS[slot]
        alone = sum(1 for other in grouped if other[:2] == (slot, side)) == 1
        said = [name for name in dict.fromkeys(name for _, name in parts) if name] or [REST.get(names.SPECIALS[prefix][which], 'the move')]
        cancels, text, lag = words
        add(f'{names.SPECIALS[prefix][which]} ({button}), {side}' + ('' if alone else f' ({", ".join(said)})'), cancels, text,
            [s for s, _ in parts], lag)
    return rows


# What everyone does the same way: (what to call it, its states).
EVERYONE = [('Jabs, tilts and smashes', (*range(44, 50), *range(51, 65))), ('Dash attack', (50,)), ('Grabs, dash grabs and throws', (*range(212, 219), *range(219, 223))),
            ('Rolls, spot dodge', (233, 234, 235)), ('Taunt', (264, 265)), ('Ledge getups', (*range(254, 260),)),
            ('Tech rolls, getup attacks and getup rolls', (187, 188, 189, 195, 196, 197, 200, 201)),
            ('Tech in place', (199,)), ('Missed tech, lying down and getting up', (183, 184, 186, 191, 192, 194)),
            ('Clanking with another move', (238,)), ('Dash, run', (20, 21, 22)), ('Stopping a run', (23,)), ('Turning a run around', (19,)),
            ('Walking, standing', (14, 15, 16, 17)), ('Jumpsquat, crouch, turning around', (24, 39, 40, 41, 18)),
            ('Shield, shield hit and dropping it', (178, 179, 180, 181, 182)), ('Getting hit on the ground', (*range(75, 84),))]
EXTRA_WORDS = {178: 'Slides off into Fall going forward, or into a tumble going backward'}


def everyone_rows():
    found, rows = edges('Mr', common=True), []
    for move, states in EVERYONE:
        words = {ground_words(found[s]) for s in states}
        assert len(words) == 1, (move, words)
        cancels, text = words.pop()
        if move.startswith('Getting hit'):
            cancels, text = NO, 'Slides off, still in hitstun'
        text = EXTRA_WORDS.get(states[0], text)
        rows.append(Row('Everyone', None, move, cancels, text, None, None, None, (), None, (), tuple(states)))
    return rows


def part(kind):
    return everyone_rows() if kind is None else character_rows(kind)


def table():
    kinds = [None, *sorted((k for k in range(len(r.CAST)) if k != NANA), key=names.name)]
    with ProcessPoolExecutor(min(9, os.cpu_count() or 1)) as pool:
        return [row for rows in pool.map(part, kinds) for row in rows]


# The files.
COLUMNS = [('Character', 18), ('Move', 54), ('Edge cancels?', 19), ('At the edge', 66), ('Lag', 8), ('Lag, L-canceled', 11),
           ('Most frames saved', 11), ('Most saved, L-canceled', 12), ('Top drift speed', 9), ('Reach at top drift, L-canceled', 14),
           ('Reach at top drift, not', 13), ('Landing frames it can be, L-canceled', 15), ('Running full hop speed', 12),
           ('Reach from a run, L-canceled', 14), ('Reach from a run, not', 13)]


def cells(row):
    both = lambda far: (far[0], far[1]) if len(far) == 2 else (None, far[0] if far else None)  # noqa: E731
    drift, run = both(row.drift_reach), both(row.run_reach)
    near = drift[0] if drift[0] is not None else drift[1]
    yes = row.cancels == YES
    return [row.character, row.move, row.cancels, row.edge, row.lag, row.l_cancel, max(row.lag - 2, 0) if yes and row.lag else None,
            max(row.l_cancel - 2, 0) if yes and row.l_cancel else None, row.drift, *drift,
            round(near / row.drift, 1) if near and row.drift else None, row.run, *run]


HOW = [('Edge cancels?', 'Yes: you leave the landing for Fall or a teeter, and can act on the next frame. "Carries on" is still in the move, in the air.'),
       ('Lag', "The landing's frames, the one you touch down on included."),
       ('Most frames saved', 'Landing right by the edge, so you leave on the next frame. Each frame of sliding before you leave saves one fewer.'),
       ('Reach', 'How far from the edge you can touch down and still save at least a frame, in game units (Fox is about 14 tall), at the speed in the column before it. Measured from the middle of your feet.'),
       ('Landing frames it can be', 'The reach over the speed: how many frames in a row you could have landed on and made it, moving at that speed.'),
       ('Top drift speed', 'The fastest you can get by holding the stick over in the air.'),
       ('Running full hop', "Out of a full run onto a side platform (Battlefield's height), holding forward. Empty if the hop doesn't get that high, and for moves it doesn't fit."),
       ('L-canceled', 'Once you leave the edge you can act either way, so an edge cancel does not need the L-cancel. It only matters when you miss.'),
       ('Everyone', 'What is the same for all 26 is at the top. Kirby’s copied specials act as their owner’s.'),
       ('More', "EDGE-CANCELS.md, in the folder above. Made by scripts/edge_cancel_moves.py --write from the game's own code.")]
COLORS = {YES: 'CFE8CF', NO: 'F3D0CD', CARRIES: 'FBE8C0', HELPLESS: 'F3D0CD'}


def spreadsheet(rows, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    book, plain, bold = Workbook(), Font(name='Arial', size=10), Font(name='Arial', size=10, bold=True)
    head, white = PatternFill('solid', start_color='1F2A44'), Font(name='Arial', size=10, bold=True, color='FFFFFF')
    line, edge = Side(style='hair', color='B8BEC9'), Side(style='thin', color='7F8796')
    sheet = book.active
    sheet.title = 'Edge cancels'
    for column, (text, width) in enumerate(COLUMNS, 1):
        c = sheet.cell(1, column, text)
        c.font, c.fill, c.alignment = white, head, Alignment(horizontal='center', vertical='center', wrap_text=True)
        sheet.column_dimensions[get_column_letter(column)].width = width
    for number, row in enumerate(rows, 2):
        starts = number == 2 or row.character != rows[number - 3].character
        for column, value in enumerate(cells(row), 1):
            c = sheet.cell(number, column, value)
            c.font = bold if column == 1 else plain
            c.alignment = Alignment(horizontal='left' if column <= 4 else 'center', vertical='center')
            c.border = Border(bottom=line, top=edge if starts else None)
            if column == 3:
                c.fill = PatternFill('solid', start_color=COLORS.get(value, 'FBE8C0'))
            elif column >= 9 and value is not None:
                c.number_format = '0.0' if column != 9 and column != 13 else '0.00'
    sheet.freeze_panes = 'C2'
    sheet.auto_filter.ref = f'A1:{get_column_letter(len(COLUMNS))}{len(rows) + 1}'
    sheet.row_dimensions[1].height = 58
    sheet = book.create_sheet('How to read it')
    sheet.column_dimensions['A'].width, sheet.column_dimensions['B'].width = 26, 110
    for number, (key, text) in enumerate(HOW, 1):
        for column, value in (1, key), (2, text):
            c = sheet.cell(number, column, value)
            c.font, c.alignment = bold if column == 1 else plain, Alignment(vertical='top', wrap_text=True)
    book.save(path)


def data_file(rows, path):
    """The same rows for an event: which states cancel, and the numbers it can check its own math against."""
    head = {'about': 'Made by scripts/edge_cancel_moves.py --write. EDGE-CANCELS.md says how to use it.',
            'rule': {'off': 'always leaves the edge', 'facing': 'leaves it, unless facing the edge with the stick under 0.75 toward it: then Ottotto (245)',
                     'stops': 'never leaves it'},
            'acts': 'leaving on frame n after the landing frame acts on n + 1; standing it out acts on frame lag',
            'reach': 'the landing\'s slide through frame lag - 2, less 0.1: [L-canceled, not] for aerials and one number for the rest'}
    lines = [json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "moves": [']
    for number, row in enumerate(rows):
        entry = {'character': row.character, 'kind': row.kind, 'move': row.move, 'cancels': row.cancels == YES, 'edge': row.edge,
                 'lag': row.lag, 'l_cancel': row.l_cancel, 'drift_speed': row.drift, 'drift_reach': row.drift_reach,
                 'run_speed': row.run, 'run_reach': row.run_reach, 'states': row.states}
        lines.append('  ' + json.dumps(entry, ensure_ascii=False, separators=(',', ':')) + (',' if number + 1 < len(rows) else ''))
    path.write_text('\n'.join(lines) + '\n ]\n}\n', encoding='utf-8', newline='\n')


def main():
    args, rows = sys.argv[1:], table()
    if '--write' in args:
        OUT.mkdir(parents=True, exist_ok=True)
        spreadsheet(rows, OUT / 'edge-cancels.xlsx')
        data_file(rows, OUT / 'edge-cancels.json')
        print(f'{len(rows)} rows in {OUT}')
        return
    for row in rows:
        if not args or row.character.lower() == ' '.join(args).lower():
            print(' | '.join('' if v is None else str(v) for v in cells(row)))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
