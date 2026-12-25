"""Do a special from standing with the game's own code, for Crouch Cancel Training's spacing.

scripts/move_sim.py flies a move that starts in the air. This starts it on the ground with a press of B, like the event's
CPU does, and follows it through every state to the frame they're standing again: its own physics, its script's flags,
its helpless fall and that landing's lag. It adds what the ground needs to tests/recovery_sim.py's fighter:

- The floor is flat and endless. The game's ground checks find it while the feet are on it, and its air checks once the
  bottom of the collision box comes down to it (the pose's, from scripts/fighter_ecb_pose.py, or the feet for as long as
  a jump or a lift holds it there).
- A script can lift its fighter off the ground (command 25), which is how Marth's up-B leaves it.
- The action table says whether the animation moves the fighter (its flags' top bit), at 0x594.

Nobody's hit, so a move that changes when it connects (its deal damage callback, 0x21C0, or its own checks) isn't what
it would be from there on.

Usage: python scripts/special_flight.py [character index ...]
       Every special's states, with the frames of each and where it goes. Frame 0 is the press.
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
STICK = {'N': (0, 0), 'S': (127, 0), 'Hi': (0, 127), 'Lw': (0, -127)}
WAIT, LANDING, FALL_SPECIAL_LANDING = 14, 42, 43
GROUND_VEL, FORCED, FLAGS, FALL_LANDING_LENGTH = 0xEC, 0x78, 0x594, 0x2EC
LONGEST = 400
# The CPU at the end of a frame, when its hitboxes are checked: its state and the animation's frame, where it is, and how
# high the bottom of its collision box is, which is what lands.
At = namedtuple('At', 'state frame x y low')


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
    GROUND_CHECKS = range(0x8004A000, 0x8004CA00)
    allowed = rs.Fighter.allowed + [(0x8008C9C0, 0x8008D7F0), (0x800CB110, 0x800CB6EC), (0x800D5AEC, 0x800D5F58)]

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
        self.lifts = []
        super().enter(state, change, start, speed)
        action = self.action(state)
        self.put(FLAGS, self.flags_of(action) if action >= 0 else 0, '>I')
        if action >= 0:
            for track in self.motion[action][0].values():  # The last pose holds, and nothing's keyed past it.
                if len(track) > 2 and track[-1] == 0 and abs(track[-2]) > .01:
                    track[-1] = track[-2]
            script = self.ft.actions[action][2]
            self.lifts = [lift for lift in lifts(self.ft.body, script) if lift[0] >= start] if script else []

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
        if flags & 1 or self.get(rs.VEL + 4) > 0 or self.get(rs.POS + 4) + self.foot > 0:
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
        elif address in self.GROUND_CHECKS:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, int(self.get(rs.POS + 4) <= .001))
        else:
            return super().block(uc, address, size, extra)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    def answer(self, value):
        self.uc.reg_write(sim.UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', value))[0])

    # A frame, in the game's order: the animation, the input, then the physics and collision.
    def stand(self, facing=1.):
        self.reset()
        self.foot = 0.
        self.put(rs.FACING, facing)
        self.put(rs.AIR, 0, '>I')
        self.enter(WAIT, 0, 0, 1)
        self.names.clear()
        self.put(FALL_LANDING_LENGTH, float(self.ft.length(self.action(FALL_SPECIAL_LANDING))))

    def animate(self):
        self.put(rs.POS_DELTA + 4, self.get(rs.POS + 4) - self.get(rs.PREV_POS + 4))
        self.uc.mem_write(sim.FIGHTER + rs.PREV_POS, bytes(self.uc.mem_read(sim.FIGHTER + rs.POS, 12)))
        self.advance()
        self.call(self.get(rs.CALLBACKS + 4, '>I'), sim.GOBJ)

    def move(self):
        self.call(rs.UPDATE, sim.GOBJ)
        lock = self.get(rs.COLL_LOCK, '>i')
        if lock > 0:
            self.put(rs.COLL_LOCK, lock - 1, '>i')
        self.uc.mem_write(sim.FIGHTER + rs.COLL_LAST, bytes(self.uc.mem_read(sim.FIGHTER + rs.COLL + 4, 12)))
        self.uc.mem_write(sim.FIGHTER + rs.COLL + 4, bytes(self.uc.mem_read(sim.FIGHTER + rs.POS, 12)))
        self.call(self.get(rs.CALLBACKS + 0xC, '>I'), sim.GOBJ)

    def start(self, which):
        """The game's own entry for a special, as its B does from standing (ftCo_SpecialS_CheckInput and the like)."""
        self.call(self.word(GROUND_ENTER[which] + 4 * self.kind), sim.GOBJ)

    def where(self):
        y = self.get(rs.POS + 4)
        return At(self.state, self.frame, self.get(rs.POS), y, y + self.foot if self.get(rs.AIR, '>I') else y)

    def press_b(self, which, frames=LONGEST, hold=0):
        """[At]: the end of every frame from the press (0) to the last before they're standing again, or None if they
        never are. So its length is the first frame a shield could be up. The stick's held ahead for the `hold` frames
        after the press."""
        self.stand()
        self.now = 0
        self.press(sim.B, *STICK[which], 0, 0)
        self.call(rs.INPUT, sim.GOBJ)
        self.start(which)
        out = []
        for n in range(1, frames):
            self.move()
            out.append(self.where())
            self.now = n
            self.animate()
            if self.state == WAIT:
                return out
            self.press(0, 127 if n <= hold else 0, 0, 0, 0)
            self.call(rs.INPUT, sim.GOBJ)
        return None


def main():
    kinds = [int(a) for a in sys.argv[1:]] or [k for k in range(27) if k != 11]
    for kind in kinds:
        flier = Flier(kind)
        for which in GROUND_ENTER:
            path = flier.press_b(which)
            runs = []
            for n, at in enumerate(path or []):
                if not runs or runs[-1][0] != at.state:
                    runs.append([at.state, n, n, at.x, 0.])
                runs[-1][2:] = n, at.x, max(runs[-1][4], at.y)
            print(f'{flier.name[:14]:14} {which:2} ' + (' | '.join(
                f'{s} {a}-{b}, x {x:.1f}' + (f', up {y:.1f}' if y > .05 else '') for s, a, b, x, y in runs) +
                f' | shields {len(path)}' if path else 'never stands again by itself'))


if __name__ == '__main__':
    main()
