"""Meteor Cancel Training: its hits, the CPU's flight to you, and what it says about your cancel.

python tests/test_meteorcancel.py -v
Builds tests/meteorcancel_probe.c, which includes the production src/meteorcancel.c, and runs it as PowerPC code. Both
fighters are the game's own code (build/Start.dol and melee.iso) in between: the CPU's jump, attack and specials from the
buttons the event presses, and your launch, hitlag, hitstun, double jump and up-B. So a cancel here is one the game did
(doIasa, 8008F938), and the event has to say so. Its hitboxes are the ISO's, on everyone's hurtboxes in Fall.
"""
from concurrent.futures import ProcessPoolExecutor
import functools
from pathlib import Path
import re
import struct
import subprocess
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts'), str(ROOT / 'tests')]
import crouch_cancel as cc  # noqa: E402
import crouch_cancel_spacing as spacing  # noqa: E402
import crouch_cancel_whole as whole  # noqa: E402
import item_flight  # noqa: E402
import jump_tops  # noqa: E402
import meteor_hits as hits  # noqa: E402
import move_sim as sim  # noqa: E402
import recovery_sim as rs  # noqa: E402
import special_flight  # noqa: E402
import test_crouchcancel as crouch  # noqa: E402
from test_score_storage import NativeMachine  # noqa: E402

ELF, ISO = ROOT / 'build/meteorcancel-probe.elf', ROOT / 'melee.iso'
MARIO, FOX, CAPTAIN, DK, KIRBY, LINK, SHEIK, NESS, PEACH, POPO, SAMUS, YOSHI, PUFF, MEWTWO, LUIGI, MARTH, ZELDA, YLINK, FALCO, GAW, GANON, ROY = (
    0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 13, 14, 15, 16, 17, 18, 19, 20, 22, 24, 25, 26)
EDGE, LEFT, RIGHT, DDOWN, DUP, X, B = 85., 1, 2, 4, 8, 0x400, 0x200
WAIT, FALL, KNEEBEND, TAUNT = 14, 29, 24, 264
(PHASE, PLACED, PICK, PERCENT, SIDE, HIT, CANCEL, BY, LATE, EARLY_JUMP, EARLY_UP_B, WINDOW, HITSTUN, ENTERED, MOVES, SAVED,
 WRITES, ENDED, OVERLAY, HIDDEN, YOUR_NANA_OUT, CPU_NANA_OUT, CLEARS, LANDED, MENU_MOVE, FELL, YOUR_HELD, STALE, CARD) = range(29)
WAITING, ATTACKING, DONE = range(3)
NOTHING, CANCELED, EARLY, NONE, NEVER, MISSED = range(6)
JUMP, UP_B = 0, 1
CLOSE = 2e-3
CYAN, GREEN, YELLOW, RED, WHITE = 0x00FFFFFF, 0x8DFF6EFF, 0xFFF000FF, 0xFFA2BAFF, 0xFFFFFFFF
FTCKIND = {MARIO: 8, FOX: 2, CAPTAIN: 0, DK: 1, KIRBY: 4, LINK: 6, SHEIK: 19, NESS: 11, PEACH: 12, POPO: 14, SAMUS: 16, YOSHI: 17,
           PUFF: 15, MEWTWO: 10, LUIGI: 7, MARTH: 9, ZELDA: 18, YLINK: 21, FALCO: 20, GAW: 3, GANON: 25, ROY: 23}
# Everything of yours that the event reads: your state, speeds and place, timers, animation frame, percent, flags and damage.
YOURS = (0x10, 4), (0x80, 0x18), (0xB0, 12), (0xE0, 4), (0x670, 0x20), (0x894, 4), (0x2218, 0x10), (0x2340, 0x20)
CPUS = (0x10, 4), (0x80, 12), (0xB0, 12), (0xE0, 4), (0x894, 4)


def build():
    subprocess.run(['C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w', '-ffreestanding', '-fno-builtin',
                    '-msdata=none', '-mcpu=750', '-nostdlib', '-Wl,-Ttext=0x80600000,-e,TestStart,--unresolved-symbols=ignore-all',
                    'tests/meteorcancel_probe.c', '-o', str(ELF)], cwd=ROOT, check=True)


class Event(crouch.Probe):
    elf = ELF

    def __init__(self, hmn=FOX, cpu=MARIO, move=0):
        super().__init__()
        self.cpu_kind = cpu
        self.call('TestStart', hmn, cpu, FTCKIND[cpu], move)
        self.you, self.cpu = (self.call('TestFighter', i) & 0xFFFFFFFF for i in range(2))
        self.think()

    def info(self, key):
        return self.call('TestInfo', key)

    def think(self, down=0, count=1, repeat=0):
        for i in range(count):
            self.call('TestThink', 0 if i else down, 0 if i else repeat)

    def get(self, who, offset, form='f'):
        return self.read(who + offset, form)[0]

    def put(self, who, offset, value, form='f'):
        self.m.cpu.mem_write(who + offset, struct.pack('>' + form, value))

    def spot(self, who):
        return np.array(self.read(who + rs.POS, '2f'))

    def buttons(self):
        """What the CPU's holding: (buttons, stick x, y, C-stick x, y)."""
        return self.read(self.cpu + rs.CPU, 'I4b')

    def lines(self):
        """The hit and your percent, at the top."""
        return [self.text(self.call('TestText', 0, i)) for i in (0, 1)]

    def osd(self, i=0):
        """An OSD's value, note and color: the cancel, then the window."""
        assert self.text(self.call('TestText', 1 + i, 0)) == ('Meteor Cancel', 'Window')[i]
        return (*(self.text(self.call('TestText', 1 + i, line)) for line in (1, 2)), self.call('TestColor', 1 + i, 1) & 0xFFFFFFFF)

    def panel(self):
        """The rows by name, or None while there aren't any."""
        if not self.call('TestDrawPanel'):
            return None
        return {self.text(self.call('TestPanel', row, 0)): self.text(self.call('TestPanel', row, 1)) for row in range(5)}


