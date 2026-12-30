"""Build the standalone Slippi Run Turnaround Gecko code with devkitPPC.

Run: python scripts/build_run_turnaround_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
Its color and pulse are Training Mode's, in src/action_cues.h.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/run-turnaround"
BUILD = ROOT / "build/run-turnaround-gecko"
# The fighter GX callback's sixth instruction (mr r29,r4), after Boost Grab
# Overlay's and the other tint codes'.
HOOK = 0x80080E2C


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Run Turnaround (Slippi NTSC 1.02) [Tyro]",
        "*Characters flash red while they turn a run around.",
        "*Turning around out of a dash or standing still doesn't flash.",
        "*Visual only."], "run-turnaround", shared=None)


if __name__ == "__main__":
    build()
