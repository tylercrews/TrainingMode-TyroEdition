"""Print the Air Dodge Ledge Lines for every character from a vanilla Melee ISO.

For each character: how high over the ledge your feet have to be when you air
dodge to still grab it (the lower line), how high to air dodge and fast fall as
soon as you can and still grab it (the upper line), and how far out from the
ledge the lines go. The model is src/airdodge_ledge.h's, in single-precision
floats like the game; see that file for the rules. This reads:

- each character's EscapeAir: the frame its script sets command variable 0
  (gravity comes back) and its animation's length (the helpless fall starts on
  that frame), from Pl??.dat and Pl??AJ.dat. The script's commands are as long
  as the game's table at 0x803C0870 says (src/action_cues.c has the same table).
- the common attributes (gravity 0x5C, terminal velocity 0x60, aerial drift
  0x64 to 0x70, fast fall 0x74, the horizontal air speed limit 0x78) and the
  ledge-grab box (FtCollDesc 0x10 width, 0x14 y offset, 0x18 height).
- PlCo.dat's air dodge speed (0x338) and decay (0x33C).

The Gecko code reads the attributes live and keeps only the frames, as
src/airdodge_ledge.h's AirDodge_Frames; tests/test_airdodge_ledge_gecko.py
checks that table and the drawn lines against this.

Usage: python -I scripts/airdodge_ledge_lines.py [path/to/melee.iso] [--markdown]
"""
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]

# Internal kind (FTKIND_*), name, file. Nana and the bosses get no lines.
CHARACTERS = [
    (0, 'Mario', 'PlMr'), (1, 'Fox', 'PlFx'), (2, 'Captain Falcon', 'PlCa'), (3, 'Donkey Kong', 'PlDk'),
    (4, 'Kirby', 'PlKb'), (5, 'Bowser', 'PlKp'), (6, 'Link', 'PlLk'), (7, 'Sheik', 'PlSk'),
    (8, 'Ness', 'PlNs'), (9, 'Peach', 'PlPe'), (10, 'Ice Climbers', 'PlPp'), (12, 'Pikachu', 'PlPk'),
    (13, 'Samus', 'PlSs'), (14, 'Yoshi', 'PlYs'), (15, 'Jigglypuff', 'PlPr'), (16, 'Mewtwo', 'PlMt'),
    (17, 'Luigi', 'PlLg'), (18, 'Marth', 'PlMs'), (19, 'Zelda', 'PlZd'), (20, 'Young Link', 'PlCl'),
    (21, 'Dr. Mario', 'PlDr'), (22, 'Falco', 'PlFc'), (23, 'Pichu', 'PlPc'), (24, 'Game & Watch', 'PlGw'),
    (25, 'Ganondorf', 'PlGn'), (26, 'Roy', 'PlFe'),
]
# Words per command from opcode 10 on: the game's table at 0x803C0870.
COMMAND_WORDS = [5, 5, 1, 1, 1, 1, 1, 3, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3,
                 1, 1, 1, 7, 4, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 3, 2, 1, 4]
SET_VARIABLE = 19  # 0x4C: set command variable (word >> 24) & 3 to the low 24 bits
DOT_SPACING = 5.0  # AIRDODGE_DOT_SPACING


def f32(value):
    return struct.unpack('>f', struct.pack('>f', value))[0]


def read_file(iso, filename):
    iso.seek(0x424)
    offset, size = struct.unpack('>II', iso.read(8))
    iso.seek(offset)
    fst = iso.read(size)
    count = struct.unpack_from('>I', fst, 8)[0]
    names = fst[12 * count:]
    for i in range(1, count):
        name, file_offset, file_size = struct.unpack_from('>3I', fst, 12 * i)
        if names[name & 0xFFFFFF:].split(b'\0', 1)[0].decode() == filename:
            iso.seek(file_offset)
            return iso.read(file_size)
    raise SystemExit(filename + ' missing from ISO')


def archive(data):
    """A DAT's data section and its public roots by name."""
    _, size, relocs, publics, externs = struct.unpack_from('>5I', data)
    roots_at = 32 + size + 4 * relocs
    strings = roots_at + 8 * (publics + externs)
    roots = {}
    for i in range(publics):
        at, name = struct.unpack_from('>II', data, roots_at + i * 8)
        roots[data[strings + name:].split(b'\0', 1)[0].decode()] = at
    return data[32:32 + size], roots


def u32(body, at):
    return struct.unpack_from('>I', body, at)[0]


def gravity_frame(body, script):
    """The frame the script sets command variable 0, following its gotos and
    subroutines, or None if it never does."""
    frame, p, stack = 0, script, []
    for _ in range(1000):
        word = u32(body, p)
        op, value = word >> 26, word & 0x3FFFFFF
        if op == 0:
            return None
        if op == 1:
            frame += value
        elif op == 2:
            frame = value
        elif op == 5:
            stack.append(p + 8)
            p = u32(body, p + 4)
            continue
        elif op == 6:
            p = stack.pop()
            continue
        elif op == 7:
            p = u32(body, p + 4)
            continue
        elif op == SET_VARIABLE and (word >> 24) & 3 == 0:
            return frame
        p += 4 * (COMMAND_WORDS[op - 10] if op >= 10 else 1)
    raise ValueError('script runs on')


