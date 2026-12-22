"""Compare the ways to turn a full-speed run around and go the other way: turning the run
(TurnRun), a crouch dashback, a crouch that walks out and dashes back, a run-crouch-dash-turnaround
and a wavedash back. The tables in
notes/frame-curiosities/RUN-TURNAROUND.md come from this (Fox, the default).

Everything is walked frame by frame in single precision from the ISO's attributes, scripts and
animations, with the game's own code (the Melee decomp's names), the way boost_grab_reach.py
walks a grab:

- Each frame runs the animation and its Anim callback (Fighter_procAnim), then the state's
  interrupts (Fighter_procInput, the IASA), then its physics (Fighter_procUpdate). A state an
  interrupt enters runs its physics on that frame. The physics sets ground acceleration 1 and
  maybe 2; the fighter moves the ground speed plus acceleration 1, and then the speed takes
  both, which are cleared (Fighter_procUpdate).
- Run (ftCo_Run_Phys) speeds toward stick * dash_max_velocity by stick * dash_accel_mul +/-
  dash_accel_base, tapered by 1 - speed / target times PlCo 0x5C, with ground_friction times
  PlCo 0x60 above it (ftCommon_CalcGroundAccel_DashRun). The walk starts at full speed.
- RunBrake (ftCo_RunBrake_Phys) slows by ground_friction times PlCo 0x60. Run's IASA brakes once
  the stick's x is under PlCo 0x58 either way, and RunBrake's IASA crouches (Squat) from its
  second frame with the stick down. Squat, SquatWait and Turn slow by ground_friction, doubled
  above walk_max_vel (ft_80084F3C, PlCo 0x6C). Squat's animation ends into SquatWait in its Anim
  callback, and SquatWait's IASA runs on that frame: a crouch's first dash or turn is on its
  Squat's frame (length) + 1, which Dolphin shows as RunBrake 1, Squat 6 and SquatWait 1.
- A smash input back out of SquatWait or Wait is a smash turn (ftCo_Turn_Enter_Smash): it turns
  on its next frame (ftCo_Turn_Anim_Inner) and dashes that frame with the stick still back
  (ftCo_Turn_IASA). A smash input forward out of SquatWait dashes (ftCo_Dash_Enter(gobj, 1)), and
  that dash can't dash back while its frame is at most PlCo 0x44 (ftCo_Dash_IASA). Its entry runs
  its first frame (ftAnim_8006EBA4), so its frame is its count + 1, and its 4th count is the first
  that can: the turn comes 4 frames after the dash.
- SquatWait stands up (SquatRv) once the stick's y is over PlCo 0x94 (-0.625), if it isn't a smash
  input. SquatRv can't dash or turn, but walks (ftCo_Walk_CheckInput: the stick toward the facing
  at PlCo 0x24 or more), and Walk smash turns like SquatWait. Walk's physics
  (ftWalkCommon_800E0060) is Run's, with walk_accel_mul, walk_accel_base, walk_max_vel, PlCo
  0x30's taper and plain ground_friction.
- ftCo_Dash_Enter sets ground acceleration 2 to dash_initial_velocity toward the new facing,
  less the speed, so it dashes at dash_initial_velocity, unless the fighter is sliding the other
  way, when it adds the whole of it: a dash back out of a forward slide starts at the slide less
  dash_initial_velocity. Its first frame's physics is skipped (mv.dash.x0), so it moves at the
  old speed. Then ftCo_Dash_Phys speeds it like Run, untapered, and it becomes Run on the frame
  its script sets command variable 0 with the stick held.
- TurnRun (ftCo_TurnRun_Phys) with the stick back speeds the fighter back by stick *
  dash_accel_mul + dash_accel_base with no friction, through 0, toward stick * dash_max_velocity.
  With the stick neutral or forward it slows by ground_friction times PlCo 0x60 instead. Its
  script sets command variable 1, which pauses its animation (ftCo_TurnRun_Anim) until the
  slide has stopped (speed toward the old facing at most 0.01); then it turns and plays on, and
  at its end it runs (fn_800CA644, the stick at PlCo 0x58 or more toward the new facing). An
  animation ends when its frame reaches its length (ftAnim_IsFramesRemaining). TurnRun's starts
  at 0, so a script event at frame F fires on the state's frame F + 1; Squat's starts at 1
  (ftCo_Squat_Enter runs its first frame, ftAnim_8006EBA4), so its 8 end on its 7th.
- The wavedash back is threat_ranges.py's: jumpsquat (KneeBend, out of Run's IASA) slides with
  ft_80084F3C's friction for jump_startup_time frames, the air dodge on the frame it leaves the
  ground, back at the shallowest angle, replaces the momentum and decays a frame, and the landing
  slides with friction through its PlCo 0x344 frames of lag. A smash turn back out of the Wait
  after it turns and dashes.

Positions are from where the fighter was before frame 1, in Melee units, positive forward (the
way it ran), on flat ground. Frame 1 is the first input. The stick is held all the way back
once it goes back.

Usage: python -I scripts/run_turnaround.py [path/to/melee.iso] [Pl??] [--frames] [--cast]
       --frames adds each technique's walk frame by frame; --cast adds a row for each character.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import threat_ranges as tr  # noqa: E402
import airdodge_ledge_lines as adl  # noqa: E402

r = tr.r
LAST = 40  # Frames walked.
STOPPED = r(0.01)  # ftCo_TurnRun_Anim: the slide has stopped.


def read_common(iso):
    """threat_ranges' PlCo values, and the run's and dash's."""
    body, roots = f.archive(f.read_file(iso, 'PlCo.dat'))
    c = f.u32(body, roots['ftLoadCommonData'])
    return dict(tr.read_common(iso), smash=f.f32(body, c + 0x3C), no_dashback=f.f32(body, c + 0x44),
                brake_x=f.f32(body, c + 0x58), taper=f.f32(body, c + 0x5C), walk_stick=f.f32(body, c + 0x24),
                walk_taper=f.f32(body, c + 0x30), stand_y=f.f32(body, c + 0x94))


