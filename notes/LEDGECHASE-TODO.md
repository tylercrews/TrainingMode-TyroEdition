# Ledgechase Training: natural ledge options (T14)

The working list for giving Ledgechase's CPU the ledge options each character really uses, the way [Edgeguard Training](EDGEGUARD-RECOVERY-TODO.md) got real recoveries. It started from Jigglypuff's planking. The event as it is: [docs/LEDGECHASE-TRAINING.md](../docs/LEDGECHASE-TRAINING.md).

Frames count from the one the CPU lets go of the ledge on, which is 1. With perfect timing it's invincible through frame 29. Heights are its feet over the ledge. The numbers are from the simulator unless a line says otherwise, not from Dolphin.

## Decided

- Jigglypuff's ledge options go here, not in Edgeguard Training.
- Jigglypuff, Fox, Falco and Marth go first, then everyone else in tier list order.
- The character rows can use up to 3 free score slots (96 bits).
- You can start on a side platform, and the CPU can double jump from the ledge up to one, at each stage's height.
- The double laser's height is its own setting.

## Steps

Each one is tested, built, copied to Dolphin and committed before the next. A row that can't make it in the simulator gets left out.

- [x] **1. This list and a simulator.** [tests/ledgechase_sim.py](../tests/ledgechase_sim.py) runs the event's own compiled code beside the game's, on the same fighter, from either ledge of all six legal stages. `python tests/ledgechase_sim.py [character ...]` prints every ledge hop.
- [x] **2. Natural ledge hops** ([below](#ledge-hops)), with **Double Laser Height**.
- [x] **3. Ledge Options menu** ([below](#ledge-options)): On/Off rows for each character, like Edgeguard's, with a **Character Options Chance** beside the current six.
- [x] **4. Refreshing:** the CPU regrabs and picks again until you hit it, it gets on stage or it reaches **Max Refreshes** (Ledge Setup, 3 to start). After that it only picks options that come onto the stage.
- [x] **5. Jigglypuff** ([below](#jigglypuffs-planking)): refreshes, pokes, delayed attacks and a **Planking** preset.
- [ ] **6. Fox and Falco:** ledge hop aerials and lasers as rows, ledgedash into shine, up-B stall, side-B onto the stage.
- [ ] **7. Marth:** ledge hop fair, nair and dair, ledgedash into grab or fair, up-B and side-B stalls.
- [ ] **8. Better ledgedashes** for these four, each with its own timing.
- [ ] **9. Seeing the window:** a Recovery Punish Timing row, and Edgeguard's readout of what you hit them out of and when.
- [ ] **10. Stages:** all six legal ones, Final Destination still the default.
- [ ] **11. Side platform start** for you, on the platform near the CPU's ledge. Final Destination uses your normal distance.
- [ ] **12. Ledge to platform for the CPU** ([below](#onto-the-side-platform)): an aerial on the way up, a laser, or an attack or drop through once it lands.
- [ ] **13. Everyone else.** Includes the Yoshi and Mewtwo fix below.

## Ledge Options

Each character's rows (`Ledge_Rows` in [src/ledgechase.c](../src/ledgechase.c)). Bold ones are On to start.

| CPU | Rows |
| --- | --- |
| Jigglypuff | **Empty Refresh**, **Forward Air Refresh**, **Back Air Refresh**, **Falling Forward Air**, ledge hop **Forward Air**, **Up Air**, **Down Air**, Neutral Air and **Pound**, **Delayed Forward Air**, Delayed Down Air |
| Fox | **Double Laser**, **Neutral Air**, **Back Air**, Down Air, Up Air, Forward Air |
| Falco | **Double Laser**, **Neutral Air**, **Back Air**, **Down Air**, Up Air, Forward Air |
| Marth | **Forward Air**, **Neutral Air**, **Down Air**, Up Air, Back Air |

- When Character Options comes up, each row that's On is as likely as the others, and its attack replaces CPU Action (Jumping).
- With none On, or a CPU with no rows yet, the other chances are used, or the normal four if those are all 0.
- **Character Options Only** is the 16th preset, the last its 4 saved bits can hold. **Planking**, the 17th, is a bit of its own. It only picks the rows that are On and end back on the ledge, until **Max Refreshes** runs out.

## Ledge hops

What was wrong, flown on Final Destination at Low (Auto):

| | Before | Now |
| --- | --- | --- |
| Marth's aerials | never came out: he waited to be 4 over the ledge, and his jump peaks at 1 | hit from about frame 16 to 24, and he lands on 29 |
| Falco's double laser | one laser, 17 up, and he landed before the second | both, on 22 and 38, landing on 39 |
| Fox's double laser | 17 and 14 up | either 9, 17 or 27 up, then 8 |
| Link, Samus, Zelda, Roy | never attacked | attack |

- **Aerials** go when what's left of the hop is their startup plus the 3 to 12 frames they should be out, a different number each time. Each move's hit frames come from the ISO ([scripts/ledge_aerials.py](../scripts/ledge_aerials.py)).
- **Drift** goes to where the attack reaches you, not always 12 in. From under the ledge the CPU only comes in as far as the stage's side, since Final Destination's slopes in and shoved it back out.
- **L-cancels** every aerial that's still going when it lands.
- **Fast falling before the jump** stays for Low and Medium. It makes the arc lower and takes about as long as jumping right away, and it's how the low lasers are possible. Original still jumps right away.
- Ganondorf's jump peaks 4 under the ledge, so he lands without an aerial. One that hit on the way up dropped him off the stage.
- **Still wrong, from before:** Yoshi and Mewtwo sometimes can't make it back from a ledge hop, and mostly on Battlefield. Their jumps are animations, which the timing above doesn't cover (nor Ness's and Peach's).

### Double lasers

`LedgeLaser_Plan` ([src/ledge_hop.h](../src/ledge_hop.h)) tries every frame to jump, press B and fast fall on, and keeps the pair closest to the heights asked for. The jump goes on rising through the blaster, so the press can come from under the ledge. The second laser is always the low one: he's falling by then.

| | Falco | Fox |
| --- | --- | --- |
| Both Low | 8 (frame 22) and 8 (38) | 9 (23) and 8 (33) |
| First Mid | 17 (22) and 8 (38) | 17 (23) and 8 (33) |
| First High | 26 (22) and 8 (38) | 27 (26) and 8 (36) |

## Jigglypuff's planking

From [Alex's Puff Stuff](https://alexspuffstuff.blogspot.com/2017/06/how-to-combat-puff-planking-and-save.html), except the last refresh, which is an estimate.

| Option | Hits | You can hit her |
| --- | --- | --- |
| Refresh: let go, jump, regrab (**Empty Refresh**) | | 30-38 |
| Refresh with a fair (**Forward Air Refresh**) | from 9 | 30-42 |
| Refresh with a bair, then Sing to regrab | from 15 | 30-50 |
| Falling fair under the ledge, two jumps back (**Falling Forward Air**) | | about 55-60 frames, the one to punish |
| Poke: fair | | 30-44 |
| Poke: bair, L-canceled | 16 | 30-44 |
| Poke: up air, L-canceled | 11-14 | 30-47 |
| Poke: dair, L-canceled | 7-29 | 30-47 |
| Poke: Pound | 14-29 | 30-47 |

- **In the simulator**, from both ledges of all six stages:

| Row | Lets go, then | Hits | Over at |
| --- | --- | --- | --- |
| Empty Refresh | jumps on 2 to 5, fast falls | | 38-40, on the ledge |
| Forward Air Refresh | jumps on 2 to 4, fair 1 to 9 later | from 10-15 | 46-49, on the ledge |
| Falling Forward Air | fair on 2 to 7, falls to about 45 under, two jumps | from 8-13 | 79-83, on the ledge |
| Ledge Hop Pound | jumps on 2 to 4, Pound 4 to 14 later | from 23-29 | 62-68, on the stage |
| Delayed Forward and Down Air | jumps twice, then the aerial on the way down | from 51-57 | 62, on the stage |

- She turns around on a jump with the stick held away, which a bair at the stage needs. **The ledge hop's bair does this now** (`RunRefresh`): she jumps on frame 2 to 4, back airs 5 to 10 frames later and hits on 15 to 25, over the stage. Then she goes back to the ledge:

| Way back | How often | On the ledge at |
| --- | --- | --- |
| Sing near the ledge, which takes it with her back to it | half | 50-52 |
| Fall under it, then a jump that turns her around | a quarter | 82-89 |
| Fall under it, jump, then Sing | a quarter | 93-100 |

- She can only take the ledge out of a fall when she's facing it, which is why the jump has to turn her. The Sing has to start less than about 12 out and 13 under.
- Regrabbing picks a new ledge option, until you hit her, she's on stage or she's out of **Max Refreshes**.
- Staying on the ledge is open from frame 38 after the grab.
- To beat it: something out as she regrabs, or waiting on the side platform for a fall-through bair.

## Onto the side platform

With one double jump from the ledge (an estimate): Fox and Falco land on Yoshi's Story's, Battlefield's and Dream Land's, Fox only just on Dream Land. Pokémon Stadium's is about 12 and 8 too far in. Marth can't reach any, and Jigglypuff needs 2 or 3 jumps. The CPU should fly it in its head against the live platform first, Fountain's moving ones too, and only go when it lands.

## To check in Dolphin

- [ ] Falco's double lasers look like a player's at each Double Laser Height, and the low ones hit you standing and crouching.
- [ ] Fox's too.
- [ ] Aerials from the ledge look natural for Fox, Falco, Marth and Jigglypuff, and reach you at Close and Mid.
- [ ] Jigglypuff's ledge hop back air hits toward the stage at At Ledge and Close, and all three ways back to the ledge look natural.
- [ ] Jigglypuff's Falling Forward Air, Pound and delayed aerials look like a real Puff's, and the Planking preset feels like one planking.
- [ ] Ledge Options opens the CPU's own rows, they stay saved, and it's grayed out for everyone else.
- [ ] The CPU L-cancels them.
- [ ] With Max Refreshes on 1, Jigglypuff goes back to the ledge once and then comes onto the stage.
- [ ] Nobody bumps the underside of the ledge on the way up.
