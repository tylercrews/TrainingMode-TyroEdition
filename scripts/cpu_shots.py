"""Print when and where each character's projectile comes out, from the ISO.

Powershield Training's other CPUs (src/powershield_shots.h) press B by these numbers:
how many frames after the press the shot leaves, how high over the feet, how far in
front, and whether an aerial one changes the fall it's in. Each move is flown with the
game's own code (scripts/move_sim.py) from a standstill, on the ground and in the air,
with the buttons the event holds. The item functions the move calls are only noted:
the last one before the move ends is the shot leaving (the others put it in a hand).
Where it spawns is the game's joint, posed from the animation (scripts/jump_tops.py).

Two need a hand. A tapped arrow shows no item: the bow lets go once its script's flag
is up, on animation frame 18 of the start, and the arrow leaves on the end state's first
frame, 18 moves after the press, from the right hand (RThumbNb). A boomerang's item call
passes a velocity, so only its frame counts: it leaves from the left hand (LThumbNb) on
SpecialS1's frame 27. Down-B's pulls make an item the simulator hasn't got.

The delay is counted as src/laser_jumps.h counts a Blaster's: B read on airborne frame
P has the shot out on frame P + delay, from where the fighter was the frame before.

Usage: python scripts/cpu_shots.py [melee.iso]   (from the repository root)
"""
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts')]
import fighter_move_data as f  # noqa: E402
import jump_tops  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_windows as r  # noqa: E402
from unicorn.ppc_const import UC_PPC_REG_0, UC_PPC_REG_LR, UC_PPC_REG_PC  # noqa: E402

GROUND = {'S': 0x803C13E8, 'N': 0x803C167C, 'Lw': 0x803C1700, 'Hi': 0x803C1784}  # ftData_Special*, 0x84 apart.
JOINT_POSITION, BONE_INDEX, ANIM_RATE = 0x8000B1CC, 0x8007500C, 0x8006F190
ITEMS = (0x80268000, 0x802F4000)
JOINTS, FAKE_ITEM, FAKE_DATA = 0x81070000, 0x81080000, 0x81081000
ACCESSORY4, FLAGS, CHARGE = 0x21BC, 0x2210, 0x222C
FULL = 100


