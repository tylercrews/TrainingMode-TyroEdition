"""Print, and with --write regenerate, the Double Jump Height Gecko code's numbers.

From a vanilla ISO, for the whole cast, how high the next jump in the air peaks
above where the fighter is now, the same heights Grabs-ercise's and Target
Practice's Double Jump Height use (src/jump_lines.h):

- Everyone but Fox and Falco: the top of the character at its double jump's
  peak (scripts/jump_tops.py, JumpTops' third column). Kirby and Jigglypuff get
  one for each of their five jumps in the air (MultiJumpTops).
- Fox and Falco: a laser shot at the double jump's peak, the jump's rise
  (laser_heights.rise of the full hop's speed times air_jump_v_multiplier) plus
  the aerial laser's height over TopN (laser_heights.Fighter.constants()).
- Samus (T11): a super missile shot there, the same rise plus her cannon's
  height over TopN (scripts/samus_missile.py).

And how wide each line is (T12): as far each way as the jump drifts out by its
peak (scripts/jump_reach.py, src/jump_lines.h's JumpReach and MultiJumpReach, to
the 4 places they're printed to), with its dots fitted to its ends as
src/peak_dashes.h's PeakFit and PeakFitted fit them (tests/peak_dashes.py's
mirror, in single precision), worked out here so the code only steps through
them.

Usage: python -I scripts/double_jump_height.py [path/to/melee.iso] [--write]
       --write rewrites slippi-gecko-codes/double-jump-height/Double Jump Height.asm.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import importlib.util  # noqa: E402
import jump_reach  # noqa: E402
import jump_tops  # noqa: E402
import laser_heights  # noqa: E402
import samus_missile  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
# src/peak_dashes.h's fitting, as the events' tests mirror it.
_spec = importlib.util.spec_from_file_location('peak_dashes', ROOT / 'tests/peak_dashes.py')
peak_dashes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(peak_dashes)
FOLDER = ROOT / 'slippi-gecko-codes/double-jump-height'
ASM = FOLDER / 'Double Jump Height.asm'
# StartMelee's free instructions are all taken (see the hop peak lines README), so the
# hook is in zz_0171ad4, a small function StartMelee calls near its end (8016E8E4) and
# nothing else calls: its second instruction, lis r3,0x8047, unconditional and not a
# branch, with no float register live across it. Slippi's codes don't touch the function.
HOOK, ORIGINAL = 0x80171AD8, 'lis r3, 0x8047'
LASERS = {1: 'Fox', 22: 'Falco'}


def heights(iso):
    """([the line over the feet for each kind, Mario to Roy], {kind: [each jump in the air]},
    {kind: (rise, shot)} for Fox and Falco, the shot their laser's height over TopN, and Samus,
    her super missile's, (reaches): each kind's double jump's drift by its peak, and
    {Kirby and Jigglypuff: their five's}, as src/jump_lines.h holds them)."""
    tops, multi = jump_tops.measure(iso)
    lines = [tops[kind][2] for kind in range(len(jump_tops.CAST))]
    lasers = {}
    for kind, name in LASERS.items():
        fighter = laser_heights.Fighter(iso, name)
        a = fighter.attr
        rise = laser_heights.rise(a['jump_v'] * a['air_jump_mult'], a['gravity'])
        lasers[kind] = (rise, fighter.constants()['air'])
        lines[kind] = rise + lasers[kind][1]
    missile = samus_missile.missile(iso)
    lasers[samus_missile.SAMUS] = (missile['dj_rise'], missile['cannon'])
    lines[samus_missile.SAMUS] = missile['double']
    reach, multis = jump_reach.measure(iso)
    held = lambda v: peak_dashes.f32(float(f'{v:.4f}'))  # As the C table holds it.
    return lines, multi, lasers, ([held(v) for v in reach], {k: [held(v) for v in vs] for k, vs in multis.items()})


def span(reach, jump):
    """A line's span_data entry, for a jump that drifts `reach` out by its peak in jump `jump`'s
    dots (PeakDots): (reach, space, apart, gaps, group), its dots fitted to a line twice
    `reach` long (PeakFit), or, with no room for a gap, one group stretched over it
    (PeakStretch). The dots' length is always PEAK_DOT."""
    pattern = peak_dashes.JUMP_DOTS[jump]
    dash, _, group, apart = (*pattern, 1, 0.0)[:4]
    total = peak_dashes.f32(reach * 2)
    gaps, space = peak_dashes.fit(total, pattern)
    if not gaps:
        stretched, apart, group = peak_dashes.stretch(total, pattern)
        assert stretched == dash, 'a dot stretched over the line'
    return reach, space, apart, gaps, group


def shot(kind):
    """What a (rise, shot) kind shoots at the double jump's peak."""
    return 'missile' if kind == samus_missile.SAMUS else 'laser'


def asm(lines, multi, lasers, reaches):
    out = [
        f'    # To be inserted at {HOOK:08x}',
        '    # Double Jump Height for vanilla NTSC 1.02 Melee / Slippi, for the whole cast.',
        '    # While your fighter can jump in the air, a dotted red line where its',
        '    # next jump in the air peaks from where it is now, as far each way as it',
        '    # drifts by then; once it jumps, that line holds there in dark red until',
        "    # it lands, grabs the ledge or dies. Kirby's and Jigglypuff's next jump's",
        '    # line stays live beside the last one they used, sparser each jump.',
        '    # Written by scripts/double_jump_height.py from the ISO; the code is',
        '    # double-jump-height.inc.',
        '',
        '    # The line over the feet, by internal kind: the top of the character at its',
        "    # double jump's peak, or for Fox and Falco a laser shot there and for Samus a",
        "    # super missile; then Kirby's and Jigglypuff's for each of their five jumps in",
        "    # the air.",
        '    .macro height_data',
    ]
    for kind, value in enumerate(lines):
        note = jump_tops.NAMES[kind]
        if kind in lasers:
            rise, height = lasers[kind]
            note += f': rise {rise:.4f}, {shot(kind)} {height:.4f} over TopN'
        elif kind in multi:
            note += ': its first jump in the air'
        elif kind == jump_tops.NANA:
            note += ": Popo's"
        out.append(f'    .float {value:.6f}'.ljust(36) + f'# {note}')
    for kind in (jump_tops.KIRBY, jump_tops.JIGGLYPUFF):
        out.append('    .float ' + ', '.join(f'{v:.6f}' for v in multi[kind]) + f'  # {jump_tops.NAMES[kind]}')
    out += [
        '    .endm',
        '',
        "    # Each line's span (T12): how far each way its jump drifts out by its peak, then",
        "    # its dots fitted to a line twice that long: their groups' spacing, the dots'",
        '    # spacing in a group, how many gaps and how many dots in each group. Each',
        "    # kind's double jump (Kirby's and Jigglypuff's first in the air), then Kirby's",
        "    # and Jigglypuff's five.",
        '    .macro span_data',
    ]
    reach, multis = reaches
    entries = [(jump_tops.NAMES[kind], span(r, 0)) for kind, r in enumerate(reach)]
    entries += [(f'{jump_tops.NAMES[kind]} {jump + 1}', span(r, jump))
                for kind in (jump_tops.KIRBY, jump_tops.JIGGLYPUFF) for jump, r in enumerate(multis[kind])]
    for name, (r, space, apart, gaps, group) in entries:
        out.append(f'    .float {r:.9g}, {space:.9g}, {apart:.9g}'.ljust(44) + f'# {name}')
        out.append(f'    .short {gaps}, {group}')
    out += [
        '    .endm',
        '',
        '    .macro original_instruction',
        f'    {ORIGINAL}',
        '    .endm',
        '',
        '    .include "double-jump-height.inc"',
    ]
    return '\n'.join(out) + '\n'


def main():
    args = [arg for arg in sys.argv[1:] if arg != '--write']
    path = args[0] if args else str(ROOT / 'melee.iso')
    with open(path, 'rb') as iso:
        lines, multi, lasers, reaches = heights(iso)
    for kind, value in enumerate(lines):
        extra = ''
        if kind in lasers:
            extra = f' (rise {lasers[kind][0]:.4f} + {shot(kind)} {lasers[kind][1]:.4f})'
        elif kind in multi:
            extra = ' (' + ', '.join(f'{v:.4f}' for v in multi[kind]) + ')'
        print(f'{jump_tops.NAMES[kind]}: {value:.4f}{extra}')
    if '--write' in sys.argv:
        ASM.parent.mkdir(exist_ok=True)
        ASM.write_text(asm(lines, multi, lasers, reaches), newline='\n')
        print(f'wrote {ASM.name}')


if __name__ == '__main__':
    main()
