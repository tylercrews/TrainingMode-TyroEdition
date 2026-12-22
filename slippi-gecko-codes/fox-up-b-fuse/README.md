# Fox Up-B Fuse (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays: [fox-up-b-fuse.txt](fox-up-b-fuse.txt) (**Fox Up-B Fuse**). It's for learning when you can hit a Fox out of his up-B. The charge's fire doesn't hit from its first frame to its last: there are frames at the start, and more at the end before he launches, where he's on fire but has no hitbox. This shows you those windows on any Fox, yours, a CPU's or your opponent's, and shows the next one coming.

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

In Training Mode it's the global **Recovery Punish Timing** setting, which Edgeguard Training has a row for too ([docs/RECOVERY-PUNISH-TIMING.md](../../docs/RECOVERY-PUNISH-TIMING.md)). Both draw from the same code, [src/recovery_punish.h](../../src/recovery_punish.h). The [Recovery Punish Timing](../recovery-punish-timing/README.md) code has this and more, so use one or the other.

## What it shows

While a Fox charges his up-B, on the ground or in the air:

| Frames | Fox is | The fuse |
|---|---|---|
| 1-19 | **Green**: no hitbox, you can hit him | thin, green |
| 20-32 | **Magenta**: the fire hits, a hitbox every other frame (7 hits) | thick, magenta |
| 33-42 | **Green** again: no hitbox until he launches | thin, green |

On frame 43 he launches, and it's gone.

- **The tint** colors Fox himself: green while hitting him is safe, magenta while his fire would hit you back, cyan while he can't be hit. The gaps between the fire's hits are a frame each, too short to time, so it's one magenta window.
- **The fuse** floats over his head and shows the whole charge at once: the three windows side by side, each as long as it lasts (0.4 units a frame, 17.2 across), burning down from the left. A bright spark marks where it's burning now, and what's left of each window stays lit in its color. A dark backing shows the whole charge, so the burnt part still reads as a timeline. You can see how close the next window is before it starts, which a countdown can't show: a number that changes every frame (or every tenth of a second) is too fast to read, and by the time you react to the tint changing, the 10-frame end window is mostly gone.
- **Colorblind**: green and magenta, not green and red, so red-green colorblindness can still tell them apart. The windows also read without color: the fire's part of the fuse is twice as thick as the rest.
- **Invincible Fox**: while he's invincible or intangible (respawn invincibility, or ledge invincibility left after dropping from the ledge), he can't be hit, so he's cyan instead of green, over the [Invincibility Overlay](../invincibility-overlay/README.md)'s and [Stoplight](../invincibility-stoplight/README.md)'s colors if you have them. His fire is still magenta, since it would still hit you.

The fuse draws behind Fox, so his model and his flames draw over it, with no depth test, so the stage never hides it. It's the same for every Fox in the match. Falco's up-B charge has no hitbox at all, so it isn't covered.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [fox-up-b-fuse.txt](fox-up-b-fuse.txt) into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

It hooks `80080E20`, the instruction after the [Invincibility Overlay](../invincibility-overlay/README.md)'s (`80080E18`) and the [Invincibility Stoplight](../invincibility-stoplight/README.md)'s (`80080E1C`), so it runs alongside them and every other code in this folder's parent, [Actionable Yellow-Green](../actionable/README.md) included.

## How it works

- **The windows:** `PlFx.dat`'s SpecialHiHold (state 353, on the ground) and SpecialHiHoldAir (354) run the same script: from script frame 20, seven times a one-frame hitbox and a frame without, then nothing until the 43-frame animation ends. A script event at frame F is in effect from animation frame F, which is also the move's frame, since the charge runs its first animation frame as it starts. The game ends it on the frame its animation reaches 43 (`HSD_AObjInterpretAnim` stops it there, and `ftAnim_IsFramesRemaining` then launches the up-B). So the code reads Fox's animation frame (`0x894`): 0-19 green, 20-32 magenta, 33-42 green. It doesn't count frames itself, so hitlag freezes it and a rollback can't throw it off.
- **Hook:** `80080E20`, the third instruction (`stwu r1,-160(r1)`) of the fighter GX callback, FighterGX_OnscreenDraw, which every fighter uses. Its `mflr r0` and `stw r0,4(r1)` have already saved the return address, so the code can wrap the rest of the callback, like the Invincibility Stoplight one instruction earlier: it runs the displaced `stwu` and the original code from `80080E24`, which returns to it. With the Overlay and Stoplight codes on, each wraps the next: the Overlay's tint, then the Stoplight's, then this one's, and each puts back what it found.
- **Tint:** the Invincibility Stoplight's: it turns off all three of Fox's color overlays, sets the one the game draws (`800C0658` picks it) to green, magenta or cyan at alpha 150, draws, and restores all three byte-for-byte. Invincible is the Invincibility Overlay's test: the effective hurt status (`8007B868`) above 0, or every hurtbox intangible.
- **Fuse:** one batch of quads, drawn in the same callback just before Fox's model, with the viewing matrix of the camera that's drawing and no depth test. The match camera calls the callback several times a frame: for passes 0 and 1 twice, then pass 2. The game draws the model only on the calls where the camera's flag (`80031060`, the low bits of its byte `0x398`) is 0, so the fuse draws on pass 0 with the flag at 0: once a frame. It's 18 units over Fox's feet, the line colors' Green (141 255 110) and Magenta (255 80 255) at alpha 230, premultiplied like the lines.

The C2 payload is position independent, with a one-time relocation of its data pointers, like the Invincibility Stoplight's. Only a C2 code type is used, since Slippi's bootloader doesn't run Gecko conditionals.

## Rebuild the text code

With devkitPPC installed, from the repository root:

```sh
python scripts/build_fox_up_b_fuse_gecko.py
```

It writes `fox-up-b-fuse.txt` and `.gct`. Compiler scratch files stay under `build/fox-up-b-fuse-gecko`. The windows, the fuse's size and its colors are in [src/recovery_punish.h](../../src/recovery_punish.h), which [overlay.c](overlay.c) includes, so a change there changes Training Mode's Recovery Punish Timing too.

## Tests

[tests/test_fox_up_b_fuse_gecko.py](../../tests/test_fox_up_b_fuse_gecko.py) runs the built code in a PowerPC emulator, in a stand-in fighter GX callback with the real one's frame. It checks:

- The tint the renderer gets on every frame of the charge, on the ground and in the air: 20 green, 13 magenta, 10 green, and cyan instead of green for an invincible or intangible Fox. Nothing for any other state or character, or for a dead, sleeping or invisible Fox.
- The color overlays come back byte-for-byte, the registers it must keep are kept, at two allocations, and with the Invincibility Overlay, Stoplight and Actionable codes installed this one's tint wins during the charge.
- The fuse, vertex by vertex, on frames through all three windows and wherever Fox is, with no depth test, drawn once: only on pass 0 with the camera flag at 0, before Fox's model.
- When `melee.iso` is at the repo root, the callback's instructions at the hook and its exit, its camera flag check and `80031060`, Fox's state table (states 353 and 354 run subactions 307 and 308), and `PlFx.dat`'s charge: both animations 43 frames, the hitbox out on animation frames 20, 22, ... 32.

## Known limits

- **The cyan tint (T14) hasn't been checked in Dolphin yet.** It passes the emulator tests.
- **The fuse's height** (18 units over his feet) is a guess at clearing the flames; it's `FUSE_LIFT` in [src/recovery_punish.h](../../src/recovery_punish.h).
