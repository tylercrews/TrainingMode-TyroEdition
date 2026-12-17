"""Compare a boost grab with a jump-canceled grab that comes out on the same frame, out of a
dash and out of a run: how many frames each takes and how far its grab box reaches. The tables
in notes/frame-curiosities/FOX-BOOST-GRAB.md come from this (Fox, the default).

A boost grab is a dash attack turned into a dash grab: A in a dash or run, then shield (L, R,
any analog press or Z: Fighter_procInput sets HSD_PAD_LR for each) within the next PlCo 0x68
frames. Everything is walked frame by frame in single precision from the ISO's attributes,
scripts and animations, with the game's own code (the Melee decomp's names):

- Each frame runs the animation and script (Fighter_procAnim), then the state's interrupts
  (Fighter_procInput, the IASA), then its physics (Fighter_procUpdate). A state an interrupt
  enters runs its physics on that frame, which is the move's frame 1. The ground speed moves
  the fighter each frame after that frame's ground acceleration (ftCommon_SetSelfMovement...).
- The dash and run are threat_ranges.py's: the dash starts from standing at
  dash_initial_velocity and speeds up toward dash_max_velocity; it becomes Run on the frame
  its script sets command variable 0, and a run at full speed holds it.
- Dash attack (ftCo_AttackDash_CheckInput): A in a run, or in a dash after its first PlCo 0x44
  frames (those give forward smash, ftCo_Dash_IASA) through frame PlCo 0x4C. Entering it starts
  the boost window (ftCo_AttackDash_SetMv0). If its animation is root motion (the action's
  x594_b0), its physics (ft_80085030) sets the ground speed to TransN's forward change that
  frame, times the model scale, throwing the run's speed away; otherwise it slides with PlCo
  0x50 * ground_friction. It runs its first frame at entry (ftAnim_8006EBA4), so its frame k
  moves TransN(k) - TransN(k - 1).
- The boost (ftCo_800D8AE0, dash attack's IASA, from its frame 2): with shield held and the
  window not run out it becomes a dash grab; each frame without, the window counts down. So
  shield on dash attack frame 2 to PlCo 0x68 + 1. Shield already held when A is pressed is a
  plain dash grab: the run's and the dash's interrupts check ftCo_800D8A38 first.
- The dash grab and standing grab (ftCo_CatchDash_Phys, ftCo_Catch_Phys) keep the speed they
  start with and lose PlCo 0x64 * ground_friction a frame. A boost grab slides off the speed
  of dash attack's last frame.
- The JC grab: jump (KneeBend), then Z on a later jumpsquat frame (ftCo_KneeBend_IASA checks
  ftCo_Catch_CheckInput; Z on the jump's own frame is a dash grab, which the run checks first).
  Jumpsquat loses ground_friction a frame, doubled above walk_max_vel (ft_80084F3C), and leaves
  the ground on its frame jump_startup_time + 1 (ftCo_KneeBend_Anim, before the IASA).
- A grab an interrupt enters doesn't run its script at entry, so a script event at frame F
  fires on the move's frame F + 1 (Fox's standing grab on 7, its well-known frame), and the
  boxes are out through the frame the script ends them. A box's center is its offset in its
  bone's world matrix (lb_8000B1CC; TopN's carries the model scale) and its radius is the
  script's size (lbColl_80007ECC: times the player's scale, 1). Its reach is the center plus
  the radius, forward, after that frame's movement (Fighter_procCollPos runs before
  Fighter_procGrabColl).

Reach is measured from where the fighter was before frame 1, in Melee units, facing right,
stick held all the way forward, on flat ground.

Usage: python -I scripts/boost_grab_reach.py [path/to/melee.iso] [Pl??] [--frames]
       --frames adds the frame-by-frame walk of the boost grab and the JC grab out of a run.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import threat_ranges as tr  # noqa: E402
import airdodge_ledge_lines as adl  # noqa: E402

r = tr.r
HITBOX, TERMINATE_ALL = 11, 16  # Script opcodes 0x2C and 0x40.
SCRIPT_UNITS = r(0.003906)  # ftAction_80071028's hitbox size and offset scale.
NAMES = {'PlFx': 'Fox', 'PlFc': 'Falco'}


def read_common(iso):
    """threat_ranges' PlCo values, and the ones the dash attack and grabs use."""
    body, roots = f.archive(f.read_file(iso, 'PlCo.dat'))
    c = f.u32(body, roots['ftLoadCommonData'])
    return dict(tr.read_common(iso), fsmash_window=f.f32(body, c + 0x44), dash_attack_window=f.f32(body, c + 0x4C),
                attack_dash_friction=f.f32(body, c + 0x50), catch_friction=f.f32(body, c + 0x64),
                boost_window=f.f32(body, c + 0x68))


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def script_events(ft, move):
    """[(script frame, opcode, words)] of an action's script, following gotos and subroutines."""
    body, p = ft.body, ft.scripts[move]
    frame, stack, out = 0, [], []
    for _ in range(1000):
        word = f.u32(body, p)
        op = word >> 26
        assert op not in (3, 4, 8), 'script loops and animation timers are not followed'
        if op == 0:
            return out
        if op == 1:
            frame += word & 0x3FFFFFF
        elif op == 2:
            frame = word & 0x3FFFFFF
        elif op == 5:
            stack.append(p + 8)
            p = f.u32(body, p + 4)
            continue
        elif op == 6:
            p = stack.pop()
            continue
        elif op == 7:
            p = f.u32(body, p + 4)
            continue
        n = adl.COMMAND_WORDS[op - 10] if op >= 10 else 1
        out.append((frame, op, [f.u32(body, p + 4 * i) for i in range(n)]))
        p += 4 * n
    raise ValueError('the script runs on')


