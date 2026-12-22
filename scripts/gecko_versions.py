"""Version numbers in the Slippi Gecko codes' names.

Each code's `$` line carries its own version, " v<N>" just before
"(Slippi NTSC 1.02)", so someone pasting a code can tell whether it's the one
they already have, or which of two is newer. slippi-gecko-codes/versions.json
keeps each text file's version and a hash of its code lines (not its name or
its `*` description lines). A code's version is the one it had in the last
commit, plus one if its code lines differ from that commit's: rebuilding twice,
or reverting a change, doesn't bump it again. A new code starts at v1.

The build scripts write their text files with write(). For a code without one
(the Randall Overlay), to drop a deleted code's entry, or to restamp every file:

    python -I scripts/gecko_versions.py

tests/test_gecko_versions.py fails when a code changed without its version.
"""
import functools
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / 'slippi-gecko-codes'
REGISTRY = FOLDER / 'versions.json'
TAG = ' (Slippi NTSC 1.02)'
_VERSION = re.compile(r' v\d+$')
_UNSET = object()


def code_lines(lines):
    """The code itself: every line but the `$` name and `*` descriptions."""
    return [line for line in lines if line and line[0] not in '$*']


def code_hash(lines):
    return hashlib.sha256('\n'.join(code_lines(lines)).encode('ascii')).hexdigest()[:16]


def key(path):
    """The text file's registry key, its path under slippi-gecko-codes."""
    return Path(path).resolve().relative_to(FOLDER).as_posix()


def titled(title, version):
    """The `$` line with version in it, in place of any it had."""
    assert title.startswith('$') and title.count(TAG) == 1, f'expected a "$...{TAG}" name: {title!r}'
    name, rest = title.split(TAG)
    return f'{_VERSION.sub("", name)} v{version}{TAG}{rest}'


def version_of(title):
    """The version in a `$` line, or None."""
    match = re.search(r' v(\d+)' + re.escape(TAG), title)
    return int(match.group(1)) if match else None


def next_version(committed, digest):
    """The version for code lines hashing to digest, from the last commit's
    entry for that file (None for a new code)."""
    if committed is None:
        return 1
    return committed['version'] + (committed['sha256'] != digest)


def load(text=None):
    if text is None:
        text = REGISTRY.read_text() if REGISTRY.exists() else '{}'
    return json.loads(text)


@functools.lru_cache(maxsize=None)
def committed():
    """versions.json as of the last commit, or None outside git."""
    result = subprocess.run(['git', 'show', 'HEAD:slippi-gecko-codes/versions.json'], cwd=ROOT,
                            capture_output=True, text=True)
    if result.returncode == 0:
        return load(result.stdout)
    known = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True).returncode == 0
    return {} if known else None  # In git, but before versions.json: every code is new.


def save(registry):
    entries = [f'  {json.dumps(k)}: {{"version": {v["version"]}, "sha256": "{v["sha256"]}"}}'
               for k, v in sorted(registry.items())]
    REGISTRY.write_text('{\n' + ',\n'.join(entries) + '\n}\n', newline='\n')


def stamp_lines(path, lines, base=_UNSET):
    """lines with the version in the name, and the registry updated for them.
    base is the last commit's registry (committed()); without git, the
    current registry stands in for it."""
    if base is _UNSET:
        base = committed()
    registry = load()
    if base is None:
        base = registry
    name, digest = key(path), code_hash(lines)
    version = next_version(base.get(name), digest)
    registry[name] = {'version': version, 'sha256': digest}
    save(registry)
    return [titled(lines[0], version)] + list(lines[1:])


def write(path, lines):
    """Write a code's text file, lines[0] its `$` name, with its version stamped in."""
    lines = stamp_lines(path, lines)
    Path(path).write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
    return version_of(lines[0])


def text_files():
    return sorted(FOLDER.glob('*/*.txt'))


def main():
    base = committed()
    for path in text_files():
        lines = path.read_text().splitlines()
        lines = stamp_lines(path, lines, base)
        path.write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')
        print(f'{key(path)}: v{version_of(lines[0])}')
    registry, names = load(), {key(path) for path in text_files()}
    for name in sorted(set(registry) - names):
        print(f'{name}: removed')
    save({name: entry for name, entry in registry.items() if name in names})


if __name__ == '__main__':
    main()
