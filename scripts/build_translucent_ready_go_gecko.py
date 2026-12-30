"""Build the Translucent Ready GO Gecko code with devkitPPC.

Run: python scripts/build_translucent_ready_go_gecko.py
To change how see-through it is, change OPACITY.
"""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_actionable_gecko import c2, run  # noqa: E402
import gecko_versions  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "slippi-gecko-codes/translucent-ready-go"
BUILD = ROOT / "build/translucent-ready-go-gecko"
HOOK = 0x802F6F74  # ifStatus_802F6EA4's lwz r3,0(r4), just before it loads the message's model.
OPACITY = 0.5


def code(opacity=OPACITY):
    BUILD.mkdir(parents=True, exist_ok=True)
    bits = struct.unpack(">I", struct.pack(">f", opacity))[0]
    run("as", "-mregnames", "-mgekko", "--defsym", f"OPACITY={bits:#x}", SOURCE / "ready-go.S", "-o", BUILD / "ready-go.o")
    run("objcopy", "-O", "binary", "-j", ".text", BUILD / "ready-go.o", BUILD / "ready-go.bin")
    return c2(HOOK, (BUILD / "ready-go.bin").read_bytes())


def build():
    built = code()
    gecko_versions.write(SOURCE / "translucent-ready-go.txt", [
        "$Translucent Ready GO (Slippi NTSC 1.02) [Tyro]",
        f"*Ready and GO! are {OPACITY:.0%} see-through at the start of a match.",
        "*Visual only. GAME! and the other messages stay as they are.",
        *(f"{a:08X} {b:08X}" for a, b in struct.iter_unpack(">II", built))])
    (SOURCE / "translucent-ready-go.gct").write_bytes(
        bytes.fromhex("00D0C0DE 00D0C0DE") + built + bytes.fromhex("F0000000 00000000"))
    print(f"Built {len(built)} bytes: {SOURCE / 'translucent-ready-go.txt'}")


if __name__ == "__main__":
    build()
