"""Fox's Thunders combo on Fox or Falco: shine, jump cancel, wavedash, jab reset. When the jab can land, and from where.

Both halves run the game's own code: Fox's inputs through scripts/special_flight.py, and whoever he shined through
scripts/jab_resets.py, lying where the shine leaves them if they don't tech. Then the jab's hitboxes are posed against
their body on each frame.

Frames count from the shine's hit, on 0. Every input's as early as it can be: the jump on the shine's 4th frame, and the
air dodge on the first frame off the ground.

Run from the repository root, with melee.iso there:
    python scripts/thunders_combo.py
"""
from concurrent.futures import ProcessPoolExecutor
import math
import struct

import jab_resets as j  # Sets up the paths, so it's first.
import numpy as np
import crouch_cancel as cc
import crouch_cancel_spacing as spacing
import move_sim as sim
import recovery_sim as game
import special_flight as flight

KINDS = {'Fox': 1, 'Falco': 22}
SHINE = cc.Hit(5, 0, 100, 0, 80)  # Set knockback, so it's the same at every percent.
X, L = 0x400, 0x40
SHINE_LOOPS, SQUAT, AIR, WAIT, JAB = (360, 361), 24, (25, 26, 27, 28), 14, 44
JUMP_ON, FREEZE = 4, 4  # The shine's first frame he can jump on, and his own freeze.
BOUNCE = 26             # How long they bounce for. They can't get up or roll until it ends.
NO_DI, AWAY, IN, UP = (0, 0), (127, 0), (-127, 0), (0, 127)
GAPS = np.arange(3, 13, .5)


class Chaser(flight.Flier):
    allowed = [*flight.Flier.allowed, (0x8009A3C8, 0x8009A804), (0x80099A58, 0x80099D9C), (0x8008A494, 0x8008AE30),
               (0x800C9468, 0x800C97A8), (0x80084F3C, 0x80085088)]

    def chase(self, jab=None, angle=17, frames=44):
        """{frame: (x, state)}, with the air dodge this far under level, and A on a frame."""
        self.stand()
        squat, = struct.unpack_from('>f', self.attributes, 0x38)
        tilt = [round(127 * math.cos(math.radians(angle))), -round(127 * math.sin(math.radians(angle)))]
        self.press(sim.B, 0, -127)
        self.call(game.INPUT, sim.GOBJ)
        self.start('Lw')
        self.move()  # The shine's first frame, which hits.
        out, squatted = {n: (0., self.state) for n in range(FREEZE)}, 0
        for n in range(FREEZE, frames):
            self.animate()
            held, stick = 0, (0, 0)
            if self.state in SHINE_LOOPS and n - FREEZE + 2 >= JUMP_ON:
                held = X
            squatted += self.state == SQUAT
            if self.state in AIR or self.state == SQUAT and squatted >= squat:
                held, stick = L, tilt
            if n == jab:
                held = sim.A
            self.press(held, *stick)
            self.call(game.INPUT, sim.GOBJ)
            self.move()
            out[n] = self.get(game.POS), self.state
        return out


class Shined(j.Downed):
    """Standing and facing Fox, and shined."""
    allowed = [*j.Downed.allowed, (0x80090184, 0x800904F8), (0x8007CCE8, 0x8007CD60)]
    KNOCKDOWN = 0x80097D40, 0x80097D88  # Picks how they land from their pose, which isn't here: `lying_state` says.
    LAND, KEEP_SLIDING, HIT = 0x8007D7FC, 0x8007CCE8, j.struck_by.LAUNCH

    def block(self, uc, address, size, extra):
        if address in self.KNOCKDOWN:
            self.fell = True
            uc.reg_write(sim.UC_PPC_REG_PC, uc.reg_read(sim.UC_PPC_REG_LR))
            return None
        return super().block(uc, address, size, extra)

    fell, lying_state = False, j.BOUND_U

    def next(self):
        super().next()
        if self.fell:
            self.fell = False
            self.call(self.LAND, sim.FIGHTER)
            self.enter(self.lying_state, 0, 0, 1)
            self.call(self.KEEP_SLIDING, sim.FIGHTER)

    def take_shine(self, percent):
        """Fox's shine, at the end of a frame."""
        self.fell, s = False, j.struck_by
        for offset, value, form in ((s.PERCENT, percent + 5., '>f'), (s.TAKEN, 5., '>f'), (s.ANGLE, 0, '>I'), (s.REGION, 1, '>I'),
                                    (s.KNOCKBACK, cc.knockback(spacing.COMMON, SHINE, percent, self.weight), '>f'),
                                    (s.TOWARD, -1., '>f'), (s.ELEMENT, cc.ELECTRIC, '>I')):
            self.put(offset, value, form)
        self.uc.reg_write(sim.UC_PPC_REG_FPR0 + 1, 0)
        self.call(self.HIT, sim.GOBJ, 0xFFFFFFFF)
        self.freeze = cc.hitlag(spacing.COMMON, 5, cc.ELECTRIC, False)
        self.frozen(True)

    def shined(self, stick=NO_DI, percent=20, frames=44):
        """[(x, state)] by frame, holding the stick a way from the frame after the hit."""
        self.lie()
        self.enter(WAIT, 0, 0, 1)
        self.take_shine(percent)
        out = [(self.x, self.state)]
        for _ in range(1, frames):
            self.stick = stick
            self.next()
            out.append((self.x, self.state))
        return out


