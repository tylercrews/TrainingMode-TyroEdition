"""Build the standalone Slippi Fox Upthrow Fuse Gecko code with devkitPPC.

Run: python scripts/build_fox_upthrow_fuse_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/fox-upthrow-fuse"
BUILD = ROOT / "build/fox-upthrow-fuse-gecko"
# The fighter GX callback's seventh instruction (lwz r30,44(r3)). The other
# codes that draw on a fighter have the first six.
HOOK = 0x80080E30


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Fox Upthrow Fuse (Slippi NTSC 1.02) [Tyro]",
        "*A fuse under Fox during his up throw that burns down to the",
        "*first frame he can act, so you know when to jump. The last 4",
        "*frames are yellow. Heavier characters make it longer.",
        "*Any Fox, any match. Visual only."], "fox-upthrow-fuse", None)


if __name__ == "__main__":
    build()
