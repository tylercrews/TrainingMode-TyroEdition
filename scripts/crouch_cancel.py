"""What every hit does to someone crouching or holding down, against the whole cast, from a vanilla Melee ISO.

For each hitbox and defender it finds two percents, before the hit:

- down: the first percent the hit knocks you down (tumble). You still reach the floor, so you can tech.
- up: the first percent it takes you off the ground even though you're holding down.

Under both of them you stay on your feet. "Never" (None) is past MAX_PERCENT. When up is lower than down, there's
no knockdown on the floor: you're popped up first.

The rules, from the Melee decomp (tests/test_crouch_cancel.py runs the game's own code against them):

- Knockback (ftColl_80079EA8) uses the percent after the hit. Crouching, which is only Squat and SquatWait,
  multiplies it by PlCo 0x124 (0.6667) in ftCo_Damage_CalcKnockback. Tumble is knockback * 0.4 >= 32, so 80.
- The launch (ftCo_8008DCE0) is knockback * 0.03 at the hit's angle. On the ground, angle 361 is 0 degrees under 32
  knockback and 44 over 32.1. An angle that points off the floor takes you off it. One that doesn't slides you along
  it under 80, and bounces you up at 0.8 of the speed from 80 if it points more than 10 degrees into it.
- As hitlag ends (ftCo_Damage_OnExitHitlag), the stick moves you 3 units its way if it's tilted at least 0.7 (ASDI),
  and turns the launch by up to 18 degrees (DI). The same frame takes 0.051 off the speed, adds a frame of gravity,
  moves you, and checks for the floor. Ending under it is a landing: tech or knockdown from tumble, on your feet
  otherwise.

So each angle, gravity and stick has one knockback that takes you off the ground (`liftoff`), whatever the hit's
damage, and a hit's percents only depend on that, 80 and the defender's weight.

Down DI is the stick straight down. Bad DI is the worst full tilt that still holds a crouch (stick y at or under
-PlCo 0x94, 0.625), searched for each hit. It's nearly always the highest one, toward the attacker.

Leaving the ground locks your feet's collision to where you stood for ECB_LOCK frames, and hitlag uses them up
(Fighter_procMap). After a longer hitlag your feet are wherever the pose has them, which this doesn't work out, so those
hits may take you off the ground sooner. The spreadsheet puts a * on them.

Usage: python -I scripts/crouch_cancel.py [melee.iso] [--vs NAME] [--from NAME] [--standing] [--write]
       Prints a table against one defender (Fox unless --vs says who), from one attacker or everyone.
       --write makes notes/frame-curiosities/crouch-cancel/'s spreadsheet and data file (needs openpyxl, so no -I).
"""
from collections import namedtuple
import json
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import recovery_windows as r  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'notes/frame-curiosities/crouch-cancel'
MAX_PERCENT = 999
NANA, POPO = 11, 10
FULL_TILT = .97
ECB_LOCK = 10  # ftCommon_8007D5D4
# Elements that don't knock you back like the rest: ice freezes you, and these put you to sleep, grab you, bury
# you, do nothing or stun you.
ELECTRIC, ICE, SLEEP, CATCH, BURY, INERT, DISABLE = 2, 5, 6, 8, 9, 11, 12
SKIPPED = {ICE, SLEEP, CATCH, BURY, INERT, DISABLE}

Hit = namedtuple('Hit', 'damage angle growth base fixed')  # fixed is the weight-independent "set" knockback.
Box = namedtuple('Box', 'id first last hit element')
Row = namedtuple('Row', 'attacker kind move label hit element frames boxes states actions item')
Defender = namedtuple('Defender', 'kind name weight gravity')

# The common states' scripts by their names in the DATs, in the order the table has them.
COMMON = [('Attack11', 'Jab 1'), ('Attack12', 'Jab 2'), ('Attack13', 'Jab 3'), ('Attack100Loop', 'Rapid jab'),
          ('AttackDash', 'Dash attack'),
          ('AttackS3S', 'Forward tilt'), ('AttackS3Hi', 'Forward tilt (up)'), ('AttackS3HiS', 'Forward tilt (slightly up)'),
          ('AttackS3LwS', 'Forward tilt (slightly down)'), ('AttackS3Lw', 'Forward tilt (down)'),
          ('AttackS3', 'Forward tilt'), ('AttackS31', 'Forward tilt'), ('AttackHi3', 'Up tilt'), ('AttackLw3', 'Down tilt'),
          ('AttackS4S', 'Forward smash'), ('AttackS4Hi', 'Forward smash (up)'), ('AttackS4HiS', 'Forward smash (slightly up)'),
          ('AttackS4LwS', 'Forward smash (slightly down)'), ('AttackS4Lw', 'Forward smash (down)'),
          ('AttackS4', 'Forward smash'), ('AttackS41', 'Forward smash'), ('AttackS42', 'Forward smash, second hit'),
          ('AttackHi4', 'Up smash'), ('AttackLw4', 'Down smash'),
          ('AttackAirN', 'Neutral air'), ('AttackAirF', 'Forward air'), ('AttackAirB', 'Back air'),
          ('AttackAirHi', 'Up air'), ('AttackAirLw', 'Down air'),
          ('LandingAirN', 'Neutral air landing'), ('LandingAirF', 'Forward air landing'),
          ('LandingAirB', 'Back air landing'), ('LandingAirLw', 'Down air landing'),
          ('DownAttackU', 'Getup attack (face up)'), ('DownAttackD', 'Getup attack (face down)'),
          ('CliffAttackQuick', 'Ledge attack (under 100%)'), ('CliffAttackSlow', 'Ledge attack (100% and up)'),
          ('Appeal', 'Taunt')]
