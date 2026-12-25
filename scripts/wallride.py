"""Fly up-Bs into the side of a stage with the game's own code, collision included.

scripts/move_sim.py runs a move's own callbacks, and tests/recovery_sim.py a whole fighter's frame, but
both leave the stage's collision out or stand in for it. This loads a stage's collision lines from the ISO the
way the game does (mpLibLoad) and lets mpColl push the fighter off its walls and look for the ledge, so what
happens on a wall is the game's own answer. The ECB is the game's too (mpColl_LoadECB_JObj), from six joints
posed from the ISO (scripts/fighter_ecb_pose.py), turned the way Fox and Falco are while they fly.

What it finds is in "Wallriding" in notes/UPB-SWEETSPOT-RESEARCH.md, and tests/test_wallride.py checks the
event's guides against it.

Run from the repository root, with melee.iso there:
    python scripts/wallride.py            the tables in the notes
"""
from concurrent.futures import ProcessPoolExecutor
import math
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'scripts')]
import fighter_ecb_pose  # noqa: E402
import fighter_move_data as f  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as game  # noqa: E402
from unicorn.ppc_const import UC_PPC_REG_0, UC_PPC_REG_FPR0, UC_PPC_REG_LR, UC_PPC_REG_PC  # noqa: E402

# Each legal stage's file, the collision joints that are there as a match starts (the rest are Randall's,
# Fountain's platforms' and Stadium's transformations'), its right ledge and its bottom blast zone.
STAGES = {
    'Final Destination': ('GrNLa.dat', (0,), (85.5657, 0.), -140.),
    'Battlefield': ('GrNBa.dat', (0,), (68.4, 0.), -108.8),
    'Dream Land': ('GrOp.dat', (0, 1, 2, 3), (77.2713, .0089), -123.),
    "Yoshi's Story": ('GrSt.dat', (1,), (56., -3.5), -91.),
    'Pokemon Stadium': ('GrPs.dat', (4, 6), (87.75, 0.), -111.),
    'Fountain of Dreams': ('GrIz.dat', (3,), (63.3475, .6237), -146.25),
}
OPEN_AIR = 'Open air'  # The same flight with no stage there at all.

STAGE_AT, HEAP, JOINTS = 0x81400000, 0x81500000, 0x81280000
LOAD, UNLINK, ALLOCATE, STAGE_SCALE, WORLD_POSITION = 0x8004D288, 0x80057BC0, 0x8037F1E4, 0x801C0498, 0x8000B1CC
COLLISION = [(0x80041C78, 0x8004D16C), (0x8004D288, 0x8005A6F8)]  # mpcoll.c and mplib.c.
# The vector helpers with paired singles, which Unicorn doesn't have: what they do, in Python.
MATRIX = (0x80342000, 0x80343000)
SUBTRACT, SCALE, NORMALIZE, LENGTH, DOT, CROSS = 0x80342D78, 0x80342D9C, 0x80342DB8, 0x80342DFC, 0x80342E38, 0x80342E58
XROTN = 2  # FtPart_XRotN, which Fox's and Falco's flight turns.
LSTICK, TRAVEL_ANGLE = 0x620, 0x2344
WALL_FLAGS, CEILING_FLAGS, FLOOR_FLAGS = 0xFFF, 0x6000, 0x18000
SPACIES = {'Fox', 'Falco'}
# Where each aimed up-B's travel is entered, and its states: the travel, and what comes after it.
TRAVEL_ENTER = {'Fox': 0x800E7C98, 'Falco': 0x800E7C98}
TRAVEL_STATE = {'Fox': 356, 'Falco': 356}


class NoProbe:
    """recovery_sim's Fighter keeps the production AI in step; there's no AI here."""
    symbols = dict.fromkeys(('sim_out', 'fighters', 'attributes', 'sim_fighter'), 0)

    class cpu:
        mem_read = staticmethod(lambda at, size: bytes(size))
        mem_write = staticmethod(lambda at, data: None)