@functools.lru_cache(None)
def falls():
    iso, co = spacing.open_iso(str(ISO))
    return hits.Falls(iso, co)


# Fighters --------------------------------------------------------------------

class You(whole.Victim):
    """Off the stage with nothing under you, in Fall until you're hit."""
    # Whether an angle is a meteor's (ftColl_8007AC68), and a cancel's up-B (ftCo_800D69C4).
    allowed = whole.Victim.allowed + [(0x8007AC68, 0x8007AC9C), (0x800D69C4, 0x800D6A50), *crouch.Presses.CODE]
    CANCELED = 0x2227, 0x08

    def __init__(self, kind):
        super().__init__(kind)
        game = NativeMachine().cpu
        for at in crouch.Presses.READS:  # What reads the buttons for each special, which it has always say no.
            self.uc.mem_write(at, bytes(game.mem_read(at, 8)))

    def enter(self, state, change, start, speed):
        super().enter(state, change, start, speed)
        self.flag(*self.CANCELED, False)

    def touch(self, flags, box):
        return 0

    def hang(self, spot, facing):
        self.stand(facing)
        self.lag, self.down, self.stick = 0, False, (0, 0)
        self.put(whole.SINCE_HIT, -1, '>i')
        self.put(rs.AIR, 1, '>I')
        self.put(0x1968, 1, '>B')  # A jump used, so the double jump's left.
        self.enter(FALL, 0, 0, 1)
        self.uc.mem_write(sim.FIGHTER + 0x685, b'\xFF' * 7)
        self.move_to(spot)
        self.put(rs.CALLBACKS, 0, '>I')
        self.hanging = True

    def move_to(self, spot):
        self.uc.mem_write(sim.FIGHTER + rs.POS, struct.pack('>2f', *spot))

    def ready(self):
        """Up to the event's think."""
        self.advances = True
        if self.lag > 0:
            self.lag -= 1
            self.advances = not self.lag
            if self.advances:
                self.call(self.get(whole.HITLAG_END, '>I'), sim.GOBJ)
                self.flag(0x2219, 0x04, False)
        if self.advances and not self.hanging:
            self.put(whole.SINCE_HIT, self.get(whole.SINCE_HIT, '>i') + 1, '>i')
            self.animate()

    def act(self, held=0, x=0, y=0):
        """The rest of the frame, holding this."""
        if not self.advances:
            return
        self.press(held, x, y)
        self.call(rs.INPUT, sim.GOBJ)
        if not self.hanging:
            self.move()

    @property
    def canceled(self):
        return bool(self.get(self.CANCELED[0], '>B') & self.CANCELED[1])


class Attacker(crouch.Presses):
    """The CPU: every way it has of attacking, from the event's buttons."""
    EXTRA = [(0x800DE9B8, 0x800DEAE8), (0x8008BCFC, 0x8008BD80), (0x800D5F58, 0x800D67C4)]  # Taunts, a down tilt's end and crouching.
    TAUNTS, STATES, ACTIONS, ACTIONS_AT = 0x800DE9D8, 0x20, 0x24, 0x81060000

    def ready(self):
        self.now += 1
        self.advances = self.stopped <= 1
        self.stopped = max(self.stopped - 1, 0)
        if self.advances:
            self.animate()

    def begin_at(self, spot, facing):
        self.stand(facing)
        self.now, self.stopped, self.gliding = 0, 0, False
        # A taunt to the left looks for its animation in the file's own table, and is the other one without it.
        self.put(self.STATES, rs.windows.COMMON_TABLE, '>I'), self.put(self.ACTIONS, self.ACTIONS_AT, '>I')
        self.uc.mem_write(self.ACTIONS_AT, b''.join(struct.pack('>6I', 0, *a[1], 0, 0, 0) for a in self.ft.actions))
        self.uc.mem_write(sim.FIGHTER + rs.POS, struct.pack('>2f', *spot))
        self.press(0)
        self.call(rs.INPUT, sim.GOBJ)

    def act(self, event):
        """The rest of the frame, from what the event's think left."""
        glides, entered = event.call('TestGlide'), event.info(ENTERED)
        if entered:
            self.enter(entered, 0, 0, 1)
            if entered == hits.DTILT:
                self.advance()
            else:
                self.uc.mem_write(sim.FIGHTER + rs.POS, bytes(event.m.cpu.mem_read(event.cpu + rs.POS, 8)))
                self.uc.mem_write(sim.FIGHTER + rs.VEL, bytes(8))
        if not self.advances:
            return
        if not entered and event.get(event.cpu, rs.VEL + 4) == 0 and event.get(event.cpu, rs.VEL) == 0:
            self.uc.mem_write(sim.FIGHTER + rs.VEL, bytes(8))  # Stopped by the event.
        buttons = event.buttons()
        self.press(*buttons)
        self.call(rs.INPUT, sim.GOBJ)
        if self.state == WAIT and buttons[0]:
            if buttons[0] == X:
                self.call(self.KNEEBEND_ENTER, sim.GOBJ, 3)
            elif buttons[0] == B:
                self.begin()
            else:
                self.call(self.TAUNTS, sim.GOBJ)
            assert self.state != WAIT, 'nothing came of it'
        self.gliding = bool(glides)
        if not glides:
            self.move()
            return
        self.uc.mem_write(sim.FIGHTER + rs.VEL, bytes(event.m.cpu.mem_read(event.cpu + rs.VEL, 8)))
        physics = self.get(rs.CALLBACKS + 8, '>I')
        self.put(rs.CALLBACKS + 8, 0, '>I')  # The event's is in its place.
        self.call(rs.UPDATE, sim.GOBJ)
        self.put(rs.CALLBACKS + 8, physics, '>I')


