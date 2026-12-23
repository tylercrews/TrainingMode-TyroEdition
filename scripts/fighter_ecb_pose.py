"""Print a move's ECB, frame by frame, by posing the fighter's skeleton from the ISO.

mpColl_LoadECB_JObj takes the box around six joints (ftData + 0x44), relative to
TopN, then applies its minimums. This does the same on the move's animation, for
an airborne fighter that can grab ledges (no +2 padding). TransN's X and Z are
root motion, which the game turns into velocity, so they're zeroed. No blending
between moves, and no scale but the model's. The side-B constants in
src/recovery.c (SP_*_DASH_ECB_*) come from this. See notes/EDGEGUARD-SPACIE-SIDE-B.md.

Usage: python -I scripts/fighter_ecb_pose.py PlFx PlFxNr.dat SpecialAirS [Move ...]
       Run from the repository root, with melee.iso there.
"""
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f


TRANSN = {'PlGw': 2}  # The joint that's TransN (PlCo's parts table, as jump_tops.py reads it): 1 for everyone else.


def mat_identity():
    return [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def local(t,r,s):
    cx,sx=math.cos(r[0]),math.sin(r[0]); cy,sy=math.cos(r[1]),math.sin(r[1]); cz,sz=math.cos(r[2]),math.sin(r[2])
    # HSD_MtxSRT: T * Rz * Ry * Rx * S
    R=[[cy*cz, sx*sy*cz-cx*sz, cx*sy*cz+sx*sz],
       [cy*sz, sx*sy*sz+cx*cz, cx*sy*sz-sx*cz],
       [-sy,   sx*cy,          cx*cy]]
    m=mat_identity()
    for i in range(3):
        for j in range(3): m[i][j]=R[i][j]*s[j]
        m[i][3]=t[i]
    return m

def joints(body, at, parent, out):
    # HSD_Joint: name 0, flags 4, child 8, next C, dobj 10, rot 14, scale 20, trans 2C
    while at:
        child, nxt = f.u32(body, at+8), f.u32(body, at+0xC)
        r = struct.unpack_from('>3f', body, at+0x14); s = struct.unpack_from('>3f', body, at+0x20); t = struct.unpack_from('>3f', body, at+0x2C)
        idx = len(out); out.append((parent, r, s, t))
        if child: joints(body, child, idx, out)
        at = nxt

class Pose:
    """One character's ECB in any action, posed a frame at a time."""

    def __init__(self, iso, char, nr=None):
        pl, self.aj, model = (f.read_file(iso, name) for name in (char + '.dat', char + 'AJ.dat', nr or char + 'Nr.dat'))
        body, roots = f.archive(pl)
        ft = next(off for name, off in roots.items() if name.startswith('ftData'))
        common, table = f.u32(body, ft), f.u32(body, ft + 0x0C)
        self.scale = f.f32(body, common + 0x8C)
        x44 = f.u32(body, ft + 0x44)
        self.ids = struct.unpack_from('>6h', body, x44)
        self.x124, *self.snap = struct.unpack_from('>4f', body, x44 + 0xC)
        mb, mr = f.archive(model)
        root = next(off for name, off in mr.items()
                    if name.endswith('_joint') and 'matanim' not in name and 'shapeanim' not in name)
        self.joints = []
        joints(mb, root, -1, self.joints)
        self.transn = TRANSN.get(char, 1)
        self.needed = set()  # The six joints, and what they hang from.
        for j in self.ids:
            while j >= 0:
                self.needed.add(j)
                j = self.joints[j][0]
        self.actions, self.names, self.anims = [], {}, {}
        for i in range(700):
            at = table + i * 0x18
            if at + 0x18 > len(body):
                break
            name_at, offset, size, _, flags = struct.unpack_from('>5I', body, at)
            self.actions.append((offset, size, flags))
            if name_at and name_at < len(body):
                name = body[name_at:].split(b'\0', 1)[0].decode('ascii', 'replace')
                self.names.setdefault(name.split('ACTION_')[-1].replace('_figatree', ''), i)

    def anim(self, action):
        """(frames, {(joint, track kind): values}), read once."""
        if action not in self.anims:
            offset, size, _ = self.actions[action]
            ab, ar = f.archive(self.aj[offset:offset + size])
            tree = next(o for n, o in ar.items() if n.endswith('figatree'))
            frames, nodes, tracks = int(f.f32(ab, tree + 8)), f.u32(ab, tree + 0xC), f.u32(ab, tree + 0x10)
            tr, t, j = {}, 0, 0
            while ab[nodes + j] != 0xFF and j < len(self.joints) + 2:
                for _ in range(ab[nodes + j]):
                    at = tracks + t * 0xC
                    length, = struct.unpack_from('>H', ab, at)
                    data = f.u32(ab, at + 8)
                    if j in self.needed:
                        tr[(j, ab[at + 4])] = f.curve(ab[data:data + length], ab[at + 5], ab[at + 6], frames)
                    t += 1
                j += 1
            self.anims[action] = frames, tr
        return self.anims[action]

    def follow(self, joint):
        """Pose this joint too, for `point`."""
        while joint >= 0:
            self.needed.add(joint)
            joint = self.joints[joint][0]
        self.anims = {}

    def point(self, action, frame, joint, along=0.):
        """How far ahead of the feet and over them a followed joint is, or a spot along its Z axis."""
        m = self.world(action, frame)[joint]
        return m[2][3] + m[2][2] * along, m[1][3] + m[1][2] * along

    def world(self, action, frame):
        """Each needed joint's matrix on a frame."""
        _, tr = self.anim(action)
        moves = self.actions[action][2] >> 31  # Its animation moves the fighter: all of TransN's is taken out.
        world = [None] * len(self.joints)
        for j, (p, r, s, tv) in enumerate(self.joints):
            if j not in self.needed:
                continue
            def g(kind, d):
                c = tr.get((j, kind))
                return c[min(frame, len(c) - 1)] if c else d
            rr, ss = (g(1, r[0]), g(2, r[1]), g(3, r[2])), (g(8, s[0]), g(9, s[1]), g(10, s[2]))
            tt = [g(5, tv[0]), g(6, tv[1]), g(7, tv[2])]
            if j == self.transn:  # TransN: root motion, X and Z here for the few it isn't turned into velocity for.
                tt = [0, 0, 0] if moves else [tv[0], tt[1], tv[2]]
            if j == 0:
                ss, rr, tt = (self.scale,) * 3, (0, 0, 0), [0, 0, 0]
            m = local(tt, rr, ss)
            world[j] = m if p < 0 else mul(world[p], m)
        return world

    def ecb(self, action, frame):
        """(back, front, bottom, top, the sides' height) on a frame."""
        world = self.world(action, frame)
        xs, ys = [world[i][2][3] for i in self.ids], [world[i][1][3] for i in self.ids]  # forward is +Z, up is +Y
        l, r_, b, t2 = min(xs), max(xs), min(ys), max(ys)
        size = abs(r_ - l)
        if size < 10:
            r_ = .5 * size
            l = -r_
        size = abs(t2 - b)
        if size < 10:
            mid, half = .5 * (t2 + b), .5 * size
            t2, b = mid + half, mid - half
        r_, l, b = max(r_, 2.), min(l, -2.), max(b, 0.)
        return l, r_, b, t2, self.x124 + .5 * (b + t2)


def run(char, nr, moves):
    with open('melee.iso', 'rb') as iso:
        pose = Pose(iso, char, nr)
    print(char, 'scale', pose.scale, 'ecb joints', pose.ids, 'x124', pose.x124, 'snap', *pose.snap)
    for mv in moves:
        action = pose.names[mv]
        frames, _ = pose.anim(action)
        print(mv, 'frames', frames)
        for fr in range(frames + 1):
            l, r_, b, t2, side = pose.ecb(action, fr)
            print(f'  f{fr:2d} bottom {b:6.2f} top {t2:6.2f} left {l:6.2f} right {r_:6.2f} side_y {side:6.2f}')


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], sys.argv[3:])
