"""Throw a projectile with the game's own code, for Crouch Cancel Training's spacing.

scripts/special_flight.py flies the special, and this makes the items it calls for real: the game's own item code makes
them, loads their models, moves them, runs their scripts and lets go of them, on top of its own object library, all from
the ISO. What it needs around it:

- Memory. The allocators only ever move up (HEAP), and an attempt starts over from a copy of the game's variables.
- The files a match has loaded: ItCo.dat, and the character's, whose own OnLoad says which items are its.
- A floor. The game's collision library has a single line at 0, FLOOR to either side.
- The thrower's skeleton, posed from the animation (scripts/jump_tops.py) at the end of every step, for what's thrown from
  a hand or held in one.
- The matrix library's paired singles, which Unicorn doesn't have.

A frame runs in the game's order (the priorities of its GObj procs): the fighter's animation, the items', its input, its
physics, the items' physics and collision, its collision, and what it does last (accessory4_cb), which is when most let go
of a projectile. An item that's just been made has what's left of that frame.

Nobody's hit unless `strike` says so, and then the item does what it does when it hits someone. `target` is who a homing
missile goes for.

Usage: python scripts/item_flight.py [character index ...]
       Every projectile of a B press from the ground: the frames it has a hitbox out, and where.
"""
from collections import Counter, namedtuple
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'tests'), str(ROOT / 'scripts')]
import cpu_shots  # noqa: E402
import fighter_move_data as f  # noqa: E402
import jump_tops  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as rs  # noqa: E402
from special_flight import Flier, Input, LONGEST  # noqa: E402

HEAP, HEAP_SIZE, HEAP_AT = 0x90000000, 0x2000000, 0x81310000  # Where the next one goes is kept at HEAP_AT.
VARIABLES = 0x803B7000, 0x804F0000  # The game's own, which an attempt puts back.
JOINTS, JOINT_SIZE, JOINT_CLASS = 0x81400000, 0x100, 0x80406708  # hsdJObj, and enough references to stay.
FLOOR = 2000.
AFTER, BOOMERANG, LINKS = 90, 50, (6, 20)  # How long items go on for once their thrower could shield.
FTDATA, ATTRIBUTES, ON_LOAD = 0x10C, 0x2D8, 0x803C1154  # Its file, and where OnLoad copies its own attributes.
ITEM_INIT = 0x80266FCC
ITEM_TABLES = ((0x804D6D28, 0x0), (0x804D6D24, 0x4), (0x804D6D38, 0x8), (0x804D6D30, 0xC), (0x804D6D40, 0x10), (0x804D6D04, 0x14))
STAGE_LOAD, STAGE_SCALE = 0x8004D288, 0x801C0498
# The stage's blast zones and camera limits, all well out of the way.
EDGES = {0x80224B38: 1000., 0x80224B50: -1000., 0x80224B68: 1000., 0x80224B80: -1000.,
         0x80224A54: -900., 0x80224A68: 900., 0x80224A80: 900., 0x80224A98: -900.}
