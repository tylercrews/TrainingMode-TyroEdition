"""Slippi saves the codes into a replay as they are in memory, and playback runs them from somewhere else.

python tests/test_gecko_playback.py -v
The C codes point their data at wherever they are the first time they run. A replay has them already pointed at where
they were in the match, so in playback they have to notice and do it again. When they only noted that they'd done it,
their pointers went into something else's memory, and playback froze or crashed on loading.
"""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'build/test-deps'), str(ROOT / 'scripts')]
from unicorn import Uc, UC_ARCH_PPC, UC_MODE_32, UC_MODE_BIG_ENDIAN  # noqa: E402
from unicorn import ppc_const as reg  # noqa: E402
import fix_replays  # noqa: E402

STOP, MATCH, PLAYBACK = 0x80100000, 0x8065CC90, 0x80D4B6E8
RELOCATE = bytes.fromhex('7D8802A6 48000005 7D6802A6'.replace(' ', ''))  # mflr r12; bl 1f; 1: mflr r11


def bodies():
    """Every code body with pointers of its own: (its text file, the body)."""
    for path in sorted((ROOT / 'slippi-gecko-codes').glob('*/*.txt')):
        words = [line[:17].replace(' ', '') for line in path.read_text(encoding='utf-8').splitlines()
                 if len(line) == 17 and line[8] == ' ']
        for (kind, _), code in fix_replays.split(bytes.fromhex(''.join(words))):
            if kind == 0xC2 and fix_replays.table(code):
                yield path.name, code[8:]


def relocate(body, at):
    """The body after its own loader ran with it there."""
    cpu = Uc(UC_ARCH_PPC, UC_MODE_32 | UC_MODE_BIG_ENDIAN)
    cpu.mem_map(0x80000000, 0x1800000)
    cpu.mem_write(at, bytes(body))
    cpu.reg_write(reg.UC_PPC_REG_LR, STOP)
    cpu.emu_start(at + body.index(RELOCATE), STOP, count=100000)
    return bytes(cpu.mem_read(at, len(body)))


class PlaybackTests(unittest.TestCase):
    def test_every_code_finds_its_data_again_somewhere_else(self):
        found = list(bodies())
        self.assertGreater(len(found), 40)
        for name, body in found:
            with self.subTest(code=name):
                recorded = relocate(body, MATCH)
                self.assertNotEqual(recorded, body)
                self.assertEqual(relocate(recorded, MATCH), recorded)  # Once is enough where it is.
                self.assertEqual(relocate(recorded, PLAYBACK), relocate(body, PLAYBACK))
                done, table, count, _ = fix_replays.table(b'\0' * 8 + relocate(recorded, PLAYBACK))
                for at in struct.unpack_from(f'>{count}I', body, table):
                    pointer, = struct.unpack_from('>I', relocate(recorded, PLAYBACK), at) if count < 8 else (PLAYBACK,)
                    self.assertTrue(PLAYBACK <= pointer <= PLAYBACK + len(body))

    def test_an_old_replays_codes_are_put_back_as_built(self):
        """What scripts/fix_replays.py does, on a list of codes as the old loader left them."""
        built = [struct.pack('>II', 0xC202A74C, len(body) // 8) + body for _, body in list(bodies())[:12]]
        saved, at = [], MATCH - 8
        for code in built:
            _, table, count, flag = fix_replays.table(code)
            body = bytearray(code)
            for place in struct.unpack_from(f'>{count}I', code, 8 + table):
                struct.pack_into('>I', body, 8 + place, struct.unpack_from('>I', body, 8 + place)[0] + at + 8)
            struct.pack_into('>I', body, 8 + flag, 1)
            saved.append(bytes(body))
            at += len(code)
        fixed, count = fix_replays.put_back(b''.join(saved))
        self.assertEqual(count, len(built))
        self.assertEqual(fixed, b''.join(built))
        self.assertEqual(fix_replays.put_back(fixed), (fixed, 0))


if __name__ == '__main__':
    unittest.main()