ANGLED = {'Forward tilt', 'Forward smash'}
# Scripts whose name says something else. Peach's forward smash is whichever she pulls out, and Ness's smashes go on
# in states of their own: while they charge, then after a charge, which isn't in the table.
RENAMED = {('Pe', 298): 'Forward smash (golf club)', ('Pe', 299): 'Forward smash (frying pan)',
           ('Pe', 300): 'Forward smash (tennis racket)', ('Ns', 295): 'Up smash (yo-yo while charging)', ('Ns', 296): None,
           ('Ns', 297): 'Down smash (yo-yo while charging)', ('Ns', 298): None}
SPECIALS = {
    'Mr': ('Fireball', 'Cape', 'Super Jump Punch', 'Mario Tornado'),
    'Dr': ('Megavitamin', 'Super Sheet', 'Super Jump Punch', 'Dr. Tornado'),
    'Lg': ('Fireball', 'Green Missile', 'Super Jump Punch', 'Luigi Cyclone'),
    'Fx': ('Blaster', 'Fox Illusion', 'Fire Fox', 'Shine'), 'Fc': ('Blaster', 'Falco Phantasm', 'Fire Bird', 'Shine'),
    'Ca': ('Falcon Punch', 'Raptor Boost', 'Falcon Dive', 'Falcon Kick'),
    'Gn': ('Warlock Punch', 'Gerudo Dragon', 'Dark Dive', "Wizard's Foot"),
    'Dk': ('Giant Punch', 'Headbutt', 'Spinning Kong', 'Hand Slap'),
    'Kb': ('Swallow', 'Hammer', 'Final Cutter', 'Stone'),
    'Kp': ('Fire Breath', 'Koopa Klaw', 'Whirling Fortress', 'Bowser Bomb'),
    'Lk': ('Bow', 'Boomerang', 'Spin Attack', 'Bomb'), 'Cl': ('Fire Bow', 'Boomerang', 'Spin Attack', 'Bomb'),
    'Sk': ('Needles', 'Chain', 'Vanish', 'Transform'), 'Zd': ("Nayru's Love", "Din's Fire", "Farore's Wind", 'Transform'),
    'Ns': ('PK Flash', 'PK Fire', 'PK Thunder', 'PSI Magnet'), 'Pe': ('Toad', 'Peach Bomber', 'Parasol', 'Turnip'),
    'Pp': ('Ice Shot', 'Squall Hammer', 'Belay', 'Blizzard'), 'Pk': ('Thunder Jolt', 'Skull Bash', 'Quick Attack', 'Thunder'),
    'Pc': ('Thunder Jolt', 'Skull Bash', 'Agility', 'Thunder'), 'Ss': ('Charge Shot', 'Missile', 'Screw Attack', 'Bomb'),
    'Ys': ('Egg Lay', 'Egg Roll', 'Egg Throw', 'Yoshi Bomb'), 'Pr': ('Rollout', 'Pound', 'Sing', 'Rest'),
    'Mt': ('Shadow Ball', 'Confusion', 'Teleport', 'Disable'), 'Gw': ('Chef', 'Judge', 'Fire', 'Oil Panic'),
    'Ms': ('Shield Breaker', 'Dancing Blade', 'Dolphin Slash', 'Counter'),
    'Fe': ('Flare Blade', 'Double-Edge Dance', 'Blazer', 'Counter')}
SLOTS = {'N': (0, 'neutral-B'), 'S': (1, 'side-B'), 'Hi': (2, 'up-B'), 'Lw': (3, 'down-B')}
# (prefix, action): what to call that part of the special. None leaves it out: hits that only touch who's already
# grabbed, and damage that depends on what was countered or absorbed.
PARTS = {('Fx', 307): 'charging', ('Fx', 308): 'charging', ('Dk', 323): 'full charge', ('Dk', 328): 'full charge',
         ('Ca', 309): None, ('Gn', 309): None, ('Ca', 314): 'landing', ('Gn', 314): 'landing', ('Kp', 315): 'landing',
         ('Kp', 301): 'claw', ('Kp', 306): 'claw', ('Kp', 304): None, ('Kp', 309): None, ('Lk', 312): None, ('Cl', 312): None,
         ('Ss', 311): None, ('Ns', 312): 'Ness', ('Ns', 316): 'Ness', ('Pk', 306): 'taking off', ('Pk', 307): 'either zip',
         ('Pk', 309): 'taking off', ('Pk', 310): 'either zip', ('Pk', 314): 'the bolt landing on you',
         ('Pk', 318): 'the bolt landing on you', ('Pc', 314): 'the bolt landing on you', ('Pc', 318): 'the bolt landing on you',
         ('Lg', 300): 'misfire', ('Lg', 306): 'misfire', ('Mt', 296): 'while charging', ('Mt', 297): 'while charging',
         ('Mt', 301): 'while charging', ('Mt', 302): 'while charging', ('Ms', 298): 'full charge', ('Ms', 302): 'full charge',
         ('Fe', 298): 'full charge', ('Fe', 302): 'full charge', ('Fe', 324): None, ('Fe', 326): None, ('Gw', 319): None,
         ('Gw', 322): None, ('Zd', 303): 'disappearing', ('Zd', 305): 'disappearing', ('Zd', 304): 'reappearing',
         ('Zd', 306): 'reappearing', ('Kb', 325): 'the jump', ('Kb', 329): 'the jump', ('Pp', 297): 'alone',
         ('Pp', 299): 'alone', ('Pp', 298): "with Nana (Popo's hits)", ('Pp', 300): "with Nana (Popo's hits)"}