CLASS_FIGHTER, KIRBY = 4, 4
ITEM_THROWS = 0x804D6550  # How hard and which way each of the states that throw one does it.
YOSHI_MODELS, FIGHTER_MODELS = (0x5B8, 0x5BC), 0x804D6540  # Only drawn.
GOBJ_LISTS, ITEM_LINK = 0x804D782C, 9  # HSD_GObjPLinkHead: the first of every kind of object.
JOINT_FLAGS = 1 << 23 | 1 << 25  # JOBJ_USER_DEF_MTX and JOBJ_MTX_INDEP_SRT: its matrix is only ever ours.
MEM_ALLOC, OBJ_ALLOC, PIECE_ALLOC = 0x8037F1E4, 0x8037ABC8, 0x80381FA8
FREES = 0x8037F1B0, 0x8037AD20, 0x8038216C
POOLS = 0x80362024, 0x80363FC8, 0x8036A944, 0x8037A714, 0x8037A750, 0x8037AE34, 0x8037CD8C, 0x8037E3FC
GOBJ_CREATE, GOBJ_FREE, GOBJ_PROC, GOBJ_OBJECT, GOBJ_DATA = 0x803901F0, 0x80390228, 0x8038FD54, 0x80390A70, 0x80390B68
JOINT_POSITION, BONE_INDEX, RANDF = 0x8000B1CC, 0x8007500C, 0x80380528
PANICS = 0x80388220, 0x80388278
NEAREST = 0x8026B634
CAMERA = 0x802722B0  # An item's camera box.
CHAIN_HITS = 0x80110980  # Where the chain puts her hitboxes.
SHEIK, CHAIN_OUT, CHAIN_FROM = 7, (303, 306), 22  # Her script makes the hitboxes on that frame, and the chain's code
CHAIN_BOX, CHAIN_BOX_SIZE = 0x914, 0x138          # turns them on and off.
CHAIN_POSE = 0x80110610  # How Sheik's arm points with the chain out. It's as it was here.
COLLISION = 0x80041C78, 0x8005A6F8
MATRICES = 0x803421A4, 0x80342E94
FIGHTER_COLL = sim.FIGHTER + rs.COLL
THROW_FLAGS, ACCESSORIES = 0x2210, (0x21B4, 0x21B0)
ACCESSORY4 = 0x21BC
HITBOXES, HITBOX_SIZE = 0x5D4, 0x13C
DEALT = 0xC34


def moves_up(load):
    """An allocator, as code: the size is `load`'s, and it's 32 more than asked for, so nothing's up against the next."""
    high, low = HEAP_AT >> 16, HEAP_AT & 0xFFFF
    # lis r5, HEAP_AT; <size in r3>; lwz r4, 0(r5); addi r3, r3, 63; rlwinm r3, r3, 0, 0, 26; add r3, r3, r4; stw r3; mr r3, r4
    return (0x3CA00000 | high, *load, 0x80850000 | low, 0x3863003F, 0x54630034, 0x7C632214, 0x90650000 | low, 0x7C832378, 0x4E800020)


# A hitbox out at the end of a frame: the item it's on, which of the character's that is and the script it's on (the
# crouch cancel table's `item`), which one, whether it's new, then what it does (damage, angle, growth, base, set), its
# radius, who it hits, where it was and is, its group, which other items can share, and
# whether it has already hit whoever `strike` was on.
Shot = namedtuple('Shot', 'item slot script id fresh hit radius ground air before now group done')
ARTICLES, MOST_ITEMS = 0x48, 13  # A character's items, in its ftData.
SCRIPT, ARTICLE, HITLAG_DAMAGE = 0x28, 0xC4, 0xCA8
GROUND_BIT, AIR_BIT, AGAIN_BIT = 28, 29, 18  # The last is for one that can hit someone again after a while.
HIT_THEM, VICTIM = 0x8026FAC4, 0x81318000
HITS_WITH = 0xAC4  # Items with the same one count as having hit what any of them has (it_8026FCF8).


