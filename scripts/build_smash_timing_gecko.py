"""Build the standalone Slippi Smash Attack Timing Gecko code with devkitPPC.

Run: python scripts/build_smash_timing_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
Its table is src/smash_timing.h's, which scripts/smash_timing.py writes.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/smash-attack-timing"
BUILD = ROOT / "build/smash-timing-gecko"
# The fighter GX callback's fourth instruction (stmw r27,140(r1)), after the
# Invincibility Overlay's, the Stoplight's and Recovery Punish Timing's.
HOOK = 0x80080E24


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Smash Attack Timing (Slippi NTSC 1.02) [Tyro]",
        "*Smash attacks: green while they can be hit, magenta while",
        "*they'd hit you, cyan while invincible, with a fuse over them",
        "*that ends when they can act. Charging holds it.",
        "*Every character, any match. Visual only."], "smash-attack-timing", None)


if __name__ == "__main__":
    build()
