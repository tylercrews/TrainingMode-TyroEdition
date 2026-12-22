"""Build the standalone Slippi Fox Up-B Fuse Gecko code with devkitPPC.

Run: python scripts/build_fox_up_b_fuse_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/fox-up-b-fuse"
BUILD = ROOT / "build/fox-up-b-fuse-gecko"
# The fighter GX callback's third instruction (stwu r1,-160(r1)), so the
# Invincibility Overlay and Stoplight codes keep their hooks on the first two.
HOOK = 0x80080E20


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Fox Up-B Fuse (Slippi NTSC 1.02) [Tyro]",
        "*Fox's up-B charge: green while he can be hit, magenta while its",
        "*fire can hit you, cyan while he's invincible, and a fuse over him",
        "*burning through the windows.",
        "*Any Fox, any match. Visual only."], "fox-up-b-fuse", None)


if __name__ == "__main__":
    build()
