"""Print src/aerial_frames.h's table: the frames each character's aerials can hit on, from a vanilla ISO.

Frame 1 is the frame the attack starts on: ftCo_AttackAir_EnterFromMsid advances the animation once as it
enters the state, so that's the animation's frame 1. The first and last of all its hitboxes, gaps included.
Nana's are Popo's.

Usage: python -I scripts/ledge_aerials.py [melee.iso]     (tests/test_ledgechase.py checks the header against it)
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recovery_windows as windows  # noqa: E402

NAMES = ['AttackAirN', 'AttackAirF', 'AttackAirLw', 'AttackAirB', 'AttackAirHi']  # The order of CPU_AIR_ATTACKS.
KINDS = 27  # Mario to Roy, by internal kind.


def table(iso):
    """[(character, [(first, last) for each of NAMES])], by internal kind."""
    word, out = windows.read_dol(iso), []
    cast = dict(windows.CAST.items() if isinstance(windows.CAST, dict) else enumerate(windows.CAST))
    for kind in range(KINDS):
        if not cast.get(kind) or not cast[kind][0]:
            out.append((None, None))
            continue
        fighter = windows.Fighter(iso, word, kind)
        row = []
        for name in NAMES:
            hits = set()
            for action, (action_name, _, script) in enumerate(fighter.actions):
                if action_name == name and script:
                    found = fighter.windows(action)
                    hits = found['hit'] if found else set()
                    break
            row.append((min(hits), max(hits)) if hits else (0, 0))
        out.append((cast[kind][1], row if any(last for _, last in row) else None))  # Nana's file has no scripts.
    return out


def rows(iso):
    found = table(iso)
    popo = next(row for name, row in found if name and 'Popo' in name or name == 'Ice Climbers')
    return [f'    {{{", ".join("{%d, %d}" % span for span in row or popo)}}}, // {name or "Nana"}' for name, row in found]


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'melee.iso'
    with open(path, 'rb') as iso:
        print('\n'.join(rows(iso)))
