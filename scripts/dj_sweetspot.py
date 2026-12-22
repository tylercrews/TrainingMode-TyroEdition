"""Each character's DJ Sweetspot (T13): where to double jump under a ledge to grab it at the
jump's peak, from a vanilla ISO. Prints src/dj_sweetspot.h's DJSweetspot_Jumps,
DJSweetspot_MultiJumps, DJSweetspot_Backs and DJSweetspot_MultiBacks, or with --markdown
docs/DJ-SWEETSPOT.md's table.

The rule (the decomp's mpColl_80046904 and mpColl_80044164):

- The game looks for a ledge only on a frame the fighter moves down (cur_pos.y < prev_pos.y),
  so a double jump can't grab one while it rises. Its first chance is the first frame after
  its peak that moves it down. Link's, Ganondorf's and Kirby's first two come to a stop to
  within a rounding error, too little to move them, so theirs is a frame later.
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

The line is where the jump's rings show, not where your feet were before it. The rings are
graphic effect 0x403, which the jump's action script spawns on TopN: particle generator 0x5E,
one particle with no offset or speed, in a texture whose rings are centered. It's queued while
the script runs (efAsync_Spawn, before proc 9) and made after that frame's movement
(Fighter_procCollPos's efAsync_QueueFlush), then the particles run (efLib_particles_proc_main,
proc 15), so the rings show at your feet where that frame leaves you. Most scripts spawn it at
once, so that's the jump's first frame, already one frame's rise up. Captain Falcon's,
Ganondorf's, Peach's, Yoshi's and Zelda's wait for script frame 2, the jump's third frame.
Kirby's and Jigglypuff's jumps have no rings, so theirs is where they jump from.

From under the stage you drift out, away from it, and still grab as long as you face it. Yoshi,
Kirby and Jigglypuff turn around when the stick is more than 0.3 away on the jump's first frame
(ftYs_JumpAerial_Enter, ftCo_800D74A4), so theirs starts at the most stick that doesn't turn them
(BACK_STICK). `back` moves each jump that way, PATH points of it with the ECB's top and
half-width there (JumpAerialB's pose), which src/dj_sweetspot.h checks against the stage.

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
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import airdodge_ledge_lines as adl  # noqa: E402
import fighter_move_data as f  # noqa: E402
import jump_reach as jr  # noqa: E402
import jump_tops as jt  # noqa: E402
import threat_ranges as tr  # noqa: E402

r = tr.r
FRAMES = 300
RINGS = 0x403           # The double jump rings' graphic effect.
GFX = 10                # The action script's command that spawns one.
PATH = 8                # Points along a jump away from the stage (DJ_SWEETSPOT_PATH).
BACK_STICK = 23 / 80    # The most stick away that doesn't turn Yoshi, Kirby or Jigglypuff.


def basic(a):
    """A double jump: (rise to its peak, drift through the first frame it falls)."""
    vx, vy, x, y = r(a['air_jump_h_mult']), r(a['jump_v_init'] * a['air_jump_v_mult']), 0.0, 0.0
    for _ in range(1, FRAMES):
        vy = max(r(vy - a['gravity']), -a['terminal'])
        vx = r(vx + tr.air_accel(vx, 1.0, a))
        x = r(x + vx)
        if r(y + vy) < y:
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
            if r(y + vy) < y:
                break
            y = r(y + vy)
        out.append((y, x))
    return out


def ring_frame(ft, move):
    """The jump's frame (1 its first) whose movement its rings spawn after, or None without
    rings. The script's frame 0 runs as the jump starts, on its first frame."""
    p, frame = ft.scripts[move], 0
    for _ in range(100):
        word = f.u32(ft.body, p)
        op = word >> 26
        if op in (0, 5, 6, 7):  # Its end; no jump's rings are past a call or a jump.
            return None
        if op == 1:
            frame += word & 0x3FFFFFF
        elif op == 2:
            frame = word & 0x3FFFFFF
        elif op == GFX and f.u32(ft.body, p + 4) >> 16 == RINGS:
            return frame + 1
        p += 4 * (adl.COMMAND_WORDS[op - 10] if op >= 10 else 1)
    raise ValueError('the script runs on')


def back_move(kind, jump=0):
    """The action of a jump away from the stage that keeps facing it."""
    if kind in (jt.KIRBY, jt.JIGGLYPUFF):
        return f'JumpAerialF{jump + 1}'
    return 'JumpAerialF' if kind == jr.YOSHI else 'JumpAerialB'


