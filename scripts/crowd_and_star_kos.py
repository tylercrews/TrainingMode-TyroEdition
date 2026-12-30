"""What makes the crowd react, and what decides a star KO or a screen KO. The numbers in
notes/frame-curiosities/CROWD-CHEERS.md and STAR-KO-OR-SCREEN-KO.md come from this.

The thresholds are PlCo.dat's (its crowd table, and ftCommonData), the sounds are smash2.sem's scripts and
the .ssm banks' samples, and the stage edges are each stage's floor lines. The decisions are the game's own
code (the Melee decomp's sfx/crowdsfx.c, crowdsfx_1.c and ftCo_800D3158) run in Unicorn from the ISO's DOL,
with the sound driver, bonuses and death states recorded instead of run.

Usage: python scripts/crowd_and_star_kos.py [path/to/melee.iso]
"""
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts')]
from unicorn import Uc, UC_ARCH_PPC, UC_HOOK_BLOCK, UC_MODE_32, UC_MODE_BIG_ENDIAN, UC_PROT_ALL  # noqa: E402
from unicorn.ppc_const import (UC_PPC_REG_0, UC_PPC_REG_FPR0, UC_PPC_REG_LR, UC_PPC_REG_MSR,  # noqa: E402
                               UC_PPC_REG_PC)
import fighter_move_data as f  # noqa: E402
import legal_stage_positions as stages  # noqa: E402
import move_sim as sim  # noqa: E402

# PlCo.dat's crowd table (gCrowdConfig).
CROWD = [('small', 'f'), ('medium', 'f'), ('big', 'f'), ('angle_min', 'f'), ('angle_max', 'f'), ('angle_mult', 'f'),
         ('combo_frames', 'f'), ('chant_percent', 'i'), ('chant_cooldown', 'i'), ('chant_least', 'i'),
         ('chant_most', 'i'), ('edge', 'f'), ('helpless_big', 'f'), ('helpless_medium', 'f'),
         ('helpless_small', 'f'), ('low_fighters', 'i'), ('low_y', 'f')]
# ftCommonData's top KO values: the speed that kills, the other KOs' wait, the star KO's phases, the
# screen KO's odds and its phases.
KO = [('speed', 0x4F0, 'f'), ('side_wait', 0x500, 'i'), ('star_start', 0x504, 'i'), ('star_drift', 0x508, 'i'),
      ('star_wait', 0x50C, 'i'), ('screen_percent', 0x520, 'i'), ('screen_start', 0x524, 'i'),
      ('screen_fly', 0x528, 'i'), ('screen_hit', 0x52C, 'i'), ('screen_fall', 0x530, 'i'), ('screen_wait', 0x534, 'i')]
SOUNDS = {0x13D: 'big gasp', 0x13E: 'medium gasp', 0x13F: 'small gasp', 0x140: 'big cheer', 0x141: 'medium cheer',
          0x142: 'small cheer', 0x144: 'big cheer', 0x145: 'medium cheer', 0x146: 'small cheer'}
# Each legal stage's file and the collision joints that are there as a match starts, as wallride.py has them.
STAGES = {'Final Destination': ('GrNLa.dat', (0,)), 'Battlefield': ('GrNBa.dat', (0,)),
          'Dream Land': ('GrOp.dat', (0, 1, 2, 3)), "Yoshi's Story": ('GrSt.dat', (1,)),
          'Pokemon Stadium': ('GrPs.dat', (4, 6)), 'Fountain of Dreams': ('GrIz.dat', (3,))}

FIGHTERS, CONFIG, COMMON, LISTS = 0x81300000, 0x81280000, 0x81281000, 0x81282000
CROWD_STATE, BOUNDS = 0x804A2F08, 0x80458878  # crowdsfx, and mpLib_80458868[1].
CONFIG_PTR, STATE_PTR, COMMON_PTR, LISTS_PTR = 0x804D6500, 0x804D7050, 0x804D6554, 0x804D782C
INIT, FRAME, HIT, LAND, HELPLESS, WEIGH = 0x80321950, 0x803219AC, 0x8032233C, 0x803224DC, 0x80322598, 0x803222EC
PLAYING, SILENCE, PLAY, PLAY_CHANT, NAME = 0x80023710, 0x800236B8, 0x8002411C, 0x800240B4, 0x8008746C
SLOT_KIND, CHANTED, GASPED = 0x8003248C, 0x8003FDA0, 0x8003FDC8
DEATH_CHECK, RANDI, FREE_CAMERA, SWARM = 0x800D3158, 0x80380580, 0x8003010C, 0x8003491C
BLAST = {0x80224B38: 200., 0x80224B50: -200., 0x80224B68: 200., 0x80224B80: -100.}
DEATHS = {0x800D3950: 'right', 0x800D3680: 'left', 0x800D3BC8: 'down', 0x800D3E40: 'up', 0x800D40B8: 'star',
          0x800D41C4: 'star', 0x800D4780: 'screen', 0x800D47B8: 'screen'}