def cmd_var_frame(ft, move, var):
    """The script frame that sets command variable var to nonzero, as threat_ranges'
    cmd_var0_frame finds variable 0's."""
    body, p = ft.body, ft.scripts[move]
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
        elif op == adl.SET_VARIABLE and (word >> 24) & 3 == var and word & 0xFFFFFF:
            return frame
        p += 4 * (adl.COMMAND_WORDS[op - 10] if op >= 10 else 1)
    raise ValueError('the script runs on')


class Model:
    def __init__(self, iso, prefix):
        kind = tr.jt.CAST.index(prefix)
        self.ft = tr.Fighter(iso, prefix, kind, f.archive(f.read_file(iso, 'PlCo.dat')))
        self.a, self.c = self.ft.a, read_common(iso)
        self.name = tr.NAMES[kind]
        self.squat = self.ft.frames('Squat')
        self.run_frame = self.ft.cmd_var0_frame('Dash')
        self.turnrun = self.ft.frames('TurnRun')
        self.turnrun_pause = cmd_var_frame(self.ft, 'TurnRun', 1)
        self.jump = int(self.a['jump_startup_time'])
        assert self.run_frame is not None and self.run_frame <= self.ft.frames('Dash'), 'the dash runs on'
        assert self.turnrun_pause is not None, 'TurnRun turns'

    # The states' ground acceleration 1.
    def friction(self, gr):
        """ft_80084F3C: ground_friction, doubled above walking speed."""
        friction = self.a['ground_friction']
        if abs(gr) > self.a['walk_max_vel']:
            friction = r(friction * self.c['above_walk'])
        return tr.deaccel(gr, friction)

    def turn_friction(self):
        return r(self.a['ground_friction'] * self.c['friction_mul'])

    def accel_target(self, stick):
        """getAccelAndTarget."""
        a = self.a
        accel = r(r(stick * a['dash_accel_mul']) + (a['dash_accel_base'] if stick > 0 else -a['dash_accel_base']))
        return accel, r(stick * a['dash_max_velocity'])

    def dash(self, gr, stick):
        accel, target = self.accel_target(stick)
        return tr.dash_run_accel(gr, accel, target, self.turn_friction(), self.a['ground_max_h'])

    def run(self, gr, stick):
        accel, target = self.accel_target(stick)
        if target:
            frac = r(gr / target)
            if 0 < frac < 1:
                accel = r(accel * r(r(1 - frac) * self.c['taper']))
        return tr.dash_run_accel(gr, accel, target, self.turn_friction(), self.a['ground_max_h'])

    def walk(self, gr, stick):
        """ftWalkCommon_800E0060: Run's, with the walk's attributes and plain ground friction."""
        a = self.a
        accel = r(r(stick * a['walk_accel_mul']) + (a['walk_accel_base'] if stick > 0 else -a['walk_accel_base']))
        target = r(stick * a['walk_max_vel'])
        if target:
            frac = r(gr / target)
            if 0 < frac < 1:
                accel = r(accel * r(r(1 - frac) * self.c['walk_taper']))
        return tr.dash_run_accel(gr, accel, target, a['ground_friction'], a['ground_max_h'])

    def turnrun_accel(self, gr, stick, accel_mul):
        """ftCo_TurnRun_Phys."""
        accel, target = self.accel_target(stick)
        friction = self.turn_friction()
        if not target or not accel_mul * accel < 0:
            return tr.deaccel(gr, friction)
        if accel > 0:
            if r(gr + accel) > target:
                accel = r(accel - friction)
                if r(gr + accel) < target:
                    accel = r(target - gr)
        elif r(gr + accel) < target:
            accel = r(accel + friction)
            if r(gr + accel) > target:
                accel = r(target - gr)
        return accel

    def dash_enter(self, gr, facing):
        """ftCo_Dash_Enter's ground acceleration 2."""
        init = r(facing * self.a['dash_initial_velocity'])
        return init if gr * facing < 0 else r(init - gr)


