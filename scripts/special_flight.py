"""Do a special from standing with the game's own code, for Crouch Cancel Training's spacing.

scripts/move_sim.py flies a move that starts in the air. This starts standing, presses what the event's CPU does (B, or a
jump and then B, as a list of Inputs), and follows it through every state to the frame a shield could be up: its own
physics, its script's flags, its helpless fall and its landing's lag. It adds what the ground needs to
tests/recovery_sim.py's fighter:

- The floor is flat and endless. The game's ground checks find it while the feet are on it, and its air checks once the
  bottom of the collision box comes down to it (the pose's, from scripts/fighter_ecb_pose.py, or the feet for as long as
  a jump or a lift holds it there).
- A script can lift its fighter off the ground (command 25), which is how Marth's up-B leaves it.
- The action table says whether the animation moves the fighter (its flags' top bit), at 0x594.

Nobody's hit, so a move that changes when it connects (its deal damage callback, 0x21C0, or its own checks) isn't what
it would be from there on.

Usage: python scripts/special_flight.py [character index ...]
       Every special's states from the ground and from a short hop, with the frames of each and where it goes. Frame 0
       is the first press.
"""
from collections import namedtuple
from pathlib import Path
import struct
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'tests'), str(ROOT / 'scripts')]
import jump_tops  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as rs  # noqa: E402
import recovery_windows as rw  # noqa: E402

GROUND_ENTER = {'N': 0x803C167C, 'S': 0x803C13E8, 'Hi': 0x803C1784, 'Lw': 0x803C1700}  # Each kind's (ftData).
STICK = {'N': (0, 0), 'S': (127, 0), 'Hi': (0, 127), 'Lw': (0, -127), 'Eased': (127, 0)}
WAIT, KNEEBEND, FALL_SPECIAL_LANDING = 14, 24, 43
X, FIGHTER_CLASS = 0x400, 4
GROUND_VEL, FORCED, FLAGS, FALL_LANDING_LENGTH, HELD = 0xEC, 0x78, 0x594, 0x2EC, 0x65C
STICK_TIMERS = 0x670, 9  # Frames since the stick and the triggers last moved, a byte each, up to 0xFE.
LONGEST = 400
# The CPU at the end of a frame, when its hitboxes are checked: its state and the animation's frame, where it is, and how
# high the bottom of its collision box is, which is what lands.
At = namedtuple('At', 'state frame x y low')
# What's held from one frame to another, both counted from the first press: a STICK way with B, or JUMP, or the stick
# without a button (TILTS), or nothing, to WAIT. EASED is a side-B with the stick there well before the B, which some moves
# are another one for. L is held from the last one on, which is what shields. Three aren't held: CHARGED, the punch or shot
# wound up before the B (`at` is how far, or 0 for all the way), ROLL, what a random number comes out as (`at`), as the
# event's RNGControl has them (Judge's, Luigi's misfire, which is 1 for one and 2 for none, and Peach's turnip), and STRUCK,
# someone hitting the move that waits for it, like a Counter.
Input = namedtuple('Input', 'at until how')
JUMP, AHEAD, BEHIND, ABOVE, BELOW = 'jump', 'ahead', 'behind', 'above', 'below'
EASED, WAITS, CHARGED, ROLL, STRUCK = 'Eased', 'wait', 'charged', 'roll', 'struck'
TILTS = {AHEAD: (127, None), BEHIND: (-127, None), ABOVE: (None, 127), BELOW: (None, -127)}  # The stick by itself.
CHARGES = {3: (0x222C, 10), 13: (0x2230, 7), 16: (0x2234, 7)}  # What Donkey Kong, Samus and Mewtwo store, and the most.
PEACH, FACE_ROLL, FACES = 9, 0x802BD3F0, (0, 0, 52, 56, 57)  # Where her turnip's face is picked, and the number for each.
FACED = 0x30
SAUSAGE_ROLL, LAST_SAUSAGES = 0x8014E5EC, (0x2240, 0x2244)  # Where Chef's sausage is, and the two it can't be.
STICKS, SHIELD_HIT, WAITING, HIT_FROM = (0x620, 0x630), 0x21C4, 0x221B, 0x19AC  # What a Counter does when it's hit, and whether it would.
DETECTED, DETECTS = 0x20AC, 0x21F4  # Who a hitbox that only looks for someone has found, and what the move does then.
# Rollout and Egg Roll work out what their first hitbox does from their speed, turn it off when they're too slow, and swap its
# group every so often, which can let it hit again. The rest are only their script's.
ROLLERS, HITBOX, SET_DAMAGE = (14, 15), 0x914, 0x8007ABD0
# Some specials turn and stretch the body: ftPartSetRotX, Y and Z on a part, and a scale written to its joint.
TURNS, PART_OF, SCALE = {0x8007592C: 0, 0x80075AF0: 1, 0x80075CB4: 2}, 0x8007500C, sim.JOBJ + 0x2C
ROLL_SCALE = {14: 0x222C, 15: 0x2230}  # Where a roller keeps the size it goes back to.
ATTRIBUTES, ZIP, ZIP_TURN = 0x2D4, {(12, 354), (23, 354)}, 0x68  # A zip along the floor, which turns with its slope.
LUIGI, GAW, JUDGE_ODDS, MISFIRE_ODDS = 17, 24, 0x34, 0x44  # In their own attributes: a weight for each, and 1 in so many.
LOOPS = {(5, 342), (5, 345)}  # Bowser's fire counts how many times its animation has been around.
DEAL_DAMAGE = 0x21C0  # What a move does to itself when it hits.
# The callbacks a change of state clears (Fighter_ChangeMotionState).
CLEARED = 0x21B0, 0x21BC, 0x21C0, 0x21C4, 0x21C8, 0x21CC, 0x21D0, 0x21D4, 0x21D8, 0x21DC, 0x21E4, 0x21F0, 0x21F4, 0x21F8