for _base in 297, 306:  # G&W's nine, on the ground and in the air.
    PARTS |= {('Gw', _base + i): f'#{i + 1}' for i in range(9)}
for _base in 303, 312:
    for _i, _swing in enumerate(('1', '2 up', '2', '3 up', '3', '3 down', '4 up', '4', '4 down')):
        PARTS |= {('Ms', _base + _i): 'swing ' + _swing, ('Fe', _base + _i): 'swing ' + _swing}


def _speed(offset, scale, speeds):
    """Damage that goes by speed: scale * (offset + speed), whole numbers, at each (label, speed)."""
    return [(label, int(scale * (offset + speed))) for label, speed in speeds]


# Damage the move's own code sets, as (what to call it, damage) and which hitboxes if it isn't all of them, from the
# attributes it uses: Green Missile 5 + 0.2333 a frame, Skull Bash 4 + 0.2778 (Pichu's 0.1944), let go at one frame over
# 90 (180), the uncharged sword specials' 7 and 6, Rollout's 3 * (2 + speed) from 2 up to a full charge's 4.2 and Egg
# Roll's 3 * (1.5 + speed) up to 2. The rolls only set their first hitbox's (ftPr_SpecialS_8013D8E4 and
# ftYs_SpecialSLoop_0_Anim), so the others always do what their script says.
ROLLOUT = _speed(2, 3, [('air, slowest that hits', 2), ('air, full charge', 4.2)])
ROLLOUT_GROUND = [('ground, outside', None, (1, 2)), ('ground, middle at full charge', _speed(2, 3, [('', 4.2)])[0][1], (0,))]
EGG_ROLL = [('front', None, (1,)), *((*one, (0,)) for one in _speed(1.5, 3, [('the egg, half speed', 1), ('the egg, full speed', 2)]))]
CODED = {('Lg', 299): [('uncharged', 5), ('full charge', 26)], ('Lg', 305): [('uncharged', 5), ('full charge', 26)],
         ('Pk', 299): [('uncharged', 4), ('full charge', 29)], ('Pk', 304): [('uncharged', 4), ('full charge', 29)],
         ('Pc', 299): [('uncharged', 4), ('full charge', 39)], ('Pc', 304): [('uncharged', 4), ('full charge', 39)],
         ('Ms', 297): [('uncharged', 7)], ('Ms', 301): [('uncharged', 7)],
         ('Fe', 297): [('uncharged', 6)], ('Fe', 301): [('uncharged', 6)],
         ('Pr', 304): ROLLOUT_GROUND, ('Pr', 312): ROLLOUT, ('Ys', 302): EGG_ROLL, ('Ys', 307): EGG_ROLL}
# Hitboxes that are items: (article, state script, slot, what to call it, the damages its code sets).
ITEMS = {
    'Mr': [(0, 0, 'N', '', None)], 'Lg': [(0, 0, 'N', '', None)], 'Dr': [(1, 0, 'N', '', None)],
    'Fx': [(2, 0, 'S', 'ground', None), (2, 1, 'S', 'air', None)],
    'Fc': [(0, 0, 'N', '', None), (3, 0, 'S', 'ground', None), (3, 1, 'S', 'air', None)],
    'Kb': [(0, 0, 'Hi', 'beam', None)], 'Kp': [(0, 0, 'N', '', None)],
    'Lk': [(3, 0, 'N', '', [('uncharged', 5), ('full charge', 18)]), (1, 0, 'S', 'going out', None), (1, 1, 'S', 'slowing', None),
           (1, 2, 'S', 'coming back', None), (0, 1, 'Lw', 'thrown', None), (0, 2, 'Lw', 'explosion', None)],
    'Cl': [(3, 0, 'N', '', [('uncharged', 8), ('full charge', 15)]), (1, 0, 'S', 'going out', None), (1, 1, 'S', 'slowing', None),
           (1, 2, 'S', 'coming back', None), (0, 1, 'Lw', 'thrown', None), (0, 2, 'Lw', 'explosion', None)],
    'Sk': [(0, 0, 'N', '', None), (2, 0, 'Hi', '', None)],
    'Ns': [(8, 0, 'N', '', [('full charge', 36)]), (0, 0, 'S', 'spark', None), (1, 0, 'S', 'pillar', None),
           (3, 0, 'Hi', 'the ball', None), (4, 0, 'Hi', 'the tail', None)],
    'Pe': [(4, 0, 'N', 'spores', None), (0, 0, 'S', 'tilted', None), (0, 1, 'S', 'smashed', None),
           (1, 2, 'Lw', '', [('most faces', 2), ('winking', 6), ('dot eyes', 12), ('stitch face', 30)])],
    'Pk': [(1, 0, 'N', 'in the air', None), (2, 0, 'N', 'along the ground', None),
           (0, 0, 'Lw', 'bolt', None)],
    'Pc': [(1, 0, 'N', 'in the air', None), (2, 0, 'N', 'along the ground', None),
           (0, 0, 'Lw', 'bolt', None)],
    'Ss': [*((1, n, 'N', 'full charge' if n == 8 else f'charge {n} of 8', None) for n in range(1, 9)),
           (2, 0, 'S', 'homing', None), (2, 1, 'S', 'super', None), (0, 0, 'Lw', '', None)],
    'Ys': [(0, 0, 'Hi', 'the egg', None), (0, 1, 'Hi', 'the egg bursting', None), (1, 0, 'Lw', 'stars', None)],
    'Mt': [(1, n, 'N', 'full charge' if n == 8 else f'charge {n} of 8', None) for n in range(1, 9)],
    'Gw': [(8, 0, 'N', 'sausage', None)],
    'Zd': [(1, 0, 'S', '', [('full charge', 13)])]}


