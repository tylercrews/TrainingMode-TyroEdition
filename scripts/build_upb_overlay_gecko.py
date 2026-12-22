"""Build the Up-B Overlay B0XX Gecko codes, one for each character that aims
their up-B. (The guides without a B0XX are the Recovery Sweetspots codes',
scripts/build_recovery_sweetspots_gecko.py.)

Assembles slippi-gecko-codes/up-b-overlay with bin/hgecko (which needs
devkitPPC and DEVKITPPC set), then writes one paste-able text file per code.
scripts/upb_overlay_numbers.py --write regenerates the .asm files first, when
the shapes change.

Usage: python -I scripts/build_upb_overlay_gecko.py
"""
import importlib.util
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gecko_versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'slippi-gecko-codes/up-b-overlay'
GCT = ROOT / 'build/up-b-overlay.gct'
_spec = importlib.util.spec_from_file_location('upb_overlay_numbers', ROOT / 'scripts/upb_overlay_numbers.py')
numbers = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(numbers)
NOTE = 'Legal stages, while this character is in the match. Visual only.'


def description(code):
    if code.slug in numbers.SPACIES:
        return 'Up-B from a dot with its B0XX angle (white: no modifier, blue: Mod X or Y).'
    return 'Up-B from a dot with its B0XX angle (white: no modifier, blue: Mod X or Y + B, dim: no B).'


def assemble(folder, gct):
    """Every .asm in the folder with bin/hgecko: [(hook, the C2 code's words, its header included)]."""
    tool = {'win32': 'hgecko.exe', 'darwin': 'hgecko_macos_arm64'}.get(sys.platform, 'hgecko')
    gct.parent.mkdir(exist_ok=True)
    subprocess.run([str(ROOT / 'bin' / tool), '-q', str(folder), str(gct)], check=True)
    data = gct.read_bytes()
    assert data[:8] == bytes.fromhex('00D0C0DE00D0C0DE') and data[-8:] == bytes.fromhex('F000000000000000')
    at, codes = 8, []
    while at < len(data) - 8:
        first, count = struct.unpack_from('>II', data, at)
        assert first >> 24 == 0xC2, f'unexpected code type {first:08X}'
        words = struct.unpack_from(f'>{2 + count * 2}I', data, at)
        codes.append((0x80000000 | (first & 0x1FFFFFF), words))
        at += 4 * len(words)
    return codes


def main():
    by_hook, built = {c.hook: c for c in numbers.CODES}, set()
    for hook, words in assemble(FOLDER, GCT):
        code = by_hook[hook]
        filename = f'{code.key}-up-b-overlay.txt'
        lines = [f'${numbers.title(code)} (Slippi NTSC 1.02)', '*' + description(code), '*' + NOTE]
        lines += [f'{a:08X} {b:08X}' for a, b in zip(words[::2], words[1::2])]
        version = gecko_versions.write(FOLDER / filename, lines)
        print(f'wrote {filename} v{version} ({len(words) // 2 - 1} lines at {hook:08X})')
        built.add(hook)
    assert built == set(by_hook), 'expected one code per character'


if __name__ == '__main__':
    main()
