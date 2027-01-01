# The fastest up air after Fox's up throw

The soonest a perfect up air can land its **strong hit** (13%), by character, percent and DI. The weak hit before it (5%) isn't enough by itself. [Fox Upthrow Followup Practice](../docs/FOX-UPTHROW-FOLLOWUPS.md) uses it for its **Simulated Best Upair** row, to color **Your Attempt** by, and to play it for you with **Show Best Uair** ([Jigglypuff at 24%](fox-uthrow/jigglypuff-24-best-up-air.mp4)). Connected's colors still go by when the CPU can act.

This used to go by the up air's first hit. In the game, 28% of those only landed the weak one, and one was a phantom.

**The table is [fastest-up-air.xlsx](fox-uthrow/fastest-up-air.xlsx)**: every character, every 5% to 200%, at 13 amounts of DI, with the fastest up air and how to do it. [fastest-up-air.json](fox-uthrow/fastest-up-air.json) is the same thing as data. The event has every percent and every degree, in `src/uthrow_best.h`.

## What the numbers say

- **When to double jump isn't as complicated as it sounds.** [How high they are decides it](frame-curiosities/JUMP-SPEED.md#fox): not at all when they're low, right away in the middle, and a little later the higher they go. A few frames either way costs you one.
- **The fastest possible is 14 frames**: 3 of jump squat, then the strong hit on the up air's 11th. On the fast fallers and heavies it's 15 to 18 at 100% without DI. Floaties are at 22 or more by then, and Jigglypuff's at 30.
- **The weak hit usually misses.** That's true of about three quarters of the fastest ways: Fox starts the up air early, on his way up, and only the strong hit gets there. Without DI it's more often the other way around up to 40%, where it's hard to miss them (57%). When the weak one lands, you both freeze for 3 frames, and the strong one comes 5 to 9 frames after it.
- **Full DI usually costs you 1 to 6 frames** up to 100%, since you have to go after them: all of the fastest ways start with a dash or a turnaround, against 7% without DI. Past 150% it's around 6, but about a fifth of the time it's sooner, since DI also keeps them lower.
- **Being fast enough and being the fastest are different things.** Even the fastest up air is in time less than half the time (39% of the table without DI, 22% with full DI), and on Mario, Dr. Mario, Luigi, Ness, Peach, Samus, Yoshi and Zelda it never is without DI.
- **Hardly anyone does the fastest one.** Out of 822 up airs that landed the strong hit after an up throw in real replays, 1% were the fastest, 10% were within 2 frames and nearly three quarters were 5 or more behind it. Another 209 only landed the weak hit.

## By character

The fastest strong hit / how many frames you have. Bold is in time, and - is one that can't hit. Frames count from 1 on the first one Fox can act. Percents are before the throw, and full DI here is the way Fox faces.