def moved(ft, kind, jump=0, back=False):
    """Where each frame of a jump in the air leaves the fighter, [(out, up)] from (0, 0), through
    the first frame after its peak that it falls. The stick's held toward the ledge from its
    first frame, or (back) away from it, facing it: out is then away from it."""
    a = ft.a
    turns = kind in (jt.KIRBY, jt.JIGGLYPUFF, jr.YOSHI)
    move = back_move(kind, jump) if back else 'JumpAerialF'
    forward = -1 if back else 1

    def stick(k):
        return BACK_STICK if back and turns and k == 1 else 1.0

    multi_jump = kind in (jt.KIRBY, jt.JIGGLYPUFF)
    if multi_jump:
        ext = f.u32(ft.body, ft.ftdata + 4)
        x8, xc, x10 = (f.f32(ft.body, ext + o) for o in (0x8, 0xC, 0x10))
        vx, vy = r(stick(1) * x8), ft.multi[jump]
    else:
        vx, vy = r(stick(1) * a['air_jump_h_mult']), r(a['jump_v_init'] * a['air_jump_v_mult'])
    frames = z = None
    if kind in jr.ANIMATED:
        frames, curves, _ = ft.anim(move)
        z = curves.get((ft.transn, 7)) if kind == jr.NESS else None
    x = y = peak = 0.0
    out = [(x, y)]
    for k in range(1, FRAMES):
        step = 0.0
        if frames is not None and k == 1:
            vy = 0.0
        elif frames is not None and k - 1 < frames:
            vy = r((ft.transn_y(move, k - 1) - ft.transn_y(move, k - 2)) * ft.scale)
            if z:
                step = r((z[min(k - 1, len(z) - 1)] - z[min(k - 2, len(z) - 1)]) * ft.scale * forward)
        else:
            vy = max(r(vy - a['gravity']), -a['terminal'])
        if multi_jump:
            s = stick(k)
            vx = r(vx + tr.dash_run_accel(vx, r(s * a['drift_mul'] * xc), r(s * a['drift_max'] * x10),
                                          a['air_friction'], a['air_max_h']))
        else:
            vx = r(vx + tr.air_accel(vx, stick(k), a))
        last = y
        x, y = r(x + r(step + vx)), r(y + vy)
        out.append((x, y))
        peak = max(peak, y)
        # Peach's and Yoshi's dip before they rise, so only a fall after the top counts.
        if y < last and peak > 1 and all(later <= peak for later in rest(ft, move, frames, k, y)):
            return out
    raise RuntimeError('never fell')


def rest(ft, move, frames, k, y):
    """An animated jump's heights after frame k, at y there: none for the others."""
    if frames is None:
        return []
    at = ft.transn_y(move, min(k - 1, int(frames) - 1))
    return [y + (ft.transn_y(move, j) - at) * ft.scale for j in range(k, int(frames))]


def ecb(ft, move, frame):
    """The ECB's top over TopN and half its width at a frame of an action (mpColl_LoadECB_JObj,
    in the air, able to grab a ledge), the wider side."""
    world = ft.world(move, frame)
    bones = [world[ft.part_joint[p]] for p in ft.ecb_parts]
    xs, ys = [b[2][3] for b in bones], [b[1][3] for b in bones]
    left, right, bottom, top = min(xs), max(xs), min(ys), max(ys)
    if right - left < 10:
        right = (right - left) * .5
        left = -right
    return top, max(right, -left, 2.0)


