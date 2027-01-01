# Fox Upthrow Fuse (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays: [fox-upthrow-fuse.txt](fox-upthrow-fuse.txt) (**Fox Upthrow Fuse**). It's the fuse from Training Mode's [Fox Upthrow Followup Practice](../../docs/FOX-UPTHROW-FOLLOWUPS.md): a timer under Fox's feet for his whole up throw, so you know when to jump for the up air.

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

## What it shows

- **The fuse** burns from left to right and runs out on the first frame Fox can act.
- **Yellow** is the last 4 frames, so you can get ready. The rest is red.
- **It's longer on heavier characters,** since the throw is. How long Fox is stuck in it goes by the weight of whoever he's throwing, and never their percent:

| Frames | Thrown |
|---|---|
| 21 | Pichu |
| 23 | Jigglypuff, Mr. Game & Watch |
| 27 | Kirby |
| 29 | Fox |
| 31 | Falco, Pikachu |
| 33 | Marth, Mewtwo, Roy, Young Link |
| 34 | Ice Climbers |
| 35 | Peach, Sheik, Zelda |
| 36 | Ness |
| 38 | Dr. Mario, Luigi, Mario |
| 40 | Captain Falcon, Link |
| 42 | Ganondorf, Samus, Yoshi |
| 44 | Donkey Kong |
| 45 | Bowser |

It's for every Fox in the match, your opponent included. It doesn't color Fox, and it's only for the up throw.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [fox-upthrow-fuse.txt](fox-upthrow-fuse.txt) into the box, its `$` title line included, and click Add.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up. To update, add the new one and remove the old one.

It runs alongside every other code here. [Recovery Punish Timing](../recovery-punish-timing/README.md) and [Timing Fuses Only](../timing-fuses-only/README.md) have a fuse for every throw, over the thrower, so with one of those on Fox gets both.

## How it works

- **Hook:** `80080E30` (`lwz r30,44(r3)`), the fighter GX callback's seventh instruction, right after [Run Turnaround](../run-turnaround/README.md)'s. The code puts back `r28`, `r29` and the callback's stack frame, draws the fuse, then runs the first seven instructions and the rest of the callback.
- **When:** the fighter is Fox in state 221 (ThrowHi). It draws once a frame, before his model, with no depth test.
- **How long:** the up throw is 39 animation frames, played at 100 / the weight of whoever's thrown. The game keeps that speed in Fox's own state (`0x89C`), so the code steps it in floats the way the game does, and nothing's saved between frames. A rollback can't throw it off.

## Rebuild the text code

```sh
python scripts/build_fox_upthrow_fuse_gecko.py
```

It writes `fox-upthrow-fuse.txt` and `.gct`. The throw's length is in [src/throw_timing.h](../../src/throw_timing.h), and the fuse's sizes are in [src/recovery_punish.h](../../src/recovery_punish.h). Training Mode shares both.

## Tests

[tests/test_fox_upthrow_fuse_gecko.py](../../tests/test_fox_upthrow_fuse_gecko.py) runs the built code in a PowerPC emulator. It checks every frame of the throw on every weight in the game, that nothing else shows a fuse, the code alongside the other fighter codes, that every register is put back, and the hook against the disc.

```sh
python tests/test_fox_upthrow_fuse_gecko.py -v
```

It's also been watched in Slippi's playback on a real replay, alongside other codes. It hasn't been played with on netplay yet.