class Grab:
    """An action's grab: the script frames its boxes come out and go away, and the boxes as
    (part, radius, (x, y, z) offset)."""

    def __init__(self, ft, move):
        self.ft, self.move, self.start, self.end, self.boxes = ft, move, None, None, []
        for frame, op, w in script_events(ft, move):
            if op == HITBOX:
                assert (w[0] >> 9) & 3 == 0, 'common bone ids are not followed'
                assert self.start in (None, frame), 'boxes out on different frames'
                self.start = frame
                offset = (s16(w[1] & 0xFFFF), s16(w[2] >> 16), s16(w[2] & 0xFFFF))
                self.boxes.append(((w[0] >> 11) & 0x7F, r((w[1] >> 16) * SCRIPT_UNITS),
                                   tuple(r(v * SCRIPT_UNITS) for v in offset)))
            elif op == TERMINATE_ALL and self.start is not None and self.end is None:
                self.end = frame
        assert self.boxes and self.end, move
        assert not ft.anim(move)[2], move + ' is root motion: its physics would replace the speed'

    def active(self):
        """The move frames its boxes are out, for a move an interrupt enters."""
        return range(self.start + 1, self.end + 1)

    def reach(self, move_frame):
        """How far forward of TopN its boxes reach on a move frame (the animation's frame - 1)."""
        world = self.ft.world(self.move, move_frame - 1)
        out = None
        for part, radius, off in self.boxes:
            m = world[self.ft.part_joint[part]][2]
            z = r(r(m[0] * off[0] + m[1] * off[1] + m[2] * off[2] + m[3]) + radius)
            out = z if out is None else max(out, z)
        return out