class Thrower(Flier):
    """A character whose items are the game's."""
    allowed = [one for one in Flier.allowed if one[0] != 0x80342000] + [
        (0x80003100, 0x8000B1CC), (0x8000B1D0, 0x8000E9F0), (0x8000F9F8, 0x800119DC), (0x800860C4, 0x800877F8), (0x80094818, 0x80094EA4), (0x8009515C, 0x80096144),
        (0x80266F3C, 0x802F4000), (0x8035DD98, 0x8037F1B0), (0x803804F8, 0x80380528), (0x80381BE4, 0x80382A40)]
    patches = Flier.patches | {
        MEM_ALLOC: moves_up(()), PIECE_ALLOC: moves_up(()), OBJ_ALLOC: moves_up((0x80630020,)),
        **{at: (0x4E800020,) for at in (*FREES, CAMERA, CHAIN_POSE)}}
    patches = {at: code for at, code in patches.items() if at != 0x80370928}  # HSD_JObjAnimAll, which runs here.

    def __init__(self, kind):
        super().__init__(kind)
        self.things, self.shots, self.placed, self.moved, self.flagged_by = {}, [], [], {}, {}
        with open(ROOT / 'melee.iso', 'rb') as self.iso:
            self.set_up(kind)

    def set_up(self, kind):
        self.co = f.archive(f.read_file(self.iso, 'PlCo.dat'))
        self.entries = self.functions(*COLLISION)
        self.uc.hook_add(sim.UC_HOOK_BLOCK, self.chain_hits, begin=CHAIN_HITS, end=CHAIN_HITS)
        self.uc.hook_add(sim.UC_HOOK_BLOCK, self.nearest, begin=NEAREST, end=NEAREST)
        self.uc.mem_map(HEAP, HEAP_SIZE)
        self.model = jump_tops.Fighter(self.iso, jump_tops.CAST[kind], kind, self.co)
        self.bones = f.u32(self.co[0], f.u32(self.co[0], self.co[1]['ftLoadCommonData'] + 0x10) + 4 * kind)
        self.posed_at = {}
        self.top = HEAP
        common = self.load('ItCo.dat')['itPublicData']
        for at, offset in ITEM_TABLES:
            self.put(0, self.word_at(common + offset), '>I', at)
        self.put(0, self.word_at(self.load('PlCo.dat')['ftLoadCommonData'] + 4), '>I', ITEM_THROWS)
        self.character = next(at for name, at in self.load(jump_tops.CAST[kind] + '.dat').items() if name.startswith('ftData'))
        items = self.word_at(self.character + ARTICLES)
        self.slots = {self.word_at(items + 4 * slot): slot for slot in reversed(range(MOST_ITEMS))}
        nothing = self.nothing()
        floor = self.floor()
        self.put(0, self.top, '>I', HEAP_AT)
        for pool in POOLS:
            self.call(pool)
        self.call(STAGE_LOAD, floor)
        super().reset()
        self.put(FTDATA, self.character, '>I')
        self.put(ATTRIBUTES, sim.SPECIAL, '>I')
        for offset in YOSHI_MODELS:
            self.put(offset, nothing + 0x1000, '>I')
        self.call(self.word(ON_LOAD + 4 * kind), sim.GOBJ)
        self.mark = self.get(0, '>I', HEAP_AT)
        self.variables = bytes(self.uc.mem_read(VARIABLES[0], VARIABLES[1] - VARIABLES[0]))
        self.kept = bytes(self.uc.mem_read(HEAP, self.mark - HEAP))

    def functions(self, first, last):
        """Where the functions in a range start: whatever's called there."""
        found = set()
        for base, data in sim.sections(self.iso):
            for i, (word,) in enumerate(struct.iter_unpack('>I', data[:len(data) & ~3])):
                if word >> 26 == 18 and word & 3 == 1:
                    to = base + 4 * i + (word & 0x1FFFFFC) - (word & 0x2000000)
                    if first <= to < last:
                        found.add(to)
        return found

    # What's in memory before anything's thrown.
    def word_at(self, address):
        return struct.unpack('>I', self.uc.mem_read(address, 4))[0]

    def load(self, name):
        """A file as the game has it loaded: {root: address}."""
        data = f.read_file(self.iso, name)
        body, roots = f.archive(data)
        body, base = bytearray(body), self.top
        _, size, count = struct.unpack_from('>3I', data)
        for at, in struct.iter_unpack('>I', data[0x20 + size:0x20 + size + 4 * count]):
            struct.pack_into('>I', body, at, struct.unpack_from('>I', body, at)[0] + base)
        self.uc.mem_write(base, bytes(body))
        self.top = base + len(body) + 0x1F & ~0x1F
        return {root: base + at for root, at in roots.items()}

    def nothing(self):
        """Somewhere for pointers to what's left out, and the lists of them. Returns where it is."""
        at = self.top
        self.top = at + 0x2000
        self.uc.mem_write(at + 0x1000, struct.pack('>I', at) * 0x40)
        self.put(0, at + 0x1000, '>I', FIGHTER_MODELS)
        self.lists = at + 0x1800
        self.put(0, self.lists, '>I', GOBJ_LISTS)
        return at

    def floor(self):
        """A stage's collision (MapCollData) with one line in it. Returns where it is."""
        at = self.top
        ends, line, joint = at + 0x40, at + 0x60, at + 0x80
        self.uc.mem_write(ends, struct.pack('>4f', -FLOOR, 0, FLOOR, 0))
        self.uc.mem_write(line, struct.pack('>2H4h2H', 0, 1, -1, -1, -1, -1, 1, 0))  # A floor, of no material.
        ranges = struct.pack('>10h', 0, 1, *(1, 0) * 4)
        self.uc.mem_write(joint, ranges + struct.pack('>4f2h', -FLOOR, -1000, FLOOR, 1000, 0, 2))
        self.uc.mem_write(at, struct.pack('>4I', ends, 2, line, 1) + ranges + struct.pack('>2I', joint, 1))
        self.top = at + 0x100
        return at

    def reset(self):
        if not hasattr(self, 'variables'):
            return super().reset()
        used = self.get(0, '>I', HEAP_AT)
        self.uc.mem_write(HEAP, self.kept + bytes(max(used - self.mark, 0)))
        self.uc.mem_write(VARIABLES[0], self.variables)
        self.put(0, self.mark, '>I', HEAP_AT)
        super().reset()
        self.things, self.shots, self.placed, self.moved = {}, [], [], {}
        self.put(FTDATA, self.character, '>I')
        self.uc.mem_write(sim.GOBJ, struct.pack('>H', CLASS_FIGHTER))
        for part in range(self.parts()):
            self.put(0x10 * part, JOINTS + JOINT_SIZE * part, '>I', sim.PARTS)
            self.uc.mem_write(JOINTS + JOINT_SIZE * part, struct.pack('>IHH4I', JOINT_CLASS, 100, 100, 0, JOINTS + JOINT_SIZE * self.parts(), 0, JOINT_FLAGS) + bytes(JOINT_SIZE - 24))
        self.call(ITEM_INIT)

    # The skeleton.
    def parts(self):
        return len(self.model.part_joint) if not isinstance(self.model.part_joint, dict) else max(self.model.part_joint) + 1

    def skeleton(self):
        """Put every joint where the animation has it, as the game has by the time it's asked."""
        action = self.action(self.state) if self.state else -1
        name = self.ft.actions[action][0] if action >= 0 else ''
        if not name:
            return
        frame = max(int(self.frame), 0)
        key = name, frame
        if key not in self.posed_at:
            world = self.model.world(name, frame)
            joints = self.model.part_joint
            pairs = joints.items() if isinstance(joints, dict) else enumerate(joints)
            self.posed_at[key] = [(part, world[joint]) for part, joint in pairs if joint is not None and joint < len(world)]
        x, y, facing = self.get(rs.POS), self.get(rs.POS + 4), self.get(rs.FACING)
        for part, m in self.posed_at[key]:
            rows = ([facing * v for v in m[2][:3]] + [facing * m[2][3] + x], [*m[1][:3], m[1][3] + y],
                    [-facing * v for v in m[0][:3]] + [-facing * m[0][3]])
            self.uc.mem_write(JOINTS + JOINT_SIZE * part + 0x44, struct.pack('>12f', *(v for row in rows for v in row)))

    # What the game's code asks for that isn't its own to run here.
    def block(self, uc, address, size, extra):
        read = lambda i: uc.reg_read(sim.UC_PPC_REG_0 + 3 + i)  # noqa: E731
        if COLLISION[0] <= address < COLLISION[1]:
            if address not in self.entries or read(0) != FIGHTER_COLL:
                return None  # An item's.
            return super().block(uc, address, size, extra)
        if address == JOINT_POSITION:
            return None
        result = 0
        if MATRICES[0] <= address < MATRICES[1]:
            if address in MATH:
                MATH[address](self, uc)
                result = None
            elif address in self.patches or address == 0x80342418:
                return None
            else:
                return super().block(uc, address, size, extra)
        elif address == GOBJ_CREATE:
            result = self.allocate(0x40)
            uc.mem_write(result, struct.pack('>H2B', read(0) & 0xFFFF, read(1) & 0xFF, read(2) & 0xFF))
            self.things[result] = []
            self.link()
        elif address == GOBJ_PROC:
            if read(0) in self.things:
                self.things[read(0)].append((read(2) & 0xFF, read(1)))
        elif address == GOBJ_FREE:
            self.things.pop(read(0), None)
            self.link()
        elif address == GOBJ_OBJECT:
            uc.mem_write(read(0) + 0x28, struct.pack('>I', read(2)))
        elif address == GOBJ_DATA:
            uc.mem_write(read(0) + 0x2C, struct.pack('>I', read(3)))
        elif address == BONE_INDEX:
            table = f.u32(self.co[0], self.bones + 4)
            result = self.co[0][table + read(1)]
        elif address == STAGE_SCALE:
            self.answer(1.)
            result = None
        elif address in EDGES:
            self.answer(EDGES[address])
            result = None
        elif address == RANDF:
            self.answer(.5)
            result = None
        elif address in PANICS:
            text = lambda at: bytes(uc.mem_read(at, 80)).split(b'\0')[0].decode('ascii', 'replace')  # noqa: E731
            raise RuntimeError(f'the game asserts {text(read(0))}:{read(1)} {text(read(2)) if read(2) > 0x80000000 else ""}')
        else:
            return super().block(uc, address, size, extra)
        if result is not None:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, result)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))
        return None

    def chain_hits(self, uc, address, size, extra):
        at, which = (uc.reg_read(sim.UC_PPC_REG_0 + i) for i in (4, 5))
        self.moved[which] = struct.unpack('>3f', uc.mem_read(at, 12))

    def link(self):
        """The game's own list of the items."""
        items = [*self.things, 0]
        self.put(4 * ITEM_LINK, items[0], '>I', self.lists)
        for item, after in zip(items, items[1:]):
            self.put(0x8, after, '>I', item)

    def allocate(self, size):
        at = self.get(0, '>I', HEAP_AT)
        self.put(0, at + size + 0x3F & ~0x1F, '>I', HEAP_AT)
        return at

    # A frame.
    def run(self, *priorities):
        """The items' procs with these priorities, each one's own in the order it was made."""
        for priority in priorities:
            done = set()
            while True:
                item = next((one for one in self.things if one not in done), None)
                if item is None:
                    break
                done.add(item)
                for at, proc in list(self.things[item]):
                    if at == priority and item in self.things:
                        self.call(proc, item)

    def script(self):
        super().script()
        action = self.action(self.state)
        if action >= 0 and self.ft.actions[action][2]:
            if action not in self.flagged_by:
                self.flagged_by[action] = cpu_shots.shot_flags(self.ft.body, self.ft.actions[action][2])
            if self.letting is not None and int(self.frame) in self.flagged_by[action] and int(self.frame) != self.letting:
                self.put(THROW_FLAGS, self.get(THROW_FLAGS, '>I') | 0x80000000, '>I')
            self.letting = int(self.frame)
        if self.kind == SHEIK and action in CHAIN_OUT and int(self.frame) == CHAIN_FROM:
            for i in range(4):
                self.put(CHAIN_BOX + CHAIN_BOX_SIZE * i, 1, '>I')

    letting = -1

    def enter(self, state, change, start, speed):
        self.letting = -1
        super().enter(state, change, start, speed)

    def animate(self):
        self.run(0)
        super().animate()
        self.skeleton()
        self.run(1)

    def physics(self):
        super().physics()
        self.skeleton()
        self.run(4, 5)

    def late(self):
        for callback in ACCESSORIES:
            if self.get(callback, '>I'):
                self.call(self.get(callback, '>I'), sim.GOBJ)
        self.run(6, 7, 8)
        self.skeleton()
        if self.get(ACCESSORY4, '>I'):
            self.call(self.get(ACCESSORY4, '>I'), sim.GOBJ)
        self.run(9, 11)
        self.ends()

    def ends(self):
        self.shots.append(self.out())
        self.placed.append({i: at for i, at in self.moved.items() if self.get(CHAIN_BOX + CHAIN_BOX_SIZE * i, '>I')})
        self.moved = {}
        if self.strike and self.strike[0] == len(self.shots) - 1:
            self.struck(*self.strike[1:])

    def attempt(self, inputs, frames=LONGEST, hit=None, contact=None):
        """As in special_flight, but the items go on for a while after it. `shots` has every frame's hitboxes, and `placed`
        where Sheik's chain has hers ({id: where})."""
        path = super().attempt(inputs, frames, hit, contact)
        if path:
            self.finish()
        return path

    def finish(self):
        """What the items do once the move's over."""
        for n in range(AFTER + BOOMERANG * (self.kind in LINKS)):
            if not self.things:
                break
            self.run(*(() if n == 0 else (0, 1)), 4, 5, 6, 7, 8, 9, 11)
            self.ends()

    target = None  # Where a homing missile's opponent is, as (x, y).

    def nearest(self, uc, address, size, extra):
        """Who a missile goes for (it_8026B634): the middle of them goes in the second argument."""
        if self.target:
            uc.mem_write(uc.reg_read(sim.UC_PPC_REG_0 + 4), struct.pack('>3f', *self.target, 0))
        uc.reg_write(sim.UC_PPC_REG_0 + 3, sim.GOBJ if self.target else 0)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    strike = None  # (frame, item, which of its hitboxes, damage): what hits someone in the next attempt, and when.

    def struck(self, item, which, damage):
        """An item has hit someone: they're on its list, and the game's own results come of it (Item_8026A294)."""
        if item in self.things:
            data = self.item(item)
            box = data + HITBOXES + HITBOX_SIZE * which
            self.call(HIT_THEM, data, box, 5 if self.get(0x40, '>I', box) >> AGAIN_BIT & 1 else 0, VICTIM, 0)
            self.put(DEALT, damage, '>I', data)
            self.put(HITLAG_DAMAGE, damage, '>I', data)
            for at, proc in list(self.things[item]):
                if at == 14 and item in self.things:
                    self.call(proc, item)

    # What's out.
    def item(self, item):
        return self.get(0x2C, '>I', item)

    def out(self):
        """[Shot]: every hitbox of an item at the end of a frame."""
        found = []
        for item in self.things:
            data = self.item(item)
            if not data or struct.unpack('>H', self.uc.mem_read(item, 2))[0] == CLASS_FIGHTER:
                continue
            for i in range(4):
                box = data + HITBOXES + HITBOX_SIZE * i
                state, group, _, damage = struct.unpack('>3If', self.uc.mem_read(box, 16))
                if not state:
                    continue
                radius, angle, growth, set_, base, _ = struct.unpack('>f5I', self.uc.mem_read(box + 0x1C, 24))
                flags, = struct.unpack('>I', self.uc.mem_read(box + 0x40, 4))
                now, before = (struct.unpack('>3f', self.uc.mem_read(box + at, 12)) for at in (0x4C, 0x58))
                same = self.get(HITS_WITH, '>I', data)
                hit = any(self.get(0x74 + 8 * j, '>I', box) == VICTIM for j in range(12))
                found.append(Shot(item, self.slots.get(self.get(ARTICLE, '>I', data), -1), self.get(SCRIPT, '>i', data), i,
                                  state in (1, 2), (int(damage), angle, growth, base, set_), radius,
                                  *(bool(flags >> bit & 1) for bit in (GROUND_BIT, AIR_BIT)), before, now, (same or item, group), hit))
        return found


