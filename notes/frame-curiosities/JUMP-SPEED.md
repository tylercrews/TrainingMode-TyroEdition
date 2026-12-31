# Full hop or instant double jump: which gets you there first?

**Only Fox and Sheik get anywhere faster by double jumping right away.** Fox's double jump is 1.2 times as strong as his full hop and Sheik's is 1.1, so doing it on their first frame in the air is never behind the full hop, and gets ahead by up to 5 frames for Fox and 6 for Sheik. Everyone else's is about as strong as their full hop or weaker, so it throws away speed they already had: it's never faster, and it doesn't go as high as the full hop alone (except for Ness, Peach, Yoshi and Mewtwo, who get higher but a lot later).

**The best time to double jump is later the higher you're going**, and it's forgiving. For Fox, anything in a range of 4 to 9 frames gets there within a frame of the fastest.

**The table is [jump-speed.xlsx](jump-speed/jump-speed.xlsx)**: every character at every height, with the full hop, the earliest double jump, and the fastest way with the frame to double jump on. [jump-speed.json](jump-speed/jump-speed.json) is the same thing as data.

## Fox

Heights are how far his feet have gone up. For scale, a full hop goes up 31. Frames count from 1 on the jump press, and his jump squat is the first 3. The double jump's frame is counted in the air, so 1 is the first frame off the ground.

| Height | Full hop | Earliest double jump | Fastest | Double jump on | Within a frame of it |
| --- | --- | --- | --- | --- | --- |
| 5 | 5 | 5 | 5 | None | any, or none |
| 10 | 6 | 6 | 6 | None | any, or none |
| 15 | 8 | 7 | 7 | 1 | any, or none |
| 20 | 10 | 9 | 9 | 1 | any, or none |
| 25 | 13 | 11 | 10 | 2 | 1 to 8 |
| 30 | 17 | 13 | 12 | 2 | 1 to 9 |
| 35 | - | 15 | 13 | 5 | 2 to 8 |
| 40 | - | 21 | 15 | 5 | 3 to 10 |
| 45 | - | - | 17 | 6 | 4 to 11 |
| 50 | - | - | 19 | 7 | 6 to 11 |
| 55 | - | - | 22 | 7 | 7 to 13 |
| 60 | - | - | 25 | 9 | 8 to 14 |
| 65 | - | - | 28 | 11 | 11 to 15 |
| 70 | - | - | 34 | 14 | 14 to 17 |

- **Under 15 it doesn't matter.** You're there before the double jump has done anything.
- **From 15 to 30** double jump on frame 1 or 2. The earliest one is 1 to 4 frames faster than the full hop.
- **Past 35** wait, a little longer the higher it is. The earliest one tops out at 40, and by then it's 6 frames slower than waiting until frame 5.

## Everyone

- **Full hop** and **earliest double jump** are how high each one goes. The earliest is on the first frame in the air, but Ness's and Mewtwo's is on the 2nd and Peach's and Yoshi's on the 3rd. Theirs start slow or dip, so any sooner puts them right back on the ground.
- **Against the full hop** is the most frames faster or slower the earliest double jump gets to any height they both reach.
- **Helps from** is the first frame in the air where double jumping goes up faster than staying in the full hop.

| Character | Full hop | Earliest double jump | Against the full hop | Helps from |
| --- | --- | --- | --- | --- |
| Mario | 29 | 27 | up to 3 slower | 3 |
| Fox | 31 | 40 | up to 5 faster | 1 |
| Captain Falcon | 39 | 29 | up to 7 slower | 5 |
| Donkey Kong | 38 | 29 | up to 6 slower | 5 |
| Kirby | 26 | 24 | up to 3 slower | 3 |
| Bowser | 32 | 29 | up to 3 slower | 3 |
| Link | 30 | 21 | up to 6 slower | 5 |
| Sheik | 34 | 38 | up to 6 faster | 1 |
| Ness | 36 | 50 | up to 11 slower | 29 |
| Peach | 31 | 38 | up to 19 slower | 29 |
| Popo | 35 | 33 | up to 4 slower | 3 |
| Pikachu | 32 | 29 | up to 4 slower | 3 |
| Samus | 34 | 26 | up to 10 slower | 6 |
| Yoshi | 35 | 57 | up to 13 slower | 28 |
| Jigglypuff | 21 | 20 | up to 1 slower | 2 |
| Mewtwo | 33 | 61 | up to 10 slower | 30 |
| Luigi | 43 | 33 | up to 9 slower | 6 |
| Marth | 35 | 25 | up to 9 slower | 6 |
| Zelda | 31 | 21 | up to 8 slower | 7 |
| Young Link | 33 | 23 | up to 8 slower | 5 |
| Dr. Mario | 29 | 27 | up to 3 slower | 3 |
| Falco | 51 | 42 | up to 6 slower | 4 |
| Pichu | 32 | 29 | up to 4 slower | 3 |
| Mr. Game & Watch | 29 | 27 | up to 3 slower | 3 |
| Ganondorf | 27 | 22 | up to 5 slower | 4 |
| Roy | 31 | 22 | up to 5 slower | 5 |

- **Ness, Peach, Yoshi and Mewtwo** double jump by animation, not speed. It starts slow, so it only helps once the full hop is about over.
- **Kirby and Jigglypuff** are measured with only the first of their five jumps.

## How it was checked

`python scripts/jump_speed.py --write` makes both files by running the game's own jump code from `melee.iso`, from standing still with a neutral stick.

It's the same height on every frame as 18,120 of 18,287 full hops into double jumps from real replays. The other 167 are:

- 141 backward double jumps by Ness and Peach, which have their own animation and are up to 0.3 different.
- 26 where a hit froze them in the middle.

Another 4,699 were left out because the full hop itself was different, nearly all since they fast fell before the double jump. Nobody played Kirby, and Mewtwo and Zelda only have one each.