| Character | 0%, no DI | 50% | 100% | 150% | 0%, full DI | 50% | 100% | 150% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mario | 17 / 6 | 16 / 12 | 22 / 18 | 33 / 24 | 18 / 6 | 18 / 12 | 26 / 18 | 33 / 24 |
| Fox | - / 13 | **17** / 19 | **17** / 25 | **16** / 31 | - / 11 | 20 / 19 | **24** / 25 | **25** / 31 |
| Captain Falcon | - / 5 | 17 / 11 | **16** / 17 | **16** / 23 | - / 5 | - / 11 | 24 / 17 | **21** / 23 |
| Donkey Kong | - / 2 | 17 / 8 | 15 / 14 | **18** / 20 | - / 2 | 23 / 8 | 22 / 14 | 25 / 20 |
| Kirby | 18 / 15 | **17** / 21 | **24** / 27 | 48 / 33 | 18 / 15 | **20** / 21 | **25** / 27 | 38 / 33 |
| Bowser | 17 / 1 | 17 / 7 | 15 / 13 | 20 / 19 | 18 / 1 | 19 / 7 | 19 / 13 | 29 / 19 |
| Link | 17 / 5 | 17 / 11 | **15** / 17 | **21** / 23 | 17 / 5 | 17 / 11 | 19 / 17 | 30 / 23 |
| Sheik | 17 / 9 | 17 / 15 | **16** / 21 | **22** / 27 | 16 / 9 | 18 / 15 | **18** / 21 | 29 / 27 |
| Ness | 17 / 8 | 16 / 14 | 21 / 20 | 30 / 26 | 19 / 8 | 17 / 14 | 26 / 20 | 33 / 26 |
| Peach | 17 / 9 | 17 / 15 | 22 / 21 | 44 / 27 | 18 / 9 | 19 / 15 | 25 / 21 | 36 / 27 |
| Popo | 17 / 10 | **16** / 16 | 23 / 22 | 37 / 28 | 18 / 10 | 19 / 16 | 25 / 22 | 33 / 28 |
| Pikachu | 16 / 12 | **16** / 18 | **19** / 24 | **27** / 30 | 18 / 12 | 22 / 18 | **24** / 24 | **30** / 30 |
| Samus | 17 / 3 | 16 / 9 | 23 / 15 | 38 / 21 | 18 / 3 | 19 / 9 | 25 / 15 | 37 / 21 |
| Yoshi | 17 / 3 | 15 / 9 | 18 / 15 | 25 / 21 | 18 / 3 | 19 / 9 | 22 / 15 | 31 / 21 |
| Jigglypuff | 19 / 18 | **20** / 24 | **30** / 30 | - / 36 | 20 / 18 | **20** / 24 | **28** / 30 | - / 36 |
| Mewtwo | 17 / 10 | **15** / 16 | **22** / 22 | 41 / 28 | 18 / 10 | 18 / 16 | 24 / 22 | 34 / 28 |
| Luigi | 15 / 6 | 18 / 12 | 24 / 18 | 43 / 24 | 18 / 6 | 21 / 12 | 27 / 18 | 37 / 24 |
| Marth | 16 / 10 | **15** / 16 | **17** / 22 | **25** / 28 | 18 / 10 | **16** / 16 | **22** / 22 | **28** / 28 |
| Zelda | 16 / 9 | 17 / 15 | 24 / 21 | - / 27 | 18 / 9 | 21 / 15 | 26 / 21 | 43 / 27 |
| Young Link | 17 / 10 | 18 / 16 | **16** / 22 | **22** / 28 | 18 / 10 | 20 / 16 | **19** / 22 | 30 / 28 |
| Dr. Mario | 17 / 6 | 16 / 12 | 22 / 18 | 33 / 24 | 18 / 6 | 18 / 12 | 26 / 18 | 33 / 24 |
| Falco | - / 12 | **17** / 18 | **17** / 24 | **16** / 30 | - / 11 | - / 18 | **24** / 24 | **25** / 30 |
| Pichu | **18** / 20 | **19** / 26 | **19** / 32 | **28** / 38 | **18** / 20 | **18** / 26 | **24** / 32 | **29** / 38 |
| Mr. Game & Watch | **17** / 18 | **16** / 24 | **19** / 30 | **30** / 36 | **18** / 18 | **16** / 24 | **23** / 30 | **29** / 36 |
| Ganondorf | 17 / 3 | 16 / 9 | 16 / 15 | **20** / 21 | 15 / 3 | 20 / 9 | 19 / 15 | 31 / 21 |
| Roy | 17 / 10 | 17 / 16 | **15** / 22 | **20** / 28 | 18 / 10 | 17 / 16 | **19** / 22 | **27** / 28 |

At 0%, Fox, Falco, Captain Falcon and Donkey Kong land before the strong hit can reach them.

## How to do it on Fox

| Percent | No DI | Full DI ahead | Full DI behind |
| --- | --- | --- | --- |
| 25% | 17: short hop, weak hit on 11 | -: can't | -: can't |
| 50% | 17: full hop, weak hit on 11 | 20: dash 1, short hop | 22: turn around, dash 4, short hop, weak hit on 16 |
| 75% | 17: full hop, weak hit on 11 | 22: dash 5, short hop, weak hit on 16 | 23: turn around, dash 3, short hop, weak hit on 17 |
| 100% | 17: full hop, weak hit on 11 | 24: dash 5, short hop, weak hit on 18 | 23: turn around, dash 5, short hop, weak hit on 18 |
| 125% | 18: full hop, weak hit on 12 | 25: dash 8, full hop, weak hit on 19 | 26: turn around, dash 6, full hop, weak hit on 20 |
| 150% | 16: full hop | 25: dash 7, full hop, weak hit on 20 | 26: turn around, dash 7, full hop, weak hit on 21 |
| 175% | 17: full hop, double jump on 2 | 24: dash 8, full hop | 26: turn around, dash 9, full hop |
| 200% | 19: full hop, double jump on 5 | 30: dash 11, full hop | 31: turn around, dash 11, full hop |

The dash's number is how many frames of it before the jump. Turning around is one more, before that. The double jump's is counted from the first frame in the air. When a few ways tie, it's the one with the least dash, then no double jump or the earliest.

## Real up airs, by color

The real ones that landed the strong hit, by the event's Connected colors:

| Color | Frames after the CPU could act | How many |
| --- | --- | --- |
| Cyan | before it could | 11% |
| Green | 1 to 4 | 10% |
| Yellow | 5 to 8 | 41% |
| Red | 9 or more | 39% |

And by how far behind the fastest one they were:

