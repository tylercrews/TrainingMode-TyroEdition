"""Print, and with --write regenerate, the Up-B Overlay B0XX Gecko codes' shapes
from a vanilla Melee ISO.

Each code draws what the Up-B Sweetspot event's B0XX Angles setting does
(src/upbsweetspot.c), fixed for its character instead of read live. The event's
line guides are here too, worked out apart from the C that draws them
(src/upb_guides.h), for the tests to check it against. Until T14 they had codes
of their own, which the Recovery Sweetspots codes replaced
(scripts/build_recovery_sweetspots_gecko.py, which gets Fox's and Falco's
Landing Line from here).

- Target: where the fighter is when the ledge sits in the middle of its
  ledge-grab box. Out from the ledge by half of (ECB front + ledge snap x),
  down by ledge snap y (FtCollDesc 0x10 and 0x14). The event reads the ECB
  live on the angel platform; here it is ECB_FRONT. A white X.
- Snap: the top of the box, ledge snap height / 2 (FtCollDesc 0x18) above the
  X. The game checks the box only while you move down, and grabs as soon as the
  ledge is in it, so an up-B coming down grabs there. A white bar, for the
  aimed up-Bs.
- Aimed up-Bs (Fox, Falco, Sheik, Zelda, Mewtwo, Pikachu, Pichu): a ring around
  the target at the travel distance, from the special attributes the event's
  AimedDistance reads. It's the offstage half, except for the UNDER_STAGE
  characters, who can up-B from under the stage: theirs carries on under it
  to 2/3 of a circle, and a little way over it past straight up
  (OVER_STAGE_ARC). The ring leaves out the angles the stick can't aim, a
  gap either side of straight across, up and down (see STICK_UNITS), with a
  white tick at each straight one and a bit of ring through it. The teleports
  and Quick Attack go farther the more you tilt the stick, so they also get a
  dim edge at the least tilt that aims at each angle, and their white marks
  run between the two, with a bit of each through their ends. The quarter above
  the X and the mark straight above it, where the up-B comes down, go around
  the snap instead.
- B0XX codes, for the same seven: the white X and bar, and a dot where each of
  the B0XX's up-B angles (B0XX_PLAIN, B0XX_MOD_B, B0XX_MOD) sweetspots, from
  the snap for the ones that come down.
- Landing Line, for Fox and Falco: a pink line for the lowest they can up-B
  from and still land on the stage, for each angle up toward it and straight
  across. See LANDING_ECB.
- Path up-Bs (Mario, Dr. Mario, Luigi, Marth, Roy, Falcon, Ganondorf, Peach,
  Kirby, Samus): a blue dot where to up-B for the fastest grab, and a line to
  where the slower grab, falling back at the end, starts, and a dim one for
  holding the stick toward the stage. The numbers are UpB_Info's in the event.

Points are stored for the right ledge as (out from the ledge, up from it); the
code mirrors them for the left. They don't depend on the stage, so one table
covers all six legal stages.

Usage: python -I scripts/upb_overlay_numbers.py [path/to/melee.iso] [--write]
       --write rewrites slippi-gecko-codes/up-b-overlay/*.asm.
"""
from collections import namedtuple
import importlib.util
import math
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'slippi-gecko-codes/up-b-overlay'
_spec = importlib.util.spec_from_file_location('dj_platforms', ROOT / 'scripts/sweetspot_dj_platforms.py')
_dj = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_dj)
f32, read_file, roots = _dj.f32, _dj.read_file, _dj.roots

BLUE, DIM_BLUE, WHITE, PINK = 0x30C8FFFF, 0x1C6C94FF, 0xFFFFFFFF, 0xFF60E0FF
GAP_FILL = 0x40000040  # GAP_FILL_COLOR in the event: faint red, premultiplied, a quarter opaque
# Line widths and point size in sixths of a pixel, as the event draws them.
ARC_WIDTH, LINE_WIDTH, DOT_SIZE = 10, 12, 42
ARC_STEP = 4        # ARC_STEP in the event: degrees of ring per line
B0XX_DOT_SIZE = 30  # B0XX_DOT_SIZE in the event
TARGET_SIZE = 2.5   # half the X's width
GAP_FILL_CLEAR = 2    # GAP_FILL_CLEAR in the event: degrees left clear beside each straight direction