class Presser(Attacker, special_flight.Flier):
    allowed = special_flight.Flier.allowed + crouch.Presses.CODE + Attacker.EXTRA


class Thrower(Attacker, item_flight.Thrower):
    allowed = item_flight.Thrower.allowed + crouch.Presses.CODE + Attacker.EXTRA


@functools.lru_cache(None)
def attacker(kind):
    return (Thrower if kind == FALCO else Presser)(kind)


@functools.lru_cache(None)
def yours(kind):
    return You(kind)


@functools.lru_cache(None)
def models(kind):
    iso, co = spacing.open_iso(str(ISO))
    return spacing.Fighter(iso, jump_tops.CAST[kind], kind, co), cc.Common(iso)


@functools.lru_cache(None)
def outs(kind, action):
    ft, _ = models(kind)
    try:
        return dict(spacing.frames_out(ft, action, still=True))
    except (KeyError, IndexError):  # It has no script.
        return {}


class Match:
    """The event with both fighters, a frame at a time."""

    def __init__(self, index, hmn=FOX, lands=True, side=1):
        self.hit = hits.HITS[index]
        self.kind, self.lands = self.hit.kind, lands
        first = next(i for i, h in enumerate(hits.HITS) if h.kind == self.kind)
        self.event, self.you, self.cpu = Event(hmn, self.kind, index - first), yours(hmn), attacker(self.kind)
        self.hmn, self.placed, self.boxes, self.frames = hmn, 0, {}, 0
        self.weight = next(d.weight for d in hits.defenders() if d.kind == hmn)
        # On each frame that a hitbox counted: how far it was from everyone, and the CPU's state, its frame and your hip from its feet.
        self.touching, self.when = [], []
        if side < 0:
            self.event.think(LEFT)
        self.put_back()

    def put_back(self):
        e = self.event
        self.placed = e.info(PLACED)
        self.cpu.begin_at(e.spot(e.cpu), e.get(e.cpu, rs.FACING))
        self.you.hang(e.spot(e.you), e.get(e.you, rs.FACING))
        self.boxes, self.struck_on, self.last = {}, None, {}

    held_up = False  # Whether you're kept over the blast zone once you're hit, to see all of the hitstun.

    def out(self):
        """The CPU's hitboxes on this frame of its animation, which the ones the event turned off stay out of."""
        action = self.cpu.action(self.cpu.state) if self.cpu.state else -1
        now = {o.id: o for o in outs(self.kind, action).get(int(self.cpu.frame), ())} if action >= 0 else {}
        active = self.event.call('TestActive')
        for i in range(4):
            o = now.get(i)
            on = o is not None and (o.fresh or active >> i & 1)
            self.event.call('TestHitbox', i, int(on), o.box.element if o else 0)
        self.boxes = now

    def frame(self, held=0, x=0, y=0, down=0):
        """One frame, with this held. Returns whether the event started over."""
        e, you, cpu = self.event, self.you, self.cpu
        self.frames += 1
        if self.held_up and self.struck_on:
            you.put(rs.POS + 4, 0.)
        you.ready(), cpu.ready()
        if cpu.advances:
            self.out()
        for fighter, native, parts in (e.cpu, cpu, CPUS), (e.you, you, YOURS):
            for at, size in parts:
                e.m.cpu.mem_write(fighter + at, bytes(native.uc.mem_read(sim.FIGHTER + at, size)))
        e.put(e.cpu, 0x221A, 0 if cpu.advances else 0x20, 'B')
        e.call('TestNative', 1)
        before = e.call('TestActive')
        e.think(down)
        if e.info(PLACED) != self.placed:
            self.put_back()
            return True
        assert e.call('TestNudge')
        if you.hanging:
            assert e.call('TestHang')
            you.move_to(e.spot(e.you))
        cpu.act(e)
        you.act(held, x, y)
        self.check(before)
        return False

    def ahead(self):
        """Your hip from the CPU's feet: (0, up, ahead)."""
        facing = self.you.get(rs.FACING)
        x = self.you.get(rs.POS) + facing * 1 - self.cpu.get(rs.POS)
        return np.array((0, self.you.get(rs.POS + 4) + 7 - self.cpu.get(rs.POS + 4), x * self.cpu.get(rs.FACING)))

    def check(self, before):
        """The end of a frame, where hitboxes touch."""
        if not self.you.hanging:
            return
        cpu, aim, gaps = self.cpu, self.ahead(), None
        if self.hit.how == 'DASH':
            feet, facing = np.array((0, cpu.get(rs.POS + 4), cpu.get(rs.POS))), cpu.get(rs.FACING)
            for shot in cpu.shots[-1] if cpu.shots else ():
                start, end = ((np.array(at[::-1]) - feet) * (1, 1, facing) - aim for at in (shot.before, shot.now))
                gap = falls().gaps(start, end, shot.radius)
                gaps = gap if gaps is None else np.minimum(gaps, gap)
        else:
            active = self.event.call('TestActive')
            for i, o in self.boxes.items():
                if not active >> i & 1 or not cpu.advances:
                    continue
                end = o.end - aim
                gap = falls().gaps(end if o.fresh or i not in self.last else self.last[i], end, o.box.radius)
                self.last[i] = end
                if o.box.element == hits.SEARCH:
                    if gap.max() < 0 and cpu.get(special_flight.DETECTS, '>I'):
                        cpu.found()
                        self.last = {}
                        return
                    continue
                assert o.box.air
                self.numbers = o.box.hit
                gaps = gap if gaps is None else np.minimum(gaps, gap)
            if not active:
                self.last = {}
        if gaps is None:
            return
        self.touching.append(gaps)
        self.when.append((cpu.state, int(cpu.frame), *aim[:0:-1]))
        if self.lands and gaps.max() < 0:
            self.land()

    numbers = hits.PHANTASM

    def land(self):
        e, you, common = self.event, self.you, models(self.kind)[1]
        hit = cc.Hit(*self.numbers)
        you.hanging, you.percent = False, e.info(PERCENT)
        self.kb = you.struck(common, self.weight, hit, 0, hit.damage, -self.cpu.get(rs.FACING), 1)
        self.stun = int(self.kb * hits.HITSTUN)
        self.cpu.stopped = 0 if self.hit.how == 'DASH' else cc.hitlag(common, hit.damage, 0, False)
        self.struck_on = self.frames
        e.call('TestNative', 0)
        self.last = {}

    def until_hit(self):
        """To the hit, or to the end of the attack if it isn't one that lands."""
        for _ in range(260):
            if self.frame():
                raise AssertionError('it started over')
            if self.struck_on or not self.lands and self.event.info(PHASE) == DONE:
                return self
        raise AssertionError('it never hit')

    def result(self):
        """How the event has it: (what became of the cancel, by what, frames late, how early the jump and the up-B were)."""
        return tuple(self.event.info(key) for key in (CANCEL, BY, LATE, EARLY_JUMP, EARLY_UP_B))


