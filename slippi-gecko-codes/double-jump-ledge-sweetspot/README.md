# Double Jump Ledge Sweetspot (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays, for every character: [double-jump-ledge-sweetspot.txt](double-jump-ledge-sweetspot.txt) (**Double Jump Ledge Sweetspot**). It's Training Mode's [DJ Sweetspot (You)](../../docs/DJ-SWEETSPOT.md) global setting: a line under each ledge showing where to double jump from to grab the ledge at the jump's peak, as low as you can, so your character doesn't stick its head up over the ledge.

One code covers the whole cast: the line is for whoever you play. It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

## What it draws

Under every ledge, a light red dotted line, the same dots as the [Hop Peak Lines](../whole-cast-hop-peak-lines/README.md)' highest double jump:

- **How high:** where the rings that pop up at your feet when you double jump show if the jump just gets you to the ledge. Face the ledge and double jump so the rings land on the line. From lower you miss the ledge, and from higher you rise over it before you grab. How fast you were falling doesn't matter, fastfalls included.
- **How far:** out from the ledge, and in under the stage, as far as your double jump can drift to the ledge from. Under the stage it stops where the stage would be in your way, so there's less of it on stages that go straight down under the ledge.
- **The mark:** a short dotted line at each ledge, going out from it as far as your ledge-grab box reaches. It's where your [Double Jump Height](../double-jump-height/README.md) line is when you're at the right height, so with that code on too, bring its red line level with the mark and double jump. If your line touches the mark, you're close enough to drift to the ledge too. Without that code, it's how high the top of your character gets (for Fox and Falco, a laser from the peak, and Samus a super missile).
- **Kirby and Jigglypuff:** the line is for their next jump in the air, so it and the mark move as they jump, in sparser dots each time. Their jumps have no rings, so it's where your feet are as you jump.
- **Whose:** online, only yours. Offline (or watching a replay), every human player's, not CPUs'. Two on the same character share a line. Zelda's and Sheik's swap as they transform.

It's behind the fighters and items, so it never covers a character. [The doc](../../docs/DJ-SWEETSPOT.md#each-characters) lists every character's height and reach, and how the game decides you grab.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [double-jump-ledge-sweetspot.txt](double-jump-ledge-sweetspot.txt) into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

The [Recovery Sweetspots](../recovery-sweetspots/README.md) codes have the same line and mark, only outside the ledge, so with both on they overlap.

It hooks `801A1134`, outside StartMelee, so it can run alongside every other code in this folder's parent, each character's [Hop Peak Lines](../hop-peak-lines/README.md) included, which hook later instructions of the same function.

## How it works

- **Hook:** `801A1134`, the first instruction (`mflr r0`) of InitializePause. Only StartMelee calls it (`8016E890`), once per match, after the stage and players are loaded. It runs the whole original from `801A1138`, then sets the match up, and returns to StartMelee, whose next call takes no arguments, so the return value goes unused.
- **Per match:** one GObj with a draw on GX link 4, and nothing else: no process and no memory of its own.
- **Drawing:** on the match camera's first pass (pass 0) of GX link 4, which it draws before the fighters (link 5) and items (6). [src/dj_sweetspot.h](../../src/dj_sweetspot.h), which Training Mode uses too, finds the ledges in the stage's live collision, then each line from its table of double jumps and the fighter's own ledge-grab box, and each mark from the Double Jump Height line's height ([src/jump_lines.h](../../src/jump_lines.h)). Each fighter's lines are one batch, 2 pixels wide with no depth test, so the stage never hides them, in the Double Jump Lines' default red lightened.
- **Whose:** online (Slippi's in-game scene, major 8, minor 2, with its online data buffer at `R13 - 0x49E4`), the local port's, that buffer's first byte. Otherwise each port PlayerBlock_LoadSlotType (`8003241C`) says is human, as the [Whole Cast Hop Peak Lines](../whole-cast-hop-peak-lines/README.md) do.
- **Rollback:** it keeps nothing between frames, so Slippi's rollback, which replays frames without drawing them, needs nothing done.

The C2 payload is position independent, with a one-time relocation of its data pointers, like the Air Dodge Ledge Lines'. Only a C2 code type is used, since Slippi's bootloader doesn't run Gecko conditionals. It's 9 KB, about 2.9 KB of it the double jumps' tables, and the draw uses about 2 KB of stack.

## Rebuild the text code

With devkitPPC installed, from the repository root:

```sh
python scripts/build_double_jump_ledge_sweetspot_gecko.py
```

It writes `double-jump-ledge-sweetspot.txt` and `.gct`. Compiler scratch files stay under `build/double-jump-ledge-sweetspot-gecko`. The color is `TM_LINE_DOUBLE_JUMP_DEFAULT` in `lines` in [overlay.c](overlay.c), an index into `LineColors` ([src/laser_lines.h](../../src/laser_lines.h)): change it there and rebuild for another.

## Tests

[tests/test_double_jump_ledge_sweetspot_gecko.py](../../tests/test_double_jump_ledge_sweetspot_gecko.py) runs the built code in a PowerPC emulator, with the game functions stubbed and each stage's collision from `melee.iso`. It checks:

- Match start runs the original function first, then makes the GObj and its GX link 4 draw, relocates once, preserves the registers it must, and stops if the GObj can't be had. No other code in the folder uses the hook, and Mario's Hop Peak Lines code, on the very next instruction, still runs.
- That it draws exactly what Training Mode's DJ Sweetspot (You) does, with the stage and fighter copied from Training Mode's own test of it: every character on every legal stage, each Pokémon Stadium form and Brinstar, and Kirby's and Jigglypuff's later jumps. Fox's line and mark on Final Destination are checked by hand too.
- Whose lines: online only the local player's, offline every human's in port order and no CPU's, and one line for two on the same character and jump.
- It draws only on pass 0, and nothing with no ledges, no collision or no fighter, for a fighter still being set up or one outside the cast. It reads nothing past the end of vanilla's fighter data (`0x23EC` bytes).
- That the hook is `mflr r0`, only StartMelee calls it, and what follows ignores what it returns, and the game functions match the map and MexTK's. With Slippi Launcher's netplay Dolphin installed, that Slippi's own codes leave the function alone.

```sh
python tests/test_double_jump_ledge_sweetspot_gecko.py -v
```

[tests/test_dj_sweetspot.py](../../tests/test_dj_sweetspot.py) checks the same lines in Training Mode, against the ISO.

## Known limits

- **Untested in Dolphin and on Slippi.** It passes the emulator tests, but hasn't been run in the real game yet.
- **Light red only.** Gecko codes can't read Training Mode's settings, so it's always the Double Jump Lines' default color: rebuild it for another.
- **It doesn't check that you still have your double jump.** The line stays up after you use it, as in Training Mode.
- **Vanilla only.** The double jumps' numbers are fixed, so a mod that changes the characters' jumps would need them rebuilt.
