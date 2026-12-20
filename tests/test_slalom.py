"""Execute the production Slalom event's Free Practice."""
from pathlib import Path
import subprocess
import unittest
import test_settings as fixtures
from test_lowlaser import load_probe

ROOT = Path(__file__).resolve().parents[1]
COUNTDOWN, COUNTUP = 2, 3  # MATCH_TIMER_COUNTDOWN, MATCH_TIMER_COUNTUP
ONE_MINUTE = 3600  # Frames in a timed run.
FLAG, FLAG_WRITES, TIMER, SECONDS, MS, ROW_DISABLED, RETRIES, RETRY_END, SAVES, ENDED, STORED, PLAYED, \
    GOLD, WHITE, FREE_PRACTICE_IS_ACTION, RESET_IS_ACTION = range(16)
ROWS = ('Retry', 'Enable Free Practice', 'Reset Event Settings', 'Exit')
RETRY, FREE_PRACTICE, RESET, EXIT = range(4)


def build():
    subprocess.run([
        'C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe', '-O2', '-w',
        '-ffreestanding', '-fno-builtin', '-msdata=none', '-mcpu=750', '-nostdlib',
        '-Wl,-Ttext=0x101000,-e,TestSlalomLoaded,--unresolved-symbols=ignore-all',
        'tests/slalom_probe.c', '-o', 'build/slalom-probe.elf'
    ], cwd=ROOT, check=True)


class SlalomFreePracticeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): build()

    def start(self, free_practice=0, best=0):
        self.m = fixtures.Machine()
        load_probe(self.m, 'slalom-probe.elf', 'TestSlalomLoaded')
        self.m.call('TestSlalomInit', free_practice, best)

    def info(self, *keys):
        signed = lambda value: value - (1 << 32) if value >> 31 else value  # -1 is "never called".
        return tuple(signed(self.m.call('TestSlalomInfo', key)) for key in keys)
    def row(self, name): return self.m.call('TestSlalomRow', name)
    def select(self, name): self.m.call('TestSlalomSelect', self.row(name))
    def think(self, frames=1, seconds=60): self.m.call('TestSlalomThink', frames, seconds)
    def string(self, address):
        return bytes(self.m.cpu.mem_read(address, 32)).split(b'\0', 1)[0].decode()
    def label(self): return self.string(self.m.call('TestSlalomLabel'))
    def restart(self):
        """What a retry does: the event starts again from the saved setting."""
        self.m.call('TestSlalomInit', self.info(FLAG)[0], 0)

    def test_menu_rows_are_retry_free_practice_reset_and_exit(self):
        self.start()
        self.assertEqual(self.row(4), len(ROWS))
        self.assertEqual([self.string(self.m.call('TestSlalomName', self.row(i))) for i in range(len(ROWS))],
                         list(ROWS))
        self.assertEqual(self.info(FREE_PRACTICE_IS_ACTION, RESET_IS_ACTION), (1, 1))

    def test_a_timed_run_keeps_the_countdown_and_ends_at_one_minute(self):
        self.start(best=3)
        self.think(1, 60)
        self.assertEqual(self.info(TIMER, SECONDS, ROW_DISABLED), (COUNTDOWN, 60, 0))
        self.assertEqual((self.label(), self.info(WHITE)), ('Best: %d', (1,)))
        self.m.call('TestSlalomPoles', 5)
        self.think(ONE_MINUTE - 1, 1)
        self.assertEqual(self.info(ENDED, STORED), (0, -1))
        self.think(ONE_MINUTE, 0)
        self.assertEqual(self.info(ENDED, STORED), (1, 5))  # A new best is saved.
        self.assertNotEqual(self.info(PLAYED), (-1,))
        self.assertEqual(self.info(FLAG_WRITES), (0,))  # A timed run never touches the setting.

    def test_a_timed_run_with_no_best_shows_no_label(self):
        self.start()
        self.think()
        self.assertEqual(self.label(), '')

    def test_free_practice_counts_up_from_zero_with_no_time_limit(self):
        self.start(free_practice=1, best=3)
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTUP, 1))
        self.think(1, 60)  # The challenge's countdown was loaded with the match.
        self.assertEqual(self.info(SECONDS, MS), (0, 0))
        self.think(2, 5)  # Zeroed once: the clock then counts up on its own.
        self.assertEqual(self.info(SECONDS), (5,))
        self.assertEqual((self.label(), self.info(GOLD)), ('Free Practice', (1,)))
        self.m.call('TestSlalomPoles', 30)
        for frames in (ONE_MINUTE, ONE_MINUTE * 10):
            self.think(frames, frames // 60)
        self.assertEqual(self.info(ENDED, STORED, PLAYED), (0, -1, -1))  # No end and no score.
        self.assertEqual(self.info(FLAG_WRITES), (0,))

    def test_enabling_free_practice_saves_it_and_restarts_into_it(self):
        self.start()
        self.select(FREE_PRACTICE)
        self.assertEqual(self.info(FLAG, FLAG_WRITES, SAVES, RETRIES, RETRY_END), (1, 1, 1, 1, 1))
        self.assertEqual(self.info(TIMER), (COUNTDOWN,))  # The restart does the switch.
        self.restart()
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTUP, 1))
        self.restart()  # Every retry after keeps it.
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTUP, 1))

    def test_reset_event_settings_goes_back_to_timed_runs(self):
        self.start(free_practice=1)
        self.select(RESET)
        self.assertEqual(self.info(FLAG, SAVES, RETRIES, RETRY_END), (0, 1, 1, 1))
        self.restart()
        self.assertEqual(self.info(TIMER, ROW_DISABLED), (COUNTDOWN, 0))
        self.think(1, 60)
        self.assertEqual(self.info(SECONDS), (60,))

    def test_retry_and_exit_save_first(self):
        self.start()
        self.select(RETRY)
        self.assertEqual(self.info(SAVES, RETRIES, RETRY_END), (1, 1, 1))
        self.start()
        self.select(EXIT)
        self.assertEqual(self.info(SAVES, RETRIES, RETRY_END), (1, 1, 0))
        self.assertEqual(self.info(FLAG_WRITES), (0,))


if __name__ == '__main__':
    unittest.main()