HUMAN, CPU, NAME_SOUND = 0, 1, 180000  # Mario's name.


def read_plco(iso):
    body, roots = f.archive(f.read_file(iso, 'PlCo.dat'))
    root = roots['ftLoadCommonData']
    common, crowd = f.u32(body, root), f.u32(body, root + 0x54)
    return body[crowd:crowd + 0x44], body[common:common + 0x900]


def crowd_config(iso):
    raw = read_plco(iso)[0]
    return {name: struct.unpack_from('>' + kind, raw, 4 * i)[0] for i, (name, kind) in enumerate(CROWD)}


def ko_config(iso):
    raw = read_plco(iso)[1]
    return {name: struct.unpack_from('>' + kind, raw, at)[0] for name, at, kind in KO}


def sound(iso, number):
    """(sample, volume out of 255) of a sound's script in smash2.sem."""
    data = f.read_file(iso, 'smash2.sem')
    group, index = divmod(number, 10000)
    script = 4 * (59 + f.u32(data, 12 + 4 * group) + index)
    words = [f.u32(data, at) for at in range(f.u32(data, script), f.u32(data, script + 4), 4)]
    return tuple(next(word & 0xFFFFFF for word in words if word >> 24 == op) for op in (1, 6))


def sample_seconds(iso, bank):
    """{sample: its length} for an .ssm bank: 14 samples to every 16 nibbles."""
    data = f.read_file(iso, bank)
    _, _, count, first = struct.unpack_from('>4I', data)
    at, result = 16, {}
    for i in range(count):
        channels, rate, _, _, end, start = struct.unpack_from('>6I', data, at)
        at += 8 + 0x40 * channels
        result[first + i] = (end - start) / 16 * 14 / rate
    return result


def floor_bounds(iso, name):
    """(left, right, lowest) of the stage's floors, platforms included: mpLib_80458868[1] as a match starts."""
    filename, joints = STAGES[name]
    data = stages.read_file(iso, filename)
    _, size, relocs, publics, externs = struct.unpack_from('>5I', data)
    roots_at = 32 + size + 4 * relocs
    names = roots_at + 8 * (publics + externs)
    coll = next(32 + at for at, string in struct.iter_unpack('>II', data[roots_at:roots_at + 8 * publics])
                if data[names + string:].startswith(b'coll_data\0'))
    joint_at = f.u32(data, coll + 0x24)
    there = set()
    for joint in joints:
        ranges = struct.unpack_from('>10h', data, 32 + joint_at + 0x28 * joint)
        for start, count in (ranges[0:2], ranges[8:10]):  # Its floors, and its lines that can be any kind.
            there.update(range(start, start + count))
    lines = [line for line in stages.floors(data) if line[0] in there]
    return min(line[1] for line in lines), max(line[3] for line in lines), min(min(line[2], line[4]) for line in lines)


