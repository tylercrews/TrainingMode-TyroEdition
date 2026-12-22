"""Build the standalone Slippi Double Jump Ledge Sweetspot Gecko code with devkitPPC.

Run: python scripts/build_double_jump_ledge_sweetspot_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
The lines come from src/dj_sweetspot.h (its tables from scripts/dj_sweetspot.py),
which Training Mode's DJ Sweetspot (You) draws with too.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/double-jump-ledge-sweetspot"
BUILD = ROOT / "build/double-jump-ledge-sweetspot-gecko"
HOOK = 0x801A1134  # InitializePause, first instruction (mflr r0); only StartMelee calls it.


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Double Jump Ledge Sweetspot (Slippi NTSC 1.02) [Tyro]",
        "*A light red dotted line under each ledge, for your character:",
        "*double jump so the rings at your feet land on it, and you grab",
        "*the ledge at the jump's peak, without sticking your head up.",
        "*It goes as far as you can drift to the ledge from. The short line at",
        "*the ledge is where your Double Jump Height line should be as you",
        "*jump. Online, just yours."],
        "double-jump-ledge-sweetspot", None)


if __name__ == "__main__":
    build()