def matrix(uc, at):
    v = struct.unpack('>12f', uc.mem_read(at, 48))
    return [list(v[i:i + 4]) for i in (0, 4, 8)]


def _registers(uc, *which):
    return [uc.reg_read(sim.UC_PPC_REG_0 + i) for i in which]


def _single(uc, i):
    return struct.unpack('>d', struct.pack('>Q', uc.reg_read(sim.UC_PPC_REG_FPR0 + i)))[0]


def _put(uc, at, rows):
    values = [v for row in rows for v in row]
    uc.mem_write(at, struct.pack(f'>{len(values)}f', *values))


def _identity(self, uc):
    _put(uc, *_registers(uc, 3), ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0)))


def _copy(self, uc):
    a, b = _registers(uc, 3, 4)
    uc.mem_write(b, bytes(uc.mem_read(a, 48)))


def _concat(self, uc):
    a, b, out = _registers(uc, 3, 4, 5)
    a, b = matrix(uc, a), matrix(uc, b)
    _put(uc, out, [[sum(a[i][k] * b[k][j] for k in range(3)) + (a[i][3] if j == 3 else 0) for j in range(4)] for i in range(3)])


def _transpose(self, uc):
    a, out = _registers(uc, 3, 4)
    m = matrix(uc, a)
    _put(uc, out, [[m[j][i] for j in range(3)] + [0] for i in range(3)])


