"""Closed-loop Edgeguard recoveries: the production AI flying a fighter in the game's own code.

Each frame goes in the game's order. The game advances the state's animation, the production
Recovery_Think (tests/edgeguard_probe.c) reads a copy of the fighter and picks its buttons and
stick, and the game decodes them (Fighter_procInput), lets the state act on them, runs its
physics (Fighter_procUpdate) and its collision callback. So every fall, jump, air dodge and
special is the game's, with the ISO's attributes (scripts/move_sim.py), and the game decides
whether a press counts and whether it can take a ledge.

What isn't the game's is the stage: `Fighter.touch` answers its collision calls (mpColl_*) from
the ISO's collision lines and each animation's ECB (scripts/fighter_ecb_pose.py). There's no
player. Samus's bombs never go off, grapples hang still until they're reeled in
(Fighter.reel), Ness's thunder flies by its own code but only the stage stops it (Fighter.steer), and Nana, when she's there, only stays with Popo, joins his Squall Hammer and
flies up out of a Belay (Fighter.carry). A pass here means the plan works against those rules, not that it was seen
working in Dolphin.

Run it to print the recovery tables in the notes:
    python tests/recovery_sim.py [samples]          how often each row does what it says
    python tests/recovery_sim.py --cpus [samples]   how often each CPU makes it back
"""
from concurrent.futures import ProcessPoolExecutor
import math
import os
from pathlib import Path
import random
import struct
import subprocess
import sys
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / 'scripts')]
import fighter_ecb_pose
import move_sim as sim
import recovery_spots
import recovery_windows as windows
import test_settings as fixtures
from test_lowlaser import load_probe
from unicorn.ppc_const import UC_PPC_REG_0, UC_PPC_REG_FPR0

# The CPUs, by the name their menus give them.
CPUS = {'Fox': 'Fx', 'Falco': 'Fc', 'Sheik': 'Sk', 'Falcon': 'Ca', 'Marth': 'Ms', 'Yoshi': 'Ys', 'Peach': 'Pe',
        'Luigi': 'Lg', 'Dr. Mario': 'Dr', 'Ice Climbers': 'Pp', 'Jigglypuff': 'Pr', 'Samus': 'Ss', 'Pikachu': 'Pk',
        'Pichu': 'Pc', 'Ganondorf': 'Gn', 'Roy': 'Fe', 'Mario': 'Mr', 'Mr. Game & Watch': 'Gw',
        'Zelda': 'Zd', 'Mewtwo': 'Mt', 'Donkey Kong': 'Dk',
        'Link': 'Lk', 'Young Link': 'Cl', 'Bowser': 'Kp', 'Kirby': 'Kb', 'Ness': 'Ns'}
# Action states.
JUMP_F, JUMP_B, FALL, FALL_AERIAL, DAMAGE_FLY = 27, 28, 29, 32, 88
TUMBLE = 38
Z = 0x10
FIRST_SPECIAL = 341  # Every state from here is the character's own.
PERCENT = 0x1830
FOX_SIDEB_START, FOX_SIDEB_DASH = 350, 351
FOX_FF_CHARGE, FOX_FF_TRAVEL = 354, 356
LG_UPB, LG_CYCLONE = 356, 358
PK_BASH_START, PK_ZIP, PK_END = 348, 357, 358
CF_DIVE = 354  # Captain Falcon's and Ganondorf's up-B in the air.
PP_THROW, PP_PULLED = 353, 354
SS_GRAPPLE, SS_GRAPPLE_HIT = 357, 358
LK_GRAPPLE, LK_GRAPPLE_HIT = 360, 361
NS_START, NS_STEER, NS_END, NS_LAUNCH, NS_BOUNCE = range(362, 367)
TETHERS = {'Ss': (SS_GRAPPLE, SS_GRAPPLE_HIT), 'Lk': (LK_GRAPPLE, LK_GRAPPLE_HIT), 'Cl': (LK_GRAPPLE, LK_GRAPPLE_HIT)}

# The right side of each legal stage, from the ISO: (ledge), bottom blast zone,
# then the walls and undersides down from the ledge. 4 right wall, 2 ceiling.
STAGES = {
    'Final Destination': ((85.566, 0.), -140., ((85.566, 0., 85.566, -10.5, 4), (85.566, -10.5, 65.799, -20.454, 4),
                                                (65.799, -20.454, 65.837, -31.344, 4), (65.837, -31.344, 61.419, -47.366, 4),
                                                (61.419, -47.366, 53.774, -54.258, 4), (53.774, -54.258, 47.456, -55.388, 2),
                                                (47.456, -55.388, -47.456, -55.388, 2))),
    'Battlefield': ((68.4, 0.), -108.8, ((68.4, 0., 64.98, -6., 4), (64.98, -6., 35.6, -18., 2),
                                         (35.6, -18., 38., -21.2, 4), (38., -21.2, 32.8, -24.8, 4),
                                         (32.8, -24.8, 30.4, -28.8, 4), (30.4, -28.8, 29.2, -34.8, 4),
                                         (29.2, -34.8, 10.4, -40., 2))),
    'Dream Land': ((77.271, .009), -123., ((77.271, .009, 76.339, -11.042, 4), (76.339, -11.042, 65.763, -35.756, 4),
                                           (65.763, -35.756, -65.763, -35.756, 2))),
    "Yoshi's Story": ((56., -3.5), -91., ((56., -3.5, 56., -6.65, 4), (56., -6.65, 54.95, -7.7, 4), (54.95, -7.7, 53.725, -10.5, 4),
                                          (53.725, -10.5, 52.675, -12.25, 4), (52.675, -12.25, 52.675, -26.95, 4),
                                          (52.675, -26.95, 53.725, -28., 4), (53.725, -28., 53.725, -29.75, 4),
                                          (53.725, -29.75, 52.675, -30.8, 4), (52.675, -30.8, 52.675, -46.2, 4),
                                          (52.675, -46.2, 53.725, -47.25, 4))),
    'Pokemon Stadium': ((87.75, 0.), -111., ((87.75, 0., 87.75, -4., 4), (87.75, -4., 73.75, -15., 4), (73.75, -15., 73.75, -17.5, 4),
                                             (73.75, -17.5, 60., -17.5, 2), (60., -17.5, 60., -38., 4), (60., -38., 15., -60., 2))),
    'Fountain of Dreams': ((63.348, .624), -146., ((63.348, .624, 63.259, -4.396, 4), (63.259, -4.396, 59.483, -14.664, 4),
                                                   (59.483, -14.664, 56.872, -19.553, 4), (56.872, -19.553, 54.927, -26.118, 4),
                                                   (54.927, -26.118, 51.907, -32.206, 4), (51.907, -32.206, 47.604, -37.482, 4))),
}
HEIGHTS = {'Very High': (51, 61), 'High': (23, 33), 'Level': (-5, 5), 'Low': (-33, -23), 'Very Low': (-61, -51)}
DISTANCES = {'Close': (20, 30), 'Near': (40, 50), 'Medium': (60, 70), 'Far': (80, 90)}
HEIGHT_ROWS = {'Very High': 1, 'High': 2, 'Level': 3, 'Low': 4, 'Very Low': 5, 'Sweetspot': 7}
DISTANCE_ROWS = {'Close': 1, 'Near': 2, 'Medium': 3, 'Far': 4, 'Fox Shine': 5}
SPOTS = [(height, distance) for height in HEIGHTS for distance in DISTANCES]

