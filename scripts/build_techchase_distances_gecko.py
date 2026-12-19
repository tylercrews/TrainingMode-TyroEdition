"""Build the standalone Slippi Techchase Distances Gecko code with devkitPPC.

Run: python scripts/build_techchase_distances_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
The table and the tracking come from src/techchase_distances.h (its table from
scripts/techchase_distances.py), which Training Mode's Techchase Distances
draws with too.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/techchase-distances"
BUILD = ROOT / "build/techchase-distances-gecko"
HOOK = 0x8026D018  # Items_InitItemSpawnThinkStruct, first instruction (mflr r0); only StartMelee calls it.


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Techchase Distances (Slippi NTSC 1.02) [Tyro]",
        "*Orange lines behind a knocked-down fighter to where its tech",
        "*or getup rolls end, ticked at each option. A missed tech also",
        "*shows its getup attack, first hit bright: ^ face up, v down."],
        "techchase-distances", None)


if __name__ == "__main__":
    build()
