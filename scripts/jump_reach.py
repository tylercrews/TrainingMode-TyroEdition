"""How far each jump in the air drifts out by its peak, from a vanilla ISO (T12).

The Double Jump Height line and the Hop Peak Lines' highest double jumps go only as far
to each side as the fighter can drift by the jump's peak (src/jump_lines.h's JumpReach and
MultiJumpReach, which this prints). Each is the stick held all the way out from the jump's
first frame, moved as the game moves the jump, to the last frame it rises:

- A double jump (ftCo_JumpAerial_Enter_Basic) replaces the speed with the stick times
  air_jump_h_multiplier, and from its first frame takes gravity, drifts
  (ftCommon_CalcSelfAccel_Drift, threat_ranges.air_accel) and moves (ft_80084DB0), as
  src/threat_lines.h's ThreatLines_DoubleJump flies it. Its peak is the last frame its
  speed is still up after gravity.
- Peach's, Yoshi's and Mewtwo's start at the same speed and drift the same way
  (ftCo_JumpAerial_Phys_Cb), but rise with their animation (ft_800851D0: TransN's change,
  times the model scale, as scripts/jump_tops.py walks it), so their peak is the frame
  TransN is highest. They rise for longer, so they go farther.
- Ness's drifts that speed on its own (ftNs_JumpAerial_Phys_Cb's init_h_vel) and adds
  TransN's change forward (its z, times the model scale and the facing), so he moves with
  his animation too. That's JumpAerialF's, the jump forward; JumpAerialB's goes about 2
  less, and the lines use the forward one both ways.
- Kirby's and Jigglypuff's five (ftCo_800D74A4) start at the stick times their special
  attributes' x8, and drift without the base push, at air_drift_stick_mul times xC up to
  air_drift_max times x10 (ftCo_JumpAerialF1_Phys, ft_80084E1C). Each has its own speed
  (x14, the first jump's first).

Each frame is single precision, as the game's floats are. Fox's and Falco's double jump
lines are a laser at the peak and Samus's a super missile, but the peak, and where the
fighter is at it, is the jump's: the same physics.

The Hop Peak Lines' highest double jumps go from a full hop's apex off the highest floor,
so they reach past its ends by a full hop's drift (src/hop_reach.h's HopReach, hop below)
and then each jump's (JumpLines.highest_reach). The Gecko codes, which can't work that out
live, store highest's sums (scripts/whole_cast_hop_peak_lines.py and hop_peak_lines.py),
and each short hop's and full hop's own drift, how far their lines go past each floor's ends.

Usage: python -I scripts/jump_reach.py [path/to/melee.iso]   (from the repository root)
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import jump_tops as jt  # noqa: E402
import threat_ranges as tr  # noqa: E402

r = tr.r
NESS, PEACH, YOSHI, MEWTWO = 8, 9, 14, 16
ANIMATED = {NESS, PEACH, YOSHI, MEWTWO}
FRAMES = 300


def basic(a):
    """A double jump's drift by its peak, and the frames it rises."""
    vx, vy, x, out, k = r(a['air_jump_h_mult']), r(a['jump_v_init'] * a['air_jump_v_mult']), 0.0, 0.0, 0
    for k in range(1, FRAMES):
        vy = max(r(vy - a['gravity']), -a['terminal'])
        vx = r(vx + tr.air_accel(vx, 1.0, a))
        x = r(x + vx)
        if not vy > 0:
            return out, k - 1
        out = x
    raise RuntimeError('never peaked')


def animated(ft, kind):
    """Ness's, Peach's, Yoshi's or Mewtwo's: (drift by TransN's peak, its frame)."""
    a = ft.a
    frames, curves, _ = ft.anim('JumpAerialF')
    z = curves.get((ft.transn, 7)) if kind == NESS else None

    def transn_z(frame):
        return z[min(frame, len(z) - 1)]

    vx, x, y, vy, peak, out, at = r(a['air_jump_h_mult']), 0.0, 0.0, 0.0, 0.0, 0.0, 0
    for k in range(1, FRAMES):
        forward = 0.0
        if k == 1:
            vy = 0.0  # Fighter_ChangeMotionState zeroes the first frame's change.
        elif k - 1 < frames:
            vy = r((ft.transn_y('JumpAerialF', k - 1) - ft.transn_y('JumpAerialF', k - 2)) * ft.scale)
            if z:
                forward = r((transn_z(k - 1) - transn_z(k - 2)) * ft.scale)
        else:
            vy = max(r(vy - a['gravity']), -a['terminal'])
        vx = r(vx + tr.air_accel(vx, 1.0, a))
        x = r(x + r(forward + vx))
        y = r(y + vy)
        if y > peak:
            peak, out, at = y, x, k
        if k > frames and vy < 0:
            return out, at
    raise RuntimeError('never peaked')