def _inverse(self, uc):
    a, out = _registers(uc, 3, 4)
    m = matrix(uc, a)
    c = [[m[(i + 1) % 3][(j + 1) % 3] * m[(i + 2) % 3][(j + 2) % 3] - m[(i + 1) % 3][(j + 2) % 3] * m[(i + 2) % 3][(j + 1) % 3]
          for i in range(3)] for j in range(3)]
    det = sum(m[0][j] * c[j][0] for j in range(3))
    if det:
        inv = [[v / det for v in row] for row in c]
        _put(uc, out, [row + [-sum(row[k] * m[k][3] for k in range(3))] for row in inv])
    uc.reg_write(sim.UC_PPC_REG_0 + 3, int(det != 0))


def _rotate(self, uc):
    out, axis = _registers(uc, 3, 4)
    s, c = _single(uc, 1), _single(uc, 2)
    rows = {'X': ((1, 0, 0, 0), (0, c, -s, 0), (0, s, c, 0)), 'Y': ((c, 0, s, 0), (0, 1, 0, 0), (-s, 0, c, 0)),
            'Z': ((c, -s, 0, 0), (s, c, 0, 0), (0, 0, 1, 0))}[chr(axis & 0xFF).upper()]
    _put(uc, out, rows)


def _about(self, uc):
    out, axis = _registers(uc, 3, 4)
    x, y, z = struct.unpack('>3f', uc.mem_read(axis, 12))
    size = math.sqrt(x * x + y * y + z * z) or 1
    x, y, z, angle = x / size, y / size, z / size, _single(uc, 1)
    s, c = math.sin(angle), math.cos(angle)
    t = 1 - c
    _put(uc, out, ((t * x * x + c, t * x * y - s * z, t * x * z + s * y, 0), (t * x * y + s * z, t * y * y + c, t * y * z - s * x, 0),
                   (t * x * z - s * y, t * y * z + s * x, t * z * z + c, 0)))