def escape_air(pl, aj):
    """(gravity frame, end frame) of the character's EscapeAir."""
    body, roots = archive(pl)
    ft = next(at for name, at in roots.items() if name.startswith('ftData'))
    table = u32(body, ft + 0x0C)
    for i in range(400):
        at = table + i * 0x18
        name = body[u32(body, at):].split(b'\0', 1)[0].decode('ascii', 'replace')
        if name.endswith('_EscapeAir_figatree'):
            anim_at, anim_size, script = u32(body, at + 4), u32(body, at + 8), u32(body, at + 0xC)
            anim, anim_roots = archive(aj[anim_at:anim_at + anim_size])
            tree = next(at for name, at in anim_roots.items() if name.endswith('figatree'))
            return gravity_frame(body, script), int(struct.unpack_from('>f', anim, tree + 8)[0])
    raise ValueError('no EscapeAir')


def attributes(pl):
    body, roots = archive(pl)
    ft = next(at for name, at in roots.items() if name.startswith('ftData'))
    common, coll = u32(body, ft), u32(body, ft + 0x44)
    a = struct.unpack_from('>8f', body, common + 0x5C)
    names = ('gravity', 'terminal', 'drift_mult', 'drift_base', 'drift_max', 'friction', 'fast_fall', 'limit')
    result = dict(zip(names, a))
    result['grab_width'], result['grab_y'], result['grab_height'] = struct.unpack_from('>3f', body, coll + 0x10)
    return result


def common_data(iso):
    body, roots = archive(read_file(iso, 'PlCo.dat'))
    common = u32(body, roots['ftLoadCommonData'])
    return struct.unpack_from('>2f', body, common + 0x338)


def drift(vel, accel, top, friction, limit):
    """AirDodge_Drift: a frame of holding all the way toward the stage."""
    if f32(vel + accel) > top:
        accel = -friction
        if f32(vel + accel) < top:
            accel = f32(top - vel)
        if f32(vel + accel) > limit:
            accel = f32(limit - vel)
    return f32(vel + accel)


def fall(vel, gravity, terminal):
    vel = f32(vel - gravity)
    return -terminal if vel < -terminal else vel


def lines(c, speed, decay, gravity_at, end):
    """AirDodgeLedge_Compute: (rise, fast fall rise, reach), relative to the ledge."""
    accel = f32(c['drift_mult'] + c['drift_base'])
    x, vx, y, vy, fast_y, fast_vy = 0.0, speed, 0.0, 0.0, 0.0, 0.0
    for frame in range(1, end):
        if frame < gravity_at:
            vx = f32(vx * decay)
        else:
            vy = fall(vy, c['gravity'], c['terminal'])
            fast_vy = -c['fast_fall'] if fast_vy < 0 else fall(fast_vy, c['gravity'], c['terminal'])
            vx = drift(vx, accel, c['drift_max'], c['friction'], c['limit'])
        x, y, fast_y = f32(x + vx), f32(y + vy), f32(fast_y + fast_vy)
    x = f32(x + drift(vx, accel, c['drift_max'], c['friction'], c['limit']))
    top = f32(c['grab_y'] + f32(c['grab_height'] * 0.5))
    return f32(-y - top), f32(-fast_y - top), f32(x + c['grab_width'])


def dot_gaps(reach):
    """AirDodge_DotGaps."""
    gaps = int(f32(reach / DOT_SPACING))
    if f32(gaps * DOT_SPACING) < reach:
        gaps += 1
    return max(gaps, 1)


def characters(path=ROOT / 'melee.iso'):
    """Every character's frames, attributes and lines, by internal kind."""
    with open(path, 'rb') as iso:
        speed, decay = common_data(iso)
        result = {}
        for kind, name, file in CHARACTERS:
            pl = read_file(iso, file + '.dat')
            gravity_at, end = escape_air(pl, read_file(iso, file + 'AJ.dat'))
            c = attributes(pl)
            c.update(kind=kind, name=name, gravity_frame=gravity_at, end_frame=end, speed=speed, decay=decay)
            c['rise'], c['fast_fall_rise'], c['reach'] = lines(c, speed, decay, gravity_at, end)
            result[kind] = c
        return result


def main():
    args = sys.argv[1:]
    markdown = '--markdown' in args
    args = [arg for arg in args if arg != '--markdown']
    found = characters(args[0] if args else ROOT / 'melee.iso')
    if markdown:
        print('| Character | Gravity back | Helpless fall | Box top | Air dodge line | Fast fall line | Reach |')
        print('| --- | --- | --- | --- | --- | --- | --- |')
    for c in found.values():
        top = c['grab_y'] + c['grab_height'] / 2
        if markdown:
            print(f"| {c['name']} | frame {c['gravity_frame']} | frame {c['end_frame']} | {top:.2f} | "
                  f"**{c['rise']:.2f}** | **{c['fast_fall_rise']:.2f}** | {c['reach']:.1f} |")
        else:
            print(f"{c['name']:15} gravity from frame {c['gravity_frame']}, helpless fall on {c['end_frame']}; "
                  f"box top {top:5.2f}; air dodge line {c['rise']:6.2f}, fast fall line {c['fast_fall_rise']:6.2f}, "
                  f"reach {c['reach']:5.1f}")


if __name__ == '__main__':
    main()
