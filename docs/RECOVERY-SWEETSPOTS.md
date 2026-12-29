# Recovery Sweetspots

**Recovery Sweetspots** (Off / You / Everyone, saved) is on the Global Overlays & Gameplay page, in the right column under Hop Peak Lines (You), and in Training Lab's Global Settings. It marks where to start every recovery from to grab the ledge, for all 26 characters, at both ledges of the six legal stages. Put your feet on a mark, do the move toward the stage, and you grab. It was Up-B Overlay (You) until T14, which only had 17 characters' up-Bs, and a save with that On reads as You.

- **You** draws every human player's marks.
- **Everyone** draws every fighter's, CPUs too. It leaves out the X and the dim marks (but a grapple's), so 4 characters at once stay readable.

**Yours are always blue and your opponents' are red**, with a shade for each move, whatever port you're on. You're the human on the lowest port, as for the [Threat Range Lines](THREAT-RANGE-LINES.md), and in a teams match your teammates' are blue too. Yours draw over your opponents'. Two on the same character share one set, which is yours if either of you is.

## The marks

| Move | Looks like | Shade, in blue |
| --- | --- | --- |
| Up-B you aim (Fox, Falco, Sheik, Zelda, Mewtwo, Pikachu, Pichu, Ness) | a ring: up-B from it, straight at the X | blue |
| Pikachu's and Pichu's up-B with both zips | a second line outside the ring: the farthest away both zips can sweetspot the ledge from | blue |
| Every other up-B | a dot, the fastest grab, and a line on from it to the slowest | blue |
| Side-B | a thick bar | sky blue |
| Double jump | a dotted line, where the jump's rings show, and a short one at the ledge, where your [Double Jump Height](JUMP-LINES.md) line goes | pale blue |
| Air dodge | a dashed line | cyan, or the color you [pick](#the-air-dodge-lines-color) |
| Grapple (Samus, Link, Young Link) | a thin slanted line, dim lower down | ice blue |
| Down-B, mashed (Mario, Dr. Mario, Luigi) | two thin lines | dark blue |
| [Platform edge cancels](#platform-edge-cancels) (Fox, Falco, Pikachu, Pichu) | a thick bar on the platform by each edge, and an outline in the air for the side-Bs | the side-B's or up-B's |

- **They never move.** A mark depends on the character and the ledge, not on where you are, your knockback or your DI. It's for a move done from a standstill, held toward the stage, so any speed you already have adds to it.
- **Lines are the lowest you can be.** From a little over a side-B, double jump, air dodge or down-B line you still grab, on the way down after. From under it you don't.
- **Dim marks** are a shorter version of the move, or an up-B held toward the stage: Fox's and Falco's three shortened side-Bs, an unsmashed Green Missile or Skull Bash, and Mario's up-B turned in.
- **A grapple's line** is the farthest away it reaches the side of the stage from, on whichever stage makes it hardest. It slants because the stage's side goes in as you get lower. Anywhere closer in works too, until you're right by the wall. Press A as soon as it latches: from the top half you grab the ledge, and from lower you hop up the wall. The dim part doesn't work on Battlefield, whose side turns into a ceiling there.
- **The X** is where the up-B has to put you.
- The marks draw behind the fighters.
- While DJ Sweetspot (You) is On, your double jump line and the dots at the ledge are left to it, since they're the same and follow the jumps you have left.
- **The dots at the ledge** go with the Double Jump Height line, which follows you in the air. Bring it level with them and double jump, and you grab the ledge at the jump's peak. If your line touches them, you're close enough to drift there too. It's the same mark as [DJ Sweetspot (You)](DJ-SWEETSPOT.md#the-mark-at-the-ledge)'s.
- Kirby's and Jigglypuff's double jump line and dots are for the first of their five.
- **Left out:** Yoshi's and Jigglypuff's up-B, which don't recover, and moves that don't get you to the ledge. The [checklist](../notes/RECOVERY-SWEETSPOT-TODO.md) has every move and why.

In Edgeguard Training, the **Player** and **CPU Recovery Sweetspots** rows draw the same marks for just that character: yours in shades of blue, the CPU's in shades of red without the dim marks and the X, so you can tell them apart. They stop for a fighter the global setting is drawing for, so nothing's drawn twice. Up-B Sweetspot keeps its own guides.

## The air dodge line's color

**Air Dodge Lines**, the last row in the left column of the **Line Colors & Threat Lines** page, sets the air dodge line's color. It's Auto to start, the shade that goes with your other marks, and A and B step through Auto and the same 15 colors as the other [line colors](THREAT-RANGE-LINES.md#line-colors). It's saved. It colors your line, here and in Edgeguard Training's Player row. Your opponents' stays red, and the Gecko codes can't read your settings, so theirs doesn't change.

## Both zips

Pikachu's and Pichu's ring is only how far the first zip goes. The line outside it is how far away both can sweetspot the ledge from. It's the limit: from right on it you need full tilt and the right two angles. From nearly everywhere between it and the ring, some other pair works too.

Some of Pikachu's farthest spots, and how he makes it from them (degrees up from level, toward the stage unless it says out):

| From | First zip | Second zip |
| --- | --- | --- |
| 5 out, 113 under | 71 up, out | 70 up |
| 41 out, 108 under | straight up | 51 up |
| 48 out, 107 under | 51 up | straight up |
| 60 out, 97 under | 37 up | straight up |
| 81 out, 89 under | 30 up | 70 up |
| 98 out, 65 under | 17 up | 56 up |
| 112 out, 46 under | level | 39 up |

- **What counts:** the second zip grabs on its way down, or as soon as he stops rising. Zipping close and then falling to the ledge reaches farther out, but it isn't a sweetspot, so the line leaves it out.
- **The second zip** has to be more than 38 degrees off the first (Pichu's 5), or it doesn't come out. That's what keeps the line short of twice the ring.
- **Blast zones:** on Yoshi's Story, Battlefield and Pokemon Stadium the bottom of the line is under the blast zone, so over that stretch he can make it from as low as he can be alive.

## Platform edge cancels

Fox's and Falco's side-B and Pikachu's and Pichu's zips can land on a platform and slide off its edge, which skips the landing lag. With the [Edge Cancel Overlay](EDGE-CANCEL-TRAINING.md) on too, the bars are thin, so its dots stand out. Each edge of each platform has:

- **A bar on the platform.** Land in it going toward that edge, **hold that way**, and you slide off. If you let go, you teeter on the edge instead, which skips the lag too but stops you there.
- **An outline in the air, for Fox and Falco.** Start a full side-B toward that edge with your feet in the outline, from a standstill, and you land in the bar. It's widest from a little under the platform's height, and it comes to a point about 13 over it.

Pikachu's bar is short, since he only slides 4.4 units, and it's for coming down on it right after a zip ends. A zip that hits the platform before that keeps going or stops, and it's still the up-B when it goes off the edge.

The [Gecko codes](../slippi-gecko-codes/recovery-sweetspots/README.md#platform-edge-cancels) have them too, with the bars always thick. How they're worked out is in [the notes](../notes/EDGE-CANCELS.md).

## In any match

The [Recovery Sweetspots Gecko codes](../slippi-gecko-codes/recovery-sweetspots/README.md) draw the same marks on Slippi, netplay and replays included: one code for whoever's on screen, and one for each of the 26 characters, with yours in blue and your opponents' in red. They replace the Up-B Overlay codes, except for the B0XX ones, and Fox's and Falco's have their Landing Line too.

## Numbers

`python scripts/recovery_spots.py` measures them by flying each move with the game's own code. How, and what each character has, is in [the checklist](../notes/RECOVERY-SWEETSPOT-TODO.md).
