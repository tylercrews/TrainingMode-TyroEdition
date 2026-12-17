"""Print, and with --write regenerate, the Whole Cast Hop Peak Lines Gecko code's numbers.

From a vanilla ISO, for the whole cast, a short hop's and a full hop's line above
the floor jumped from, the same heights Grabs-ercise's Hop Peak Lines use
(src/jump_lines.h's JumpLines_Measure):

- Everyone but Fox and Falco: the top of the character at the hop's peak
  (scripts/jump_tops.py, JumpTops' first two columns).
- Fox and Falco: the highest laser each hop can shoot (scripts/hop_peak_lines.py's
  peaks, laser_heights.peak_laser), as their own Hop Peak Lines codes draw.
- Samus (T11): a super missile from each hop's apex (scripts/samus_missile.py).

And the highest double jump's line above the floor (JumpLines.highest): from a full
hop's apex (its first frame rises the whole speed, then laser_heights.rise), the top
of the character in its double jump (JumpTops' third column, Kirby's and
Jigglypuff's first jump in the air), or for Fox and Falco the double jump's rise and
the laser (hop_peak_lines.peaks), and for Samus the rise and her missile. Kirby and
Jigglypuff get one for each of their five jumps in the air, each from the last one's
apex (its speed's laser_heights.rise above where it started) to the top of the
character in the next (MultiJumpTops).

And how far each line reaches past its floor's ends (T12): each hop's past every floor's, its
drift by its peak (scripts/jump_reach.py's hop, the events' JumpLines.reach), and each highest
line's past the highest floor's, a full hop's drift and then each jump's in the air
(jump_reach.highest, the events' JumpLines.highest_reach), so Kirby's and Jigglypuff's go
wider with each jump, a V.

And each legal stage's platform lines, main floor height and main floor ends, the Fox and
Falco codes' (hop_peak_lines.stage_numbers).

Usage: python -I scripts/whole_cast_hop_peak_lines.py [path/to/melee.iso] [--write]
       --write rewrites slippi-gecko-codes/whole-cast-hop-peak-lines/tables.h.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hop_peak_lines  # noqa: E402
import jump_reach  # noqa: E402
import jump_tops  # noqa: E402
import laser_heights  # noqa: E402
import samus_missile  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'slippi-gecko-codes/whole-cast-hop-peak-lines'
TABLES = FOLDER / 'tables.h'
LASERS = {1: 'Fox', 22: 'Falco'}


def apex(attr):
    """A full hop's apex above the floor: its first frame rises the whole speed, then gravity
    before each move (src/jump_lines.h's FullHopApex)."""
    return attr['jump_v'] + laser_heights.rise(attr['jump_v'], attr['gravity'])


def multi_lines(attr, tops):
    """Kirby's or Jigglypuff's five jumps in the air one after another from a full hop's
    apex, each from the last one's: the top of the character in each, above the floor
    (src/jump_lines.h's JumpLines_Measure)."""
    at, lines = apex(attr), []
    for top, speed in zip(tops, attr['multi']):
        lines.append(at + top)
        at += laser_heights.rise(speed, attr['gravity'])
    return lines


def numbers(iso):
    """([(short hop, full hop, highest double jump) for each kind, Mario to Roy], {kind: peaks}
    for Fox and Falco, hop_peak_lines.stage_numbers, [Kirby's, Jigglypuff's] five highest jumps
    in the air, {kind: samus_missile.missile} for Samus, and how far those lines go past their
    floors' ends: ([(short hop, full hop, highest double jump) for each kind], [Kirby's,
    Jigglypuff's] five highest jumps in the air)."""
    attrs = {}
    tops, multi = jump_tops.measure(iso, attrs)
    heights = [(*tops[kind][:2], apex(attrs[kind]) + tops[kind][2]) for kind in range(len(jump_tops.CAST))]
    lasers = {}
    for kind, name in LASERS.items():
        lasers[kind] = hop_peak_lines.peaks(iso, name)
        heights[kind] = (lasers[kind]['short'], lasers[kind]['full'], lasers[kind]['highest'])
    missiles = {samus_missile.SAMUS: samus_missile.missile(iso)}
    for kind, n in missiles.items():
        heights[kind] = (n['short'], n['full'], n['highest'])
    multis = [multi_lines(attrs[kind], multi[kind]) for kind in MULTI]
    hops = {}
    reach, multi_reach = jump_reach.highest(iso, hops)
    reaches = ([(*hops[kind], reach[kind]) for kind in range(len(heights))], [multi_reach[kind] for kind in MULTI])
    return heights, lasers, hop_peak_lines.stage_numbers(iso), multis, missiles, reaches


MULTI = (jump_tops.KIRBY, jump_tops.JIGGLYPUFF)


def header(heights, lasers, stages, multis, missiles, reaches):
    out = [
        '/* Whole Cast Hop Peak Lines\' numbers, written by scripts/whole_cast_hop_peak_lines.py',
        ' * from a vanilla ISO: rerun it with --write rather than editing this.',
        ' *',
        ' * Each kind\'s short hop and full hop line above the floor it hops from, Mario to',
        ' * Roy: the top of the character at the hop\'s peak (scripts/jump_tops.py, the events\'',
        ' * JumpTops), or for Fox and Falco the highest laser the hop can shoot (as their own',
        ' * Hop Peak Lines codes), and for Samus a super missile from the hop\'s apex. Then the',
        ' * highest double jump\'s: from the full hop\'s apex, the top of the character in its',
        ' * double jump, or Fox\'s and Falco\'s laser, or Samus\'s missile. Then',
        ' * Kirby\'s and Jigglypuff\'s for each of their five jumps in the air, each from the',
        ' * last one\'s apex, the first the same as their highest double jump. Then how far',
        ' * each of those lines goes past its floor\'s ends (T12): the short hop\'s and the full',
        ' * hop\'s past each floor\'s, their drift by their peak (the events\' JumpLines.reach),',
        ' * and the highest ones past the highest floor\'s, a full hop\'s drift and then each',
        ' * jump\'s in the air by its peak (scripts/jump_reach.py, the events\'',
        ' * JumpLines.highest_reach). Then each legal stage: its external ID, its platform lines',
        ' * (NO_LINE: none), the main floor\'s height at x = 0 and its ends (its solid floor',
        ' * lines\', in the base layout). */',
        f'#define HOP_KINDS {len(heights)}',
        f'#define MULTI_JUMPS {jump_tops.MULTI_JUMPS}',
        f'#define PLATFORMS {hop_peak_lines.PLATFORMS}',
        f'#define NO_LINE 0x{hop_peak_lines.NO_LINE:02X}',
        '',
        'static const float hop_heights[HOP_KINDS][3] = {',
    ]
    for kind, (short, full, highest) in enumerate(heights):
        note = jump_tops.NAMES[kind]
        if kind in lasers:
            n = lasers[kind]
            note += f": lasers, B on frames {n['hop_press']} and {n['jump_press']}"
        elif kind in missiles:
            note += f": super missiles, {missiles[kind]['cannon']:.4f} over TopN"
        elif kind == jump_tops.NANA:
            note += ": Popo's"
        out.append(f'    {{{short:.6f}f, {full:.6f}f, {highest:.6f}f}},'.ljust(46) + f'/* {note} */')
    out += [
        '};',
        'static const float multi_heights[2][MULTI_JUMPS] = {',
    ]
    for kind, lines in zip(MULTI, multis):
        out.append('    {' + ', '.join(f'{line:.6f}f' for line in lines) + f'}}, /* {jump_tops.NAMES[kind]} */')
    reach, multi_reach = reaches
    out += [
        '};',
        'static const float hop_reaches[HOP_KINDS][3] = {',
    ]
    for kind, (short, full, highest) in enumerate(reach):
        out.append(f'    {{{short:.6f}f, {full:.6f}f, {highest:.6f}f}},'.ljust(46) + f'/* {jump_tops.NAMES[kind]} */')
    out += [
        '};',
        'static const float multi_reaches[2][MULTI_JUMPS] = {',
    ]
    for kind, lines in zip(MULTI, multi_reach):
        out.append('    {' + ', '.join(f'{d:.6f}f' for d in lines) + f'}}, /* {jump_tops.NAMES[kind]} */')
    out += [
        '};',
        '',
        'typedef struct HopStage {',
        '    unsigned char id, lines[PLATFORMS];',
        '    float main, left, right;',
        '} HopStage;',
        'static const HopStage hop_stages[] = {',
    ]
    for stage_id, name, platforms, main, left, right in stages:
        ids = ', '.join(f'0x{i:02X}' for i in platforms + [hop_peak_lines.NO_LINE] * (hop_peak_lines.PLATFORMS - len(platforms)))
        out.append(f'    {{{stage_id}, {{{ids}}}, {main:.6f}f, {left:.6f}f, {right:.6f}f}},'.ljust(68) + f'/* {name} */')
    out.append('};')
    return '\n'.join(out) + '\n'


def main():
    args = [arg for arg in sys.argv[1:] if arg != '--write']
    path = args[0] if args else str(ROOT / 'melee.iso')
    with open(path, 'rb') as iso:
        heights, lasers, stages, multis, missiles, reaches = numbers(iso)
    for kind, (short, full, highest) in enumerate(heights):
        extra = ' (lasers)' if kind in lasers else ' (super missiles)' if kind in missiles else ''
        if kind in MULTI:
            extra = ', each jump in the air ' + ', '.join(f'{line:.4f}' for line in multis[MULTI.index(kind)])
        reach = reaches[1][MULTI.index(kind)] if kind in MULTI else [reaches[0][kind][2]]
        print(f'{jump_tops.NAMES[kind]}: short hop {short:.4f}, full hop {full:.4f}, '
              f'highest double jump {highest:.4f}{extra}; past each floor\'s ends '
              f'{reaches[0][kind][0]:.4f} and {reaches[0][kind][1]:.4f}, past the highest floor\'s '
              + ', '.join(f'{d:.4f}' for d in reach))
    if '--write' in sys.argv:
        TABLES.parent.mkdir(exist_ok=True)
        TABLES.write_text(header(heights, lasers, stages, multis, missiles, reaches), newline='\n')
        print(f'wrote {TABLES.name}')


if __name__ == '__main__':
    main()