| The fastest | 1 to 2 behind | 3 to 4 | 5 to 8 | 9 or more |
| --- | --- | --- | --- | --- |
| 1% | 9% | 17% | 39% | 34% |

The two still disagree sometimes. 22% were too late, but within 4 frames of the fastest anyone could have done. 5% were in time, but could have been 5 or more frames sooner.

## In the event

- **Simulated Best Upair**, the event's table's first row, has the best one's jump, double jump, up air and strong hit, all from the first frame Fox can act on. Your attempt's under it, and both are for the same throw. Its Connected is yellow when even the best is too late, and None when nothing hits within 48 frames, or before they land.
- **Your colors** go by the best one. Jumping on frame 1 is best unless it dashes or turns around first. Then a few jump frames often tie, and so can the up air's, and any of them is cyan.
- **Show Best Uair** plays it. The table has one set of inputs for each: the frame to jump on, a short or full hop, the double jump, the up air, and where Fox should be under them when it first hits. The event steers him there by the frame, and after a weak hit it follows them for the strong one.
- **It takes about 450 KB** on the disc and in memory during the event, as runs of percents that stay the same. Nothing's saved.

- **The Upair Overlay** can't use this table, since it goes by your own jump. It works out on each frame whether an up air would land, from where you both are and how fast you're going (`UpAirLands`). What it can't know is how the CPU's posed, so [scripts/uthrow_reach.py](../scripts/uthrow_reach.py) makes that from the same hitboxes and poses: how far over Fox's feet theirs can be, by how far across they are, for each frame of the tumble and of the up air. That's another 1.2 MB during the event, which leaves over 2 MB free.

**The overlay in the game.** In Dolphin, on 10 characters with early, late, short hopped and double jumps: 40 of 42 up airs pressed on the burst landed the strong hit, and the two that didn't were 10 units to the side. Pressed a frame before it, 1 in 11 did. All 37 of the best ones above had their burst by the frame they're pressed on.

- **Whether Fox is rising changes how high he reaches.** The hitboxes sweep from where they were a frame ago, so each one's stored for two speeds, and the event goes by his own. Before that, a late jump's burst was 1 or 2 frames late.

Still open:

1. **Whether Connected should go by the fastest one too.** With "the fastest" as cyan you'd hardly ever see it. Within 2 frames is 10% of real ones, and within 4 is 27%.
2. **Other followups.** This is only up air. At low percents an up tilt, up smash or regrab can be faster, and those aren't measured.
3. **Platforms.** There are none here, and landing on one changes what works.

## How it works

`python scripts/uthrow_fastest_uair.py --write` makes both files and the event's header in about 4 minutes. The throw, the launch and the hitboxes are [the followup table's](FOX-UPTHROW-FOLLOWUPS.md#how-it-works). Fox runs the game's own code through every mix of:

- standing still, up to 12 frames of dash ahead, or turning around with up to 12 frames of dash back
- a short hop or a full hop
- no double jump, or one on any of his first 24 frames in the air
- the stick held left, right or neutral from the frame after the jump press on. Anywhere between the farthest two counts as reachable.

Then either the weak hit misses and the strong one lands, or the weak one lands and the strong one does after it. After a weak hit they're launched up from where they were, and Fox can still drift.

A hit has to be .15 units in, since the game's own numbers can miss one that only just touches, and a weak hit that's meant to miss has to be .3 out. Five things were wrong until the event played them in the game:

- **After 60 frames in the air they change animation**, from DamageFlyTop to DamageFall. It isn't the tumble again.
- **An up air on his first frame off the floor puts gravity on him a frame sooner** than a jump does, so he's .23 lower for each frame after it.
- **Mewtwo's tail swings by itself**, so it doesn't count here. A hit on it can be a frame sooner.

- **The weak hit turns them toward Fox**, whichever side he's on.
- **The up air's hitboxes sweep** from where they were a frame ago, and so was he. How fast he's moving changes what they reach, so a hit has to work at any speed.

**Checked in the game.** The event's CPU did 323 of them, in Dolphin, on all 26 characters at random percents and DI. The strong hit landed on 319 (99%), and on this table's frame in 301 (93%). The others were mostly a frame sooner or later. Of the 4 that didn't, 2 missed, 1 was only the weak hit and 1 was a phantom, all at the edge of his reach.

**Checked against replays.** Of the strong hits on someone who'd done nothing since the throw, two beat the fastest here, by 1 frame each. Two more hit where this has no answer, so they're not in the 822.

`tests/test_uthrow.py` flies some of the best ones again, and checks that he jumps when it says and that they hit on that frame. It also has the event's CPU play some on an emulated Fox.

Not counted: fast falls, a run or a wavedash first, moving the stick partway, and hitting them after they land.
