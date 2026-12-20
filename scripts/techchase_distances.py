"""Write src/techchase_distances_data.h, the table the global Techchase Distances overlay draws
from (src/techchase_distances.h): how far each character's tech rolls and getup rolls go, and
where its getup attacks hit. Everything comes from the ISO's animations and scripts, with the
game's own movement (the Melee decomp's names):

- The tech rolls (PassiveStandF, PassiveStandB) and the getup rolls (DownFowardU, DownBackU,
  DownFowardD, DownBackD: Melee spells it Foward) are root motion: their physics (ft_80085030)
  sets the ground speed to TransN's change that frame, times the model scale, so a roll goes
  TransN's whole change along the floor. Forward is the way the fighter faces (a tech's stick
  with the facing is PassiveStandF, ftCo_80098928; the getup's, ftCo_Down_CheckInput). The
  collision (ft_80084104, EnvironmentCollision_StopAtLedge) stops each one at the floor's end.
  Tech in place (Passive), the getup stand and the getup attack don't move.
- The getup attacks (DownAttackU face up, DownAttackD face down) are each hitbox's sphere on
  every frame it's out: a script event at frame F fires on the move's frame F + 1, posed at the
  animation's frame F, and a box stays out through the frame the script ends it (as
  boost_grab_reach.py's grabs). Its center is its offset in its bone's world matrix (TopN's
  carries the model scale) and its radius the script's size. Forward and up are from the
  fighter's feet, facing right. Each run of frames with a box out is one hit: the first is
  drawn bright and the later ones faint, so the side the first one reaches is the side that
  hits first (Mewtwo's is one long hit, both sides at once).
- A missed tech's bounce (DownBoundU, DownBoundD) has a script event (0x64) that the game calls
  airborne from (1) and back on the ground at (0). The knockback slide slows by the common
  knockback decay on those frames instead of by the ground friction (fighter.c), so the
  overlay's slide (TCD_Slide) takes them from here: the first frame airborne and the first
  back on the ground.

Distances are in Melee units, each a size (the overlay mirrors them by the facing).

Usage: python -I scripts/techchase_distances.py [path/to/melee.iso] [--markdown]
       Without --markdown it writes the header; with it, it prints docs/TECHCHASE-DISTANCES.md's
       table.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fighter_move_data as f  # noqa: E402
import threat_ranges as tr  # noqa: E402
import boost_grab_reach as bg  # noqa: E402

jt = tr.jt
r = tr.r
NAMES, POPO, NANA = jt.NAMES, jt.POPO, jt.NANA
HITBOX, REMOVE, TERMINATE_ALL, AIRBORNE = 11, 15, 16, 25  # Script opcodes 0x2C, 0x3C, 0x40 and 0x64.
UNIT = 64  # The spheres' fixed point, TCD_UNIT: 1/64 of a Melee unit.
TCD_FAINT = 8  # A sphere's flag past its hitbox id: a later hit's.
HEADER = Path(__file__).resolve().parents[1] / 'src/techchase_distances_data.h'
FACES = ('U', 'D')  # Face up, face down.


def distance(ft, move):
    """How far a root motion action moves, as a size: TransN's z change times the model scale."""
    frames, curves, root = ft.anim(move)
    assert root, move + ' is not root motion'
    z = curves.get((ft.transn, 7))
    return abs(r(r(z[-1] * r(ft.scale)) - r(z[0] * r(ft.scale)))) if z else 0.0


def spheres(ft, move):
    """[(script frame, hitbox id, forward, up, radius)] for every frame each hitbox is out."""
    events = {}
    for frame, op, w in bg.script_events(ft, move):
        events.setdefault(frame, []).append((op, w))
    out, live = [], {}
    for frame in range(ft.frames(move) + 1):
        for op, w in events.get(frame, []):
            if op == HITBOX:
                assert (w[0] >> 9) & 3 == 0, 'common bone ids are not followed'
                offset = (bg.s16(w[1] & 0xFFFF), bg.s16(w[2] >> 16), bg.s16(w[2] & 0xFFFF))
                live[(w[0] >> 23) & 7] = ((w[0] >> 11) & 0x7F, r((w[1] >> 16) * bg.SCRIPT_UNITS),
                                          tuple(r(v * bg.SCRIPT_UNITS) for v in offset))
            elif op == TERMINATE_ALL:
                live = {}
            elif op == REMOVE:
                live.pop(w[0] & 0xFF, None)
        if not live:
            continue
        world = ft.world(move, frame)
        for hid, (bone, radius, off) in sorted(live.items()):
            m = world[ft.part_joint[bone]]
            z, y = (m[i][0] * off[0] + m[i][1] * off[1] + m[i][2] * off[2] + m[i][3] for i in (2, 1))
            out.append((frame, hid, z, y, radius))
    return out


def airborne(ft, move):
    """(first, end): the script frames a move calls the fighter airborne, from first to before
    end, or (0, 0)."""
    first = end = None
    for frame, op, w in bg.script_events(ft, move):
        if op == AIRBORNE:
            if w[0] & 1:
                first = frame
            elif first is not None:
                end = frame
    assert (first is None) == (end is None) and (end is None or first < end), move
    return (first, end) if first is not None else (0, 0)


