"""Fly a special move with the game's own code and print its path.

A move is a chain of states, and each state has callbacks in the DOL: every frame
the game advances its animation and script, runs the animation callback (which
starts the next state), then the physics callback, and adds the velocity to the
position. This runs those callbacks in Unicorn on a fighter with the ISO's
attributes, so a path has the game's own physics instead of a copy of them.

What isn't movement (effects, sounds, hitboxes, items) is stubbed: ALLOWED says
what runs, and the last line printed is what was skipped. Collision isn't run, so
nothing lands, bonks or grabs a ledge. The stick and the held buttons are
functions of the frame (Sim.fly); from the command line the stick is centered.

Checks: tests/test_recovery_spots.py compares it with the paths already known.

Run: python scripts/move_sim.py [melee.iso] <Pl prefix, like Ms> <S, Hi, Lw or N, or its enter function> [frames]
"""
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts')]
from unicorn import Uc, UcError, UC_ARCH_PPC, UC_HOOK_BLOCK, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_PROT_ALL  # noqa: E402
from unicorn.ppc_const import (UC_PPC_REG_0, UC_PPC_REG_1, UC_PPC_REG_FPR0, UC_PPC_REG_LR,  # noqa: E402
                               UC_PPC_REG_MSR, UC_PPC_REG_PC)
import fighter_move_data as f  # noqa: E402
import recovery_windows as r  # noqa: E402

FIGHTER, GOBJ, JOBJ, SPECIAL, COMMON, PARTS = (0x81000000 + 0x10000 * i for i in range(6))
STACK, STOP = 0x81100000, 0x81200000
R13, R2 = 0x804DB6A0, 0x804DF9E0
COMMON_POINTER = 0x804D6554
CHANGE_STATE, ADVANCE, REMAINING, RANDI = 0x800693AC, 0x8006EBA4, 0x8006F238, 0x80380580
ENDS = (0x80096900, 0x800969D8, 0x800CC730)  # The helpless fall's two entries, and Fall's: the move's over.
ENTER = {'S': 0x803C1574, 'Hi': 0x803C146C, 'Lw': 0x803C14F0, 'N': 0x803C15F8}  # Each kind's air special (ftData).
# What runs: the shared fighter physics, the vector and math helpers and every character's own code.
ALLOWED = [(0x8007C930, 0x8007E0E4), (0x80084A18, 0x800865CC), (0x800D7000, 0x800D7100),
           (0x800DEAE8, 0x80150000), (0x8000D008, 0x8000E000), (0x80022B00, 0x80023100),
           (0x80322000, 0x80329000), (0x80342000, 0x80343000)]
# sinf and cosf's 4/pi - 1, in four parts, which the game copies here from its constants as it starts. Without
# it they're off by up to a third, and so is every move at an angle.
TRIG, TRIG_CONSTANTS = 0x80400778, 0x803B8F40
ROOT_JOINT = {'Gw': 2}  # The joint whose motion moves the fighter: TransN, the second, for everyone else.
KEEP_SCRIPT = 0x80  # Ft_MF_UpdateCmd: carry on in the script without running what's behind.
B, A, Z, L, R = 0x200, 0x100, 0x10, 0x40, 0x20


def sections(iso):
    iso.seek(0x420)
    at, = struct.unpack('>I', iso.read(4))
    iso.seek(at)
    header = iso.read(0x100)
    out = []
    for offset, address, size in zip(*(struct.unpack_from('>18I', header, o) for o in (0, 0x48, 0x90))):
        if size:
            iso.seek(at + offset)
            out.append((address, iso.read(size)))
    return out


def script_flags(body, p):
    """The flags a script sets for the move's code, as (animation frame, which, value). ftAction_80073240 runs
    it with a timer that's -1 on frame 0: a plain wait (1) adds to that, so a script's first one lands a frame
    early, and a wait until a frame (2) lands on it."""
    now, loops, calls, out = -1, [], [], []
    for _ in range(5000):
        word = f.u32(body, p)
        op, low = word >> 26, word & 0x3FFFFFF
        if op == 0 or now > 400:
            return out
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
            p = f.u32(body, p + 4)
            continue
        elif op == 6:
            p = calls.pop()
            continue
        elif op == 7:
            p = f.u32(body, p + 4)
            continue
        elif op == 19:
            out.append((max(now, 0), (word >> 24) & 3, word & 0xFFFFFF))
        elif op == 20 and low == 0:  # The frame the stick can turn it around: 0x2210's bit, as if a fifth flag.
            out.append((max(now, 0), 4, 0x10000000))
        p += 4 * (r.WORDS[op - 10] if op >= 10 else 1)
    return out


def gaps(ranges):
    """What isn't in any of the ranges, as (first, last)."""
    at = 0x80000000
    for low, high in sorted(ranges):
        if low > at:
            yield at, low - 1
        at = max(at, high)
    yield at, 0x817FFFFF


