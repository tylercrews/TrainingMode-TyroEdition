# Fox Upthrow Followup Practice

Select **Character-specific Tech → Fox Upthrow Followup Practice** (the last event), or find it in All Events. You're Fox, and the CPU can be anyone. It stands next to you, you grab it and up throw it, and you go for a followup until it lands or dies. Then you're both put back, and its percent goes up. Source: [src/uthrow.c](../src/uthrow.c).

## How it goes

1. The CPU stands right in front of you, in grab range. It doesn't move or mash.
2. Grab it and up throw it. Pummels are fine: they raise its percent for this throw, and the OSD goes by that.
3. Hit it or regrab it. **Either one counts, once.** An up air has to land its strong second hit: the weak first one alone doesn't count. You can keep the combo going.
4. The next one is ready half a second after the CPU could act, like in Grabs-ercise's Hit mode, or a quarter of a second after it lands or dies, if that's sooner. Another hit or a regrab starts that over.

If you hit it first, throw it another way or let it go, you get the same one again, and it isn't counted. The same goes if you die. Once the CPU can act, it does its **CPU Behavior**: nothing by default, so a late hit still connects, and the OSD's color shows how late.

## D-pad

| Press | Does |
| --- | --- |
| Down | Starts over from the Start Percent |
| Left / Right | Previous / next position. It skips platforms the stage doesn't have |
| Hold Up, then Left / Right | Turns the CPU's DI by 1 degree, and keeps going while it's held. If it was Random, it stays on that angle instead |

Up doesn't taunt here.

## Settings

D-pad and C-stick left/right change a number by 10, and the stick by 1.

