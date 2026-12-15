"""Build the standalone Slippi Air Dodge Ledge Lines Gecko code with devkitPPC.

Run: python scripts/build_airdodge_ledge_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
The lines come from src/airdodge_ledge.h, which a Tyro event can share.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/airdodge-ledge-lines"
BUILD = ROOT / "build/airdodge-ledge-gecko"
HOOK = 0x80021A18  # ScreenFlash_Init, first instruction (mflr r0); only StartMelee calls it.


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Air Dodge Ledge Lines (Slippi NTSC 1.02) [Tyro]",
        "*Dotted lines off both ledges, for your character: air dodge from",
        "*the red line or higher and you still grab the ledge; from the green",
        "*line or higher you can also fast fall as soon as you can. Legal stages."],
        "airdodge-ledge-lines", None)


if __name__ == "__main__":
    build()
