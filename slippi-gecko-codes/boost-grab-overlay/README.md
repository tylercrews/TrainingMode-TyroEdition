# Boost Grab Overlay (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay: [boost-grab-overlay.txt](boost-grab-overlay.txt) (**Boost Grab Overlay**). It's for learning to boost grab on the best frame without having to look away from your character. It's Training Mode's global [Boost Grab Overlay](../../docs/BOOST-GRAB-OVERLAY.md), and both use the same code, [src/boost_grab.h](../../src/boost_grab.h).

It only reads the game and changes how fighters are drawn, so it can't cause a desync. Your opponent doesn't need it.

## What it shows

The character flashes:

- **Yellow** for a boost grab on the 1st frame, the worst one
- **Green** for the 2nd
- **Cyan** for the 3rd, the best one
- **Red** for a miss. In a dash attack, you pressed shield or grab too late. In a dash grab, shield came with or just before A, too early for a dash attack to come out

A dash grab you do on purpose with shield and A flashes red too, since the inputs are the same. One with just Z doesn't. [Why too early is on the dash grab](../../docs/BOOST-GRAB-OVERLAY.md#why-too-early-is-on-the-dash-grab).

It's for everyone in the match, your opponent included.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [boost-grab-overlay.txt](boost-grab-overlay.txt) into the box, its `$` title line included, and click Add.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up. To update, add the new one and remove the old one.

It runs alongside every other code here. [Actionable Yellow-Green](../actionable/README.md)'s yellow and green show over it, and it shows over the [Invincibility Overlay](../invincibility-overlay/README.md), the [Stoplight](../invincibility-stoplight/README.md) and the [recovery](../recovery-punish-timing/README.md) and [smash](../smash-attack-timing/README.md) timing codes.

## How it works

- **Draw hook:** `80080E28` (`mr r28,r3`), the fighter GX callback's fifth instruction, right after Smash Attack Timing's. The code gives the callback's stack frame back, sets the tint, runs the first five instructions and the rest of the callback, then puts the colors back.
- **Frame hook:** `8006D9F0` (`stw r0,4(r1)`), the second instruction of Fighter_procCamera, right after Actionable Yellow-Green's. It runs once per simulated frame for each fighter, after their inputs and state changes. It keeps every register.
- **Which frame:** the game counts the window down in the fighter's `0x2340`, but clears it as the grab starts. So the code remembers it from the frame before.
- **Rollback:** it keeps each fighter's last 16 frames by Slippi's frame counter, and always works from the frame before, so frames a rollback throws away don't count.

## Rebuild the text code

```sh
python scripts/build_boost_grab_gecko.py
```

It writes `boost-grab-overlay.txt` and `.gct`.

## Tests

[tests/test_boost_grab_gecko.py](../../tests/test_boost_grab_gecko.py) runs the built code in a PowerPC emulator, with the game's own dash attack check from `melee.iso` deciding every boost grab. It checks each frame's color, late and early misses, Z grabs, hitlag, rollbacks, the code alongside the other tint codes, that every color and register is put back, and the hooks against the disc.

```sh
python tests/test_boost_grab_gecko.py -v
```

## Known limits

- **It hasn't been checked in Dolphin or on Slippi yet.** It passes the emulator tests.
- **Slippi's frame counter:** the code needs Slippi's standard recording code, which is on by default. Without it, nothing flashes.