# The game's fighter, from the decompilation.
POS, VEL, KB, PREV_POS, POS_DELTA, FACING, AIR = 0xB0, 0x80, 0x8C, 0xBC, 0xC8, 0x2C, 0xE0
COLL, CALLBACKS, CPU, VAR1, HITSTUN = 0x6F0, 0x219C, 0x1A88, 0x222C, 0x2340
COLL_LAST, COLL_ENV, COLL_LOCK = COLL + 0x1C, COLL + 0x134, COLL + 0x19C
FLOOR_NORMAL, LEFT_WALL_NORMAL, RIGHT_WALL_NORMAL, CEILING_NORMAL = (COLL + o for o in (0x154, 0x168, 0x17C, 0x190))
INPUT, UPDATE = 0x8006AD10, 0x8006B82C
CLIFF_CATCH, LEDGE_DIR = 0x80081370, COLL + 0x36
# mpColl's airborne checks: 1 keeps the fighter in the air, 4 looks for a ledge. BOXED bring their own ECB.
AIR_CHECKS = {0x800471F8: 0, 0x8004730C: 0, 0x800473CC: 4, 0x800474E0: 4, 0x800475F4: 4, 0x800476B4: 1, 0x800477E0: 1,
              0x800478F4: 1, 0x80047A08: 1, 0x80047AC8: 0, 0x80047BF4: 0, 0x80047D20: 0, 0x80047E14: 4, 0x80047F40: 4,
              0x8004806C: 4, 0x80048160: 0, 0x80048274: 1, 0x80048388: 1, 0x80048464: 4, 0x80048578: 4, 0x80048654: 0,
              0x80048768: 0}
BOXED = (0x8004730C, 0x800475F4, 0x80047A08)
GAME = [(0x800436D8, 0x800436E4), (0x8006ABEC, 0x8006C0F0), (0x8007E2D0, 0x8007E358), (0x80081298, 0x80081370),
        (0x80081D0C, 0x80084A18), (0x8008CD68, 0x8008D5FC), (0x8008F744, 0x800909D0), (0x8009665C, 0x80096D9C), (0x80099A58, 0x80099D9C), (0x800A17E4, 0x800A1AB4),
        (0x8009B390, 0x8009B500), (0x8009EF68, 0x8009F184), (0x800C3B10, 0x800C44CC), (0x800CAE80, 0x800CAF78), (0x800CB6EC, 0x800CCF58),
        (0x800CEE70, 0x800CF594), (0x800D730C, 0x800D7830),
        (0x800865D8, 0x800865F0), (0x802AB3F0, 0x802AB468), (0x802AB568, 0x802AB58C), (0x802ABCDC, 0x802AC000)]
# What always answers the same, as code: nearly every stub, every frame, and Python's slow to answer.
def returns(value):  # li r3, value; blr
    return 0x38600000 | value & 0xFFFF, 0x4E800020


PATCHES = {address: returns(0) for address in (
    0x80076528, 0x8007AF28, 0x8007EBAC, 0x8007F86C, 0x8008031C, 0x8008169C, 0x80081A00, 0x80082E3C, 0x80088148,
    0x80095328, 0x800964FC, 0x800C0A98, 0x800C5240, 0x800C5CD4, 0x800C5DDC, 0x800D3158, 0x800D67C4, 0x800D688C,
    0x800D6928, 0x800D7100, 0x8016B0FC, 0x8016B41C, 0x801A45E8, 0x80224B98, 0x80224BC4, 0x80370928,
    0x80322258, 0x8032248C, 0x803224DC, 0x80322598)}  # The last four are the crowd's.
PATCHES |= {
    0x800A2040: returns(1),   # Is it a CPU?
    0x8007E994: returns(-1),  # Which parasol it's holding.
    0x8007B924: (0x38000000, 0x90040000, 0x90040004, 0x90040008, *returns(0)),  # The wind: none, at r4.
    0x80342D54: (0x48000000 | 0x81300000 - 0x80342D54,),  # PSVECAdd, whose paired singles Unicorn doesn't have:
    # lfs f0, at(r3); lfs f1, at(r4); fadds f0, f0, f1; stfs f0, at(r5)
    0x81300000: (*(code for at in (0, 4, 8) for code in (0xC0030000 | at, 0xC0240000 | at, 0xEC00082A, 0xD0050000 | at)),
                 0x4E800020),
    0x80342E58: (0x48000000 | 0x81300100 - 0x80342E58,),  # PSVECCrossProduct, the same: r5 = r3 x r4, in f0 to f8.
    0x81300100: (0xC0030000, 0xC0230004, 0xC0430008, 0xC0640000, 0xC0840004, 0xC0A40008, 0xECC10172, 0xECC2313C,
                 0xECE200F2, 0xECE0397C, 0xED000132, 0xED0140FC, 0xD0C50000, 0xD0E50004, 0xD1050008, 0x4E800020),
}
PATCHES |= {  # Nana's part in Popo's specials.
    0x8012300C: returns(1), 0x8012309C: returns(1),  # Belay: she's free to be thrown, and still flying.
    0x80123954: (0x7C630034, 0x5463D97E, 0x4E800020),  # Squall Hammer: true with no Nana to join in...
    0x80123B10: returns(0),  # ...and she stays in it. cntlzw r3, r3; srwi r3, r3, 5; blr
}
KEEP_FASTFALL, SKIP_HITSTUN = 1, 1 << 28
SUBCHARACTER, NANA_GOBJ, NANA = 0x8003418C, 0x81200000, 0x81201000
# Samus's and the Links'.
GRAPPLE_ITEMS, GRAPPLE_THROWS = (0x802B7C18, 0x802A2BA4), (0x802BAAE4, 0x802A78B8)
WALL_JUMP = 261  # The hop's state.
GRAPPLE_LATCH, WALL_HOP, ITEM = 0x800C3CC0, 0x8009B390, sim.PARTS + 0x7000
REEL_SPEED = 3.6  # The grapples' own, all the same.
# Ness's PK Thunder (it_802AB58C and on): the item, its data, and its special attributes. The thunder leaves his
# left hand (FtPart_L2ndNa), and dies on the stage.
THUNDER_ITEM, THUNDER, THUNDER_ATTRIBUTES = (sim.PARTS + o for o in (0x8000, 0x8100, 0x9100))
KNOCKBACK, KNOCKBACK_SIZE = 0x80079AB0, 0x1C0
THUNDER_CREATE, THUNDER_PHYSICS, THUNDER_GONE = 0x802AB58C, 0x802ABCDC, 0x80117DD4
THUNDER_ARTICLE, THUNDER_HAND, THUNDER_WIDE, THUNDER_TALL, NS_THUNDER = 3, 24, 1.89, 2.7, 0x2244