| Setting | Choices | Saved |
| --- | --- | --- |
| Show Best Uair | On or **Off**. [The CPU plays your Fox](#show-best-uair) and shows you the best up air | No |
| Start Percent | **0%** to 200% | No |
| Start at First True Upair | On or **Off**. On: sets the Start Percent to this character's first percent where the [best possible up air](../notes/FOX-UPTHROW-FASTEST-UP-AIR.md)'s strong hit lands before the CPU can act, and keeps it there when you change the DI Angle or the character. With Random DI it goes by no DI. Turning it off goes back to 0%, and changing the Start Percent turns it off | Yes |
| End Percent | 0% to 200%, or No End. After it, it goes back to the Start Percent | No |
| End at Last Followup | **On**: sets the End Percent to this character's first percent where a perfect full hop, double jump up air can't hit in time. Off: No End, unless you pick one. Changing the End Percent turns it off | Yes |
| Repeat | 1 to 100 throws at each percent. 10% to 15% with a Repeat of 5 goes 10, 10, 10, 10, 10, 11... | No |
| Position | **Center**, Far Left, Center Left, Center Right, Far Right, on each platform, or under a side one | Yes |
| CPU DI | **Set Angle**, or Random: a new angle for every throw | No |
| DI Angle | -90 (left) to 90 (right). **0** is straight up, which is no DI | No |
| CPU Behavior | What it does as soon as it can act: **None**, Jump, Air Dodge, Neutral, Forward, Back, Up or Down Air, Down B, or Up B | Yes |
| CPU Platform Tech | What it does when it [lands on a platform over you](#platforms): **Mix**, Tech in Place, Tech Left, Tech Right, Missed Tech, or Miss > Attack | Yes |
| DI Display | **On** or Off | Yes |
| Event OSDs | **On** or Off | Yes |
| Upthrow Overlay | **On** or Off. [Fox's colors and the fuse](#the-overlays) for when the up throw ends | Yes |
| Upair Overlay | **On** or Off. [Fox's glow and a fuse](#the-overlays) for when to start the up air | Yes |
| Double Jump Height | **On** or Off. The [line where your double jump would peak](JUMP-LINES.md). Fox's is where a laser shot there would fly, a bit under the top of his head. This row decides it here, whatever the global Double Jump Height (You) is | Yes |
| Suppress Global OSDs | On or **Off**. Hides the global OSDs during this event | Yes |

What isn't saved lasts until you leave the event, **Change Characters/Stage** included. That one changes the CPU and the stage with one restart. **Reset Stats** starts the score and the timer over.

### The first true up airs

Where Start at First True Upair puts the Start Percent, with no DI and with the most DI each way:

| Character | No DI | 90 in front of Fox | 90 behind him |
| --- | --- | --- | --- |
| Pichu | 0% | 0% | 0% |
| Mr. Game & Watch | 0% | 0% | 7% |
| Kirby | 1% | 13% | 15% |
| Jigglypuff | 6% | 5% | 16% |
| Pikachu | 29% | 54% | 52% |
| Fox | 32% | 44% | 72% |
| Falco | 40% | 64% | 93% |
| Marth | 40% | 50% | 72% |
| Mewtwo | 43% | none | none |
| Ice Climbers | 48% | none | none |
| Roy | 48% | 56% | 87% |
| Young Link | 53% | 72% | 72% |
| Sheik | 65% | 77% | 84% |
| Link | 72% | none | none |
| Captain Falcon | 96% | 148% | 121% |
| Donkey Kong | 97% | none | none |
| Ganondorf | 102% | none | none |
| Bowser | 113% | none | none |

**Mario, Dr. Mario, Luigi, Ness, Peach, Samus, Yoshi and Zelda never have one.** Even the best up air lands after they can act, at every percent up to 200. With none, it starts at 0%.

## CPU Behavior

It comes out on the first frame the CPU can act, once. If you hit it again, it does it again once that hitstun is over.

- **Air Dodge** is one frame later. After a launch that makes it tumble, it has to wiggle out first, like anyone. It dodges in place.
- **Jump** is its double jump.
- **Down B** is each character's own. Peach and Donkey Kong don't have one in the air, so they do nothing. Zelda and Sheik start to transform, and the next throw comes before they finish.
- **Up B** is each character's own, straight up. The next throw can come before a long one's over.

## Platforms

When the CPU lands on a platform over where you threw it, the throw isn't over. It does its **CPU Platform Tech**, and you have until it's done to go up and punish it. Connected is cyan for a hit any time before it can act, since a tech is a punish too.

- **Left and right** are the stage's, not away from or toward you.
- **Missed Tech** stays down. It can get up once it's done bouncing, so it's over 30 frames after that, like when it can act in the air.
- **Miss > Attack** does its getup attack as soon as it can, so look out.
- **Mix** picks one of the others for each landing, and again after each hit.
- **A floaty character** can often act for 30 frames before it comes down to the platform, and then the throw's over while it's still in the air.

Landing on the floor you're on still ends it.

## The DI angle

The angle is where the CPU holds its stick, from straight up. 90 is all the way sideways, and past that DI gets weaker again, so that's where it stops. The display at the top of the screen is the top half of the stick's gate, with the stick in it and the angle under it. All the way sideways turns the launch 18 degrees, and halfway turns it 9. Under 17 on the stick, the game doesn't read any DI.

It always shows the **next** throw's, so with Random you can see where it's going before you grab.

## What it shows

The next throw's numbers are on top: the **DI** in the middle, as above, and **CPU Actionable** to the right of it. That's how many frames you have, from the first one Fox can act on, until the CPU can act or lands. It doesn't count how long the CPU's own move would take to come out, or its tech.

Under them is a table of your last throw next to the best there was for it:

| | Jump/Attack | Double Jump | Upair Start | Connected |
| --- | --- | --- | --- | --- |
| **Simulated Best Upair** | 1f | 8f | 10f | 21f |
| **Your Attempt** | 3f | 11f | 14f | 25f |

**Every frame counts from 1 on the first one Fox can act on after the up throw**, all the way across, so you can follow both up airs through and see where you lost time. In this one you jumped 2 frames late, double jumped another frame later than that, and the up air was one more.

| Column | Says |
| --- | --- |
| Jump/Attack | The frame you jumped on, or started an attack on the ground, whichever's first. It says Up Tilt, Up Smash or Attack under it |
| Double Jump | The frame you double jumped on. The best one's is `-` when it doesn't need to |
| Upair Start | The frame you pressed your up air on, not when it hits: the weak hit's out 7 frames later, and the strong one 10 |
| Connected | The frame you hit it on, which for an up air is the strong hit's. The best one's is yellow if even that's too late, and **None** if nothing hits within 48 frames, or before it lands. Yours is a **MISS**, or **Weak** if only the up air's first hit landed |

**Both rows are for the same throw.** They're your last one's and stay up until you throw again, and then both go to the new one. Before your first throw, or after you change the DI, the percent or the position, the best row is for the throw you're about to do. Each column is only your first one, before you hit it.

**Your colors** for the first three columns are how far you were from the best one's frame, early or late: cyan is as good as it gets, green is 1 or 2 frames off, yellow 3 to 5, and red more. A few frames often tie for a jump or an up air, and any of them is cyan, even if it isn't the one in the row above. An attack's best is always frame 1, and an up smash out of your jump squat goes by the frame you pressed the jump. It's white when there's nothing to compare it to. **Connected** goes by the CPU instead: cyan is before it can act, green is 1 to 4 frames after, yellow is 5 to 8, and red is later than that or a miss.

**If you press jump, A or the C-stick too early**, in the last 10 frames of the up throw, it says how early in red under Your Attempt, like `3f Early`. The game ignores that press. If you still get it on frame 1, it just says 1f.

**The up air has two hits**, a weak one (5%) and a strong one (13%), and the strong one is what counts. The fastest way to land it is often to have the weak one miss on the way up, so the best up air can start sooner than you'd think. If the weak one does hit, both of you freeze for 3 frames, and the strong one comes 5 to 9 frames after it. The colors only go by the strong one's frame, even when the weak one kept the CPU from acting.

**Simulated Best Upair** knows the character, the percent and the DI, on flat ground. It doesn't know about platforms or ledges, or that a CPU Behavior moves the CPU, and it stops at 200%. [How it's worked out, and what the best ones do](../notes/FOX-UPTHROW-FASTEST-UP-AIR.md).

## How long the up throw lasts

**It goes by the weight of the character you're throwing, and their percent doesn't matter.** The game plays the throw at 100 / their weight, so Fox is stuck in it longer on a heavier character:

| Frames | Thrown |
|---|---|
| 21 | Pichu |
| 23 | Jigglypuff, Mr. Game & Watch |
| 27 | Kirby |
| 29 | Fox |
| 31 | Falco, Pikachu |
| 33 | Marth, Mewtwo, Roy, Young Link |
| 34 | Ice Climbers |
| 35 | Peach, Sheik, Zelda |
| 36 | Ness |
| 38 | Dr. Mario, Luigi, Mario |
| 40 | Captain Falcon, Link |
| 42 | Ganondorf, Samus, Yoshi |
| 44 | Donkey Kong |
| 45 | Bowser |

Percent changes what comes after: how far they fly, and how long they're in hitstun, about 1 more frame for every 8%. So at a higher percent you have longer to hit them, but you can't act any sooner.

It's the same for anyone's throw, except the ones with a set speed, like Fox's own forward and down throws ([all of them](RECOVERY-PUNISH-TIMING.md#throws)).

The event's fuse for it is also a Slippi Gecko code, [Fox Upthrow Fuse](../slippi-gecko-codes/fox-upthrow-fuse/README.md).

## The overlays

They color Fox, so you can watch him instead of the OSDs. Each has its own On/Off, and neither needs a global setting.

- **Upthrow Overlay** is for when you can act. Fox is yellow for the last 4 frames of his up throw, then green for the first 2 you can act on. It's like the global Actionable Yellow>Green, with 2 more frames of warning. A fuse under his feet shows the whole throw and burns down to the frame you can act, and its yellow end is when he's yellow. A heavier character makes it longer. He's his own color for the rest of the throw, even with the global Invincibility Stoplight on, which would turn him yellow near the start of it.
- **Upair Overlay** is for when to start the up air. It only starts once you leave the ground, and goes by the jump you did, late or not: Fox bursts magenta on the first frame that an up air would land its **strong hit**, if you steer for it. It fades the longer you take, and it's gone after 20 frames. Starting your up air ends it, and so does hitting or regrabbing the CPU.
  - **The fuse** under Fox starts up to 24 frames before. Its red part burns down to the burst, and the rest is the up air itself: green until it hits, with a thick magenta part for the weak hit and one for the strong hit. Once you start the up air it burns through those, so you can see when each comes out. It's there while Show Best Uair plays, too.
  - **With no glow,** nothing you can press yet would land. At low percents one jump can be too low, and it comes once you double jump.

## Show Best Uair

Turn it on in the menu, and the CPU takes over your Fox. It grabs, up throws and does the best up air at each percent and DI, until you turn it off. The OSDs show its frames. The percents go by like they do for you, so raise **Repeat** or set the End Percent to the Start Percent to watch one for longer. Nothing's scored, and your D-pad and the menu still work, so you can change the DI or the character while it goes.

A controller on the right shows what it presses, like the Training Lab's Input Display. It holds each button and stick for up to 6 frames so you can see them, and what counts is the frame it starts on.

Here it is on [Jigglypuff at 24%](../notes/fox-uthrow/jigglypuff-24-best-up-air.mp4), at full speed and then at a quarter of it: jump on 1, up air on 6, and the strong hit lands on 17.

Over 323 throws in the game, it landed the strong hit 99% of the time, and on the frame Simulated Best Upair says 93% of the time. The rest were nearly all a frame or two off, when the up air only just reaches. If it misses, or only the weak hit lands, that's why.

The bottom left has your followups out of your throws, and the timer.

[How many frames everyone gives you, and where each character's End Percent is](../notes/FOX-UPTHROW-FOLLOWUPS.md).

## Checked, and not checked

`python tests/test_uthrow.py` checks the frames against [the simulation](../notes/FOX-UPTHROW-FOLLOWUPS.md#how-it-was-checked) for everyone at every percent, and which percent comes next, when it's over, the DI, the D-pad, the score and the menu.

To check in Dolphin:

- [ ] **A standing grab reaches** every character without moving, Captain Falcon and Young Link especially.
- [ ] **Connected's frame** matches a frame advance, and a hit on the last frame is a true combo.
- [ ] **Jumping as soon as you can** says 1f, and a frame advance agrees with Jump/Attack's frame, for an up tilt and an up smash too.
- [ ] **CPU Platform Tech** on the other stages' platforms, Fountain of Dreams' and Randall especially.
- [ ] **The table** is easy to read on every stage, fits between the global OSDs' top three rows, and doesn't get in the way of the throw.
- [ ] **Double Jump's and Upair Start's frames** match a frame advance from the end of the throw.
- [ ] **The overlays** at full speed: the 4 yellow frames are enough warning, the fade is easy to read, and the up air's fuse gives you time to react.
- [ ] **The fuse** is easy to see on every stage, and on the platforms.
- [ ] **Pressing jump early** shows how early, with the buttons and with tap jump.
- [ ] **Suppress Global OSDs** hides them here, and they're back after you leave.
- [ ] **Show Best Uair's controller** is easy to read at full speed, and out of the way on every stage.
- [ ] **Turning Show Best Uair off** gives you Fox back, in the middle of a throw too.
- [ ] **The CPU's percent** comes back after it dies.
- [ ] **D-pad down in the middle of a grab or a throw** puts you both back cleanly.
- [ ] **Up and left/right on the D-pad** are comfortable to press together, and the angle turns at a good speed.
- [ ] **CPU Behavior**: each one comes out, a hit on CPU Actionable's frame beats them all, and Link's and Samus' bombs are gone on the next throw.
- [ ] **The platforms**, Fountain of Dreams' moving ones especially.
