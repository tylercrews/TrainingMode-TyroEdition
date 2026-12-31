# Training Mode - Tyro Edition

A fork of Training Mode - Community Edition (a Super Smash Bros. Melee training modpack). Events are C in
`src/`, compiled by `hmex` into `.dat` modules, plus PowerPC gecko codes in `ASM/`. Read
[DEVELOPMENT.md](DEVELOPMENT.md) for implementation contracts; each feature's details are in `docs/` and `notes/`.

## After every change, rebuild the ISO

The user debugs every change in Dolphin from the built ISO. Once a change's tests pass, build it and copy it
to their Dolphin games folder without asking:

    ./build.sh melee.iso && scripts/copy-to-dolphin.sh

It patches `TM-Tyro-<TM_VERSION>.iso` in the repo root in place, which is expected. Say whether it built and
copied. `./build.sh melee.iso build/<module>.dat` rebuilds one module, and a change to a shared header forces a
full build on its own (see DEVELOPMENT.md, "Build Mode").

The Slippi Gecko codes in `slippi-gecko-codes/` aren't in the ISO, so a change that only touches them (their
codes, READMEs, build scripts or tests) needs no build. Still commit it when it's done (see Committing). Each
code's build script puts its version in its name (DEVELOPMENT.md, "Slippi Gecko code versions"), so rebuild a
changed code with its script instead of editing its text file, and run `tests/test_gecko_versions.py`.

On Windows, run it from devkitPro's MSYS2 bash. Git Bash reports `MINGW64`, so `build.sh` picks the Linux
binaries in `bin/` and fails with "gc_fst: cannot execute binary file". From Git Bash:

    MSYSTEM=MSYS /c/devkitPro/msys2/usr/bin/bash.exe -lc 'cd "$1" && export PATH="$DEVKITPPC/bin:$PATH" && ./build.sh melee.iso && scripts/copy-to-dolphin.sh' _ "$(pwd)"

### Copying it to Dolphin

`scripts/copy-to-dolphin.sh` copies the ISO to the folder on the first line of `dolphin_games_folder`
(gitignored) in the main checkout's root. Worktrees read the same file, so their builds are copied too, and the
newest build from any checkout is the one in Dolphin. Run it after every successful build, one-module builds
included.

- Exit status 2 means there's no `dolphin_games_folder`. Ask the user whether builds should be copied to their
  Dolphin games folder, and where it is. Write the path to that file, or `none` if they don't want it, and run the
  script again. `none` means don't copy and don't ask again. If the folder it names doesn't exist, ask for the
  new one the same way.
- "Device or resource busy" means a game running in Dolphin has the ISO open, and the old one was left as it was.
  Never close Dolphin. Ask the user to stop the game, and run the script again when they say so.
- It copies to a `.part` file beside the ISO and renames it over the old one, which also replaces a read-only copy.

## Worktrees

Several sessions work at once, so make every change in its own worktree instead of on the current branch. That
keeps each session's commits to its own work and avoids conflicts.

- Branch from the T-branch the main checkout has checked out (e.g. `T11`), not `origin/main` (the built-in
  worktree tool's default), which is far behind: `git worktree add .claude/worktrees/<name> -b T11-<name> T11`.
  `.claude/worktrees/` is in `.git/info/exclude`.
- Ignored inputs don't come along. Hard-link `melee.iso` (PowerShell `New-Item -ItemType HardLink`, no extra
  disk) and copy `build/test-deps`, `build/Start.dol` and `build/settings-test.elf`.
- The EnterWorktree tool can mangle this path on Windows; if it does, work in the worktree with absolute paths.
- A build there writes its own ISO in the worktree root, and `scripts/copy-to-dolphin.sh` copies it as usual.
- Merge each commit into the T-branch as soon as it's in, so other sessions branch from it and conflicts stay
  small: `git merge --no-edit T11-<name>` in the main checkout, then push it (see Committing). Its uncommitted
  changes belong to other sessions or the user. If git refuses because the merge touches them, never stash, reset
  or commit them; tell the user.
  Resolve a conflict by keeping both sides' work and rerunning the affected tests, and ask if it isn't clear.
- Once the work is done and merged, remove the worktree and its branch right away:
  `git worktree remove .claude/worktrees/<name>` and `git branch -d T11-<name>`.

## Committing

Commit each change without asking once its tests pass and the ISO builds. A docs-only change needs neither,
and a Slippi Gecko code change needs no build, so commit it as soon as its tests pass.
Stage only the files the change touched, since the working tree often holds other in-progress work. Match the
existing messages: a short lowercase summary of what changed, like "adding a spotdodge choice to grabs-ercise's
standing cpu setting".

After that summary line and a blank line, the message's third line holds the user's prompt that asked for the
change, word for word: don't fix its typos, reword or wrap it. A message the user sends while you're still working
is part of that prompt, even though it arrives mid-turn inside a system reminder, and even when it takes something
back ("wait no grab doesn't make sense"): put it after the prompt on its own line, following a blank line. If
follow-up prompts shaped the same commit, add each in order the same way, with its own mid-turn messages after it.
Include only what the user typed: leave out IDE selections, task notifications and other system context, and put a
long pasted log or file as a short note like `[pasted build log]`. Any attribution trailer goes after the prompt.
Write the message to a file in the scratchpad and commit with `git commit -F <file>`, so the prompt's quotes,
backticks and `$` reach git unchanged.

