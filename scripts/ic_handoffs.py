"""When the Ice Climbers can regrab a throw, and from where: the numbers behind Escape ICs Grab's handoffs.

Everything comes from the ISO, with the game's rules (the Melee decomp's names):

- A throw lets go on its script's frame (28, 17, 31 and 36 for forward, back, up and down). The down and back throws run at
  100 / your weight frames a frame (ftCo_800DD4B0).
- The release (ftCo_800DDDE4) puts you at the thrower's TransN2 joint plus your own feet from your hips (x1A70, from the
  rest pose), up out of the floor if that's under it, and launches you with every character's weight as 100. DI turns the
  launch up to 18 degrees on the spot (ftCo_8008E5A4). You fly from that same frame: gravity, then the knockback's decay,
  then the move.
- You're in DamageFlyTop after a down throw and DamageFlyN after the others here (ftCo_8008DCE0).
- A grab catches you while one of its two spheres touches a hurtbox that can be grabbed (ftColl_80078A2C). Catch has them
  out for two frames, 6 and 7 of its script.
- A regrab has to come while you're in hitstun (0.4 of the knockback) and before you land.

Frames count from the release, on 0. Distances are from the thrower, ahead of the way he faced as the throw began. The
floor push is taken to leave your feet on the floor, which the game does with the collision box, so a window can be a
frame off. The down throw's agree with Nicki's data sheet that well (check()).

A regrabber gets ahead of the thrower with a dash, jump canceled into a grab: the stick for a few frames, X, then Z.
Climber.dash() has where that puts it, from the game's own code too.

The wavedash is Nana's, out of standing on top of Popo and facing the way he does: jump, air dodge back on her first
frame in the air, and Z on the first frame she can act. It's flown by the game's own code (scripts/special_flight.py).
For each character and percent the table has the angle and the timing that catch the most DI, out of five: the full DI one
way, half, none, half, and full the other way. She has to pick them before she sees which it was.

Run from the repository root, with melee.iso there:
    python scripts/ic_handoffs.py            the windows, and the check against Nicki's
    python scripts/ic_handoffs.py --write    src/ic_wavedash.h
"""
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import math
import os
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import jab_resets as j  # noqa: E402  Sets up the paths, so it's first.
import numpy as np  # noqa: E402
import crouch_cancel as cc  # noqa: E402
import crouch_cancel_spacing as spacing  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
import thunders_combo as combo  # noqa: E402

f = spacing.f
NAMES, POPO, NANA = spacing.jt.NAMES, 10, 11
KINDS = [kind for kind in range(27) if kind != NANA]
TRANSN, XROTN, TRANSN2 = 1, 2, 52  # Common parts.
WEIGHT, GRAVITY, TERMINAL = 0x88, 0x5C, 0x60
# A throw: its action, the frame it lets go on, its hit, whether it runs at your weight, and which way it sends you.
THROWS = {'F': ('ThrowF', 28, cc.Hit(5, 45, 60, 70, 0), False, 1), 'B': ('ThrowB', 17, cc.Hit(7, 60, 30, 80, 0), True, -1),
          'Hi': ('ThrowHi', 31, cc.Hit(5, 88, 28, 110, 0), False, 1), 'Lw': ('ThrowLw', 36, cc.Hit(6, 80, 40, 70, 0), True, 1)}
IN, HALF_IN, NO_DI, HALF_AWAY, AWAY = -1, -.5, 0, .5, 1  # How far DI turns a back throw, away being down behind him.
TURNS = IN, HALF_IN, NO_DI, HALF_AWAY, AWAY
GRAB = 6, 7
HIGHEST = 26.  # No grab reaches a body this far over the floor.
# Where each regrab stands, and the way it faces: the event's Down_Spot, NANA_BACK_GAP and Forward_Spot (src/escapeic.c).
SPOTS = {'Lw': (5., 1), 'B': (-5.5, -1), 'F': (8., 1)}
# Nicki's data sheet, at about 50%: when each is let go, and the window DI'd in and away.
NICKI = {'Jigglypuff': (22, 3, 3), 'Kirby': (26, 4, 4), 'Fox': (27, 4, 3), 'Falco': (29, 3, 2), 'Pikachu': (29, 5, 4),
         'Mewtwo': (31, 5, 6), 'Marth': (32, 2, 3), 'Sheik': (33, 5, 4), 'Mario': (36, 3, 3), 'Captain Falcon': (38, 3, 4),
         'Ganondorf': (40, 3, 4), 'Bowser': (43, 6, 7)}
# The wavedash.
ANGLES = 17, 25, 33, 41, 49, 57  # How far under level the air dodge is.
SQUAT, CAN_ACT, GRAB_OUT = 3, 13, 19  # Frames from the jump's press to the air, to acting, and to the grab being out.
PERCENTS = range(0, 201, 10)
MARGIN = .5  # How far inside its reach a grab has to be.


