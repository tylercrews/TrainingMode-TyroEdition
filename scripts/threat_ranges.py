"""Print how far each character's burst movement goes: a dash, and short and full hops out of
a dash, drifting back or forward, as the Threat Range Lines draw them.

src/threat_lines.h's ThreatRanges table comes from this, and tests/test_threat_lines.py checks
it against it. Everything is in single precision, walked frame by frame from the ISO's
attributes and animations with the game's own movement code (the Melee decomp's names):

- The dash (ftCo_Dash_Enter / _Phys) starts from standing. Entering adds
  dash_initial_velocity as ground acceleration 2, and the first frame's physics is skipped,
  so frame 1 doesn't move. Each later frame runs ftCommon_CalcGroundAccel_DashRun with
  stick * dash_accel_mul + dash_accel_base toward stick * dash_max_velocity, with friction
  above it. Holding forward, it becomes Run on the frame the Dash script sets command
  variable 0 (Dash_IASA's block_42: cmd_vars[0], then fn_800CA5F0), so the dash moves for
  that frame less one. The dash line is how far that goes: the longest a dash dance's leg can
  be.
- The jumps come out of the dash. Wait_IASA checks the jump before the dash, so the earliest
  a dash can be jumped out of is its second frame (Dash_IASA's fn_800CAF78, on every frame of
  the dash). KneeBend then lasts jump_startup_time frames with ft_80084F3C's friction
  (doubled above walk_max_vel), and ftCo_800CB110 leaves the ground at the last KneeBend
  frame's speed times ground_to_air_jump_momentum_multiplier, plus the stick (held forward)
  times jump_h_initial_velocity, held to jump_h_max_velocity. A later dash frame is faster,
  until that speed stops growing (the cap, or the dash's top speed), so each character jumps
  on the earliest dash frame that leaves the ground at the fastest speed any dash frame can
  give: the second for everyone but Captain Falcon (fourth) and Ganondorf (third).
- In the air the stick drifts forward or back from the second airborne frame, the first
  that moves under it: ftCo_Jump_Phys skips the first frame's physics, then each frame
  ft_80084DB0 takes gravity (no faster than terminal velocity) and
  ftCommon_CalcSelfAccel_Drift (stick * drift_mul +/- drift_base toward stick * drift_max,
  aerial friction above it, held to air_max_h). Fall_Enter (JumpF's animation over) clamps
  the speed to drift_max, and Fall blends toward FallF or FallB by how fast it's drifting.
  No fast fall, no Peach float.
- It lands when TopN y + the ECB's bottom <= 0. The ECB's bottom is held at the feet for the
  first 9 airborne frames (ecb_lock 10, counted down in procMap before the collision), then
  it's max(0, lowest of the six ECB bones) in that frame's pose (mpColl_LoadECB_JObj, flags
  6). Airborne frame k shows the animation's frame k - 1.

Every distance is from where the character stood to where it lands, in Melee units, positive
forward. A drift back can land behind where it started (Peach, Jigglypuff, Zelda and a few
full hops). The lines are mirrored behind the character, so the drawing uses each distance's
size: a jump drifting back that lands behind is a burst backward drifting forward's landing,
mirrored.

Usage: python -I scripts/threat_ranges.py [path/to/melee.iso] [--markdown]
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import fighter_ecb_pose as pose  # noqa: E402
import jump_tops as jt  # noqa: E402
import airdodge_ledge_lines as adl  # noqa: E402

NAMES = jt.NAMES
POPO, NANA = jt.POPO, jt.NANA
# The common attributes (ftCo_DatAttrs) from walk_accel_mul at 0x00, four bytes each.
ATTRS = ['walk_accel_mul', 'walk_accel_base', 'walk_max_vel', 'slow_walk_max', 'mid_walk_point', 'fast_walk_min',
         'ground_friction', 'dash_initial_velocity', 'dash_accel_mul', 'dash_accel_base', 'dash_max_velocity',
         'run_animation_scaling', 'max_run_brake_frames', 'ground_max_h', 'jump_startup_time', 'jump_h_init',
         'jump_v_init', 'ground_to_air_mult', 'jump_h_max', 'hop_v_init', 'air_jump_v_mult', 'air_jump_h_mult',
         'max_jumps', 'gravity', 'terminal', 'drift_mul', 'drift_base', 'drift_max', 'air_friction',
         'fast_fall', 'air_max_h']
# The lines, in src/threat_lines.h's order: (full hop, drift), or None for the dash.
LINES = [None, (False, -1), (False, 1), (True, -1), (True, 1)]
LINE_NAMES = ['Dash', 'SH back', 'SH forward', 'FH back', 'FH forward']
ECB_LOCK = 10  # ftCommon_8007D5D4.
MAX_AIR_FRAMES = 300


def r(x):
    """Round to single precision, as the game's floats are."""
    return struct.unpack('>f', struct.pack('>f', x))[0]