class Sim:
    """One character, set up once; fly() plays a move from a standstill in the air."""
    allowed, patches = ALLOWED, {}  # What runs, and {function: the code to run in its place}.

    def __init__(self, iso, prefix):
        kind = next(k for k, (p, _) in (r.CAST.items() if isinstance(r.CAST, dict) else enumerate(r.CAST))
                    if p == prefix)
        self.prefix, self.kind, self.ft = prefix, kind, r.Fighter(iso, r.read_dol(iso), kind)
        self.word = r.read_dol(iso)
        self.table = self.word(r.STATE_TABLES + 4 * kind)
        self.uc = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.uc.mem_map(0x80000000, 0x1800000, UC_PROT_ALL)
        for address, data in sections(iso):
            self.uc.mem_write(address, data)
        self.uc.mem_write(TRIG, bytes(self.uc.mem_read(TRIG_CONSTANTS, 16)))
        for address, code in self.patches.items():
            self.uc.mem_write(address, struct.pack(f'>{len(code)}I', *code))
        for first, last in gaps([*self.allowed, *((at, at + 4 * len(code)) for at, code in self.patches.items())]):
            self.uc.hook_add(UC_HOOK_BLOCK, self.block, begin=first, end=last)
        plco = f.read_file(iso, 'PlCo.dat')
        body, roots = f.archive(plco)
        common = f.u32(body, roots['ftLoadCommonData'])
        self.uc.mem_write(COMMON, body[common:common + 0x900])
        body, roots = self.ft.body, f.archive(self.ft.archive)[1]
        data = next(off for name, off in roots.items() if name.startswith('ftData'))
        self.attributes = body[f.u32(body, data):][:0x184]
        self.special = body[f.u32(body, data + 4):][:0x200]
        self.scale = struct.unpack_from('>f', self.attributes, 0x8C)[0]
        self.motion = {}
        self.stubs = set()

    # Memory
    def put(self, offset, value, fmt='>f', base=FIGHTER):
        self.uc.mem_write(base + offset, struct.pack(fmt, value))

    def get(self, offset, fmt='>f', base=FIGHTER):
        return struct.unpack(fmt, self.uc.mem_read(base + offset, struct.calcsize(fmt)))[0]

    # Stubs
    def block(self, uc, address, size, _):
        if address == STOP:
            uc.emu_stop()
            return
        back = uc.reg_read(UC_PPC_REG_LR)
        if address == back:  # The end of a function that's only partly allowed: it'd never return.
            uc.emu_stop()
            raise RuntimeError(f'{address:#x} is past what runs')
        if address == CHANGE_STATE:
            self.enter(uc.reg_read(UC_PPC_REG_0 + 4), uc.reg_read(UC_PPC_REG_0 + 5), *(
                struct.unpack('>d', struct.pack('>Q', uc.reg_read(UC_PPC_REG_FPR0 + i)))[0] for i in (1, 2)))
            uc.reg_write(UC_PPC_REG_0 + 3, GOBJ)
            back = self.get(0x21EC, '>I') or back  # What the move set to run on the change; it returns for us.
            self.put(0x21EC, 0, '>I')
        elif address in ENDS:
            self.state = 0
        elif address == RANDI:
            uc.reg_write(UC_PPC_REG_0 + 3, 1)  # Not 0, which is Luigi's misfire.
        elif address == ADVANCE:
            self.advance()
        elif address == REMAINING:
            uc.reg_write(UC_PPC_REG_0 + 3, int(self.frame < self.length))
        else:
            self.stubs.add(address)
            uc.reg_write(UC_PPC_REG_0 + 3, 0)
        uc.reg_write(UC_PPC_REG_PC, back)

    def call(self, address, *args):
        if not address:
            return
        uc = self.uc
        uc.reg_write(UC_PPC_REG_MSR, 0x2000)
        for register, value in ((1, STACK), (2, R2), (13, R13)):
            uc.reg_write(UC_PPC_REG_0 + register, value)
        for i, value in enumerate(args):
            uc.reg_write(UC_PPC_REG_0 + 3 + i, value)
        uc.reg_write(UC_PPC_REG_LR, STOP)
        try:
            uc.emu_start(address, STOP, count=200000)
        except UcError as error:
            raise RuntimeError(f'{error} at {uc.reg_read(UC_PPC_REG_PC):#x} in state {self.state}') from error

    # The animation and script
    def enter(self, state, change, start, speed):
        """Fighter_ChangeMotionState's part that matters: the state, and its animation and script at the frame it
        starts on, which it runs. So a move's first state is on frame 1 by its first physics, since the move's own
        code advances it again."""
        self.state, action = state, self.ft.states.get(state, -1)
        self.put(0x10, state, '>I')
        self.frame, self.speed, self.length, self.flags, self.track = start, speed, 0, [], None
        self.put(0x894, self.frame)
        self.put(0x89C, speed)
        self.uc.mem_write(FIGHTER + 0x6A4, bytes(12))
        if action < 0:
            return
        self.length = self.ft.length(action)
        if action not in self.motion:
            name, (offset, size), script = self.ft.actions[action]
            frames, tracks = f.root_motion(self.ft.aj[offset:offset + size], self.scale, ROOT_JOINT.get(self.prefix, 1)) if size else (0, {})
            self.motion[action] = (tracks, script_flags(self.ft.body, script) if script else [])
        self.track, flags = self.motion[action]
        self.flags = [flag for flag in flags if not (change & KEEP_SCRIPT and flag[0] <= start)]
        self.names.append((self.now, state, self.ft.actions[action][0]))
        self.script()

    def advance(self):
        before = max(self.frame, 0)
        self.frame += self.speed
        self.put(0x894, self.frame)
        for offset, kind in ((0x6A8, f.TRAY), (0x6AC, f.TRAZ)):
            track = (self.track or {}).get(kind)
            if track:
                self.put(offset, track[min(int(self.frame), len(track) - 1)] - track[min(int(before), len(track) - 1)])
        self.script()

    def script(self):
        while self.flags and self.flags[0][0] <= self.frame:
            _, which, value = self.flags.pop(0)
            self.put(0x2200 + 4 * which, value, '>I')

    def callbacks(self):
        at = self.table + 0x20 * (self.state - r.FIRST_SPECIAL)
        return [self.word(at + 0x0C + 4 * i) for i in range(3)]

    def fly(self, enter, frames, stick=lambda n: (0, 0), hold=lambda n: 0, velocity=(0, 0), smash=True, setup=None):
        """The path from calling enter ('S', 'Hi', 'Lw', 'N' or an address): where the fighter is after
        each frame, as (x, y, state), up to the one it falls on again. smash is whether the stick was tapped for it."""
        enter = self.word(ENTER[enter] + 4 * self.kind) if enter in ENTER else enter
        uc = self.uc
        for base in (FIGHTER, GOBJ, JOBJ, SPECIAL, PARTS):
            uc.mem_write(base, bytes(0x4000))
        uc.mem_write(GOBJ + 0x28, struct.pack('>II', JOBJ, FIGHTER))
        uc.mem_write(FIGHTER + 0x110, self.attributes)
        uc.mem_write(SPECIAL, self.special)
        uc.mem_write(COMMON_POINTER, struct.pack('>I', COMMON))
        for offset, value, fmt in ((0x0, GOBJ, '>I'), (0x4, self.kind, '>I'), (0x2C, 1, '>f'), (0x30, 1, '>f'),
                                   (0x34, 1, '>f'), (0x38, 1, '>f'), (0x3C, 1, '>f'), (0xE0, 1, '>I'),
                                   (0x2D4, SPECIAL, '>I'), (0x5E8, PARTS, '>I'), (0x80, velocity[0], '>f'), (0x84, velocity[1], '>f')):
            self.put(offset, value, fmt)
        if not smash:  # Frames since the stick was last tapped each way.
            uc.mem_write(FIGHTER + 0x670, bytes([0xFE]) * 8)
        self.now, self.names, self.state, self.length, self.frame = 0, [], 0, 0, 0
        self.flags, self.track, held = [], None, 0
        x = y = 0.0
        if setup:
            setup(self)
        path = []
        for n in range(frames):
            self.now = n
            down = hold(n)
            for offset, value in zip((0x620, 0x624), stick(n)):
                self.put(offset, value)
            self.put(0x65C, down, '>I')
            self.put(0x668, down & ~held, '>I')
            held = down
            if n == 0:
                self.call(enter, GOBJ)
            else:
                self.advance()
                for i in range(2):
                    if self.state:
                        self.call(self.callbacks()[i], GOBJ)
            if not self.state:
                break
            self.put(0xB0, x)
            self.put(0xB4, y)
            self.call(self.callbacks()[2], GOBJ)  # Some move the fighter themselves too, like PK Thunder 2.
            for offset in (0, 4):  # Fighter_procUpdate: the frame's acceleration, then the move.
                self.put(0x80 + offset, self.get(0x80 + offset) + self.get(0x74 + offset))
                self.put(0x74 + offset, 0)
            x, y = self.get(0xB0) + self.get(0x80), self.get(0xB4) + self.get(0x84)
            path.append((x, y, self.state))
        return path


def names():
    symbols = {}
    for line in (ROOT / 'GTME01.map').read_text(errors='replace').splitlines():
        found = re.match(r'\s*([0-9a-f]{8}) [0-9a-f]{8} ([0-9a-f]{8})? ?.* (\S+)\s*$', line)
        if found:
            symbols[int(found.group(1), 16)] = found.group(3)
    return symbols


def main():
    args = sys.argv[1:]
    path = args.pop(0) if args and args[0].lower().endswith('.iso') else ROOT / 'melee.iso'
    prefix, enter = args[0], args[1] if args[1] in ENTER else int(args[1], 16)
    frames = int(args[2]) if len(args) > 2 else 200
    with open(path, 'rb') as iso:
        sim = Sim(iso, prefix)
    path = sim.fly(enter, frames)
    for n, (x, y, state) in enumerate(path):
        print(f'{n + 1:4} {state} {x:8.3f} {y:8.3f}')
    print('States:', ', '.join(f'{name} ({state}) from frame {n + 1}' for n, state, name in sim.names))
    print('Skipped:', ', '.join(hex(s) for s in sorted(sim.stubs)))


if __name__ == '__main__':
    main()
