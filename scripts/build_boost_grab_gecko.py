"""Build the standalone Slippi Boost Grab Overlay Gecko code with devkitPPC.

Run: python scripts/build_boost_grab_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
Its rules and colors are Training Mode's, in src/boost_grab.h.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/boost-grab-overlay"
BUILD = ROOT / "build/boost-grab-gecko"
# The fighter GX callback's fifth instruction (mr r28,r3), after the
# Invincibility Overlay's, the Stoplight's, Recovery Punish Timing's and Smash
# Attack Timing's, and Fighter_procCamera's second (stw r0,4(r1)), after
# Actionable Yellow-Green's.
HOOK, TICK = 0x80080E28, 0x8006D9F0


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Boost Grab Overlay (Slippi NTSC 1.02) [Tyro]",
        "*Boost grabs flash by frame: 1f yellow, 2f green, 3f cyan.",
        "*Red dash attack: too late. Red dash grab: too early.",
        "*Visual only."], "boost-grab-overlay", shared=None, tick=TICK)


if __name__ == "__main__":
    build()
