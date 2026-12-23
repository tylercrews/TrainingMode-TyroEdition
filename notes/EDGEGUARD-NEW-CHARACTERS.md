# Adding CPU Characters to Edgeguard Training

**Status (October 19, 2026):** seven new CPU recoveries are implemented: Yoshi, Peach, Luigi, Dr. Mario, the Ice Climbers, Jigglypuff and Samus. They compile and the save/menu wiring is tested, but **none of them has been watched in Dolphin yet**. Every threshold below is a starting point to tune. [Pikachu](#pikachu), [Pichu](#pichu), [Ganondorf](#ganondorf), [Roy](#roy), [Mario](#mario), [Mr. Game & Watch](#mr-game--watch), [Zelda and Mewtwo](#zelda-and-mewtwo), [Donkey Kong](#donkey-kong), [Link and Young Link](#link-and-young-link), [Bowser](#bowser), [Kirby](#kirby) and [Ness](#ness) were added in T14 (December 2026), and haven't been watched in Dolphin yet either.

Sources: the Melee decompilation (doldecomp/melee) for move logic and action state IDs, and the vanilla ISO for numbers. [`scripts/fighter_move_data.py`](../scripts/fighter_move_data.py) prints every move height and timing window used here.

## Short answer

| CPU | What it does | How sure | Main thing to check in Dolphin |
| --- | --- | --- | --- |
| Yoshi | Double jump high or low, then air dodge into the ledge or onto the stage; optional Egg Toss | High | Air dodge to ledge actually grabs (only the helpless fall after the dodge can) |
| Peach | Double jump and float onto the stage, float low by the ledge, Parasol to the ledge, optional Bomber and float aerials | Medium | Float starts at the top of the jump and ends over the stage |
| Luigi | Rebuilt in T9, [see below](#luigi): a plan per attempt, Cyclone before the double jump, Green Missile across gaps (game's own 1 in 8 misfire), up B to around the ledge, Up B Sweetspot, Backflip Jump Sweetspot | Medium | The Cyclone lifting him from every attempt; up B lining up |
| Dr. Mario | Double jump, mash Dr. Tornado, Cape stall, up B from about 15 out | Medium | Tornado then up B order; up B start distance |
| Ice Climbers | Double jump, Belay when Nana is close, mash Squall Hammer otherwise | Medium-low | Nana keeps up (she runs the game's own follower AI) |
| Jigglypuff | Holds a high or low height with her five jumps, Pound across gaps, back/forward/neutral air at the player | Medium | Jump spacing; aerials not sending her offstage |
| Samus | Double jump, bomb hops to stall and drift, grapple aimed at the wall just under the ledge (then hangs for a random time, up to 150 frames, and reels in), Screw Attack | Medium | Grapple connects and the reel ends on the ledge |

## How these recoveries are built

Everything is in [src/recovery.c](../src/recovery.c), after Marth. They follow the existing pattern: a recovery menu of toggles per character, and a `Think_*` function that writes the CPU's stick and buttons every frame. A few things are new and shared:

- **Inputs are assigned, not added.** `Recovery_Think` clears the new characters' buttons and sticks every frame (`RecoveryAssignsInputs`). The game copies the CPU's buttons into the fighter's input each frame (`fighter.c`), and only acts on *presses*, so the AIs must control exactly when a button goes down and up.
- **`Press()`** makes a fresh press: if the button was already down last frame it is released for a frame first. A move that's requested every frame is then retried every other frame until the game takes it.
- **`MashB()`** presses B once every 6 frames, give or take one (about 10 presses a second), or every 4 with Fast Mashing (about 15, a very fast human). Presses are never on consecutive frames.
- **Steering (T14):** `SteerHome()` goes by where they'd stop, to hang 8 to 11 outside the ledge, inside every grab box. `SteerMove()` goes by where they are, for moves with their own speed. `DriftHome()` is the first version, still used by Dr. Mario and Jigglypuff.
- **Last call (T14):** `GoTiming()` decides when to go with a move. It goes at a random moment while the move works, always before it stops working, and never from where it can't. Whether it works is a flight in the CPU's head (Fox, Falco, Sheik, Zelda, Mewtwo, air dodges) or a `UpBReach` table: how far under the ledge the up B makes it from, at each distance out, measured with the game's own code. This replaced one margin for everyone (`LEDGE_GRAB_REACH`), which let several start too low.
- **Tumble**: knockback states after hitstun and DamageFall allow jumps, specials, aerials and the tether, but no air dodge or float (`ftCo_DamageFall_IASA`). The AIs don't try those from tumble.
- **Air Dodge to Ledge (T14):** a row for everyone, last in each menu and Off until it's turned on. Yoshi's own code has his. `AirDodgeHome()` runs before a CPU's `Think_*`: 1 attempt in 3 is one that air dodges when it can (`DodgePlanned`). Then it's Yoshi's search (`Dodges`), 13 angles flown on each frame within 60 out and 45 under, and it goes on a random frame that works or on the last one. In tumble it first lets go of the stick for a frame and taps in, which is how you get out of it (`ftCo_DamageFall_IASA`). In the fall after, it holds in until it's too low to grab (`DodgeSteer`), as the search counts on. Lining up under the ledge there, like the rest of a recovery does, cost Samus 4 of 24. Modeled with Double Jump on, from every Knockback Height and Distance, about 1 attempt in 6 air dodged (Jigglypuff 1 in 24, since she's hardly ever that low), and 494 of 498 made it back.
- **Double jump right to the ledge (T14):** part of the Double Jump rows, for the CPUs that have one. On 1 attempt in 4, `JumpToLedge()` runs before the CPU's `Think_*` and saves the jump for DJ Sweetspot's line, or up to 9 over it, then drifts to the ledge with the up B still left. It only does it when it'll be close enough by then (`Ledge_Jumps` has each jump's rise and drift) and facing the ledge, since a jump in the air doesn't turn. If it misses, the CPU's own code takes over.

### Where the heights come from

Many recovery moves aren't driven by a velocity number at all. The game sets the fighter's velocity each frame to the change in the animation's **TransN** bone, times the model scale (`ftanim.c`, `ft_800851C0`). So a move's rise is the TransN curve in the character's `PlXxAJ.dat`. The script decodes those curves with a port of the game's own key interpreter (`sysdolphin/baselib/fobj.c`; the key data is little-endian). It also reads the subaction scripts for the frames that set `cmd_vars`, which the move code uses for windows like "mash counts now" or "may grab the ledge from here".

| Move | From the ISO | Used for |
| --- | --- | --- |
| Marth up B | rises 47.3 by frame 21 | Calibration (AI uses 60 to the grab point) |
| Falcon up B | rises 37.6 by frame 44 | Calibration (AI uses 48) |
| Yoshi double jump | rises 52.5 by frame 52, after an 8-frame dip | When to jump; no dodging while it rises |
| Peach double jump | rises 33.2 by frame 50, after an 8-frame dip; float check from frame 30 | Holding jump to float at the top |
| Peach Parasol | rises 36.8 by frame 33, 3.4 forward; ledge only on the way down | Parasol range |
| Luigi up B | root motion rises 45.9 by frame 26, straight up, 41.8 once the air version's first 8 frames and 0.95 scale count; ledge from frame 9 when falling, which starts on frame 27 | Line up first |
| Luigi Cyclone | B counts frames 6 to 44; lift used up at 44; no control to 80 | Mash window |
| Dr. Mario up B | rises 40.4 by frame 24, 17.6 forward | Start about 15 outside the grab point |
| Dr. Tornado | B counts frames 0 to 38; lift used up at 38 | Mash window |
| Squall Hammer | B counts frames 0 to 54 (with Nana) or 57; then helpless | Mash window |
| Belay | checks Nana within 60 on frame 5 | Only Belay with Nana close |
| Jigglypuff jumps | next jump allowed from frame 28 of the last | Jump spacing |
| Pound | angle read on frame 12 | Hold the stick up to frame 12 |
| Mr. Game & Watch up B (Fire) | rises 75.6 by frame 30, 9.1 forward, or 66.3 and 37.4 held in; ledge only on the way down. His TransN is joint 2, not 1 | How low he can start |
| Donkey Kong up B (Spinning Kong) | rises 25.2 by frame 53, then falls at full gravity until it ends on frame 85. Sideways it speeds up 0.05 a frame to 1.4, from up to 0.85 of his drift: 100 across from a standstill | How low he can start |
| Donkey Kong side B (Headbutt) | stops his fall, then half gravity: drops 41 in 58 frames, no steering | Headbutt Stall |
| Link's and Young Link's up B (Spin Attack) in the air | rises 47 by frame 41 at half gravity, and ends on frame 80, 6 over where it started. Sideways it keeps half the drift and speeds up to 0.6 a frame (Young Link's 0.8) | How low they can start |
| Bowser up B (Whirling Fortress) in the air | rises 31 by frame 35 at 0.05 gravity, falls at 1.0 at most, and he's helpless from frame 50. Sideways he keeps all his drift and speeds up 0.02 a frame to 1.6 | Flown in his head |
| Bowser down B (Bowser Bomb) in the air | hangs 31 frames, falling 0.4 a frame and slowing down, then drops 7.5 a frame. It grabs while it drops, facing the ledge | Flown in his head |
| Kirby's five jumps in the air | rise 24, 24, 18, 14 and 10, and drift 10 to 15 each | How long he can wait |
| Kirby up B (Final Cutter) | 22 frames where he doesn't fall, up 45.5 by frame 40, then down 4 a frame until he lands or grabs a ledge he faces. Drifts 0.32 a frame, then 0.78 as he drops. Held away while it starts, it turns him around | How low he can start |
| Ness up B (PK Thunder) | 20 frames, then a thunder that goes 2 a frame, turns up to 6 degrees a frame and lasts 120 frames. He floats for 30 frames, then falls 0.017 a frame faster each frame | Which loops come back to him |
| Ness's PK Thunder 2 | 3.6 a frame straight away from the thunder, slowing 0.072 a frame, for 70 frames, about 88 in all. He falls a little from frame 9, and helplessly after it | How far out and how low he can start |
| Zelda up B (Farore's Wind) | 33 frames starting, falling about 19 with no steering, gone for 20 at 2.0 plus 2.2 times the tilt (62 to 84), then 61 back before she's helpless | Flown in her head |
| Mewtwo up B (Teleport) | 7 frames starting, gone for 10 at 3.0 plus 2.0 times the tilt (40 to 50), then 15 back before he's helpless | Flown in his head |
| Mewtwo double jump | drops 8 in its first 10 frames, then rises to 58 by frame 60 | No Teleport until it's done |
| Samus Screw Attack | no root motion: 2.5 up against 0.066 gravity, about 48 | Screw Attack range |

## Mashing within human limits

The tornado, Cyclone and Squall Hammer lift on each **fresh** B press during their window. The lift amounts are from the decomp and `PlXx.dat`:

- **Dr. Tornado:** +1.2 per press, capped at 1.4, against gravity 0.095.
- **Cyclone:** +0.8 per press, capped at 1.4, against gravity 0.069.
- **Squall Hammer:** +0.67 per lift with Nana (+0.6 alone), at most one lift every 7 frames.

The tornado and Cyclone each lift only once. Only a tornado or Cyclone touching down refreshes it (`ftLuigi_SpecialAirLw_AirToGround`), the known Melee quirk. Mario and Dr. Mario also clear theirs on load and death (`ftMr_Init_OnDeath`). **Luigi never does:** his flag at fp+222C isn't touched by `ftLg_Init_OnLoad` or `ftLg_Init_OnDeath`, and fighter data isn't zeroed when it's allocated (the decompilation's `fighter.c` names this exact field), so he can start a match with whatever the last fighter left in that memory. The game reads it with a whole-word `lwz` at entry and on each press, so anything but 0 means no lift, and the entry speed goes from -0.7 to +0.1.

A real Luigi fixes that with a Cyclone on the stage. A recovering CPU never does one. Edgeguard's savestate is taken on the first frame, so its reset only restored that same value: with a stale flag, no attempt could lift, and `Think_Luigi`, which checks the flag before trying, never even tried. `Recovery_RefreshCyclone` now clears it in `Reset_CPU` every attempt, and in the Lab whenever the CPU is back on the stage. Dr. Mario's flag starts clear, so his savestate holds a good value.

Simulated over 40 random mash patterns (worst / average height gained):

| Presses a second | 7.5 | 8.6 | 10 (normal) | 12 | 15 (fast) |
| --- | --- | --- | --- | --- | --- |
| Dr. Tornado | 23 / 27 | 25 / 32 | 31 / 36 | 35 / 40 | 40 / 44 |
| Luigi Cyclone | 0 / 0 | 0 / 2 | 4 / 15 | 0 / 22 | 18 / 32 |
| Squall Hammer with Nana | 45 / 54 | 58 / 72 | 75 / 78 | 75 / 79 | 75 / 79 |
| Squall Hammer alone | 10 / 13 | 14 / 18 | 21 / 21 | 21 / 21 | 21 / 21 |

So Luigi only gets real height from fast mashing (true in Melee too), and Squall Hammer stops improving past one lift per 7 frames. A Cyclone starts falling at 0.7, B only counts on frames 6 to 44, and the first few presses only cancel the fall. By the end of the move a 10-a-second tornado can be up to 12 *lower* than it started, so Dr. Mario's AI only uses it when an up B can still reach afterwards (`DR_TORNADO_SAFE`), or as a last resort.

Luigi now mashes faster than the other two, because the Cyclone needs it. Height from its press to the end of the move (and at its peak), over 60 patterns: 10 a second +8 (23), 12 +18 (32), **15 +25 (39)**, **20 +33 (45)**, and a press every other frame, the most there can be, +37 (50). He mashes 15 a second, or 20 with Fast Mashing, only inside the window that counts.

## Per character

### Yoshi

- **Game facts:** the double jump is animation-driven with armor (`ftYs_JumpAerial_Enter`). Egg Toss gives no lift in the air and returns to a normal fall. Air dodge: 3.1 speed decaying ×0.9 a frame (about 31 units). The dodge itself can't grab the ledge (`ftCo_EscapeAir_Coll` only checks for landing); the helpless fall after it can.
- **AI:** "Jump High" double jumps at or above ledge height and drifts in; "Jump Low" waits until below. It always jumps by 38 under the grab point. To air dodge it flies 13 angles in its head, from 30 degrees down to straight up, and goes with one whose helpless fall grabs the ledge (or that lands, for Air Dodge to Stage). With the ledge row on it plans one on a third of its attempts, jump or not, and otherwise uses it once the jump's gone (T14). It never attacks while the jump is rising, and only Egg Tosses with height to spare for the 86 it drops.
- **Options:** Jump High, Jump Low, Air Dodge to Ledge (on); Air Dodge to Stage, Egg Toss (off).

### Peach

- **Game facts:** the float lasts 150 frames, once per airtime (`has_float` at fp+222C). It starts with down + jump held, or with jump held when a jump's rise ends. Holding jump or up keeps it going. Up B and float aerials work from the float. The Parasol grabs only on the way down. Bomber doesn't leave her helpless.
- **AI:** "Float to Stage" double jumps holding jump, floats at the top and drifts in, letting go once over the stage. "Float Low" floats near ledge height and drifts into the ledge. Parasol from below within 46.8; Bomber across long gaps; float aerials at a close player.
- **Options:** Float to Stage, Float Low, Parasol (on); Peach Bomber, Float Aerials (off).

### Luigi

- **Game facts:**
    - **Up B:** straight up, with nearly no stick angle (2°) and no drift, 41.8 by frame 26. It comes back down from there, and can grab the ledge it faces from then on. A stick past 0.25 turns him around.
    - **Green Missile:** charges while B is held (from a 20-frame head start on a smash input, up to 90), misfires 1 in 8 (`HSD_Randi(8)` in `ftLg_SpecialS_SetVars`), and doesn't leave him helpless. It hovers through its startup and charge, then flies flat for 40 frames at 1.4 + 0.017 a frame of charge, rising about 8, and slows and falls about 30 in its 30-frame end: 65 with no charge. (T14: run with the game's own code it's 46 tilted and 61 smashed. An uncharged one's flight, state 351, has its own script, which starts slowing him on frame 24. The AI still uses the 65.) A wall ends the flight.
    - **Cyclone:** see [mashing](#mashing-within-human-limits). X speed up to 0.8 until frame 44, then none. He isn't helpless after it, and it can't grab a ledge.
    - **Double jump:** rises 32.7 in 30 frames. It's a backflip (`JumpAerialB`, a separate animation with the same physics) when the stick is at least 0.125 away from where he faces. Jumps and falls only grab the ledge he faces, and a jump doesn't turn him.
- **AI:** each attempt picks one checked way to finish, or the plain up B with none checked (`LuigiChoosePlan`), then uses what it needs to get there. Whether drifting alone gets there decides it: Green Missile on half the attempts or when it's all that's left, from level with the ledge or higher since it drops 54 to 57, flicked and never charged, because he keeps falling while he charges it (T14); the Cyclone next, then the double jump, because the Cyclone's last 36 frames burn height with no drift and that's height better spent with the jump still to come. With the Cyclone row on, 2 attempts in 3 use it even with no need. Letting go of the stick barely slows Luigi in the air (0.01 a frame), so steering goes by where he'd stop.
    - **Plain up B:** from close enough that its top is 10 under to 8 over the ledge, so it ends around the ledge. Higher tops can start farther out, since the fall from them has time to drift. If the stage is in drift reach before he falls past the ledge, he just lands.
    - **Up B Sweetspot:** from so low its top only just has the ledge in the box, 52 to 59 under, and 3 to 12 out. A fall through the box grabs the ledge, so he waits just outside it until he's past, then drifts in.
    - **Backflip Jump Sweetspot:** double jumps with the stick 0.4 behind him, 40 to 50 under the ledge or as high as 27 under, then drifts back in and grabs falling, with no up B. He has the whole of the jump to drift, 40 or more with his float. If the backflip won't reach, he plays the plain up B, and can still use the jump. It needs him facing the stage, which Edgeguard's launch always has.
    - **Up B Early:** as before, from around ledge height onto the stage.
- **Options:** Double Jump, Cyclone, Green Missile (on); Up B Early, Up B Sweetspot, Backflip Jump Sweetspot, Fast Mashing (off).
- **Modeled** by [tests/recovery_sim.py](../tests/recovery_sim.py) in the game's own code, from every Knockback Height and Distance: with the defaults he did a Cyclone in 93% of attempts and died 1 of 240 times on the six legal stages. With Up B Sweetspot added he sweetspotted 91% and died 0; with Backflip Jump Sweetspot added he backflipped to the ledge 55% and died 6.

### Dr. Mario

- **Game facts:** the up B goes 17.6 forward while rising, and grabs only on the way down. The first cape each airtime gives a 0.7 upward stall (`isCapeBoost`).
- **AI:** like Luigi, but lines the up B up about 15 outside the grab point. Optional cape stall to change the timing. From 4 to 23 under (29 with Fast Mashing) and up to 26 to 31 out, he can take the Dr. Tornado right to the ledge instead (`DrTornadoReaches`): the move can't grab, but the fall after it does (T14).
- **Options:** Double Jump, Dr. Tornado (on); Cape Stall, Up B Early, Fast Mashing (off).

### Ice Climbers

- **Game facts:** Belay checks for Nana within 60 on its fifth frame (`checkNanaInRange`). With her, Popo is pulled toward her at 1.2 + distance/12; alone it's a 1.8 hop (about 16). Squall Hammer ends helpless (30 frames landing lag), so it's Belay or Squall, not both.
- **How far the pull goes (T14):** Nana flies up at 3.1, 80 degrees, and pulls him 12 frames later from about 48 to 54 away, so he rises 115 to 140 in all. In the game's own code he makes it from 100 under at 90 out, and from 110 under at 80. It was limited to 66 under before.
- **AI:** Popo is the CPU. It double jumps, Belays when Nana is within 45 and not in hitstun, and otherwise mashes Squall Hammer. He Belays from up to 106 under the ledge, and always before the blast zone, from as far as 75 out if it's his last chance. A solo Belay is only a last resort with Squall turned off.
- **Event fixes this needed** ([src/edgeguard.c](../src/edgeguard.c)):
    - Reset no longer turns Nana's AI off (`cpu.ai = 15`). Savestates don't restore the CPU block, so she would have stopped following Popo.
    - Nana's follow history now points at Popo, not the human (`Reset_Subchar(cpu_sub, cpu)`).
- **Options:** Belay, Squall Hammer (on); Fast Mashing (off).

### Jigglypuff

- **Game facts:** five midair jumps are her own states (341 to 345). The first needs a fresh jump press; the rest need jump held, each from frame 28 of the last (`ftCo_800D730C`). Pound's angle is up to 20° up from stick Y 0.1 to 0.5 (below the 0.55 up B threshold), read on frame 12. She isn't helpless after it.
- **AI:** each attempt picks a height to hold, above the ledge (Jump High) or level with it (Jump Low), and jumps back up to it while drifting in. Pound across gaps. Back air at a player behind her, forward or neutral air in front.
- **Options:** Jump High, Jump Low, Pound, Aerials (all on).

### Samus

- **Game facts:**
    - **Bombs:** laying one in the air sets 0.9 upward speed and multiplies air acceleration ×22 (`ftSs_SpecialAirLw_Enter`), so bomb hops travel fast. A bomb going off on her is a 1.7-speed launch at 90° ± up to 45° by her offset, and she can act during it (state 342).
    - **Grapple:** Z (L/R + A), facing the stage. Once per airtime (`used_tether`), and **a miss leaves her helpless** (`ftCo_800968C8`). From `ftCo_AirCatch.c`, `itsamusgrapple.c` and `PlSs.dat`:
        - The head leaves her hand on frame 7 of AirCatch, about 9 up and 9 forward (the arm's pose that frame), and flies **straight out** at 1.7 a frame. The air chain is 45 links of 1.0 (the base 30, times 1.5 for the air version; T14: it isn't scaled by her model, which this had as 0.88), but it hangs in a curve behind the head as she falls, so it runs out about 36 from the hand ([the chain](RECOVERY-SWEETSPOT-TODO.md#grapples)). It retracts from frame 40.
        - It only latches onto a **wall** (floors bounce it off), so it has to fly into the side of the stage, under the ledge. If the hand is already past the wall on frame 7, the game cancels it.
        - A **ceiling** doesn't hold it either, only turns it down. Battlefield's side is one from 6 under the ledge.
        - Once latched (AirCatchHit, 358) she **hangs until A is pressed**, then reels in at 3.6 a frame (`it_802A3828`). Without a press she drops into tumble after 180 frames (`ftSs_DatAttrs` xD0).
        - The reel ends with her hand at the head, so where her feet end up depends on her pose, and the hand goes higher over her head the longer she hangs: from 9 over her feet to 17 by frame 25 (Link's from 10 to 31 by frame 30, Young Link's from 8 to 24). She grabs the ledge if it's in her grab box then, which is 5 taller and 5 higher for this (`ftCo_800C3A14`). Otherwise she hops up the wall like a ledge jump (`ftCo_8009B390`), rises about 34, often right to the ledge, and can act after it.
    - **Screw Attack:** grabs only on the way down.
- **AI:** bomb hops toward the stage when far, holding still over the bomb when close so it launches her. It grapples only when facing the ledge and falling, and only when the grapple works: every frame it flies one in its head (`TetherLatches`, shared with the Links), 7 frames falling and drifting in and then the head going out, until it hits a wall between 2 and 11 under the ledge or the chain runs out, link by link as in the game (`ChainReaches`). That's from up to about 43 out as she's usually falling by then, and 58 from a standstill. Without a double jump it always takes the last frame that works. Once latched it presses A 4 frames in to reel in. Otherwise it Screw Attacks.
- **Options:** Double Jump, Bomb Jumps, Grapple, Screw Attack (on); Screw Attack High (off).

## Pikachu

Added in T14. Quick Attack can't be steered once it's going, so where one ends is known before it starts. Every frame he could go, he flies every first angle in his head with second zips from where that one ends, and goes with one that makes it.

- **Game facts** (`ftPk_SpecialHi`, `PlPk.dat`):
    - **First zip:** goes on frame 14, along the stick on the frame before. 4.0 × stick length + 5.9 a frame for 5 frames: 49.5 at full tilt, 39.5 at the least that aims (half). Under that it goes straight up at full speed. It starts from a standstill, whatever speed he had, and ends any knockback he had left.
    - **Between them:** 8 frames at a tenth of the speed, which carries him another 7.6 across or 4.8 up.
    - **Second zip:** goes on frame 27, 0.9 times as fast (44.5), if the stick is at least half tilted and more than 38 degrees off the first on that one frame.
    - **After it:** he falls for 42 frames with no control, then helpless.
    - **Ledge:** the start-up, both zips and the falls can grab it, but only on a frame that moves down, only a ledge he faces, and not with the stick 0.66 or more down. A zip turns him to face the way it goes, unless it's straight up or down.
    - **Walls and floors:** a wall within 45 degrees of head on ends the zip.
    - **Skull Bash** can't grab the ledge in any part of it, but it ends in a normal fall, which can, and he can still Quick Attack out of that. Uncharged it goes 59 in (45 tilted) and drops 57.
- **AI:** each attempt picks one of the checked ways to Quick Attack at random and waits for a spot where it works, lined up 12 to 45 out. While it works he goes at a random moment, or on its last frames. If it never will, he uses another checked way, then the double jump, then any way at all, then Skull Bash. He double jumps early on half the attempts, and Skull Bashes from past 70 out on some.
    - **Over the Ledge:** the second zip snaps down to it from above.
    - **Under the Ledge:** the second zip snaps to it from beside or below it.
    - **One Zip:** he grabs it in the first zip, or falls to it.
    - **Two Zips, Then Fall:** the second stops next to it and he falls to it.
    - **To Stage:** any that lands.
    - **Between the zips** he aims the second again from where he really is, and uses it even for One Zip if he won't make it otherwise.
- **Options:** Double Jump, Skull Bash, Up B Over the Ledge, Up B Under the Ledge, Up B One Zip (on); Up B Two Zips, Then Fall, Up B To Stage (off).
- **Modeled** by [tests/recovery_sim.py](../tests/recovery_sim.py), whose Quick Attack matches the game's own code to a hundredth of a unit. Each way with Double Jump, from every Knockback Height and Distance:

    | | Went that way, Battlefield | Died, all six legal stages |
    | --- | --- | --- |
    | Over the Ledge | 151 of 151 | 0 of 480 |
    | Under the Ledge | 146 of 150 | 0 of 480 |
    | One Zip | 143 of 151 | 0 of 480 |
    | Two Zips, Then Fall | 149 of 151 | 0 of 480 |
    | To Stage | 151 of 151 | 0 of 480 |
    | The default rows | | 0 of 1,920 |

    The other 10 or so of 160 double jump right to the ledge instead.

### Pichu

Pikachu's moves with his own numbers (`PlPc.dat`), so he has the same rows, and what you check for one goes for both. His up-B is Agility.

- **Both zips** are 2.2 × stick length + 2.2 a frame for 8 frames: 35 at full tilt, 26 at the least that aims.
- **Between them** he keeps 0.6 of the speed instead of 0.1, which carries him another 20 across or 13 up. So he gets about as far as Pikachu.
- **The second zip** goes on frame 30, and only has to be 5 degrees off the first instead of 38.
- **His ledge-grab box** is 6 tall and centered 6 up, so it's lower and smaller than Pikachu's (10 and 11), and he has to be closer to the ledge's height.
- **Skull Bash** goes as far, and drops 59 instead of 57.
- **Modeled** the same way, and his flight matches the game's code as closely:

    | | Went that way, Battlefield | Died, all six legal stages |
    | --- | --- | --- |
    | Over the Ledge | 150 of 150 | 0 of 480 |
    | Under the Ledge | 149 of 151 | 0 of 480 |
    | One Zip | 133 of 151 | 0 of 480 |
    | Two Zips, Then Fall | 141 of 151 | 0 of 480 |
    | To Stage | 151 of 151 | 0 of 480 |
    | The default rows | | 0 of 1,920 |

    One Zip can't make it from Very Low and Far, so he uses another way there. Two Zips, Then Fall sometimes drifts onto a side platform.

## Ganondorf

Added in T14. He's Captain Falcon's code (`Think_Falcon`) with his own numbers, all measured with the game's own code, the same way that gives back Falcon's:

- **Dark Dive** makes it from up to 61 under, 5 more than Falcon Dive, but only from 8 to 50 out. Past that it falls off sooner: 41 under at 65 out, where Falcon still has 56, and 13 at 85 (`gn_reach`).
- **Double jump** rises 22 and drifts 17, less than Falcon's 29 and 24.
- **Gerudo Dragon** falls right to the ledge from 54 to 64 out and 50 to 80 over. Falcon's Raptor Boost does from 60 to 70 out and 43 to 80 over.
- **Wizard's Foot** follows Falcon Kick's rules: only from high up and far out, with the double jump used. It drops less, and none of 240 attempts with it on died to it.
- **Options:** Falcon's, under his own moves' names, and what's checked for one goes for both.
- **How often he makes it:** 82% with the default rows, less than Falcon's 88%. The rest are all from Level and Far, Low and Far, or Very Low and past 60 out, where nothing he has on reaches. With Double Jump on it's 95% on Battlefield and Yoshi's Story, and what's left is Very Low and Far.

Testing him turned up a bug Falcon had too: an up B from within 8 of the ledge held away from the stage from its first frame, which turned him around, so he came down facing out and couldn't grab.

## Roy

Added in T14. He's Marth's code (`Think_Marth`) with his own numbers:

- **Blazer** straight up makes it from up to 63 under, from 12 to 25 out. Marth's Dolphin Slash does from 71. Tilted in, it goes farther and not as low: 51 under from 35 to 48 out at 0.7 of the way in, and 45 from 40 to 53 all the way in. So he has three tables (`fe_reach`), and picks any that has 10 to spare, or the best one.
- **He can tilt it until frame 9**, and turns around on that frame if the stick is held. Marth's is frame 5.
- **Double jump** rises 22 and drifts 20, less than Marth's 25 and 23.
- **Double-Edge Dance** drops him up to 37 once he's used the first one that lifts him, where Dancing Blade drops 28. Neither goes anywhere itself, so it only takes him as far in as he was already drifting.
- **Options:** Marth's, under his own moves' names, and what's checked for one goes for both.
- **How often he makes it:** 95% with the default rows, the same as Marth. What's left is all Very Low and Far.

Testing him changed a few others too:

- **Marth and Roy steer in as the up B comes down.** Marth let go of the stick from frame 6 until he was helpless, so he came down short from 26 to 30 out.
- **Both count on their drift.** The tables are from a standstill, but what they're moving carries on until the up B leaves, which could take a tilted one in under the lip.
- **Peach's Parasol turned her around** from close in, since she holds away from the stage when she's drifting in too fast, and she couldn't grab. The simulator didn't have the script flag that does it, so it said she always made it. With the flag she died in 4% of attempts, all from Very Low and Medium. Now she lets go of the stick until it's past.
- **Air dodges count on the knockback that's left.** The game keeps it through the dodge, so they went higher and less far in than planned, and some landed on the stage instead of the ledge.

## Mario

Added in T14. He's Dr. Mario's code (`Think_DrMario`) with his own numbers:

- **Up B** makes it from up to 47 under, from 18 to 33 out. Dr. Mario's does from 53. Tilted in, it's 41 under from 28 to 42 out, where Dr. Mario has 45 (`mr_reach`).
- **Mario Tornado** goes exactly where Dr. Tornado does, mashed 10 or 15 times a second, so they share those numbers.
- **Cape** drops him 8 at most, since it lifts him more. Dr. Mario's Super Sheet drops up to 25.
- **Double jump** rises the same 27 and drifts 1 less.
- **Options:** Dr. Mario's, under his own tornado's name, and what's checked for one goes for both.
- **How often he makes it:** 95% with the default rows, the same as Dr. Mario. What's left is all Very Low and Far, with any of his rows on.

Testing him fixed two more things:

- **The last up B right by the ledge.** From 2 to 4 out and 8 under, the last height his up B makes it from, he used it, though falling 3 more would have grabbed the ledge. On Battlefield and Pokemon Stadium it took him in under the lip. Nobody does now, unless you're holding the ledge (`FallsToLedge`).
- **Dr. Mario's Cape Stall** counted on a drop of 15, so it could leave him too low.

## Mr. Game & Watch

Added in T14, with his own code (`Think_GameWatch`).

- **Fire** makes it from lower than anyone's up B: straight up, 84 under from 12 to 27 out, then less the farther out he is (52 under from 40, 18 from 60). Tilted in, it goes farther and not as high: 83 under from 38 to 47 out (`gw_reach`, `gw_reach_in`). The stick only counts on its first 8 frames, and holding away then turns him around, so he never does.
- **When he goes:** anywhere from 20 under the ledge down to the last height it works from. Where both ways work he picks one, and half the time he comes back down to the ledge instead of the stage. He's helpless on the way down either way.
- **Fire Early** (Off to start) is from up to 22 over the ledge, tilted in onto the stage.
- **Oil Panic Stall** (Off to start) stops his fall. It's 49 frames with no steering, and he drops 43 instead of 83. He only does it when he can still Fire after it.
- **Judgment isn't a row,** since it doesn't slow his fall. The move's code would lift him, but its script sets the flag for it on the frame the move starts, and the code that starts it clears the flag again.
- **How often he makes it:** 100%. He died in none of 5,760 attempts with the default rows, on the six stages.

Testing him found two things:

- **Holding in above the ledge.** Everyone did it, to land on the stage. But he's so thin that coming down right at the edge could slide him in under Battlefield's or Yoshi's Story's lip. Now everyone only holds in when it lands them on the stage (`LandsIn`). It changed nobody else's rate.
- **His box in the simulator** had his up B's rise in it twice, since his TransN is a different joint (`TRANSN` in [scripts/fighter_ecb_pose.py](../scripts/fighter_ecb_pose.py)). None of the numbers from before used it.

## Zelda and Mewtwo

Added in T14. Their up Bs work like Sheik's Vanish, so the three share its code (`Vanish_Moves`), and Zelda and Mewtwo share a menu (`Think_Vanish`).

- **The rows:** to Ledge, to Stage, High and Double Jump, all On, and Air Dodge to Ledge, Off. The first three go the way Sheik's do.
- **To Ledge** has one way more than Sheik's. She always goes the full distance, but how far they go depends on how far the stick's tilted, so they can stop right at the ledge instead of going past it. They can also come up beside it and fall back down to it.
- **How low they make it from**, falling at full speed with no jump left:

    | Feet under the ledge | Zelda | Mewtwo |
    | --- | --- | --- |
    | 30 out | 57 to 75 | 66 |
    | 45 out | 57 to 73 | 58 |
    | 60 out | 57 to 64 | 49 |
    | 75 out | 52 | 33 |
    | 90 out | 39 | 15 |
    | 110 out | 4 | |

    Zelda's lower number is Yoshi's Story's, where the wall leans. From 15 to 25 out a stage's lip gets in her way, so there she makes it from as little as 28 on Pokémon Stadium and as much as 75 on Dream Land. They check first, so they don't go from where it won't work, and only count on an up B that works from 0.75 lower too, since some clear a lip by less than their math is off. Of about 42,000 up Bs flown from where they (or Sheik) said it'd work, 1 died: Zelda's, sliding up Dream Land's wall. Without the 0.75, 5 did.

- **Hitting them:** Farore's Wind can be hit for its first 32 frames, falling almost straight down, and has a hitbox of its own on frames 10 and 11. Teleport can be hit for 7, and has none. Both are open once they're back, Zelda for 61 frames and Mewtwo for 15, and helpless after.
- **Mewtwo waits his jump out.** It drops 8 before it rises, and he used to teleport out of the drop, which left him lower than he started. That cost him 26% of his attempts.
- **Some go with the jump still in hand:** 1 attempt in 3, when it makes it without one. Mewtwo's jump alone nearly always gets him back, so he hardly ever teleported.
- **Not rows:** Nayru's Love slows Zelda's fall by about 41 over its 60 frames, and Confusion lifts Mewtwo 13.
- **How often they make it:** 100%. With the default rows, on the six stages, Zelda died once in 5,760 attempts and Mewtwo never did.

Testing them fixed three things for Sheik too:

- **Slanted walls.** The CPUs took a stage's side as straight up and down, so Sheik could count on sliding up from under a lip that really stops her there. Now it goes by the wall's own slope, and by how far the lip sticks out (`VanishStops`).
- **Her box** reaches 2.2 in front of her as she falls, not 3, so she counted on grabs she was just short of.
- **Her first frame** has no steering, since the stick's straight up for the up B's press. She counted on it, so from 83 to 86 out she came up short.

Now the only attempts she dies on are from Low and Very Low at Far, where nothing she has on reaches.

## Donkey Kong

Added in T14, with his own code (`Think_DK`).

- **Spinning Kong** makes it from 45 under anywhere up to 72 out, then less the farther out he is, and from level with the ledge as far as 114. It's the same on all six stages. He only grabs once he's coming down, but facing either way (`dk_reach`).
- **His drift counts.** The spin keeps up to 0.85 of it, which takes him 16 farther drifting in and 29 less drifting out (`SpinReaches`).
- **When he goes:** anywhere from 15 under the ledge down to the last height it works from. Half the time he waits just outside the ledge for it, and half the time he goes for the stage if he comes in high enough.
- **Spinning Kong Early** (Off to start) is from up to 40 over the ledge and 70 out, onto the stage. He lands still spinning. With it on, he does it on about half the attempts from High or Very High.
- **Headbutt Stall** (Off to start) stops his fall. It's 58 frames with no steering, and he drops 41 instead of 139. He only does it when he can still make it after, so it's on about half the attempts from High or Very High too, and hardly ever from lower.
- **Hitting him:** in the air the spin hits on frames 2 to 5 and 11 to 66, and he's open for the 19 after that. [Recovery Punish Timing](../docs/RECOVERY-PUNISH-TIMING.md) shows it.
- **How often he makes it:** 100%. He died in none of 5,760 attempts with the default rows, on the six stages. With Double Jump off he dies from Very Low, where nothing reaches.
- **Checked against the game's code:** of 6,699 up Bs flown from where he said it'd work, with every mix of drift and knockback left, none died.

## Link and Young Link

Added in T14. They have the same moves with their own numbers, so they share a menu, their saved options and their code (`Think_Link`), and the grapple's is Samus's too (`Tethers`).

- **The grapple** leaves the hand 10 frames after the press, 16 ahead of Link's feet and 10 over them (Young Link's 12 and 8), and flies level at 4.05 a frame plus their own speed. Link's chain is 37.8 long and Young Link's 25.2. Link throws it from up to 53 out, and Young Link from 42.
- **They only throw it when it works**, flown in their heads first. Without a jump they always throw by the last frame it does.
- **Then they hang** for a random time, like Samus, before they reel in. Link's reach is long and his hand goes high over his head, so his reel nearly always ends in the hop up the wall, not straight on the ledge. The hop rises about 32 and grabs on the way, or he has Spin Attack left after it.
- **Spin Attack** grabs once they're coming down, facing either way. It makes it from 65 under the ledge, on all six stages, but not from far out. Link has that to 36 out, 43 under at 51 and about level at 66. Young Link has it to 39 out, 44 under at 60 and about level at 80 (`lk_reach`, `cl_reach`).
- **Spin Attack Early** (Off to start) is from up to 30 over the ledge and 35 out, onto the stage.
- **Hitting them:** the spin hits on frames 8 to 37 and 46 to 50, and they're open for the 30 after that. The grapple's head hits on frames 10 to 17, and they can be hit the whole time they hang. [Recovery Punish Timing](../docs/RECOVERY-PUNISH-TIMING.md) shows both.
- **How often they make it:** Link 95% and Young Link 100%. Link only dies from Very Low at Far, where his jump and Spin Attack come up short.
- **Checked against the game's code:** none of 3,095 grapples (Samus's too) missed or got them killed, and none of 13,096 Spin Attacks flown from where they said it'd work did either.

**What testing them fixed:**

- **Samus threw her grapple at Battlefield's underside**, which is a ceiling, and died. She lost 17 of 39 grapples there.
- **They all counted on a straight chain.** It curves, so it runs out sooner. Once the simulator had the game's own, Samus missed about half of hers, all from 56 out or more, and the Links missed some too. They count links now.
- **The simulator** (`tests/recovery_sim.py`) let a grapple latch onto a ceiling, and took a reel from the throwing pose. It has the real hang, reel and hop now. It also stopped anyone rising under a sloped side, which pushes them out if it's a wall (`mpColl_80044E10_RightWall`). Nobody else's rates changed but the Ice Climbers', from 90.2 to 90.4%.

## Bowser

Added in T14, with his own code (`Think_Bowser`).

- **Whirling Fortress** goes as far as the drift he takes into it: 39 across from a standstill, back to the height he started at, and 87 at his full drift. So there's no table. He flies it in his head from his own speed, with the stick he'll hold (`FlyFortress`). From a standstill he makes it from 48 under up to 20 out, 41 under at 40 and about level at 60. At full drift it's 47 under at 60 and 20 under at 100.
- **On the way down** he slows down for the ledge like everyone else, but once he's low he holds in until it's in reach. He carries so much drift that slowing down early left him a unit or two short.
- **When he goes:** like Donkey Kong, anywhere from 13 under the ledge down to the last height it works from, half the time to the ledge and half the time to the stage if he comes in high enough.
- **Fortress Early** (Off to start) is from up to 40 over the ledge, onto the stage.
- **Bowser Bomb to Ledge** (Off to start) is from up to about 17 out, from level with the ledge to as high as he gets. He goes one frame in 12 while it'd grab (`BombGrabs`). While he hangs he tucks his legs up 14, so drifting in too fast he'd float over the ledge and land, and he doesn't start one that would.
- **Hitting him:** in the air the spin hits on frames 5 to 46 and he falls helpless from frame 50, so he's open for all of his fall. The Bowser Bomb is open for the 31 frames he hangs. [Recovery Punish Timing](../docs/RECOVERY-PUNISH-TIMING.md) shows the spin, but not the bomb.
- **How often he makes it:** 100%. He died in none of 1,920 attempts with the default rows, and none with all four on. With Double Jump off he dies in 30%, when he comes out of hitstun about 60 out and 30 under with no drift to carry in.
- **Checked against the game's code:** from 12,000 random starts each, with every mix of drift and knockback left, none of the 4,350 Fortresses and 2,378 Bowser Bombs he said would work got him killed.

## Kirby

Added in T14, with his own code (`Think_Kirby`), like Jigglypuff's. They share how they pick a height and how they attack you (`JumpsHigh`, `AerialAtPlayer`).

- **Jump High and Jump Low** are Jigglypuff's: 25 over the ledge, to drift onto the stage, or right at it, to grab.
- **Final Cutter** goes nearly straight up, so it only works from 25 out or closer, from as low as 55 under. It's the same on all six stages. He uses it when he's out of jumps. On one attempt in 3 (every attempt with both jump rows Off) he saves his jumps as soon as it'd reach, lines up 15 to 20 out, drops at least 13 under the ledge and goes from there.
- **Right by the ledge** he doesn't steer out until he's in the air, since holding away while it starts turns him around, and then he can't grab.
- **Final Cutter Early** (Off to start) is from up to 40 over the ledge and 12 out, onto the stage.
- **Aerials** are Jigglypuff's: when you're close, a back air if you're behind him and a neutral or forward air if you're not.
- **Hitting him:** the cutter hits on frames 23 to 24 and 47 to 56. He's open the 22 frames before it, when he doesn't fall, between the two hits, and all the way down. [Recovery Punish Timing](../docs/RECOVERY-PUNISH-TIMING.md) shows it. If he lands on the stage, the wave flies forward and can still hit you.
- **How often he makes it:** 100% with the default rows (1,920 of 1,920, 530 of them with Final Cutter), with all six On, and with only Final Cutter, Final Cutter Early or Air Dodge to Ledge On.
- **Checked against the game's code:** from 12,000 random starts, all 2,204 where he counts on Final Cutter made it. Another 139 would've made it where he doesn't count on it, so he's a little careful. His jumps, his turn as it starts, the drop and the grab are all the game's own code.

**What adding him fixed:** the scripts that pose a skeleton for its ECB (`scripts/fighter_ecb_pose.py`) couldn't read Kirby's, which has 13 parts left empty for his hats. They also took Mewtwo's second joint for the one that carries his movement, when it's his third. That only changed his poses on the ledge, in throws, turning around and a few others, and none of his recovery.

## Ness

Added in T14, with his own code (`Think_Ness`).

- **PK Thunder** launches him straight away from where it hits him, so where he goes is all in how he steers it. He flies two things in his head: which launches get him home from where he'll be when it hits (`FlyLaunch`), and which loops hit him that way (`ThunderHits`). A loop is so many frames turning, up to 15 straight, then turning again, always out away from the stage and back under him. It takes 50 to 65 frames, and he sinks about 17.
- **Which loop:** he tries 16 a frame for the first 12 frames he steers (`TryLoops`), since they all turn at least that long. One that still works 4 degrees off either way is better than one that only just works, and he takes one of the best at random, so he comes in at different angles. After that he keeps the loop on its way (`FixLoop`).
- **PK Thunder to Ledge and to Stage** are where it takes him. With both On, half his attempts go for each, and he goes to the other when only that works. He makes it to the ledge from as low as 75 under when he's 4 to 25 out, 65 at 55 out, 50 at 76 and 29 at 91, and he can still get there from level with it 100 out. Onto the stage it's 33 to 45 under from 10 to 55 out, and 12 at 78.
- **The side of the stage** ends a launch: it bounces him off or turns him along it. So any launch that touches it counts as a miss.
- **Double Jump** first, when it's On. He doesn't PK Thunder until he's done rising from it (40 frames), since that would cut it short.
- **Air Dodge to Ledge** (Off to start): he curls up for it, so the side of the stage meets him at 2.4 over his feet and not about 5 like everyone else. Before he had his own shape for that (`dodge_ecb_ness`), he slid under Battlefield's lip and died in 1 of 7 of them.
- **Hitting him:** he's open from the start of PK Thunder until it hits him, so for 50 to 65 frames after the 20 it takes to start. He's invincible for the first 9 frames of PK Thunder 2 and hits up to frame 35. [Recovery Punish Timing](../docs/RECOVERY-PUNISH-TIMING.md) shows the launch, and he's just green while he steers.
- **How often he makes it:** 100% with the default rows (800 of 800). With both thunder rows and no double jump it's 90%, and the rest are where hitstun ends too low or too far out.
- **Checked against the game's code:** from 6,000 random starts, with every mix of drift and knockback left, all 3,360 where he counts on PK Thunder made it. With Air Dodge to Ledge on, all 822 of his air dodges on the six stages did. His thunder, how it turns, where it hits him and the launch are all the game's own code.
- **Speed:** his heaviest frame takes under a million instructions, while he's picking his loop.

## How often they make it

With their default options and nobody hitting them, over the six legal stages, 960 attempts each (`python tests/recovery_sim.py --cpus`). The ones left are nearly all from where nothing they have on reaches.

| Percent back | Right ledge | Left ledge | Very High | High | Level | Low | Very Low | Close | Near | Medium | Far |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Fox | 95 | 95 | 100 | 100 | 100 | 100 | 75 | 100 | 100 | 100 | 80 |
| Falco | 80 | 80 | 100 | 100 | 81 | 75 | 44 | 95 | 100 | 80 | 45 |
| Sheik | 90 | 90 | 100 | 100 | 100 | 75 | 75 | 100 | 100 | 100 | 60 |
| Falcon | 88 | 88 | 100 | 100 | 100 | 93 | 49 | 99 | 100 | 80 | 74 |
| Ganondorf | 82 | 82 | 100 | 100 | 88 | 75 | 50 | 100 | 100 | 80 | 50 |
| Marth | 95 | 95 | 100 | 100 | 100 | 100 | 75 | 100 | 100 | 100 | 80 |
| Roy | 95 | 95 | 100 | 100 | 100 | 100 | 75 | 100 | 100 | 100 | 80 |
| Yoshi | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Peach | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Luigi | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Dr. Mario | 95 | 95 | 100 | 100 | 100 | 100 | 75 | 100 | 100 | 100 | 80 |
| Mario | 95 | 95 | 100 | 100 | 100 | 100 | 75 | 100 | 100 | 100 | 80 |
| Mr. Game & Watch | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Zelda | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Mewtwo | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Donkey Kong | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Link | 95 | 95 | 100 | 100 | 100 | 100 | 75 | 100 | 100 | 100 | 80 |
| Young Link | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Bowser | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Kirby | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Ness | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Ice Climbers | 90 | 90 | 100 | 100 | 100 | 100 | 51 | 86 | 90 | 90 | 95 |
| Jigglypuff | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Samus | 95 | 95 | 100 | 100 | 100 | 100 | 75 | 100 | 100 | 100 | 80 |
| Pikachu | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| Pichu | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

## Other effects

- **Training Lab:** the Lab includes `recovery.c`, so these seven characters now use the new recoveries (and get a **Recovery Options** menu) when the CPU is set to recover. They used the game's own CPU AI before.
- **Save data:** the new characters' toggles are saved in `TYEX` version 19, a fourth Edgeguard word (bytes 64 to 67), leaving 20 spare bytes. See the [save data memory map](SAVE-DATA-MEMORY-MAP.md).

## Testing in Dolphin

For each character, run Edgeguard with the default options and **don't** hit the CPU. A good recovery AI should make it back most of the time from Normal hit strength.

1. **Yoshi:** does the air dodge to ledge grab? Does it ever dodge mid-jump?
2. **Peach:** does she float at the top of the double jump, and stop floating over the stage? Does Float Low drift into the ledge?
3. **Luigi:** does every attempt's Cyclone lift him, including the first of a match and after another character was loaded? Does the plain up B end around the ledge? Up B Sweetspot: does he grab on the first frames down, and not fall into the ledge first? Backflip Jump Sweetspot: is it really the backflip animation, and does he make it back in? If he reaches the top of a backflip too far out, `LuigiBackflipReach` is optimistic.
   **Dr. Mario:** does the up B start about 15 out? With Fast Mashing off, does the tornado leave him able to up B?
4. **Ice Climbers:** does Nana follow Popo after a reset? Does Belay fire with her close and give full height?
5. **Jigglypuff:** do the jumps space out, or does she burn them early? Do the aerials hit a player standing at the ledge?
6. **Samus:** does the grapple latch every time, and does she get back after the hop when the reel doesn't end on the ledge? If it hits the wall but slides off, or falls short from far out, raise `GRAPPLE_SPARE`; if it flies over the stage, raise her `min_depth` in `Tethers`.
7. **Pikachu and Pichu:** does each Up B row go the way it says, and does the second zip grab the ledge instead of going past it? Does he let go of down in time to grab? Does Skull Bash get him in from far out without going under the stage?
8. **High recoveries:** with "high" options on (Jump High, Float to Stage, Up B Early, Screw Attack High), does the CPU land on the stage rather than on the ledge?