# Slug, name, internal kind (FTKIND), DAT, ECB front.
#
# ECB front: how far the ECB reaches toward the ledge standing on the
# platform. RebirthWait plays Wait1; mpColl_LoadECB_JObj spans six joints,
# centers the ECB when it's narrower than 10, and keeps each side at least 2
# out. Averaged over Wait1's loop, with the skeleton posed from the ISO's
# animation (see notes/UPB-SWEETSPOT-RESEARCH.md).
CHARACTERS = [
    ('fox', 'Fox', 1, 'PlFx.dat', 2.00),
    ('falco', 'Falco', 22, 'PlFc.dat', 2.30),
    ('marth', 'Marth', 18, 'PlMs.dat', 2.00),
    ('sheik', 'Sheik', 7, 'PlSk.dat', 3.07),
    ('falcon', 'Captain Falcon', 2, 'PlCa.dat', 4.07),
    ('peach', 'Peach', 9, 'PlPe.dat', 2.00),
    ('pikachu', 'Pikachu', 12, 'PlPk.dat', 2.00),
    ('samus', 'Samus', 13, 'PlSs.dat', 2.03),
    ('luigi', 'Luigi', 17, 'PlLg.dat', 2.36),
    ('mario', 'Mario', 0, 'PlMr.dat', 2.15),
    ('drmario', 'Dr. Mario', 21, 'PlDr.dat', 2.14),
    ('ganondorf', 'Ganondorf', 25, 'PlGn.dat', 5.67),
    ('mewtwo', 'Mewtwo', 16, 'PlMt.dat', 3.14),
    ('zelda', 'Zelda', 19, 'PlZd.dat', 2.00),
    ('roy', 'Roy', 26, 'PlFe.dat', 2.21),
    ('pichu', 'Pichu', 23, 'PlPc.dat', 2.00),
    ('kirby', 'Kirby', 4, 'PlKb.dat', 2.00),
]
# The B0XX codes' hooks: seven of StartMelee's unconditional instructions that
# aren't branches, with no float register live across them, so they can all run
# together, alongside Slippi's own StartMelee hooks (8016E748, 8016E74C,
# 8016E904) and the other codes in slippi-gecko-codes. They run before it loads
# the stage.
B0XX_HOOKS = {
    'fox': (0x8016E7D8, 'li r3, 31'),
    'falco': (0x8016E7D0, 'li r3, 0'),
    'sheik': (0x8016E7BC, 'mr r3, r31'),
    'zelda': (0x8016E7B0, 'li r3, 70'),
    'mewtwo': (0x8016E76C, 'li r3, 1'),
    'pikachu': (0x8016E764, 'addi r3, r3, 22356'),
    'pichu': (0x8016E760, 'lis r3, -32734'),
}
Code = namedtuple('Code', 'key slug name kind dat hook original ecb')
CODES = [Code(f'{slug}-b0xx', slug, name, kind, dat, *B0XX_HOOKS[slug], ecb)
         for slug, name, kind, dat, ecb in CHARACTERS if slug in B0XX_HOOKS]

