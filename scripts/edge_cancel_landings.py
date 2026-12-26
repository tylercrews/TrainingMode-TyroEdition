"""Land aerials by a platform's edge with the game's own code, and see how each landing ends.

scripts/wallride.py's fighter and stage: the ISO's collision lines, loaded by the game (mpLibLoad), and the game's
collision (mpColl). Here the fighter starts in an aerial just over a floor, so the game lands it, slides it with its
own friction and decides at the edge what becomes of it. What's stood in for is the animation's clock.

    frame 0         it lands: the landing's state starts, with the speed it had
    frame 1 and on  friction, then the move, then the edge check

How it can end (END_*): it slides off into Fall, it stops on the edge in a teeter, or it stands the landing out.

Run from the repository root, with melee.iso there:
    python scripts/edge_cancel_landings.py            each rule, for a few characters
"""
from pathlib import Path
import struct
import sys
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'scripts')]
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
import wallride  # noqa: E402
from unicorn.ppc_const import UC_PPC_REG_0, UC_PPC_REG_FPR0, UC_PPC_REG_LR, UC_PPC_REG_PC  # noqa: E402

WAIT, FALL, LANDING, LANDING_SPECIAL, TEETER, MISSFOOT = 14, 29, 42, 43, 245, 251
AERIALS = {'nair': 65, 'fair': 66, 'bair': 67, 'uair': 68, 'dair': 69}
LANDS = {aerial: state + 5 for aerial, state in AERIALS.items()}  # LandingAirN and on.
END_FALL, END_TEETER, END_STAND = 'slides off', 'teeters', 'stands'
GROUND_SPEED, L_CANCEL, NUDGE, LANDING_LENGTH, FLOOR = 0xEC, 0x67F, 0xF8, 0x2EC, game.COLL + 0x14C
SET_RATE, ACTION_LENGTH, FRICTION_MULTIPLIER, STAND = 0x8006F190, 0x8006F484, 0x80084A40, 0x8008A2BC
PLATFORM = 'Battlefield', (20., 57.6, 27.2)  # Its right side platform.


class Landing(NamedTuple):
    end: str
    frame: int     # After the landing's first frame, when it ended. It can act on the next one.
    lag: int       # How many frames the landing lasts, its first one included, if nothing cuts it short.
    x: float       # Where it touched down,
    speed: float   # how fast it was going,
    slid: float    # and how far it went.
    state: int


def double(value):
    return struct.unpack('>Q', struct.pack('>d', value))[0]


