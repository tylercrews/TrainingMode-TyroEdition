"""Check the version numbers in the Slippi Gecko codes' names.

python tests/test_gecko_versions.py -v
Each code's `$` name carries the version slippi-gecko-codes/versions.json
gives it, and that version is one past the last commit's whenever the code
lines changed (scripts/gecko_versions.py).
"""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('gecko_versions', ROOT / 'scripts/gecko_versions.py')
versions = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(versions)

FIX = 'rebuild it with its build script, or run python -I scripts/gecko_versions.py, to give it a new version'


class VersionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = versions.load()
        cls.files = {versions.key(path): path.read_text(encoding='utf-8').splitlines()
                     for path in versions.text_files()}

    def test_every_code_has_an_entry(self):
        self.assertTrue(self.files)
        self.assertEqual(sorted(self.files), sorted(self.registry))

    def test_each_name_carries_its_version(self):
        for name, lines in self.files.items():
            with self.subTest(name):
                titles = [line for line in lines if line.startswith('$')]
                self.assertEqual(titles, [lines[0]], 'one code, named on the first line')
                version = self.registry[name]['version']
                self.assertIn(f' v{version}{versions.TAG}', lines[0])
                self.assertEqual(versions.version_of(lines[0]), version)
                self.assertEqual(versions.titled(lines[0], version), lines[0])

    def test_each_code_is_the_one_its_version_was_given_for(self):
        for name, lines in self.files.items():
            with self.subTest(name):
                self.assertEqual(versions.code_hash(lines), self.registry[name]['sha256'],
                                 f'{name} changed without its version: {FIX}')

    def test_a_changed_code_is_one_version_past_the_last_commit(self):
        base = versions.committed()
        if base is None:
            self.skipTest('not in a git checkout')
        for name, entry in self.registry.items():
            with self.subTest(name):
                self.assertEqual(entry['version'], versions.next_version(base.get(name), entry['sha256']),
                                 f"{name}'s version should be the last commit's, plus one if it changed: {FIX}")


class StampTests(unittest.TestCase):
    def test_the_version_goes_before_the_slippi_tag(self):
        self.assertEqual(versions.titled('$Blast Zone Overlay (Slippi NTSC 1.02)', 1),
                         '$Blast Zone Overlay v1 (Slippi NTSC 1.02)')
        self.assertEqual(versions.titled('$Hitbox Trails Instant (Slippi NTSC 1.02) [Tyro]', 12),
                         '$Hitbox Trails Instant v12 (Slippi NTSC 1.02) [Tyro]')

    def test_a_new_version_replaces_the_old_one(self):
        self.assertEqual(versions.titled('$Fox Up-B Overlay v3 (Slippi NTSC 1.02)', 4),
                         '$Fox Up-B Overlay v4 (Slippi NTSC 1.02)')
        self.assertEqual(versions.version_of('$Fox Up-B Overlay v3 (Slippi NTSC 1.02)'), 3)
        self.assertIsNone(versions.version_of('$Fox Up-B Overlay (Slippi NTSC 1.02)'))

    def test_a_name_without_the_slippi_tag_is_refused(self):
        with self.assertRaises(AssertionError):
            versions.titled('$Randall Overlay [TM Tyro]', 1)

    def test_only_the_code_lines_count(self):
        code = ['C216E8C0 00000002', '60000000 00000000']
        self.assertEqual(versions.code_hash(['$A (Slippi NTSC 1.02)', '*one'] + code),
                         versions.code_hash(['$B v7 (Slippi NTSC 1.02)', '*two', '*three'] + code))
        self.assertNotEqual(versions.code_hash(code), versions.code_hash(code[:1] + ['60000000 00000001']))

    def test_the_version_is_one_past_the_last_commits_when_the_code_changed(self):
        last = {'version': 3, 'sha256': 'aaaa'}
        self.assertEqual(versions.next_version(None, 'bbbb'), 1)  # A new code.
        self.assertEqual(versions.next_version(last, 'aaaa'), 3)  # Unchanged, or changed back.
        self.assertEqual(versions.next_version(last, 'bbbb'), 4)  # Changed, however many builds since.


if __name__ == '__main__':
    unittest.main()
