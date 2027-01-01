"""Execute the production shared menu handler and inspect every event's DAT wiring."""
import re
import struct
import subprocess
import unittest
from pathlib import Path
from test_menu import Machine, ROOT, UC_HOOK_CODE, reg

A, START, L, R = 0x100, 0x1000, 0x40, 0x20
COMBO = A | START | L | R
SELECT_WAIT = 6  # MENU_SELECT_WAIT


def build():
    compiler = Path('C:/devkitPro/devkitPPC/bin/powerpc-eabi-gcc.exe')
    exports = re.findall(r'\b(TestMenuExit\w+)\(', (ROOT / 'tests/menu_exit_probe.c').read_text())
    subprocess.run([str(compiler) if compiler.exists() else 'powerpc-eabi-gcc',
        '-O2', '-fno-inline', '-w', '-ffreestanding', '-fno-builtin',
        '-msdata=none', '-mcpu=750', '-nostdlib', '-ffunction-sections', '-fdata-sections',
        '-Wl,-Ttext=0x101000,-e,TestMenuExitInit,--gc-sections,--unresolved-symbols=ignore-all',
        *['-Wl,--undefined=' + name for name in exports],
        'tests/menu_exit_probe.c', 'src/menu.c', 'src/events.c',
        '-o', 'build/menu-exit-test.elf'], cwd=ROOT, check=True)