built = False


def build():
    """Compile the probe once a run. Recompiling it for every test class failed
    once at random, in a run where nothing else had changed."""
    global built
    if built:
        return
    subprocess.run([
        'C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w',
        '-ffreestanding', '-fno-builtin', '-msdata=none', '-mcpu=750', '-nostdlib',
        '-Wl,-Ttext=0x101000,-e,TestEdgeguardInit,--unresolved-symbols=ignore-all',
        'tests/edgeguard_probe.c', '-o', 'build/edgeguard-probe.elf'
    ], cwd=ROOT, check=True)
    built = True


def machine():
    m = fixtures.Machine()
    m.CALL_LIMIT = 1500000  # Pikachu flies every Quick Attack: usually under 450000, and 900000 at most.
    load_probe(m, 'edgeguard-probe.elf', 'TestEdgeguardInit')
    return m


def set_stage(m, stage):
    """The stage's lines, ledges and blast zone, where the production code reads them."""
    ledge, blast, lines = STAGES[stage]
    write = lambda name, fmt, *values: m.cpu.mem_write(m.symbols[name], struct.pack(fmt, *values))  # noqa: E731
    write('sim_ledge', '>4f', -ledge[0], ledge[1], ledge[0], ledge[1])
    write('sim_blast_bottom', '>f', blast)
    both = [(ax * sign, ay, bx * sign, by, kind if sign > 0 or kind == 2 else 8)
            for sign in (1, -1) for ax, ay, bx, by, kind in lines]
    write('sim_segs', f'>{5 * len(both)}f', *(v for line in both for v in line))
    m.call('TestSimConfigure', len(both))


class Attempt(NamedTuple):
    """How one attempt went. The heights and distances are from the ledge, out from the stage and up."""
    result: str     # 'ledge', 'stage', 'dead' or 'timeout'.
    plan: int       # recovery.c's plan for it, for the CPUs that make one.
    entered: tuple  # Each state it went into, as (state, out, h, how high it got in it).
    out: float      # Where it ended, and how long it had been in that state.
    h: float
    frames: int
    hung: int       # How long it hung from a grapple before it reeled in, or None.

    def did(self, *states):
        """Each time it went into any of these states."""
        return [entry for entry in self.entered if entry[0] in states]

    def height_of(self, *states):
        """How high it was the first time, or None."""
        return next((h for _, _, h, _ in self.did(*states)), None)

    @property
    def back(self):
        return self.result in ('ledge', 'stage')

    @property
    def state(self):
        return self.entered[-1][0]

    def zips(self):
        """Pikachu's: [(out, h, angle)], where 0 is toward the stage and 90 up."""
        ends = [*self.entered[1:], (0, self.out, self.h, 0)]  # The second enters its state twice, on the spot.
        return [(out, h, math.degrees(math.atan2(end[2] - h, out - end[1])))
                for (state, out, h, _), end in zip(self.entered, ends) if state == PK_ZIP and end[1:3] != (out, h)]

    def way(self):
        """Which of recovery.c's pika_way it turned out to be: 0 Over the Ledge, 1 Under, 2 One Zip,
        3 Two Zips, Then Fall, 4 To Stage, -1 no up special."""
        zips = self.zips()
        if self.result != 'ledge' or not zips:
            return 4 if self.result == 'stage' and zips else -1
        if len(zips) == 1:
            return 2
        if self.state == PK_ZIP or self.state == PK_END and self.frames < 9:
            return 0 if zips[1][1] > 6. else 1
        return 3


