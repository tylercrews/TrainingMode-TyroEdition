"""Build the Recovery Sweetspots Gecko codes: one for whoever's on screen, and one for each of the 26 characters.

Run: python scripts/build_recovery_sweetspots_gecko.py [--write]

The on-screen code is C (overlay.c), and draws with src/recovery_spots.h as Training Mode does. The per-character
ones hold their shapes as points, for up-b-overlay.inc to draw, which makes each a fraction of that one's size.
--write records those first: it draws every character with src/recovery_spots.h as PowerPC, with their grab box and
special attributes from melee.iso (tests/test_recovery_spots.py's Machine, which needs unicorn in build/test-deps),
and writes what comes out to slippi-gecko-codes/recovery-sweetspots/*.asm. So they're always what Training Mode
draws. Fox's and Falco's also get their Landing Line (scripts/upb_overlay_numbers.py), the platform edge cancels
(src/edge_cancels.h) and the kill line. Run it with --write after scripts/edge_cancels.py --write,
scripts/recovery_spots.py --write or a change to how anything's drawn. Without it, only devkitPPC is needed.
"""
from collections import namedtuple
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402
import gecko_versions  # noqa: E402

FOLDER = ROOT / 'slippi-gecko-codes/recovery-sweetspots'
GCT = ROOT / 'build/recovery-sweetspots.gct'
BUILD = ROOT / 'build/recovery-sweetspots-gecko'
ALL_HOOK = 0x80036DD8  # loadFile_PdPm.dat, first instruction (mflr r0); only StartMelee calls it.
SHADE_ROWS = 2  # up-b-overlay.inc's: yours, then an opponent's (Recovery_Shades' order).
SHAPES = {0xA8: 'GX_LINES', 0xB0: 'GX_LINESTRIP', 0xB8: 'GX_POINTS', 0x80: 'GX_QUADS'}

# Text file, name, internal kind, hook, the instruction it replaces. Every hook runs once per match, isn't a branch
# and has no float register or compare live across it. The first 17 are StartMelee's, which the Up-B Overlay codes
# these replaced had, so an old one left on can't draw over its new one. The last 9 are InitalizeCamera's, which only
# StartMelee calls (8016E7B8): its prologue but its first instruction, then one of its epilogue.
Code = namedtuple('Code', 'slug name kind hook original')
CODES = [Code(*row) for row in [
    ('fox', 'Fox', 1, 0x8016E898, 'lis r3, -32697'),
    ('falco', 'Falco', 22, 0x8016E89C, 'addi r3, r3, -18784'),
    ('marth', 'Marth', 18, 0x8016E8A0, 'lwz r12, 9472(r3)'),
    ('sheik', 'Sheik', 7, 0x8016E8A4, 'cmplwi r12, 0'),
    ('falcon', 'Captain Falcon', 2, 0x8016E8CC, 'cmplwi r12, 0'),
    ('peach', 'Peach', 9, 0x8016E908, 'rlwinm. r0, r0, 29, 31, 31'),
    ('pikachu', 'Pikachu', 12, 0x8016E91C, 'lwz r0, 36(r1)'),
    ('samus', 'Samus', 13, 0x8016E920, 'lwz r31, 28(r1)'),
    ('luigi', 'Luigi', 17, 0x8016E924, 'lwz r30, 24(r1)'),
    ('mario', 'Mario', 0, 0x8016E928, 'addi r1, r1, 32'),
    ('drmario', 'Dr. Mario', 21, 0x8016E92C, 'mtlr r0'),
    ('ganondorf', 'Ganondorf', 25, 0x8016E80C, 'cmpwi r3, 0'),
    ('mewtwo', 'Mewtwo', 16, 0x8016E804, 'addi r30, r3, -18784'),
    ('zelda', 'Zelda', 19, 0x8016E800, 'lis r3, -32697'),
    ('roy', 'Roy', 26, 0x8016E7F8, 'li r4, 0'),
    ('pichu', 'Pichu', 23, 0x8016E7F4, 'lhz r3, 14(r31)'),
    ('kirby', 'Kirby', 4, 0x8016E7EC, 'li r3, 64'),
    ('dk', 'Donkey Kong', 3, 0x8003068C, 'li r3, 16'),
    ('bowser', 'Bowser', 5, 0x80030690, 'stw r0, 4(r1)'),
    ('link', 'Link', 6, 0x80030694, 'li r4, 18'),
    ('younglink', 'Young Link', 20, 0x80030698, 'li r5, 0'),
    ('ness', 'Ness', 8, 0x8003069C, 'stwu r1, -24(r1)'),
    ('gameandwatch', 'Mr. Game & Watch', 24, 0x800306A0, 'stw r31, 20(r1)'),
    ('iceclimbers', 'Ice Climbers', 10, 0x800306A4, 'stw r30, 16(r1)'),
    ('yoshi', 'Yoshi', 14, 0x800306A8, 'stw r29, 12(r1)'),
    ('jigglypuff', 'Jigglypuff', 15, 0x80030718, 'lwz r31, 20(r1)'),
]]
# What the marks look like: Recovery_Shades' blues in src/recovery_spots.h, yours.
MARKS = [('46BEFFFF', 'Thick bar', 'side-B'), ('9BB4FFFF', 'Dotted', 'double jump, and where its height line goes at the ledge'), ('50FFFFFF', 'Dashed', 'air dodge'),
         ('BEE1FFFF', 'Upright line', 'grapple'), ('0096C8FF', 'Two thin lines', 'down-B, mashed')]