@lru_cache(None)
def fighter(kind):
    iso, co = spacing.open_iso(str(j.ROOT / 'melee.iso'))
    return spacing.Fighter(iso, spacing.jt.CAST[kind], kind, co)


def part(ft, common):
    """A common part's joint (ftParts_GetBoneIndex)."""
    _, (body, roots) = spacing.open_iso(str(j.ROOT / 'melee.iso'))
    table = f.u32(body, f.u32(body, roots['ftLoadCommonData'] + 0x10) + ft.kind * 4)
    return ft.part_joint[body[f.u32(body, table + 4) + common]]


def attribute(ft, offset):
    return f.f32(ft.body, f.u32(ft.body, ft.ftdata) + offset)


@lru_cache(None)
def feet_from_hips(kind):
    """x1A70 (Fighter_UnkUpdateVecFromBones_8006876C): (forward, up), in the rest pose."""
    ft, world = fighter(kind), []
    for i, (parent, r, s, t) in enumerate(ft.joints):
        m = spacing.jt.pose.local(t, r, s) if i else spacing.jt.pose.local((0, 0, 0), (0, 0, 0), (ft.scale,) * 3)
        world.append(m if parent < 0 else spacing.jt.pose.mul(world[parent], m))
    top, hips = (np.array(world[part(ft, p)])[:3, 3] for p in (TRANSN, XROTN))
    return top[2] - hips[2], top[1] - hips[1]


def release(kind, throw):
    """(the frame of the throw it lets go on, the animation's frame then), stepped in floats like the game's."""
    _, at, _, weighted, _ = THROWS[throw]
    if not weighted:
        return at, at
    rate = np.float32(1 / (np.float32(attribute(fighter(kind), WEIGHT)) * np.float32(.01)))
    frame, count = np.float32(0), 0
    while frame < at:
        frame, count = np.float32(frame + rate), count + 1
    return count, int(frame)


def flight(kind, throw, percent, turn, frames=60):
    """([(x, y, action, its frame, facing)] from the release up to landing, the frames of hitstun). `turn` is how much of the
    DI there is, positive turning the launch counterclockwise for a thrower facing right."""
    name, _, hit, _, side = THROWS[throw]
    ft, popo = fighter(kind), fighter(POPO)
    m = np.array(popo.world(name, release(kind, throw)[1])[part(popo, TRANSN2)])
    ahead, up = feet_from_hips(kind)
    x, y = m[2, 3] + ahead, max(m[1, 3] + up, 0.)
    common = spacing.COMMON
    knockback = cc.knockback(common, hit, percent, 100)
    angle = math.radians(hit.angle if side > 0 else 180 - hit.angle) + math.radians(common.di) * turn
    speed, fall, out = knockback * common.speed, 0., []
    gravity, terminal = attribute(ft, GRAVITY), attribute(ft, TERMINAL)
    for n in range(frames):
        fall, speed = max(fall - gravity, -terminal), max(speed - common.decay, 0)
        x, y = x + speed * math.cos(angle), y + speed * math.sin(angle) + fall
        if y < 0:
            break
        out.append((x, y, 'DamageFlyTop' if throw == 'Lw' else 'DamageFlyN', n + 1, -side))
    return out, int(knockback * spacing.HITSTUN)


@lru_cache(None)
def body(kind, action, frame, facing):
    ft = fighter(kind)
    a, b, r = j.capsules(ft, action, min(frame, ft.frames(action)), facing)
    held = np.array([hurt[2] != 0 for hurt in ft.hurtboxes])
    return a[held], b[held], r[held]


@lru_cache(None)
def grab_boxes(facing):
    """{a frame of Catch: [(start, end, radius)]}"""
    popo = fighter(POPO)
    action = next(i for i, name in popo.names.items() if name == 'Catch')
    out = {n: [(spacing.turned(np.asarray(o.start), facing), spacing.turned(np.asarray(o.end), facing), o.box.radius) for o in some]
           for n, some in spacing.frames_out(popo, action)}
    assert tuple(out) == GRAB
    return out


REACH = np.arange(-26, 26.1, .5)  # The grabber's place less yours: nothing's in reach past these.


def reach(kind, spot, grab, facing):
    """(least, most) place to grab you from on this frame of the flight, or None."""
    x, y, action, frame, turned = spot
    if y > HIGHEST:
        return None
    a, b, r = body(kind, action, frame, turned)
    shift = np.zeros((len(REACH), 1, 3))
    shift[..., 0], shift[..., 1] = -REACH[:, None], y
    hits = np.any([(spacing.segment_gap(p, q, a + shift, b + shift) - r - radius).min(-1) < 0
                   for p, q, radius in grab_boxes(facing)[grab]], 0)
    return (float(x + REACH[hits][0]), float(x + REACH[hits][-1])) if hits.any() else None


