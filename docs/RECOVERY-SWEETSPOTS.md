# Recovery Sweetspots

**Recovery Sweetspots** (Off / You / Everyone, saved) is on the Global Overlays & Gameplay page, in the right column under Hop Peak Lines (You), and in Training Lab's Global Settings. It marks where to start every recovery from to grab the ledge, for all 26 characters, at both ledges of the six legal stages. Put your feet on a mark, do the move toward the stage, and you grab. It was Up-B Overlay (You) until T14, which only had 17 characters' up-Bs, and a save with that On reads as You.

- **You** draws every human player's marks, with a color for each move.
- **Everyone** draws every fighter's, CPUs too, in their port's color (red, blue, yellow, green). It leaves out the dim marks and the X, so 4 characters at once stay readable. Two on the same character share one set.

## The marks

| Move | Looks like | Color (You) |
| --- | --- | --- |
| Up-B you aim (Fox, Falco, Sheik, Zelda, Mewtwo, Pikachu, Pichu, Ness) | a ring: up-B from it, straight at the X | blue |
| Every other up-B | a dot, the fastest grab, and a line on from it to the slowest | blue |
| Side-B | a thick bar | yellow |
| Double jump | a dotted line, where the jump's rings show | light red |
| Air dodge | a dashed line | green |
| Grapple (Samus, Link, Young Link) | a thin upright line | lavender |
| Down-B, mashed (Mario, Dr. Mario, Luigi) | two thin lines | orange |

- **They never move.** A mark depends on the character and the ledge, not on where you are, your knockback or your DI. It's for a move done from a standstill, held toward the stage, so any speed you already have adds to it.
- **Lines are the lowest you can be.** From a little over a side-B, double jump, air dodge or down-B line you still grab, on the way down after. From under it you don't.
- **Dim marks** are a shorter version of the move, or an up-B held toward the stage: Fox's and Falco's three shortened side-Bs, an unsmashed Green Missile or Skull Bash, and Mario's up-B turned in.
- **The X** is where the up-B has to put you.
- The marks draw behind the fighters.
- While DJ Sweetspot (You) is On, your double jump line is left to it, since it's the same line and follows the jumps you have left.
- Kirby's and Jigglypuff's double jump line is for the first of their five.
- **Left out:** Yoshi's and Jigglypuff's up-B, which don't recover, and moves that don't get you to the ledge. The [checklist](../notes/RECOVERY-SWEETSPOT-TODO.md) has every move and why.

In Edgeguard Training, the **Player** and **CPU Up-B Overlay** rows still draw just the up-Bs. They stop for a fighter Recovery Sweetspots is drawing for, so nothing's drawn twice. Up-B Sweetspot keeps its own guides.

## In any match

The [Recovery Sweetspots Gecko codes](../slippi-gecko-codes/recovery-sweetspots/README.md) draw the same marks on Slippi, netplay and replays included: one code for whoever's on screen, in port colors, and one for each of the 26 characters, with a color for each move. They replace the Up-B Overlay codes, except for the B0XX ones, and Fox's and Falco's have their Landing Line too.

## Numbers

`python scripts/recovery_spots.py` measures them by flying each move with the game's own code. How, and what each character has, is in [the checklist](../notes/RECOVERY-SWEETSPOT-TODO.md).
