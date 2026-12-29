# Recovery Punish Timing: every recovery (T14)

The working list for turning Fox's up-B fuse into a timer for every recovery move. Tick a move when Training Mode and the Gecko code both show it, and add anything learned under it. What's in the game now: [docs/RECOVERY-PUNISH-TIMING.md](../docs/RECOVERY-PUNISH-TIMING.md).

**Colors:** green is safe to hit, magenta is an active hitbox, cyan is can't be hit (invincible, intangible or Yoshi's armor). When a move hits and is invulnerable at once, it's magenta, since that's when to stay away.

## Working through it

One piece at a time, in order, for a session that keeps going on its own:

1. Take the first unticked item. A piece is one item, or a few rows of a table that work the same way. Section 0 comes first, since every move needs it.
2. Build it in Training Mode and the Gecko code together, with tests, in its own worktree (CLAUDE.md).
3. Once every test suite passes: build, copy to Dolphin, tick it here, update the docs and changelog, commit, merge into the T-branch and push. Finish and push one piece before starting the next, so stopping partway loses at most one.
4. Add what needs a look in game to [To check in Dolphin](#to-check-in-dolphin).
5. If a piece needs the user's decision, use the choice under [To decide](#to-decide), or write the question there and go on to the next piece. If tests fail and the cause isn't clear, don't merge it: write down what happened under the item and go on.
6. If the copy to Dolphin says the ISO is busy, a game is running. Leave it and go on, since the next build copies too.
7. Stop when everything but section 6 (Maybe) is ticked or waiting on the user.

## To check in Dolphin

- [ ] Fox dropping from the ledge into an up-B right away: cyan until the ledge invincibility runs out, then green.
- [ ] The same drop shows both fuses, the invincibility's just above, ending over the frame he turns green. Then the same off the respawn platform, where a spark crosses the full fuse once before it burns away on the second pass.
- [ ] Any other character grabbing the ledge, and a walljump: the cyan fuse alone, over their head. Is it a good height for tall ones like Ganondorf and short ones like Pichu?
- [ ] A getup, attack, roll and jump from the ledge, under and over 100%: cyan, then green until they can act (magenta while the attack hits), with the fuse ending right as they can. The jump's fuse goes on smoothly as they leave the ledge.
- [ ] A throw: no fuse.
- [ ] Fox's and Falco's up-B: a new magenta fuse starts on the launch and turns green as the flight ends. Their side-Bs: magenta while the illusion is out behind them.
- [ ] The single-move up-Bs: spot check a few against frame advance. Marth (hits 5-10), Bowser in the air (the fuse ends right as he goes helpless, frame 50), Donkey Kong in the air (a short green gap at 6-10) and Link in the air (green at 38-45).
- [ ] Is the fuse clear of the big ones, like Bowser, Donkey Kong and Link's spin? It's 18 units over their feet.
- [ ] Sheik's, Zelda's and Mewtwo's up-Bs: cyan from the right frame, and the fuse stays with them while they're gone. Does Sheik's explosion start on frame 36? Are Sheik's and Zelda's fuses too wide (38 and 46 units)?
- [ ] Grapples off the stage (Samus, Link, Young Link): magenta while the chain is going out (9-27, the Links' 10-17), and nothing over the stage. Latched on: green, with a fuse from when the chain goes taut that runs out right as they drop. A ends the fuse. Is its slower burn clear, or would 60 frames burned three times be better?
- [ ] The down-Bs in the air: Mario magenta until 28 and again at 38, Dr. Mario blinking green between swings, Luigi magenta 6-29 with one more flash at 43, and Falcon's and Ganondorf's landing getting a new fuse with 2 magenta frames. Is Dr. Mario's blinking readable?
- [ ] Yoshi's double jump: cyan with a fuse for the whole jump, gone as soon as he attacks out of it. Is it too much over the stage?
- [ ] Air dodges: green, cyan, then green, on and off the stage, ending as soon as they land. Is the short flash on every wavedash and waveland too much?
- [ ] Yoshi's side-B: green until the egg lands, magenta while it rolls and bounces, green as it turns around, then the ending's fuse.
- [ ] Peach's side-B: magenta 32-41, and the explosion's new fuse has 2 magenta frames. Check that they match when the explosion can hit you, and that a grounded one starts with a little of the fuse burned.
- [ ] Pikachu's side-B: magenta until the flight ends. His script reads as if the hitbox stops 10 frames early, so check that the end of the flight still hits.
- [ ] Falcon's and Ganondorf's side-B in the air: magenta 18-34, green after a miss, and a new fuse when the punch goes off.
- [ ] Jigglypuff's Rollout: magenta for a charged roll, and green for a slow one, like letting go of B right away in the air. Does it flicker around the speed where it changes?
- [ ] The Ice Climbers' side-B: magenta at first, then one-frame flashes of it with green between. Is that readable, or would one long magenta be better? Do Popo's and Nana's fuses line up as one?
- [ ] Luigi's side-B: green with no fuse while charging, magenta from the frame he takes off until the flight ends, and a misfire the same. Landing gives him a new green fuse.
- [ ] Air side-Bs: Marth (magenta 6-8), Jigglypuff (12-27) and Kirby (7-46), and nothing for the same moves on the ground.
- [ ] The Ice Climbers' up-B: Popo's green fuse and Nana's cyan then magenta one, over each of them. Are the two readable while he's holding her? With Nana dead, does Popo's fuse switching on frame 5 look odd?
- [ ] Kirby's up-B: magenta as he starts rising and again near the top (23-24 and 47-56), green with no fuse as he drops, then a green fuse as he lands.
- [ ] Pikachu's up-B: magenta for both zips, with the fuse jumping back on the second. Does the jump read well, or would each zip be better with its own fuse?
- [ ] Ness's up-B: green with no fuse while he steers, then PK Thunder 2's fuse from the hit. After a grounded one, a second green fuse for the 30 frames he takes to stop.
- [ ] Peach's up-B: magenta again as the parasol opens, and the fuse ends on the first frame down puts it away.

## Reading the frames

The numbers come from the vanilla ISO: `python -I scripts/recovery_windows.py melee.iso [Pl??]` prints them from every state's script. Three things to know:

- They're the **animation's frames**, which is what the overlay reads. For a move's first state that's also the move's frame, since it runs its first animation frame as it starts (Fox's shine reads 1 and his nair 4). A later state in the move counts from its own start.
- Some things are in the move's code, not its script, so the script can't print them. They're marked **(code)**, from the Melee decomp.
- None of the moves but Fox's have been watched in Dolphin yet. Check each against frame advance as it's built.

## 0. Groundwork

- [x] Rename the setting to Recovery Punish Timing, without the (Beta).
- [x] Cyan for invulnerable, on Fox's charge in Training Mode and in the Fox Up-B Fuse code.
- [x] The [recovery-punish-timing](../slippi-gecko-codes/recovery-punish-timing/README.md) folder for the Gecko code with every recovery.
- [x] **The invincibility fuse**, for every character (Nana too), in place of handling it just for Fox: a cyan fuse for what's left of ledge or respawn invincibility. See [Two fuses at once](#two-fuses-at-once). The Gecko code (v1) is the Fox Up-B Fuse's source with `INVINCIBILITY_FUSE` defined, 4 KB.
- [x] A table in place of the Fox-only code in `src/recovery_punish.h`: each move's length and windows, and the states that show it. Both the fuse and the tint read it, and the tests check every row against the disc. The Fox Up-B Fuse code has a copy of its own now, so it stays v2 while this grows. How to add a move: [DEVELOPMENT.md](../DEVELOPMENT.md#recovery-punish-timing-and-the-fox-up-b-fuse-t13).
- [x] Moves made of several states (Sheik's vanish is 3) have one fuse across all of them: the table has where each state starts in the whole move, and what a state counts down from when a timer ends it instead of its animation.
- [x] **A script's first plain wait is a frame short.** `ftAction_80073240` takes a frame off its timer before it runs frame 0, so "wait 3" at the top of a script is over on frame 2, while "wait until 3" is frame 3. `scripts/recovery_windows.py` had it a frame late, which moved Donkey Kong's first hit in the air, the end of PK Thunder 2's, Falcon Kick's landing, and Zelda's reappearing hit, which turned out never to come out (fixed in v23).
- [x] Every fighter, Nana included, in `RecoveryPunish_GX` (done with the invincibility fuse).
- [x] Edgeguard's row was greyed out without a Fox. The invincibility fuse is for everyone, so it never is now.
- [x] See how big the Gecko code gets with the whole table. A move is 10 bytes and a state 8, so the rest of the list adds 1 to 2 KB to the 5.4 KB it is with Fox, Falco and the teleports. Techchase Distances is 15 KB and loads fine, so it stays one code.

### Two fuses at once

The invincibility and the recovery move each keep their own fuse, so using a move partway through the invincibility doesn't cut either one short.

- **Where:** the invincibility fuse sits just above where the recovery fuse goes, whether or not there's a move, so it doesn't jump when one starts.
- **Lined up:** both are 0.4 units a frame. While both are up, the invincibility fuse starts at the recovery fuse's spark and runs right for the frames it has left. So its end sits right over the point in the move where the character can be hit again.
- **By itself**, it's centered over the character, 30 frames wide for the ledge's timer and 60 for the respawn's, and burns from left to right. The width comes from which timer it is, since the fighter doesn't say how long the invincibility was to begin with. A walljump's 14 frames are on the ledge's, so its fuse starts about halfway.
- **Timers:** the game counts both down every frame, hitlag included: `0x1990` for the ledge (it starts at 30, PlCo `0x49C`, on grabbing it) and `0x1994` for the respawn (120, PlCo `0x5D8`, on leaving the platform). Use the longer one. They're read from the fighter each frame, so there's nothing to save and a rollback or savestate can't throw them off. Training Mode's `ActionCues_ProtectionLeft` reads them already, but also counts a move's own invincibility, which belongs to the recovery fuse, so read only the two timers.
- **Respawn burns twice (decided).** The fuse is 60 frames wide and the respawn timer is 120, so it's two passes. On the first (more than 60 left), a spark crosses the whole fuse but the fuse stays full behind it: time is passing, and there's still invincibility after this. On the second (60 or fewer left), it burns away as usual. The pass and the spark's place both come from the frames left, so there's still nothing to save. It starts when the countdown does, not while the character waits on the platform.
- **During a move on the first pass**, the full fuse still starts at the recovery fuse's spark, and its own spark crosses it. Its end isn't when the invincibility ends until the second pass.
- **Other things set the same two timers**: a walljump (14 frames), bouncing off a wall (15), jumping out of the ground (18), a throw (8) and a few rarer ones. Walljumps and the rest get the fuse too, but not throws (decided): hide it in the throw states (219-222). The Invincibility Overlay still shows a throw's 8 frames, in Training Mode and its Gecko code.
- **Tint:** the character's own color keeps working as it does now: during a recovery move, magenta while it hits, cyan while the invincibility lasts, green after. Invincibility without a move only gets the fuse, so the Invincibility Overlay and Stoplight still show.
- **Setting:** part of Recovery Punish Timing's On/Off, and in the new Gecko code.

## 1. Fox and Falco

- [x] **Fox up-B charge** (353, 354): hits 20-32 (every other frame), launches on 43.
- [x] **Fox up-B travel** (355, 356): hits for all 30 frames, on a fuse of its own. Then the endings (357, 358, 20 frames) and the bounce (359, 15 frames) have nothing, so green.
- [x] **Falco up-B**: the charge (353, 354) has no hitbox, so 42 frames of green. The travel (355, 356) hits all the way, and his attributes end it after 22 frames.
- [x] **Fox side-B** (350-352): 20 frames of startup, 4 of travel, 40 of ending, none with a hitbox of its own. The hitbox is on the illusion, an item that follows him **(code)**, so it hits on 22-25.
- [x] **Falco side-B** (350-352): the same with 16 frames of startup, so it hits on 18-21. Counted from there his side-B lasts 59 frames, and published frame data has the same 18-21 and 59.

## 2. Up-Bs that are one move

| | Move | States | Hits | Invulnerable | Length |
|---|---|---|---|---|---|
| [x] | Mario | 347, 348 | 3-24 | 3-6 | 38 |
| [x] | Dr. Mario | 347, 348 | 3-21 | 3 | 38 |
| [x] | Luigi | 355, 356 | 5-23 | 5-8 | 40 |
| [x] | Marth | 367, 368 | 5-10 | 5 | 40 |
| [x] | Roy | 367, 368 | 9-21 | 9 | 49 |
| [x] | Samus, in the air | 354 | 4-27 | up to 3 | 48 |
| [x] | Samus, on the ground | 353 | 4-29 | up to 5 | 50 |
| [x] | Mr. Game & Watch | 373, 374 | up to 37 | none | 40 |
| [x] | Bowser, in the air | 360 | 5-46 | none | 50, when his code drops him **(code)** |
| [x] | Bowser, on the ground | 359 | 5-46 | up to 4 | 80 |
| [x] | Donkey Kong, in the air | 382 | 2-5, 11-66 | 2-5 (some hurtboxes 11-42) | 85 |
| [x] | Donkey Kong, on the ground | 381 | 3-5, 19-58 | 3-5 | 85 |
| [x] | Link and Young Link, in the air | 357 | 8-13, 16-20, 22-27, 31-37, 46-50 | none | 80 |
| [x] | Link, on the ground | 356 | 8-41 | none | 80 |
| [x] | Young Link, on the ground | 356 | 8-44 | none | 80 |
| [x] | Captain Falcon and Ganondorf | 353, 354 | 13-33, a grab | none | 65 |
| [x] | Peach | 361, 363, then 369 | 6-29, then 50-55 | 3 | 56 |

- **Peach:** the timer keeps going after the rise until she's able to put the parasol down, and stops there, without the float. Her rise goes straight into opening the parasol (369), which hits on its frames 10-15, and she can put it down on the frame after it (`ftCo_ItemParasolFallSpecial_IASA`). The parasol item has no hitbox of its own, and 362 and 364 are never used.
- **Falcon and Ganondorf:** touching them is getting grabbed, so the grab counts as magenta.

## 3. Up-Bs in several parts

- [x] **Sheik**: startup (358) 36 frames, invulnerable from 18. Vanished (359) 20 frames, invulnerable the whole time **(code)**. Reappearing (360) 40 frames, nothing. The explosion where she vanished is an item (`it_802B1C60`) with a hitbox for its first 14 frames, taken as 36-49 of the move.
- [x] **Zelda**: startup (352) 34 frames, hits 10-11, invulnerable on 33. Gone (353) 20 frames, invulnerable **(code)**. Reappearing (354) never hits: its script makes a hitbox and removes it after a plain wait of 2, which is over on frame 1, the frame it starts on.
- [x] **Mewtwo**: startup (356) 8 frames, nothing. Gone (357) 10 frames, invulnerable **(code)**. Reappearing (358) nothing.
- [x] **Ness PK Thunder 2** (361, 365): hits up to 35, invulnerable up to 8, 70 frames. While he steers the thunder (358, 359, 362, 363) he's green with no set end, so tint without a fuse. If the thunder ends without hitting him (360, 364) it's 30 frames of green, and bouncing off a wall (366) is 25.
- [x] **Pikachu**: startup (356) 14 frames, hitting on its last (13). Each zip (357) hits for its 5 frames. The ending (358) is 50 frames with nothing, and a second zip leaves it on its frame 9.
- [x] **Pichu**: the same with 8-frame zips and no hitbox at all, so all green.
- [x] **Kirby**: startup (389) 23 frames, the rise (390) hits on its first 2 frames and 24-33, then the drop (391) until he lands (392), 34 frames. The wave he lands with is an item **(code)**, a projectile that goes 4 units a frame for 25 frames, so it isn't shown.
- [x] **Ice Climbers, with Nana**: separate timers for each.
    - **Nana**: invulnerable for the 13 frames of her windup (361), then invulnerable and hitting for the 43 frames she's thrown (365, or 362 once she lands). Her other states (363, 364, 366) are never used.
    - **Popo**: no hitbox and nothing invulnerable in his scripts (347-356), so his timer is green the whole time (decided). He winds up for 17 frames (352) and throws her (353), then she pulls him up on the throw's frame 12 (354): 89 in all.
- [x] **Ice Climbers, Popo alone** (355, 356): nothing, so green for 60 frames. He starts in 352 either way and his code switches on frame 5, so his fuse is the long one until then.

## 4. Side-Bs

- [x] **Marth and Roy, first hit** (358 in the air): hits 6-8 of 30. Only the first, not the rest of the dance.
- [x] **Luigi**: startup (349) 18 frames and the charge (350) have nothing. The launch, normal and misfire (353, 354), hits from 4, and his code turns it into the flight (351) on that frame, which keeps the hitbox until it ends at 44. The charge ends when he lets go (90 at most), so tint without a fuse until he launches. The ending (352) is green for 30 frames, or 41 landing (346).
- [x] **Ice Climbers**: Popo alone (345) hits 12-55 of 90 in 11 short bursts. With Nana (346, and hers 360) it's 10-52 of 70 in 8. The later bursts are 4 frames or more apart, so the gaps are green, which took moves of up to 6 windows. On the ground too (343, 344, 359), since landing in the middle goes on with it.
- [x] **Jigglypuff Pound** (364): hits 12-27 of 46.
- [x] **Jigglypuff Rollout** (neutral-B): yes, it can work. The startup and charge have no hitbox, so green, and the roll (350, 358) hits while it's fast enough: under a speed of 2 **(code)** turns its hitbox off, so the tint reads the hitbox instead of a frame. She holds the charge as long as she likes and the roll ends by speed, so it's a tint without a fuse. The turn states (351, 359) and the bounce off a hit (362) are green, and so is the ending, with a fuse for its 32 frames.
- [x] **Captain Falcon and Ganondorf** (351 in the air, 80 frames): running into them sets off the punch (352, 45 frames), which hits 3-7. That only works while a script flag is on, 18-34, so magenta then and green after. Only in the air, like Marth's.
- [x] **Pikachu and Pichu**: startup 14, a held charge (90 at most for Pikachu, 180 for Pichu), then the launch (352) hits from 4 and turns into the flight (350) on that frame, which keeps the hitbox until it ends at 40. (Pikachu's launch script says 4-29, but it's no longer running by then.) Like Luigi's, no fuse while charging. The ending (351) is 30 frames, and landing (346) 45 for Pikachu and 30 for Pichu.
- [x] **Peach**: 32 frames of startup in the air (357) or 22 on the ground (354), then the flight (360), 25 frames, which checks for a touch on its first 10. A touch, or a wall at any point, puts her in 359 (28 frames) and makes an item on her, the explosion, which hits for its first 2 frames (item 0, `it_802BD158`). A miss ends in 358 (28 frames), or 355 landing (33). On the ground too, since the flight is the same state either way.
- [x] **Yoshi**: the startup (356, 360; 20 frames), the drop until he lands (361) and turning around (358) have no hitbox. The roll (357) and its bounces (362) hit the whole time. It ends after 360 frames, sooner if he hits something or presses B after the first 50, so it's a tint without a fuse that reads the hitbox, like Rollout. The ending is 40 frames (359, 363). On the ground too, since it's the same states.
- [x] **Donkey Kong, Mario, Dr. Mario and Kirby**: they only stall, but all have short windows: Donkey Kong 20-21 of 60, Mario and Dr. Mario 12-14 of 36, Kirby 7-46 of 70. All in the air only (380, 346, 384).

## 5. Everyone, and Yoshi

- [x] **Air dodge** (EscapeAir, state 236 for everyone): cyan 4-29, then green to the end. Exceptions: Peach and Zelda only 4-19, and Bowser 3-29. It's 50 frames, 49 for Mario, Dr. Mario, Luigi, Ness, Popo and Nana (who uses Popo's), and 40 for Mewtwo. It shows over the stage too: startup and endlag can both be punished. Landing changes the state, which ends the fuse. A table row can be for anyone now (`FTKIND_ANY`), after the ones with a row of their own.
- [x] **Yoshi's double jump** (JumpAerialF, state 27, 70 frames): armor for as long as he's in the jump **(code)**. The game takes it away as soon as the state changes, so an aerial, an air dodge or landing ends the timer by itself. It's knockback armor (120 units), not invincibility: he still takes damage, and a strong enough hit goes through. It's shown in cyan anyway, the same as invincibility, instead of another color (decided).

## 6. Maybe

- [x] **Down-Bs that recover**, only in the air (the user asked for them):
    - Mario (state 350, 80 frames): hits 8-28 with 2-frame gaps, then 38-39. Dr. Mario (350, 80): 8, 14, 21, 28-29 and 38-39. Luigi (358, 80): 6-29 and 43.
    - Falcon and Ganondorf: 359 (30 frames, hits 15-29), then 361 if they're still in the air (29 more, nothing). 360 is the landing, from either (45 frames, hits 0-1). Its rate is attribute 0x80: 1 for Falcon, 0.8 for Ganondorf.
- [x] **Grapples**: Samus, Link and Young Link in the air (the user asked for them, with how long they can hang).
    - AirCatch is 357 for Samus and 360 for the Links, 60 frames, hitting 9-27 and 10-17. A miss ends helpless. AirCatchHit (358 and 361) is latched on, and its animation doesn't end it: the chain does, an item with a state of its own **(code)**.
    - The chain swings them out (item state 6), hangs them (8) or pulls them in once A is pressed (7), which ends in a ledge grab or a hop up. Hitting the stage while swinging drops them too.
    - The hang counts down from 180 (attribute `0xB8` for the Links, `0xD0` for Samus) in the float at `0x2344`, then `ftCo_80090780` puts them in a tumble. It isn't infinite, except for Samus's extended grapple with L held, which adds the frame back.
- Left out: Yoshi's and Jigglypuff's up-Bs, which don't recover, and Zelda's, Sheik's, Ness's, Samus's, the Links', Bowser's, Mewtwo's and Mr. Game & Watch's side-Bs.

## To decide

Each has the choice I'd start with, so none of them hold up the work.

- **Projectiles** (Kirby's landing wave, Ness's thunder): they don't turn the character magenta, since the fuse is about hitting the character itself. Kirby's wave could be magenta for its first few frames, while it's still right in front of him.
- **Side-Bs on the ground**: Marth's, Roy's, Jigglypuff's, Donkey Kong's, the Marios', Kirby's, Falcon's and Ganondorf's only show in the air, since on the ground they're ordinary attacks. Landing in the middle of one ends its fuse.
- **A shortened side-B** (Fox, Falco): the fuse jumps to the ending while the illusion can still hit for up to 4 frames. I'd leave it, since a green that's early only happens there. Following the item itself would fix it.
- **A vanished character** (Sheik, Zelda, Mewtwo): Training Mode keeps the fuse on them, for practice. The Gecko code hides it, since online it would show where your opponent is going.
- **Long moves**: every fuse is 0.4 units a frame, so Zelda's is 46 units wide. If that's too much, the green at the end could stop after 30 frames or so.
- **Short gaps between hits.** Fox's are 1 frame and shown as one magenta window. The same rule would treat gaps under 4 frames as magenta, which covers the tornadoes and Link's 2 to 3 frame gaps, and leave longer ones green.
- **Air dodges near the ground.** Decided by the user: they show everywhere, like any other recovery, and landing cuts the fuse short. At first they only showed with no floor under the character, so wavedashes wouldn't flash, but that hid every air dodge over the stage.
- **Yoshi's double jump over the stage**: it shows there too, since he has the armor either way. If it's too much in neutral, it can go by the same rule as grapples.
- **Some hurtboxes intangible** (Donkey Kong's arms): still green, since he can be hit.
- **The invincibility fuse without a move** has no tint of its own, only the fuse. It could tint cyan too, but that would cover the Stoplight's red and yellow.
- **Grapples over the stage**: only shown with no floor under them, since there they're ordinary attacks.
- **After the move**, while falling helpless: nothing is drawn, as with Fox now.
- **The Fox Up-B Fuse code**: keep it beside the new one, or retire it once the new one covers him. Both hook the same instruction, so only one can be on.