def back(ft, kind, jump=0):
    """A jump away from the stage, facing it: PATH points spread evenly over its frames, the last
    the frame it can grab, [(out, up, the ECB's top, its half-width)]. The top and half-width are
    the most of the frames from halfway back to the last point to halfway on to the next."""
    path, move = moved(ft, kind, jump, True), back_move(kind, jump)
    last = len(path) - 1
    at = [(i * last + PATH // 2) // PATH for i in range(PATH + 1)]
    body = [ecb(ft, move, max(k - 1, 0)) for k in range(last + 1)]
    out = []
    for i in range(1, PATH + 1):
        near = body[(at[i - 1] + at[i]) // 2 if i > 1 else 0:(at[i] + at[min(i + 1, PATH)] + 1) // 2 + 1]
        out.append((*path[at[i]], max(top for top, _ in near), max(side for _, side in near)))
    return out


def rings(ft, kind, jump=0):
    """Where a jump's rings are from where the fighter was the frame before it: (up, out
    drifting toward the ledge, out drifting away from it). 0s for the jumps without any."""
    if kind in (jt.KIRBY, jt.JIGGLYPUFF):
        assert ring_frame(ft, f'JumpAerialF{jump + 1}') is None
        return 0.0, 0.0, 0.0
    k = ring_frame(ft, 'JumpAerialF')
    assert k == ring_frame(ft, back_move(kind))
    (x, y), (away, _) = moved(ft, kind)[k], moved(ft, kind, 0, True)[k]
    return y, x, away


def grab_box(ft):
    """The ledge-grab box (FtCollDesc + 0x10): (width, y offset, height)."""
    return struct.unpack_from('>3f', ft.body, f.u32(ft.body, ft.ftdata + 0x44) + 0x10)


def measure(iso):
    """({kind: (rise, drift)} Mario to Roy, Nana's Popo's, {Kirby and Jigglypuff: [their five]},
    {kind: grab box}, {kind: rings}, {kind: [each jump's path back]})."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    jumps, multis, boxes, ring, backs = {}, {}, {}, {}, {}
    for kind, prefix in enumerate(jt.CAST):
        if prefix is None:
            continue
        ft = tr.Fighter(iso, prefix, kind, co)
        boxes[kind] = grab_box(ft)
        ring[kind] = rings(ft, kind)
        backs[kind] = [back(ft, kind, jump) for jump in range(5 if kind in (jt.KIRBY, jt.JIGGLYPUFF) else 1)]
        if kind in (jt.KIRBY, jt.JIGGLYPUFF):
            multis[kind] = multi(ft)
            jumps[kind] = multis[kind][0]
        elif kind in jr.ANIMATED:
            jumps[kind] = animated(ft, kind)
        else:
            jumps[kind] = basic(ft.a)
    for each in (jumps, boxes, ring, backs):
        each[jt.NANA] = each[jt.POPO]
    return jumps, multis, boxes, ring, backs


def path_row(path):
    """A path's row: out and up in hundredths, the ECB's top and half-width in tenths, rounded up."""
    return '{' + ', '.join(f'{{{round(x * 100)}, {round(y * 100)}, {math.ceil(top * 10)}, {math.ceil(side * 10)}}}'
                           for x, y, top, side in path) + '}'


def table(jumps, multis, ring, backs):
    lines = ['static const DJSweetspotJump DJSweetspot_Jumps[FTKIND_ROY + 1] = {']
    for kind in range(len(jt.CAST)):
        lines.append('    {' + ', '.join(f'{v:.4f}f' for v in (*jumps[kind], *ring[kind])) + f'}}, // {jt.NAMES[kind]}')
    lines += ['};', 'static const DJSweetspotJump DJSweetspot_MultiJumps[2][JUMP_LINES_MULTI] = {']
    for kind in (jt.KIRBY, jt.JIGGLYPUFF):
        lines.append(f'    {{ // {jt.NAMES[kind]}')
        lines += [f'        {{{rise:.4f}f, {drift:.4f}f, 0, 0, 0}},' for rise, drift in multis[kind]]
        lines.append('    },')
    lines += ['};', 'static const DJSweetspotBack DJSweetspot_Backs[FTKIND_ROY + 1][DJ_SWEETSPOT_PATH] = {']
    for kind in range(len(jt.CAST)):
        lines.append(f'    {path_row(backs[kind][0])}, // {jt.NAMES[kind]}')
    lines += ['};', 'static const DJSweetspotBack DJSweetspot_MultiBacks[2][JUMP_LINES_MULTI][DJ_SWEETSPOT_PATH] = {']
    for kind in (jt.KIRBY, jt.JIGGLYPUFF):
        lines.append(f'    {{ // {jt.NAMES[kind]}')
        lines += [f'        {path_row(path)},' for path in backs[kind]]
        lines.append('    },')
    lines.append('};')
    return '\n'.join(lines)


def markdown(jumps, multis, boxes, ring, backs):
    out = ['| Character | Rise | Box top | Rings up | Under the ledge | Drift | Box reach | Rings over | '
           'Out from the ledge | In under the stage |',
           '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for kind in range(len(jt.CAST)):
        if kind == jt.NANA:
            continue
        width, y_offset, height = boxes[kind]
        top = r(y_offset + r(height * 0.5))
        rise, drift = jumps[kind]
        up, over, away = ring[kind]
        name = 'Ice Climbers (Popo)' if kind == jt.POPO else jt.NAMES[kind]
        out.append(f'| {name} | {rise:.2f} | {top:.2f} | {up:.2f} | **{rise + top - up:.2f}** | {drift:.2f} | '
                   f'{width:.2f} | {over:.2f} | **{drift + width - over:.2f}** | '
                   f'{backs[kind][0][-1][0] - away:.2f} |')
    return '\n'.join(out)


def main():
    args = sys.argv[1:]
    as_markdown = '--markdown' in args
    args = [arg for arg in args if arg != '--markdown']
    path = Path(args[0]) if args else Path('melee.iso')
    with open(path, 'rb') as iso:
        jumps, multis, boxes, ring, backs = measure(iso)
    print(markdown(jumps, multis, boxes, ring, backs) if as_markdown else table(jumps, multis, ring, backs))


if __name__ == '__main__':
    main()
