# Recovery Punish Timing (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays: [recovery-punish-timing.txt](recovery-punish-timing.txt) (**Recovery Punish Timing**). It's for learning when you can hit a character out of its recovery without getting hit back. It's Training Mode's global [Recovery Punish Timing](../../docs/RECOVERY-PUNISH-TIMING.md), and both draw from the same code, [src/recovery_punish.h](../../src/recovery_punish.h).

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

If the colors over the character are too much, [Timing Fuses Only](../timing-fuses-only/README.md) has just the timers, for recoveries, smash attacks and invincibility in one code.

**The moves:** the side-Bs of Fox, Falco, Luigi, Pikachu, Pichu, Peach, Yoshi and the Ice Climbers, the ones Marth, Roy, Jigglypuff, Donkey Kong, Mario, Dr. Mario, Kirby, Captain Falcon and Ganondorf use in the air, Jigglypuff's Rollout, every up-B that recovers, air dodges (wavedashes too, until they land), Yoshi's double jump, the down-Bs Mario, Dr. Mario, Luigi, Captain Falcon and Ganondorf use in the air, Samus's, Link's and Young Link's grapples with no floor under them and how long they can hang, and every character's invincibility fuse. [Their frames](../../docs/RECOVERY-PUNISH-TIMING.md#the-moves). How each was worked out, and what's left out, is in [notes/RECOVERY-PUNISH-TODO.md](../../notes/RECOVERY-PUNISH-TODO.md).

## What it shows

While a character recovers, it's:

- **Green** while it's safe to hit
- **Magenta** while a hitbox is out that would hit you back
- **Cyan** while it can't be hit

A fuse over it burns through the windows, so you can see the next one coming.

**Getups, attacks, rolls and jumps from the ledge** show the same way, so you can see how long each one lasts and when you can hit it. The fuse ends on the first frame they can act, and it's longer for the slow versions from 100%. [Their frames](../../docs/RECOVERY-PUNISH-TIMING.md#ledge-options).

**The invincibility fuse** is cyan, just above that one, for every character with ledge or respawn invincibility left, Nana included:

- By itself, it's centered over the character and burns from left to right: 30 frames wide for the ledge, 60 for the respawn. The respawn's 120 frames burn through it twice. The first time, a spark crosses it but it stays full, since there's another pass to come.
- During a recovery, it starts at the recovery fuse's spark, so its end sits over the point in the move where they can be hit again.
- Walljumps and the like, on the same timers, show too. A throw's 8 frames are in the throw's own fuse.
- It doesn't tint the character, so the [Invincibility Overlay](../invincibility-overlay/README.md)'s and [Stoplight](../invincibility-stoplight/README.md)'s colors still show.

**Every throw** has a fuse over the thrower too, from its first frame to the first one they can act on: cyan for its 8 invincible frames, magenta while the throw itself would hit you, and green while you can hit them. It has no color over the character, since throws happen all the time. Most throws take longer on a heavier character. [Their frames](../../docs/RECOVERY-PUNISH-TIMING.md#throws).

**While Sheik, Zelda or Mewtwo is gone** in the middle of a teleport, nothing shows. The game hides where they're going, and a fuse over them would give it away. (Training Mode does show it, for practice.)

The fuses draw behind the character they're for, with no depth test, so the stage never hides them.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [recovery-punish-timing.txt](recovery-punish-timing.txt) into the box, its `$` title line included, and click Add.
3. **Turn off the Fox Up-B Fuse if you have it.** This does everything it does, and they hook the same place, so only one of them would run.
4. Keep Slippi's standard required codes enabled and restart the game.
5. When the code changes, the version after its name goes up. To update, add the new one and remove the old one.

It hooks `80080E20`, one instruction after the Invincibility Stoplight's, so it runs alongside every other code here but the Fox Up-B Fuse. [Smash Attack Timing](../smash-attack-timing/README.md) shows the same thing for smash attacks.

## How it works

It works like the [Fox Up-B Fuse](../fox-up-b-fuse/README.md#how-it-works), at the same hook, so the hook, the tint and the drawing are explained there. The moves are two tables in [src/recovery_punish.h](../../src/recovery_punish.h): each move's length and windows, and the action states that show it. The ledge options are [src/ledge_timing.h](../../src/ledge_timing.h)'s, and the throws are [src/throw_timing.h](../../src/throw_timing.h)'s. A teleport's middle holds its animation still, so there it reads the countdown the move keeps in its own variables (`0x2340`).

- **Timers:** the game counts down `0x1990` (the ledge, from 30) and `0x1994` (the respawn, from 120) every frame, hitlag included. The fuse is the longer one, read from the fighter each frame, so there's nothing to save and a rollback can't throw it off.
- **Two passes:** with more than 60 frames left the fuse stays full, and the spark is at what's left of the current 60.
- **Throws** play at a speed that goes by the weight of who's thrown, which the game keeps in the thrower's own state (`0x89C`), so the code works out the length from that. They also put 8 frames on the respawn timer as they start. In a throw (states 219-222), the timer counts only if it's more than the throw could have left there by that frame.

## Rebuild the text code

```sh
python scripts/build_recovery_punish_gecko.py
```

It writes `recovery-punish-timing.txt` and `.gct`. The moves, the fuses' sizes and their colors are in [src/recovery_punish.h](../../src/recovery_punish.h), which Training Mode shares.

## Tests

[tests/test_recovery_punish_gecko.py](../../tests/test_recovery_punish_gecko.py) runs all of the Fox Up-B Fuse's tint and fuse tests on this code, and draws every frame of every state in the table and of every ledge option, and every throw at its slowest and fastest. It also checks every frame of both timers vertex by vertex, both fuses together through a whole charge, throws, and that the Overlay's and Stoplight's colors still show.

## Known limits

- **It hasn't been checked in Dolphin yet.** It passes the emulator tests.
- **The fuses' heights** (18 and 21 units over their feet) are guesses that fit Fox. They're `FUSE_LIFT` and `INV_LIFT` in [src/recovery_punish.h](../../src/recovery_punish.h).