class Lander(wallride.Rider):
    """A fighter over a floor."""
    allowed = [*wallride.Rider.allowed, (0x8008D010, 0x8008D7F0), (0x800D5AEC, 0x800D5F58), (0x8009A3C8, 0x8009A804),
               (0x80099A58, 0x80099D9C)]
    patches = {**wallride.Rider.patches,
               FRICTION_MULTIPLIER: (0x3C608008, 0xC0234A4C, 0x4E800020, 0x3F800000)}  # Returns the 1.0 after it.

    def block(self, uc, address, size, extra):
        if address == SET_RATE:
            self.speed, = struct.unpack('>d', struct.pack('>Q', uc.reg_read(UC_PPC_REG_FPR0 + 1)))
        elif address == ACTION_LENGTH:
            uc.reg_write(UC_PPC_REG_FPR0 + 1, double(self.length))
        elif address == STAND:
            self.enter(WAIT, 0, 0, 1)
        else:
            return super().block(uc, address, size, extra)
        uc.reg_write(UC_PPC_REG_PC, uc.reg_read(UC_PPC_REG_LR))

    def think(self, rows):
        self.press(self.held, *(int(v) for v in self.stick))

    def landed(self):
        pass  # Rider stops at the floor.

    def start(self, state, x, y, vx, vy, facing, frame=0):
        """In the air at (x, y), in a state from one of its frames, on their way down."""
        self.reset()
        self.put(LANDING_LENGTH, float(self.ft.length(self.action(LANDING_SPECIAL))))
        self.hitlag, self.x, self.y = 0, x, y
        for offset, value in ((game.POS, x), (game.POS + 4, y), (game.PREV_POS, x), (game.PREV_POS + 4, y),
                              (game.COLL + 4, x), (game.COLL + 8, y), (game.FACING, facing)):
            self.put(offset, value)
        self.ledge = 0., 0.
        self.enter(state, 0, 0, 1)
        for _ in range(frame):
            self.advance()
        self.set_ecb()
        self.uc.mem_write(sim.FIGHTER + game.VEL, struct.pack('>2f', vx, vy))
        self.put(0x221A, 0, '>B')
        return self

    def land(self, move, floor, short, vx, facing=1, stick=0, l_cancel=True, nudge=0., frame=None, trace=None):
        """Lands `short` of the right edge of a floor (left, right, y), going vx toward it (from the one frame of
        falling before it), with the stick held at `stick` that way (-1 to 1). facing 1 is toward the edge."""
        left, right, y = floor
        state = AERIALS.get(move, move)
        frame = self.lagging(state) if frame is None else frame
        self.held, self.stick = 0, (stick * 127, 0)
        gravity = 1.5
        self.start(state, right - short - vx, y, vx, -gravity, facing, frame)
        bottom = struct.unpack('>f', bytes(self.uc.mem_read(sim.FIGHTER + game.COLL + 0x84 + 12, 4)))[0]
        self.y = y + .5 - bottom
        for offset in (game.POS + 4, game.PREV_POS + 4, game.COLL + 8):
            self.put(offset, self.y)
        self.uc.mem_write(sim.FIGHTER + game.VEL, struct.pack('>2f', vx, -gravity))
        air = self.state
        for n in range(8):
            self.fall_frame(vx, l_cancel)
            if self.state != air:
                break
        else:
            return None
        if self.get(game.AIR, '>I'):
            return None
        landing, x, speed = self.state, self.x, self.get(game.VEL)
        lag = self.lag()
        for n in range(1, 60):
            self.put(NUDGE, nudge)
            self.step(0)
            if trace is not None:
                trace.append((n, self.state, round(self.x, 4), round(self.y, 4), round(self.get(GROUND_SPEED), 4)))
            if self.state != landing:
                end = {FALL: END_FALL, TEETER: END_TEETER, WAIT: END_STAND}.get(self.state, self.state)
                return Landing(end, n, lag, x, speed, self.x - x, landing)
        return Landing('?', 60, lag, x, speed, self.x - x, landing)

    def lag(self):
        """Frames in the landing, counting its first: its clock goes speed a frame until it's past the length."""
        n, frame = 0, self.frame
        while frame < self.length:
            frame += self.speed
            n += 1
        return n

    def fall_frame(self, vx, l_cancel):
        """The frame before a landing: just the move and the check, so it goes at vx exactly."""
        self.put(L_CANCEL, 1 if l_cancel else 0xFE, '>B')
        x, y = self.get(game.POS) + self.get(game.VEL), self.get(game.POS + 4) + self.get(game.VEL + 4)
        for offset, value in ((game.POS, x), (game.POS + 4, y)):
            self.put(offset, value)
        self.call(self.get(game.CALLBACKS + 0xC, '>I'), sim.GOBJ)
        self.x, self.y = self.get(game.POS), self.get(game.POS + 4)

    def lagging(self, state):
        """A frame of the aerial with its landing lag on: the script's first cmd_vars[0], a frame in."""
        self.reset()
        self.ledge = 0., 0.
        self.enter(state, 0, 0, 1)
        for n in range(1, 60):
            self.advance()
            if self.get(0x2200, '>I'):
                return n + 1
        return 0


def main():
    stage, floor = PLATFORM
    for name in sys.argv[1:] or ('Falcon', 'Fox', 'Marth'):
        lander = Lander(name, stage)
        print(name)
        for facing, stick in ((1, 0), (1, .7), (1, .75), (1, 1), (1, -1), (-1, 0), (-1, 1), (-1, -1)):
            for nudge in (0, -.3 * facing):
                got = lander.land('nair', floor, 1.2, 1., facing, stick, nudge=nudge)
                print(f'  facing {"the edge" if facing > 0 else "away    "} stick {stick:5} nudge {nudge:4}: {got}')


if __name__ == '__main__':
    main()
