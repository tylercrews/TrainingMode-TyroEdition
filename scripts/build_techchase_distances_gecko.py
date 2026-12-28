"""Build the standalone Slippi Techchase Distances Gecko codes with devkitPPC.

Run: python scripts/build_techchase_distances_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
The table and the tracking come from src/techchase_distances.h (its table from
scripts/techchase_distances.py), which Training Mode's Techchase Distances
draws with too. The Opaque Line code is the same with OPAQUE_LINE defined.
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
    build_code(SOURCE, BUILD / "opaque", HOOK, [
        "$Techchase Distances Opaque Line (Slippi NTSC 1.02) [Tyro]",
        "*Techchase Distances with its line, ticks and ^ or v in solid",
        "*orange, over the getup attack, which is still see-through.",
        "*Use it instead of Techchase Distances."],
        "techchase-distances-opaque", None, ["OPAQUE_LINE"])


if __name__ == "__main__":
    build()
