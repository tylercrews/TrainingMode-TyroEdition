"""Build the standalone Slippi Hitbox Trails Gecko codes with devkitPPC: Very
Fast, and Instant (the current frame only), from the same source.

Run: python scripts/build_hitbox_trails_gecko.py
No ISO, external Python packages or Training Mode DAT build is required.
They share the trails' colors and fade with Training Mode through src/trails.c.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_invincibility_gecko import ROOT, build_code  # noqa: E402

SOURCE = ROOT / "slippi-gecko-codes/hitbox-trails"
BUILD = ROOT / "build/hitbox-trails-gecko"
HOOK = 0x8016E730  # StartMelee, first instruction (mflr r0). Both codes use it: enable one.


def build():
    build_code(SOURCE, BUILD, HOOK, [
        "$Hitbox Trails Very Fast (Slippi NTSC 1.02) [Tyro]",
        "*Draws every hitbox, with a short fading trail behind it.",
        "*Port colors, gray CPUs. Visual only."], "hitbox-trails", ROOT / "src/trails.c")
    build_code(SOURCE, ROOT / "build/hitbox-trails-instant-gecko", HOOK, [
        "$Hitbox Trails Instant (Slippi NTSC 1.02) [Tyro]",
        "*Draws every hitbox while it's out, with no trail.",
        "*Port colors, gray CPUs. Visual only. Use instead of Very Fast (same hook)."],
        "hitbox-trails-instant", ROOT / "src/trails.c", ["MODE=TM_TRAIL_INSTANT"])


if __name__ == "__main__":
    build()