def hits(samples):
    """The runs of script frames with a box out: [(first, last)]."""
    out = []
    for frame in sorted({s[0] for s in samples}):
        if out and frame == out[-1][1] + 1:
            out[-1][1] = frame
        else:
            out.append([frame, frame])
    return [tuple(h) for h in out]


def side(samples, hit):
    """'front', 'back' or 'both': which side a hit (first, last) reaches. A side counts if its
    spheres reach at least half as far out as the other side's (a body box near the middle
    doesn't)."""
    out = [max(z + radius for frame, _, z, _, radius in samples if hit[0] <= frame <= hit[1]),
           max(radius - z for frame, _, z, _, radius in samples if hit[0] <= frame <= hit[1])]
    return 'front' if out[1] < out[0] / 2 else 'back' if out[0] < out[1] / 2 else 'both'


def order(samples):
    """Each hit's side in turn, like 'back, then front'."""
    return ', then '.join(side(samples, hit) for hit in hits(samples))


def measure(iso):
    """{kind: row} for every character a player can pick; Nana's is Popo's."""
    co = f.archive(f.read_file(iso, 'PlCo.dat'))
    out = {}
    for kind, prefix in enumerate(jt.CAST):
        if prefix is None:
            continue
        ft = tr.Fighter(iso, prefix, kind, co)
        out[kind] = {
            'tech': (distance(ft, 'PassiveStandF'), distance(ft, 'PassiveStandB')),
            'getup': tuple((distance(ft, 'DownFoward' + face), distance(ft, 'DownBack' + face)) for face in FACES),
            'attack': tuple(spheres(ft, 'DownAttack' + face) for face in FACES),
            'bound_air': tuple(airborne(ft, 'DownBound' + face) for face in FACES),
        }
    out[NANA] = out[POPO]
    return out


def fixed(v):
    return int(round(v * UNIT))


def header(rows):
    """The header's text: TCD_Spheres, every character's getup attack spheres, face up then face
    down, each hitbox's frames in order; then TCD_Chars, by kind."""
    spheres_out, starts, count = [], {}, 0
    for kind in range(len(jt.CAST)):
        if kind == NANA:
            continue
        starts[kind] = []
        for face, samples in zip(FACES, rows[kind]['attack']):
            first = hits(samples)[0]
            starts[kind].append((count, len(samples)))
            spheres_out.append(f'    /* {NAMES[kind]}, face {"up" if face == "U" else "down"}: {order(samples)}. */')
            for frame, hid, z, y, radius in sorted(samples, key=lambda s: (s[1], s[0])):
                faint = 0 if first[0] <= frame <= first[1] else TCD_FAINT
                spheres_out.append(f'    {{{fixed(z)}, {fixed(y)}, {fixed(radius)}, {frame}, {hid | faint}}},')
                count += 1
    lines = ["/* Techchase Distances' table (techchase_distances.h): generated by",
             ' * scripts/techchase_distances.py from melee.iso. Rerun it instead of editing. */',
             '#ifndef TM_TECHCHASE_DISTANCES_DATA_H', '#define TM_TECHCHASE_DISTANCES_DATA_H', '',
             f'static const TCDSphere TCD_Spheres[{count}] = {{'] + spheres_out
    lines += ['};', '', 'static const TCDChar TCD_Chars[FTKIND_ROY + 1] = {']
    for kind in range(len(jt.CAST)):
        row = rows[kind]
        tech = ', '.join(tr.c_float(v) for v in row['tech'])
        getup = ', '.join('{' + ', '.join(tr.c_float(v) for v in pair) + '}' for pair in row['getup'])
        spans = ', '.join(f'{{{start}, {n}}}' for start, n in starts[POPO if kind == NANA else kind])
        air = ', '.join(f'{{{a}, {b}}}' for a, b in row['bound_air'])
        lines.append(f'    {{{{{tech}}}, {{{getup}}}, {{{spans}}}, {{{air}}}}}, // {NAMES[kind]}')
    lines += ['};', '', '#endif', '']
    return '\n'.join(lines)


def markdown(rows):
    out = ['| Character | Tech roll forward / back | Getup roll face up | Getup roll face down '
           '| Getup attack face up | Getup attack face down |',
           '| --- | --- | --- | --- | --- | --- |']

    def attack(samples):
        spans = ', '.join(f'{a + 1}' + (f'-{b + 1}' if b > a else '') for a, b in hits(samples))
        return f'{order(samples)} (frames {spans})'
    for kind in sorted(rows):
        if kind == NANA:
            continue
        row = rows[kind]
        name = 'Ice Climbers' if kind == POPO else NAMES[kind]
        cells = ['{:.1f} / {:.1f}'.format(*row['tech'])] + ['{:.1f} / {:.1f}'.format(*pair) for pair in row['getup']]
        cells += [attack(samples) for samples in row['attack']]
        out.append(f'| {name} | ' + ' | '.join(cells) + ' |')
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    with open(args[0] if args else 'melee.iso', 'rb') as iso:
        rows = measure(iso)
    if '--markdown' in sys.argv:
        print('\n'.join(markdown(rows)))
        return
    HEADER.write_text(header(rows), encoding='utf-8', newline='\n')
    print(f'wrote {HEADER}')


if __name__ == '__main__':
    main()