JUMPS, UP_BS, TAP, HELD_UP, B_HELD_UP = (X, 0, 0), (B, 0, 127), (0, 0, 127), (0, 0, 127), (B, 0, 127)


class Swing:
    """One hit on one character, tried again and again with other buttons. Frames are counted from the first one out of the
    hitlag (0), without the hitlag, so the ones before it are from while you hang there."""

    def __init__(self, index, hmn, percent=0):
        self.index, self.hmn, self.change = index, hmn, percent
        match = self.match().until_hit()
        self.at, self.lag, self.stun, self.kb = match.frames, match.you.lag, match.stun, match.kb

    def match(self):
        match = Match(self.index, self.hmn)
        match.held_up = True
        for _ in range(abs(self.change)):
            match.frame(down=DUP if self.change > 0 else DDOWN)
        return match

    def press(self, *presses, during=()):
        """(Which frame the game canceled it on or None, whether that was a jump, the event's result, the match), with these
        (frame, what's held) presses, and `during` the hitlag."""
        holds = {self.at + frame + (self.lag if frame >= 0 else 1): held for frame, held in presses}
        holds.update({self.at + frame: held for frame, held in during})
        match = self.match()
        while match.frames < self.at + self.lag + self.stun + 4:
            over = match.frame(*holds.get(match.frames + 1, ()))
            if match.you.canceled or over:
                break
        if not match.you.canceled:
            return None, None, match.result(), match
        when, jumped = match.frames - self.at - self.lag, not match.you.get(0x686, '>B') == 0 or match.you.get(0x68B, '>B') < 40
        match.frame()
        return when, jumped, match.result(), match


OPEN = 7  # The 8th frame.
LOCKED = 40