# Aimed up-Bs. Fox and Falco: travel speed 0x74 for 0x68 frames, slowing by
# 0x78 a frame from frame 0x70. The rest: (frames, speed per tilt, base
# speed, least tilt), from TravelFrames, TravelSpeed and AimedThreshold.
SPACIES = ('fox', 'falco')
# 2/3 of a ring, on under the stage, stopping 30 degrees short of level so it
# doesn't stick up into it, and on past straight up over the stage to 2 short
# of 45 degrees past it, as the event gives Fox and Falco (UpB_Span).
UNDER_STAGE = ('fox', 'falco')
TWO_ZIPS = ('pikachu', 'pichu')  # Quick Attack's second line (DrawTwoZips in the event)
UNDER_STAGE_SWEEP = 240   # as in the event
OVER_STAGE_ARC = 43       # as in the event
LEVEL_TICK = 6      # LEVEL_TICK in the event: half a tick's length
STRAIGHT_ARC = 2    # STRAIGHT_ARC in the event: degrees of ring either side of a straight mark
# The Landing Line: Fox's and Falco's ECB at the end of the travel, (bottom
# above their position, height of the sides), as LandingECB in the event. From
# posing SpecialHi with XRotN pitched to the travel angle, the way
# ftFox_SpecialHi_RotateModel turns it, over the travel's last 5 frames: the
# bottom is 1.9 to 2.9 for Fox and 2.2 to 3.4 for Falco across the angles, and
# the sides sit at the game's 2-unit minimum (ECB_MIN_SIDE) from about 60
# degrees up, where they're what clips the corner. To clear the corner, the
# travel has to cross the ledge's x with the position this far above it (a
# negative is below), `rise` degrees above level toward the stage:
# max(-bottom, 2 tan(rise) - side). That's within 0.3 (Fox) and 0.6 (Falco)
# of what each angle's own ECB gives. See notes/UPB-SWEETSPOT-RESEARCH.md.
LANDING_ECB = {'fox': (2.2, 6.8), 'falco': (2.5, 7.6)}
ECB_MIN_SIDE = 2
# The stick the aimed up-Bs read (input.lstick): 80ths of full tilt inside a
# circle of radius 80 (gmmain.c's pad clamp), with an axis at or under its
# deadzone (PlCo.dat ftLoadCommonData 0x0 across, 0x4 up, both 0.28) read as
# 0 by Fighter_procInput. A tilted axis reads at least 23/80, so the shallowest
# angle off straight is atan(23 / 76), 16.84 degrees: 76 is the most the other
# axis can read with 23 inside the circle.
STICK_UNITS = 80
# The B0XX's up-B sticks for one quadrant, in 80ths (toward the stage, up), as
# HayBox's Melee mode gives them, "up to date with B0XX V3 specifications"
# (src/modes/Melee20Button.cpp). Mod X and Mod Y on a diagonal, alone and with
# C-Down, C-Left, C-Up or C-Right, step from 23 degrees to 67, 4.4 apart, and
# holding B too gives the same angles longer. Mod Y with B across is full.
B0XX_PLAIN = ((80, 0), (0, 80), (56, 56))
B0XX_MOD_B = ((53, 0), (0, 43), (73, 31), (70, 36), (68, 42), (59, 43), (51, 43),    # Mod X + B
              (80, 0), (0, 59), (31, 73), (36, 70), (42, 68), (47, 64), (47, 57))    # Mod Y + B
B0XX_MOD = ((53, 0), (0, 43), (59, 25), (56, 29), (63, 39), (56, 41), (49, 42),      # Mod X
            (27, 0), (0, 59), (25, 59), (29, 56), (39, 63), (41, 56), (51, 61))      # Mod Y
# Spots closer than this are the same dot: holding B moves Fox's and Falco's
# under half a degree, since their travel doesn't depend on tilt.
B0XX_SAME_SPOT = 1.0
TRAVEL = {
    'sheik': (0x38, 0x44, 0x48, 0x40),
    'zelda': (0x48, 0x54, 0x58, 0x50),
    'mewtwo': (0x50, 0x5C, 0x60, 0x58),
    'pikachu': (0x60, 0x90, 0x94, 0x8C),
    'pichu': (0x60, 0x90, 0x94, 0x8C),
}

def fighter(dat):
    """Special attribute readers and the ledge snap x, y and height."""
    body, found = roots(dat)
    ft = next(at for name, at in found.items() if name.startswith('ftData'))
    special, coll = (struct.unpack_from('>I', body, ft + at)[0] for at in (0x4, 0x44))
    attr_f = lambda at: struct.unpack_from('>f', body, special + at)[0]
    attr_i = lambda at: struct.unpack_from('>i', body, special + at)[0]
    snap_x, snap_y, snap_h = struct.unpack_from('>3f', body, coll + 0x10)
    return attr_f, attr_i, snap_x, snap_y, snap_h


def spacie_distance(attr_f):
    speed, slow, distance = f32(attr_f(0x74)), f32(attr_f(0x78)), 0.0
    frames, slow_from = int(attr_f(0x68)), int(attr_f(0x70))
    for frame in range(1, frames + 1):
        if frame >= slow_from:
            speed = f32(speed - slow)
        distance = f32(distance + speed)
    return distance


def deadzones(iso):
    """The stick deadzones across and up, from PlCo.dat."""
    body, found = roots(read_file(iso, 'PlCo.dat'))
    data = struct.unpack_from('>I', body, found['ftLoadCommonData'])[0]
    return struct.unpack_from('>2f', body, data)


def least_axis(deadzone):
    """The least an axis reads once it isn't 0, in 80ths: the step past the deadzone."""
    return int(f32(f32(deadzone) * STICK_UNITS + 1))


