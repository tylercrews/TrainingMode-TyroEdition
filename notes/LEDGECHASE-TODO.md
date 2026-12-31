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
- [x] **6. Fox and Falco** ([below](#fox-falco-and-marth)): ledgedash into shine, up-B stall, side-B onto the stage.
- [x] **7. Marth** ([below](#fox-falco-and-marth)): ledgedash into grab or fair, up-B and side-B stalls.
- [x] **8. Better ledgedashes** ([below](#ledgedashes)), each character with its own timing. It ended up being everyone.
- [x] **9. Seeing the window:** a Recovery Punish Timing row, and a readout of what you hit them out of, on what frame, and how long they'd been open.
- [x] **10. Stages:** all six legal ones in **Change Stage**, Final Destination still where it starts.
- [x] **11. Side platform start** for you, on the platform by the CPU's ledge. Final Destination has none, so it's Close there.
- [x] **12. Ledge to platform for the CPU** ([below](#onto-the-side-platform)): an aerial on the way up, or drop through with an aerial or a laser.
- [x] **13. Everyone else** ([below](#everyone-else)): their ledge hop aerials, and a stall or a ledgedash grab.

## Ledge Options

Each character's rows (`Ledge_Rows` in [src/ledgechase.c](../src/ledgechase.c)). Bold ones are On to start.

| CPU | Rows |
| --- | --- |
| Jigglypuff | **Empty Refresh**, **Forward Air Refresh**, **Back Air Refresh**, **Retreating Forward Air**, ledge hop **Forward Air**, **Up Air**, **Down Air**, Neutral Air and **Pound**, **Delayed Forward Air**, Delayed Down Air, **Side Platform Drop Aerial** |
| Fox | Ledge hop **Double Laser**, **Neutral Air**, **Back Air**, Down Air, Up Air and Forward Air, **Ledgedash Shine**, **Up-B Stall**, **Side-B Onto Stage**, **Side Platform Aerial**, **Side Platform Drop Aerial**, **Side Platform Drop Laser** |
| Falco | Ledge hop **Double Laser**, **Neutral Air**, **Back Air**, **Down Air**, Up Air and Forward Air, **Ledgedash Shine**, **Up-B Stall**, **Side-B Onto Stage**, **Side Platform Aerial**, **Side Platform Drop Aerial**, **Side Platform Drop Laser** |
| Marth | Ledge hop **Forward Air**, **Neutral Air**, **Down Air**, Up Air and Back Air, **Ledgedash Grab**, **Ledgedash Forward Air**, **Side-B Stall**, **Up-B Stall** |
| Everyone else | **Ledge Hop Aerials**, and a stall or **Ledgedash Grab** ([below](#everyone-else)) |

- When Character Options comes up, each row that's On is as likely as the others, and its attack replaces CPU Action (Jumping).
- With none On, the other chances are used, or the normal four if those are all 0.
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
- **Yoshi, Ness, Peach and Mewtwo double jump cancel.** Their double jump is an animation that speeds up as it goes, and an aerial cancels it at the speed it has. The CPU used to wait until it was 4 over the ledge and going up at full speed. Now it goes on the first frame that still gets it onto the stage, so it stays low and lands with the aerial out:

| | Highest, before | Now | Landed, before | Now |
| --- | --- | --- | --- | --- |
| Yoshi | 26 | 8 to 19 | 61-63 | 46-55 |
| Ness | 27 to 30 | 5 to 15 | 60-64 | 36-48 |
| Peach | 10 | 4 to 6 | 56-57 | 47-51 |
| Mewtwo | 37 | 8 to 16 | 78-80 | 52-59 |

- **Under the stage:** Yoshi's, Peach's and Mewtwo's jumps dip before they rise, and holding in took them under Battlefield, where they hit their heads and died. Everyone now steers back out if they're about to go under it, and these three go straight up first.

### Double lasers

`LedgeLaser_Plan` ([src/ledge_hop.h](../src/ledge_hop.h)) tries every frame to jump, press B and fast fall on, and keeps the pair closest to the heights asked for. The jump goes on rising through the blaster, so the press can come from under the ledge. The second laser is always the low one: he's falling by then.

| | Falco | Fox |
| --- | --- | --- |
| Both Low | 8 (frame 22) and 8 (38) | 9 (23) and 8 (33) |
| First Mid | 17 (22) and 8 (38) | 17 (23) and 8 (33) |
| First High | 26 (22) and 8 (38) | 27 (26) and 8 (36) |

## Jigglypuff's planking

From [Alex's Puff Stuff](https://alexspuffstuff.blogspot.com/2017/06/how-to-combat-puff-planking-and-save.html), except the retreating fair, which is from real replays ([below](#the-retreating-fair)).

| Option | Hits | You can hit her |
| --- | --- | --- |
| Refresh: let go, jump, regrab (**Empty Refresh**) | | 30-38 |
| Refresh with a fair (**Forward Air Refresh**) | from 9 | 30-42 |
| Refresh with a bair, then Sing to regrab | from 15 | 30-50 |
| Fair, then drift out and fall back (**Retreating Forward Air**) | from 9 | 30-50 |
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
| Retreating Forward Air | jumps on 2 to 5, fair 2 to 9 later, drifts 9 to 24 out | from 10-20 | 46-53, on the ledge |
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

### The retreating fair

This row was **Falling Forward Air**: a fair straight down off the ledge, then two jumps back up from 45 under it. It was a guess, and real Puffs don't do it. In 158 of the user's Slippi games with a Puff, she let go of the ledge into a fall 1,447 times:

- 70 of those had a fair and ended back on the ledge. She jumped before the fair in every one, and 56 of them took only that one jump.
- She faired before jumping 7 times. None got back to the ledge within 150 frames: one died, one was hit, and the rest were still out there.

The 56 with one jump, as the lowest, 10th percentile, median, 90th percentile and highest:

| | | | | | |
| --- | --- | --- | --- | --- | --- |
| Jumps on frame | 2 | 3 | 4 | 7 | 17 |
| Fairs this long after | 1 | 2 | 5 | 9 | 11 |
| Farthest out from the ledge | 6 | 10 | 16 | 26 | 34 |
| On the ledge again at | 47 | 49 | 51 | 57 | 62 |

- She holds in until about when the fair hits, holds out until about frame 36, then holds in again as she falls onto the ledge.
- The row does the same (`RunRetreat`). It turns back early if it's running out of time to make it without another jump.

## Fox, Falco and Marth

In the simulator, from both ledges of all six stages, on every frame each can pick:

| Row | Lets go, then | Hits | Over at |
| --- | --- | --- | --- |
| Fox's Up-B Stall | up-B on 2 to 4: the charge takes the ledge, so it never launches | 21 to 29, if it's still charging | 30, on the ledge |
| Falco's Up-B Stall | jumps on 2 to 4, up-B 1 or 2 later. He hangs too low to do it without the jump | never | 30, on the ledge |
| Side-B Onto Stage | jumps on 2 or 3, side-B 5 to 14 later | the illusion, which the simulator doesn't have | 55-68, on the stage |
| Marth's Side-B Stall | side-B on 2 to 5 | from 7-10 | 31-32, on the ledge |
| Marth's Up-B Stall | fast falls, up-B on 16 to 19 | from 20-23 | 40-48, on the ledge |

- 30 is the soonest anyone can take the ledge back, since it can't be grabbed for that long after letting go.
- Marth's up-B a frame later than 19 misses the ledge on Battlefield.
- Holding toward the ledge during Dolphin Slash turned it the other way, so the CPU leaves the stick alone in a special.

## Everyone else

Two rows each, both On to start. That's what fits in the 3 score slots these rows were given: 44 of the 47 bits that were left.

**Ledge Hop Aerials** picks one of the character's usual ones each time (`LedgeHopAerials`, a guess at what each really uses). For a single one, use CPU Action (Jumping) with Ledge Hop Only. Ganondorf's jump doesn't get over the ledge, so he has Ledgedash Grab instead.

| CPU | Aerials | Other row | Goes on | Hits from | Has the ledge at |
| --- | --- | --- | --- | --- | --- |
| Sheik | forward, neutral, back | Up-B Stall | 19-22 | | 37-40 |
| Captain Falcon | neutral, up, forward | Ledgedash Grab | | | |
| Peach | forward, neutral, down | Up-B Stall | 12-15 | 17 | 46-49 |
| Ice Climbers | neutral, back, up | Ledgedash Grab | | | |
| Pikachu | neutral, forward, up | Up-B Stall | 20-23 | 32 | 50-54 |
| Samus | neutral, forward, up | Up-B Stall | 14-17 | 17 | 52-57 |
| Yoshi | neutral, down, forward | Down-B Stall, after a double jump | 12-16 | | 30-33 |
| Dr. Mario | neutral, back, up | Side-B Stall, after a double jump | 3-6 | 14 | 42-46 |
| Luigi | neutral, down, forward | Ledgedash Grab | | | |
| Ganondorf | none | Up-B Stall, and Ledgedash Grab | 11-13 | | 61-62 |
| Mario | neutral, back, up | Side-B Stall | 2-5 | 13 | 38-41 |
| Young Link | neutral, forward, down | Up-B Stall | 20-23 | 27 | 64-71 |
| Donkey Kong | back, neutral, up | Up-B Stall | 7-9 | 8 | 61-62 |
| Link | neutral, up, down | Up-B Stall | 14-17 | 21 | 57-65 |
| Roy | forward, neutral, down | Up-B Stall | 12-14 | 20 | 45-53 |
| Mr. Game & Watch | forward, back, up | Ledgedash Grab | | | |
| Mewtwo | neutral, back | Up-B Stall | 20-23 | | 52-58 |
| Zelda | neutral, forward, back | Up-B Stall, after a double jump | 3-6 | 12 | 30 |
| Pichu | neutral, forward, up | Up-B Stall | 19-22 | | 60-67 |
| Ness | forward, neutral, up | Ledgedash Grab | | | |
| Kirby | forward, back, neutral | Up-B Stall | 20-23 | 42 | 64-66 |
| Bowser | forward, neutral, back | Up-B Stall | 8-11 | 12 | 43-46 |

- The stalls are the frames that always take the ledge back in the simulator, on all six stages and hanging 0.4 off in any direction. `python scripts/ledge_routes.py stalls` finds them. The numbers are from Battlefield's right ledge.
- Most fast fall first, so the up-B comes up from under the ledge and grabs it instead of going way over. They're vulnerable from 30 until they have it.
- Mewtwo's forward and up airs only reach the edge itself out of a double jump cancel, so they're left out. Captain Falcon, Luigi, Ice Climbers and Mr. Game & Watch could stall too, but a ledgedash is closer to what they do, and Ness's up-B wasn't tried.

## Ledgedashes

`LedgeDashes` ([src/ledge_hop.h](../src/ledge_hop.h)) has up to six for each character: the frame it jumps, the one it air dodges and the angle. [scripts/ledge_routes.py](../scripts/ledge_routes.py) (`dashes`) found them by flying the event's own ledgedash, and the CPU picks one each time. The soonest each can land, out of 29 invincible frames and with 10 of landing to sit through:

| Lands on | Characters |
| --- | --- |
| 6-8 | Fox, Pichu (6), Falco, Pikachu, Mario, Dr. Mario (7), Luigi, Young Link, Ice Climbers (8) |
| 9-13 | Kirby (9), Sheik (10), Jigglypuff, Mr. Game & Watch (11), Link, Captain Falcon (13) |
| 14-18 | Donkey Kong, Bowser (14), Roy (16), Marth, Samus, Ganondorf (17), Ness, Zelda (18) |
| 23-31 | Yoshi (23), Mewtwo (29), Peach (31), so theirs aren't invincible after landing |

- The rest land up to about 5 frames later each, so they aren't all the same.
- Each one still works hanging 0.4 off in any direction, and lands at least 1 inside the edge, so it doesn't hang on the last tenth of a unit.
- The old one waited to be clear of the ledge and always went at 45 degrees. It's still there for a CPU that's late, like one that lost its jump.

## Onto the side platform

The CPU flies the jump in its head first (`LedgePlatform_Lands`, [src/ledge_hop.h](../src/ledge_hop.h)) against where the platform is right now, and only picks a row that lands. If Fountain's platform has moved out of reach by the time it lets go, it does a ledge hop neutral air instead. In the simulator, from both ledges:

| | Battlefield | Yoshi's Story | Fountain | Dream Land | Pokémon Stadium |
| --- | --- | --- | --- | --- | --- |
| Fox: neutral air on the way up | yes | yes | yes, but not at its highest | no | no |
| Fox: drop through | yes | yes | yes | no | no |
| Falco: neutral air on the way up | yes | yes | yes | no | no |
| Falco: drop through | yes | yes | yes | yes | no |
| Jigglypuff: drop through | yes | yes | yes | yes | yes |

- **Holding in with the double jump** is what makes it reach: they're at full drift as they pass the ledge, instead of 10 frames later. Fox can land on Dream Land's that way too, but with less than 1 to spare, so he doesn't try.
- Pokémon Stadium's is 10 to 15 too far in for one jump. Marth's jump barely gets over the ledge, so he has none of these.

| Row | Lands on it | Then |
| --- | --- | --- |
| Side Platform Aerial | Fox 25-31, Falco 29-36 | a neutral air from frame 4 to 8, hitting from 7 to 12 as he passes the ledge, L-canceled. He stays up there, and that's the end of it |
| Side Platform Drop Aerial | Fox 28-32, Falco 33-38, Jigglypuff 51-86 | drops through 7 later, with a down air, neutral air (Jigglypuff's forward air) or a back air if you're behind. On the stage 11 to 24 after that |
| Side Platform Drop Laser | Fox 28-32, Falco 33-38 | drops through and shoots one 8 to 12 over the stage |

- They land 25 frames or more after letting go, so they aren't invincible for long up there. That's when to hit them.
- **Ledge hops stay off the platforms.** Yoshi's side platforms reach out past the ledge, so Falco's ledge hop down air and Jigglypuff's delayed aerials landed on one. Hops there stay lower now, and a CPU that's over a platform holds down to fall through it before it attacks: the game lets a jump through, but not an aerial.

## To check in Dolphin

- [ ] Everyone's stall takes the ledge back, above all Yoshi's Down-B and Dr. Mario's and Mario's Side-B, and looks like something they'd do.
- [ ] Everyone's Ledge Hop Aerials are ones they'd really use.
- [ ] Ice Climbers' ledgedash grab works with both climbers.

- [ ] Fox and Falco get onto the side platform on Battlefield, Yoshi's and Fountain, and what they do from there looks natural.
- [ ] Jigglypuff's drop from the side platform, on every stage but Final Destination.
- [ ] Nobody's ledge hop lands on Yoshi's side platforms.
- [ ] **Side Platform** puts you on the right platform from either ledge, on Fountain while it's moving too, and Close on Final Destination.
- [ ] Every stage in **Change Stage** puts the CPU on its ledge, and leaving the event and coming back starts on Final Destination.
- [ ] With **Recovery Punish Timing** On, hitting the CPU says what you hit it out of, and the frames look right.

- [ ] Falco's double lasers look like a player's at each Double Laser Height, and the low ones hit you standing and crouching.
- [ ] Fox's too.
- [ ] Aerials from the ledge look natural for Fox, Falco, Marth and Jigglypuff, and reach you at Close and Mid.
- [ ] Jigglypuff's ledge hop back air hits toward the stage at At Ledge and Close, and all three ways back to the ledge look natural.
- [ ] Jigglypuff's Retreating Forward Air, Pound and delayed aerials look like a real Puff's, and the Planking preset feels like one planking.
- [ ] Fox's, Falco's and Marth's ledgedashes work every time from both ledges, and the shine, grab or forward air comes right out of the landing.
- [ ] Fox's and Falco's Up-B Stall grabs the ledge instead of launching, and Marth's two stalls look right.
- [ ] Everyone else's Ledge Dash, a few tries each.
- [ ] Yoshi's, Ness's, Peach's and Mewtwo's ledge hop aerials stay low and land on the stage.
- [ ] Ledge Options opens the CPU's own rows, and they stay saved.
- [ ] The CPU L-cancels them.
- [ ] With Max Refreshes on 1, Jigglypuff goes back to the ledge once and then comes onto the stage.
- [ ] Nobody bumps the underside of the ledge on the way up.
