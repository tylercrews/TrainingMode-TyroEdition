# Timing Fuses Only (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays: [timing-fuses-only.txt](timing-fuses-only.txt) (**Timing Fuses Only**). It's [Recovery Punish Timing](../recovery-punish-timing/README.md)'s and [Smash Attack Timing](../smash-attack-timing/README.md)'s timers in one code, without their green, magenta and cyan over the character, which can be overwhelming while you're playing.

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

## What it shows

Over any character, yours and your opponents':

- **Its recovery, its getup, attack, roll or jump from the ledge, its throw, or its smash attack:** a fuse that burns through the move from left to right. [The recoveries](../../docs/RECOVERY-PUNISH-TIMING.md#the-moves), [the ledge options](../../docs/RECOVERY-PUNISH-TIMING.md#ledge-options), [the throws](../../docs/RECOVERY-PUNISH-TIMING.md#throws) and [the smash attacks](../../docs/SMASH-ATTACK-TIMING.md#the-frames).
  - **Thick and magenta** is where it would hit you back.
  - **Thin and green** is where it's safe to hit.
  - **Thin and cyan** is where it can't be hit.
- **Its ledge or respawn invincibility:** a cyan fuse, just above that one. During one of those moves it's lined up with the move's fuse, so its end is over the frame they can be hit again. The two separate codes don't do that for smash attacks.

A few moves have no set end, so they only had a color and show nothing here: Luigi's and Pikachu's side-B charges (and Pichu's), Jigglypuff's Rollout, Yoshi's Egg Roll, Kirby falling with Final Cutter, Ness steering PK Thunder, and a grapple that's latched on but not hanging.

The fuses draw behind the character they're for, with no depth test, so the stage never hides them.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [timing-fuses-only.txt](timing-fuses-only.txt) into the box, its `$` title line included, and click Add.
3. **Turn off Recovery Punish Timing, Smash Attack Timing and the Fox Up-B Fuse.** This replaces all three. The first and last hook the same place, so only one of them would run, and Smash Attack Timing would bring its colors back.
4. **Turn off the [Invincibility Overlay](../invincibility-overlay/README.md) and [Stoplight](../invincibility-stoplight/README.md) too**, if you have them. They're colors with no timer, so this can't take them away.
5. Keep Slippi's standard required codes enabled and restart the game.
6. When the code changes, the version after its name goes up. To update, add the new one and remove the old one.

It hooks `80080E20`, and runs alongside every other code here.

## How it works

It wraps the fighter GX callback at the [Fox Up-B Fuse](../fox-up-b-fuse/README.md#how-it-works)'s hook, and draws the fuses just before the character's model, once a frame. The moves and the drawing are [src/recovery_punish.h](../../src/recovery_punish.h)'s, [src/ledge_timing.h](../../src/ledge_timing.h)'s, [src/throw_timing.h](../../src/throw_timing.h)'s and [src/smash_timing.h](../../src/smash_timing.h)'s, which Training Mode and the other two codes share. It never touches the character's colors.

## Rebuild the text code

```sh
python scripts/build_timing_fuses_only_gecko.py
```

It writes `timing-fuses-only.txt` and `.gct`. Rebuild it after a change to any of those headers, along with the other two codes.

## Tests

[tests/test_timing_fuses_only_gecko.py](../../tests/test_timing_fuses_only_gecko.py) runs it in a PowerPC emulator and draws every frame of every recovery, ledge option, throw and smash attack in the tables: each fuse vertex by vertex, and never a tint. It also checks every frame of both invincibility timers, how they line up with a move's fuse, that other codes' colors still show, and that nothing on the character changes.

## Known limits

- **It hasn't been checked in Dolphin yet.** It passes the emulator tests.