def gap(least):
    """Degrees from straight to the shallowest angle the stick aims, when the
    axis across straight reads `least` and the other as much as the circle allows."""
    return math.degrees(math.atan2(least, int(math.sqrt(STICK_UNITS ** 2 - least ** 2))))


def stick(across, up):
    """The stick from its deadzones: the least each axis reads (across, up),
    and the gaps beside straight across and straight up, in degrees."""
    least = (least_axis(across), least_axis(up))
    return {'least': least, 'gaps': (gap(least[1]), gap(least[0]))}


def ring_span(slug):
    """(top, bottom): how far round the ring goes, in ring angles, as UpB_Span
    in the event: 90 is straight above the target, 0 straight out, -90 below."""
    if slug in UNDER_STAGE:
        return 90 + OVER_STAGE_ARC, 90 - UNDER_STAGE_SWEEP
    return 90, -90


def upright(straight):
    return straight in (90, -90)


def ring_arcs(span, gaps):
    """Each stretch of a ring the stick can aim at, as (from, to) ring angles,
    within the span. Each quarter between straight directions loses a gap at
    both ends."""
    level_gap, upright_gap = gaps
    gap = lambda straight: upright_gap if upright(straight) else level_gap
    top, bottom = span
    arcs = []
    for straight in (180, 90, 0, -90):
        if straight <= bottom:
            break
        start = min(straight - gap(straight), top)
        end = max(straight - 90 + gap(straight - 90), bottom)
        if start > end:
            arcs.append((start, end))
    return arcs


def straights(span):
    """The straight directions on a ring, as ring angles."""
    top, bottom = span
    return [angle for angle in (90, 0, -90, -180) if bottom <= angle <= top]


def gap_fill(span, gaps, full, target, snap):
    """Fox's and Falco's gap fill, as GapFill draws it in the event: a quad
    strip over each side of each gap beside a straight direction, inside the
    span, from GAP_FILL_CLEAR degrees off straight to the gap's edge, ARC_STEP
    degrees or less a quad, from LEVEL_TICK inside the ring to LEVEL_TICK
    outside it, where the ticks reach, around the snap above level and the X
    below. Its points, four a quad."""
    level_gap, upright_gap = gaps
    top, bottom = span
    inner, outer, points = full - LEVEL_TICK, full + LEVEL_TICK, []
    for straight in (180, 90, 0, -90):
        if straight < bottom:
            break
        gap = upright_gap if upright(straight) else level_gap
        span_degrees = gap - GAP_FILL_CLEAR
        steps = int(span_degrees / ARC_STEP) + 1
        for side in (1, -1):
            edge, middle = straight + side * gap, straight + side * gap * 0.5
            if not bottom <= edge <= top:
                continue
            cx, cy = snap if middle > 0 else target
            for i in range(steps):
                a0, a1 = (math.radians(straight + side * (GAP_FILL_CLEAR + span_degrees * j / steps))
                          for j in (i, i + 1))
                points += [(cx + math.cos(a) * r, cy + math.sin(a) * r)
                           for a, r in ((a0, inner), (a0, outer), (a1, outer), (a1, inner))]
    return points


def least_tilt(angle, least, threshold):
    """The least stick that aims at ring angle `angle`: past the up-B's threshold,
    with both axes reading at least their least."""
    a = math.radians(angle)
    tilt = max(threshold, least[1] / STICK_UNITS / abs(math.sin(a)), least[0] / STICK_UNITS / abs(math.cos(a)))
    return min(tilt, 1.0)


def arc_points(target, radius, start, end, steps):
    """Points along a ring stretch, where radius(angle) is the distance out."""
    points = []
    for step in range(steps + 1):
        angle = start - (start - end) * step / steps
        a, r = math.radians(angle), radius(angle)
        points.append((target[0] + math.cos(a) * r, target[1] + math.sin(a) * r))
    return points


