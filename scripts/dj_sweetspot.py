"""Each character's DJ Sweetspot (T13): where to double jump under a ledge to grab it at the
jump's peak, from a vanilla ISO. Prints src/dj_sweetspot.h's DJSweetspot_Jumps and
DJSweetspot_MultiJumps, or with --markdown docs/DJ-SWEETSPOT.md's table.

The rule (the decomp's mpColl_80046904 and mpColl_80044164):

- The game looks for a ledge only on a frame the fighter moves down (cur_pos.y < prev_pos.y),
  so a double jump can't grab one while it rises. Its first chance is the first frame after
  its peak.
- That frame's ledge-grab box sweeps from last frame's position to this one: its top is the
  higher position (the peak) plus cliffgrab_y_offset plus half of cliffgrab_height, so the
  jump grabs there if that reaches the ledge. Double jump lower and the box never gets there,
  so you fall away. Higher, and you still grab, but your character goes higher over the ledge
  than it needs to. The lowest is where your feet are on the line: the ledge, less the box's
  top, less the jump's rise.
- Its far side reaches cliffgrab_width past the side of your ECB toward the ledge, from where
  that frame leaves you. So with the stick held toward the ledge from the jump's first frame,
  you can start this far out: the drift through that frame, plus cliffgrab_width. The ECB
  isn't counted, so the lines stop a little short.

Every character's jumps in the air grab the same way: JumpAerialF and B (ftCo_JumpAerial_Coll,
ft_800835B0), Kirby's and Jigglypuff's JumpAerialF1 to F5 (ft_80082F28), each through
mpColl_80046904 with its ledge flag.

The jumps are moved as scripts/jump_reach.py moves them, in single precision:

- A double jump (ftCo_JumpAerial_Enter_Basic) starts at the full hop's speed times
  air_jump_v_multiplier, the stick times air_jump_h_multiplier across, and from its first frame
  takes gravity, drifts and moves (ft_80084DB0). Its rise is src/jump_lines.h's DoubleJumpRise.
- Ness's, Peach's, Yoshi's and Mewtwo's rise with their animation (ft_800851D0: TransN's change
  times the model scale; the first frame's is 0), then fall, and drift the same way (Ness also
  moves forward with TransN). Their peak is TransN's highest; the grab frame is the first after
  it that's lower.
- Kirby's and Jigglypuff's five (ftCo_800D74A4) each start at their own speed (special
  attributes x14), at x8 across, with their own drift (xC, x10), as JumpLines_Measure rises them.

Usage: python -I scripts/dj_sweetspot.py [path/to/melee.iso] [--markdown]   (from the repo root)
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import jump_reach as jr  # noqa: E402
import jump_tops as jt  # noqa: E402
import threat_ranges as tr  # noqa: E402

r = tr.r
FRAMES = 300


def basic(a):
    """A double jump: (rise to its peak, drift through the first frame it falls)."""
    vx, vy, x, y = r(a['air_jump_h_mult']), r(a['jump_v_init'] * a['air_jump_v_mult']), 0.0, 0.0
    for _ in range(1, FRAMES):
        vy = max(r(vy - a['gravity']), -a['terminal'])
        vx = r(vx + tr.air_accel(vx, 1.0, a))
        x = r(x + vx)
        if vy < 0:
            return y, x
        y = r(y + vy)
    raise RuntimeError('never fell')


def animated(ft, kind):
    """Ness's, Peach's, Yoshi's or Mewtwo's double jump, the forward one: (rise to TransN's
    peak, drift through the first frame after it that's lower)."""
    a = ft.a
    frames, curves, _ = ft.anim('JumpAerialF')
    z = curves.get((ft.transn, 7)) if kind == jr.NESS else None

    def transn_z(frame):
        return z[min(frame, len(z) - 1)]

    vx, x, y, vy, peak, at = r(a['air_jump_h_mult']), 0.0, 0.0, 0.0, 0.0, 0
    ys = [0.0]
    xs = [0.0]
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
        ys.append(y)
        xs.append(x)
        if y > peak:
            peak, at = y, k
        if k > frames and vy < 0:
            break
    for k in range(at + 1, len(ys)):
        if ys[k] < ys[k - 1]:
            return peak, xs[k]
    raise RuntimeError('never fell')


def multi(ft):
    """Kirby's or Jigglypuff's five jumps in the air: [(rise, drift through the first frame
    it falls)]."""
    a, body = ft.a, ft.body
    ext = f.u32(body, ft.ftdata + 4)
    x8, xc, x10 = (f.f32(body, ext + o) for o in (0x8, 0xC, 0x10))
    accel, target = r(a['drift_mul'] * xc), r(a['drift_max'] * x10)
    out = []
    for speed in ft.multi:
        vx, vy, x, y = r(x8), speed, 0.0, 0.0
        for _ in range(1, FRAMES):
            vy = max(r(vy - a['gravity']), -a['terminal'])
            vx = r(vx + tr.dash_run_accel(vx, accel, target, a['air_friction'], a['air_max_h']))
            x = r(x + vx)
            if vy < 0:
                break
            y = r(y + vy)
        out.append((y, x))
    return out


def grab_box(ft):
    """The ledge-grab box (FtCollDesc + 0x10): (width, y offset, height)."""
    return struct.unpack_from('>3f', ft.body, f.u32(ft.body, ft.ftdata + 0x44) + 0x10)


def measure(iso):
    """({kind: (rise, drift)} Mario to Roy, Nana's Popo's, {Kirby and Jigglypuff: [their five]},
    {kind: grab box})."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    jumps, multis, boxes = {}, {}, {}
    for kind, prefix in enumerate(jt.CAST):
        if prefix is None:
            continue
        ft = tr.Fighter(iso, prefix, kind, co)
        boxes[kind] = grab_box(ft)
        if kind in (jt.KIRBY, jt.JIGGLYPUFF):
            multis[kind] = multi(ft)
            jumps[kind] = multis[kind][0]
        elif kind in jr.ANIMATED:
            jumps[kind] = animated(ft, kind)
        else:
            jumps[kind] = basic(ft.a)
    jumps[jt.NANA], boxes[jt.NANA] = jumps[jt.POPO], boxes[jt.POPO]
    return jumps, multis, boxes


def table(jumps, multis):
    lines = ['static const DJSweetspotJump DJSweetspot_Jumps[FTKIND_ROY + 1] = {']
    for kind in range(len(jt.CAST)):
        rise, drift = jumps[kind]
        lines.append(f'    {{{rise:.4f}f, {drift:.4f}f}}, // {jt.NAMES[kind]}')
    lines += ['};', 'static const DJSweetspotJump DJSweetspot_MultiJumps[2][JUMP_LINES_MULTI] = {']
    for kind in (jt.KIRBY, jt.JIGGLYPUFF):
        lines.append('    {' + ', '.join(f'{{{rise:.4f}f, {drift:.4f}f}}' for rise, drift in multis[kind]) +
                     f'}}, // {jt.NAMES[kind]}')
    lines.append('};')
    return '\n'.join(lines)


def markdown(jumps, multis, boxes):
    out = ['| Character | Rise | Box top | Under the ledge | Drift | Box reach | Out from the ledge |',
           '| --- | --- | --- | --- | --- | --- | --- |']
    for kind in range(len(jt.CAST)):
        if kind == jt.NANA:
            continue
        width, y_offset, height = boxes[kind]
        top = r(y_offset + r(height * 0.5))
        rise, drift = jumps[kind]
        name = 'Ice Climbers (Popo)' if kind == jt.POPO else jt.NAMES[kind]
        out.append(f'| {name} | {rise:.2f} | {top:.2f} | **{rise + top:.2f}** | {drift:.2f} | {width:.2f} | '
                   f'**{drift + width:.2f}** |')
    return '\n'.join(out)


def main():
    args = sys.argv[1:]
    as_markdown = '--markdown' in args
    args = [arg for arg in args if arg != '--markdown']
    path = Path(args[0]) if args else Path('melee.iso')
    with open(path, 'rb') as iso:
        jumps, multis, boxes = measure(iso)
    print(markdown(jumps, multis, boxes) if as_markdown else table(jumps, multis))


if __name__ == '__main__':
    main()
