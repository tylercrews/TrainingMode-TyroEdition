"""When each character's smash attacks hit and when they can act again, from a vanilla Melee ISO.

Prints src/smash_timing.h's table, smash_moves. --write puts it in the header, and --markdown
prints docs/SMASH-ATTACK-TIMING.md's table.

Each row is an action state that's a smash attack: its frames, up to the first one its script lets it
be interrupted on (IASA) or the end of its animation, and the frames its hitboxes are out. The walk of
the scripts is scripts/recovery_windows.py's. Hits with gaps under GAP frames are one window, as in
src/recovery_punish.h.

The states are the ones the game's own code uses (ftCo_AttackS4.c, ftCo_AttackHi4.c, ftCo_AttackLw4.c
and ftattacks4combo.c in the Melee decomp):

- 60, 63 and 64 are everyone's forward, up and down smash. Aiming a forward smash up or down is 58,
  59, 61 or 62, and Smash_Now reads those as 60, since they all have its timing (checked here).
- Ness, Peach and Mr. Game & Watch have forward smashes of their own, and Ness has all three.
  His yo-yo's charge and release are states of their own that carry on from its animation frame.
- Link's and Young Link's second forward smash is one, too.
- Nana's animations are Popo's, with scripts of her own.

Usage: python -I scripts/smash_timing.py [path/to/melee.iso] [--write | --markdown]
"""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recovery_windows as r  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / 'src/smash_timing.h'
START, END = '    /* scripts/smash_timing.py --write */\n', '    /* end */\n'
GAP, HITS = 4, 3  # RECOVERY_GAP and SMASH_HITS.
FORWARD, UP, DOWN = 60, 63, 64
ANGLED = (58, 59, 61, 62)
NAMES = {FORWARD: 'Forward', UP: 'Up', DOWN: 'Down'}
POPO, NANA = 10, 11
KINDS = ['MARIO', 'FOX', 'FALCON', 'DK', 'KIRBY', 'BOWSER', 'LINK', 'SHEIK', 'NESS', 'PEACH', 'POPO', 'NANA',
         'PIKACHU', 'SAMUS', 'YOSHI', 'JIGGLYPUFF', 'MEWTWO', 'LUIGI', 'MARTH', 'ZELDA', 'YOUNGLINK', 'DRMARIO',
         'FALCO', 'PICHU', 'GAW', 'GANONDORF', 'ROY']
# A character's own states: {the everyone's state they replace: [states]}, and Links' second hit.
OWN = {8: {FORWARD: [341], UP: [342, 343, 344], DOWN: [345, 346, 347]}, 9: {FORWARD: [349, 350, 351]},
       24: {FORWARD: [346]}}
SECOND = {6: 341, 20: 341}
# Ness's yo-yo states carry on from his smash's own animation frame, so they're its timing.
CARRIED = {(8, 343): 342, (8, 344): 342, (8, 346): 345, (8, 347): 345}


def merged(frames):
    """The hit frames as (start, end) windows, the end past the last frame."""
    out = []
    for first, last in r.spans(frames):
        if out and first - out[-1][1] < GAP:
            out[-1][1] = last + 1
        else:
            out.append([first, last + 1])
    return [tuple(w) for w in out]


def timing(windows, length):
    """(frames, hit windows) of a state."""
    frames = windows['iasa'] if windows['iasa'] is not None else length
    hits = merged(windows['hit'])
    assert hits and len(hits) <= HITS and hits[-1][1] <= frames
    assert not windows['grab'] and not windows['touch']
    # The only whole-body invulnerability is while they hit, which wins over it.
    assert all(any(a <= n < b for a, b in hits) for n in windows['inv'])
    return frames, hits


def moves(iso):
    """[(state, kind, name, frames, hit windows)] in the header's order."""
    word, out = r.read_dol(iso), []
    fighters = [r.Fighter(iso, word, kind) for kind in range(len(r.CAST))]

    def read(kind, action):
        fighter, animated = fighters[kind], fighters[POPO if kind == NANA else kind]
        length = animated.length(action)
        assert length, f'{fighter.name} has no animation for action {action}'
        return timing(r.walk(fighter.body, fighter.actions[action][2], length), length)

    for kind, fighter in enumerate(fighters):
        for common in (FORWARD, UP, DOWN):
            states = OWN.get(kind, {}).get(common, [common])
            for state in states:
                source = CARRIED.get((kind, state), state)
                action = r.Fighter.common(word, source) if source < r.FIRST_SPECIAL else fighter.states[source]
                out.append((state, kind, NAMES[common], *read(kind, action)))
            if states == [FORWARD] and kind != NANA:
                for angled in ANGLED:
                    action = r.Fighter.common(word, angled)
                    if fighter.length(action):
                        assert read(kind, action) == out[-1][3:], f'{fighter.name} angled {angled}'
        if kind in SECOND:
            state = SECOND[kind]
            out.append((state, kind, 'Forward, second hit', *read(kind, fighter.states[state])))
    return out


def table(rows):
    lines = []
    for state, kind, _, frames, hits in rows:
        windows = ', '.join(f'{{{a}, {b}}}' for a, b in hits)
        lines.append(f'    {{{state}, FTKIND_{KINDS[kind]}, {frames}, {{{windows}}}}},\n')
    return ''.join(lines)


def markdown(rows):
    """Everyone's frames, states with the same timing once. Nana is with Popo."""
    seen, by_name = set(), {}
    for state, kind, name, frames, hits in rows:
        if kind == NANA or (kind, name) in seen:
            continue
        seen.add((kind, name))
        text = ', '.join(f'{a}-{b - 1}' if b - 1 > a else str(a) for a, b in hits)
        by_name.setdefault(kind, {})[name] = (text, frames)
    lines = ['| Character | Forward hits | Acts | Up hits | Acts | Down hits | Acts |', '|---|---|---|---|---|---|---|']
    for kind, row in sorted(by_name.items(), key=lambda item: label(item[0])):
        cells = [cell for name in ('Forward', 'Up', 'Down') for cell in row[name]]
        lines.append(f'| {label(kind)} | ' + ' | '.join(str(c) for c in cells) + ' |')
        if 'Forward, second hit' in row:
            text, frames = row['Forward, second hit']
            lines.append(f'| {label(kind)}, second forward smash | {text} | {frames} | | | | |')
    return '\n'.join(lines)


def label(kind):
    return 'Ice Climbers' if kind == POPO else r.CAST[kind][1]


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