def b0xx_spots(distance, threshold, spacie, least, span, target=(0, 0), snap=(0, 0)):
    """[(out, up, color)]: where up-B with each B0XX stick ends at the target,
    or coming down, at the snap, by the move's own rule, within the ring's
    span. Plain sticks are white, Mod X and Mod Y with B blue, and without B
    dim, each left out where an earlier one already is."""
    spots = []
    for sticks, color in ((B0XX_PLAIN, WHITE), (B0XX_MOD_B, BLUE), (B0XX_MOD, DIM_BLUE)):
        for bx, by in sticks:
            for sx in (1, -1):
                for sy in (1, -1):
                    x, y = sx * bx, sy * by
                    x, y = (0 if abs(x) < least[0] else x), (0 if abs(y) < least[1] else y)
                    length = math.hypot(x, y)
                    tilt = min(length / STICK_UNITS, 1.0)
                    aimed = (abs(x) + abs(y)) / STICK_UNITS >= threshold if spacie else tilt > threshold
                    if not aimed:
                        x, y, length, tilt = 0, 1, 1, 1.0
                    out, up = x / length, -y / length
                    angle = math.degrees(math.atan2(up, out))
                    if angle > span[0] + 0.5 or angle < span[1] - 0.5:
                        continue
                    d = distance(tilt)
                    center = snap if up > 0 else target
                    spot = (center[0] + out * d, center[1] + up * d)
                    if any(math.hypot(spot[0] - s[0], spot[1] - s[1]) < B0XX_SAME_SPOT for s in spots):
                        continue
                    spots.append((*spot, color))
    return spots


def numbers(slug, dat, ecb, stick_numbers):
    """The character's target and guide sizes."""
    attr_f, attr_i, snap_x, snap_y, snap_h = fighter(dat)
    target = ((ecb + snap_x) / 2, -snap_y)
    result = {'target': target, 'snap': (target[0], target[1] + snap_h / 2), 'box': (snap_x, snap_y, snap_h)}
    if slug in LANDING_ECB:
        result['landing'] = LANDING_ECB[slug]
    if slug in SPACIES:
        full = spacie_distance(attr_f)
        result['rings'] = [full]
        result['distance'] = lambda tilt: full
        result['threshold'] = attr_f(0x64)
        result['stick'] = stick_numbers
    elif slug in TRAVEL:
        frames, per_tilt, base, least = TRAVEL[slug]
        speed = lambda tilt: f32(attr_f(per_tilt) * tilt + attr_f(base))
        result['distance'] = lambda tilt: f32(attr_i(frames) * speed(tilt))
        result['threshold'] = attr_f(least)
        result['rings'] = [result['distance'](1), result['distance'](result['threshold'])]
        result['stick'] = stick_numbers
    return result


def two_zips(slug):
    """Pikachu's or Pichu's second line, from the event's table (scripts/recovery_spots.py measures it): how far
    from the X, every ARC_STEP degrees from straight above it to straight below."""
    text = (ROOT / 'src/upb_guides.h').read_text(encoding='utf-8')
    row = re.search(r'\{ // ' + slug.title() + r'\n([^}]*)\}', text).group(1)
    return [int(v) / 10 for v in re.findall(r'\d+', row)]


