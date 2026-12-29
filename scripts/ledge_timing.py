"""How long each character's ledge options last, when they can be hit and when the attack hits, from a vanilla Melee ISO.

Prints src/ledge_timing.h's table, ledge_moves. --write puts it in the header, and --markdown prints
docs/RECOVERY-PUNISH-TIMING.md's tables.

Each option has a slow version, from 100%, and a quick one. Their code (ftCo_CliffClimb.c, ftCo_CliffAttack.c,
ftCo_CliffEscape.c and ftCo_CliffJump.c in the Melee decomp) lets nothing cancel them, so each lasts as long as its
animation. A jump is two states, off the ledge and then the rise, and they can act once the second ends into the
fall. The walk of the scripts is scripts/recovery_windows.py's. Nana's animations are Popo's.

Usage: python -I scripts/ledge_timing.py [path/to/melee.iso] [--write | --markdown]
"""
from collections import namedtuple
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recovery_windows as r  # noqa: E402
from smash_timing import KINDS, NANA, POPO, label  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'src/ledge_timing.h'
START, END = '    /* scripts/ledge_timing.py --write */\n', '    /* end */\n'
FIRST, JUMP = 254, 260  # CliffClimbSlow and CliffJumpSlow1.
OPTIONS = ['Getup', 'Attack', 'Roll', 'Jump']
SLOW_PERCENT = 0x488  # In PlCo's common data.
Option = namedtuple('Option', 'frames open hit hit_end')


def options(fighter, animated, word):
    """The 8 options in the header's order: each one slow, then quick."""
    def read(state):
        action = r.Fighter.common(word, state)
        length = animated.length(action)
        assert length, f'{fighter.name} has no animation for state {state}'
        script = r.walk(fighter.body, fighter.actions[action][2], length)
        assert script['iasa'] is None and not script['grab'] and not script['touch'] and not script['part']
        return length, r.spans(script['inv']), r.spans(script['hit'])

    out = []
    for state in range(FIRST, JUMP):
        length, inv, hit = read(state)
        assert len(inv) == 1 and inv[0][0] == 0 and len(hit) == (state in (FIRST + 2, FIRST + 3))
        out.append(Option(length, inv[0][1] + 1, *((hit[0][0], hit[0][1] + 1) if hit else (0, 0))))
    for state in (JUMP, JUMP + 2):
        (off, inv, hit), (rise, *rest) = read(state), read(state + 1)
        assert inv == [(0, off - 1)] and not hit and rest == [[], []]
        out.append(Option(off - 1 + rise, off, 0, 0))  # The rise's first drawn frame is its 1.
    return out


def moves(iso):
    """Each fighter kind's options."""
    word = r.read_dol(iso)
    fighters = [r.Fighter(iso, word, kind) for kind in range(len(r.CAST))]
    return [options(fighter, fighters[POPO if kind == NANA else kind], word) for kind, fighter in enumerate(fighters)]


def table(rows):
    lines = []
    for kind, row in enumerate(rows):
        cells = ', '.join('{' + ', '.join(map(str, option if option.hit_end else option[:2])) + '}' for option in row)
        lines.append(f'    [FTKIND_{KINDS[kind]}] = {{{cells}}},\n')
    return ''.join(lines)


def markdown(rows):
    """A table for each speed, characters with the same frames on one row."""
    out = []
    for quick, title in ((1, 'Under 100%'), (0, 'From 100%')):
        same = {}
        for kind in sorted(set(range(len(rows))) - {NANA}, key=label):
            cells = []
            for option in rows[kind][quick::2]:
                cells.append(f'{option.open}' + (f', hits {option.hit}-{option.hit_end - 1}' if option.hit_end else '')
                             + f' / {option.frames}')
            same.setdefault(tuple(cells), []).append(label(kind))
        out += [f'| {title} | ' + ' | '.join(OPTIONS) + ' |', '|---' * 5 + '|']
        out += [f'| {", ".join(names)} | ' + ' | '.join(cells) + ' |' for cells, names in same.items()]
        out.append('')
    return '\n'.join(out).strip()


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