def sweep(job):
    """Every way a press can go for one hit on one character: what the event got wrong, and how many were tried."""
    index, hmn = job
    swing, wrong, count = Swing(index, hmn), [], 0
    window = swing.stun - OPEN - 1

    def expect(want, *presses, **more):
        nonlocal count
        count += 1
        when, jumped, got, match = swing.press(*presses, **more)
        game = (CANCELED, JUMP if jumped else UP_B, when - OPEN) if when is not None else None
        if game and got[:3] != game or not game and got[0] == CANCELED or want and got != want or match.event.info(WINDOW) not in (window, 0):
            wrong.append((hits.HITS[index].name, hmn, presses, more, 'game', game, 'event', got, 'wanted', want, match.event.info(WINDOW)))
        return match

    for by, held in (JUMP, JUMPS), (UP_B, UP_BS), (JUMP, TAP):
        # An up-B's stick up is a new jump too.
        early = lambda n: (0, 0) if n > LOCKED else (n * (by == JUMP or held is UP_BS), n * (by == UP_B))  # noqa: B023,E731
        for late in (0, 1, 2, 5, window - 1):
            expect((CANCELED, by, late, 0, 0), (OPEN + late, held))
        for n in (1, 2, 7, 20, LOCKED - 1, LOCKED, LOCKED + 1):
            # One that's too early, by itself and then again as soon as you can, which 41 frames later is long enough for.
            expect((EARLY, by, 0, *early(n)) if n <= LOCKED else (NONE, 0, 0, 0, 0), (OPEN - n, held))
            again = expect((EARLY, by, 0, *early(n)) if n <= LOCKED else (CANCELED, by, 0, 0, 0), (OPEN - n, held), (OPEN, held))
            assert again.you.canceled == (n > LOCKED)
        for n in range(1, 6):  # Held into the window, which isn't another press, though the game has a held stick be a few jumps.
            expect((EARLY, by, 0, *early(n)), *((OPEN - n + i, held) for i in range(9)))
        expect((CANCELED, by, 0, 0, 0), *((OPEN + i, held) for i in range(9)))
        expect((NONE, 0, 0, 0, 0), (OPEN + window, held))  # Out of hitstun.
        expect((NONE, 0, 0, 0, 0), during=[(2, held)])  # The hitlag doesn't count it,
        expect((CANCELED, by, 0, 0, 0), (OPEN, held), during=[(2, held)])  # so it doesn't lock you out.
    # Each has its own lockout.
    expect((CANCELED, UP_B, 1, 5, 0), (OPEN - 5, JUMPS), (OPEN + 1, UP_BS))
    expect((CANCELED, UP_B, 0, 0, 0), (OPEN, UP_BS))
    # The stick was already up, so that B wasn't a jump. The next one's locked out, but its stick up is a jump.
    held_up = [(frame, HELD_UP) for frame in range(-55, OPEN - 6)]
    expect((CANCELED, JUMP, 0, 0, 6), *held_up, (OPEN - 6, B_HELD_UP), (OPEN, UP_BS))
    if window > LOCKED - 5 + 1:  # Long enough for it to come back.
        expect((CANCELED, JUMP, LOCKED - 4, 5, 0), (OPEN - 5, JUMPS), (OPEN + LOCKED - 4, JUMPS))
    expect((NONE, 0, 0, 0, 0))
    return wrong, count


def attack(job):
    """One hit, from one side: what's wrong with it, and how much it has to spare."""
    index, side = job
    hit, wrong = hits.HITS[index], []
    # Without landing it, to see everything it does.
    miss = Match(index, lands=False, side=side).until_hit()
    if miss.event.info(CANCEL) != MISSED:
        wrong.append('it says it hit')
    depth = np.minimum.reduce(miss.touching)
    if hit.how != 'DASH':
        if {state for state, *_ in miss.when} != {hit.state} or not all(hit.first <= frame <= hit.last for _, frame, *_ in miss.when):
            wrong.append(('the wrong hitboxes', miss.when))
        there = next((spot for _, frame, *spot in miss.when if frame == (hit.first if hit.how == 'SEARCH_SIDE' else hit.reach)), None)
        if hit.how != 'PRESSES' and (there is None or np.abs(np.array(there) - (hit.ahead, hit.up)).max() > CLOSE):
            wrong.append(('it got there late or somewhere else', miss.when))
    match = Match(index, side=side).until_hit()
    if match.numbers[0] != match.event.read(match.event.call('TestHits') + 32 * index + 27, 'B')[0]:
        wrong.append(('damage', match.numbers))
    if match.event.info(HIT):
        wrong.append('it knew already')
    # It goes home while you're out there.
    home, e, cpu = None, match.event, match.cpu
    for n in range(150):
        match.you.move_to((side * 111, 20.))
        match.you.put(rs.VEL + 4, 0.), match.you.put(rs.KB + 4, -.1)
        if match.frame():
            wrong.append('it started over')
            break
        if e.call('TestActive'):
            wrong.append('it can hit you again')
            break
        if cpu.state == WAIT:
            home = n
            break
    x = side * cpu.get(rs.POS)
    if home is None or abs(cpu.get(rs.POS + 4)) > CLOSE or not (0 < x < EDGE and (hit.how in ('GROUND', 'TAUNT', 'PRESSES') or EDGE - 45 < x < EDGE - 25)):
        wrong.append(('it never got back', home, x, cpu.get(rs.POS + 4), cpu.state))
    return hit.name, side, wrong, -depth.max(), home