def _translate(self, uc):
    x, y, z = (_single(uc, i) for i in (1, 2, 3))
    _put(uc, *_registers(uc, 3), ((1, 0, 0, x), (0, 1, 0, y), (0, 0, 1, z)))


def _scale(self, uc):
    x, y, z = (_single(uc, i) for i in (1, 2, 3))
    _put(uc, *_registers(uc, 3), ((x, 0, 0, 0), (0, y, 0, 0), (0, 0, z, 0)))


def _quaternion(self, uc):
    out, q = _registers(uc, 3, 4)
    x, y, z, w = struct.unpack('>4f', uc.mem_read(q, 16))
    s = 2 / ((x * x + y * y + z * z + w * w) or 1)
    _put(uc, out, ((1 - s * (y * y + z * z), s * (x * y - w * z), s * (x * z + w * y), 0),
                   (s * (x * y + w * z), 1 - s * (x * x + z * z), s * (y * z - w * x), 0),
                   (s * (x * z - w * y), s * (y * z + w * x), 1 - s * (x * x + y * y), 0)))


def _apply(move):
    def go(self, uc):
        m, v, out = _registers(uc, 3, 4, 5)
        m, v = matrix(uc, m), struct.unpack('>3f', uc.mem_read(v, 12))
        _put(uc, out, [[sum(m[i][k] * v[k] for k in range(3)) + (m[i][3] if move else 0) for i in range(3)]])
    return go