class Fighter(sim.Sim):
    """One CPU on one stage's right ledge, or its left with `side` -1."""
    allowed = sim.ALLOWED + GAME
    patches = PATCHES
    nana = False  # Whether Popo has her.

    def __init__(self, m, name, stage=None, side=1):
        with open(ROOT / 'melee.iso', 'rb') as iso:
            super().__init__(iso, CPUS[name])
            self.pose = fighter_ecb_pose.Pose(iso, 'Pl' + CPUS[name])
        self.m, self.name, self.ecbs, self.common = m, name, {}, {}
        self.at = {name: m.symbols[name] for name in ('sim_out', 'fighters', 'attributes')}
        self.at['fighter'] = struct.unpack('>I', m.cpu.mem_read(m.symbols['sim_fighter'], 4))[0]
        self.gravity, self.terminal = struct.unpack_from('>2f', self.attributes, 0x5C)
        self.tether, self.latched = TETHERS.get(self.prefix, (None, None))
        if self.tether:
            self.pose.follow(recovery_spots.GRAPPLE_HANDS[self.prefix][0])
        if name == 'Ness':
            self.pose.follow(THUNDER_HAND)
        if stage:
            self.place(stage, side)

    def place(self, stage, side=1):
        """Move to a stage. The probe holds one fighter at a time, so this is what makes it this one."""
        self.stage, self.side = stage, side
        self.ledge, self.blast, self.lines = STAGES[stage]
        set_stage(self.m, stage)
        self.reset()
        self.m.cpu.mem_write(self.at['attributes'], self.special)
        self.show()
        return self

    # The attempt.
    def reset(self):
        """The fighter as the game has it before anything's happened."""
        uc = self.uc
        for base in (sim.FIGHTER, sim.GOBJ, sim.JOBJ, sim.PARTS):
            uc.mem_write(base, bytes(0x4000))
        uc.mem_write(sim.GOBJ + 0x28, struct.pack('>II', sim.JOBJ, sim.FIGHTER))
        uc.mem_write(sim.FIGHTER + 0x110, self.attributes)
        uc.mem_write(sim.SPECIAL, self.special + bytes(0x200))
        uc.mem_write(sim.COMMON_POINTER, struct.pack('>I', sim.COMMON))
        uc.mem_write(sim.PARTS, struct.pack('>I', sim.JOBJ) * 0x400)
        # ftData: every pointer in it goes to this block of nothing, but the ledge box (0x44).
        data, nothing = sim.PARTS + 0x4000, sim.PARTS + 0x5000
        uc.mem_write(data, struct.pack('>I', nothing) * 0x40)
        uc.mem_write(nothing, bytes(0x1000))
        uc.mem_write(nothing + 0x800, struct.pack('>7f', 0, 0, 0, 0, *self.pose.snap))
        self.put(0x44, nothing + 0x800, '>I', data)
        uc.mem_write(ITEM, struct.pack('>I', ITEM) * 0x80)  # The grapple, which `reel` flies.
        for offset, value, fmt in ((0x0, sim.GOBJ, '>I'), (0x4, self.kind, '>I'), (0x10C, data, '>I'), (0x30, 1, '>f'),
                                   (0x34, 1, '>f'), (0x38, 1, '>f'), (0x3C, 1, '>f'), (AIR, 1, '>I'),
                                   (0x2D4, sim.SPECIAL, '>I'), (0x5E8, sim.PARTS, '>I'), (COLL + 0x104, 1, '>I'),
                                   (0x1968, 1, '>B')):
            self.put(offset, value, fmt)
        uc.mem_write(sim.FIGHTER + COLL + 0x54, struct.pack('>3f', *self.pose.snap))
        self.put(0x2D0, sim.SPECIAL, '>I')
        if self.name in ('Jigglypuff', 'Kirby'):
            self.flag(0x2222, 0x40, True)  # Their jumps in the air are their own.
        if self.name == 'Peach':
            self.put(VAR1, 1, '>I')  # Her float, back since she last stood.
        self.box = self.lock = self.life = None
        self.result, self.hitlag, self.count, self.now = None, 0, 0, 0
        uc.mem_write(sim.FIGHTER + FLOOR_NORMAL, struct.pack('>3f', 0, 1, 0))
        uc.mem_write(sim.FIGHTER + CEILING_NORMAL, struct.pack('>3f', 0, -1, 0))
        self.names, self.entered, self.head, self.reeling, self.hung = [], [], None, None, None
        self.state = self.length = self.frame = 0
        self.flags, self.track, self.speed = [], None, 1

    def lend_knockback(self):
        """Give the probe the game's own knockback, the PlCo.dat numbers it and a waveland go by, and the constants it
        loads."""
        lend = lambda at, size, to=None: self.m.cpu.mem_write(to or at, bytes(self.uc.mem_read(at, size)))  # noqa: E731
        lend(KNOCKBACK, KNOCKBACK_SIZE)
        for word, in struct.iter_unpack('>I', self.uc.mem_read(KNOCKBACK, KNOCKBACK_SIZE)):
            if word >> 26 in (48, 50) and word >> 16 & 31 == 2:  # lfs or lfd from r2
                lend(sim.R2 + (word & 0x7FFF) - (word & 0x8000), 8)
        common, = struct.unpack('>I', self.m.cpu.mem_read(sim.COMMON_POINTER, 4))
        for first, last in (0x6C, 0x6C), (0xF4, 0xF8), (0x108, 0x120), (0x158, 0x160), (0x338, 0x344):
            lend(sim.COMMON + first, last + 4 - first, common + first)
        for register, value in (2, sim.R2), (13, sim.R13):  # The probe itself uses neither.
            self.m.cpu.reg_write(UC_PPC_REG_0 + register, value)

    def begin(self, out, h, vx=0., vy=0., kbx=0., kby=0., hitstun=0, state=DAMAGE_FLY, jumps=1, facing=1):
        """Start `out` from the ledge and `h` over it, in a state. X speeds and facing are toward the stage."""
        self.reset()
        self.hitlag = 7
        self.x, self.y = self.side * (self.ledge[0] + out), self.ledge[1] + h
        toward = -self.side
        for offset, value in ((POS, self.x), (POS + 4, self.y), (PREV_POS, self.x), (PREV_POS + 4, self.y),
                              (COLL + 4, self.x), (COLL + 8, self.y), (FACING, facing * toward)):
            self.put(offset, value)
        self.enter(state, 0, 0, 1)
        self.set_ecb()
        self.uc.mem_write(sim.FIGHTER + VEL, struct.pack('>2f', vx * toward, vy))
        self.uc.mem_write(sim.FIGHTER + KB, struct.pack('>2f', kbx * toward, kby))
        self.put(HITSTUN, hitstun)
        self.flag(0x221C, 0x02, hitstun > 0)
        self.put(0x1968, jumps, '>B')
        return self

    def launch(self, height, distance, rand=.5, inland=15):
        """A hitstun launch, through the production ChooseLaunch."""
        m = self.m
        self.show()
        if distance == 'Fox Shine':
            self.lend_knockback()
        m.call('TestRows', HEIGHT_ROWS[height], DISTANCE_ROWS[distance])
        m.call('TestRand', round(rand * 1000), 0)
        if height == 'Sweetspot':  # It flies the recoveries, which reroll until they get a checked one.
            m.call('TestSeed', 1 + round(rand * 1000003))
        limit = m.CALL_LIMIT
        m.CALL_LIMIT = 8000000  # Once a reset, but still no more than about a frame: 5 million at most so far.
        m.call('TestLaunch', 1, inland)
        m.CALL_LIMIT = limit
        signed = lambda v: (v if v < 0x80000000 else v - 0x100000000) / 1000  # noqa: E731
        mag, angle, start, state, frames = (signed(m.call('TestLaunchInfo', k)) for k in (0, 1, 2, 4, 5))
        along, speed, fallen, falling = 0, mag * .03, 0, 0
        if frames:  # Fox Shine starts it partway along.
            along, speed, fallen, falling = (signed(m.call('TestLaunchInfo', k)) for k in (6, 7, 8, 9))
        cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        return self.begin(-start + along * cos, along * sin - fallen - self.ledge[1], vy=-falling, kbx=-speed * cos,
                          kby=speed * sin, hitstun=int(.4 * mag) - int(frames), state=int(state))

    # Where it is and what it did.
    def flag(self, offset, bit, on):
        value = self.get(offset, '>B')
        self.put(offset, value | bit if on else value & ~bit, '>B')

    @property
    def out(self):
        return self.side * self.x - self.ledge[0]

    @property
    def h(self):
        return self.y - self.ledge[1]

    @property
    def hitstun(self):
        return self.get(HITSTUN) if self.get(0x221C, '>B') & 2 else 0

    @property
    def velocity(self):
        """Its own speed: toward the stage, and up."""
        return -self.side * self.get(VEL), self.get(VEL + 4)

    # What the game calls.
    def action(self, state):
        if state >= windows.FIRST_SPECIAL:
            return self.ft.states.get(state, -1)
        if state not in self.common:
            action = self.ft.common(self.word, state)
            self.common[state] = action if action < len(self.ft.actions) else -1
        return self.common[state]

    def enter(self, state, change, start, speed):
        if not change & KEEP_FASTFALL:
            self.flag(0x221A, 0x08, False)
        if not change & SKIP_HITSTUN:
            self.flag(0x221C, 0x02, False)
        self.flag(0x2218, 0x80, False)  # Its script lets it act again.
        if state < windows.FIRST_SPECIAL:
            self.ft.states[state] = self.action(state)
        super().enter(state, change, start, speed)
        table = windows.COMMON_TABLE + 0x20 * state if state < windows.FIRST_SPECIAL else \
            self.table + 0x20 * (state - windows.FIRST_SPECIAL)
        for offset, at in ((0x4, 0x0C), (0x0, 0x10), (0x8, 0x14), (0xC, 0x18)):  # Animation, input, physics, collision.
            self.put(CALLBACKS + offset, self.word(table + at), '>I')
        self.count = 0
        h = self.get(POS + 4) - self.ledge[1]
        self.entered.append([state, self.side * self.get(POS) - self.ledge[0], h, h])

    def block(self, uc, address, size, extra):
        r3 = None
        if address in AIR_CHECKS:
            r3 = self.touch(AIR_CHECKS[address], uc.reg_read(UC_PPC_REG_0 + 4) if address in BOXED else None)
        elif address == CLIFF_CATCH:
            self.result, r3 = 'ledge', 0
        elif address == SUBCHARACTER:
            r3 = NANA_GOBJ if self.nana and uc.reg_read(UC_PPC_REG_0 + 4) == 1 else 0
        elif address in GRAPPLE_ITEMS:
            r3 = ITEM
        elif address == THUNDER_CREATE:
            r3 = self.thunder()
        elif address in GRAPPLE_THROWS:
            self.throw()
            r3 = 0
        if r3 is None:
            if address in sim.ENDS:  # Not the end here: these run.
                raise AssertionError('the special fall is stubbed')
            return super().block(uc, address, size, extra)
        uc.reg_write(UC_PPC_REG_0 + 3, r3)
        uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))

    # The stage, in ledge-relative `out` (outside the ledge) and `h` (over it).
    def inset(self, depth):
        """How far inland the side of the stage is `depth` under the ledge."""
        best = 1000.
        for ax, ay, bx, by, _ in self.lines:
            ya, yb = ay - self.ledge[1], by - self.ledge[1]
            if min(ya, yb) <= depth <= max(ya, yb):
                t = 0 if ya == yb else (depth - ya) / (yb - ya)
                best = min(best, self.ledge[0] - (ax + (bx - ax) * t))
        return best

    def wall(self, depth):
        """The same, but None if that's a ceiling, which is no use to a grapple."""
        inset = self.inset(depth)
        for ax, ay, bx, by, kind in self.lines:
            ya, yb = ay - self.ledge[1], by - self.ledge[1]
            if min(ya, yb) <= depth <= max(ya, yb) and ya != yb \
                    and abs(self.ledge[0] - (ax + (bx - ax) * (depth - ya) / (yb - ya)) - inset) < .01:
                return inset if kind == 4 else None
        return None

    def normal(self, depth):
        """Which way the side of the stage faces there: (out, up)."""
        for ax, ay, bx, by, kind in self.lines:
            if kind == 4 and by - self.ledge[1] <= depth <= ay - self.ledge[1]:
                size = math.hypot(ax - bx, ay - by)
                return (ay - by) / size, -(ax - bx) / size
        return 1., 0.

    def ceiling(self, out):
        """The underside's height over a point under the stage. A side that slopes in is a wall, not this."""
        best = 1000.
        for ax, ay, bx, by, kind in self.lines:
            if kind != 2:
                continue
            xa, xb = self.ledge[0] - ax, self.ledge[0] - bx
            if min(xa, xb) <= -out <= max(xa, xb):
                t = 0 if xa == xb else (-out - xa) / (xb - xa)
                best = min(best, ay + (by - ay) * t - self.ledge[1])
        return best

    def posed(self, box=None):
        """The ECB now: how far it reaches toward the stage, its bottom, the sides' height and its top."""
        toward = self.get(FACING) * -self.side > 0
        if box:
            top, bottom, left, side, right, _ = struct.unpack('>6f', bytes(self.uc.mem_read(box, 24)))
            return (-left if self.side > 0 else right), bottom, side, top
        action = self.action(self.state)
        if action < 0 or not self.ft.actions[action][0]:
            action = self.action(FALL)
        frames, _ = self.pose.anim(action)
        frame = max(int(self.frame), 0)
        key = action, frame % frames if frame > frames else frame
        if self.name == 'Ness' and self.state == NS_LAUNCH:
            key += round(math.degrees(math.atan2(self.get(VEL + 4), self.get(VEL) * self.get(FACING)))),
        if key not in self.ecbs:
            self.ecbs[key] = self.pose.ecb(*key)
        back, front, bottom, top, side = self.ecbs[key]
        return (front if toward else -back), bottom, side, top

    def set_ecb(self, ecb=None):
        self.ecb = front, bottom, side, top = ecb or self.posed()
        self.uc.mem_write(sim.FIGHTER + COLL + 0x84, struct.pack('>8f', 0, top, 0, bottom, front, side, -front, side))

    def closest(self, h, front, bottom, side, top):
        """How close the ECB can be at this height: its front point, its top or the edge between them against
        the side of the stage (mpColl_80044E10_RightWall), or its lower edge against the corner at the ledge."""
        if h + side < 0.:
            stop = front - self.inset(h + side)
            for ahead, up in (front / 2, (side + top) / 2), (0., top):
                wall = self.wall(h + up) if h + up < 0. else None
                if wall is not None:  # Under a ceiling, the top's stopped by that instead.
                    stop = max(stop, ahead - wall)
            return stop
        return front * -(h + bottom) / (side - bottom) if h + bottom < 0. else -1000.

    def touch(self, flags, box):
        """One frame's collision. Whether it's touched the floor; the ledge and the walls go in the game's flags."""
        last, cur = self.uc.mem_read(sim.FIGHTER + COLL_LAST, 8), self.uc.mem_read(sim.FIGHTER + COLL + 4, 8)
        (x0, y0), (x1, y1) = struct.unpack('>2f', bytes(last)), struct.unpack('>2f', bytes(cur))
        out, h = self.side * x0 - self.ledge[0], y0 - self.ledge[1]
        dx, dy = self.side * (x1 - x0), y1 - y0
        old, new = self.ecb, self.posed(box)
        if self.get(COLL_LOCK, '>i') > 0:  # The feet stay as they were for 10 frames after a jump, 5 after some moves.
            new = new[0], old[1], new[2], new[3]
        # The game goes at most 6 at a time, and looks for the ledge after each. Smaller ones here find the walls.
        far = max(abs(dx), abs(dy), *(abs(a - b) for a, b in zip(old, new)))
        steps, fine, env = (int(far / 6) + 1 if far > 6 else 1), 4, 0
        for step in range(steps):
            before = out, h
            for n in range(fine):
                at = (step * fine + n + 1) / (steps * fine)
                front, bottom, side, top = (a + (b - a) * at for a, b in zip(old, new))
                feet = h + old[1] + (new[1] - old[1]) * (at - 1 / (steps * fine))
                outside = out > -1. or out >= self.closest(h, front, bottom, side, top) - .5
                out, h = out + dx / steps / fine, h + dy / steps / fine
                if out <= 0. and feet >= -1e-4 and h + bottom < 0.:
                    h = -bottom
                    if not flags & 1:
                        self.result = 'stage'
                        env |= 0x8000
                    break
                stop = self.closest(h, front, bottom, side, top)
                if out < stop and outside:
                    out = stop
                    env |= 0x840 if self.side > 0 else 0x21
                    nx, ny = self.normal(h + side)
                    self.uc.mem_write(sim.FIGHTER + (RIGHT_WALL_NORMAL if self.side > 0 else LEFT_WALL_NORMAL),
                                      struct.pack('>3f', nx * self.side, ny, 0))
                if out < 0.:
                    limit = self.ceiling(out)
                    if h + top > limit and h - dy / steps / fine + top <= limit + 3.:
                        h, env = limit - top, env | 0x6000
            if self.result:
                break
            snap_x, snap_y, snap_h = struct.unpack('>3f', bytes(self.uc.mem_read(sim.FIGHTER + COLL + 0x54, 12)))
            if flags & 4 and h < before[1] and self.get(LEDGE_DIR, '>h') in (0, -self.side) and out > 0. and h + bottom < 0. \
                    and min(out, before[0]) - front - snap_x <= 0. and h + snap_y - snap_h / 2 <= 0. \
                    and before[1] + snap_y + snap_h / 2 >= 0.:
                env |= 0x2000000 if self.side > 0 else 0x1000000
        self.set_ecb(new)
        self.x, self.y = self.side * (self.ledge[0] + out), self.ledge[1] + h
        self.uc.mem_write(sim.FIGHTER + COLL + 4, struct.pack('>2f', self.x, self.y))
        self.put(COLL_ENV, env, '>I')
        self.env = env
        return int(self.result == 'stage')

    def throw(self):
        """A grapple's thrown: it leaves the hand at the end of this frame (`fly`), as fast as they were going."""
        self.chain = recovery_spots.Chain(self.ft, self.prefix, random.Random(f'{self.x} {self.y}').random)
        self.head, self.reeling = [None, None, self.chain.speed * self.get(FACING) + self.get(POS_DELTA)], None

    def hand(self, state):
        """Where the hand is, as (out, h)."""
        joint, along = recovery_spots.GRAPPLE_HANDS[self.prefix]
        action = self.ft.states[state]
        ahead, over = self.pose.point(action, min(self.count, self.pose.anim(action)[0]), joint, along)
        return self.out + ahead * self.get(FACING) * self.side, self.h + over

    def fly(self):
        """The head's frame, after they've moved: the wall under the ledge stops it, and it latches on if the chain
        still reaches (scripts/recovery_spots.py's Chain)."""
        hand = self.hand(self.tether)
        if self.head[0] is None:
            self.head[:2] = hand
        out, h, speed = self.head
        out += speed * self.side
        wall = self.wall(h) if h < -recovery_spots.GRAPPLE_UNDER else None
        hit = out - self.chain.wide <= -self.inset(h)
        if hit and wall is not None:
            out = self.chain.wide - wall
        self.head[0] = out
        # Over the stage, or a ceiling, it goes on until the chain's out. That's a miss either way.
        if not self.chain.reaches((out, h), hand) or hit and wall is None:
            self.head = None
        elif hit:
            self.length_out = len(self.chain.out) * self.chain.length
            self.call(GRAPPLE_LATCH, sim.GOBJ)

    def reel(self):
        """A frame of hanging from it, where A reels them in."""
        if self.reeling is None and self.get(CPU, '>I') & sim.A:
            self.hung = self.count
            self.reeling = math.ceil((self.length_out - self.chain.length) / REEL_SPEED)
        elif self.reeling:
            self.reeling -= 1
        if self.reeling == 0:
            self.reeled()

    def reeled(self):
        """The reel's end (it_802A3828): the hand's a link from the head, and they're under it, where that frame of
        the hang has them. That's the ledge if it's in their box, which is 5 taller and 5 higher for this, and
        a hop up the wall if it's not. A link lower than it can be, for the longest reach up."""
        (joint, along), hang = recovery_spots.GRAPPLE_HANDS[self.prefix], self.ft.states[self.latched]
        ahead, over = self.pose.point(hang, min(self.count, self.pose.anim(hang)[0]), joint, along)
        out, h = self.head[0] + ahead, self.head[1] - self.chain.length - over
        box, (_, front, bottom, top, side) = recovery_spots.Box(self), self.pose.ecb(hang, self.count)
        out = max(out, self.closest(h, front, bottom, side, top))  # The side of the stage keeps them out of it.
        self.reel_end = self.count, round(out, 1), round(h, 1)
        self.head = self.reeling = None
        self.x, self.y = self.side * (self.ledge[0] + out), self.ledge[1] + h
        for offset, value in ((POS, self.x), (POS + 4, self.y), (PREV_POS, self.x), (PREV_POS + 4, self.y), (COLL + 4, self.x), (COLL + 8, self.y)):
            self.put(offset, value)
        if 0 < out <= front + box.width and abs(-h - (box.y + recovery_spots.GRAPPLE_EXTRA)) <= (box.height + recovery_spots.GRAPPLE_EXTRA) / 2:
            self.result = 'ledge'
        else:
            self.uc.mem_write(sim.FIGHTER + VEL, bytes(8))
            self.uc.reg_write(UC_PPC_REG_FPR0 + 1, struct.unpack('>Q', struct.pack('>d', 1.))[0])
            self.call(WALL_HOP, sim.GOBJ)

    def thunder(self):
        """Ness's thunder leaves his hand, as it_802AB58C and it_802ABA4C make it. Returns the item."""
        steer = self.ft.states[NS_STEER]
        ahead, up = self.pose.point(steer, 0, THUNDER_HAND)
        at = struct.pack('>3f', self.get(POS) + ahead * self.get(FACING), self.get(POS + 4) + up, 0)
        attributes = sim.f.u32(self.ft.body, self.ft.article(THUNDER_ARTICLE) + 4)
        life, speed, angle = struct.unpack_from('>3f', self.ft.body, attributes)
        write = self.uc.mem_write
        write(THUNDER_ITEM, bytes(0x1200))
        write(THUNDER_ITEM + 0x2C, struct.pack('>I', THUNDER))
        write(THUNDER_ATTRIBUTES, struct.pack('>2I', 0, THUNDER_ATTRIBUTES + 8) + self.ft.body[attributes:attributes + 0x20])
        for offset, data in ((0x40, struct.pack('>3f', 0, speed, 0)), (0x4C, at), (0xC4, struct.pack('>I', THUNDER_ATTRIBUTES)),
                             (0x518, struct.pack('>I', sim.GOBJ)), (0xDEC, at * 16), (0xEAC, struct.pack('>f', math.radians(angle)) * 16),
                             (0xEEC, struct.pack('>f', speed)), (0xF04, struct.pack('>I', sim.GOBJ))):
            write(THUNDER + offset, data)
        self.life = life
        return THUNDER_ITEM

    def steer(self):
        """The thunder's frame, after his: its own code turns it, then it moves (Item_802697D4). It dies on
        the stage, and when its time's up."""
        if self.get(NS_THUNDER, '>I') != THUNDER_ITEM or self.state != NS_STEER:
            self.life = None
            return
        self.call(THUNDER_PHYSICS, THUNDER_ITEM)
        vx, vy, _, x, y = struct.unpack('>5f', bytes(self.uc.mem_read(THUNDER + 0x40, 20)))
        x, y = x + vx, y + vy
        self.uc.mem_write(THUNDER + 0x4C, struct.pack('>2f', x, y))
        out, h = self.side * x - self.ledge[0], y - self.ledge[1]
        self.life -= 1
        self.bolt = out, h
        if self.life <= 0 or (out < 0. and h < THUNDER_TALL) or (h < 0. and out - THUNDER_WIDE < -self.inset(h)):
            self.call(THUNDER_GONE, sim.GOBJ)
            self.life = None

    def carry(self):
        """Nana's frame, for the game's Belay to pull Popo to: with him, then thrown from his hands
        (ftNn_Init_801237F8) and falling by her own gravity (ftPp_SpecialHi_4_Phys). His hands are 5 over
        his feet, about the lowest they go, which makes for the shortest pull."""
        speed, angle, gravity, terminal = struct.unpack_from('>4f', self.special, 0x13C)[:2] + struct.unpack_from('>2f', self.special, 0x144)
        toward = self.get(FACING)
        if self.state not in (PP_THROW, PP_PULLED):
            self.flying = None
            at = self.get(POS), self.get(POS + 4)
        else:
            x, y, vx, vy = self.flying or (self.get(POS) + 4 * toward, self.get(POS + 4) + 5 + 7,
                                           speed * math.cos(angle) * toward, speed * math.sin(angle))
            vy = max(vy - gravity, -terminal)
            self.flying = x + vx, y + vy, vx, vy
            at = self.flying[:2]
        self.uc.mem_write(NANA_GOBJ + 0x2C, struct.pack('>I', NANA))
        self.uc.mem_write(NANA + FACING, struct.pack('>f', toward))
        self.uc.mem_write(NANA + POS, struct.pack('>2f', *at))

    # The frame.
    def show(self):
        """Copy the fighter to the probe."""
        self.m.cpu.mem_write(self.at['fighter'], bytes(self.uc.mem_read(sim.FIGHTER, 0x23EC)))
        self.m.cpu.mem_write(self.at['fighter'] + 0x2D4, struct.pack('>I', self.at['attributes']))
        if self.life is not None:
            self.m.cpu.mem_write(self.at['fighter'] + NS_THUNDER, struct.pack('>I', self.m.symbols['sim_thunder_gobj']))
            self.m.cpu.mem_write(self.m.symbols['sim_thunder'], bytes(self.uc.mem_read(THUNDER, 0xF10)))

    def think(self, rows):
        """The production AI's inputs, where the game reads a CPU's."""
        self.show()
        self.m.call('TestSimThink', rows, self.count, int(self.hitlag > 0))
        held, x, y, cx, cy, var1 = struct.unpack('>I4iI', bytes(self.m.cpu.mem_read(self.at['sim_out'], 24)))
        self.press(held, x, y, cx, cy)
        self.put(VAR1, var1, '>I')

    def press(self, held, x=0, y=0, cx=0, cy=0):
        self.uc.mem_write(sim.FIGHTER + CPU, struct.pack('>I4b', held, x, y, cx, cy))

    def step(self, rows):
        """One frame. Returns 'ledge', 'stage', 'dead' or None."""
        if self.hitlag > 0:
            self.think(rows)
            self.hitlag -= 1
            return None
        self.now += 1
        self.put(POS_DELTA, self.get(POS) - self.get(PREV_POS))
        self.put(POS_DELTA + 4, self.get(POS + 4) - self.get(PREV_POS + 4))
        self.uc.mem_write(sim.FIGHTER + PREV_POS, bytes(self.uc.mem_read(sim.FIGHTER + POS, 12)))
        self.advance()
        self.call(self.get(CALLBACKS + 4, '>I'), sim.GOBJ)
        self.count += 1
        if self.nana:
            self.carry()
        self.think(rows)
        if self.head and self.state == self.latched:  # They hang there.
            self.reel()
            return self.result
        self.call(INPUT, sim.GOBJ)
        self.call(UPDATE, sim.GOBJ)
        if self.life is not None:
            self.steer()
        lock = self.get(COLL_LOCK, '>i')
        if lock > 0:
            self.put(COLL_LOCK, lock - 1, '>i')
        self.env = 0
        self.call(self.get(CALLBACKS + 0xC, '>I'), sim.GOBJ)
        self.x, self.y = self.get(POS), self.get(POS + 4)
        if self.head and self.state != self.tether:
            self.head = None
        elif self.head:
            self.fly()
        self.entered[-1][3] = max(self.entered[-1][3], self.h)
        if not self.result and (self.y < self.blast or self.out > 260.):
            self.result = 'dead'
        return self.result

    def run(self, rows, frames=700):
        for _ in range(frames):
            result = self.step(rows)
            if result:
                return result
        return 'timeout'

    def attempt(self, rows, height, distance, rand=.5, seed=1):
        """A hitstun launch and what the CPU makes of it."""
        self.m.call('TestLaunchRows', rows)
        self.launch(height, distance, rand)
        self.m.call('TestSeed', seed)
        self.run(rows)
        return self.ended()

    def grapple_from(self, out, h):
        """A grapple thrown from a standstill, held in all the way, that reels in as soon as it's latched on."""
        self.begin(out, h, state=FALL)
        self.hitlag, toward, start = 0, -self.side * 127, self.now
        self.think = lambda rows: self.press(Z if self.state == FALL and self.now < start + 3 else
                                             sim.A if self.state == self.latched and self.count & 1 else 0, toward)
        try:
            self.run(0, 300)
        finally:
            del self.think
        return self.ended()

    def ended(self):
        return Attempt(self.result or 'timeout', self.m.call('TestPlan'), tuple(map(tuple, self.entered)), self.out, self.h, self.count, self.hung)


