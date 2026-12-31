# The fastest up air after Fox's up throw

The soonest a perfect up air can hit, by character, percent and DI. [Fox Upthrow Followup Practice](../docs/FOX-UPTHROW-FOLLOWUPS.md) uses it for its **Best Connect** OSD, to know when you should jump and up air for **Jump** and **Upair Start**, and to play it for you with **Show Best Uair** ([Jigglypuff at 24%](fox-uthrow/jigglypuff-24-best-up-air.mp4)). Connected's colors still go by when the CPU can act.

**The table is [fastest-up-air.xlsx](fox-uthrow/fastest-up-air.xlsx)**: every character, every 5% to 200%, at 13 amounts of DI, with the fastest up air and how to do it. [fastest-up-air.json](fox-uthrow/fastest-up-air.json) is the same thing as data. The event has every percent and every degree, in `src/uthrow_best.h`.

## What the numbers say

- **When to double jump isn't as complicated as it sounds.** [How high they are decides it](frame-curiosities/JUMP-SPEED.md#fox): not at all when they're low, right away in the middle, and a little later the higher they go. A few frames either way costs you one.
- **The fastest possible is 11 frames**: 3 of jump squat, then the up air's first hit on its 8th. On the fast fallers and heavies it's still 11 to 14 at 100% without DI. Floaties are at 20 or more by then.
- **Full DI usually costs you 1 to 5 frames** up to 100%, since you have to go after them: nearly all of the fastest ways start with a dash or a turnaround, against 3% without DI. Past 150% it's around 6, but about a fifth of the time it's sooner, since DI also keeps them lower.
- **Being fast enough and being the fastest are different things.** Even the fastest up air is in time only about half the time (53% of the table without DI, 34% with full DI), and on Mario, Dr. Mario, Luigi, Samus, Yoshi and Zelda it never is.
- **Hardly anyone does the fastest one.** Out of 1,030 up airs that hit after an up throw in real replays, 1% were the fastest, 16% were within 2 frames and over half were 5 or more behind it.

## By character

The fastest up air / how many frames you have. Bold is in time, and - is one that can't hit. Frames count from 1 on the first one Fox can act. Percents are before the throw, and full DI here is the way Fox faces.