UP_B = '4682FFFF'
SPACIES = 'fox', 'falco'  # Who src/edge_cancels.h has marks for, and who gets a kill line.
YOSHIS, LEGAL = 8, 32  # The stage Fox has an arrow of his own on, and one with nothing extra (external IDs).
LANDING = {'fox': 'PlFx.dat', 'falco': 'PlFc.dat'}


def asm_path(code):
    return FOLDER / f'{code.name} Recovery Sweetspots.asm'


def landing(slug):
    """Fox's or Falco's Landing Line, as (shape, width, color, points)."""
    import upb_overlay_numbers as numbers
    with open(ROOT / 'melee.iso', 'rb') as iso:
        ecb = next(c[4] for c in numbers.CHARACTERS if c[0] == slug)
        n = numbers.numbers(slug, numbers.read_file(iso, LANDING[slug]), ecb, numbers.stick(*numbers.deadzones(iso)))
    return [(shape, width, color, points) for shape, width, color, points, _ in numbers.landing_shapes(n)]


def edge_machine():
    """tests/test_edge_cancels.py's Machine, which draws with src/edge_cancels.h."""
    sys.path.insert(0, str(ROOT / 'tests'))
    import test_recovery_spots as probe
    elf = probe.ELF
    import test_edge_cancels as edges  # It points probe.ELF at its own.
    BUILD.mkdir(parents=True, exist_ok=True)
    probe.ELF = BUILD / 'edge-cancels.elf'
    try:
        probe.build('tests/edge_cancels_probe.c')
        return edges.Machine()
    finally:
        probe.ELF = elf