class Common:
    """PlCo.dat's numbers for hits."""

    def __init__(self, iso):
        body, roots = f.archive(f.read_file(iso, 'PlCo.dat'))
        at = f.u32(body, roots['ftLoadCommonData'])
        get = lambda offset: f.f32(body, at + offset)  # noqa: E731
        self.weight_scale, self.weight_base, self.speed, self.cap = get(0xF4), get(0xF8), get(0x100), get(0x108)
        self.per_percent, self.per_damage, self.fixed_percent = get(0x110), get(0x114), get(0x118)
        self.scale, self.add, self.crouch = get(0x11C), get(0x120), get(0x124)
        self.air_angle, self.floor_angle, self.flat, self.steep = get(0x144), get(0x148), get(0x14C), get(0x150)
        self.tumble = get(0x160) / get(0x154)
        self.di, self.decay, self.tilt, self.asdi = get(0x1A8), get(0x204), get(0x4B0), get(0x4BC)
        self.into_floor, self.bounce = get(0x1E8), get(0x1EC)
        self.lag_most, self.lag_per_damage, self.lag_add = get(0x194), get(0x198), get(0x19C)
        self.lag_crouch, self.lag_electric = get(0x1A0), get(0x1A4)
        self.crouch_enter, self.crouch_exit, self.dash = get(0x90), get(0x94), get(0x3C)


def single(x):
    return struct.unpack('>f', struct.pack('>f', x))[0]


def knockback(c, hit, percent, weight, crouching=False):
    """ftColl_80079EA8, then ftCo_Damage_CalcKnockback's crouch. percent is before the hit. It rounds each step like the
    game's code does, a multiply and add together counting as one."""
    if hit.fixed:
        inner = single(c.fixed_percent * c.per_percent + single(c.per_damage * single(c.fixed_percent * hit.fixed)))
    else:
        after = int(percent) + hit.damage
        inner = single(c.per_percent * after + single(c.per_damage * (hit.damage * after)))
    w = single(weight * c.weight_scale)
    share = single(c.weight_base - single(single(w * c.weight_base) / single(1 + w)))
    kb = single(c.scale * single(share * inner) + c.add)
    kb = min(single(single(single(.01) * hit.growth) * kb + hit.base), c.cap)
    return single(kb * c.crouch) if crouching else kb


def hitlag(c, damage, element, crouching):
    """How many frames whoever's hit is frozen for (ftCommon_CalcHitlag)."""
    frames = int(int(single(damage * c.lag_per_damage + c.lag_add)) * (c.lag_electric if element == ELECTRIC else 1))
    return int(min(c.lag_most, int(single(frames * c.lag_crouch)) if crouching else frames))


def height(c, kb, angle, gravity, stick, cstick=None):
    """How far off the floor the first frame out of hitlag ends, 0 for a hit that leaves you standing on it. The stick
    does both the DI and the pull, unless the C-stick's held, which does the pull in its place."""
    if angle == 361:
        angle = 0 if kb < c.flat else min(c.floor_angle, c.floor_angle * (kb - c.flat) / (c.steep - c.flat) + 1)
    a = math.radians(angle)
    x, y = math.cos(a), math.sin(a)
    if y < 1e-6:  # It doesn't point off the floor.
        if kb < c.tumble:
            return 0
        if math.acos(max(-1, min(1, y))) > math.pi / 2 + c.into_floor:
            y *= -c.bounce
    speed = kb * c.speed
    x, y = x * speed, y * speed
    size, (sx, sy) = math.hypot(x, y), stick
    if size <= 0:
        return 0
    across = (x * sy - y * sx) / size
    a = math.atan2(y, x) + math.radians(c.di) * across * abs(across)
    if cstick:
        sx, sy = cstick
    pull = c.asdi * sy if math.hypot(sx, sy) >= c.tilt else 0
    return pull + max(0, size - c.decay) * math.sin(a) - gravity


DOWN = (0, -1)


def bad_sticks(c):
    """Every full tilt that holds a crouch, the highest first. Past 0.8 to the side it could dash."""
    grid = [(i / 80, j / 80) for i in range(-80, 81) for j in range(-80, 0) if i * i + j * j <= 6400]
    return sorted((s for s in grid if s[1] <= -c.crouch_exit and abs(s[0]) < c.dash and math.hypot(*s) >= FULL_TILT),
                  key=lambda s: (-s[1], s[0]))


def liftoff(c, angle, gravity, sticks):
    """The least knockback that takes you off the ground with the worst of `sticks`, None if none does."""
    least = None
    for stick in sticks:  # Most can't beat the worst so far, which takes one look.
        low, high = 0, c.cap if least is None else least - 1e-4
        if height(c, high, angle, gravity, stick) <= 0:
            continue
        while high - low > 1e-5:
            middle = (low + high) / 2
            low, high = (low, middle) if height(c, middle, angle, gravity, stick) > 0 else (middle, high)
        least = high
    return least


def first_percent(c, hit, weight, crouching, least):
    """The first percent the hit does at least this much knockback at."""
    if least is None or knockback(c, hit, MAX_PERCENT, weight, crouching) < least:
        return None
    if hit.fixed or not hit.growth:
        return 0
    # Knockback turned around, then the game's own rounding to settle which side of a whole percent it's on.
    share = c.weight_base - weight * c.weight_scale * c.weight_base / (1 + weight * c.weight_scale)
    after = ((least / (c.crouch if crouching else 1) - hit.base) / (.01 * hit.growth) - c.add) / (
        c.scale * share * (c.per_percent + c.per_damage * hit.damage))
    percent = min(MAX_PERCENT, max(0, math.ceil(after - hit.damage)))
    while percent and knockback(c, hit, percent - 1, weight, crouching) >= least:
        percent -= 1
    while knockback(c, hit, percent, weight, crouching) < least:
        percent += 1
    return percent