| Character | 0%, no DI | 50% | 100% | 150% | 0%, full DI | 50% | 100% | 150% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mario | 11 / 6 | 14 / 12 | 21 / 18 | 32 / 24 | 13 / 6 | 17 / 12 | 24 / 18 | 33 / 24 |
| Fox | - / 13 | **11** / 19 | **11** / 25 | **13** / 31 | - / 11 | **13** / 19 | **17** / 25 | **20** / 31 |
| Captain Falcon | - / 5 | **11** / 11 | **11** / 17 | **13** / 23 | - / 5 | - / 11 | **16** / 17 | **21** / 23 |
| Donkey Kong | 11 / 2 | 11 / 8 | **13** / 14 | **17** / 20 | - / 2 | 16 / 8 | 19 / 14 | 25 / 20 |
| Kirby | **12** / 15 | **16** / 21 | **23** / 27 | 46 / 33 | **13** / 15 | **18** / 21 | **24** / 27 | 36 / 33 |
| Bowser | 11 / 1 | 11 / 7 | **13** / 13 | **19** / 19 | 12 / 1 | 13 / 7 | 17 / 13 | 27 / 19 |
| Link | 11 / 5 | 12 / 11 | **14** / 17 | **20** / 23 | 13 / 5 | 15 / 11 | 18 / 17 | 26 / 23 |
| Sheik | 11 / 9 | **11** / 15 | **13** / 21 | **20** / 27 | 13 / 9 | **13** / 15 | **17** / 21 | 28 / 27 |
| Ness | 12 / 8 | **14** / 14 | **20** / 20 | 29 / 26 | 13 / 8 | 17 / 14 | 24 / 20 | 32 / 26 |
| Peach | 12 / 9 | **15** / 15 | **21** / 21 | 40 / 27 | 13 / 9 | 18 / 15 | 24 / 21 | 36 / 27 |
| Popo | 12 / 10 | **15** / 16 | **21** / 22 | 35 / 28 | 13 / 10 | 18 / 16 | 23 / 22 | 32 / 28 |
| Pikachu | **11** / 12 | **13** / 18 | **17** / 24 | **26** / 30 | **12** / 12 | **15** / 18 | **22** / 24 | **29** / 30 |
| Samus | 11 / 3 | 14 / 9 | 22 / 15 | 37 / 21 | 12 / 3 | 18 / 9 | 24 / 15 | 36 / 21 |
| Yoshi | 11 / 3 | 12 / 9 | 17 / 15 | 24 / 21 | 12 / 3 | 14 / 9 | 22 / 15 | 28 / 21 |
| Jigglypuff | **13** / 18 | **18** / 24 | **29** / 30 | - / 36 | **14** / 18 | **18** / 24 | **27** / 30 | - / 36 |
| Mewtwo | 12 / 10 | **14** / 16 | **20** / 22 | 39 / 28 | 13 / 10 | 17 / 16 | **22** / 22 | 34 / 28 |
| Luigi | 12 / 6 | 16 / 12 | 24 / 18 | 40 / 24 | 13 / 6 | 19 / 12 | 26 / 18 | 37 / 24 |
| Marth | 11 / 10 | **13** / 16 | **16** / 22 | **24** / 28 | 13 / 10 | **15** / 16 | **20** / 22 | **27** / 28 |
| Zelda | 12 / 9 | 16 / 15 | 23 / 21 | - / 27 | 13 / 9 | 19 / 15 | 25 / 21 | 40 / 27 |
| Young Link | 11 / 10 | **12** / 16 | **14** / 22 | **21** / 28 | 12 / 10 | **14** / 16 | **19** / 22 | **26** / 28 |
| Dr. Mario | 11 / 6 | 14 / 12 | 21 / 18 | 32 / 24 | 13 / 6 | 17 / 12 | 24 / 18 | 33 / 24 |
| Falco | - / 12 | **11** / 18 | **11** / 24 | **13** / 30 | - / 11 | **13** / 18 | **16** / 24 | **19** / 30 |
| Pichu | **11** / 20 | **12** / 26 | **17** / 32 | **26** / 38 | **12** / 20 | **13** / 26 | **19** / 32 | **28** / 38 |
| Mr. Game & Watch | **11** / 18 | **13** / 24 | **17** / 30 | **27** / 36 | **12** / 18 | **14** / 24 | **20** / 30 | **28** / 36 |
| Ganondorf | 11 / 3 | 11 / 9 | **13** / 15 | **19** / 21 | 15 / 3 | 13 / 9 | 19 / 15 | 26 / 21 |
| Roy | 11 / 10 | **12** / 16 | **13** / 22 | **18** / 28 | 12 / 10 | **13** / 16 | **18** / 22 | **25** / 28 |

At 0%, Fox, Falco and Captain Falcon land before an up air can reach them.

## How to do it on Fox

| Percent | No DI | Full DI ahead | Full DI behind |
| --- | --- | --- | --- |
| 25% | 11: short hop | -: can't | -: can't |
| 50% | 11: full hop | 13: dash 1, short hop | 16: turn around, dash 1, short hop |
| 75% | 11: full hop | 15: dash 2, short hop | 15: turn around, dash 2, short hop |
| 100% | 11: full hop | 17: dash 3, full hop | 17: turn around, dash 3, short hop |
| 125% | 12: full hop | 18: dash 4, full hop | 19: turn around, dash 3, full hop |
| 150% | 13: full hop, double jump on 1 | 20: dash 5, full hop | 21: turn around, dash 6, full hop |
| 175% | 15: full hop, double jump on 2 | 23: dash 6, full hop | 25: turn around, dash 8, full hop |
| 200% | 18: full hop, double jump on 5 | 29: dash 10, full hop | 30: turn around, dash 10, full hop |