def multi(ft):
    """Kirby's or Jigglypuff's five jumps in the air: [(drift by its peak, frames it rises)]."""
    a, body = ft.a, ft.body
    ext = f.u32(body, ft.ftdata + 4)
    x8, xc, x10 = (f.f32(body, ext + o) for o in (0x8, 0xC, 0x10))
    accel, target = r(a['drift_mul'] * xc), r(a['drift_max'] * x10)
    out = []
    for speed in ft.multi:
        vx, vy, x, best, frames = r(x8), speed, 0.0, 0.0, 0
        for k in range(1, FRAMES):
            vy = max(r(vy - a['gravity']), -a['terminal'])
            vx = r(vx + tr.dash_run_accel(vx, accel, target, a['air_friction'], a['air_max_h']))
            x = r(x + vx)
            if not vy > 0:
                break
            best, frames = x, k
        out.append((best, frames))
    return out


def measure(iso, attrs=None):
    """([each kind's double jump drift, Mario to Roy], {Kirby and Jigglypuff: [their five]}).
    Each kind's attributes (threat_ranges' names) go into attrs if given, Nana's Popo's."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    reach, multis = [0.0] * len(jt.CAST), {}
    for kind, prefix in enumerate(jt.CAST):
        if prefix is None:
            continue
        ft = tr.Fighter(iso, prefix, kind, co)
        if attrs is not None:
            attrs[kind] = ft.a
        if kind in (jt.KIRBY, jt.JIGGLYPUFF):
            multis[kind] = [d for d, _ in multi(ft)]
            reach[kind] = multis[kind][0]
        elif kind in ANIMATED:
            reach[kind] = animated(ft, kind)[0]
        else:
            reach[kind] = basic(ft.a)[0]
    reach[jt.NANA] = reach[jt.POPO]
    if attrs is not None:
        attrs[jt.NANA] = attrs[jt.POPO]
    return reach, multis


def hop(a, velocity):
    """src/hop_reach.h's HopReach: how far a standing hop at `velocity` drifts out, the stick
    held out from its first frame, by the last frame it rises (tests/hop_reach.py's reach)."""
    l = tr.launch(0.0, min(a['jump_h_init'], a['jump_h_max']), velocity, 1.0, False, True, False, 0.0, 0.0)
    b, out = tr.body(l), 0.0
    for _ in range(1, FRAMES):
        tr.step(a, {'ecb_fall': 0.0}, l, b)
        if not b['vy'] > 0:
            break
        out = b['x']
    return out


def highest(iso, hops=None):
    """How far each highest double jump's line reaches past the highest floor's ends
    (JumpLines.highest_reach): a full hop's drift (hop), then each jump in the air's, as
    src/jump_lines.h's tables round them, added up in single precision as JumpLines_Measure
    does. ([each kind's double jump's, Mario to Roy], {Kirby and Jigglypuff: [their five]}).
    Each kind's (short hop's, full hop's) drift by its peak, JumpLines.reach, goes into hops if
    given, Nana's Popo's."""
    attrs = {}
    reach, multis = measure(iso, attrs)
    out, multi_out = [0.0] * len(jt.CAST), {}
    for kind, a in attrs.items():
        full = r(hop(a, a['jump_v_init']))
        if hops is not None:
            hops[kind] = (r(hop(a, a['hop_v_init'])), full)
        total, lines = full, []
        for d in multis.get(kind, [reach[kind]]):
            total = r(total + r(round(d, 4)))
            lines.append(total)
        out[kind] = lines[0]
        if kind in multis:
            multi_out[kind] = lines
    return out, multi_out


def table(reach, multis):
    lines = ['static const float JumpReach[FTKIND_ROY + 1] = {']
    for kind, d in enumerate(reach):
        lines.append(f'    {d:.4f}f, // {jt.NAMES[kind]}')
    lines += ['};', 'static const float MultiJumpReach[2][JUMP_LINES_MULTI] = {']
    for kind in (jt.KIRBY, jt.JIGGLYPUFF):
        lines.append('    {' + ', '.join(f'{d:.4f}f' for d in multis[kind]) + f'}}, // {jt.NAMES[kind]}')
    lines.append('};')
    return '\n'.join(lines)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('melee.iso')
    with open(path, 'rb') as iso:
        print(table(*measure(iso)))


if __name__ == '__main__':
    main()
