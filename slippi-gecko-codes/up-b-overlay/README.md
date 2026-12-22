# Up-B Overlay B0XX (Slippi Gecko codes)

Standalone versions of the **B0XX Angles** from Tyro Edition's **Up-B Sweetspot** event, for vanilla NTSC 1.02 Melee, including Slippi netplay. There's one for each of the 7 characters that aim their up-B, with a dot where each of the B0XX's up-B angles sweetspots, at both ledges on the six legal stages, while that character is in the match (any port). All 7 can be on at once.

**The other Up-B Overlay codes are gone.** The regular ones, Fox's and Falco's Landing Line and their All-in-Ones are now each character's [Recovery Sweetspots](../recovery-sweetspots/README.md) code, with the side-B, double jump and the rest of that character's recoveries too. If you have one, swap it for that. These go alongside.

They only draw: they read the stage's ledges and which characters are playing, and never change game state, so they can't cause a desync. Your opponent doesn't need them. The marks stay put: where to up-B from only depends on the character and the ledge.

## Reading the marks

- **White X:** where you are when the ledge sits in the middle of your ledge-grab box. Get there at the end of your up-B and you grab the ledge.
- **White bar**, over the X at the top of the box. The game only checks for the ledge while you're moving down, and then grabs as soon as it can, so an up-B coming down grabs at the bar, on its way to the X.
- **Dots:** up-B from a dot and hold its input. The ones for angles that come down are measured from the bar, and the rest from the X.
  - **White** dots have no modifier: straight, or a diagonal.
  - **Blue** ones are Mod X or Mod Y on a diagonal, alone or with a C-button, which step 4.4 degrees at a time from 23 to 67, plus Mod X or Mod Y straight.
  - The teleports and Quick Attack go less far without B held, so their blue dots are with B (the B0XX's extended up-B angles), and they also get a **dim** dot for each without B, closer in.

The coordinates are the B0XX V3's, as [HayBox's Melee mode](https://github.com/JonnyHaystack/HayBox/blob/master/src/modes/Melee20Button.cpp) has them.

## The gaps

The event's ring, and the Recovery Sweetspots codes', leave out the 16.8 degrees either side of straight across, up and down. Melee reads a stick axis at or under 0.28 as 0, so near straight reads exactly straight, and the shallowest angle off it is 23/80 of the stick across with 76/80 along. No stick or controller can aim into a gap. Fox's and Falco's fill them with a faint red band. The teleports and Quick Attack go farther the more you tilt the stick, so theirs also has a dim edge, at the least tilt that still aims each way.

## The codes

Every point is relative to the ledge, so the marks are the same on all six stages. "Out" is away from the stage, and "down" is below the ledge. The bar is 8.5 down for Fox and Falco, 9.5 for Sheik, 4.5 for Zelda, 8 for Mewtwo, 6 for Pikachu and 3 for Pichu.

| Character | Code | Hook | White X | Guide |
| --- | --- | --- | --- | --- |
| Fox B0XX | [fox-b0xx-up-b-overlay.txt](fox-b0xx-up-b-overlay.txt) | `8016E7D8` | 6.50 out, 13 down | 39 dots |
| Falco B0XX | [falco-b0xx-up-b-overlay.txt](falco-b0xx-up-b-overlay.txt) | `8016E7D0` | 6.65 out, 13 down | 39 dots |
| Sheik B0XX | [sheik-b0xx-up-b-overlay.txt](sheik-b0xx-up-b-overlay.txt) | `8016E7BC` | 7.04 out, 15 down | 46 dots |
| Zelda B0XX | [zelda-b0xx-up-b-overlay.txt](zelda-b0xx-up-b-overlay.txt) | `8016E7B0` | 6.50 out, 10 down | 50 dots |
| Mewtwo B0XX | [mewtwo-b0xx-up-b-overlay.txt](mewtwo-b0xx-up-b-overlay.txt) | `8016E76C` | 7.07 out, 14 down | 46 dots |
| Pikachu B0XX | [pikachu-b0xx-up-b-overlay.txt](pikachu-b0xx-up-b-overlay.txt) | `8016E764` | 5.50 out, 11 down | 46 dots |
| Pichu B0XX | [pichu-b0xx-up-b-overlay.txt](pichu-b0xx-up-b-overlay.txt) | `8016E760` | 5.50 out, 6 down | 46 dots |

The dot counts are after merging spots under a unit apart: holding B moves Fox's and Falco's angles under half a degree, so they get one dot per angle.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste a code's whole text file into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on. You can paste several files one after another to add them together.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When a code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

On other stages they do nothing. Every code has its own hook, so they run alongside each other and every other code in this folder's parent.

## How it works

- **Hooks:** each code replaces one instruction in StartMelee, which runs once per match, and creates its own GObj with a GX link 5 draw callback, at priority 0. The 7 hooks (`8016E760` to `8016E7D8`) run before it loads the stage. They're unconditional instructions that aren't branches, with no float register live across them. The hook keeps every register the native code might still need, including `r0` and the link register, then runs the instruction it replaced.
- **Who's playing:** each frame the callback asks the game for each port's active fighter (`Player_GetEntity`, which follows Zelda and Sheik as they transform) and draws only if one of them is its character, whoever's playing it.
- **Ledges:** it calls the game's `Stage_GetLeftOfLineCoordinates` and `Stage_GetRightOfLineCoordinates` with the line IDs the Tyro events use. The game walks to the end of the floor and returns the live ledge, already scaled for stages like Battlefield and Yoshi's Story.
- **Drawing:** each code holds its shapes as a list of points for the right ledge, (out, up), and mirrors them for the left one. Depth testing is off through `HSD_StateSetZMode`, so nothing hides them. Dot size and colors are the event's.
- **Numbers:** [scripts/upb_overlay_numbers.py](../../scripts/upb_overlay_numbers.py) reads them from a vanilla ISO, the same way the event reads the live character data:
  - **White X:** out by half of (the ECB's front + the ledge-grab box's reach), down by the box's height above the feet. The event reads the ECB live while you stand on the platform. The codes use a fixed value, from posing each character's skeleton in its standing animation the way the game sizes the ECB.
  - **Bar:** half the box's height (`ftData + 0x44`, 0x18) above the X.
  - **Dots:** the B0XX's sticks (`B0XX_PLAIN`, `B0XX_MOD_B` and `B0XX_MOD` in the script) run through each up-B's own rule, as the event does: Fox and Falco go straight up below 0.5 of |x| + |y|, the rest below a 0.5 tilt, and the teleports' distance grows with the tilt.

The sources are one `.asm` per character, which the script writes, and the shared drawing code in [up-b-overlay.inc](up-b-overlay.inc), which the per-character Recovery Sweetspots codes use too. This folder sits outside `ASM/`, so the Tyro ISO build doesn't include it.

## Rebuild the text codes

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python -I scripts/upb_overlay_numbers.py melee.iso --write   # only when the shapes change
python scripts/build_upb_overlay_gecko.py
```

The first rewrites the `.asm` files from the ISO. The second assembles them with `bin/hgecko` into `build/up-b-overlay.gct`, then writes one text file per character. After a change to `up-b-overlay.inc`, run `scripts/build_recovery_sweetspots_gecko.py` too.

## Tests

[tests/test_upb_overlay_gecko.py](../../tests/test_upb_overlay_gecko.py) runs all 7 text codes in a PowerPC emulator, installed together the way the Gecko handler installs them. It checks that:

- Every hook creates its own GObj and then leaves every register as the instruction it replaced would have.
- Each legal stage draws the code's shapes at both ledges, mirrored for the left, with Fox's dots also worked out by hand.
- A code draws nothing until its character is in the match, and nothing on other stages or render passes.
- When `melee.iso` is at the repo root, each hook replaces exactly the instruction the vanilla DOL has there, the `.asm` files match what the ISO gives, and the stick deadzones are vanilla's 0.28.

[tests/test_upbsweetspot.py](../../tests/test_upbsweetspot.py) checks that the event draws the same dots as the script.

The game functions are stubbed and the GX writes are recorded, so it checks what the codes ask to draw, not the picture.

```sh
python tests/test_upb_overlay_gecko.py -v
```

## Known limits

- **Untested in Dolphin and on Slippi.** They pass the emulator tests, but haven't been run in the real game yet.
- **A fixed X.** The event moves the X with your ECB; these use a standing value, which can be a unit off for the widest characters.
- **The marks are for a standstill.** Knockback that's left keeps carrying you through the up-B, so when you're knocked down, you come up lower than the dot says by about v² / 0.102 for a speed v left (9 units at 1 a frame). It's gone soon after hitstun ends. See [the research notes](../../notes/UPB-SWEETSPOT-RESEARCH.md#knockback-t11).
- **B0XX V3 coordinates.** Older B0XX firmware, or a box with other coordinates, would need its own added to the script.
- **Vanilla only.** The numbers are fixed, so a mod that changes a character's up-B or ledge grab would need them rebuilt.