class MenuExitTests(unittest.TestCase):
    def setUp(self):
        self.m = Machine('menu-exit-test.elf', 'TestMenuExitInit')
        # Rendering/navigation are outside this input test. Pause/unpause and
        # custom-menu destruction execute their real production functions.
        def skip(cpu, address, size, user):
            cpu.reg_write(reg.UC_PPC_REG_PC, cpu.reg_read(reg.UC_PPC_REG_LR))
        for name in ('EventMenu_UpdateText', 'EventMenu_MenuThink'):
            address = self.m.symbols[name]
            self.m.cpu.hook_add(UC_HOOK_CODE, skip, begin=address, end=address)
        self.menu_thinks = 0
        def counted(cpu, address, size, user): self.menu_thinks += 1
        address = self.m.symbols['EventMenu_MenuThink']
        self.m.cpu.hook_add(UC_HOOK_CODE, counted, begin=address, end=address)

    def state(self, paused=0, nested=0, custom=0, timer=10):
        self.m.call('TestMenuExitState', paused, nested, custom, timer)

    def pad(self, port=0, held=COMBO, down=START, left=0, right=0):
        self.m.call('TestMenuExitPad', port, held, down, left << 8 | right)

    def update(self):
        self.m.call('TestMenuExitUpdate')
        return [self.m.call('TestMenuExitResult', i) for i in range(6)]

    def test_every_port_gameplay_nested_and_custom_menus(self):
        for port in range(4):
            for paused, nested, custom in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1)):
                with self.subTest(port=port, paused=paused, nested=nested, custom=custom):
                    self.setUp()
                    self.state(paused, nested, custom)
                    self.pad(port)
                    exits, saves, destroyed, thinks, mode, _ = self.update()
                    self.assertEqual((exits, saves, destroyed, thinks, mode), (1, 1, custom, 0, 0))

    def test_analog_mixed_and_held_chord_without_new_start(self):
        for held, left, right in ((A | START, 43, 43), (A | START | L, 0, 43),
                                  (A | START | R, 43, 0), (COMBO, 0, 0)):
            with self.subTest(held=held):
                self.setUp()
                self.pad(held=held, down=0, left=left, right=right)
                self.assertEqual(self.update()[:2], [1, 1])

    def test_missing_buttons_and_below_threshold_do_not_exit(self):
        for held, left, right in [(COMBO & ~button, 0, 0) for button in (A, START, L, R)] + [
                (A | START, 42, 43), (A | START, 43, 42)]:
            with self.subTest(held=held, left=left, right=right):
                self.setUp()
                self.pad(held=held, down=0, left=left, right=right)
                self.assertEqual(self.update()[:2], [0, 0])

    def test_buttons_cannot_be_combined_across_ports(self):
        self.pad(0, A | START, 0)
        self.pad(1, L | R, 0)
        self.assertEqual(self.update()[:2], [0, 0])

    def func_runs(self): return self.m.call('TestMenuExitResult', 9)

    def press_a_on_function_row(self, held=A):
        self.state(paused=1)
        self.pad(held=held, down=0)
        self.m.call('TestMenuExitSelect')

    def test_a_function_row_runs_after_a_short_wait(self):
        self.press_a_on_function_row()
        for frame in range(SELECT_WAIT - 1):
            self.update()
            self.assertEqual(self.func_runs(), 0)
        self.update()
        self.assertEqual(self.func_runs(), 1)
        self.update()
        self.assertEqual(self.func_runs(), 1)

    def test_the_rest_of_the_combo_landing_after_a_beats_retry(self):
        for joined in ([L, R, START], [R, L, START], [L | R, START]):
            with self.subTest(joined=joined):
                self.setUp()
                self.press_a_on_function_row()
                self.update()  # A alone for a frame, as when A lands first.
                held = A
                for button in joined:
                    held |= button
                    self.pad(held=held, down=0)
                    result = self.update()
                self.assertEqual(result[:2], [1, 1])
                self.assertEqual(self.func_runs(), 0)

    def test_analog_shoulders_cancel_too(self):
        self.press_a_on_function_row()
        self.pad(held=A, down=0, left=43)
        self.update()
        self.pad(held=A, down=0)
        for frame in range(SELECT_WAIT + 2):
            self.update()
        self.assertEqual(self.func_runs(), 0)

    def test_a_shoulder_held_for_fast_scrolling_doesnt_cancel(self):
        self.press_a_on_function_row(A | R)
        for frame in range(SELECT_WAIT):
            self.update()
        self.assertEqual(self.func_runs(), 1)

    def test_both_shoulders_or_start_keep_the_menu_from_reading_a(self):
        for held, left, right in ((L | R, 0, 0), (0, 43, 43), (L, 0, 43), (START, 0, 0)):
            with self.subTest(held=held, left=left, right=right):
                self.setUp()
                self.state(paused=1)
                self.pad(held=held | A, down=0, left=left, right=right)
                self.update()
                self.assertEqual(self.menu_thinks, 0)
        for held in (A, L | A, R | A):
            with self.subTest(held=held):
                self.setUp()
                self.state(paused=1)
                self.pad(held=held, down=0)
                self.update()
                self.assertEqual(self.menu_thinks, 1)

    def toggled(self): return self.m.call('TestMenuExitResult', 10)

    def press_a_on_toggle(self, held=A, left=0, right=0):
        self.state(paused=1)
        self.pad(held=held, down=0, left=left, right=right)
        self.m.call('TestMenuExitToggle')

    def test_a_toggle_changes_after_the_same_short_wait(self):
        self.press_a_on_toggle()
        for frame in range(SELECT_WAIT - 1):
            self.update()
            self.assertEqual(self.toggled(), 0)
        self.update()
        self.assertEqual(self.toggled(), 1)

    def test_the_rest_of_the_combo_landing_after_a_leaves_a_toggle_alone(self):
        for joined in ([L, R, START], [R, L, START], [L | R, START]):
            with self.subTest(joined=joined):
                self.setUp()
                self.press_a_on_toggle()
                self.update()
                held = A
                for button in joined:
                    held |= button
                    self.pad(held=held, down=0)
                    result = self.update()
                self.assertEqual(result[:2], [1, 1])
                self.assertEqual(self.toggled(), 0)

    def test_a_held_or_moving_shoulder_keeps_a_off_a_toggle(self):
        for held, left, right in ((A | L, 0, 0), (A | R, 0, 0), (A, 16, 0), (A, 0, 16)):
            with self.subTest(held=held, left=left, right=right):
                self.setUp()
                self.press_a_on_toggle(held, left, right)
                self.pad(held=held, down=0, left=left, right=right)
                for frame in range(SELECT_WAIT + 2):
                    self.update()
                self.assertEqual(self.toggled(), 0)

    def test_a_trigger_at_rest_doesnt_stop_a_toggle(self):
        self.press_a_on_toggle(A, 15, 15)
        for frame in range(SELECT_WAIT):
            self.update()
        self.assertEqual(self.toggled(), 1)

    def test_a_menu_without_the_exit_combo_toggles_at_once(self):
        self.m.call('TestMenuExitNoExitOption')
        self.press_a_on_toggle()
        self.assertEqual(self.toggled(), 1)

    def test_unpausing_drops_a_waiting_function_row(self):
        self.press_a_on_function_row()
        self.pad(held=START, down=START)
        self.assertEqual(self.update()[4], 0)
        self.pad(held=0, down=0)
        for frame in range(SELECT_WAIT + 2):
            self.update()
        self.assertEqual(self.func_runs(), 0)

    def test_a_menu_without_the_exit_combo_runs_rows_at_once(self):
        self.m.call('TestMenuExitNoExitOption')
        self.press_a_on_function_row()
        self.assertEqual(self.func_runs(), 1)
        self.pad(held=L | R, down=0)
        self.state(paused=1)
        self.update()
        self.assertEqual(self.menu_thinks, 1)

    def test_start_still_pauses_and_unpauses_with_original_entry_guard(self):
        self.state(timer=0)
        self.pad(2, START, START)
        self.assertEqual(self.update()[4], 0)
        self.state(timer=10)
        self.assertEqual(self.update()[4:], [1, 2])
        self.state(paused=1, timer=0)
        result = self.update()
        self.assertEqual((result[0], result[4]), (0, 0))

    def test_every_production_event_reuses_its_exit_option_callback(self):
        names = ('lab', 'lcancel', 'ledgedash', 'wavedash', 'powershield', 'dthrowknee',
                 'edgeguard', 'fc', 'sweetspot', 'upbsweetspot', 'lowlaser', 'laserland', 'eggs',
                 'techchase', 'ledgechase', 'slalom', 'grabpunish', 'passing', 'cooppassing', 'ledgegrab', 'escapesamus', 'escapeic', 'psrally', 'grabercise', 'targets', 'homerun', 'crouchcancel', 'meteorcancel', 'edgecancel', 'jabreset', 'juggle', 'uthrow',
                 'eventMenu')
        for name in names:
            with self.subTest(event=name):
                dat = (ROOT / 'build' / (name + '.dat')).read_bytes()
                _, size, relocations, roots, refs = struct.unpack_from('>5I', dat)
                nodes = 32 + size + relocations * 4
                strings = nodes + (roots + refs) * 8
                for i in range(roots):
                    offset, label = struct.unpack_from('>II', dat, nodes + i * 8)
                    if dat[strings + label:].split(b'\0', 1)[0] == (b'tmFunction' if name == 'eventMenu' else b'evFunction'):
                        code, table, count, exports, export_count, payload_size = struct.unpack_from('>6I', dat, 32 + offset)
                        break
                payload = bytearray(dat[32 + code:32 + code + payload_size])
                # Only pointer relocations are needed to inspect these menus.
                pointer_relocations = set()
                for i in range(count):
                    word, target = struct.unpack_from('>II', dat, 32 + table + i * 8)
                    if word >> 24 == 1:
                        offset = word & 0xFFFFFF
                        pointer_relocations.add(offset)
                        struct.pack_into('>I', payload, offset, target)
                public = dict(struct.unpack_from('>II', dat, 32 + exports + i * 8) for i in range(export_count))
                def word(at): return struct.unpack_from('>I', payload, at)[0]
                def callback_pointer(at):
                    target = word(at)
                    # A function at code offset zero becomes a non-null pointer
                    # when the native loader relocates the DAT into MEM1.
                    if at in pointer_relocations and target & 0xF0000000 != 0x80000000:
                        return 0x80700000 + target
                    return target
                if name == 'eventMenu':
                    title = payload.index(b'Under Fire - Ledgestall Training\0')
                    menus = [at for at in range(0, len(payload) - 52, 4)
                             if word(at) == title and payload[at + 4] == 10]
                    self.assertEqual(len(menus), 1)
                    root = menus[0]
                else:
                    root = word(public[3])
                callback = callback_pointer(root + 48)
                self.assertNotEqual(callback, 0)
                options, rows = word(root + 8), word(root + 20)
                exits = []
                for i in range(payload[root + 4]):
                    # EventMenu.rows lists options from different arrays (homerun.c).
                    option = word(rows + i * 8) if root + 20 in pointer_relocations else options + i * 44
                    text = payload[word(option + 12):].split(b'\0', 1)[0]
                    if text == b'Exit': exits.append(callback_pointer(option + 40))
                self.assertEqual(exits, [callback])

    def test_legacy_gameplay_and_pause_exit_on_every_port(self):
        for paused in (0, 1, 2):
            for port in range(4):
                with self.subTest(paused=paused, port=port):
                    self.setUp()
                    self.m.call('TestMenuExitLegacyInit', paused)
                    self.pad(port, A | START, 0, left=43, right=43)
                    self.m.call('TestMenuExitLegacyUpdate')
                    self.assertEqual(self.m.call('TestMenuExitResult', 6), 1)
                    self.assertEqual(self.m.call('TestMenuExitResult', 7), 3)
                    self.assertEqual(self.m.call('TestMenuExitResult', 1), 1)
                    self.assertEqual(self.m.call('TestMenuExitResult', 8), 0)
                    # A held combo must not end the match or save twice.
                    self.m.call('TestMenuExitLegacyUpdate')
                    self.assertEqual(self.m.call('TestMenuExitResult', 6), 1)
                    self.assertEqual(self.m.call('TestMenuExitResult', 1), 1)

    def test_legacy_incomplete_chords_leave_gameplay_and_develop_controls_active(self):
        self.m.call('TestMenuExitLegacyInit', 0)
        for button in (A, START, L, R):
            self.pad(held=COMBO & ~button)
            self.m.call('TestMenuExitLegacyUpdate')
        self.assertEqual(self.m.call('TestMenuExitResult', 6), 0)
        self.assertEqual(self.m.call('TestMenuExitResult', 1), 0)
        self.assertEqual(self.m.call('TestMenuExitResult', 8), 4)

    def test_every_legacy_event_load_installs_the_shared_handler(self):
        globals_text = (ROOT / 'ASM/Globals.s').read_text()
        jump_table = globals_text.split('.macro EventJumpTable', 1)[1].split('.endm', 1)[0]
        legacy_events = re.findall(r'^\s+bl (\w+)', jump_table, re.M)
        assembly = (ROOT / 'ASM/training-mode/Custom Events/Custom Event Code - Rewrite.asm').read_text()
        self.assertEqual(len(legacy_events), 15)  # Includes Under Fire's menu-backed legacy event.
        for event in legacy_events:
            with self.subTest(event=event):
                self.assertRegex(assembly, event + r'Load:\s+blrl\s+backup\s+rtocbl r12, TM_StartOSDs')



