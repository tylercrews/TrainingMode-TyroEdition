# Platform edge cancels

Where Fox's and Falco's side-B and Pikachu's and Pichu's zips land on a platform and slide off its edge. Recovery Sweetspots marks them ([what you see](../docs/RECOVERY-SWEETSPOTS.md#platform-edge-cancels), T14).

## How the game does it

- **Landing.** The side-B's ending and the coast after a zip land in LandingFallSpecial, with the speed they had (`ftCommon_8007D6A4`). The lag is 20 frames for the side-Bs, 24 for Pikachu and 12 for Pichu.
- **Sliding.** Each frame takes the ground friction off that speed (`Physics_Friction`, `80084F3C`), and twice that over the walk speed: 0.08 for Fox and Falco, 0.09 for Pikachu, 0.10 for Pichu.
- **Off the edge**, the landing turns into Fall (`ft_80084280`), so you can act right away instead of standing out the lag.
- **You have to hold toward the edge.** Facing it with the stick under 0.75 that way, you stop on it (`mpColl_8004A678_Floor`). Both moves leave you facing the way you're going.

So an edge cancel is landing within a slide of the edge.

## Fox and Falco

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
- **From the ground** isn't either: a grounded side-B whose ending slides off an edge falls free to act too (`ftFx_SpecialSEnd_Coll`), without holding anything. The full dash is longer than any platform, so on one it would have to be shortened. Not measured.

## Pikachu and Pichu

- **Only the coast lands like this**, the 8 frames after a zip and the fall from there. Pikachu slides 4.4 at most, from a zip as flat as the stick can aim down, and about 1 once the coast is over. Pichu keeps far more of the zip's speed, so he slides 16.
- **A zip that gets to the platform sooner doesn't.** Within 45 degrees of flat (Pichu's 50) it carries on along the platform and off the end, and steeper stops in the move's own ending. Sliding off either is still the up-B. A zip passes through platforms for its first 2 frames (Pichu's 4).
- **No outline**: two zips can come from nearly anywhere, so only the platform is marked.

## Checks

`tests/test_edge_cancels.py` flies the side-B, lands it and slides it with the game's own friction. It works from inside the outline at every height, and doesn't from 2 units nearer, 2.5 farther or under it. The landing itself and the stick rule are read from the decomp, not run.

To check in Dolphin, with Recovery Sweetspots on You:

- [ ] **Fox and Falco**: a side-B from inside an outline lands on the bar and slides off the edge while you hold forward. From just outside it, he stops on the platform or goes past it.
- [ ] **Let go of the stick** as he lands: he stops on the edge.
- [ ] **Pikachu and Pichu**: a zip that ends just over the bar and comes down on it slides off.
- [ ] **Fountain of Dreams**: the marks move with the side platforms.
- [ ] Are they too much on screen with the rest of Recovery Sweetspots?
