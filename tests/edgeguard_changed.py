"""Whether tests/test_edgeguard.py has to run: it takes about 5 minutes, so tests/run_settings_tests.sh skips it until
something it uses is different from when it last passed.

python tests/edgeguard_changed.py            says which files changed, and exits 0 if it has to run, or 1 if it doesn't
python tests/edgeguard_changed.py --passed   after it passes: remembers these files

What it remembers is in the repo's .git, so every worktree shares it. The headers every event includes don't count, since
they change with nearly every commit. A release runs the suite whatever changed (run_settings_tests.sh --all).
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVERYONES = {'version.h', *('src/' + name for name in (
    'action_cues.h', 'events.h', 'fighter_swap.h', 'menu.h', 'osd_style.h', 'osds.h', 'savestate.h', 'settings.h', 'stage_swap.h', 'trails.h'))}
PYTHON = ('tests/test_edgeguard.py', 'tests/recovery_sim.py', 'scripts/move_sim.py', 'scripts/recovery_spots.py', 'scripts/upb_overlay_numbers.py')


def files():
    """Those, and the probe with everything it includes."""
    found, left = set(PYTHON), [ROOT / 'tests/edgeguard_probe.c']
    while left:
        path = left.pop()
        name = path.relative_to(ROOT).as_posix()
        if name in found or name in EVERYONES or name.startswith('MexTK/'):
            continue
        found.add(name)
        for include in re.findall(r'^\s*#include "([^"]+)"', path.read_text(encoding='utf-8'), re.M):
            if (path.parent / include).is_file():
                left.append((path.parent / include).resolve())
    return sorted(found)


def main():
    git = subprocess.run(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=ROOT, capture_output=True, text=True, check=True)
    record = Path(git.stdout.strip()) / 'edgeguard-suite-passed.json'
    now = {name: hashlib.sha256((ROOT / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() for name in files()}
    if sys.argv[1:] == ['--passed']:
        record.write_text(json.dumps(now, indent=1), encoding='utf-8', newline='\n')
        return 0
    passed = json.loads(record.read_text(encoding='utf-8')) if record.is_file() else {}
    changed = sorted(name for name in now.keys() | passed.keys() if now.get(name) != passed.get(name))
    if not changed:
        print('Edgeguard suite: skipped, nothing it uses has changed since it last passed.')
        return 1
    print('Edgeguard suite: running,', ', '.join(changed) + ' changed.' if passed else "it hasn't passed here yet.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