class Fighter(jt.Fighter):
    def __init__(self, iso, prefix, kind, co):
        super().__init__(iso, prefix, kind, co)
        ft = next(off for n, off in f.archive(f.read_file(iso, prefix + '.dat'))[1].items() if n.startswith('ftData'))
        common = f.u32(self.body, ft)
        self.a = {name: (f.u32 if name == 'max_jumps' else f.f32)(self.body, common + 4 * i)
                  for i, name in enumerate(ATTRS)}
        self.ecb_parts = struct.unpack_from('>6h', self.body, f.u32(self.body, ft + 0x44))
        self.scripts = {}
        table = f.u32(self.body, ft + 0x0C)
        for i in range(700):
            at = table + i * 0x18
            if at + 0x18 > len(self.body):
                break
            name = f.u32(self.body, at)
            if name and name < len(self.body):
                short = self.body[name:].split(b'\0', 1)[0].decode('ascii', 'replace')
                short = short.split('ACTION_')[-1].replace('_figatree', '')
                self.scripts.setdefault(short, f.u32(self.body, at + 0xC))
        self._bottoms = {}

    def world(self, move, frame):
        """Each joint's world matrix, posed at a frame of an action. TransN's X and Z are
        the action's movement, not its pose, and a root motion action's TransN is all
        movement."""
        frames, curves, root_motion = self.anim(move)
        frame = min(frame, frames)
        world, scl = [None] * len(self.joints), [None] * len(self.joints)
        for j, (parent, rr0, s, tv) in enumerate(self.joints):
            def g(kind, default):
                c = curves.get((j, kind))
                return c[min(frame, len(c) - 1)] if c else default
            rr = (g(1, rr0[0]), g(2, rr0[1]), g(3, rr0[2]))
            tt = [g(5, tv[0]), g(6, tv[1]), g(7, tv[2])]
            ss = (g(8, s[0]), g(9, s[1]), g(10, s[2]))
            if j == self.transn:
                if root_motion:
                    tt = [0, 0, 0]
                else:
                    tt[0], tt[2] = tv[0], tv[2]
            if j == 0:
                ss, rr, tt = (self.scale,) * 3, (0, 0, 0), [0, 0, 0]
            ps = scl[parent] if parent >= 0 else None
            if self.flags[j] & 8:
                scl[j] = ps
            else:
                scl[j] = ss if ps is None else tuple(a * b for a, b in zip(ss, ps))
            m = pose.local(tt, rr, ss)
            if ps is not None:
                for i in range(3):
                    for k in range(3):
                        m[i][k] *= ps[k] / ps[i]
            world[j] = m if parent < 0 else pose.mul(world[parent], m)
        return world

    def bottom(self, move, frame):
        """The ECB's bottom above TopN at a frame of an action: the lowest of its six
        bones (ftData + 0x44), never below the feet."""
        key = (move, frame)
        if key not in self._bottoms:
            w = self.world(move, frame)
            self._bottoms[key] = max(0.0, min(w[self.part_joint[p]][1][3] for p in self.ecb_parts))
        return self._bottoms[key]

    def frames(self, move):
        return self.anim(move)[0]

    def cmd_var0_frame(self, move):
        """The script frame that sets command variable 0 to nonzero, following gotos and
        subroutines. Dash_Enter runs the script's first frame at entry (ftAnim_8006EBA4),
        so script frame F fires on the dash's frame F."""
        body, p = self.body, self.scripts[move]
        frame, stack = 0, []
        for _ in range(1000):
            word = adl.u32(body, p)
            op = word >> 26
            if op == 0:
                return None
            if op == 1:
                frame += word & 0x3FFFFFF
            elif op == 2:
                frame = word & 0x3FFFFFF
            elif op == 5:
                stack.append(p + 8)
                p = adl.u32(body, p + 4)
                continue
            elif op == 6:
                p = stack.pop()
                continue
            elif op == 7:
                p = adl.u32(body, p + 4)
                continue
            elif op == adl.SET_VARIABLE and (word >> 24) & 3 == 0 and word & 0xFFFFFF:
                return frame
            p += 4 * (adl.COMMAND_WORDS[op - 10] if op >= 10 else 1)
        raise ValueError('the script runs on')