The dash's number is how many frames of it before the jump. Turning around is one more, before that. The double jump's is counted from the first frame in the air. When a few ways tie, it's the one with the least dash, then no double jump or the earliest.

## Real up airs, by color

The real ones, by the event's Connected colors:

| Color | Frames after they could act | How many |
| --- | --- | --- |
| Cyan | before | 29% |
| Green | 1 to 4 | 50% |
| Yellow | 5 to 8 | 17% |
| Red | 9 or more | 4% |

And by how far behind the fastest one they were:

| The fastest | 1 to 2 behind | 3 to 4 | 5 to 8 | 9 or more |
| --- | --- | --- | --- | --- |
| 1% | 15% | 31% | 40% | 13% |

The two disagree a lot. 31% were too late, but within 4 frames of the fastest anyone could have done. 13% were in time, but could have been 5 or more frames sooner.

## In the event

- **Best Connect** is the frame it hits on, for the throw you're on or about to do. It's yellow when even the best is too late, and None when nothing hits within 48 frames, or before they land.
- **Jump** goes by the best one's jump. That's frame 1 unless it dashes or turns around first. Then a few jump frames often tie, and any of them is cyan. **Upair Start** goes by the best one's up air press the same way.
- **Show Best Uair** plays it. The table has one set of inputs for each: the frame to jump on, a short or full hop, the double jump, the up air, and where Fox should be under them when it hits. The event steers him there by the frame.
- **It takes about 340 KB** on the disc and in memory during the event, as runs of percents that stay the same. 135 KB of that was the frames, and the rest is what it takes to play them. Nothing's saved.

Still open:

1. **Whether Connected should go by the fastest one too.** With "the fastest" as cyan you'd hardly ever see it. Within 2 frames is 16% of real ones, and within 4 is 47%.
2. **Other followups.** This is only up air. At low percents an up tilt, up smash or regrab can be faster, and those aren't measured.
3. **Platforms.** There are none here, and landing on one changes what works.

## How it works

`python scripts/uthrow_fastest_uair.py --write` makes both files and the event's header in about a minute. The throw, the launch and the hitboxes are [the followup table's](FOX-UPTHROW-FOLLOWUPS.md#how-it-works). Fox runs the game's own code through every mix of:

- standing still, up to 12 frames of dash ahead, or turning around with up to 12 frames of dash back
- a short hop or a full hop
- no double jump, or one on any of his first 24 frames in the air
- the stick held left, right or neutral from the frame after the jump press on. Anywhere between the farthest two counts as reachable.

Each has to be .15 units in, since the game's own numbers can miss one that only just touches. Three things were wrong until the event played them in the game:

- **After 60 frames in the air they change animation**, from DamageFlyTop to DamageFall. It isn't the tumble again.
- **An up air on his first frame off the floor puts gravity on him a frame sooner** than a jump does, so he's .23 lower for each frame after it.
- **Mewtwo's tail swings by itself**, so it doesn't count here. A hit on it can be a frame sooner.

**Checked in the game.** The event's CPU did 507 of them, in Dolphin, on all 26 characters at random percents and DI: 491 hit on this table's frame (97%), every one with no DI among them. The rest were mostly 2 to 4 frames late or missed, with DI and at the edge of his reach. Four hit a frame sooner.

**Checked against replays.** Of the 1,033 up airs that hit someone who'd done nothing since the throw, one beat the fastest here, by 1 frame. Three hit 72 or more frames after Fox could act, past the 48 this looks at, so they're not in the 1,030.

`tests/test_uthrow.py` flies some of the best ones again, and checks that he jumps when it says and that they hit on that frame. It also has the event's CPU play some on an emulated Fox.

Not counted: fast falls, a run or a wavedash first, moving the stick partway, and hitting them after they land.
