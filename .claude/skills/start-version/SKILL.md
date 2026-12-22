---
name: start-version
description: Starts the next version after the last T-branch merged to main. It makes the new T-branch (like T14) from main, bumps TM_VERSION in version.h, adds the version's README changelog section with a line on the model and effort it's made with, moves the BUGS/FEATURES TO INVESTIGATE list to the version after it, builds, commits and pushes. Use it whenever the user asks to start, begin, set up or bump to a new version or T-branch (like "start T14" or "set up the branch and version for T14"), or to increment the version.
---

# Start a version

Each version lives on its own T-branch (`T13`, `T14`, ...) that the user merges into main when it's done (the
`end-version` skill wraps it up first). Starting the next one bumps everything that names the version in
progress, so the next build and the changelog say the new version, and the to-do list says the one after it.

## Before starting

- The previous T-branch should already be merged into main: `git merge-base --is-ancestor T<N> main`. If it
  isn't, ask the user before going on, because branching from main would leave its work out.
- `git fetch origin`. The user sometimes edits the README on GitHub, so if main is behind `origin/main`,
  fast-forward it (`git merge --ff-only origin/main` with main checked out). If the two have diverged, stop and
  tell the user.
- The main checkout should be clean. If it has uncommitted changes, ask the user what they belong to. Never
  stash, reset or commit them yourself.
- The next version adds one to the T number in `TM_VERSION`: `V1.4.1T13` becomes `V1.4.1T14`. Keep the base
  version (`1.4.1`) unless the user gives a new one. Never change `TM_GAME_ID`.

## Steps

Work in the main checkout instead of a worktree: it has to have the new T-branch out, since every session's
worktree branches from whichever T-branch it has out (CLAUDE.md, Worktrees), and nobody else has work on a
branch that's just been made.

1. **Branch.** `git checkout -b T<N+1> main`.
2. **Version.** Change the `TM_VERSION` line in `version.h`. It's the only place to change: it sets the in-game
   labels, disc title, memory card caption, ISO name and patchers (DEVELOPMENT.md).
3. **Changelog.** In the README, add an empty `### T<N+1> (<TM_VERSION>) - *YYYY-MM-DD*` heading with today's
   date, above the previous version's heading. If that heading still shows only its start date, add today's
   as its end date, the way the others read (`*2026-12-15 - 2026-12-17*`).
4. **Model note.** Under the new heading, after a blank line, put one short line naming the model and effort
   this version is being made with, like the ones at the bottom of the earlier sections: `For T14 I'm using
   Claude Opus 5.5 on Extra High.` The model is the one you're running as. The effort is `effortLevel` under
   `modelSettings.<model id>` in `~/.claude/settings.json` (a project `.claude/settings*.json` overrides it):
   `low`, `medium`, `high`, `xhigh` and `max` read as Low, Medium, High, Extra High and Max. If it isn't set
   there, or the user picked another for this session, ask. Keep it to that one line. The longer notes in some
   sections are the user's own, written once a version's done. The version's bullets go above this line as
   they come in (CLAUDE.md, README changelog).
5. **To-do list.** The `## BUGS/FEATURES TO INVESTIGATE WORKING IN T...` heading names the version after the one
   in progress, since it's what's left to do next: while T14 is in progress it says T15. So starting `T<N+1>`,
   set it to `T<N+2>`, whatever it says now. Leave the items themselves alone, including any that mention an
   older version ("in since T11"), but tell the user about any that look finished in the last version.
6. **Build.** `version.h` is a shared header, so this is a full build: `./build.sh melee.iso &&
   scripts/copy-to-dolphin.sh` (on Windows, CLAUDE.md's MSYS2 command). It writes `TM-Tyro-<TM_VERSION>.iso`.
   The copy has a new name too, so the previous version's ISO stays in the Dolphin folder beside it.
7. **Commit** only `version.h` and `README.md`, with a message like "starting t14, bumping the version to
   V1.4.1T14 and adding its changelog section", followed by the user's prompt as CLAUDE.md's Committing
   section says. Push the new branch with `git push -u origin T<N+1>`. Don't push main.
8. **Report** the new branch, the version, the model note, the build and copy, and that the old version's ISO
   is still in Dolphin if they want to delete it. Say what to check in game: the version label shows the new
   version, and saved settings still load (the save's game ID didn't change).