class HitTests(unittest.TestCase):
    """src/meteor_hits.h, which scripts/meteor_hits.py --write makes, and who can be picked."""
    # What else is at a meteor's angle: Mario's Tornado rehits you every 3 frames, so there's never time to cancel it, and
    # Kirby's and Peach's down throws hit someone they're holding. Donkey Kong's Headbutt is another one in the air.
    LEFT_OUT = {(MARIO, 'SpecialAirLw'), (KIRBY, 'ThrowLw'), (PEACH, 'ThrowLw'), (DK, 'SpecialS'), (KIRBY, 'SpecialHi2'), (MARTH, 'SpecialAirS3Lw')}
    ICONS = {'MARIO': MARIO, 'LUIGI': LUIGI, 'PEACH': PEACH, 'YOSHI': YOSHI, 'DONKEY_KONG': DK, 'CAPTAIN_FALCON': CAPTAIN, 'GANONDORF': GANON,
             'FALCO': FALCO, 'NESS': NESS, 'ICE_CLIMBERS': POPO, 'KIRBY': KIRBY, 'SAMUS': SAMUS, 'ZELDA': ZELDA, 'LINK': LINK, 'YOUNG_LINK': YLINK,
             'MEWTWO': MEWTWO, 'GAME_AND_WATCH': GAW, 'MARTH': MARTH, 'ROY': ROY}

    def test_the_table_is_the_script_s(self):
        self.assertEqual(hits.HEADER.read_text(encoding='utf-8'), hits.header(hits.check(str(ISO))))

    def test_every_meteor_in_the_game_is_in_it(self):
        used = {(h.kind, h.action, which) for h in hits.HITS for which in range(4) if h.boxes >> which & 1}
        used.add((FALCO, 'Falco Phantasm (side-B), air', None))
        found = {row[:3] for row in hits.scan(str(ISO))}
        self.assertEqual({row for row in found if row[:2] not in self.LEFT_OUT}, used)

    def test_only_a_cpu_with_one_can_be_picked(self):
        have = {h.kind for h in hits.HITS}
        self.assertEqual(len(have), 19)
        self.assertFalse(have & {FOX, SHEIK, PUFF})
        source = (ROOT / 'src/events.c').read_text(encoding='utf-8')
        event = re.search(r'EventDesc MeteorCancel = \{(.*?)\n\};', source, re.S)[1]
        icons = re.search(r'\.cpu = (.*?),\n', event, re.S)[1]
        self.assertEqual({self.ICONS[i] for i in re.findall(r'CSSID_(\w+)', icons)}, have)  # On the character select,
        self.assertRegex(event, r'\.hmn = -1,')
        e, offered = Event(), []
        while (kind := e.call('TestOffered', len(offered))) >= 0:
            offered.append(kind)
        self.assertEqual({k for k, v in FTCKIND.items() if v in offered}, have)  # and in Change Characters/Stage.
        self.assertEqual(len(offered), 19)
        order = re.search(r'FighterSwap_Kinds\[FIGHTER_SWAP_COUNT\] = \{(.*?)\}', (ROOT / 'src/fighter_swap.h').read_text(encoding='utf-8'), re.S)[1]
        mine = re.search(r'cpu_kinds\[\] = \{(.*?)\}', (ROOT / 'src/meteorcancel.c').read_text(encoding='utf-8'), re.S)[1]
        names = re.findall(r'CKIND_\w+', mine)
        self.assertEqual(names, [k for k in re.findall(r'CKIND_\w+', order) if k in names])

    def test_a_cpu_that_gets_in_without_one_is_swapped_out(self):
        for kind, into, costume in (SHEIK, FTCKIND[ZELDA], 3), (FOX, FTCKIND[CAPTAIN], 0), (PUFF, FTCKIND[CAPTAIN], 0):
            e = Event(cpu=kind)
            e.think(count=3)  # Once.
            self.assertEqual([e.call('TestRestart', i) for i in range(5)], [1, -1, into, costume, 0])
            self.assertEqual(e.info(PLACED), 0)
        self.assertEqual(Event(cpu=ZELDA).call('TestRestart', 0), 0)

    def test_the_names_fit(self):
        e = Event()
        for hit in hits.HITS:
            self.assertTrue(hit.name.isascii() and '%' not in hit.name and len(hit.name) <= 22, hit)  # The menu prints it as a format.


class AttackTests(unittest.TestCase):
    def test_every_hit_reaches_everyone_from_either_side_and_the_cpu_goes_home(self):
        with ProcessPoolExecutor(12) as pool:
            done = list(pool.map(attack, [(i, side) for i in range(len(hits.HITS)) for side in (1, -1)]))
        self.assertEqual([row for row in done if row[2]], [])
        self.assertEqual([row for row in done if row[3] < hits.MARGIN], [])


class CancelTests(unittest.TestCase):
    """What the event says, next to what the game did."""
    BOTH = [(0, FOX), (0, MARIO), (7, MARTH), (20, FALCO), (4, PUFF), (28, CAPTAIN), (31, KIRBY), (8, PEACH), (29, LUIGI), (13, YOSHI), (21, NESS), (6, SAMUS)]

    def test_every_press_is_what_the_game_makes_of_it(self):
        with ProcessPoolExecutor(12) as pool:
            done = list(pool.map(sweep, self.BOTH))
        self.assertEqual([row for wrong, _ in done for row in wrong][:6], [])
        self.assertGreater(sum(count for _, count in done), 60 * len(self.BOTH))


