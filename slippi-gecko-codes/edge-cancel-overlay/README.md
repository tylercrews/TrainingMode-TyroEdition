# Edge Cancel Overlay (Slippi Gecko code)

A standalone Slippi Gecko code for vanilla NTSC 1.02 Melee, including Slippi netplay and replays, for every character: [edge-cancel-overlay.txt](edge-cancel-overlay.txt) (**Edge Cancel Overlay**). It shows where to land by each edge so you slide off it, which skips the rest of your landing lag. The lines are [Edge Cancel Training](../../docs/EDGE-CANCEL-TRAINING.md)'s, and the same as Training Mode's global Edge Cancel Overlay.

It only reads the game and draws, so it can't cause a desync. Your opponent doesn't need it.

## What it draws

At every edge of the stage and its platforms, on the six legal stages, behind the characters:

- **A thick line on the floor, green to yellow: where to land.** Land anywhere on it, moving toward the edge it starts at, and you slide off. It's only there while you're in the air moving toward that edge, and it grows with your speed. Green saves the most frames and yellow the fewest.
- **A thin blue line:** how far the thick one goes at your top drift speed, so there's something to aim for from the ground.
- **A yellow arrow past the edge:** you're facing it, so you have to hold toward it to slide off. If you don't, you teeter, which ends the lag too but stops you on the edge. Facing away, you always slide off.

They're for the aerial or air dodge you're in, or your last one, since the less lag a landing has the closer you have to be. For aerials it's the lag with an L-cancel. It's a neutral air until you do something else.

It's your character's lines: online, the local player's; offline, every human player's, not CPUs'. Ice Climbers' are Popo's. They're hidden while you're dead, respawning, in knockback or teching. Fountain's platforms are followed as they move, and left out while they're low. Randall never has any.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste all of [edge-cancel-overlay.txt](edge-cancel-overlay.txt) into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on.
3. Keep Slippi's standard required codes enabled and restart the game.
4. When the code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

No other code in the parent folder uses its hook, `800222A4`, so it can run alongside any of them.

## How it works

- **Hook:** `800222A4`, the first instruction (`mflr r0`) of the function that loads `LbRf.dat`. Only StartMelee calls it (`8016E7C4`), once per match. The other codes have taken StartMelee's own instructions, so this one wraps a function it calls: it runs the whole original from `800222A8`, then creates one GObj for the match with a GX link 4 draw, and returns to StartMelee, which doesn't use the return value.
- **Drawing:** on the match camera's first pass (pass 0) of GX link 4, which it draws before the fighters (link 5) and items (6), with no depth test, so the stage never hides it and the fighters draw over it. Online is Slippi's in-game scene (major 8, minor 2) with its online data buffer (`R13 - 0x49E4`), whose first byte is the local port. Offline, a human is a port PlayerBlock_LoadSlotType (`8003241C`) gives 0.
- **The lines:** [src/edge_cancel_overlay.h](../../src/edge_cancel_overlay.h), which Edge Cancel Training and the global setting use too. How far you slide comes from your fighter's own friction and landing lag, so there's no table and it's one code for everyone. The game's rules are in [the edge cancel notes](../../notes/EDGE-CANCELS.md).
- **Rollback:** all it keeps between frames is which move each port did last. If Slippi rolls back an aerial, the lines are for the wrong move until your next one.

The C2 payload is position independent, with a one-time relocation of its data pointers, like the Powershield Bubble's. Only a C2 code type is used, since Slippi's bootloader doesn't run Gecko conditionals.

## Rebuild the text code

With devkitPPC installed, from the repository root:

```sh
python scripts/build_edge_cancel_gecko.py
```

It writes `edge-cancel-overlay.txt` and `.gct`. Compiler scratch files stay under `build/edge-cancel-overlay-gecko`. Rebuild it after changing `src/edge_cancel_overlay.h`, `src/stage_floors.h` or `ThreatLines_Slide` in `src/threat_lines.h`.

## Tests

[tests/test_edge_cancel_gecko.py](../../tests/test_edge_cancel_gecko.py) runs the built code in a PowerPC emulator, with the fighters and the stage's floors laid out in memory. It checks:

- Match start runs the original function first, then creates the GObj and its GX link 4 draw, relocates once, preserves the registers it must, and skips the draw if the GObj can't be made. No other code in the folder uses the hook.
- It draws the same lines as Edge Cancel Training's Free Play, which is built from the event's own source, for the same fighter on Battlefield and Yoshi's Story: each aerial and an air dodge, at different speeds both ways, facing either way. Those lines are checked against the game's own landings in [tests/test_edgecancel.py](../../tests/test_edgecancel.py).
- It draws only on pass 0 and the legal stages, and not while dead, respawning or in knockback, nor on a platform that's sunk into the stage, too narrow or switched off.
- Only your fighters: not a CPU, both of two humans, and online only the local player, even with other humans in the match.
- When `melee.iso` is at the repo root, that the hook is `mflr r0`, and only StartMelee calls it and ignores what it returns.

It hasn't been tried in Dolphin yet.
