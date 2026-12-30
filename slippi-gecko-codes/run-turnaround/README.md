# Run Turnaround (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay: [run-turnaround.txt](run-turnaround.txt) (**Run Turnaround**). It's Training Mode's global Run Turnaround: a character flashes red for as long as they're turning a run around, so you notice when you dashed too long and got stuck in the slow one.

It only reads the game and changes how fighters are drawn, so it can't cause a desync. Your opponent doesn't need it.

## What it shows

- **Red, pulsing**, from the turnaround's first frame until it ends or you jump, crouch or otherwise get out of it.
- Turning around out of a dash (a dash dance) or standing still doesn't flash.
- It's for everyone in the match, your opponent included.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [run-turnaround.txt](run-turnaround.txt) into the box, its `$` title line included, and click Add.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up. To update, add the new one and remove the old one.

It runs alongside every other code here. [Actionable Yellow-Green](../actionable/README.md)'s yellow and green show over it. It shows over the other codes that color a character, the [Invincibility Overlay](../invincibility-overlay/README.md) included. In Training Mode the invincibility color shows instead, but here you might not have that code on.

## How it works

- **Hook:** `80080E2C` (`mr r29,r4`), the fighter GX callback's sixth instruction, right after Boost Grab Overlay's. The code puts back `r28` and the callback's stack frame, sets the tint, runs the first six instructions and the rest of the callback, then puts the colors back.
- **When:** the fighter's state is 19 (TurnRun).
- **The pulse** counts from the first frame it was drawn, by Slippi's frame counter, so it holds while the game is paused. It never touches the game's state, so a rollback can only shift the pulse.
- **Color and pulse:** [src/action_cues.h](../../src/action_cues.h), the same as Training Mode's.

## Rebuild the text code

```sh
python scripts/build_run_turnaround_gecko.py
```

It writes `run-turnaround.txt` and `.gct`.

## Tests

[tests/test_run_turnaround_gecko.py](../../tests/test_run_turnaround_gecko.py) runs the built code in a PowerPC emulator. It checks that only a run turnaround flashes, the pulse, pauses, rollbacks, the code alongside the other tint codes, that every color and register is put back, and the hook against the disc.

```sh
python tests/test_run_turnaround_gecko.py -v
```

It's also been watched in Slippi's playback on a real replay, alongside other codes. It hasn't been played with on netplay yet.
