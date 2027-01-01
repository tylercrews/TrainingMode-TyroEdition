"""How fast a dash dance covers ground, for everyone and every length of dash, in the game's own code.

python scripts/dash_dance.py
Prints docs/HOME-RUN-FIELD.md's table of the fastest. A dash dance is a dash forward, 1 frame of turn, a dash back and
another turn, over and over, and a length is a dash's frames with the stick held until you flick it the other way. The
fastest is always the longest dash forward before you'd run and 1 frame back, which is src/homerun.c's longest_dash and
what its Show Max Dash Dance does. It needs melee.iso, build/Start.dol and unicorn in build/test-deps.
"""
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts'), str(ROOT / 'tests')]
import move_sim as sim  # noqa: E402
import recovery_sim as rs  # noqa: E402
import special_flight  # noqa: E402

NAMES = ['Mario', 'Fox', 'Captain Falcon', 'Donkey Kong', 'Kirby', 'Bowser', 'Link', 'Sheik', 'Ness', 'Peach', 'Ice Climbers', 'Nana', 'Pikachu',
         'Samus', 'Yoshi', 'Jigglypuff', 'Mewtwo', 'Luigi', 'Marth', 'Zelda', 'Young Link', 'Dr. Mario', 'Falco', 'Pichu', 'Mr. Game & Watch',
         'Ganondorf', 'Roy']  # By internal kind.
NANA = 11
TURN, TURNRUN, DASH, RUN = 18, 19, 20, 21
RIGHT, LEFT = 127, -128  # A stick all the way over, as a CPU's raw input. -127 is a little short of it.
FACING = 0x2C


class Runner(special_flight.Flier):
    """A character on the ground in the game's own code: its dash, turn, run and attacks. count is TM.state_frame."""
    allowed = special_flight.Flier.allowed + [
        (0x800CA094, 0x800CAE80), (0x800CAF78, 0x800CB024), (0x800C9468, 0x800C9FFF),  # Dash to RunBrake, a jump, Turn.
        (0x8008A2BC, 0x8008C830), (0x800804A0, 0x800804EC)]  # Wait, the ground attacks' checks and a dash's start.
    count = 0

    def enter(self, state, change, start, speed):
        super().enter(state, change, start, speed)
        self.count = 0

    def begin(self):
        """A frame up to where an event thinks: what the last one's input did moves it, then this one's animation."""
        if self.state != TURNRUN:
            self.move()  # Its physics want more of the fighter than there is here.
        self.animate()
        self.count += 1  # IncFrameCounts.asm, after the Anim callback.

    def finish(self, x, held=0, cx=0):
        self.press(held, x, 0, cx, 0)
        self.call(rs.INPUT, sim.GOBJ)

    def frame_of(self, x, held=0, cx=0):
        self.begin()
        self.finish(x, held, cx)


def dance(fighter, forward, back, cycles=4):
    """(how far one goes, its frames), or None if it runs or can't turn around then."""
    fighter.stand(1.)
    fighter.count, way, turned = 0, 1, []
    fighter.frame_of(0)
    fighter.frame_of(RIGHT)
    for frame in range(1000):
        fighter.begin()
        if fighter.state == DASH and fighter.get(FACING) * way > 0 and fighter.count >= (forward if way > 0 else back):
            way = -way
            if way < 0:
                turned.append((frame, fighter.get(rs.POS)))
        fighter.finish(RIGHT if way > 0 else LEFT)
        if fighter.state not in (DASH, TURN):
            return None
        if len(turned) == cycles + 2:  # The first is out of standing, which isn't the same.
            return (turned[-1][1] - turned[1][1]) / cycles, (turned[-1][0] - turned[1][0]) / cycles
    return None


def run_speed(fighter):
    fighter.stand(1.)
    for _ in range(120):
        fighter.frame_of(RIGHT)
    assert fighter.state == RUN
    was = fighter.get(rs.POS)
    fighter.frame_of(RIGHT)
    return fighter.get(rs.POS) - was


def everyone(kind, most=25, back=4):
    """(each (forward, back) that works, as (how far, frames), its run)."""
    fighter = Runner(kind)
    found = {(f, b): dance(fighter, f, b) for f in range(1, most + 1) for b in range(1, back + 1)}
    return {lengths: one for lengths, one in found.items() if one}, run_speed(fighter)


def fastest(dances):
    return max(dances, key=lambda lengths: dances[lengths][0] / dances[lengths][1])


def main():
    kinds = [kind for kind in range(len(NAMES)) if kind != NANA]
    with ProcessPoolExecutor(min(13, os.cpu_count() or 1)) as pool:
        rows = []
        for kind, (dances, run) in zip(kinds, pool.map(everyone, kinds)):
            forward, back = fastest(dances)
            far, frames = dances[forward, back]
            rows.append((-far / frames, NAMES[kind], f'{forward}f', f'{back}f', f'{frames:.0f}f', f'{far:.1f}', f'{far / frames:.2f}', f'{run:.2f}',
                         f'{100 * far / frames / run:.0f}%'))
    print('| Character | Dash forward | Dash back | One takes | And goes | Per frame | Run | Of their run |\n' + '| --- ' * 8 + '|')
    for _, *row in sorted(rows):
        print('| ' + ' | '.join(row) + ' |')


if __name__ == '__main__':
    main()
