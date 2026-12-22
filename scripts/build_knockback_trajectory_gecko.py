"""Build the standalone Slippi Knockback Trajectory Gecko code with devkitPPC.

Run: python scripts/build_knockback_trajectory_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
The flight comes from src/kb_trajectory.h, which Training Mode's Knockback
Trajectory draws with too.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/knockback-trajectory"
BUILD = ROOT / "build/knockback-trajectory-gecko"
HOOK = 0x8002785C  # Audio_LoadStageAndCharAudio, first instruction (mflr r0); only StartMelee calls it.


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Knockback Trajectory (Slippi NTSC 1.02) [Tyro]",
        "*Lines behind every launched fighter to where its knockback",
        "*ends, from after its DI: magenta in hitstun, red once it can",
        "*act. An X marks where a tumble lands in a knockdown, and a",
        "*circle goes around a ledge it would grab on the way."],
        "knockback-trajectory", None)


if __name__ == "__main__":
    build()