class Table:
    """Every hit and defender, worked out once."""
    COLUMNS = ('crouch_down', 'crouch_up', 'crouch_up_bad', 'stand_down', 'stand_up', 'stand_up_bad')

    def __init__(self, iso):
        self.common, self.lift, self.memo = Common(iso), {}, {}
        self.word = r.read_dol(iso)
        self.fighters = [r.Fighter(iso, self.word, kind) for kind in range(len(r.CAST))]
        self.sticks = bad_sticks(self.common)
        self.defenders = sorted((self.defender(fighter) for fighter in self.fighters if fighter.kind != NANA),
                                key=lambda d: (d.weight, d.name))
        self.rows = [row for fighter in sorted(self.fighters, key=lambda x: name(x.kind)) if fighter.kind != NANA
                     for row in self.attacker(fighter)]

    @staticmethod
    def defender(fighter):
        ft = next(o for n, o in f.archive(fighter.archive)[1].items() if n.startswith('ftData'))
        at = f.u32(fighter.body, ft)
        return Defender(fighter.kind, name(fighter.kind), f.f32(fighter.body, at + 0x88), f.f32(fighter.body, at + 0x5C))

    def percents(self, hit, defender, crouching):
        """(down, up with down DI, up with bad DI)."""
        key = hit, defender.kind, crouching
        if key not in self.memo:
            lifts = []
            for which, sticks in enumerate(([DOWN], self.sticks)):
                at = hit.angle, defender.gravity, which
                if at not in self.lift:
                    self.lift[at] = liftoff(self.common, hit.angle, defender.gravity, sticks)
                lifts.append(self.lift[at])
            self.memo[key] = tuple(first_percent(self.common, hit, defender.weight, crouching, least)
                                   for least in (self.common.tumble, *lifts))
        return self.memo[key]

    def result(self, hit):
        return tuple(self.percents(hit, d, crouching) for crouching in (True, False) for d in self.defenders)

    def cells(self, row, defender, crouching):
        """The spreadsheet's two cells, down DI's and bad DI's."""
        down, *ups = self.percents(row.hit, defender, crouching)
        unsure = '*' if hitlag(self.common, row.hit.damage, row.element, crouching) >= ECB_LOCK else ''
        return [cell(down, up) + unsure for up in ups]

    # The rows.
    def attacker(self, fighter):
        prefix, rows = fighter.prefix, []
        names = {}
        for action, (script_name, _, script) in enumerate(fighter.actions[:480]):
            if script and script_name:
                names.setdefault(script_name, []).append(action)
        for script_name, label in COMMON:
            for action in names.get(script_name, ()):
                called = RENAMED.get((prefix, action), label)
                if called:
                    rows += self.scripted(fighter, action, called)
        rows = drop_same_angles(rows)
        for slot, (index, button) in SLOTS.items():
            special, parts = SPECIALS[prefix][index], {}
            for air in '', 'Air':
                for script_name, actions in names.items():
                    if not is_special(script_name, air, slot):
                        continue
                    for action in actions:
                        part = PARTS.get((prefix, action), '')
                        if part is not None:
                            for more, damage, *only in CODED.get((prefix, action), [('', None)]):
                                found = self.scripted(fighter, action, ', '.join(filter(None, (part, more))), damage, *only)
                                parts.setdefault(', '.join(filter(None, (part, more))), {}).setdefault(air, []).extend(found)
            for part, sides in parts.items():
                rows += named(special, button, part, sides)
            for article, state, item_slot, part, damages in ITEMS.get(prefix, ()):
                if item_slot == slot:
                    for more, damage in damages or [('', None)]:
                        label = ', '.join(filter(None, (part, more)))
                        rows += [row._replace(move=f'{special} ({button})' + (f', {label}' if label else ''))
                                 for row in self.item(fighter, article, state, damage)]
        if fighter.kind == POPO:  # What only Nana's scripts have: her side of the two they do together.
            nana = self.fighters[NANA]
            for action, move in (313, "Squall Hammer (side-B), with Nana (Nana's hits)"), (316, 'Belay (up-B), Nana'):
                rows += [row._replace(attacker=name(POPO)) for row in self.scripted(nana, action, move)]
        return rows

    def scripted(self, fighter, action, move, damage=None, only=None):
        script = fighter.actions[action][2]
        source = self.fighters[POPO] if fighter.kind == NANA else fighter
        try:
            length = source.length(action)
        except struct.error:
            length = 0
        found = [box for box in boxes(fighter.body, script, length) if only is None or box.id in only]
        if damage is not None:
            found = [box._replace(hit=box.hit._replace(damage=damage)) for box in found]
        states = sorted({s for s, a in fighter.states.items() if a == action} |
                        {s for s in range(r.FIRST_SPECIAL) if r.Fighter.common(self.word, s) == action})
        return self.grouped(fighter, move, found, states, action, None)

    def item(self, fighter, article, state, damage):
        at = fighter.article(article)
        script = f.u32(fighter.body, f.u32(fighter.body, at + 0x0C) + 0x10 * state + 0x0C)
        found = item_boxes(fighter.body, script)
        if damage is not None:
            found = [box._replace(hit=box.hit._replace(damage=damage)) for box in found]
        return self.grouped(fighter, '', found, [], None, (article, state))

    def grouped(self, fighter, move, found, states, action, item):
        """The script's hits, the ones that do the same thing together, as rows with names."""
        groups = {}
        for box in found:
            if box.element in SKIPPED or not (box.hit.growth or box.hit.base):
                continue
            groups.setdefault((box.hit.damage, box.element == ELECTRIC, self.result(box.hit)), []).append(box)
        out = []
        for group in groups.values():
            frames = tuple(sorted({(b.first, b.last) for b in group}))
            out.append(Row(name(fighter.kind), fighter.kind, move, '', group[0].hit, group[0].element, frames,
                           tuple(sorted({b.id for b in group})), tuple(states), (action,) if action is not None else (), item))
        out.sort(key=lambda row: (row.frames[0][0], -row.hit.damage))
        return label_rows(out, tipper=fighter.prefix == 'Ms' and move in MARTH_TIPPERS)


