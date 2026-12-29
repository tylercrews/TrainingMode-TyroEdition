"""Make replays recorded with Tyro's older overlay codes play back, by writing fixed copies. Yours are never changed.

python scripts/fix_replays.py REPLAY_OR_FOLDER... [--out FOLDER]

Slippi saves the Gecko codes into each replay as they are in memory, and playback runs them from somewhere else. Until
T14 the overlay codes had already pointed their data at where they were in the match by then, so playback froze or
crashed partway through. This points it back to how the codes come, which is all that's wrong. The copies go in a
"Fixed" folder beside each replay, or in FOLDER. Replays that don't need it are skipped.
"""
from pathlib import Path
import argparse
import struct

LIST = 0x8065CC88  # Where Slippi's netplay puts the codes in a match, the same in every one.
SPLIT, GECKO = 0x10, 0x3D  # The event the list is split up in, and what it says it holds.
RAW = b'raw[$U#l'


def split(codes):
    """[((kind, address), code)] of a list of codes."""
    found, at = [], 0
    while at + 8 <= len(codes):
        first, second = struct.unpack_from('>II', codes, at)
        kind = first >> 24
        end = at + 8 + (8 * second if kind in (0xC2, 0xC3) else (second + 7) // 8 * 8 if kind in (6, 7) else 0)
        found.append(((kind, 0x80000000 | first & 0x1FFFFFF), codes[at:end]))
        at = end
    return found


def table(code):
    """Where one of Tyro's C codes keeps its pointers: (whether they're set, the table's place, how many, where the first
    of those is), from its body on. None for any other code. entry.S has it right after its branches."""
    body, at = code[8:], 0
    while at < 16 and body[at:at + 1] == b'\x48':
        at += 4
    if not at or at + 12 > len(body):
        return None
    done, place, count = struct.unpack_from('>3I', body, at)
    if not 0 < count < 4000 or not place + 4 * count <= len(body) <= place + 4 * count + 12:
        return None
    return done, place, count, at


def put_back(codes):
    """The list with every code's pointers as they come, and how many codes needed it."""
    fixed, at, count = [], LIST, 0
    for (kind, _), code in split(codes):
        found = table(code) if kind == 0xC2 else None
        if found and found[0] == 1:  # Newer ones have their address there, and don't need it.
            body = bytearray(code)
            for place in struct.unpack_from(f'>{found[2]}I', code, 8 + found[1]):
                pointer = struct.unpack_from('>I', code, 8 + place)[0] - (at + 8)
                if not 0 <= pointer <= len(code):
                    raise ValueError('its codes were somewhere else in memory')
                struct.pack_into('>I', body, 8 + place, pointer)
            struct.pack_into('>I', body, 8 + found[3], 0)
            code, count = bytes(body), count + 1
        fixed.append(code)
        at += len(code)
    return b''.join(fixed), count


def fix(replay):
    """A replay's bytes with its codes put back, and how many needed it. Nothing else changes, sizes included."""
    data = bytearray(replay)
    start = data.index(RAW) + len(RAW) + 4
    length, = struct.unpack_from('>I', data, start - 4)
    if data[start] != 0x35:
        raise ValueError('not a replay')
    sizes = {data[start + 2 + i]: struct.unpack_from('>H', data, start + 3 + i)[0] for i in range(0, data[start + 1] - 1, 3)}
    at, parts = start + 1 + data[start + 1], []
    end = min(len(data), start + length) if length else len(data)  # 0 if the game didn't finish.
    while at < end and data[at] in sizes:
        if data[at] == SPLIT and data[at + 515] == GECKO:
            parts.append((at + 1, struct.unpack_from('>H', data, at + 513)[0]))
        at += 1 + sizes[data[at]]
    codes, count = put_back(b''.join(bytes(data[at:at + size]) for at, size in parts))
    done = 0
    for at, size in parts:
        data[at:at + size] = codes[done:done + size]
        done += size
    return bytes(data), count


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('replays', nargs='+', type=Path)
    parser.add_argument('--out', type=Path)
    options = parser.parse_args()
    made = skipped = 0
    for given in options.replays:
        for path in sorted(given.rglob('*.slp')) if given.is_dir() else [given]:
            if path.parent.name == 'Fixed':
                continue
            try:
                data, count = fix(path.read_bytes())
            except (ValueError, IndexError, struct.error) as why:
                print(f'{path.name}: skipped, {why}')
                skipped += 1
                continue
            if not count:
                skipped += 1
                continue
            folder = options.out or path.parent / 'Fixed'
            folder.mkdir(parents=True, exist_ok=True)
            copy = folder / path.name
            if copy.exists() and copy.samefile(path):
                raise SystemExit('--out has to be another folder')
            copy.write_bytes(data)
            made += 1
    print(f'{made} fixed, {skipped} skipped')


if __name__ == '__main__':
    main()