class Shot(sim.Sim):
    """A Sim whose joints are where the animation has them, and that notes the item calls."""

    def __init__(self, iso, prefix):
        super().__init__(iso, prefix)
        self.co = f.archive(f.read_file(iso, 'PlCo.dat'))
        self.pose = jump_tops.Fighter(iso, 'Pl' + prefix, self.kind, self.co)
        body, roots = self.co
        self.bones = f.u32(body, f.u32(body, roots['ftLoadCommonData'] + 0x10) + 4 * self.kind)
        self.items = []

    def block(self, uc, address, size, user):
        back = uc.reg_read(UC_PPC_REG_LR)
        args = [uc.reg_read(UC_PPC_REG_0 + 3 + i) for i in range(5)]
        if address == JOINT_POSITION:
            part = (args[0] - JOINTS) // 0x10
            offset = struct.unpack('>3f', uc.mem_read(args[1], 12)) if args[1] else (0, 0, 0)
            m = self.pose.part(part, self.names[-1][2], max(int(self.frame), 0))
            at = [sum(m[row][i] * offset[i] for i in range(3)) + m[row][3] for row in range(3)]
            self.spot = at[2], at[1]  # Forward is the model's +Z.
            uc.mem_write(args[2], struct.pack('>3f', self.get(0xB0) + at[2], self.get(0xB4) + at[1], 0))
        elif address == BONE_INDEX:
            uc.reg_write(UC_PPC_REG_0 + 3, self.co[0][f.u32(self.co[0], self.bones + 4) + args[1]])
        elif address == ANIM_RATE:
            pass
        elif ITEMS[0] <= address < ITEMS[1]:
            at = self.spot
            if args[1] >= 0x81000000 and args[1] < 0x81200000:  # Its position, for the ones not put at a joint.
                x, y, _ = struct.unpack('>3f', uc.mem_read(args[1], 12))
                if abs(x) < 40 and abs(y) < 200 and (x or y):
                    at = x - self.get(0xB0), y - self.get(0xB4)
            # Accessories run after the frame's move, so an item made there has one more behind it.
            self.items.append((self.now + self.late, address, self.state, int(self.frame), at))
            uc.reg_write(UC_PPC_REG_0 + 3, FAKE_ITEM)
        else:
            return super().block(uc, address, size, user)
        uc.reg_write(UC_PPC_REG_PC, back)

    def script(self):
        """The projectile flag too (op 24, ftAction_80071974): throw_flags_b0."""
        super().script()
        body, action = self.ft.body, self.ft.states.get(self.state, -1)
        if action >= 0:
            for at in shot_flags(body, self.ft.actions[action][2]):
                if at == int(self.frame) and (self.now, at) not in self.flagged:
                    self.flagged.add((self.now, at))
                    self.put(FLAGS, self.get(FLAGS, '>I') | 0x80000000, '>I')

    def shoot(self, enter, air, frames=130, hold=lambda n: 0, stick=lambda n: (0, 0), setup=None, vy=0.):
        table = (sim.ENTER if air else GROUND)[enter]
        self.items, self.flagged, self.spot, self.late = [], set(), (0., 0.), 0

        def start(s):
            for part in range(200):
                s.put(part * 0x10, JOINTS + part * 0x10, '>I', sim.PARTS)
            s.put(0xE0, int(air), '>I')
            s.put(0x2C, FAKE_DATA, '>I', FAKE_ITEM)
            if setup:
                setup(s)
        path = self.fly(self.word(table + 4 * self.kind), frames, stick, hold, (0, vy), True, start)
        return path, self.items

    def call(self, address, *args):
        """Run the accessory callback once a frame, after the collision callback's place (the last of the three)."""
        super().call(address, *args)
        if self.state and address and address == self.callbacks()[2]:
            again = self.get(ACCESSORY4, '>I')
            if again:
                self.late = 1
                super().call(again, sim.GOBJ)
                self.late = 0


def shot_flags(body, script):
    """The animation frames a script sets the projectile flag on."""
    now, p, out, calls = -1, script, [], []
    for _ in range(600):
        word = f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0:
            return out
        if op == 1:
            now += low
        elif op == 2:
            now = low
        elif op == 5:
            calls.append(p + 8)
            p = f.u32(body, p + 4)
            continue
        elif op == 6:
            p = calls.pop()
            continue
        elif op == 7:
            p = f.u32(body, p + 4)
            continue
        elif op == 24:
            out.append(max(now, 0))
        p += 4 * (r.WORDS[op - 10] if op >= 10 else 1)
    return out


def tap(n):
    return sim.B if n == 0 else 0


def held(count):
    return lambda n: sim.B if n < count else 0


def twice(n):
    """A tap, and one more every other frame from the 20th: Samus and Mewtwo let go of a charge on a fresh B."""
    return sim.B if n == 0 or n >= 12 and n % 2 == 0 else 0


def charged(offset, value):
    return lambda s: s.put(CHARGE + offset, value, '>I')