MARTH_TIPPERS = {label for _, label in COMMON if label.startswith(('Jab', 'Dash', 'Forward', 'Up', 'Down', 'Back'))}


def name(kind):
    return 'Ice Climbers' if kind == POPO else r.CAST[kind][1]


def is_special(script_name, air, slot):
    """Whether a script is that special's, on the ground or in the air. Mario's side-B puts the Air last."""
    if script_name == 'SpecialSAir':
        script_name = 'SpecialAirS'
    start = 'Special' + air + slot
    if not script_name.startswith(start) or (slot == 'S' and script_name[len(start):][:1].islower()):
        return False
    return True


def boxes(body, p, length):
    """The script's hits on someone on the ground. Frames are r.walk's. A state that holds its last frame, like Bowser
    Bomb's fall, puts its hitbox out as the animation ends."""
    frame, early, loops, calls, live, out = 0, 1, [], [], {}, []

    def close(which):
        if which in live:
            start, made, ground = live.pop(which)
            if ground and (frame > start or start == length):
                out.append(made._replace(first=max(1, int(start)), last=max(1, int(start), int(frame) - 1)))

    for _ in range(6000):
        word = f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0 or length and frame > length:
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
        elif op == 11:
            made, ground = hitbox([f.u32(body, p + 4 * i) for i in range(5)], 0x3FF)
            close(made.id)
            only_grabbed, only_thrown = word >> 19 & 1, f.u32(body, p + 12) >> 3 & 1
            live[made.id] = frame, made, ground and not only_grabbed and not only_thrown
        elif op == 12:
            which = word >> 23 & 7
            if which in live:
                _, made, ground = live[which]
                close(which)
                live[which] = frame, made._replace(hit=made.hit._replace(damage=word & 0x7FFFFF)), ground
        elif op == 15:
            close(low)
        elif op == 16:
            for which in list(live):
                close(which)
        p += 4 * (r.WORDS[op - 10] if op >= 10 else 1)
    frame = max(length, frame + 1)
    for which in list(live):
        close(which)
    return out


def item_boxes(body, p):
    """An item script's hits. Items share the hitbox command, but theirs is 6 words (it_803F22A8)."""
    frame, out = 0, []
    for _ in range(300):
        word = f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0:
            break
        if op in (1, 2):
            frame = frame + low if op == 1 else max(frame, low)
        elif op == 5:  # Nothing here calls another script.
            break
        elif op == 11:
            made, ground = hitbox([f.u32(body, p + 4 * i) for i in range(5)], 0x1FFF)
            if ground:
                out.append(made._replace(first=frame + 1, last=frame + 1))
        p += 4 * {10: 6, 11: 6, 16: 3}.get(op, 1)
    return out


def hitbox(words, damage):
    hit = Hit(words[0] & damage, words[3] >> 23, words[3] >> 14 & 511, words[4] >> 23, words[3] >> 5 & 511)
    return Box(words[0] >> 23 & 7, 0, 0, hit, words[4] >> 18 & 31), bool(words[4] >> 1 & 1)


def label_rows(rows, tipper):
    """Name each of a move's hits: how strong it is among the ones out with it, its damage and its frames."""
    together = lambda a, b: any(x[0] <= y[1] and y[0] <= x[1] for x in a.frames for y in b.frames)  # noqa: E731
    out = []
    for row in rows:
        damages = [other.hit.damage for other in rows if together(row, other)]
        tag = ''
        if max(damages) > min(damages):
            tag = 'strong' if row.hit.damage == max(damages) else 'weak' if row.hit.damage == min(damages) else 'mid'
            if tipper and tag == 'strong':
                tag = 'tipper'
        elif any(other.hit.damage > row.hit.damage and other.frames[-1][1] + 1 == row.frames[0][0] for other in rows):
            tag = 'late'
        out.append((row, tag))
    seen = {}
    for row, tag in out:
        seen[tag, row.hit.damage, row.frames] = seen.get((tag, row.hit.damage, row.frames), 0) + 1
    named_rows = []
    for row, tag in out:
        angle = f', {row.hit.angle}°' if seen[tag, row.hit.damage, row.frames] > 1 else ''
        if angle and row.hit.angle == 361:
            angle = ', 44°'
        text = f'{tag} {row.hit.damage}%{angle}'.strip()
        named_rows.append(row._replace(label=text + ('' if row.item else f' ({frame_text(row.frames)})')))
    texts = [row.label for row in named_rows]
    return [row._replace(label=f'{row.label} [{", ".join("#%d" % b for b in row.boxes)}]') if texts.count(row.label) > 1 else row
            for row in named_rows]