class Game:
    """The game's crowd and top KO decisions. played is every sound it asks for, as (frame, sound)."""

    def __init__(self, iso, bounds=(-68.4, 68.4, 0.), lengths=None):
        self.uc = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        self.uc.mem_map(0x80000000, 0x1800000, UC_PROT_ALL)
        for address, data in sim.sections(iso):
            self.uc.mem_write(address, data)
        crowd, common = read_plco(iso)
        self.uc.mem_write(CONFIG, crowd)
        self.uc.mem_write(COMMON, common)
        for pointer, to in ((CONFIG_PTR, CONFIG), (STATE_PTR, CROWD_STATE), (COMMON_PTR, COMMON), (LISTS_PTR, LISTS)):
            self.uc.mem_write(pointer, struct.pack('>I', to))
        self.uc.mem_write(BOUNDS, struct.pack('>4f', 200., bounds[2], bounds[0], bounds[1]))
        self.frame, self.played, self.voices, self.kinds, self.bonuses = 0, [], {}, [], []
        self.lengths = lengths or {}
        self.roll, self.rolls, self.free_camera, self.swarm, self.death = 0, 0, 0, 0, None
        self.stubs = {PLAYING, SILENCE, PLAY, PLAY_CHANT, NAME, SLOT_KIND, CHANTED, GASPED, RANDI, FREE_CAMERA, SWARM,
                      *BLAST, *DEATHS}
        for address in (*self.stubs, sim.STOP):
            self.uc.hook_add(UC_HOOK_BLOCK, self.stub, begin=address, end=address)
        self.call(INIT, CROWD_STATE)

    def stub(self, uc, address, size, _):
        if address == sim.STOP:
            uc.emu_stop()
            return
        r3, result = uc.reg_read(UC_PPC_REG_0 + 3), 0
        if address in (PLAY, PLAY_CHANT):
            self.played.append((self.frame, r3))
            result = len(self.played)
            self.voices[result] = self.frame + self.lengths.get(r3, 60)
        elif address == PLAYING:
            result = int(self.voices.get(r3, -1) > self.frame)
        elif address == SILENCE:
            self.voices.pop(r3, None)
        elif address == NAME:
            result = NAME_SOUND
        elif address == SLOT_KIND:
            result = self.kinds[r3]
        elif address in (CHANTED, GASPED):
            self.bonuses.append((address, r3))
        elif address == RANDI:
            assert r3 == 100
            self.rolls += 1
            result = self.roll
        elif address == FREE_CAMERA:
            result = self.free_camera
        elif address == SWARM:
            result = self.swarm
        elif address in BLAST:
            self.f1(BLAST[address])
        else:
            self.death = DEATHS[address]
        uc.reg_write(UC_PPC_REG_0 + 3, result)
        uc.reg_write(UC_PPC_REG_PC, uc.reg_read(UC_PPC_REG_LR))

    def f1(self, value, register=1):
        self.uc.reg_write(UC_PPC_REG_FPR0 + register, struct.unpack('>Q', struct.pack('>d', value))[0])

    def call(self, address, *args, floats=()):
        self.uc.reg_write(UC_PPC_REG_MSR, 0x2000)
        for register, value in ((1, sim.STACK), (2, sim.R2), (13, sim.R13)):
            self.uc.reg_write(UC_PPC_REG_0 + register, value)
        for i, value in enumerate(args):
            self.uc.reg_write(UC_PPC_REG_0 + 3 + i, value)
        for i, value in enumerate(floats):
            self.f1(value, 1 + i)
        self.uc.reg_write(UC_PPC_REG_LR, sim.STOP)
        self.uc.emu_start(address, sim.STOP, count=200000)
        assert self.uc.reg_read(UC_PPC_REG_PC) == sim.STOP, 'it returned'
        return self.uc.reg_read(UC_PPC_REG_0 + 3)

    # Fighters: a fighter's number here is its player; its spawn number is one more.
    def put(self, fighter, offset, value, kind='f'):
        self.uc.mem_write(FIGHTERS + 0x10000 * fighter + 0x4000 + offset, struct.pack('>' + kind, value))

    def add(self, percent=0., kind=HUMAN, x=0., y=0.):
        fighter = len(self.kinds)
        self.kinds.append(kind)
        gobj = FIGHTERS + 0x10000 * fighter
        self.uc.mem_write(gobj + 0x2C, struct.pack('>I', gobj + 0x4000))
        link = LISTS + 4 * 8 if not fighter else gobj - 0x10000 + 8
        self.uc.mem_write(link, struct.pack('>I', gobj))
        for offset, value, fmt in ((8, fighter + 1, 'I'), (0xC, fighter, 'B'), (0x10, 14, 'I'), (0xB0, x, 'f'),
                                   (0xB4, y, 'f'), (0x1830, percent, 'f')):
            self.put(fighter, offset, value, fmt)
        return fighter

    def hit(self, attacker, victim, knockback, angle=0.7):
        """The part of ftCo_8008DCE0 that tells the crowd: knockback at a launch angle in radians."""
        self.call(WEIGH, floats=(knockback, angle))
        weighed = struct.unpack('>d', struct.pack('>Q', self.uc.reg_read(UC_PPC_REG_FPR0 + 1)))[0]
        self.put(victim, 0x18A4, weighed)
        return self.heard(HIT, attacker + 1, victim + 1)

    def heard(self, address, *args, floats=()):
        """The sounds a call plays."""
        before = len(self.played)
        self.call(address, *args, floats=floats)
        return [number for _, number in self.played[before:]]

    def wait(self, frames):
        for _ in range(frames):
            self.frame += 1
            self.call(FRAME, 0)

    def top_ko(self, roll, speed=5., free_camera=0, swarm=0, state=88, grounded=0):
        """How a fighter over the top blast zone dies, or None, on HSD_Randi(100)'s roll."""
        self.roll, self.free_camera, self.swarm, self.death = roll, free_camera, swarm, None
        fighter = self.add(y=BLAST[0x80224B68] + 1)
        for offset, value, fmt in ((0x10, state, 'I'), (0x90, speed, 'f'), (0xE0, 1 - grounded, 'I')):
            self.put(fighter, offset, value, fmt)
        self.call(DEATH_CHECK, FIGHTERS + 0x10000 * fighter)
        self.kinds.pop()
        return self.death


def main():
    iso = open(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'melee.iso', 'rb')
    print('Crowd', crowd_config(iso))
    print('KOs', ko_config(iso))
    seconds = sample_seconds(iso, 'main.ssm')
    for number, name in SOUNDS.items():
        sample, volume = sound(iso, number)
        print(f'{number:#x} {name}: sample {sample}, {seconds[sample]:.2f} s, volume {volume}')
    config = crowd_config(iso)
    for name in STAGES:
        left, right, lowest = floor_bounds(iso, name)
        print(f'{name}: floors X {left:.2f} to {right:.2f}, lowest {lowest:.2f}; the edge starts at '
              f'{right - config["edge"]:.2f}')
    game = Game(iso)
    kos = [game.top_ko(roll) for roll in range(100)]
    print('Top KOs over all 100 rolls:', {ko: kos.count(ko) for ko in set(kos)})


if __name__ == '__main__':
    main()
