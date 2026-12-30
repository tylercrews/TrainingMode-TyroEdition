"""Execute the Translucent Ready GO Gecko code in a PowerPC emulator, on the game's own models.

python scripts/build_translucent_ready_go_gecko.py
python tests/test_translucent_ready_go_gecko.py -v
It runs the code on every message in melee.iso's IfAll files and checks everything it changed. Requires
Unicorn (the existing build/test-deps install is supported).
"""
import random
import re
import struct
import sys
import unittest

import test_fox_up_b_fuse_gecko as fox
from test_invincibility_gecko import ROOT, Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN, gpr, install, reg

sys.path.insert(0, str(ROOT / "scripts"))
import build_translucent_ready_go_gecko as build  # noqa: E402
import fighter_move_data as data  # noqa: E402

CODES = ROOT / "slippi-gecko-codes"
FOLDER = CODES / "translucent-ready-go"
GCT, TEXT = FOLDER / "translucent-ready-go.gct", FOLDER / "translucent-ready-go.txt"
HOOK, ENTRIES, ENTRY = 0x802F6F74, 0x803F9628, 0x28
READY, GO, MESSAGES = 3, 4, 8
ARCHIVE = 0x80900000
BLEND, MODULATE = 2, 3


@unittest.skipUnless(fox.ISO.exists(), "melee.iso is not at the repo root")
class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {}
        with fox.ISO.open("rb") as iso:
            for name in ("IfAll.usd", "IfAll.dat"):
                raw = data.read_file(iso, name)
                body, roots = data.archive(raw)
                body, (size, count) = bytearray(body), struct.unpack_from(">2I", raw, 4)
                for (at,) in struct.iter_unpack(">I", raw[32 + size:32 + size + 4 * count]):
                    struct.pack_into(">I", body, at, struct.unpack_from(">I", body, at)[0] + ARCHIVE)
                cls.files[name] = bytes(body), roots["ScInfCnt_scene_models"]

    @staticmethod
    def pieces(body, models, message):
        """Each display object of a message as (render mode, material's place, [its textures' places])."""
        u = lambda at: struct.unpack_from(">I", body, at - ARCHIVE)[0]
        found = []

        def walk(joint):
            while joint:
                drawn = u(joint + 16)
                while drawn:
                    material, textures = u(drawn + 8), []
                    texture = u(material + 8)
                    while texture:
                        textures.append(texture)
                        texture = u(texture + 4)
                    found.append((u(material + 4), u(material + 12), textures))
                    drawn = u(drawn + 4)
                walk(u(joint + 8))
                joint = u(joint + 12)
        walk(u(u(ARCHIVE + models + 4 * message)))
        return found

    def run_code(self, body, models, message, times=1):
        cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
        cpu.mem_map(0x80000000, 0x1800000)
        cpu.mem_write(ARCHIVE, bytes(body))
        install(cpu, GCT, 0x81700000, {})
        rng, saved = random.Random(3), [1, 2, 13] + list(range(14, 32))
        for i in saved: cpu.reg_write(gpr(i), rng.getrandbits(32))
        cpu.reg_write(gpr(27), ENTRIES + ENTRY * message)
        model = struct.unpack_from(">I", body, models + 4 * message)[0]
        expected = [cpu.reg_read(gpr(i)) for i in saved]
        for _ in range(times):
            cpu.reg_write(gpr(4), model)
            cpu.emu_start(HOOK, HOOK + 4, count=5000)
            self.assertEqual(cpu.reg_read(reg.UC_PPC_REG_PC), HOOK + 4)
            # What the hooked instruction gives HSD_JObjLoadJoint: the root joint.
            self.assertEqual(cpu.reg_read(gpr(3)), struct.unpack_from(">I", body, model - ARCHIVE)[0])
        self.assertEqual([cpu.reg_read(gpr(i)) for i in saved], expected)
        return bytes(cpu.mem_read(ARCHIVE, len(body)))

    def test_every_piece_of_ready_and_go_and_nothing_else(self):
        for name, (body, models) in self.files.items():
            for message, count in ((READY, 6), (GO, 1)):
                with self.subTest(name, message=message):
                    expected, pieces = bytearray(body), self.pieces(body, models, message)
                    self.assertEqual(len(pieces), count)
                    for mode, material, textures in pieces:
                        self.assertTrue(mode & 0x40000000)  # Drawn with blending to begin with.
                        struct.pack_into(">f", expected, material - ARCHIVE + 12, build.OPACITY)
                        for texture in textures:
                            at = texture - ARCHIVE + 64
                            flags, = struct.unpack_from(">I", expected, at)
                            self.assertIn(flags >> 20 & 15, (BLEND, MODULATE))
                            struct.pack_into(">I", expected, at, flags & ~0xF00000 | MODULATE << 20)
                    self.assertNotEqual(bytes(expected), body)
                    self.assertEqual(self.run_code(body, models, message), bytes(expected))
                    self.assertEqual(self.run_code(body, models, message, times=2), bytes(expected))

    def test_the_other_messages_stay_as_they_are(self):
        for body, models in self.files.values():
            ours = {place for message in (READY, GO) for _, material, textures in self.pieces(body, models, message)
                    for place in (material, *textures)}
            for message in range(MESSAGES):
                if message in (READY, GO): continue
                self.assertEqual(self.run_code(body, models, message), body, message)
                for _, material, textures in self.pieces(body, models, message):  # And they share nothing.
                    self.assertFalse(ours & {material, *textures})

    def test_the_hooked_instructions_on_the_disc(self):
        disc = fox.DiscTests()
        disc.setUpClass()
        # lwz r4,20(r27); mr r29,r3; lwz r3,0(r4) (the hook); bl HSD_JObjLoadJoint.
        self.assertEqual(disc.words(HOOK - 8, 4), [0x809B0014, 0x7C7D1B78, 0x80640000, 0x48079ECD])


class HookTests(unittest.TestCase):
    def test_one_c2_and_the_text_holds_it(self):
        code = GCT.read_bytes()
        first, second = struct.unpack_from(">II", code, 8)
        self.assertEqual((first, code[16 + second * 8:]), (0xC2000000 | HOOK & 0x1FFFFFF, bytes.fromhex("F0000000 00000000")))
        words = [line for line in TEXT.read_text().splitlines() if re.fullmatch(r"[0-9A-F]{8} [0-9A-F]{8}", line)]
        self.assertEqual(code[8:-8], bytes.fromhex("".join(words)))
        self.assertRegex(TEXT.read_text().splitlines()[0],
                         r"^\$Translucent Ready GO v\d+ \(Slippi NTSC 1\.02\) \[Tyro\]$")

    def test_the_hook_is_no_other_codes(self):
        for text in CODES.rglob("*.txt"):
            if text.parent != FOLDER: self.assertNotRegex(text.read_text(), r"(?m)^(C[23]|0[4-7])2F6F74 ")


if __name__ == "__main__":
    unittest.main()
