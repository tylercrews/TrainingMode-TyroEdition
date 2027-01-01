# Recovery Sweetspots (Slippi Gecko codes)

Training Mode's [Recovery Sweetspots](../../docs/RECOVERY-SWEETSPOTS.md) for vanilla NTSC 1.02 Melee, including Slippi netplay and replays: where to start every recovery from to grab the ledge, at both ledges of the six legal stages. Put your feet on a mark, do the move toward the stage, and you grab.

There are two versions:

- **On screen**, [on-screen-recovery-sweetspots.txt](on-screen-recovery-sweetspots.txt) (**Recovery Sweetspots On Screen**): one code for whoever's in the match, your opponents included. That's Training Mode's **Everyone**.
- **Per character**, [one code each](#the-codes) for all 26: just that character's, whoever plays them, with the X and the dim marks. That's Training Mode's **You**. Enable the ones for the characters you play. They can all be on at once, and each stays hidden until its character is in the match.

Use one version or the other. With both on, a character's marks draw twice, one over the other.

They only draw: they read the stage's ledges and who's playing, and never change game state, so they can't cause a desync. Your opponent doesn't need them.

**They replace the [Up-B Overlay](../up-b-overlay/README.md) codes**, regular, Landing Line and All-in-One, which only had the up-B and only 17 characters. Take those off. The B0XX ones are still there, to add alongside.

## Reading the marks

| Move | Looks like | Shade, in blue |
| --- | --- | --- |
| Up-B you aim (Fox, Falco, Sheik, Zelda, Mewtwo, Pikachu, Pichu, Ness) | a ring: up-B from it, straight at the X | blue |
| Pikachu's and Pichu's up-B with both zips | a second line outside the ring: the farthest away both zips can sweetspot the ledge from | blue |
| Every other up-B | a dot, the fastest grab, and a line on from it to the slowest | blue |
| Side-B | a thick bar | sky blue |
| Double jump | a dotted line, where the jump's rings show, and a short one at the ledge, where your [Double Jump Height](../double-jump-height/README.md) line goes | pale blue |
| Air dodge | a dashed line | cyan |
| Grapple (Samus, Link, Young Link) | a thin slanted line, dim lower down | ice blue |
| Down-B, mashed (Mario, Dr. Mario, Luigi) | two thin lines | dark blue |
| Fox's and Falco's Landing Line | a thin line under the ring | pink |
| [Farthest up-B](../../docs/RECOVERY-SWEETSPOTS.md#the-farthest-up-b) (Fox, Falco) | a dot with an arrow: up-B from the dot, aimed the way the arrow points | blue |
| [Up-B kills you](../../docs/RECOVERY-SWEETSPOTS.md#where-up-b-kills-you) (Fox, Falco) | a line of tiny Xs all along the bottom, with big ones under it | blue |
| [Up-B up Yoshi's wall](../../docs/RECOVERY-SWEETSPOTS.md#from-straight-below-on-yoshis-story) (Fox, on Yoshi's Story) | a dot with an arrow beside the wall, over the Xs | blue |
| [Platform edge cancels](#platform-edge-cancels) (Fox, Falco) | a triangle in the air by each platform edge | sky blue |

- **The shape is the move and the color is whose it is:** yours are always shades of blue, and your opponents' are shades of red. Online you're the local player, whatever port that is, and offline (or in a replay) the human on the lowest port. In teams, your teammates' are blue too.
- **On screen** leaves out the X, the dim marks (but a grapple's) and the Landing Line, so 4 characters at once stay readable. Yours draw over your opponents'. Zelda's and Sheik's swap as they transform.
- **Two on the same character** share one set, in blue if either is you or your teammate.
- **They never move.** A mark depends on the character and the ledge, not on where you are, your knockback or your DI. It's for a move done from a standstill, held toward the stage, so any speed you already have adds to it.
- **Lines are the lowest you can be.** From a little over a side-B, double jump, air dodge or down-B line you still grab, on the way down after. From under it you don't.
- **Dim marks** are a shorter version of the move, or an up-B held toward the stage: Fox's and Falco's three shortened side-Bs, an unsmashed Green Missile or Skull Bash, and Mario's up-B turned in.
- **A grapple's line** is the farthest away it reaches the side of the stage from, on whichever stage makes it hardest. It slants because the stage's side goes in as you get lower. Anywhere closer in works too, until you're right by the wall. Press A as soon as it latches: from the top half you grab the ledge, and from lower you hop up the wall. The dim part doesn't work on Battlefield, whose side turns into a ceiling there.
- **The X** is where the up-B has to put you, and the bar over it where one coming down grabs. The ring's gaps are angles the stick can't aim, [as before](../up-b-overlay/README.md#the-gaps), with a tick for holding straight.
- **Both zips:** Pikachu's and Pichu's ring is only how far the first zip goes. The line outside it is the farthest both can sweetspot the ledge from, [with the right two angles](../../docs/RECOVERY-SWEETSPOTS.md#both-zips).
- **The Landing Line** is the lowest Fox or Falco can up-B from and still land on the stage, for each angle up toward it. From above it, aim just over the ledge.
- **The arrow** is the farthest out Fox or Falco can be, level with the stage, and still [make the ledge with up-B](../../docs/RECOVERY-SWEETSPOTS.md#the-farthest-up-b), and the angle that does it: about 18 degrees up, close to the shallowest the stick can aim that isn't flat.
- **The line of tiny Xs** along the bottom is your last call to [up-B](../../docs/RECOVERY-SWEETSPOTS.md#where-up-b-kills-you), and the big Xs fill in under it. Fox and Falco sink as they charge, which drops them into the blast zone. The line is two frames of falling over where that kills you, so there's time to press, and so it's on screen before you reach it.
- **The arrow by Yoshi's Story's wall** is Fox's angle [from straight below the ledge](../../docs/RECOVERY-SWEETSPOTS.md#from-straight-below-on-yoshis-story), since a straight up sweetspot would start under the blast zone there: about 61 degrees up, into the wall, from just over the Xs. How far out you are doesn't matter.
- **The dots at the ledge** go with the Double Jump Height line, which follows you in the air. Bring it level with them and double jump, and you grab the ledge at the jump's peak. If your line touches them, you're close enough to drift there too. It's the same mark as the [Double Jump Ledge Sweetspot](../double-jump-ledge-sweetspot/README.md) code's.
- Kirby's and Jigglypuff's double jump line and dots are for the first of their five.
- **Left out:** Yoshi's and Jigglypuff's up-B, which don't recover, and moves that don't get you to the ledge. The [checklist](../../notes/RECOVERY-SWEETSPOT-TODO.md) has every move and why.
- They're behind the fighters and items, so they never cover a character.

The [Double Jump Ledge Sweetspot](../double-jump-ledge-sweetspot/README.md) code draws the same double jump line and dots at the ledge, and more (it follows the jumps you have left), and the [Air Dodge Ledge Lines](../airdodge-ledge-lines/README.md) the same air dodge line. With those on too, the two just overlap.

## Platform edge cancels

Fox's and Falco's codes, and the on-screen one, also mark [where to start a side-B](../../docs/RECOVERY-SWEETSPOTS.md#platform-edge-cancels) that lands on a platform and slides off its edge, which skips the landing lag. It's a thin triangle about 64 to 84 units back from the edge (Falco's 57 to 77), at about the platform's height. Start a full side-B toward that edge with your feet in it, from a standstill, and hold that way as you land.

Every edge of every platform has one, wherever it is right now, but Randall's. A platform's triangles are for its far edge, so they're usually off its other side. Final Destination has no platforms, so nothing shows there.

## The codes

| Character | Code | Hook |
| --- | --- | --- |
| Everyone on screen | [on-screen-recovery-sweetspots.txt](on-screen-recovery-sweetspots.txt) | `80036DD8` |
| Fox | [fox-recovery-sweetspots.txt](fox-recovery-sweetspots.txt) | `8016E898` |
| Falco | [falco-recovery-sweetspots.txt](falco-recovery-sweetspots.txt) | `8016E89C` |
| Marth | [marth-recovery-sweetspots.txt](marth-recovery-sweetspots.txt) | `8016E8A0` |
| Sheik | [sheik-recovery-sweetspots.txt](sheik-recovery-sweetspots.txt) | `8016E8A4` |
| Captain Falcon | [falcon-recovery-sweetspots.txt](falcon-recovery-sweetspots.txt) | `8016E8CC` |
| Peach | [peach-recovery-sweetspots.txt](peach-recovery-sweetspots.txt) | `8016E908` |
| Pikachu | [pikachu-recovery-sweetspots.txt](pikachu-recovery-sweetspots.txt) | `8016E91C` |
| Samus | [samus-recovery-sweetspots.txt](samus-recovery-sweetspots.txt) | `8016E920` |
| Luigi | [luigi-recovery-sweetspots.txt](luigi-recovery-sweetspots.txt) | `8016E924` |
| Mario | [mario-recovery-sweetspots.txt](mario-recovery-sweetspots.txt) | `8016E928` |
| Dr. Mario | [drmario-recovery-sweetspots.txt](drmario-recovery-sweetspots.txt) | `8016E92C` |
| Ganondorf | [ganondorf-recovery-sweetspots.txt](ganondorf-recovery-sweetspots.txt) | `8016E80C` |
| Mewtwo | [mewtwo-recovery-sweetspots.txt](mewtwo-recovery-sweetspots.txt) | `8016E804` |
| Zelda | [zelda-recovery-sweetspots.txt](zelda-recovery-sweetspots.txt) | `8016E800` |
| Roy | [roy-recovery-sweetspots.txt](roy-recovery-sweetspots.txt) | `8016E7F8` |
| Pichu | [pichu-recovery-sweetspots.txt](pichu-recovery-sweetspots.txt) | `8016E7F4` |
| Kirby | [kirby-recovery-sweetspots.txt](kirby-recovery-sweetspots.txt) | `8016E7EC` |
| Donkey Kong | [dk-recovery-sweetspots.txt](dk-recovery-sweetspots.txt) | `8003068C` |
| Bowser | [bowser-recovery-sweetspots.txt](bowser-recovery-sweetspots.txt) | `80030690` |
| Link | [link-recovery-sweetspots.txt](link-recovery-sweetspots.txt) | `80030694` |
| Young Link | [younglink-recovery-sweetspots.txt](younglink-recovery-sweetspots.txt) | `80030698` |
| Ness | [ness-recovery-sweetspots.txt](ness-recovery-sweetspots.txt) | `8003069C` |
| Mr. Game & Watch | [gameandwatch-recovery-sweetspots.txt](gameandwatch-recovery-sweetspots.txt) | `800306A0` |
| Ice Climbers | [iceclimbers-recovery-sweetspots.txt](iceclimbers-recovery-sweetspots.txt) | `800306A4` |
| Yoshi | [yoshi-recovery-sweetspots.txt](yoshi-recovery-sweetspots.txt) | `800306A8` |
| Jigglypuff | [jigglypuff-recovery-sweetspots.txt](jigglypuff-recovery-sweetspots.txt) | `80030718` |

Ice Climbers' is Popo's: his up-B and side-B marks are for when he's alone. With Nana, the up-B goes from under the blast zone on most stages, and the side-B from about 98 under the ledge.

## Install

1. Open Slippi Launcher → Settings → Netplay → Manage Gecko Codes → Add.
2. Paste a code's whole text file into the box, its `$` title line included, and click Add. The launcher names the code from the `$` line, and says "Invalid Gecko code" without it. The `*` lines become its description, and it's added switched on. You can paste several files one after another to add them together.
3. Take off any old Up-B Overlay code that isn't a B0XX one.
4. Keep Slippi's standard required codes enabled and restart the game.
5. When a code changes, the version after its name goes up, like **v2**, so the same name and version is the same code. To update, add the new one and remove the old one: they hook the same place, so only one of them would run.

On other stages they do nothing. Every code has its own hook, so they run alongside each other and every other code in this folder's parent.

## How it works

- **The marks** are [src/recovery_spots.h](../../src/recovery_spots.h)'s, which Training Mode draws, so they're always the same. `scripts/recovery_spots.py` measures them by flying each move with the game's own code.
- **On screen** is that header compiled as it is ([overlay.c](overlay.c)), 12.7 KB with all 26 characters' numbers. It hooks `80036DD8`, the first instruction (`mflr r0`) of loadFile_PdPm.dat, which only StartMelee calls (`8016E7E0`), once per match. It runs the whole original, then makes one GObj with a draw. The draw reads each fighter's ledge-grab box and up-B attributes live.
- **Per character** codes hold their shapes as points, 1.8 to 4.8 KB each, and draw them with [up-b-overlay.inc](../up-b-overlay/up-b-overlay.inc), as the Up-B Overlay codes did, each with a table of its shades for yours and an opponent's. The build script records the points by running the same header, and [src/edge_cancels.h](../../src/edge_cancels.h) for the platforms', which it draws from each edge of every level one-way platform the stage's collision has on. Fox's and Falco's Xs are worked out from the stage's blast zones each frame. 26 copies of the C would have been 5 to 9 KB each.
- **Their hooks** each run once per match and aren't branches, with no float register or compare live across them that the code doesn't put back. The first 17 are in StartMelee, and are the ones those characters' Up-B Overlay codes had, so an old one left on can't run alongside its new one. The other 9 are in InitalizeCamera (`80030688`), which only StartMelee calls (`8016E7B8`).
- **Whose:** online (Slippi's in-game scene, major 8, minor 2, with its online data buffer at `R13 - 0x49E4`), you're the port in that buffer's first byte. Otherwise you're the lowest port PlayerBlock_LoadSlotType (`8003241C`) says is human. Anyone on your team (player block + `0x47`) counts as yours when the match's teams flag (`8046DB70`) is set. The Threat Range Lines codes find you the same way.
- **Drawing** is on GX link 4's first pass, which the match camera draws before the fighters (link 5) and items (6). Depth testing is off, so the stage never hides them, except for the faint red in Fox's and Falco's gaps.
- **Rollback:** they keep nothing between frames, so Slippi's rollback, which replays frames without drawing them, needs nothing done.

## Rebuild the text codes

With devkitPPC installed and `DEVKITPPC` set, from the repository root:

```sh
python scripts/build_recovery_sweetspots_gecko.py --write
```

`--write` records the per-character shapes again and rewrites their `.asm` files. It needs `melee.iso` at the root and Unicorn in `build/test-deps`. Without it, the script only assembles what's there. Run it after `scripts/recovery_spots.py --write` or `scripts/edge_cancels.py --write`, or after changing how anything's drawn.

## Tests

[tests/test_recovery_sweetspots_gecko.py](../../tests/test_recovery_sweetspots_gecko.py) runs all 27 text codes in a PowerPC emulator, with the game functions stubbed and the GX writes recorded, so it checks what the codes ask to draw, not the picture:

- Each per-character code draws exactly what Training Mode does for that character at both ledges, as yours and as an opponent's on each port, plus the Landing Line for Fox and Falco, and its `.asm` is what the header draws now.
- The on-screen code draws what Training Mode's Everyone does, for all 26, as yours and as an opponent's: once per character, yours over your opponents', and swapping as Zelda and Sheik transform.
- The platform edge cancels are Training Mode's too, on Battlefield's platforms, on moving ones, and on none of the lines that aren't platforms or aren't there. So are the Xs, over each stage's blast zone, and Fox's arrow, on Yoshi's Story and nowhere else.
- Whose it is: online and offline, in teams, in dittos, and with no humans.
- Nothing draws on other stages, on other render passes, or with the character not in the match.
- Every hook leaves the registers as the instruction it replaced would have, compares included, and isn't used by any other code in this folder's parent or by Slippi's own. Each replaces the instruction the vanilla DOL has there, and StartMelee is the only caller of the two functions outside it.

```sh
python tests/test_recovery_sweetspots_gecko.py -v
```

## Known limits

- **Untested in Dolphin and on Slippi.** They pass the emulator tests, but haven't been run in the real game yet. [What to check](../../notes/RECOVERY-SWEETSPOT-TODO.md#to-check-in-dolphin).
- **From a standstill.** Knockback or drift you still have carries you through the move, so you end up somewhere else than the mark says.
- **Vanilla only.** A mod that changes a character's recovery or ledge grab would need the marks measured again.