# One each in every process, since the game's code takes a moment to load.
fighters, probe = {}, None


def fighter(name, stage, side=1):
    """This process's `name`, on a stage."""
    global probe
    probe = probe or machine()
    if name not in fighters:
        fighters[name] = Fighter(probe, name)
    return fighters[name].place(stage, side)


def attempts(name, stage, rows, samples, side=1, spots=SPOTS, spot_seed=104729, part=(0, 1), nana=False):
    """[((height, distance, n), Attempt)] from every Knockback Height and Distance. No rows is its defaults.
    part (k, n) is only every nth spot, from the kth. nana is whether Popo has her with him."""
    cpu = fighter(name, stage, side)
    if rows is None:
        rows = cpu.m.call('TestDefaultRows', cpu.kind)
    with_nana(cpu, nana)
    done = [((height, distance, i), cpu.attempt(rows, height, distance, (i + .5) / samples, 1 + i * 7919 + n * spot_seed))
            for n, (height, distance) in enumerate(spots) if n % part[1] == part[0] for i in range(samples)]
    with_nana(cpu, False)
    return done


def with_nana(cpu, there):
    """Whether Popo has Nana, for the AI and for the game."""
    cpu.nana = there
    cpu.m.call('TestSimNana', int(there))


def attempts_of(job):
    return attempts(*job)