def frame_text(frames):
    merged = []
    for first, last in frames:
        if merged and first <= merged[-1][1]:
            merged[-1][1] = max(last, merged[-1][1])
        else:
            merged.append([first, last])
    if len(merged) > 3:
        return f'{len(merged)} hits, frames {merged[0][0]}-{merged[-1][1]}'
    text = ', '.join(str(a) if a == b else f'{a}-{b}' for a, b in merged)
    return ('frame ' if text.isdigit() else 'frames ') + text


def drop_same_angles(rows):
    """Leave out the angled forward tilts and smashes that do what the straight one does."""
    straight = {move: {(row.hit, row.frames) for row in rows if row.move == move} for move in ANGLED}
    out = []
    for row in rows:
        base = row.move.split(' (')[0]
        if base in ANGLED and row.move != base and straight[base] == {(o.hit, o.frames) for o in rows if o.move == row.move}:
            continue
        out.append(row)
    return out


def named(special, button, part, sides):
    """A special's rows, once if it's the same on the ground and in the air."""
    title = f'{special} ({button})' + (f', {part}' if part else '')
    ground, air = unique(sides.get('', [])), unique(sides.get('Air', []))
    same = {row.hit for row in ground} == {row.hit for row in air}
    if ground and air and not same:
        return [row._replace(move=f'{title}, {side}') for side, rows in (('ground', ground), ('air', air)) for row in rows]
    if ground and air:
        states, actions = ({x for row in ground + air for x in getattr(row, key)} for key in ('states', 'actions'))
        ground = [row._replace(states=tuple(sorted(states)), actions=tuple(sorted(actions))) for row in ground]
    return [row._replace(move=title) for row in ground or air]


def unique(rows):
    """Rows that say the same thing once: Rest facing left and right, Yoshi's and Puff's two loops."""
    out = {}
    for row in rows:
        old = out.get((row.label, row.hit))
        out[row.label, row.hit] = old._replace(states=tuple(sorted({*old.states, *row.states})),
                                               actions=tuple(sorted({*old.actions, *row.actions}))) if old else row
    return list(out.values())


def cell(down, up):
    if down is None and up is None:
        return 'never'
    return ' / '.join('never' if v is None else str(v) for v in (down, up))


# What --write makes.
LEVELS = [(0, 'F4B6B0', 'already at 0%'), (1, 'F9CFC4', '1-29%'), (30, 'FCE8B2', '30-59%'), (60, 'E3EFC1', '60-99%'),
          (100, 'BFE3C0', '100-199%'), (200, '9FD3B4', '200% and up, or never')]


def fill_color(down, up):
    stops = min(v for v in (down, up, 10 ** 6) if v is not None)
    return next(color for least, color, _ in reversed(LEVELS) if stops >= least)