class Walk:
    """A walk out of a full-speed run, facing forward: [(state, its frame, x, speed, facing)]."""

    def __init__(self, model):
        self.m, self.x, self.gr, self.facing = model, 0.0, model.a['dash_max_velocity'], 1
        self.state, self.k, self.out = 'Run', 0, []

    def enter(self, state):
        self.state, self.k = state, 0

    def step(self, accel, accel2=0.0):
        self.k += 1
        self.x = r(self.x + r(self.gr + accel))
        self.gr = r(r(self.gr + accel) + accel2)
        self.out.append((self.state, self.k, self.x, self.gr, self.facing))

    def frames(self): return len(self.out)

    def crouch(self):
        """Down out of the run: RunBrake's frame, then Squat's, up to the frame SquatWait can act."""
        m = self.m
        self.enter('RunBrake')
        self.step(tr.deaccel(self.gr, m.turn_friction()))
        self.enter('Squat')
        for _ in range(m.squat - 1):
            self.step(m.friction(self.gr))

    def smash_turn(self):
        self.enter('Turn')
        self.step(self.m.friction(self.gr))
        self.facing = -self.facing

    def dash_on(self, stick, last=LAST):
        """A dash, out of a turn, its stick held, into Run."""
        m = self.m
        self.enter('Dash')
        self.step(0.0, m.dash_enter(self.gr, self.facing))
        while self.frames() < last:
            if self.state == 'Dash' and self.k + 1 == m.run_frame:
                self.enter('Run')
            accel = m.dash(self.gr, stick) if self.state == 'Dash' else m.run(self.gr, stick)
            self.step(accel)


BACK = -1.0


def crouch_dashback(m):
    """Down, then back on SquatWait's first frame."""
    w = Walk(m)
    w.crouch()
    w.smash_turn()
    w.dash_on(BACK)
    return w.out


