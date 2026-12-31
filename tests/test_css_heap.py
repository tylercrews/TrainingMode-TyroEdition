"""Keep the modules that stay in memory through a CSS small enough for its heap.

python tests/test_css_heap.py -v
eventMenu.dat is loaded at boot below the game's heaps (Load eventMenu.dat.asm, in HSD_OSInit), so the main heap a
CSS allocates from gets what it leaves, and a CSS module like labCSS.dat loads into that heap. In T13 the debug
build's unoptimized eventMenu.dat grew 47 KB and the Lab's CSS ran out (assertion "adr" failed in memory.c), so
debug builds optimize these modules like a release (DEVELOPMENT.md, "Memory at the CSS").
"""
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HMEX = ROOT / 'bin' / ('hmex.exe' if sys.platform == 'win32' else
                       'hmex_macos_arm64' if sys.platform == 'darwin' else 'hmex')
WARN = '-Wall -Wextra -Wno-char-subscripts -Wno-builtin-declaration-mismatch -Wno-unused-parameter'
# T13's first debug build: eventMenu.dat 472,789 bytes and labCSS.dat 49,823, from before the Lab's CSS ran
# out. Both come out of the same heap.
BUDGET = 472789 + 49823


def build_script():
    return (ROOT / 'build.sh').read_text(encoding='utf-8')


def module(out):
    """The symbol, sources and base DAT build.sh builds `out` from."""
    m = re.search(r'^\s*queue_mex_build "(\w+)" "%s" "([^"]+)"(?: "([^"]+)")?' % re.escape(out),
                  build_script(), re.M)
    return m[1], m[2].split(), m[3]


def flags(out, release=False):
    """The compiler flags build.sh's own mex_build passes hmex for `out`."""
    bash = shutil.which('bash')
    if bash is None:
        raise unittest.SkipTest('needs bash')
    function = re.search(r'^mex_build\(\) \{\n.*?^\}\n', build_script(), re.M | re.S)[0]
    script = ('release=%s\nmode=\nprint_flags() { while [ $# -gt 0 ]; do [ "$1" = -f ] && echo "$2"; '
              'shift; done; }\nhmex=print_flags\n%s\nmex_build sym %s src/x.c\n'
              % ('true' if release else 'false', function, out))
    lines = subprocess.run([bash, '-c', script], capture_output=True, text=True, check=True).stdout.splitlines()
    return lines[0].replace(WARN, '').split()


def compiled_size(out, name):
    sym, sources, dat = module(out)
    target = ROOT / 'build' / name
    command = [str(HMEX), '-q', '-l', 'MexTK/melee.link', '-f', ' '.join([WARN] + flags(out)),
               '-s', sym, '-t', 'MexTK/%s.txt' % sym, '-o', str(target), '-i', *sources]
    if dat:
        command += ['-dat', dat]
    built = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if built.returncode:
        raise AssertionError('hmex failed to build %s:\n%s%s' % (out, built.stdout, built.stderr))
    return target.stat().st_size


class CSSHeapTests(unittest.TestCase):
    def test_debug_builds_optimize_the_modules_a_css_keeps(self):
        for out in ('build/eventMenu.dat', 'build/labCSS.dat', 'build/grabpunishCSS.dat', 'build/coopCSS.dat'):
            with self.subTest(out=out):
                self.assertEqual(flags(out), ['-DTM_DEBUG', '-O2', '-ffixed-lr'])

    def test_debug_builds_leave_event_modules_unoptimized(self):
        self.assertEqual(flags('build/lab.dat'), ['-DTM_DEBUG', '-ffixed-lr'])
        self.assertEqual(flags('build/slalom.dat'), ['-DTM_DEBUG', '-ffixed-lr'])

    def test_release_builds_optimize_everything_without_logs(self):
        for out in ('build/eventMenu.dat', 'build/labCSS.dat', 'build/lab.dat'):
            with self.subTest(out=out):
                self.assertEqual(flags(out, release=True), ['-O2', '-ffixed-lr'])

    def test_every_css_module_is_named_like_one(self):
        # The debug optimization goes by name, so a new CSS module needs the CSS suffix.
        for m in re.finditer(r'^\s*queue_mex_build "cssFunction" "([^"]+)"', build_script(), re.M):
            self.assertRegex(m[1], r'^build/\w+CSS\.dat$')

    def test_debug_event_menu_and_lab_css_fit_the_heap_t13_started_with(self):
        size = (compiled_size('build/eventMenu.dat', 'css-heap-test-eventMenu.dat') +
                compiled_size('build/labCSS.dat', 'css-heap-test-labCSS.dat'))
        self.assertLess(size, BUDGET, 'eventMenu.dat and labCSS.dat take %d bytes of the CSS heap, over the %d '
                        'they had at T13\'s start: see DEVELOPMENT.md, "Memory at the CSS"' % (size, BUDGET))


if __name__ == '__main__':
    unittest.main()
