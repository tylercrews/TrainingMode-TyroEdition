# Hitbox Trails Very Fast (Slippi Gecko code)

A standalone version of Tyro Edition's **Hitbox Trails: Very Fast** for vanilla NTSC 1.02 Melee, including Slippi netplay and replays. Every hitbox is drawn while it's out, and each frame it leaves a faint copy behind that fades within a third of a second. You can see where a move swept and where it hit, not just the frame you happened to catch.

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

## What it draws

- **Current frame:** each active hitbox as the game's own hitbox capsule (from where it was last frame to where it is now), mostly opaque.
- **Trail:** the copies from earlier frames, faint for 5 frames, then fading out over the next 15. A hitbox is gone 21 frames after its last frame. This is exactly Training Mode's Very Fast setting (`TMTrail_Alpha` in [src/trails.c](../../src/trails.c)).
- **Frozen hitboxes** (hitlag) stay one current capsule instead of stacking copies.
- **Colors:** the port color, the same as Training Mode's trails. CPUs are gray. A stronger hit shifts the color toward a brighter shade (3 damage or less is the plain color, 15 or more the full shade):

| P1 | P2 | P3 | P4 | CPU |
|---|---|---|---|---|
| Red → magenta | Blue → cyan | Yellow → orange | Green → neon green | Gray → white |

In teams, players take their team's color. Ice Climbers' Nana uses her player's color, and projectiles and other items use their owner's. An item with no owner in the match is gray.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [hitbox-trails.txt](hitbox-trails.txt) into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.

It hooks `8016E730`, StartMelee's first instruction. Every other code in this folder hooks inside StartMelee or elsewhere, so it can run alongside all of them: [Actionable Yellow-Green](../actionable/README.md), the [Invincibility Overlay](../invincibility-overlay/README.md) and [Stoplight](../invincibility-stoplight/README.md), the [Randall Overlay](../randall-overlay/README.md) and [Timer Minimap](../randall-timer-minimap/README.md), the [Blast Zone Overlay](../blast-zone-overlay/README.md), the [Double-Jump Height Indicators](../dj-height-indicator/README.md), the [Hop Peak Lines](../hop-peak-lines/README.md) and the [Up-B Overlays](../up-b-overlay/README.md).

## How it works

- **Hook:** `8016E730`, the first instruction (`mflr r0`) of StartMelee, which sets up every match. The code wraps the whole function: it runs the original from `8016E734`, then creates one GObj for the match. Slippi's own StartMelee hooks (`8016E748`, `8016E74C` and `8016E904`) and the other codes' still run, since the original code runs unchanged.
- **The GObj** has a process at priority 22, after fighters and items (the same as Training Mode's trails), and a GX link 5 draw. Its history of up to 128 capsules is allocated on the match heap (5 KB) and freed with the match.
- **Sampling:** once per frame of the match counter (MatchInfo `0x8046B6A0` + `0x24`, which the match update at `8016CD98` advances each unpaused frame), it records every active hitbox of every fighter (`8003418C`, both Ice Climbers) and every item (the item GObj list), like Training Mode's [src/trails_game.c](../../src/trails_game.c). Dead fighters are skipped. Colors come from each port's player block (`80453080`, `0xE90` apart).
- **Rollback:** each capsule is stamped with its match frame. When Slippi rolls back and replays frames, the code drops everything stamped at or after the frame being replayed before recording it again, so a rollback replaces the predicted frames instead of stacking them. That works whether or not Slippi's savestate restores the history along with the match heap. New capsules take an empty slot, or else the oldest, so replayed frames can't push visible trail out.
- **Drawing:** history first, then the current frame on top, with the game's hitbox capsule renderer (`80008FC8`, what Develop mode's hitbox display uses).

The fade, colors and damage shades come from [src/trails.c](../../src/trails.c), the same code Training Mode uses, so both always match. The source is [overlay.c](overlay.c) and [entry.S](entry.S). The C2 payload is position independent, with a one-time relocation of its data pointers, like the Invincibility Overlay's. Only a C2 code type is used, since Slippi's bootloader doesn't run Gecko conditionals.

## Rebuild the text code

With devkitPPC installed, from the repository root:

```sh
python scripts/build_hitbox_trails_gecko.py
```

It writes `hitbox-trails.txt` and `hitbox-trails.gct`. Compiler scratch files stay under `build/hitbox-trails-gecko`.

## Tests

[tests/test_hitbox_trails_gecko.py](../../tests/test_hitbox_trails_gecko.py) runs the built code in a PowerPC emulator, installed at two unrelated addresses the way the Gecko handler installs it. It checks:

- Match start runs the original StartMelee with its argument first, then creates the GObj, its zeroed history, process and draw, and preserves the registers it must.
- The Very Fast fade frame by frame, the capsule's ends and size, and that the current frame draws over its trail.
- Frozen hitboxes, port colors, gray CPUs, damage shades, Nana, dead fighters, inactive hitboxes, and items with a live, stale or missing owner.
- A paused frame is recorded once. A rollback, with or without the history restored, ends up drawing exactly what a run without the rollback draws, even rolling back 7 frames every frame.
- A full history keeps the newest 128 capsules, and other render passes draw nothing.
- When `melee.iso` is at the repo root, that the hook, the frame counter, the player blocks and the game functions match the disc.

The renderer is stubbed, so it checks what the code asks the game to draw, not the picture.

```sh
python tests/test_hitbox_trails_gecko.py -v
```

## Known limits

- **Untested in Dolphin and on Slippi.** It passes the emulator tests, but hasn't been run in the real game yet.
- **Busy screens.** More than 128 capsules inside 21 frames (lots of projectiles at once) drops the oldest trail first.
- **Possible hook conflict.** Another custom code that injects at `8016E730` would conflict.
