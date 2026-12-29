"""Build the standalone Slippi Recovery Punish Timing Gecko code with devkitPPC.

Run: python scripts/build_recovery_punish_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
It shares its source with the Fox Up-B Fuse (build_fox_up_b_fuse_gecko.py).
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_fox_up_b_fuse_gecko import HOOK  # noqa: E402
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/recovery-punish-timing"
BUILD = ROOT / "build/recovery-punish-gecko"


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Recovery Punish Timing (Slippi NTSC 1.02) [Tyro]",
        "*Recoveries: green while they can be hit, magenta while they'd",
        "*hit you, cyan while invincible, with a fuse. Every up-B and",
        "*side-B that recovers, the down-Bs that do, air dodges and",
        "*Yoshi's double jump. Getups, attacks, rolls and jumps from",
        "*the ledge too.",
        "*Everyone: a cyan fuse for ledge and respawn invincibility.",
        "*Visual only. Replaces Fox Up-B Fuse: don't use both."], "recovery-punish-timing", None)


if __name__ == "__main__":
    build()