def crouch_walk_dashback(m):
    """Down, the stick to the middle on SquatWait's first frame (it stands up), forward on the next
    (SquatRv walks), then back (Walk smash turns)."""
    w = Walk(m)
    w.crouch()
    w.enter('SquatRv')
    w.step(m.friction(w.gr))
    w.enter('Walk')
    w.step(m.walk(w.gr, 1.0))
    w.smash_turn()
    w.dash_on(BACK)
    return w.out


def rcdt(m, hold_forward=False):
    """Down, forward on SquatWait's first frame, then back on the dash's first frame that can."""
    w = Walk(m)
    w.crouch()
    w.enter('Dash')
    w.step(0.0, m.dash_enter(w.gr, w.facing))
    for _ in range(int(m.c['no_dashback']) - 1):
        w.step(m.dash(w.gr, 1.0 if hold_forward else 0.0))
    w.smash_turn()
    w.dash_on(BACK)
    return w.out


def turnrun(m, neutral=False):
    """Back out of the run, held, or let go until it turns."""
    w = Walk(m)
    w.enter('TurnRun')
    anim, rate, paused = 0, 1, False
    stick = BACK
    w.step(m.turnrun_accel(w.gr, stick, 1))
    while w.frames() < LAST:
        anim += rate  # procAnim, then ftCo_TurnRun_Anim.
        if not paused and anim >= m.turnrun_pause:
            rate, paused = 0, True
        elif paused and rate == 0 and w.gr <= STOPPED:
            rate, w.facing = 1, -w.facing
        stick = BACK if w.facing < 0 or not neutral else 0.0
        if anim >= m.turnrun:
            assert stick * w.facing >= m.c['brake_x']
            w.enter('Run')
            break
        w.step(m.turnrun_accel(w.gr, stick, 1))
    while w.frames() < LAST:
        w.step(m.run(w.gr, BACK))
    return w.out


def wavedash_back(m):
    """Jump, the air dodge back on the frame it leaves the ground, then a smash turn and a dash."""
    w = Walk(m)
    w.enter('KneeBend')
    for _ in range(m.jump):
        w.step(m.friction(w.gr))
    w.enter('EscapeAir')
    vx = r(r(m.c['dodge_speed'] * r(BACK * tr.WD_COS)) * m.c['dodge_decay'])
    w.step(r(vx - w.gr))  # Replaces the speed; the frame moves at it.
    w.gr = max(-m.a['ground_max_h'], min(vx, m.a['ground_max_h']))
    w.enter('LandingFallSpecial')
    for _ in range(int(m.c['dodge_landing'])):
        w.step(m.friction(w.gr))
    w.smash_turn()
    w.dash_on(BACK)
    return w.out


# (name, walk, its inputs, in the cast table)
TECHNIQUES = [
    ('Crouch dashback', crouch_dashback, lambda m: f'down 1, back {m.squat + 1}', True),
    ('Crouch, walk out, dashback', crouch_walk_dashback,
     lambda m: f'down 1, neutral {m.squat + 1}, forward {m.squat + 2}, back {m.squat + 3}', True),
    ('Run-crouch-dash-turnaround', rcdt,
     lambda m: f'down 1, forward {m.squat + 1}, back {m.squat + 1 + int(m.c["no_dashback"])}', True),
    ('Run-crouch-dash-turnaround, forward held', lambda m: rcdt(m, True),
     lambda m: f'down 1, forward {m.squat + 1}, back {m.squat + 1 + int(m.c["no_dashback"])}', False),
    ('Turn the run (TurnRun), back held', turnrun, lambda m: 'back 1', True),
    ('Turn the run, let go until it turns', lambda m: turnrun(m, True), lambda m: 'back 1, neutral 2, back once turned',
     False),
    ('Wavedash back, then dash back', wavedash_back,
     lambda m: f'jump 1, air dodge {m.jump + 1}, back {m.jump + 2 + int(m.c["dodge_landing"])}', True),
]