def _vector(count, work, scalar=False):
    """A vector function of `count` vectors, which returns a number or writes one after them."""
    def go(self, uc):
        at = _registers(uc, *range(3, 4 + count))
        vectors = [struct.unpack('>3f', uc.mem_read(a, 12)) for a in at[:count]]
        out = work(*vectors, _single(uc, 1))
        if scalar:
            self.answer(out)
        else:
            _put(uc, at[count], [out])
    return go


def _size(v):
    return math.sqrt(sum(a * a for a in v))


MATH = {
    0x803421A4: _identity, 0x803421D0: _copy, 0x80342204: _concat, 0x803422D0: _transpose, 0x80342320: _inverse,
    0x80342488: _rotate, 0x80342530: _about, 0x80342634: _translate, 0x80342668: _scale, 0x80342690: _quaternion,
    0x80342AA8: _apply(True), 0x80342AFC: _apply(False),
    0x80342D78: _vector(2, lambda a, b, _: [x - y for x, y in zip(a, b)]),
    0x80342D9C: _vector(1, lambda a, s: [x * s for x in a]),
    0x80342DB8: _vector(1, lambda a, _: [x / (_size(a) or 1) for x in a]),
    0x80342DFC: _vector(1, lambda a, _: _size(a), True),
    0x80342E38: _vector(2, lambda a, b, _: sum(x * y for x, y in zip(a, b)), True),
}