def spreadsheet(table, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    book, plain, bold = Workbook(), Font(name='Arial', size=10), Font(name='Arial', size=10, bold=True)
    head, white = PatternFill('solid', start_color='1F2A44'), Font(name='Arial', size=10, bold=True, color='FFFFFF')
    fills = {color: PatternFill('solid', start_color=color) for _, color, _ in LEVELS}
    middle, left = Alignment(horizontal='center', vertical='center'), Alignment(vertical='center')
    wrap = Alignment(horizontal='center', vertical='center', wrap_text=True)
    edge, line = Side(style='thin', color='7F8796'), Side(style='hair', color='B8BEC9')
    pair = Border(left=edge, bottom=line), Border(bottom=line)
    top = Border(left=edge, bottom=line, top=edge), Border(bottom=line, top=edge)
    for title, crouching in ('Crouching', True), ('Not crouching', False):
        sheet = book.active if crouching else book.create_sheet()
        sheet.title = title
        header = ['Attacker', 'Move', 'Hit'] + [f'vs {d.name} w/ {di} DI' for d in table.defenders for di in ('Down', 'Bad')]
        for column, text in enumerate(header, 1):
            c = sheet.cell(1, column, text)
            c.font, c.fill, c.alignment = white, head, wrap
        for number, row in enumerate(table.rows, 2):
            starts = row.attacker != table.rows[number - 3].attacker if number > 2 else True
            for column, text in enumerate((row.attacker, row.move, row.label), 1):
                c = sheet.cell(number, column, text)
                c.font, c.alignment, c.border = bold if column == 1 else plain, left, (top if starts else pair)[1]
            for at, defender in enumerate(table.defenders):
                down, *ups = table.percents(row.hit, defender, crouching)
                for which, (lift, text) in enumerate(zip(ups, table.cells(row, defender, crouching))):
                    c = sheet.cell(number, 4 + 2 * at + which, text)
                    popped = lift is not None and (down is None or lift < down)
                    c.font, c.alignment, c.number_format = bold if popped else plain, middle, '@'
                    c.fill, c.border = fills[fill_color(down, lift)], (top if starts else pair)[which]
        sheet.freeze_panes = 'D2'
        sheet.auto_filter.ref = f'A1:{get_column_letter(len(header))}{len(table.rows) + 1}'
        sheet.row_dimensions[1].height = 44
        for column, width in enumerate([17, 42, 36] + [13] * (len(header) - 3), 1):
            sheet.column_dimensions[get_column_letter(column)].width = width
        sheet.sheet_view.zoomScale = 90
    sheet = book.create_sheet('How to read it')
    sheet.column_dimensions['A'].width, sheet.column_dimensions['B'].width = 24, 110
    lines = [('The two numbers', 'Knocked down from / knocked up from, in percent before the hit. "65 / 139" means you stay on your feet '
              'under 65%, get knocked down from 65% (you can tech), and get knocked up into the air from 139%.'),
             ('never', f'It doesn\'t happen by {MAX_PERCENT}%. A lone "never" means neither one does.'),
             ('Bold', 'You\'re popped up before the hit is strong enough to knock you down, so there\'s no floor tech in between.'),
             ('*', f'The hit freezes you for {ECB_LOCK} frames or more, and may knock you up sooner than it says. CROUCH-CANCEL.md says why.'),
             ('Down DI', 'The left stick held straight down, all the way.'),
             ('Bad DI', 'The worst full tilt that still holds a crouch, usually down and toward the attacker, about 39° below horizontal.'),
             ('Crouching tab', 'You\'re in the crouch when the hit lands, which cuts its knockback by a third.'),
             ('Not crouching tab', 'You\'re standing on the ground in anything else, with the stick held the same two ways.'),
             ('Hits', 'Fresh (not stale), uncharged unless it says so. Frames count from the start of that part of the move.'),
             ('Order', 'The characters go from lightest to heaviest.'),
             ('More', 'CROUCH-CANCEL.md, in the folder above. Made by scripts/crouch_cancel.py --write from the game\'s own data.')]
    for number, (key, text) in enumerate(lines, 1):
        for column, value in (1, key), (2, text):
            c = sheet.cell(number, column, value)
            c.font, c.alignment = bold if column == 1 else plain, Alignment(vertical='top', wrap_text=True)
    sheet.cell(len(lines) + 2, 1, 'Colors').font = bold
    sheet.cell(len(lines) + 2, 2, 'The percent you stop staying on your feet').font = plain
    for number, (_, color, text) in enumerate(LEVELS, len(lines) + 3):
        sheet.cell(number, 1).fill = fills[color]
        sheet.cell(number, 2, text).font = plain
    book.save(path)


def data_file(table, path):
    """The same table as numbers, one hit to a line, with what an event needs to know the hit when it sees it."""
    c = table.common
    head = {
        'about': 'Made by scripts/crouch_cancel.py --write. CROUCH-CANCEL.md says how to use it.',
        'columns': {'crouch_down': 'crouching: first percent it knocks you down', 'crouch_up': 'crouching: first percent it takes '
                    'you off the ground with down DI', 'crouch_up_bad': 'the same with bad DI', 'stand_down': 'not crouching',
                    'stand_up': 'not crouching', 'stand_up_bad': 'not crouching'},
        'hitlag': 'frames whoever is hit is frozen: [crouching, not]. From ecb_lock_frames up, the up percents may be too high.',
        'percent': f'before the hit; null is never, up to {MAX_PERCENT}. Each list is in the order of defenders.',
        'constants': {'tumble_knockback': round(c.tumble, 4), 'crouch_multiplier': round(c.crouch, 4), 'launch_speed': round(c.speed, 4),
                      'speed_decay': round(c.decay, 4), 'asdi_distance': c.asdi, 'asdi_min_tilt': round(c.tilt, 4),
                      'di_degrees': c.di, 'ecb_lock_frames': ECB_LOCK, 'crouch_enter_y': -c.crouch_enter, 'crouch_hold_y': -c.crouch_exit},
        'defenders': [{'kind': d.kind, 'name': d.name, 'weight': d.weight, 'gravity': round(d.gravity, 4)} for d in table.defenders]}
    lines = [json.dumps(head, indent=1, ensure_ascii=False)[:-2] + ',\n "hits": [']
    for number, row in enumerate(table.rows):
        entry = {'attacker': row.attacker, 'kind': row.kind, 'move': row.move, 'hit': row.label, 'states': row.states,
                 'actions': row.actions, 'item': row.item, 'boxes': row.boxes, 'frames': None if row.item else row.frames,
                 'damage': row.hit.damage, 'angle': row.hit.angle, 'growth': row.hit.growth, 'base': row.hit.base,
                 'set': row.hit.fixed, 'element': row.element,
                 'hitlag': [hitlag(c, row.hit.damage, row.element, crouching) for crouching in (True, False)]}
        both = [[table.percents(row.hit, d, crouching) for d in table.defenders] for crouching in (True, False)]
        for i, column in enumerate(Table.COLUMNS):
            entry[column] = [percents[i % 3] for percents in both[i // 3]]
        lines.append('  ' + json.dumps(entry, ensure_ascii=False, separators=(',', ':')) + (',' if number + 1 < len(table.rows) else ''))
    path.write_text('\n'.join(lines) + '\n ]\n}\n', encoding='utf-8', newline='\n')


def main():
    args, options = sys.argv[1:], {}
    for option in '--vs', '--from':
        if option in args:
            at = args.index(option)
            options[option] = args[at + 1].lower()
            del args[at:at + 2]
    path = next((a for a in args if a.lower().endswith('.iso')), ROOT / 'melee.iso')
    with open(path, 'rb') as iso:
        table = Table(iso)
    if '--write' in args:
        OUT.mkdir(parents=True, exist_ok=True)
        spreadsheet(table, OUT / 'crouch-cancel.xlsx')
        data_file(table, OUT / 'crouch-cancel.json')
        print(f'{len(table.rows)} hits against {len(table.defenders)} defenders in {OUT}')
        return
    defender = next(d for d in table.defenders if d.name.lower() == options.get('--vs', 'fox'))
    print(f'vs {defender.name}, {"not " if "--standing" in args else ""}crouching: down DI, then bad DI')
    for row in table.rows:
        if options.get('--from', row.attacker.lower()) == row.attacker.lower():
            down, up, bad = table.percents(row.hit, defender, '--standing' not in args)
            print(f'{row.attacker:<16} {row.move:<46} {row.label:<44} {cell(down, up):<14} {cell(down, bad)}')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
