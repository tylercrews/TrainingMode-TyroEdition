# Meteor Cancel Training

Select **General Tech → Meteor Cancel Training**, or find it in All Events. You're out off the side of the stage, the CPU hits you down with a meteor smash, and you cancel it with a double jump or an up-B and make it back. Then it sets up again. Source: [src/meteorcancel.c](../src/meteorcancel.c). The game's rules for it are in [the meteor cancel notes](../notes/UPB-SWEETSPOT-RESEARCH.md#meteor-cancels).

Pick any character for yourself, any legal stage, and a CPU that has a meteor. The ones that don't can't be picked, on the character select or in the event's menu.

| D-pad | Does |
| --- | --- |
| Left / Right | Puts you off that side of the stage |
| Up / Down | Changes your percent by 1 (hold for more). You get longer to cancel at a higher one, but fall farther before you can |

## The timing

- **You can cancel from the 8th frame after the hit's freeze (hitlag),** whatever the move or your percent is. After that you have until the hitstun ends, which is the **Window**.
- **Too early locks you out.** If you press jump in the 40 frames before you could have canceled, a double jump won't cancel it until 40 frames after that press, and pressing again starts the 40 over. Up-B has its own 40, so if you jumped too early, an up-B still works. Presses during the hit's freeze don't count.
- **The stick counts.** Up on the stick is a jump, so an up-B is one too.
- **Only 260° to 280° hits are meteors.** Falco's and Marth's down airs, Fox's, and Falcon's nipple spike (the inside of his down air) are 290° spikes, which no one can cancel.

## An attempt

1. You hang in the air past the ledge, facing the stage, with your double jump left. You can't move until you're hit.
2. The CPU attacks after a random wait, 45 to 110 frames. For most moves it jumps off the stage and glides to where the move connects. A down tilt, Final Cutter, Marth's and Roy's side-Bs and Luigi's taunt are done from the stage, with you just off the ledge.
3. Only the part of the move you picked can hit you. Everyone gets hit by it the same way, whatever their size.
4. Cancel it and get back. The CPU goes back to the stage by itself, and you go right through each other, so it's never in your way.
5. Landing or grabbing the ledge ends the attempt, and so does falling to the blast zone, just before you'd be KO'd. The result stays up until the next attack.

Every attempt's move is fresh, so staling never changes a percent. The Ice Climbers' Nana sits out on either side.

## What it shows

At the top is the move, its damage and its **hitlag** (how long the hit freezes you both), then your percent. Under them are two OSDs:

| Meteor Cancel | Means |
| --- | --- |
| Jump 1f, Up-B 1f | Canceled on the first frame you could, in cyan. 2f is green, and 3f or later is yellow |
| Jump 5f Early, Locked Out | You pressed it 5 frames before you could cancel, and never got it back. Red, like every failure |
| None | You didn't press either one in time. Red |
| No Window | The hit was too light: its hitstun was over before you could cancel, and then you can just act |

**Window** is how many frames you had to cancel in. On the right:

| Row | Is |
| --- | --- |
| Jump | The frame you canceled on, or how early it was if that locked it out |
| Up-B | The same for your up-B |
| Hitlag | How long the hit froze you |
| Hitstun | How long you couldn't act after that. The window is what's left of it from the 8th frame |
| Fell | How far down it took you before you canceled it |

### Does your percent matter?

Not for when to press. Hitlag only depends on the hit's damage, and the first frame is always the 8th after it. A higher percent is more knockback, so the hitstun and the window are longer, and you fall faster.

## The menu

- **Change Characters/Stage:** both characters and the stage at once. The CPU's list only has the ones with a meteor.
- **Move** (saved): which of the CPU's meteors hits you. It goes back to the first one if the CPU has fewer than that, but your pick stays saved.
- **Game Speed:** 1, 5/6, 2/3, 1/2 or 1/4, to learn the timing slowed down. It's kept when you change characters, but it isn't saved.
- **Help** and **Exit.**

You start at the percent where everyone gets at least 15 frames to cancel, which is 50% for all but two moves.

## The CPUs and their moves

| CPU | Moves |
| --- | --- |
| Captain Falcon | Down Air, Raptor Boost |
| Donkey Kong | Forward Air, Down Air (Strong and Weak), Headbutt in the air |
| Falco | Falco Phantasm |
| Ganondorf | Down Air |
| Ice Climbers | Forward Air |
| Kirby | Down Air (Last Hit), Final Cutter |
| Link | Down Tilt |
| Luigi | Down Air, Taunt |
| Mario | Forward Air |
| Marth | Side-B 3 Down |
| Mewtwo | Down Air (Strong, Middle and Weak) |
| Mr. Game & Watch | Down Air (Strong) |
| Ness | Down Air |
| Peach | Down Tilt |
| Roy | Down Air (Strong), Side-B 3 Up (Strong and Weak) |
| Samus | Down Air |
| Yoshi | Forward Air, Down Air (Last Hit, starts at 110%) |
| Young Link | Down Tilt (Strong and Middle), Down Air (Early and Late) |
| Zelda | Down Tilt, Down Air (Strong, and Weak, which starts at 90%) |

**Bowser, Dr. Mario, Fox, Jigglypuff, Pichu, Pikachu and Sheik** have none that hits you in the air, so they can't be picked. Zelda's icon is Sheik's too, and the event always makes it Zelda.

A few hits at those angles are left out on purpose:

- **Mario Tornado in the air** does 1% and hits again every 3 frames, so there's never time to cancel it.
- **Kirby's and Peach's down throws** are throws, not something that hits you offstage.
- **Donkey Kong's Headbutt from the ground** does half as much as the one in the air (5% instead of 10%), which is in.
- **Samus's up tilt and Jigglypuff's down air** only have those angles on someone who's on the ground.
