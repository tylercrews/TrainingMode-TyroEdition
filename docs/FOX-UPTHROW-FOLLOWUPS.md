# Fox Upthrow Followup Practice

Select **Character-specific Tech → Fox Upthrow Followup Practice** (the last event), or find it in All Events. You're Fox, and the CPU can be anyone. It stands next to you, you grab it and up throw it, and you go for a followup until it lands or dies. Then you're both put back, and its percent goes up. Source: [src/uthrow.c](../src/uthrow.c).

## How it goes

1. The CPU stands right in front of you, in grab range. It doesn't move or mash.
2. Grab it and up throw it. Pummels are fine: they raise its percent for this throw, and the OSD goes by that.
3. Hit it or regrab it. **Either one counts, once.** You can keep the combo going.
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
| Start Percent | 0% to 200% (**1%**) | No |
| End Percent | 0% to 200%, or No End. After it, it goes back to the Start Percent | No |
| End at Last Followup | **On**: sets the End Percent to this character's first percent where a perfect full hop, double jump up air can't hit in time. Off: No End, unless you pick one. Changing the End Percent turns it off | Yes |
| Repeat | 1 to 100 throws at each percent. 10% to 15% with a Repeat of 5 goes 10, 10, 10, 10, 10, 11... | No |
| Position | **Center**, Far Left, Center Left, Center Right, Far Right, on each platform, or under a side one | Yes |
| CPU DI | **Set Angle**, or Random: a new angle for every throw | No |
| DI Angle | -90 (left) to 90 (right). **0** is straight up, which is no DI | No |
| CPU Behavior | What it does as soon as it can act: **None**, Jump, Air Dodge, Neutral, Forward, Back, Up or Down Air, or Down B | Yes |
| DI Display | **On** or Off | Yes |
| Event OSDs | **On** or Off | Yes |

What isn't saved lasts until you leave the event, **Change Characters/Stage** included. That one changes the CPU and the stage with one restart. **Reset Stats** starts the score and the timer over.

## CPU Behavior

It comes out on the first frame the CPU can act, once. If you hit it again, it does it again once that hitstun is over.

- **Air Dodge** is one frame later. After a launch that makes it tumble, it has to wiggle out first, like anyone. It dodges in place.
- **Jump** is its double jump.
- **Down B** is each character's own. Peach and Donkey Kong don't have one in the air, so they do nothing. Zelda and Sheik start to transform, and the next throw comes before they finish.

## The DI angle

The angle is where the CPU holds its stick, from straight up. 90 is all the way sideways, and past that DI gets weaker again, so that's where it stops. The display at the top of the screen is the top half of the stick's gate, with the stick in it and the angle under it. All the way sideways turns the launch 18 degrees, and halfway turns it 9. Under 17 on the stick, the game doesn't read any DI.

It always shows the **next** throw's, so with Random you can see where it's going before you grab.

## What it shows

| OSD | Says |
| --- | --- |
| Jump | The frame you jumped on, counting from the first one Fox can act on. Cyan is frame 1, green 2, yellow 3, and red is later. If you should dash or turn around first, the frame to jump on is in brackets, like `7f (5f)`, and the color is how far off you were, early or late |
| Punish | How many frames you have on this throw, from the first one Fox can act on, until the CPU can act or lands |
| Connected | The frame you hit it on last time. Cyan is before the CPU could act, green is 1 to 4 frames late, yellow is 5 to 8, and red is later than that, or a **MISS** |
| Best Uair | The frame a simulated perfect up air hits that same throw on, to compare Connected with. It's yellow if even that's too late, and None if nothing hits within 48 frames, or before it lands |

Jump, Connected and Best Uair are for your last throw, and stay up until the next one. Punish is for the one you're about to do. Jump is only the first jump, and only before you hit it.

**Best Uair** knows the character, the percent and the DI, on flat ground. It doesn't know about platforms or ledges, or that a CPU Behavior moves the CPU, and it stops at 200%. [How it's worked out, and what the best ones do](../notes/FOX-UPTHROW-FASTEST-UP-AIR.md).

The bottom left has your followups out of your throws, and the timer.

[How many frames everyone gives you, and where each character's End Percent is](../notes/FOX-UPTHROW-FOLLOWUPS.md).

## Checked, and not checked

`python tests/test_uthrow.py` checks the frames against [the simulation](../notes/FOX-UPTHROW-FOLLOWUPS.md#how-it-was-checked) for everyone at every percent, and which percent comes next, when it's over, the DI, the D-pad, the score and the menu.

To check in Dolphin:

- [ ] **A standing grab reaches** every character without moving, Captain Falcon and Young Link especially.
- [ ] **Connected's frame** matches a frame advance, and a hit on the last frame is a true combo.
- [ ] **Jumping as soon as you can** says 1f, and a frame advance agrees with Jump's frame.
- [ ] **The DI Display and the four OSDs** don't touch each other, and fit between the global OSDs' top two rows, and stay clear of the throw.
- [ ] **The CPU's percent** comes back after it dies.
- [ ] **D-pad down in the middle of a grab or a throw** puts you both back cleanly.
- [ ] **Up and left/right on the D-pad** are comfortable to press together, and the angle turns at a good speed.
- [ ] **CPU Behavior**: each one comes out, a hit on the last frame of Punish beats them all, and Link's and Samus' bombs are gone on the next throw.
- [ ] **The platforms**, Fountain of Dreams' moving ones especially.