def read_common(iso):
    """PlCo.dat's ftLoadCommonData values the movement uses."""
    body, roots = f.archive(f.read_file(iso, 'PlCo.dat'))
    c = f.u32(body, roots['ftLoadCommonData'])
    return dict(friction_mul=f.f32(body, c + 0x60), above_walk=f.f32(body, c + 0x6C),
                fall_blend_thresh=f.f32(body, c + 0x444), fall_blend_rate=f.f32(body, c + 0x448))


def deaccel(v, friction):
    """ftCommon_CalcGroundAccel_Deaccel's step toward 0."""
    if abs(friction) > abs(v):
        return -v
    return -friction if v > 0 else friction


def dash_run_accel(gr, accel, target, friction, gmax):
    """ftCommon_CalcGroundAccel_DashRun."""
    if not target:
        return deaccel(gr, friction)
    if not (gr * accel < 0):
        if accel > 0:
            if r(gr + accel) > target:
                accel = -friction
                if r(gr + accel) < target:
                    accel = r(target - gr)
                if r(gr + accel) > gmax:
                    accel = r(gmax - gr)
        elif r(gr + accel) < target:
            accel = friction
            if r(gr + accel) > target:
                accel = r(target - gr)
            if r(gr + accel) < -gmax:
                accel = r(-gmax - gr)
    return accel


def air_accel(vel, lsx, a):
    """ftCommon_CalcSelfAccel_Drift."""
    accel = r(r(lsx * a['drift_mul']) + (a['drift_base'] if lsx > 0 else -a['drift_base']))
    return dash_run_accel(vel, accel, r(lsx * a['drift_max']), a['air_friction'], a['air_max_h'])


def dash(ft, c, frames):
    """Positions and ground speeds after each frame of a dash from standing, stick held
    forward, facing right; xs[0] is where it starts and frame 1 is the frame it starts."""
    a = ft.a
    gr, x, xs, vs = 0.0, 0.0, [0.0], [0.0]
    friction = r(a['ground_friction'] * c['friction_mul'])
    for k in range(1, frames + 1):
        if k == 1:
            accel, accel2 = 0.0, r(a['dash_initial_velocity'] - gr)
        else:
            acc = r(a['dash_accel_mul'] + a['dash_accel_base'])
            accel = dash_run_accel(gr, acc, a['dash_max_velocity'], friction, a['ground_max_h'])
            accel2 = 0.0
        x = r(x + r(gr + accel))  # The self speed comes from the ground speed before accel 2.
        gr = r(r(gr + accel) + accel2)
        xs.append(x)
        vs.append(gr)
    return xs, vs


def dash_frames(ft):
    """How many frames the dash moves before it becomes Run, stick held forward."""
    last = ft.frames('Dash')
    run = ft.cmd_var0_frame('Dash')
    return run - 1 if run is not None and run <= last else last - 1


def takeoff(ft, c, n):
    """A jump on the dash's frame n (n >= 2): where it leaves the ground and how fast."""
    a = ft.a
    xs, vs = dash(ft, c, n - 1)
    x, gr = xs[-1], vs[-1]
    for _ in range(int(a['jump_startup_time'])):  # KneeBend_Phys: ft_80084F3C.
        friction = a['ground_friction']
        if abs(gr) > a['walk_max_vel']:
            friction = r(friction * c['above_walk'])
        acc = deaccel(gr, friction)
        x = r(x + r(gr + acc))
        gr = r(gr + acc)
    vx = r(r(gr * a['ground_to_air_mult']) + a['jump_h_init'])
    return x, min(vx, a['jump_h_max'])


