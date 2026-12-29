"""Build the Widescreen 16:9 Zoomed Out and Recovery Zoom Gecko codes with devkitPPC.

Run: python -I scripts/build_widescreen_zoomed_out_gecko.py
Each is Slippi's own Widescreen 16:9 code, unchanged, plus two hooks. To change
how far they zoom out, or add another, change CODES. Recovery Zoom's zoom is C
(slippi-gecko-codes/widescreen-recovery-zoom/overlay.c), in place of zoom.S, and
RECOVERY_CODES are its versions. Camera View Tyro Customized Widescreen Zoom is the same, from
slippi-gecko-codes/camera-view-tyro-customized-widescreen-zoom, with CUSTOM_CODES.
"""
from pathlib import Path
import math
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_actionable_gecko import c2, run  # noqa: E402
from build_invincibility_gecko import build_code  # noqa: E402
import gecko_versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'slippi-gecko-codes/widescreen-zoomed-out'
BUILD = ROOT / 'build/widescreen-zoomed-out-gecko'
# How much more of the stage shows, in percent, both across and up and down: its text file.
# 35% was the first, so it keeps the plain name, and its version with it.
CODES = {25: 'widescreen-zoomed-out-25.txt', 35: 'widescreen-zoomed-out.txt', 50: 'widescreen-zoomed-out-50.txt',
         65: 'widescreen-zoomed-out-65.txt', 75: 'widescreen-zoomed-out-75.txt', 100: 'widescreen-zoomed-out-100.txt'}
FOV = 30.0  # Most stages' FOV in degrees, where the percent is exact.
RECOVERY = ROOT / 'slippi-gecko-codes/widescreen-recovery-zoom'
# How much more each Recovery Zoom shows while everyone's on the stage.
RECOVERY_CODES = {0: 'widescreen-recovery-zoom-0.txt', 10: 'widescreen-recovery-zoom-10.txt', 20: 'widescreen-recovery-zoom.txt'}
CUSTOM = ROOT / 'slippi-gecko-codes/camera-view-tyro-customized-widescreen-zoom'
CUSTOM_CODES = {percent: f'camera-view-tyro-customized-widescreen-zoom-{percent}.txt' for percent in (0, 10, 20)}
HOOKS = [('zoom', 0x8002A74C), ('onett-range', 0x80030828)]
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


def description(percent):
    return [f'$Widescreen 16:9 Zoomed Out ({percent}%) (Slippi NTSC 1.02)'
            ' [Dan Salvato, mirrorbender, Achilles1515, UnclePunch, Tyro]',
            f"*Slippi's Widescreen 16:9, zoomed out to show {percent}% more in every direction.",
            '*Use it instead of Widescreen 16:9. Set Aspect Ratio to "Force 16:9" in Graphics.',
            '*Visual only: only the camera the game draws with changes.']


def fov_scale(percent, fov=FOV):
    """What to multiply the FOV by to see percent more: what's visible goes with its half angle's tangent."""
    half = math.radians(fov / 2)
    return math.atan((1 + percent / 100) * math.tan(half)) / half


def assemble(name, percent):
    """A hook's code, with ZOOM filled in (gas has no float symbols)."""
    stem = BUILD / f'{name}-{percent}'
    source = (FOLDER / f'{name}.S').read_text().replace('.float  ZOOM', f'.float  {fov_scale(percent):.9f}')
    stem.with_suffix('.S').write_text(source)
    run('as', '-mregnames', '-mgekko', '-o', stem.with_suffix('.o'), stem.with_suffix('.S'))
    run('objcopy', '-O', 'binary', '-j', '.text', stem.with_suffix('.o'), stem.with_suffix('.bin'))
    return stem.with_suffix('.bin').read_bytes()


def build_custom(percent, text):
    build_c(CUSTOM, percent, text, [
        f'$Camera View Tyro Customized Widescreen Zoom ({percent}%) (Slippi NTSC 1.02)'
        ' [Dan Salvato, mirrorbender, Achilles1515, UnclePunch, Tyro]',
        "*Slippi's Widescreen 16:9" + (f', zoomed out {percent}%.' if percent else '.'),
        '*Shows the space around the ledge, the bottom corner when someone\'s further off,',
        '*and the top of the screen when someone\'s up high.'])


def build_recovery(percent, text):
    build_c(RECOVERY, percent, text, [
             f'$Widescreen 16:9 Recovery Zoom ({percent}%) (Slippi NTSC 1.02)'
             ' [Dan Salvato, mirrorbender, Achilles1515, UnclePunch, Tyro]',
             *([f"*Slippi's Widescreen 16:9, zoomed out to show {percent}% more in every direction,",
                "*and further while anyone's offstage or up high, to show the blast zones by them."] if percent else
               ["*Slippi's Widescreen 16:9, zoomed out only while anyone's offstage or up high,",
                '*to show the blast zones by them.'])])


def build_c(folder, percent, text, lines):
    """A code whose zoom is C: its folder's overlay.c, with the rest of the Zoomed Out codes'."""
    lines = [*lines,
             '*Use it instead of Widescreen 16:9. Set Aspect Ratio to "Force 16:9" in Graphics.',
             '*Visual only: only the camera the game draws with changes.']
    onett = c2(HOOKS[1][1], assemble(HOOKS[1][0], 35))
    build_code(folder, BUILD / f'{folder.name}-{percent}', HOOKS[0][1],
               lines + SLIPPI_WIDESCREEN + [f'{a:08X} {b:08X}' for a, b in struct.iter_unpack('>II', onett)],
               Path(text).stem, None, [f'PERCENT={percent}'])
    (folder / text).with_suffix('.gct').unlink()  # build_code's has only the zoom in it.


def main():
    BUILD.mkdir(parents=True, exist_ok=True)
    for percent, text in CODES.items():
        code = b''.join(c2(hook, assemble(name, percent)) for name, hook in HOOKS)
        lines = SLIPPI_WIDESCREEN + [f'{a:08X} {b:08X}' for a, b in struct.iter_unpack('>II', code)]
        version = gecko_versions.write(FOLDER / text, description(percent) + lines)
        print(f'wrote {text} v{version} ({len(lines)} lines, FOV x{fov_scale(percent):.6f})')
    for percent, text in RECOVERY_CODES.items():
        build_recovery(percent, text)
    for percent, text in CUSTOM_CODES.items():
        build_custom(percent, text)


if __name__ == '__main__':
    main()
