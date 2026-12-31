---
name: end-version
description: Ends the version in progress (TM_VERSION in version.h) before its T-branch merges to main. It compacts the version's README changelog with the compact-changelog skill, runs a release build, checks its patch and commits it to Install/, so anyone who downloads the repo can patch a vanilla ISO without building, and commits a dated copy of the user's save file to the repo root. Use it whenever the user says they're ending, finishing, wrapping up, closing out or releasing a version or T-branch (like "wrap up T12"), is about to merge a T-branch into main, or asks to update the Install folder's patch or the repo's copy of their save file.
---

# End a version

Three things happen at the end of every version, before its T-branch merges to main. Its changelog section gets
compacted, `Install/` gets its release patch, and the repo root gets a dated copy of the user's save file.
`Install/` is what lets someone download the repo and drag their vanilla ISO onto `DRAG VANILLA MELEE HERE.bat`
without building anything (the README's Install section). Between versions it keeps the last version's patch,
so this is the only time it changes. The save copy is the settings the user plays with (the README's My
Settings section), updated at the same time.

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
4. **Copy the user's save.** Run `scripts/copy-personal-save.sh`. It copies the user's own save file to the
   checkout's root as `Tyro-Personal-TMTE-Save-File-<date>.gci` (today's date, like 2026-12-20), so the repo
   carries the settings they play with, and deletes the older dated copy, so the root holds only the latest. The
   save's path is on the first line of `personal_save_file.txt` (gitignored) in the main checkout's root, which
   worktrees share. The script checks that the file is a `TMTE01` save of whole memory card blocks, and that the
   copy matches it byte for byte.
   - Exit status 2 means there's no `personal_save_file.txt`. Ask the user where their save file is (with
     Dolphin's default GCI folder memory card it's
     `Dolphin Emulator\GC\USA\Card A\01-TMTE-SuperSmashBros0110290334.gci` in their user folder), or whether
     they'd rather not copy it. Write the path, or `none`, to that file and run the script again. `none` means
     skip this step and don't ask again.
   - If it says the file doesn't exist or isn't a `TMTE01` save, ask the user where it is now, the same way.
5. **Tests.** `python tests/test_menu.py` needs exactly this release build (CLAUDE.md, Tests). Also run
   `bash tests/run_settings_tests.sh --all`. If anything fails, stop and tell the user. Don't commit a patch of a
   build that fails its tests.
6. **Copy to Dolphin** with `scripts/copy-to-dolphin.sh`, as after any build (CLAUDE.md). Tell the user it's the
   release build, so the L/R + Z console isn't in it until the next dev build.
7. **Commit** only `Install/patch.xdelta`, `Install/release-config.bat`, `Install/release-config.sh` and the
   save copies (`git add -A -- 'Tyro-Personal-TMTE-Save-File-*.gci'`, quoted so git matches the glob and stages
   the old copy's deletion with the new copy), with a message like "updating the install patch and personal save
   file to v1.4.1t12". Merge it, then remove the worktree and its branch (CLAUDE.md), and push the T-branch as
   CLAUDE.md's Committing section says. Don't open a pull request or merge into main: the user merges the
   T-branch into main.
8. **Report** what compact-changelog merged and dropped, and anything it wasn't sure of. Say that the patch
   check passed, name the save copy it committed (or that it was skipped), and give the zip's path in case they
   want to send it to someone directly. Copy the zip to the main checkout's root first if it was built in a
   worktree, since removing the worktree deletes it.
9. **Give the user the pull request's text.** They open the pull request themselves, so end the report with its
   title (the T-branch's name, like `T13`) and its description in a fenced `markdown` block they can copy:
   - a `## T13 (V1.4.1T13)` heading
   - the changelog's main features as short bullets, under **Globals**, **Events**, **Gecko codes** and
     **Program** (whichever apply), with the `Install/` patch's new version under Program
   - "Full details are in the README changelog."
   - the session's pull request attribution line, if it has one