def aimed_shapes(slug, n, b0xx):
    """The ring stretches, their least-tilt edges and the straight marks, or
    the B0XX dots. Above the X, where the up-B comes down and grabs at the
    snap, they go around the snap: the ring above level and the mark straight
    above."""
    target, distance, threshold = n['target'], n['distance'], n['threshold']
    snap = n.get('snap', target)
    spacie, least = slug in SPACIES, n['stick']['least']
    span = ring_span(slug)
    drawn = []
    if b0xx:
        spots = b0xx_spots(distance, threshold, spacie, least, span, target, snap)
        for color, what in ((DIM_BLUE, 'Mod X or Mod Y without B'),
                            (BLUE, 'Mod X or Mod Y, B held or not' if spacie else 'Mod X or Mod Y, with B'),
                            (WHITE, 'no modifier')):
            points = [(x, y) for x, y, c in spots if c == color]
            if points:
                drawn.append(('GX_POINTS', B0XX_DOT_SIZE, color, points, f'B0XX: {what}'))
        return drawn
    full = distance(1)
    arcs = ring_arcs(span, n['stick']['gaps'])
    marks = straights(span)
    arc_center = lambda start: snap if start > 0 else target    # The stretches above the X are all above 0.
    mark_center = lambda angle: snap if angle == 90 else target
    bit_steps = int(2 * STRAIGHT_ARC / ARC_STEP) + 1   # as the event steps any stretch of ring
    if spacie:
        points = []
        points = gap_fill(span, n['stick']['gaps'], full, target, snap)
        if points:
            drawn.append(('GX_QUADS', 0, GAP_FILL, points, 'the gaps, filled: no stick aims at the X from in them'))
    if slug in TWO_ZIPS:
        far = two_zips(slug)
        points = arc_points(target, lambda angle: far[round((90 - angle) / ARC_STEP)], 90, -90, len(far) - 1)
        drawn.append(('GX_LINESTRIP', ARC_WIDTH, BLUE, points, 'the farthest both zips sweetspot the ledge from'))
    if not spacie:
        for start, end in arcs:
            steps = 2 * (int((start - end) / ARC_STEP) + 1)
            points = arc_points(arc_center(start), lambda angle: distance(least_tilt(angle, least, threshold)),
                                start, end, steps)
            drawn.append(('GX_LINESTRIP', ARC_WIDTH, DIM_BLUE, points,
                          f'least tilt that aims, {start:.2f} to {end:.2f} degrees'))
        for angle in marks:
            points = arc_points(mark_center(angle), lambda _: distance(threshold), angle + STRAIGHT_ARC,
                                angle - STRAIGHT_ARC, bit_steps)
            drawn.append(('GX_LINESTRIP', ARC_WIDTH, DIM_BLUE, points, f'least tilt through the {angle} degree mark'))
    for start, end in arcs:
        points = arc_points(arc_center(start), lambda angle: full, start, end, int((start - end) / ARC_STEP) + 1)
        drawn.append(('GX_LINESTRIP', ARC_WIDTH, BLUE, points,
                      f'ring at the full travel {full:.2f}, {start:.2f} to {end:.2f} degrees'
                      + (', around the snap' if start > 0 else '')))
    for angle in marks:
        points = arc_points(mark_center(angle), lambda _: full, angle + STRAIGHT_ARC, angle - STRAIGHT_ARC, bit_steps)
        drawn.append(('GX_LINESTRIP', ARC_WIDTH, BLUE, points, f'ring through the {angle} degree mark'))
    inner, outer = (full - LEVEL_TICK, full + LEVEL_TICK) if spacie else (distance(threshold), full)
    points = []
    for angle in marks:
        (cx, cy), c, s = mark_center(angle), math.cos(math.radians(angle)), math.sin(math.radians(angle))
        points += [(cx + c * inner, cy + s * inner), (cx + c * outer, cy + s * outer)]
    drawn.append(('GX_LINES', LINE_WIDTH, WHITE, points, 'straight across, up and down: hold straight here'))
    return drawn


def landing_clearance(ecb, rise):
    """How far above the ledge the position has to be as the travel crosses the
    ledge's x, `rise` degrees above level toward the stage, to clear the corner:
    LandingClearance in the event."""
    bottom, side = ecb
    clearance = -bottom
    if rise > 0:
        clearance = max(clearance, ECB_MIN_SIDE * math.tan(math.radians(rise)) - side)
    return clearance


def landing_shapes(n):
    """The Landing Line, relative to the ledge: where up-B, aimed back the other
    way, crosses the ledge's x just high enough to land, for each angle up
    toward the stage the stick can aim, then straight across with a tick. Ring
    angles as for the ring, from below and out (-90) to level (0)."""
    ecb, full = n['landing'], n['distance'](1)
    level_gap, upright_gap = n['stick']['gaps']
    def points(start, end):
        steps = int((start - end) / ARC_STEP) + 1
        drawn = []
        for step in range(steps + 1):
            angle = start - (start - end) * step / steps
            a, y = math.radians(angle), landing_clearance(ecb, -angle)
            drawn.append((math.cos(a) * full, y + math.sin(a) * full))
        return drawn
    start, end = -level_gap, -90 + upright_gap
    y = landing_clearance(ecb, 0)
    return [
        ('GX_LINESTRIP', ARC_WIDTH, PINK, points(start, end),
         f'Landing Line, {start:.2f} to {end:.2f} degrees: up-B from above it to land'),
        ('GX_LINESTRIP', ARC_WIDTH, PINK, points(STRAIGHT_ARC, -STRAIGHT_ARC), 'Landing Line through level'),
        ('GX_LINES', LINE_WIDTH, PINK, [(full - LEVEL_TICK, y), (full + LEVEL_TICK, y)],
         'straight across: from this high, hold straight to land'),
    ]