def down_on(path):
    """The frame they hit the floor."""
    return next(n for n, (_, state) in enumerate(path) if state in (j.BOUND_U, j.BOUND_D))


def lands_on_back(victim):
    """Whether the shine leaves them face up, from their hips, like ftCo_80097570: up means their back's to the floor."""
    return all(np.array(victim.world('DamageFlyN', frame)[victim.part_joint[4]])[1][1] > 0 for frame in range(6))


def measure(name):
    """(Fox's frames, {stick: when they're down}, {(jab's first frame, stick): (nearest, farthest) start that hits, or None})."""
    iso, co = spacing.open_iso(str(j.ROOT / 'melee.iso'))
    victim, fox = (spacing.Fighter(iso, spacing.jt.CAST[k], k, co) for k in (KINDS[name], 1))
    assert lands_on_back(victim)
    boxes = {n: [(spacing.turned(np.asarray(o.start), 1), spacing.turned(np.asarray(o.end), 1), o.box.radius) for o in some]
             for n, some in spacing.frames_out(fox, 46)}
    chaser, shined, reach = Chaser(1), Shined(name), {}
    alone = chaser.chase()
    paths = {stick: shined.shined(stick) for stick in (NO_DI, AWAY, IN, UP)}
    free = next(n for n, (_, state) in alone.items() if state == WAIT)
    for first in range(free + 1, 37):
        path = chaser.chase(jab=first)
        assert path[first][1] == JAB
        for stick, theirs in paths.items():
            down, hits = down_on(theirs), np.zeros(len(GAPS), bool)
            for n, out in boxes.items():
                now = first + n - 1
                if down <= now < down + BOUNCE:
                    a, b, r = j.capsules(victim, 'DownBoundU', now - down, -1)
                    shift = np.zeros((len(GAPS), 1, 3))
                    shift[..., 0] = (GAPS + theirs[now][0] - path[now][0])[:, None]
                    hits |= np.any([(spacing.segment_gap(p, q, a + shift, b + shift) - r - radius).min(-1) < 0 for p, q, radius in out], 0)
            reach[first, stick] = (float(GAPS[hits][0]), float(GAPS[hits][-1])) if hits.any() else None
    return alone, {stick: down_on(path) for stick, path in paths.items()}, reach


def main():
    with ProcessPoolExecutor(2) as pool:
        for name, (alone, down, reach) in zip(KINDS, pool.map(measure, KINDS)):
            changes = [(n, state) for n, (_, state) in alone.items() if not n or alone[n - 1][1] != state]
            print(f'{name}: Fox (frame, state) {changes}; down on', dict(zip(('no DI', 'away', 'in', 'up'), down.values())))
            for (first, stick), spots in reach.items():
                if stick == NO_DI:
                    print(f'  jab on {first}:', end='')
                print('  ' + {NO_DI: 'no DI', AWAY: 'away', IN: 'in', UP: 'up'}[stick], f'{spots[0]} to {spots[1]}' if spots else 'never',
                      end='\n' if stick == UP else '')


if __name__ == '__main__':
    main()