Commit to the worktree's branch, merge it into the T-branch (see Worktrees), then push the T-branch without asking:
`git push origin T11` from the main checkout, with `-u` the first time if origin doesn't have it yet. Don't push the
worktree branches, since they're deleted once merged, and don't push main, which the user merges T-branches into.
If the push is rejected because origin has commits the T-branch doesn't, never force it; tell the user.

## Ending a version

At the end of each version, before its T-branch merges to main, run a release build and commit the new patch in
`Install/`, so a download of the repo can patch a vanilla ISO without building (the README's Install section). The
`end-version` skill does this, compacts the changelog and commits a dated copy of the user's save file to the repo
root (`scripts/copy-personal-save.sh`, which reads the save's path from the gitignored `personal_save_file.txt`).
Release builds made for tests don't touch `Install/`.

## Tests

- In Git Bash, `hmex` and the PowerPC tests need
  `export PATH="/c/devkitPro/devkitPPC/bin:$PATH" DEVKITPRO=C:/devkitPro DEVKITPPC=C:/devkitPro/devkitPPC`.
- Unicorn goes in `build/test-deps`: `python -m pip install --target build/test-deps unicorn==2.1.4`.
- `python tests/test_<event>.py` builds `tests/<event>_probe.c`, which `#include`s the production event
  source, and runs it as PowerPC code. Some tests also run native routines from `build/Start.dol` and read
  data from `melee.iso`.
- `bash tests/run_settings_tests.sh` rebuilds the settings ELF and test DATs, then runs every suite. Run it
  after touching save code, shared headers or anything several events use.
- `tests/test_edgeguard.py` takes about 5 minutes, so that script skips it unless something it uses changed since it
  last passed (`tests/edgeguard_changed.py` says what). Don't run it otherwise. A release runs everything:
  `bash tests/run_settings_tests.sh --all`.
- `tests/test_menu.py` needs a full release build first, and `tests/test_menu_exit.py` a fresh build.
- Tests don't replace Dolphin. After a change, say what still needs checking in game.

## Saved settings

The save is almost full. [notes/SAVE-DATA-MEMORY-MAP.md](notes/SAVE-DATA-MEMORY-MAP.md) lists every bit and
what's free; update it with any change.

- Read and write through `TM_GetSetting` / `TM_SetSetting`. Never write save bytes directly.
- The field and preference enums in `src/settings.h` are append-only (`ASM/Globals.s` mirrors the fields).
- Never reorder a saved row's stored values or its serialized IDs to change a menu. The menu order can differ
  from the stored order (see `TC_PresetToSaved` in `src/techchase_logic.h`).
- A new setting in spare bits needs those bits to be 0 in every record that owns them, or a migration that
  clears them. Store it so 0 reads as its default, and it needs no version bump. Whole new bytes: see the
  map's "Adding something new".
- Never save live RNG, attempt counters or pointers. Load saved choices in `Event_Init` before placing
  anything, and set both `val` and `val_prev`.
- Score slot identities are fixed (`Events_ScoreIndex`). Never derive them from page lengths.

## Driving a CPU

- For a CPU to act on the frame an event's think decides it, set both the raw `cpu.*` input (which the next
  frame decodes) and the processed `input.*`, then call the current state's native IASA (`cb.IASA`), so the
  game's own checks decide. See `QueueInput` in `src/ledgechase.c`, `src/shield_training.c` and
  `src/techchase.c`. (Some comments say the think runs after CPU input decoding, Grabs-ercise's say before
  the input proc; this pattern works either way.)
- `input.down` is buttons newly pressed this frame. A fresh digital L/R from Wait or in shield starts a
  powershield (GuardReflect) instead of a plain shield.
- Native research: `GTME01.map` names the game's functions; disassemble `build/Start.dol` with
  `powerpc-eabi-objdump`; the Melee decomp is at github.com/doldecomp/melee; `PlCo.dat`'s `ftLoadCommonData`
  in `melee.iso` holds the input thresholds.

## Docs

- Update the event's doc in `docs/` (or its research in `notes/`), and DEVELOPMENT.md for a new
  implementation contract.
- Don't change `version.h` unless asked. `TM_GAME_ID` never changes.

## README changelog

Every user-facing change goes in the README changelog, under the current version's section (`TM_VERSION` in
`version.h`; newest version first).

- Write brief descriptions of features, organized by event, the way the existing sections are: **New
  events**, **Globals and all events**, **Event changes** (a sub-list per event) and **Program changes**.
- One concise bullet per feature. A later adjustment updates that feature's bullet instead of adding another.
- Keep the reason for a change in its bullet when there is one (what wasn't working, or what it's for): it's part of
  the summary and keeps the changelog in the user's voice. Tightening the README never drops a reason. Self-explanatory
  changes don't need one.
- No bugfix bullets for an event that's new in the current version. Fix it and, if what it does changed,
  update its description so the entry says what the event does now.
- Don't rewrite an older version's entries. A change to a feature from an earlier version gets a new bullet
  under that event in the current version.
- Take an item off "BUGS/FEATURES TO INVESTIGATE" once it's done.
- Each version's section ends with a line on the model it's made with ("For T13 I'm using Claude Opus 5.5 on
  Extra High.") and any notes the user adds after it. New bullets go above that line.

## Debugging

Development builds log with `TMLOG(...)` to the Dolphin and on-screen consoles (L/R+Z toggles it). `bp()` in C
gives a breakpoint symbol. Load `build/TMTE01.map` in Dolphin (Symbols > Load Other Map File).
