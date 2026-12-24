"""Ledgechase's CPU off the ledge, flown by the game's own code.

tests/recovery_sim.py's fighter and stage, but the event's compiled code (tests/ledgechase_sim_probe.c) runs in
the same emulator as the game's, on the same fighter: when it presses something and calls the state's own
input check, that's the game's. The CPU starts hanging from the ledge, on the first frame it can act.

Frames count from the one it lets go on, which is 1. Landing, the ledge again or dying ends it. There's no
opponent to hit, only where you stand, and no landing lag. Lasers leave from src/laser_lines.h's height over
where the fighter was the frame before. A pass here means it works against those rules, not that it was seen
in Dolphin.

Run: python tests/ledgechase_sim.py [character ...]     every aerial from a ledge hop, on every legal stage
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import os
import struct
import subprocess
import sys
from types import SimpleNamespace
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / 'scripts')]
import move_sim as sim
import recovery_sim as base

PROBE = 0x81400000
CLIFF_WAIT, CLIFF_WAIT_LAG = 253, 2  # It takes a frame of the stick at rest before it can let go.
GETUP, JUMP, ROLL, ATTACK, HOP, DASH = range(6)  # LCOption
AIR = ['None', 'Neutral Air', 'Forward Air', 'Down Air', 'Back Air', 'Up Air', 'Neutral B', 'Up B', 'Side B Toward',
       'Side B Away', 'Down B', 'Random']  # CPU_AIR_ATTACKS
MOVES = {'AttackAirN': 'nair', 'AttackAirF': 'fair', 'AttackAirB': 'bair', 'AttackAirHi': 'uair', 'AttackAirLw': 'dair'}
LEDGE_EXISTS, LEDGE_AT, SHOOT = 0x80054ED8, (0x80053ECC, 0x80053DA4), 0x8029C6A4
LASER = {'Fox': 9.5471, 'Falco': 9.3201}  # src/laser_lines.h, over the feet.
LASER_ROW, LASERS = 3, ['Random', 'Both Low', 'First Mid', 'First High']  # SETUP_LASER and its choices.
# The side platforms: near end, far end and height, as (x, x, y) on the right (scripts/legal_stage_positions.py). Fountain's
# move, so it has a few heights.
PLATFORMS = {'Battlefield': (57.6, 20., 27.2), 'Dream Land': (63.075, 31.704, 30.243), "Yoshi's Story": (59.5, 28., 23.45),
             'Pokemon Stadium': (55., 25., 25.), 'Fountain of Dreams': (49.5, 21., 22.125)}
WAIT, SQUAT, LANDING, PASS = 14, 39, 42, 244
PASS_STICK, PASS_FRAMES, PASS_SPEED = 0x464, 0x470, 0x46C  # ftCommonData, for dropping through a platform (ftCo_Pass.c).
STATE, STATE_FRAME, LANDING_LAG, CPU_STICK_Y = 0x10, 0x894, 0x1F4, base.CPU + 5
STICK_Y, FALL_THROUGH = 0x624, 0x25C
STAYS = 30  # After this long standing there it isn't coming down.
INVINCIBLE = 29  # With perfect timing: 30 frames from the first that it hangs, the first of them at rest.


def build():
    command = ['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin',
               '-msdata=none', '-mcpu=750', '-nostdlib',
               f'-Wl,-Ttext={PROBE:#x},-e,SimInit,--defsym=Fighter_PhysAir_CheckFastfall=0x8007D528',
               'tests/ledgechase_sim_probe.c', '-o', 'build/ledgechase-sim.elf']
    subprocess.run(command, cwd=ROOT, check=True)


def elf():
    """(sections to load, symbols)."""
    data = (ROOT / 'build/ledgechase-sim.elf').read_bytes()
    at, = struct.unpack_from('>I', data, 0x20)
    stride, count = struct.unpack_from('>HH', data, 0x2E)
    sections = [struct.unpack_from('>10I', data, at + i * stride) for i in range(count)]
    load, symbols = [], {}
    for _, kind, flags, address, offset, size, link, _, _, entry in sections:
        if flags & 2 and size:
            load.append((address, bytes(size) if kind == 8 else data[offset:offset + size]))
        if kind == 2:
            names = data[sections[link][4]:][:sections[link][5]]
            for i in range(0, size, entry):
                name, value = struct.unpack_from('>II', data, offset + i)
                symbols[names[name:].split(b'\0', 1)[0].decode()] = value
    return load, symbols


class Frame(NamedTuple):
    """The end of a frame. `inside` is from the ledge toward the stage, `h` over it."""
    n: int
    state: int
    inside: float
    h: float
    fast: bool
    hitting: bool


class Hop(NamedTuple):
    result: str     # 'stage', 'platform' (it stays up there), 'ledge', 'dead', 'reset' (the event gave up) or 'timeout'.
    frames: list    # Each Frame since it let go.
    shots: list     # Lasers, as (frame, inside, height over the ledge).

    @property
    def last(self): return self.frames[-1]
    @property
    def jumped(self): return next((f.n for f in self.frames if f.state in (27, 28, *range(341, 346))), None)
    @property
    def peak(self): return max(f.h for f in self.frames)
    @property
    def hits(self): return [f for f in self.frames if f.hitting]
    @property
    def attacked(self):
        """The first frame of its attack."""
        return next((f.n for f in self.frames if 65 <= f.state <= 69 or f.state > 345), None)


class Climber(base.Fighter):
    """One character hanging from a ledge, with the event playing it."""
    allowed = base.Fighter.allowed + [(0x80081544, 0x800815E4), (0x8009A804, 0x8009B500), (0x8009A2A8, 0x8009A3C8), (PROBE, PROBE + 0x100000)]

    def __init__(self, name):
        # The probe recovery_sim copies its fighter to isn't here.
        nothing = SimpleNamespace(mem_read=lambda at, size: bytes(size), mem_write=lambda *_: None)
        symbols = dict.fromkeys(('sim_out', 'fighters', 'attributes', 'sim_fighter'), 0)
        super().__init__(SimpleNamespace(cpu=nothing, symbols=symbols), name)
        load, self.symbols = elf()
        for address, data in load:
            self.uc.mem_write(address, data)
        self.shots, self.windows = [], {}
        self.pose.follow(self.pose.transn)
        _, tracks = self.pose.anim(self.action(CLIFF_WAIT))
        self.hang = [tracks[self.pose.transn, kind][-1] * self.scale if (self.pose.transn, kind) in tracks else 0.
                     for kind in (sim.f.TRAY, sim.f.TRAZ)]

    def show(self): pass

    def ask(self, name, *args):
        self.call(self.symbols[name], *(a & 0xFFFFFFFF for a in args))
        value = self.uc.reg_read(sim.UC_PPC_REG_0 + 3)
        return value - (1 << 32) if value >> 31 else value

    def place(self, stage, side=1):
        self.stage, self.side = stage, side
        self.ledge, self.blast, self.lines = base.STAGES[stage]
        self.platform = PLATFORMS.get(stage)
        self.reset()
        return self

    def block(self, uc, address, size, extra):
        if address == LEDGE_EXISTS:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, 1)
        elif address in LEDGE_AT:
            uc.mem_write(uc.reg_read(sim.UC_PPC_REG_0 + 4), struct.pack('>3f', self.side * self.ledge[0], self.ledge[1], 0))
        elif address == SHOOT:
            self.shots.append((self.now, self.inside_h[0], self.inside_h[1] + LASER[self.name]))
        elif address == sim.RANDI:
            uc.reg_write(sim.UC_PPC_REG_0 + 3, 1)
        else:
            return super().block(uc, address, size, extra)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    @property
    def inside_h(self): return -self.out, self.h

    def hitting(self):
        """Whether the move it's in has a hitbox out."""
        action = self.action(self.state)
        if action not in self.windows:
            try:
                self.windows[action] = self.ft.windows(action) if action >= 0 else None
            except ValueError:  # A script that goes on until the move's own code ends it.
                self.windows[action] = None
        found = self.windows[action]
        return bool(found) and int(self.frame) in found['hit']

    def think(self, rows=None):
        # The move's script says when it can be interrupted, and the game's code reads it from here.
        flags, found = self.get(0x2218, '>B'), self.hitting() is not None and self.windows[self.action(self.state)]
        early = bool(found) and found['iasa'] is not None and self.frame >= found['iasa']
        self.put(0x2218, flags | 0x80 if early else flags & 0x7F, '>B')
        if self.ask('SimThink'):
            self.result = 'reset'

    def stand(self):
        """A frame on the platform, after the event's think: landing lag, then crouching and dropping through as the game does."""
        stick = struct.unpack('>b', bytes(self.uc.mem_read(sim.FIGHTER + CPU_STICK_Y, 1)))[0] / 80
        down = stick <= -struct.unpack('>f', bytes(self.uc.mem_read(sim.COMMON + PASS_STICK, 4)))[0]
        self.stood += 1
        if self.standing != SQUAT:
            lag = self.get(LANDING_LAG)
            if self.stood > lag and down:
                self.standing, self.stood = SQUAT, 0
            elif self.stood > lag + STAYS:
                self.result = 'platform'
            state = self.standing
        else:
            wait = struct.unpack('>f', bytes(self.uc.mem_read(sim.COMMON + PASS_FRAMES, 4)))[0]
            state = SQUAT
            if self.stood > wait:
                self.standing = None
                self.enter(PASS, 0, 0, 1)
                self.put(base.AIR, 1, '>I')
                self.put(base.VEL + 4, struct.unpack('>f', bytes(self.uc.mem_read(sim.COMMON + PASS_SPEED, 4)))[0])
                return
        self.put(STATE, state, '>I')
        self.put(STATE_FRAME, float(self.stood))

    def lands_on_platform(self, before):
        """Whether its feet came down on the side platform this frame."""
        if not self.platform or self.get(base.VEL + 4) >= 0 or self.passed:
            return False
        jumping = 25 <= self.state <= 34 or 341 <= self.state <= 345 and self.name in ('Jigglypuff', 'Kirby')
        if jumping and self.get(STICK_Y) <= struct.unpack('>f', bytes(self.uc.mem_read(sim.COMMON + FALL_THROUGH, 4)))[0]:
            return False  # Holding down goes through (ftCo_80096CC8), but not in an attack.
        near, far, height = self.platform
        feet = self.y + self.ecb[1]
        return before >= height > feet and far <= self.side * self.x <= near

    def own_rows(self):
        """The Ledge Options rows this character has: [(place in Ledge_Rows, name, On to start)]."""
        self.ask('SimInit')
        out, i = [], 0
        while (mine := self.ask('SimRow', i, 0)) >= 0:
            if mine:
                name = bytes(self.uc.mem_read(self.ask('SimRow', i, 1) & 0xFFFFFFFF, 64)).split(b'\0')[0].decode()
                out.append((i, name, bool(self.ask('SimRow', i, 2))))
            i += 1
        return out

    def climb(self, option=HOP, air='None', setup=(), rows=(), seed=1, frames=200, only=None, after=(), nudge=(0, 0), platform=None):
        """One attempt. setup and rows are ((row, value), ...) of Ledge Setup and the main menu.
        With `only`, it picks from Ledge Options with just that one of Ledge_Rows On, and option isn't used. `after` is
        (function, arguments...) of the probe's to call once the attempt has started, and `nudge` moves where it hangs
        from, out and up. `platform` is a height for the side platform instead of the stage's."""
        self.reset()
        self.standing, self.stood, self.passed = None, 0, False
        self.platform = PLATFORMS.get(self.stage)
        if platform is not None:
            self.platform = (*self.platform[:2], platform)
        self.ask('SimInit')
        self.ask('SimLedge', round(self.ledge[0] * 1000), round(self.ledge[1] * 1000))
        ends = sorted(self.side * x for x in self.platform[:2]) if self.platform else (0, 0)
        self.ask('SimPlatform', *(round(x * 1000) for x in (*ends, self.platform[2] if self.platform else 0)))
        self.ask('SimSeed', seed)
        for row, value in setup:
            self.ask('SimSetup', row, value)
        for row, value in rows:
            self.ask('SimMain', row, value)
        if only is not None:
            option = -1
            self.ask('SimOnly', only)
        up, ahead = self.hang[0] + nudge[1], self.hang[1] - nudge[0]
        self.x, self.y = self.side * (self.ledge[0] - ahead), self.ledge[1] + up
        for offset, value in ((base.POS, self.x), (base.POS + 4, self.y), (base.PREV_POS, self.x), (base.PREV_POS + 4, self.y),
                              (base.COLL + 4, self.x), (base.COLL + 8, self.y), (base.FACING, -self.side),
                              (0x690, up), (0x694, ahead)):
            self.put(offset, value)
        self.enter(CLIFF_WAIT, 0, 0, 1)
        self.set_ecb()
        self.shots, trail, let_go = [], [], None
        self.ask('SimStart', int(self.side > 0), option, AIR.index(air))
        if after:
            self.ask(*after)
        for self.now in range(1, frames):
            self.put(base.POS_DELTA, self.get(base.POS) - self.get(base.PREV_POS))
            self.put(base.POS_DELTA + 4, self.get(base.POS + 4) - self.get(base.PREV_POS + 4))
            self.uc.mem_write(sim.FIGHTER + base.PREV_POS, bytes(self.uc.mem_read(sim.FIGHTER + base.POS, 12)))
            if self.standing:
                self.think()
                self.stand()
                trail.append(Frame(self.now - let_go + 1, self.standing or PASS, -self.out, self.h, False, False))
                if self.result:
                    break
                continue
            self.advance()
            self.call(self.get(base.CALLBACKS + 4, '>I'), sim.GOBJ)
            self.count += 1
            self.think()
            self.call(base.INPUT, sim.GOBJ)
            self.call(base.UPDATE, sim.GOBJ)
            lock = self.get(base.COLL_LOCK, '>i')
            if lock > 0:
                self.put(base.COLL_LOCK, lock - 1, '>i')
            self.env = 0
            if self.state == CLIFF_WAIT:
                continue
            let_go = let_go or self.now
            feet = self.y + self.ecb[1]
            self.call(self.get(base.CALLBACKS + 0xC, '>I'), sim.GOBJ)
            self.x, self.y = self.get(base.POS), self.get(base.POS + 4)
            trail.append(Frame(self.now - let_go + 1, self.state, -self.out, self.h, bool(self.get(0x221A, '>B') & 8), self.hitting()))
            if self.lands_on_platform(feet):
                self.y = self.platform[2]
                self.standing, self.stood, self.passed = LANDING, 0, True
                self.put(base.POS + 4, self.y)
                self.put(base.COLL + 8, self.y)
                self.put(base.AIR, 0, '>I')
                self.put(STATE, LANDING, '>I')
                self.put(STATE_FRAME, 0.)
                for speed in (base.VEL, base.VEL + 4):
                    self.put(speed, 0.)
            if self.y < self.blast:
                self.result = 'dead'
            if self.result:
                break
        return Hop(self.result or 'timeout', trail, [(n - (let_go or 0) + 1, x, h) for n, x, h in self.shots])