def jump(ft, c, x, vx, full, drift):
    """A hop (JumpF) leaving the ground at x with speed vx, drifting (+1 forward, -1 back)
    from its second airborne frame. Returns (landing x, airborne frames)."""
    a = ft.a
    move = 'JumpF'
    lsx = float(drift)
    vy = a['jump_v_init'] if full else a['hop_v_init']
    y = 0.0
    end = ft.frames(move)
    fall_w, fall_move = 0.0, None
    for k in range(1, MAX_AIR_FRAMES):
        if k >= 2:
            if k - 1 == end and abs(vx) > a['drift_max']:  # Fall_Enter: ftCommon_ClampAirDrift.
                vx = a['drift_max'] if vx > 0 else -a['drift_max']
            if k - 1 >= end:  # ftCo_Fall_Anim_Inner's blend toward FallF or FallB.
                frac = max(-1.0, min(1.0, vx / a['drift_max']))
                if abs(frac) > c['fall_blend_thresh']:
                    fall_move = 'FallF' if frac > 0 else 'FallB'
                    target = (abs(frac) - c['fall_blend_thresh']) / (1 - c['fall_blend_thresh'])
                else:
                    target = 0.0
                fall_w += c['fall_blend_rate'] * (target - fall_w)
            vy = max(r(vy - a['gravity']), -a['terminal'])
            vx = r(vx + air_accel(vx, lsx, a))
        x = r(x + vx)
        y = r(y + vy)
        if k >= ECB_LOCK and vy < 0:
            if k - 1 < end:
                b = ft.bottom(move, k - 1)
            else:
                fr = k - 1 - end
                b = ft.bottom('Fall', fr % max(ft.frames('Fall'), 1))
                if fall_move and fall_w:
                    b1 = ft.bottom(fall_move, fr % max(ft.frames(fall_move), 1))
                    b += fall_w * (b1 - b)
        else:
            b = 0.0
        if vy < 0 and y + b <= 0:
            return x, k
    raise RuntimeError('never landed')


def burst(ft, c):
    """One character's lines: {'dash': (distance, frames), 'jump_frame': n, 'takeoff': vx,
    (full, drift): (landing x, airborne frames)}."""
    frames = dash_frames(ft)
    xs, _ = dash(ft, c, frames)
    out = {'dash': (xs[-1], frames)}
    # Every frame the dash can be jumped out of, through the frame it would become Run.
    takeoffs = {n: takeoff(ft, c, n) for n in range(2, frames + 2)}
    best = max(vx for _, vx in takeoffs.values())
    n = min(n for n, (_, vx) in takeoffs.items() if vx == best)
    x, vx = takeoffs[n]
    out['jump_frame'], out['takeoff'] = n, vx
    for line in LINES[1:]:
        out[line] = jump(ft, c, x, vx, *line)
    return out


def ranges(row):
    """The table's five distances, in LINES's order."""
    return [row['dash'][0]] + [row[line][0] for line in LINES[1:]]


def measure(iso):
    """{kind: burst()} for every character a player can pick; Nana's is Popo's."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    c = read_common(iso)
    out = {}
    for kind, prefix in enumerate(jt.CAST):
        if prefix is not None:
            out[kind] = burst(Fighter(iso, prefix, kind, co), c)
    out[NANA] = out[POPO]
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    with open(args[0] if args else 'melee.iso', 'rb') as iso:
        rows = measure(iso)
    if '--markdown' in sys.argv:
        print('| Character | Dash | Jump on dash frame | SH back | SH forward | FH back | FH forward |')
        print('| --- | --- | --- | --- | --- | --- | --- |')
        for kind, row in sorted(rows.items()):
            if kind == NANA:
                continue
            name = 'Ice Climbers (Popo)' if kind == POPO else NAMES[kind]
            dash_x, dash_n = row['dash']
            cells = [f'{dash_x:.1f} ({dash_n} frames)', str(row['jump_frame'])]
            cells += [f'{row[line][0]:.1f}' for line in LINES[1:]]
            print(f'| {name} | ' + ' | '.join(cells) + ' |')
        return
    print('static const float ThreatRanges[FTKIND_ROY + 1][THREAT_LINE_COUNT] = {')
    for kind in range(len(jt.CAST)):
        print('    {' + ', '.join(f'{v:.4f}f' for v in ranges(rows[kind])) + f'}}, // {NAMES[kind]}')
    print('};')


if __name__ == '__main__':
    main()
