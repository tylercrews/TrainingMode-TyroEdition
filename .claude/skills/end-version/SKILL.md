---
name: end-version
description: Ends the version in progress (TM_VERSION in version.h) before its T-branch merges to main. It compacts the version's README changelog with the compact-changelog skill, runs a release build, checks its patch and commits it to Install/, so anyone who downloads the repo can patch a vanilla ISO without building. Use it whenever the user says they're ending, finishing, wrapping up, closing out or releasing a version or T-branch (like "wrap up T12"), is about to merge a T-branch into main, or asks to update the Install folder's patch.
---

# End a version

Two things happen at the end of every version, before its T-branch merges to main. Its changelog section gets
compacted, and `Install/` gets its release patch. `Install/` is what lets someone download the repo and drag
their vanilla ISO onto `DRAG VANILLA MELEE HERE.bat` without building anything (the README's Install section).
Between versions it keeps the last version's patch, so this is the only time it changes.

## Before starting

- The version being ended is `TM_VERSION` in `version.h`. Don't change `version.h` (CLAUDE.md): the
  `start-version` skill bumps it for the next version once the user asks, after this T-branch merges to main.
- Every change in the version should already be committed and merged into the T-branch, because a change that
  isn't won't be in the patch. If the main checkout has uncommitted changes, ask the user whether they belong in
  this version before going on. Never stash, reset or commit them yourself.
- Work in a worktree branched from that T-branch, as CLAUDE.md's Worktrees section says, with `melee.iso`
  hard-linked and the test dependencies copied. Merge back into whichever branch the main checkout has out (the
  T-branch, or main if the T-branch already merged there).

## Steps

1. **Compact the changelog.** Invoke the `compact-changelog` skill with the Skill tool and follow it through
   its commit.
2. **Release build.** `./build.sh melee.iso release`. On Windows, run CLAUDE.md's MSYS2 command with `release`
   added after `melee.iso`. It builds from a fresh copy of `melee.iso`, without the debug console, and packages
   `TM-Tyro-<version>.zip` in the repo root.
3. **Put the patch in Install.** In the same shell, run `scripts/update-install-patch.sh melee.iso`. It
   decodes the new patch against `melee.iso`, checks the result matches the ISO just built byte for byte, then
   copies `patch.xdelta`, `release-config.bat` and `release-config.sh` into `Install/`. If it reports that the
   ISO isn't a release build, something rebuilt it after step 2: run step 2 again.
4. **Tests.** `python tests/test_menu.py` needs exactly this release build (CLAUDE.md, Tests). Also run
   `bash tests/run_settings_tests.sh`. If anything fails, stop and tell the user. Don't commit a patch of a
   build that fails its tests.
5. **Copy to Dolphin** with `scripts/copy-to-dolphin.sh`, as after any build (CLAUDE.md). Tell the user it's the
   release build, so the L/R + Z console isn't in it until the next dev build.
6. **Commit** only `Install/patch.xdelta`, `Install/release-config.bat` and `Install/release-config.sh`, with a
   message like "updating the install patch to v1.4.1t12". Merge it, then remove the worktree and its branch
   (CLAUDE.md), and push the T-branch as CLAUDE.md's Committing section says. Don't open a pull request or
   merge into main: the user merges the T-branch into main.
7. **Report** what compact-changelog merged and dropped, and anything it wasn't sure of. Say that the patch
   check passed, and give the zip's path in case they want to send it to someone directly. Copy the zip to the
   main checkout's root first if it was built in a worktree, since removing the worktree deletes it.