def lifts(body, p):
    """A script's own changes between the ground and the air, as (frame, 0 for the ground or 1 or 2 for the air)
    (ftAction_80071998). The frames are move_sim.script_flags()'s."""
    now, loops, calls, out = -1, [], [], []
    for _ in range(5000):
        word = sim.f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0 or now > 400:
            break
        if op == 1:
            now += low
        elif op == 2:
            now = low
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
            p = sim.f.u32(body, p + 4)
            continue
        elif op == 6:
            p = calls.pop()
            continue
        elif op == 7:
            p = sim.f.u32(body, p + 4)
            continue
        elif op == 25:
            out.append((max(now, 0), low))
        p += 4 * (rw.WORDS[op - 10] if op >= 10 else 1)
    return out


class Flier(rs.Fighter):
    """A character on an endless floor at 0."""
    WAIT_ENTER, LENGTH, RATE, FRICTION = 0x8008A2BC, 0x8006F484, 0x8006F190, 0x8004CA6C
    KNEEBEND_ENTER, SHIELD = 0x800CB4E0, 0x80091A4C  # What an interrupt asks to shield (ftCo_80091A4C).
    GROUND_CHECKS = range(0x8004A000, 0x8004CA00)
    misfires, face, rolled, bend = False, 0, None, {}
    allowed = rs.Fighter.allowed + [(0x8008C9C0, 0x8008D7F0), (0x8007B1B8, 0x8007B23C), (0x800CB110, 0x800CB6EC), (0x800D5AEC, 0x800D5F58)]

    def __init__(self, kind):
        nothing = SimpleNamespace(mem_read=lambda at, size: bytes(size), mem_write=lambda *_: None)
        symbols = dict.fromkeys(('sim_out', 'fighters', 'attributes', 'sim_fighter'), 0)
        name = next(n for n, prefix in rs.CPUS.items() if 'Pl' + prefix == jump_tops.CAST[kind])
        super().__init__(SimpleNamespace(cpu=nothing, symbols=symbols), name)
        self.stage, self.side, self.lifts = None, 1, []
        self.ledge, self.blast, self.lines = rs.STAGES['Final Destination']
        self.table_at = next(at for root, at in sim.f.archive(self.ft.archive)[1].items() if root.startswith('ftData'))

    def show(self): pass

    def flags_of(self, action):
        table = sim.f.u32(self.ft.body, self.table_at + 0x0C)
        return sim.f.u32(self.ft.body, table + 0x18 * action + 0x10)

    def enter(self, state, change, start, speed):
        self.lifts, self.bend = [], {}
        self.uc.mem_write(SCALE, bytes(12))
        self.put(FACED, self.get(rs.FACING))  # Some moves go by the way they faced when they began.
        for callback in CLEARED:
            self.put(callback, 0, '>I')
        super().enter(state, change, start, speed)
        action = self.action(state)
        self.put(FLAGS, self.flags_of(action) if action >= 0 else 0, '>I')
        if action >= 0:
            for track in self.motion[action][0].values():  # The last pose holds, and nothing's keyed past it.
                if len(track) > 2 and track[-1] == 0 and abs(track[-2]) > .01:
                    track[-1] = track[-2]
            script = self.ft.actions[action][2]
            self.lifts = [lift for lift in lifts(self.ft.body, script) if lift[0] >= start] if script else []
            if self.kind in ROLLERS:
                self.rolled = None
                self.put(HITBOX, int(bool(script and rw.walk(self.ft.body, script, 2)['hit'])), '>I')
                self.put(HITBOX + 4, 0, '>I')

    def advance(self):
        super().advance()
        if (self.kind, self.state) in LOOPS and self.frame >= self.length:
            self.frame -= self.length
            self.put(0x894, self.frame)

    def script(self):
        super().script()
        while self.lifts and self.lifts[0][0] <= self.frame:
            _, how = self.lifts.pop(0)
            self.put(rs.AIR, int(how > 0), '>I')
            if how:
                self.put(rs.COLL_LOCK, 10 if how == 1 else 5, '>i')
            if how == 2:  # ftCommon_8007D60C, which stops them too.
                self.put(GROUND_VEL, 0.)
                self.put(FORCED, 0.)

    # The floor.
    def bottom(self):
        """The collision box's bottom over the feet."""
        return self.posed()[1]

    def touch(self, flags, box):
        if self.get(rs.COLL_LOCK, '>i') <= 0:
            self.foot = self.bottom()
        if flags & 1 or self.get(rs.VEL + 4) > 0:
            return 0
        self.slack = min(self.slack, abs(self.get(rs.POS + 4) + self.foot))
        if self.get(rs.POS + 4) + self.foot > 0:
            return 0
        self.put(rs.POS + 4, 0.)
        self.put(rs.COLL + 8, 0.)
        return 1

    def block(self, uc, address, size, extra):
        if address == self.LENGTH:
            self.answer(self.length)
        elif address == self.FRICTION:
            self.answer(1.)
        elif address == self.RATE:
            self.speed = struct.unpack('>d', struct.pack('>Q', uc.reg_read(sim.UC_PPC_REG_FPR0 + 1)))[0]
        elif address == self.WAIT_ENTER:
            self.enter(WAIT, 0, 0, 1)
        elif address == self.SHIELD:
            self.shields |= bool(self.get(HELD, '>I') & sim.L)
            uc.reg_write(sim.UC_PPC_REG_0 + 3, 0)
        elif address in self.GROUND_CHECKS:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, int(self.get(rs.POS + 4) <= .001))
        elif address in TURNS:
            self.bend[uc.reg_read(sim.UC_PPC_REG_0 + 4), TURNS[address]] = struct.unpack(
                '>d', struct.pack('>Q', uc.reg_read(sim.UC_PPC_REG_FPR0 + 1)))[0]
        elif address == PART_OF:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, uc.reg_read(sim.UC_PPC_REG_0 + 4))
        elif address == SET_DAMAGE:
            self.rolled = uc.reg_read(sim.UC_PPC_REG_0 + 4)
        elif address == sim.RANDI and self.misfires:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, 0)
        elif address == sim.RANDI and uc.reg_read(sim.UC_PPC_REG_LR) == FACE_ROLL:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, self.face)
        elif address == sim.RANDI and uc.reg_read(sim.UC_PPC_REG_LR) == SAUSAGE_ROLL and self.sausage:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, self.sausage - 1)
        else:
            return super().block(uc, address, size, extra)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    def answer(self, value):
        self.uc.reg_write(sim.UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', value))[0])

    # A frame, in the game's order: the animation, the input, then the physics and collision.
    def stand(self, facing=1.):
        self.reset()
        self.foot, self.slack, self.shields = 0., 1000., False
        self.put(rs.FACING, facing)
        self.put(rs.AIR, 0, '>I')
        self.enter(WAIT, 0, 0, 1)
        self.names.clear()
        if self.kind in ROLL_SCALE:
            self.uc.mem_write(sim.FIGHTER + ROLL_SCALE[self.kind], struct.pack('>3f', 1, 1, 1))
        # It's been standing a while. A neutral B in the air within 20 frames of moving the stick can turn it around.
        self.uc.mem_write(sim.FIGHTER + STICK_TIMERS[0], b'\xFE' * STICK_TIMERS[1])
        self.put(FALL_LANDING_LENGTH, float(self.ft.length(self.action(FALL_SPECIAL_LANDING))))

    def animate(self):
        self.put(rs.POS_DELTA + 4, self.get(rs.POS + 4) - self.get(rs.PREV_POS + 4))
        self.uc.mem_write(sim.FIGHTER + rs.PREV_POS, bytes(self.uc.mem_read(sim.FIGHTER + rs.POS, 12)))
        self.advance()
        self.call(self.get(rs.CALLBACKS + 4, '>I'), sim.GOBJ)

    def physics(self):
        self.call(rs.UPDATE, sim.GOBJ)

    def late(self):
        """What comes after the collision. scripts/item_flight.py has some."""

    def move(self):
        self.physics()
        lock = self.get(rs.COLL_LOCK, '>i')
        if lock > 0:
            self.put(rs.COLL_LOCK, lock - 1, '>i')
        self.uc.mem_write(sim.FIGHTER + rs.COLL_LAST, bytes(self.uc.mem_read(sim.FIGHTER + rs.COLL + 4, 12)))
        self.uc.mem_write(sim.FIGHTER + rs.COLL + 4, bytes(self.uc.mem_read(sim.FIGHTER + rs.POS, 12)))
        self.call(self.get(rs.CALLBACKS + 0xC, '>I'), sim.GOBJ)
        self.late()

    def start(self, which):
        """The game's own entry for a special, as its B does from standing (ftCo_SpecialS_CheckInput and the like)."""
        self.call(self.word(GROUND_ENTER['S' if which == EASED else which] + 4 * self.kind), sim.GOBJ)

    def caught(self):
        """Someone in front hits a move that waits for it."""
        if self.get(WAITING, '>B') & 0x80 and self.get(SHIELD_HIT, '>I'):
            self.put(HIT_FROM, self.get(rs.FACING))
            self.call(self.get(SHIELD_HIT, '>I'), sim.GOBJ)

    def found(self):
        """A hitbox that only looks for someone touches them."""
        if self.get(DETECTS, '>I'):
            self.uc.mem_write(sim.GOBJ, struct.pack('>H', FIGHTER_CLASS))
            self.put(DETECTED, sim.GOBJ, '>I')
            self.call(self.get(DETECTS, '>I'), sim.GOBJ)

    def where(self):
        y = self.get(rs.POS + 4)
        return At(self.state, self.frame, self.get(rs.POS), y, y + self.foot if self.get(rs.AIR, '>I') else y)

    def hold(self, inputs, n):
        """Hold what the inputs have on this frame."""
        held, x, y, inputs = 0, 0, 0, [one for one in inputs if one.how not in (CHARGED, ROLL, STRUCK)]
        for one in inputs:
            if one.at <= n <= one.until:
                held |= X if one.how == JUMP else sim.B if one.how in STICK else 0
                over, up = STICK.get(one.how) or TILTS.get(one.how, (None, None))
                x, y = x if over is None else over, y if up is None else up
                if one.how == EASED:
                    for at in STICKS:
                        self.put(at, 1.)
        if n > max(one.until for one in inputs):
            held = sim.L
        self.press(held, x, y, 0, 0)

    def prepare(self, inputs):
        """What the event sets before the first press."""
        for one in inputs:
            if one.how == CHARGED:
                at, most = CHARGES[self.kind]
                self.put(at, one.at or most, '>I')
            elif one.how == ROLL and self.kind == GAW:
                for n in range(9):
                    self.put(JUDGE_ODDS + 4 * n, 2 * (n == one.at - 1), '>i', sim.SPECIAL)
                self.sausage = one.at
                for at in LAST_SAUSAGES:  # So that it's from all 5.
                    self.put(at, -1, '>i')
            elif one.how == ROLL and self.kind == PEACH:
                self.face = FACES[one.at]
            elif one.how == ROLL:
                self.put(MISFIRE_ODDS, 0. if one.at == 1 else 8., '>f', sim.SPECIAL)
                self.misfires = one.at == 1

    def attempt(self, inputs, frames=LONGEST, hit=None, contact=None):
        """[At]: the end of every frame from the first press (0) to the last before a shield could be up, or None if it
        never could. So its length is the first frame of a shield. Afterwards `slack` is how near the collision box's
        bottom came to the floor on the frame before a landing, or past it on that one, whichever's nearer. It hits
        someone at the end of frame `hit`, with the hitlag left out, and `reacts` is whether that does anything to it. A
        hitbox that only looks for someone finds them at the end of frame `contact`."""
        self.stand()
        self.now, self.misfires, self.sausage, self.reacts = 0, False, 0, False
        self.prepare(inputs)
        self.hold(inputs, 0)
        self.call(rs.INPUT, sim.GOBJ)
        if inputs[0].how == JUMP:
            self.call(self.KNEEBEND_ENTER, sim.GOBJ, 3)  # As its X does (ftCo_Jump_CheckInput).
        else:
            self.start(inputs[0].how)
        out, last = [], max(one.until for one in inputs)
        self.bends = []  # How the body's turned, as ((part, axis), angle)s, and the scale it's been given.
        self.first = []  # A roller's first hitbox on each frame: its damage, whether it's on, and its group.
        for n in range(1, frames):
            self.move()
            out.append(self.where())
            scale = struct.unpack('>3f', self.uc.mem_read(SCALE, 12))
            if (self.kind, self.state) in ZIP:
                self.bend[2, 0] = struct.unpack('>f', self.uc.mem_read(self.get(ATTRIBUTES, '>I') + ZIP_TURN, 4))[0]
            self.bends.append((tuple(sorted(self.bend.items())), scale if any(scale) else None))
            self.first.append((self.rolled, *(self.get(HITBOX + at, '>I') for at in (0, 4))) if self.kind in ROLLERS else None)
            if n - 1 == hit and self.get(DEAL_DAMAGE, '>I'):
                self.reacts = True
                self.call(self.get(DEAL_DAMAGE, '>I'), sim.GOBJ)
            if n - 1 == contact:
                self.found()
            self.now = n
            self.animate()
            if any(one.how == STRUCK and one.at == n for one in inputs):
                self.caught()  # Where the event's think is in a frame.
            self.hold(inputs, n)
            if self.state == WAIT:
                again = next((one.how for one in inputs if one.at == n and one.how in STICK), None)
                if again:  # A second special, like throwing what the first one pulled.
                    self.start(again)
                elif n > last:
                    return out
            self.call(rs.INPUT, sim.GOBJ)
            if self.shields:  # Out of a landing's lag.
                return out
        return None

    def squat(self):
        """The first frame in the air of a jump pressed on 0."""
        return next(n for n, at in enumerate(self.attempt([Input(0, 0, JUMP)])) if at.state != KNEEBEND)


def main():
    kinds = [int(a) for a in sys.argv[1:]] or [k for k in range(27) if k != 11]
    for kind in kinds:
        flier = Flier(kind)
        rise = flier.squat() + 5
        for which, hop in ((which, hop) for which in GROUND_ENTER for hop in (False, True)):
            path = flier.attempt([Input(0, 0, JUMP), Input(rise, rise, which)] if hop else [Input(0, 0, which)])
            runs = []
            for n, at in enumerate(path or []):
                if not runs or runs[-1][0] != at.state:
                    runs.append([at.state, n, n, at.x, 0.])
                runs[-1][2:] = n, at.x, max(runs[-1][4], at.y)
            print(f'{flier.name[:14]:14} {"hop, " if hop else "":5}{which:2} ' + (' | '.join(
                f'{s} {a}-{b}, x {x:.1f}' + (f', up {y:.1f}' if y > .05 else '') for s, a, b, x, y in runs) +
                f' | shields {len(path)}' if path else 'never stands again by itself'))


if __name__ == '__main__':
    main()