class PlainMenuRowsTests(unittest.TestCase):
    """The plain pause menu lists EventMenu.rows (match_swap.h's submenu)."""
    DPAD_LEFT, DPAD_RIGHT, DPAD_DOWN, DPAD_UP = 1, 2, 4, 8

    def setUp(self):
        self.m = Machine('menu-exit-test.elf', 'TestMenuExitInit')
        self.m.cpu.reg_write(reg.UC_PPC_REG_MSR, 1 << 13)  # the highlight's position is a float
        self.m.call('TestMenuExitRowsInit')

    def info(self, key): return self.m.call('TestMenuExitRowsInfo', key)
    def think(self, buttons): self.m.call('TestMenuExitRowsThink', buttons)
    def text(self, address):
        return bytes(self.m.cpu.mem_read(address, 16)).split(b'\0', 1)[0].decode() if address else None

    def test_navigation_skips_a_disabled_row_from_another_array(self):
        self.think(self.DPAD_DOWN)
        self.assertEqual(self.info(0), 2)
        self.think(self.DPAD_DOWN)  # the last row
        self.assertEqual(self.info(0), 2)
        self.think(self.DPAD_LEFT)
        self.assertEqual((self.info(1), self.info(2)), (0, 1))
        self.think(self.DPAD_UP)
        self.assertEqual(self.info(0), 0)
        self.think(self.DPAD_RIGHT)
        self.assertEqual((self.info(1), self.info(2), self.info(3)), (1, 1, 0))

    def test_drawing_shows_each_referenced_option(self):
        self.m.call('TestMenuExitRowsDraw')
        self.assertEqual([self.text(self.info(10 + i)) for i in range(4)], ['First', 'Skipped', 'Third', ''])
        self.assertEqual([self.text(self.info(20 + i)) for i in range(4)], ['Zero', 'Off', 'Two', ''])


if __name__ == '__main__':
    build()
    unittest.main(verbosity=2)
