"""Build the Widescreen 16:9 Zoomed Out Gecko code with devkitPPC.

Run: python -I scripts/build_widescreen_zoomed_out_gecko.py
It's Slippi's own Widescreen 16:9 code, unchanged, plus two hooks. To change
how far it zooms out, change PERCENT.
"""
from pathlib import Path
import math
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_actionable_gecko import c2, run  # noqa: E402
import gecko_versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'slippi-gecko-codes/widescreen-zoomed-out'
BUILD = ROOT / 'build/widescreen-zoomed-out-gecko'
TEXT = 'widescreen-zoomed-out.txt'
PERCENT = 10  # How much more of the stage shows, both across and up and down.
FOV = 30.0  # The match camera's FOV in degrees, where PERCENT is exact.
HOOKS = [('zoom', 0x8002A74C), ('onett-range', 0x80030828)]
LINES = [f'$Widescreen 16:9 Zoomed Out ({PERCENT}%) (Slippi NTSC 1.02)'
         ' [Dan Salvato, mirrorbender, Achilles1515, UnclePunch, Tyro]',
         f"*Slippi's Widescreen 16:9, zoomed out to show {PERCENT}% more in every direction.",
         '*Use it instead of Widescreen 16:9. Set Aspect Ratio to "Force 16:9" in Graphics.',
         '*Visual only: only the camera the game draws with changes.']
# "Optional: Widescreen 16:9" from Slippi Dolphin's Sys/GameSettings/GALE01r2.ini.
SLIPPI_WIDESCREEN = """\
043BB05C 3EB00000
C236A4A8 00000007
38600001 986DAFE0
C03F0034 4800001D
7C6802A6 C0430000
C0630004 EC2100B2
EC211824 48000010
4E800021 43A00000
435B0000 00000000
044DDB58 3E4CCCCD
04086B24 60000000
04030C7C 38000064
04030C88 3800021C
044DDB30 3F666666
044DDB34 BF666666
044DDB2C C3660000
044DDB28 43660000
044DDB4C 3D916873
C22FCFC4 00000004
48000011 7C6802A6
C0030000 4800000C
4E800021 40DC7AE1
60000000 00000000
044DDB84 3E89FEFA""".splitlines()


def fov_scale(percent=PERCENT, fov=FOV):
    """What to multiply the FOV by to see percent more: what's visible goes with its half angle's tangent."""
    half = math.radians(fov / 2)
    return math.atan((1 + percent / 100) * math.tan(half)) / half


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    code = b''
    for name, hook in HOOKS:
        run('as', '-mregnames', '-mgekko', '-o', BUILD / f'{name}.o', write_source(name))
        run('objcopy', '-O', 'binary', '-j', '.text', BUILD / f'{name}.o', BUILD / f'{name}.bin')
        code += c2(hook, (BUILD / f'{name}.bin').read_bytes())
    lines = LINES + SLIPPI_WIDESCREEN + [f'{a:08X} {b:08X}' for a, b in struct.iter_unpack('>II', code)]
    version = gecko_versions.write(FOLDER / TEXT, lines)
    print(f'wrote {TEXT} v{version} ({len(lines) - len(LINES)} lines, FOV x{fov_scale():.6f})')


def write_source(name):
    """The hook's source with ZOOM filled in (gas has no float symbols)."""
    path = BUILD / f'{name}.S'
    path.write_text((FOLDER / f'{name}.S').read_text().replace('.float  ZOOM', f'.float  {fov_scale():.9f}'))
    return path


if __name__ == '__main__':
    main()
