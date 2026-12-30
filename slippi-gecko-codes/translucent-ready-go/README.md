# Translucent Ready GO (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay: [translucent-ready-go.txt](translucent-ready-go.txt) (**Translucent Ready GO**). The Ready and GO! at the start of a match are 50% see-through, so you can see the characters and platforms behind them. You can already move while GO! is up, and it covers most of the middle of the screen.

Ready's countdown bar and numbers are see-through too. GAME!, Time! and the other messages stay as they are.

It only changes how the two are drawn, so it can't cause a desync. Your opponent doesn't need it.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [translucent-ready-go.txt](translucent-ready-go.txt) into the box, its `$` title line included, and click Add.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up. To update, add the new one and remove the old one.

## How it works

- **Hook:** `802F6F74` (`lwz r3,0(r4)`) in `ifStatus_802F6EA4`, which makes the big messages, just before it loads the message's model. Ready is message 3 and GO! is 4.
- **The change:** it sets the opacity of every material in that model. GO!'s texture and one of Ready's ignore the material's opacity (`TEX_ALPHAMAP_BLEND` at 1.0), so theirs are changed to multiply by it (`TEX_ALPHAMAP_MODULATE`), like the others already do. The game already draws all of it with blending.
- It keeps no state of its own, and doing it twice changes nothing.

## Rebuild the text code

```sh
python scripts/build_translucent_ready_go_gecko.py
```

It writes `translucent-ready-go.txt` and `.gct`. For more or less see-through, change `OPACITY` in the script first: 1 is the game's own and 0 is invisible.

## Tests

[tests/test_translucent_ready_go_gecko.py](../../tests/test_translucent_ready_go_gecko.py) runs the built code in a PowerPC emulator on every message's model from `melee.iso`. It checks that every piece of Ready and GO! changes, that nothing else does, and the hook against the disc.

```sh
python tests/test_translucent_ready_go_gecko.py -v
```

It's also been watched in Slippi's playback on a real replay, next to the original. It hasn't been played with on netplay yet.