def shapes(slug, n, b0xx=False):
    """(GX shape, width, color, points, comment), drawn in order: Fox's and
    Falco's gap fill first, then dim, then blue, then white, then the
    snap's bar and the X. n['path'] has a path up-B's rise and forward at its
    peak and its end, and n['toward'] the same held toward the stage, or None."""
    tx, ty = n['target']
    drawn = aimed_shapes(slug, n, b0xx) if 'rings' in n else []
    if 'rings' in n:
        sx, sy = n['snap']
        drawn.append(('GX_LINES', LINE_WIDTH, WHITE, [(sx - TARGET_SIZE, sy), (sx + TARGET_SIZE, sy)],
                      'the snap: coming down, the up-B grabs here'))
    if 'path' in n:
        for path, color, what in ((n['toward'], DIM_BLUE, 'stick toward the stage'), (n['path'], BLUE, 'stick held up')):
            if path:
                rise, forward, end_rise, end_forward = path
                fast, slow = (tx + forward, ty - rise), (tx + end_forward, ty - end_rise)
                drawn.append(('GX_LINES', LINE_WIDTH, color, [fast, slow], f'{what}: fastest grab to slowest'))
                drawn.append(('GX_POINTS', DOT_SIZE, color, [fast], f'{what}: up-B here'))
    s = TARGET_SIZE
    drawn.append(('GX_LINES', LINE_WIDTH, WHITE,
                  [(tx - s, ty - s), (tx + s, ty + s), (tx - s, ty + s), (tx + s, ty - s)], 'the target X'))
    return drawn


def shape_lines(drawn):
    """The asm for a list of shapes."""
    lines = []
    for shape, width, color, points, comment in drawn:
        lines.append(f'    shape {shape}, {width}, {len(points)}, 0x{color:08X}    # {comment}')
        lines += [f'    point {x:.4f}, {y:.4f}' for x, y in points]
    return lines


def title(code):
    return f'{code.name} Up-B Overlay B0XX'


def asm(code, n):
    tx, ty = n['target']
    snap_x, _, snap_h = n['box']
    lines = [
        f'    # To be inserted at {code.hook:08x}',
        f'    # {title(code)} for vanilla NTSC 1.02 Melee / Slippi.',
        f'    # While {code.name} is in the match on a legal stage, draws the Up-B',
        "    # Sweetspot event's B0XX Angles at both ledges. Written by",
        '    # scripts/upb_overlay_numbers.py from the ISO; the drawing is shared',
        '    # in up-b-overlay.inc.',
        '',
        f'    .set FIGHTER_KIND, {code.kind}',
        '',
        '    # Points are (out from the right ledge, up from it); the left ledge',
        '    # mirrors them.',
        '    .macro character_data',
        f'    # Target: the ledge mid-grab-box, {tx:.2f} out (ECB front {code.ecb:.2f} + snap',
        f'    # {snap_x:g}, halved) and {-ty:g} down.',
        f'    # Snap: the top of the box, {snap_h / 2:g} above that.',
    ]
    lines += shape_lines(shapes(code.slug, n, True))
    lines += [
        '    .long 0                          # end',
        '    .endm',
        '',
        '    .macro original_instruction',
        f'    {code.original}',
        '    .endm',
        '',
        '    .include "up-b-overlay.inc"',
    ]
    return '\n'.join(lines) + '\n'


def asm_path(code):
    return FOLDER / f'{title(code)}.asm'


def code_numbers(iso, code, stick_numbers):
    """The code's numbers, from its character's files."""
    return numbers(code.slug, read_file(iso, code.dat), code.ecb, stick_numbers)


def main():
    args = [arg for arg in sys.argv[1:] if arg != '--write']
    path = args[0] if args else ROOT / 'melee.iso'
    with open(path, 'rb') as iso:
        stick_numbers = stick(*deadzones(iso))
        print('stick: least {} and {} 80ths across and up; gaps {:.2f} beside level, {:.2f} beside upright'.format(
            *stick_numbers['least'], *stick_numbers['gaps']))
        for code in CODES:
            n = code_numbers(iso, code, stick_numbers)
            tx, ty = n['target']
            spots = b0xx_spots(n['distance'], n['threshold'], code.slug in SPACIES, n['stick']['least'],
                               ring_span(code.slug), n['target'], n['snap'])
            print(f"{code.key}: hook {code.hook:08X}, target {tx:.2f} out, {-ty:g} down, snap {-n['snap'][1]:g} down; "
                  f'{len(spots)} B0XX dots')
            if '--write' in sys.argv:
                with open(asm_path(code), 'wb') as f:
                    f.write(asm(code, n).encode('utf-8'))
    if '--write' in sys.argv:
        print(f'wrote {len(CODES)} files in {FOLDER.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