def first(out, test):
    return next((t for t, frame in enumerate(out, 1) if test(t, frame)), f'after {LAST}')


def summary(out):
    """When it faces back, first moves back, gets behind where it started, and dashes or runs back."""
    moves = [out[0][2]] + [r(out[t][2] - out[t - 1][2]) for t in range(1, len(out))]
    faces = first(out, lambda t, s: s[4] < 0)
    return dict(faces=faces, moves_back=first(out, lambda t, s: moves[t - 1] < 0),
                behind=first(out, lambda t, s: s[2] < 0),
                going=first(out, lambda t, s: s[0] in ('Dash', 'Run') and s[4] < 0),
                farthest=max(s[2] for s in out), x20=out[19][2], x30=out[29][2], v30=out[29][3])


def table(model):
    lines = ['| Technique | Inputs (frame) | Faces back | First moves back | Dashing or running back | '
             'Farthest forward | Behind the start | Position on frame 20 | Position on frame 30 | Speed on frame 30 |',
             '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for name, walk, inputs, _ in TECHNIQUES:
        s = summary(walk(model))
        lines.append(f'| {name} | {inputs(model)} | {s["faces"]} | {s["moves_back"]} | {s["going"]} | '
                     f'{s["farthest"]:.2f} | {s["behind"]} | {s["x20"]:.2f} | {s["x30"]:.2f} | {s["v30"]:.3f} |')
    return lines


def frame_table(out):
    lines = ['| Frame | State (its frame) | Position | Speed after | Facing |', '| --- | --- | --- | --- | --- |']
    for t, (state, k, x, gr, facing) in enumerate(out, 1):
        lines.append(f'| {t} | {state} ({k}) | {x:.3f} | {gr:.3f} | {"forward" if facing > 0 else "back"} |')
    return lines


def cast_table(iso):
    rows = [(name, walk) for name, walk, _, in_cast in TECHNIQUES if in_cast]
    lines = ['| Character | Jumpsquat | ' + ' | '.join(name for name, _ in rows) + ' |',
             '| --- | --- | ' + ' | '.join('---' for _ in rows) + ' |']
    for prefix in tr.jt.CAST:
        if prefix is None:
            continue
        model = Model(iso, prefix)
        cells = [str(summary(walk(model))['behind']) for _, walk in rows]
        lines.append(f'| {model.name} | {model.jump} | ' + ' | '.join(cells) + ' |')
    return lines


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    iso_path = next((a for a in args if a.lower().endswith('.iso')), 'melee.iso')
    prefix = next((a for a in args if a.startswith('Pl')), 'PlFx')
    with open(iso_path, 'rb') as iso:
        model = Model(iso, prefix)
        a, c = model.a, model.c
        print(f'{model.name}: run {a["dash_max_velocity"]}, walk {a["walk_max_vel"]}, friction {a["ground_friction"]} '
              f'(x{c["friction_mul"]} braking, turning and dashing, x{c["above_walk"]} above walking speed '
              f'otherwise), dash {a["dash_initial_velocity"]} + {r(a["dash_accel_mul"] + a["dash_accel_base"])} a '
              f'frame, Squat {model.squat} frames, dash runs on frame {model.run_frame}, TurnRun {model.turnrun} '
              f'frames pausing at {model.turnrun_pause}, walk {a["walk_accel_mul"]} + {a["walk_accel_base"]} a frame '
              f'from stick {c["walk_stick"]}, jumpsquat {model.jump}, air dodge {c["dodge_speed"]} '
              f'x{c["dodge_decay"]}, landing {c["dodge_landing"]}')
        print()
        for line in table(model):
            print(line)
        if '--frames' in sys.argv:
            for name, walk, _, _ in TECHNIQUES:
                print(f'\n{name}\n')
                for line in frame_table(walk(model)):
                    print(line)
        if '--cast' in sys.argv:
            print()
            for line in cast_table(iso):
                print(line)


if __name__ == '__main__':
    main()