FORWARD = lambda n: (1., 0.)  # noqa: E731
# (name, prefix, B's direction, the buttons, the stick, the fighter's variables)
SHOTS = [
    ('Fox laser', 'Fx', 'N', tap, None, None),
    ('Falco laser', 'Fc', 'N', tap, None, None),
    ('Mario fireball', 'Mr', 'N', tap, None, None),
    ('Dr. Mario pill', 'Dr', 'N', tap, None, None),
    ('Luigi fireball', 'Lg', 'N', tap, None, None),
    ('Pikachu jolt', 'Pk', 'N', tap, None, None),
    ('Pichu jolt', 'Pc', 'N', tap, None, None),
    ('Ice Climbers ice', 'Pp', 'N', tap, None, None),
    ('Game & Watch chef', 'Gw', 'N', tap, None, None),
    ('Samus charge shot, full', 'Ss', 'N', tap, None, charged(0x4, 7)),
    ('Samus charge shot, half', 'Ss', 'N', twice, None, charged(0x4, 3)),
    ('Mewtwo shadow ball, full', 'Mt', 'N', tap, None, charged(0x8, 7)),
    ('Mewtwo shadow ball, half', 'Mt', 'N', twice, None, charged(0x8, 3)),
    ('Sheik needle', 'Sk', 'N', tap, None, charged(0x0, 1)),
    ('Sheik six needles', 'Sk', 'N', tap, None, charged(0x0, 6)),
    ('Link arrow, tapped', 'Lk', 'N', tap, None, None),
    ('Link arrow, full', 'Lk', 'N', held(FULL), None, None),
    ('Young Link arrow, tapped', 'Cl', 'N', tap, None, None),
    ('Young Link arrow, full', 'Cl', 'N', held(FULL), None, None),
    ('Link boomerang', 'Lk', 'S', tap, FORWARD, None),
    ('Young Link boomerang', 'Cl', 'S', tap, FORWARD, None),
    ('Ness PK Fire', 'Ns', 'S', tap, FORWARD, None),
    ('Yoshi egg', 'Ys', 'Hi', tap, FORWARD, None),
]


# The item functions that let a shot go (the others make it, hold it or ask about it).
RELEASE = {0x8029C6A4, 0x8029B6F8, 0x802C0510, 0x802C01AC, 0x802B338C, 0x802C16F8, 0x802C837C, 0x802B56E4, 0x802C53F0,
           0x802AFEA8, 0x802A0534, 0x802AA054, 0x802B28C8, 0x802A850C, 0x802A8614}
QUIET = {0x802ADDD0, 0x802A8398, 0x8026BAE8, 0x802AE8A8, 0x802AE538}


def measure(shot, enter, air, hold, stick, setup):
    """(moves before it's out, over the feet, in front, the state after each frame, all item calls)."""
    flown, items = shot.shoot(enter, air, hold=hold, stick=stick or (lambda n: (0, 0)), setup=setup)
    out = [item for item in items if item[1] in RELEASE]
    return flown, out, [item for item in items if item[1] not in QUIET]


def launches(iso, names=None):
    """{name: {air: (moves before the shot's out, its height over the feet)}} for the moves the simulator sees it leave in."""
    sims, found = {}, {}
    for name, prefix, enter, hold, stick, setup in SHOTS:
        if names is not None and name not in names:
            continue
        shot = sims.get(prefix) or sims.setdefault(prefix, Shot(iso, prefix))
        found[name] = {}
        for air in (False, True):
            _, out, _ = measure(shot, enter, air, hold, stick, setup)
            if out:
                found[name][air] = out[0][0], out[0][4][1]
    return found


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else ROOT / 'melee.iso'
    with open(path, 'rb') as iso:
        sims = {}
        for name, prefix, enter, hold, stick, setup in SHOTS:
            shot = sims.get(prefix) or sims.setdefault(prefix, Shot(iso, prefix))
            for air in (False, True):
                try:
                    flown, out, calls = measure(shot, enter, air, hold, stick, setup)
                    extra = ''
                    if air:
                        a, b = flown[0][1], shot.shoot(enter, air, hold=hold, stick=stick or (lambda n: (0, 0)),
                                                       setup=setup, vy=1.)[0][0][1]
                        extra = f' first move {a:.3f}, at +1 {b:.3f}'
                except Exception as error:  # noqa: BLE001
                    print(f'{name:26} {"air" if air else "ground"}: {error}')
                    continue
                print(f'{name:26} {"air   " if air else "ground"} {len(flown):3} ' + ' | '.join(
                    f'{n} {at[1]:.2f} up {at[0]:.2f} ahead f{frame}' for n, _, _, frame, at in out[:3]) + extra)
                if '-v' in sys.argv or not out:
                    print('    ', [(n, hex(address), state, frame, f'{at[0]:.2f} {at[1]:.2f}') for n, address, state, frame, at in calls])


if __name__ == '__main__':
    main()
