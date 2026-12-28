"""Build the standalone Slippi Edge Cancel Overlay Gecko code with devkitPPC.

Run: python scripts/build_edge_cancel_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
The lines come from src/edge_cancel_overlay.h, which Edge Cancel Training and
the global Edge Cancel Overlay share.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/edge-cancel-overlay"
BUILD = ROOT / "build/edge-cancel-overlay-gecko"
HOOK = 0x800222A4  # Loads LbRf.dat, first instruction (mflr r0); only StartMelee calls it.


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Edge Cancel Overlay (Slippi NTSC 1.02) [Tyro]",
        "*Where to land by each edge to slide off it and skip the",
        "*landing lag: land on the dots, moving toward the edge. Cyan",
        "*saves the most, then green. Legal stages, every character."],
        "edge-cancel-overlay", None)


if __name__ == "__main__":
    build()