def platforms(machine, kind, shades):
    """What src/edge_cancels.h draws at a platform's right edge, as recorded()'s shapes. shades turns one of your
    colors into its tuple."""
    machine.stage([(-400, 0, 0, 0)])  # Its right edge is at 0, 0, and is drawn after its left one.
    batches = machine.edges(kind)
    shapes = []
    for vertices, shape, width, _ in batches[len(batches) // 2:]:
        color, = {c for *_, c in vertices}
        shapes.append((SHAPES[shape], width, shades[color], [(x, y) for x, y, _ in vertices]))
    return shapes


def recorded():
    """{slug: ([(shape, width, color, points)], the same at a platform's right edge, and the ones only on Yoshi's
    Story)}: what src/recovery_spots.h draws at the right ledge, and src/edge_cancels.h on the platforms. A color is one RGBA word, or a tuple of the ones in
    your shades and then an opponent's."""
    sys.path.insert(0, str(ROOT / 'tests'))
    import test_recovery_spots as probe
    probe.build()
    machine, edges, found = probe.Machine(), edge_machine(), {}
    shade = lambda row, move: machine.fn('TestShade', row, move) & 0xFFFFFFFF  # noqa: E731
    of = {shade(0, move): tuple(shade(row, move) for row in range(SHADE_ROWS)) for move in range(probe.RING)}

    def drawn(code, stage):
        shapes = []
        for batches in zip(*(machine.draw(code.kind, shades=row, stage=stage) for row in range(SHADE_ROWS)), strict=True):
            vertices, shape, width, _ = batches[0]
            points = [(x, y) for x, y, _ in vertices]
            assert all([(x, y) for x, y, _ in b[0]] == points for b in batches)
            colors = tuple(color for b in batches for color in {c for *_, c in b[0]})
            assert len(colors) == SHADE_ROWS, 'each batch is one color'
            shapes.append((SHAPES[shape], width, colors[0] if len(set(colors)) == 1 else colors, points))
        return shapes
    for code in CODES:
        shapes, yoshis = drawn(code, LEGAL), drawn(code, YOSHIS)
        assert yoshis[:len(shapes)] == shapes, 'what is only on one stage is drawn last'
        found[code.slug] = ((landing(code.slug) if code.slug in LANDING else []) + shapes,
                            platforms(edges, code.kind, of) if code.slug in SPACIES else [], yoshis[len(shapes):])
    return found


def kill_line(code):
    """The kill line's two rows of Xs from src/recovery_spots.h: (size, step, how far over the blast zone, width) each."""
    text = (ROOT / 'src/recovery_spots.h').read_text(encoding='utf-8')
    number = lambda name: float(re.search(rf'#define {name} ([\d.]+)', text).group(1))
    row = lambda name, up: (number(name), number(f'{name}_STEP'), up, int(number(f'{name}_WIDTH')))
    return row('KILL_BIG', 0), row('KILL_TINY', number(f'SINK_{code.slug.upper()}') + number('KILL_MARGIN') - number('KILL_TINY'))


def points(shapes, shades, yoshis=()):
    """Shape records for up-b-overlay.inc, with their closing zero word. The ones for just Yoshi's Story go last."""
    lines = []
    for n, (shape, width, color, points) in enumerate([*shapes, *yoshis]):
        if n == len(shapes):
            lines += ["    # The rest are only on Yoshi's Story: the up-B that rides its wall.", f'    only_on {YOSHIS}']
        assert 0 < len(points) < 256 and 0 < width < 256 or shape == 'GX_QUADS'
        if isinstance(color, tuple):
            lines.append(f'    shaded {shape}, {width}, {len(points)}, {shades.index(color)}')
        else:
            lines.append(f'    shape {shape}, {width}, {len(points)}, 0x{color:08X}')
        lines += [f'    point {x + 0:.4f}, {y + 0:.4f}'.replace('-0.0000', '0.0000') for x, y in points]
    return lines + ['    .long 0                          # end']


def asm(code, recording):
    shapes, platform, yoshis = recording
    shades = list(dict.fromkeys(color for _, _, color, _ in shapes + yoshis + platform if isinstance(color, tuple)))
    lines = [
        f'    # To be inserted at {code.hook:08x}',
        f'    # {code.name} Recovery Sweetspots for vanilla NTSC 1.02 Melee / Slippi: where to',
        '    # start every recovery from, at both ledges, while they\'re in the match on a',
        '    # legal stage. scripts/build_recovery_sweetspots_gecko.py --write recorded the',
        '    # shapes from src/recovery_spots.h.',
        '',
        f'    .set FIGHTER_KIND, {code.kind}',
        '    .set BEHIND, 1',
        f'    .set SHADES, {len(shades)}',
        *(['    .set PLATFORMS, 1'] if platform else []),
        *(['    .set ONLY_ON, 1'] if yoshis else []),
        '',
        '    # The shades they\'re drawn in: yours, then an opponent\'s.',
        '    .macro whose_shades',
        *('    .long ' + ', '.join(f'0x{shade[row]:08X}' for shade in shades) for row in range(SHADE_ROWS)),
        '    .endm',
        '',
        '    # Points are (out from the right ledge, up from it); the left ledge',
        '    # mirrors them.',
        '    .macro character_data',
    ]
    lines += [*points(shapes, shades, yoshis), '    .endm']
    if code.slug in SPACIES:
        up_b = next(n for n, shade in enumerate(shades) if f'{shade[0]:08X}' == UP_B)
        lines += ['', "    # Xs where it's too late to up-B, over the bottom blast zone, in this one of the",
                  '    # shades: big ones, then a row of tiny ones along the line over them.',
                  f'    .set KILL_LINE, {up_b}', '    .macro kill_line_data']
        for size, step, up, width in kill_line(code):
            lines += [f'    .float {size}, {step}, {(step - size) / 2:.4f}, {up:.4f}', f'    .long {width}']
        lines += ['    .endm']
    if platform:
        lines += ['', '    # Platform edge cancels (src/edge_cancels.h): out from a platform\'s right', '    # edge, up from it.',
                  '    .macro platform_data', *points(platform, shades), '    .endm']
    lines += [
        '',
        '    .macro original_instruction',
        f'    {code.original}',
        '    .endm',
        '',
        '    .include "../up-b-overlay/up-b-overlay.inc"',
    ]
    return '\n'.join(lines) + '\n'


def description(code):
    text = asm_path(code).read_text(encoding='utf-8')
    colors = re.search(r'whose_shades\n    \.long (.*)', text).group(1).replace('0x', '').split(', ')
    marks = []
    if UP_B in colors:
        ring = re.search(rf'shaded GX_LINESTRIP, \d+, \d+, {colors.index(UP_B)}\n', text)
        marks.append(('Ring' if ring else 'Dot and line') + ': up-B')
    marks += [f'{look}: {move}' for value, look, move in MARKS if value in colors]
    if code.slug in LANDING:
        marks.append('Pink: the lowest up-B that lands on the stage')
        marks += ['Arrow: the farthest up-B, and its angle', 'Xs: up-B there and you die',
                  'Triangle by a platform: side-B from in it to slide off the edge']
    if 'only_on' in text:
        marks.append("Arrow by Yoshi's wall: the up-B from the bottom that rides it to the ledge")
    lines, line = [], ''
    for mark in marks:
        if len(line) + len(mark) > 74:
            lines.append(line)
            line = ''
        line += (' ' if line else '*') + mark + '.'
    return [f"*Where to start {code.name}'s recoveries from to grab the ledge, in", "*blue if they're yours (or a teammate's) and red if an opponent's.", *lines, line,
            '*Legal stages, while this character is in the match. Visual only.']


def build_characters():
    """Assemble the folder with bin/hgecko, and write one paste-able text file per code."""
    from build_upb_overlay_gecko import assemble
    by_hook = {c.hook: c for c in CODES}
    built = set()
    for hook, words in assemble(FOLDER, GCT):
        code = by_hook[hook]
        lines = [f'${code.name} Recovery Sweetspots (Slippi NTSC 1.02)', *description(code)]
        lines += [f'{a:08X} {b:08X}' for a, b in zip(words[::2], words[1::2])]
        filename = f'{code.slug}-recovery-sweetspots.txt'
        version = gecko_versions.write(FOLDER / filename, lines)
        print(f'wrote {filename} v{version} ({4 * len(words):,} bytes at {hook:08X})')
        built.add(hook)
    assert built == set(by_hook), 'expected one code per character'


def build_all():
    build_code(FOLDER, BUILD, ALL_HOOK, [
        '$Recovery Sweetspots On Screen (Slippi NTSC 1.02) [Tyro]',
        '*Where to start every recovery from to grab the ledge, for everyone in',
        "*the match: blue for yours and red for your opponents'.",
        '*Ring, or dot and line: up-B. Thick bar: side-B. Dotted: double jump,',
        '*and where its height line goes at the ledge.',
        '*Dashed: air dodge. Upright line: grapple. Two thin lines: down-B, mashed.',
        "*Fox and Falco: an arrow is the farthest up-B and its angle, Xs are where",
        '*up-B kills them, and a triangle is a side-B that slides off a platform.',
        "*Fox's arrow by Yoshi's wall is the up-B from the bottom that rides it up.",
        '*Legal stages. Visual only.'],
        'on-screen-recovery-sweetspots', None)


def main():
    if '--write' in sys.argv:
        for slug, shapes in recorded().items():
            code = next(c for c in CODES if c.slug == slug)
            asm_path(code).write_bytes(asm(code, shapes).encode('utf-8'))
        print(f'wrote {len(CODES)} files in {FOLDER.relative_to(ROOT)}')
    build_characters()
    build_all()


if __name__ == '__main__':
    main()
