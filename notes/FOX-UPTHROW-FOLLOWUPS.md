# Fox's up throw followups

How long Fox has after an up throw on every character at every percent, and the last percent where a perfect full hop, double jump up air is still true. [Fox Upthrow Followup Practice](../docs/FOX-UPTHROW-FOLLOWUPS.md) uses it for its OSDs and its End Percent.

**The table is [fox-uthrow.xlsx](fox-uthrow/fox-uthrow.xlsx)**: every character at 0% to 220%. [fox-uthrow.json](fox-uthrow/fox-uthrow.json) is the same thing as data. Both, and `src/uthrow_data.h`, are made by `python scripts/uthrow_followups.py --write`.

[The fastest up air there is](FOX-UPTHROW-FASTEST-UP-AIR.md) goes further, with dashes, short hops and more DI. The event's Jump and Best Uair OSDs use it.

## By character

Percents are before the throw, with no DI.

- **Held** is how many frames Fox is still in the throw after he lets go.
- **Frames to punish** go from the first frame Fox can act to the last one before they can act or touch the floor.
- **True from** and **True until** are the first and last percents where the full hop, double jump up air hits in time. A few have some percents in between where it just misses. Before it, the throw doesn't send them high enough for a double jump, so go for something quicker.
- **End Percent** is the next percent, which the event ends on.
- **Late** is for the six where it's never quite true, and is the fewest frames late it gets.

| Character | Held | At 0% | At 50% | At 100% | At 150% | True from | True until | End Percent | Late |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mario | 31 | 6 | 12 | 18 | 24 | Never | 97% | 98% | 2 |
| Fox | 24 | 13 | 19 | 25 | 31 | 62% | Past 200% | 200% |  |
| Captain Falcon | 32 | 5 | 11 | 17 | 23 | 73% | Past 200% | 200% |  |
| Donkey Kong | 35 | 2 | 8 | 14 | 20 | 80% | Past 200% | 200% |  |
| Kirby | 22 | 15 | 21 | 27 | 33 | 0% | 130% | 131% |  |
| Bowser | 36 | 1 | 7 | 13 | 19 | 97% | 170% | 171% |  |
| Link | 32 | 5 | 11 | 17 | 23 | 56% | 189% | 190% |  |
| Sheik | 28 | 9 | 15 | 21 | 27 | 23% | 198% | 199% |  |
| Ness | 29 | 8 | 14 | 20 | 26 | 48% | 114% | 115% |  |
| Peach | 28 | 9 | 15 | 21 | 27 | 40% | 106% | 107% |  |
| Popo | 27 | 10 | 16 | 22 | 28 | 23% | 113% | 114% |  |
| Pikachu | 25 | 12 | 18 | 24 | 30 | 0% | 174% | 175% |  |
| Samus | 34 | 3 | 9 | 15 | 21 | Never | 81% | 82% | 5 |
| Yoshi | 34 | 3 | 9 | 15 | 21 | Never | 137% | 138% | 1 |
| Jigglypuff | 19 | 18 | 24 | 30 | 36 | 0% | 106% | 107% |  |
| Mewtwo | 27 | 10 | 16 | 22 | 28 | 23% | 140% | 141% |  |
| Luigi | 31 | 6 | 12 | 18 | 24 | Never | 64% | 65% | 4 |
| Marth | 27 | 10 | 16 | 22 | 28 | 15% | 187% | 188% |  |
| Zelda | 28 | 9 | 15 | 21 | 27 | Never | 91% | 92% | 1 |
| Young Link | 27 | 10 | 16 | 22 | 28 | 15% | 198% | 199% |  |
| Dr. Mario | 31 | 6 | 12 | 18 | 24 | Never | 98% | 99% | 2 |
| Falco | 25 | 12 | 18 | 24 | 30 | 63% | Past 200% | 200% |  |
| Pichu | 17 | 20 | 26 | 32 | 38 | 0% | 170% | 171% |  |
| Mr. Game & Watch | 19 | 18 | 24 | 30 | 36 | 0% | 162% | 163% |  |
| Ganondorf | 34 | 3 | 9 | 15 | 21 | 72% | 189% | 190% |  |
| Roy | 27 | 10 | 16 | 22 | 28 | 15% | Past 200% | 200% |  |

- **Fox, Falco, Captain Falcon and Roy** can still be hit past 200%, the highest percent the event has, so theirs is 200%.
- **Mario, Dr. Mario, Luigi, Samus, Yoshi and Zelda** fall too slowly for how long the throw holds Fox, so a perfect one is always 1 to 5 frames late. A real opponent can jump or air dodge out. For them, "True until" is the last percent where it's as close as it gets.

## How it works

- **Weight doesn't change the knockback.** A throw works it out with every weight as 100, so everyone gets the same hitstun and launch speed at the same percent. It goes up about 1 frame every 8%.
- **Weight changes how long Fox is stuck.** The throw plays at 100 / their weight, so he's free 17 frames after he lets go of Pichu and 36 after Bowser. That's where most of the difference between characters is.
- **Gravity decides whether you can reach them.** Fast fallers stay low enough at high percents. Floaties go too high for Fox to get there in time.
- **DI** turns the launch up to 18 degrees, with the stick all the way sideways. It goes by the square of how far sideways the stick is, so 45 degrees of stick only gets half of it, and under 17 degrees is in the stick's dead zone.
- **DI also ends it sooner on spacies.** At low percents, Fox and Falco touch the floor before their hitstun's over with full DI, since the throw goes less high.
- **The lasers** only do damage. They have no knockback or hitstun of their own.
- **Player 1 gets one frame less.** If Fox is in the lower port, the hitstun already counts down on the frame he lets go. That's how the event is, and what the table has. In the higher port you'd have one more.

## How it was checked

6,742 of Fox's up throws from real replays, on 25 of the 26 characters (nobody played Mewtwo). The launch speed, the hitstun, the frame he lets go on, Fox's first free frame and where they are as he lets go match on all of them, and so do the landings of Fox, Falco and Captain Falcon that were looked at. No up air in them hits sooner than here.

Fox's jumps are the game's own code, and his up air's hitboxes are posed against the character's hurtboxes in the air. He can drift any way he wants, and double jump and up air on whichever frames work best.

The event's CPU [plays the fastest up air](FOX-UPTHROW-FASTEST-UP-AIR.md#how-it-works) in Dolphin, and it hits on the frame it should. The positions are worked out to about 2 units side to side and a quarter of one up and down, so a last percent could be a couple off.
