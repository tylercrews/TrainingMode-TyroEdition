# Randall Overlay (Slippi Gecko code)

A standalone version of Tyro Edition's **Randall Overlay** for vanilla NTSC 1.02 Melee, including Slippi netplay. On Yoshi's Story it draws Randall's platform as a bright line, with a translucent cloud outline under it. Both stay visible while Randall passes behind the stage.

It only draws: it reads the stage's collision data and never changes game state, so it can't cause a desync. Your opponent doesn't need it.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [randall-overlay.txt](randall-overlay.txt) into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When a code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

On other stages it does nothing. It can run alongside [Actionable Yellow-Green](../actionable/README.md): that code hooks `800805C8` and `8006D9EC`, this one `8016E8C8`. It also runs alongside the [Randall Timer Minimap](../randall-timer-minimap/README.md) (`8016E750`), which draws a map of Randall's loop through the match timer.

## How it works

- **Hook:** `8016e8c8` (StartMelee) runs once per match and creates one GObj with a GX link 5 draw callback. The replaced instruction is `lwz r12, 0x44(r31)`.
- **Finding Randall:** each frame on Yoshi's Story, the callback looks up map GObj 2. It finds the collision group whose joint is Randall's root joint or one of its descendants.
- **Drawing:** it draws that group's floor lines, and three ellipses sized to the group's vertex bounds. Depth testing is disabled through `HSD_StateSetZMode`, so HSD's state cache stays consistent.
- **Fallback:** if no collision group matches, it draws a circle at the cloud's root joint.

The source is [Randall Overlay.asm](Randall%20Overlay.asm). This folder sits outside `ASM/`, so the Tyro ISO build doesn't include it; Tyro has its own C version (`src/stage_overlay_game.c`).

## Rebuild the text code

Run from the repository root in devkitPro's MSYS2 shell:

```sh
./bin/hgecko.exe slippi-gecko-codes/randall-overlay build/randall-overlay.gct
```

Then convert the `.gct` to text lines: drop the 8-byte `00D0C0DE00D0C0DE` header and the `F000000000000000` footer, and print the rest as `XXXXXXXX XXXXXXXX` pairs in `randall-overlay.txt`, under its `$` name line and its two `*` description lines. Last, `python -I scripts/gecko_versions.py` puts the code's version in its name: one past the last commit's if the code changed.

## Known limits

- **Untested on Slippi.** It was built against the vanilla DOL, but hasn't been run there yet.
- **Possible hook conflict.** Another code that also injects at `8016e8c8` would conflict. Slippi's own codes are not known to use this address.