class Model:
    def __init__(self, iso, prefix):
        kind = tr.jt.CAST.index(prefix)
        self.ft = tr.Fighter(iso, prefix, kind, f.archive(f.read_file(iso, 'PlCo.dat')))
        self.c = read_common(iso)
        self.name = NAMES.get(prefix, prefix)
        self.grabs = {'catch': Grab(self.ft, 'Catch'), 'catchdash': Grab(self.ft, 'CatchDash')}
        self.run_frame = self.ft.cmd_var0_frame('Dash')
        frames, curves, self.dash_attack_root = self.ft.anim('AttackDash')
        z = curves.get((self.ft.transn, 7), [0.0] * (frames + 1))
        s = r(self.ft.scale)  # ftCommon_GetModelScale: the player's scale (1) times model_scaling.
        self.dash_attack_steps = [0.0] + [r(r(z[k] * s) - r(z[k - 1] * s)) for k in range(1, len(z))]

    def check(self, state, k, nxt):
        """Whether the state on its frame k can be interrupted into nxt."""
        c, a = self.c, self.ft.a
        if nxt == 'attackdash':
            return state == 'run' or (state == 'dash' and c['fsmash_window'] < k <= c['dash_attack_window'])
        if nxt in ('kneebend', 'catchdash') and state in ('dash', 'run'):
            return state == 'run' or k >= 2
        if nxt == 'catchdash':
            return state == 'attackdash' and 2 <= k <= c['boost_window'] + 1
        if nxt == 'catch':
            return state == 'kneebend' and 2 <= k <= a['jump_startup_time']
        return False

    def walk(self, start, plan, last):
        """Frames 1 to last from start ('stand': the dash starts on frame 1; 'run': already at full
        speed), entering plan's {frame: state} by interrupts. [(state, its frame, x, speed)]."""
        a, c = self.ft.a, self.c
        top = a['dash_max_velocity']
        if start == 'stand':
            assert 1 not in plan, 'the dash starts on frame 1'
            state, k, gr = None, 0, 0.0
            plan = dict(plan)
            plan[1] = 'dash'
        else:
            state, k, gr = 'run', 0, top
        x, out = 0.0, []
        for t in range(1, last + 1):
            if t in plan:
                assert state is None or self.check(state, k + 1, plan[t]), (state, k + 1, plan[t])
                state, k = plan[t], 0
            elif state == 'dash' and k + 1 == self.run_frame:
                state, k = 'run', 0
            k += 1
            accel2 = 0.0
            if state == 'dash':
                if k == 1:
                    acc, accel2 = 0.0, r(a['dash_initial_velocity'] - gr)
                else:
                    acc = tr.dash_run_accel(gr, r(a['dash_accel_mul'] + a['dash_accel_base']), top,
                                            r(a['ground_friction'] * c['friction_mul']), a['ground_max_h'])
            elif state == 'run':
                assert gr == top, 'the run is at full speed'
                acc = 0.0
            elif state == 'attackdash':
                if self.dash_attack_root:
                    acc = r(self.dash_attack_steps[k] - gr)
                else:
                    acc = tr.deaccel(gr, r(c['attack_dash_friction'] * a['ground_friction']))
            elif state in ('catch', 'catchdash'):
                acc = tr.deaccel(gr, r(c['catch_friction'] * a['ground_friction']))
            elif state == 'kneebend':
                assert k <= a['jump_startup_time'], 'left the ground'
                friction = a['ground_friction']
                if abs(gr) > a['walk_max_vel']:
                    friction = r(friction * c['above_walk'])
                acc = tr.deaccel(gr, friction)
            x = r(x + r(gr + acc))
            gr = r(r(gr + acc) + accel2)
            out.append((state, k, x, gr))
        return out

    def attempt(self, start, plan):
        """A plan ending in a grab: {'out': its active frames, 'reach': [reach on each],
        'speed': the speed it starts sliding from, 'frames': walk()'s}."""
        entry = max(plan)
        grab = self.grabs[plan[entry]]
        out = [entry + m - 1 for m in grab.active()]
        frames = self.walk(start, plan, out[-1])
        reach = [r(frames[t - 1][2] + grab.reach(frames[t - 1][1])) for t in out]
        speed = frames[entry - 2][3] if entry >= 2 else (self.ft.a['dash_max_velocity'] if start == 'run' else 0.0)
        return dict(out=out, reach=reach, speed=speed, frames=frames)

    # The plans, by the frame their grab comes out on (the first active frame).
    def boost(self, a_frame, late):
        return {a_frame: 'attackdash', a_frame + late: 'catchdash'}

    def jc(self, out):
        jump = out - self.grabs['catch'].start - 1
        return {jump: 'kneebend', jump + 1: 'catch'}

    def dash_grab(self, out):
        return {out - self.grabs['catchdash'].start: 'catchdash'}


