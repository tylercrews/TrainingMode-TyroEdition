# Crouch canceling: which hits, and to what percent

**The table is [crouch-cancel.xlsx](crouch-cancel/crouch-cancel.xlsx)**, which opens in Excel or Google Sheets. It has
every hit in the game that can reach someone on the ground (1,351 of them, strong and weak hitboxes apart) against all
26 characters.

Three things decide what happens to you:

- **Crouching** cuts the hit's knockback by a third.
- **Holding down** pulls you 3 units into the floor as hitlag ends. It works without the crouch too, only not as long.
- **Where exactly the stick is.** Down and toward the attacker still crouches, but you get popped up at around half the
  percent.

## Reading the table

Each cell is **knocked down from / knocked up from**, in percent before the hit. Marth's forward air tipper on a
crouching Fox holding straight down is `65 / 139`:

| Fox's percent | What happens |
| --- | --- |
| 0 to 64 | He stays on his feet |
| 65 to 138 | He's knocked down where he stands, and can tech |
| 139 and up | He's knocked up into the air |

- **Bold:** you're knocked up before the hit is strong enough to knock you down, so there's no floor to tech on.
- **never:** it doesn't happen by 999%.
- **`*`:** you may be knocked up sooner than it says ([why](#what-isnt-in-it)).
- **Down DI and Bad DI:** the two columns for each character. Down DI is the left stick straight down. Bad DI is the
  worst full tilt that still holds the crouch, nearly always down and toward the attacker, 39° below horizontal.
- **Not crouching:** the second tab, for holding down while you're on the ground doing anything else.
- **Order:** the characters go from lightest to heaviest. To see one attacker, use the filter on the first column.

A few hits on Fox:

| Hit | Crouching, Down DI | Crouching, Bad DI | Not crouching, Down DI |
| --- | --- | --- | --- |
| Marth forward air, tipper | 65 / 139 | **65 / 58** | 18 / 67 |
| Marth forward smash, tipper | 3 / 138 | 3 / 30 | 0 / 60 |
| Sheik forward tilt | 80 / 152 | **80 / 65** | 24 / 72 |
| Falco down air | 71 / 163 | 71 / 88 | 35 / 97 |
| Peach down smash, strong | 51 / 257 | 51 / 96 | 12 / 149 |
| Fox up smash | 21 / 48 | **21 / 15** | 0 / 17 |
| Fox shine | never | never | 0 / never |

## How to crouch cancel

1. **Be in the crouch when you're hit.** It counts from the crouch's first frame (the states Squat and SquatWait).
   Standing back up doesn't count. You can crouch out of standing, walking and the end of a run, but not out of a dash.
2. **Hold the stick straight down, all the way.** A crouch starts past 0.6875 down and holds to 0.625, so the stick can
   drift well to the side without you standing up.
3. **Don't half-tilt it.** The pull to the floor needs the stick at least 0.7 out in any direction. Between 0.625 and
   0.7 you're crouching with no pull at all: 1,008 of the 1,351 hits take a crouching Fox off the ground from 0%.
4. **The C-stick can do the pull.** Held down as hitlag ends, it pulls you the full 3 units wherever the left stick is,
   and the left stick only does the DI. Press it once you've been hit, since out of a crouch it's a down smash.
5. **Past the first number, tech.** You touch the floor the frame hitlag ends, so press L or R as you're hit. Holding
   them does nothing to the knockback.

Under the first number, a hit that would have launched you puts you in a normal landing, so you can act after its few
frames instead of sitting through hitstun. A hit that slides you along the floor doesn't: you're in hitstun until it
ends.

### Why it stops working

- **Knockback 80** is where you're knocked down. Crouching raises the percent a hit gets there, since only two thirds of
  it counts.
- **The launch beats the pull** is where you're knocked up. As hitlag ends, the pull takes you 3 units down and the
  launch moves you its first frame up. If you end above the floor, you're gone. Steep hits get there first.
- **DI** turns the launch up to 18°. Straight down flattens most hits. Toward the attacker steepens them, on top of
  pulling you down only 1.9 units instead of 3.
- **Hits into the floor** (Falco's down air) slide you under 80 knockback. From 80 they bounce you off it at 0.8 of their
  speed.

## What isn't in it

- **Hits that aren't normal knockback:** grabs, throws, sleep, burying, freezing, Disable and Fox's laser.
- **Damage that depends on the moment:** Roy's Counter, Oil Panic, and Link's and Young Link's down air bounces.
- **Items** other than a character's own, and Kirby's copied specials.
- **Stale moves and charged smashes.** Stale hits are weaker, so you hold on longer. Charged ones are stronger.
- **Smash DI**, slopes and platform edges.
- **Hits with 10 frames of hitlag or more**, the ones with a `*`, may knock you up sooner. Leaving the ground locks your
  feet's collision to the floor for 10 frames, and hitlag uses them up. After that your feet are wherever the hurt pose
  has them. Crouching, that's only 9 hits, like Ganondorf's down air, Pikachu's forward smash and a full Charge Shot.
  Standing, it's 71, Captain Falcon's knee included. The table doesn't count it, but
  [Crouch Cancel Training](../../docs/CROUCH-CANCEL-TRAINING.md) does for the ones it has: Pikachu's forward smash knocks
  Marth up from 0% instead of 126%, and Ganondorf's down air from 7% instead of 50%.

## Using it in an event

[crouch-cancel.json](crouch-cancel/crouch-cancel.json) is the same table as numbers, one hit to a line:

- **Which hit it is:** `kind` (the attacker's internal ID), `states` (their `state_id`), `boxes` (the hitbox's index in
  `ftHit hitbox[4]`) and `frames` (from the start of the state). A projectile has `item` instead: its article and state.
- **Its numbers:** `damage`, `angle`, `growth`, `base`, `set` and `element`, as in `ftHit`'s `dmg`, `angle`, `kb_growth`,
  `kb`, `wdsk` and `attribute`. `hitlag` is the frames you're frozen, crouching then not.
- **The percents:** `crouch_down`, `crouch_up`, `crouch_up_bad`, and the same three starting with `stand_`. Each has 26,
  in the order of `defenders`, and `null` is never.

[Crouch Cancel Training](../../docs/CROUCH-CANCEL-TRAINING.md) (T14) is the event this was for. An event doesn't have to carry the table, since the game can work it out for whatever hitbox is coming:

1. `Fighter_KnockbackCalculate` gives the knockback, with the hit's damage in the defender's `dmg.percent_temp`.
   `src/edgeguard.c` calls it for Fox's shine. Multiply it by 0.6667 if the defender's `state_id` is `ASID_SQUAT` or
   `ASID_SQUATWAIT`. After a hit, `dmg.force_applied` already has all of that.
2. It's a knockdown from 80.
3. `height()` in `scripts/crouch_cancel.py` is the launch in 30 lines: over 0 is knocked up. How far over or under is how
   close it was, and running it with the stick straight down says whether better DI would have saved you.

Use the table to pick the hits and percents worth practicing, like percents between a hit's two columns, where only the
stick decides it.

## How it was measured

`python scripts/crouch_cancel.py --write` makes both files from `melee.iso`: the hitboxes from every character's move
scripts, the weights and gravities from their attributes, and the rules from the Melee decomp. Its docstring has the
rules. Without `--write` it prints one matchup, like `--from Marth --vs Fox`, with `--standing` for not crouching.

`tests/test_crouch_cancel.py` runs the game's own knockback, crouch, launch, DI and movement code. Every hit lands on
two characters, crouching and not, at the table's percents and one under them, and 1,800 more land at random percents and
sticks. They all agree.

### Checking it in game

This hasn't been checked in Dolphin yet. The model stops at whether you're under the floor on the first frame out of
hitlag, so the landing itself is what to check. In the Training Lab, with Fox as the one crouching and holding straight
down, Marth's forward air tipper should:

- leave him on his feet at 64%,
- knock him down at 65% and at 138%,
- and send him up at 139%.