class FlowTests(unittest.TestCase):
    def place(self, index, side=1, hmn=FOX):
        hit = hits.HITS[index]
        e = Event(hmn, hit.kind, index - next(i for i, h in enumerate(hits.HITS) if h.kind == hit.kind))
        if side < 0:
            e.think(LEFT)
        return hit, e

    def test_you_hang_off_the_ledge_and_the_cpu_stands_where_its_move_needs(self):
        for index in range(len(hits.HITS)):
            for side in (1, -1):
                hit, e = self.place(index, side)
                standing = hit.how in ('GROUND', 'TAUNT', 'PRESSES')
                start = side * (EDGE - (hit.back if standing else hits.START_IN))
                hip = (start + side * hit.ahead, hit.up) if standing else (side * (EDGE + hits.OUT), hits.UP)
                np.testing.assert_allclose(e.spot(e.cpu), (start, 0), atol=CLOSE)
                np.testing.assert_allclose(e.spot(e.you) + (-side, 7), hip, atol=CLOSE)  # The probe's hip is 1 ahead and 7 up.
                self.assertEqual((e.get(e.cpu, rs.FACING), e.get(e.you, rs.FACING)), (side, -side))  # You face the stage.
                self.assertEqual((e.get(e.you, 0x10, 'I'), e.get(e.you, rs.AIR, 'I'), e.get(e.you, 0x1968, 'B')), (FALL, 1, 1))
                self.assertEqual(e.info(PERCENT), e.read(e.call('TestHits') + 32 * index + 28, 'B')[0])
                self.assertEqual(e.call('TestHang'), 1)

    def test_a_sloped_ledge_s_height_is_the_one_that_counts(self):
        e = Event()
        e.call('TestSlope', 60000, -4000, 2000, -1000)
        for down, side, edge in (LEFT, -1, -4), (RIGHT, 1, -1):
            e.think(down)
            floor = edge + (2 - edge) * .5 / 60  # Half a unit in.
            np.testing.assert_allclose(e.spot(e.you) + (-side, 7), (side * 86, floor + 5), atol=CLOSE)
            np.testing.assert_allclose(e.spot(e.cpu), (side * 50, edge + (2 - edge) * 10 / 60), atol=CLOSE)

    def test_your_hip_stays_on_its_spot_until_you_have_settled(self):
        e = Event()
        for n in range(1, 40):
            e.call('TestHip', 1000 + 40 * n, 7000 - 100 * n)
            e.think()
            self.assertEqual(e.call('TestHang'), 1)
            at = min(n, 20)
            np.testing.assert_allclose(e.spot(e.you), (EDGE + 26 + 1 + .04 * at, 5 - 7 + .1 * at), atol=CLOSE)

    def test_the_d_pad_switches_your_side_and_steps_your_percent(self):
        e = Event()
        self.assertEqual((e.info(SIDE), e.info(PERCENT), e.lines()), (1, 50, ['Forward Air: 15%, 8f Hitlag', 'You: 50%']))
        placed = e.info(PLACED)
        e.think(LEFT)
        self.assertEqual((e.info(SIDE), e.info(PLACED), e.info(YOUR_HELD) & 0xF), (-1, placed + 1, LEFT))  # Held, or it'd be a new press: a taunt.
        self.assertLess(e.spot(e.you)[0], -EDGE)
        e.think(RIGHT)
        self.assertEqual(e.info(SIDE), 1)
        for down, repeat, percent in (DUP, 0, 51), (0, DUP, 52), (0, DUP, 53), (DDOWN, 0, 52):
            e.think(down, repeat=repeat)
            self.assertEqual((e.info(PERCENT), e.get(e.you, 0x1830)), (percent, percent))
        e.think()
        self.assertEqual(e.lines()[1], 'You: 52%')
        e.think(count=5)
        self.assertEqual(e.info(PERCENT), 52)
        for _ in range(60):
            e.think(DDOWN)
        self.assertEqual(e.info(PERCENT), 0)

    def test_the_cpu_attacks_after_a_wait_and_the_last_result_stays_until_then(self):
        m = Match(0)
        for n in range(1, 60):
            m.frame()
            if m.event.info(PHASE) == ATTACKING:
                break
        self.assertEqual(n, 45)  # With the probe's random number, which adds up to 65.
        m.until_hit()
        while not m.frame():
            pass
        e = m.event
        self.assertEqual(e.info(PHASE), WAITING)
        e.think()
        self.assertEqual((e.osd(), e.osd(1)), (('None', '', RED), ('33f', '', WHITE)))
        self.assertEqual(e.info(HITSTUN), m.stun)
        self.assertEqual(e.panel(), {'Jump': '-', 'Up-B': '-', 'Hitlag': '8f', 'Hitstun': f'{m.stun}f', 'Fell': str(round(e.info(FELL) / 1000))})
        while e.info(PHASE) == WAITING:
            m.frame()
        self.assertEqual((e.osd(), e.osd(1), e.panel()), (('-', '', WHITE), ('-', '', WHITE), None))

    def test_getting_back_after_a_cancel(self):
        for late, color in (0, CYAN), (1, GREEN), (2, YELLOW), (5, YELLOW):  # Red is only for not canceling it.
            m = Match(0).until_hit()
            e, over = m.event, m.you.get(rs.POS + 4)
            for _ in range(m.you.lag + OPEN + late - 1):
                m.frame()
            bottom = m.you.get(rs.POS + 4)
            m.frame(X)
            self.assertTrue(m.you.canceled)
            m.frame()
            shown = f'Jump {late + 1}f', '', color
            self.assertEqual((e.osd(), e.panel()['Jump'], e.info(PHASE)), (shown, f'{late + 1}f', ATTACKING))
            self.assertAlmostEqual(e.info(FELL) / 1000, over - bottom, delta=3)
            m.you.put(rs.AIR, 0, '>I')  # You land.
            m.frame()
            self.assertEqual(e.info(PHASE), DONE)
            for count in range(1, 60):
                m.you.put(rs.AIR, 0, '>I')
                if m.frame():
                    break
            self.assertEqual(count, 50)
            e.think()
            self.assertEqual(e.osd(), shown)

    def test_grabbing_the_ledge_is_getting_back(self):
        m = Match(0).until_hit()
        for _ in range(m.you.lag + 12):
            m.frame()
        m.you.enter(252, 0, 0, 1)
        m.you.animate = lambda: None
        try:
            m.frame()
        finally:
            del m.you.animate
        self.assertEqual(m.event.info(PHASE), DONE)

    def test_a_hit_too_light_to_cancel_says_so(self):
        swing = Swing(24, FOX, -90)  # Zelda's weak down air at 0%.
        self.assertLess(swing.stun, 9)
        *_, match = swing.press((OPEN, JUMPS))
        for _ in range(3):
            match.frame()
        self.assertEqual((match.event.info(CANCEL), match.event.info(WINDOW), match.event.osd()), (NEVER, 0, ('No Window', 'Hitstun Ended', WHITE)))
        self.assertEqual(match.event.osd(1)[0], '-')

    def test_a_press_too_early_says_how_early_and_that_it_locked_you_out(self):
        for press, by, row in (JUMPS, 'Jump', 'Jump'), (UP_BS, 'Up-B', 'Up-B'):
            *_, match = Swing(0, FOX).press((OPEN - 5, press))
            match.frame()
            self.assertEqual((match.event.osd(), match.event.panel()[row]), ((f'{by} 5f Early', 'Locked Out', RED), '5f early'))

    def test_the_hitlag_it_says_is_how_long_you_were_frozen(self):
        for index in 0, 7, 14, 28, 31:
            m = Match(index).until_hit()
            self.assertIn(f' {m.you.lag}f Hitlag', m.event.lines()[0])

    def test_your_percent_never_changes_the_hitlag_or_when_you_can_cancel(self):
        for change in -40, 0, 60:
            swing = Swing(0, FOX, change)
            *_, match = swing.press((OPEN, JUMPS))
            match.frame()
            self.assertEqual(match.event.osd(), ('Jump 1f', '', CYAN), change)

    def test_game_speed(self):
        e = Event()
        self.assertEqual([e.call('TestSpeed', i) for i in range(5)], [1000, 833, 667, 500, 250])
        e.call('TestPause', 1)
        self.assertEqual(e.call('TestSpeed', 3), 1000)  # The menu's never slowed down.
        e.call('TestPause', 0)
        self.assertEqual((e.call('TestSpeed', 3), e.call('TestSpeedCarried')), (500, 3))
        self.assertEqual(Event().call('TestSpeed', 0), 1000)

    def test_your_percent_makes_the_hitstun_longer(self):
        stuns = [Swing(0, FOX, change).stun for change in (-20, 0, 20)]
        self.assertTrue(stuns[0] < stuns[1] < stuns[2])

    def test_the_move_is_saved(self):
        e = Event(cpu=MEWTWO, move=2)
        self.assertEqual((e.info(PICK), e.info(MENU_MOVE), e.info(MOVES), e.info(WRITES)), (2, 2, 3, 0))
        self.assertEqual([e.text(e.call('TestMove', i)) for i in range(3)], ['Down Air (Strong)', 'Down Air (Middle)', 'Down Air (Weak)'])
        e.think(DUP)
        placed = e.info(PLACED)
        e.call('TestPick', 1)
        self.assertEqual((e.info(SAVED), e.info(WRITES)), (1, 1))
        e.think()
        self.assertEqual((e.info(PLACED), e.info(PICK), e.info(PERCENT), e.lines()[0]), (placed + 1, 1, 50, 'Down Air (Middle): 15%, 8f Hitlag'))
        # The menu prints these as formats.
        self.assertEqual([e.text(e.call('TestDescription', i)) for i in (1, 2)], ['This one does 15%%, and you start at 50%%.', 'This CPU has 3 to pick from.'])
        # One the next CPU doesn't have is its first, but stays saved.
        e = Event(cpu=MARIO, move=2)
        self.assertEqual((e.info(PICK), e.info(MOVES), e.info(SAVED), e.info(WRITES)), (0, 1, 2, 0))
        self.assertEqual(e.text(e.call('TestDescription', 2)), "It's the only one this CPU has.")

    def test_nana_sits_out_on_either_side(self):
        for who, key in (0, YOUR_NANA_OUT), (1, CPU_NANA_OUT):
            e = Event(cpu=POPO)
            e.call('TestFollower', who)
            e.think()
            self.assertEqual((e.info(YOUR_NANA_OUT), e.info(CPU_NANA_OUT)), (key == YOUR_NANA_OUT, key == CPU_NANA_OUT))

    def test_the_wave_final_cutter_makes_is_cleared_and_yours_isn_t(self):
        m = Match(next(i for i, h in enumerate(hits.HITS) if h.name == 'Final Cutter')).until_hit()
        m.event.call('TestItems')
        m.frame()
        m.frame()
        self.assertEqual(m.event.info(CLEARS), 1)

    def test_a_blaster_is_put_away_before_the_items_are_cleared(self):
        e = Event()
        e.think()
        e.call('TestItems'), e.call('TestGun')
        placed = e.info(CLEARS)
        e.think(LEFT)
        self.assertGreater(e.info(CLEARS), placed)
        self.assertEqual(e.call('TestGunLost'), 0)

    def test_every_move_is_fresh(self):
        e = Event()
        e.call('TestStale')
        e.think()
        self.assertEqual(e.info(STALE), 0)

    def test_pausing_stops_it_and_hides_the_text(self):
        e = Event()
        e.think()
        self.assertEqual(e.info(HIDDEN), 0)
        e.call('TestPause', 1)
        placed = e.info(PLACED)
        e.think(LEFT, count=80)
        self.assertEqual((e.info(HIDDEN), e.info(PLACED), e.info(PHASE), e.info(SIDE), e.panel()), (1, placed, WAITING, 1, None))

    def test_leaving_saves_and_gives_the_invincibility_overlay_back(self):
        e = Event()
        self.assertEqual(e.info(OVERLAY), 0)  # Off, for the CPU that can't be hit.
        e.call('TestExit')
        self.assertEqual((e.info(OVERLAY), e.info(ENDED), e.info(CARD)), (-1, 13, 1))
        placed = e.info(PLACED)
        e.think(LEFT)
        self.assertEqual(e.info(PLACED), placed)


if __name__ == '__main__':
    build()
    unittest.main()