def window(kind, throw, percent, turn, place, facing):
    """How many frames from the release on a grab from this place catches you, with either of its frames."""
    path, stun = flight(kind, throw, percent, turn, 20)
    for n, spot in enumerate(path[:stun]):
        if not any(got and got[0] <= place <= got[1] for got in (reach(kind, spot, grab, facing) for grab in GRAB)):
            return n
    return len(path)


def on_release(job):
    """The (least, most) place that catches this character on the release frame, whatever the DI."""
    kind, throw, percent = job
    spans = [reach(kind, flight(kind, throw, percent, turn, 1)[0][0], GRAB[0], SPOTS[throw][1]) for turn in (1, 0, -1)]
    return max(a for a, _ in spans), min(b for _, b in spans)


def windows(kind):
    """{(throw, percent): the windows with the launch turned one way, not, and the other}, from the event's spots."""
    return {(throw, percent): [window(kind, throw, percent, turn, *SPOTS[throw]) for turn in (1, 0, -1)]
            for throw in SPOTS for percent in (0, 50, 100)}


def check():
    """[(character, released, Nicki's, (in, away), Nicki's)] for the down throw at 50%."""
    out = []
    for name, (released, *theirs) in NICKI.items():
        kind = NAMES.index(name)
        out.append((name, release(kind, 'Lw')[0], released,
                    tuple(window(kind, 'Lw', 50, turn, *SPOTS['Lw']) for turn in (1, -1)), tuple(theirs)))
    return out


# The wavedash ---------------------------------------------------------------

class Climber(combo.Chaser):
    """Popo or Nana: the moves they share are the same."""
    allowed = [*combo.Chaser.allowed, (0x800D8000, 0x800DA000), (0x800C7000, 0x800CC000), (0x800804A0, 0x800804EC)]
    Z = 0x100 | 0x10 | 0x80000000

    def follow(self, inputs, frames):
        """[(state, x)] at the end of every frame from the first press, facing right. `inputs` gives (held, stick) for a
        frame and the state it starts in."""
        self.stand()
        out = []
        for n in range(frames):
            if n:
                self.animate()
            held, stick = inputs(n, self.state)
            self.press(held, *stick)
            self.call(game.INPUT, sim.GOBJ)
            self.move()
            out.append((self.state, self.get(game.POS)))
        return out

    def dash(self, frames):
        """How far a dash this long goes by its jump canceled grab's two frames out, `frames` + 7 and 8 after the stick."""
        def inputs(n, state):
            if n == 0:
                self.uc.mem_write(sim.FIGHTER + 0x670, bytes(1))  # The stick was just pushed.
            return (0, (127, 0)) if n < frames else (combo.X, (127, 0)) if n == frames else (self.Z, (0, 0)) \
                if n == frames + 1 else (0, (0, 0))
        path = self.follow(inputs, frames + 9)
        assert [state for state, _ in path[:frames + 2]] == [20] * frames + [24, 212], path  # Dash, KneeBend, Catch.
        return path[frames + 7][1], path[frames + 8][1]

    def wavedash(self, angle):
        """Where she is with her grab out: its two frames."""
        tilt = stick_at(angle)

        def inputs(n, state):
            if n == 0:
                return combo.X, (0, 0)
            if n == CAN_ACT:
                return self.Z, (0, 0)
            return (combo.L, tilt) if state in combo.AIR else (0, (0, 0))
        path = self.follow(inputs, GRAB_OUT + 2)
        assert path[SQUAT][0] == 43 and path[CAN_ACT][0] == 212, path  # LandingFallSpecial, then Catch.
        return path[GRAB_OUT][1], path[GRAB_OUT + 1][1]


def stick_at(angle):
    """Back and down, out of 127."""
    return -round(127 * math.cos(math.radians(angle))), -round(127 * math.sin(math.radians(angle)))


def wavedash_row(job):
    """[(which angle, the frame after the release her grab is out, the DI it catches)] by percent for one character."""
    kind, places = job
    first, rows = max(0, GRAB_OUT - release(kind, 'B')[0]), []
    for percent in PERCENTS:
        ways = []
        for turn in TURNS:
            path, stun = flight(kind, 'B', percent, turn)
            ways.append([[reach(kind, spot, grab, 1) for grab in GRAB] for spot in path[:stun]])
        best = (0,), 0, 0, 0
        for which, places_out in enumerate(places):
            for frame in range(first, max(map(len, ways))):
                caught = 0
                for bit, way in enumerate(ways):
                    for grab, place in enumerate(places_out):
                        got = way[frame + grab][grab] if frame + grab < len(way) else None
                        if got and got[0] + MARGIN <= place <= got[1] - MARGIN:
                            caught |= 1 << bit
                worth = caught.bit_count(), caught >> 2 & 1, -frame
                if caught and worth > best[0]:
                    best = worth, which, frame, caught
        rows.append(best[1:])
    return rows