def main():
    for kind in [int(a) for a in sys.argv[1:]] or [k for k in range(27) if k != 11]:
        flier = Thrower(kind)
        for which in ('N', 'S', 'Hi', 'Lw'):
            path = flier.attempt([Input(0, 0, which)]) if (kind, which) != (KIRBY, 'N') else None  # It'd be another's.
            print(f'{flier.name[:14]:14} {which:2} ' + (f'shields {len(path)}' if path else 'never stands again by itself'))
            show(flier.shots)


def show(shots):
    """Each item's hitboxes, by the script it's on and what they do."""
    runs = {}
    for n, some in enumerate(shots):
        for shot in some:
            runs.setdefault((shot.item, shot.slot, shot.script, shot.id, shot.hit), []).append((n, shot))
    seen = Counter()
    for (item, slot, script, box, hit), run in runs.items():
        seen[slot, script, box, hit] += 1
        if seen[slot, script, box, hit] > 3:
            continue
        (a, first), (b, last) = run[0], run[-1]
        where = ' to '.join('%.1f, %.1f' % (shot.now[0], shot.now[1]) for shot in (first, last))
        print(f"    item {slot}, {script}: {item & 0xFFFFF:05x} box {box} {hit[0]}% {hit[1:]} r {first.radius:.2f}, {a}-{b}, {where}"
              + ('' if first.ground else ', air only') + (f' (new {sum(s.fresh for _, s in run)}x)' if sum(s.fresh for _, s in run) > 1 else ''))


if __name__ == '__main__':
    main()