class Rider(game.Fighter):
    """A fighter on a stage's right ledge. `out` and `h` are from the ledge, out from the stage and up."""
    allowed = [*(r for r in game.Fighter.allowed if r != MATRIX), (MATRIX[0], SUBTRACT), (CROSS, MATRIX[1]), *COLLISION]

    def __init__(self, name, stage):
        self.points = {}
        super().__init__(NoProbe, name)
        part_joints = f.archive(f.read_file(open(ROOT / 'melee.iso', 'rb'), 'PlCo.dat'))
        body, roots = part_joints
        table = f.u32(body, f.u32(body, roots['ftLoadCommonData'] + 0x10) + self.kind * 4)
        parts, _ = fighter_ecb_pose.part_joints(part_joints, self.kind, len(self.pose.joints))
        self.xrotn = parts[body[f.u32(body, table + 4) + XROTN]]
        self.place(stage)

    def place(self, stage, side=1):
        self.side, self.stage = side, stage
        self.load(stage)
        self.reset()
        return self

    def show(self):
        pass

    def think(self, rows):
        self.press(self.held, *self.stick)

    held, stick = 0, (0, 0)

    # The stage, as the game loads it.
    def load(self, stage):
        name = "Final Destination" if stage == OPEN_AIR else stage
        filename, joints, self.ledge, self.blast = STAGES[name]
        with open(ROOT / 'melee.iso', 'rb') as iso:
            body, roots = f.archive(f.read_file(iso, filename))
        at = roots['coll_data']
        verts, count, lines, line_count = struct.unpack_from('>4I', body, at)
        joint_at, joint_count = struct.unpack_from('>2I', body, at + 0x24)
        # MapCollData (0x30), then its points, lines and joints.
        blocks, header = b'', bytearray(body[at:at + 0x30])
        for offset, start, size in ((0, verts, 8 * count), (8, lines, 16 * line_count), (0x24, joint_at, 0x28 * joint_count)):
            struct.pack_into('>I', header, offset, STAGE_AT + 0x30 + len(blocks))
            blocks += body[start:start + size]
        self.uc.mem_write(STAGE_AT, bytes(header) + blocks)
        self.stage_scale = f.f32(body, roots['grGroundParam'])
        self.heap = HEAP
        self.uc.mem_write(HEAP, bytes(0x80000))
        self.call(LOAD, STAGE_AT)
        for joint in range(joint_count):
            if stage == OPEN_AIR or joint not in joints:
                self.call(UNLINK, joint)

    # What the game calls that isn't here.
    def block(self, uc, address, size, extra):
        r3 = None
        if address == ALLOCATE:
            r3 = self.heap
            self.heap += (uc.reg_read(UC_PPC_REG_0 + 3) + 31) & ~31
        elif address == STAGE_SCALE:
            r3 = 0
            uc.reg_write(UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', self.stage_scale))[0])
        elif address == WORLD_POSITION:
            r3 = uc.reg_read(UC_PPC_REG_0 + 3)
            joint, to = (r3 - JOINTS) // 0x100, uc.reg_read(UC_PPC_REG_0 + 5)
            if 0 <= joint < 6:
                ahead, up = self.joint_points()[joint]
                x, y = struct.unpack('>2f', bytes(uc.mem_read(sim.FIGHTER + game.COLL + 4, 8)))
                uc.mem_write(to, struct.pack('>3f', x + self.get(game.FACING) * ahead, y + up, 0))
        elif SUBTRACT <= address < CROSS:
            r3 = self.vector(address)
        if r3 is None:
            return super().block(uc, address, size, extra)
        uc.reg_write(UC_PPC_REG_0 + 3, r3)
        uc.reg_write(UC_PPC_REG_PC, uc.reg_read(UC_PPC_REG_LR))

    def vector(self, address):
        a, b, to = (self.uc.reg_read(UC_PPC_REG_0 + i) for i in (3, 4, 5))
        read = lambda at: struct.unpack('>3f', bytes(self.uc.mem_read(at, 12)))  # noqa: E731
        put = lambda at, v: self.uc.mem_write(at, struct.pack('>3f', *v))  # noqa: E731
        f1 = lambda v: self.uc.reg_write(UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', v))[0])  # noqa: E731
        v = read(a)
        if address == SUBTRACT:
            put(to, [p - q for p, q in zip(v, read(b))])
        elif address == SCALE:
            by, = struct.unpack('>d', struct.pack('>Q', self.uc.reg_read(UC_PPC_REG_FPR0 + 1)))
            put(b, [p * by for p in v])
        elif address == NORMALIZE:
            size = math.hypot(*v) or 1
            put(b, [p / size for p in v])
        elif address == LENGTH:
            f1(math.hypot(*v))
        elif address == DOT:
            f1(sum(p * q for p, q in zip(v, read(b))))
        return a

    def joint_points(self):
        """Where the ECB's six joints are this frame, as (ahead of the feet, over them)."""
        action = self.action(self.state)
        if action < 0 or not self.ft.actions[action][0]:
            action = self.action(game.FALL)
        frames, tracks = self.pose.anim(action)
        frame = max(int(self.frame), 0)
        frame = frame % frames if frame > frames else frame
        turned = self.name in SPACIES and self.state == TRAVEL_STATE[self.name]
        angle = round(self.get(TRAVEL_ANGLE), 5) if turned else None
        key = action, frame, angle
        if key not in self.points:
            had = tracks.get((self.xrotn, 1))
            if turned:  # ftFox_SpecialHi_RotateModel
                tracks[self.xrotn, 1] = [2 * math.pi - angle]
            world = self.pose.world(action, frame)
            if turned:
                tracks.pop((self.xrotn, 1))
                if had:
                    tracks[self.xrotn, 1] = had
            self.points[key] = [(world[j][2][3], world[j][1][3]) for j in self.pose.ids]
        return self.points[key]

    # A flight.
    def set_ecb(self, ecb=None):
        """The game's own ECB: its joints, its sizes, and a first one to start from."""
        for i in range(7):
            self.put(game.COLL + 0x108 + 4 * i, JOINTS + 0x100 * max(i - 1, 0), '>I')
        for offset, value in ((0x124, self.pose.x124), (0x128, 10.), (0x12C, 10.)):
            self.put(game.COLL + offset, value)
        for offset in (0x3C, 0x40, 0x44, 0x48, 0x4C):  # No floor to skip, no ledge, no joint to skip or stay on.
            self.put(game.COLL + offset, -1, '>i')
        self.uc.mem_write(sim.FIGHTER + game.COLL + 0x10, struct.pack('>6f', self.x, self.y, 0, self.x, self.y, 0))
        points = self.joint_points()
        ahead, up = [p[0] for p in points], [p[1] for p in points]
        front, back = max(2., *ahead), min(-2., *ahead)
        if self.get(game.FACING) < 0:
            front, back = -back, -front
        bottom, top = max(0., min(up)), max(up)
        side = self.pose.x124 + (bottom + top) / 2
        ecb = struct.pack('>8f', 0, top, 0, bottom, front, side, back, side)
        for offset in (0x64, 0x84, 0xA4, 0xC4, 0xE4):
            self.uc.mem_write(sim.FIGHTER + game.COLL + offset, ecb)

    def launch(self, out, h, angle, facing=1):
        """The travel, from where it starts: `angle` degrees above level toward the stage, stick held there on."""
        self.begin(out, h, state=game.FALL, facing=facing)
        self.hitlag = 0
        x, y = -self.side * math.cos(math.radians(angle)), math.sin(math.radians(angle))
        self.stick = round(127 * x), round(127 * y)
        for offset, value in ((LSTICK, x), (LSTICK + 4, y)):
            self.put(offset, value)
        self.call(TRAVEL_ENTER[self.name], sim.GOBJ)
        return self

    def travel(self):
        """Steps through the travel, or to a grab. Yields (out, h, collision flags) after each frame."""
        state = self.state
        first = True
        while self.state == state and not self.result:
            if first:  # Its first frame's animation is what started it.
                first = False
                self.frame_after_animation()
            else:
                self.step(0)
            if self.state == state or self.result:
                yield self.out, self.h, self.get(game.COLL_ENV, '>I')

    def frame_after_animation(self):
        self.now += 1
        self.uc.mem_write(sim.FIGHTER + game.PREV_POS, bytes(self.uc.mem_read(sim.FIGHTER + game.POS, 12)))
        self.call(game.UPDATE, sim.GOBJ)
        self.after_move()

    def after_move(self):
        self.call(self.get(game.CALLBACKS + 0xC, '>I'), sim.GOBJ)
        self.x, self.y = self.get(game.POS), self.get(game.POS + 4)
        self.landed()

    def step(self, rows=0):
        super().step(rows)
        self.landed()
        return self.result

    def landed(self):
        if not self.result and self.get(game.AIR, '>I') == 0:
            self.result = 'stage'
        if not self.result and self.y < self.blast:
            self.result = 'dead'


    def up_b(self, out, h, angle, tilt=1., frames=150, vx=0., facing=1):
        """A whole up-B from the air, stick held `angle` above level toward the stage from its second frame.
        Returns [(out, h, state, flags)] a frame, up to a grab, a landing, the blast zone or the helpless fall."""
        self.begin(out, h, vx=vx, state=game.FALL, facing=facing)
        self.hitlag, path = 0, []
        x, y = -self.side * math.cos(math.radians(angle)) * tilt, math.sin(math.radians(angle)) * tilt
        self.held, self.stick = 0, (0, 0)
        self.step(0)
        self.held, self.stick = sim.B, (0, 127)
        for n in range(frames):
            self.step(0)
            self.held, self.stick = 0, (round(127 * x), round(127 * y))
            path.append((self.out, self.h, self.state, self.get(game.COLL_ENV, '>I')))
            if self.result or n > 5 and self.state < 341:
                break
        self.held, self.stick = 0, (0, 0)
        return path


CAST = ['Mario', 'Dr. Mario', 'Luigi', 'Marth', 'Roy', 'Falcon', 'Ganondorf', 'Peach', 'Kirby', 'Samus',
        'Mr. Game & Watch', 'Donkey Kong', 'Bowser', 'Link', 'Young Link', 'Fox', 'Falco', 'Sheik', 'Zelda',
        'Mewtwo', 'Pikachu', 'Pichu']
RIDDEN = "Yoshi's Story"  # Its side is one unbroken wall, from the ledge to far under the blast zone.
START = 6, -125  # Beside it, from far enough down that nobody's up-B gets back up to the ledge.


def heights(name, angles=(20, 30, 40, 45, 50, 60, 70, 80, 90)):
    """{angle: (the up-B's rise in open air, its rise beside the wall, whether it touched it)}, with the stick held
    there the whole way."""
    rider, found = Rider(name, RIDDEN), {}
    ledge = rider.ledge
    for angle in angles:
        rise, touched = [], False
        for stage in OPEN_AIR, RIDDEN:
            rider.place(stage)
            rider.ledge, rider.blast = ledge, -2000
            path = rider.up_b(*START, angle, frames=130)
            rise.append(max(h for _, h, _, _ in path) - START[1])
            touched = any(flags & WALL_FLAGS for *_, flags in path)
        found[angle] = *rise, touched
    return found


def main():
    rows = {name: None for name in CAST}
    with ProcessPoolExecutor(min(12, os.cpu_count() or 1)) as pool:
        rows = dict(zip(CAST, pool.map(heights, CAST)))
    angles = list(rows['Fox'])
    print('How high each up-B rises beside a wall, by the angle held toward it (open air first where it differs)\n')
    print('| Fighter |', ' | '.join(map(str, angles)), '|')
    print('| --- |' + ' --- |' * len(angles))
    for name, found in rows.items():
        cells = [f'{wall:.1f}' if abs(air - wall) < .05 else f'{air:.1f} → {wall:.1f}' for air, wall, _ in found.values()]
        print(f'| {name} |', ' | '.join(cells), '|')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