def wavedashes():
    """(where each angle's grab is out, {kind: its rows})"""
    climber = Climber(POPO)
    places = [climber.wavedash(angle) for angle in ANGLES]
    with ProcessPoolExecutor(max(1, min(12, (os.cpu_count() or 2) - 4))) as pool:
        return places, dict(zip(KINDS, pool.map(wavedash_row, [(kind, places) for kind in KINDS])))


def pack(row):
    which, frame, caught = row
    assert which < 8 and frame < 64 and caught < 32
    return which << 11 | frame << 5 | caught


def header(rows):
    lines = ['#ifndef TM_IC_WAVEDASH_H', '#define TM_IC_WAVEDASH_H',
             '/* Made by scripts/ic_handoffs.py --write, which says how. Nana\'s wavedash back to regrab',
             ' * Popo\'s back throw, by your character and percent (0 to 200% by 10): the timing and',
             ' * angle that catch the most DI. Each entry is the DI it catches (bits 0-4: the full DI',
             ' * in, half, none, half, and the full DI away), the frame after your release her grab is',
             ' * out on (bits 5-10) and which angle (bits 11-13). 0: no wavedash catches you. */',
             f'#define IC_WAVEDASH_PERCENTS {len(PERCENTS)}', f'#define IC_WAVEDASH_GRAB_OUT {GRAB_OUT} // Frames from her jump\'s press to her grab being out.',
             '#define IC_WAVEDASH_CAUGHT(entry) ((entry) & 31)', '#define IC_WAVEDASH_FRAME(entry) ((entry) >> 5 & 63)',
             '#define IC_WAVEDASH_ANGLE(entry) ((entry) >> 11 & 7)', '#define IC_WAVEDASH_IN 1', '#define IC_WAVEDASH_AWAY 16',
             '// The air dodge\'s stick for each angle: how far back, and down.',
             f'static const s8 IC_WavedashSticks[{len(ANGLES)}][2] = {{ ' + ', '.join('{%d, %d}' % tuple(-v for v in stick_at(a)) for a in ANGLES) + ' };',
             f'static const u16 IC_Wavedash[{max(KINDS) + 1}][IC_WAVEDASH_PERCENTS] = {{']
    for kind, row in rows.items():
        lines += [f'    [{kind}] = {{ // {NAMES[kind]}', '        ' + ', '.join(str(pack(one)) for one in row), '    },']
    return '\n'.join([*lines, '};', '#endif', ''])


def main():
    if '--write' in sys.argv:
        _, rows = wavedashes()
        with open(j.ROOT / 'src/ic_wavedash.h', 'w', encoding='utf-8', newline='\n') as out:
            out.write(header(rows))
        return
    print('Down throw at 50%: released, and the regrab window (DI in, away), against Nicki\'s')
    for name, released, theirs, got, want in check():
        print(f'  {name:15} {released} {theirs}   {got} {want}')
    print('\nWindows from the event\'s spots at 0, 50 and 100%: DI turning the launch back, none, forward')
    with ProcessPoolExecutor(max(1, min(12, (os.cpu_count() or 2) - 4))) as pool:
        tables = dict(zip(KINDS, pool.map(windows, KINDS)))
        jobs = [(kind, throw, percent) for throw in SPOTS for percent in (0, 50, 100) for kind in KINDS]
        spans = dict(zip(jobs, pool.map(on_release, jobs, chunksize=9)))
    for throw in SPOTS:
        shared = [spans[kind, throw, percent] for percent in (0, 50, 100) for kind in KINDS]
        print(f'{THROWS[throw][0]}: every character, on the release, from '
              f'{max(a for a, _ in shared):.1f} to {min(b for _, b in shared):.1f}')
        for kind in KINDS:
            print(f'  {NAMES[kind]:17}', '   '.join('/'.join(map(str, tables[kind][throw, p])) for p in (0, 50, 100)))
    climber = Climber(POPO)
    print('\nDash, jump canceled into a grab: frames of dash and its place', {n: round(climber.dash(n)[0], 2) for n in range(1, 13)})
    places, rows = wavedashes()
    print('\nWavedash: her grab\'s place by angle', dict(zip(ANGLES, [tuple(round(v, 1) for v in place) for place in places])))
    print('By percent: angle, the frame after the release, and the DI caught (in, half, none, half, away)')
    for kind, row in rows.items():
        print(f'  {NAMES[kind]:17}', ' '.join(
            f'{p}%:' + (f'{ANGLES[a]}/{n}/' + ''.join('.#'[c >> bit & 1] for bit in range(5)) if c else '-')
            for p, (a, n, c) in list(zip(PERCENTS, row))[::2]))


if __name__ == '__main__':
    main()