climbers = {}


def climber(name, stage='Final Destination', side=1):
    if name not in climbers:
        climbers[name] = Climber(name)
    return climbers[name].place(stage, side)


def describe(hop):
    last = hop.last
    text = f'{hop.result} f{last.n}, jumps f{hop.jumped}, peak {hop.peak:.0f}, attacks f{hop.attacked}'
    if hop.hits:
        text += f', hits f{hop.hits[0].n}-{hop.hits[-1].n} from {hop.hits[0].h:.0f} up {hop.hits[0].inside:.0f} in to {hop.hits[-1].h:.0f} up {hop.hits[-1].inside:.0f} in'
    if hop.shots:
        text += ', lasers ' + ' and '.join(f'f{n} at {h:.0f}' for n, _, h in hop.shots)
    return text + f', lands {last.inside:.0f} in'


def report(job):
    name, stage = job
    cpu, out = climber(name, stage), []
    for air in AIR[:6]:
        for seed in range(1, 4):
            out.append(f'{name:12} {stage:18} {air:12} {describe(cpu.climb(HOP, air, seed=seed))}')
    for height, label in enumerate(LASERS[1:], 1) if name in LASER else ():
        out.append(f'{name:12} {stage:18} {label:12} {describe(cpu.climb(HOP, "Neutral B", ((LASER_ROW, height),)))}')
    return out


def main():
    build()
    names = sys.argv[1:] or ['Jigglypuff', 'Fox', 'Falco', 'Marth']
    with ProcessPoolExecutor(min(8, os.cpu_count())) as pool:
        for lines in pool.map(report, [(name, stage) for name in names for stage in ('Final Destination', "Yoshi's Story")]):
            print(*lines, sep='\n', flush=True)


if __name__ == '__main__':
    main()
