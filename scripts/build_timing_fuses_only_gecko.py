"""Build the standalone Slippi Timing Fuses Only Gecko code with devkitPPC.

Run: python scripts/build_timing_fuses_only_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
It's Recovery Punish Timing's and Smash Attack Timing's fuses in one code, without their tints.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_fox_up_b_fuse_gecko import HOOK  # noqa: E402
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/timing-fuses-only"
BUILD = ROOT / "build/timing-fuses-only-gecko"


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Timing Fuses Only (Slippi NTSC 1.02) [Tyro]",
        "*Just the timers over a character, without coloring it: its",
        "*recovery, ledge getup, attack, roll or jump, or smash attack",
        "*(thick magenta hits you, thin green is safe to hit, cyan",
        "*can't be hit), and a cyan one for its ledge and respawn",
        "*invincibility.",
        "*Use it instead of Recovery Punish Timing, Smash Attack Timing",
        "*and Fox Up-B Fuse. Visual only."], "timing-fuses-only", None)


if __name__ == "__main__":
    build()