def inputs(plan, start):
    names = {'attackdash': 'A', 'catchdash': 'shield', 'kneebend': 'jump', 'catch': 'Z'}
    keys = sorted(plan)
    words = []
    for t in keys:
        name = names[plan[t]]
        if plan[t] == 'catchdash' and len(keys) == 1:
            name = 'Z'
        words.append(f'{name} {t}')
    if start == 'stand':
        words.insert(0, 'dash 1')
    return ', '.join(words)


def row(label, model, start, plan):
    got = model.attempt(start, plan)
    out = got['out']
    return (f'| {label} | {inputs(plan, start)} | {out[0]}–{out[-1]} | {got["speed"]:.3f} | '
            + ' | '.join(f'{v:.2f}' for v in got['reach']) + ' |'), got


def tables(model):
    c = model.c
    lates = range(1, int(c['boost_window']) + 1)
    first_a = int(c['fsmash_window']) + 1
    lines = []
    head = ['| Grab | Inputs (frame) | Grab box out | Speed it slides from | Reach, first frame | Reach, second frame |',
            '| --- | --- | --- | --- | --- | --- |']
    for start, a_frame, title in (('run', 1, 'Out of a full-speed run (frame 1 is the first input)'),
                                  ('stand', first_a, 'Out of a dash from standing (frame 1 is the dash)')):
        lines += [f'### {title}', ''] + head
        for late in lates:
            plan = model.boost(a_frame, late)
            text, got = row(f'Boost grab, shield {late} after A', model, start, plan)
            t = got['out'][0]
            lines.append(text)
            lines.append(row('JC grab, same frame', model, start, model.jc(t))[0])
            lines.append(row('Dash grab, same frame', model, start, model.dash_grab(t))[0])
        lines += ['', 'Each one as soon as it can:', ''] + head
        earliest = 1 if start == 'run' else 2
        lines.append(row('Boost grab, shield 2 after A', model, start, model.boost(a_frame, 2))[0])
        lines.append(row('JC grab', model, start, {earliest: 'kneebend', earliest + 1: 'catch'})[0])
        lines.append(row('Dash grab', model, start, {earliest: 'catchdash'})[0])
        lines.append('')
    return lines


def frame_table(model, start, plan):
    got = model.attempt(start, plan)
    lines = ['| Frame | State (its frame) | Moved | Position | Speed after |', '| --- | --- | --- | --- | --- |']
    prev = 0.0
    for t, (state, k, x, gr) in enumerate(got['frames'], 1):
        lines.append(f'| {t} | {state} ({k}) | {x - prev:.3f} | {x:.3f} | {gr:.3f} |')
        prev = x
    return lines


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    iso_path = next((a for a in args if a.lower().endswith('.iso')), 'melee.iso')
    prefix = next((a for a in args if a.startswith('Pl')), 'PlFx')
    with open(iso_path, 'rb') as iso:
        model = Model(iso, prefix)
    ft, c = model.ft, model.c
    print(f'{model.name}: dash attack root motion {model.dash_attack_root}, its first steps '
          + ', '.join(f'{v:.3f}' for v in model.dash_attack_steps[1:6]))
    for grab in model.grabs.values():
        boxes = '; '.join(f'part {p} r {rad:.3f} at {off}' for p, rad, off in grab.boxes)
        print(f'{grab.move}: out on frames {grab.start + 1}-{grab.end}, forward reach {grab.reach(grab.start + 1):.3f} '
              f'({boxes})')
    print(f'run speed {ft.a["dash_max_velocity"]}, dash becomes Run on frame {model.run_frame}, '
          f'boost window {c["boost_window"]}, no dash attack in the dash before frame {c["fsmash_window"] + 1}, '
          f'grab friction {r(c["catch_friction"] * ft.a["ground_friction"])}')
    print()
    for line in tables(model):
        print(line)
    if '--frames' in sys.argv:
        boost = model.boost(1, 2)
        out = model.attempt('run', boost)['out'][0]
        for label, start, plan in (('Boost grab out of a run, shield 2 after A', 'run', boost),
                                   ('JC grab out of a run, out on the same frame', 'run', model.jc(out))):
            print(f'\n{label}\n')
            for line in frame_table(model, start, plan):
                print(line)


if __name__ == '__main__':
    main()
