# Recovery Sweetspots: where to start every recovery from (T14)

The working list for growing the Up-B Overlay into Recovery Sweetspots: where to start each way back to the ledge from, for all 26 characters. Tick a move when Training Mode and the Gecko codes show it, and add anything learned under it.

**Static (decided):** every mark depends only on the character and the ledge. Knockback, position and DI never move them. Up-B Sweetspot's live aiming lines stay, since they show the angle you're holding.

**Colors and shapes (decided):** the shape says which move it is, and the color says whose it is, with a shade for each move.

| Move | Shape | Your shade |
| --- | --- | --- |
| Up-B | a ring, or a dot with a line on from it | blue |
| Side-B | a solid thick bar | sky blue |
| Double jump | a dotted line, where the rings show, and a short one at the ledge, where the Double Jump Height line goes | pale blue |
| Air dodge | a dashed line | cyan |
| Grapple | a thin slanted line, dim where Battlefield's side is a ceiling | ice blue |
| Down-B | two thin lines | dark blue |

## Working through it

1. One piece at a time, in order. Build it in Training Mode with tests, then the Gecko codes.
2. Once every suite passes: build, copy to Dolphin, tick it here, update the docs and changelog, commit, merge into the T-branch and push.
3. Add what needs a look in game to [To check in Dolphin](#to-check-in-dolphin).

- [x] 1. This checklist, and the numbers.
- [x] 2. The shifting is gone from Fox's and Falco's up-B rings.
- [x] 3. Up-Bs: the 18 guides there were, then Donkey Kong, Bowser, Link, Young Link, Popo and Ness.
- [x] 4. Double jumps and air dodges.
- [x] 5. Side-Bs.
- [x] 6. Grapples, and the down-Bs that rise.
- [x] 7. The on-screen Gecko code, then one per character ([the codes](../slippi-gecko-codes/recovery-sweetspots/README.md)). The per-character ones are recorded from what the shared C draws, since 26 copies of it would be 5 to 9 KB each.

## To check in Dolphin

None of these have been watched yet. Start from a standstill (Up-B Sweetspot's platform, or a ledge drop), with your feet on the mark.

- [ ] **Fox's and Falco's side-B**, from the bright bar's ends: both grab. From just under it: neither does. The same for the dim bars, with the shortened ones.
- [ ] **Mario's and Peach's up-B dots**, which moved the most (up to 10 units): the top of the rise puts the X at the middle of your grab, not over your head.
- [ ] **Donkey Kong, Bowser, Link and Young Link**, held toward the stage all the way from the dot.
- [ ] **The dots at the ledge**: with Double Jump Height on, bring its line level with them and double jump. It grabs at the peak.
- [ ] **Ness's ring**: PK Thunder 2 from it, straight at the X, ends at the ledge.
- [ ] **Pikachu's second line**: from 48 out and 107 under (Final Destination, Dream Land or Fountain of Dreams), 51 degrees up toward the ledge and then straight up grabs. A 45 degree notch instead of 51 loses 4 units of height, so start that much higher.
- [ ] **The grapples**: does the head reach the wall from the line, all the way down it, and miss from 5 farther out? Pokemon Stadium is the closest stage lower down. With A as soon as it latches, does the reel or the hop up the wall get you back?
- [ ] **Luigi's, Pikachu's and Pichu's side-B**, uncharged, from the bars well over the ledge.
- [ ] **The mashed down-Bs and Popo's side-B**, at about 10 presses a second.
- [ ] **The setting**: Off, You and Everyone on the Global Overlays page (A steps on, B back) and in Training Lab, still there after a restart. An Up-B Overlay (You) you had On is You.
- [ ] **Whose**: yours blue on any port and your opponents' red, a ditto's blue, and a teammate's blue.
- [ ] **Everyone**: CPUs too, and Zelda's switches to Sheik's as she transforms.
- [ ] **The Gecko codes on Slippi**: the on-screen one with 2 and 4 players, yours blue when you're player 2 online, Zelda's swap to Sheik's, and one per-character code of each kind of hook (Fox's in StartMelee, Donkey Kong's in InitalizeCamera). Nothing on Pokémon Stadium's transformations hides them. Fox's triangles by Battlefield's platforms: a side-B from inside one slides off.
- [ ] **Fox's and Falco's farthest up-B**: from the dot, aimed along the arrow and held in, grabs. From 3 farther out it doesn't.
- [ ] **The Xs**: an up-B from over the line of tiny ones always makes it out on every stage, one from the bottom half of the space under it dies, and the line's on screen before you fall to it.
- [ ] Is it too much at once with 4 characters? Air dodges go first if so.

## Where the numbers come from

`python scripts/recovery_spots.py` prints every mark, and `--write` puts them in `src/recovery_spots.h`. It flies each special with **the game's own code** (`scripts/move_sim.py`: the state callbacks out of the DOL, run in Unicorn on a fighter with the disc's attributes), so there's no copy of the physics to get wrong. Double jumps come from `scripts/dj_sweetspot.py` and air dodges from `scripts/airdodge_ledge_lines.py`, as DJ Sweetspot's and the Air Dodge Ledge Lines' do.

- **The grab box** (`mpColl_80044164`) is only checked on frames that move down, over the frame's whole drop. It holds the ledge from right under it out to the ECB's front plus `ledge_snap_x`. So the lowest start that still grabs has the box's top at the ledge as the first drop that checks begins, and that's where the bars are. The stick can't be held 0.66 or more down.
- **Up-B dots** put the ledge in the middle of the box at the top of the rise, as the guides always have.
- **From a standstill, held toward the stage.** Any speed you already have adds to it.
- **Script timing:** a move entered from an input is on animation frame 1 for its first physics. A script's first plain wait is a frame short (see RECOVERY-PUNISH-TODO.md).

## Who can grab the ledge, and when

- **While still moving:** the side-Bs of Fox and Falco (only as they slow down after the dash, facing the ledge), the down-Bs of Bowser and Yoshi, and Jigglypuff's Rollout once it's let go. Every other side-B and down-B grabs only from the fall right after it.
- **Up-Bs, whichever way they face:** Captain Falcon, Ganondorf, Donkey Kong, Bowser, Link, Young Link, Fox's and Falco's travel and Ness's PK Thunder 2.
- **Up-Bs, only facing it:** Fox's and Falco's charge and fall, Sheik, Zelda, Mewtwo, Pikachu, Pichu and Popo.

## The moves

Marks are relative to the ledge: out from the stage, and up. `scripts/recovery_spots.py` has every number.

### Up-Bs

- [x] **Rings, from `src/upb_guides.h`**: Fox, Falco, Sheik, Zelda, Mewtwo, Pikachu, Pichu.
    - **No 2/3 ring for Sheik, Zelda, Mewtwo, Pikachu and Pichu.** It isn't true for any of them. They turn to face the stick as they aim (`ftCommon_UpdateFacing`) and only grab a ledge they face, so aiming up and out from under the stage turns their back to it. They keep the half ring.
    - **A second line for Pikachu and Pichu**, how far both zips go (`two_zips` in `scripts/recovery_spots.py`, `DrawTwoZips`): 98 to 112 from the X for Pikachu, against the ring's 49.5, and 95 to 118 for Pichu, against 35.2. The user tried the ring in Dolphin and asked for it, since that's only the first zip. How it's worked out is in [the up-B notes](UPB-SWEETSPOT-RESEARCH.md#quick-attacks-second-line-t14).
- [x] **Dots, from `src/upb_guides.h`**: Mario, Dr. Mario, Luigi, Marth, Roy, Captain Falcon, Ganondorf, Peach, Kirby, Samus, Mr. Game & Watch. The dots were the animation's whole rise, but Mario, Dr. Mario, Luigi, Marth, Roy, Peach, Kirby and Samus don't get all of it in the air, so they were up to 10 off. They're the simulator's now.
- [x] **Donkey Kong, Bowser, Link, Young Link**: a dot and a curve, held toward the stage all the way.
    - Donkey Kong rises 25.2 by frame 53, not 16.5 by frame 31. His script loops before it lets go of his fall (frame 51, not 27). That's why Dolphin showed him going farther than the first simulations said.
- [x] **Popo**: only Belay by himself, which rises 14.8. With Nana she pulls him up about 140, so it starts under the blast zone on every legal stage but Final Destination and Fountain of Dreams.
- [x] **Ness**: a ring at how far PK Thunder 2 goes, 88.2, with its middle 14.6 over the X for how far he falls on the way. It has no gaps, since he goes any way the thunder hits him from.
- Left out: Yoshi's and Jigglypuff's, which don't recover.

### Side-Bs

- [x] **Fox** (66.7 to 79.7 out, 17.3 under) and **Falco** (60.0 to 73.3 out, 17.5 under), with a dim bar for each shortened one, 18.7 and 16.5 less apiece.
- [x] **Captain Falcon** (58.2 to 71.3 out, 41.2 over), **Ganondorf** (48.6 to 63.3 out, 41.2 over).
- [x] **Peach** (30.3 to 42.3 out, 32.8 over), **Luigi** (61.0 to 75.3 out, 34.1 over), **Pikachu** (59.2 to 70.2 out, 39.2 over), **Pichu** (59.2 to 70.2 out, 48.4 over). These are with the stick smashed. The dim bar is for tilting it, which is shorter.
    - **No bars for the full charge.** Charging falls so far that they'd start 156 (Luigi), 192 (Pikachu) and 377 (Pichu) over the ledge, off the screen.
    - An uncharged Green Missile goes 46 when tilted, not the 65 in EDGEGUARD-NEW-CHARACTERS.md: the launch out of an uncharged one has a script of its own that slows him from frame 24. Luigi's Edgeguard AI is built on the 65 ([to fix](EDGEGUARD-RECOVERY-TODO.md#2-what-the-cpus-get-wrong)).
- [x] **Popo**, mashed at 10 presses a second (96.7 to 110.7 out, 9.4 under), by himself. With Nana he rises over 80 (this said it was the same until it was flown with her too), so he'd start 98 under, 81.5 to 95.5 out.
- [x] **Jigglypuff**, Pound aimed up (29.1 to 40.1 out, 17.2 under).
- [x] **Mario** (0 to 14.2 out, 23.9 under), **Marth** (0 to 14.0, 25.4 under), **Roy** (0 to 14.2, 22.5 under): they stall more than they travel, so these are for right by the ledge.
- Left out, since they gain no distance or height: Donkey Kong, Kirby, Mewtwo, Link, Young Link, Yoshi and Dr. Mario. Bowser, Ness, Samus, Sheik, Zelda and Mr. Game & Watch use theirs to attack.

### Down-Bs

- [x] **Mario and Dr. Mario** (17.2 to 31.3 out, 27.3 under) and **Luigi** (30.9 to 45.3 out, 31.1 under), mashed at 10 presses a second.
    - The plan was to show them without mashing, but then they drop 121 to 130 by the time they can grab, so the mark would be about 110 over the ledge.
- Left out: Bowser's and Yoshi's (they grab, but only fall), Captain Falcon's and Ganondorf's (they drop 97 to 131), and Samus's bombs.

### Grapples

- [x] **Samus** (58 out and 10 under, in to 45 and 23), **Link** (62 and 9, in to 48 and 23), **Young Link** (44 and 7, in to 30 and 21). The line is as far as the head reaches the wall from.
    - **The chain isn't straight.** The head flies level, at its own speed plus yours, and each link's pulled along behind the one ahead of it. As you fall it curves down from the head to the hand, so it takes more links than the distance does: Samus runs out of her 44 with the head about 36 away. The line said 69 out before that was in. `Chain` in [scripts/recovery_spots.py](../scripts/recovery_spots.py) is the game's own loop (`it_802B9328` and `it_802A4BFC`), and a test runs both.
    - **Samus's links also shake** at random, so hers is the least of 200 throws. It's only ever a link or so.
    - **The side of the stage slopes in,** so from lower down there's farther to go. The line goes by the deepest of the six (`GRAPPLE_WALLS`): Battlefield's to 5.5 under the ledge, then, dim, Pokemon Stadium's to 15. Battlefield's is a ceiling from 6 under.
    - **How it ends:** pressing A as soon as it latches, everything on the line gets back on every stage, thrown in the game's own code. From the upper part the reel ends on the ledge (not for Link, who's usually too far under), and from the rest it's a hop up the wall. If you hang first, your hand goes higher over your head, so more of them are hops.

### Double jumps and air dodges

- [x] **Double jumps**: DJ Sweetspot's line, from the ledge out as far as the jump drifts. The part under the stage stays in DJ Sweetspot. Kirby's and Jigglypuff's is always their first jump's (decided).
- [x] **Air dodges**: the Air Dodge Ledge Lines' line without fast falling, straight toward the stage.
