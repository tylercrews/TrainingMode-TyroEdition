# Edge canceling

An edge cancel is sliding off an edge during a landing, so you skip the rest of its lag. This is which moves do it, how close to the edge you have to land, and [the event that teaches it](#the-event).

**The table is [edge-cancels.xlsx](edge-cancels/edge-cancels.xlsx)**: every move of all 26 characters, whether it edge cancels, and how far from the edge you can land. [edge-cancels.json](edge-cancels/edge-cancels.json) is the same thing for an event to read.

## Can every move be edge canceled?

No. Landings can, and most attacks done on the ground can't.

| | |
| --- | --- |
| **Yes, everyone** | all five aerials, empty and auto-canceled landings, wavelands, landing from a helpless fall |
| **Yes, everyone, on the ground** | dash, run, crouch, jumpsquat, shield (sliding forward), tech in place, missed techs, clanking |
| **Yes, these specials on the ground** | Fox's and Falco's Blaster, Sheik's needles (the throw or letting go), the Links catching the boomerang, Kirby's Hammer, Samus's smash missile, the Ice Climbers' Ice Shot, Donkey Kong's Hand Slap, the landings of Bowser Bomb and Yoshi Bomb, and the endings of Green Missile and both Skull Bashes |
| **No, you stop at the edge** | jabs, tilts, smashes, dash attacks (Kirby's carries on in the air), grabs, throws, rolls, spot dodge, tech rolls, getup attacks, ledge getups, and most taunts |
| **No, the move carries on in the air** | most other grounded specials, like Fox's shine |
| **No, you fall helpless** | Fire Fox's and Fire Bird's landing, and Raptor Boost and Gerudo Dragon on the ground |

An aerial special cancels if it ends in a landing, like Fox's side-B or Marth's up-B. The ones that land still in the move do whatever the grounded move does.

## What it takes

1. **Be moving toward the edge as you land.** The landing keeps your speed, and friction slows you from there. Nothing you press during the lag speeds you up.
2. **Land close enough to slide past it.** The middle of your feet has to go 0.1 past the edge.
3. **Hold toward the edge if you're facing it**, at least 0.75 of the way, on the frame you get there. Facing away from it, the stick doesn't matter.

What happens at the edge:

| You're | Stick | Result |
| --- | --- | --- |
| facing away from it | anything | you slide off, and can act on the next frame |
| facing it | 0.75 or more toward it | the same |
| facing it | anything else | you teeter: you stop dead on the edge, but you can still act on the next frame |

So letting go isn't a miss. Teetering skips the lag too, and you just stay on the platform. That's easy to get by accident on a fast fall, since the stick is down.

**Someone's body can ruin it.** If they're pushing you the opposite way to how you're facing, you stop at the edge and stand out all the lag, whichever way you're sliding.

### How close

It depends on your speed, your friction and the move's lag. At top drift speed, L-canceled, over a character's five aerials:

| | Land within this of the edge | Frames of that |
| --- | --- | --- |
| Zelda (the hardest) | 2.5 | 2.6 |
| Fox | 2.9 to 3.8 | 3.4 to 4.5 |
| Captain Falcon | 3.6 to 5.2 | 3.2 to 4.6 |
| Marth | 3.5 to 6.2 | 3.9 to 6.9 |
| Mewtwo (the easiest) | 7.2 to 9.9 | 6.0 to 8.2 |

"Frames of that" is the reach over your speed: about how many frames in a row you could have landed on.

- **Coming in faster helps a lot.** Out of a running full hop, Fox gets 4.7 to 7.1 and Falcon 6.1 to 9.1.
- **Wavelands reach the farthest**, 14 to 19 at the shallowest angle.
- **Closer is better.** The most you can save is the lag less 2 frames, by leaving on the frame after you land. Each extra frame of sliding saves one fewer. Right by the edge, Fox's L-canceled nair saves 5 of its 7 frames, and one he didn't L-cancel saves 13 of 15.
- **The L-cancel doesn't matter if you make it.** Missing it even gives you longer to slide off. You need it for when you miss the edge.
- **A little late still works.** At a speed of 1, Captain Falcon still landed with his feet 0.7 past the edge, and missed the platform at 0.9.

## The event

[Edge Cancel Training](../docs/EDGE-CANCEL-TRAINING.md) (T14) is built on this. The lines on the floor and what it says are worked out live from the fighter's own numbers, so there are no tables for each character.

- **A teeter counts as a success**, since it ends the lag on the same frame.
- **There's a mode that resets**, which picks a platform and side, and one for free play, which doesn't.
- **There's no CPU**, since its body can keep you from sliding off.
- **It has the aerials, wavelands and empty landings**, which work the same for everyone. The specials in the table aren't in it.
- **The lines are on their own too**, as a global setting (Edge Cancel Overlay) and [a Gecko code](../slippi-gecko-codes/edge-cancel-overlay/README.md). Since they come from the fighter's attributes, that's one code for all 26 characters.

## Teetering to the ledge

- **Turn, jump, air dodge.** From a teeter, a tap back turns you around on the spot (Turn), and you can jump on the next frame. An air dodge about 20° below level leaves the edge with your back to the outside, and a fast fall from the first frame of the fall reaches the ledge 9 to 15 frames after the teeter's first. `python scripts/edge_cancel_landings.py ledge` flies it for everyone on Battlefield with the game's own states and ledge check, at 20, 30 and 45° below level and six fast fall timings. The fastest was always 20° and the first frame.
- **Turning around and shielding never slid off.** Marth was tried in 48 body shapes on each of the six legal stages, plus 1,080 random tries on Fountain of Dreams and Battlefield.

## The main stage can land you again

`mpLib_8004ED5C`, the check for landing from the air, stretches a floor that ends at a wall by 1 unit. Every main stage ledge ends at one, and platforms don't. So a slide that leaves you less than about 1.1 past a main stage ledge usually lands you again on the next frame, back at the edge, in an ordinary landing. The event doesn't count a landing after fewer than 3 frames in the air. This is from running the collision code. It hasn't been seen in Dolphin.

## How the game does it

- **Each state's collision callback picks one of three edge checks** (`mpColl_8004ACE4`'s flags): always go over (`ft_80082708`), always stop (`ft_800827A0`), or go by your facing and stick (`ft_80084280`, whose test is `mpColl_8004A678_Floor`). Landings use the last one. The body push is `xF8_playerNudgeVel`, in the same test.
- **Going over** is `ftCo_Fall_Enter`, which cuts your speed to your top drift speed and leaves your double jump. **Teetering** is Ottotto (245), which zeroes it. Its IASA has all the usual checks: specials, attacks, grab, shield, jump, dash, turn, crouch and walk.
- **The slide** is `ft_80084F3C`: your ground friction every frame, doubled over your walk speed. The frame you land doesn't slide.
- **The timing**: with the landing frame as 0, leaving on frame n lets you act on n + 1, and standing it out on frame *lag*. So it saves lag - 1 - n frames.

`python scripts/edge_cancel_moves.py Fox` prints one character, and `--write` makes the table. It runs every state's own collision callback and reads what it does. `scripts/edge_cancel_landings.py` lands aerials with the game's real collision.

`tests/test_edge_cancel_moves.py` lands all 26 characters' aerials on Battlefield's side platform, L-canceled and not, right by the edge and just inside and outside the reach, and tries every way to face and hold the stick.

Not checked: anything in Dolphin, moving platforms (which add their own speed), and the specials past what their callbacks say.

## Side-Bs and zips onto platforms

Where Fox's and Falco's side-B and Pikachu's and Pichu's zips land on a platform and slide off its edge. Recovery Sweetspots marks where to start Fox's and Falco's ([what you see](../docs/RECOVERY-SWEETSPOTS.md#platform-edge-cancels), T14).

- **Landing.** The side-B's ending and the coast after a zip land in LandingFallSpecial, with the speed they had (`ftCommon_8007D6A4`). The lag is 20 frames for the side-Bs, 24 for Pikachu and 12 for Pichu.
- **Holding.** Both moves leave you facing the way you're going, so you have to hold that way to slide off. If you don't, you teeter.

### Fox and Falco

The dash is level and its ending falls after 5 frames, slowing by 0.07 a frame from 2. How far over the platform the side-B starts says which frame it lands on, so how far ahead that is and how far it slides. `python scripts/edge_cancels.py` prints it. From a standstill:

| Feet, over the platform | Fox: the edge is this far ahead | Falco |
| --- | --- | --- |
| level with it | 78 to 83 | 72 to 76 |
| 4 under | 70 to 82 | 66 to 75 |
| 5 over | 81.5 to 83 | 75 to 77 |
| 12 over | 83.5 | 77 |

- **Lower is easier.** Up to 4.7 under it for Fox and 5.6 for Falco still lands, since the ECB's bottom comes up as the dash ends. Any lower and he goes under the platform.
- **The ECB** is posed from the disc (`scripts/fighter_ecb_pose.py`), and its bottom goes from 4.9 down to 2.7 over Fox's feet while he can land (Falco's 5.6 to 3.1).
- **Shortened side-Bs** aren't drawn. Each is the same outline, 18.7 nearer for Fox and 16.5 for Falco.
- **From the ground it doesn't work.** A grounded side-B's ending stops at the edge (`ftFx_SpecialSEnd_Coll`). Only the dash itself goes over, and it's still the side-B in the air.

### Pikachu and Pichu

- **Only the coast lands like this**, the 8 frames after a zip and the fall from there. Pikachu slides 4.4 at most, from a zip as flat as the stick can aim down, and about 1 once the coast is over. Pichu keeps far more of the zip's speed, so he slides 16.
- **A zip that gets to the platform sooner doesn't.** Within 45 degrees of flat (Pichu's 50) it carries on along the platform and off the end, and steeper stops in the move's own ending. Sliding off either is still the up-B. A zip passes through platforms for its first 2 frames (Pichu's 4).
- **They aren't marked.** Two zips can come from nearly anywhere, so there's no spot to start from, only a stretch of the platform to land on. It had a bar for a while, and so did the side-Bs', but lines all over the platforms weren't helpful.

### Checks

`tests/test_edge_cancels.py` flies the side-B, lands it and slides it with the game's own friction. It works from inside the outline at every height, and doesn't from 2 units nearer, 2.5 farther or under it. The stick rule is run in `tests/test_edge_cancel_moves.py`, for aerials.

To check in Dolphin, with Recovery Sweetspots on You:

- [ ] **Fox and Falco**: a side-B from inside an outline lands on the platform and slides off the edge while you hold forward. From just outside it, he stops on the platform or goes past it.
- [ ] **Let go of the stick** as he lands: he teeters on the edge, and can act right away too.
- [ ] **Fountain of Dreams**: the marks move with the side platforms.
- [ ] Are they too much on screen with the rest of Recovery Sweetspots?