def in_parallel(jobs):
    """attempts(*job) for each, over the processors."""
    build()
    workers = max(1, os.cpu_count() * 3 // 4)
    # A few of one CPU's at a time: a process that's flown it has already posed its animations.
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(attempts_of, jobs, chunksize=max(1, len(jobs) // workers // 2)))


def sweetspot(name, rows, side, distance, seed, nana=False):
    """A launch from Knockback Height's Sweetspot: its move, where hitstun ended, how many frames it
    waited before it went, and how it ended. Move 0 is one with no spot, or that's already gone."""
    cpu = fighter(name, 'Battlefield', side)
    m = cpu.m
    if rows is None:
        rows = m.call('TestDefaultRows', cpu.kind)
    with_nana(cpu, nana)
    m.call('TestLaunchRows', rows)
    cpu.launch('Sweetspot', distance, seed / 8)
    move = m.call('TestSweetMove')
    m.call('TestSeed', seed)
    free = went = spot = result = None
    for frame in range(600):
        result = cpu.step(rows)
        if free is None and cpu.hitlag <= 0 and cpu.hitstun <= 0:
            free, spot = frame, (cpu.out, cpu.h)
        if went is None and any(state in (JUMP_F, JUMP_B) or state >= FIRST_SPECIAL for state, *_ in cpu.entered):
            went = frame
        if result:
            break
    with_nana(cpu, False)
    return move, spot, None if went is None or free is None else went - free, result


def sweetspots(jobs):
    """sweetspot(*job) for each, over the processors."""
    build()
    workers = max(1, os.cpu_count() * 3 // 4)
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(sweetspot, *zip(*jobs), chunksize=max(1, len(jobs) // workers // 2)))


PARTS = 10
pool = None


def spread(name, stage, rows, samples, side=1, spots=SPOTS, **more):
    """attempts(), with its spots over the processors. The processes stay for the next call."""
    global pool
    if pool is None:
        build()
        pool = ProcessPoolExecutor(max(1, os.cpu_count() * 3 // 4))
    parts = [pool.submit(attempts, name, stage, rows, samples, side, spots, part=(k, PARTS), **more) for k in range(PARTS)]
    parts = [part.result() for part in parts]
    return [each for n in range(len(spots)) for each in parts[n % PARTS][n // PARTS * samples:][:samples]]


SP_FF, SP_SWEETSPOT, SP_TO_LEDGE, SP_TO_STAGE, SP_SHORTEN = 2, 4, 5, 6, 8  # recovery.c's spacie_plan
LG_SWEETSPOT = 3  # recovery.c's luigi_plan
SIDE_BS = FOX_SIDEB_START, FOX_SIDEB_DASH
dashed = lambda plan, result: lambda a: a.plan == plan and a.did(*SIDE_BS) and a.result == result  # noqa: E731
SPACIE_ROWS = (
    ('Ledge Sweetspot', 1 << 7, dashed(SP_SWEETSPOT, 'ledge')),
    ('To Ledge', 1 << 8, dashed(SP_TO_LEDGE, 'ledge')),
    ('To Main Stage', 1 << 9, dashed(SP_TO_STAGE, 'stage')),
    ('Shortest Shorten', 1 << 11, dashed(SP_SHORTEN, 'ledge')),
    ('Up-B To Ledge', 1 << 3, lambda a: a.plan == SP_FF and a.did(FOX_FF_CHARGE) and a.result == 'ledge'),
)
LUIGI_ROWS = (
    ('Defaults: a Cyclone', 7, lambda a: a.did(LG_CYCLONE)),
    ('Defaults and Up B Sweetspot: a sweetspot', 7 | 1 << 4, lambda a: a.plan == LG_SWEETSPOT and a.did(LG_UPB) and a.result == 'ledge'),
    ('Defaults and Backflip: a backflip, no up-B', 7 | 1 << 5, lambda a: a.did(JUMP_B) and not a.did(LG_UPB) and a.result == 'ledge'),
)
PIKACHU_ROWS = tuple((label, 1 | 1 << (2 + way), lambda a, way=way: a.way() == way) for way, label in enumerate(
    ('Double Jump and Up B Over the Ledge', 'Double Jump and Up B Under the Ledge', 'Double Jump and Up B One Zip',
     'Double Jump and Up B Two Zips, Then Fall', 'Double Jump and Up B To Stage')))
ROWS = {'Fox': SPACIE_ROWS, 'Falco': SPACIE_ROWS, 'Luigi': LUIGI_ROWS, 'Pikachu': PIKACHU_ROWS, 'Pichu': PIKACHU_ROWS}


def tables(samples):
    """Percent of attempts on Battlefield that did what the row says, then deaths on all six stages."""
    rows = [(name, *row) for name in ROWS for row in ROWS[name]]
    jobs = [(name, 'Battlefield', bits, samples) for name, _, bits, _ in rows]
    everywhere = [(name, stage, bits, 2) for name, _, bits, _ in rows for stage in STAGES]
    results = in_parallel(jobs + everywhere)
    for i, (name, label, _, did) in enumerate(rows):
        done = [bool(did(attempt)) for _, attempt in results[i]]
        print(f'\n**{name}, {label}**\n')
        print('| | ' + ' | '.join(DISTANCES) + ' |')
        print('| --- |' + ' --- |' * len(DISTANCES))
        for n, height in enumerate(HEIGHTS):
            cells = [done[(n * len(DISTANCES) + k) * samples:][:samples] for k in range(len(DISTANCES))]
            print(f'| {height} | ' + ' | '.join(str(round(100 * sum(cell) / samples)) for cell in cells) + ' |')
        ends = [attempt for each in results[len(rows) + i * len(STAGES):][:len(STAGES)] for _, attempt in each]
        print(f'\nDied: {sum(not a.back for a in ends)} of {len(ends)} on the six legal stages.')


def cpus(samples, names):
    """How often each CPU makes it back with its default rows, on every legal stage: to each ledge, then from each spot."""
    jobs = [(name, stage, None, samples, side) for name in names for side in (1, -1) for stage in STAGES]
    results = in_parallel(jobs)
    share = lambda ends: f'{100 * sum(a.back for a in ends) / len(ends):.1f}'  # noqa: E731
    print('| Percent back | Right ledge | Left ledge | ' + ' | '.join(HEIGHTS) + ' | ' + ' | '.join(DISTANCES) + ' |')
    print('| --- |' + ' --- |' * (2 + len(HEIGHTS) + len(DISTANCES)))
    for name in names:
        mine = [(job[4], spot, attempt) for job, result in zip(jobs, results) if job[0] == name for spot, attempt in result]
        cells = [[a for side, _, a in mine if side == want] for want in (1, -1)]
        cells += [[a for _, spot, a in mine if spot[0] == height] for height in HEIGHTS]
        cells += [[a for _, spot, a in mine if spot[1] == distance] for distance in DISTANCES]
        print(f'| {name} | ' + ' | '.join(map(share, cells)) + ' |')


def main():
    args = [arg for arg in sys.argv[1:] if arg != '--cpus']
    numbers = [int(arg) for arg in args if arg.isdigit()]
    if '--cpus' in sys.argv:
        cpus(numbers[0] if numbers else 4, [arg for arg in args if not arg.isdigit()] or list(CPUS))
    else:
        tables(numbers[0] if numbers else 8)


if __name__ == '__main__':
    main()
