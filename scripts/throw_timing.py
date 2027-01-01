"""How long each character's throws are and when they have hitboxes of their own, from a vanilla Melee ISO.

Prints src/throw_timing.h's table, throw_moves. --write puts it in the header, and --markdown prints
docs/RECOVERY-PUNISH-TIMING.md's table.

The frames are the animation's. In a match a throw plays at 100 / the weight of whoever's thrown, which the header works
out from the speed the game gave it. Nothing cancels a throw, so it lasts as long as its animation. The lasers in
Fox's and Falco's throws are items, so they aren't in it. Nana's animations are Popo's.

Usage: python -I scripts/throw_timing.py [path/to/melee.iso] [--write | --markdown]
"""
from collections import namedtuple
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recovery_windows as r  # noqa: E402
from smash_timing import KINDS, NANA, POPO, label  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'src/throw_timing.h'
START, END = '    /* scripts/throw_timing.py --write */\n', '    /* end */\n'
FIRST = 219  # ThrowF, then ThrowB, ThrowHi and ThrowLw.
THROWS = ['Forward', 'Back', 'Up', 'Down']
GAP = 4  # Recovery Punish Timing's RECOVERY_GAP.
Throw = namedtuple('Throw', 'frames hits')  # Each hit is its first frame and the one after its last.


def throws(fighter, animated, word):
    out = []
    for state in range(FIRST, FIRST + len(THROWS)):
        action = r.Fighter.common(word, state)
        length = animated.length(action)
        script = r.walk(fighter.body, fighter.actions[action][2], length)
        assert length and script['iasa'] is None and not script['grab'] and not script['inv'] and not script['part']
        hits = []
        for first, last in r.spans(script['hit']):
            if hits and first - hits[-1][1] < GAP:
                hits[-1][1] = last + 1
            else:
                hits.append([first, last + 1])
        out.append(Throw(length, hits))
    return out


def moves(iso):
    """Each fighter kind's four throws."""
    word = r.read_dol(iso)
    fighters = [r.Fighter(iso, word, kind) for kind in range(len(r.CAST))]
    return [throws(fighter, fighters[POPO if kind == NANA else kind], word) for kind, fighter in enumerate(fighters)]


def table(rows):
    lines = []
    for kind, row in enumerate(rows):
        cells = ', '.join('{' + str(t.frames) + (', {' + ', '.join(f'{{{a}, {b}}}' for a, b in t.hits) + '}' if t.hits else '') + '}' for t in row)
        lines.append(f'    [FTKIND_{KINDS[kind]}] = {{{cells}}},\n')
    return ''.join(lines)


def markdown(rows):
    same = {}
    for kind in sorted(set(range(len(rows))) - {NANA}, key=label):
        cells = tuple(f'{t.frames}' + (', hits ' + ', '.join(f'{a}-{b - 1}' if b - a > 1 else f'{a}' for a, b in t.hits) if t.hits else '') for t in rows[kind])
        same.setdefault(cells, []).append(label(kind))
    return '\n'.join(['| Character | ' + ' | '.join(THROWS) + ' |', '|---' * 5 + '|'] +
                     [f'| {", ".join(names)} | ' + ' | '.join(cells) + ' |' for cells, names in same.items()])


def header_table():
    text = HEADER.read_text(encoding='utf-8')
    return text[text.index(START) + len(START):text.index(END)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    with open(args[0] if args else ROOT / 'melee.iso', 'rb') as iso:
        rows = moves(iso)
    if '--markdown' in sys.argv:
        print(markdown(rows))
    elif '--write' in sys.argv:
        text = HEADER.read_text(encoding='utf-8')
        text = re.sub(re.escape(START) + '.*?' + re.escape(END), lambda _: START + table(rows) + END, text, flags=re.S)
        HEADER.write_text(text, encoding='utf-8', newline='\n')
        print(f'{len(rows)} rows in {HEADER.name}')
    else:
        print(table(rows), end='')


if __name__ == '__main__':
    main()
