# Smash Attack Timing (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays: [smash-attack-timing.txt](smash-attack-timing.txt) (**Smash Attack Timing**). It's for learning when a smash attack hits and how long you have to punish it. It's Training Mode's global [Smash Attack Timing](../../docs/SMASH-ATTACK-TIMING.md), and both draw from the same code, [src/smash_timing.h](../../src/smash_timing.h).

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

If the colors over the character are too much, [Timing Fuses Only](../timing-fuses-only/README.md) has just the timers, for recoveries, smash attacks and invincibility in one code.

## What it shows

During any character's forward, up or down smash, it's:

- **Green** while it's safe to hit
- **Magenta** while a hitbox is out that would hit you back
- **Cyan** while it can't be hit, from ledge or respawn invincibility it has left

A fuse over it burns through the smash and ends on the first frame it can act. Charging holds the fuse where it is. [Every character's frames](../../docs/SMASH-ATTACK-TIMING.md#the-frames).

The fuse draws behind the character it's for, with no depth test, so the stage never hides it.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [smash-attack-timing.txt](smash-attack-timing.txt) into the box, its `$` title line included, and click Add.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up. To update, add the new one and remove the old one.

It runs alongside every other code here, [Recovery Punish Timing](../recovery-punish-timing/README.md) and the [Fox Up-B Fuse](../fox-up-b-fuse/README.md) included.

## How it works

It works like the [Fox Up-B Fuse](../fox-up-b-fuse/README.md#how-it-works), so the tint and the drawing are explained there.

- **Hook:** `80080E24` (`stmw r27,140(r1)`), the fighter GX callback's fourth instruction, right after Recovery Punish Timing's. The callback has made its stack frame by then, so the code gives it back, wraps the rest of the callback, and makes it again.
- **The smashes** are a table of action states, each with its frames and hits. The code reads the fighter's state and animation frame, so charging and hitlag hold the fuse, and a rollback can't throw it off.

## Rebuild the text code

```sh
python scripts/build_smash_timing_gecko.py
```

It writes `smash-attack-timing.txt` and `.gct`. `python scripts/smash_timing.py --write` rewrites the table in [src/smash_timing.h](../../src/smash_timing.h) from `melee.iso`.

## Tests

[tests/test_smash_timing_gecko.py](../../tests/test_smash_timing_gecko.py) draws every frame of every smash in a PowerPC emulator and checks the tint and the fuse vertex by vertex. It also runs the code with Recovery Punish Timing, the Fox Up-B Fuse, the Invincibility Overlay, the Stoplight and Actionable, and checks the hook against `melee.iso`. [tests/test_smash_timing.py](../../tests/test_smash_timing.py) checks the table against the disc.

## Known limits

- **It hasn't been checked in Dolphin yet.** It passes the emulator tests.
- **Recovery Punish Timing's invincibility fuse** is centered over the character during a smash, instead of lined up with the smash's fuse as in Training Mode, since the two codes don't know about each other.
